"""Concurrency check: 10 parallel checkouts for the last 1 unit of a product.
Expect exactly 1 success (201) and 9 conflicts (409), stock ends at 0."""
import concurrent.futures

import httpx

BASE = "http://127.0.0.1:8000"

s = httpx.Client(base_url=BASE, trust_env=False)
tok = s.post("/api/auth/login", json={"email": "vendor1@bpower.demo", "password": "Vendor@1234"}).json()["access_token"]
prods = s.get("/api/vendors/products", headers={"Authorization": f"Bearer {tok}"}).json()
eggs = next(p for p in prods if "Eggs" in p["name"])
pid = eggs["id"]
r = s.put(f"/api/vendors/products/{pid}",
          json={"name": eggs["name"], "brand": eggs["brand"], "unit": eggs["unit"],
                "price": 78, "mrp": 90, "stock_qty": 1},
          headers={"Authorization": f"Bearer {tok}"})
assert r.status_code == 200, r.text
ctok = s.post("/api/auth/login", json={"email": "customer@bpower.demo", "password": "Customer@1234"}).json()["access_token"]


def buy(_):
    c = httpx.Client(base_url=BASE, trust_env=False)
    return c.post("/api/orders/checkout",
                  json={"items": [{"product_id": pid, "qty": 1}],
                        "address": "KIET, Ghaziabad", "payment_method": "cod"},
                  headers={"Authorization": f"Bearer {ctok}"}).status_code


with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    codes = list(ex.map(buy, range(10)))
print("codes:", codes)
print("successes:", codes.count(201), "| conflicts:", codes.count(409))
after = next(p for p in s.get("/api/shop/products").json()["results"] if p["id"] == pid)
print("stock now:", after["stock_qty"], "| in_stock:", after["in_stock"])
assert codes.count(201) == 1 and codes.count(409) == 9 and after["stock_qty"] == 0
print("CONCURRENCY OK: no oversell")
