#!/usr/bin/env python3
"""Mock server tests: server subprocess chala kar endpoints hit karta hai."""
import json, pathlib, subprocess, sys, time, urllib.request, urllib.error
root = pathlib.Path(__file__).parent.parent
PORT = 18099; BASE = f"http://127.0.0.1:{PORT}"
proc = subprocess.Popen([sys.executable, str(root/"tools"/"mock_server.py"), str(PORT)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def req(method, path, body=None, headers=None):
    r = urllib.request.Request(BASE+path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type":"application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read()), resp.headers
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), e.headers
results=[]
def check(name, ok, extra=""):
    results.append(ok); print(("PASS " if ok else "FAIL ")+name+(" | "+extra if extra else ""))
try:
    for _ in range(50):
        try: req("GET","/guest/menu"); break
        except Exception: time.sleep(0.1)
    s,b,_ = req("GET","/guest/menu")
    check("GET /guest/menu seed menu", s==200 and len(b["items"])==6, f"status={s} items={len(b.get('items',[]))}")
    s,b,_ = req("POST","/inventory/deductions",{})
    check("Phase 2 POST /inventory/deductions -> 501 PHASE_NOT_AVAILABLE", s==501 and b["code"]=="PHASE_NOT_AVAILABLE", f"status={s}")
    s,b,_ = req("GET","/reports/margin")
    check("Phase 2 GET /reports/margin -> 501 PHASE_NOT_AVAILABLE", s==501 and b["code"]=="PHASE_NOT_AVAILABLE", f"status={s}")
    s,b,h = req("POST","/api/v1/guest/recovery",{"table_credential":"mock-table-credential"},
                {"Cookie":"guest_recovery=mock-old-credential"})
    check("Q.6 recovery cookie+table credential -> fresh Bearer + rotated HttpOnly cookie",
          s==200 and b.get("access_token")=="mock-bearer-token" and "HttpOnly" in (h.get("Set-Cookie") or ""), f"status={s}")
    s,b,_ = req("POST","/api/v1/guest/recovery",{"table_credential":"ghalat"})
    check("Q.6 recovery ghalat credential -> 401 new-device path", s==401 and b.get("next")=="new_device", f"status={s}")
    s,b,_ = req("POST","/orders",{"client_op_id":"op-1","items":[]},{"Cookie":"guest_recovery=mock-old-credential"})
    check("POST /orders sirf cookie -> 401 (cookie auth nahi, Q.6)", s==401, f"status={s}")
    auth={"Authorization":"Bearer mock-bearer-token"}
    s,b,_ = req("POST","/orders",{"client_op_id":"op-1","items":[{"menu_item_id":"mi_desi_01","qty":1}]},auth)
    check("POST /orders Bearer -> 201", s==201 and b["duplicate"]==False, f"status={s}")
    s,b,_ = req("POST","/orders",{"client_op_id":"op-1","items":[{"menu_item_id":"mi_desi_01","qty":1}]},auth)
    check("DUPLICATE client_op_id -> purana result, duplicate=true", s==200 and b["duplicate"]==True, f"status={s}")
    s,b,_ = req("POST","/orders",{"client_op_id":"op-2","items":[{"menu_item_id":"mi_desi_03","qty":1}]},auth)
    check("sold-out item -> 422 ITEM_SOLD_OUT", s==422 and b["code"]=="ITEM_SOLD_OUT", f"status={s}")
    s,b,_ = req("GET","/kitchen/queue")
    check("GET /kitchen/queue price ke baghair", s==200 and all("price" not in json.dumps(i) for o in b["queue"] for i in o["items"]), f"status={s} queue={len(b.get('queue',[]))}")
finally:
    proc.terminate()
print(f"mock tests: {sum(results)}/{len(results)} PASS")
sys.exit(0 if all(results) else 1)
