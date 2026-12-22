from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import staff_with
from app.models import Member, Payment, Plan
from app.schemas.common import Page
from app.schemas.gym import CancelIn, PayIn, PaymentOut
from app.services import groups, payments, push
from app.services.reports import in_branch

router = APIRouter(prefix="/payments", tags=["payments"])
Cashier = staff_with("payments")
Corrector = staff_with("corrections")


@router.get("")
def list_payments(
    ctx: Cashier, q: str = "", page: Annotated[int, Query(ge=1)] = 1, size: Annotated[int, Query(ge=1, le=100)] = 50
) -> Page[PaymentOut]:
    query = in_branch(select(Payment), Payment, ctx.branch_id)
    if q.strip():
        query = query.join(Member, Payment.member_id == Member.id).where(
            Member.name.icontains(q.strip(), autoescape=True)
        )
    total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
    rows = ctx.db.scalars(
        query.order_by(Payment.paid_at.desc(), Payment.id.desc()).offset((page - 1) * size).limit(size)
    )
    return Page(total=total, items=[PaymentOut.of(p) for p in rows])


@router.post("", status_code=201)
def create_payment(body: PayIn, ctx: Cashier) -> PaymentOut:
    member, plan = ctx.get(Member, body.member_id), ctx.get(Plan, body.plan_id)
    payment = payments.take_payment(
        ctx.db, ctx.gym, member, plan, body.method, ctx.desk, ctx.user.name, body.request_id, amount=body.amount
    )
    ctx.log(f"Took Rs {payment.amount:,} from {member.name} (receipt {payment.receipt_no})")
    ctx.db.commit()
    people = [member.id, *(m.id for m in groups.others(ctx.db, member))]
    then = (
        f"Paid until {push.show_day(payment.period_end)}. Your QR code has changed."
        if payment.period_end
        else "The plan starts when the rest is paid."
    )
    push.to_members(
        ctx.db,
        people,
        push.Message(
            "Payment received", f"Rs {payment.amount:,} for {payment.plan_name}. {then}", "/member", "payment"
        ),
    )
    return PaymentOut.of(payment)


@router.post("/{id}/cancel")
def cancel_payment(id: int, body: CancelIn, ctx: Corrector) -> PaymentOut:
    payment = payments.cancel_payment(ctx.db, ctx.get(Payment, id), body.reason, ctx.user.name)
    ctx.log(f"Cancelled receipt {payment.receipt_no}, Rs {payment.amount:,}: {body.reason}")
    ctx.db.commit()
    return PaymentOut.of(payment)
