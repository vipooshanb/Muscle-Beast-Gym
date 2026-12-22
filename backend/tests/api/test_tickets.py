NEW = {"subject": "Scanner stopped", "category": "Door", "text": "It beeps twice."}


def test_member_asks_and_staff_answer(gym):
    (person, id), (stranger, _), desk = gym.register(), gym.register(), gym.desk()
    ticket = person.post("/api/v1/portal/tickets", json=NEW).json()["id"]
    assert desk.get("/api/v1/todo").json()["tickets"] == 1
    assert desk.get("/api/v1/tickets", params={"q": "scanner"}).json()["items"][0]["member_id"] == id
    desk.post(f"/api/v1/tickets/{ticket}/reply", json={"text": "Restart it."})
    assert desk.get("/api/v1/todo").json()["tickets"] == 0
    seen = person.get(f"/api/v1/portal/tickets/{ticket}").json()
    assert [(m["from_staff"], m["text"]) for m in seen["messages"]] == [(False, NEW["text"]), (True, "Restart it.")]
    assert person.post(f"/api/v1/portal/tickets/{ticket}/reply", json={"text": "Thanks"}).json()["answered"] is False

    assert stranger.get(f"/api/v1/portal/tickets/{ticket}").status_code == 404
    assert stranger.post(f"/api/v1/portal/tickets/{ticket}/reply", json={"text": "Hi"}).status_code == 404
    assert stranger.get("/api/v1/portal/tickets").json()["items"] == []

    desk.post(f"/api/v1/tickets/{ticket}/state", json={"open": False})
    assert person.post(f"/api/v1/portal/tickets/{ticket}/reply", json={"text": "x"}).status_code == 409
    listed = desk.get("/api/v1/tickets").json()
    assert (listed["open"], listed["closed"], listed["total"]) == (0, 1, 1)
    assert desk.get("/api/v1/tickets?status=open").json()["items"] == []


def test_staff_write_their_own_and_it_waits_until_closed(gym):
    desk = gym.desk()
    id = desk.post("/api/v1/tickets", json=NEW).json()["id"]
    assert desk.get("/api/v1/todo").json()["tickets"] == 1
    gym.owner().post(f"/api/v1/tickets/{id}/reply", json={"text": "I will call them."})
    assert desk.get("/api/v1/todo").json()["tickets"] == 1
    desk.post(f"/api/v1/tickets/{id}/state", json={"open": False})
    assert desk.get("/api/v1/todo").json()["tickets"] == 0


def test_limits(gym):
    desk = gym.desk()
    assert desk.post("/api/v1/tickets", json={**NEW, "text": " "}).status_code == 422
    assert desk.post("/api/v1/tickets", json={**NEW, "category": "Spam"}).status_code == 422
