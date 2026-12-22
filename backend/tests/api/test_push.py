"""Notifications on phones. Nothing is really sent: the "pushed" fixture keeps each message."""

from datetime import timedelta

from pywebpush import WebPushException
from sqlalchemy import func, select

from app.core.time import today
from app.db.session import SessionLocal
from app.models import PushSubscription
from app.services import push
from tests.conftest import Browser, change_member, pay

PHONE = "https://push.example.test/"


def turn_on(browser, name):
    body = {"endpoint": PHONE + name, "keys": {"p256dh": "key-" + name, "auth": "auth-" + name}}
    assert browser.post("/api/v1/push/subscribe", json=body).status_code == 200


def to(pushed, name):
    return [m for endpoint, m in pushed if endpoint == PHONE + name]


def test_the_key_is_public():
    assert Browser().get("/api/v1/push/key").json() == {"public_key": "test-public-key"}


def test_only_logged_in_people_and_real_addresses():
    body = {"endpoint": PHONE + "x", "keys": {"p256dh": "a", "auth": "b"}}
    assert Browser().post("/api/v1/push/subscribe", json=body).status_code == 401


def test_a_member_hears_about_their_payment(gym, pushed):
    person, id = gym.register()
    turn_on(person, "member")
    desk = gym.desk()
    pay(desk, id, gym.monthly, amount=1000)
    pay(desk, id, gym.monthly)
    first, second = to(pushed, "member")
    assert first["title"] == "Payment received" and "starts when the rest is paid" in first["body"]
    assert "Your QR code has changed" in second["body"] and second["url"] == "/member"


def test_staff_hear_about_new_members_and_slips_only_with_the_switch(gym, pushed):
    owner, desk = gym.owner(), gym.desk()
    turn_on(owner, "owner")
    turn_on(desk, "desk")
    gym.turn("reception", "members", False)
    person, _ = gym.register("New Person")
    assert [m["title"] for m in to(pushed, "owner")] == ["New registration"]
    assert to(pushed, "owner")[0]["url"] == "/admin/members?status=pending"
    assert to(pushed, "desk") == []  # reception cannot open Members now
    person.post("/api/v1/portal/renewals", json={"plan_id": gym.quarter})
    assert to(pushed, "desk")[-1]["url"] == "/reception/payments?tab=renewals"


def test_answers_reach_the_member(gym, pushed):
    person, _ = gym.register()
    turn_on(person, "member")
    desk = gym.desk()
    ask = person.post("/api/v1/portal/tickets", json={"subject": "Towels", "category": "Other", "text": "Any?"})
    desk.post(f"/api/v1/tickets/{ask.json()['id']}/reply", json={"text": "Yes"})
    request = person.post("/api/v1/portal/renewals", json={"plan_id": gym.quarter}).json()
    desk.post(f"/api/v1/renewals/{request['id']}/answer", json={"approve": False, "reason": "Talk to us first"})
    assert [(m["title"], m["body"]) for m in to(pushed, "member")] == [
        ("The gym answered", "Towels"),
        ("Renewal not approved", "Talk to us first"),
    ]


def test_one_phone_belongs_to_the_last_person_and_logging_out_stops_it(gym, pushed):
    (one, _), (two, id) = gym.register(), gym.register()
    turn_on(one, "shared")
    turn_on(two, "shared")
    pay(gym.desk(), id, gym.monthly)
    assert len(to(pushed, "shared")) == 1  # only the second person's payment
    two.post("/api/v1/push/unsubscribe", json={"endpoint": PHONE + "shared"})
    pay(gym.desk(), id, gym.monthly)
    assert len(to(pushed, "shared")) == 1


def test_a_phone_that_left_is_forgotten(gym, monkeypatch):
    person, id = gym.register()
    turn_on(person, "gone")

    class Gone:
        status_code = 410

    def refuse(sub, payload):
        raise WebPushException("Gone", response=Gone())

    monkeypatch.setattr(push, "deliver", refuse)
    pay(gym.desk(), id, gym.monthly)
    with SessionLocal() as db:
        assert db.scalar(select(func.count(PushSubscription.id))) == 0


def test_test_message_and_daily_reminders(gym, pushed):
    (soon, soon_id), (late, late_id) = gym.register(), gym.register()
    turn_on(soon, "soon")
    turn_on(late, "late")
    assert soon.post("/api/v1/push/test").status_code == 200
    assert to(pushed, "soon")[0]["title"] == "Notifications are on"
    desk = gym.desk()
    pay(desk, soon_id, gym.monthly)
    pay(desk, late_id, gym.monthly)
    day = today("Asia/Colombo")
    change_member(soon_id, expires_on=day + timedelta(days=3))
    change_member(late_id, expires_on=day - timedelta(days=1))
    pushed.clear()
    with SessionLocal() as db:
        push.daily_reminders(db, db.get(push.Gym, 1))
    assert [m["title"] for m in to(pushed, "soon")] == ["Your plan ends in 3 days"]
    assert [m["title"] for m in to(pushed, "late")] == ["Your plan has ended"]
