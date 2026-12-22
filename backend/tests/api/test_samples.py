"""The sample data uses every rule, so it is a good check that they work together."""

import os
import re
import subprocess
import sys

from sqlalchemy import create_engine, text

from tests import BACKEND


def test_samples_load_and_agree():
    url = re.sub(r"/gym_manage_test", "/gym_manage_samples_test", os.environ["DATABASE_URL"])
    env = {**os.environ, "DATABASE_URL": url, "DEMO_DATA": "true"}
    run = lambda *job: subprocess.run(
        [sys.executable, "-m", *job], cwd=BACKEND, env=env, capture_output=True, text=True
    )
    with create_engine(os.environ["DATABASE_URL"]).connect() as c:
        c.execute(text("CREATE DATABASE IF NOT EXISTS gym_manage_samples_test CHARACTER SET utf8mb4"))
    for job in (["app.cli", "reset-test-database"], ["app.cli", "seed"], ["app.cli", "seed"], ["app.cli", "clean-up"]):
        done = run(*job)
        assert done.returncode == 0, done.stderr[-2000:]
    engine = create_engine(url)
    with engine.connect() as c:
        one = lambda q: c.execute(text(q)).scalar()
        assert one("SELECT COUNT(*) FROM programs") == 3
        assert one("SELECT COUNT(*) FROM renewal_requests") == 2 and one("SELECT COUNT(*) FROM payment_slips") > 0
        # What each invoice says is paid is the sum of its payments.
        assert (
            one(
                "SELECT COUNT(*) FROM invoices i WHERE i.paid <> (SELECT COALESCE(SUM(p.amount), 0) FROM payments p"
                " WHERE p.invoice_id = i.id AND p.cancelled_at IS NULL)"
            )
            == 0
        )
        paid = one("SELECT SUM(amount) FROM payments")
    # The tables from the migrations are exactly the ones in the code.
    for job in (["alembic", "check"],):
        done = run(*job)
        assert done.returncode == 0, done.stderr[-2000:]
    with engine.connect() as c:
        assert c.execute(text("SELECT SUM(paid) FROM invoices")).scalar() == paid
        c.execute(text("DROP DATABASE gym_manage_samples_test"))
    engine.dispose()
