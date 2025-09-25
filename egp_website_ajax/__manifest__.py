# -*- coding: utf-8 -*-
{
  'name': "EGP Website AJAX",
  'summary': 'AJAX helpers and endpoints for the EGP website',
  'description': 'Minimal skeleton module to host AJAX-related utilities for the Engagement Platform website. Provides OWL components to progressively replace spa_vite React with Odoo OWL. First: Register button.',

  'author': "EP",
  'website': "https://www.europarl.europa.eu/portal/en",

  'category': 'Website',
  'version': '17.0.1.1.0',
  "license": "LGPL-3",

  'depends': [
    'website',
    'web',
  ],

  'data': [
    # Add views, security, and data files here as the module evolves.
  ],

  'assets': {
    'web.assets_frontend': [
      'egp_website_ajax/static/src/xml/register.xml',
      'egp_website_ajax/static/src/js/register.js',
      'egp_website_ajax/static/src/xml/event_registration.xml',
      'egp_website_ajax/static/src/js/event_registration.js',
      'egp_website_ajax/static/src/xml/apps_portal.xml',
      'egp_website_ajax/static/src/js/apps_portal.js',
      'egp_website_ajax/static/src/js/dynamic_render.js',
    ],
  },

  'application': False,
}