#!/usr/bin/env bash
# The backend tests, in three parts that run side by side. Each part has its own database.
set -euo pipefail
cd "$(dirname "$0")/../backend"
URL="$(sed -nE 's/^DATABASE_URL=//p' .env)"
OUT="$(mktemp -d)"
.venv/bin/python - <<'PY'
from sqlalchemy import text
from app.db.session import engine
with engine.connect() as c:
    for n in "abc":
        c.execute(text(f"CREATE DATABASE IF NOT EXISTS gym_manage_{n}_test CHARACTER SET utf8mb4"))
PY
parts=("a:tests/api/test_accounts.py tests/api/test_features.py tests/unit" "b:tests/api/test_billing.py tests/api/test_journey.py tests/api/test_samples.py" "c:")
# Part c takes every other file, so a new test file is never forgotten.
for f in tests/api/test_*.py; do case "${parts[*]:0:2}" in *"$f"*) ;; *) parts[2]+=" $f" ;; esac; done
pids=()
for part in "${parts[@]}"; do
  n="${part%%:*}"
  # shellcheck disable=SC2086 # the files of a part are separate arguments
  TEST_DATABASE_URL="${URL/gym_manage_musclebeast/gym_manage_${n}_test}" .venv/bin/python -m pytest -p no:cacheprovider ${part#*:} > "$OUT/$n" 2>&1 &
  pids+=($!)
done
failed=0
for p in "${pids[@]}"; do wait "$p" || failed=1; done
if [ "$failed" = 0 ]; then tail -qn 1 "$OUT"/*; else cat "$OUT"/*; fi
exit "$failed"
