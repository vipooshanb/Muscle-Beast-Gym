"""Invoices, renewal requests and payment slips."""

import base64
import csv
import io
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.api.deps import Staff, StaffContext, staff_with
from app.core.time import add_months, day_start, today
from app.models import Invoice, Member, Payment, PaymentSlip, RenewalRequest, Ticket
from app.schemas.billing import (
    Answer,
    CancelInvoice,
    DecisionStatus,
    InvoiceEdit,
    InvoiceOut,
    InvoiceTotals,
    RenewalOut,
    SlipAnswer,
    SlipFile,
    SlipOut,
    Todo,
)
from app.schemas.common import Page
from app.services import invoices, push, renewals
from app.services.reports import in_branch

router = APIRouter(tags=["invoices"])
Cashier = staff_with("payments")
Approver = staff_with("approvals")
Corrector = staff_with("corrections")
InvoiceStatus = Literal["all", "open", "due", "part", "overdue", "paid", "cancelled"]
PageNo = Annotated[int, Query(ge=1)]
Size = Annotated[int, Query(ge=1, le=100)]


def _find(ctx: StaffContext, q: str, status: str, month: date | None, first: date | None, last: date | None):
    day, zone = today(ctx.gym.timezone), ctx.gym.timezone
    query = in_branch(select(Invoice), Invoice, ctx.branch_id).join(Member, Invoice.member_id == Member.id)
    is_open = Invoice.open_for.is_not(None)
    part, late = Invoice.paid > 0, Invoice.due_on < day
    rules = {
        "all": [],
        "open": [is_open],
        "due": [is_open, ~late, ~part],
        "part": [is_open, ~late, part],
        "overdue": [is_open, late],
        "paid": [~is_open, ~Invoice.cancelled],
        "cancelled": [Invoice.cancelled],
    }
    query = query.where(*rules[status])
    if q.strip():
        text = q.strip()
        match = [Member.name.icontains(text, autoescape=True), Invoice.plan_name.icontains(text, autoescape=True)]
        if text.isascii() and text.isdigit() and len(text) < 10:
            match.append(Invoice.number == int(text))
        query = query.where(or_(*match))
    if month:
        first, last = month.replace(day=1), add_months(month.replace(day=1), 1) - timedelta(days=1)
    if first:
        query = query.where(Invoice.created_at >= day_start(first, zone))
    if last:
        query = query.where(Invoice.created_at < day_start(last + timedelta(days=1), zone))
    return query, day


@router.get("/invoices")
def list_invoices(
    ctx: Cashier,
    q: str = "",
    status: InvoiceStatus = "all",
    month: date | None = None,
    first: date | None = None,
    last: date | None = None,
    page: PageNo = 1,
    size: Size = 50,
) -> Page[InvoiceOut]:
    query, day = _find(ctx, q, status, month, first, last)
    total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
    rows = ctx.db.scalars(query.order_by(Invoice.number.desc()).offset((page - 1) * size).limit(size))
    return Page(total=total, items=[InvoiceOut.of(i, day) for i in rows])


@router.get("/invoices/totals")
def invoice_totals(ctx: Cashier) -> InvoiceTotals:
    day, zone = today(ctx.gym.timezone), ctx.gym.timezone
    start = day_start(day, zone)
    count, taken = ctx.db.execute(
        in_branch(select(func.count(), func.coalesce(func.sum(Payment.amount), 0)), Payment, ctx.branch_id).where(
            Payment.cancelled_at.is_(None), Payment.paid_at >= start
        )
    ).one()
    late, owed = ctx.db.execute(
        in_branch(
            select(func.count(), func.coalesce(func.sum(Invoice.amount - Invoice.paid), 0)),
            Invoice,
            ctx.branch_id,
        ).where(Invoice.open_for.is_not(None), Invoice.due_on < day)
    ).one()
    new = ctx.db.scalar(in_branch(select(func.count()), Invoice, ctx.branch_id).where(Invoice.created_at >= start))
    return InvoiceTotals(payments_today=count, taken_today=int(taken), late=late, owed=int(owed), new_today=new)


def _cell(value) -> str:
    """Excel runs a cell that starts with = or + as a formula, and a member chooses their own name."""
    text = "" if value is None else str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@router.get("/invoices/export")
def export_invoices(
    ctx: Cashier,
    q: str = "",
    status: InvoiceStatus = "all",
    month: date | None = None,
    first: date | None = None,
    last: date | None = None,
) -> str:
    query, day = _find(ctx, q, status, month, first, last)
    out = io.StringIO()
    sheet = csv.writer(out)
    sheet.writerow(
        ["Invoice", "Member", "Phone", "Plan", "Months", "Created", "Due", "Amount", "Paid", "Left", "Status"]
        + ["Days late", "Plan from", "Plan until"]
    )
    for i in ctx.db.scalars(query.order_by(Invoice.number.desc())):
        o = InvoiceOut.of(i, day)
        row = [o.number, o.member, o.phone, o.plan, o.months, f"{o.created_at:%Y-%m-%d}", o.due_on, o.amount, o.paid]
        sheet.writerow([_cell(v) for v in [*row, o.left, o.status, o.days_late, o.period_start, o.period_end]])
    return out.getvalue()


