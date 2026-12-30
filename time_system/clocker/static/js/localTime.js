/* localTime.js

Displays times in the browser's timezone. The server sends every instant as an ISO 8601 string
with a UTC offset, either as JSON or in the <time> elements made by the local_time template tag.

This has no dependencies since it is also used on pages that don't extend base.html.
*/

const LOCAL_TIME_LOCALE = 'en-US';

function padTwo(number) {
    return String(number).padStart(2, '0');
}

function formatLocalTime(date) {
    return date.toLocaleTimeString(LOCAL_TIME_LOCALE, {hour: '2-digit', minute: '2-digit'});
}

function formatLocalDate(date) {
    return date.toLocaleDateString(LOCAL_TIME_LOCALE, {year: 'numeric', month: 'short', day: '2-digit'});
}

function formatLocalDateTime(date) { // eslint-disable-line
    const day = date.toLocaleDateString(LOCAL_TIME_LOCALE, {year: 'numeric', month: 'long', day: '2-digit'});
    const zone = new Intl.DateTimeFormat(LOCAL_TIME_LOCALE, {timeZoneName: 'short'})
        .formatToParts(date)
        .find(part => part.type === 'timeZoneName').value;

    return day + ', ' + formatLocalTime(date) + ' (' + zone + ')';
}

// yyyy-mm-dd
function localIsoDay(date) {
    return date.getFullYear() + '-' + padTwo(date.getMonth() + 1) + '-' + padTwo(date.getDate());
}

// mm/dd/yyyy hh:mm:ss, the format used by the datetime picker inputs.
function toPickerValue(isoString) { // eslint-disable-line
    if (!isoString) {
        return '';
    }

    const date = new Date(isoString);
    return padTwo(date.getMonth() + 1) + '/' + padTwo(date.getDate()) + '/' + date.getFullYear() + ' ' +
        padTwo(date.getHours()) + ':' + padTwo(date.getMinutes()) + ':' + padTwo(date.getSeconds());
}

/* Converts a picker value, in browser time, to an ISO string. Returns null if it's empty and
   undefined if it's not a valid date.

   originalIso is returned as is when the value wasn't changed. Picker values have no UTC offset, so
   converting them back could otherwise move a time in the repeated hour when daylight saving ends. */
function fromPickerValue(value, originalIso) { // eslint-disable-line
    if (!value || !value.trim()) {
        return null;
    }
    if (originalIso && value === toPickerValue(originalIso)) {
        return originalIso;
    }

    const date = new Date(value);
    return isNaN(date.getTime()) ? undefined : date.toISOString();
}

// Must be called on any server rendered html that's added after the page has loaded.
function localizeTimes(container) {
    container.querySelectorAll('time[data-local-time]').forEach((element) => {
        const date = new Date(element.getAttribute('datetime'));
        const style = element.getAttribute('data-local-time');
        const listedDay = element.getAttribute('data-day');

        let text;
        if (style === 'time') {
            text = formatLocalTime(date);
        } else if (style === 'date') {
            text = formatLocalDate(date);
        } else {
            text = formatLocalDateTime(date);
        }

        if (listedDay && listedDay !== localIsoDay(date)) {
            text += ' (' + formatLocalDate(date) + ')';
        }

        element.textContent = text;
    });
}

document.addEventListener('DOMContentLoaded', () => localizeTimes(document));
