#!/usr/bin/env bash
# On the server: brings in the newest code from GitHub and restarts without dropping visitors.
set -euo pipefail
cd "$(dirname "$0")/.."
git pull --ff-only
backend/.venv/bin/python -m pip install -q -r backend/requirements.lock
(cd backend && .venv/bin/python -m app.cli migrate)
(cd frontend && npm ci --no-audit --no-fund && npx vite build)
sudo rsync -a --delete frontend/dist/ /var/www/musclebeast/
pm2 reload deploy/pm2/ecosystem.config.cjs --update-env
pm2 save
curl -sf http://127.0.0.1:8000/api/health && echo " The new version is live."
