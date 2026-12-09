"""Verified live prices — laptop runs, Wed 9 Dec 2026, IST.

ROUND 1 (~10:07–10:18 IST): Aman read these prices himself in his own
Chrome on his home broadband (residential IP, Muradnagar) — the route the VM
datacentre run could not take: Blinkit (Cloudflare 403) and Zepto (AWS WAF
202) both blocked this VM, see LIVE_RUN_2026-12-09.md. No login was used
anywhere; Zepto gave 2 guest searches, then a login wall ("Please login to
continue searching") — products 3–14 on Zepto were NOT read and must not be
guessed.

ROUND 2 (10:30–11:01 IST): same laptop, same read-only discipline, Aman
logged in to Zepto himself this time (his own account, his own Chrome — the
agent never signs in). Swiggy Instamart read 2 of 14 then hit its login wall;
BigBasket read 13 of 14 (milk out of stock); JioMart read 11 of 14 (banana,
bread and onion not sold at 201206); Zepto read products 3–14 after login.
Locations differ per platform — 201206 is NOT served by BigBasket or Zepto,
so those two were read at 201009 Ghaziabad instead; JioMart is the only
platform that fully serves 201206.

ROUND 3 (11:13–11:19 IST): Aman logged into Swiggy Instamart himself
(his own account, his own Chrome — the agent never signs in) and the
remaining 12 products were read: atta, oil, Maggi, butter, tea, Parle-G,
Colgate, Ariel, banana, bread, onion, Coca-Cola. Swiggy does not serve
Muradnagar 201206, so these prices are at Ghaziabad 201009 (224, Bhur
Bharat Nagar, Railway Colony, Madhopura). Amul Butter is sold out on
Swiggy (Chiplets 100g listed at ₹80, marked sold out) — stored as an
out-of-stock note only, never as a live price. Milk and salt were already
live from round 2 and were NOT re-read or touched.

Honesty rules enforced here (and in the API/UI):
- Pack mismatches are never silently re-labelled. Maggi is stored as ₹15 per
  70g DERIVED from the 280g pack (₹60), Parle-G as ₹24 per 200g derived from
  the 250g pack (₹30) — both with a variant_note saying so. Banana is stored
  at the observed ₹38 for 3 pcs with comparable=False, so it never wins a
  per-kg "lowest price" it did not earn. Same treatment in round 2: every
  derived price carries a note stating exactly what it was derived from, and
  non-comparable variants get comparable=False.
- An out-of-stock item with a shown price is an out-of-stock NOTE, not a live
  price: the row keeps its seed price in the DB (the column is NOT NULL) but
  is never displayed as a price while out of stock, and the note says so.
  (Blinkit butter round 1; BigBasket milk round 2.)
- Products not sold at the location, or not reached before a login wall, get
  NO live row at all — their mock rows stay untouched.
- Everything else stays mock/seed. The API and UI label every row live or mock.

How this is stored: this module is DATA + an apply function, deliberately NOT
part of seed.py — the test suite guards the brief's seed figures
(test_compare_sample_prices_exact) and must keep passing on a fresh mock DB.
Run `python -m app.extraction.live_prices_2026_12_09` from backend/ to apply
these rows to DATABASE_URL (default ./bpower.db). Idempotent: re-running only
re-asserts the same rows. seed.py never overwrites a row whose source is
"live", so a later re-seed cannot clobber these observations.
"""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from .. import models

# Round 1: 10:15 IST = 04:45 UTC, mid-run.
FETCHED_AT = datetime(2026, 12, 9, 4, 45, tzinfo=timezone.utc)
# Round 2: 10:45 IST = 05:15 UTC, mid-run.
FETCHED_AT_R2 = datetime(2026, 12, 9, 5, 15, tzinfo=timezone.utc)
# Round 3: 11:16 IST = 05:46 UTC, mid-run.
FETCHED_AT_R3 = datetime(2026, 12, 9, 5, 46, tzinfo=timezone.utc)

BLINKIT_LOCATION = "Muradnagar 201206 (Radhey Shyam Vihar Ph-1)"
ZEPTO_LOCATION = "Ghaziabad, UP (fallback — Zepto does not serve Muradnagar 201206)"

# Round 2 locations (201206 NOT served by BigBasket or Zepto).
SWIGGY_LOCATION = "Ghaziabad 201009 (Bhur Bharat Nagar, Railway Colony, Madhopura)"
BIGBASKET_LOCATION = "Ghaziabad 201009 (BigBasket does not serve 201206)"
JIOMART_LOCATION = "Ghaziabad 201206"
ZEPTO_LOCATION_R2 = "Ghaziabad 201009 (Panchsheel Colony; Zepto does not serve 201206)"

