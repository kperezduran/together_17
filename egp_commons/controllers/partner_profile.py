from math import ceil

from odoo import fields, http, _
from odoo.http import request, Response
from odoo.addons.http_routing.models.ir_http import slug
from odoo.tools import image_process
from datetime import datetime
import random

import json

json_headers = {"Content-Type": "application/json"}


class ApiPartnerProfileController(http.Controller):

    @http.route(
        ["/api/profile/pp/save_pic"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def pp_save_pic(self):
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
                    "partner_profile_organisation_id": organizer.id,
                    "partner_id": partner.id,
                    "partner_profile_name": 'temp',
                    "active": False
                }
                task = request.env["project.task"].sudo().create(values)
                if task:
                    image_base64 = image_process(data.get("picture"), crop=False)
                    task.write({"partner_profile_picture": image_base64})
                    if request.env.user.has_group('epdg_contact.epdg_eplos'):
                        request.env.ref("epdg_contact.email_templ_task_profile_eplo").sudo().send_mail(task.id)
                    else:
                        request.env.ref("epdg_contact.email_templ_task_profile_europe").sudo().send_mail(task.id)
                return Response(json.dumps({"task_id": task.id}), headers=json_headers, status=200)
            else:
                return Response(json.dumps({"error": "No project OR stage, please configure stages and projects"}),
                                headers=json_headers, status=500)
        else:
            task = request.env["project.task"].browse(int(data["taskId"]))
            image_base64 = image_process(data.get("picture"), crop=False)
            task.sudo().write({"partner_profile_picture": image_base64})
            return Response(json.dumps({"task_id": task.id}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/pp/save_pic/campaign"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def pp_save_pic_campaign(self):
        data = request.params
        task = request.env["project.task"].browse(int(data["taskId"]))
        image_base64 = image_process(data.get("picture"), crop=False)
        task.sudo().write({"partner_profile_campaign_picture": image_base64})
        return Response(json.dumps({"task_id": task.id}), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/pp/save"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def pp_save_form(self):
        data = request.params
        task = request.env["project.task"].browse(int(data["task_id"]))
        if task:
            social_medias = (
                data["social"].split(",") if data["social"] else []
            )
            social_media_ids = []
            for sm in social_medias:
                s = request.env["epdg.partner.profile.social.media"].sudo().create(
                    {
                        "name": sm.split('[URL]')[0],
                        "link": sm.split('[URL]')[1],
                    }
                )
                social_media_ids.append(s.id)
            values = {
                "language_id": data["language_id"],
                "name": data["title"],
                "partner_profile_name": data["title"],
                "partner_profile_link": data["link"],
                "partner_profile_description": data["description"],
                "partner_profile_image_copyright": data["image_copyright"],
                "partner_profile_text_copyright": data["text_copyright"],
                "partner_profile_social_media_ids": social_media_ids,
                "active": True,
            }

            if "campaign" in data and data["campaign"] == "true":
                values.update(
                    {
                        "partner_profile_campaign_name": data["campaign_title"],
                        "partner_profile_campaign_link": data["campaign_link"],
                        "partner_profile_campaign_description": data["campaign_description"],
                        "partner_profile_campaign_image_copyright": data["campaign_image_copyright"],
                        "partner_profile_campaign_text_copyright": data["campaign_text_copyright"],
                    }
                )

            if "partner_profile_id" in data and data["partner_profile_id"] != 'false':
                try:
                    partner_profile = request.env["epdg.partner.profile"].browse(int(data["partner_profile_id"]))
                    t = (
                            request.env["project.task"]
                            .sudo()
                            .search([
                                ("partner_profile_id", "=", int(data["partner_profile_id"])),
                            ], limit=1)
                            or None
                    )
                    if t:
                        t.sudo().unlink()
                    partner_profile.sudo().unlink()
                except ValueError:
                    pass

            task.sudo().write(values)
            return Response(json.dumps({"error": False}), headers=json_headers, status=200)
        else:
            return Response(json.dumps({"error": "No TASK, please configure stages and projects"}),
                            headers=json_headers, status=500)

    @http.route(
        ["/api/profile/pp/tasks"],
        type="http",
        methods=["GET"],
        auth="user",
        website=True,
    )
    def get_my_pp_tasks(self):
        partner = request.env.user.partner_id
        organizer = partner.parent_id if partner.parent_id else partner
        tasks = request.env["project.task"].sudo().search([
            "|",
            ("event_organizer_id", "in", [organizer.id, partner.id]),
            ("partner_id", "=", partner.id),
        ], order="create_date desc")

        response = []
        for task in tasks:
            if task.partner_profile:
                t = {
                    "task_id": task.id,
                    "stage_id": task.stage_id.id,
                    "validation_state": task.stage_id.validation_state,
                    "partner_profile_id": task.partner_profile_id.id,
                    "project_id": task.project_id.id,
                    "partner_id": task.partner_id.id,
                    "language": task.language_id.name,
                    "language_id": task.language_id.id,
                    "partner_name": task.partner_id.name,
                    "title": task.partner_profile_name,
                    "image_copyright": task.partner_profile_image_copyright,
                    "text_copyright": task.partner_profile_text_copyright,
                    "description": task.partner_profile_description,
                    "link": task.partner_profile_link,
                    "picture": task.partner_profile_picture and task.partner_profile_picture.decode("utf-8"),
                    # "campaign": True if task.partner_profile_campaign_name else False,
                    "campaign_title": task.partner_profile_campaign_name,
                    "campaign_image_copyright": task.partner_profile_campaign_image_copyright,
                    "campaign_text_copyright": task.partner_profile_campaign_text_copyright,
                    "campaign_description": task.partner_profile_campaign_description,
                    "campaign_link": task.partner_profile_campaign_link,
                    "campaign_picture": task.partner_profile_campaign_picture and task.partner_profile_campaign_picture.decode(
                        "utf-8"),
                    "social_medias": [],
                }
                for s in task.partner_profile_social_media_ids:
                    t["social_medias"].append({
                        "name": s.name,
                        "url": s.link
                    })
                response.append(t)

        return Response(json.dumps(response), headers=json_headers, status=200)

    @http.route(
        ["/api/profile/pp/delete"],
        type="http",
        methods=["POST"],
        auth="user",
        website=True,
        csrf=True,
    )
    def pp_delete_task(self):
        data = request.params
        task = request.env["project.task"].browse(int(data["task_id"]))
        if task:
            if task.sudo().partner_profile_id:
                task.sudo().partner_profile_id.sudo().unlink()
            task.sudo().unlink()
        return Response(json.dumps({"error": False}), headers=json_headers, status=200)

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
                        ("partner_profile", "=", True),
                        ("company_id", "=", company.id),
                    ], limit=1)
                    or None
            )
            if not project:
                project = request.env["project.project"].sudo().create(
                    {
                        "name": 'Partner Profiles - ' + company.name,
                        "partner_profile": True,
                        "company_id": company.id
                    }
                )

        return project

    @http.route(
        ["/api/partners", "/api/partners/page/<int:page>"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_partners(self, page=1, **kw):
        data = request.params
        basic_data = data.get('basicData')  # true to send data for frontend side sorting
        page_elements = 6 if not basic_data else 100000  # number of partners per page
        sorted_ids = data['sorted_ids'].split(',') if 'sorted_ids' in data else []
        if sorted_ids == ['']:
            sorted_ids = []

        partner_profile = request.env['epdg.partner.profile']
        domain_search = [('partner_id.company_type', '=',
                          'mother_organization' if data['orgType'] == 'transnational' else 'company')]
        if data['orgType'] == 'local':
            if data['language']:
                domain_search.append(('language_id', '=', int(data['language'])))
            if data['company']:
                domain_search.append(('partner_id.company_id', '=', int(data['company'])))
        if data['workArea']:
            domain_search.append(('partner_id.work_area_ids', 'in', [int(data['workArea'])]))

        if 'text' in data and len(data['text']) > 0:
            domain_search.append(('name', 'ilike', data['text']))

        partner_count = len(sorted_ids) if len(sorted_ids) > 0 else partner_profile.sudo().search_count(domain_search)

        pages_total = ceil(partner_count/page_elements)
        page = pages_total if page > pages_total else page
        offset = page_elements * (page - 1) if page > 0 else 0

        response = []

        partners = []
        if basic_data:
            if data['sort'] == 'RAND':
                partners = partner_profile.sudo().search(domain_search, order='id asc', limit=page_elements, offset=offset)
                random.shuffle(partners.ids)
            else:
                partners = partner_profile.sudo().search(domain_search, order="name %s" % data['sort'], limit=page_elements, offset=offset)
        else:
            if len(sorted_ids) > 0:
                for page_id in sorted_ids[offset:offset+page_elements]:
                    partners.append(partner_profile.sudo().search([('id', '=', int(page_id))]))
            else:
                partners = partner_profile.sudo().search(domain_search, order="name %s" % data['sort'], limit=page_elements, offset=offset)


        today = datetime.today()

        def sd(date):
            return fields.Datetime.to_string(date)

        for partner in partners:
            events = request.env['event.event'].sudo().search([
                ('is_published', '=', True),
                ('organizer_id', '=', partner.partner_id.id),
                ("date_end", ">", sd(today))
            ])
            if basic_data:
                values = {
                    "id": partner.id,
                    "language": partner.language_id.code.split('_')[0] if partner.language_id.code else None,
                    "name": partner.name,
                    "partner_id": partner.partner_id.id,
                    "description": partner.description,
                    "link": partner.link,
                    "picture": None,
                    "campaign_picture": None,
                    "campaign_name": partner.campaign_name,
                    "campaign_description": partner.campaign_description,
                    "campaign_link": partner.campaign_link,
                    "image_copyright": partner.image_copyright,
                    "text_copyright": partner.text_copyright,
                    "campaign_image_copyright": partner.campaign_image_copyright,
                    "campaign_text_copyright": partner.campaign_text_copyright,
                    "social_medias": [],
                    "events": [],
                    "badges": [],
                }
                for s in partner.social_media_ids:
                    values["social_medias"].append({
                        "name": s.name,
                        "url": s.link
                    })
                for e in events:
                    values["events"].append({
                        "name": e.name,
                        "url": '/event/'+slug(e)+'/'
                    })
                for b in partner.partner_id.badge_ids:
                    image = image_process(b.image and b.image.decode("utf-8"), size=(0, 0), crop=False)
                    values["badges"].append({
                        "name": b.name,
                        "image": image
                    })
                response.append(values)
            else:
                picture = image_process(partner.picture and partner.picture.decode("utf-8"), size=(0, 0), crop=False)
                campaign_picture = image_process(partner.campaign_picture and partner.campaign_picture.decode("utf-8"),
                                                 size=(0, 0), crop=False)
                values = {
                    "id": partner.id,
                    "language": partner.language_id.code.split('_')[0] if partner.language_id.code else None,
                    "name": partner.name,
                    "partner_id": partner.partner_id.id,
                    "description": partner.description,
                    "link": partner.link,
                    "picture": picture,
                    "campaign_picture": campaign_picture,
                    "campaign_name": partner.campaign_name,
                    "campaign_description": partner.campaign_description,
                    "campaign_link": partner.campaign_link,
                    "image_copyright": partner.image_copyright,
                    "text_copyright": partner.text_copyright,
                    "campaign_image_copyright": partner.campaign_image_copyright,
                    "campaign_text_copyright": partner.campaign_text_copyright,
                    "social_medias": [],
                    "events": [],
                    "badges": [],
                }
                for s in partner.social_media_ids:
                    values["social_medias"].append({
                        "name": s.name,
                        "url": s.link
                    })
                for e in events:
                    values["events"].append({
                        "name": e.name,
                        "url": '/event/' + slug(e) + '/'
                    })
                for b in partner.partner_id.badge_ids:
                    image = image_process(b.image and b.image.decode("utf-8"), size=(0, 0), crop=False)
                    values["badges"].append({
                        "name": b.name,
                        "image": image
                    })
                response.append(values)
        response.append({
            "partner_count": partner_count,
            "pages_total": pages_total,
            "current_page": page
        })
        return request.make_response(
            json.dumps(response), json_headers
        )
