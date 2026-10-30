// Shows the J-Ball Google Calendar using FullCalendar

const GOOGLE_CALENDAR_API_KEY = 'AIzaSyArpnXq7FTW0zC66yjkU29xkQSVNULGZK4';
const GOOGLE_CALENDAR_ID = '83a5402b35c85f1fb47a597373e1bbac4d77ca93a679fbfc00cba9f7bd65e0a7@group.calendar.google.com';

const calendar = new FullCalendar.Calendar(document.getElementById('calendar'), {
    initialView: 'seasonView',
    views: {
        // List of all events from today through the next year
        seasonView: {
            type: 'list',
            visibleRange: (currentDate) => {
                const start = new Date(currentDate.valueOf());
                const end = new Date(currentDate.valueOf());
                end.setDate(end.getDate() + 365);
                return {start, end};
            },
        },
    },
    googleCalendarApiKey: GOOGLE_CALENDAR_API_KEY,
    events: {googleCalendarId: GOOGLE_CALENDAR_ID},
    timeZone: 'local',
    themeSystem: 'bootstrap5',
    headerToolbar: {
        left: 'prev,next today',
        center: 'title',
        right: 'multiMonthYear,dayGridMonth,timeGridWeek,seasonView',
    },
    weekNumbers: false,
    dayMaxEvents: true,
    defaultAllDay: false,
});

calendar.render();
