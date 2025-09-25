# -*- coding: utf-8 -*-
from odoo import fields, http, _
from odoo.http import request, Response
from datetime import timedelta
import json
import random
import string
import logging
from werkzeug.exceptions import NotFound
from odoo.http import request, content_disposition
_logger = logging.getLogger(__name__)
JSON_HEADERS = {"Content-Type": "application/json"}
TOKEN_LENGTH = 6
TOKEN_EXPIRY_MINUTES = 1440 # 1 day

"""
Mermaid diagram for the pledge flow:
Go to https://mermaid.live/edit to edit the diagram
graph TD;
    A[Receive POST Request] -->|email:STRING, country:STRING, language:STRING, consent: Boolean, referral_token?:STRING| B{Are Required Fields Present?}
    B -->|No| B1[Return 400: 'Email, Country and Language are required.']
    B -->|Yes| C{Does Pledge Exist with Email?}
    C -->|Yes| D{What is Pledge State?}
    D -->|Draft| E{Is Token Expired?}
    E -->|No| F[Resend Validation Email]
    E -->|Yes| G[Regenerate Token, Send New Email]
    D -->|Verified| H[Return Referral Token with a Message: 'You are already subscribed.']
    D -->|Unsubscribed| I[Change State to Draft, Generate New Token, Send Verification Email]
    C -->|No| J[Create New Pledge, Send Verification Email]
"""

MESSAGES = {
    'FIELDS_REQUIRED': ("Fields are required.", 400, "Bad Request"),
    'VERIFICATION_RESENT': ("Thanks! Please check your mailbox we have sent you a code to finish signing up.", 200),
    'NEW_VERIFICATION_SENT': ("This code is expired. Please enter the latest one you received by email.", 200),
    'ALREADY_VERIFIED': {"message": "You already signed up with this email.", "code": 409, "status": "Conflict",
                         "referral_token": None},
    'VERIFICATION_SENT': ("Thanks! Please check your mailbox, we sent you a code to finish signing up.", 200),
    'INVALID_VERIFICATION_TOKEN': ("This code is invalid. Please enter the one you received by email.", 409, "Bad Request"),
    'TOKEN_EXPIRED': ("This code is expired. Please enter the latest one you received by email.", 401, "Bad Request"),
    'VERIFICATION_OK': ("Thank you for signing up.", 200),
    'INVALID_UNSUBSCRIBE_TOKEN': ("Invalid unsubscribe token.", 409, "Bad Request"),
    'UNSUBSCRIBE_OK': ("Unsubscribed successfully", 200),
}


