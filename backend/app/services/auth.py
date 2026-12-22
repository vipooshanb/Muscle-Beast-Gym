"""Logins, refresh tokens and slowing down abuse."""

import secrets
from datetime import timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import Invalid, NotLoggedIn, TooMany
from app.core.security import check_password, hash_password, hash_token, make_access_token, new_token
from app.core.text import phone_or_none
from app.core.time import utcnow
from app.models import Attempt, LoginSession, Member, User

from .locks import lock

# A browser can lose the answer to a refresh, or two can cross. The token before the newest one
# still works for this long; after that, somebody else is using a stolen copy.
GRACE = timedelta(seconds=30)
LOG_IN_AGAIN = "Log in to continue."


def start_session(db: Session, person: User | Member) -> tuple[LoginSession, str]:
    """Returns the session and its refresh token."""
    token = new_token()
    session = LoginSession(
        id=secrets.token_hex(16),
        user_id=person.id if isinstance(person, User) else None,
        member_id=person.id if isinstance(person, Member) else None,
        refresh_hash=hash_token(token),
        expires_at=utcnow() + timedelta(days=settings.session_days),
    )
    db.add(session)
    return session, token


def access_token(session: LoginSession) -> str:
    who = f"user:{session.user_id}" if session.user_id else f"member:{session.member_id}"
    return make_access_token(session.id, who)


def refresh(db: Session, token: str | None) -> tuple[LoginSession, str]:
    """Swaps a refresh token for a new one. Each works once; using an old one again ends the login."""
    old = hash_token(token or "")
    id = db.scalar(
        select(LoginSession.id).where(or_(LoginSession.refresh_hash == old, LoginSession.previous_hash == old))
    )
    session = lock(db, LoginSession, id) if id else None
    if not session or old not in (session.refresh_hash, session.previous_hash) or session.expires_at <= utcnow():
        raise NotLoggedIn(LOG_IN_AGAIN)
    if old == session.previous_hash and session.refreshed_at < utcnow() - GRACE:
        db.delete(session)
        db.commit()
        raise NotLoggedIn(LOG_IN_AGAIN)
    new = new_token()
    session.previous_hash, session.refresh_hash = session.refresh_hash, hash_token(new)
    session.refreshed_at = utcnow()
    session.expires_at = utcnow() + timedelta(days=settings.session_days)
    return session, new


def end_session(db: Session, token: str | None) -> None:
    if token:
        hashed = hash_token(token)
        db.execute(
            delete(LoginSession).where(or_(LoginSession.refresh_hash == hashed, LoginSession.previous_hash == hashed))
        )


def end_all_sessions(db: Session, person: User | Member) -> None:
    column = LoginSession.user_id if isinstance(person, User) else LoginSession.member_id
    db.execute(delete(LoginSession).where(column == person.id))


def check_attempts(db: Session, subject: str, most: int, minutes: int, message: str) -> None:
    since = utcnow() - timedelta(minutes=minutes)
    count = db.scalar(select(func.count(Attempt.id)).where(Attempt.subject == hash_token(subject), Attempt.at > since))
    if count >= most:
        raise TooMany(message)


def add_attempt(db: Session, subject: str) -> None:
    db.add(Attempt(subject=hash_token(subject)))


def check_login(db: Session, name: str, password: str) -> User | Member:
    """One login page for everyone: an email is staff, a phone number is a member."""
    name = name.strip().lower()
    phone = phone_or_none(name)
    subject, minutes = f"login|{phone or name}", settings.login_window_minutes
    check_attempts(
        db, subject, settings.login_tries, minutes, f"Too many tries. Wait {minutes} minutes, then try again."
    )
    if "@" in name:
        person = db.scalar(select(User).where(User.email == name, User.active))
    else:
        person = db.scalar(select(Member).where(Member.phone == phone)) if phone else None
    if check_password(password, person.password_hash if person else None):
        return person
    add_attempt(db, subject)
    db.commit()  # keep the count although the login fails
    raise NotLoggedIn("Those login details do not match. Check both and try again.")


def change_own_password(db: Session, person: User | Member, current: str, new: str) -> None:
    if not check_password(current, person.password_hash):
        raise Invalid("Your current password is not right.")
    set_password(db, person, new)


def set_password(db: Session, person: User | Member, new: str) -> None:
    """A new password also logs the person out everywhere."""
    person.password_hash = hash_password(new)
    end_all_sessions(db, person)


def clean_up(db: Session) -> None:
    db.execute(delete(LoginSession).where(LoginSession.expires_at < utcnow()))
    db.execute(delete(Attempt).where(Attempt.at < utcnow() - timedelta(days=1)))
