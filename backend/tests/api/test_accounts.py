from datetime import timedelta

import jwt
import pytest
from sqlalchemy import select

from app.core.config import Settings, settings
from app.core.time import utcnow
from app.db.session import SessionLocal
from app.models import LoginSession
from tests.conftest import DESK, OWNER, PASSWORD, Browser

COOKIE = "mb_refresh"
ME, REFRESH = "/api/v1/auth/me", "/api/v1/auth/refresh"


def login(name, password=PASSWORD):
    c = Browser()
    return c, c.login(name, password)


def test_login_and_logout(gym):
    c, r = login(OWNER.upper())
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api/v1/auth" in cookie
    body = r.json()
    assert (body["token_type"], body["expires_in"], body["me"]["role"]) == ("bearer", 900, "owner")
    assert c.get(ME).json()["name"] == "Owner One"
    assert len(c.get(ME).json()["branches"]) == 2
    c.post("/api/v1/auth/logout")
    assert c.get(ME).status_code == 401  # the token is useless at once, not after 15 minutes
    assert c.post(REFRESH).status_code == 401


def test_only_a_real_token_works(gym):
    c, r = login(OWNER)
    good = jwt.decode(r.json()["access_token"], settings.jwt_secret, algorithms=["HS256"])
    key = settings.jwt_secret
    bad = {
        "another key": jwt.encode(good, "x" * 40, algorithm="HS256"),
        "too old": jwt.encode({**good, "exp": good["iat"] - 1}, key, algorithm="HS256"),
        "no signature": jwt.encode(good, None, algorithm="none"),
        "unknown login": jwt.encode({**good, "sid": "0" * 32}, key, algorithm="HS256"),
        "no login": jwt.encode({k: v for k, v in good.items() if k != "sid"}, key, algorithm="HS256"),
        "not a token": "hello",
    }
    for name, token in bad.items():
        assert c.get(ME, headers={"Authorization": f"Bearer {token}"}).status_code == 401, name
    assert c.get(ME, headers={"Authorization": f"Bearer {jwt.encode(good, key, algorithm='HS256')}"}).is_success
    assert Browser().get(ME).status_code == 401


def test_refresh_gives_new_tokens(gym):
    c, _ = login(DESK)
    first = c.cookies[COOKIE]
    r = c.keep(c.post(REFRESH))
    assert r.json()["me"]["role"] == "reception" and c.cookies[COOKIE] != first
    assert c.get(ME).is_success


def _use_old_token(old):
    thief = Browser()
    thief.cookies.set(COOKIE, old, domain="gym.test", path="/api/v1/auth")
    return thief.post(REFRESH).status_code


def test_a_stolen_refresh_token_ends_the_login(gym):
    c, _ = login(OWNER)
    old = c.cookies[COOKIE]
    c.keep(c.post(REFRESH))
    assert _use_old_token(old) == 200  # two tabs at the same moment
    c.keep(c.post(REFRESH))
    with SessionLocal() as db:
        db.scalar(select(LoginSession)).refreshed_at = utcnow() - timedelta(minutes=2)
        db.commit()
    c2, _ = login(OWNER)
    older = c2.cookies[COOKIE]
    c2.keep(c2.post(REFRESH))
    with SessionLocal() as db:
        for s in db.scalars(select(LoginSession)):
            s.refreshed_at = utcnow() - timedelta(minutes=2)
        db.commit()
    assert _use_old_token(older) == 401
    assert c2.get(ME).status_code == 401  # the thief and the owner both have to log in again


def test_an_old_login_ends(gym):
    c, _ = login(OWNER)
    with SessionLocal() as db:
        db.scalar(select(LoginSession)).expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert c.get(ME).status_code == 401 and c.post(REFRESH).status_code == 401


def test_each_portal_is_closed_to_the_others(gym):
    person, _ = gym.register()
    desk, owner = gym.desk(), gym.owner()
    for path in ("/api/v1/overview", "/api/v1/members", "/api/v1/settings", "/api/v1/staff"):
        assert person.get(path).status_code == 403, path
        assert Browser().get(path).status_code == 401, path
        assert owner.get(path).status_code == 200, path
    assert desk.get("/api/v1/settings").status_code == 403
    assert desk.get("/api/v1/staff").status_code == 403
    assert owner.get("/api/v1/portal").status_code == 403


def test_too_many_wrong_passwords(gym):
    codes = [login(OWNER, "wrong")[1].status_code for _ in range(settings.login_tries + 1)]
    assert codes == [401] * settings.login_tries + [429]
    assert login(OWNER)[1].status_code == 429  # even the right one has to wait
    assert login(DESK)[1].status_code == 200  # others are not affected


def test_change_own_password_logs_out_everywhere_else(gym):
    here, there = gym.owner(), gym.owner()
    change = lambda current: here.keep(  # noqa: E731
        here.post("/api/v1/auth/password", json={"current": current, "new": "brand-new-pass"})
    )
    assert change("wrong").status_code == 422
    assert change(PASSWORD).status_code == 200
    assert here.get(ME).status_code == 200 and there.get(ME).status_code == 401
    assert login(OWNER)[1].status_code == 401
    assert login(OWNER, "brand-new-pass")[1].status_code == 200


