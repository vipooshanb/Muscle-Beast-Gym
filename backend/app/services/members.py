"""Registering, importing and changing members."""

import csv
import io
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid
from app.core.security import hash_password
from app.core.text import phone_or_none
from app.models import Branch, Employee, Gym, Member, Plan

from . import groups, invoices
from .locks import lock


def phone_taken(db: Session, gym: Gym, phone: str, except_id: int | None = None) -> bool:
    query = select(Member.id).where(Member.phone == phone)
    return db.scalar(query.where(Member.id != except_id) if except_id else query) is not None


def clean_phone(raw: str) -> str:
    phone = phone_or_none(raw)
    if not phone:
        raise Invalid("Enter a 10-digit phone number, like 077 123 4567.")
    return phone


def add_member(
    db: Session, gym: Gym, branch: Branch, plan: Plan, name: str, phone: str, password: str | None = None
) -> Member:
    phone = clean_phone(phone)
    if phone_taken(db, gym, phone):
        raise Conflict(
            "This phone number is already registered. Log in, or ask reception for help."
            if password
            else "This phone number already belongs to a member."
        )
    lock(db, Gym, gym.id)  # before the new row, so two registrations cannot block each other
    member = Member(
        branch_id=branch.id,
        plan_id=plan.id,
        name=name,
        phone=phone,
        password_hash=hash_password(password) if password else None,
    )
    db.add(member)
    db.flush()
    invoices.make(db, gym, member, plan)
    return member


def edit_member(db: Session, gym: Gym, member: Member, name: str, phone: str, branch: Branch) -> None:
    phone = clean_phone(phone)
    if phone_taken(db, gym, phone, except_id=member.id):
        raise Conflict("This phone number already belongs to another member.")
    member.name, member.phone, member.branch_id = name, phone, branch.id


def change_state(db: Session, member: Member, action: str) -> None:
    allowed = {"block": ("member", "blocked"), "unblock": ("blocked", "member"), "reject": ("pending", "rejected")}
    needs, becomes = allowed[action]
    member = lock(db, Member, member.id)
    if member.state != needs:
        raise Conflict(f"{member.name} has changed since you opened this. Reload and try again.")
    if action == "reject":
        bill = invoices.find_open(db, member)
        if bill and bill.paid:
            raise Conflict(f"{member.name} has paid part of the bill. Cancel that payment first.")
        if bill:
            invoices.close_unpaid(bill, "Registration rejected")
        if member.payer_id:
            groups.leave(db, db.get(Gym, 1), member)
    member.state = becomes


def give_finger_number(db: Session, person: Member | Employee) -> int:
    """The number to save this finger under on the reader. Members and staff share one list of numbers."""
    person = lock(db, type(person), person.id)
    if not person.finger_no:
        lock(db, Gym, 1)
        used = [db.scalar(select(func.max(model.finger_no))) for model in (Member, Employee)]
        person.finger_no = max(1000, *(n or 0 for n in used)) + 1
        db.flush()
    return person.finger_no


COLUMNS = ["name", "phone", "plan", "months", "paid_until", "branch"]


def import_members(db: Session, gym: Gym, text: str) -> tuple[int, list[str]]:
    """Adds everyone in the file, or nobody when any row has a problem."""
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), skipinitialspace=True)
    headings = [(h or "").strip().lower() for h in rows.fieldnames or []]
    missing = [c for c in COLUMNS[:5] if c not in headings]
    if missing:
        return 0, [f"The first row needs these headings: {', '.join(COLUMNS[:5])}. Missing: {', '.join(missing)}."]
    rows.fieldnames = headings

    lock(db, Gym, gym.id)
    plans = {(p.name.lower(), p.months): p for p in db.scalars(select(Plan))}
    all_branches = db.scalars(select(Branch).order_by(Branch.id)).all()
    branches = {b.name.lower(): b for b in all_branches}
    phones = set(db.scalars(select(Member.phone)))
    new, problems = [], []
    for row in rows:
        line = rows.line_num
        get = {k: (v or "").strip() for k, v in row.items() if isinstance(v, str | None) and k}.get
        if not any(get(c) for c in COLUMNS):
            continue
        bad = []
        if not get("name") or len(get("name")) > 120:
            bad.append("name is empty or too long")
        phone = phone_or_none(get("phone") or "")
        if not phone:
            bad.append(f"phone “{get('phone')}” is not valid")
        elif phone in phones:
            bad.append(f"phone {phone} is already used")
        phones.add(phone)
        months = get("months") or "1"
        plan = plans.get(((get("plan") or "").lower(), int(months) if months.isascii() and months.isdigit() else 0))
        if not plan:
            bad.append(f"there is no plan “{get('plan')}” for {months} month(s)")
        paid_until = None
        if get("paid_until"):
            try:
                paid_until = date.fromisoformat(get("paid_until"))
            except ValueError:
                bad.append(f"paid_until “{get('paid_until')}” must look like 2027-01-31")
        branch = branches.get(get("branch").lower()) if get("branch") else all_branches[0]
        if not branch:
            bad.append(f"there is no branch “{get('branch')}”")
        if bad:
            problems.append(f"Row {line}: {'; '.join(bad)}.")
        else:
            new.append(
                Member(
                    branch_id=branch.id,
                    plan_id=plan.id,
                    name=get("name"),
                    phone=phone,
                    expires_on=paid_until,
                    state="member" if paid_until else "pending",
                )
            )
    if not new and not problems:
        problems = ["The file has no members in it."]
    if problems:
        return 0, problems[:50]
    db.add_all(new)
    db.flush()
    invoices.make_due(db, gym)
    return len(new), []
