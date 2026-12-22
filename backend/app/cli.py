"""Jobs to run by hand: python -m app.cli --help"""

import argparse
import getpass

from alembic.config import Config
from sqlalchemy import text

from alembic import command
from app.core.config import BACKEND_DIR, settings
from app.core.security import hash_token, new_device_key
from app.db.seed import seed
from app.db.seed_extras import add_extras
from app.db.session import SessionLocal, engine
from app.db.setup import set_up
from app.models import Branch, Gym
from app.services import push
from app.services.auth import clean_up
from app.services.invoices import daily
from app.services.staff import add_employee, give_login


def migrate() -> None:
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    with SessionLocal() as db:
        set_up(db)


def reset_test_database() -> None:
    """Empties the database. Refuses anything that is not clearly a test database."""
    name = engine.url.database or ""
    if settings.environment != "test" or not name.endswith(("_test", "_e2e")):
        raise SystemExit("Refused: this only works with ENVIRONMENT=test and a database ending in _test or _e2e.")
    with engine.connect() as c:
        c.execute(text(f"DROP DATABASE IF EXISTS `{name}`"))
        c.execute(text(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4"))
    engine.dispose()
    migrate()


def create_owner(email: str, name: str) -> None:
    password = getpass.getpass("Password (at least 12 characters): ")
    if len(password) < 12 or password != getpass.getpass("Again: "):
        raise SystemExit("The passwords are too short or do not match.")
    with SessionLocal() as db:
        gym = db.get(Gym, 1)
        person = add_employee(db, gym, name=name, email=email.lower(), position="Owner")
        give_login(db, person, email.lower(), password, "owner")
        db.commit()
    print(f"{email} can now log in to the admin portal.")


def add_branch(name: str, address: str) -> None:
    with SessionLocal() as db:
        db.add(Branch(name=name, address=address, device_key_hash=hash_token(new_device_key())))
        db.commit()
    print("Added. Make its door key in the admin portal, under Settings.")


def make_vapid_keys() -> None:
    from cryptography.hazmat.primitives import serialization
    from py_vapid import Vapid01, b64urlencode

    key = Vapid01()
    key.generate_keys()
    public = key.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    print("Add these two lines to backend/.env. Keep them: new keys turn off every phone's notifications.")
    print(f"VAPID_PUBLIC_KEY={b64urlencode(public)}")
    print(f"VAPID_PRIVATE_KEY={b64urlencode(key.private_key.private_numbers().private_value.to_bytes(32, 'big'))}")


def add_samples() -> None:
    if not settings.demo_data:
        print("DEMO_DATA is off, so no sample data was added.")
        return
    with SessionLocal() as db:
        added = [seed(db), add_extras(db)]
        print("Sample data added." if any(added) else "The database already has the samples. Nothing was added.")


def dev() -> None:
    """Newest tables, sample data, then the server. MySQL must be running (scripts/mysql.sh start)."""
    import uvicorn

    migrate()
    add_samples()
    uvicorn.run("app.main:app", port=8000, reload=True, reload_dirs=[str(BACKEND_DIR / "app")])


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    jobs = parser.add_subparsers(dest="job", required=True)
    jobs.add_parser("migrate", help="Bring the database tables up to date")
    jobs.add_parser("dev", help="Start the API for development")
    jobs.add_parser("seed", help="Add sample members when the database is empty (needs DEMO_DATA=true)")
    jobs.add_parser("clean-up", help="Delete old logins and make the new invoices. Run once a day")
    jobs.add_parser("reset-test-database", help="Empty a test database")
    jobs.add_parser("vapid", help="Make the keys for notifications on phones")
    jobs.add_parser("postman", help="Write the Postman collection and the API list in docs/")
    owner = jobs.add_parser("create-owner", help="Create the login of the gym owner")
    owner.add_argument("email")
    owner.add_argument("name")
    branch = jobs.add_parser("add-branch", help="Add a branch of the gym")
    branch.add_argument("name")
    branch.add_argument("address")
    args = parser.parse_args()
    if args.job == "migrate":
        migrate()
    elif args.job == "reset-test-database":
        reset_test_database()
    elif args.job == "create-owner":
        create_owner(args.email, args.name)
    elif args.job == "add-branch":
        add_branch(args.name, args.address)
    elif args.job == "vapid":
        make_vapid_keys()
    elif args.job == "postman":
        from app import postman

        postman.write()
    elif args.job == "seed":
        add_samples()
    elif args.job == "dev":
        dev()
    else:
        with SessionLocal() as db:
            clean_up(db)
            db.commit()
            gym = db.get(Gym, 1)
            daily(db, gym)
            push.daily_reminders(db, gym)
        push.POOL.shutdown(wait=True)  # let the notifications go out before the job ends


if __name__ == "__main__":
    main()
