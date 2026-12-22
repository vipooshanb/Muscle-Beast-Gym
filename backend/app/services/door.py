from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import read_qr
from app.core.time import today, utcnow
from app.models import AccessEvent, Branch, Employee, Gym, Member

from .locks import lock
from .rules import why_not


def _find(db: Session, gym: Gym, method: str, code: str) -> tuple[Member | Employee | None, str | None]:
    """The person this code belongs to, and the problem with the code if there is one."""
    code = code.strip()
    if method == "qr":
        read = read_qr(code)
        member = db.get(Member, read[0]) if read else None
        if not member:
            return None, "Not recognised"
        member = lock(db, Member, member.id)
        if read[1] != member.pass_version:
            return member, "Old QR code. Open the member portal for the new one"
        return member, None
    number = int(code) if code.isascii() and code.isdigit() and len(code) < 10 else 0
    column = Member.finger_no if method == "finger" else Member.id
    id = number and db.scalar(select(Member.id).where(column == number))
    if id:
        return lock(db, Member, id), None
    employee = (
        db.scalar(select(Employee).where(Employee.finger_no == number)) if number and method == "finger" else None
    )
    return (employee, None) if employee else (None, "Not recognised")


def _used_just_now(db: Session, member: Member) -> bool:
    since = utcnow() - timedelta(minutes=settings.repeat_minutes)
    last = db.scalar(
        select(AccessEvent)
        .where(AccessEvent.member_id == member.id, AccessEvent.granted, AccessEvent.at > since)
        .order_by(AccessEvent.at.desc(), AccessEvent.id.desc())
        .limit(1)
    )
    return last is not None and last.direction == "in"


def check_door(db: Session, gym: Gym, branch: Branch, method: str, code: str, direction: str = "in") -> AccessEvent:
    """Decides, and records the try whatever the answer is. The lock means one pass cannot open two doors at once."""
    person, problem = _find(db, gym, method, code)
    member = person if isinstance(person, Member) else None
    employee = person if isinstance(person, Employee) else None
    if person and direction == "out":
        problem = None  # nobody is ever kept inside
    elif employee:
        problem = None if employee.active else "No longer works here"
    elif member and not problem:
        problem = why_not(member, gym, today(gym.timezone), branch)
        # Reception can see the person, so only unattended scans are checked for sharing.
        if not problem and method != "desk" and _used_just_now(db, member):
            problem = f"Already used in the last {settings.repeat_minutes} minutes. See reception"
    good = "Went out" if direction == "out" else "Staff" if employee else "Paid"
    event = AccessEvent(
        branch_id=branch.id,
        member_id=member.id if member else None,
        employee_id=employee.id if employee else None,
        method=method,
        direction=direction,
        granted=problem is None,
        reason=problem or good,
    )
    db.add(event)
    db.flush()
    return event
