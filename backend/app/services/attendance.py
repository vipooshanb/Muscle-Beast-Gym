"""Who came, and who is still inside."""

from datetime import date, timedelta

from sqlalchemy import Select, func, or_, select

from app.core.config import settings
from app.core.time import add_months, day_start, today, utcnow
from app.models import AccessEvent, Member

from .reports import in_branch


class Attendance:
    def __init__(self, db, gym, branch_id: int | None, day: date):
        self.db, self.gym, self.branch_id, self.day = db, gym, branch_id, day

    def _events(self, query: Select, first: date, last: date) -> Select:
        zone = self.gym.timezone
        return in_branch(query, AccessEvent, self.branch_id).where(
            AccessEvent.at >= day_start(first, zone), AccessEvent.at < day_start(last, zone)
        )

    def _of_day(self, query: Select) -> Select:
        return self._events(query, self.day, self.day + timedelta(days=1))

    def visits(self) -> list[AccessEvent]:
        query = self._of_day(select(AccessEvent)).where(AccessEvent.granted)
        return list(self.db.scalars(query.order_by(AccessEvent.at.desc(), AccessEvent.id.desc()).limit(1000)))

    def unknown(self) -> int:
        nobody = (AccessEvent.member_id.is_(None), AccessEvent.employee_id.is_(None))
        return self.db.scalar(self._of_day(select(func.count(AccessEvent.id))).where(*nobody))

    def month_total(self) -> int:
        first = self.day.replace(day=1)
        query = self._events(select(func.count(AccessEvent.id)), first, add_months(first, 1))
        return self.db.scalar(
            query.where(AccessEvent.granted, AccessEvent.direction == "in", AccessEvent.member_id.is_not(None))
        )

    def inside(self, visits: list[AccessEvent]) -> list[AccessEvent]:
        """The newest scan of each person, if it was an entry in the last few hours. Only makes sense for today."""
        if self.day != today(self.gym.timezone):
            return []
        newest: dict[tuple, AccessEvent] = {}
        for e in visits:  # newest first
            newest.setdefault((e.member_id, e.employee_id), e)
        since = utcnow() - timedelta(hours=settings.visit_hours)
        return [e for e in newest.values() if e.direction == "in" and e.at >= since]

    def members(self, q: str, page: int, size: int) -> tuple[int, list]:
        """Visits of each member in the month of the chosen day, most visits first."""
        first = self.day.replace(day=1)
        zone = self.gym.timezone
        visit = (
            (AccessEvent.member_id == Member.id)
            & AccessEvent.granted
            & (AccessEvent.direction == "in")
            & (AccessEvent.at >= day_start(first, zone))
            & (AccessEvent.at < day_start(add_months(first, 1), zone))
        )
        people = in_branch(select(Member.id), Member, self.branch_id).where(
            or_(Member.state == "member", Member.state == "blocked")
        )
        if q.strip():
            people = people.where(Member.name.icontains(q.strip(), autoescape=True))
        total = self.db.scalar(select(func.count()).select_from(people.subquery()))
        count = func.count(AccessEvent.id)
        rows = self.db.execute(
            people.add_columns(Member.name, Member.expires_on, count, func.max(AccessEvent.at))
            .outerjoin(AccessEvent, visit)
            .group_by(Member.id, Member.name, Member.expires_on)
            .order_by(count.desc(), Member.name)
            .offset((page - 1) * size)
            .limit(size)
        )
        return total, rows.all()
