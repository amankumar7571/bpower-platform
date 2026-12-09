"""Admin APIs: vendor approvals, product/category management, all orders,
commission + settlement report. Admin only."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from .. import config, models, schemas
from ..security import require_role

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_role("admin")


@router.get("/vendors")
def vendors(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    out = []
    for v in db.query(models.Vendor).options(joinedload(models.Vendor.user)).all():
        n_orders = db.query(models.VendorOrder).filter_by(vendor_id=v.id).count()
        out.append({"id": v.id, "store_name": v.store_name, "description": v.description,
                    "commission_rate": v.commission_rate, "status": v.status,
                    "owner_name": v.user.name if v.user else "?",
                    "owner_email": v.user.email if v.user else "?", "orders": n_orders})
    return out


@router.put("/vendors/{vendor_id}/approve")
def approve(vendor_id: int, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    v = db.get(models.Vendor, vendor_id)
    if not v:
        raise HTTPException(404, "Vendor not found")
    v.status = models.VENDOR_APPROVED; db.commit()
    return {"id": v.id, "store_name": v.store_name, "status": v.status}


@router.put("/vendors/{vendor_id}/reject")
def reject(vendor_id: int, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    v = db.get(models.Vendor, vendor_id)
    if not v:
        raise HTTPException(404, "Vendor not found")
    v.status = models.VENDOR_REJECTED; db.commit()
    return {"id": v.id, "store_name": v.store_name, "status": v.status}


@router.get("/products")
def products(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    from .shop import serialise_shop
    prods = (db.query(models.Product).options(joinedload(models.Product.prices)
             .joinedload(models.ProductPrice.platform),
             joinedload(models.Product.category), joinedload(models.Product.vendor),
             joinedload(models.Product.inventory)).all())
    return [serialise_shop(p) for p in prods]


@router.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    prod = db.get(models.Product, product_id)
    if not prod:
        raise HTTPException(404, "Product not found")
    prod.is_active = False; db.commit()
    return {"id": prod.id, "active": False}


@router.post("/categories", status_code=201)
def create_category(data: schemas.CategoryIn, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    slug = data.name.lower().replace(" & ", "-").replace(" ", "-")
    if db.query(models.Category).filter_by(slug=slug).first():
        raise HTTPException(409, "Category already exists")
    c = models.Category(name=data.name, slug=slug, description=data.description)
    db.add(c); db.commit(); db.refresh(c)
    return {"id": c.id, "name": c.name, "slug": c.slug}


@router.delete("/categories/{category_id}")
def delete_category(category_id: int, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    c = db.get(models.Category, category_id)
    if not c:
        raise HTTPException(404, "Category not found")
    if db.query(models.Product).filter_by(category_id=c.id).first():
        raise HTTPException(409, "Category still has products")
    db.delete(c); db.commit()
    return {"deleted": True}


@router.get("/orders")
def orders(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    from .orders import _order_out
    os_ = (db.query(models.Order).options(joinedload(models.Order.items)
           .joinedload(models.OrderItem.product),
           joinedload(models.Order.vendor_orders).joinedload(models.VendorOrder.vendor),
           joinedload(models.Order.payment)).order_by(models.Order.created_at.desc()).all())
    return [_order_out(o, db) for o in os_]


@router.get("/commissions")
def commissions(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    out = []
    for c in (db.query(models.Commission).options(joinedload(models.Commission.vendor))
              .order_by(models.Commission.created_at.desc()).all()):
        vo = c.vendor_order
        out.append({"id": c.id, "vendor": c.vendor.store_name if c.vendor else "?",
                    "order_id": vo.order_id if vo else None,
                    "subtotal": vo.subtotal if vo else None, "rate": c.rate,
                    "amount": c.amount, "status": c.status})
    return out


@router.put("/commissions/{commission_id}/settle")
def settle(commission_id: int, db: Session = Depends(config.get_db), _=Depends(admin_only)):
    c = db.get(models.Commission, commission_id)
    if not c:
        raise HTTPException(404, "Commission not found")
    c.status = "settled"; db.commit()
    return {"id": c.id, "status": c.status}


@router.get("/stats")
def stats(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    from sqlalchemy import func
    return {
        "users": db.query(models.User).count(),
        "vendors": db.query(models.Vendor).count(),
        "vendors_pending": db.query(models.Vendor).filter_by(status=models.VENDOR_PENDING).count(),
        "products": db.query(models.Product).filter(models.Product.vendor_id.isnot(None)).count(),
        "orders": db.query(models.Order).count(),
        "revenue": db.query(func.coalesce(func.sum(models.Order.total_amount), 0)).scalar(),
        "commission_pending": db.query(func.coalesce(func.sum(models.Commission.amount), 0))
                                .filter(models.Commission.status == "pending").scalar(),
    }


@router.get("/extraction-status")
def extraction_status(db: Session = Depends(config.get_db), _=Depends(admin_only)):
    live = db.query(models.ProductPrice).filter_by(source="live").count()
    return {"enabled": config.EXTRACTION_ENABLED,
            "source": "live Playwright extractor" if config.EXTRACTION_ENABLED
                      else (f"verified live snapshot 9 Dec 2026 ({live} rows) + mock/seed data"
                            if live else "mock/seed data"),
            "live_rows": live,
            "schedule": "every 30 min (APScheduler) when enabled",
            "platforms": ["Blinkit", "Zepto", "Swiggy Instamart", "BigBasket", "JioMart"]}
