import re
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.api.deps import Owner, staff_with
from app.core.time import today
from app.models import AccessEvent, Assignment, Branch, Member, Payment, Plan
from app.schemas.billing import InvoiceOut
from app.schemas.common import Ok, Page
from app.schemas.gym import (
    AssignmentRef,
    DoorEventOut,
    ImportIn,
    ImportOut,
    JoinIn,
    MemberDetail,
    MemberEdit,
    MemberIn,
    MemberOut,
    PasswordIn,
    PaymentOut,
    PersonRef,
    StateIn,
)
from app.services import auth, groups, invoices, members, programs
from app.services.reports import by_status, in_branch

router = APIRouter(prefix="/members", tags=["members"])
Desk = staff_with("members")
# Other pages search for a person too, to take a payment or give a plan.
Finder = staff_with("members", "payments", "door", "workouts", "meals")
StatusFilter = Literal["all", "active", "expiring", "expired", "pending", "blocked", "rejected"]


@router.get("")
def list_members(
    ctx: Finder,
    q: str = "",
    status: StatusFilter = "all",
    has_finger: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> Page[MemberOut]:
    query = by_status(in_branch(select(Member), Member, ctx.branch_id), status, today(ctx.gym.timezone))
    if q.strip():
        digits = re.sub(r"\D", "", q)
        match = [Member.name.icontains(q.strip(), autoescape=True)]
        if digits:
            match.append(Member.phone.contains(digits))
        query = query.where(or_(*match))
    if has_finger:
        query = query.where(Member.finger_no.is_not(None))
    total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
    first = {"expiring": Member.expires_on.asc(), "expired": Member.expires_on.desc()}.get(
        status, Member.created_at.desc()
    )
    rows = ctx.db.scalars(query.order_by(first, Member.id.desc()).offset((page - 1) * size).limit(size))
    return Page(total=total, items=[MemberOut.of(m, ctx.gym) for m in rows])


@router.post("", status_code=201)
def create_member(body: MemberIn, ctx: Desk) -> MemberOut:
    plan = ctx.get(Plan, body.plan_id)
    branch = ctx.get(Branch, body.branch_id) if body.branch_id and not ctx.branch_id else ctx.desk
    member = members.add_member(ctx.db, ctx.gym, branch, plan, body.name, body.phone)
    ctx.log(f"Added {member.name}")
    ctx.db.commit()
    return MemberOut.of(member, ctx.gym)


@router.post("/import")
def import_file(body: ImportIn, ctx: Owner) -> ImportOut:
    added, problems = members.import_members(ctx.db, ctx.gym, body.csv)
    if added:
        ctx.log(f"Imported {added} members from a file")
        ctx.db.commit()
    return ImportOut(added=added, problems=problems)


@router.get("/{id}")
def read_member(id: int, ctx: Desk) -> MemberDetail:
    member = ctx.get(Member, id)
    payments = ctx.db.scalars(select(Payment).where(Payment.member_id == id).order_by(Payment.id.desc()).limit(12))
    visits = ctx.db.scalars(
        select(AccessEvent)
        .where(AccessEvent.member_id == id)
        .order_by(AccessEvent.at.desc(), AccessEvent.id.desc())
        .limit(8)
    )
    day = today(ctx.gym.timezone)
    bill, money = invoices.find_open(ctx.db, member), ctx.can("payments")
    given = ctx.db.scalars(
        select(Assignment).where(Assignment.member_id == id, Assignment.live.is_(True)).order_by(Assignment.kind.desc())
    ).all()
    done = programs.progress(ctx.db, given, day)
    payer = ctx.db.get(Member, member.payer_id) if member.payer_id else None
    return MemberDetail(
        **MemberOut.of(member, ctx.gym).model_dump(exclude={"created_at"}),
        created_at=member.created_at,
        bill=InvoiceOut.of(bill, day) if bill and money else None,
        payer=PersonRef(id=payer.id, name=payer.name) if payer else None,
        group=[PersonRef(id=m.id, name=m.name) for m in groups.others(ctx.db, member)],
        group_size=member.plan.people,
        programs=[
            AssignmentRef(
                assignment_id=a.id, program_id=a.program_id, kind=a.kind, name=a.program.name, active_days=done[a.id][0]
            )
            for a in given
        ],
        payments=[PaymentOut.of(p) for p in payments] if money else [],
        visits=[DoorEventOut.of(v) for v in visits],
    )


@router.put("/{id}")
def update_member(id: int, body: MemberEdit, ctx: Desk) -> MemberOut:
    member = ctx.get(Member, id)
    members.edit_member(ctx.db, ctx.gym, member, body.name, body.phone, ctx.get(Branch, body.branch_id))
    ctx.log(f"Changed the details of {member.name}")
    ctx.db.commit()
    ctx.db.refresh(member)
    return MemberOut.of(member, ctx.gym)


@router.post("/{id}/state")
def update_state(id: int, body: StateIn, ctx: Desk) -> MemberOut:
    member = ctx.get(Member, id)
    members.change_state(ctx.db, member, body.action)
    done = {"block": "Blocked", "unblock": "Unblocked", "reject": "Rejected the registration of"}[body.action]
    ctx.log(f"{done} {member.name}")
    ctx.db.commit()
    return MemberOut.of(member, ctx.gym)


@router.post("/{id}/group", status_code=201)
def add_to_group(id: int, body: JoinIn, ctx: Desk) -> Ok:
    """In a couple or family plan, {id} pays for this other member too."""
    payer, member = ctx.get(Member, id), ctx.get(Member, body.member_id)
    groups.join(ctx.db, ctx.gym, payer, member)
    ctx.log(f"{payer.name} now pays for {member.name}")
    ctx.db.commit()
    return Ok()


@router.delete("/{id}/group")
def leave_group(id: int, ctx: Desk) -> Ok:
    member = ctx.get(Member, id)
    groups.leave(ctx.db, ctx.gym, member)
    ctx.log(f"{member.name} now pays for themself")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/password")
def set_portal_password(id: int, body: PasswordIn, ctx: Desk) -> Ok:
    member = ctx.get(Member, id)
    auth.set_password(ctx.db, member, body.password)
    ctx.log(f"Set a new portal password for {member.name}")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/finger")
def add_finger(id: int, ctx: Desk) -> MemberOut:
    member = ctx.get(Member, id)
    had = member.finger_no
    members.give_finger_number(ctx.db, member)
    if not had:
        ctx.log(f"Added a fingerprint number for {member.name}")
    ctx.db.commit()
    return MemberOut.of(member, ctx.gym)
