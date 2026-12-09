"""Vendor APIs: registration, own products (CRUD + price/inventory),
own (sub-)orders + status updates, settlement view. All gated on an APPROVED
vendor profile — see security.approved_vendor."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from .. import config, models, schemas
from ..security import approved_vendor, get_current_user, require_role

router = APIRouter(prefix="/api/vendors", tags=["vendors"])


def _marketplace_platform(db: Session) -> models.Platform:
    plat = db.query(models.Platform).filter_by(name="Marketplace").first()
    if not plat:
        plat = models.Platform(name="Marketplace", delivery_fee=Decimal("0"), avg_delivery_min=30)
        db.add(plat); db.flush()
    return plat


def _set_price(db: Session, product: models.Product, price: Decimal, mrp):
    plat = _marketplace_platform(db)
    row = db.query(models.ProductPrice).filter_by(product_id=product.id, platform_id=plat.id).first()
    disc = round((mrp - price) / mrp * 100, 2) if mrp and mrp > price else Decimal("0")
    if row:
        row.price, row.mrp, row.discount_pct = price, mrp, Decimal(str(disc))
    else:
        db.add(models.ProductPrice(product_id=product.id, platform_id=plat.id, price=price,
                                   mrp=mrp, discount_pct=Decimal(str(disc)), in_stock=True))


@router.post("/register", status_code=201)
def register_vendor(data: schemas.VendorRegisterIn, db: Session = Depends(config.get_db),
                    user: models.User = Depends(require_role("vendor", "customer"))):
    if db.query(models.Vendor).filter_by(user_id=user.id).first():
        raise HTTPException(409, "Vendor profile already exists")
    if user.role == "customer":
        user.role = "vendor"  # upgrading a customer account to vendor
    v = models.Vendor(user_id=user.id, store_name=data.store_name, description=data.description)
    db.add(v); db.commit(); db.refresh(v)
    return {"id": v.id, "store_name": v.store_name, "status": v.status,
            "note": "Registration is pending admin approval. You can list products after approval."}


@router.get("/mine")
def my_vendor(db: Session = Depends(config.get_db),
              user: models.User = Depends(require_role("vendor"))):
    v = db.query(models.Vendor).filter_by(user_id=user.id).first()
    if not v:
        raise HTTPException(404, "No vendor profile — register first")
    return {"id": v.id, "store_name": v.store_name, "description": v.description,
            "commission_rate": v.commission_rate, "status": v.status}


@router.get("/products")
def my_products(db: Session = Depends(config.get_db),
                user: models.User = Depends(require_role("vendor"))):
    v = db.query(models.Vendor).filter_by(user_id=user.id).first()
    if not v:
        return []
    from .shop import serialise_shop
    prods = (db.query(models.Product).options(joinedload(models.Product.prices)
             .joinedload(models.ProductPrice.platform),
             joinedload(models.Product.category), joinedload(models.Product.inventory))
             .filter(models.Product.vendor_id == v.id).all())
    return [serialise_shop(p) for p in prods]


@router.post("/products", status_code=201)
def create_product(data: schemas.ProductIn, db: Session = Depends(config.get_db),
                   user: models.User = Depends(require_role("vendor"))):
    v = approved_vendor(user, db)
    prod = models.Product(vendor_id=v.id, category_id=data.category_id, name=data.name,
                          brand=data.brand, description=data.description,
                          image_url=data.image_url or "📦", unit=data.unit)
    db.add(prod); db.flush()
    db.add(models.Inventory(product_id=prod.id, stock_qty=data.stock_qty))
    _set_price(db, prod, data.price, data.mrp)
    db.commit(); db.refresh(prod)
    return {"id": prod.id, "name": prod.name, "price": data.price, "stock_qty": data.stock_qty}


@router.put("/products/{product_id}")
def update_product(product_id: int, data: schemas.ProductIn, db: Session = Depends(config.get_db),
                   user: models.User = Depends(require_role("vendor"))):
    v = approved_vendor(user, db)
    prod = db.query(models.Product).filter_by(id=product_id, vendor_id=v.id).first()
    if not prod:
        raise HTTPException(404, "Product not found (or not yours)")
    prod.name, prod.brand, prod.description = data.name, data.brand, data.description
    prod.image_url, prod.unit, prod.category_id = data.image_url or prod.image_url, data.unit, data.category_id
    if prod.inventory:
        prod.inventory.stock_qty = data.stock_qty
    _set_price(db, prod, data.price, data.mrp)
    db.commit()
    return {"id": prod.id, "name": prod.name, "price": data.price, "stock_qty": data.stock_qty}


@router.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(config.get_db),
                   user: models.User = Depends(require_role("vendor"))):
    v = approved_vendor(user, db)
    prod = db.query(models.Product).filter_by(id=product_id, vendor_id=v.id).first()
    if not prod:
        raise HTTPException(404, "Product not found (or not yours)")
    if db.query(models.OrderItem).filter_by(product_id=prod.id).first():
        prod.is_active = False  # soft-delete: past orders keep their history
        db.commit()
        return {"deleted": False, "note": "Product has orders; deactivated instead of deleted"}
    db.delete(prod); db.commit()
    return {"deleted": True}


@router.get("/orders")
def my_orders(db: Session = Depends(config.get_db),
              user: models.User = Depends(require_role("vendor"))):
    v = db.query(models.Vendor).filter_by(user_id=user.id).first()
    if not v:
        return []
    vos = (db.query(models.VendorOrder).options(joinedload(models.VendorOrder.order)
            .joinedload(models.Order.items).joinedload(models.OrderItem.product),
            joinedload(models.VendorOrder.commission))
            .filter(models.VendorOrder.vendor_id == v.id)
            .order_by(models.VendorOrder.created_at.desc()).all())
    out = []
    for vo in vos:
        items = [{"product_name": i.product.name if i.product else "?", "qty": i.qty,
                  "unit_price": i.unit_price, "line_total": i.line_total}
                 for i in vo.order.items if i.vendor_id == v.id]
        out.append({"vendor_order_id": vo.id, "order_id": vo.order_id, "status": vo.status,
                    "subtotal": vo.subtotal, "customer": vo.order.user.name if vo.order.user else "?",
                    "created_at": vo.created_at, "items": items,
                    "commission": {"amount": vo.commission.amount, "rate": vo.commission.rate,
                                   "status": vo.commission.status} if vo.commission else None})
    return out


@router.put("/orders/{vendor_order_id}/status")
def update_order_status(vendor_order_id: int, data: schemas.OrderStatusIn,
                        db: Session = Depends(config.get_db),
                        user: models.User = Depends(require_role("vendor"))):
    v = db.query(models.Vendor).filter_by(user_id=user.id).first()
    vo = db.query(models.VendorOrder).filter_by(id=vendor_order_id, vendor_id=v.id if v else -1).first()
    if not vo:
        raise HTTPException(404, "Sub-order not found (or not yours)")
    vo.status = data.status
    # Derive parent status: all sub-orders delivered -> delivered; any shipped
    # and none pending -> shipped; keep it simple and honest.
    siblings = db.query(models.VendorOrder).filter_by(order_id=vo.order_id).all()
    parent = vo.order
    if all(s.status == models.ORDER_DELIVERED for s in siblings):
        parent.status = models.ORDER_DELIVERED
    elif all(s.status in (models.ORDER_SHIPPED, models.ORDER_DELIVERED) for s in siblings):
        parent.status = models.ORDER_SHIPPED
    elif data.status == models.ORDER_CONFIRMED and parent.status == models.ORDER_PLACED:
        parent.status = models.ORDER_CONFIRMED
    db.commit()
    return {"vendor_order_id": vo.id, "status": vo.status, "parent_order_status": parent.status}


@router.get("/settlements")
def settlements(db: Session = Depends(config.get_db),
                user: models.User = Depends(require_role("vendor"))):
    v = db.query(models.Vendor).filter_by(user_id=user.id).first()
    if not v:
        return {"pending_commission": 0, "settled_commission": 0, "payable": 0}
    comms = db.query(models.Commission).filter_by(vendor_id=v.id).all()
    pending = sum((c.amount for c in comms if c.status == "pending"), Decimal("0"))
    settled = sum((c.amount for c in comms if c.status == "settled"), Decimal("0"))
    subtotal = sum((c.vendor_order.subtotal for c in comms), Decimal("0"))
    return {"pending_commission": pending, "settled_commission": settled,
            "payable": subtotal - pending - settled, "commission_rate": v.commission_rate}
