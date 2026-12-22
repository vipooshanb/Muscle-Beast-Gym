"""Settings, read from the environment or backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # demo: a server to show the gym, with sample members. Safe like production, but sample data is allowed.
    environment: Literal["development", "test", "demo", "production"] = "development"
    database_url: str
    secret_key: str  # signs the QR codes. A new one makes every member's code useless
    jwt_secret: str  # signs the access tokens. A new one only makes browsers ask for a new token
    # Other websites that may call this API from a browser, separated by commas. Our own website needs no entry.
    cors_origins: str = ""
    demo_data: bool = False
    # Notifications on phones. Make the two keys with: python -m app.cli vapid
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:musclebeastmatale@gmail.com"  # who to contact if the phone services have a problem

    access_minutes: int = 15
    session_days: int = 14
    expiring_days: int = 7
    repeat_minutes: int = 5
    first_bill_days: int = 7  # how long a new registration has to pay
    visit_hours: int = 3  # without an exit scan, someone counts as "in" for this long
    login_tries: int = 8
    login_window_minutes: int = 5
    registrations_per_hour: int = 20

    @property
    def is_production(self) -> bool:
        """On a real server: secure cookies, no API pages, strong keys."""
        return self.environment in ("production", "demo")

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _safe(self):
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS must name each website. * would let any website in.")
        if self.is_production:
            if min(len(self.secret_key), len(self.jwt_secret)) < 32:
                raise ValueError("SECRET_KEY and JWT_SECRET need at least 32 characters in production.")
            if self.secret_key == self.jwt_secret:
                raise ValueError("SECRET_KEY and JWT_SECRET must be different.")
            if self.demo_data and self.environment == "production":
                raise ValueError("DEMO_DATA must be off in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
