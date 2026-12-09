"""Loopback synthetic checkout, not an x402 implementation or a live payment service."""
import base64, http.client, json, runpy, subprocess, sys, threading, tempfile
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
def purchase(port):
    def request(event=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            c.request("GET", "/fictional-report", headers={} if event is None else {"X-LOCAL-FIXTURE": event})
            r = c.getresponse()
            return r.status, r.getheader("PAYMENT-REQUIRED"), json.loads(r.read())
        finally:
            c.close()
    status, header, body = request()
    assert status == 402 and body == {"report": None}
    offer = json.loads(base64.b64decode(header, validate=True))
    assert offer == {"fixture": True, "units": 5, "recipient": "fictional-recipient", "unit": "DEMO_CREDIT"}
    assert request("pending")[0] == 402
    assert request("unknown")[0] == 403
    first = request("final")
    assert first == (200, None, {"report": "synthetic-report:A"})
    assert request("final") == first
    print("6 buyer assertions passed over loopback HTTP")

def run():
    fixture = runpy.run_path(str(HERE / "agent-checkout-durable-fixture.py"))
    with tempfile.TemporaryDirectory() as td:
        path = str(Path(td) / "scenario.sqlite")
        with closing(fixture["open_db"](path)) as db:
            db.execute("CREATE TABLE deliveries (order_id TEXT PRIMARY KEY, receipt_id TEXT NOT NULL UNIQUE, report TEXT NOT NULL)")
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                code, body, quote = 404, {"report": None}, False
                if self.path == "/fictional-report":
                    mode = self.headers.get("X-LOCAL-FIXTURE")
                    if mode not in (None, "pending", "final"):
                        code = 403
                    else:
                        # Local fixture drives the simulator; no connection to any payment verifier.
                        receipt = None if mode is None else {"order":"A", "units":5, "destination":"fictional-recipient", "id":"demo-r1", "status":mode.upper()}
                        result = fixture["deliver"](path, "A", "fictional-org", True, receipt)
                        code, quote = (402, True) if mode is None or result == "WAITING" else (200, False)
                        if code == 200:
                            body = {"report": result}
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                if quote:
                    data = json.dumps({"fixture": True, "units": 5, "recipient": "fictional-recipient", "unit": "DEMO_CREDIT"}).encode()
                    self.send_header("PAYMENT-REQUIRED", base64.b64encode(data).decode())
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                subprocess.run([sys.executable, __file__, str(server.server_port)], check=True, timeout=10)
            finally:
                server.shutdown()
                t.join()
        with closing(fixture["open_db"](path)) as db:
            assert db.execute("SELECT COUNT(*) FROM deliveries").fetchone() == (1,)
        print("7 total assertions; exactly one stored delivery")

if __name__ == "__main__":
    purchase(int(sys.argv[1])) if len(sys.argv) == 2 else run()
