import json, os, time
from pathlib import Path
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from app.rules import precheck, get_price, validate_outcome
import html as H
from fastapi.responses import HTMLResponse

load_dotenv()
SECRET = os.getenv("TOOL_SECRET", "")
CRM = os.getenv("CRM_URL", "http://127.0.0.1:8099")
AUDIT = Path("audit"); AUDIT.mkdir(exist_ok=True)
SAY = {3070: "สามพันเจ็ดสิบบาท", 1160: "หนึ่งพันหนึ่งร้อยหกสิบบาท"}
app = FastAPI()

def auth(x):
    if not SECRET or x != SECRET:
        raise HTTPException(401, "bad secret")

@app.get("/precheck/{cid}")
def pre(cid: str):
    r = precheck(cid); r.pop("customer", None); return r

@app.post("/tools/get_price")
def tool_price(body: dict, x_tool_secret: str = Header(None)):
    auth(x_tool_secret)
    p = get_price(body.get("product_code"))
    if p is None:
        return {"found": False, "say": "ไม่มีราคานี้ ให้เจ้าหน้าที่ติดต่อกลับ"}
    return {"found": True, "price_thb": p, "say": SAY.get(p, f"{p} บาท")}

def send_crm(b):
    errs = validate_outcome(b)
    if errs:
        return {"saved": False, "blocked_by_us": errs}
    r = httpx.post(f"{CRM}/call-outcome", json=b, timeout=5)
    return {"saved": r.status_code == 201, "crm": r.json()}

@app.post("/tools/log_outcome")
def tool_log(body: dict, x_tool_secret: str = Header(None)):
    auth(x_tool_secret); return send_crm(body)

@app.post("/tools/book_callback")
def tool_cb(body: dict, x_tool_secret: str = Header(None)):
    auth(x_tool_secret)
    b = {"customer_id": body.get("customer_id"), "outcome": "CALLBACK",
         "product_offered": "OCPS427-D1",
         "callback_time": body.get("callback_time"),
         "notes": body.get("summary", "")[:300]}
    return send_crm(b)

@app.post("/webhook/post-call")
async def post_call(req: Request):
    data = await req.json()
    (AUDIT / f"call_{int(time.time())}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ok": True}

AGENT_ID = os.getenv("ELEVENLABS_AGENT_ID", "")

@app.get("/call/{cid}", response_class=HTMLResponse)
def call_page(cid: str):
    r = precheck(cid)
    if not r["ok"]:
        return f"<meta charset=utf-8><h2>{H.escape(cid)}: ไม่โทร ({r['reason']})</h2>"
    c = r["customer"]
    v = {"customer_id": cid, "first_name": c["first_name_th"],
         "trade": c["trade"], "last_product": c["last_product"],
         "consent": c["call_consent"], "has_20v_battery": c["has_20v_battery"]}
    dv = H.escape(json.dumps(v, ensure_ascii=False))
    return f"""<!doctype html><meta charset="utf-8"><title>Call {cid}</title>
<h2>{H.escape(cid)} {H.escape(c['first_name_th'])} (consent: {c['call_consent']})</h2>
<elevenlabs-convai agent-id="{AGENT_ID}" dynamic-variables="{dv}"></elevenlabs-convai>
<script src="https://unpkg.com/@elevenlabs/convai-widget-embed" async></script>"""