import app.models  # noqa: F401  (registers every table)
from alembic import context
from app.db.base import Base
from app.db.session import engine


def run() -> None:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Run migrations against a database, not offline.")
run()
