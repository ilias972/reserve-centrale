#!/bin/sh
# Puts back a backup made with backup.sh. The current database is kept under another name.
set -eu

usage() { echo "Usage: ./restore.sh backups/2027-01-31-030000" >&2; exit 2; }
[ $# -eq 1 ] && [ -f "$1/SHA256SUMS" ] || usage
backup=$(cd "$1" && pwd)
cd "$(dirname "$0")"

echo "Checking the backup..."
if ! (cd "$backup" && sha256sum -c SHA256SUMS); then
  echo "This backup is damaged. Nothing was changed." >&2
  exit 1
fi

printf 'Replace the data of this installation with %s? Type yes to continue: ' "$1"
read -r answer
[ "$answer" = yes ] || { echo "Nothing was changed."; exit 1; }

moment=$(date +%Y%m%d_%H%M%S)
restored="restored_$moment"
previous="previous_$moment"
as_postgres() { docker compose exec -T db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" exec "$@"' sh "$@"; }
sql() { as_postgres psql --quiet --set=ON_ERROR_STOP=1 --username postgres --dbname postgres; }
in_photos() { docker compose run --rm -T --entrypoint sh tools -euc "cd /data/photos; $1"; }

# Until the databases are swapped, any problem ends here.
cancel() {
  trap - EXIT
  echo "DROP DATABASE IF EXISTS $restored;" | sql || true
  in_photos "rm -rf .restoring" || true
  docker compose up -d || true
  echo "The restore stopped. The current data is still in place." >&2
  exit 1
}
trap cancel EXIT
trap 'exit 1' HUP INT TERM

echo "Copying the backup beside the current data..."
docker compose up -d --wait db
sql <<END
CREATE DATABASE $restored OWNER stock_app_owner TEMPLATE template0;
\\connect $restored
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO stock_app_owner;
GRANT USAGE ON SCHEMA public TO stock_app_runtime;
END
as_postgres pg_restore --username postgres --dbname "$restored" --role stock_app_owner \
  --no-owner --no-acl --single-transaction --exit-on-error < "$backup/database.dump"
in_photos "rm -rf .restoring; mkdir .restoring; tar -C .restoring -xf -" < "$backup/photos.tar"

echo "Replacing the data..."
docker compose stop proxy web worker
# A link replaces a photo in one step, so an interruption cannot leave half of it.
in_photos "cp -alf .restoring/. .; rm -rf .restoring"
# A new value signs everyone out and drops the operations started before the restore.
umask 077
generation=$(od -An -v -N32 -tx1 /dev/urandom | tr -d ' \n')
sed "s/^OPERATION_GENERATION=.*/OPERATION_GENERATION=$generation/" .env > .env.new
mv .env.new .env
sql <<END
BEGIN;
ALTER DATABASE reserve_centrale RENAME TO $previous;
ALTER DATABASE $restored RENAME TO reserve_centrale;
COMMIT;
END
trap - EXIT
docker compose up -d

if ! report=$(docker compose run --rm -T tools check_consistency); then
  echo "$report"
  echo "The backup was restored, but the check of its content failed. See the report above." >&2
  exit 1
fi
echo "Restored and checked. The data from before is still in the database named $previous."
