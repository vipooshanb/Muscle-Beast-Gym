from datetime import date, datetime

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.mysql import MEDIUMBLOB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .membership import Member, Plan
from .types import PK, Moment


class Invoice(Base):
    """A bill for one plan. The plan starts when the whole amount is paid."""

    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint("number"),
        Index(None, "due_on"),
        Index(None, "member_id", "due_on"),
    )
    id: Mapped[PK]
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    number: Mapped[int]
    plan_name: Mapped[str] = mapped_column(String(60))
    months: Mapped[int]
    amount: Mapped[int]
    paid: Mapped[int] = mapped_column(default=0)
    due_on: Mapped[date]
    period_start: Mapped[date | None]
    period_end: Mapped[date | None]
    # The member's id while money is owed, then empty. Unique, so nobody can have two open bills.
    open_for: Mapped[int | None] = mapped_column(unique=True)
    cancelled: Mapped[bool] = mapped_column(default=False)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    member: Mapped[Member] = relationship(viewonly=True)


class PaymentCover(Base):
    """The other people in a couple or family plan that a payment also paid for."""

    __tablename__ = "payment_covers"
    __table_args__ = (UniqueConstraint("payment_id", "member_id"),)
    id: Mapped[PK]
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    expires_before: Mapped[date | None]
    live: Mapped[bool] = mapped_column(default=True)  # False once cancelled, or once they left the group


class RenewalRequest(Base):
    """A member asks in the portal to renew, maybe with another plan."""

    __tablename__ = "renewal_requests"
    id: Mapped[PK]
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    status: Mapped[str] = mapped_column(String(10), default="waiting")  # waiting | approved | rejected
    waiting_for: Mapped[int | None] = mapped_column(unique=True)  # one waiting request per member
    reason: Mapped[str] = mapped_column(String(200), default="")
    decided_by: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    member: Mapped[Member] = relationship(viewonly=True)
    plan: Mapped[Plan] = relationship(viewonly=True)


class PaymentSlip(Base):
    """A photo of a bank transfer. It counts as paid only after someone at the gym approves it."""

    __tablename__ = "payment_slips"
    id: Mapped[PK]
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"))
    amount: Mapped[int]
    note: Mapped[str] = mapped_column(String(200), default="")
    file_type: Mapped[str] = mapped_column(String(30))
    file: Mapped[bytes] = mapped_column(MEDIUMBLOB, deferred=True)
    status: Mapped[str] = mapped_column(String(10), default="waiting")  # waiting | approved | rejected
    waiting_for: Mapped[int | None] = mapped_column(unique=True)
    reason: Mapped[str] = mapped_column(String(200), default="")
    decided_by: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    member: Mapped[Member] = relationship(viewonly=True)
    invoice: Mapped[Invoice] = relationship(viewonly=True)
