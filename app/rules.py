import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CAMPAIGN = "OCPS427-D1"
OUTCOMES = {"INTERESTED", "NOT_NOW", "NOT_INTERESTED", "DO_NOT_CALL",
            "CALLBACK", "NO_ANSWER", "WRONG_NUMBER"}

def _load(name, key):
    with open(DATA / name, encoding="utf-8-sig") as f:
        return {r[key]: r for r in csv.DictReader(f)}

CUSTOMERS = _load("ssw_customers_synthetic.csv", "customer_id")
PRICES = _load("ssw_price_list_synthetic.csv", "product_code")

def precheck(cid):
    """ตัดสินก่อนโทร: โทรได้ไหม ต้องขออนุญาตก่อนเสนอขายไหม"""
    c = CUSTOMERS.get(cid)
    if not c:
        return {"ok": False, "reason": "unknown_customer"}
    if c["call_consent"] == "no":
        return {"ok": False, "reason": "no_consent"}
    if c["last_product_code"] == CAMPAIGN:
        return {"ok": False, "reason": "already_owns_product"}
    return {"ok": True, "customer": c,
            "needs_permission": c["call_consent"] == "unknown"}

def get_price(code):
    """ราคาจากไฟล์เท่านั้น ไม่มีคืน None"""
    p = PRICES.get(code)
    if not p or p["status"] != "ACTIVE":
        return None
    return int(float(p["price_thb"]))

def validate_outcome(b):
    """ตรวจก่อนส่ง CRM คืนรายการปัญหา (ว่าง = ผ่าน)"""
    errs = []
    pc = precheck(b.get("customer_id"))
    if not pc["ok"] and pc["reason"] != "already_owns_product":
        errs.append(pc["reason"])
    if b.get("outcome") not in OUTCOMES:
        errs.append("bad_outcome")
    price = get_price(b.get("product_offered"))
    if price is None:
        errs.append("unknown_product")
    q = b.get("quoted_price_thb")
    if q not in (None, "") and price is not None and float(q) != price:
        errs.append("price_not_in_price_list")
    if b.get("outcome") == "CALLBACK" and not b.get("callback_time"):
        errs.append("missing_callback_time")
    if len(str(b.get("notes", ""))) > 300:
        errs.append("notes_too_long")
    return errs