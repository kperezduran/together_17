# -*- coding: utf-8 -*-
import datetime
import json
import logging
import pytz
from odoo import fields, http, _
from odoo.addons.auth_signup.models.res_partner import random_token
from odoo.http import request, Response
from odoo.exceptions import UserError, ValidationError, MissingError
from odoo.addons.epdg_contact.models.partner import get_name
from urllib.parse import urlparse
from datetime import timedelta

_logger = logging.getLogger(__name__)

json_headers = {"Content-Type": "application/json"}

class ApiSignUpController(http.Controller):
    @http.route(
        ["/api/contact"],
        type="http",
        methods=["POST"],
        auth="public",
        website=True,
        csrf=False,
    )
    def post_contact(self):
        data = request.httprequest.args
        errors = {}
        
        required_keys = ["country", "first_name", "last_name", "email", "language"]
        if "company_id" in data:
            required_keys = ["first_name", "last_name", "email", "function", "organisation"]

        errors = set(required_keys) - set(
            {key for key, value in data.items() if len(value) > 0}
        )

        email = data.get("email")
        raise UserError(data)
        if email:
            data["email"] = email.lower().strip()  # Corrected trim() to strip()
        # check if user exist
        if "email" in data:

            cUser = (
                request.env["res.users"]
                .sudo()
                .search_count([("login", "=", data["email"])])
            )
            cPartner = (
                request.env["res.partner"]
                .sudo()
                .search_count([("email", "=", data["email"])])
            )
            if cUser > 0 or cPartner > 0:
                errors["email"] = "exit"

        if len(errors):
            return Response(
                json.dumps({"errors": {key: True for key in errors}}),
                headers=json_headers,
                status=500,
            )

        user_vals = {
            "login": data["email"],
            "name": get_name(data["first_name"], data["last_name"]),
            "first_name": data["first_name"],
            "last_name": data["last_name"],
            "email": data["email"],
            "groups_id": [4, 0, request.env.ref("base.group_portal").id],
        }

        token_expiration = datetime.datetime.now() + datetime.timedelta(minutes=15)
        token = random_token()

        partner_vals = {
                        "signup_token": token,
                        "signup_type": "signup",
                        "signup_expiration": token_expiration,
                        "consent": True,
                        'consent_start_date': fields.Date.today(),
                        }

        organisation = None
        email_domain = request.params["email"].split('@')[1]
        try:
            organisation = (
                request.env["res.partner"].sudo().search_read(
                    [
                        ("email", "like", "%@"+email_domain),
                        ("is_event_location", "!=", True),
                        ("company_type", "!=", "person"),
                        ("email", "like", email_domain),
                        ("website", "like", email_domain),
                    ],
                    fields=['id', 'company_id'],
                    limit=1
                )[0]
            )
            data['organisation'] = organisation['id']
            (data['company_id'], _) = organisation['company_id']
        except IndexError:
            try:
                organisation = (
                    request.env["res.partner"].sudo().search_read(
                        [
                            ("is_event_location", "!=", True),
                            ("company_type", "!=", "person"),
                            ("website", "like", email_domain),
                        ],
                        fields=['id', 'company_id'],
                        limit=1
                    )[0]
                )
                data['organisation'] = organisation['id']
                (data['company_id'], _) = organisation['company_id']
            except IndexError:
                pass

        if "company_id" in data:
            company = (
                    request.env["res.company"]
                    .sudo()
                    .search([("id", "=", data["company_id"])])[0]
                    or ""
            )
            parent = (
                    request.env["res.partner"]
                    .sudo()
                    .search([("id", "=", data["organisation"])])[0]
                    or ""
            )
            if "transparency_register_id" in data:
                parent.transparency_register_id = data["transparency_register_id"]
            if "expire_date" in data:
                expire_date_str = data['expire_date']
                expire_date = datetime.datetime.strptime(expire_date_str, '%Y-%m-%d %H:%M').date()
                parent.expire_date = expire_date + timedelta(days=1)
            user_vals["company_id"] = company.id
            user_vals["company_ids"] = [(4, company.id, 0)]
            partner_vals.update({
                "company_id": company.id,
                "parent_id": parent.id,
                "function": data.get("function", "")
            })
            if "phone" in data:
                partner_vals["phone"] = data["phone"]
            if "title" in data:
                partner_vals["title"] = int(data["title"])
            if "work_area_ids" in data:
                partner_vals["org_work_area_ids"] = [(4, int(data["work_area_ids"]), 0)]

            # Europe => force country to Belgium
            if company.name == 'Europe':
                country = request.env['res.country'].browse(20)
            else:
                country = (
                        request.env["res.country"]
                        .sudo()
                        .search([
                            ("company_id", "=", company.id),
                        ], limit=1)
                        or ""
                )

            region = None

            partner_vals.update({
                "country_id": country.id,
                "state_id":  region.id if region else None
            })
        else:
            country = (
                request.env["res.country"]
                .sudo()
                .search([("code", "ilike", data["country"])])[0]
                or ""
            )
            if data["country"] not in ["OT", "US"]:
                region = (
                    request.env["res.country.state"]
                    .sudo()
                    .search([("id", "=", data["region"])])[0]
                    or ""
                )
            elif data["country"] == "US":
                region = (
                        request.env["res.country.state"]
                        .sudo()
                        .search([("country_id", "=", country.id)])[0]
                        or None
                )
            else:
                region = None
            lang = (
                request.env["res.lang"]
                .sudo()
                .search(
                    [
                        ("code", "=", data["language"]),
                        ("active", "in", [False, True]),
                    ],
                    limit=1,
                )[0]
                or ""
            )

            user_vals["company_id"] = country.company_id.id
            user_vals["company_ids"] = [(4, country.company_id.id, 0)]

            user_vals["lang"] = lang.code
            partner_vals.update({
                "country_id": country.id,
                "state_id":  region.id if region else None
            })

        user = (
            request.env["res.users"]
            .sudo().with_context(from_create_user=False)
            .create(user_vals)
        )


        referral_token = request.httprequest.cookies.get('referral_token', None)

        if referral_token:
            referral_user = request.env["res.partner"].sudo().search([('referral_token', '=', referral_token)])

            if referral_user.exists():
                partner_vals["referent_id"] = referral_user.id

        user.partner_id.write(partner_vals)
        user.partner_id.send_validation_mail()

        # youth form
        if "youth_tag" in data:
            try:
                young_poi = request.env.ref('__export__.young_poi')
            except Exception as excp:
                _logger.warning("Failed to get '__export__.young_poi' this externalId does not exist in this system, setting it to system parameter youth_poi_external_id value.\n%s", str(excp))
                try:
                    young_poi = request.env.ref(request.env['ir.config_parameter'].sudo().get_param('youth_poi_external_id'))
                except Exception as excp:
                    _logger.warning("Failed to get '__export__.young_poi' this externalId does not exist in this system, setting it to youth poi to None\n%s", str(excp))
                    young_poi = None
            if young_poi:
                user.partner_id.sudo().write({"poi_ids": [(4, young_poi.id, 0)], })

            tag = None
            if data['youth_tag'] == 'educators':
                tag = request.env.ref('egp_website.educators_tag')
            elif data['youth_tag'] == 'citizens':
                tag = request.env.ref('egp_website.citizens_tag')
            elif data['youth_tag'] == 'ecyp':
                tag = request.env.ref('egp_website.ecyp_tag')

            if tag:
                user.partner_id.sudo().write({"category_id": [(4, tag.id, 0)], })

        if "work_area_ids" in data:
            user.partner_id.parent_id.write({
                "work_area_ids": [(4, int(data["work_area_ids"]), 0)]
            })

        return request.make_response(
            json.dumps({"user_token": user.signup_token}), json_headers
        )

    @http.route(
        ["/api/check_account"],
        type="http",
        methods=["POST"],
        auth="public",
        website=True,
        csrf=False,
    )
    def check_account(self):
        c_user = 0
        c_partner = 0

        email = request.params.get("email")

        if email:
            email = email.lower().strip()  # Corrected trim() to strip()

            # Check in res.users
            c_user = request.env["res.users"].sudo().search_count([("login", "=", email)])

            # Check in res.partner
            c_partner = request.env["res.partner"].sudo().search_count([("email", "=", email)])

        # Return the result
        return request.make_response(json.dumps({"exist": c_user > 0 or c_partner > 0}), json_headers)

    # @http.route(
    #   ["/api/check_account"],
    #   type="http",
    #   methods=["POST"],
    #   auth="public",
    #   website=True,
    #   csrf=False,
    # )
    # def check_account(self):
    #     c_user = 0
    #     c_partner = 0
    #     if "email" in request.params:
    #         c_user = (
    #             request.env["res.users"]
    #             .sudo()
    #             .search_count([("login", "=", request.params["email"].lower().trim() if request.params.get("email") else request.params["email"])])
    #         )
    #         c_partner = (
    #             request.env["res.partner"]
    #             .sudo()
    #             .search_count([("email", "=", request.params["email"].lower().trim() if request.params.get("email") else request.params["email"])])
    #         )
    #     return request.make_response(json.dumps({"exist": c_user > 0 or c_partner > 0}), json_headers)

    @http.route(
        ["/api/topics"],
        type="http",
        methods=["POST"],
        auth="public",
        website=False,
        csrf=False,
    )
    def set_topics(self):
        data = request.params
        topic_uid = data["topic_uid"].split(",") if len(data["topic_uid"]) else []
        volunteer = True if data.get("volunteer") else False
        try:
            partner = (
                request.env["res.partner"]
                .sudo()
                ._signup_retrieve_partner(data["user_token"], check_validity=True)
            )
        except UserError:
            return Response(
                json.dumps({"error": "Signup token '%s' is no longer valid" % data["user_token"]}),
                headers=json_headers,
                status=500,
            )

        if not partner:
            return Response(
                json.dumps({"error": "User Not found"}),
                headers=json_headers,
                status=500,
            )

        # @TODO re-validate
        # if len(topic_uid):
        #     topics_ids = request.env["epdg.poi"].browse(topic_uid)
        #     diff_list = [
        #         item for item in topic_uid if item not in topics_ids.exists().ids
        #     ]
        #     if len(diff_list) > 0:
        #         return Response(
        #             json.dumps(
        #                 {
        #                     "error": "Topics %s does not exist"
        #                     % (",".join(map(str, diff_list)))
        #                 }
        #             ),
        #             headers=json_headers,
        #             status=500,
        #         )

        topic_uid_int = list(map(int, topic_uid))

        partner.sudo().write(
            {
                "volunteering_pref": volunteer,
                "poi_ids": [(4, topic, 0) for topic in topic_uid_int],
            }
        )

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    @http.route(
        ["/api/referal"],
        type="http",
        methods=["POST"],
        auth="public",
        website=False,
        csrf=False,
    )
    def get_referal(self):
        data = request.params
        try:
            partner = (
                request.env["res.partner"]
                .sudo()
                ._signup_retrieve_partner(data["user_token"], check_validity=True)
            )
        except UserError:
            return Response(
                json.dumps({"error": "Signup token '%s' is no longer valid" % token}),
                headers=json_headers,
                status=500,
            )

        return Response(
            json.dumps({"referral_link": partner.referral_link}),
            headers=json_headers,
            status=200,
        )
