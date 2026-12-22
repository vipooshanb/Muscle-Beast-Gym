import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

from app.core.time import today
from app.data.ready_programs import READY
from app.db.session import SessionLocal
from app.models import Assignment, Tick

TODAY = today("Asia/Colombo")
WORKOUT = {
    "kind": "workout",
    "name": "Two days",
    "days": [
        {"name": "A", "items": [{"name": "Squat", "sets": 3, "reps": "10", "rest": 60}]},
        {"name": "B", "items": [{"name": "Row", "sets": 3, "reps": "8"}, {"name": "Press", "sets": 2, "reps": "8"}]},
    ],
}


def make(client, body=WORKOUT):
    return client.post("/api/v1/programs", json=body).json()["id"]


def give(client, program, member):
    return client.post(f"/api/v1/programs/{program}/members", json={"member_id": member}).status_code


def mine(person):
    return person.get("/api/v1/portal/programs").json()


def test_follow_a_workout(gym):
    desk = gym.desk()
    person, id = gym.register("Asha")
    program = make(desk)
    assert give(desk, program, id) == 201 and give(desk, program, id) == 409
    my = mine(person)[0]
    assert (my["today"], my["done"], my["given_by"][:4]) == (0, [], "Desk")
    squat = my["days"][0]["items"][0]["id"]
    send = lambda item, done=True: (
        person.post(
            "/api/v1/portal/ticks", json={"assignment_id": my["assignment_id"], "item_id": item, "done": done}
        ).status_code
    )
    with ThreadPoolExecutor(4) as pool:
        assert set(pool.map(lambda _: send(squat), range(4))) == {200}  # quick taps
    assert mine(person)[0]["done"] == [squat] and send("abc") == 422
    row = desk.get(f"/api/v1/programs/{program}").json()["members"][0]
    assert (row["member"], row["active_days"], row["last_tick"]) == ("Asha", 1, str(TODAY))
    assert desk.get(f"/api/v1/members/{id}").json()["programs"][0]["name"] == "Two days"
    send(squat, False)
    assert mine(person)[0]["done"] == []

    # Yesterday was day A, so today starts with B.
    with SessionLocal() as db:
        a = db.get(Assignment, my["assignment_id"])
        db.add(Tick(assignment_id=a.id, item_id=squat, done_on=TODAY - timedelta(days=1)))
        db.commit()
    assert mine(person)[0]["today"] == 1


def test_editing_keeps_the_ticks(gym):
    desk = gym.desk()
    person, id = gym.register()
    program = make(desk)
    give(desk, program, id)
    my = mine(person)[0]
    squat = my["days"][0]["items"][0]["id"]
    person.post("/api/v1/portal/ticks", json={"assignment_id": my["assignment_id"], "item_id": squat, "done": True})
    days = my["days"]
    days[0]["items"].insert(0, {"name": "Warm up", "sets": 1, "reps": "5 minutes"})
    body = {**WORKOUT, "name": "Renamed", "days": days}
    assert desk.put(f"/api/v1/programs/{program}", json=body).status_code == 200
    now = mine(person)[0]
    assert now["name"] == "Renamed" and now["done"] == [squat] and now["days"][0]["items"][1]["id"] == squat


def test_one_of_each_kind(gym):
    desk = gym.desk()
    person, id = gym.register()
    meal = {"kind": "meal", "name": "M", "days": [{"name": "Day 1", "items": [{"name": "Rice", "meal": "Lunch"}]}]}
    one, two, food = make(desk), make(desk, {**WORKOUT, "name": "Other"}), make(desk, meal)
    for p in (one, two, food):
        assert give(desk, p, id) == 201
    assert [p["name"] for p in mine(person)] == ["Other", "M"]
    assert desk.get("/api/v1/programs?kind=workout").json()[0]["followers"] == 1
    desk.delete(f"/api/v1/assignments/{mine(person)[1]['assignment_id']}")
    desk.delete(f"/api/v1/programs/{two}")
    assert mine(person) == [] and desk.get(f"/api/v1/programs/{two}").status_code == 404
    assert give(desk, food, id) == 201  # can be given again


def test_bad_programs(gym):
    desk = gym.desk()
    for change in (
        {"days": []},
        {"name": " "},
        {"days": [{"name": "A", "items": []}]},
        {"days": [{"name": "A", "items": [{"name": "Squat"}]}]},
        {"kind": "meal"},
    ):
        assert desk.post("/api/v1/programs", json={**WORKOUT, **change}).status_code == 422


@pytest.mark.parametrize("ready", READY, ids=lambda r: r["name"])
def test_ready_programs(gym, ready):
    desk = gym.desk()
    offered = desk.get("/api/v1/programs/ready", params={"kind": ready["kind"]}).json()
    assert ready["name"] in [p["name"] for p in offered]
    assert desk.post("/api/v1/programs", json=copy.deepcopy(ready)).status_code == 201
    if ready["kind"] == "meal":  # the text promises an energy figure
        promised = int(ready["note"].split()[1].replace(",", ""))
        a_day = sum(i["kcal"] for d in ready["days"] for i in d["items"]) / len(ready["days"])
        assert abs(a_day - promised) < 60, a_day
