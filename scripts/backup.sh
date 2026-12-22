#!/usr/bin/env bash
# Saves the live database to backups/. Run it every night, and copy the files to another place.
set -euo pipefail
cd "$(dirname "$0")/../deploy"
mkdir -p ../backups
FILE="../backups/muscle_beast-$(date +%Y-%m-%d-%H%M).sql.gz"
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysqldump --single-transaction --set-gtid-purged=OFF --no-tablespaces -ugym muscle_beast' | gzip > "$FILE"
[ "$(gzip -dc "$FILE" | tail -1 | cut -c1-17)" = "-- Dump completed" ] || { echo "Backup failed"; rm "$FILE"; exit 1; }
echo "Saved $FILE"
