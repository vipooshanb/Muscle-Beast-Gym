#!/usr/bin/env bash
# A MySQL server only for this project: own folder (.local/mysql), own port (3307).
# It does not touch a MySQL installed on this computer for other work.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="$ROOT/.local/mysql"; PORT="${MYSQL_PORT:-3307}"; SOCK="$DATA/mysql.sock"; ENV_FILE="$ROOT/backend/.env"
running() { mysqladmin --no-defaults --socket="$SOCK" -uroot ping >/dev/null 2>&1 || [ -S "$SOCK" ] && [ -f "$DATA/mysqld.pid" ] && kill -0 "$(cat "$DATA/mysqld.pid")" 2>/dev/null; }

start() {
  running && return 0
  command -v mysqld >/dev/null || { echo "Install MySQL first: brew install mysql"; exit 1; }
  if [ ! -f "$ENV_FILE" ]; then
    umask 077
    local pw; pw="$(openssl rand -hex 16)"
    sed -e "s/gym:change-me/gym:$pw/" -e "s/^SECRET_KEY=change-me$/SECRET_KEY=$(openssl rand -hex 32)/" -e "s/^JWT_SECRET=change-me-too$/JWT_SECRET=$(openssl rand -hex 32)/" "$ROOT/backend/.env.example" > "$ENV_FILE"
  fi
  local pw; pw="$(sed -nE 's#^DATABASE_URL=.*//gym:([^@]+)@.*#\1#p' "$ENV_FILE")"
  mkdir -p "$DATA"
  local fresh=0
  if [ ! -d "$DATA/data" ]; then fresh=1; mysqld --no-defaults --initialize-insecure --datadir="$DATA/data" --log-error="$DATA/init.log"; fi
  mysqld --no-defaults --datadir="$DATA/data" --socket="$SOCK" --port="$PORT" --bind-address=127.0.0.1 --mysqlx=0 \
    --character-set-server=utf8mb4 --pid-file="$DATA/mysqld.pid" --log-error="$DATA/mysql.log" --daemonize
  if [ "$fresh" = 1 ]; then
    mysql --no-defaults --socket="$SOCK" -uroot <<SQL
CREATE USER 'gym'@'localhost' IDENTIFIED BY '$pw';
CREATE USER 'gym'@'127.0.0.1' IDENTIFIED BY '$pw';
GRANT ALL ON \`gym\_manage%\`.* TO 'gym'@'localhost';
GRANT ALL ON \`gym\_manage%\`.* TO 'gym'@'127.0.0.1';
CREATE DATABASE gym_manage_musclebeast CHARACTER SET utf8mb4;
CREATE DATABASE gym_manage_test CHARACTER SET utf8mb4;
ALTER USER 'root'@'localhost' IDENTIFIED BY '$(openssl rand -hex 24)';
SQL
  fi
  echo "MySQL is running on 127.0.0.1:$PORT"
}

stop() {
  [ -f "$DATA/mysqld.pid" ] && kill "$(cat "$DATA/mysqld.pid")" && echo "MySQL stopped" || echo "MySQL was not running"
}

case "${1:-start}" in start) start ;; stop) stop ;; *) echo "Use: scripts/mysql.sh start|stop"; exit 1 ;; esac
