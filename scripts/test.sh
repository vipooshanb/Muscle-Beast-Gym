#!/usr/bin/env bash
# Every check: style, backend tests, frontend tests, the Postman collection, and the browser tests.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/mysql.sh start
(cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .)
scripts/test-backend.sh
(cd frontend && npm run lint && npm test && npm run build)
scripts/postman.sh --reporters cli --reporter-cli-silent
scripts/e2e.sh
