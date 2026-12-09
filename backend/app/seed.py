"""Seed data: platforms, categories, compare catalogue (incl. the brief's 5 sample
products with their exact Blinkit/Zepto prices), 2 approved vendors + 1 pending,
and 6 marketplace products. Idempotent — safe to run twice.

Demo logins (passwords in README, never in code comments beyond this seed):
  admin@bpower.demo / Admin@1234  (admin)
  vendor1@bpower.demo / Vendor@1234 (approved, FreshKart)
  vendor2@bpower.demo / Vendor@1234 (approved, DailyNeeds)
  customer@bpower.demo / Customer@1234
"""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from . import models
from .security import hash_password

NOW = datetime.now(timezone.utc)

# (name, brand, unit, category, image-emoji, {platform: (price, mrp, in_stock, eta)})
COMPARE_PRODUCTS = [
    ("Amul Milk 500ml", "Amul", "500ml", "Dairy", "🥛",
     {"Blinkit": (34, 36, True, 12), "Zepto": (32, 34, True, 10),
      "Swiggy Instamart": (33, 36, True, 15), "BigBasket": (35, 36, True, 45),
      "JioMart": (33, 36, True, 60)}),
    ("Tata Salt 1kg", "Tata", "1kg", "Grocery", "🧂",
     {"Blinkit": (28, 30, True, 12), "Zepto": (26, 30, True, 10),
      "Swiggy Instamart": (27, 30, True, 15), "BigBasket": (28, 30, True, 45),
      "JioMart": (26, 30, True, 60)}),
    ("Aashirvaad Atta 5kg", "Aashirvaad", "5kg", "Grocery", "🌾",
     {"Blinkit": (265, 285, True, 12), "Zepto": (259, 285, True, 10),
      "Swiggy Instamart": (262, 285, True, 15), "BigBasket": (269, 285, False, 45),
      "JioMart": (258, 285, True, 60)}),
    ("Fortune Oil 1L", "Fortune", "1L", "Grocery", "🫗",
     {"Blinkit": (145, 160, True, 12), "Zepto": (149, 160, True, 10),
      "Swiggy Instamart": (147, 160, True, 15), "BigBasket": (142, 160, True, 45),
      "JioMart": (150, 160, True, 60)}),
    ("Maggi 70g", "Maggi", "70g", "Grocery", "🍜",
     {"Blinkit": (14, 15, True, 12), "Zepto": (15, 15, True, 10),
      "Swiggy Instamart": (14, 15, True, 15), "BigBasket": (13, 15, True, 45),
      "JioMart": (14, 15, True, 60)}),
    ("Amul Butter 100g", "Amul", "100g", "Dairy", "🧈",
     {"Blinkit": (58, 62, True, 12), "Zepto": (56, 62, True, 10),
      "Swiggy Instamart": (57, 62, True, 15), "BigBasket": (60, 62, True, 45),
      "JioMart": (55, 62, True, 60)}),
    ("Tata Tea Gold 250g", "Tata", "250g", "Grocery", "🍵",
     {"Blinkit": (145, 155, True, 12), "Zepto": (142, 155, True, 10),
      "Swiggy Instamart": (148, 155, True, 15), "BigBasket": (140, 155, True, 45),
      "JioMart": (143, 155, True, 60)}),
    ("Parle-G Biscuits 200g", "Parle", "200g", "Snacks", "🍪",
     {"Blinkit": (25, 28, True, 12), "Zepto": (24, 28, True, 10),
      "Swiggy Instamart": (25, 28, True, 15), "BigBasket": (26, 28, True, 45),
      "JioMart": (23, 28, True, 60)}),
    ("Colgate Toothpaste 150g", "Colgate", "150g", "Personal Care", "🪥",
     {"Blinkit": (98, 110, True, 12), "Zepto": (95, 110, True, 10),
      "Swiggy Instamart": (99, 110, True, 15), "BigBasket": (92, 110, True, 45),
      "JioMart": (96, 110, True, 60)}),
    ("Ariel Detergent 1kg", "Ariel", "1kg", "Home Care", "🧺",
     {"Blinkit": (125, 140, True, 12), "Zepto": (129, 140, True, 10),
      "Swiggy Instamart": (122, 140, True, 15), "BigBasket": (128, 140, True, 45),
      "JioMart": (120, 140, True, 60)}),
    ("Banana Robusta 1kg", "Fresh", "1kg", "Fruits & Vegetables", "🍌",
     {"Blinkit": (45, 50, True, 12), "Zepto": (42, 50, True, 10),
      "Swiggy Instamart": (44, 50, True, 15), "BigBasket": (48, 50, True, 45),
      "JioMart": (46, 50, True, 60)}),
    ("Brown Bread 400g", "Britannia", "400g", "Bakery", "🍞",
     {"Blinkit": (55, 60, True, 12), "Zepto": (52, 60, True, 10),
      "Swiggy Instamart": (54, 60, True, 15), "BigBasket": (58, 60, False, 45),
      "JioMart": (53, 60, True, 60)}),
    ("Onion 1kg", "Fresh", "1kg", "Fruits & Vegetables", "🧅",
     {"Blinkit": (38, 45, True, 12), "Zepto": (35, 45, True, 10),
      "Swiggy Instamart": (37, 45, True, 15), "BigBasket": (40, 45, True, 45),
      "JioMart": (36, 45, True, 60)}),
    ("Coca-Cola 750ml", "Coca-Cola", "750ml", "Beverages", "🥤",
     {"Blinkit": (40, 45, True, 12), "Zepto": (38, 45, True, 10),
      "Swiggy Instamart": (40, 45, True, 15), "BigBasket": (42, 45, True, 45),
      "JioMart": (39, 45, True, 60)}),
]

