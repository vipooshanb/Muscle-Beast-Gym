from datetime import date

from app.core.time import today
from tests.conftest import Browser, change_member, pay

TODAY = today("Asia/Colombo")
HEAD = "name,phone,plan,months,paid_until,branch\n"


def load(client, rows):
    return client.post("/api/v1/members/import", json={"csv": "\ufeff" + HEAD + rows}).json()


def test_import(gym):
    owner = gym.owner()
    assert load(owner, "Asha Silva,0771000001,gold,1,2030-01-31,South\nNimal,771000002,Gold,3,,\n\n") == {
        "added": 2,
        "problems": [],
    }
    people = {m["name"]: m for m in owner.get("/api/v1/members").json()["items"]}
    assert people["Asha Silva"]["status"] == "active" and people["Asha Silva"]["branch"] == "South"
    assert people["Nimal"]["status"] == "pending" and people["Nimal"]["phone"] == "0771000002"


def test_import_adds_nobody_when_a_row_is_wrong(gym):
    owner = gym.owner()
    r = load(owner, "Good,0771000003,Gold,1,,\n,12,Silver,x,31/01/2030,West\nAgain,0771000003,Gold,1,,\n")
    assert r["added"] == 0 and len(r["problems"]) == 2
    for text in ("Row 3", "name is empty", "phone “12”", "no plan “Silver”", "31/01/2030", "no branch “West”"):
        assert text in r["problems"][0]
    assert "already used" in r["problems"][1]
    assert owner.get("/api/v1/members").json()["total"] == 0
    for bad in ("", "a,b\n1,2", HEAD):
        assert owner.post("/api/v1/members/import", json={"csv": bad}).json()["problems"]


def test_imported_member_renews_and_cancel_restores(gym):
    owner = gym.owner()
    load(owner, "Asha,0771000004,Gold,1,2030-01-31,\n")
    id = owner.get("/api/v1/members").json()["items"][0]["id"]
    p = pay(owner, id, gym.monthly).json()
    assert (p["period_start"], p["period_end"]) == ("2030-02-01", "2030-02-28")
    owner.post(f"/api/v1/payments/{p['id']}/cancel", json={"reason": "x"})
    assert owner.get(f"/api/v1/members/{id}").json()["expires_on"] == "2030-01-31"


def test_numbers_agree(gym):
    owner = gym.owner()
    a, b, c = (gym.register()[1] for _ in range(3))
    pay(owner, a, gym.monthly)
    pay(owner, b, gym.quarter, method="card")
    pay(owner, c, gym.monthly)
    change_member(c, expires_on=date(2020, 1, 1))
    gym.register()
    o = owner.get("/api/v1/overview?months=12&week=1").json()
    assert [o[k] for k in ("total", "active", "expired", "pending", "taken_today")] == [3, 2, 1, 1, 15750]
    assert (
        o["mix"] == [{"plan": "Gold", "count": 2}] and len(o["revenue"]) == 12 and o["revenue"][-1]["amount"] == 15750
    )
    owner.post("/api/v1/expenses", json={"label": "Rent", "category": "Rent", "amount": 5000, "spent_on": str(TODAY)})
    r = owner.get("/api/v1/reports?months=3").json()
    assert r["months"][-1] == {"month": str(TODAY.replace(day=1)), "income": 15750, "expenses": 5000}
    assert r["methods"] == [["card", 8750], ["cash", 7000]] and r["plans"] == [["Gold", 15750]]
    assert owner.get("/api/v1/reports?months=99").status_code == 422
    expense = owner.get("/api/v1/expenses").json()[0]["id"]
    owner.delete(f"/api/v1/expenses/{expense}")
    assert owner.get("/api/v1/expenses").json() == []


def test_branch_filter(gym):
    owner = gym.owner()
    _, id = gym.register()
    north, south = ({"X-Branch-Id": str(b)} for b in gym.branches)
    owner.post("/api/v1/payments", json={"member_id": id, "plan_id": gym.monthly, "method": "cash"}, headers=north)
    assert owner.get("/api/v1/overview", headers=north).json()["taken_today"] == 3500
    assert owner.get("/api/v1/overview", headers=south).json()["taken_today"] == 0


def test_search_and_pages(gym):
    for name in ("Asha", "Ashan", "100% Beast"):
        gym.register(name)
    owner = gym.owner()
    find = lambda **p: owner.get("/api/v1/members", params=p).json()  # noqa: E731
    assert find(q="asha")["total"] == 2 and find(q="%")["total"] == 1 and find(q="_")["total"] == 0
    first, second = find(size=2, page=1), find(size=2, page=2)
    assert first["total"] == 3 and len(first["items"]) == 2 and len(second["items"]) == 1
    assert find(q=first["items"][0]["phone"][-4:])["total"] >= 1


def test_edit_member(gym):
    _, a = gym.register("Before")
    other, _ = gym.register()
    taken = other.get("/api/v1/portal").json()["member"]["phone"]
    desk = gym.desk()
    edit = lambda phone: desk.put(  # noqa: E731
        f"/api/v1/members/{a}", json={"name": "After", "phone": phone, "branch_id": gym.branches[1]}
    )
    assert edit(taken).status_code == 409
    assert edit("0744444444").json()["branch"] == "South"


def test_new_price_shows_on_the_website_but_not_in_history(gym):
    _, id = gym.register()
    owner = gym.owner()
    pay(owner, id, gym.monthly)
    owner.put(f"/api/v1/plans/{gym.monthly}", json={"name": "Gold Plus", "months": 1, "price": 4000})
    plan = next(p for p in Browser().get("/api/v1/site").json()["plans"] if p["id"] == gym.monthly)
    assert (plan["name"], plan["price"]) == ("Gold Plus", 4000)
    old = owner.get("/api/v1/payments").json()["items"][0]
    assert (old["plan"], old["amount"]) == ("Gold", 3500)
    owner.put(f"/api/v1/plans/{gym.monthly}", json={"name": "Gold Plus", "months": 1, "price": 4000, "active": False})
    assert pay(owner, id, gym.monthly).status_code == 409
    assert gym.monthly not in [p["id"] for p in Browser().get("/api/v1/site").json()["plans"]]


def test_settings_and_history(gym):
    owner = gym.owner()
    body = {"name": "Renamed", "phone": "", "email": "a@b.lk", "bank_details": "", "grace_days": 3, "any_branch": False}
    assert owner.put("/api/v1/settings", json=body).status_code == 200
    s = owner.get("/api/v1/settings").json()
    assert {k: s[k] for k in body} == body and s["log"][0]["what"] == "Changed the gym settings"
