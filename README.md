# B-Power — AI-Powered Quick-Commerce Aggregator & Multi-Vendor Platform

Technical assessment for **B-Power Industries Pvt. Ltd.** (100 marks, Phase 1 take-home).
Deadline: **13 Dec 2026**. Built with an AI coding agent; every component below is
explained in `architecture.md` and `VIVA_NOTES.md` so it can be defended in the viva.

## What it is

One web app, two products, one backend:

1. **Price Compare** — search a grocery product, compare its price across Blinkit,
   Zepto, Swiggy Instamart, BigBasket and JioMart. Shows discount, availability,
   delivery ETA, highlights the **lowest price**, shows platform name +
   last-updated time, and supports filter + sort by price.
2. **Marketplace** — multi-vendor shop with 3 roles (customer / vendor / admin),
   cart + checkout, order history, vendor product + inventory management, admin
   approvals, and bonus vendor-wise order splitting, commission (10%) and settlement.

## Quick start (local, free)

```bash
# Backend — Python 3.12, FastAPI, SQLite locally (Postgres on deploy)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
# API docs: http://localhost:8000/docs

# Frontend — React + Vite
cd ../frontend
npm install && npm run dev        # http://localhost:5173
```

The backend auto-creates the database and seeds demo data on first boot.

### Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | admin@bpower.demo | Admin@1234 |
| Vendor (approved, FreshKart) | vendor1@bpower.demo | Vendor@1234 |
| Vendor (approved, DailyNeeds) | vendor2@bpower.demo | Vendor@1234 |
| Vendor (pending approval) | vendor3@bpower.demo | Vendor@1234 |
| Customer | customer@bpower.demo | Customer@1234 |

## Seed data

- **Compare catalogue:** 14 products × 5 platforms = 70 price rows, including the
  brief's 5 sample products with their exact figures (Amul Milk 500ml ₹34/₹32,
  Tata Salt 1kg ₹28/₹26, Aashirvaad Atta 5kg ₹265/₹259, Fortune Oil 1L ₹145/₹149,
  Maggi 70g ₹14/₹15 — Blinkit/Zepto).
- **Marketplace:** 2 approved vendors, 6 products, 8 categories.

## Product photos + UI

- **UI (9 Dec 2026):** bright grocery-app style, approved by Aman from a Canva
  design — sunny-yellow header (`#F7CB15`), leaf-green prices/buttons
  (`#0C831F`), white cards, system font stack only (no external font requests).
- **Product photos:** real pack shots for all 14 compare products and all 6
  marketplace products, stored as local files under `frontend/public/images/`
  (provenance: `product-photos-sources.md` in `bpower-assessment/`). The
  frontend maps each product name to its photo and falls back to the emoji tile
  if a photo file is missing — the site never shows a broken image.

## Price data — honest scope

**Prices in this build are a mix: 16 verified live rows + the rest mock/seed.**
On 9 Dec 2026 Aman read real prices himself in his own Chrome on his home
broadband (residential IP, Muradnagar) — Blinkit worked fully at his
Muradnagar 201206 address (13 products + 1 out-of-stock note), Zepto gave 2
prices from its Ghaziabad fallback (it does not serve Muradnagar 201206) and
then hit a login wall after 2 guest searches. Those rows are stored with
`source="live"`, the real timestamp (9 Dec 2026 ~10:15 IST) and the location,
and the UI labels every row LIVE or mock. Pack mismatches are never silently
re-labelled: Maggi is stored as ₹15 per 70g derived from the 280g pack (₹60),
Parle-G as ₹24 per 200g derived from the 250g pack (₹30), banana as ₹38 for
3 pcs and excluded from lowest-price maths (not comparable per kg), and Amul
Butter is marked out of stock on Blinkit with no live price. Load them with
`python -m app.extraction.live_prices_2026_12_09` (idempotent; seed never
overwrites a live row). Full evidence:
`backend/app/extraction/LIVE_RUN_2026-12-09.md`.

The same run from this VM's datacentre IP was blocked everywhere: Blinkit
answers HTTP 403 with a Cloudflare challenge that settles on "access denied —
sorry, you have been blocked!", Zepto answers HTTP 202 with an AWS WAF "verify
that you're not a robot" wall, and a JioMart-only probe found the same pattern
one level deeper (shell loads, HTTP 200, but every data API answers HTTP 403
Akamai) — 0 live prices from all 5 platforms on this VM. The correct
production route is official/partner APIs; the residential-IP run is what
proved the extraction code works when the IP is not flagged.

What *is* delivered for the extraction challenge:

- `backend/app/extraction/playwright_extractor.py` — a real Playwright extractor
  skeleton: headless Chromium, location/pincode context, intercept the site's own
  JSON search API (cleaner than DOM scraping), DOM selectors as fallback,
  exponential back-off on 429/403, platform marked "degraded" instead of failing.
- `backend/app/extraction/matching.py` — cross-platform product matching that
  actually runs (used by the seed loader, unit-tested): name normalisation,
  pack-size as a hard token (`500ml` never matches `1L`), token similarity ≥ 0.8.
