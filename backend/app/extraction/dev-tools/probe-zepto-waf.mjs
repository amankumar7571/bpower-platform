// Diagnostic only: does Zepto's AWS WAF challenge resolve on its own in a
// real browser (getToken -> reload), or stay on the bot wall? Just wait.
import { chromium } from "/home/hatch/workspace/bolsehat/e2e/node_modules/playwright-core/index.mjs";

const EXE = "/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome";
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
const resp = await page.goto("https://www.zepto.com/search?query=Amul%20Milk%20500ml", { waitUntil: "domcontentloaded", timeout: 45000 });
console.log("initial status:", resp && resp.status(), "| url:", page.url().slice(0, 100));
for (let i = 0; i < 6; i++) {
  await page.waitForTimeout(5000);
  const text = ((await page.textContent("body")) || "").replace(/\s+/g, " ");
  const hasProducts = /₹\s*\d|Amul/i.test(text) && !text.includes("not a robot");
  console.log(`t+${(i + 1) * 5}s url: ${page.url().slice(0, 80)} | robot-wall: ${text.includes("not a robot")} | looks-like-products: ${hasProducts}`);
  console.log("   text:", text.slice(0, 220));
  if (hasProducts) break;
}
await page.screenshot({ path: "/tmp/zepto-waf.png" });
await browser.close();
