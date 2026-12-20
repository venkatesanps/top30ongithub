#!/usr/bin/env node
// Film a motion-explainer page frame by frame, or check its layout.
//
//   node film.mjs video.html [-o video.mp4] [--fps 30] [--scale 1] [--from 0] [--to END]
//                            [--audio voice.mp3] [--gif] [--chrome PATH]
//   node film.mjs video.html --check [--out shots/]     settled frame of every scene + checks + contact sheet
//   node film.mjs video.html --stills 2.5,10,31 [--out shots/]
//
// Filming seeks the page's clock to each frame's exact time (window.__seek) and captures it, so the
// video is smooth and identical on any machine, however slow. --scale 0.5 renders a quick draft.
// --audio muxes a voiceover or music track (AAC); the video keeps its own length.
// --check fails (exit 1) on items outside the frame, text cut off inside a card, and visible items
// overlapping by more than 8%, at each scene's settled moment just before it fades.
// Needs Playwright (npm i -D playwright, or global) with a Chromium or a local Chrome, and ffmpeg.
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { join, resolve, basename } from "node:path";
import { tmpdir } from "node:os";
import { execFileSync, execSync } from "node:child_process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

async function loadPlaywright() {
  const pick = m => (m && m.chromium ? m : m && m.default && m.default.chromium ? m.default : null);
  try { const m = pick(await import("playwright")); if (m) return m; } catch {}
  try {
    const root = execSync("npm root -g", { encoding: "utf8" }).trim();
    const m = pick(await import(pathToFileURL(createRequire(join(root, "noop.js")).resolve("playwright")).href));
    if (m) return m;
  } catch {}
  console.error("Playwright isn't installed. Run: npm i -D playwright && npx playwright install chromium");
  process.exit(2);
}

async function launch(pw, chrome) {
  for (const exe of [chrome, process.env.CHROME, undefined, "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "C:/Program Files/Google/Chrome/Application/chrome.exe"]) {
    if (exe && !existsSync(exe)) continue;
    try { return await pw.chromium.launch(exe ? { executablePath: exe, args: ["--no-sandbox"] } : { args: ["--no-sandbox"] }); } catch {}
  }
  console.error("No Chromium found. Run: npx playwright install chromium, or pass --chrome /path/to/chrome");
  process.exit(2);
}

function args(argv) {
  const a = { _: [], fps: "30", scale: "1", from: "0", to: "", audio: "", out: "", o: "", chrome: "", stills: "", gif: false, check: false };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (/^--?[a-z]/.test(k)) { const key = k.replace(/^--?/, ""); if (typeof a[key] === "boolean") a[key] = true; else a[key] = argv[++i]; }
    else a._.push(k);
  }
  return a;
}

async function open(browser, file, scale) {
  const probe = await browser.newPage();
  await probe.goto(pathToFileURL(file).href + "?film");
  const [W, H] = await probe.evaluate(() => [document.getElementById("stage").offsetWidth, document.getElementById("stage").offsetHeight]);
  await probe.close();
  const w = Math.round(W * scale / 2) * 2, h = Math.round(H * scale / 2) * 2;
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  await page.goto(pathToFileURL(file).href + "?film");
  await page.waitForFunction(() => typeof window.__seek === "function");
  await page.evaluate(() => document.fonts && document.fonts.ready);
  return { ctx, page, w, h, errors };
}

async function shot(page, cdp, path, t) {
  await page.evaluate(t => window.__seek(t), t);
  const { data } = await cdp.send("Page.captureScreenshot", { format: path.endsWith(".png") ? "png" : "jpeg", quality: 92 });
  writeFileSync(path, Buffer.from(data, "base64"));
}

async function sheet(browser, out, cells, cols, cw) {
  const html = join(out, "contact.html");
  writeFileSync(html, `<!doctype html><style>body{margin:0;background:#111;color:#eee;font:600 20px system-ui}main{display:grid;grid-template-columns:repeat(${cols},1fr);gap:10px;padding:10px}
    img{width:100%;display:block;border-radius:6px}figure{margin:0}figcaption{padding:4px}</style><main>${cells.map(c =>
    `<figure><img src="${pathToFileURL(c.path).href}"><figcaption>${c.label}</figcaption></figure>`).join("")}</main>`);
  const p = await browser.newPage({ viewport: { width: cols * cw, height: 400 } });
  await p.goto(pathToFileURL(html).href);
  await p.waitForTimeout(300);
  await p.screenshot({ path: join(out, "contact.png"), fullPage: true });
  await p.close();
}

