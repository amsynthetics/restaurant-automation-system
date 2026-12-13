#!/usr/bin/env python3
"""Contract tests: openapi shape, Q.5/Q.6, seed states. Sab PASS/FAIL print, fail par exit 1."""
import json, pathlib, sys
import yaml
root = pathlib.Path(__file__).parent.parent
spec = yaml.safe_load((root/"contracts"/"openapi.yaml").read_text())
seed = json.loads((root/"contracts"/"seed.json").read_text())
results = []
def check(name, ok):
    results.append(ok); print(("PASS " if ok else "FAIL ") + name)
ops = [(m,p,op) for p,i in spec["paths"].items() for m,op in i.items() if m in ("get","post","put","patch","delete")]
check(f"openapi parse + 13 operations (mile {len(ops)})", len(ops)==13)
check("har operation par x-phase", all("x-phase" in op for _,_,op in ops))
check("har operation par x-roles", all(op.get("x-roles") for _,_,op in ops))
check("har operation par error response", all(any(str(c).startswith(("4","5")) for c in op.get("responses",{})) for _,_,op in ops))
check("Phase 2 operations = 2 (inventory deductions, margin report)",
      sorted(p for _,p,op in ops if op.get("x-phase")==2)==["/inventory/deductions","/reports/margin"])
check("Q.6 recovery endpoint POST /api/v1/guest/recovery", "post" in spec["paths"].get("/api/v1/guest/recovery",{}))
schemes = spec["components"]["securitySchemes"]
check("Bearer scheme maujood", schemes.get("bearerAuth",{}).get("scheme")=="bearer")
check("recoveryCookie HttpOnly cookie scheme (auth token nahi)",
      schemes.get("recoveryCookie",{}).get("in")=="cookie")
rec = spec["paths"]["/api/v1/guest/recovery"]["post"]
check("recovery sirf cookie security istemal karta hai", rec.get("security")==[{"recoveryCookie":[]}])
check("CORS note (x-cors) maujood", "x-cors" in spec)
check("seed PROVISIONAL SYNTHETIC marked", seed.get("data_status")=="PROVISIONAL_SYNTHETIC")
states = {o["derived_status"] for o in seed["orders"]}
check(f"seed order states 8/8 cover ({sorted(states)})", len(states)==8)
check("seed menu station tagging (desi/chinese/drinks)",
      {i["station"] for i in seed["menu_items"]}>={"desi","chinese","drinks"})
print(f"contract tests: {sum(results)}/{len(results)} PASS")
sys.exit(0 if all(results) else 1)
