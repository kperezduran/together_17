# -*- coding: utf-8 -*-
import odoo
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo import fields, http, _, tools
from odoo.http import request, Response
import json
from odoo.tools import image_process
import base64
from odoo.modules import get_module_path, get_resource_path

from odoo.addons.http_routing.models.ir_http import slug

json_headers = {"Content-Type": "application/json"}


class ApiConfigController(http.Controller):
    @http.route(
        ["/api/languages"], type="http", methods=["GET"], auth="public", website=False
    )
    def get_languages(self):
        # European languages order Protocol (ouais !)
        # 'bg_BG', 'es_ES', 'cs_CZ', 'da_DK', 'de_DE', 'et_EE', 'el_GR',
        # 'en_GB', 'fr_FR', 'ga_GA', 'hr_HR', 'it_IT', 'lv_LV', 'lt_LT', 'hu_HU', 'mt_MT',
        # 'nl_NL', 'pl_PL', 'pt_PT', 'ro_RO', 'sk_SK', 'sl_SI', 'fi_FI', 'sv_SE'
        cr = request.env.cr
        cr.execute("""
                    SELECT id, name, code, url_code FROM res_lang WHERE active=True and id != 1 and iso_code != 'ot'
                        ORDER BY
                      CASE
                        WHEN code='bg_BG' THEN 1
                        WHEN code='es_ES' THEN 2
                        WHEN code='cs_CZ' THEN 3
                        WHEN code='da_DK' THEN 4
                        WHEN code='de_DE' THEN 5
                        WHEN code='et_EE' THEN 6
                        WHEN code='el_GR' THEN 7
                        WHEN code='en_GB' THEN 8
                        WHEN code='fr_FR' THEN 9
                        WHEN code='ga'    THEN 10
                        WHEN code='hr_HR' THEN 11
                        WHEN code='it_IT' THEN 12
                        WHEN code='lv_LV' THEN 13
                        WHEN code='lt_LT' THEN 14
                        WHEN code='hu_HU' THEN 15
                        WHEN code='mt_MT' THEN 16
                        WHEN code='nl_NL' THEN 17
                        WHEN code='pl_PL' THEN 18
                        WHEN code='pt_PT' THEN 19
                        WHEN code='ro_RO' THEN 20
                        WHEN code='sk_SK' THEN 21
                        WHEN code='sl_SI' THEN 22
                        WHEN code='fi_FI' THEN 23
                        WHEN code='sv_SE' THEN 24
                        WHEN code='sh_SH' THEN 25
                        ELSE 26
                      END,name
                """)

        response = []
        for language in cr.dictfetchall():
            response.append({"id": language['id'], "name": language['name'].split(' (')[0].split('/').pop(),
                             "code": language['code'], "url_code": language['url_code']})

        return request.make_response(json.dumps(response), json_headers)

    @http.route(
        ["/api/countries"], type="http", methods=["GET"], auth="public", website=False
    )
    def get_countries(self):
        eu_countries = request.env.ref("base.europe").country_ids
        countries = request.env["res.country"].sudo().search(
            [("id", "in", eu_countries.ids)], order="name asc"
        )

        response = []
        for country in countries:
            response.append({"id": country.id, "name": country.name.split(' (')[0], "code": country.code,
                             "company_id": country.company_id.id, "company_email": country.company_id.email})

        countries_order = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT",
                           "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE", "GB", "US", "OT"]

        response = sorted(response, key=lambda x: countries_order.index(x['code']))

        return request.make_response(json.dumps(response), json_headers)

    # @http.route(
    #     ["/api/regions"], type="http", methods=["GET"], auth="public", website=False
    # )
    # def get_regions(self):
    #     eu_countries = request.env.ref("base.europe").country_ids
    #     states = request.env["res.country.state"].search(
    #         [("country_id", "in", eu_countries.ids)], order="code,name desc"
    #     )
    #
    #     response = {}
    #     for state in states:
    #         if state.country_id.code not in response:
    #             response[state.country_id.code] = [{"id": state.id, "name": state.name}]
    #         else:
    #             response[state.country_id.code].append(
    #                 {"id": state.id, "name": state.name}
    #             )
    #
    #     return request.make_response(json.dumps(response), json_headers)
    from odoo import http
    from odoo.http import request

    class RegionAPI(http.Controller):

        @http.route('/api/regions', type='http', methods=['GET'], auth='public', csrf=False, website=False)
        def get_regions(self, **kwargs):
            """
            Returns mapping { ISO2: [ {id, name}, ... ] }.
            Optional query param:
              - extra=US,NO  -> include additional country codes
            """
            # Base set: Europe group
            europe = request.env.ref('base.europe', raise_if_not_found=False)
            if not europe:
                return request.make_json_response({}, status=404)

            country_ids = set(europe.sudo().country_ids.ids)

            # Optional extras by ISO code
            extra_raw = (kwargs.get('extra') or '').strip()
            if extra_raw:
                extra_codes = [c.strip().upper() for c in extra_raw.split(',') if c.strip()]
                if extra_codes:
                    extras = request.env['res.country'].sudo().search([('code', 'in', extra_codes)])
                    country_ids.update(extras.ids)

            if not country_ids:
                return request.make_json_response({})

            # ---- RAW SQL (compatible with VARCHAR name columns) ----
            # We deliberately avoid any JSONB '->>' operator here.
            cr = request.env.cr
            query = """
                    SELECT s.id, s.name, c.code
                    FROM res_country_state s
                             JOIN res_country c ON s.country_id = c.id
                    WHERE s.country_id = ANY (%s)
                    ORDER BY c.code, s.name \
                    """
            cr.execute(query, (list(country_ids),))
            rows = cr.fetchall()  # [(id, name, code), ...]

            # Build response: { 'BE': [{'id':..., 'name':...}, ...], ... }
            result = {}
            for sid, sname, ccode in rows:
                code = (ccode or '').upper()
                result.setdefault(code, []).append({'id': sid, 'name': sname or ''})

            return request.make_json_response(result)

    @http.route(
        ["/api/areas"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_areas(self):
        response = request.env["epdg.work.area"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/document_types"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_document_types(self):
        response = request.env["documents.document_type_label"].sudo().search_read([('hide_on_public_form', '=', False)], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/geoexp"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_geoexp(self):
        response = request.env["geographic.expansion"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/topics"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_topics(self):
        response = request.env["epdg.poi"].sudo().search_read([('published', '=', 'True')], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/event_topics"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_event_topics(self):
        response = request.env["epdg.event.topic"].sudo().search_read([('published', '=', 'True')], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/is_organisation"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_is_organisation(self):
        partner = request.env.user.partner_id
        organisation = partner.parent_id if partner.parent_id else False
        vals = {
            "is_organisation": True if organisation else False,
            "name": organisation.name if organisation else partner.first_name,
        }
        return request.make_response(
            json.dumps(vals), json_headers
        )

    @http.route(
        ["/api/titles"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_titles(self):
        response = request.env["res.partner.title"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/badges"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_badges(self):
        response = request.env["engagement.badge"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/badge/image/<badge_id>"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def badge_image(self, badge_id, **kwargs):
        return self._content_image(xmlid=None, model='engagement.badge', id=badge_id, field='image',
                                   filename_field='name', unique=None, filename=None, mimetype=None,
                                   download=None, width=0, height=0, crop=False,
                                   quality=int(kwargs.get('quality', 0)), access_token=None)

    @http.route(
        ["/api/organisations/<country_id>"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_organisation(self, country_id, **kw):
        cr = request.env.cr
        query = """
                SELECT id, name
                FROM res_partner
                WHERE company_id = %s AND company_type != 'person' 
                AND is_event_location IS NOT TRUE
                AND active IS TRUE
            """
        cr.execute(query, (country_id,))
        response = cr.fetchall()
        return request.make_response(
            json.dumps({d[0]: d[1] for d in response}), json_headers
        )

    @http.route(
        ["/api/organisations/<country_id>/europe"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_organisation_and_europe(self, country_id, **kw):
        cr = request.env.cr
        query = """
                    SELECT id, name
                    FROM res_partner
                    WHERE is_event_location IS NOT TRUE
                    AND active IS TRUE
                    AND (
                        (company_id = %s AND company_type != 'person') OR company_type = 'mother_organization'
                    ) 
                """
        cr.execute(query, (country_id,))
        response = cr.fetchall()
        return request.make_response(
            json.dumps({d[0]: d[1] for d in response}), json_headers
        )

    def placeholder(self, image='placeholder.png'):
        with tools.file_open(get_resource_path('web', 'static/src/img', image), 'rb') as fd:
            return fd.read()

    def _content_image(self, xmlid=None, model='ir.attachment', id=None, field='datas',
                       filename_field='name', unique=None, filename=None, mimetype=None,
                       download=None, width=0, height=0, crop=False, quality=0, access_token=None,
                       placeholder='placeholder.png', **kwargs):
        status, headers, image_base64 = request.env['ir.http'].sudo().binary_content(
            xmlid=xmlid, model=model, id=id, field=field, unique=unique, filename=filename,
            filename_field=filename_field, download=download, mimetype=mimetype,
            default_mimetype='image/png', access_token=access_token)
        if status in [301, 304] or (status != 200 and download):
            return request.env['ir.http']._response_by_status(status, headers, image_base64)
        if not image_base64:
            # Since we set a placeholder for any missing image, the status must be 200. In case one
            # wants to configure a specific 404 page (e.g. though nginx), a 404 status will cause
            # troubles.
            status = 200
            image_base64 = base64.b64encode(self.placeholder(image=placeholder))
            if not (width or height):
                width, height = odoo.tools.image_guess_size_from_field_name(field)

        image_base64 = image_process(image_base64, size=(int(width), int(height)), crop=crop, quality=int(quality))

        content = base64.b64decode(image_base64)
        headers = http.set_safe_image_headers(headers, content)
        response = request.make_response(content, headers)
        response.status_code = status
        return response

    # download centre APIs

    @http.route(
        ["/api/dc_types"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_types(self, **kwargs):
        response = request.env["documents.document_type_label"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/dc_folders"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_folders(self, **kwargs):
        folders = request.env["documents.folder"].sudo().search([
            ('private', '=', False),
            ('to_approve', '=', False),
            ('rejected', '=', False),
        ])
        response = []
        for folder in folders:
            if not folder.to_approve and (not folder.parent_folder_id or not folder.parent_folder_id.to_approve):
                response.append(folder)

        return request.make_response(
            json.dumps({d.id: d.name for d in response}), json_headers
        )

    @http.route(
        ["/api/dc_hide_suggested_documents"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_hide_sg_documents(self, **kwargs):
        dc_hide_suggested_documents = request.env['ir.config_parameter'].sudo().get_param('dc_hide_suggested_documents')
        response = {'hide': dc_hide_suggested_documents}
        return request.make_response(
            json.dumps(response), json_headers
        )

    @http.route(
        ["/api/dc_tags"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_tags(self, **kwargs):
        response = request.env["documents.tag"].sudo().search_read([], ["id", "name"])
        return request.make_response(
            json.dumps({d.get("id"): d.get("name") for d in response}), json_headers
        )

    @http.route(
        ["/api/dc_languages"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_languages(self, **kwargs):
        cr = request.env.cr
        cr.execute(
            """
            SELECT DISTINCT A.id 
            FROM res_lang A, documents_document B 
            WHERE A.id = B.language_id AND B.active = True AND B.is_publish = True
            """)
        response = []
        for language in cr.dictfetchall():
            response.append(language['id'])
        return request.make_response(json.dumps(response), json_headers)

    @http.route(
        ["/api/dc_dates"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_tags(self, **kwargs):
        response = self.getDates()
        return request.make_response(json.dumps(response), json_headers)

    def getDates(self):
        def sdn(date):
            return fields.Datetime.to_string(date.replace(hour=23, minute=59, second=59))

        def sd(date):
            return fields.Datetime.to_string(date.replace(hour=00, minute=00, second=00))

        today = datetime.today()

        return [
            ['today', _('Today'), [
                ("publish_date", ">=", sd(today)),
                ("publish_date", "<=", sdn(today))],
             0],
            ['week', _('This Week'), [
                ("publish_date", ">=", sd(today + relativedelta(days=-today.weekday()))),
                ("publish_date", "<", sdn(today + relativedelta(days=6 - today.weekday())))],
             0],
            ['month', _('This month'), [
                ("publish_date", ">=", sd(today.replace(day=1))),
                ("publish_date", "<", (today.replace(day=1) + relativedelta(months=1)).strftime('%Y-%m-%d 00:00:00'))],
             0],
            ['year', _('This year'), [
                ("publish_date", "<=", today.strftime('%Y-12-31 23:59:59')),
                ("publish_date", ">=", today.strftime('%Y-01-01 00:00:00'))
            ],
             0],
        ]

    @http.route(
        ["/api/dc_documents", "/api/dc_documents/page/<int:page>"],
        type="http",
        auth="public",
        website=True,
        csrf=False,
    )
    def dc_documents(self, page=1, **searches):
        domain_search = {
            'is_publish': [('is_publish', '=', True)],
            'folder_id.': [('folder_id.private', '=', False)],
        }
        searches.setdefault('campaign', None)
        searches.setdefault('type', None)
        searches.setdefault('language', None)
        searches.setdefault('date', None)
        searches.setdefault('topic', None)
        searches.setdefault('origins', None)

        dates = self.getDates()

        if searches["date"] and searches["date"] != 'all':
            _date = searches["date"]
            for date in dates:
                if _date == date[0]:
                    domain_search['date'] = date[2]

        if searches["campaign"]:
            domain_search['campaign'] = [('folder_id', '=', int(searches["campaign"]))]

        if searches["origins"] == 'you':
            domain_search['is_suggested'] = [('is_suggested', '=', True)]
        else:
            domain_search['is_suggested'] = [('is_suggested', '=', False)]

        if searches["type"]:
            domain_search['type'] = [('type_text', '=', int(searches["type"]))]

        if searches["topic"]:
            domain_search['topic'] = [('poi_ids', 'in', [int(searches["topic"])])]

        if searches["language"] and searches["language"] != 'all':
            domain_search['language'] = [('language_id', '=', int(searches["language"]))]
        elif searches["language"] != 'all':
            lang = (
                    request.env["res.lang"]
                    .sudo()
                    .search([("code", "=", request.env.lang)], limit=1, )
                    or None
            )
            if lang:
                domain_search['language'] = [('language_id', '=', int(lang.id))]

        def dom_without(without):
            domain = []
            for key, search in domain_search.items():
                if key != without:
                    domain += search
            return domain

        # pagination
        domain = dom_without('none')
        count = request.env["documents.document"].sudo().search_count(domain)

        website = request.website
        step = 18
        pager = website.pager(
            url="/api/dc_documents",
            url_args=searches,
            total=count,
            page=page,
            step=step,
            scope=5
        )
        documents = request.env["documents.document"].sudo().search(domain, limit=step if pager['offset'] > 0 else (step - 1), offset=pager['offset'] if pager['offset'] == 0 else (pager['offset'] - 1))
        response = {
            'data': [],
            'pager': pager,
        }
        for d in documents:
            response['data'].append({
                "id": d.id,
                "name": d.name,
                "image_thumbnail": d.image_thumbnail,
                "type_text": d.type_text.id,
                "token": d.token,
                "folder": d.folder_id.name,
                "slug": slug(d),
                "mimetype": d.mimetype,
                "url": d.url,
                "is_suggested": d.is_suggested,
                "active": d.active,
                "tags": [t.id for t in d.tag_ids]
            })
        return request.make_response(json.dumps(response), json_headers)

    @http.route(
        ["/api/frontend_texts"],
        type="http",
        methods=["GET"],
        auth="public",
        website=True,
        csrf=False,
    )
    def get_frontend_texts(self):
        texts = request.env["epdg.frontend.text"].sudo().search([])
        response = []
        for text in texts:
            response.append({
                "en": text.en,
                "fr": text.fr,
                "bg": text.bg,
                "cs": text.cs,
                "da": text.da,
                "de": text.de,
                "el": text.el,
                "es": text.es,
                "et": text.et,
                "fi": text.fi,
                "ga": text.ga,
                "hr": text.hr,
                "hu": text.hu,
                "it": text.it,
                "lt": text.lt,
                "lv": text.lv,
                "mt": text.mt,
                "nl": text.nl,
                "pl": text.pl,
                "pt": text.pt,
                "ro": text.ro,
                "sk": text.sk,
                "sl": text.sl,
                "sv": text.sv,
            })

        return request.make_response(
            json.dumps(response), json_headers
        )
