#!/usr/bin/env bash
# G6 synthetic backup/restore drill (Phase 0, TASK 005) — zero-cost, local only.
# pg_dump -> openssl AES-256-CBC encrypt -> decrypt -> restore into a second
# database (simulating another existing machine) -> verify counts/mock boot/RLS.
# Passphrase is generated at runtime into a temp file outside this folder and
# deleted at the end. No real secret is stored in any script.
set -euo pipefail
cd "$(dirname "$0")/.."

export PGHOST="${PGHOST:-127.0.0.1}" PGPORT="${PGPORT:-5432}"
export PGPASSWORD="${PGPASSWORD:-synthetic-local-drill-only}"
SOURCE_DB="${SOURCE_DB:-phase0_synthetic}"
RESTORED_DB="${RESTORED_DB:-phase0_synthetic_restored}"
RTO_SECONDS=14400  # 4 hours
WORK="$(mktemp -d /tmp/phase0-g6-drill.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT

step() { echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] $*"; }
DRILL_START=$(date +%s)
step "G6 drill start: source=$SOURCE_DB restored=$RESTORED_DB RTO target=${RTO_SECONDS}s (4h)"

t0=$(date +%s)
openssl rand -base64 32 > "$WORK/passphrase.txt"
chmod 600 "$WORK/passphrase.txt"
step "generated runtime drill passphrase (temp file, deleted after drill)"

t0=$(date +%s)
pg_dump -h "$PGHOST" -p "$PGPORT" -U phase0_backup -Fc -d "$SOURCE_DB" -f "$WORK/backup.dump"
step "pg_dump done in $(( $(date +%s) - t0 ))s, dump size: $(stat -c%s "$WORK/backup.dump") bytes"
sha256sum "$WORK/backup.dump"

t0=$(date +%s)
openssl enc -aes-256-cbc -pbkdf2 -salt \
  -in "$WORK/backup.dump" -out "$WORK/backup.dump.enc" \
  -pass "file:$WORK/passphrase.txt"
step "openssl aes-256-cbc encrypt done in $(( $(date +%s) - t0 ))s, encrypted size: $(stat -c%s "$WORK/backup.dump.enc") bytes"

t0=$(date +%s)
openssl enc -d -aes-256-cbc -pbkdf2 \
  -in "$WORK/backup.dump.enc" -out "$WORK/restored.dump" \
  -pass "file:$WORK/passphrase.txt"
if cmp -s "$WORK/backup.dump" "$WORK/restored.dump"; then
  step "decrypt done in $(( $(date +%s) - t0 ))s, decrypted dump identical to original (cmp OK)"
else
  step "ERROR: decrypted dump differs from original"; exit 1
fi

t0=$(date +%s)
psql -h "$PGHOST" -p "$PGPORT" -U phase0_owner -d postgres -v ON_ERROR_STOP=1 -q \
  -c "DROP DATABASE IF EXISTS $RESTORED_DB" \
  -c "CREATE DATABASE $RESTORED_DB OWNER phase0_owner"
pg_restore -h "$PGHOST" -p "$PGPORT" -U phase0_owner -d "$RESTORED_DB" \
  --no-owner "$WORK/restored.dump"
step "restore into $RESTORED_DB done in $(( $(date +%s) - t0 ))s"

t0=$(date +%s)
SOURCE_DB="$SOURCE_DB" RESTORED_DB="$RESTORED_DB" \
  .venv/bin/python scripts/g6_verify.py
step "verification done in $(( $(date +%s) - t0 ))s"

TOTAL=$(( $(date +%s) - DRILL_START ))
step "G6 drill complete: total ${TOTAL}s vs RTO ${RTO_SECONDS}s (4h) -> $([ "$TOTAL" -lt "$RTO_SECONDS" ] && echo 'WITHIN RTO' || echo 'RTO BREACHED')"