PLATFORMS = [
    ("Blinkit", Decimal("25"), 12),
    ("Zepto", Decimal("0"), 10),
    ("Swiggy Instamart", Decimal("29"), 15),
    ("BigBasket", Decimal("0"), 45),
    ("JioMart", Decimal("0"), 60),
]

CATEGORIES = ["Grocery", "Dairy", "Fruits & Vegetables", "Snacks", "Beverages",
              "Personal Care", "Home Care", "Bakery"]

# Marketplace products: (name, brand, unit, category, emoji, price, mrp, stock, vendor_idx)
MARKET_PRODUCTS = [
    ("Farm Fresh Eggs (12 pc)", "FreshKart", "12 pc", "Dairy", "🥚", 78, 90, 60, 0),
    ("Organic Honey 500g", "FreshKart", "500g", "Grocery", "🍯", 349, 399, 25, 0),
    ("Basmati Rice 5kg", "FreshKart", "5kg", "Grocery", "🍚", 549, 620, 40, 0),
    ("Handmade Soap Pack (3 pc)", "DailyNeeds", "3 pc", "Personal Care", "🧼", 149, 180, 80, 1),
    ("Almonds 500g", "DailyNeeds", "500g", "Snacks", "🌰", 499, 560, 30, 1),
    ("Cold-Pressed Coconut Oil 1L", "DailyNeeds", "1L", "Grocery", "🥥", 329, 380, 20, 1),
]


