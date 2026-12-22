from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.db.base import Base

from .types import PK, Moment


class Ticket(Base):
    """A question or problem from a member, or one that staff write down."""

    __tablename__ = "tickets"
    __table_args__ = (Index(None, "status", "updated_at"),)
    id: Mapped[PK]
    member_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"), index=True)  # None = staff made it
    subject: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(10), default="open")  # open | closed
    answered: Mapped[bool] = mapped_column(default=False)  # the last message is from staff
    created_by: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    messages: Mapped[list["TicketMessage"]] = relationship(order_by="TicketMessage.id", viewonly=True)


class TicketMessage(Base):
    __tablename__ = "ticket_messages"
    id: Mapped[PK]
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    author: Mapped[str] = mapped_column(String(120))
    from_staff: Mapped[bool]
    text: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
