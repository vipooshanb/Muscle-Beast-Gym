"""The numbers on the overview and report pages."""

from collections import Counter, defaultdict
from datetime import date, timedelta

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import add_months, day_start, local_date, month_list, today
from app.models import AccessEvent, Expense, Gym, Member, Payment, Plan


def in_branch(query: Select, model, branch_id: int | None) -> Select:
    """Only this branch, when one is picked."""
    return query.where(model.branch_id == branch_id) if branch_id else query


def by_status(query: Select, name: str, day: date) -> Select:
    """ "all" is everyone except rejected people; "member" is everyone who has paid at least once."""
    if name == "all":
        return query.where(Member.state != "rejected")
    if name in ("pending", "blocked", "rejected"):
        return query.where(Member.state == name)
    query = query.where(Member.state == "member")
    if name == "active":
        return query.where(Member.expires_on >= day)
    if name == "expiring":
        return query.where(Member.expires_on.between(day, day + timedelta(days=settings.expiring_days)))
    if name == "expired":
        return query.where(Member.expires_on < day)
    return query


class Numbers:
    def __init__(self, db: Session, gym: Gym, branch_id: int | None):
        self.db, self.gym, self.branch_id, self.day = db, gym, branch_id, today(gym.timezone)

    def members(self, name: str) -> int:
        query = in_branch(select(func.count(Member.id)), Member, self.branch_id)
        return self.db.scalar(by_status(query, name, self.day))

    def new_this_month(self) -> int:
        since = day_start(self.day.replace(day=1), self.gym.timezone)
        return self.db.scalar(
            in_branch(select(func.count(Member.id)), Member, self.branch_id).where(
                Member.state == "member", Member.created_at >= since
            )
        )

    def _between(self, column, first: date, last: date):
        zone = self.gym.timezone
        return column >= day_start(first, zone), column < day_start(last, zone)

    def visits(self, first: date, last: date) -> int:
        return self.db.scalar(
            in_branch(select(func.count(AccessEvent.id)), AccessEvent, self.branch_id).where(
                AccessEvent.granted,
                AccessEvent.direction == "in",
                AccessEvent.member_id.is_not(None),
                *self._between(AccessEvent.at, first, last),
            )
        )

    def income(self, first: date, last: date) -> int:
        query = in_branch(select(func.coalesce(func.sum(Payment.amount), 0)), Payment, self.branch_id)
        return int(
            self.db.scalar(query.where(Payment.cancelled_at.is_(None), *self._between(Payment.paid_at, first, last)))
        )

    def joined(self, first: date, last: date) -> int:
        query = in_branch(select(func.count(Member.id)), Member, self.branch_id)
        return self.db.scalar(query.where(Member.state == "member", *self._between(Member.created_at, first, last)))

    def check_ins(self, limit: int) -> list[AccessEvent]:
        query = in_branch(select(AccessEvent), AccessEvent, self.branch_id).where(
            AccessEvent.granted,
            AccessEvent.direction == "in",
            *self._between(AccessEvent.at, self.day, self.day + timedelta(days=1)),
        )
        return list(self.db.scalars(query.order_by(AccessEvent.at.desc(), AccessEvent.id.desc()).limit(limit)))

    def period(self, name: str) -> dict:
        """ "last" is the day after the period, so the same days are never counted twice."""
        last = self.day if name == "yesterday" else self.day + timedelta(days=1)
        length = {"today": 1, "yesterday": 1, "7d": 7, "30d": 30, "3mo": 91, "6mo": 182}[name]
        first = last - timedelta(days=length)
        # One day has nothing to draw, so the chart shows the week up to that day.
        shown, step = max(length, 7), 7 if length > 31 else 1
        start = last - timedelta(days=shown)
        points = [0] * (shown // step)
        query = in_branch(select(Member.created_at), Member, self.branch_id)
        for at in self.db.scalars(
            query.where(Member.state == "member", *self._between(Member.created_at, start, last))
        ):
            points[(local_date(at, self.gym.timezone) - start).days // step] += 1
        return {
            "joined": self.joined(first, last),
            "joined_before": self.joined(first - timedelta(days=length), first),
            "visits": self.visits(first, last),
            "taken": self.income(first, last),
            "weekly": step == 7,
            "new_members": [{"day": start + timedelta(days=i * step), "count": n} for i, n in enumerate(points)],
        }

    def plan_mix(self) -> list[dict]:
        query = in_branch(select(Plan.name, func.count()).select_from(Member), Member, self.branch_id)
        rows = self.db.execute(
            by_status(query.join(Plan, Member.plan_id == Plan.id), "active", self.day)
            .group_by(Plan.name)
            .order_by(func.count().desc(), Plan.name)
        )
        return [{"plan": n, "count": c} for n, c in rows]

    def attendance(self, last_day: date) -> list[dict]:
        days = [last_day - timedelta(days=i) for i in range(6, -1, -1)]
        return [{"day": d, "count": self.visits(d, d + timedelta(days=1))} for d in days]

    def revenue(self, months: int) -> list[dict]:
        return [{"month": m, "amount": self.income(m, add_months(m, 1))} for m in month_list(self.day, months)]

    def report(self, months: int) -> dict:
        list_ = month_list(self.day, months)
        income, cost, methods, plans = defaultdict(int), defaultdict(int), Counter(), Counter()
        paid = in_branch(
            select(Payment.paid_at, Payment.amount, Payment.method, Payment.plan_name),
            Payment,
            self.branch_id,
        )
        since = day_start(list_[0], self.gym.timezone)
        for at, amount, method, plan in self.db.execute(
            paid.where(Payment.cancelled_at.is_(None), Payment.paid_at >= since)
        ):
            income[local_date(at, self.gym.timezone).replace(day=1)] += amount
            methods[method] += amount
            plans[plan] += amount
        spent = in_branch(select(Expense.spent_on, Expense.amount), Expense, self.branch_id)
        for on, amount in self.db.execute(spent.where(Expense.spent_on >= list_[0])):
            cost[on.replace(day=1)] += amount
        return {
            "months": [{"month": m, "income": income[m], "expenses": cost[m]} for m in list_],
            "methods": methods.most_common(),
            "plans": plans.most_common(),
        }
