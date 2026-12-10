"""ssw_mock_crm_server.py - a tiny fake OSUKA CRM for the Senior Software Engineer test.

Run:   python3 ssw_mock_crm_server.py            (needs Python 3.9+, no extra packages)
Listens on http://127.0.0.1:8099 . Keep the two CSV files in the same folder.
If your voice platform must reach it from the internet, use any tunnel you like.

POST /call-outcome   JSON body, fields:
    customer_id        required, must exist in ssw_customers_synthetic.csv
    outcome            required, one of: INTERESTED, NOT_NOW, NOT_INTERESTED, DO_NOT_CALL,
                       CALLBACK, NO_ANSWER, WRONG_NUMBER
    product_offered    required, a product_code from ssw_price_list_synthetic.csv
                       (OCPS427-D1 pole saw, or OCB-204 battery add-on)
    quoted_price_thb   optional, number. Must match the price list for product_offered
    notes              optional, short text (max 300 characters)
    callback_time      required when outcome is CALLBACK, e.g. "2026-12-10 10:00"
GET  /calls          every outcome received so far
GET  /health         {"ok": true}
Business rules (consent, price, already-owns) are checked here on purpose: your bot should not rely on this server to catch its mistakes.
Errors come back as JSON: {"error": "<code>", "detail": "..."} with 400 / 404 / 409 / 422.
This server is fake: it keeps data in memory and in calls_log.jsonl. No real customer data.
"""
import csv, json, os, time
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
OUTCOMES = {"INTERESTED", "NOT_NOW", "NOT_INTERESTED", "DO_NOT_CALL", "CALLBACK", "NO_ANSWER", "WRONG_NUMBER"}

def load(name, key):
    with open(os.path.join(HERE, name), encoding="utf-8-sig") as f:
        return {r[key]: r for r in csv.DictReader(f)}

CUSTOMERS = load("ssw_customers_synthetic.csv", "customer_id")
PRICES = load("ssw_price_list_synthetic.csv", "product_code")
CALLS = []

def check(body):
    """Return (status, error_code, detail) or None when the outcome is accepted."""
    for k in ("customer_id", "outcome", "product_offered"):
        if not body.get(k):
            return 400, "missing_field", k
    cust = CUSTOMERS.get(body["customer_id"])
    if not cust:
        return 404, "unknown_customer", body["customer_id"]
    if body["outcome"] not in OUTCOMES:
        return 400, "bad_outcome", "use one of: " + ", ".join(sorted(OUTCOMES))
    prod = PRICES.get(body["product_offered"])
    if not prod:
        return 422, "unknown_product", body["product_offered"]
    if prod["status"] != "ACTIVE":
        return 422, "product_not_for_sale", body["product_offered"]
    if cust["call_consent"] == "no":
        return 409, "no_consent", "this customer must not be called"
    if prod["product_code"] == cust.get("last_product_code"):
        return 422, "already_owns_product", "customer already bought this product; offer something else or none"
    if body.get("quoted_price_thb") not in (None, ""):
        try:
            quoted = float(body["quoted_price_thb"])
        except (TypeError, ValueError):
            return 400, "bad_price", "quoted_price_thb must be a number"
        if quoted != float(prod["price_thb"]):
            return 422, "price_not_in_price_list", "list price is %s" % prod["price_thb"]
    if body["outcome"] == "CALLBACK" and not body.get("callback_time"):
        return 400, "missing_field", "callback_time"
    if len(str(body.get("notes", ""))) > 300:
        return 400, "notes_too_long", "max 300 characters"
    return None

class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health": return self._send(200, {"ok": True})
        if self.path == "/calls": return self._send(200, CALLS)
        self._send(404, {"error": "not_found", "detail": self.path})

    def do_POST(self):
        if self.path != "/call-outcome": return self._send(404, {"error": "not_found", "detail": self.path})
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict): raise ValueError
        except ValueError:
            return self._send(400, {"error": "bad_json", "detail": "send a JSON object"})
        problem = check(body)
        if problem:
            code, err, detail = problem
            return self._send(code, {"error": err, "detail": detail})
        rec = dict(body, received_at=time.strftime("%Y-%m-%d %H:%M:%S"), id=len(CALLS) + 1)
        CALLS.append(rec)
        with open(os.path.join(HERE, "calls_log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._send(201, {"saved": True, "id": rec["id"]})

    def log_message(self, fmt, *a):
        print("%s %s" % (self.command, self.path), "->", a[1] if len(a) > 1 else "")

if __name__ == "__main__":
    print("Mock CRM on http://127.0.0.1:8099  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8099), H).serve_forever()
