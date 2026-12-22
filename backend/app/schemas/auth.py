from typing import Literal

from pydantic import BaseModel, Field

from .common import Name, Password
from .site import BranchOut


class RegisterIn(BaseModel):
    name: Name
    phone: str = Field(max_length=30)
    password: Password
    plan_id: int
    branch_id: int


class LoginIn(BaseModel):
    login: str = Field(max_length=200)
    password: str = Field(max_length=200)


class ChangePasswordIn(BaseModel):
    current: str = Field(max_length=200)
    new: Password


class MeOut(BaseModel):
    role: Literal["owner", "reception", "member"]
    name: str
    features: list[str]  # what is turned on. Empty for the owner, who can do everything
    branches: list[BranchOut] = []
    fixed_branch: int | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int  # seconds
    me: MeOut
