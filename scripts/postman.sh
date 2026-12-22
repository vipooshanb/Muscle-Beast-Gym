#!/usr/bin/env bash
# Runs the whole Postman collection against a fresh test database. It does not touch your data.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/mysql.sh start
PORT=8030
URL="$(sed -nE 's/^DATABASE_URL=//p' backend/.env)"
export DATABASE_URL="${URL/gym_manage_musclebeast/gym_manage_postman_test}" ENVIRONMENT=test SECRET_KEY=postman-test JWT_SECRET=postman-test-jwt-with-enough-letters DEMO_DATA=true
cd backend
DATABASE_URL="$URL" .venv/bin/python -c "
from sqlalchemy import text
from app.db.session import engine
with engine.connect() as c: c.execute(text('CREATE DATABASE IF NOT EXISTS gym_manage_postman_test CHARACTER SET utf8mb4'))"
.venv/bin/python -m app.cli reset-test-database
.venv/bin/python -m app.cli seed
.venv/bin/python -m uvicorn app.main:app --port $PORT --log-level warning &
server=$!
trap 'kill $server' EXIT
for _ in $(seq 50); do curl -sf "http://127.0.0.1:$PORT/api/health" > /dev/null && break; sleep 0.2; done
npx --yes newman@6 run ../docs/postman/muscle-beast.postman_collection.json \
  -e ../docs/postman/local.postman_environment.json --env-var "base_url=http://localhost:$PORT" "$@"
