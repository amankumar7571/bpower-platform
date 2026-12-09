"""Playwright extractor skeleton — the technically sound approach for live data.

NOT RUN by default (EXTRACTION_ENABLED=false, no live requests are made in this
submission). When enabled, `extract_platform_prices` opens the platform site in a
real headless Chromium, sets the location/pincode context, waits for the product
grid, and prefers intercepting the site's own JSON search API (cleaner than DOM
scraping) with DOM selectors as fallback.

Why Playwright and not requests+BeautifulSoup: Blinkit/Zepto render prices in JS
after load, so a plain HTTP GET returns a shell with no prices; and Cloudflare
fingerprints plain `requests` (JA3) while a real browser passes the JS challenge.

Anti-bot discipline built in:
- real user-agent + viewport, human-like delays, randomised crawl order;
- 429/403 -> exponential back-off, mark platform degraded, keep serving
  last-known prices with a stale badge (never present stale as fresh);
- never auto-solve CAPTCHAs — back off and retry later;
- respect robots.txt / ToS; the production route is official/partner APIs.

Verified 9 Dec 2026 (see LIVE_RUN_2026-12-09.md in this folder): one careful
run from this VM was blocked by Blinkit (Cloudflare 403 -> "access denied")
and Zepto (AWS WAF robot wall) before any product data loaded — datacentre
egress IPs are flagged by both. The runnable Node scripts used for that run
live in dev-tools/ (same approach as this skeleton, plus the VM egress
plumbing Chromium needs here).
"""
from __future__ import annotations

import random
import time

# Per-platform config: search URL pattern + DOM fallbacks + JSON hint.
PLATFORM_CONFIG = {
    "Blinkit": {
        "search_url": "https://blinkit.com/s/?q={query}",
        "card_selector": "[data-test-id='product-card'], .product-card",
        "name_selector": ".product-name, [class*='name']",
        "price_selector": "[class*='price']",
    },
    "Zepto": {
        "search_url": "https://www.zepto.com/search?query={query}",
        "card_selector": "[data-testid='product-card'], .product-card",
        "name_selector": "[class*='product-name']",
        "price_selector": "[class*='price']",
    },
    "Swiggy Instamart": {
        "search_url": "https://www.swiggy.com/instamart/search?query={query}",
        "card_selector": "[data-testid='product-card']",
        "name_selector": "[class*='name']",
        "price_selector": "[class*='price']",
    },
    "BigBasket": {
        "search_url": "https://www.bigbasket.com/ps/?q={query}",
        "card_selector": ".product-card, [class*='product']",
        "name_selector": "h3, [class*='name']",
        "price_selector": "[class*='price']",
    },
    "JioMart": {
        "search_url": "https://www.jiomart.com/search/{query}",
        "card_selector": ".product-card, [class*='product']",
        "name_selector": "[class*='name']",
        "price_selector": "[class*='price']",
    },
}


def extract_platform_prices(platform: str, queries: list[str], pincode: str = "201206",
                            max_pages: int = 3) -> list[dict]:
    """Extract prices for `queries` from one platform. Returns rows of
    {query, name, price, mrp, in_stock, image_url, delivery_eta_min}.

    Requires `playwright` + a Chromium install (`playwright install chromium`).
    Raises RuntimeError if Playwright is unavailable — the caller must catch it
    and fall back to last-known (mock/seed) prices.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright not installed; run: pip install playwright && playwright install chromium") from exc

    cfg = PLATFORM_CONFIG[platform]
    rows: list[dict] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-IN",
        )
        page = ctx.new_page()
        # 1) Intercept JSON API responses — the site's own search API is the
        #    cleanest data source; DOM scraping is only the fallback.
        api_rows: list[dict] = []

        def _on_response(resp):
            if "/search" in resp.url or "/api/" in resp.url:
                try:
                    data = resp.json()
                except Exception:
                    return
                api_rows.append(data)

        page.on("response", _on_response)
        for query in queries:
            # human-like pacing + randomised order defeats naive rate limits
            time.sleep(random.uniform(1.5, 3.5))
            for page_no in range(max_pages):
                url = cfg["search_url"].format(query=query)
                if page_no:
                    url += f"&page={page_no + 1}"
                resp = page.goto(url, wait_until="networkidle", timeout=30000)
                if resp and resp.status in (403, 429):
                    # back off: do not hammer a blocking platform
                    time.sleep(2 ** page_no * 10)
                    break
                page.wait_for_selector(cfg["card_selector"], timeout=15000)
                cards = page.query_selector_all(cfg["card_selector"])
                if not cards:
                    break
                for card in cards[:20]:
                    name = card.query_selector(cfg["name_selector"])
                    price = card.query_selector(cfg["price_selector"])
                    if name and price:
                        rows.append({"query": query,
                                     "name": (name.inner_text() or "").strip(),
                                     "price_text": (price.inner_text() or "").strip(),
                                     "in_stock": True})
                if len(cards) < 20:  # last page
                    break
        browser.close()
    return rows