def seed(db: Session) -> dict:
    counts = {}
    # platforms
    plats = {}
    for name, fee, eta in PLATFORMS:
        p = db.query(models.Platform).filter_by(name=name).first()
        if not p:
            p = models.Platform(name=name, delivery_fee=fee, avg_delivery_min=eta)
            db.add(p); db.flush()
        plats[name] = p
    # categories
    cats = {}
    for name in CATEGORIES:
        c = db.query(models.Category).filter_by(name=name).first()
        if not c:
            c = models.Category(name=name, slug=name.lower().replace(" & ", "-").replace(" ", "-"))
            db.add(c); db.flush()
        cats[name] = c
    # compare catalogue (vendor_id NULL)
    for name, brand, unit, cat, emoji, prices in COMPARE_PRODUCTS:
        prod = db.query(models.Product).filter_by(name=name, vendor_id=None).first()
        if not prod:
            prod = models.Product(name=name, brand=brand, unit=unit, category_id=cats[cat].id,
                                  image_url=emoji, description=f"{brand} {name} — compare prices across quick-commerce platforms.")
            db.add(prod); db.flush()
        for plat_name, (price, mrp, in_stock, eta) in prices.items():
            row = db.query(models.ProductPrice).filter_by(
                product_id=prod.id, platform_id=plats[plat_name].id).first()
            disc = round((mrp - price) / mrp * 100, 2) if mrp else 0
            if not row:
                db.add(models.ProductPrice(product_id=prod.id, platform_id=plats[plat_name].id,
                                           price=Decimal(price), mrp=Decimal(mrp),
                                           discount_pct=Decimal(str(disc)), in_stock=in_stock,
                                           delivery_eta_min=eta, fetched_at=NOW))
            elif row.source == "live":
                # Never clobber a verified live observation with seed data —
                # see app/extraction/live_prices_2026_12_09.py.
                pass
            else:
                row.price, row.mrp, row.in_stock, row.delivery_eta_min = (
                    Decimal(price), Decimal(mrp), in_stock, eta)
                row.discount_pct = Decimal(str(disc)); row.fetched_at = NOW
    counts["compare_products"] = len(COMPARE_PRODUCTS)
    # users
    def user(email, name, password, role):
        u = db.query(models.User).filter_by(email=email).first()
        if not u:
            u = models.User(name=name, email=email, password_hash=hash_password(password), role=role)
            db.add(u); db.flush()
        return u

    admin = user("admin@bpower.demo", "B-Power Admin", "Admin@1234", models.ROLE_ADMIN)
    v1u = user("vendor1@bpower.demo", "Ravi Fresh", "Vendor@1234", models.ROLE_VENDOR)
    v2u = user("vendor2@bpower.demo", "Meera Daily", "Vendor@1234", models.ROLE_VENDOR)
    user("customer@bpower.demo", "Demo Customer", "Customer@1234", models.ROLE_CUSTOMER)
    user("vendor3@bpower.demo", "Pending Seller", "Vendor@1234", models.ROLE_VENDOR)
    # vendors
    def vendor(u, store, desc, status):
        v = db.query(models.Vendor).filter_by(user_id=u.id).first()
        if not v:
            v = models.Vendor(user_id=u.id, store_name=store, description=desc, status=status)
            db.add(v); db.flush()
        return v

    v1 = vendor(v1u, "FreshKart", "Farm-fresh dairy, eggs and staples, delivered same day.", models.VENDOR_APPROVED)
    v2 = vendor(v2u, "DailyNeeds", "Everyday essentials: dry fruits, oils and personal care.", models.VENDOR_APPROVED)
    vendor(db.query(models.User).filter_by(email="vendor3@bpower.demo").first(),
           "Pending Store", "Awaiting admin approval.", models.VENDOR_PENDING)
    # marketplace products
    vendors = [v1, v2]
    mp_plat = db.query(models.Platform).filter_by(name="Marketplace").first()
    if not mp_plat:
        mp_plat = models.Platform(name="Marketplace", delivery_fee=Decimal("0"), avg_delivery_min=30)
        db.add(mp_plat); db.flush()
    for name, brand, unit, cat, emoji, price, mrp, stock, vi in MARKET_PRODUCTS:
        prod = db.query(models.Product).filter_by(name=name).first()
        if not prod:
            prod = models.Product(name=name, brand=brand, unit=unit, category_id=cats[cat].id,
                                  vendor_id=vendors[vi].id, image_url=emoji,
                                  description=f"{brand} {name} — sold by {vendors[vi].store_name}.")
            db.add(prod); db.flush()
            db.add(models.Inventory(product_id=prod.id, stock_qty=stock, low_stock_at=5))
            disc = round((mrp - price) / mrp * 100, 2)
            db.add(models.ProductPrice(product_id=prod.id, platform_id=mp_plat.id,
                                       price=Decimal(price), mrp=Decimal(mrp),
                                       discount_pct=Decimal(str(disc)), in_stock=True,
                                       delivery_eta_min=30, fetched_at=NOW))
    counts["market_products"] = len(MARKET_PRODUCTS)
    counts["vendors"] = 3
    db.commit()
    return counts
