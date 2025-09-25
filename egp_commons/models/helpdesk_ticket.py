# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models

class EGPHelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    def _message_post_after_hook(self, message, msg_vals):

        alias_name = self.team_id.alias_id.alias_name
        # Get from the email the correct domain, works in all environments (prod, pp, dev) if the email is correct.
        alias_domain = self.company_id.email.split('@')[1] if self.company_id else self.team_id.alias_id.alias_domain
        special_alias = {
            'dataprotection': 'Together – Data Protection',
            'partnerships-team': 'Partnerships team',
            'youth': 'Youth'
        }
        email = '"'
        if alias_name in special_alias:
            email += special_alias[alias_name] + '" <' + alias_name + "@together.eu>"
        elif alias_name and alias_domain:
            email += self.company_id.company_registry + '" <' + alias_name + "@" + alias_domain + ">"
        elif self.company_id:
            email += self.company_id.company_registry + '" <' + self.company_id.email + ">"

        message.write({"reply_to": email, "email_from": email})

        super()._message_post_after_hook(message, msg_vals)
