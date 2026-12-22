"""Phones that want notifications."""

from fastapi import APIRouter

from app.api.deps import DB, Person
from app.core.config import settings
from app.schemas.common import Ok
from app.schemas.push import EndpointIn, KeyOut, SubscriptionIn
from app.services import push

router = APIRouter(prefix="/push", tags=["notifications"])


@router.get("/key")
def public_key() -> KeyOut:
    """The browser needs this to make a subscription."""
    return KeyOut(public_key=settings.vapid_public_key if push.enabled() else None)


@router.post("/subscribe")
def subscribe(body: SubscriptionIn, person: Person, db: DB) -> Ok:
    push.subscribe(db, person, body.endpoint, body.keys.p256dh, body.keys.auth)
    db.commit()
    return Ok()


@router.post("/unsubscribe")
def unsubscribe(body: EndpointIn, db: DB) -> Ok:
    """Before logging out, so the next person on this phone does not get your messages."""
    push.unsubscribe(db, body.endpoint)
    db.commit()
    return Ok()


@router.post("/test")
def send_test(person: Person, db: DB) -> Ok:
    """A message to every phone of the person asking, to see that it works."""
    push.to_person(
        db, person, push.Message("Notifications are on", "You will hear from Muscle Beast Gym here.", "/", "test")
    )
    return Ok()
