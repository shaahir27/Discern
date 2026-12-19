const puppeteer = require("puppeteer-core");
const fs = require("fs");
const BASE = process.env.DISCERN_BASE || "http://127.0.0.1:8000";
const EDGE = process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const creds = {};
for (const m of fs.readFileSync(process.env.DISCERN_CREDS_FILE, "utf8").matchAll(/user:\s*(\w+)\s+password:\s*(\S+)/g)) creds[m[1]] = m[2];
const REPLAY = "site.01.subj.DR0031.lab.DR0031.iso.1";
(async () => {
  const { default: lighthouse } = await import("lighthouse");
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: "new", args: ["--no-sandbox", "--remote-debugging-port=9333"] });
  const page = await browser.newPage();
  await page.evaluateOnNewDocument(() => { try { localStorage.setItem("discern_tour_done", "1"); } catch (e) {} });
  const results = [];
  async function audit(lang, name, url, extra = {}) {
    await page.setCookie({ name: "discern_lang", value: lang, domain: "127.0.0.1", path: "/" });
    const run = await lighthouse(url, { port: 9333, output: "json", logLevel: "error", onlyCategories: ["accessibility"], formFactor: "mobile", disableStorageReset: true, ...extra });
    const lhr = run.lhr;
    const score = Math.round((lhr.categories.accessibility.score ?? 0) * 100);
    const failed = Object.values(lhr.audits).filter(a => a.scoreDisplayMode === "binary" && a.score === 0).map(a => ({ id: a.id, items: (a.details?.items || []).slice(0, 3).map(i => i.node?.snippet || i.node?.selector || "").filter(Boolean) }));
    results.push({ lang, name, url: url.replace(BASE, ""), score, failed, finalUrl: lhr.finalDisplayedUrl.replace(BASE, "") });
    console.log(lang, name.padEnd(22), score, failed.map(f => f.id).join(","));
  }
  // signed out (D036): only the landing page and the login form
  for (const lang of ["en", "te", "hi"]) for (const [n, p] of [["landing", "/"], ["login", "/login"]]) await audit(lang, n, BASE + p);
  // sign in as admin (also allowed to upload), then the lab and admin pages
  await page.goto(BASE + "/login", { waitUntil: "networkidle0" });
  await page.type("input[name=username]", "admin"); await page.type("input[name=password]", creds.admin);
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle0" }), page.click("form button[type=submit]")]);
  async function post(path, csv) {
    await page.goto(BASE + "/", { waitUntil: "networkidle0" });
    await page.evaluate((path, csv) => { const f = document.createElement("form"); f.method = "post"; f.action = path; const i = document.createElement("textarea"); i.name = "csv"; i.value = csv; f.appendChild(i); document.body.appendChild(f); f.submit(); }, path, csv);
    await page.waitForNavigation({ waitUntil: "networkidle0" });
    return page.url();
  }
  // signed in: the pages that used to be open to everyone
  const pub = [["home", "/"], ["result (recorded)", "/result?sample_id=" + encodeURIComponent(REPLAY)], ["queue", "/queue"], ["performance", "/performance"], ["validation", "/validation"]];
  for (const [n, p] of pub) await audit("en", n, BASE + p);
  for (const lang of ["te", "hi"]) for (const [n, p] of pub.slice(0, 3)) await audit(lang, n, BASE + p);
  const uploadedR = await post("/review", "sample_id,gene,mutation,frs\nL-R1,Rv0678,141_ins_c,1.0\n");
  const queueUrl = await post("/queue", "sample_id,gene,mutation,frs\nL-U1,pepQ,G197R,1.0\nL-U2,Rv0678,c-11a,1.0\n");
  for (const lang of ["en", "te", "hi"]) {
    await audit(lang, "result (uploaded R)", uploadedR);
    if (lang === "en") {
      await audit("en", "lab workspace", BASE + "/lab");
      await audit("en", "lab sample", BASE + "/lab/samples/L-U1");
      await audit("en", "admin users", BASE + "/admin/users");
      await audit("en", "admin audit", BASE + "/admin/audit");
    } else {
      await audit(lang, "lab workspace", BASE + "/lab");
      await audit(lang, "lab sample", BASE + "/lab/samples/L-U1");
    }
  }
  // a technician (D037): the sidebar is shorter and the study pages answer "access not allowed"
  await page.deleteCookie(...(await page.cookies()));
  await page.goto(BASE + "/login", { waitUntil: "networkidle0" });
  await page.type("input[name=username]", "technician"); await page.type("input[name=password]", creds.technician);
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle0" }), page.click("form button[type=submit]")]);
  for (const lang of ["en", "te", "hi"]) {
    await audit(lang, "technician home", BASE + "/");
    await audit(lang, "technician not allowed (403)", BASE + "/performance", { ignoreStatusCode: true });   // Lighthouse otherwise refuses any non-2xx page
  }
  await browser.close();
  fs.writeFileSync("lighthouse.json", JSON.stringify(results, null, 1));
  const low = results.filter(r => r.score < 90);
  console.log(`\n${results.length} audits; ${low.length} below 90`);
})().catch(e => { console.error(e); process.exit(1); });
