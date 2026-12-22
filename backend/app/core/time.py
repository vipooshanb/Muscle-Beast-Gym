"""The database keeps UTC. Days, months and expiry follow the gym's own clock."""

import calendar
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def local_date(at: datetime, zone: str) -> date:
    return at.replace(tzinfo=UTC).astimezone(ZoneInfo(zone)).date()


def today(zone: str) -> date:
    return datetime.now(ZoneInfo(zone)).date()


def day_start(d: date, zone: str) -> datetime:
    """Midnight at the gym, as stored in the database."""
    return datetime.combine(d, time(), ZoneInfo(zone)).astimezone(UTC).replace(tzinfo=None)


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    return date(y, m + 1, min(d.day, calendar.monthrange(y, m + 1)[1]))


def month_list(day: date, n: int) -> list[date]:
    """The first day of the last n months, oldest first."""
    return [add_months(day.replace(day=1), -i) for i in range(n - 1, -1, -1)]
