"""B-Power FastAPI app: wires routers, CORS, seed-on-first-boot, and the
(price-refresh) scheduler — which only starts when EXTRACTION_ENABLED=true.
Run: uvicorn app.main:app --reload --port 8000   (from backend/)
Docs: http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config, models, seed
from .routers import admin, auth, compare, orders, shop, vendor

app = FastAPI(title="B-Power — Quick-Commerce Aggregator & Multi-Vendor Platform",
              version="1.0.0",
              description="Price comparison across Blinkit/Zepto/etc. + multi-vendor marketplace. "
                          "Prices are seed/mock data; live extraction design in architecture.md §7.")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, compare.router, shop.router, orders.router, vendor.router, admin.router):
    app.include_router(r)


@app.on_event("startup")
def startup():
    models.Base.metadata.create_all(bind=config.engine)
    from sqlalchemy.orm import Session
    db = Session(bind=config.engine)
    try:
        if db.query(models.Platform).count() == 0:
            counts = seed.seed(db)
            print("[seed]", counts)
    finally:
        db.close()
    if config.EXTRACTION_ENABLED:
        from .extraction.scheduler import start_scheduler
        start_scheduler()
        print("[scheduler] price refresh enabled (every 30 min)")
    else:
        print("[scheduler] disabled — serving seed/mock prices (EXTRACTION_ENABLED=false)")


@app.get("/api/health")
def health():
    return {"ok": True, "service": "bpower-api", "extraction_enabled": config.EXTRACTION_ENABLED}
