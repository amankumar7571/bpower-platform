// Diagnostic only: does Blinkit's Cloudflare "Just a moment" challenge page
// resolve on its own in a real browser (normal page load), or stay blocked?
// No CAPTCHA solving, no stealth tricks — just wait for the page to load.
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
const resp = await page.goto("https://blinkit.com/", { waitUntil: "domcontentloaded", timeout: 45000 });
console.log("initial status:", resp && resp.status(), "url:", page.url());
console.log("initial title:", await page.title());
// Wait up to 40s for the challenge to resolve on its own.
for (let i = 0; i < 8; i++) {
  await page.waitForTimeout(5000);
  const title = await page.title();
  console.log(`t+${(i + 1) * 5}s title: ${title} | url: ${page.url().slice(0, 90)}`);
  if (title !== "Just a moment..." && !page.url().includes("__cf_chl")) break;
}
await page.screenshot({ path: "/tmp/blinkit-challenge.png" });
const text = (await page.textContent("body")) || "";
console.log("body text (first 800):", text.slice(0, 800).replace(/\s+/g, " "));
await browser.close();
