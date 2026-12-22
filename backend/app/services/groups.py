"""Couple and family plans: one member pays, and the plan covers the others too."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict
from app.core.time import today
from app.models import Gym, Invoice, Member, Payment, PaymentCover, Plan

from . import invoices
from .locks import lock

# Always lock the person who pays first, then the others.


def others(db: Session, payer: Member, locked: bool = False) -> list[Member]:
    query = select(Member).where(Member.payer_id == payer.id)
    found = list(db.scalars(query.order_by(Member.id)))
    # One by one by id: locking the search itself would also wait for unrelated members.
    return [lock(db, Member, m.id) for m in found] if locked else found


def check_size(db: Session, payer: Member, plan: Plan) -> None:
    size = 1 + db.scalar(select(func.count(Member.id)).where(Member.payer_id == payer.id))
    if size > plan.people:
        raise Conflict(
            f"{plan.name} is for {plan.people} {'person' if plan.people == 1 else 'people'}, "
            f"but {payer.name} pays for {size}. Choose a bigger plan, or take someone out of the group."
        )


def cover(db: Session, payment: Payment, member: Member, plan_id: int, until: date) -> None:
    db.add(
        PaymentCover(
            payment_id=payment.id,
            member_id=member.id,
            expires_before=member.expires_on,
        )
    )
    member.expires_on = max(until, member.expires_on or until)
    member.plan_id = plan_id
    if member.state == "pending":
        member.state = "member"
    member.pass_version += 1


def uncover(db: Session, payment: Payment) -> None:
    """Undo, for a cancelled payment."""
    for c in db.scalars(select(PaymentCover).where(PaymentCover.payment_id == payment.id, PaymentCover.live)):
        _put_back(lock(db, Member, c.member_id), c.expires_before)
        c.live = False


def _put_back(member: Member, expires_on: date | None) -> None:
    member.expires_on = expires_on
    if expires_on is None and member.state == "member":
        member.state = "pending"
    member.pass_version += 1


def join(db: Session, gym: Gym, payer: Member, member: Member) -> None:
    if payer.id == member.id:
        raise Conflict("Choose another person.")
    payer, member = lock(db, Member, payer.id), lock(db, Member, member.id)
    if payer.payer_id:
        raise Conflict(f"Someone else already pays for {payer.name}.")
    if member.payer_id:
        raise Conflict(f"Someone else already pays for {member.name}.")
    if others(db, member):
        raise Conflict(f"{member.name} pays for other people. Take them out first.")
    if member.state not in ("pending", "member"):
        raise Conflict(f"{member.name} is {member.state}.")
    plan = db.get(Plan, payer.plan_id)
    if plan.people < 2 or len(others(db, payer)) + 1 >= plan.people:
        raise Conflict(f"{payer.name}'s plan, {plan.name}, has no free place.")
    bill = invoices.find_open(db, member)
    if bill and bill.paid:
        raise Conflict(f"{member.name} has paid part of their own bill. Cancel that payment first.")
    if bill:
        invoices.close_unpaid(bill, f"{payer.name} pays")
    member.payer_id = payer.id
    if payer.state == "member" and payer.expires_on >= today(gym.timezone):
        paid = db.scalar(
            select(Payment)
            .where(
                Payment.member_id == payer.id,
                Payment.cancelled_at.is_(None),
                Payment.period_end.is_not(None),
            )
            .order_by(Payment.id.desc())
            .limit(1)
        )
        if paid:
            cover(db, paid, member, payer.plan_id, payer.expires_on)
    db.flush()


def leave(db: Session, gym: Gym, member: Member) -> None:
    """They keep only the time they had paid for themself."""
    if not member.payer_id:
        raise Conflict(f"{member.name} pays for themself.")
    lock(db, Member, member.payer_id)
    member = lock(db, Member, member.id)
    if not member.payer_id:
        raise Conflict(f"{member.name} pays for themself.")
    covers = list(
        db.scalars(
            select(PaymentCover).where(PaymentCover.member_id == member.id, PaymentCover.live).order_by(PaymentCover.id)
        )
    )
    if covers:
        _put_back(member, covers[0].expires_before)
        for c in covers:
            c.live = False
    member.payer_id = None
    # Back to the plan they last had for themself, so their next bill is not for the whole group.
    own = db.scalar(select(Invoice.plan_id).where(Invoice.member_id == member.id).order_by(Invoice.id.desc()).limit(1))
    member.plan_id = own or member.plan_id
    db.flush()
