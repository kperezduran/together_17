from odoo import fields, http, _
from odoo.addons.mail.models.mail_message import Message
from odoo.http import request, Response
from odoo.exceptions import UserError, ValidationError, MissingError
import logging

_logger = logging.getLogger(__name__)
from odoo.addons.epdg_contact.models.partner import get_name
from odoo.addons.http_routing.models.ir_http import slug
from datetime import datetime, timedelta

import json

from odoo.tools import image_process

json_headers = {"Content-Type": "application/json"}


class ApiProfileController(http.Controller):

    # API 2.1
    @http.route(
        ["/api/profile/picture"],
        type="http",
        methods=["GET"],
        auth="user",
        website=False,
        csrf=False,
    )
    def get_profile_picture(self):
        picture = request.env.user.partner_id.image_1920 or False

        return Response(
            json.dumps({"picture": picture and picture.decode("utf-8")}),
            headers=json_headers,
            status=200,
        )

    # API 2.2
    @http.route(
        ["/api/profile/picture"],
        type="http",
        methods=["POST"],
        auth="user",
        website=False,
        csrf=False,
    )
    def put_profile_picture(self):
        data = request.params
        partner = request.env.user.partner_id

        if partner.exists():
            image_base64 = image_process(data.get("picture"), crop=False)
            partner.write({"image_1920": image_base64})

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/picture"],
        type="http",
        methods=["DELETE"],
        auth="user",
        website=False,
        csrf=False,
    )
    def delete_profile_picture(self):
        partner = request.env.user.partner_id
        partner.write({"image_1920": False})

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    # API 2.3
    @http.route(
        ["/api/profile"],
        type="http",
        methods=["GET"],
        auth="user",
        website=False,
        csrf=False,
    )
    def get_profile(self):
        lang = None
        try:
            cookie = request.httprequest.headers['Cookie'].split(';')
            lang = [c.split('=')[1] for c in cookie if c.find('frontend_lang=') > -1][0]
        except KeyError or ValueError:
            pass

        partner = request.env.user.partner_id
        company = False
        company_id = False

        organisation = False
        organisation_id = False
        is_organisation_editor = False
        is_mother_organization = False

        # Hide organisation for the moment
        if partner.company_id:
            company = partner.company_id.name
            company_id = partner.company_id.id

        if partner.parent_id:
            organisation = partner.parent_id.name
            organisation_id = partner.parent_id.id
            is_organisation_editor = partner.parent_id.email.split('@', 1)[1] == partner.email.split('@', 1)[1] if partner.parent_id.email else False # email domain must match
            is_mother_organization = partner.parent_id.company_type == 'mother_organization'
        return Response(
            json.dumps(
                {
                    "id": partner.id,
                    "organisation": organisation,
                    "organisation_id": organisation_id,
                    "is_mother_organization": is_mother_organization,
                    # "title": partner.title,
                    "function": partner.function if partner.function else '',
                    "company": company,
                    "company_id": company_id,
                    "is_organisation_editor": is_organisation_editor,
                    "geographic_expansion_ids": partner.parent_id.geographic_expansion_ids.mapped("id") if partner.parent_id else [],
                    "members_number": partner.parent_id.childs_count if partner.parent_id else 0,
                    "first_name": partner.first_name,
                    "last_name": partner.last_name,
                    "email": partner.email,
                    "language": partner.lang,
                    "country": partner.country_id.code,
                    "country_name": partner.country_id.with_context(lang=lang).name if lang is not None else partner.country_id.name,
                    "region": partner.state_id.id,
                    "region_name": partner.state_id.with_context(lang=lang).name if lang is not None else partner.state_id.name,
                    "topic_id": partner.poi_ids.mapped("id"),
                    "work_area_ids": partner.parent_id.work_area_ids.mapped("id") if partner.parent_id else [],
                    "badges": partner.badge_ids.mapped("id"),
                    "referral_link": partner.referral_link,
                    "volunteering_pref": partner.volunteering_pref,
                    "guest_number": partner.guest_number,
                    "transparency_register_id": partner.parent_id.transparency_register_id if partner.parent_id.company_type == "mother_organization" and partner.parent_id.transparency_register_id else None,
                    "expire_date": partner.parent_id.expire_date.strftime("%Y-%m-%d") if partner.parent_id.company_type == "mother_organization" and partner.parent_id.expire_date else None,
                }
            ),
            headers=json_headers,
            status=200,
        )

    def _add_field_if_exist(self, data, post_data, field_name):
        if field_name in post_data:
            data[field_name] = post_data[field_name]

    # API 2.4
    @http.route(
        ["/api/profile"],
        type="http",
        methods=["POST"],
        auth="user",
        website=False,
        csrf=False,
    )
    def post_profile(self):
        post_data = request.params
        partner = request.env.user.partner_id
        user = request.env.user
        data = {}

        if partner.parent_id.company_type == "mother_organization":
            if "transparency_register_id" in post_data and post_data['transparency_register_id'] != 'null':
                partner.parent_id.update({
                    "transparency_register_id": post_data['transparency_register_id'],
                })
            if "expire_date" in post_data and post_data['expire_date'] != 'null':
                expire_date_str = post_data['expire_date']
                expire_date = datetime.strptime(expire_date_str, '%Y-%m-%d').date()
                partner.parent_id.update({
                    "expire_date": expire_date + timedelta(days=1)
                })

            # I commented this one because when contact change any field in the form AND he enters is this condition
            # an email will be sent to all colleagues in the same org
            # if ("transparency_register_id" in post_data and partner.parent_id.transparency_register_id != post_data['transparency_register_id']) or \
            #         ("expire_date" in post_data and partner.parent_id.expire_date != post_data['expire_date']):
            #     for child in partner.parent_id.mapped('child_ids'):
            #         request.env.ref('epdg_contact.mail_thank_you').sudo().send_mail(child.id)

        # country
        country = (
                request.env["res.country"]
                .sudo()
                .search([("code", "ilike", post_data.get("country"))], limit=1)
                or ""
        )
        data["country_id"] = country.id
        if not partner.parent_id.company_type == 'mother_organization':
            if country.company_id.id not in user.company_ids.ids:
                user.sudo().update({
                    'company_ids': [(4, country.company_id.id, 0)]
                })
            request.env.user.company_id = country.company_id

        if post_data.get("country") not in ["OT", "US"]:
            region = (
                    request.env["res.country.state"]
                    .sudo()
                    .search([("id", "=", post_data.get("region"))], limit=1)
                    or ""
            )
        elif post_data.get("country") == "US":
            region = (
                    request.env["res.country.state"]
                    .sudo()
                    .search([("country_id", "=", country.id)])[0]
                    or None
            )
        else:
            region = None

        data["state_id"] = region.id if region else None

        # topics
        post_topics_ids = (
            post_data["topic_id"].split(",") if post_data["topic_id"] else []
        )
        data["poi_ids"] = [(4, int(topic), 0) for topic in post_topics_ids]

        post_work_area_ids = list(map(int, (
            post_data["work_area_ids"].split(",") if post_data["work_area_ids"] else []
        )))
        if len(post_work_area_ids) > 0 and partner.parent_id:
            partner.parent_id.update({
                "work_area_ids": [(5, 0)],
            })
            partner.parent_id.update({
                "work_area_ids": [(4, wa, 0) for wa in post_work_area_ids]
            })

        post_geog_exp_ids = list(map(int, (
            post_data["geographic_expansion_ids"].split(",") if post_data["geographic_expansion_ids"] else []
        )))
        if len(post_geog_exp_ids) > 0 and partner.parent_id:
            partner.parent_id.update({
                "geographic_expansion_ids": [(5, 0)],
            })
            partner.parent_id.update({
                "geographic_expansion_ids": [(4, geo, 0) for geo in post_geog_exp_ids]
            })

        if post_data["members_number"] and partner.parent_id:
            partner.parent_id.childs_count = int(post_data["members_number"])

        # organisation
        if "organisation_id" in post_data:
            parent = (
                    request.env["res.partner"]
                    .sudo()
                    .search([("id", "=", post_data["organisation_id"])])[0]
                    or ""
            )
            if parent.exists():
                data["parent_id"] = parent.id

        data["function"] = post_data["function"]

        # language
        lang = (
                request.env["res.lang"]
                .sudo()
                .search(
                    [
                        ("code", "=", post_data["language"]),
                        ("active", "in", [False, True]),
                    ],
                    limit=1,
                )
                or ""
        )
        data["lang"] = lang.code

        # basic fields
        data["name"] = get_name(post_data["first_name"], post_data["last_name"])
        self._add_field_if_exist(data, post_data, "first_name")
        self._add_field_if_exist(data, post_data, "last_name")
        self._add_field_if_exist(data, post_data, "email")

        data["volunteering_pref"] = True if post_data["volunteering_pref"] == "true" else False

        partner.write({
            "work_area_ids": [(5, 0)],
            "poi_ids": [(5, 0)]
        })
        partner.sudo().write(data)

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    # API 2.5
    @http.route(
        ["/api/profile/events"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
        csrf=True,
    )
    def get_events(self):
        partner = request.env.user.partner_id
        response = {}

        event_registration = (
            request.env["event.registration"]
                .sudo()
                .search([("partner_id", "child_of", partner.ids)])
        )

        for event in event_registration.event_id:
            response[event.id] = {
                "name": event.name,
                "is_online": event.is_online,
                "website": event.website_id.name,
                "organizer": event.organizer_id.name,
                "location": event.address_id.name,
                "company": event.company_id.name,
                "responsible": event.user_id.name,
                "date_begin": event.date_begin.isoformat(),
                "date_end": event.date_end.isoformat(),
                "date_tz": event.date_tz,
                "event_langs": event.event_lang_ids.name,
                "is_youth_event": event.is_youth_event,
                "event_tags": [
                    {"name": et.name, "color": et.color} for et in event.event_tags
                ],
                "featured_event": event.featured_event,
                "topic": event.topic_id.name,
                "category": event.event_type_id.name,
                "twitter_hashtag": event.twitter_hashtag,
                "seats_min": event.seats_min,
                "seats_availability": event.seats_availability,
            }

        return request.make_response(json.dumps(response), json_headers)

    def _delete_registration_if_exist(self, event_id, partener_id):
        event_registration = request.env['event.registration'].sudo().search(
            [('event_id', '=', event_id), ('partner_id', '=', partener_id)])

        if event_registration.exists():
            event_registration.unlink()

    # API 2.6
    @http.route(
        ["/api/profile/events/unregister/<int:event_id>"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def unsubscribe_event(self, event_id):
        partner = request.env.user.partner_id
        event_registration = request.env['event.registration'].sudo().search(
            [('event_id', '=', event_id), ('partner_id', '=', partner.id)])

        if event_registration.exists():
            partner.event_registration_tags = False
            event_registration.button_reg_cancel()

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    # API 2.7
    @http.route(
        ["/api/profile/events/register/<int:event_id>"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def register_event(self, event_id):
        partner = request.env.user.partner_id
        event = request.env['event.event'].sudo().search([('id', '=', event_id)])
        self._delete_registration_if_exist(event_id, partner.id)
        request.env["event.registration"].sudo().create(
            {"event_id": event_id, "partner_id": partner.id}
        )
        partner.event_registration_tags = event.event_registration_tags.ids
        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    # API 2.8
    @http.route(
        ["/api/profile/events/register_p/<int:event_id>"],
        type="http",
        methods=["POST"],
        auth="public",
        website=True,
        csrf=True,
    )
    def register_event_not_connected(self, event_id):
        data = request.params
        try:
            partner = (
                request.env["res.partner"]
                    .sudo()
                    ._signup_retrieve_partner(data["user_token"], check_validity=True)
            )
        except UserError:
            return Response(
                json.dumps(
                    {
                        "error": "Signup token '%s' is no longer valid"
                                 % data["user_token"]
                    }
                ),
                headers=json_headers,
                status=500,
            )

        if not partner:
            return Response(
                json.dumps({"error": "User Not found"}),
                headers=json_headers,
                status=500,
            )
        self._delete_registration_if_exist(event_id, partner.id)
        request.env["event.registration"].sudo().create(
            {"event_id": event_id, "partner_id": partner.id}
        )
        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    # GET IN TOUCH APIs
    @http.route(
        ["/api/profile/git/tickets"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
        csrf=True,
    )
    def get_tickets(self):
        partner = request.env.user.partner_id
        message = request.env["mail.message"]
        response = []

        tickets = (
            request.env["helpdesk.ticket"]
                .sudo()
                .search([("partner_id", "=", partner.id)], order="date_last_stage_update desc")
        )
        for ticket in tickets:
            messages = (
                message.sudo().search([
                    ("res_id", "=", ticket.id),
                    ("model", "=", "helpdesk.ticket"),
                    ("message_type", "=", "comment"),
                ], order="date desc")
            )
            _messages = []
            for m in messages:
                right_m = Message.message_format(m)
                picture = m.author_id.image_1920 or False
                if not right_m[0]['is_note']:
                    _messages.append(
                        {
                            "id": m.id,
                            "body": m.body,
                            "subject": m.subject,
                            "email_from": m.author_id.email if m.author_id == partner else m.email_from.split('<')[1].split('>')[0],
                            "author_id": m.author_id.id,
                            "author_name": m.author_id.name if m.author_id == partner else m.author_id.first_name,
                            "photo": (picture and picture.decode("utf-8")) if m.author_id == partner else False,
                            "date": m.date.isoformat(" ", "minutes"),
                        }
                    )
            response.append(
                {
                    "name": ticket.name,
                    "id": ticket.id,
                    "description": ticket.description,
                    "active": ticket.active,
                    "team_id": ticket.team_id.id,
                    "team_name": ticket.team_id.name,
                    "company_id": ticket.company_id.id,
                    "company_name": ticket.company_id.name,
                    "messages": _messages,
                }
            )

        return request.make_response(json.dumps(response), json_headers)

    @http.route(
        ["/api/profile/git/ticket/create"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def create_ticket(self):
        data = request.params
        partner = request.env.user.partner_id
        # compute company_id
        # insert into ir_model_data (res_id, name, module, model) values  (166, 'partnerships_team', '__export__', 'helpdesk.team');
        company_id = partner.company_id.id
        team = None
        if partner.parent_id:
            company_id = partner.parent_id.company_id.id
            if partner.parent_id.company_type == 'mother_organization':
                try:
                    team = request.env.ref('__export__.partnerships_team') or None
                except Exception as excp:
                    _logger.warning("Failed to get '__export__.partnerships_team' this externalId does not exist in this system, setting it to system parameter partnerships_team_external_id value.\n%s", str(excp))
                    try:
                        team = request.env.ref(request.env['ir.config_parameter'].sudo().get_param('partnerships_team_external_id'))
                    except Exception as excp:
                        _logger.warning("Failed to get system partnerships_team_external_id this externalId does not exist in this system, setting it to partnerships_team to None\n%s", str(excp))
                        team = None
                if team:
                    company_id = team.company_id.id

        if not team:
            team = (
                    request.env["helpdesk.team"]
                    .sudo()
                    .search([("company_id", "=", company_id)], limit=1)
                    or None
            )

        message = request.env["mail.message"].sudo().create(
            {
                "subject": data["subject"],
                "body": data["message"],
                "model": 'helpdesk.ticket',
                "record_name": data["subject"],
                "message_type": 'comment',
                "author_id": partner.id,
            }
        )

        ticket = request.env["helpdesk.ticket"].sudo().create(
            {
                "name": data["subject"],
                "description": "This ticket is from the \"Get in Touch\" form",
                "active": True,
                "team_id": team.id,
                "company_id": company_id,
                "partner_id": partner.id,
            }
        )

        message.write({"res_id": ticket.id})

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/git/ticket/update"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def update_ticket(self):
        data = request.params
        partner = request.env.user.partner_id
        ticket = (
                request.env["helpdesk.ticket"]
                .sudo()
                .search([("id", "=", data["ticket"])], limit=1)
                or None
        )

        request.env["mail.message"].sudo().create(
            {
                "body": data["message"],
                "model": 'helpdesk.ticket',
                "message_type": 'comment',
                "author_id": partner.id,
                "res_id": ticket.id,
            }
        )

        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/es/delete"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def es_delete_task(self):
        data = request.params
        task = request.env["project.task"].browse(int(data["taskId"]))
        task.sudo().unlink()
        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/es/save_pic"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def es_save_pic(self):
        data = request.params
        if "taskId" not in data:
            partner = request.env.user.partner_id
            organizer = partner.parent_id if partner.parent_id else partner
            project = self._get_partner_project_company(partner)
            stage = (
                    request.env["project.task.type"]
                    .sudo()
                    .search([
                        ("validation_state", "=", 'new'),
                        ("project_ids", "in", [project.id]),
                    ], limit=1)
                    or None
            )
            if project and stage:
                values = {
                    "name": 'temp',
                    "stage_id": stage.id,
                    "project_id": project.id,
                    "event_organizer_id": organizer.id,
                    "partner_id": partner.id,
                    "event_title": 'temp',
                    "active": False
                }
                task = request.env["project.task"].sudo().create(values)
                if task:
                    image_base64 = image_process(data.get("picture"), crop=False)
                    task.write({"event_picture": image_base64})
                    if request.env.user.has_group('epdg_contact.epdg_eplos'):
                        request.env.ref("epdg_contact.email_templ_task_eplo").sudo().send_mail(task.id)
                    else:
                        request.env.ref("epdg_contact.email_templ_task_europe").sudo().send_mail(task.id)
                return Response(json.dumps({"task_id": task.id}), headers=json_headers, status=200)
            else:
                return Response(json.dumps({"error": "No project OR stage, please configure stages and projects"}),
                                headers=json_headers, status=500)
        else:
            task = request.env["project.task"].browse(int(data["taskId"]))
            image_base64 = image_process(data.get("picture"), crop=False)
            task.sudo().write({"event_picture": image_base64})
            return Response(json.dumps({"task_id": task.id}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/es/save"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def es_save_form(self):
        data = request.params
        task = request.env["project.task"].browse(int(data["task_id"]))
        if task:
            languages = (
                data["languages"].split(",") if data["languages"] else []
            )
            topics = (
                data["topics"].split(",") if data["topics"] else []
            )
            values = {
                "name": data["title"],
                "event_organizer_name": data["organizer"],
                "event_title": data["title"],
                "event_is_online": True if data["is_online"] == 'true' else False,
                "event_subtitle": data["subtitle"],
                "event_start_date": data["start_date"],
                "event_end_date": data["end_date"],
                "event_website_url": data["website_url"],
                "event_lang_ids": languages,
                "event_topic_ids": topics,
                "event_desc": data["description"],
                "event_nb_attendee": data["nb_attendee"],
                "event_street": data["street"],
                "event_region_id": data["area"],
                "event_country_id": data["country"],
                "event_image_copyright": data["image_copyright"],
                "event_text_copyright": data["text_copyright"],
                "publish_consent": True,
                "active": True,
            }

            if "event_id" in data:
                values["event_old_id"] = data["event_id"]
                event = request.env["event.event"].browse(int(data["event_id"]))
                event.sudo().write({
                    "active": False,
                    "is_published": False,
                })
                t = (
                    request.env["project.task"]
                    .sudo()
                    .search([
                        ("event_id", "=", int(data["event_id"])),
                    ], limit=1)
                    or None
                )
                if t:
                    t.unlink()

            task.sudo().write(values)
            return Response(json.dumps({"error": False}), headers=json_headers, status=200)
        else:
            return Response(json.dumps({"error": "No TASK, please configure stages and projects"}),
                            headers=json_headers, status=500)

    @http.route(
        ["/api/profile/es/tasks"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
    )
    def get_my_es_tasks(self):
        partner = request.env.user.partner_id
        organizer = partner.parent_id if partner.parent_id else partner
        tasks = request.env["project.task"].sudo().search([
            "|",
            ("event_organizer_id", "in", [organizer.id, partner.id]),
            ("partner_id", "=", partner.id),
        ], order="create_date desc")

        response = []
        for task in tasks:
            if task.event_suggestion:
                response.append({
                    "task_id": task.id,
                    "stage_id": task.stage_id.id,
                    "validation_state": task.stage_id.validation_state,
                    "project_id": task.project_id.id,
                    "event_organizer_name": task.event_organizer_id.name,
                    "can_edit": True if organizer.id == task.event_organizer_id.id else False,
                    "partner_id": task.partner_id.id,
                    "partner_name": task.partner_id.name,
                    "title": task.event_title,
                    "is_online": task.event_is_online,
                    "subtitle": task.event_subtitle,
                    "start_date": task.event_start_date.isoformat(),
                    "end_date": task.event_end_date.isoformat(),
                    "website_url": task.event_website_url,
                    "image_copyright": task.event_image_copyright,
                    "text_copyright": task.event_text_copyright,
                    "nb_attendee": task.event_nb_attendee,
                    "street": task.event_street,
                    "description": task.event_desc,
                    "area": task.event_region_id.id,
                    "event_id": task.event_id.id if task.id else None,
                    "link": slug(task.event_id) if task.event_id else None,
                    "country_name": task.event_country_id.name,
                    "topics": task.event_topic_ids.mapped("id"),
                    "languages": task.event_lang_ids.mapped("id"),
                    "country": task.event_country_id.code,
                    "picture": task.event_picture and task.event_picture.decode("utf-8"),
                })
        return Response(json.dumps(response), headers=json_headers, status=200)

    def _get_partner_project_company(sel, partner):
        project = None
        company = partner.company_id
        if partner.parent_id:
            company = partner.parent_id.company_id

        if company:
            project = (
                    request.env["project.project"]
                    .sudo()
                    .search([
                        ("event_suggestion", "=", True),
                        ("company_id", "=", company.id),
                    ], limit=1)
                    or None
            )
            if not project:
                project = request.env["project.project"].sudo().create(
                    {
                        "name": 'Event suggestion - ' + company.name,
                        "event_suggestion": True,
                        "company_id": company.id
                    }
                )

        return project

    @http.route(
        ["/api/profile/dc/documents/delete/<string:token>"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
    )
    def delete_document(self, token):
        partner = request.env.user.partner_id
        document = (
                    request.env["documents.document"]
                    .sudo()
                    .search([
                        ("token", "=", token),
                        ("partner_id", "=", partner.id),
                        ], limit=1) or None
            )
        if document:
            document.unlink()
       
        return Response(json.dumps({'ok': 'ok'}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/dc/documents"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
    )
    def get_my_documents(self):
        partner = request.env.user.partner_id
        organizer = partner.parent_id if partner.parent_id else partner
        documents = request.env["documents.document"].sudo().search([
            ("partner_id", "in", [organizer.id, partner.id]),
        ], order="create_date desc")

        response = []
        for document in documents:
            status = "validated"
            if document.folder_id.rejected :
                status = "rejected"
            elif document.folder_id.to_approve or not document.is_publish :
                status = "in_review"
            response.append({
                    "name": document.name,
                    "format": document.type_text.name,
                    "url": document.url,
                    "token": document.token,
                    "slug": slug(document),
                    "image_thumbnail": document.image_thumbnail,
                    #"folder_to_approuve": document.folder_id.to_approve,
                    #"folder_rejected": document.folder_id.rejected,
                    "status": status,
                })
                
        return Response(json.dumps(response), headers=json_headers, status=200)

    @http.route(
        ["/api/is_volunteer"],
        type="http",
        methods=["GET"],
        auth="user",
        website=False,
        csrf=False,
    )
    def is_volunteer(self):
        partner = request.env.user.partner_id
        response = {"is_volunteer": partner.volunteering_pref}
        return Response(json.dumps(response), headers=json_headers, status=200)

    @http.route(
        ["/api/toggle_volunteer"],
        type="http",
        methods=["POST"],
        auth="user",
        website=False,
        csrf=False,
    )
    def toggle_volunteer(self):
        partner = request.env.user.partner_id
        volunteer = partner.volunteering_pref
        partner.write({"volunteering_pref": not volunteer})
        response = {"is_volunteer": partner.volunteering_pref}
        return Response(json.dumps(response), headers=json_headers, status=200)