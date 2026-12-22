"""Bills. A member has at most one open bill, and the plan starts when it is fully paid."""

from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import Conflict, Invalid
from app.core.time import local_date, today, utcnow
from app.models import Gym, Invoice, Member, Plan

from .locks import lock


def status(invoice: Invoice, day: date) -> str:
    if invoice.cancelled:
        return "cancelled"
    if invoice.open_for is None:
        return "paid"
    if invoice.due_on < day:
        return "overdue"
    return "part" if invoice.paid else "due"


def find_open(db: Session, member: Member) -> Invoice | None:
    return db.scalar(select(Invoice).where(Invoice.open_for == member.id).execution_options(populate_existing=True))


def _next_number(db: Session, gym: Gym) -> int:
    """Call this with the gym row locked."""
    return (db.scalar(select(func.max(Invoice.number))) or 0) + 1


def _due(gym: Gym, member: Member, day: date) -> date:
    return member.expires_on or day + timedelta(days=settings.first_bill_days)


def make(db: Session, gym: Gym, member: Member, plan: Plan, at: datetime | None = None) -> Invoice:
    """A new open bill. Lock the member before calling this."""
    lock(db, Gym, gym.id)
    at = at or utcnow()
    invoice = Invoice(
        branch_id=member.branch_id,
        member_id=member.id,
        number=_next_number(db, gym),
        due_on=_due(gym, member, local_date(at, gym.timezone)),
        open_for=member.id,
        paid=0,
        cancelled=False,
        created_at=at,
    )
    use_plan(invoice, plan)
    db.add(invoice)
    db.flush()
    return invoice


def use_plan(invoice: Invoice, plan: Plan) -> None:
    invoice.plan_id, invoice.plan_name, invoice.months, invoice.amount = plan.id, plan.name, plan.months, plan.price


def bill_for(db: Session, gym: Gym, member: Member, plan: Plan, at: datetime | None = None) -> Invoice:
    """The member's open bill, changed to this plan if needed, or a new one."""
    invoice = find_open(db, member)
    if invoice and invoice.plan_id == plan.id:
        return invoice  # also when the plan has left the price list since
    if not plan.active:
        raise Conflict("This plan is no longer sold. Choose another one.")
    if not invoice:
        return make(db, gym, member, plan, at)
    if invoice.paid:
        raise Conflict(
            f"{member.name} has already paid part of {invoice.plan_name}. Take the rest of it, or cancel that payment."
        )
    use_plan(invoice, plan)
    return invoice


def plan_changed(db: Session, plan: Plan, old_price: int) -> None:
    """Unpaid bills follow the new price, unless the owner set their own amount on the bill."""
    for invoice in db.scalars(
        select(Invoice).where(Invoice.plan_id == plan.id, Invoice.open_for.is_not(None), Invoice.paid == 0)
    ):
        own = invoice.amount != old_price
        amount = invoice.amount
        use_plan(invoice, plan)
        if own:
            invoice.amount = amount


def edit(db: Session, invoice: Invoice, amount: int, due_on: date, note: str) -> None:
    lock(db, Member, invoice.member_id)
    db.refresh(invoice)
    if invoice.open_for is None:
        raise Conflict("This invoice is already closed.")
    if invoice.paid and amount <= invoice.paid:
        raise Invalid(f"Rs {invoice.paid:,} is already paid, so the amount must be higher than that.")
    invoice.amount, invoice.due_on, invoice.note = amount, due_on, note


def cancel(db: Session, invoice: Invoice, reason: str) -> None:
    lock(db, Member, invoice.member_id)
    db.refresh(invoice)
    if invoice.open_for is None:
        raise Conflict("This invoice is already closed.")
    if invoice.paid:
        raise Conflict("Part of this invoice is paid. Cancel that payment first.")
    close_unpaid(invoice, reason)


def close_unpaid(invoice: Invoice, reason: str) -> None:
    invoice.cancelled, invoice.open_for, invoice.note = True, None, reason[:200]


def make_due(db: Session, gym: Gym) -> int:
    """A bill for everyone whose plan ends soon, or who has registered and has none.

    Each plan end is billed once, so someone who stops coming does not collect new bills every month.
    """
    day = today(gym.timezone)
    billed = select(Invoice.id).where(Invoice.member_id == Member.id)
    ends_soon = (
        (Member.state == "member")
        & (Member.expires_on <= day + timedelta(days=settings.expiring_days))
        & ~billed.where(Invoice.due_on == Member.expires_on).exists()
        & ~billed.where(Invoice.open_for.is_not(None)).exists()
    )
    new = (Member.state == "pending") & ~billed.exists()
    wanted = (
        select(Member.id)
        .join(Plan, Member.plan_id == Plan.id)
        .where(Member.payer_id.is_(None), Plan.active, ends_soon | new)
    )
    ids = db.scalars(wanted).all()
    # Lock by primary key only: a lock on another index would block a payment that holds the gym row.
    # A member who is being changed right now is skipped; taking a payment makes the bill too.
    locked = db.scalars(
        select(Member)
        .with_hint(Member, "FORCE INDEX (PRIMARY)", "mysql")
        .where(Member.id.in_(ids))
        .order_by(Member.id)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    ).all()
    lock(db, Gym, gym.id)
    still = set(db.scalars(wanted))  # somebody may have made a bill in between
    people = [m for m in locked if m.id in still]
    number = _next_number(db, gym)
    for i, member in enumerate(people):
        invoice = Invoice(
            branch_id=member.branch_id,
            member_id=member.id,
            number=number + i,
            due_on=_due(gym, member, day),
            open_for=member.id,
        )
        use_plan(invoice, db.get(Plan, member.plan_id))
        db.add(invoice)
    gym.invoiced_on = day
    db.flush()
    return len(people)


def daily(db: Session, gym: Gym) -> None:
    """The first visit of each day makes the new bills, so this works without a timer on the server."""
    if gym.invoiced_on == today(gym.timezone):
        return
    try:
        make_due(db, gym)
        db.commit()
    except DBAPIError:  # somebody else is doing it at this moment
        db.rollback()
