// Measures horizontal overflow at a 360 px wide phone viewport, for every listed page in en/te/hi.
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const BASE = process.env.DISCERN_BASE || "http://127.0.0.1:8000";
const EDGE = process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const creds = {};
for (const m of fs.readFileSync(process.env.DISCERN_CREDS_FILE, "utf8").matchAll(/user:\s*(\w+)\s+password:\s*(\S+)/g)) creds[m[1]] = m[2];
const REPLAY = process.env.REPLAY_ID || "site.01.subj.DR0031.lab.DR0031.iso.1";
const CSV = "sample_id,gene,mutation,frs\nM-R1,Rv0678,141_ins_c,1.0\nM-U1,pepQ,G197R,1.0\nM-U2,Rv0678,c-11a,1.0\nM-S1,mmpL5,I948V,1.0\n";

async function login(page, user) {
  await page.goto(BASE + "/login", { waitUntil: "networkidle0" });
  await page.type("input[name=username]", user);
  await page.type("input[name=password]", creds[user]);
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle0" }), page.click("form button[type=submit]")]);
}
async function post(page, path, fields) {
  await page.goto(BASE + "/", { waitUntil: "networkidle0" });
  await page.evaluate((path, fields) => {
    const f = document.createElement("form"); f.method = "post"; f.action = path;
    for (const [k, v] of Object.entries(fields)) { const i = document.createElement("textarea"); i.name = k; i.value = v; f.appendChild(i); }
    document.body.appendChild(f); f.submit();
  }, path, fields);
  await page.waitForNavigation({ waitUntil: "networkidle0" });
}
async function overflow(page) {
  return page.evaluate(() => {
    const vw = document.documentElement.clientWidth, sw = document.documentElement.scrollWidth;
    const bad = [];
    const inScroller = (el) => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === "auto" || o === "scroll") return true; } return false; };
    for (const el of document.querySelectorAll("body *")) {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > vw + 1 && !inScroller(el) && getComputedStyle(el).position !== "fixed" && !el.closest("dialog:not([open])") && !el.closest("[hidden]")) {
        bad.push(`${el.tagName.toLowerCase()}${el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : ""} right=${Math.round(r.right)}`);
      }
    }
    return { vw, sw, bad: bad.slice(0, 6) };
  });
}
(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: "new", args: ["--no-sandbox"] });
  const results = [];
  for (const lang of ["en", "te", "hi"]) {
    const ctx = await browser.createBrowserContext();
    const page = await ctx.newPage();
    await page.setViewport({ width: 360, height: 740, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    await page.setCookie({ name: "discern_lang", value: lang, domain: "127.0.0.1", path: "/" });
    await page.evaluateOnNewDocument(() => { try { localStorage.setItem("discern_tour_done", "1"); } catch (e) {} });
    const check = async (name) => { const o = await overflow(page); results.push({ lang, name, ...o, ok: o.sw <= o.vw }); if (process.env.SHOT) await page.screenshot({ path: `shots/${lang}-${name.replace(/\W+/g, "_")}.png`, fullPage: true }); };
    // signed out (D036): only the landing page and the login form open
    for (const [name, path] of [["landing", "/"], ["login", "/login"]]) {
      await page.goto(BASE + path, { waitUntil: "networkidle0" }); await check(name);
    }
    // signed-in pages
    for (const user of ["technician", "admin"]) {
      const c2 = await browser.createBrowserContext(); const p2 = await c2.newPage();
      await p2.setViewport({ width: 360, height: 740, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
      await p2.setCookie({ name: "discern_lang", value: lang, domain: "127.0.0.1", path: "/" });
      await p2.evaluateOnNewDocument(() => { try { localStorage.setItem("discern_tour_done", "1"); } catch (e) {} });
      await login(p2, user);
      const chk = async (name) => { const o = await overflow(p2); results.push({ lang, name: `${user}:${name}`, ...o, ok: o.sw <= o.vw }); if (process.env.SHOT) await p2.screenshot({ path: `shots/${lang}-${user}-${name.replace(/\W+/g, "_")}.png`, fullPage: true }); };
      if (user === "technician") {
        for (const [name, path] of [["home", "/"], ["queue", "/queue"], ["unresolved", "/queue?scope=unresolved"],
            ["result-replay", "/result?sample_id=" + encodeURIComponent(REPLAY)], ["not-allowed", "/performance"]]) {   // a technician is refused the study pages (D037)
          await p2.goto(BASE + path, { waitUntil: "networkidle0" }); await chk(name);
        }
        // the guide dialog open at 360 px
        await p2.goto(BASE + "/", { waitUntil: "networkidle0" });
        await p2.click("[data-tour-open]"); await new Promise(r => setTimeout(r, 300));
        const dlg = await p2.evaluate(() => { const d = document.querySelector("dialog.tour"); const r = d.getBoundingClientRect(); return { open: d.open, left: Math.round(r.left), right: Math.round(r.right), vw: document.documentElement.clientWidth, steps: d.querySelectorAll("[data-tour-step]").length }; });
        results.push({ lang, name: "technician:guide-dialog", vw: dlg.vw, sw: dlg.right, ok: dlg.open && dlg.left >= 0 && dlg.right <= dlg.vw, bad: [JSON.stringify(dlg)] });
        for (const [name, csv] of [["upload-R", "sample_id,gene,mutation,frs\nM-R1,Rv0678,141_ins_c,1.0\n"], ["upload-U", "sample_id,gene,mutation,frs\nM-U1,pepQ,G197R,1.0\n"], ["upload-S", "sample_id,gene,mutation,frs\nM-S1,mmpL5,I948V,1.0\n"], ["upload-hetero", "sample_id,gene,mutation,frs\nM-H1,Rv0678,141_ins_c,0.4\nM-H1,mmpL5,I948V,1.0\n"]]) {
          await post(p2, "/review", { csv }); await chk(name);
        }
        await post(p2, "/queue", { csv: CSV, filename: "m.csv" }); await chk("upload-queue");
        await p2.goto(BASE + "/lab", { waitUntil: "networkidle0" }); await chk("lab");
        await p2.goto(BASE + "/lab/samples/M-U1", { waitUntil: "networkidle0" }); await chk("lab-sample");
      } else {
        for (const [name, path] of [["performance", "/performance"], ["validation", "/validation"], ["priority", "/priority"], ["panels", "/panels"], ["model-card", "/model-card"], ["about", "/about"]]) {
          await p2.goto(BASE + path, { waitUntil: "networkidle0" }); await chk(name);
        }
        await p2.goto(BASE + "/admin/users", { waitUntil: "networkidle0" }); await chk("admin-users");
        await p2.goto(BASE + "/admin/audit", { waitUntil: "networkidle0" }); await chk("admin-audit");
      }
      await c2.close();
    }
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync("measure.json", JSON.stringify(results, null, 1));
  const bad = results.filter(r => !r.ok);
  console.log(`${results.length} page checks, ${bad.length} wider than the 360 px screen`);
  for (const r of bad) console.log(r.lang, r.name, `scroll=${r.sw} view=${r.vw}`, r.bad.join(" | "));
})().catch(e => { console.error(e); process.exit(1); });
