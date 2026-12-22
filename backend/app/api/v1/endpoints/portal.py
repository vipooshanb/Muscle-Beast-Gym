"""What a member sees and does. Parts the owner turned off are empty here, and refuse changes."""

from fastapi import APIRouter
from sqlalchemy import func, or_, select

from app.api.deps import Me, member_with
from app.core.errors import Invalid
from app.core.security import make_qr
from app.core.time import day_start, today
from app.models import AccessEvent, Assignment, Member, Payment, PaymentSlip, Plan, RenewalRequest
from app.schemas.billing import InvoiceOut, RenewalIn, RenewalOut, SlipIn, SlipOut
from app.schemas.common import Ok
from app.schemas.gym import DoorEventOut, MemberOut, PaymentOut, PortalOut
from app.schemas.programs import MyProgram, TickIn
from app.services import groups, invoices, programs, push, renewals
from app.services.rules import why_not

router = APIRouter(prefix="/portal", tags=["member portal"])
Renewer = member_with("renew")
Follower = member_with("workouts", "meals")
SWITCH = {"workout": "workouts", "meal": "meals"}  # kind of plan -> its switch


@router.get("")
def read_portal(ctx: Me) -> PortalOut:
    db, member, gym = ctx.db, ctx.member, ctx.gym
    invoices.daily(db, gym)
    day = today(gym.timezone)
    payments = select(Payment).where(Payment.member_id == member.id, Payment.cancelled_at.is_(None))
    visits = select(AccessEvent).where(
        AccessEvent.member_id == member.id, AccessEvent.granted, AccessEvent.direction == "in"
    )
    plans = select(Plan).where(Plan.active, or_(Plan.public, Plan.id == member.plan_id))

    def newest(model):
        return db.scalar(select(model).where(model.member_id == member.id).order_by(model.id.desc()).limit(1))

    may_renew = ctx.can("renew")
    bill = invoices.find_open(db, member) if ctx.can("payments", "renew") else None
    renewal = newest(RenewalRequest) if may_renew else None
    slip = newest(PaymentSlip) if may_renew else None
    return PortalOut(
        gym=gym.name,
        phone=gym.phone,
        features=sorted(ctx.features),
        member=MemberOut.of(member, gym),
        qr=make_qr(member.id, member.pass_version) if ctx.can("qr") else None,
        opens_door=why_not(member, gym, day) is None,
        bank_details=gym.bank_details if may_renew else "",
        bill=InvoiceOut.of(bill, day) if bill else None,
        payer=db.get(Member, member.payer_id).name if member.payer_id else None,
        group=[m.name for m in groups.others(db, member)],
        plans=db.scalars(plans.order_by(Plan.price)).all() if may_renew else [],
        renewal=RenewalOut.of(renewal) if renewal else None,
        slip=SlipOut.of(slip) if slip else None,
        payments=[PaymentOut.of(p) for p in db.scalars(payments.order_by(Payment.id.desc()).limit(12))]
        if ctx.can("payments")
        else [],
        visits=[DoorEventOut.of(v) for v in db.scalars(visits.order_by(AccessEvent.at.desc()).limit(12))]
        if ctx.can("attendance")
        else [],
        month_visits=db.scalar(
            visits.with_only_columns(func.count()).where(AccessEvent.at >= day_start(day.replace(day=1), gym.timezone))
        )
        if ctx.can("attendance")
        else 0,
    )


@router.post("/renewals", status_code=201)
def ask_to_renew(body: RenewalIn, ctx: Renewer) -> RenewalOut:
    plan = ctx.db.get(Plan, body.plan_id)
    if not plan:
        raise Invalid("Choose a plan from the list.")
    request = renewals.ask_to_renew(ctx.db, ctx.member, plan)
    ctx.db.commit()
    text = f"{ctx.member.name} asks for {plan.name}."
    push.to_staff(
        ctx.db, "approvals", push.Message("Renewal request", text, "{portal}/payments?tab=renewals", "renewals")
    )
    return RenewalOut.of(request)


@router.post("/slips", status_code=201)
def send_slip(body: SlipIn, ctx: Renewer) -> SlipOut:
    slip = renewals.send_slip(ctx.db, ctx.member, body.amount, body.note, body.file)
    ctx.db.commit()
    text = f"{ctx.member.name} sent Rs {slip.amount:,}. Check the bank, then approve."
    push.to_staff(ctx.db, "approvals", push.Message("New bank slip", text, "{portal}/payments?tab=slips", "slips"))
    return SlipOut.of(slip)


@router.get("/programs")
def my_programs(ctx: Follower) -> list[MyProgram]:
    day = today(ctx.gym.timezone)
    kinds = [kind for kind, switch in SWITCH.items() if ctx.can(switch)]
    rows = ctx.db.scalars(
        select(Assignment)
        .where(Assignment.member_id == ctx.member.id, Assignment.live.is_(True), Assignment.kind.in_(kinds))
        .order_by(Assignment.kind.desc())  # workout first
    )
    return [
        MyProgram(
            assignment_id=a.id,
            given_by=a.given_by,
            kind=a.kind,
            name=a.program.name,
            note=a.program.note,
            days=a.program.days,
            today=programs.todays_part(ctx.db, a, day),
            done=programs.done_today(ctx.db, a, day),
        )
        for a in rows
    ]


@router.post("/ticks")
def tick(body: TickIn, ctx: Follower) -> Ok:
    programs.tick(ctx.db, ctx.member, ctx.gym, body.assignment_id, body.item_id, body.done)
    ctx.db.commit()
    return Ok()
