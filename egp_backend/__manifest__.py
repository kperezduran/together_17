# -*- coding: utf-8 -*-

{
    'name': 'EGP Backend css',
    'summary': 'Design backend',
    'version': '2.7',
    'sequence': 60,
    'category': 'Backend',
    'depends': ['web'
    ],
    'application': True,

    'data': [
        #   'static/src/xml/favicon.xml',
        'views/layout.xml',
    ],
    'assets': {
        'web.assets_backend': [
            #            'egp_backend/static/src/css/custom_backend.css',
            'egp_backend/static/src/scss/custom_fixes.scss'
        ],
        'web._assets_primary_variables': [
            #            'egp_backend/static/src/css/custom_backend.css',
            'egp_backend/static/src/scss/variables.scss'
        ],
    },
    'license': 'LGPL-3',
}
