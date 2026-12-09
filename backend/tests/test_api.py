"""API + matching test suite. Run from backend/:  .venv/bin/python -m pytest tests/ -q
Uses a throwaway SQLite file so the real bpower.db is untouched.
"""
import os
import sys
from decimal import Decimal

import pytest

os.environ["DATABASE_URL"] = "sqlite:///./test_bpower.db"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402
from app.config import engine  # noqa: E402
from app.extraction.matching import extract_pack, match_products  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_bpower.db"):
        os.remove("test_bpower.db")
    models.Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    if os.path.exists("test_bpower.db"):
        os.remove("test_bpower.db")


def login(c, email, password):
    r = c.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- matching unit tests ----------
def test_pack_extraction():
    assert extract_pack("Amul Milk 500ml") == "500ml"
    assert extract_pack("Aashirvaad Atta 5kg") == "5000g"
    assert extract_pack("Fortune Oil 1L") == "1000ml"
    assert extract_pack("Maggi 70g") == "70g"


def test_matching_same_product():
    ok, score = match_products("Amul Milk 500ml", "Amul Toned Milk 500 ml")
    assert ok and score >= 0.8


def test_matching_pack_mismatch_never_matches():
    ok, _ = match_products("Amul Milk 500ml", "Amul Milk 1L")
    assert not ok


def test_matching_different_product():
    ok, _ = match_products("Tata Salt 1kg", "Aashirvaad Atta 5kg")
    assert not ok


# ---------- Task 1: compare ----------
def test_compare_sample_prices_exact(client):
    """The brief's 5 sample products must carry the exact Blinkit/Zepto figures."""
    expected = {"Amul Milk 500ml": (34, 32), "Tata Salt 1kg": (28, 26),
                "Aashirvaad Atta 5kg": (265, 259), "Fortune Oil 1L": (145, 149),
                "Maggi 70g": (14, 15)}
    for name, (b, z) in expected.items():
        r = client.get("/api/compare/search", params={"q": name})
        assert r.status_code == 200
        row = r.json()["results"][0]
        prices = {p["platform"]: float(p["price"]) for p in row["prices"]}
        assert prices["Blinkit"] == b and prices["Zepto"] == z, (name, prices)
        assert row["lowest_price"] == min(prices.values())  # lowest across ALL platforms
        assert row["lowest_platform"] == min(prices, key=prices.get)
        assert row["last_updated"] is not None
        assert all("fetched_at" in p for p in row["prices"])


def test_compare_search_sort_filter(client):
    r = client.get("/api/compare/search", params={"sort": "price_asc"})
    lows = [x["lowest_price"] for x in r.json()["results"]]
    assert lows == sorted(lows)
    r = client.get("/api/compare/search", params={"sort": "price_desc"})
    lows = [x["lowest_price"] for x in r.json()["results"]]
    assert lows == sorted(lows, reverse=True)
    r = client.get("/api/compare/search", params={"platform": "Zepto"})
    assert all(any(p["platform"] == "Zepto" for p in x["prices"]) for x in r.json()["results"])
    r = client.get("/api/compare/search", params={"q": "zzzz-no-such-product"})
    assert r.json()["count"] == 0
    r = client.get("/api/compare/platforms")
    assert {p["name"] for p in r.json()} >= {"Blinkit", "Zepto"}


# ---------- auth + RBAC ----------
def test_register_login_and_role_gates(client):
    r = client.post("/api/auth/register", json={"name": "Test User", "email": "t@t.com",
                                                "password": "secret1", "role": "customer"})
    assert r.status_code == 201
    tok = r.json()["access_token"]
    assert client.get("/api/auth/me", headers=auth(tok)).json()["email"] == "t@t.com"
    # duplicate email -> 409
    assert client.post("/api/auth/register", json={"name": "Test User", "email": "t@t.com",
                                                   "password": "secret1"}).status_code == 409
    # wrong password -> 401; customer cannot hit admin -> 403; anon -> 401
    assert client.post("/api/auth/login", json={"email": "t@t.com",
                                                "password": "wrong"}).status_code == 401
    assert client.get("/api/admin/vendors", headers=auth(tok)).status_code == 403
    assert client.get("/api/admin/vendors").status_code == 401
    # admin can never self-register
    assert client.post("/api/auth/register", json={"name": "X", "email": "x@x.com",
                                                   "password": "secret1", "role": "admin"}).status_code == 422


# ---------- Task 2/3: marketplace ----------
def test_shop_listing_filters(client):
    r = client.get("/api/shop/products")
    assert r.json()["count"] == 6
    assert {x["vendor"] for x in r.json()["results"]} == {"FreshKart", "DailyNeeds"}
    r = client.get("/api/shop/products", params={"category": "Dairy"})
    assert r.json()["count"] >= 1
    r = client.get("/api/shop/products", params={"min_price": 300, "max_price": 400})
    assert all(300 <= float(x["price"]) <= 400 for x in r.json()["results"])
    r = client.get("/api/shop/products", params={"sort": "price_asc"})
    ps = [float(x["price"]) for x in r.json()["results"]]
    assert ps == sorted(ps)


