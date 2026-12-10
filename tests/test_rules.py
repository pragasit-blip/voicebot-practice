from app.rules import precheck, get_price, validate_outcome

def ok(**kw):
    b = {"customer_id": "C001", "outcome": "INTERESTED",
         "product_offered": "OCPS427-D1"}
    b.update(kw)
    return b

def test_consent_no_blocked():
    assert precheck("C008") == {"ok": False, "reason": "no_consent"}

def test_owner_not_called():
    assert precheck("C024")["reason"] == "already_owns_product"

def test_unknown_consent_needs_permission():
    assert precheck("C005")["needs_permission"] is True

def test_normal_customer():
    r = precheck("C001")
    assert r["ok"] and not r["needs_permission"]

def test_prices_from_file():
    assert get_price("OCPS427-D1") == 3070
    assert get_price("OCB-204") == 1160
    assert get_price("FAKE") is None

def test_valid_outcome():
    assert validate_outcome(ok(quoted_price_thb=3070)) == []

def test_wrong_price():
    assert "price_not_in_price_list" in validate_outcome(ok(quoted_price_thb=2990))

def test_callback_needs_time():
    assert "missing_callback_time" in validate_outcome(ok(outcome="CALLBACK"))

def test_no_consent_cannot_log():
    assert "no_consent" in validate_outcome(ok(customer_id="C008"))