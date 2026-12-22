"""Tickets: members ask in their portal, staff answer in theirs."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import MemberContext, member_with, staff_with
from app.core.errors import NotFound
from app.models import Ticket
from app.schemas.common import Created
from app.schemas.support import ReplyIn, TicketDetail, TicketIn, TicketList, TicketState
from app.services import push, tickets

staff_side = APIRouter(prefix="/tickets", tags=["tickets"])
member_side = APIRouter(prefix="/portal/tickets", tags=["member portal"])
Helper = staff_with("tickets")
Asker = member_with("tickets")
State = Literal["all", "open", "closed"]
PageNo = Annotated[int, Query(ge=1)]
Size = Annotated[int, Query(ge=1, le=100)]


def _list(db: Session, member_id: int | None, q: str, status: str, page: int, size: int) -> TicketList:
    query = select(Ticket)
    if member_id:
        query = query.where(Ticket.member_id == member_id)
    if status != "all":
        query = query.where(Ticket.status == status)
    if q.strip():
        columns = (Ticket.subject, Ticket.category, Ticket.created_by)
        query = query.where(or_(*(c.icontains(q.strip(), autoescape=True) for c in columns)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    # Open ones first, then the ones that changed last.
    rows = db.scalars(
        query.order_by(Ticket.status.desc(), Ticket.updated_at.desc()).offset((page - 1) * size).limit(size)
    )
    return TicketList(**tickets.counts(db, member_id), total=total, items=rows.all())


@staff_side.get("")
def list_tickets(ctx: Helper, q: str = "", status: State = "all", page: PageNo = 1, size: Size = 50) -> TicketList:
    return _list(ctx.db, None, q, status, page, size)


@staff_side.post("", status_code=201)
def create_ticket(body: TicketIn, ctx: Helper) -> Created:
    ticket = tickets.open_ticket(ctx.db, body.subject, body.category, body.text, ctx.user.name)
    ctx.db.commit()
    return Created(id=ticket.id)


@staff_side.get("/{id}")
def read_ticket(id: int, ctx: Helper) -> TicketDetail:
    return ctx.get(Ticket, id)


@staff_side.post("/{id}/reply")
def reply(id: int, body: ReplyIn, ctx: Helper) -> TicketDetail:
    ticket = ctx.get(Ticket, id)
    tickets.reply(ctx.db, ticket, body.text, ctx.user.name, from_staff=True)
    ctx.db.commit()
    if ticket.member_id:
        push.to_members(
            ctx.db, [ticket.member_id], push.Message("The gym answered", ticket.subject, "/member/help", f"ticket-{id}")
        )
    return ticket


@staff_side.post("/{id}/state")
def open_or_close(id: int, body: TicketState, ctx: Helper) -> TicketDetail:
    ticket = ctx.get(Ticket, id)
    tickets.set_open(ticket, body.open)
    ctx.db.commit()
    return ticket


def _mine(ctx: MemberContext, id: int) -> Ticket:
    ticket = ctx.db.get(Ticket, id)
    if not ticket or ticket.member_id != ctx.member.id:
        raise NotFound("Not found.")
    return ticket


@member_side.get("")
def my_tickets(ctx: Asker, page: PageNo = 1, size: Size = 50) -> TicketList:
    return _list(ctx.db, ctx.member.id, "", "all", page, size)


@member_side.post("", status_code=201)
def ask(body: TicketIn, ctx: Asker) -> Created:
    ticket = tickets.open_ticket(ctx.db, body.subject, body.category, body.text, ctx.member.name, member=ctx.member)
    ctx.db.commit()
    push.to_staff(
        ctx.db,
        "tickets",
        push.Message(f"Question from {ctx.member.name}", ticket.subject, "{portal}/tickets", "tickets"),
    )
    return Created(id=ticket.id)


@member_side.get("/{id}")
def my_ticket(id: int, ctx: Asker) -> TicketDetail:
    return _mine(ctx, id)


@member_side.post("/{id}/reply")
def my_reply(id: int, body: ReplyIn, ctx: Asker) -> TicketDetail:
    ticket = _mine(ctx, id)
    tickets.reply(ctx.db, ticket, body.text, ctx.member.name, from_staff=False)
    ctx.db.commit()
    push.to_staff(
        ctx.db, "tickets", push.Message(f"{ctx.member.name} wrote again", ticket.subject, "{portal}/tickets", "tickets")
    )
    return ticket


router = APIRouter()
router.include_router(staff_side)
router.include_router(member_side)
