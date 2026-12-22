from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.time import today
from app.models import AccessEvent, Gym, Member, Payment
from app.services.rules import status

from .billing import InvoiceOut, RenewalOut, SlipOut
from .common import (
    Name,
    OptionalText,
    Out,
    Password,
    PayMethod,
    Utc,
    text,
)
from .site import PlanPublic


# --- Members ---
class MemberIn(BaseModel):
    name: Name
    phone: str = Field(max_length=30)
    plan_id: int
    branch_id: int | None = None


class MemberEdit(BaseModel):
    name: Name
    phone: str = Field(max_length=30)
    branch_id: int


class StateIn(BaseModel):
    action: Literal["block", "unblock", "reject"]


class PasswordIn(BaseModel):
    password: Password


class ImportIn(BaseModel):
    csv: str = Field(max_length=2_000_000)


class ImportOut(BaseModel):
    added: int
    problems: list[str]


class MemberOut(BaseModel):
    id: int
    name: str
    phone: str
    status: str
    plan: str
    plan_id: int
    months: int
    price: int
    branch: str
    branch_id: int
    payer_id: int | None
    expires_on: date | None
    finger_no: int | None
    created_at: Utc

    @classmethod
    def of(cls, m: Member, gym: Gym):
        return cls(
            id=m.id,
            name=m.name,
            phone=m.phone,
            status=status(m, today(gym.timezone)),
            plan=m.plan.name,
            plan_id=m.plan_id,
            months=m.plan.months,
            price=m.plan.price,
            branch=m.branch.name,
            branch_id=m.branch_id,
            payer_id=m.payer_id,
            expires_on=m.expires_on,
            finger_no=m.finger_no,
            created_at=m.created_at,
        )


# --- Payments ---
class PayIn(BaseModel):
    member_id: int
    plan_id: int
    method: PayMethod
    amount: int | None = Field(None, ge=0, le=10_000_000)  # empty = all that is left
    request_id: str | None = Field(None, max_length=64)


class CancelIn(BaseModel):
    reason: text(200)


class PaymentOut(BaseModel):
    id: int
    receipt_no: int
    invoice_no: int
    member_id: int
    member: str
    plan: str
    months: int
    amount: int
    method: str
    period_start: date | None  # empty for a part payment
    period_end: date | None
    taken_by: str
    paid_at: Utc
    cancelled_by: str | None
    cancel_reason: str | None

    @classmethod
    def of(cls, p: Payment):
        return cls(
            id=p.id,
            receipt_no=p.receipt_no,
            invoice_no=p.invoice.number,
            member_id=p.member_id,
            member=p.member.name,
            plan=p.plan_name,
            months=p.months,
            amount=p.amount,
            method=p.method,
            period_start=p.period_start,
            period_end=p.period_end,
            taken_by=p.taken_by,
            paid_at=p.paid_at,
            cancelled_by=p.cancelled_by,
            cancel_reason=p.cancel_reason,
        )


# --- Door ---
Direction = Literal["in", "out"]


class CheckIn(BaseModel):
    method: Literal["qr", "finger", "desk"]
    code: str = Field(max_length=200)
    direction: Direction = "in"


class DoorEventOut(BaseModel):
    id: int
    member_id: int | None
    staff: bool
    name: str | None
    plan: str | None
    expires_on: date | None
    branch: str
    method: str
    direction: str
    granted: bool
    reason: str
    at: Utc

    @classmethod
    def of(cls, e: AccessEvent):
        m = e.member
        return cls(
            id=e.id,
            member_id=e.member_id,
            staff=e.employee_id is not None,
            name=m.name if m else e.employee.name if e.employee else None,
            plan=m.plan.name if m else None,
            expires_on=m.expires_on if m else None,
            branch=e.branch.name,
            method=e.method,
            direction=e.direction,
            granted=e.granted,
            reason=e.reason,
            at=e.at,
        )


class PersonRef(BaseModel):
    id: int
    name: str


class AttendanceOut(BaseModel):
    people: int
    inside: list[DoorEventOut]
    unknown: int
    month: int
    visits: list[DoorEventOut]
    visit_hours: int = settings.visit_hours


class MemberVisits(BaseModel):
    id: int
    name: str
    expires_on: date | None
    visits: int
    last: Utc | None


class AssignmentRef(BaseModel):
    assignment_id: int
    program_id: int
    kind: str
    name: str
    active_days: int


class JoinIn(BaseModel):
    member_id: int


class MemberDetail(MemberOut):
    bill: InvoiceOut | None
    payer: PersonRef | None
    group: list[PersonRef]
    group_size: int
    programs: list[AssignmentRef]
    payments: list[PaymentOut]
    visits: list[DoorEventOut]


class DeviceScanIn(BaseModel):
    method: Literal["qr", "finger"]
    code: str = Field(max_length=200)
    direction: Direction = "in"  # "out" for a reader at the exit


class DeviceScanOut(BaseModel):
    open: bool
    message: str
    name: str | None


class PortalOut(BaseModel):
    gym: str
    phone: str
    features: list[str]
    member: MemberOut
    qr: str | None  # empty when the gym turned it off
    opens_door: bool
    bank_details: str
    bill: InvoiceOut | None
    payer: str | None
    group: list[str]
    plans: list[PlanPublic]
    renewal: RenewalOut | None
    slip: SlipOut | None
    payments: list[PaymentOut]
    visits: list[DoorEventOut]
    month_visits: int  # this calendar month


# --- Plans ---
class PlanIn(BaseModel):
    name: text(60)
    months: int = Field(ge=1, le=24)
    price: int = Field(ge=0, le=10_000_000)
    people: int = Field(1, ge=1, le=20)
    note: OptionalText = ""
    public: bool = True
    active: bool = True


class PlanOut(BaseModel):
    id: int
    name: str
    months: int
    price: int
    people: int
    note: str
    public: bool
    active: bool
    members: int


# --- Business ---
class ExpenseIn(BaseModel):
    label: Name
    category: Literal["Rent", "Salaries", "Electricity", "Equipment", "Other"]
    amount: int = Field(gt=0, le=100_000_000)
    spent_on: date


class ExpenseOut(Out):
    id: int
    label: str
    category: str
    amount: int
    spent_on: date


class MonthAmount(BaseModel):
    month: date
    amount: int


class DayCount(BaseModel):
    day: date
    count: int


class PeriodOut(BaseModel):
    """The numbers for the period picked at the top of the overview."""

    joined: int
    joined_before: int  # in the same length of time just before
    visits: int
    taken: int | None  # needs reports
    new_members: list[DayCount]
    weekly: bool  # each point is a week


class PlanCount(BaseModel):
    plan: str
    count: int


class OverviewOut(BaseModel):
    total: int
    active: int
    expired: int
    expiring: int
    pending: int
    new_this_month: int
    visits_today: int
    visits_yesterday: int
    taken_today: int | None
    attendance: list[DayCount]
    check_ins: list[DoorEventOut]
    period: PeriodOut
    recent: list[PaymentOut] | None
    mix: list[PlanCount]
    revenue: list[MonthAmount] | None  # needs reports
    expiring_days: int = settings.expiring_days


class ReportMonth(BaseModel):
    month: date
    income: int
    expenses: int


class ReportOut(BaseModel):
    months: list[ReportMonth]
    methods: list[tuple[str, int]]
    plans: list[tuple[str, int]]
