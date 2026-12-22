# Muscle Beast Gym

The gym's website, and three portals: admin (the owner), reception, and members.

- **Frontend:** React and TypeScript (Vite)
- **Backend:** FastAPI (Python 3.12), SQLAlchemy, Alembic, JWT logins
- **Database:** MySQL

How it is built and why: [docs/PLAN.md](docs/PLAN.md). Every API address: [docs/API.md](docs/API.md).

## Run it on this computer

Needs Python 3.12, Node 22 and MySQL (`brew install mysql`). The project runs its own MySQL in `.local/`, on port 3307.

First time only:

```bash
scripts/setup.sh
```

Start the API (with MySQL and sample data), then the website in a second terminal:

```bash
scripts/api.sh
```

```bash
npm --prefix frontend run dev -- --port 5199
```

| Address | What it is |
|---|---|
| `http://localhost:5199` | The website |
| `http://localhost:5199/register` | A new member joins |
| `http://localhost:5199/login` | One login page. It opens the right portal for each person |
| `http://localhost:5199/admin` | Admin portal (owner) |
| `http://localhost:5199/reception` | Reception portal |
| `http://localhost:5199/member` | Member portal, made for phones |
| `http://localhost:8000/api/docs` | API pages (not on the live system) |

### Sample logins

The password for all of them is `gym-demo-2026`. They exist only when `DEMO_DATA=true`, which production refuses.

| Who | Log in with |
|---|---|
| Owner | `owner@musclebeast.test` |
| Reception, Main Street | `reception@musclebeast.test` |
| Member | `070 000 0001` |

## What reception and members can use

The owner decides in the admin portal, under Settings, Portal access. A switch works from the next request, and the
server refuses what is off, not only the page. To add a new switch, edit `backend/app/data/features.py`.

## Postman

Import the files in `docs/postman/`: the collection and both environments.

1. Choose the environment "Muscle Beast: my computer" and run the whole collection. It logs in, saves the tokens and tries
   every address. Each request also checks its speed (`max_ms`).
2. For the live system choose "Muscle Beast: live", fill in your email and password there, and run only the folder
   "Quick check". This environment is read-only: other requests are skipped until you set `read_only` to `false`.

Every answer has `X-Request-ID` and `Server-Timing` headers. The same id is in the server log for errors and slow requests.
After changing the API, run `backend/.venv/bin/python -m app.cli postman` from `backend/`; a test reminds you.

## Folders

```
backend/
  app/
    api/            deps.py (who is asking, and what they may do) and v1/endpoints (one file per area)
    core/           settings, passwords, tokens, QR codes, errors, time
    data/           the on/off switches, ready-made workout and meal plans
    db/             connection, first setup, sample data
    models/         database tables
    schemas/        what the API accepts and returns
    services/       the rules: door, invoices, payments, groups, renewals, staff, plans, reports
    cli.py          migrate, seed, create-owner, add-branch, clean-up, postman
    postman.py      the Postman collection and the API list
  alembic/          database changes, in order
  tests/            unit/ and api/
frontend/
  src/
    features/       website, account (login, register), staff (admin and reception), member
    components/     shared pieces: dialogs, charts, tickets
    context/ hooks/ lib/ types/ styles/ assets/
  e2e/              browser tests of the whole system
deploy/             Docker Compose and the web server for the live system
docs/               the plan, the API list, Postman files
scripts/            setup, start, test, backup
```

## Tests

```bash
scripts/test.sh
```

It runs the style checks, the backend tests on a real MySQL database, the frontend tests, the Postman collection, and the
browser tests in Chrome (with accessibility and phone-size checks). Every part has its own test database, so none of this
touches your data.

## Change the database

Edit `backend/app/models`, then from `backend/`:

```bash
.venv/bin/alembic revision --autogenerate --rev-id 0002 -m "what changed"
```

Read the new file before using it, then run `.venv/bin/python -m app.cli migrate`.

## Go live

1. On a server with Docker, copy `deploy/.env.example` to `deploy/.env` and fill it in.
2. Point the domain at the server with two A records: `@` and `www`.
3. From `deploy/`: `docker compose up -d --build`
4. Create the owner's login: `docker compose exec api python -m app.cli create-owner you@example.com "Your Name"`
5. Log in and check Membership Plans and Settings. The first start adds the two branches and the monthly prices.
6. Run `docker compose exec api python -m app.cli clean-up` once a day, and `scripts/backup.sh` every night. Keep copies of the
   backups somewhere else, and practise restoring one.

## Connect a door device

Admin portal, Settings, Branches, "New door key". The device then sends each scan:

```
POST /api/v1/door/scan
X-Device-Key: <the key>
{"method": "qr", "code": "GM1..."}     or     {"method": "finger", "code": "1042"}
```

A reader at the exit adds `"direction": "out"`. It always opens for people the gym knows, so nobody is kept inside.

The answer is `{"open": true, "message": "Paid", "name": "..."}`. Open the lock only when `open` is true.

## Photos

The photos in `frontend/src/assets/photos` are free stock pictures from Unsplash. They do not show this gym or its members.
To use your own, replace a file and keep its name. `hero-cut.webp` needs a transparent background.
