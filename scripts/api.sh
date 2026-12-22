#!/usr/bin/env bash
# Starts the API for development: MySQL, newest tables, sample data, then the server.
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/mysql.sh start
exec backend/.venv/bin/python -m app.cli dev
