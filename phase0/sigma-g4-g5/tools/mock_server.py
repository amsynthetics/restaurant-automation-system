#!/usr/bin/env python3
"""Phase 0 mock server (stdlib only, synthetic data, asal auth NAHI).
Usage: python3 mock_server.py [port]   (default 4010)
- GET  /guest/menu                 seed menu (PROVISIONAL SYNTHETIC)
- GET  /kitchen/queue              seed orders, price ke baghair
- POST /api/v1/guest/recovery      Q.6 mock: cookie + table_credential -> fresh Bearer + rotated cookie
- POST /orders                     Bearer lazmi (cookie ignore), client_op_id idempotency, sold-out 422
- POST /inventory/deductions       Phase 2 -> 501 PHASE_NOT_AVAILABLE
- GET  /reports/margin             Phase 2 -> 501 PHASE_NOT_AVAILABLE
Mock values sirf test ke liye hain: table credential "mock-table-credential",
bearer "mock-bearer-token". Koi asal secret nahi."""
import json, pathlib, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
root = pathlib.Path(__file__).parent.parent
seed = json.loads((root/"contracts"/"seed.json").read_text())
seen_ops = {}
PHASE2 = {("POST","/inventory/deductions"), ("GET","/reports/margin")}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json(self, code, obj, headers=None):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        for k,v in (headers or {}).items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(body)
    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or b"{}")
        except Exception: return {}
    def handle_req(self, method):
        path = self.path.split("?")[0]
        if (method,path) in PHASE2:
            return self.send_json(501, {"code":"PHASE_NOT_AVAILABLE","message":"Ye feature Phase 2 hai, Phase 0 mock mein available nahi"})
        if method=="GET" and path=="/guest/menu":
            return self.send_json(200, {"data_status":"PROVISIONAL_SYNTHETIC","items":seed["menu_items"]})
        if method=="GET" and path=="/kitchen/queue":
            q=[{"order_id":o["order_id"],"table_number":o["table_number"],
                "items":[{"name":i["name"],"qty":i["qty"],"station":i["station"],"status":i["status"]} for i in o["items"]]}
               for o in seed["orders"] if o["derived_status"] in ("RECEIVED","PREPARING")]
            return self.send_json(200, {"queue":q})
        if method=="POST" and path=="/api/v1/guest/recovery":
            cookie = self.headers.get("Cookie") or ""
            data = self.body()
            if "guest_recovery=" in cookie and data.get("table_credential")=="mock-table-credential":
                return self.send_json(200, {"access_token":"mock-bearer-token","token_type":"Bearer"},
                    {"Set-Cookie":"guest_recovery=mock-rotated-credential; HttpOnly; Path=/"})
            return self.send_json(401, {"code":"RECOVERY_FAILED","message":"Recovery nahi ho saki","next":"new_device"})
        if method=="POST" and path=="/orders":
            if self.headers.get("Authorization") != "Bearer mock-bearer-token":
                return self.send_json(401, {"code":"UNAUTHORIZED","message":"Bearer token lazmi hai, cookie auth nahi hai"})
            data = self.body(); op = data.get("client_op_id")
            if op and op in seen_ops:
                dup = dict(seen_ops[op]); dup["duplicate"]=True
                return self.send_json(200, dup)
            menu = {i["id"]:i for i in seed["menu_items"]}
            for it in data.get("items",[]):
                m = menu.get(it.get("menu_item_id"))
                if m and not m["available"]:
                    return self.send_json(422, {"code":"ITEM_SOLD_OUT","message":"Ye item khatam ho gaya hai"})
            order = {"order_id":"ord_mock_001","status":"PENDING_CONFIRMATION","duplicate":False}
            if op: seen_ops[op]=order
            return self.send_json(201, order)
        return self.send_json(404, {"code":"NOT_FOUND","message":"Mock mein ye endpoint nahi"})
    def do_GET(self): self.handle_req("GET")
    def do_POST(self): self.handle_req("POST")
if __name__=="__main__":
    port = int(sys.argv[1]) if len(sys.argv)>1 else 4010
    print(f"mock server http://127.0.0.1:{port} (synthetic only)")
    HTTPServer(("127.0.0.1",port), H).serve_forever()
