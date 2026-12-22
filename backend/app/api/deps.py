"""Works out who is asking, and what they may do."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound, NotLoggedIn
from app.core.security import read_access_token
from app.core.time import utcnow
from app.db.session import get_db
from app.models import AuditLog, Branch, Gym, LoginSession, Member, User
from app.services import features, invoices

DB = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False, description="The access_token from /auth/login")


def get_gym(db: DB) -> Gym:
    return db.get(Gym, 1)


TheGym = Annotated[Gym, Depends(get_gym)]


def get_login(db: DB, header: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> LoginSession:
    id = read_access_token(header.credentials) if header else None
    session = db.get(LoginSession, id) if id else None
    if not session or session.expires_at <= utcnow():
        raise NotLoggedIn("Log in to continue.")
    return session


Login = Annotated[LoginSession, Depends(get_login)]


def get_person(login: Login, db: DB) -> User | Member:
    person = db.get(User, login.user_id) if login.user_id else db.get(Member, login.member_id)
    if isinstance(person, User) and not person.active:
        raise NotLoggedIn("Log in to continue.")
    return person


Person = Annotated[User | Member, Depends(get_person)]


# --- Admin and reception ---


@dataclass
class StaffContext:
    """The owner or a receptionist, and the branch they are working in."""

    db: Session
    user: User
    gym: Gym
    branch_id: int | None  # None = every branch
    features: set[str]

    @property
    def is_owner(self) -> bool:
        return self.user.role == "owner"

    def can(self, *any_of: str) -> bool:
        """The owner can do everything. Reception can do what the owner turned on."""
        return self.is_owner or not self.features.isdisjoint(any_of)

    def need(self, *any_of: str) -> None:
        if not self.can(*any_of):
            raise Forbidden("The owner has turned this off for reception.")

    def get(self, model, id: int):
        row = self.db.get(model, id)
        if not row:
            raise NotFound("Not found.")
        return row

    @property
    def desk(self) -> Branch:
        """Where this person is working. With no branch picked, the first one."""
        if self.branch_id:
            return self.get(Branch, self.branch_id)
        return self.db.scalar(select(Branch).order_by(Branch.id).limit(1))

    def log(self, what: str) -> None:
        self.db.add(AuditLog(who=self.user.name, what=what[:300]))


def get_staff(person: Person, db: DB, gym: TheGym, x_branch_id: Annotated[int | None, Header()] = None) -> StaffContext:
    if not isinstance(person, User):
        raise Forbidden("Only staff can do this.")
    on = features.turned_on(db, "reception") if person.role == "reception" else set()
    ctx = StaffContext(db, person, gym, person.branch_id or x_branch_id, on)
    if ctx.branch_id:
        ctx.get(Branch, ctx.branch_id)
    invoices.daily(db, gym)
    return ctx


Staff = Annotated[StaffContext, Depends(get_staff)]


def get_owner(ctx: Staff) -> StaffContext:
    if not ctx.is_owner:
        raise Forbidden("Only the owner can do this.")
    return ctx


Owner = Annotated[StaffContext, Depends(get_owner)]


def staff_with(*any_of: str):
    """The owner, or reception when at least one of these is turned on."""

    def check(ctx: Staff) -> StaffContext:
        ctx.need(*any_of)
        return ctx

    return Annotated[StaffContext, Depends(check)]


# --- Members ---


@dataclass
class MemberContext:
    db: Session
    member: Member
    gym: Gym
    features: set[str]

    def can(self, *any_of: str) -> bool:
        return not self.features.isdisjoint(any_of)


def get_member(person: Person, db: DB, gym: TheGym) -> MemberContext:
    if not isinstance(person, Member):
        raise Forbidden("Only members can do this.")
    return MemberContext(db, person, gym, features.turned_on(db, "member"))


Me = Annotated[MemberContext, Depends(get_member)]


def member_with(*any_of: str):
    def check(ctx: Me) -> MemberContext:
        if not ctx.can(*any_of):
            raise Forbidden("The gym has turned this off. Please ask at reception.")
        return ctx

    return Annotated[MemberContext, Depends(check)]