# Round 3 location (Swiggy does not serve Muradnagar 201206).
SWIGGY_LOCATION_R3 = ("Ghaziabad 201009 (224, Bhur Bharat Nagar, Railway Colony, "
                      "Madhopura; Swiggy does not serve 201206)")

# (canonical product name, platform, price, mrp, in_stock, eta_min,
#  comparable, variant_note)
# price = price for the canonical unit; when the platform only sells another
# pack, price is the DERIVED per-canonical-unit price and the note says so.
LIVE_OBSERVATIONS = [
    # --- Blinkit, Muradnagar 201206, delivery 12–13 min ---
    ("Amul Milk 500ml", "Blinkit", 38, None, True, 12, True,
     "Live variant: Amul Gold Full Cream 500ml"),
    ("Tata Salt 1kg", "Blinkit", 34, None, True, 12, True, None),
    ("Aashirvaad Atta 5kg", "Blinkit", 245, 267, True, 12, True,
     "Live variant: Aashirvaad Shudh Chakki Atta 5kg"),
    ("Fortune Oil 1L", "Blinkit", 170, 190, True, 12, True,
     "Live variant: Fortune Soya Health Refined Soyabean Oil 1L — Sunflower 1L not sold (smallest 1.74kg)"),
    ("Maggi 70g", "Blinkit", 15, None, True, 12, True,
     "Live: 280g pack (4×70g) ₹60 — shown as ₹15 per 70g (derived)"),
    ("Tata Tea Gold 250g", "Blinkit", 185, None, True, 12, True, None),
    ("Parle-G Biscuits 200g", "Blinkit", 24, None, True, 12, True,
     "Live: 250g pack ₹30 — shown as ₹24 per 200g (derived); no 200g pack listed"),
    ("Colgate Toothpaste 150g", "Blinkit", 99, 103, True, 12, True,
     "Live variant: Colgate Strong Teeth 150g"),
    ("Ariel Detergent 1kg", "Blinkit", 158, None, True, 12, True,
     "Live variant: Ariel Perfect Wash 1kg"),
    ("Banana Robusta 1kg", "Blinkit", 38, 46, True, 12, False,
     "Live: 3 pcs (~300g) ₹38 — sold per pack, not per kg; not comparable per kg"),
    ("Brown Bread 400g", "Blinkit", 75, None, True, 12, True,
     "Live variant: Britannia Multigrain Bread 400g — no plain Brown Bread listed"),
    ("Onion 1kg", "Blinkit", 63, 80, True, 12, True, None),
    ("Coca-Cola 750ml", "Blinkit", 38, 40, True, 12, True, None),
    # --- Zepto, Ghaziabad fallback (does not serve Muradnagar) ---
    ("Amul Milk 500ml", "Zepto", 38, 38, True, 10, True, None),
    ("Tata Salt 1kg", "Zepto", 32, 34, True, 10, True, None),
]

