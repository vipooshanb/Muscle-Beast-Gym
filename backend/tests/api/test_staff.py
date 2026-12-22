from app.core.time import today
from tests.conftest import DESK, PASSWORD, Browser, pay, scan

TODAY = str(today("Asia/Colombo"))


def add(owner, **more):
    body = {"name": "Trainer One", "position": "Trainer", "department": "Fitness", "salary": 50000, **more}
    return owner.post("/api/v1/staff", json=body)


def find(owner, name="Trainer One"):
    return next(s for s in owner.get("/api/v1/staff").json() if s["name"] == name)


def test_staff_without_a_login(gym):
    owner = gym.owner()
    assert add(owner, phone="+94 77 111 2222").status_code == 201
    person = find(owner)
    assert (person["role"], person["phone"], person["active"], person["joined_on"]) == (None, "0771112222", True, TODAY)
    assert add(owner, phone="12").status_code == 422
    assert add(owner, role="reception").status_code == 422  # a login needs an email and a password
    assert owner.post(f"/api/v1/staff/{person['id']}/password", json={"password": "long-enough"}).status_code == 409


def test_give_and_remove_a_login(gym):
    owner = gym.owner()
    add(owner, branch_id=gym.branches[1])
    id = find(owner)["id"]
    email = f"trainer{id}@gym.test"
    login = lambda: Browser().post("/api/v1/auth/login", json={"login": email, "password": PASSWORD}).status_code
    give = lambda e: (
        owner.post(
            f"/api/v1/staff/{id}/login", json={"email": e, "password": PASSWORD, "role": "reception"}
        ).status_code
    )
    assert login() == 401 and give(DESK) == 409 and give(email) == 200 and give(email) == 409
    assert login() == 200
    body = {"name": "Trainer Two", "position": "Head trainer", "salary": 60000, "branch_id": gym.branches[0]}
    assert owner.put(f"/api/v1/staff/{id}", json=body).status_code == 200
    changed = find(owner, "Trainer Two")
    assert (changed["branch"], changed["role"], changed["joined_on"]) == ("North", "reception", TODAY)
    assert owner.delete(f"/api/v1/staff/{id}/login").status_code == 200 and login() == 401
    assert give(email) == 200 and login() == 200  # back again, with the same email


def test_finger_numbers_are_shared_with_members(gym):
    owner = gym.owner()
    add(owner)
    id = find(owner)["id"]
    _, member = gym.register()
    pay(owner, member, gym.monthly)
    numbers = [
        owner.post(f"/api/v1/{path}/finger").json()["finger_no"]
        for path in (f"members/{member}", f"staff/{id}", f"staff/{id}")
    ]
    assert numbers == [1001, 1002, 1002]
    event = scan(owner, 1002, "finger")
    assert event["granted"] and event["staff"] and event["name"] == "Trainer One"
    assert scan(owner, 1002, "finger")["granted"]  # staff go in and out all day
    assert owner.get("/api/v1/overview").json()["visits_today"] == 0  # only members count as visits
    assert len(owner.get(f"/api/v1/staff/{id}").json()["visits"]) == 2

    assert owner.delete(f"/api/v1/staff/{id}").status_code == 200
    assert scan(owner, 1002, "finger")["reason"] == "No longer works here"
    assert find(owner)["active"] is False
    owner.post(f"/api/v1/staff/{id}/return")
    assert scan(owner, 1002, "finger")["granted"]


def test_salary_is_an_expense(gym):
    owner = gym.owner()
    add(owner)
    id = find(owner)["id"]
    assert owner.post(f"/api/v1/staff/{id}/salary", json={"amount": 50000, "spent_on": TODAY}).status_code == 201
    assert owner.get(f"/api/v1/staff/{id}").json()["salaries"][0]["amount"] == 50000
    assert owner.get("/api/v1/reports").json()["months"][-1]["expenses"] == 50000


def test_owner_cannot_remove_themself(gym):
    owner = gym.owner()
    me = next(s["id"] for s in owner.get("/api/v1/staff").json() if s["you"])
    assert owner.delete(f"/api/v1/staff/{me}").status_code == 409
    assert owner.delete(f"/api/v1/staff/{me}/login").status_code == 409
