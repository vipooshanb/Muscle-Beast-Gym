#!/usr/bin/env bash
# The browser tests, in parts that run side by side. Each part has its own database, API and website.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/mysql.sh start
LOGS="$PWD/frontend/test-results/logs"

parts=(
  "billing"
  "member-journey owner"
  "programs phone"
  "portals --grep (reception.portal|member.portal|reload|scanner)"
  "portals camera --grep-invert (reception.portal|member.portal|reload|scanner)"
  "quality --grep light.portals"
  "quality --grep (dark.pages|windows)"
  "quality --grep-invert (light.portals|dark.pages|windows)"
)

(cd backend && .venv/bin/python - "${#parts[@]}" <<'PY'
import sys
from sqlalchemy import text
from app.db.session import engine
with engine.connect() as c:
    for n in range(1, int(sys.argv[1]) + 1):
        c.execute(text(f"CREATE DATABASE IF NOT EXISTS gym_manage_{n}_e2e CHARACTER SET utf8mb4"))
PY
)
cd frontend
npx vite build --outDir .e2e-dist --emptyOutDir --logLevel warn
mkdir -p "$LOGS"

pids=()
for i in "${!parts[@]}"; do
  # shellcheck disable=SC2086 # the words of a part are separate arguments
  E2E_PART=$((i + 1)) npx playwright test ${parts[$i]} > "$LOGS/$((i + 1)).log" 2>&1 &
  pids+=($!)
done
failed=0
for i in "${!pids[@]}"; do wait "${pids[$i]}" || { failed=1; echo "Part $((i + 1)) failed:"; cat "$LOGS/$((i + 1)).log"; }; done

# A new test file that is in no part must not be forgotten.
all=$(npx playwright test --list | sed -nE 's/^Total: ([0-9]+) tests?.*/\1/p')
passed=$(sed -nE 's/^ +([0-9]+) passed.*/\1/p' "$LOGS"/[0-9].log | awk '{ n += $1 } END { print n + 0 }')
echo "$passed of $all browser tests passed"
[ "$failed" = 0 ] && [ "$passed" = "$all" ]
