"""Invoices, part payments, renewal requests and bank slips."""

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

from app.core.time import add_months, today
from app.db.session import SessionLocal
from app.models import Gym
from app.services import invoices
from tests.conftest import change_member, pay, scan

TODAY = today("Asia/Colombo")
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 50).decode()


def new_day(gym) -> int:
    """What the first visit of the next day does."""
    with SessionLocal() as db:
        made = invoices.make_due(db, db.get(Gym, 1))
        db.commit()
        return made


def bills(client, **params):
    return client.get("/api/v1/invoices", params=params).json()["items"]


def portal(person):
    return person.get("/api/v1/portal").json()


def test_registration_makes_a_bill(gym):
    person, id = gym.register()
    bill = portal(person)["bill"]
    assert (bill["amount"], bill["left"], bill["status"]) == (3500, 3500, "due")
    assert bill["due_on"] == str(TODAY + timedelta(days=7))
    desk = gym.desk()
    p = pay(desk, id, gym.monthly).json()
    assert p["invoice_no"] == bill["number"] and portal(person)["bill"] is None
    paid = bills(desk)[0]
    assert (paid["status"], paid["left"], paid["period_end"]) == ("paid", 0, p["period_end"])


def test_part_payments_open_the_door_only_when_all_is_paid(gym):
    person, id = gym.register()
    desk = gym.desk()
    first = pay(desk, id, gym.monthly, amount=1500).json()
    assert (first["amount"], first["period_end"]) == (1500, None)
    assert portal(person)["member"]["status"] == "pending" and scan(desk, id, "desk")["granted"] is False
    assert bills(desk, status="part")[0]["left"] == 2000
    assert pay(desk, id, gym.monthly, amount=2001).status_code == 422
    assert pay(desk, id, gym.monthly, amount=0).status_code == 422
    assert pay(desk, id, gym.quarter).status_code == 409  # part of another plan is paid already
    last = pay(desk, id, gym.monthly).json()
    assert last["amount"] == 2000 and last["period_start"] == str(TODAY)
    assert scan(desk, id, "desk")["granted"]
    assert gym.owner().get("/api/v1/overview").json()["taken_today"] == 3500


def test_cancelling_part_payments(gym):
    person, id = gym.register()
    owner = gym.owner()
    one = pay(owner, id, gym.monthly, amount=1000).json()
    two = pay(owner, id, gym.monthly).json()
    cancel = lambda p: owner.post(f"/api/v1/payments/{p['id']}/cancel", json={"reason": "x"}).status_code
    assert cancel(one) == 409 and cancel(two) == 200
    now = portal(person)
    assert (now["bill"]["paid"], now["member"]["status"], now["opens_door"]) == (1000, "pending", False)
    assert cancel(one) == 200 and portal(person)["bill"]["left"] == 3500


def test_renewal_bills_come_by_themselves_once(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    assert new_day(gym) == 0
    ends = TODAY + timedelta(days=5)
    change_member(id, expires_on=ends)
    assert new_day(gym) == 1 and new_day(gym) == 0
    assert bills(desk, status="open")[0]["due_on"] == str(ends)
    # Paid early: the new month is added to the time left.
    assert pay(desk, id, gym.monthly).json()["period_end"] == str(add_months(ends + timedelta(1), 1) - timedelta(1))


def test_late_bills_do_not_pile_up(gym):
    _, id = gym.register()
    owner = gym.owner()
    pay(owner, id, gym.monthly)
    change_member(id, expires_on=TODAY - timedelta(days=40))
    assert new_day(gym) == 1
    late = bills(owner, status="overdue")
    assert [(b["days_late"], b["left"]) for b in late] == [(40, 3500)]
    totals = owner.get("/api/v1/invoices/totals").json()
    assert totals == {"taken_today": 3500, "payments_today": 1, "late": 1, "owed": 3500, "new_today": 2}
    # Someone who left: cancelled once, and it does not come back.
    assert owner.post(f"/api/v1/invoices/{late[0]['id']}/cancel", json={"reason": "Left"}).status_code == 200
    assert new_day(gym) == 0
    assert pay(owner, id, gym.monthly).json()["period_start"] == str(TODAY)  # and they can still come back


def test_the_first_visit_of_the_day_makes_the_bills(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    change_member(id, expires_on=TODAY - timedelta(days=1))
    with SessionLocal() as db:
        db.get(Gym, 1).invoiced_on = TODAY - timedelta(days=1)
        db.commit()
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda _: desk.get("/api/v1/members").status_code, range(6)))
    assert codes == [200] * 6 and len(bills(desk, status="open")) == 1


