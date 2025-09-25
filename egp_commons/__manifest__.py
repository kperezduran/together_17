# -*- coding: utf-8 -*-
{
    "name": "epdg_commons",
    "summary": """
        API Modules for the egp website""",
    "description": """
        API Modules for the egp website
    """,
    "author": "Odoo SA",
    "website": "http://www.odoo.com",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/12.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "17.0.1.0.0",
    # any module necessary for this one to work correctly
    "depends": ["epdg_contact", 'mass_mailing'],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "views/pledge.xml",
        "data/mail_template.xml",
        "data/mailing_list_pledge.xml",
    ],
    "cloc_exclude": ["**/*"],
    "assets": {
        "web.assets_frontend_lazy": [
            "egp_commons/static/src/js/download_center_owl.js",
        ],
        "mass_mailing.iframe_css_assets_edit": [
            "egp_commons/static/src/css/backend.css",
        ],
    },
}
