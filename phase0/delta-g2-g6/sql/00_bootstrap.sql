-- Phase 0 bootstrap — run ONCE as the local Postgres superuser (postgres).
-- Synthetic local-drill passwords only; not real secrets.
-- Roles:
--   phase0_owner  : owns the synthetic DB, runs migrations/seed/restore.
--   phase0_app    : application/test role, NOSUPERUSER + NOBYPASSRLS.
--   phase0_backup : backup role with BYPASSRLS (pg_dump must read all rows
--                   despite FORCE RLS; the app role must never have this).
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'phase0_owner') THEN
    CREATE ROLE phase0_owner LOGIN PASSWORD 'synthetic-local-drill-only'
      NOSUPERUSER NOBYPASSRLS CREATEDB NOCREATEROLE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'phase0_app') THEN
    CREATE ROLE phase0_app LOGIN PASSWORD 'synthetic-local-drill-only'
      NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'phase0_backup') THEN
    CREATE ROLE phase0_backup LOGIN PASSWORD 'synthetic-local-drill-only'
      NOSUPERUSER BYPASSRLS NOCREATEDB NOCREATEROLE;
  END IF;
END $$;
-- Database creation is done by setup script (CREATE DATABASE cannot run
-- inside a transaction block): phase0_synthetic OWNER phase0_owner.
