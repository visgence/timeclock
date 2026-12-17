"""
Timezone helpers.

USE_TZ is enabled, so datetimes coming out of the database are aware and in UTC.
Everything in this module produces aware datetimes in settings.TIME_ZONE (Django's
default current timezone), so that comparisons and database lookups are correct
and anything shown to users is in local time.
"""

from datetime import datetime, time

from django.utils import timezone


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


def local_strftime(value, fmt):
    """Format an aware datetime in local time."""
    return timezone.localtime(value).strftime(fmt)