@router.put("/invoices/{id}")
def edit_invoice(id: int, body: InvoiceEdit, ctx: Corrector) -> InvoiceOut:
    invoice = ctx.get(Invoice, id)
    before = invoice.amount
    invoices.edit(ctx.db, invoice, body.amount, body.due_on, body.note)
    ctx.log(f"Changed invoice {invoice.number} of {invoice.member.name}: Rs {before:,} to Rs {invoice.amount:,}")
    ctx.db.commit()
    return InvoiceOut.of(invoice, today(ctx.gym.timezone))


@router.post("/invoices/{id}/cancel")
def cancel_invoice(id: int, body: CancelInvoice, ctx: Corrector) -> InvoiceOut:
    invoice = ctx.get(Invoice, id)
    invoices.cancel(ctx.db, invoice, body.reason)
    ctx.log(f"Cancelled invoice {invoice.number} of {invoice.member.name}: {body.reason}")
    ctx.db.commit()
    return InvoiceOut.of(invoice, today(ctx.gym.timezone))


def _requests(ctx: StaffContext, model, status: str, page: int, size: int):
    """Waiting ones first come first served, answered ones newest first."""
    query = select(model).join(Member, model.member_id == Member.id)
    if ctx.branch_id:
        query = query.where(Member.branch_id == ctx.branch_id)
    if status != "all":
        query = query.where(model.status == status)
    total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
    order = model.id.asc() if status == "waiting" else model.id.desc()
    return total, ctx.db.scalars(query.order_by(order).offset((page - 1) * size).limit(size))


@router.get("/renewals")
def list_renewals(
    ctx: Approver, status: DecisionStatus = "waiting", page: PageNo = 1, size: Size = 50
) -> Page[RenewalOut]:
    total, rows = _requests(ctx, RenewalRequest, status, page, size)
    return Page(total=total, items=[RenewalOut.of(r) for r in rows])


@router.post("/renewals/{id}/answer")
def answer_renewal(id: int, body: Answer, ctx: Approver) -> RenewalOut:
    ctx.get(RenewalRequest, id)
    request = renewals.answer_renewal(ctx.db, ctx.gym, id, body.approve, ctx.user.name, body.reason)
    ctx.log(f"{'Approved' if body.approve else 'Rejected'} the renewal request of {request.member.name}")
    ctx.db.commit()
    message = (
        push.Message(
            "Renewal approved",
            f"Your bill for {request.plan.name} is ready. Pay at reception or send a bank slip.",
            "/member/pay",
            "renewal",
        )
        if body.approve
        else push.Message("Renewal not approved", body.reason, "/member/pay", "renewal")
    )
    push.to_members(ctx.db, [request.member_id], message)
    return RenewalOut.of(request)


@router.get("/slips")
def list_slips(ctx: Approver, status: DecisionStatus = "waiting", page: PageNo = 1, size: Size = 50) -> Page[SlipOut]:
    total, rows = _requests(ctx, PaymentSlip, status, page, size)
    return Page(total=total, items=[SlipOut.of(s) for s in rows])


@router.get("/slips/{id}/file")
def read_slip(id: int, ctx: Approver) -> SlipFile:
    slip = ctx.get(PaymentSlip, id)
    return SlipFile(type=slip.file_type, data=base64.b64encode(slip.file).decode())


@router.post("/slips/{id}/answer")
def answer_slip(id: int, body: SlipAnswer, ctx: Approver) -> SlipOut:
    ctx.get(PaymentSlip, id)
    slip, payment = renewals.answer_slip(
        ctx.db, ctx.gym, ctx.desk, id, body.approve, ctx.user.name, body.reason, body.amount
    )
    if payment:
        ctx.log(f"Approved the slip of {slip.member.name}, Rs {payment.amount:,} (receipt {payment.receipt_no})")
    else:
        ctx.log(f"Rejected the payment slip of {slip.member.name}: {body.reason}")
    ctx.db.commit()
    if payment:
        until = f" Paid until {push.show_day(payment.period_end)}." if payment.period_end else ""
        message = push.Message("Bank slip approved", f"Rs {payment.amount:,} received.{until}", "/member", "slip")
    else:
        message = push.Message("Bank slip not accepted", body.reason, "/member/pay", "slip")
    push.to_members(ctx.db, [slip.member_id], message)
    return SlipOut.of(slip)


@router.get("/todo")
def todo(ctx: Staff) -> Todo:
    """The numbers on the bell and in the menu, only for the parts this person can open."""

    def waiting(model):
        return _requests(ctx, model, "waiting", 1, 1)[0] if ctx.can("approvals") else 0

    pending = in_branch(select(func.count(Member.id)), Member, ctx.branch_id).where(Member.state == "pending")
    questions = select(func.count(Ticket.id)).where(Ticket.status == "open", ~Ticket.answered)
    return Todo(
        registrations=ctx.db.scalar(pending) if ctx.can("members") else 0,
        renewals=waiting(RenewalRequest),
        slips=waiting(PaymentSlip),
        tickets=ctx.db.scalar(questions) if ctx.can("tickets") else 0,
    )
