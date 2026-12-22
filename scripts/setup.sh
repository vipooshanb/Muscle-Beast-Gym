#!/usr/bin/env bash
# First time on a computer: installs the Python and Node packages.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd backend && { [ -d .venv ] || python3.12 -m venv .venv; } && .venv/bin/python -m ensurepip -q && .venv/bin/python -m pip install -q -e ".[dev]")
(cd frontend && npm ci)
scripts/mysql.sh start
