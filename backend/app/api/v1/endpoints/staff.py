"""The people who work at the ctx."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import Owner, StaffContext
from app.core.errors import Conflict
from app.models import AccessEvent, Branch, Employee, Expense
from app.schemas.common import Ok
from app.schemas.gym import DoorEventOut, ExpenseOut, PasswordIn
from app.schemas.staff import LoginFor, SalaryIn, StaffDetail, StaffEdit, StaffIn, StaffOut
from app.services import auth, staff
from app.services.members import give_finger_number

router = APIRouter(prefix="/staff", tags=["staff"])


def _fields(ctx: StaffContext, e: Employee) -> dict:
    copied = ("id", "name", "email", "phone", "position", "department", "salary", "branch_id", "joined_on", "active")
    return {
        **{k: getattr(e, k) for k in copied},
        "finger_no": e.finger_no,
        "branch": ctx.get(Branch, e.branch_id).name if e.branch_id else None,
        "role": e.user.role if e.user and e.user.active else None,
        "you": e.user_id == ctx.user.id,
    }


def _not_yourself(ctx: StaffContext, employee: Employee, what: str) -> None:
    if employee.user_id == ctx.user.id:
        raise Conflict(f"You cannot {what} yourself.")


@router.get("")
def list_staff(ctx: Owner) -> list[StaffOut]:
    people = ctx.db.scalars(select(Employee).order_by(Employee.active.desc(), Employee.id))
    return [StaffOut(**_fields(ctx, e)) for e in people]


@router.post("", status_code=201)
def create_staff(body: StaffIn, ctx: Owner) -> Ok:
    if body.branch_id:
        ctx.get(Branch, body.branch_id)
    values = body.model_dump(exclude={"password", "role"})
    employee = staff.add_employee(ctx.db, ctx.gym, **values)
    if body.role:
        staff.give_login(ctx.db, employee, body.email, body.password, body.role)
    ctx.log(f"Added {employee.name} to staff")
    ctx.db.commit()
    return Ok()


@router.get("/{id}")
def read_staff(id: int, ctx: Owner) -> StaffDetail:
    employee = ctx.get(Employee, id)
    salaries = ctx.db.scalars(
        select(Expense).where(Expense.employee_id == id).order_by(Expense.spent_on.desc(), Expense.id.desc()).limit(12)
    )
    visits = ctx.db.scalars(
        select(AccessEvent)
        .where(AccessEvent.employee_id == id)
        .order_by(AccessEvent.at.desc(), AccessEvent.id.desc())
        .limit(10)
    )
    return StaffDetail(
        **_fields(ctx, employee),
        salaries=[ExpenseOut.model_validate(s) for s in salaries],
        visits=[DoorEventOut.of(v) for v in visits],
    )


@router.put("/{id}")
def update_staff(id: int, body: StaffEdit, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    if body.branch_id:
        ctx.get(Branch, body.branch_id)
    values = body.model_dump()
    values["joined_on"] = values["joined_on"] or employee.joined_on
    staff.edit_employee(ctx.db, employee, values)
    ctx.log(f"Changed the details of {employee.name} (staff)")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/login")
def give_login(id: int, body: LoginFor, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    if not employee.active:
        raise Conflict(f"{employee.name} no longer works here.")
    staff.give_login(ctx.db, employee, body.email, body.password, body.role)
    ctx.log(f"Gave {employee.name} a login as {body.role}")
    ctx.db.commit()
    return Ok()


@router.delete("/{id}/login")
def remove_login(id: int, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    _not_yourself(ctx, employee, "lock out")
    staff.remove_login(ctx.db, employee)
    ctx.log(f"Removed the login of {employee.name}")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/password")
def set_staff_password(id: int, body: PasswordIn, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    if not employee.user or not employee.user.active:
        raise Conflict(f"{employee.name} has no login.")
    auth.set_password(ctx.db, employee.user, body.password)
    ctx.log(f"Set a new password for {employee.name}")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/finger")
def add_finger(id: int, ctx: Owner) -> StaffOut:
    employee = ctx.get(Employee, id)
    had = employee.finger_no
    give_finger_number(ctx.db, employee)
    if not had:
        ctx.log(f"Added a fingerprint number for {employee.name} (staff)")
    ctx.db.commit()
    return StaffOut(**_fields(ctx, employee))


@router.post("/{id}/salary", status_code=201)
def pay_salary(id: int, body: SalaryIn, ctx: Owner) -> Ok:
    """A salary is an expense, so the profit in Reports includes it."""
    employee = ctx.get(Employee, id)
    ctx.db.add(
        Expense(
            branch_id=employee.branch_id or ctx.desk.id,
            employee_id=employee.id,
            label=f"Salary, {employee.name}{f', {body.note}' if body.note else ''}"[:120],
            category="Salaries",
            amount=body.amount,
            spent_on=body.spent_on,
        )
    )
    ctx.log(f"Paid Rs {body.amount:,} salary to {employee.name}")
    ctx.db.commit()
    return Ok()


@router.post("/{id}/return")
def return_staff(id: int, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    employee.active = True
    ctx.log(f"{employee.name} works here again")
    ctx.db.commit()
    return Ok()


@router.delete("/{id}")
def delete_staff(id: int, ctx: Owner) -> Ok:
    employee = ctx.get(Employee, id)
    _not_yourself(ctx, employee, "remove")
    staff.let_go(ctx.db, employee)
    ctx.log(f"Removed {employee.name} from staff")
    ctx.db.commit()
    return Ok()
