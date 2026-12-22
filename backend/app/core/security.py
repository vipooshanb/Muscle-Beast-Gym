"""Passwords, tokens and QR codes. Nothing here touches the database."""

import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime, timedelta

import jwt

from .config import settings

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT).hex()}"


_DUMMY = hash_password(secrets.token_hex(8))


def check_password(password: str, stored: str | None) -> bool:
    # Always does the work, so a missing account takes as long as a wrong password.
    salt, digest = (stored or _DUMMY).split("$")
    made = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT).hex()
    return hmac.compare_digest(made, digest) and stored is not None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def new_device_key() -> str:
    return secrets.token_hex(24)


def hash_token(token: str) -> str:
    """Only the hash is stored, so a leaked database does not leak logins or device keys."""
    return hashlib.sha256(token.encode()).hexdigest()


# --- Access tokens (JWT) ------------------------------------------------------
# Short-lived, and kept only in the browser's memory. The token names the login session,
# so logging out or changing a password stops it at once.


def make_access_token(session_id: str, who: str) -> str:
    now = datetime.now(UTC)
    claims = {"sub": who, "sid": session_id, "iat": now, "exp": now + timedelta(minutes=settings.access_minutes)}
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")


def read_access_token(token: str) -> str | None:
    """The login session this token belongs to, or None when it is old or not ours."""
    try:
        claims = jwt.decode(
            token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["exp", "iat", "sub", "sid"]}
        )
    except jwt.InvalidTokenError:
        return None
    return claims["sid"]


# --- QR codes ---------------------------------------------------------------
# Signed, so a code cannot be made up. The version goes up at every payment,
# which makes every older code useless.


def _sign(member_id: int, version: int) -> str:
    message = f"pass:{member_id}:{version}".encode()
    return hmac.new(settings.secret_key.encode(), message, hashlib.sha256).hexdigest()[:24]


def make_qr(member_id: int, version: int) -> str:
    return f"GM1.{member_id}.{version}.{_sign(member_id, version)}"


def read_qr(code: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"GM1\.(\d{1,9})\.(\d{1,9})\.([0-9a-f]{24})", code.strip(), re.ASCII)
    if not m or not hmac.compare_digest(m[3], _sign(int(m[1]), int(m[2]))):
        return None
    return int(m[1]), int(m[2])
