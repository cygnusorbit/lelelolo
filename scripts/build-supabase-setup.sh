#!/usr/bin/env bash
# Joins supabase/migrations/*.sql (in order) into supabase/setup/all_migrations.sql so it can be pasted once into the
# Supabase TEST project's SQL editor. Run from the repo root: bash scripts/build-supabase-setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
out="supabase/setup/all_migrations.sql"
mkdir -p supabase/setup
: > "$out"
count=0
for f in $(ls supabase/migrations/*.sql | sort); do
  printf -- '\n-- ===== %s =====\n' "$(basename "$f")" >> "$out"
  cat "$f" >> "$out"
  count=$((count + 1))
done
if [ "$count" -lt 7 ]; then
  echo "ABORT: expected at least 7 migrations, found $count" >&2
  rm -f "$out"
  exit 1
fi
echo "OK: $count migrations -> $out ($(wc -c < "$out") bytes)"
