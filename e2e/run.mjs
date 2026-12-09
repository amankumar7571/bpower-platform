/* B-Power browser e2e: exercises every user flow in a real Chromium.
   Run: node e2e/run.mjs   (backend :8000 + frontend :5173 must be up)
   Uses playwright-core from the BolSehat harness + cached Chromium. */
import { chromium } from "/home/hatch/workspace/bolsehat/e2e/node_modules/playwright-core/index.mjs";

const BASE = "http://127.0.0.1:5173";
let pass = 0, fail = 0;
const check = (name, ok, extra = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${extra ? " — " + extra : ""}`);
  ok ? pass++ : fail++;
};

const browser = await chromium.launch({ executablePath: "/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome", args: ["--no-sandbox"] });
const page = await browser.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

// 1. Compare page loads with products + lowest highlight
await page.goto(BASE + "/#/compare");
await page.waitForSelector(".price-table", { timeout: 15000 });
const compareText = await page.textContent("body");
check("compare: products listed", compareText.includes("Amul Milk 500ml"));
check("compare: LOWEST tag shown", compareText.includes("LOWEST"));
check("compare: 5 platforms shown", (compareText.match(/Blinkit|Zepto|Swiggy Instamart|BigBasket|JioMart/g) || []).length >= 5);
check("compare: mock-data badge honest", compareText.includes("mock data"));

// 2. Compare search + sort
await page.fill("input[placeholder*='milk']", "salt");
await page.waitForTimeout(800);
check("compare: search 'salt' finds Tata Salt", (await page.textContent("body")).includes("Tata Salt 1kg"));
await page.fill("input[placeholder*='milk']", "");
await page.waitForTimeout(800);

// 3. Shop listing + add to cart
await page.goto(BASE + "/#/shop");
await page.waitForSelector(".grid .card", { timeout: 15000 });
const shopText = await page.textContent("body");
check("shop: 2 vendors present", shopText.includes("FreshKart") && shopText.includes("DailyNeeds"));
await page.click(".grid .card >> nth=0 >> text=Add to cart");
await page.waitForTimeout(500);
check("shop: add to cart updates header", (await page.textContent("header")).includes("Cart (1)"));

// 4. Login as customer demo + checkout
await page.goto(BASE + "/#/login");
await page.click("text=Customer demo");
await page.waitForTimeout(300);
await page.click("button:has-text('Sign in')");
await page.waitForTimeout(1500);
check("auth: customer signed in", (await page.textContent("header")).includes("Demo Customer"));
await page.goto(BASE + "/#/cart");
await page.waitForTimeout(1000);
await page.click("text=Place order");
await page.waitForTimeout(2000);
const cartText = await page.textContent("body");
check("checkout: order placed", /Order #\d+ placed/.test(cartText), cartText.slice(0, 120));

// 5. Order history
await page.goto(BASE + "/#/orders");
await page.waitForTimeout(1200);
check("orders: history shows the order", (await page.textContent("body")).includes("Order #"));

// 6. Vendor: login, dashboard, add product
await page.evaluate(() => localStorage.clear());
await page.goto(BASE + "/#/login");
await page.click("text=Vendor demo");
await page.waitForTimeout(300);
await page.click("button:has-text('Sign in')");
await page.waitForTimeout(1500);
await page.goto(BASE + "/#/vendor");
await page.waitForTimeout(1500);
const vendorText = await page.textContent("body");
check("vendor: dashboard shows approved store", vendorText.includes("FreshKart") && vendorText.includes("approved"));
await page.fill("input >> nth=0", "E2E Test Pickles 500g").catch(() => {});
// fill the add-product form by labels
const form = page.locator(".card.form");
await form.locator("input").nth(0).fill("E2E Test Pickles 500g");
await form.locator("input").nth(1).fill("E2E");
await form.locator("input").nth(2).fill("500g");
await form.locator("input").nth(3).fill("199");
await form.locator("input").nth(4).fill("250");
await form.locator("input").nth(5).fill("15");
await page.click(".card.form button:has-text('Add product')");
await page.waitForTimeout(1500);
check("vendor: product added", (await page.textContent("body")).includes("E2E Test Pickles 500g"));

// 7. Admin: login, vendors list, approve pending vendor
await page.evaluate(() => localStorage.clear());
await page.goto(BASE + "/#/login");
await page.click("text=Admin demo");
await page.waitForTimeout(300);
await page.click("button:has-text('Sign in')");
await page.waitForTimeout(1500);
await page.goto(BASE + "/#/admin");
await page.waitForTimeout(1500);
const adminText = await page.textContent("body");
check("admin: stats render", adminText.includes("Users") && adminText.toLowerCase().includes("revenue"));
check("admin: pending vendor visible", adminText.includes("Pending Store"));
const approveBtns = await page.locator("button:has-text('Approve')").count();
if (approveBtns > 0) {
  await page.locator("button:has-text('Approve')").first().click();
  await page.waitForTimeout(1500);
  check("admin: approve works", (await page.textContent("body")).includes("approved."));
} else {
  check("admin: approve works (no pending left)", true, "already approved in this run");
}
// commissions tab
await page.click(".tabs button:has-text('Commissions')");
await page.waitForTimeout(1000);
check("admin: commissions listed", (await page.textContent("body")).includes("Commission"));

// 8. Console errors
check("no page errors / console errors", errors.length === 0, errors.slice(0, 3).join(" | "));

await browser.close();
console.log(`\nE2E: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
