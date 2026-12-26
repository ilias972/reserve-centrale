#!/bin/sh
# Creates .env with the address, the time zone and new random secrets. Never replaces an existing one.
set -eu
cd "$(dirname "$0")"

fail() { echo "$1" >&2; exit 2; }
[ $# -eq 2 ] || fail "Usage: ./setup.sh stock.example.org Europe/Paris"
case "$1" in
  "" | *[!A-Za-z0-9.-]*) fail "Give only a name or an IPv4 address, such as stock.example.org or 192.168.1.20." ;;
esac
case "$2" in
  "" | *[!A-Za-z0-9_+/-]* | /* | */) fail "Give a time zone such as Europe/Paris or America/New_York." ;;
esac
if [ -d /usr/share/zoneinfo ] && [ ! -f "/usr/share/zoneinfo/$2" ]; then
  fail "Unknown time zone: $2. Examples: Europe/Paris, America/New_York."
fi
if [ -e .env ]; then
  echo "deploy/.env already exists. Nothing was changed." >&2
  exit 1
fi

random() { od -An -v -N32 -tx1 /dev/urandom | tr -d ' \n'; }

umask 077
cat > .env <<END
# Settings and secrets of this installation. Keep a copy in a safe place, never in Git.
SITE_HOST=$1
TIME_ZONE=$2
DJANGO_SECRET_KEY=$(random)
OPERATION_GENERATION=$(random)
POSTGRES_PASSWORD=$(random)
OWNER_DATABASE_PASSWORD=$(random)
RUNTIME_DATABASE_PASSWORD=$(random)
END
echo "Created deploy/.env for $1."
