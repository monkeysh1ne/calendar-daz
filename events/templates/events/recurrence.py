from datetime import datetime, time
from itertools import islice

from dateutil.rrule import DAILY, MONTHLY, WEEKLY, YEARLY, rrule

MAX_OCCURRENCES = 200

FREQUENCIES = {
    "daily": DAILY,
    "weekly": WEEKLY,
    "monthly": MONTHLY,
    "yearly": YEARLY,
}


def build_dates(start, frequency, interval=1, until=None, count=None):
    """Return the list of dates in a series (at most MAX_OCCURRENCES + 1)."""
    options = {"dtstart": datetime.combine(start, time.min), "interval": interval}
    if count:
        options["count"] = count
    else:
        options["until"] = datetime.combine(until, time.min)
    rule = rrule(FREQUENCIES[frequency], **options)
    return [d.date() for d in islice(rule, MAX_OCCURRENCES + 1)]
