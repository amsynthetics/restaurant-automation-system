-- Deliberate dummy tenant table WITHOUT RLS/policy.
-- Used ONLY to prove the G2 gate fails when a tenant table is unprotected
-- (required evidence: "dummy tenant table bina policy CI fail").
-- Drop it again before the passing run: sql/04_drop_dummy.sql
CREATE TABLE IF NOT EXISTS dummy_tenant_notes (
  id        uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  note      text NOT NULL
);
GRANT SELECT, INSERT, UPDATE, DELETE ON dummy_tenant_notes TO phase0_app;
