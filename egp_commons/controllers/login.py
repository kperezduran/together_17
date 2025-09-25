# -*- coding: utf-8 -*-
import json
import odoo
from odoo import fields, http, _
from odoo.http import request
from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import ensure_db

json_headers = {"Content-Type": "application/json"}

class EgpLogin(Home):
    @http.route('/api/login', type='http', auth="none", methods=["POST"])
    def api_login(self, redirect=None, **kw):
        ensure_db()

        if not request.uid:
            request.uid = odoo.SUPERUSER_ID

        try:
            uid = request.session.authenticate(request.session.db, request.params['login'],
                                               request.params['password'])
            return request.make_response(json.dumps({'error': False, 'uid': uid}), {"Content-Type": "application/json"})
        except odoo.exceptions.AccessDenied as e:
            return request.make_response(json.dumps({'error': True}), {"Content-Type": "application/json"})