async function main() {
  const a = args(process.argv.slice(2));
  const page_ = a._[0];
  if (!page_ || !existsSync(page_)) { console.error("usage: node film.mjs video.html [-o out.mp4] | --check | --stills T,T"); process.exit(2); }
  const file = resolve(page_);
  const pw = await loadPlaywright();
  const browser = await launch(pw, a.chrome);
  const scale = parseFloat(a.scale);
  const { ctx, page, w, h, errors } = await open(browser, file, a.check || a.stills ? Math.min(scale, 0.5) : scale);
  const cdp = await ctx.newCDPSession(page);
  const dur = await page.evaluate(() => window.__duration);
  const scenes = await page.evaluate(() => window.__scenes);

  if (a.check || a.stills) {
    const out = resolve(a.out || basename(file).replace(/\.html?$/, "") + "-shots");
    mkdirSync(out, { recursive: true });
    const times = a.stills ? a.stills.split(",").map(Number).map((t, i) => ({ t, label: `t=${t}s` }))
      : scenes.map((s, i) => ({ t: +(s.start + Math.max(0.2, s.dur - 0.6)).toFixed(2), label: `scene ${i + 1}` }));
    const cells = [];
    let fails = 0;
    for (const [i, x] of times.entries()) {
      const path = join(out, `${a.stills ? "still" : "scene"}-${String(i + 1).padStart(2, "0")}.png`);
      await shot(page, cdp, path, x.t);
      cells.push({ path, label: x.label });
      if (!a.check) continue;
      const L = await page.evaluate(() => window.__layout());
      const S = L.stage, vis = L.items.filter(r => r.w != null && r.op > 0.5);
      const issues = [];
      if (S.x < -1 || S.y < -1 || S.x + S.w > L.view.w + 1 || S.y + S.h > L.view.h + 1) issues.push("the stage doesn't fit the window (layout bug)");
      for (const r of L.items) if (r.overflow) issues.push(`text cut off: "${r.overflow}"`);
      for (const r of vis) if (r.x < S.x - 1 || r.y < S.y - 1 || r.x + r.w > S.x + S.w + 1 || r.y + r.h > S.y + S.h + 1)
        issues.push(`an item at ${Math.round((r.x - S.x) / S.w * 100)}%,${Math.round((r.y - S.y) / S.h * 100)}% runs outside the frame`);
      for (let p = 0; p < vis.length; p++) for (let q = p + 1; q < vis.length; q++) {
        const A = vis[p], B = vis[q];
        const ow = Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x), oh = Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y);
        if (ow > 0 && oh > 0 && ow * oh / Math.min(A.w * A.h, B.w * B.h) > 0.08) issues.push(`two items overlap by ${Math.round(ow * oh / Math.min(A.w * A.h, B.w * B.h) * 100)}%`);
      }
      for (const e of errors.splice(0)) issues.push(`console: ${e.slice(0, 160)}`);
      for (const s of issues) console.log(`error ${x.label} (t=${x.t}s): ${s}`);
      fails += issues.length;
    }
    await sheet(browser, out, cells, w > h ? 3 : 4, w > h ? 640 : 300);
    console.log(a.check ? `${fails} errors. Settled frames and contact.png in ${out}` : `stills and contact.png in ${out}`);
    if (a.check) console.log("Look at contact.png yourself: the checks catch collisions, not a weak story.");
    await browser.close();
    process.exit(a.check && fails ? 1 : 0);
  }

  try { execFileSync("ffmpeg", ["-version"], { stdio: "ignore" }); }
  catch { console.error("ffmpeg isn't on PATH; install it first"); process.exit(2); }
  const fps = parseInt(a.fps, 10), t0 = parseFloat(a.from), t1 = a.to ? parseFloat(a.to) : dur;
  const out = resolve(a.o || a.out || file.replace(/\.html?$/, ".mp4"));
  const tmp = mkdtempSync(join(tmpdir(), "motion-"));
  const n = Math.round((t1 - t0) * fps);
  const started = Date.now();
  for (let i = 0; i < n; i++) {
    await shot(page, cdp, join(tmp, `f${String(i).padStart(6, "0")}.jpg`), t0 + i / fps);
    if (i % (fps * 5) === 0) process.stdout.write(`\r${Math.round(i / n * 100)}% (${(i / fps).toFixed(0)} of ${(n / fps).toFixed(0)} s)`);
  }
  await browser.close();
  process.stdout.write(`\r100% in ${((Date.now() - started) / 1000).toFixed(0)} s\n`);
  const enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"];
  const input = ["-framerate", String(fps), "-i", join(tmp, "f%06d.jpg")];
  if (a.audio) execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...input, "-i", resolve(a.audio), "-map", "0:v", "-map", "1:a",
    ...enc, "-c:a", "aac", "-b:a", "192k", "-t", String(n / fps), out]);
  else execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...input, ...enc, out]);
  console.log(`wrote ${out} (${(n / fps).toFixed(1)} s, ${w}x${h}, ${fps} fps${a.audio ? ", with audio" : ""})`);
  if (a.gif) {
    const gif = out.replace(/\.mp4$/, ".gif");
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", out, "-vf",
      `fps=12,scale=${Math.min(w, 720)}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`, gif]);
    console.log(`wrote ${gif}`);
  }
  rmSync(tmp, { recursive: true, force: true });
}

main();
