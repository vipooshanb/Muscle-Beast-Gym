"""Sample members and payments for trying the system. Every person here is invented. Runs only on an empty database."""

import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.time import add_months, day_start, today, utcnow
from app.models import AccessEvent, Branch, Expense, Gym, Member, Plan, User
from app.services.invoices import make_due
from app.services.payments import take_payment
from app.services.staff import add_employee, give_login

# Demo logins. The same list is in the README.
PASSWORD = "gym-demo-2026"
OWNER = ("Arjun Perera", "owner@musclebeast.test")
DESK = ("Dilini Fernando", "reception@musclebeast.test")
MEMBER_PHONE = "0700000001"

FIRST = [
    "Kavindu",
    "Nimal",
    "Sahan",
    "Ruwan",
    "Tharushi",
    "Ishara",
    "Kasun",
    "Amaya",
    "Dinesh",
    "Priya",
    "Arun",
    "Fathima",
    "Rizwan",
    "Chamodi",
    "Lahiru",
    "Nadeesha",
    "Vimal",
    "Sanduni",
    "Yohan",
    "Mohan",
    "Hiruni",
    "Imran",
    "Janith",
    "Keerthi",
]
LAST = [
    "Perera",
    "Silva",
    "Fernando",
    "Jayasinghe",
    "Bandara",
    "Kumar",
    "Rajapaksha",
    "Wickrama",
    "Nazeer",
    "Ranasinghe",
    "Dissanayake",
    "Selvam",
    "Herath",
    "Gunawardena",
]


def seed(db: Session) -> bool:
    if db.scalar(select(User.id).limit(1)):
        return False
    rng = random.Random(7)  # the same invented people every time
    gym = db.get(Gym, 1)
    main, vip = db.scalars(select(Branch).order_by(Branch.id)).all()
    for (name, email), role, branch_id in ((OWNER, "owner", None), (DESK, "reception", main.id)):
        person = add_employee(db, gym, name=name, position=role.capitalize(), department="Office", branch_id=branch_id)
        give_login(db, person, email, PASSWORD, role)
    plans = db.scalars(select(Plan).where(Plan.people == 1).order_by(Plan.id)).all()
    _people(db, rng, gym, [main, main, vip], plans, 140, 1, DESK[0], hash_password(PASSWORD))
    _expenses(db, rng, gym, main)
    make_due(db, gym)
    db.commit()
    return True


def _expenses(db, rng, gym, branch):
    day = today(gym.timezone)
    for back in range(6):
        month = add_months(day.replace(day=1), -back)
        for label, category, amount, dom in (
            ("Rent", "Rent", 85000, 1),
            ("Staff salaries", "Salaries", 110000, 5),
            ("Electricity bill", "Electricity", rng.randrange(24000, 34000, 500), 12),
            ("Cable and bench repairs", "Equipment", rng.randrange(4000, 22000, 500), 18),
        ):
            on = month + timedelta(days=dom - 1)
            if on <= day:
                db.add(
                    Expense(
                        branch_id=branch.id,
                        label=label,
                        category=category,
                        amount=amount,
                        spent_on=on,
                    )
                )


def _people(db, rng, gym, branches, plans, total, first_phone, desk_name, pw):
    now, day = utcnow(), today(gym.timezone)
    names = rng.sample([f"{f} {last}" for f in FIRST for last in LAST], total)
    todo, by_id = [], {b.id: b for b in branches}
    for i, name in enumerate(names):
        joined = day - timedelta(days=int(175 * rng.random() ** 1.25) + 1)
        at = day_start(joined, gym.timezone) + timedelta(hours=rng.uniform(6, 20))
        m = Member(
            branch_id=rng.choice(branches).id,
            plan_id=rng.choice(plans).id,
            name=name,
            phone=f"07{first_phone + i:08d}",
            finger_no=1001 + i if rng.random() < 0.8 else None,
            created_at=at,
            password_hash=pw if i == 0 else None,
        )
        db.add(m)
        todo.append((at, i, m))
    db.flush()
    # Walk through time, so receipt numbers follow payment dates.
    while todo:
        todo.sort(key=lambda t: t[0])
        at, i, m = todo.pop(0)
        plan = db.get(Plan, m.plan_id)
        take_payment(
            db, gym, m, plan, rng.choices(["cash", "card", "bank"], [7, 2, 1])[0], by_id[m.branch_id], desk_name, at=at
        )
        if i == 0 or rng.random() < 0.82:  # most people renew, around the day it ends
            again = day_start(m.expires_on, gym.timezone) + timedelta(
                days=-1 if i == 0 else rng.randint(-3, 3), hours=rng.uniform(6, 20)
            )
            if again < now and again > at:
                todo.append((again, i, m))
    for j in range(3 if total > 50 else 1):
        db.add(
            Member(
                branch_id=branches[0].id,
                plan_id=rng.choice(plans).id,
                name=f"{FIRST[-1 - j]} {LAST[j]}",
                phone=f"07{first_phone + 8000 + j:08d}",
                password_hash=pw,
                created_at=now - timedelta(hours=3 * j + 1),
            )
        )
    db.flush()
    people = list(db.scalars(select(Member).where(Member.state == "member")))
    for back in range(21):
        d = day - timedelta(days=back)
        share = rng.uniform(0.38, 0.6) * (0.6 if d.weekday() == 6 else 1)
        for m in people:
            if m.expires_on >= d and m.created_at < day_start(d, gym.timezone) and rng.random() < share:
                hour = rng.choice([6, 7, 8, 9, 16, 17, 18, 19, 20])
                at = day_start(d, gym.timezone) + timedelta(hours=hour, minutes=rng.randint(0, 59))
                if at < now - timedelta(minutes=10):
                    by = "finger" if m.finger_no and rng.random() < 0.6 else "qr"
                    db.add(
                        AccessEvent(
                            branch_id=m.branch_id,
                            member_id=m.id,
                            method=by,
                            granted=True,
                            reason="Paid",
                            at=at,
                        )
                    )
