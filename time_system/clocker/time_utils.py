"""
Timezone helpers.

USE_TZ is enabled, so datetimes coming out of the database are aware and in UTC.
Everything in this module produces aware datetimes in settings.TIME_ZONE (Django's
default current timezone), so that comparisons, database lookups and payroll days
don't depend on who is looking at them.

Times shown to users are in their browser's timezone instead. Send those to the client
with iso_format, or the local_time template tag, and let static/js/localTime.js format them.
"""

from datetime import datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_datetime


def local_datetime(value, fmt):
    """Parse a naive datetime string as local (TIME_ZONE) time and return it aware."""
    return timezone.make_aware(datetime.strptime(value, fmt))


def start_of_day(day):
    """Aware datetime for 00:00:00 local time on the given date."""
    return timezone.make_aware(datetime.combine(day, time.min))


def end_of_day(day):
    """Aware datetime for 23:59:59 local time on the given date."""
    return timezone.make_aware(datetime.combine(day, time(23, 59, 59)))


def from_timestamp(timestamp):
    """Aware local datetime for a unix timestamp."""
    return datetime.fromtimestamp(float(timestamp), tz=timezone.get_current_timezone())


def iso_format(value):
    """ISO 8601 string, with its UTC offset, for sending an aware datetime to the client."""
    return timezone.localtime(value).isoformat(timespec="milliseconds")


def parse_iso(value):
    """
    Parse an ISO 8601 string from the client and return it aware.

    Raises ValueError if it's invalid or has no UTC offset, since there would be no way
    to know which timezone it's in.
    """
    parsed = parse_datetime(value)
    if parsed is None or timezone.is_naive(parsed):
        raise ValueError("'%s' is not an ISO 8601 datetime with a UTC offset." % value)
    return parsed


def local_strftime(value, fmt):
    """Format an aware datetime in local time."""
    return timezone.localtime(value).strftime(fmt)
