from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .common import Email, Name, OptionalText, Password, Role
from .gym import DoorEventOut, ExpenseOut


class StaffEdit(BaseModel):
    name: Name
    phone: str = Field("", max_length=30)
    position: str = Field("", max_length=60)
    department: str = Field("", max_length=60)
    salary: int = Field(0, ge=0, le=10_000_000)
    branch_id: int | None = None
    joined_on: date | None = None


class LoginFor(BaseModel):
    email: Email
    password: Password
    role: Role


class StaffIn(StaffEdit):
    """With an email, a password and a role, the new person can also log in."""

    email: Email | Literal[""] = ""
    password: Password | Literal[""] = ""
    role: Role | None = None

    @model_validator(mode="after")
    def _login(self):
        if self.role and not (self.email and self.password):
            raise ValueError("a login needs an email and a password")
        return self


class StaffOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    position: str
    department: str
    salary: int
    branch_id: int | None
    branch: str | None
    joined_on: date
    active: bool
    finger_no: int | None
    role: Role | None
    you: bool


class StaffDetail(StaffOut):
    salaries: list[ExpenseOut]
    visits: list[DoorEventOut]


class SalaryIn(BaseModel):
    amount: int = Field(gt=0, le=10_000_000)
    spent_on: date
    note: OptionalText = ""
