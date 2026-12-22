"""Register, log in, stay logged in, log out. The same for the owner, reception and members.

The access token (JWT, 15 minutes) goes in the Authorization header. The refresh token is in a cookie
that scripts cannot read and that the browser sends only to these addresses.
"""

from fastapi import APIRouter, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import DB, Person, TheGym
from app.core.config import settings
from app.core.errors import Invalid
from app.models import Branch, LoginSession, Member, Plan, User
from app.schemas.auth import ChangePasswordIn, LoginIn, MeOut, RegisterIn, TokenOut
from app.schemas.common import Ok
from app.services import auth, features, members, push

router = APIRouter(prefix="/auth", tags=["login"])
COOKIE = "mb_refresh"
COOKIE_PATH = "/api/v1/auth"


def _me(db: Session, person: User | Member) -> MeOut:
    if isinstance(person, Member):
        return MeOut(role="member", name=person.name, features=sorted(features.turned_on(db, "member")))
    branches = db.scalars(select(Branch).order_by(Branch.id)).all()
    on = features.turned_on(db, "reception") if person.role == "reception" else set()
    return MeOut(
        role=person.role,
        name=person.name,
        features=sorted(on),
        branches=[b for b in branches if person.branch_id in (None, b.id)],
        fixed_branch=person.branch_id,
    )


def _answer(db: Session, response: Response, session: LoginSession, token: str, person: User | Member) -> TokenOut:
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        secure=settings.is_production,
        max_age=settings.session_days * 86400,
        path=COOKIE_PATH,
    )
    return TokenOut(
        access_token=auth.access_token(session), expires_in=settings.access_minutes * 60, me=_me(db, person)
    )


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, gym: TheGym, db: DB) -> TokenOut:
    """A new member joins on the website. They can log in at once; the door opens after they pay."""
    subject = f"register|{request.client.host if request.client else ''}"
    auth.check_attempts(
        db,
        subject,
        settings.registrations_per_hour,
        60,
        "Too many registrations from this connection. Try again in an hour, or call the gym.",
    )
    plan, branch = db.get(Plan, body.plan_id), db.get(Branch, body.branch_id)
    if not plan or not (plan.active and plan.public) or not branch:
        raise Invalid("Choose a plan and a branch from the list.")
    member = members.add_member(db, gym, branch, plan, body.name, body.phone, body.password)
    auth.add_attempt(db, subject)
    answer = _answer(db, response, *auth.start_session(db, member), member)
    text = f"{member.name} registered for {plan.name}. They pay at reception to start."
    push.to_staff(
        db, "members", push.Message("New registration", text, "{portal}/members?status=pending", "registrations")
    )
    return answer


@router.post("/login")
def login(body: LoginIn, response: Response, db: DB) -> TokenOut:
    """Staff use their email. Members use their phone number."""
    person = auth.check_login(db, body.login, body.password)
    return _answer(db, response, *auth.start_session(db, person), person)


@router.post("/refresh")
def refresh(request: Request, response: Response, db: DB) -> TokenOut:
    """A new access token. The refresh cookie changes too; each one works once."""
    session, token = auth.refresh(db, request.cookies.get(COOKIE))
    person = db.get(User, session.user_id) if session.user_id else db.get(Member, session.member_id)
    return _answer(db, response, session, token, person)


@router.post("/logout")
def logout(request: Request, response: Response, db: DB) -> Ok:
    auth.end_session(db, request.cookies.get(COOKIE))
    db.commit()
    response.delete_cookie(COOKIE, path=COOKIE_PATH)
    return Ok()


@router.get("/me")
def me(person: Person, db: DB) -> MeOut:
    return _me(db, person)


@router.post("/password")
def change_password(body: ChangePasswordIn, response: Response, person: Person, db: DB) -> TokenOut:
    """Logs out every other browser, and gives this one a new token."""
    auth.change_own_password(db, person, body.current, body.new)
    return _answer(db, response, *auth.start_session(db, person), person)
