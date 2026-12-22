from datetime import date, datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .types import PK, Moment
from .user import User


class Employee(Base):
    """Someone who works at the gym. Only some of them can log in; the ones with a user."""

    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("finger_no"),
        UniqueConstraint("user_id"),
    )
    id: Mapped[PK]
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"))  # None = every branch
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200), default="")
    phone: Mapped[str] = mapped_column(String(20), default="")
    position: Mapped[str] = mapped_column(String(60), default="")
    department: Mapped[str] = mapped_column(String(60), default="")
    salary: Mapped[int] = mapped_column(default=0)  # each month, in rupees
    joined_on: Mapped[date]
    active: Mapped[bool] = mapped_column(default=True)
    finger_no: Mapped[int | None]  # from the same numbers as members, because they share the reader
    user: Mapped[User | None] = relationship()


class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[PK]
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))  # for a salary
    label: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(40))
    amount: Mapped[int]
    spent_on: Mapped[date]


class AuditLog(Base):
    """Who changed what."""

    __tablename__ = "audit_log"
    id: Mapped[PK]
    who: Mapped[str] = mapped_column(String(120))
    what: Mapped[str] = mapped_column(String(300))
    at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
