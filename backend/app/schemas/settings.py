from typing import Literal

from pydantic import BaseModel, Field

from .common import Email, Name, OptionalText, Out, ShortName, Utc
from .site import BranchOut


class SettingsIn(BaseModel):
    name: Name
    phone: str = Field(max_length=30)
    email: Email | Literal[""] = ""
    grace_days: int = Field(ge=0, le=30)
    any_branch: bool
    bank_details: str = Field("", max_length=300)


class BranchIn(BaseModel):
    name: ShortName
    address: OptionalText = ""


class DeviceKeyOut(BaseModel):
    device_key: str


class FeatureIn(BaseModel):
    portal: Literal["reception", "member"]
    key: str = Field(max_length=20)
    on: bool


class FeatureOut(BaseModel):
    key: str
    label: str
    help: str
    on: bool


class LogOut(Out):
    id: int
    who: str
    what: str
    at: Utc


class SettingsOut(SettingsIn):
    branches: list[BranchOut]
    features: dict[str, list[FeatureOut]]
    log: list[LogOut]
