from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from .common import Out, Utc, text

Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Category = Literal["Membership", "Payments", "Training", "Door", "Equipment", "Other"]


class TicketIn(BaseModel):
    subject: text(120)
    category: Category
    text: Message


class ReplyIn(BaseModel):
    text: Message


class TicketState(BaseModel):
    open: bool


class MessageOut(Out):
    id: int
    author: str
    from_staff: bool
    text: str
    at: Utc


class TicketOut(Out):
    id: int
    member_id: int | None  # empty when staff wrote it
    subject: str
    category: str
    status: str
    answered: bool
    created_by: str
    created_at: Utc
    updated_at: Utc


class TicketDetail(TicketOut):
    messages: list[MessageOut]


class TicketList(BaseModel):
    open: int
    closed: int
    total: int  # that match the search
    items: list[TicketOut]
