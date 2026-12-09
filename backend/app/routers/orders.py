"""Checkout + order history. Checkout is one atomic transaction:
stock is checked AND decremented inside it, so two concurrent checkouts for the
last unit cannot both succeed. One order + one payment + one vendor sub-order
per vendor + commission rows (bonus)."""
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from .. import config, models, schemas
from ..security import get_current_user

router = APIRouter(prefix="/api/orders", tags=["orders"])


def _order_out(order: models.Order, db: Session):
    items = [{"product_id": i.product_id, "product_name": i.product.name if i.product else "?",
              "vendor_id": i.vendor_id, "qty": i.qty, "unit_price": i.unit_price,
              "line_total": i.line_total} for i in order.items]
    subs = [{"id": vo.id, "vendor_id": vo.vendor_id,
             "vendor": vo.vendor.store_name if vo.vendor else "?",
             "subtotal": vo.subtotal, "status": vo.status} for vo in order.vendor_orders]
    return {"id": order.id, "total_amount": order.total_amount, "status": order.status,
            "payment_method": order.payment_method, "address": order.address,
            "created_at": order.created_at, "items": items, "vendor_orders": subs,
            "payment": {"method": order.payment.method, "status": order.payment.status,
                        "txn_ref": order.payment.txn_ref} if order.payment else None}


@router.post("/checkout", status_code=201)
def checkout(data: schemas.CheckoutIn, db: Session = Depends(config.get_db),
             user: models.User = Depends(get_current_user)):
    # Load + validate everything before writing anything.
    lines = []
    for item in data.items:
        prod = (db.query(models.Product).options(joinedload(models.Product.inventory))
                .filter(models.Product.id == item.product_id,
                        models.Product.vendor_id.isnot(None),
                        models.Product.is_active.is_(True)).first())
        if not prod:
            raise HTTPException(404, f"Product {item.product_id} not available for sale")
        stock = prod.inventory.stock_qty if prod.inventory else 0
        if stock < item.qty:
            raise HTTPException(409, f"Insufficient stock for {prod.name}: only {stock} left")
        mp = next((pp for pp in prod.prices if pp.platform.name == "Marketplace"), None)
        price = mp.price if mp else Decimal("0")
        lines.append((prod, item.qty, price))
    total = sum(price * qty for _, qty, price in lines)
    # Group by vendor -> sub-orders (order splitting, bonus).
    by_vendor: dict[int, list] = {}
    for prod, qty, price in lines:
        by_vendor.setdefault(prod.vendor_id, []).append((prod, qty, price))
    order = models.Order(user_id=user.id, total_amount=total, status=models.ORDER_PLACED,
                         payment_method=data.payment_method, address=data.address)
    db.add(order); db.flush()
    for vendor_id, vlines in by_vendor.items():
        subtotal = sum(price * qty for _, qty, price in vlines)
        vo = models.VendorOrder(order_id=order.id, vendor_id=vendor_id, subtotal=subtotal)
        db.add(vo); db.flush()
        vendor = db.get(models.Vendor, vendor_id)
        rate = vendor.commission_rate if vendor else Decimal("0.10")
        db.add(models.Commission(vendor_order_id=vo.id, vendor_id=vendor_id, rate=rate,
                                 amount=(subtotal * rate).quantize(Decimal("0.01"))))
        for prod, qty, price in vlines:
            db.add(models.OrderItem(order_id=order.id, product_id=prod.id, vendor_id=vendor_id,
                                    qty=qty, unit_price=price, line_total=price * qty))
            # Atomic conditional decrement: one UPDATE ... WHERE stock >= qty,
            # so two concurrent checkouts for the last unit cannot both
            # succeed. The read-then-check above is only the fast path — the
            # row-level check here is the enforcement (the old
            # `stock_qty -= qty` was a lost update: both readers saw 1, both
            # wrote 0, both orders succeeded).
            updated = (db.query(models.Inventory)
                         .filter(models.Inventory.product_id == prod.id,
                                 models.Inventory.stock_qty >= qty)
                         .update({models.Inventory.stock_qty:
                                  models.Inventory.stock_qty - qty},
                                 synchronize_session=False))
            if updated == 0:
                raise HTTPException(409, f"Insufficient stock for {prod.name}: only 0 left")
    txn = f"BP{order.id:06d}{int(datetime.now(timezone.utc).timestamp()) % 10000}"
    db.add(models.Payment(order_id=order.id, method=data.payment_method, amount=total,
                          status="paid" if data.payment_method in ("upi", "card") else "pending",
                          txn_ref=txn))
    db.commit(); db.refresh(order)
    return _order_out(order, db)


@router.get("/mine")
def my_orders(db: Session = Depends(config.get_db), user: models.User = Depends(get_current_user)):
    orders = (db.query(models.Order).options(joinedload(models.Order.items)
             .joinedload(models.OrderItem.product),
             joinedload(models.Order.vendor_orders).joinedload(models.VendorOrder.vendor),
             joinedload(models.Order.payment))
             .filter(models.Order.user_id == user.id).order_by(models.Order.created_at.desc()).all())
    return [_order_out(o, db) for o in orders]


@router.get("/{order_id}")
def order_detail(order_id: int, db: Session = Depends(config.get_db),
                 user: models.User = Depends(get_current_user)):
    order = db.query(models.Order).options(joinedload(models.Order.items)
                                           .joinedload(models.OrderItem.product),
                                           joinedload(models.Order.vendor_orders)
                                           .joinedload(models.VendorOrder.vendor),
                                           joinedload(models.Order.payment)).get(order_id)
    if not order or (order.user_id != user.id and user.role != "admin"):
        raise HTTPException(404, "Order not found")
    return _order_out(order, db)
