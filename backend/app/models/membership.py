from datetime import date, datetime

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .gym import Branch
from .types import PK, Moment


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[PK]
    name: Mapped[str] = mapped_column(String(60))
    months: Mapped[int]
    price: Mapped[int]  # whole rupees
    people: Mapped[int] = mapped_column(default=1, server_default="1")  # 2 = couple, 3 or more = group
    public: Mapped[bool] = mapped_column(default=True, server_default="1")  # on the website
    note: Mapped[str] = mapped_column(String(200), default="")
    active: Mapped[bool] = mapped_column(default=True)


class Member(Base):
    __tablename__ = "members"
    __table_args__ = (
        UniqueConstraint("phone"),
        UniqueConstraint("finger_no"),
        Index(None, "state", "expires_on"),
    )
    id: Mapped[PK]
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str | None] = mapped_column(String(200))
    state: Mapped[str] = mapped_column(String(20), default="pending")  # pending | member | blocked | rejected
    expires_on: Mapped[date | None]  # the last paid day
    payer_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"))  # who pays, in a group plan
    finger_no: Mapped[int | None]  # the number on the reader; never the fingerprint itself
    pass_version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    plan: Mapped[Plan] = relationship(viewonly=True)
    branch: Mapped[Branch] = relationship(viewonly=True)


class Payment(Base):
    """Never deleted. A mistake is cancelled, and both the payment and the reason stay on record."""

    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("receipt_no"),
        UniqueConstraint("request_id"),
        Index(None, "paid_at"),
    )
    id: Mapped[PK]
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"))
    receipt_no: Mapped[int]
    request_id: Mapped[str | None] = mapped_column(String(64))  # stops a double click charging twice
    plan_name: Mapped[str] = mapped_column(String(60))  # copied, so a new price does not rewrite history
    months: Mapped[int]
    amount: Mapped[int]
    method: Mapped[str] = mapped_column(String(20))
    period_start: Mapped[date | None]  # empty for a part payment: the plan starts with the last one
    period_end: Mapped[date | None]
    expires_before: Mapped[date | None]  # what the member had before, to undo a cancelled payment
    taken_by: Mapped[str] = mapped_column(String(120))
    paid_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    cancelled_at: Mapped[datetime | None] = mapped_column(Moment)
    cancelled_by: Mapped[str | None] = mapped_column(String(120))
    cancel_reason: Mapped[str | None] = mapped_column(String(200))
    invoice: Mapped["Invoice"] = relationship(  # noqa: F821
        viewonly=True
    )
    member: Mapped[Member] = relationship(viewonly=True)
