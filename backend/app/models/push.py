from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.db.base import Base

from .types import PK, Moment


class PushSubscription(Base):
    """One phone or browser that agreed to get notifications, for one person."""

    __tablename__ = "push_subscriptions"
    id: Mapped[PK]
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    member_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"), index=True)
    endpoint: Mapped[str] = mapped_column(
        String(500), unique=True
    )  # the phone's own address at Google, Apple or Mozilla
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
