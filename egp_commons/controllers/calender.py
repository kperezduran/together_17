import json
from odoo import http
from datetime import datetime, timedelta
from werkzeug.exceptions import NotFound
from odoo.http import Controller, request, route, content_disposition
from odoo.addons.mass_mailing.controllers.main import MassMailController


class MassMailControllerCalender(MassMailController):

    @route(['''/mail/<model("mailing.contact"):mail>/ics'''], type='http', auth="public")
    def mail_ics_file(self, mail, **kwargs):
        files = mail._get_ics_file()
        if not mail.id in files:
            return NotFound()
        content = files[mail.id]
        return request.make_response(content, [
            ('Content-Type', 'text/calendar'),
            ('Content-Length', len(content)),
            ('Content-Disposition', content_disposition('%s.ics' % mail.name))
        ])

    @http.route('/mail/election/ics/', auth='public')
    def event_ics(self, title='European Election', date='20240609', date_end='20240609', all_day='true', **kwargs):
        """
        Generate an ICS file with dynamic title and date. Adjust for all-day events.
        """
        # Convert the date string to a datetime object
        start_datetime = datetime.strptime(date, '%Y%m%d')
        end_datetime = datetime.strptime(date_end, '%Y%m%d')

        if all_day.lower() == 'true':
            # Format dates for all-day event (no time component, end date is exclusive)
            dtstart = start_datetime.strftime('%Y%m%d')
            dtend = (end_datetime + timedelta(days=1)).strftime('%Y%m%d')  # Add one day to make end date exclusive
            dtformat = ';VALUE=DATE:'  # ICS format for all-day event dates
        else:
            # Format dates with time component for non-all-day events
            dtstart = start_datetime.strftime('%Y%m%dT%H%M%SZ')
            dtend = end_datetime.strftime('%Y%m%dT%H%M%SZ')
            dtformat = ':'

        ics_content = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:European Parliament
BEGIN:VEVENT
UID:{request.httprequest.remote_addr}-{datetime.now().strftime('%Y%m%d%H%M%S')}
DTSTAMP:{start_datetime.strftime('%Y%m%dT%H%M%SZ')}
DTSTART{dtformat}{dtstart}
DTEND{dtformat}{dtend}
SUMMARY:{title}
DESCRIPTION:{title} - {start_datetime.strftime('%Y-%m-%d')}
LOCATION:TBD
END:VEVENT
END:VCALENDAR"""
        return request.make_response(
            ics_content,
            headers=[
                ('Content-Type', 'text/calendar'),
                ('Content-Disposition', content_disposition(f"{title.replace(' ', '_')}.ics"))
            ]
        )
