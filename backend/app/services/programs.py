"""Workout plans and meal plans that members follow from the portal."""

import secrets
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid
from app.core.time import today
from app.models import Assignment, Gym, Member, Program, Tick

from .locks import lock


def with_ids(days: list[dict]) -> list[dict]:
    """Every exercise and meal keeps its id when the plan is edited, so the member's ticks stay with it."""
    seen: set[str] = set()
    for day in days:
        for item in day["items"]:
            if not item.get("id") or item["id"] in seen:
                item["id"] = secrets.token_hex(4)
            seen.add(item["id"])
    return days


def give(db: Session, gym: Gym, program: Program, member: Member, by: str) -> Assignment:
    """One workout plan and one meal plan at a time: the new one replaces the old one."""
    lock(db, Member, member.id)
    if program.archived:
        raise Conflict("This plan was deleted.")
    now = db.scalar(
        select(Assignment).where(
            Assignment.member_id == member.id, Assignment.kind == program.kind, Assignment.live.is_(True)
        )
    )
    if now and now.program_id == program.id:
        raise Conflict(f"{member.name} already has this plan.")
    if now:
        now.live = None
        db.flush()
    assignment = Assignment(
        program_id=program.id,
        member_id=member.id,
        kind=program.kind,
        starts_on=today(gym.timezone),
        given_by=by,
    )
    db.add(assignment)
    db.flush()
    return assignment


def archive(db: Session, program: Program) -> None:
    program.archived = True
    for a in db.scalars(select(Assignment).where(Assignment.program_id == program.id, Assignment.live.is_(True))):
        a.live = None


def followers(db: Session, gym: Gym) -> dict[int, int]:
    query = select(Assignment.program_id, func.count()).where(Assignment.live.is_(True)).group_by(Assignment.program_id)
    return dict(db.execute(query).all())


def progress(db: Session, assignments: list[Assignment], day: date) -> dict[int, tuple[int, date | None]]:
    """For each one: on how many of the last 7 days they ticked something, and the last day they did."""
    ids = [a.id for a in assignments]
    days: dict[int, set[date]] = defaultdict(set)
    for id, on in db.execute(select(Tick.assignment_id, Tick.done_on).where(Tick.assignment_id.in_(ids)).distinct()):
        days[id].add(on)
    since = day - timedelta(days=6)
    return {id: (sum(d >= since for d in days[id]), max(days[id], default=None)) for id in ids}


def done_today(db: Session, assignment: Assignment, day: date) -> list[str]:
    return list(db.scalars(select(Tick.item_id).where(Tick.assignment_id == assignment.id, Tick.done_on == day)))


def todays_part(db: Session, assignment: Assignment, day: date) -> int:
    """Which day of the plan to show first. Meals follow the calendar; workouts follow the last one done."""
    days = assignment.program.days
    if assignment.kind == "meal":
        return (day - assignment.starts_on).days % len(days)
    last = db.execute(
        select(Tick.item_id, Tick.done_on)
        .where(Tick.assignment_id == assignment.id)
        .order_by(Tick.done_on.desc(), Tick.id.desc())
        .limit(1)
    ).first()
    if not last:
        return 0
    at = next((i for i, d in enumerate(days) if any(x["id"] == last.item_id for x in d["items"])), None)
    if at is None:
        return 0
    return at if last.done_on == day else (at + 1) % len(days)


def tick(db: Session, member: Member, gym: Gym, assignment_id: int, item_id: str, done: bool) -> None:
    assignment = db.get(Assignment, assignment_id)
    if not assignment or assignment.member_id != member.id or not assignment.live:
        raise Conflict("This plan has changed. Reload the page.")
    if not any(x["id"] == item_id for d in assignment.program.days for x in d["items"]):
        raise Invalid("This plan has changed. Reload the page.")
    lock(db, Member, member.id)  # two quick taps must not save the same tick twice
    day = today(gym.timezone)
    mine = (Tick.assignment_id == assignment.id, Tick.item_id == item_id, Tick.done_on == day)
    if not done:
        db.execute(delete(Tick).where(*mine))
    elif not db.scalar(select(Tick.id).where(*mine)):
        db.add(Tick(assignment_id=assignment.id, item_id=item_id, done_on=day))
