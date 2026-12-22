"""Overview, membership plans, reports and expenses."""

from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import Staff, staff_with
from app.core.time import today
from app.models import Expense, Member, Payment, Plan
from app.schemas.common import Ok
from app.schemas.gym import (
    DoorEventOut,
    ExpenseIn,
    ExpenseOut,
    OverviewOut,
    PaymentOut,
    PlanIn,
    PlanOut,
    ReportOut,
)
from app.services import invoices
from app.services.reports import Numbers, by_status, in_branch

router = APIRouter(tags=["business"])
Period = Literal["today", "yesterday", "7d", "30d", "3mo", "6mo"]
Planner = staff_with("plans")
Reader = staff_with("reports")
Spender = staff_with("expenses")
Months = Annotated[int, Query(ge=1, le=12)]


@router.get("/overview")
def overview(
    ctx: Staff, months: Months = 6, week: Annotated[int, Query(ge=0, le=1)] = 0, period: Period = "30d"
) -> OverviewOut:
    n = Numbers(ctx.db, ctx.gym, ctx.branch_id)
    day, tomorrow = n.day, n.day + timedelta(days=1)
    numbers = n.period(period)
    money = ctx.can("payments", "reports")  # today's payments; totals of a longer time need reports
    if not ctx.can("reports"):
        numbers["taken"] = None
    recent = ctx.db.scalars(
        in_branch(select(Payment), Payment, ctx.branch_id)
        .where(Payment.cancelled_at.is_(None))
        .order_by(Payment.paid_at.desc())
        .limit(6)
    )
    return OverviewOut(
        total=n.members("member"),
        active=n.members("active"),
        expired=n.members("expired"),
        expiring=n.members("expiring"),
        pending=n.members("pending"),
        new_this_month=n.new_this_month(),
        visits_today=n.visits(day, tomorrow),
        visits_yesterday=n.visits(day - timedelta(days=1), day),
        taken_today=n.income(day, tomorrow) if money else None,
        attendance=n.attendance(day - timedelta(days=7 * week)),
        check_ins=[DoorEventOut.of(e) for e in n.check_ins(6)] if ctx.can("attendance", "door") else [],
        period=numbers,
        recent=[PaymentOut.of(p) for p in recent] if money else None,
        mix=n.plan_mix(),
        revenue=n.revenue(months) if ctx.can("reports") else None,
    )


@router.get("/reports")
def reports(ctx: Reader, months: Months = 6) -> ReportOut:
    return ReportOut(**Numbers(ctx.db, ctx.gym, ctx.branch_id).report(months))


@router.get("/plans")
def list_plans(ctx: Staff) -> list[PlanOut]:
    """All staff can see the price list; changing it needs the switch."""
    active = by_status(
        select(Member.plan_id, func.count()),
        "active",
        today(ctx.gym.timezone),
    ).group_by(Member.plan_id)
    counts = dict(ctx.db.execute(active).all())
    plans = ctx.db.scalars(select(Plan).order_by(Plan.active.desc(), Plan.months, Plan.price))
    return [
        PlanOut(
            id=p.id,
            name=p.name,
            months=p.months,
            price=p.price,
            people=p.people,
            note=p.note,
            public=p.public,
            active=p.active,
            members=counts.get(p.id, 0),
        )
        for p in plans
    ]


@router.post("/plans", status_code=201)
def create_plan(body: PlanIn, ctx: Planner) -> Ok:
    ctx.db.add(Plan(**body.model_dump()))
    ctx.log(f"Added the plan {body.name}")
    ctx.db.commit()
    return Ok()


@router.put("/plans/{id}")
def update_plan(id: int, body: PlanIn, ctx: Planner) -> Ok:
    plan = ctx.get(Plan, id)
    old_price = plan.price
    for field, value in body.model_dump().items():
        setattr(plan, field, value)
    invoices.plan_changed(ctx.db, plan, old_price)
    ctx.log(f"Changed the plan {plan.name} ({plan.months} months) to Rs {plan.price:,}")
    ctx.db.commit()
    return Ok()


@router.get("/expenses")
def list_expenses(ctx: Spender) -> list[ExpenseOut]:
    return ctx.db.scalars(
        in_branch(select(Expense), Expense, ctx.branch_id)
        .order_by(Expense.spent_on.desc(), Expense.id.desc())
        .limit(200)
    ).all()


@router.post("/expenses", status_code=201)
def create_expense(body: ExpenseIn, ctx: Spender) -> Ok:
    ctx.db.add(Expense(branch_id=ctx.desk.id, **body.model_dump()))
    ctx.log(f"Added an expense: {body.label}, Rs {body.amount:,}")
    ctx.db.commit()
    return Ok()


@router.delete("/expenses/{id}")
def delete_expense(id: int, ctx: Spender) -> Ok:
    expense = ctx.get(Expense, id)
    ctx.log(f"Deleted an expense: {expense.label}, Rs {expense.amount:,}, {expense.spent_on}")
    ctx.db.delete(expense)
    ctx.db.commit()
    return Ok()
