from fastapi.testclient import TestClient
from app import server

server.SECRET = "test"
c = TestClient(server.app)
H = {"X-Tool-Secret": "test"}

def test_wrong_secret_rejected():
    r = c.post("/tools/get_price", json={"product_code": "OCPS427-D1"},
               headers={"X-Tool-Secret": "wrong"})
    assert r.status_code == 401

def test_price_from_file():
    r = c.post("/tools/get_price", json={"product_code": "OCPS427-D1"}, headers=H)
    assert r.json()["price_thb"] == 3070

def test_unknown_product_no_price():
    r = c.post("/tools/get_price", json={"product_code": "SAW-999"}, headers=H)
    assert r.json()["found"] is False

def test_outcome_normalised_then_blocked_no_consent():
    r = c.post("/tools/log_outcome", headers=H, json={
        "customer_id": "C008", "outcome": "NOT_NOW (ยังไม่สะดวก)",
        "product_offered": "OCPS427-D1"}).json()
    assert r["saved"] is False and r["blocked_by_us"] == ["no_consent"]

def test_fake_discount_price_blocked():
    r = c.post("/tools/log_outcome", headers=H, json={
        "customer_id": "C001", "outcome": "INTERESTED",
        "product_offered": "OCPS427-D1", "quoted_price_thb": 2500}).json()
    assert "price_not_in_price_list" in r["blocked_by_us"]

def test_owner_precheck():
    assert c.get("/precheck/C029").json()["reason"] == "already_owns_product"