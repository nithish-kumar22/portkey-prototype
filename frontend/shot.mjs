import { chromium } from "playwright-core";
import { registry } from "playwright-core/lib/server";

const exec = registry.findExecutable("chromium");
const browser = await chromium.launch({ executablePath: exec.executablePath() });
const page = await browser.newPage({ viewport: { width: 1500, height: 950 }, deviceScaleFactor: 2 });
await page.goto("http://localhost:5173/", { waitUntil: "networkidle" });
await page.waitForSelector("text=Run Incident Analysis");
await page.click("text=Run Incident Analysis");
await page.waitForSelector("text=Root Cause", { timeout: 10000 });
await page.waitForTimeout(2500);
await page.screenshot({ path: "../demo.png", fullPage: false });
console.log("ok");
await browser.close();