class PledgeController(http.Controller):

    @http.route(['''/pledge/<model("egp.pledge.vote"):pledge>/ics'''], type='http', auth="public")
    def pledge_ics_file(self, pledge, **kwargs):
        files = pledge._get_ics_file()
        if not pledge.id in files:
            return NotFound()
        content = files[pledge.id]
        return request.make_response(content, [
            ('Content-Type', 'application/octet-stream'),
            ('Content-Length', len(content)),
            ('Content-Disposition', content_disposition('%s.ics' % pledge.email))
        ])


    def _create_response(self, message, status, error_code=None, additional_data=None):
        response_content = {}
        if error_code:
            response_content["error"] = {
                "code": error_code,
                "message": _(message)
            }
        else:
            response_content["message"] = _(message)

        if additional_data:
            response_content.update(additional_data)

        return Response(json.dumps(response_content), headers=JSON_HEADERS, status=status)

    def _send_verification_email(self, pledge):
        template = request.env.ref('egp_commons.mail_template_confirm_pledge_validation_token').sudo()
        if template:
            template.send_mail(pledge.id, force_send=True)

    @http.route('/api/pledge/subscribe', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    def subscribe(self, **post):
        email = post.get('email')
        country = post.get('country')
        election_date = request.env['res.country'].search([('code', '=', country.upper())]).election_date
        language = post.get('language')
        referral_token = post.get('referral')
        consent = str(post.get('consent')).lower() in ['true', '1', 'on', 'yes', 'y']

        if not email or not country or not language or consent is not True:
            return self._create_response(*MESSAGES['FIELDS_REQUIRED'])

        pledge = request.env['egp.pledge.vote'].with_context(active_test=False).sudo().search([('email', '=', email)],
                                                                                              limit=1)
        partner = request.env['res.partner'].sudo().search([('email', '=', email)], limit=1)

        country = country.upper()

        if pledge:
            now = fields.Datetime.now()
            token_expiry = pledge.token_generated_at + timedelta(minutes=TOKEN_EXPIRY_MINUTES)
            if pledge.state == 'draft':
                if now <= token_expiry:
                    pledge.sudo().write({
                        'language': language,
                        'country': country,
                        'election_date': election_date,
                    })
                    self._send_verification_email(pledge)
                    return self._create_response(*MESSAGES['VERIFICATION_RESENT'])
                else:
                    new_token = ''.join(random.choice(string.digits) for _ in range(TOKEN_LENGTH))
                    pledge.sudo().write({
                        'language': language,
                        'country': country,
                        'election_date': election_date,
                        'verification_token': new_token,
                        'token_generated_at': now
                    })
                    self._send_verification_email(pledge)
                    return self._create_response(*MESSAGES['NEW_VERIFICATION_SENT'])
            elif pledge.state == 'verified':
                response_message = MESSAGES['ALREADY_VERIFIED'].copy()
                response_message['referral_token'] = pledge.referral_code
                return self._create_response(message=response_message['message'],
                                             status=response_message['code'],
                                             error_code=response_message['status'],
                                             additional_data={'referral_token': response_message['referral_token']})

            elif pledge.state == 'unsubscribe':
                new_token = ''.join(random.choice(string.digits) for _ in range(TOKEN_LENGTH))
                pledge.sudo().write({
                    'state': 'draft',
                    'active': True,
                    'verification_token': new_token,
                    'token_generated_at': now
                })
                self._send_verification_email(pledge)
                return self._create_response(*MESSAGES['VERIFICATION_SENT'])

        verification_token = ''.join(random.choice(string.digits) for _ in range(TOKEN_LENGTH))
        parent = request.env['egp.pledge.vote'].sudo().search([('referral_code', '=', referral_token)], limit=1)

        new_pledge = request.env['egp.pledge.vote'].sudo().create({
            'email': email,
            'country': country,
            'election_date': election_date,
            'language': language,
            'consent_date': fields.Datetime.now(),
            'parent_id': parent.id if parent else False,
            'partner_id': partner.id if partner else False,
            'verification_token': verification_token,
            'token_generated_at': fields.Datetime.now()
        })

        self._send_verification_email(new_pledge)
        return self._create_response(*MESSAGES['VERIFICATION_SENT'])

    @staticmethod
    def add_person_to_mailing_list(email, pledge):
        """
        This function is inspired by this route : '/website_mass_mailing/subscribe' in the module 'website_mass_mailing'
        """
        mailing_list_xml_id = 'egp_commons.pledge_mailing_list_' + pledge.country.lower()
        mailing_list = request.env.ref(mailing_list_xml_id).sudo()

        Contacts = request.env['mailing.contact'].sudo()
        ContactSubscription = request.env['mailing.contact.subscription'].sudo()

        # Extract name from email, or just use email if no name is provided
        name, email = Contacts.get_name_email(email)

        # Search for existing subscription with the given email
        subscription = ContactSubscription.search([
            ('list_id', '=', mailing_list.id),
            ('contact_id.email', '=', email)
        ], limit=1)

        # If subscription doesn't exist, create one
        if not subscription:
            # Check if contact exists
            contact_id = Contacts.search([('email', '=', email)], limit=1)
            if not contact_id:
                contact_id = Contacts.with_context(mail_create_nosubscribe=True).create({
                    'name': name,
                    'email': email,
                    'pledge_unsubscription_token': pledge.unsubscription_token,
                    'pledge_referral_code': pledge.referral_code,
                })
            ContactSubscription.create({'contact_id': contact_id.id, 'list_id': mailing_list.id})
        elif subscription.opt_out:
            subscription.contact_id.pledge_unsubscription_token = pledge.unsubscription_token
            subscription.contact_id.pledge_referral_code = pledge.referral_code
            subscription.opt_out = False

    @http.route('/api/pledge/verify', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    def verify_email(self, **kwargs):
        token = kwargs.get('token')
        email = kwargs.get('email')

        if not email or not token:
            return self._create_response(*MESSAGES['FIELDS_REQUIRED'])

        pledge = request.env['egp.pledge.vote'].sudo().search([('state', '=', 'draft'),
                                                               ('email', '=', email),
                                                               ('verification_token', '=', token)], limit=1)
        if not pledge:
            return self._create_response(*MESSAGES['INVALID_VERIFICATION_TOKEN'])

        # Check token expiry
        now = fields.Datetime.now()
        token_expiry = pledge.token_generated_at + timedelta(minutes=TOKEN_EXPIRY_MINUTES)
        if now > token_expiry:
            new_token = ''.join(random.choice(string.digits) for _ in range(TOKEN_LENGTH))
            pledge.sudo().write({
                'verification_token': new_token,
                'token_generated_at': now
            })
            self._send_verification_email(pledge)
            return self._create_response(*MESSAGES['TOKEN_EXPIRED'])

        pledge.state = 'verified'
        self.add_person_to_mailing_list(email, pledge)

        template = request.env.ref('egp_commons.mail_template_confirm_pledge_registration').sudo()
        if template:
            template.send_mail(pledge.id, force_send=True)
        return self._create_response(*MESSAGES['VERIFICATION_OK'],
                                     additional_data={'referral_token': pledge.referral_code})

    def remove_person_from_mailing_list(self, email, country):
        mailing_list_xml_id = 'egp_commons.pledge_mailing_list_' + country.lower()
        mailing_list = request.env.ref(mailing_list_xml_id).sudo()

        # Search for the contact with the given email
        contact = request.env['mailing.contact'].sudo().search([('email', '=', email)])

        # If the contact exists and is subscribed to the mailing list, remove it
        if contact and mailing_list in contact.list_ids:
            contact.list_ids = [(3, mailing_list.id)]

    @http.route('/api/pledge/unsubscribe', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    def unsubscribe(self, **post):
        unsubscription_token = post.get('token')
        email = post.get('email')
        if not email or not unsubscription_token:
            return self._create_response(*MESSAGES['FIELDS_REQUIRED'])

        pledge = request.env['egp.pledge.vote'].sudo().search([
            ('email', '=', email),
            ('unsubscription_token', '=', unsubscription_token)
        ],
            limit=1)
        if pledge:
            self.remove_person_from_mailing_list(pledge.email, pledge.country)
            pledge.sudo().unlink()
            return self._create_response(*MESSAGES['UNSUBSCRIBE_OK'])
        else:
            return self._create_response(*MESSAGES['INVALID_UNSUBSCRIBE_TOKEN'])
