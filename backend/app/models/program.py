from datetime import date, datetime

from sqlalchemy import JSON, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .membership import Member
from .types import PK, Moment


class Program(Base):
    """A workout plan or a meal plan. "Program" in the code, because "plan" is a membership plan."""

    __tablename__ = "programs"
    __table_args__ = (Index(None, "kind"),)
    id: Mapped[PK]
    kind: Mapped[str] = mapped_column(String(10))  # workout | meal
    name: Mapped[str] = mapped_column(String(80))
    note: Mapped[str] = mapped_column(String(300), default="")
    days: Mapped[list] = mapped_column(JSON)  # checked by schemas/programs.py
    archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)


class Assignment(Base):
    """A member following a program. One workout and one meal plan at a time."""

    __tablename__ = "assignments"
    __table_args__ = (UniqueConstraint("member_id", "kind", "live"),)
    id: Mapped[PK]
    program_id: Mapped[int] = mapped_column(ForeignKey("programs.id"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id"))
    kind: Mapped[str] = mapped_column(String(10))
    live: Mapped[bool | None] = mapped_column(default=True)  # True, then empty when it ends
    starts_on: Mapped[date]
    given_by: Mapped[str] = mapped_column(String(120))
    program: Mapped[Program] = relationship(viewonly=True)
    member: Mapped[Member] = relationship(viewonly=True)


class Tick(Base):
    """One exercise or meal the member marked as done on one day."""

    __tablename__ = "ticks"
    __table_args__ = (UniqueConstraint("assignment_id", "done_on", "item_id"),)
    id: Mapped[PK]
    assignment_id: Mapped[int] = mapped_column(ForeignKey("assignments.id"))
    item_id: Mapped[str] = mapped_column(String(12))
    done_on: Mapped[date]