def test_owner_gives_a_discount(gym):
    _, id = gym.register()
    owner, desk = gym.owner(), gym.desk()
    bill = bills(owner)[0]
    body = {"amount": 3000, "due_on": str(TODAY), "note": "Student"}
    assert desk.put(f"/api/v1/invoices/{bill['id']}", json=body).status_code == 403
    assert desk.post(f"/api/v1/invoices/{bill['id']}/cancel", json={"reason": "x"}).status_code == 403
    assert owner.put(f"/api/v1/invoices/{bill['id']}", json=body).json()["left"] == 3000
    # A new price does not undo the discount, but changes everyone else's unpaid bill.
    gym.register("Other")
    owner.put(f"/api/v1/plans/{gym.monthly}", json={"name": "Gold", "months": 1, "price": 4000})
    assert {b["amount"] for b in bills(owner)} == {3000, 4000}
    assert pay(desk, id, gym.monthly).json()["amount"] == 3000
    assert owner.put(f"/api/v1/invoices/{bill['id']}", json=body).status_code == 409


def test_changing_the_plan_at_the_desk_changes_the_bill(gym):
    _, id = gym.register()
    desk = gym.desk()
    assert pay(desk, id, gym.quarter).json()["amount"] == 8750
    assert [(b["amount"], b["months"], b["status"]) for b in bills(desk)] == [(8750, 3, "paid")]


def test_free_card(gym):
    owner = gym.owner()
    owner.post("/api/v1/plans", json={"name": "Free", "months": 1, "price": 0, "public": False})
    free = next(p["id"] for p in owner.get("/api/v1/plans").json() if p["name"] == "Free")
    _, id = gym.register()
    assert pay(owner, id, free).json()["amount"] == 0 and scan(owner, id, "desk")["granted"]


def test_plans_kept_off_the_website(gym):
    owner = gym.owner()
    owner.post("/api/v1/plans", json={"name": "Free", "months": 1, "price": 0, "public": False})
    free = next(p["id"] for p in owner.get("/api/v1/plans").json() if p["name"] == "Free")
    person, _ = gym.register()
    assert free not in [p["id"] for p in person.get("/api/v1/site").json()["plans"]]
    body = {
        "name": "A",
        "phone": "0722222222",
        "password": "long-enough",
        "plan_id": free,
        "branch_id": gym.branches[0],
    }
    assert person.post("/api/v1/auth/register", json=body).status_code == 422
    assert person.post("/api/v1/portal/renewals", json={"plan_id": free}).status_code == 422


def test_rejecting_a_registration_closes_the_bill(gym):
    _, id = gym.register()
    desk = gym.desk()
    desk.post(f"/api/v1/members/{id}/state", json={"action": "reject"})
    assert bills(desk)[0]["status"] == "cancelled" and bills(desk, status="open") == []


def test_filters_and_excel(gym):
    for name in ("=HYPERLINK(1)", "Asha"):
        gym.register(name)
    desk = gym.desk()
    assert [b["member"] for b in bills(desk, q="ash")] == ["Asha"]
    assert [b["number"] for b in bills(desk, q="1")] == [1]
    assert len(bills(desk, month=str(TODAY))) == 2 and len(bills(desk, q="gold")) == 2
    assert len(bills(desk, first=str(TODAY), last=str(TODAY))) == 2
    assert bills(desk, last=str(TODAY - timedelta(days=1))) == []
    sheet = desk.get("/api/v1/invoices/export").json()
    assert sheet.count("\n") == 3 and ",'=HYPERLINK(1)," in sheet


