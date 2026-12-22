from datetime import date, timedelta

import pytest

from app.core.security import check_password, hash_password, make_qr, read_qr
from app.core.text import phone_or_none
from app.core.time import add_months, day_start, month_list
from app.models import Gym, Member
from app.services.rules import period, status, why_not

DAY = date(2026, 12, 20)


def member(days_left: int | None = 10, state="member"):
    return Member(state=state, branch_id=1, expires_on=None if days_left is None else DAY + timedelta(days=days_left))


def gym(**values):
    return Gym(**{"grace_days": 0, "any_branch": True, **values})


@pytest.mark.parametrize(
    ("left", "expected"), [(30, "active"), (8, "active"), (7, "expiring"), (0, "expiring"), (-1, "expired")]
)
def test_status(left, expected):
    assert status(member(left), DAY) == expected


def test_last_paid_day_opens_and_next_day_does_not():
    assert why_not(member(0), gym(), DAY) is None
    assert why_not(member(-1), gym(), DAY) == "Payment due. Plan ended 19 Dec 2026"


def test_grace_days():
    assert why_not(member(-3), gym(grace_days=3), DAY) is None
    assert why_not(member(-4), gym(grace_days=3), DAY).startswith("Payment due")


@pytest.mark.parametrize("state", ["pending", "rejected"])
def test_never_paid(state):
    assert why_not(member(None, state), gym(), DAY) == "Payment needed before the first visit"


def test_blocked_comes_first():
    assert why_not(member(10, "blocked"), gym(), DAY) == "Blocked. See reception"


def test_period():
    assert period(None, DAY, 1) == (DAY, date(2027, 1, 19))
    assert period(DAY + timedelta(days=5), DAY, 1)[0] == DAY + timedelta(days=6)  # early: adds on
    assert period(DAY - timedelta(days=30), DAY, 1)[0] == DAY  # late: starts today


def test_months():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2026, 12, 15), 3) == date(2027, 3, 15)
    assert month_list(date(2026, 2, 10), 3) == [date(2025, 12, 1), date(2026, 1, 1), date(2026, 2, 1)]


def test_day_starts_at_midnight_in_sri_lanka():
    assert day_start(DAY, "Asia/Colombo").isoformat() == "2026-12-19T18:30:00"


@pytest.mark.parametrize("raw", ["077 630 9651", "+94 77 630 9651", "0094776309651", "776309651", "0776309651"])
def test_one_phone_many_ways(raw):
    assert phone_or_none(raw) == "0776309651"


@pytest.mark.parametrize("raw", ["", "12345", "077630965", "07763096511", "hello"])
def test_bad_phone(raw):
    assert phone_or_none(raw) is None


def test_qr_cannot_be_changed():
    code = make_qr(12, 3)
    assert read_qr(code) == (12, 3)
    assert read_qr(code.replace("GM1.12.3", "GM1.13.3")) is None
    assert read_qr(code.replace("GM1.12.3", "GM1.12.4")) is None
    assert read_qr("https://example.com") is None


def test_password():
    stored = hash_password("correct horse")
    assert check_password("correct horse", stored) and not check_password("wrong", stored)
    assert not check_password("anything", None)
    assert stored != hash_password("correct horse")
