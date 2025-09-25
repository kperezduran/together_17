import random
import string
import logging
import pytz
from datetime import timedelta
from odoo import api, fields, models, _

from ..controllers.pledge import PledgeController

_logger = logging.getLogger(__name__)

try:
    import vobject
except ImportError:
    _logger.warning("`vobject` Python module not found, iCal file generation disabled. Consider installing this module if you want to generate iCal files")
    vobject = None

# token expiry time to 1 day (1440 minutes)
TOKEN_EXPIRY_MINUTES = 1440
REFERRAL_CODE_LENGTH = 16


class EgpPledgeVote(models.Model):
    _name = 'egp.pledge.vote'
    _description = 'Pledge to Vote Model'
    _rec_name = 'email'

    state = fields.Selection([
        ('draft', "Draft"),
        ('verified', "Verified"),
        ('unsubscribe', "Unsubscribe")
    ], default='draft', string="Status")
    email = fields.Char(string='Email Address', required=True, index=True)
    country = fields.Char(string='Country Code', required=True)
    country_name = fields.Char(string='Country Name', store=True, compute='_compute_country_name')
    language = fields.Char(string='Language Code', required=True)
    active = fields.Boolean(string='Is Active', default=True)
    referral_code = fields.Char(string='Referral Code', default=lambda self: self._generate_referral_code(), index=True)
    parent_id = fields.Many2one('egp.pledge.vote', string='Sponsor')
    partner_id = fields.Many2one('res.partner', string='Together Member')
    verification_token = fields.Char(string='Verification Token', index=True)
    unsubscription_token = fields.Char(string='Unsubscription Token',
                                       default=lambda self: self._generate_unsubscription_token(), index=True)
    token_generated_at = fields.Datetime(string='Token Generated At')
    is_token_expired = fields.Boolean(string='Is Token Expired', compute='_check_token_expiry', store=True)
    consent_date = fields.Datetime(string='Consent Date')
    election_date = fields.Char(string='Election Date')
    election_start_date = fields.Datetime()
    election_end_date = fields.Datetime()

    # To identify manual imports
    is_manually_imported = fields.Boolean(string='Is Manually Imported', default=False)

    _sql_constraints = [
        ('email_uniq', 'unique(email)', 'Email address must be unique!'),
        ('referral_code_uniq', 'unique(referral_code)', 'Referral Code must be unique!')
    ]

    @api.model
    def create(self, vals):
        record = super(EgpPledgeVote, self).create(vals)
        if record.is_manually_imported:
            _logger.info("Manual import of pledge vote record with email: %s", record.email)
            record.write({'state': 'verified'})
            PledgeController.add_person_to_mailing_list(record.email, record)
            template = self.env.ref('egp_commons.mail_template_confirm_pledge_registration').sudo()
            if template:
                template.send_mail(record.id, force_send=True)
        return record


    def _get_ics_file(self):
        """ Returns iCalendar file for the pledge invitation.
            :returns a dict of .ics file content for each pledge
        """
        result = {}
        if not vobject:
            return result

        for pledge in self:
            cal = vobject.iCalendar()
            cal_pledge = cal.add('vevent')

            cal_pledge.add('created').value = fields.Datetime.now().replace(tzinfo=pytz.timezone('UTC'))
            cal_pledge.add('dtstart').value = fields.Datetime.from_string(pledge.election_start_date).replace(tzinfo=pytz.timezone('UTC'))
            cal_pledge.add('dtend').value = fields.Datetime.from_string(pledge.election_end_date).replace(tzinfo=pytz.timezone('UTC'))
            cal_pledge.add('summary').value = "European elections"

            result[pledge.id] = cal.serialize().encode('utf-8')
        return result

    @api.depends('country')
    def _compute_country_name(self):
        for record in self:
            if record.country:
                record.country_name = self.env['res.country'].search([('code', '=', record.country.upper())]).name
            else:
                record.country_name = False

    @api.onchange('country')
    def _onchange_country(self):
        if self.country:
            country_id = self.env['res.country'].search([('code', '=', self.country.upper())])
            self.election_date = country_id.election_date
            self.election_start_date = country_id.election_start_date
            self.election_end_date = country_id.election_end_date

    @api.depends('token_generated_at')
    def _check_token_expiry(self):
        current_time = fields.Datetime.now()
        for record in self:
            if record.token_generated_at:
                delta = current_time - record.token_generated_at
                record.is_token_expired = delta.total_seconds() > TOKEN_EXPIRY_MINUTES * 60
            else:
                record.is_token_expired = False

    def _generate_referral_code(self):
        letters_and_digits = string.ascii_letters + string.digits
        return ''.join(random.choice(letters_and_digits) for _ in range(REFERRAL_CODE_LENGTH))

    def _generate_unsubscription_token(self):
        letters_and_digits = string.ascii_letters + string.digits
        return ''.join(random.choice(letters_and_digits) for _ in range(REFERRAL_CODE_LENGTH))

    @api.model
    def cleanup_unvalidated_records(self):
        time_threshold = fields.Datetime.now() - timedelta(days=1)
        unvalidated_records = self.search([('state', '=', 'draft'), ('create_date', '<', time_threshold)])
        unvalidated_records.unlink()
