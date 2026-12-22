"""Questions from members, and notes from staff."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict
from app.core.time import utcnow
from app.models import Member, Ticket, TicketMessage


def open_ticket(
    db: Session, subject: str, category: str, text: str, by: str, *, member: Member | None = None
) -> Ticket:
    ticket = Ticket(member_id=member.id if member else None, subject=subject, category=category, created_by=by)
    db.add(ticket)
    db.flush()
    _write(db, ticket, text, by, from_staff=member is None)
    return ticket


def _write(db: Session, ticket: Ticket, text: str, by: str, from_staff: bool) -> None:
    db.add(TicketMessage(ticket_id=ticket.id, author=by, from_staff=from_staff, text=text))
    # A note from staff to staff has nobody else to answer it, so it waits until someone closes it.
    ticket.updated_at, ticket.answered = utcnow(), from_staff and ticket.member_id is not None
    db.flush()
    db.expire(ticket, ["messages"])


def reply(db: Session, ticket: Ticket, text: str, by: str, from_staff: bool) -> None:
    if ticket.status == "closed":
        raise Conflict("This ticket is closed. Open it again to write more.")
    _write(db, ticket, text, by, from_staff)


def set_open(ticket: Ticket, is_open: bool) -> None:
    ticket.status, ticket.updated_at = "open" if is_open else "closed", utcnow()


def counts(db: Session, member_id: int | None = None) -> dict[str, int]:
    query = select(Ticket.status, func.count()).group_by(Ticket.status)
    rows = dict(db.execute(query.where(Ticket.member_id == member_id) if member_id else query).all())
    return {"open": rows.get("open", 0), "closed": rows.get("closed", 0)}
