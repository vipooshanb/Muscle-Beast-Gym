from datetime import datetime

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.db.base import Base

from .types import PK, Moment


class User(Base):
    """A staff login: the owner or reception. Members log in with their own row in "members"."""

    __tablename__ = "users"
    id: Mapped[PK]
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))  # owner | reception
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"))  # None = every branch
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)


class LoginSession(Base):
    """One logged-in browser or phone. The refresh token changes at every use; only its hash is stored."""

    __tablename__ = "login_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    member_id: Mapped[int | None] = mapped_column(ForeignKey("members.id"), index=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True)
    previous_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    refreshed_at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(Moment, index=True)


class Attempt(Base):
    """Wrong passwords and registrations, counted to slow down abuse. Works across several servers."""

    __tablename__ = "attempts"
    __table_args__ = (Index(None, "subject", "at"),)
    id: Mapped[PK]
    subject: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(Moment, default=utcnow)
