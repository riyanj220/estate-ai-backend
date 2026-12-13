#!/usr/bin/env bash
# Copy the hosted database and photos (.env.hosted) into snapshot/, the private bundle the
# Docker package's local mode loads. Read-only against the hosted services. docs/guides/docker.md.
set -euo pipefail
cd "$(dirname "$0")/../.."
image=pgvector/pgvector:0.8.7-pg18-trixie
[ -f .env.hosted ] || { echo "No .env.hosted file." >&2; exit 1; }

# The value of one variable of .env.hosted, without surrounding quotes. Never printed.
value() {
  local line
  line=$(grep -m1 "^$1=" .env.hosted || true)
  line=${line#*=}
  line=${line%$'\r'}
  line=${line#\"}; line=${line%\"}
  printf '%s' "$line"
}

host=$(value POSTGRES_HOST); port=$(value POSTGRES_PORT); db=$(value POSTGRES_DB)
schema=$(value DB_SCHEMA); schema=${schema:-estate}
user=$(value MIGRATOR_USER); user=${user:-migrator}
case "$host" in *.pooler.supabase.com) user="$user.$(value SUPABASE_PROJECT_REF)" ;; esac
export PGPASSWORD PGSSLMODE=require
PGPASSWORD=$(value MIGRATOR_PASSWORD)

# Left out: what only means something to the running hosted app (sign-ins, one-time links,
# counters, logs) and the second-factor secrets, which another secret key cannot read.
skip=()
for table in django_migrations identity_session identity_emailverificationtoken \
  identity_emailchangetoken identity_passwordresettoken identity_secondfactor \
  kernel_ratelimitcounter kernel_idempotencyrecord kernel_airequestlog kernel_aibudgetledger; do
  skip+=("--exclude-table-data=$schema.$table")
done

umask 077
mkdir -p snapshot
echo "Copying the database..."
docker run --rm -e PGPASSWORD -e PGSSLMODE "$image" \
  pg_dump -h "$host" -p "${port:-5432}" -U "$user" -d "${db:-postgres}" \
  --data-only --no-owner --no-privileges --schema="$schema" "${skip[@]}" |
  sed -e "s/^COPY $schema\./COPY public./" \
    -e "s/^SELECT pg_catalog\.setval('$schema\./SELECT pg_catalog.setval('public./" |
  gzip >snapshot/data.sql.gz.part
mv snapshot/data.sql.gz.part snapshot/data.sql.gz

echo "Copying the photos..."
# One archive, unpacked inside the Linux container: the computer it lands on (Windows treats
# names that differ only in case as one) never holds the separate files.
scripts/hosted.sh export_media --to "$PWD/snapshot/.media"
tar -czf snapshot/media.tar.gz.part -C snapshot/.media .
mv snapshot/media.tar.gz.part snapshot/media.tar.gz
rm -rf snapshot/.media  # packed; the folder to share holds the two files only
du -sh snapshot
