from datetime import datetime, time, timedelta

from django.utils import timezone

OPENING_HOUR = 10
CLOSING_HOUR = 21
STEP_MINUTES = 15
BOOKING_DAYS = 30

START_TIMES = tuple(
    time(*divmod(minutes, 60))
    for minutes in range(OPENING_HOUR * 60, CLOSING_HOUR * 60, STEP_MINUTES)
)


def date_limits():
    today = timezone.localdate()
    return today, today + timedelta(days=BOOKING_DAYS)


def end_at(day, start, duration):
    return datetime.combine(day, start) + timedelta(minutes=duration)


def time_fits(day, start, duration):
    return start in START_TIMES and end_at(day, start, duration) <= datetime.combine(
        day, time(CLOSING_HOUR)
    )


def overlaps(day, start, duration, existing):
    first = datetime.combine(day, start)
    last = first + timedelta(minutes=duration)
    return any(
        first < end_at(day, other_start, other_duration)
        and datetime.combine(day, other_start) < last
        for other_start, other_duration in existing
    )
