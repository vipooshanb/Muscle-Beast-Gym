from datetime import date
from typing import Literal

from pydantic import Base64Bytes, BaseModel, Field

from app.models import Invoice, PaymentSlip, RenewalRequest
from app.services.invoices import status

from .common import OptionalText, Utc, text


class InvoiceOut(BaseModel):
    id: int
    number: int
    member_id: int
    member: str
    phone: str
    joined: Utc
    plan_id: int
    plan: str
    months: int
    amount: int
    paid: int
    left: int
    due_on: date
    period_start: date | None
    period_end: date | None
    status: str
    days_late: int
    note: str
    created_at: Utc

    @classmethod
    def of(cls, i: Invoice, day: date):
        state = status(i, day)
        return cls(
            id=i.id,
            number=i.number,
            member_id=i.member_id,
            member=i.member.name,
            phone=i.member.phone,
            joined=i.member.created_at,
            plan_id=i.plan_id,
            plan=i.plan_name,
            months=i.months,
            amount=i.amount,
            paid=i.paid,
            left=i.amount - i.paid if i.open_for else 0,
            due_on=i.due_on,
            period_start=i.period_start,
            period_end=i.period_end,
            status=state,
            days_late=(day - i.due_on).days if state == "overdue" else 0,
            note=i.note,
            created_at=i.created_at,
        )


class InvoiceEdit(BaseModel):
    amount: int = Field(ge=0, le=10_000_000)
    due_on: date
    note: OptionalText = ""


class InvoiceTotals(BaseModel):
    taken_today: int
    payments_today: int
    late: int
    owed: int
    new_today: int


class Answer(BaseModel):
    approve: bool
    reason: OptionalText = ""


class SlipAnswer(Answer):
    amount: int | None = Field(None, gt=0, le=10_000_000)


class RenewalIn(BaseModel):
    plan_id: int


class RenewalOut(BaseModel):
    id: int
    member_id: int
    member: str
    plan: str
    months: int
    price: int
    now_plan: str
    expires_on: date | None
    status: str
    reason: str
    decided_by: str | None
    created_at: Utc

    @classmethod
    def of(cls, r: RenewalRequest):
        return cls(
            id=r.id,
            member_id=r.member_id,
            member=r.member.name,
            plan=r.plan.name,
            months=r.plan.months,
            price=r.plan.price,
            now_plan=r.member.plan.name,
            expires_on=r.member.expires_on,
            status=r.status,
            reason=r.reason,
            decided_by=r.decided_by,
            created_at=r.created_at,
        )


class SlipIn(BaseModel):
    amount: int = Field(gt=0, le=10_000_000)
    note: OptionalText = ""
    file: Base64Bytes = Field(max_length=5_000_000)


class SlipOut(BaseModel):
    id: int
    member_id: int
    member: str
    invoice_no: int
    plan: str
    left: int
    amount: int
    note: str
    status: str
    reason: str
    decided_by: str | None
    created_at: Utc

    @classmethod
    def of(cls, s: PaymentSlip):
        return cls(
            id=s.id,
            member_id=s.member_id,
            member=s.member.name,
            invoice_no=s.invoice.number,
            plan=s.invoice.plan_name,
            left=s.invoice.amount - s.invoice.paid if s.invoice.open_for else 0,
            amount=s.amount,
            note=s.note,
            status=s.status,
            reason=s.reason,
            decided_by=s.decided_by,
            created_at=s.created_at,
        )


class SlipFile(BaseModel):
    type: str
    data: str  # base64


class Todo(BaseModel):
    """Things waiting for the gym, for the bell."""

    registrations: int
    renewals: int
    slips: int
    tickets: int


DecisionStatus = Literal["waiting", "approved", "rejected", "all"]
Reason = text(200)


class CancelInvoice(BaseModel):
    reason: Reason
