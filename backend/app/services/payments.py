from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid
from app.core.time import local_date, utcnow
from app.models import Branch, Gym, Invoice, Member, Payment, Plan

from . import groups, invoices
from .locks import lock
from .rules import period


def take_payment(
    db: Session,
    gym: Gym,
    member: Member,
    plan: Plan,
    method: str,
    branch: Branch,
    by: str,
    request_id: str | None = None,
    at: datetime | None = None,
    amount: int | None = None,
) -> Payment:
    """Pays the member's bill, or part of it. With no amount, pays all that is left."""
    member = lock(db, Member, member.id)
    if request_id:
        done = db.scalar(select(Payment).where(Payment.request_id == request_id))
        if done:
            return done  # the same click arrived twice
    if member.state == "blocked":
        raise Conflict(f"{member.name} is blocked. Unblock them before taking a payment.")
    if member.payer_id:
        payer = db.get(Member, member.payer_id)
        raise Conflict(f"{payer.name} pays for {member.name}. Take the payment from {payer.name}.")
    groups.check_size(db, member, plan)

    at = at or utcnow()
    invoice = invoices.bill_for(db, gym, member, plan, at)
    left = invoice.amount - invoice.paid
    amount = left if amount is None else amount
    if amount > left:
        raise Invalid(f"Only Rs {left:,} is left to pay on this bill.")
    if amount <= 0 < left:
        raise Invalid("Enter the amount received.")

    lock(db, Gym, gym.id)  # one receipt number at a time
    last = db.scalar(select(func.max(Payment.receipt_no))) or 0
    payment = Payment(
        branch_id=branch.id,
        member_id=member.id,
        invoice_id=invoice.id,
        receipt_no=last + 1,
        request_id=request_id,
        plan_name=invoice.plan_name,
        months=invoice.months,
        amount=amount,
        method=method,
        expires_before=member.expires_on,
        taken_by=by,
        paid_at=at,
    )
    db.add(payment)
    invoice.paid += amount
    if invoice.paid == invoice.amount:
        start, end = period(member.expires_on, local_date(at, gym.timezone), invoice.months)
        payment.period_start = invoice.period_start = start
        payment.period_end = invoice.period_end = end
        invoice.open_for = None
        member.plan_id, member.expires_on, member.state = invoice.plan_id, end, "member"
        db.flush()
        for other in groups.others(db, member, locked=True):
            groups.cover(db, payment, other, invoice.plan_id, end)
    member.pass_version += 1  # new QR code; the old one stops working
    db.flush()
    return payment


def cancel_payment(db: Session, payment: Payment, reason: str, by: str) -> Payment:
    """Puts the member, and anyone this payment covered, back to how they were before it."""
    member = lock(db, Member, payment.member_id)
    db.refresh(payment)
    if payment.cancelled_at:
        raise Conflict("This payment is already cancelled.")
    newest = db.scalar(
        select(func.max(Payment.id)).where(Payment.member_id == member.id, Payment.cancelled_at.is_(None))
    )
    if newest != payment.id:
        raise Conflict(f"Cancel the newest payment of {member.name} first.")
    payment.cancelled_at, payment.cancelled_by, payment.cancel_reason = utcnow(), by, reason

    invoice = db.get(Invoice, payment.invoice_id, populate_existing=True)
    invoice.paid -= payment.amount
    if payment.period_end:  # this payment had started the plan
        later = invoices.find_open(db, member)  # a bill for the month after, which no longer exists
        if later:
            invoices.close_unpaid(later, f"Receipt {payment.receipt_no} was cancelled")
            db.flush()
        invoice.period_start = invoice.period_end = None
        member.expires_on = payment.expires_before
        if member.expires_on is None and member.state == "member":
            member.state = "pending"
        groups.uncover(db, payment)
        if member.payer_id:  # somebody else pays for them now
            invoices.close_unpaid(invoice, "Somebody else pays")
        else:
            invoice.open_for = member.id
    member.pass_version += 1
    db.flush()
    return payment
