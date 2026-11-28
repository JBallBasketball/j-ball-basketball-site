// Shows the J-Ball Google Calendar using FullCalendar

const GOOGLE_CALENDAR_API_KEY = 'AIzaSyArpnXq7FTW0zC66yjkU29xkQSVNULGZK4';
// Set on the admin page's Settings tab
const GOOGLE_CALENDAR_ID = document.getElementById('calendar').dataset.calendarId;

const SEASON_VIEW = 'seasonView';

// Returns a copy of date moved by the given number of years
function addYears(date, years) {
    const result = new Date(date.valueOf());
    result.setFullYear(result.getFullYear() + years);
    return result;
}

// FullCalendar's own prev/next can't step a custom year-long list range reliably: it moves by a day, snaps to
// Dec 31 / Jan 1, or even jumps backwards on "next". In the list view we move the start date exactly one year
// ourselves; every other view keeps FullCalendar's normal navigation.
function navigate(years) {
    if (calendar.view.type === SEASON_VIEW) {
        calendar.gotoDate(addYears(calendar.view.currentStart, years));
    } else if (years < 0) {
        calendar.prev();
    } else {
        calendar.next();
    }
}

const calendar = new FullCalendar.Calendar(document.getElementById('calendar'), {
    initialView: SEASON_VIEW,
    views: {
        // List of all events from the current date through the next year
        [SEASON_VIEW]: {
            type: 'list',
            buttonText: 'list',
            visibleRange: (currentDate) => ({start: currentDate, end: addYears(currentDate, 1)}),
        },
    },
    // Same names as the built-in buttons, so they keep their look; these take precedence over the built-ins
    customButtons: {
        prev: {icon: 'chevron-left', hint: 'Previous', click: () => navigate(-1)},
        next: {icon: 'chevron-right', hint: 'Next', click: () => navigate(1)},
    },
    googleCalendarApiKey: GOOGLE_CALENDAR_API_KEY,
    events: {googleCalendarId: GOOGLE_CALENDAR_ID},
    timeZone: 'local',
    themeSystem: 'bootstrap5',
    headerToolbar: {
        left: 'prev,next today',
        center: 'title',
        right: `multiMonthYear,dayGridMonth,timeGridWeek,${SEASON_VIEW}`,
    },
    weekNumbers: false,
    dayMaxEvents: true,
    defaultAllDay: false,
});

calendar.render();