# Round 2 — laptop run 10:30–11:01 IST, 9 Dec 2026. Only rows that were
# actually read live are listed; anything login-blocked or not sold at the
# location has NO row here and keeps its mock price.
LIVE_OBSERVATIONS_R2 = [
    # --- Swiggy Instamart, Ghaziabad 201009, delivery 9–11 min ---
    # Only 2 of 14 read — login wall after that. Products 3–14 stay mock.
    ("Amul Milk 500ml", "Swiggy Instamart", 38, 38, True, 10, True,
     "Live variant: Amul Gold Full Cream Milk 500ml"),
    ("Tata Salt 1kg", "Swiggy Instamart", 33, 34, True, 10, True, None),
    # --- BigBasket, Ghaziabad 201009, delivery 16 min ---
    ("Tata Salt 1kg", "BigBasket", 32, 32, True, 16, True, None),
    ("Aashirvaad Atta 5kg", "BigBasket", 238, 267, True, 16, True, None),
    ("Fortune Oil 1L", "BigBasket", 196, 240, True, 16, True,
     "Live variant: Fortune Sunlite Refined Sunflower Oil 1L pouch"),
    ("Maggi 70g", "BigBasket", 15, 15, True, 16, True,
     "Live: 70g pack listed ₹15 but 'Not For Sale' — shown as ₹15 per 70g derived from sold 280g pack ₹60"),
    ("Amul Butter 100g", "BigBasket", 66, 66, True, 16, True, None),
    ("Tata Tea Gold 250g", "BigBasket", 185, 185, True, 16, True, None),
    ("Parle-G Biscuits 200g", "BigBasket", 24, 24, True, 16, True,
     "Live: 250g pack ₹30 — shown as ₹24 per 200g (derived); no 200g pack listed"),
    ("Colgate Toothpaste 150g", "BigBasket", 103, 103, True, 16, True,
     "Live variant: Colgate Strong Teeth 150g"),
    ("Ariel Detergent 1kg", "BigBasket", 144, 144, True, 16, True, None),
    ("Banana Robusta 1kg", "BigBasket", 77, 96.25, True, 16, True,
     "Live variant: fresho Banana Robusta, approx 6–8 pcs per kg, sold per kg"),
    ("Brown Bread 400g", "BigBasket", 60, 60, True, 16, True,
     "Live variant: Britannia Brown Bread 400g"),
    ("Onion 1kg", "BigBasket", 62, 78.75, True, 16, True,
     "Live variant: fresho Onion 1kg"),
    ("Coca-Cola 750ml", "BigBasket", 38, 40, True, 16, True, None),
    # --- JioMart, Ghaziabad 201206 (only platform fully serving 201206) ---
    ("Amul Milk 500ml", "JioMart", 38, 40, True, None, True,
     "Live variant: Amul Taaza toned milk 500ml; Gold 500ml not listed"),
    ("Tata Salt 1kg", "JioMart", 32, 34, True, None, True, None),
    ("Aashirvaad Atta 5kg", "JioMart", 320, 384, True, None, True,
     "Live variant: Aashirvaad Select Sharbati Wheat Atta 5kg; standard Shudh Chakki not found"),
    ("Fortune Oil 1L", "JioMart", 248.75, 287.50, True, None, True,
     "Live: Sunlite 800g pack ₹199 (MRP ₹230) — shown as ₹248.75 per 1L (derived); no 1L pack sold"),
    ("Maggi 70g", "JioMart", 15, 15, True, None, True,
     "Live variant: Maggi 2-Minute Noodles 70g (exact pack)"),
    ("Amul Butter 100g", "JioMart", 67, 67.50, True, None, True,
     "Live: 200g tub ₹134 (MRP ₹135) — shown as ₹67 per 100g (derived); 100g plain carton not listed (Garlic & Herbs 100g spread ₹79 / MRP ₹80 also listed)"),
    ("Tata Tea Gold 250g", "JioMart", 175, 185, True, None, True, None),
    ("Parle-G Biscuits 200g", "JioMart", 28, 30, True, None, True,
     "Live variant: Parle-G 200g (exact pack)"),
    ("Colgate Toothpaste 150g", "JioMart", 142, 150, True, None, True,
     "Live variant: Colgate MaxFresh Spicy Fresh Red Gel 150g; single Strong Teeth 150g not listed (Strong Teeth 100g ₹72 / MRP ₹76)"),
    ("Ariel Detergent 1kg", "JioMart", 247.33, 252.67, True, None, True,
     "Live: 1kg + 500g free pack ₹371 (MRP ₹379, 1,500g total) — shown as ₹247.33 per 1kg (derived)"),
    ("Coca-Cola 750ml", "JioMart", 37, 40, True, None, True, None),
    # --- Zepto, Ghaziabad 201009 (Panchsheel Colony), Aman logged in himself ---
    # Products 1–2 already live from round 1; not touched here.
    ("Aashirvaad Atta 5kg", "Zepto", 249, 267, True, None, True, None),
    ("Fortune Oil 1L", "Zepto", 169, 190, True, None, True,
     "Live variant: Fortune Soya Health Refined Soyabean Oil 1L; Sunlite 800g pouch ₹190 / MRP ₹225 also listed, 1L Sunlite not sold"),
    ("Maggi 70g", "Zepto", 14.75, 15, True, None, True,
     "Live: 280g pack ₹59 (MRP ₹60) — shown as ₹14.75 per 70g (derived); no single 70g pack sold"),
    ("Amul Butter 100g", "Zepto", 64, 66, True, None, True,
     "Live variant: Amul Salted Butter 100g"),
    ("Tata Tea Gold 250g", "Zepto", 180, 185, True, None, True, None),
    ("Parle-G Biscuits 200g", "Zepto", 23.20, 24, True, None, True,
     "Live: 250g pack ₹29 (MRP ₹30) — shown as ₹23.20 per 200g (derived); no 200g pack sold"),
    ("Colgate Toothpaste 150g", "Zepto", 124, 144, True, None, True,
     "Live variant: Colgate MaxFresh Red Gel 150g; single Strong Teeth 150g not sold"),
    ("Ariel Detergent 1kg", "Zepto", 137, 158, True, None, True, None),
    ("Banana Robusta 1kg", "Zepto", 32, 75, True, None, False,
     "Live: 3 pcs ₹32 — sold per pack, no 1kg pack; not comparable per kg"),
    ("Brown Bread 400g", "Zepto", 66, 75, True, None, True,
     "Live variant: Britannia Multigrain Bread (No Maida) 400g; no Britannia Brown Bread sold"),
    ("Onion 1kg", "Zepto", 41, 124, True, None, True,
     "Live variant: Onion 900g–1kg"),
    ("Coca-Cola 750ml", "Zepto", 31, 40, True, None, True, None),
]

