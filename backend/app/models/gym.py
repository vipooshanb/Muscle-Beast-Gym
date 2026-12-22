from datetime import date

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

from .types import PK


class Gym(Base):
    """The gym's own details and rules. This table has one row."""

    __tablename__ = "gym"
    id: Mapped[PK]
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    timezone: Mapped[str] = mapped_column(String(40), default="Asia/Colombo")
    grace_days: Mapped[int] = mapped_column(default=0)  # days the door still opens after the plan ends
    any_branch: Mapped[bool] = mapped_column(default=True)  # may members use every branch?
    bank_details: Mapped[str] = mapped_column(String(300), default="")  # shown to members who pay by bank
    invoiced_on: Mapped[date | None]  # the last day renewal invoices were made


class Branch(Base):
    __tablename__ = "branches"
    id: Mapped[PK]
    name: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(200), default="")
    device_key_hash: Mapped[str] = mapped_column(String(64), unique=True)  # for the scanner at the door


class FeatureSwitch(Base):
    """What the owner turned on or off for reception and members. No row means the default in data/features.py."""

    __tablename__ = "feature_switches"
    portal: Mapped[str] = mapped_column(String(10), primary_key=True)  # reception | member
    feature: Mapped[str] = mapped_column(String(20), primary_key=True)
    enabled: Mapped[bool]
