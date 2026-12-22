"""Notifications on the phone (Web Push).

They go out after the answer, in the background, so a slow phone service never slows the gym down.
Without VAPID keys in the settings, nothing is sent and nothing breaks.
"""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import today
from app.db.session import SessionLocal
from app.models import Gym, Member, PushSubscription, User

from .features import turned_on

log = logging.getLogger("uvicorn.error")
POOL = ThreadPoolExecutor(4, thread_name_prefix="push")
run = POOL.submit  # the tests replace this, to send at once


@dataclass
class Message:
    title: str
    body: str
    url: str  # "{portal}" becomes /admin or /reception for staff
    tag: str = ""  # a newer message with the same tag replaces the older one on the phone


def enabled() -> bool:
    return bool(settings.vapid_private_key and settings.vapid_public_key)


def show_day(d: date) -> str:
    return f"{d.day} {d:%b %Y}"


def subscribe(db: Session, person: User | Member, endpoint: str, p256dh: str, auth: str) -> None:
    """The same phone can change hands: it then belongs to the person who turned it on last."""
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint))
    row = row or PushSubscription(endpoint=endpoint)
    row.user_id = person.id if isinstance(person, User) else None
    row.member_id = person.id if isinstance(person, Member) else None
    row.p256dh, row.auth = p256dh, auth
    db.add(row)


def unsubscribe(db: Session, endpoint: str) -> None:
    db.execute(delete(PushSubscription).where(PushSubscription.endpoint == endpoint))


def to_members(db: Session, ids: list[int], message: Message) -> None:
    _queue(db, select(PushSubscription).where(PushSubscription.member_id.in_(ids)), message)


def to_person(db: Session, person: User | Member, message: Message) -> None:
    column = PushSubscription.user_id if isinstance(person, User) else PushSubscription.member_id
    _queue(db, select(PushSubscription).where(column == person.id), message)


def to_staff(db: Session, feature: str, message: Message) -> None:
    """The owner, and reception when the owner has turned this part on for them."""
    roles = ["owner", "reception"] if feature in turned_on(db, "reception") else ["owner"]
    people = select(User.id).where(User.active, User.role.in_(roles))
    _queue(db, select(PushSubscription).where(PushSubscription.user_id.in_(people)), message)


def _queue(db: Session, query, message: Message) -> None:
    if not enabled():
        return
    owners = dict(db.execute(select(User.id, User.role)).all())
    jobs = []
    for s in db.scalars(query):
        portal = "/admin" if owners.get(s.user_id) == "owner" else "/reception"
        payload = json.dumps({**asdict(message), "url": message.url.replace("{portal}", portal)})
        jobs.append(({"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}}, payload, s.id))
    if jobs:
        run(_send_all, jobs)


def deliver(subscription: dict, payload: str) -> None:
    webpush(
        subscription_info=subscription,
        data=payload,
        vapid_private_key=settings.vapid_private_key,
        vapid_claims={"sub": settings.vapid_subject},
        ttl=86400,
        timeout=10,
    )


def _send_all(jobs: list[tuple[dict, str, int]]) -> None:
    gone = []
    for subscription, payload, id in jobs:
        try:
            deliver(subscription, payload)
        except WebPushException as e:
            status = e.response.status_code if e.response is not None else None
            if status in (404, 410):  # the person turned notifications off, or removed the app
                gone.append(id)
            else:
                log.warning("A notification was not delivered: %s", e)
        except Exception:
            log.exception("A notification failed")
    if gone:
        with SessionLocal() as db:
            db.execute(delete(PushSubscription).where(PushSubscription.id.in_(gone)))
            db.commit()


def daily_reminders(db: Session, gym: Gym) -> None:
    """Three days before a plan ends, and the day after it ended."""
    day = today(gym.timezone)
    for when, title, text in (
        (day + timedelta(days=3), "Your plan ends in 3 days", "Pay at reception or in the app to keep training."),
        (day - timedelta(days=1), "Your plan has ended", "Pay at reception or in the app to come in again."),
    ):
        ids = db.scalars(select(Member.id).where(Member.state == "member", Member.expires_on == when)).all()
        if ids:
            to_members(db, list(ids), Message(title, text, "/member/pay", "plan-end"))
