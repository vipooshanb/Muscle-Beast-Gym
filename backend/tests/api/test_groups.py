"""Couple and family plans."""

from datetime import timedelta

import pytest

from app.core.time import today
from tests.conftest import change_member, pay, scan

TODAY = today("Asia/Colombo")


@pytest.fixture
def couple(gym):
    owner = gym.owner()
    owner.post("/api/v1/plans", json={"name": "Couple", "months": 1, "price": 6000, "people": 2})
    plan = next(p["id"] for p in owner.get("/api/v1/plans").json() if p["name"] == "Couple")
    return owner, plan


def join(client, payer, member):
    return client.post(f"/api/v1/members/{payer}/group", json={"member_id": member}).status_code


def detail(client, id):
    return client.get(f"/api/v1/members/{id}").json()


def test_one_payment_covers_two(gym, couple):
    owner, plan = couple
    _, a = gym.register("A")
    person, b = gym.register("B")
    assert join(owner, a, b) == 409  # a one-person plan has no free place
    paid = pay(owner, a, plan).json()
    old = person.get("/api/v1/portal").json()["qr"]
    assert join(owner, a, b) == 201
    now = person.get("/api/v1/portal").json()
    assert now["opens_door"] and now["payer"] == "A" and now["bill"] is None and now["qr"] != old
    assert now["member"]["expires_on"] == paid["period_end"]
    assert scan(owner, b, "desk")["granted"]
    assert detail(owner, a)["group"] == [{"id": b, "name": "B"}]

    _, c = gym.register("C")
    assert join(owner, a, c) == 409 and join(owner, a, a) == 409 and join(owner, b, c) == 409
    assert pay(owner, b, gym.monthly).status_code == 409  # A pays
    assert pay(owner, a, gym.monthly).status_code == 409  # too small for two
    assert person.post("/api/v1/portal/renewals", json={"plan_id": plan}).status_code == 409

    second = pay(owner, a, plan).json()
    assert detail(owner, b)["expires_on"] == second["period_end"]
    owner.post(f"/api/v1/payments/{second['id']}/cancel", json={"reason": "x"})
    assert detail(owner, b)["expires_on"] == paid["period_end"]
    owner.post(f"/api/v1/payments/{paid['id']}/cancel", json={"reason": "x"})
    assert (detail(owner, b)["status"], detail(owner, b)["expires_on"]) == ("pending", None)


def test_leaving_keeps_only_their_own_time(gym, couple):
    owner, plan = couple
    _, a = gym.register("A")
    _, b = gym.register("B")
    own = pay(owner, b, gym.monthly).json()["period_end"]
    pay(owner, a, plan)
    join(owner, a, b)
    last = pay(owner, a, plan).json()
    assert detail(owner, b)["expires_on"] > own
    assert owner.delete(f"/api/v1/members/{b}/group").status_code == 200
    assert owner.delete(f"/api/v1/members/{b}/group").status_code == 409
    left = detail(owner, b)
    assert (left["expires_on"], left["payer"], left["plan"]) == (own, None, "Gold")
    owner.post(f"/api/v1/payments/{last['id']}/cancel", json={"reason": "x"})
    assert detail(owner, b)["expires_on"] == own  # no longer part of it
    assert pay(owner, b, gym.monthly).status_code == 201


def test_group_before_the_first_payment(gym, couple):
    owner, plan = couple
    _, a = gym.register("A")
    _, b = gym.register("B")
    pay(owner, a, plan)
    change_member(a, expires_on=TODAY - timedelta(days=3))
    assert join(owner, a, b) == 201
    assert not scan(owner, b, "desk")["granted"]  # joined a plan that has ended
    pay(owner, a, plan)
    assert scan(owner, b, "desk")["granted"]
    assert [i["member"] for i in owner.get("/api/v1/invoices?status=open").json()["items"]] == []
