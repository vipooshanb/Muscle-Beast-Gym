"""Tests run on a real MySQL database (gym_manage_test), built with the real migrations.

Every test starts with an empty gym: two branches, two plans, an owner and one receptionist.
"""

import itertools
import json
import os
import re
from dataclasses import dataclass

from dotenv import dotenv_values

from tests import BACKEND

base = os.environ.get("TEST_DATABASE_URL") or re.sub(
    r"/gym_manage_musclebeast(\?|$)", r"/gym_manage_test\1", dotenv_values(BACKEND / ".env")["DATABASE_URL"]
)
os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=base,
    SECRET_KEY="test-key-" * 5,
    JWT_SECRET="test-jwt-" * 5,
    CORS_ORIGINS="https://app.friend.test",
    VAPID_PUBLIC_KEY="test-public-key",
    VAPID_PRIVATE_KEY="test-private-key",
    DEMO_DATA="false",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.cli import reset_test_database  # noqa: E402
from app.core.security import hash_token  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Branch, Gym, Member, Plan  # noqa: E402
from app.services import push  # noqa: E402
from app.services.staff import add_employee, give_login  # noqa: E402

PASSWORD = "test-password-1"
HOST = "gym.test"
OWNER, DESK = "owner@gym.test", "desk@gym.test"
DEVICE_KEY = "device-key-north"
counter = itertools.count(1)


@pytest.fixture(scope="session", autouse=True)
def database():
    reset_test_database()


class Browser(TestClient):
    """Keeps the access token after a login, like our website does."""

    def __init__(self):
        super().__init__(app, base_url=f"http://{HOST}")

    def login(self, name: str, password: str = PASSWORD):
        return self.keep(self.post("/api/v1/auth/login", json={"login": name, "password": password}))

    def keep(self, r):
        if r.is_success:
            self.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
        return r


@dataclass
class TestGym:
    __test__ = False
    branches: list[int]
    monthly: int
    quarter: int

    def owner(self) -> Browser:
        return self._login(OWNER)

    def desk(self) -> Browser:
        return self._login(DESK)

    def _login(self, email: str) -> Browser:
        c = Browser()
        assert c.login(email).status_code == 200
        return c

    def register(self, name="Test Person"):
        """Registers on the website. Returns the member's browser and their id."""
        c = Browser()
        body = {"name": name, "phone": f"07{next(counter):08d}", "password": PASSWORD}
        r = c.keep(
            c.post("/api/v1/auth/register", json={**body, "plan_id": self.monthly, "branch_id": self.branches[0]})
        )
        assert r.status_code == 201, r.text
        return c, c.get("/api/v1/portal").json()["member"]["id"]

    def turn(self, portal: str, key: str, on: bool) -> None:
        r = self.owner().put("/api/v1/settings/features", json={"portal": portal, "key": key, "on": on})
        assert r.status_code == 200, r.text


def make_gym(**values) -> TestGym:
    with SessionLocal() as db:
        db.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in Base.metadata.sorted_tables:
            db.execute(text(f"DELETE FROM {table.name}"))
        db.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        gym = Gym(id=1, name="Test Gym", phone="070 000 0000", **values)
        north = Branch(name="North", address="1 North Road", device_key_hash=hash_token(DEVICE_KEY))
        south = Branch(name="South", address="2 South Road", device_key_hash=hash_token("south"))
        monthly = Plan(name="Gold", months=1, price=3500)
        quarter = Plan(name="Gold", months=3, price=8750)
        for row in (gym, north, south, monthly, quarter):
            db.add(row)
            db.flush()
        for name, email, role, branch_id in (
            ("Owner One", OWNER, "owner", None),
            ("Desk One", DESK, "reception", north.id),
        ):
            give_login(db, add_employee(db, gym, name=name, branch_id=branch_id), email, PASSWORD, role)
        db.commit()
        return TestGym([north.id, south.id], monthly.id, quarter.id)


@pytest.fixture(autouse=True)
def pushed(monkeypatch) -> list[tuple[str, dict]]:
    """Notifications are kept here instead of going to real phones: (endpoint, message)."""
    sent: list[tuple[str, dict]] = []
    monkeypatch.setattr(push, "run", lambda job, *args: job(*args))
    monkeypatch.setattr(push, "deliver", lambda sub, payload: sent.append((sub["endpoint"], json.loads(payload))))
    return sent


@pytest.fixture
def gym() -> TestGym:
    return make_gym()


def pay(client, member_id, plan_id, **more):
    return client.post("/api/v1/payments", json={"member_id": member_id, "plan_id": plan_id, "method": "cash", **more})


def scan(client, code, method="qr", **headers):
    return client.post("/api/v1/door/check-in", json={"method": method, "code": str(code)}, headers=headers).json()


def change_member(member_id, **values):
    with SessionLocal() as db:
        m = db.get(Member, member_id)
        for k, v in values.items():
            setattr(m, k, v)
        db.commit()
