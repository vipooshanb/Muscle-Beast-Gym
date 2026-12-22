"""The membership rules, with no database: easy to read and to test."""

from datetime import date, timedelta

from app.core.config import settings
from app.core.time import add_months
from app.models import Branch, Gym, Member


def status(m: Member, day: date) -> str:
    if m.state != "member":
        return m.state
    if m.expires_on < day:
        return "expired"
    return "expiring" if m.expires_on <= day + timedelta(days=settings.expiring_days) else "active"


def period(expires_on: date | None, day: date, months: int) -> tuple[date, date]:
    """Paying early adds to the time left; paying late starts today."""
    start = max(day, expires_on + timedelta(days=1)) if expires_on else day
    return start, add_months(start, months) - timedelta(days=1)


def why_not(m: Member, gym: Gym, day: date, branch: Branch | None = None) -> str | None:
    """The reason the door stays shut, or None when the member may come in."""
    if m.state == "blocked":
        return "Blocked. See reception"
    if m.state != "member":
        return "Payment needed before the first visit"
    if m.expires_on + timedelta(days=gym.grace_days) < day:
        return f"Payment due. Plan ended {m.expires_on.day} {m.expires_on:%b %Y}"
    if branch and not gym.any_branch and m.branch_id != branch.id:
        return f"This membership is for {m.branch.name}"[:120]
    return None
