#!/bin/bash
# Local mode, run in the database image after the tables exist: load the private snapshot
# (/snapshot, docs/guides/docker.md) into an empty database, once.
set -euo pipefail
media=/data/media
mkdir -p "$media"

accounts=$(psql -tAc "SELECT count(*) FROM identity_account")
if [ "$accounts" != "0" ]; then
  echo "The database already has data; the snapshot is not loaded."
elif [ ! -f /snapshot/data.sql.gz ]; then
  echo "No snapshot found; sample data will be created instead."
else
  tables=$(gunzip -c /snapshot/data.sql.gz | sed -n 's/^COPY public\.\([^ ]*\) .*/public.\1/p' | paste -sd,)
  # One transaction: all of it or nothing. Triggers and foreign keys are off while loading.
  {
    echo "BEGIN;"
    echo "SET session_replication_role = replica;"
    echo "TRUNCATE $tables CASCADE;"
    gunzip -c /snapshot/data.sql.gz
    echo "COMMIT;"
  } | psql -q -v ON_ERROR_STOP=1 >/dev/null
  if [ -f /snapshot/media.tar.gz ]; then
    tar -xzf /snapshot/media.tar.gz -C "$media" --no-same-owner
  fi
  echo "Snapshot loaded."
fi

# The backend runs as user 10001 and keeps its photos private to it.
chown -R 10001:10001 "$media"
chmod -R u=rwX,go= "$media"