# Round 3 — laptop run 11:13–11:19 IST, 9 Dec 2026, Aman logged into
# Swiggy Instamart himself. Products 1–2 (milk ₹38, salt ₹33) already live
# from round 2 — NOT re-read, NOT touched here. No delivery ETA was
# reported for this run, so eta is None (not guessed).
LIVE_OBSERVATIONS_R3 = [
    # --- Swiggy Instamart, Ghaziabad 201009, Aman logged in himself ---
    ("Aashirvaad Atta 5kg", "Swiggy Instamart", 238, 267, True, None, True,
     "Live variant: Aashirvaad Shudh Chakki Atta 5kg"),
    ("Fortune Oil 1L", "Swiggy Instamart", 170, 190, True, None, True,
     "Live variant: Fortune Soya Health Refined Soyabean Oil 1L — same variant "
     "as the Blinkit/Zepto canonical listing. Sunlite Refined Sunflower Oil "
     "1 ltr also listed ₹199 / MRP ₹240"),
    ("Maggi 70g", "Swiggy Instamart", 15, None, True, None, True,
     "Live: 280g pack (4×70g) ₹60 — shown as ₹15 per 70g (derived); no single 70g pack listed"),
    ("Tata Tea Gold 250g", "Swiggy Instamart", 185, None, True, None, True, None),
    ("Parle-G Biscuits 200g", "Swiggy Instamart", 24, None, True, None, True,
     "Live: 250g pack ₹30 — shown as ₹24 per 200g (derived); no 200g pack listed"),
    ("Colgate Toothpaste 150g", "Swiggy Instamart", 99, 103, True, None, True,
     "Live variant: Colgate Strong Teeth 150g"),
    ("Ariel Detergent 1kg", "Swiggy Instamart", 144, None, True, None, True, None),
    ("Banana Robusta 1kg", "Swiggy Instamart", 50, 68, True, None, False,
     "Live: 4 pcs ₹50 — sold per pack, not per kg; not comparable per kg"),
    ("Brown Bread 400g", "Swiggy Instamart", 65, None, True, None, True, None),
    ("Onion 1kg", "Swiggy Instamart", 62, 84, True, None, True, None),
    ("Coca-Cola 750ml", "Swiggy Instamart", 38, 40, True, None, True,
     "Live variant: Coca-Cola PET 750ml"),
]

# Live stock observation with no price: (product, platform, variant_note).
# The row keeps its seed price in the DB (column is NOT NULL) but the UI
# never displays a price while in_stock is False.
LIVE_OUT_OF_STOCK = [
    ("Amul Butter 100g", "Blinkit",
     "Live check 9 Dec 2026: out of stock on Blinkit, no price shown — the seed "
     "price in the DB is not displayed while out of stock"),
]

LIVE_OUT_OF_STOCK_R2 = [
    ("Amul Milk 500ml", "BigBasket",
     "Live check 9 Dec 2026: Amul Gold 500ml pouch ₹37 / MRP ₹38 shown as "
     "'Notify Me' (out of stock) — the seed price in the DB is not displayed "
     "while out of stock. Amul Taaza 500ml was in stock at ₹31."),
]

LIVE_OUT_OF_STOCK_R3 = [
    ("Amul Butter 100g", "Swiggy Instamart",
     "Live check 9 Dec 2026: listed as Amul Butter Chiplets 100g at ₹80 "
     "(no MRP) but marked sold out — the ₹80 is NOT a live price; the seed "
     "price in the DB is not displayed while out of stock"),
]

LOCATIONS = {"Blinkit": BLINKIT_LOCATION, "Zepto": ZEPTO_LOCATION}
LOCATIONS_R2 = {"Swiggy Instamart": SWIGGY_LOCATION, "BigBasket": BIGBASKET_LOCATION,
                "JioMart": JIOMART_LOCATION, "Zepto": ZEPTO_LOCATION_R2}
