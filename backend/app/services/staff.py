"""People who work at the gym, and which of them can log in."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid
from app.core.security import hash_password
from app.core.text import phone_or_none
from app.core.time import today
from app.models import Employee, Gym, User

from .auth import end_all_sessions


def add_employee(
    db: Session,
    gym: Gym,
    *,
    name: str,
    email: str = "",
    phone: str = "",
    position: str = "",
    department: str = "",
    salary: int = 0,
    branch_id: int | None = None,
    joined_on: date | None = None,
) -> Employee:
    employee = Employee(
        name=name,
        email=email,
        phone=_phone(phone),
        position=position,
        department=department,
        salary=salary,
        branch_id=branch_id,
        joined_on=joined_on or today(gym.timezone),
    )
    db.add(employee)
    db.flush()
    return employee


def _phone(raw: str) -> str:
    phone = phone_or_none(raw)
    if raw.strip() and not phone:
        raise Invalid("Enter a 10-digit phone number, like 077 123 4567.")
    return phone or ""


def edit_employee(db: Session, employee: Employee, values: dict) -> None:
    for field, value in {**values, "phone": _phone(values["phone"])}.items():
        setattr(employee, field, value)
    if employee.user and employee.user.role == "reception":
        employee.user.branch_id = employee.branch_id


def give_login(db: Session, employee: Employee, email: str, password: str, role: str) -> None:
    """The owner sees every branch. Reception sees the branch they work in."""
    if employee.user and employee.user.active:
        raise Conflict(f"{employee.name} can already log in.")
    user = db.scalar(select(User).where(User.email == email))
    if user and user.id != employee.user_id:
        raise Conflict("This email already has a login. Use another one.")
    user = employee.user or User(name=employee.name)
    user.email, user.password_hash, user.role = email, hash_password(password), role
    user.branch_id, user.active = employee.branch_id if role == "reception" else None, True
    db.add(user)
    db.flush()
    employee.email, employee.user = email, user
    db.flush()


def remove_login(db: Session, employee: Employee) -> None:
    if employee.user:
        employee.user.active = False
        end_all_sessions(db, employee.user)


def let_go(db: Session, employee: Employee) -> None:
    """Keeps the record and the salaries, and closes the login and the door."""
    remove_login(db, employee)
    employee.active = False
