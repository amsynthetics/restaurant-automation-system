#!/usr/bin/env python3
"""
G2 Cross-tenant CI isolation gate (Phase 0, TASK 005).

Synthetic data only. Connects as the non-superuser app role (phase0_app,
NOBYPASSRLS) and proves tenant isolation via PostgreSQL Row-Level Security.

Checks:
  0. app role is non-superuser and has no BYPASSRLS
  a. policy coverage: every table with a tenant_id column (plus `tenants`)
     has RLS enabled + forced + at least one policy
  b. no-context: SELECT with no tenant context returns 0 rows
  c. cross-tenant read: Tenant A context sees zero Tenant B rows
  d. cross-tenant write: UPDATE/DELETE of Tenant B rows affect 0 rows;
     INSERT with Tenant B's tenant_id is rejected by WITH CHECK policy
  e. same-tenant sanity: Tenant A can SELECT/INSERT/UPDATE/DELETE own rows

Prints PASS/FAIL per check and a summary. Exit code 0 only if all pass
(CI behaviour: isolation suite must be 100% green to merge).

Env: PGHOST (default 127.0.0.1), PGPORT (5432), PGDATABASE
(phase0_synthetic), PGUSER (phase0_app), PGPASSWORD (synthetic local value).
"""
import os
import sys
import uuid

import psycopg2

TENANT_A = "11111111-1111-1111-1111-111111111111"
TENANT_B = "22222222-2222-2222-2222-222222222222"
TENANT_TABLES = ["tenants", "menu_items", "orders", "order_items"]

results = []


def record(name, ok, detail=""):
    results.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def connect():
    return psycopg2.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ.get("PGDATABASE", "phase0_synthetic"),
        user=os.environ.get("PGUSER", "phase0_app"),
        password=os.environ.get("PGPASSWORD", "synthetic-local-drill-only"),
    )


def set_tenant(cur, tenant_id):
    cur.execute("SELECT set_config('app.tenant_id', %s, false)", (tenant_id,))


def main():
    print("=== G2 cross-tenant isolation suite ===")
    conn = connect()
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT current_database(), current_user, version()")
    db, user, version = cur.fetchone()
    print(f"database={db} user={user}")
    print(f"server: {version.split(',')[0]}")

    # 0. App role must be non-superuser, no BYPASSRLS.
    cur.execute(
        "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
    )
    is_super, bypass = cur.fetchone()
    record("0 app role non-superuser + NOBYPASSRLS",
           (not is_super) and (not bypass),
           f"rolsuper={is_super} rolbypassrls={bypass}")

    # a. Policy coverage: every public table with tenant_id, plus `tenants`.
    cur.execute(
        """
        SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
               (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) AS policies
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind = 'r'
          AND (c.relname = 'tenants' OR EXISTS (
                SELECT 1 FROM information_schema.columns col
                WHERE col.table_schema = 'public'
                  AND col.table_name = c.relname
                  AND col.column_name = 'tenant_id'))
        ORDER BY c.relname
        """
    )
    coverage_ok = True
    for relname, enabled, forced, policies in cur.fetchall():
        ok = bool(enabled) and bool(forced) and policies >= 1
        coverage_ok = coverage_ok and ok
        print(f"    table={relname} rls_enabled={enabled} rls_forced={forced} "
              f"policies={policies} -> {'ok' if ok else 'UNPROTECTED'}")
    record("a policy coverage (RLS enabled+forced+policy on every tenant table)",
           coverage_ok)

    # b. No-context: fresh connection, no app.tenant_id set -> 0 rows everywhere.
    conn2 = connect()
    conn2.autocommit = True
    cur2 = conn2.cursor()
    counts = {}
    for table in TENANT_TABLES:
        cur2.execute(f"SELECT count(*) FROM {table}")  # fixed table names only
        counts[table] = cur2.fetchone()[0]
    record("b no-context SELECT returns 0 rows on all tenant tables",
           all(v == 0 for v in counts.values()), f"counts={counts}")
    conn2.close()

    # c. Cross-tenant read: Tenant A context sees only Tenant A rows.
    set_tenant(cur, TENANT_A)
    read_ok = True
    details = []
    for table in ["menu_items", "orders", "order_items"]:
        cur.execute(f"SELECT count(*) FROM {table} WHERE tenant_id = %s", (TENANT_B,))
        foreign = cur.fetchone()[0]
        cur.execute(f"SELECT count(*) FROM {table} WHERE tenant_id = %s", (TENANT_A,))
        own = cur.fetchone()[0]
        details.append(f"{table}: own={own} foreign={foreign}")
        read_ok = read_ok and foreign == 0 and own > 0
    cur.execute("SELECT count(*) FROM tenants WHERE id = %s", (TENANT_B,))
    foreign_tenant = cur.fetchone()[0]
    cur.execute("SELECT count(*) FROM tenants")
    visible_tenants = cur.fetchone()[0]
    details.append(f"tenants: visible={visible_tenants} foreign={foreign_tenant}")
    read_ok = read_ok and foreign_tenant == 0 and visible_tenants == 1
    record("c cross-tenant read (A sees zero B rows)", read_ok, "; ".join(details))

    # d. Cross-tenant write: UPDATE/DELETE of B rows affect 0; INSERT as B rejected.
    cur.execute(
        "UPDATE menu_items SET price_rs = 1 WHERE tenant_id = %s", (TENANT_B,))
    upd_rows = cur.rowcount
    cur.execute("DELETE FROM orders WHERE tenant_id = %s", (TENANT_B,))
    del_rows = cur.rowcount
    insert_rejected = False
    insert_detail = ""
    try:
        cur.execute(
            "INSERT INTO menu_items (id, tenant_id, name, price_rs) VALUES (%s, %s, %s, %s)",
            (str(uuid.uuid4()), TENANT_B, "Synthetic Cross-Tenant Insert", 1),
        )
        insert_detail = "INSERT unexpectedly succeeded"
    except psycopg2.Error as exc:
        insert_rejected = True
        insert_detail = f"rejected: {exc.pgcode} {str(exc).strip().splitlines()[0]}"
    record("d cross-tenant write (UPDATE/DELETE 0 rows, INSERT as B rejected)",
           upd_rows == 0 and del_rows == 0 and insert_rejected,
           f"update_rows={upd_rows} delete_rows={del_rows} {insert_detail}")

    # e. Same-tenant sanity: A can insert/update/delete its own row.
    new_id = str(uuid.uuid4())
    cur.execute(
        "INSERT INTO menu_items (id, tenant_id, name, price_rs) VALUES (%s, %s, %s, %s)",
        (new_id, TENANT_A, "Synthetic Sanity Dish", 123),
    )
    ins_rows = cur.rowcount
    cur.execute("UPDATE menu_items SET price_rs = 124 WHERE id = %s", (new_id,))
    own_upd = cur.rowcount
    cur.execute("SELECT price_rs FROM menu_items WHERE id = %s", (new_id,))
    price = cur.fetchone()[0]
    cur.execute("DELETE FROM menu_items WHERE id = %s", (new_id,))
    own_del = cur.rowcount
    record("e same-tenant sanity (A INSERT/UPDATE/SELECT/DELETE own row)",
           ins_rows == 1 and own_upd == 1 and price == 124 and own_del == 1,
           f"insert={ins_rows} update={own_upd} price={price} delete={own_del}")

    conn.close()
    passed = sum(1 for _, ok in results if ok)
    print(f"=== SUMMARY: {passed}/{len(results)} checks passed ===")
    if passed == len(results):
        print("G2 ISOLATION SUITE: PASS (100% green)")
        return 0
    print("G2 ISOLATION SUITE: FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
