from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# READ COMMITTED: after waiting for a lock, a request must see what the other one saved.
# MySQL's default would keep showing the older data, and two payments could get one receipt number.
engine = create_engine(
    settings.database_url, isolation_level="READ COMMITTED", pool_pre_ping=True, pool_recycle=1800, pool_size=10
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
