# -*- coding: utf-8 -*-

from odoo import api, fields, models
import logging
import pytz
from dateutil.parser import parse

import datetime

_logger = logging.getLogger(__name__)

try:
    import vobject
except ImportError:
    _logger.warning("`vobject` Python module not found, iCal file generation disabled. Consider installing this module if you want to generate iCal files")
    vobject = None
    

class EgpMassMailingList(models.Model):
    _inherit = 'mailing.list'
    is_pledge_list = fields.Boolean("Is A Pledge List", default=False)


class EgpMassMailingContact(models.Model):
    _inherit = 'mailing.contact'
    pledge_referral_code = fields.Char("Pledge Referral Code")

    def _get_ics_file(self):
        """ Returns iCalendar file for the mail invitation.
            :returns a dict of .ics file content for each mail
        """
        result = {}
        if not vobject:
            return result

        for mail in self:
            cal = vobject.iCalendar()
            cal_mail = cal.add('vevent')

            cal_mail.add('created').value = fields.Datetime.now().replace(tzinfo=pytz.timezone('UTC'))
            cal_mail.add('dtstart').value = fields.Datetime.from_string(mail.country_id.election_start_date).replace(tzinfo=pytz.timezone('UTC'))
            cal_mail.add('dtend').value = fields.Datetime.from_string(mail.country_id.election_end_date).replace(tzinfo=pytz.timezone('UTC'))
            cal_mail.add('summary').value = "European elections"

            result[mail.id] = cal.serialize().encode('utf-8')
        return result
