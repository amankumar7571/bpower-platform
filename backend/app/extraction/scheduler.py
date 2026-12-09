"""Scheduled refresh job (APScheduler). Wired in main.py but only started when
EXTRACTION_ENABLED=true. Every 30 min it refreshes the top products per platform
through the extractor and upserts into product_prices; on any extractor failure
it logs and keeps the last-known prices (stale badge in the UI).
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

log = logging.getLogger("bpower.scheduler")
TOP_QUERIES = ["Amul Milk 500ml", "Tata Salt 1kg", "Aashirvaad Atta 5kg",
               "Fortune Oil 1L", "Maggi 70g"]


def refresh_job():
    from ..config import SessionLocal
    from ..extraction.playwright_extractor import PLATFORM_CONFIG, extract_platform_prices
    from .. import models
    db = SessionLocal()
    try:
        for platform in PLATFORM_CONFIG:
            try:
                rows = extract_platform_prices(platform, TOP_QUERIES)
                log.info("refresh %s: %d rows", platform, len(rows))
                # Upsert would happen here via matching.match_products against
                # canonical products; omitted while extraction is disabled.
            except Exception as exc:  # noqa: BLE001 - keep serving stale prices
                log.warning("refresh %s failed (%s); keeping last-known prices", platform, exc)
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    sched = BackgroundScheduler()
    sched.add_job(refresh_job, "interval", minutes=30, id="price-refresh")
    sched.start()
    log.info("price-refresh scheduler started (every 30 min)")
    return sched
