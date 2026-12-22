#!/usr/bin/env bash
# On the server: saves the database to ~/backups and keeps the last 14 days. PM2 runs it every night.
# Copy the files somewhere else too (another computer, or S3): a backup on the same server dies with it.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
URL="$(sed -nE 's/^DATABASE_URL=//p' "$ROOT/backend/.env")"
USER_PASS="${URL#*://}"; USER_PASS="${USER_PASS%%@*}"
HOST_PORT="${URL#*@}"; HOST_PORT="${HOST_PORT%%/*}"; PORT="${HOST_PORT#*:}"; [ "$PORT" = "$HOST_PORT" ] && PORT=3306
DB="${URL##*/}"; DB="${DB%%\?*}"
mkdir -p ~/backups
FILE=~/backups/"$DB-$(date +%Y-%m-%d-%H%M).sql.gz"
trap '[ -f "$FILE.ok" ] || rm -f "$FILE"; rm -f "$FILE.ok"' EXIT  # no half-written file is left behind
MYSQL_PWD="${USER_PASS#*:}" mysqldump --single-transaction --set-gtid-purged=OFF --no-tablespaces -h 127.0.0.1 -P "$PORT" -u"${USER_PASS%%:*}" "$DB" | gzip > "$FILE"
[ "$(gzip -dc "$FILE" | tail -1 | cut -c1-17)" = "-- Dump completed" ] || { echo "Backup failed"; exit 1; }
touch "$FILE.ok"
find ~/backups -name '*.sql.gz' -mtime +14 -delete
echo "Saved $FILE"
