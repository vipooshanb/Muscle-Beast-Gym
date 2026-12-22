"""From registration to the door, and money."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from app.core.time import today
from tests.conftest import DEVICE_KEY, Browser, change_member, make_gym, pay, scan

TODAY = today("Asia/Colombo")


def test_register_pay_enter_and_new_qr(gym):
    person, id = gym.register()
    desk = gym.desk()
    assert [m["id"] for m in desk.get("/api/v1/members?status=pending").json()["items"]] == [id]

    first = person.get("/api/v1/portal").json()
    assert not first["opens_door"]
    assert scan(desk, first["qr"])["reason"] == "Payment needed before the first visit"

    assert pay(desk, id, gym.monthly).status_code == 201
    assert scan(desk, first["qr"])["reason"].startswith("Old QR code")

    now = person.get("/api/v1/portal").json()
    assert now["opens_door"] and now["qr"] != first["qr"]
    assert scan(desk, now["qr"])["granted"]
    assert scan(desk, now["qr"])["reason"].startswith("Already used")
    assert scan(desk, id, "desk")["granted"]  # reception can see the person
    assert len(person.get("/api/v1/portal").json()["visits"]) == 2


def test_expired_until_paid_again(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    finger = desk.post(f"/api/v1/members/{id}/finger").json()["finger_no"]
    assert desk.post(f"/api/v1/members/{id}/finger").json()["finger_no"] == finger
    change_member(id, expires_on=TODAY - timedelta(days=1))
    assert scan(desk, finger, "finger")["reason"].startswith("Payment due")
    assert pay(desk, id, gym.monthly).json()["period_start"] == str(TODAY)
    assert scan(desk, finger, "finger")["granted"]


def test_gym_can_give_extra_days():
    gym = make_gym(grace_days=2)
    person, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    change_member(id, expires_on=TODAY - timedelta(days=2))
    portal = person.get("/api/v1/portal").json()
    assert portal["member"]["status"] == "expired" and portal["opens_door"]
    assert scan(desk, portal["qr"])["granted"]


def test_one_branch_memberships():
    gym = make_gym(any_branch=False)
    _, id = gym.register()
    owner = gym.owner()
    pay(owner, id, gym.monthly)
    assert scan(owner, id, "desk", **{"X-Branch-Id": str(gym.branches[1])})["reason"] == "This membership is for North"
    assert scan(owner, id, "desk", **{"X-Branch-Id": str(gym.branches[0])})["granted"]


def test_blocked(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    act = lambda action: desk.post(f"/api/v1/members/{id}/state", json={"action": action})  # noqa: E731
    assert act("block").json()["status"] == "blocked"
    assert act("block").status_code == 409
    assert scan(desk, id, "desk")["reason"] == "Blocked. See reception"
    assert pay(desk, id, gym.monthly).status_code == 409
    act("unblock")
    assert scan(desk, id, "desk")["granted"]


def test_unknown_codes_are_recorded(gym):
    desk = gym.desk()
    for method, code in (("qr", "hello"), ("finger", "99999"), ("finger", "²"), ("finger", "9" * 50), ("desk", "0")):
        assert scan(desk, code, method)["reason"] == "Not recognised"
    assert len(desk.get("/api/v1/door/events").json()) == 5


def test_paying_early_adds_time(gym):
    _, id = gym.register()
    desk = gym.desk()
    one, two = pay(desk, id, gym.monthly).json(), pay(desk, id, gym.quarter).json()
    assert date.fromisoformat(two["period_start"]) == date.fromisoformat(one["period_end"]) + timedelta(days=1)
    assert (one["receipt_no"], two["receipt_no"]) == (1, 2)


def test_double_click_charges_once(gym):
    _, id = gym.register()
    desk = gym.desk()
    a, b = (pay(desk, id, gym.monthly, request_id="same-click").json() for _ in range(2))
    assert a["id"] == b["id"]
    assert desk.get("/api/v1/payments").json()["total"] == 1


def test_cancel_payment_puts_everything_back(gym):
    person, id = gym.register()
    owner = gym.owner()
    one, two = pay(owner, id, gym.monthly).json(), pay(owner, id, gym.monthly).json()
    cancel = lambda p, who=owner: who.post(f"/api/v1/payments/{p['id']}/cancel", json={"reason": "Wrong plan"})  # noqa: E731
    assert cancel(one, gym.desk()).status_code == 403
    assert cancel(one).status_code == 409  # newest first
    assert cancel(two).json()["cancelled_by"].startswith("Owner")
    assert cancel(two).status_code == 409
    assert person.get("/api/v1/portal").json()["member"]["expires_on"] == one["period_end"]
    cancel(one)
    portal = person.get("/api/v1/portal").json()
    assert portal["member"]["status"] == "pending" and not portal["opens_door"] and portal["payments"] == []
    assert owner.get("/api/v1/overview").json()["taken_today"] == 0
    assert sum(m["income"] for m in owner.get("/api/v1/reports").json()["months"]) == 0
    assert pay(owner, id, gym.monthly).json()["receipt_no"] == 3  # receipt numbers are never used again


def test_same_moment_payments_get_different_receipts(gym):
    people = [gym.register()[1] for _ in range(6)]
    desk = gym.desk()
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda id: pay(desk, id, gym.monthly), people))
    assert [r.status_code for r in results] == [201] * 6
    assert sorted(r.json()["receipt_no"] for r in results) == [1, 2, 3, 4, 5, 6]


def test_same_moment_scans_open_once(gym):
    person, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    qr = person.get("/api/v1/portal").json()["qr"]
    with ThreadPoolExecutor(5) as pool:
        answers = list(pool.map(lambda _: scan(desk, qr)["granted"], range(5)))
    assert answers.count(True) == 1


def test_payments_and_scans_together_do_not_lock_up(gym):
    people = [gym.register()[1] for _ in range(4)]
    desk = gym.desk()
    jobs = [lambda id=id: pay(desk, id, gym.monthly).status_code for id in people * 2]
    jobs += [
        lambda id=id: desk.post("/api/v1/door/check-in", json={"method": "desk", "code": str(id)}).status_code
        for id in people * 3
    ]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda job: job(), jobs))
    assert set(codes) == {200, 201}


def test_device_at_the_door(gym):
    person, id = gym.register()
    pay(gym.desk(), id, gym.monthly)
    send = lambda key: Browser().post(  # noqa: E731
        "/api/v1/door/scan",
        headers={"X-Device-Key": key},
        json={"method": "qr", "code": person.get("/api/v1/portal").json()["qr"]},
    )
    assert send("wrong").status_code == 401
    assert send(DEVICE_KEY).json() == {"open": True, "message": "Paid", "name": "Test Person"}
