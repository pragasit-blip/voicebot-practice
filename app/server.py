import json, os, time
from pathlib import Path
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from app.rules import precheck, get_price, validate_outcome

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