def test_reception_resets_a_members_password(gym):
    person, id = gym.register()
    phone = person.get("/api/v1/portal").json()["member"]["phone"]
    assert gym.desk().post(f"/api/v1/members/{id}/password", json={"password": "given-at-desk"}).status_code == 200
    assert person.get(ME).status_code == 401
    assert login(phone, "given-at-desk")[1].json()["me"]["role"] == "member"


def test_staff(gym):
    owner = gym.owner()
    new = {
        "name": "New Desk",
        "email": "new@gym.test",
        "password": PASSWORD,
        "role": "reception",
        "branch_id": gym.branches[1],
    }
    assert owner.post("/api/v1/staff", json=new).status_code == 201
    assert owner.post("/api/v1/staff", json=new).status_code == 409
    c, r = login(new["email"])
    assert c.get("/api/v1/overview").status_code == 200
    people = {p["email"]: p["id"] for p in owner.get("/api/v1/staff").json()}
    assert owner.delete(f"/api/v1/staff/{people[OWNER]}").status_code == 409  # not yourself
    owner.post(f"/api/v1/staff/{people[new['email']]}/password", json={"password": "changed-for-you"})
    c, r = login(new["email"], "changed-for-you")
    assert r.status_code == 200
    owner.delete(f"/api/v1/staff/{people[new['email']]}")
    assert login(new["email"], "changed-for-you")[1].status_code == 401
    assert c.get(ME).status_code == 401  # and out of the browser they were using


def test_other_websites(gym):
    owner = gym.owner()
    body = {"login": OWNER, "password": PASSWORD}
    for origin, code in (
        ("https://evil.example", 403),
        ("null", 403),
        ("http://gym.test", 200),  # our own website
        ("https://app.friend.test", 200),  # on the list
    ):
        r = owner.post("/api/v1/auth/login", json=body, headers={"Origin": origin})
        assert r.status_code == code, origin
        assert (r.headers.get("access-control-allow-origin") == origin) == ("friend" in origin)
    ask = {"Access-Control-Request-Method": "PUT", "Access-Control-Request-Headers": "authorization,x-branch-id"}
    preflight = lambda origin: Browser().options("/api/v1/settings", headers={"Origin": origin, **ask})  # noqa: E731
    assert preflight("https://evil.example").status_code == 400
    good = preflight("https://app.friend.test")
    assert good.status_code == 200 and good.headers["access-control-allow-credentials"] == "true"


def test_unsafe_settings_do_not_start():
    good = {"_env_file": None, "environment": "production", "database_url": "x", "cors_origins": ""}
    keys = {"secret_key": "a" * 40, "jwt_secret": "b" * 40, "demo_data": False}
    assert Settings(**good, **keys).is_production
    for bad in ({"jwt_secret": "short"}, {"jwt_secret": "a" * 40}, {"demo_data": True}, {"cors_origins": "*"}):
        with pytest.raises(ValueError):
            Settings(**{**good, **keys, **bad})
    demo = Settings(**{**good, **keys, "environment": "demo", "demo_data": True})
    assert demo.is_production and demo.demo_data  # a server for showing the gym may have sample members
    with pytest.raises(ValueError):
        Settings(**{**good, **keys, "environment": "demo", "jwt_secret": "short"})


def test_every_answer_has_a_time_and_an_id(gym):
    r = Browser().get("/api/v1/site")
    assert r.headers["server-timing"].startswith("app;dur=") and len(r.headers["x-request-id"]) == 12


def test_registration_checks(gym):
    c = Browser()
    good = {
        "name": "A",
        "phone": "0722222222",
        "password": PASSWORD,
        "plan_id": gym.monthly,
        "branch_id": gym.branches[0],
    }
    for bad in ({"name": "  "}, {"phone": "123"}, {"password": "short"}, {"plan_id": 0}):
        assert c.post("/api/v1/auth/register", json={**good, **bad}).status_code == 422, bad
    assert c.post("/api/v1/auth/register", json=good).status_code == 201
    assert c.post("/api/v1/auth/register", json={**good, "phone": "+94 72 222 2222"}).status_code == 409


def test_registration_limit(gym, monkeypatch):
    monkeypatch.setattr(settings, "registrations_per_hour", 2)
    gym.register()
    gym.register()
    r = Browser().post(
        "/api/v1/auth/register",
        json={
            "name": "A",
            "phone": "0733333333",
            "password": PASSWORD,
            "plan_id": gym.monthly,
            "branch_id": gym.branches[0],
        },
    )
    assert r.status_code == 429


def test_sinhala_and_tamil_names(gym):
    person, _ = gym.register("කවිඳු පෙරේරා")
    assert person.get("/api/v1/portal").json()["member"]["name"] == "කවිඳු පෙරේරා"
    gym.register("கவிந்து 💪")
    assert gym.owner().get("/api/v1/members", params={"q": "கவிந்து"}).json()["total"] == 1
