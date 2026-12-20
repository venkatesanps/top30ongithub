#!/usr/bin/env node
// Render a built explainer page at every step and size, check what a person would notice, and
// write screenshots, a contact sheet per size and report.json.
//
//   node shoot.mjs lesson.html [--out shots/] [--sizes 390x844,844x390,1280x900] [--steps 1,4,9]
//                              [--dark] [--lang ta] [--chrome /path/to/chrome]
//
// Checks per step and size (errors fail the run with exit 1):
//   error  label or note pills overlap each other (more than 25% of the smaller one)
//   error  a pill sits outside the scene, so it's clipped
//   error  the page scrolls sideways (something is wider than the screen)
//   error  a JavaScript error or a failed request in the console
//   warn   a pill's text is wider than its pill
//   warn   the step's caption is empty
// Needs Playwright (npm i -D playwright, or installed globally) and a Chromium: Playwright's own
// (npx playwright install chromium) or a local Chrome found automatically or given with --chrome.
// Reduced motion is emulated so frames are stable; the page makes no network calls.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve, join, basename } from "node:path";
import { execSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

export async function loadPlaywright() {
  const pick = m => (m && m.chromium ? m : m && m.default && m.default.chromium ? m.default : null);
  try { const m = pick(await import("playwright")); if (m) return m; } catch {}
  try {
    const root = execSync("npm root -g", { encoding: "utf8" }).trim();
    const req = createRequire(join(root, "noop.js"));
    const m = pick(await import(pathToFileURL(req.resolve("playwright")).href));
    if (m) return m;
  } catch {}
  console.error("Playwright isn't installed. Run: npm i -D playwright && npx playwright install chromium");
  process.exit(2);
}

export async function launch(pw, chrome) {
  const tries = [chrome, process.env.CHROME, undefined, "/usr/bin/google-chrome", "/usr/bin/chromium",
    "/usr/bin/chromium-browser", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "C:/Program Files/Google/Chrome/Application/chrome.exe"];
  for (const exe of tries) {
    if (exe && !existsSync(exe)) continue;
    try { return await pw.chromium.launch(exe ? { executablePath: exe, args: ["--no-sandbox"] } : { args: ["--no-sandbox"] }); }
    catch {}
  }
  console.error("No Chromium found. Run: npx playwright install chromium, or pass --chrome /path/to/chrome");
  process.exit(2);
}

export function args(argv, defaults) {
  const a = { ...defaults, _: [] };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k.startsWith("--") || /^-[a-z]$/.test(k)) {
      const key = k.replace(/^--?/, "");
      if (typeof defaults[key] === "boolean") a[key] = true;
      else a[key] = argv[++i];
    } else a._.push(k);
  }
  return a;
}

const CHECK = (fullView) => {
  const scene = document.getElementById("scene");
  const zoomed = fullView && scene.getAttribute("viewBox") && scene.getAttribute("viewBox").trim() !== fullView;
  const sr = scene.getBoundingClientRect();
  const vis = el => { let e = el; while (e && e !== scene) { const cs = getComputedStyle(e);
      if (cs.display === "none" || +cs.opacity < 0.05 || cs.visibility === "hidden") return false; e = e.parentElement; } return true; };
  const pills = [...scene.querySelectorAll(".pill")].filter(vis).map(p => {
    const r = p.querySelector("rect").getBoundingClientRect(), t = p.querySelector("text");
    return { text: t ? t.textContent : "", r, tw: t ? t.getBoundingClientRect().width : 0, note: p.classList.contains("note"),
             dim: p.classList.contains("dim") };
  });
  const out = [];
  for (let i = 0; i < pills.length; i++) {
    const a = pills[i];
    const off = a.r.left < sr.left - 1 || a.r.right > sr.right + 1 || a.r.top < sr.top - 1 || a.r.bottom > sr.bottom + 1;
    if (off && !(zoomed && a.dim))   // a zoomed camera leaves out-of-focus labels outside the frame on purpose
      out.push({ level: "error", what: `"${a.text}" is clipped by the edge of the scene` });
    if (a.tw > a.r.width - 4) out.push({ level: "warn", what: `"${a.text}" is wider than its pill` });
    for (let j = i + 1; j < pills.length; j++) {
      const b = pills[j];
      const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (w > 0 && h > 0) {
        const share = (w * h) / Math.min(a.r.width * a.r.height, b.r.width * b.r.height);
        if (share > 0.25) out.push({ level: "error", what: `"${a.text}" and "${b.text}" overlap (${Math.round(share * 100)}%)` });
      }
    }
  }
  if (document.documentElement.scrollWidth > innerWidth + 1)
    out.push({ level: "error", what: `the page scrolls sideways (${document.documentElement.scrollWidth}px wide on a ${innerWidth}px screen)` });
  const cap = document.getElementById("stepcap");
  if (cap && !cap.textContent.trim()) out.push({ level: "warn", what: "the step caption is empty" });
  return { issues: out, steps: document.querySelectorAll("#rail a").length };
};

