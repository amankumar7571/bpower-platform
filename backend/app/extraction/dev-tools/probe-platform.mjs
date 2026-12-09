// Generic single-product probe for one platform.
// Usage: node probe_platform.mjs <platform> <query>
// platform: zepto | swiggy | bigbasket | jiomart
import { chromium } from "/home/hatch/workspace/bolsehat/e2e/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const EXE = "/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome";
const [platform, query] = process.argv.slice(2);
const URLS = {
  zepto: `https://www.zepto.com/search?query=${encodeURIComponent(query)}`,
  swiggy: `https://www.swiggy.com/instamart/search?query=${encodeURIComponent(query)}`,
  bigbasket: `https://www.bigbasket.com/ps/?q=${encodeURIComponent(query)}`,
  jiomart: `https://www.jiomart.com/search/${encodeURIComponent(query)}`,
};
const HOME = {
  zepto: "https://www.zepto.com/",
  swiggy: "https://www.swiggy.com/instamart",
  bigbasket: "https://www.bigbasket.com/",
  jiomart: "https://www.jiomart.com/",
};
const OUT = `/tmp/probe-${platform}`;
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({
  executablePath: EXE,
  args: ["--no-sandbox", "--ignore-certificate-errors"],
  proxy: { server: "http://127.0.0.1:18080" },
});
const ctx = await browser.newContext({
  userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  viewport: { width: 1280, height: 800 },
  locale: "en-IN",
});
const page = await ctx.newPage();
const jsonResponses = [];
page.on("response", async (resp) => {
  const url = resp.url();
  const ct = (resp.headers()["content-type"] || "").toLowerCase();
  if (ct.includes("application/json") || url.includes("/api/")) {
    let body = "";
    try { body = await resp.text(); } catch { /* ignore */ }
    jsonResponses.push({ url, status: resp.status(), len: body.length, body: body.slice(0, 2000) });
  }
});

console.log("== home ==", HOME[platform]);
let resp = await page.goto(HOME[platform], { waitUntil: "domcontentloaded", timeout: 45000 });
console.log("home status:", resp && resp.status(), "| url:", page.url().slice(0, 120), "| title:", await page.title());
await page.waitForTimeout(5000);
await page.screenshot({ path: OUT + "/home.png" });
console.log("home text:", ((await page.textContent("body")) || "").replace(/\s+/g, " ").slice(0, 600));

console.log("\n== search ==", query);
resp = await page.goto(URLS[platform], { waitUntil: "domcontentloaded", timeout: 45000 });
console.log("search status:", resp && resp.status(), "| url:", page.url().slice(0, 140), "| title:", await page.title());
await page.waitForTimeout(8000);
await page.screenshot({ path: OUT + "/search.png" });
const text = ((await page.textContent("body")) || "").replace(/\s+/g, " ");
console.log("search text (first 1500):", text.slice(0, 1500));

console.log("\n== JSON responses ==");
for (const r of jsonResponses) {
  console.log(`- [${r.status}] ${r.url} (${r.len}b)`);
  if (r.len > 0 && r.len < 2000) console.log("  ", r.body.replace(/\s+/g, " ").slice(0, 400));
}
fs.writeFileSync(OUT + "/responses.json", JSON.stringify(jsonResponses, null, 2));
console.log("\ndone, files in", OUT);
await browser.close();
