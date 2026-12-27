#!/bin/sh
# Puts back a backup made with backup.sh. The current database is kept under another name.
set -eu

usage() { echo "Usage: ./restore.sh backups/2027-01-31-030000" >&2; exit 2; }
[ $# -eq 1 ] && [ -f "$1/database.dump" ] && [ -f "$1/photos.tar" ] || usage
backup=$(cd "$1" && pwd)
cd "$(dirname "$0")"

printf 'Replace the data of this installation with %s? Type yes to continue: ' "$1"
read -r answer
[ "$answer" = yes ] || { echo "Nothing was changed."; exit 1; }

moment=$(date +%Y%m%d_%H%M%S)
restored="restored_$moment"
previous="previous_$moment"
as_postgres() { docker compose exec -T db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" exec "$@"' sh "$@"; }
sql() { as_postgres psql --quiet --set=ON_ERROR_STOP=1 --username postgres --dbname postgres; }

echo "Reading the backup..."
docker compose up -d --wait db
sql <<END
CREATE DATABASE $restored OWNER stock_app_owner TEMPLATE template0;
\\connect $restored
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO stock_app_owner;
GRANT USAGE ON SCHEMA public TO stock_app_runtime;
END
if ! as_postgres pg_restore --username postgres --dbname "$restored" --role stock_app_owner \
  --no-owner --no-acl --single-transaction --exit-on-error < "$backup/database.dump"; then
  echo "DROP DATABASE $restored;" | sql
  echo "This backup cannot be read. Nothing was changed." >&2
  exit 1
fi

echo "Replacing the data..."
docker compose stop proxy web worker
docker compose run --rm -T --entrypoint tar tools -C /data/photos -xf - < "$backup/photos.tar"
sql <<END
ALTER DATABASE reserve_centrale RENAME TO $previous;
ALTER DATABASE $restored RENAME TO reserve_centrale;
END
# A new value signs everyone out and drops the operations started before the restore.
umask 077
generation=$(od -An -v -N32 -tx1 /dev/urandom | tr -d ' \n')
sed "s/^OPERATION_GENERATION=.*/OPERATION_GENERATION=$generation/" .env > .env.new
mv .env.new .env

docker compose up -d
if ! report=$(docker compose run --rm -T tools check_consistency); then
  echo "$report"
  echo "The backup was restored, but the check of its content failed. See the report above." >&2
  exit 1
fi
echo "Restored and checked. The data from before is still in the database named $previous."
