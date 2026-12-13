#!/usr/bin/env python3
"""Saare Phase 0 evidence checks aik saath: lint (+negative), contract, mock,
architecture (+seeded violation). Har step ka result print, fail par exit 1."""
import pathlib, shutil, subprocess, sys, tempfile
root = pathlib.Path(__file__).parent.parent
def run(label, cmd, expect=0):
    print(f"\n=== {label} ===")
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip()); 
    if r.stderr.strip(): print(r.stderr.strip())
    ok = (r.returncode == expect)
    print(f"--- {label}: exit={r.returncode} expected={expect} -> {'PASS' if ok else 'FAIL'}")
    return ok
results = []
results.append(run("1) Contract lint (saaf contract)", [sys.executable, str(root/"tools"/"lint_contract.py")]))
with tempfile.TemporaryDirectory() as td:
    bad = pathlib.Path(td)/"openapi-bad.yaml"
    text = (root/"contracts"/"openapi.yaml").read_text().replace("x-phase: 1", "x-phase-removed: 1", 1)
    bad.write_text(text)
    results.append(run("2) Lint negative test (x-phase hataya -> FAIL lazmi)",
                       [sys.executable, str(root/"tools"/"lint_contract.py"), str(bad)], expect=1))
results.append(run("3) Contract tests", [sys.executable, str(root/"tools"/"contract_tests.py")]))
results.append(run("4) Mock server tests", [sys.executable, str(root/"tools"/"test_mock.py")]))
results.append(run("5) Architecture check (saaf skeleton)",
                   [sys.executable, str(root/"tools"/"architecture_check.py")]))
with tempfile.TemporaryDirectory() as td:
    seeded = pathlib.Path(td)/"modules"
    shutil.copytree(root/"modules", seeded)
    with open(seeded/"kitchen"/"service.py","a") as f:
        f.write("from modules.orders.internal import *  # SEEDED VIOLATION\n")
    results.append(run("6) Architecture seeded violation (kitchen -> orders.internal -> FAIL lazmi)",
                       [sys.executable, str(root/"tools"/"architecture_check.py"), str(seeded)], expect=1))
print(f"\nTOTAL: {sum(results)}/{len(results)} evidence checks PASS")
sys.exit(0 if all(results) else 1)
