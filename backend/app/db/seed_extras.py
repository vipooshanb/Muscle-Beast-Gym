"""The second half of the sample data: staff, group plans, requests, slips, programs and tickets. All invented."""

import base64
import copy
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import today, utcnow
from app.data.ready_programs import READY
from app.models import Assignment, Branch, Employee, Expense, Gym, Member, Plan, Program, Tick
from app.services import groups, invoices, programs, renewals, tickets
from app.services.members import add_member, give_finger_number
from app.services.payments import take_payment
from app.services.staff import add_employee

# A tiny picture of nothing, standing in for the photo of a bank slip.
PICTURE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)

TEAM = [
    ("Ruwani Senanayake", "Head trainer", "Fitness", 75000),
    ("Malith Gunasekara", "Trainer", "Fitness", 55000),
    ("Shalini Ravindran", "Trainer", "Fitness", 55000),
    ("Upul Wijesinghe", "Cleaner", "Support", 38000),
]


def add_extras(db: Session) -> bool:
    gym = db.get(Gym, 1)
    if db.scalar(select(Program.id).limit(1)):
        return False
    day, main = today(gym.timezone), db.scalar(select(Branch).order_by(Branch.id).limit(1))
    gym.bank_details = "Sample Bank, Matale branch\nMuscle Beast Gym\nAccount 0000 0000 0000"

    for i, (name, position, department, salary) in enumerate(TEAM):
        person = add_employee(
            db,
            gym,
            name=name,
            phone=f"070000090{i}",
            position=position,
            department=department,
            salary=salary,
            branch_id=main.id,
            joined_on=day - timedelta(days=400 - 60 * i),
        )
        give_finger_number(db, person)
    trainer = db.scalar(select(Employee).where(Employee.name == TEAM[0][0]))
    db.add(
        Expense(
            branch_id=main.id,
            employee_id=trainer.id,
            label=f"Salary, {trainer.name}",
            category="Salaries",
            amount=trainer.salary,
            spent_on=day.replace(day=1),
        )
    )

    couple = Plan(name="Couple Gold", months=1, price=6000, people=2, public=False, note="For two people")
    family = db.scalar(select(Plan).where(Plan.people == 4))
    db.add(couple)
    db.add(Plan(name="Free card", months=1, price=0, public=False, note="For guests"))
    db.flush()
    payer = add_member(db, gym, main, couple, "Roshan Abeysekara", "0700007001")
    partner = add_member(db, gym, main, couple, "Nethmi Abeysekara", "0700007002")
    groups.join(db, gym, payer, partner)
    take_payment(db, gym, payer, couple, "cash", main, "Dilini Fernando")
    parent = add_member(db, gym, main, family, "Chandana Liyanage", "0700007003")
    take_payment(db, gym, parent, family, "cash", main, "Dilini Fernando", amount=5000)
    invoices.make_due(db, gym)

    made = {}
    for ready in READY:
        values = copy.deepcopy(ready)
        values["days"] = programs.with_ids(values["days"])
        if ready["name"] in ("Beginner full body", "Push, pull, legs", "Weight loss"):
            made[ready["name"]] = Program(**values)
            db.add(made[ready["name"]])
    db.flush()
    first = db.scalar(select(Member).order_by(Member.id).limit(1))
    for name in ("Beginner full body", "Weight loss"):
        given: Assignment = programs.give(db, gym, made[name], first, trainer.name)
        given.starts_on = day - timedelta(days=6)
        for back in (5, 3, 1):
            part = made[name].days[(5 - back) // 2 % len(made[name].days)]
            for item in part["items"][:3]:
                db.add(
                    Tick(
                        assignment_id=given.id,
                        item_id=item["id"],
                        done_on=day - timedelta(days=back),
                    )
                )

    gold = db.scalar(select(Plan).where(Plan.name == "Gold", Plan.months == 1))
    ending = db.scalars(
        select(Member)
        .where(
            Member.state == "member",
            Member.payer_id.is_(None),
            Member.branch_id == main.id,
            Member.id != first.id,
            Member.expires_on.between(day - timedelta(days=60), day + timedelta(days=7)),
        )
        .order_by(Member.id)
        .limit(4)
    ).all()
    for member in ending[:2]:
        renewals.ask_to_renew(db, member, gold)
    for member in ending[2:]:
        bill = invoices.find_open(db, member)
        if bill:
            renewals.send_slip(db, member, bill.amount, "Sent from my bank app", PICTURE)

    for member, subject, category, text, answer in (
        (first, "Changing my workout days", "Training", "Can I train legs on Friday?", "Yes. Tell your trainer today."),
        (ending[0], "Card payments", "Payments", "Can I pay with a card at Kings Street?", None),
    ):
        ticket = tickets.open_ticket(db, subject, category, text, member.name, member=member)
        ticket.created_at = utcnow() - timedelta(days=2)
        if answer:
            tickets.reply(db, ticket, answer, "Dilini Fernando", from_staff=True)
    db.commit()
    return True
