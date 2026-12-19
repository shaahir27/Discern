const puppeteer = require("puppeteer-core");
const fs = require("fs");
const creds = {};
for (const m of fs.readFileSync(process.env.DISCERN_CREDS_FILE, "utf8").matchAll(/user:\s*(\w+)\s+password:\s*(\S+)/g)) creds[m[1]] = m[2];
const BASE = process.env.DISCERN_BASE || "http://127.0.0.1:8000";
(async () => {
  const { default: lighthouse } = await import("lighthouse");
  const browser = await puppeteer.launch({ executablePath: process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", headless: "new", args: ["--no-sandbox", "--remote-debugging-port=9335"] });
  const page = await browser.newPage();
  const out = [];
  // the guide opens on the working home page, so sign in first (D036)
  await page.goto(BASE + "/login", { waitUntil: "networkidle0" });
  await page.type("input[name=username]", "technician"); await page.type("input[name=password]", creds.technician);
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle0" }), page.click("form button[type=submit]")]);
  for (const lang of ["en", "te", "hi"]) {
    await page.setCookie({ name: "discern_lang", value: lang, domain: "127.0.0.1", path: "/" });
    await page.goto(BASE + "/", { waitUntil: "networkidle0" });
    await page.evaluate(() => localStorage.removeItem("discern_tour_done"));
    const run = await lighthouse(BASE + "/", { port: 9335, output: "json", logLevel: "error", onlyCategories: ["accessibility"], formFactor: "mobile", disableStorageReset: true });
    const open = await page.evaluate(() => !!document.querySelector("dialog.tour")?.open);
    const failed = Object.values(run.lhr.audits).filter(a => a.scoreDisplayMode === "binary" && a.score === 0).map(a => a.id);
    out.push({ lang, name: "home, first run (guide open)", dialog_open: open, score: Math.round(run.lhr.categories.accessibility.score * 100), failed });
    console.log(JSON.stringify(out[out.length - 1]));
  }
  fs.writeFileSync("lighthouse_tour.json", JSON.stringify(out, null, 1));
  await browser.close();
})();
