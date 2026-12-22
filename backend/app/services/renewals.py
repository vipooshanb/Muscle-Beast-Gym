"""What members send from the portal: "I want to renew", and photos of bank transfers."""

from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid
from app.models import Branch, Gym, Invoice, Member, Payment, PaymentSlip, Plan, RenewalRequest

from . import groups, invoices
from .locks import lock
from .payments import take_payment

# The first bytes of each kind of file. The name and type the browser sends can be wrong.
KINDS = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png", b"%PDF-": "application/pdf"}
MOST = 5_000_000


def file_type(data: bytes) -> str:
    if len(data) > MOST:
        raise Invalid("This file is bigger than 5 MB. Send a smaller photo.")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    for start, kind in KINDS.items():
        if data.startswith(start):
            return kind
    raise Invalid("Send a photo (JPG or PNG) or a PDF of the slip.")


def _may_pay(db: Session, member: Member) -> None:
    if member.state not in ("pending", "member"):
        raise Conflict("Please see reception.")
    if member.payer_id:
        raise Conflict(f"{db.get(Member, member.payer_id).name} pays for your plan.")


def ask_to_renew(db: Session, member: Member, plan: Plan) -> RenewalRequest:
    member = lock(db, Member, member.id)
    _may_pay(db, member)
    if not plan.active or not (plan.public or plan.id == member.plan_id):
        raise Invalid("Choose a plan from the list.")
    groups.check_size(db, member, plan)
    if db.query(RenewalRequest).filter_by(waiting_for=member.id).first():
        raise Conflict("You have already asked. The gym will answer soon.")
    request = RenewalRequest(member_id=member.id, plan_id=plan.id, waiting_for=member.id)
    db.add(request)
    db.flush()
    return request


def send_slip(db: Session, member: Member, amount: int, note: str, data: bytes) -> PaymentSlip:
    kind = file_type(data)
    member = lock(db, Member, member.id)
    _may_pay(db, member)
    invoice = invoices.find_open(db, member)
    if not invoice:
        raise Conflict("You have nothing to pay right now.")
    if not 0 < amount <= invoice.amount - invoice.paid:
        raise Invalid(f"The amount must be between Rs 1 and Rs {invoice.amount - invoice.paid:,}.")
    if db.query(PaymentSlip.id).filter_by(waiting_for=member.id).first():
        raise Conflict("The gym is still checking your last slip.")
    slip = PaymentSlip(
        member_id=member.id,
        invoice_id=invoice.id,
        amount=amount,
        note=note,
        file_type=kind,
        file=data,
        waiting_for=member.id,
    )
    db.add(slip)
    db.flush()
    return slip


def _decide(db: Session, model, id: int, approve: bool, by: str, reason: str):
    """Lock the member first, like everywhere else, then make sure nobody has answered yet."""
    row = db.get(model, id)
    member = lock(db, Member, row.member_id)
    db.refresh(row)
    if row.status != "waiting":
        raise Conflict("Someone has already answered this. Reload the page.")
    if not approve and not reason:
        raise Invalid("Write a reason, so the member knows what to do.")
    row.status, row.waiting_for = "approved" if approve else "rejected", None
    row.decided_by, row.reason = by, reason
    return row, member


def answer_renewal(db: Session, gym: Gym, id: int, approve: bool, by: str, reason: str) -> RenewalRequest:
    """Yes means the member gets a bill for the plan they asked for. They still have to pay it."""
    request, member = _decide(db, RenewalRequest, id, approve, by, reason)
    if approve:
        plan = db.get(Plan, request.plan_id)
        groups.check_size(db, member, plan)
        invoices.bill_for(db, gym, member, plan)
    db.flush()
    return request


def answer_slip(
    db: Session, gym: Gym, branch: Branch, id: int, approve: bool, by: str, reason: str, amount: int | None
) -> tuple[PaymentSlip, Payment | None]:
    """Yes means the money is in the bank, so it is recorded like any other payment."""
    slip, member = _decide(db, PaymentSlip, id, approve, by, reason)
    payment = None
    if approve:
        invoice = db.get(Invoice, slip.invoice_id, populate_existing=True)
        if invoice.open_for is None:
            raise Conflict("This bill is already closed. Reject the slip and tell the member why.")
        plan = db.get(Plan, invoice.plan_id)
        slip.amount = amount or slip.amount
        payment = take_payment(db, gym, member, plan, "bank", branch, by, amount=slip.amount)
    db.flush()
    return slip, payment