- `backend/app/extraction/scheduler.py` — APScheduler refresh job (every 30 min),
  wired in `main.py`, started only when `EXTRACTION_ENABLED=true`.
- Full reasoning, anti-bot defences and legal notes: `research/notes.md`,
  `architecture.md` §7.

## Project layout

```
bpower-platform/
├── backend/                 FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── main.py          app wiring, CORS, seed-on-boot, scheduler hook
│   │   ├── config.py        DATABASE_URL (SQLite local / Postgres deploy)
│   │   ├── models.py        all 10 required entities
│   │   ├── schemas.py       Pydantic validation for every endpoint
│   │   ├── security.py      bcrypt + JWT + RBAC dependencies
│   │   ├── seed.py          platforms, products, vendors, demo users
│   │   ├── routers/         auth, compare, shop, orders, vendor, admin
│   │   └── extraction/      matching (live) + Playwright skeleton + scheduler
│   ├── tests/
│   │   ├── test_api.py      13 API + matching tests
│   │   └── concurrency_check.py   10 parallel checkouts, 1 unit — no oversell
│   ├── requirements.txt
│   └── .env.example
├── frontend/                React + Vite (hash routing, plain CSS)
│   └── src/                 App.jsx (Compare/Shop/Cart/Orders/Vendor/Admin/Auth), api.js
├── e2e/
│   └── run.mjs              17 Playwright browser checks (node e2e/run.mjs)
├── README.md
└── ../architecture.md  ../research/notes.md  ../VIVA_NOTES.md   (in bpower-assessment/)
```

## API overview (`/api`)

| Group | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Compare | `GET /api/compare/search?q&sort&platform&in_stock_only&category`, `GET /api/compare/products/{id}`, `GET /api/compare/platforms` |
| Shop | `GET /api/shop/products?search&category&vendor&min_price&max_price&sort`, `GET /api/shop/products/{id}`, `GET /api/shop/categories` |
| Orders | `POST /api/orders/checkout` (atomic), `GET /api/orders/mine`, `GET /api/orders/{id}` |
| Vendor | `POST /api/vendors/register`, `GET /api/vendors/mine`, CRUD `/api/vendors/products`, `GET /api/vendors/orders`, `PUT /api/vendors/orders/{id}/status`, `GET /api/vendors/settlements` |
| Admin | `GET/PUT /api/admin/vendors…/approve|reject`, `GET/DELETE /api/admin/products/{id}`, `POST/DELETE /api/admin/categories…`, `GET /api/admin/orders`, `GET /api/admin/commissions`, `PUT /api/admin/commissions/{id}/settle`, `GET /api/admin/stats`, `GET /api/admin/extraction-status` |
| Health | `GET /api/health` |

Errors are consistent `{detail: ...}` with 400/401/403/404/409/422 codes.

## Order splitting, commission, settlement (bonus)

Checkout groups cart items by vendor → one `orders` row (customer total, one
payment) + one `vendor_orders` sub-order per vendor + `commissions` rows at
`subtotal × vendor.commission_rate` (default 10%). Vendors see and update only
their sub-orders; the parent status is derived (all delivered → delivered).
Admin settles commissions per vendor; payable = subtotal − commission.
Payments are **mocked** (UPI/card/COD, simulated success) — no real money moves.

## Tests (all run 8 Dec 2026)

| Suite | Result |
|---|---|
| `pytest tests/` (API + matching) | **13 passed** |
| Concurrency: 10 parallel checkouts, 1 unit in stock | **1 success, 9 × 409, stock 0 — no oversell** |
| Browser e2e `node e2e/run.mjs` (Playwright, real Chromium) | **17 passed, 0 failed** (compare, search/sort, shop, cart, checkout, orders, vendor add-product, admin approve, commissions, zero console errors) |

## Deployment (free tiers, ₹0)

1. **Database — Supabase Free Postgres (500 MB):** create a project, copy the
   connection string. Prefer Supabase over Render's free Postgres, which is
   deleted 30 days after creation.
2. **Backend — Render Free web service:** root `bpower-platform/backend`,
   build `pip install -r requirements.txt`, start
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Env vars: `DATABASE_URL`
   (`postgresql+psycopg2://…?sslmode=require`), `JWT_SECRET`,
   `EXTRACTION_ENABLED=false`, `CORS_ORIGINS=<vercel-url>`.
   Note: free services sleep after 15 min idle (30–50 s cold start); a free
   uptime cron pinging `/api/health` every 10 min reduces this.
3. **Frontend — Vercel Hobby:** root `bpower-platform/frontend`, framework Vite,
   env `VITE_API_URL=https://<render-service>.onrender.com` — bare origin, NO
   `/api` suffix: the frontend already prefixes API paths with `/api`, so the
   suffixed value requests `/api/api/…` and breaks every call.

Local → Postgres switch is one env var: the schema uses only Postgres-compatible
types (`Numeric` money, `Enum`, timezone datetimes) — see `architecture.md` §5.

## Environment variables

Copy `backend/.env.example` to `backend/.env`. Never commit a real `.env`,
`JWT_SECRET`, or database password.
