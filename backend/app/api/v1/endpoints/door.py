"""Checking people in: from the reception screen, and from the device at the door."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Header, Query
from sqlalchemy import select

from app.api.deps import DB, TheGym, staff_with
from app.core.errors import NotLoggedIn
from app.core.security import hash_token
from app.core.time import day_start, today
from app.models import AccessEvent, Branch
from app.schemas.common import Page
from app.schemas.gym import AttendanceOut, CheckIn, DeviceScanIn, DeviceScanOut, DoorEventOut, MemberVisits
from app.services.attendance import Attendance
from app.services.door import check_door
from app.services.reports import in_branch

router = APIRouter(tags=["door and attendance"])
DoorKeeper = staff_with("door")
Watcher = staff_with("attendance")
Either = staff_with("door", "attendance")


@router.post("/door/check-in")
def check_in(body: CheckIn, ctx: DoorKeeper) -> DoorEventOut:
    event = check_door(ctx.db, ctx.gym, ctx.desk, body.method, body.code, body.direction)
    if body.method == "desk" and event.granted and body.direction == "in":
        ctx.log(f"Let in {event.member.name}")
    ctx.db.commit()
    return DoorEventOut.of(event)


@router.get("/door/events")
def list_events(
    ctx: Either, day: date | None = None, granted: bool | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 30
) -> list[DoorEventOut]:
    query = in_branch(select(AccessEvent), AccessEvent, ctx.branch_id)
    if day:
        zone = ctx.gym.timezone
        query = query.where(
            AccessEvent.at >= day_start(day, zone), AccessEvent.at < day_start(day + timedelta(days=1), zone)
        )
    if granted is not None:
        query = query.where(AccessEvent.granted == granted)
    rows = ctx.db.scalars(query.order_by(AccessEvent.at.desc(), AccessEvent.id.desc()).limit(limit))
    return [DoorEventOut.of(e) for e in rows]


@router.get("/attendance")
def read_attendance(ctx: Watcher, day: date | None = None) -> AttendanceOut:
    a = Attendance(ctx.db, ctx.gym, ctx.branch_id, day or today(ctx.gym.timezone))
    visits = a.visits()
    return AttendanceOut(
        people=len({(e.member_id, e.employee_id) for e in visits}),
        inside=[DoorEventOut.of(e) for e in a.inside(visits)],
        unknown=a.unknown(),
        month=a.month_total(),
        visits=[DoorEventOut.of(e) for e in visits],
    )


@router.get("/attendance/members")
def attendance_by_member(
    ctx: Watcher,
    day: date | None = None,
    q: str = "",
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> Page[MemberVisits]:
    total, rows = Attendance(ctx.db, ctx.gym, ctx.branch_id, day or today(ctx.gym.timezone)).members(q, page, size)
    return Page(
        total=total,
        items=[MemberVisits(id=i, name=n, expires_on=e, visits=c, last=last) for i, n, e, c, last in rows],
    )


@router.post("/door/scan")
def device_scan(body: DeviceScanIn, db: DB, gym: TheGym, x_device_key: Annotated[str, Header()]) -> DeviceScanOut:
    """The QR scanner or fingerprint reader calls this, and opens the door when "open" is true."""
    branch = db.scalar(select(Branch).where(Branch.device_key_hash == hash_token(x_device_key)))
    if not branch:
        raise NotLoggedIn("Unknown device.")
    event = check_door(db, gym, branch, body.method, body.code, body.direction)
    db.commit()
    return DeviceScanOut(open=event.granted, message=event.reason, name=DoorEventOut.of(event).name)
