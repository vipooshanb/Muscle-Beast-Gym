from datetime import datetime

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .business import Employee
from .gym import Branch
from .membership import Member
from .types import PK, Moment


class AccessEvent(Base):
    """Every try at the door. The granted ones are the attendance record."""

    __tablename__ = "access_events"
    __table_args__ = (
        Index(None, "at"),
        Index(None, "member_id", "at"),
    )
    id: Mapped[PK]
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"))
    member_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    direction: Mapped[str] = mapped_column(String(3), default="in", server_default="in")  # in | out
    method: Mapped[str] = mapped_column(String(10))  # qr | finger | desk
    granted: Mapped[bool]
    reason: Mapped[str] = mapped_column(String(120))
    at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    member: Mapped[Member | None] = relationship(viewonly=True)
    employee: Mapped[Employee | None] = relationship(viewonly=True)
    branch: Mapped[Branch] = relationship(viewonly=True)
