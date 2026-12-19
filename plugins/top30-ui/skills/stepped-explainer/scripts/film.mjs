#!/usr/bin/env node
// Turn a built explainer page into a short video: the scene, counters and caption in a clean frame,
// stepping through the lesson with its motion running. For Reels/Shorts (9:16), feeds (1:1) or
// slides and YouTube (16:9).
//
//   node film.mjs lesson.html [-o lesson.mp4] [--format 9:16|1:1|16:9] [--per-step 3.5]
//                             [--steps 1,2,5] [--dark] [--lang ta] [--gif] [--chrome PATH]
//
// Each step stays on screen for --per-step seconds plus time to read its caption (about 4 words a
// second). Needs Playwright and a Chromium (see shoot.mjs) and ffmpeg. Output is H.264 MP4 with
// faststart; add --gif for a 12 fps GIF beside it. For platform loudness, music and captions, hand
// the MP4 to top30-motion's ship-video and free-sound skills.
import { existsSync, mkdtempSync, readdirSync, rmSync } from "node:fs";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { args, launch, loadPlaywright } from "./shoot.mjs";

const FORMATS = { "9:16": [540, 960], "1:1": [720, 720], "16:9": [960, 540] };

const FILM_CSS = (w, h) => {
  const wide = w > h;
  return `
html{zoom:2}html,body{overflow:hidden}
.top,.meta,.promise,.rotate,.lhead,.rail,#stepmore,#blocks,.src,#goals,details,.dock,
.scenebar button,#scorecard2{display:none!important}
.wrap{max-width:none!important;margin:0!important;height:${h}px;box-sizing:border-box;padding:${wide ? "22px 26px" : "26px 22px"}!important;
  display:grid!important;gap:14px;${wide ? "grid-template-columns:1.55fr 1fr;grid-template-rows:auto 1fr;" : "grid-template-rows:auto 1fr auto;"}}
#title{font-size:${wide ? 26 : 30}px!important;line-height:1.1;margin:0!important;${wide ? "grid-column:1/-1;" : ""}}
.stage{margin:0!important;display:flex;flex-direction:column;min-height:0}
svg.scene{flex:1;min-height:0;max-height:none!important;width:100%}
.lesson{margin:0!important;${wide ? "align-self:center;" : ""}}
#steptitle{font-size:${wide ? 26 : 28}px!important;margin:0 0 8px!important}
#stepcap{font-size:${wide ? 20 : 21}px!important;line-height:1.4}
.scenebar{justify-content:center}`;
};

async function main() {
  const a = args(process.argv.slice(2), { o: "", format: "9:16", "per-step": "3.5", steps: "", dark: false, lang: "",
    gif: false, chrome: "" });
  const page_ = a._[0];
  if (!page_ || !existsSync(page_)) { console.error("usage: node film.mjs lesson.html [-o out.mp4] [--format 9:16|1:1|16:9]"); process.exit(2); }
  if (!FORMATS[a.format]) { console.error(`--format must be one of ${Object.keys(FORMATS).join(", ")}`); process.exit(2); }
  try { execFileSync("ffmpeg", ["-version"], { stdio: "ignore" }); }
  catch { console.error("ffmpeg isn't on PATH; install it first (brew install ffmpeg / apt install ffmpeg)"); process.exit(2); }
  const file = resolve(page_);
  const out = resolve(a.o || file.replace(/\.html?$/, "") + `-${a.format.replace(":", "x")}.mp4`);
  const [w, h] = FORMATS[a.format];
  const tmp = mkdtempSync(join(tmpdir(), "film-"));
  const pw = await loadPlaywright();
  const browser = await launch(pw, a.chrome);
  // Video is recorded at CSS-pixel size, so render at full size and zoom the layout 2x (designed at w x h).
  const ctx = await browser.newContext({ viewport: { width: w * 2, height: h * 2 }, deviceScaleFactor: 1,
    colorScheme: a.dark ? "dark" : "light", recordVideo: { dir: tmp, size: { width: w * 2, height: h * 2 } } });
  const t0 = Date.now();
  const page = await ctx.newPage();
  await page.goto(pathToFileURL(file).href + (a.lang ? `?lang=${a.lang}` : "") + "#step-1");
  await page.addStyleTag({ content: FILM_CSS(w, h) });
  await page.waitForTimeout(700);
  const start = (Date.now() - t0) / 1000;
  const n = await page.evaluate(() => document.querySelectorAll("#rail a").length);
  const steps = a.steps ? a.steps.split(",").map(Number) : Array.from({ length: n }, (_, i) => i + 1);
  const per = parseFloat(a["per-step"]);
  let total = 0;
  for (const k of steps) {
    await page.evaluate(s => { location.hash = "step-" + s; }, k);
    const words = await page.evaluate(() => (document.getElementById("stepcap").textContent || "").split(/\s+/).filter(Boolean).length);
    const hold = per + words / 4 + (k === steps[steps.length - 1] ? 1.5 : 0);
    await page.waitForTimeout(hold * 1000);
    total += hold;
    process.stdout.write(`step ${k}: ${hold.toFixed(1)} s\n`);
  }
  await page.close();
  await ctx.close();
  await browser.close();
  const webm = readdirSync(tmp).find(f => f.endsWith(".webm"));
  if (!webm) { console.error("Playwright wrote no video"); process.exit(1); }
  const src = join(tmp, webm);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-ss", start.toFixed(2), "-i", src, "-t", total.toFixed(2),
    "-vf", `scale=${w * 2}:${h * 2}:flags=lanczos,fps=30,format=yuv420p`, "-c:v", "libx264", "-preset", "veryfast",
    "-crf", "20", "-movflags", "+faststart", "-an", out]);
  console.log(`wrote ${out} (${total.toFixed(1)} s, ${w * 2}x${h * 2})`);
  if (a.gif) {
    const gif = out.replace(/\.mp4$/, ".gif");
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", out, "-vf",
      `fps=12,scale=${Math.min(w, 540)}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`, gif]);
    console.log(`wrote ${gif}`);
  }
  rmSync(tmp, { recursive: true, force: true });
}

main();
