"""Task 1 — price comparison: search, per-platform prices, lowest highlight,
last-updated timestamp, filter + sort. Prices are a mix of verified live rows
(read 9 Dec 2026 — see app/extraction/live_prices_2026_12_09.py) and seed/mock
rows; every row is labelled. The extraction pipeline that would refresh them
live is in app/extraction/."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from .. import config, models

router = APIRouter(prefix="/api/compare", tags=["compare"])


def _serialise(prod: models.Product):
    prices = []
    for pp in prod.prices:
        prices.append({"platform": pp.platform.name, "price": pp.price, "mrp": pp.mrp,
                       "discount_pct": pp.discount_pct, "in_stock": pp.in_stock,
                       "delivery_eta_min": pp.delivery_eta_min, "fetched_at": pp.fetched_at,
                       "source": pp.source or "mock", "variant_note": pp.variant_note,
                       "location": pp.location, "comparable": pp.comparable})
    # Lowest price only counts rows that are in stock AND expressed per the
    # canonical unit — a per-pack observation (bananas sold per 3 pcs) must
    # never win a per-kg comparison it did not earn.
    comparable = [p for p in prices if p["in_stock"] and p["comparable"]]
    lowest = min(comparable, key=lambda p: p["price"]) if comparable else None
    return {"id": prod.id, "name": prod.name, "brand": prod.brand, "unit": prod.unit,
            "image_url": prod.image_url, "category": prod.category.name if prod.category else None,
            "prices": prices,
            "lowest_price": lowest["price"] if lowest else None,
            "lowest_platform": lowest["platform"] if lowest else None,
            "last_updated": max((p["fetched_at"] for p in prices), default=None)}


@router.get("/platforms")
def platforms(db: Session = Depends(config.get_db)):
    return [{"id": p.id, "name": p.name, "delivery_fee": p.delivery_fee,
             "avg_delivery_min": p.avg_delivery_min} for p in db.query(models.Platform).all()]


@router.get("/search")
def search(q: str = "", sort: str = Query("relevance", pattern="^(relevance|price_asc|price_desc|discount)$"),
           platform: str = "", in_stock_only: bool = False, category: str = "",
           db: Session = Depends(config.get_db)):
    query = (db.query(models.Product).options(joinedload(models.Product.prices)
             .joinedload(models.ProductPrice.platform),
             joinedload(models.Product.category))
             .filter(models.Product.vendor_id.is_(None), models.Product.is_active.is_(True)))
    if q:
        query = query.filter(models.Product.name.ilike(f"%{q}%"))
    if category:
        query = query.join(models.Category).filter(models.Category.name == category)
    out = [_serialise(p) for p in query.all()]
    if platform:
        out = [p for p in out if any(r["platform"] == platform for r in p["prices"])]
    if in_stock_only:
        out = [p for p in out if any(r["in_stock"] for r in p["prices"])]
    if sort == "price_asc":
        out.sort(key=lambda p: p["lowest_price"] or 10 ** 9)
    elif sort == "price_desc":
        out.sort(key=lambda p: p["lowest_price"] or 0, reverse=True)
    elif sort == "discount":
        out.sort(key=lambda p: max((r["discount_pct"] for r in p["prices"]), default=0), reverse=True)
    live = any(r["source"] == "live" for p in out for r in p["prices"])
    return {"count": len(out), "results": out,
            "data_source": "live + mock" if live else "mock/seed",
            "note": ("67 of 78 price rows are live, read 9 Dec 2026 on Aman's laptop "
                     "(Blinkit 13 + out-of-stock note in Muradnagar 201206; Zepto 14 in "
                     "Ghaziabad 201009 — Zepto does not serve 201206; BigBasket 13 + "
                     "out-of-stock note in 201009; JioMart 11 in 201206; Swiggy Instamart 13 + "
                     "out-of-stock note in 201009, after Aman logged in himself); the remaining rows are seed data. "
                     "Live extraction design: see architecture.md §7.")
            if live else "Prices are seed data. Live extraction design: see architecture.md §7."}


@router.get("/products/{product_id}")
def product_detail(product_id: int, db: Session = Depends(config.get_db)):
    prod = db.query(models.Product).options(joinedload(models.Product.prices)
                                            .joinedload(models.ProductPrice.platform)).get(product_id)
    if not prod or prod.vendor_id is not None:
        from fastapi import HTTPException
        raise HTTPException(404, "Compare product not found")
    return _serialise(prod)
