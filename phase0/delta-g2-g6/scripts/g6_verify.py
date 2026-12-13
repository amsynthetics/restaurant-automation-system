#!/usr/bin/env python3
"""
G6 restore verification (Phase 0, TASK 005). Synthetic data only.

1. Row counts per table: source DB vs restored DB (as phase0_backup,
   BYPASSRLS read-only role, so counts cover all tenants).
2. Mock boot on restored DB as the app role with Tenant A context:
   fetch tenant row + menu, like the app would on startup.
3. RLS spot-check on restored DB: Tenant A context sees zero Tenant B rows;
   no-context sees zero rows.

Exit 0 only if everything matches/passes.
"""
import os
import sys

import psycopg2

TENANT_A = "11111111-1111-1111-1111-111111111111"
TENANT_B = "22222222-2222-2222-2222-222222222222"
TABLES = ["tenants", "menu_items", "orders", "order_items"]
SOURCE_DB = os.environ.get("SOURCE_DB", "phase0_synthetic")
RESTORED_DB = os.environ.get("RESTORED_DB", "phase0_synthetic_restored")


def connect(dbname, user):
    return psycopg2.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=dbname,
        user=user,
        password=os.environ.get("PGPASSWORD", "synthetic-local-drill-only"),
    )


def counts(dbname):
    conn = connect(dbname, "phase0_backup")
    conn.autocommit = True
    cur = conn.cursor()
    out = {}
    for table in TABLES:
        cur.execute(f"SELECT count(*) FROM {table}")  # fixed table names only
        out[table] = cur.fetchone()[0]
    conn.close()
    return out


def main():
    ok = True
    src = counts(SOURCE_DB)
    dst = counts(RESTORED_DB)
    print(f"{'table':<14} {'source':>8} {'restored':>9}  match")
    for table in TABLES:
        match = src[table] == dst[table]
        ok = ok and match
        print(f"{table:<14} {src[table]:>8} {dst[table]:>9}  {'YES' if match else 'NO'}")
    print(f"[{'PASS' if src == dst else 'FAIL'}] row counts source vs restored")

    # Mock boot + RLS spot-check on restored DB as app role.
    conn = connect(RESTORED_DB, "phase0_app")
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT set_config('app.tenant_id', %s, false)", (TENANT_A,))
    cur.execute("SELECT name FROM tenants")
    tenant_rows = cur.fetchall()
    cur.execute("SELECT name, price_rs FROM menu_items ORDER BY name")
    menu = cur.fetchall()
    boot_ok = tenant_rows == [("Synthetic Restaurant A",)] and len(menu) == 3
    ok = ok and boot_ok
    print(f"[{'PASS' if boot_ok else 'FAIL'}] mock boot on restored DB "
          f"(tenant={tenant_rows}, menu_items={len(menu)}: {menu})")

    cur.execute("SELECT count(*) FROM menu_items WHERE tenant_id = %s", (TENANT_B,))
    foreign = cur.fetchone()[0]
    cur.execute("SELECT count(*) FROM orders WHERE tenant_id = %s", (TENANT_B,))
    foreign_orders = cur.fetchone()[0]
    conn2 = connect(RESTORED_DB, "phase0_app")
    conn2.autocommit = True
    cur2 = conn2.cursor()
    cur2.execute("SELECT count(*) FROM menu_items")
    no_context = cur2.fetchone()[0]
    rls_ok = foreign == 0 and foreign_orders == 0 and no_context == 0
    ok = ok and rls_ok
    print(f"[{'PASS' if rls_ok else 'FAIL'}] RLS spot-check on restored DB "
          f"(foreign menu={foreign}, foreign orders={foreign_orders}, "
          f"no-context menu={no_context})")
    conn.close()
    conn2.close()

    print("G6 VERIFY: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
