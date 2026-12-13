#!/usr/bin/env python3
"""Phase 0 contract lint: har operation par x-phase, x-roles, error response lazmi.
Usage: python3 lint_contract.py [path/to/openapi.yaml]  (default contracts/openapi.yaml)
Missing ho to exit 1."""
import sys, pathlib
import yaml
path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent.parent/"contracts"/"openapi.yaml"
spec = yaml.safe_load(path.read_text())
problems, ops = [], 0
for p, item in (spec.get("paths") or {}).items():
    for method, op in item.items():
        if method not in ("get","post","put","patch","delete"): continue
        ops += 1
        if "x-phase" not in op: problems.append(f"{method.upper()} {p}: missing x-phase")
        if not op.get("x-roles"): problems.append(f"{method.upper()} {p}: missing x-roles")
        codes = [str(c) for c in (op.get("responses") or {})]
        if not any(c.startswith(("4","5")) for c in codes):
            problems.append(f"{method.upper()} {p}: missing error response")
print(f"lint: {ops} operations checked in {path.name}")
if problems:
    for x in problems: print("FAIL", x)
    sys.exit(1)
print("PASS lint: har operation par x-phase + x-roles + error response maujood")
