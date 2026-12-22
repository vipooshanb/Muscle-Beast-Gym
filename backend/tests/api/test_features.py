"""The on/off switches in Settings. The server must refuse, not only hide the page."""

import pytest

from app.data.features import FEATURES
from tests.conftest import pay

# One request for each switch, that reception can make only when it is on.
RECEPTION = {
    "members": ("GET", "/members/{member}"),
    "payments": ("GET", "/invoices"),
    "approvals": ("GET", "/slips"),
    "attendance": ("GET", "/attendance"),
    "door": ("POST", "/door/check-in", {"method": "desk", "code": "1"}),
    "workouts": ("GET", "/programs?kind=workout"),
    "meals": ("GET", "/programs?kind=meal"),
    "tickets": ("GET", "/tickets"),
    "plans": ("POST", "/plans", {"name": "New", "months": 1, "price": 100}),
    "corrections": ("POST", "/payments/{payment}/cancel", {"reason": "Wrong"}),
    "reports": ("GET", "/reports"),
    "expenses": ("GET", "/expenses"),
}


def test_every_switch_is_tested():
    assert set(RECEPTION) == {f.key for f in FEATURES["reception"]}


@pytest.mark.parametrize("key", RECEPTION)
def test_reception_switch(gym, key):
    _, member = gym.register()
    desk, owner = gym.desk(), gym.owner()
    payment = pay(owner, member, gym.monthly).json()["id"]
    method, path, *body = RECEPTION[key]
    ask = lambda who: (
        who.request(  # noqa: E731
            method, "/api/v1" + path.format(member=member, payment=payment), json=body[0] if body else None
        ).status_code
    )
    gym.turn("reception", key, False)
    assert ask(desk) == 403
    assert key not in desk.get("/api/v1/auth/me").json()["features"]
    gym.turn("reception", key, True)
    assert ask(desk) in (200, 201)
    assert key in desk.get("/api/v1/auth/me").json()["features"]


def test_the_owner_can_do_everything_whatever_the_switches_say(gym):
    for f in FEATURES["reception"]:
        gym.turn("reception", f.key, False)
    owner = gym.owner()
    for path in ("members", "invoices", "slips", "attendance", "reports", "expenses", "tickets"):
        assert owner.get(f"/api/v1/{path}").status_code == 200


def test_reception_without_money_sees_no_amounts(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    assert desk.get("/api/v1/overview").json()["taken_today"] == 3500
    gym.turn("reception", "payments", False)
    seen = desk.get("/api/v1/overview").json()
    assert (seen["taken_today"], seen["recent"], seen["revenue"], seen["period"]["taken"]) == (None,) * 4
    detail = desk.get(f"/api/v1/members/{id}").json()
    assert detail["payments"] == [] and detail["bill"] is None


def test_member_switches(gym):
    person, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    desk.post("/api/v1/door/check-in", json={"method": "desk", "code": str(id)})
    portal = lambda: person.get("/api/v1/portal").json()  # noqa: E731
    all_on = portal()
    assert all_on["qr"] and all_on["payments"] and all_on["visits"] and all_on["plans"]
    assert all_on["month_visits"] == 1
    renew = lambda: person.post("/api/v1/portal/renewals", json={"plan_id": gym.monthly}).status_code  # noqa: E731
    for key, part in (("qr", "qr"), ("payments", "payments"), ("attendance", "visits"), ("renew", "plans")):
        gym.turn("member", key, False)
        assert not portal()[part], key
    assert renew() == 403
    gym.turn("member", "renew", True)
    assert renew() == 201
    gym.turn("member", "workouts", False)
    assert person.get("/api/v1/portal/programs").status_code == 200
    gym.turn("member", "meals", False)
    assert person.get("/api/v1/portal/programs").status_code == 403
    gym.turn("member", "tickets", False)
    assert person.get("/api/v1/portal/tickets").status_code == 403


def test_only_known_switches_and_only_the_owner(gym):
    body = {"portal": "reception", "key": "members", "on": False}
    assert gym.owner().put("/api/v1/settings/features", json={**body, "key": "everything"}).status_code == 422
    assert gym.desk().put("/api/v1/settings/features", json=body).status_code == 403