async function main() {
  const a = args(process.argv.slice(2), { out: "", sizes: "390x844,844x390,1280x900", steps: "", dark: false, lang: "", chrome: "" });
  const page_ = a._[0];
  if (!page_ || !existsSync(page_)) { console.error("usage: node shoot.mjs lesson.html [--out DIR]"); process.exit(2); }
  const file = resolve(page_);
  const out = resolve(a.out || basename(file).replace(/\.html?$/, "") + "-shots");
  mkdirSync(out, { recursive: true });
  const pw = await loadPlaywright();
  const browser = await launch(pw, a.chrome);
  const report = { page: file, sizes: {}, errors: 0, warnings: 0 };
  const m = readFileSync(file, "utf8").match(/<svg[^>]*id="scene"[^>]*viewBox="([^"]+)"|<svg[^>]*viewBox="([^"]+)"[^>]*id="scene"/);
  const fullView = m ? (m[1] || m[2]).trim() : "";
  for (const size of a.sizes.split(",")) {
    const [w, h] = size.split("x").map(Number);
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2,
      reducedMotion: "reduce", colorScheme: a.dark ? "dark" : "light" });
    const page = await ctx.newPage();
    const consoleErrors = [];
    page.on("pageerror", e => consoleErrors.push(String(e)));
    page.on("console", m => { if (m.type() === "error") consoleErrors.push(m.text()); });
    const q = a.lang ? `?lang=${a.lang}` : "";
    await page.goto(pathToFileURL(file).href + q + "#step-1");
    await page.waitForTimeout(400);
    const n = await page.evaluate(() => document.querySelectorAll("#rail a").length);
    const steps = a.steps ? a.steps.split(",").map(Number) : Array.from({ length: n }, (_, i) => i + 1);
    const shots = [];
    report.sizes[size] = [];
    for (const k of steps) {
      await page.evaluate(s => { location.hash = "step-" + s; }, k);
      await page.waitForTimeout(350);
      const shot = join(out, `step-${String(k).padStart(2, "0")}-${size}.png`);
      await page.screenshot({ path: shot });
      const { issues } = await page.evaluate(CHECK, fullView);
      for (const e of consoleErrors.splice(0)) issues.push({ level: "error", what: `console: ${e.slice(0, 200)}` });
      report.sizes[size].push({ step: k, shot, issues });
      shots.push({ k, shot, issues });
      for (const i of issues) { report[i.level === "error" ? "errors" : "warnings"]++;
        console.log(`${i.level.padEnd(5)} ${size} step ${k}: ${i.what}`); }
    }
    // contact sheet: every step at this size on one image
    const cols = w > h ? 3 : 5;
    const cells = shots.map(s => `<figure><img src="${pathToFileURL(s.shot).href}"><figcaption>${s.k}${s.issues.some(i => i.level === "error") ? " ✗" : ""}</figcaption></figure>`).join("");
    const sheet = join(out, `contact-${size}.html`);
    writeFileSync(sheet, `<!doctype html><style>body{margin:0;background:#222;font:600 22px system-ui;color:#eee}
      main{display:grid;grid-template-columns:repeat(${cols},1fr);gap:12px;padding:12px}figure{margin:0}img{width:100%;display:block;border-radius:6px}
      figcaption{padding:4px 2px}</style><main>${cells}</main>`);
    const sp = await ctx.newPage();
    await sp.setViewportSize({ width: cols * (w > h ? 640 : 300), height: 600 });
    await sp.goto(pathToFileURL(sheet).href);
    await sp.waitForTimeout(300);
    await sp.screenshot({ path: join(out, `contact-${size}.png`), fullPage: true });
    await ctx.close();
  }
  await browser.close();
  writeFileSync(join(out, "report.json"), JSON.stringify(report, null, 2));
  console.log(`${report.errors} errors, ${report.warnings} warnings. Screenshots and contact sheets in ${out}`);
  console.log("Now look at the contact sheets yourself: checks catch collisions, not ugliness.");
  process.exit(report.errors ? 1 : 0);
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) main();
