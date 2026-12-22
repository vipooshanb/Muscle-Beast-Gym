from datetime import timedelta

from app.core.time import today, utcnow
from app.db.session import SessionLocal
from app.models import AccessEvent
from tests.conftest import DEVICE_KEY, Browser, change_member, pay, scan

TODAY = today("Asia/Colombo")


def board(client, **params):
    return client.get("/api/v1/attendance", params=params).json()


def test_in_and_out(gym):
    desk = gym.desk()
    ids = [gym.register(n)[1] for n in ("A", "B")]
    for id in ids:
        pay(desk, id, gym.monthly)
        scan(desk, id, "desk")
    scan(desk, "nonsense")
    now = board(desk)
    assert (now["people"], len(now["inside"]), now["unknown"], now["month"]) == (2, 2, 1, 2)

    out = desk.post("/api/v1/door/check-in", json={"method": "desk", "code": str(ids[0]), "direction": "out"}).json()
    assert out["granted"] and out["reason"] == "Went out"
    now = board(desk)
    assert [e["name"] for e in now["inside"]] == ["B"] and now["month"] == 2 and now["people"] == 2


def test_nobody_is_kept_inside(gym):
    person, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    qr = person.get("/api/v1/portal").json()["qr"]
    device = lambda way: (
        Browser()
        .post(
            "/api/v1/door/scan",
            headers={"X-Device-Key": DEVICE_KEY},
            json={"method": "qr", "code": qr, "direction": way},
        )
        .json()["open"]
    )
    assert device("in") and not device("in")
    change_member(id, expires_on=TODAY - timedelta(days=1), pass_version=99)
    assert device("out") and not device("in")


def test_forgotten_exits_and_other_days(gym):
    _, id = gym.register()
    desk = gym.desk()
    pay(desk, id, gym.monthly)
    scan(desk, id, "desk")
    with SessionLocal() as db:
        db.query(AccessEvent).filter_by(member_id=id).one().at = utcnow() - timedelta(hours=4)
        db.commit()
    assert board(desk)["inside"] == []
    assert board(desk, day=str(TODAY - timedelta(days=40)))["people"] == 0


def test_by_member(gym):
    desk = gym.desk()
    ids = {n: gym.register(n)[1] for n in ("Often", "Never")}
    for id in ids.values():
        pay(desk, id, gym.monthly)
    for _ in range(3):
        scan(desk, ids["Often"], "desk")
    rows = desk.get("/api/v1/attendance/members").json()
    assert [(r["name"], r["visits"]) for r in rows["items"]] == [("Often", 3), ("Never", 0)]
    assert desk.get("/api/v1/attendance/members?q=nev").json()["total"] == 1


def test_overview_periods(gym):
    owner, desk = gym.owner(), gym.desk()
    for back in (0, 1, 8, 40):
        _, id = gym.register()
        pay(desk, id, gym.monthly)
        change_member(id, created_at=utcnow() - timedelta(days=back))
    get = lambda p, c=owner: c.get(f"/api/v1/overview?period={p}").json()["period"]
    assert [get(p)["joined"] for p in ("today", "yesterday", "7d", "30d", "3mo", "6mo")] == [1, 1, 2, 3, 4, 4]
    month = get("30d")
    assert (month["joined_before"], month["taken"], len(month["new_members"])) == (1, 14000, 30)
    assert month["new_members"][-1] == {"day": str(TODAY), "count": 1}
    long = get("6mo")
    assert long["weekly"] and len(long["new_members"]) == 26 and sum(p["count"] for p in long["new_members"]) == 4
    assert len(get("today")["new_members"]) == 7
    assert get("30d", desk)["taken"] is None  # totals need the reports switch
