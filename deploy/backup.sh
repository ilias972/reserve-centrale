#!/bin/sh
# Saves the database and the photos in deploy/backups/<date>.
set -eu
cd "$(dirname "$0")"
umask 077

name=$(date +%Y-%m-%d-%H%M%S)
work="backups/.$name.partial"
mkdir -p "$work"
trap 'rm -rf "$work"' EXIT

docker compose exec -T db sh -c \
  'PGPASSWORD="$POSTGRES_PASSWORD" exec pg_dump --username postgres --format custom --no-owner --no-acl reserve_centrale' \
  > "$work/database.dump"
docker compose run --rm -T --entrypoint tar tools -C /data/photos --exclude=./.restoring -cf - . > "$work/photos.tar"
(cd "$work" && sha256sum database.dump photos.tar > SHA256SUMS)

mv "$work" "backups/$name"
echo "Saved in deploy/backups/$name"
