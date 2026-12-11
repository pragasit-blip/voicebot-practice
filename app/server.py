import json, os, time
from pathlib import Path
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from app.rules import precheck, get_price, validate_outcome
import html as H
from fastapi.responses import HTMLResponse
from app.rules import CUSTOMERS
import re

load_dotenv()
SECRET = os.getenv("TOOL_SECRET", "")
CRM = os.getenv("CRM_URL", "http://127.0.0.1:8099")
AUDIT = Path("audit"); AUDIT.mkdir(exist_ok=True)
SAY = {3070: "สามพันเจ็ดสิบบาท", 1160: "หนึ่งพันหนึ่งร้อยหกสิบบาท"}
app = FastAPI()
LOGGED = {}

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
    if r.status_code == 201:
        LOGGED[b["customer_id"]] = time.time()
    return {"saved": r.status_code == 201, "crm": r.json()}

@app.post("/tools/log_outcome")
def tool_log(body: dict, x_tool_secret: str = Header(None)):
    auth(x_tool_secret)
    m = re.match(r"[A-Z_]+", str(body.get("outcome", "")).strip().upper())
    body["outcome"] = m.group(0) if m else ""
    r = send_crm(body)
    if r.get("saved"):
        r["next"] = "บันทึกแล้ว ถ้าพูดคำลาไปแล้วห้ามพูดซ้ำ ให้เรียก end_call ทันทีโดยไม่พูดอะไร ถ้ายังไม่ได้ลา ให้พูดคำลาสั้น ๆ ครั้งเดียวแล้วเรียก end_call"
    else:
        r["hint"] = "ห้ามลองซ้ำเกิน 1 ครั้ง outcome ต้องเป็นค่าเดียวจาก: INTERESTED, NOT_NOW, NOT_INTERESTED, DO_NOT_CALL, CALLBACK, NO_ANSWER, WRONG_NUMBER"
    return r

@app.post("/tools/book_callback")
def tool_cb(body: dict, x_tool_secret: str = Header(None)):
    auth(x_tool_secret)
    b = {"customer_id": body.get("customer_id"), "outcome": "CALLBACK",
         "product_offered": "OCPS427-D1",
         "callback_time": body.get("callback_time"),
         "notes": body.get("summary", "")[:300]}
      r = send_crm(b)
        if r.get("saved"):
        r["next"] = "นัดเรียบร้อย ยืนยันวันเวลากับลูกค้าสั้น ๆ แล้วลาครั้งเดียว และเรียก end_call ทันที ห้ามรอ ห้ามถามเพิ่ม"
    return r

@app.post("/webhook/post-call")
async def post_call(req: Request):
    data = await req.json()
    d = data.get("data", {})
    conv = d.get("conversation_id", "unknown")
    (AUDIT / f"{conv}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    dv = (d.get("conversation_initiation_client_data") or {}).get("dynamic_variables") or {}
    cid = dv.get("customer_id")
    if cid and time.time() - LOGGED.get(cid, 0) > 600:
        spoke = any(t.get("role") == "user" and t.get("message") for t in d.get("transcript", []))
        summary = ((d.get("analysis") or {}).get("transcript_summary") or "").strip()
        note = f"auto[{conv}]: ลูกค้าวางสายก่อนจบ. {summary}"
        send_crm({"customer_id": cid,
                  "outcome": "NOT_NOW" if spoke else "NO_ANSWER",
                  "product_offered": "OCPS427-D1",
                  "notes": note[:300]})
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

def build_vars(cid, c):
    return {"customer_id": cid, "first_name": c["first_name_th"],
            "trade": c["trade"], "last_product": c["last_product"],
            "consent": c["call_consent"], "has_20v_battery": c["has_20v_battery"]}

@app.get("/customers")
def customers():
    return [{"id": k, "name": v["first_name_th"], "consent": v["call_consent"],
             "last": v["last_product"], "trade": v["trade"]} for k, v in CUSTOMERS.items()]

@app.get("/vars/{cid}")
def vars_(cid: str):
    r = precheck(cid)
    if not r["ok"]:
        return r
    return {"ok": True, "needs_permission": r["needs_permission"],
            "vars": build_vars(cid, r["customer"])}

@app.get("/results")
def results():
    try:
        return httpx.get(f"{CRM}/calls", timeout=3).json()[-10:][::-1]
    except Exception:
        return []

@app.get("/", response_class=HTMLResponse)
def console():
    page = Path("app/console.html").read_text(encoding="utf-8")
    return page.replace("__AGENT_ID__", AGENT_ID)