-- Phase 0 (TASK 005) — G2 Cross-tenant CI: synthetic multi-tenant schema
-- Synthetic data ONLY. No real client/business data. Local/free infra only.
-- Run as the database owner (migration role), NOT as the app role.

-- Roles are created by sql/00_bootstrap.sql (superuser): phase0_owner
-- (this script's role), phase0_app (NOSUPERUSER, NOBYPASSRLS — isolation
-- tests connect as this role), phase0_backup (BYPASSRLS, dump only).

CREATE TABLE IF NOT EXISTS tenants (
  id          uuid PRIMARY KEY,
  name        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS menu_items (
  id          uuid PRIMARY KEY,
  tenant_id   uuid NOT NULL REFERENCES tenants(id),
  name        text NOT NULL,
  price_rs    integer NOT NULL CHECK (price_rs >= 0),
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS orders (
  id            uuid PRIMARY KEY,
  tenant_id     uuid NOT NULL REFERENCES tenants(id),
  table_number  integer NOT NULL,
  status        text NOT NULL DEFAULT 'received',
  total_rs      integer NOT NULL DEFAULT 0,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS order_items (
  id            uuid PRIMARY KEY,
  tenant_id     uuid NOT NULL REFERENCES tenants(id),
  order_id      uuid NOT NULL REFERENCES orders(id),
  item_name     text NOT NULL,
  qty           integer NOT NULL CHECK (qty > 0),
  unit_price_rs integer NOT NULL,
  created_at    timestamptz NOT NULL DEFAULT now()
);

-- Row-Level Security: ENABLE + FORCE on every tenant-owned table.
-- Policy keyed on session setting app.tenant_id. Missing/empty setting
-- yields NULL comparison -> no rows match (fail-closed).
ALTER TABLE tenants     ENABLE ROW LEVEL SECURITY;
ALTER TABLE tenants     FORCE  ROW LEVEL SECURITY;
ALTER TABLE menu_items  ENABLE ROW LEVEL SECURITY;
ALTER TABLE menu_items  FORCE  ROW LEVEL SECURITY;
ALTER TABLE orders      ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders      FORCE  ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items FORCE  ROW LEVEL SECURITY;

-- tenants: a tenant context may only see its own tenant row.
DROP POLICY IF EXISTS tenant_isolation ON tenants;
CREATE POLICY tenant_isolation ON tenants
  USING      (id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
  WITH CHECK (id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);

DROP POLICY IF EXISTS tenant_isolation ON menu_items;
CREATE POLICY tenant_isolation ON menu_items
  USING      (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
  WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);

DROP POLICY IF EXISTS tenant_isolation ON orders;
CREATE POLICY tenant_isolation ON orders
  USING      (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
  WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);

DROP POLICY IF EXISTS tenant_isolation ON order_items;
CREATE POLICY tenant_isolation ON order_items
  USING      (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
  WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid);

-- Least-privilege grants for the app role (RLS still filters every row).
GRANT SELECT, INSERT, UPDATE, DELETE ON tenants, menu_items, orders, order_items TO phase0_app;

-- Backup role: read-only, BYPASSRLS so pg_dump captures every tenant's rows.
GRANT SELECT ON tenants, menu_items, orders, order_items TO phase0_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO phase0_backup;