def test_renewal_request(gym):
    person, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    ask = lambda: person.post("/api/v1/portal/renewals", json={"plan_id": gym.quarter}).status_code
    assert (ask(), ask()) == (201, 409)
    assert desk.get("/api/v1/todo").json()["renewals"] == 1
    waiting = desk.get("/api/v1/renewals").json()["items"][0]
    assert (waiting["months"], waiting["price"]) == (3, 8750)
    answer = lambda **b: desk.post(f"/api/v1/renewals/{waiting['id']}/answer", json=b).status_code
    assert answer(approve=False) == 422  # needs a reason
    assert answer(approve=True) == 200 and answer(approve=True) == 409
    now = portal(person)
    assert now["renewal"]["status"] == "approved" and now["bill"]["amount"] == 8750
    assert ask() == 201  # may ask again later


def send(person, amount=3500, file=PNG):
    return person.post("/api/v1/portal/slips", json={"amount": amount, "note": "Ref 1", "file": file})


def test_slip_approved(gym):
    person, _ = gym.register()
    desk = gym.desk()
    assert send(person).status_code == 201 and send(person).status_code == 409
    assert not portal(person)["opens_door"]  # a photo is not money
    slip = desk.get("/api/v1/slips").json()["items"][0]
    assert desk.get(f"/api/v1/slips/{slip['id']}/file").json() == {"type": "image/png", "data": PNG}
    with ThreadPoolExecutor(3) as pool:
        codes = list(
            pool.map(
                lambda _: desk.post(f"/api/v1/slips/{slip['id']}/answer", json={"approve": True}).status_code,
                range(3),
            )
        )
    assert sorted(codes) == [200, 409, 409]  # two people press approve at once
    now = portal(person)
    assert now["opens_door"] and now["slip"]["status"] == "approved"
    assert [(p["amount"], p["method"]) for p in now["payments"]] == [(3500, "bank")]


def test_slip_rejected_or_for_less(gym):
    person, _ = gym.register()
    desk = gym.desk()
    send(person)
    answer = lambda **b: desk.post(f"/api/v1/slips/{desk.get('/api/v1/slips').json()['items'][0]['id']}/answer", json=b)
    assert answer(approve=False, reason="The photo is not clear").status_code == 200
    assert portal(person)["slip"]["reason"] == "The photo is not clear" and portal(person)["bill"]["left"] == 3500
    send(person)
    assert answer(approve=True, amount=2000).status_code == 200  # the bank shows less than they wrote
    now = portal(person)
    assert now["bill"]["left"] == 1500 and not now["opens_door"]


def test_slip_after_paying_at_the_desk(gym):
    person, id = gym.register()
    desk = gym.desk()
    send(person)
    pay(desk, id, gym.monthly)
    slip = desk.get("/api/v1/slips").json()["items"][0]["id"]
    assert desk.post(f"/api/v1/slips/{slip}/answer", json={"approve": True}).status_code == 409
    assert desk.get("/api/v1/todo").json()["slips"] == 1  # still waiting for a real answer
    assert len(portal(person)["payments"]) == 1


@pytest.mark.parametrize(
    "data", [b"<html><script>", b"MZ\x90\x00", b"", b"\x89PNG\r\n\x1a\n" + b"x" * 5_000_001, b"<svg xmlns='x'/>"]
)
def test_bad_slip_files(gym, data):
    person, _ = gym.register()
    assert send(person, file=base64.b64encode(data).decode()).status_code in (413, 422)
    assert send(person, amount=3501).status_code == 422


def test_something_huge_is_refused(gym):
    person, _ = gym.register()
    assert send(person, file="A" * 9_000_000).status_code == 413