def test_checkout_splits_vendors_and_commission(client):
    tok = login(client, "customer@bpower.demo", "Customer@1234")
    prods = client.get("/api/shop/products").json()["results"]
    by_vendor = {}
    for p in prods:
        by_vendor.setdefault(p["vendor"], p)
    items = [{"product_id": by_vendor["FreshKart"]["id"], "qty": 1},
             {"product_id": by_vendor["DailyNeeds"]["id"], "qty": 2}]
    r = client.post("/api/orders/checkout", json={"items": items, "address": "KIET, Ghaziabad",
                                                  "payment_method": "upi"}, headers=auth(tok))
    assert r.status_code == 201, r.text
    order = r.json()
    assert len(order["vendor_orders"]) == 2, "one sub-order per vendor"
    assert order["payment"]["status"] == "paid" and order["payment"]["txn_ref"]
    # commission rows exist: 10% of each subtotal
    admin = login(client, "admin@bpower.demo", "Admin@1234")
    comms = client.get("/api/admin/commissions", headers=auth(admin)).json()
    mine = [c for c in comms if c["order_id"] == order["id"]]
    assert len(mine) == 2
    for c in mine:
        assert float(c["amount"]) == round(float(c["subtotal"]) * 0.10, 2)
    # order history shows it
    hist = client.get("/api/orders/mine", headers=auth(tok)).json()
    assert any(o["id"] == order["id"] for o in hist)


def test_checkout_insufficient_stock_rejected(client):
    # Coconut Oil has stock 20: buy it all (2 x 10, the per-line max), then 1 more must fail.
    tok = login(client, "customer@bpower.demo", "Customer@1234")
    prod = next(p for p in client.get("/api/shop/products").json()["results"]
                if p["name"] == "Cold-Pressed Coconut Oil 1L")
    for _ in range(2):
        r = client.post("/api/orders/checkout",
                        json={"items": [{"product_id": prod["id"], "qty": 10}],
                              "address": "KIET, Ghaziabad", "payment_method": "cod"},
                        headers=auth(tok))
        assert r.status_code == 201, r.text
    r = client.post("/api/orders/checkout",
                    json={"items": [{"product_id": prod["id"], "qty": 1}],
                          "address": "KIET, Ghaziabad", "payment_method": "cod"},
                    headers=auth(tok))
    assert r.status_code == 409
    # stock is now 0 and the shop reflects it
    after = next(p for p in client.get("/api/shop/products").json()["results"]
                 if p["name"] == "Cold-Pressed Coconut Oil 1L")
    assert after["stock_qty"] == 0 and after["in_stock"] is False


def test_checkout_validation(client):
    tok = login(client, "customer@bpower.demo", "Customer@1234")
    prod = client.get("/api/shop/products").json()["results"][0]
    r = client.post("/api/orders/checkout",
                    json={"items": [{"product_id": prod["id"], "qty": 0}],
                          "address": "x", "payment_method": "bitcoin"}, headers=auth(tok))
    assert r.status_code == 422


def test_vendor_flow_approve_product_order_status(client):
    # new vendor registers (pending) -> cannot add product yet
    r = client.post("/api/auth/register", json={"name": "New Seller", "email": "new@seller.com",
                                                "password": "secret1", "role": "vendor"})
    vtok = r.json()["access_token"]
    r = client.post("/api/vendors/register", json={"store_name": "New Store"}, headers=auth(vtok))
    assert r.status_code == 201 and r.json()["status"] == "pending"
    prod_in = {"name": "Test Pickles 500g", "brand": "New", "unit": "500g",
               "price": 120, "mrp": 150, "stock_qty": 10}
    assert client.post("/api/vendors/products", json=prod_in, headers=auth(vtok)).status_code == 403
    # admin approves -> vendor can add product
    admin = login(client, "admin@bpower.demo", "Admin@1234")
    vendors = client.get("/api/admin/vendors", headers=auth(admin)).json()
    new_v = next(v for v in vendors if v["store_name"] == "New Store")
    assert client.put(f"/api/admin/vendors/{new_v['id']}/approve", headers=auth(admin)).status_code == 200
    r = client.post("/api/vendors/products", json=prod_in, headers=auth(vtok))
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    # customer buys it; vendor sees the sub-order and ships it
    ctok = login(client, "customer@bpower.demo", "Customer@1234")
    r = client.post("/api/orders/checkout", json={"items": [{"product_id": pid, "qty": 1}],
                                                  "address": "KIET, Ghaziabad",
                                                  "payment_method": "cod"}, headers=auth(ctok))
    assert r.status_code == 201
    vo = client.get("/api/vendors/orders", headers=auth(vtok)).json()
    assert len(vo) == 1 and vo[0]["status"] == "placed"
    r = client.put(f"/api/vendors/orders/{vo[0]['vendor_order_id']}/status",
                   json={"status": "shipped"}, headers=auth(vtok))
    assert r.status_code == 200 and r.json()["status"] == "shipped"
    # vendor edits price/stock, then deletes (no — has an order, so soft-deactivate)
    r = client.put(f"/api/vendors/products/{pid}",
                   json={**prod_in, "price": 110, "stock_qty": 9}, headers=auth(vtok))
    assert r.status_code == 200 and float(r.json()["price"]) == 110
    r = client.delete(f"/api/vendors/products/{pid}", headers=auth(vtok))
    assert r.status_code == 200 and r.json()["deleted"] is False  # has orders -> deactivated
    # admin sees the order + can settle its commission
    orders = client.get("/api/admin/orders", headers=auth(admin)).json()
    assert len(orders) >= 1
    comms = client.get("/api/admin/commissions", headers=auth(admin)).json()
    assert client.put(f"/api/admin/commissions/{comms[0]['id']}/settle",
                      headers=auth(admin)).json()["status"] == "settled"


def test_admin_categories_and_stats(client):
    admin = login(client, "admin@bpower.demo", "Admin@1234")
    r = client.post("/api/admin/categories", json={"name": "Test Category X"}, headers=auth(admin))
    assert r.status_code == 201
    stats = client.get("/api/admin/stats", headers=auth(admin)).json()
    assert stats["vendors"] >= 3 and stats["orders"] >= 1 and stats["products"] >= 6
    assert client.get("/api/admin/extraction-status", headers=auth(admin)).json()["enabled"] is False
