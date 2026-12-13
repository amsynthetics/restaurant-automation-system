# Phase 0 — Delta G2 + G6 (TASK 005)

Synthetic data only. Zero-purchase, local infrastructure only. No production
DB, no real auth, no deployment, no Phase 1 features.

## G2 — Cross-tenant CI isolation gate
- `sql/00_bootstrap.sql` — roles: `phase0_owner`, `phase0_app`
  (NOSUPERUSER, NOBYPASSRLS), `phase0_backup` (BYPASSRLS, dump-only).
- `sql/01_schema.sql` — tenants/menu_items/orders/order_items, RLS
  ENABLE+FORCE with policies on `current_setting('app.tenant_id')`.
- `sql/02_seed.sql` — two synthetic tenants with menu/orders/order_items.
- `scripts/g2_isolation_suite.py` — CI gate (exit non-zero on failure):
  policy coverage, no-context = 0 rows, cross-tenant read/write blocked,
  same-tenant sanity. Connects as `phase0_app`.
- `sql/03_dummy_unprotected.sql` / `sql/04_drop_dummy.sql` — deliberate
  unprotected tenant table to prove the gate fails, then remove it.

## G6 — Synthetic backup/restore drill
- `scripts/g6_drill.sh` — pg_dump → openssl AES-256-CBC (runtime-generated
  passphrase in a temp file, deleted after) → decrypt → restore into
  `phase0_synthetic_restored` → verify. Timed against 4h RTO.
- `scripts/g6_verify.py` — row counts source vs restored, mock boot,
  RLS spot-check on restored DB.

## Run
```bash
bash scripts/setup_local.sh
.venv/bin/python scripts/g2_isolation_suite.py   # expect PASS 100%
# dummy-table failure proof:
psql -h 127.0.0.1 -U phase0_owner -d phase0_synthetic -f sql/03_dummy_unprotected.sql
.venv/bin/python scripts/g2_isolation_suite.py   # expect FAIL, exit 1
psql -h 127.0.0.1 -U phase0_owner -d phase0_synthetic -f sql/04_drop_dummy.sql
.venv/bin/python scripts/g2_isolation_suite.py   # expect PASS 100%
bash scripts/g6_drill.sh
```
Passwords in scripts are clearly-labelled synthetic local-drill values.
