"""Marketplace shop (customer-facing): categories, product listing with
search/category/vendor/price filters + sort, product detail."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from .. import config, models

router = APIRouter(prefix="/api/shop", tags=["shop"])


def _shop_price(prod: models.Product):
    """Marketplace price = lowest in-stock compare price if present, else the
    vendor's own listed price stored on the first price row; falls back to the
    vendor price recorded at creation (kept in description-free field below)."""
    return getattr(prod, "_list_price", None)


def serialise_shop(prod: models.Product):
    # Marketplace products carry their selling price in a ProductPrice row on a
    # pseudo-platform "Marketplace" — created by vendor product endpoints.
    mp = next((pp for pp in prod.prices if pp.platform.name == "Marketplace"), None)
    price = mp.price if mp else Decimal("0")
    mrp = mp.mrp if mp else None
    stock = prod.inventory.stock_qty if prod.inventory else 0
    return {"id": prod.id, "name": prod.name, "brand": prod.brand, "unit": prod.unit,
            "description": prod.description, "image_url": prod.image_url,
            "category": prod.category.name if prod.category else None,
            "vendor": prod.vendor.store_name if prod.vendor else None,
            "vendor_id": prod.vendor_id, "price": price, "mrp": mrp,
            "stock_qty": stock, "in_stock": stock > 0}


@router.get("/categories")
def categories(db: Session = Depends(config.get_db)):
    return [{"id": c.id, "name": c.name, "slug": c.slug, "description": c.description}
            for c in db.query(models.Category).order_by(models.Category.name).all()]


@router.get("/products")
def products(search: str = "", category: str = "", vendor: str = "",
             min_price: float = 0, max_price: float = 0,
             sort: str = Query("relevance", pattern="^(relevance|price_asc|price_desc|name)$"),
             db: Session = Depends(config.get_db)):
    q = (db.query(models.Product).options(joinedload(models.Product.prices)
         .joinedload(models.ProductPrice.platform),
         joinedload(models.Product.category), joinedload(models.Product.vendor),
         joinedload(models.Product.inventory))
         .filter(models.Product.vendor_id.isnot(None), models.Product.is_active.is_(True)))
    if search:
        q = q.filter(models.Product.name.ilike(f"%{search}%"))
    if category:
        q = q.join(models.Category).filter(models.Category.name == category)
    if vendor:
        q = q.join(models.Vendor).filter(models.Vendor.store_name == vendor)
    out = [serialise_shop(p) for p in q.all()]
    if min_price:
        out = [p for p in out if p["price"] >= min_price]
    if max_price:
        out = [p for p in out if p["price"] <= max_price]
    if sort == "price_asc":
        out.sort(key=lambda p: p["price"])
    elif sort == "price_desc":
        out.sort(key=lambda p: p["price"], reverse=True)
    elif sort == "name":
        out.sort(key=lambda p: p["name"])
    return {"count": len(out), "results": out}


@router.get("/products/{product_id}")
def product_detail(product_id: int, db: Session = Depends(config.get_db)):
    prod = (db.query(models.Product).options(joinedload(models.Product.prices)
            .joinedload(models.ProductPrice.platform),
            joinedload(models.Product.category), joinedload(models.Product.vendor),
            joinedload(models.Product.inventory)).get(product_id))
    if not prod or prod.vendor_id is None:
        raise HTTPException(404, "Product not found")
    return serialise_shop(prod)
