#!/usr/bin/env bash
# Phase 0 local setup (synthetic only, zero-cost): roles + DB + schema + seed.
# Assumes local PostgreSQL is installed and running.
set -euo pipefail
cd "$(dirname "$0")/.."
export PGHOST="${PGHOST:-127.0.0.1}" PGPORT="${PGPORT:-5432}"
export PGPASSWORD="${PGPASSWORD:-synthetic-local-drill-only}"

echo "== bootstrap roles (as postgres superuser) =="
# stdin redirect: postgres OS user may not be able to read this folder.
sudo -u postgres psql -v ON_ERROR_STOP=1 < sql/00_bootstrap.sql
sudo -u postgres psql -v ON_ERROR_STOP=1 -tc \
  "SELECT 1 FROM pg_database WHERE datname='phase0_synthetic'" | grep -q 1 || \
  sudo -u postgres createdb -O phase0_owner phase0_synthetic

echo "== schema + seed (as phase0_owner) =="
psql -h "$PGHOST" -p "$PGPORT" -U phase0_owner -d phase0_synthetic \
  -v ON_ERROR_STOP=1 -f sql/01_schema.sql
psql -h "$PGHOST" -p "$PGPORT" -U phase0_owner -d phase0_synthetic \
  -v ON_ERROR_STOP=1 -f sql/02_seed.sql
echo "setup complete"