LOCATIONS_R3 = {"Swiggy Instamart": SWIGGY_LOCATION_R3}


def _disc(price, mrp):
    return round((mrp - price) / mrp * 100, 2) if mrp else 0


def _apply_rows(db: Session, rows, locations, fetched_at, counts) -> None:
    for name, plat_name, price, mrp, in_stock, eta, comparable, note in rows:
        prod = db.query(models.Product).filter_by(name=name, vendor_id=None).first()
        plat = db.query(models.Platform).filter_by(name=plat_name).first()
        if not prod or not plat:
            raise RuntimeError(f"missing product/platform for live row: {name}/{plat_name}")
        row = db.query(models.ProductPrice).filter_by(
            product_id=prod.id, platform_id=plat.id).first()
        if not row:
            row = models.ProductPrice(product_id=prod.id, platform_id=plat.id)
            db.add(row)
        row.price = Decimal(str(price))
        row.mrp = Decimal(str(mrp)) if mrp is not None else None
        row.discount_pct = Decimal(str(_disc(price, mrp)))
        row.in_stock = in_stock
        row.delivery_eta_min = eta
        row.fetched_at = fetched_at
        row.source = "live"
        row.variant_note = note
        row.location = locations[plat_name]
        row.comparable = comparable
        counts[plat_name] = counts.get(plat_name, 0) + 1


def _apply_oos(db: Session, rows, locations, fetched_at, counts) -> None:
    for name, plat_name, note in rows:
        prod = db.query(models.Product).filter_by(name=name, vendor_id=None).first()
        plat = db.query(models.Platform).filter_by(name=plat_name).first()
        row = db.query(models.ProductPrice).filter_by(
            product_id=prod.id, platform_id=plat.id).first()
        row.in_stock = False
        row.fetched_at = fetched_at
        row.source = "live"
        row.variant_note = note
        row.location = locations[plat_name]
        counts["out_of_stock_notes"] = counts.get("out_of_stock_notes", 0) + 1


def apply_live_prices(db: Session) -> dict:
    """Upsert the verified live rows (rounds 1–3). Returns counts per platform."""
    counts = {}
    _apply_rows(db, LIVE_OBSERVATIONS, LOCATIONS, FETCHED_AT, counts)
    _apply_rows(db, LIVE_OBSERVATIONS_R2, LOCATIONS_R2, FETCHED_AT_R2, counts)
    _apply_rows(db, LIVE_OBSERVATIONS_R3, LOCATIONS_R3, FETCHED_AT_R3, counts)
    _apply_oos(db, LIVE_OUT_OF_STOCK, LOCATIONS, FETCHED_AT, counts)
    _apply_oos(db, LIVE_OUT_OF_STOCK_R2, LOCATIONS_R2, FETCHED_AT_R2, counts)
    _apply_oos(db, LIVE_OUT_OF_STOCK_R3, LOCATIONS_R3, FETCHED_AT_R3, counts)
    db.commit()
    return counts


def ensure_columns(engine):
    """Add the new ProductPrice columns to an EXISTING SQLite DB.

    create_all() only creates missing tables, it never adds columns to an
    existing table — so a bpower.db created before this change needs ALTERs.
    Fresh DBs (and Postgres deploys) get the columns from create_all, and
    this is a no-op for them.
    """
    if engine.dialect.name != "sqlite":
        return
    from sqlalchemy import text
    with engine.begin() as conn:
        existing = {r[1] for r in conn.execute(text("PRAGMA table_info(product_prices)"))}
        adds = {"source": "VARCHAR(10) DEFAULT 'mock'",
                "variant_note": "VARCHAR(500)",
                "location": "VARCHAR(200)",
                "comparable": "BOOLEAN DEFAULT 1"}
        for col, ddl in adds.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE product_prices ADD COLUMN {col} {ddl}"))
                print(f"[live-prices] added column product_prices.{col}")


if __name__ == "__main__":
    from .. import config, seed

    models.Base.metadata.create_all(bind=config.engine)
    ensure_columns(config.engine)
    db = Session(bind=config.engine)
    try:
        if db.query(models.Platform).count() == 0:
            print("[live-prices] empty DB, seeding first…")
            seed.seed(db)
        print("[live-prices]", apply_live_prices(db))
        live = db.query(models.ProductPrice).filter_by(source="live").count()
        total = db.query(models.ProductPrice).count()
        print(f"[live-prices] live rows in DB: {live} of {total} price rows")
    finally:
        db.close()
