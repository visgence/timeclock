from clocker.time_utils import iso_format, local_strftime
from django import template
from django.utils.html import format_html

register = template.Library()

# Server side text for each style, in settings.TIME_ZONE. It is only seen until
# static/js/localTime.js replaces it, or if javascript is unavailable.
FALLBACK_FORMATS = {
    "datetime": "%B %d, %Y, %I:%M %p (%Z)",
    "date": "%b. %d, %Y",
    "time": "%I:%M %p",
}


@register.simple_tag
def local_time(value, style="datetime", day=None):
    """
    ' Renders an aware datetime as a <time> element that localTime.js shows in the browser's timezone.
    '
    ' Keyword Args:
    '   value - Aware datetime to render. None renders as nothing.
    '   style - One of "datetime", "date" or "time".
    '   day   - (optional) Date the value is listed under. If it falls on another date in the browser's
    '           timezone then the date is displayed along with the time.
    """

    if value is None:
        return ""

    return format_html(
        '<time datetime="{}" data-local-time="{}" data-day="{}">{}</time>',
        iso_format(value),
        style,
        day.isoformat() if day else "",
        local_strftime(value, FALLBACK_FORMATS[style]),
    )
