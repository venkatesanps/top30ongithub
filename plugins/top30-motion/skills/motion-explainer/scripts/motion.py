#!/usr/bin/env python3
"""Build motion-graphics explainer videos from a JSON spec: dark flat UI cards that grow open, code
and lists that arrive line by line, arrows that draw, counters that count, checkmarks that pop,
node graphs and file-card sequences. Output is one self-contained HTML page that plays the video
and can be filmed frame by frame (film.mjs). Standard library only.

  motion.py new [-o video.json]          a starter spec to edit
  motion.py lint video.json              structure, timing, text length, frame bounds, overlaps
  motion.py build video.json -o v.html   the playable page (also what film.mjs records)
  motion.py script video.json [-o v.srt] narration timed to the scenes, as SRT, from each scene's "say"
  motion.py icons [WORD]                 icon names (Lucide, ISC licence), tones and item types
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = json.loads((HERE / "icons.json").read_text()) if (HERE / "icons.json").exists() else {}
FORMATS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
TONES = {"green": "#3ecf8e", "red": "#f2555a", "amber": "#f5b83d", "blue": "#4c9aff", "violet": "#b36bff",
         "teal": "#2fc4b2", "orange": "#ff8a4c", "pink": "#ff5fa2", "muted": "#9aa0a6"}
THEMES = {
    "ink": {"bg": "#1c1d20", "card": "#26282c", "bar": "#33363b", "line": "#45484e", "ink": "#e8e9eb",
            "muted": "#9aa0a6", "code": "#1f2124"},
    "paper": {"bg": "#f4f1ea", "card": "#ffffff", "bar": "#ebe6dc", "line": "#d8d0c2", "ink": "#24211d",
              "muted": "#6f675d", "code": "#faf8f3"},
}
TYPES = ("title", "window", "card", "agent", "person", "icon", "arrow", "graph", "counter", "badge", "bubble", "text",
         "chips")
BODIES = ("code", "list", "checklist", "table", "input", "tree", "text", "chat")
ENTERS = ("grow", "fade-up", "pop", "fade", "slide-left", "slide-right", "draw", "none")
ACTIONS = ("tint", "move", "check", "cross", "strike", "highlight", "dim", "exit", "focus")
SIZES = {"title": [1400, 280], "window": [640, 400], "card": [150, 190], "agent": [130, 140], "person": [120, 140],
         "icon": [130, 140], "bubble": [460, 110], "counter": [380, 150], "graph": [760, 420], "text": [1200, 110],
         "chips": [900, 300]}
WPS = 2.6  # narration words per second


def badge_size(it):
    return [int(len(it.get("text", "")) * 14 + 96), 64]


def size_of(it):
    if it.get("size"):
        return list(it["size"])
    if it["type"] == "badge":
        return badge_size(it)
    return list(SIZES.get(it["type"], [200, 120]))


def words(s):
    return len(re.findall(r"\S+", s or ""))


def resolve(spec):
    """Fill defaults: scene durations and starts, item sizes, auto layout, enter times, auto arrows."""
    W, H = FORMATS.get(spec.get("format", "16:9"), FORMATS["16:9"])
    out = {"W": W, "H": H, "title": spec.get("title", "Untitled"), "brand": spec.get("brand", ""),
           "theme": THEMES.get(spec.get("theme", "ink"), THEMES["ink"]), "themeName": spec.get("theme", "ink"),
           "tones": TONES, "scenes": []}
    t0 = 0.0
    for si, sc in enumerate(spec.get("scenes", [])):
        items = [dict(it) for it in sc.get("items", [])]
        for i, it in enumerate(items):
            it.setdefault("id", f"s{si}i{i}")
            if it["type"] != "arrow":
                it["size"] = size_of(it)
                if it["type"] == "title" and "size" not in sc["items"][i]:
                    it["size"] = [min(it["size"][0], W - 160), it["size"][1]]
        # auto layout for items without "at"
        lay = sc.get("layout")
        flow = [it for it in items if it["type"] != "arrow" and "at" not in it]
        if flow:
            gap = sc.get("gap", 110)
            if lay == "column":
                total = sum(it["size"][1] for it in flow) + gap * (len(flow) - 1)
                y = H / 2 - total / 2 + sc.get("y", 0)
                for it in flow:
                    it["at"] = [W / 2 + sc.get("x", 0), y + it["size"][1] / 2]
                    y += it["size"][1] + gap
            else:
                total = sum(it["size"][0] for it in flow) + gap * (len(flow) - 1)
                x = W / 2 - total / 2 + sc.get("x", 0)
                for it in flow:
                    it["at"] = [x + it["size"][0] / 2, H / 2 + sc.get("y", 0)]
                    x += it["size"][0] + gap
            if sc.get("connect"):
                for a, b in zip(flow, flow[1:]):
                    items.append({"type": "arrow", "from": a["id"], "to": b["id"], "id": f"auto-{a['id']}-{b['id']}"})
        # enter times
        t = 0.3
        byid = {it["id"]: it for it in items}
        for it in items:
            if it["type"] == "arrow":
                continue
            if "enter" not in it:
                it["enter"] = round(t, 2)
            t = max(t, it["enter"]) + it.get("hold", 0.7)
        for it in items:
            if it["type"] == "arrow" and "enter" not in it:
                a, b = byid.get(it.get("from"), {}), byid.get(it.get("to"), {})
                it["enter"] = round(max(a.get("enter", 0) + 0.35, b.get("enter", 0) - 0.3), 2)
        last = 0.0
        for it in items:
            last = max(last, it.get("enter", 0) + body_len(it))
            for ac in it.get("then", []):
                last = max(last, ac.get("at", 0) + 0.6)
        dur = sc.get("duration") or round(max(3.0, last + 1.4, words(sc.get("say")) / WPS + 0.8), 2)
        out["scenes"].append({"start": round(t0, 3), "dur": dur, "items": items, "say": sc.get("say", ""),
                              "caption": sc.get("caption", ""), "fade": sc.get("fade", 0.45)})
        t0 += dur
    out["duration"] = round(t0, 3)
    return out


def body_len(it):
    """Seconds an item needs after it enters to finish revealing its contents."""
    b = it.get("body") or {}
    kind = b.get("type")
    if it["type"] == "window":
        rows = len(b.get("lines") or b.get("items") or b.get("rows") or [])
        gap = b.get("gap", 0.09 if kind == "code" else 0.16)
        extra = 0
        if kind == "input":
            extra = len(b.get("text", "")) / 28
        if kind == "chat":
            extra = len(b.get("you", "")) / 28 + 0.3
            rows = len(b.get("reply", []))
        foot = 1.3 if it.get("footer") else 0
        return 0.45 + extra + rows * gap + 0.4 + foot
    if it["type"] == "graph":
        return 0.3 + len(it.get("nodes", [])) * it.get("gap", 0.15) + 0.5
    if it["type"] == "chips":
        return 0.3 + len(it.get("items", [])) * it.get("gap", 0.08) + 0.3
    if it["type"] == "counter":
        return 0.2 + it.get("count_for", 1.2)
    return 0.5


def lint(spec):
    errors, warns = [], []
    fmt = spec.get("format", "16:9")
    if fmt not in FORMATS:
        errors.append(f"format must be one of {', '.join(FORMATS)}")
    if spec.get("theme", "ink") not in THEMES:
        errors.append(f"theme must be one of {', '.join(THEMES)}")
    if not spec.get("scenes"):
        errors.append("no scenes")
        return errors, warns
    r = resolve(spec)
    W, H = r["W"], r["H"]
    for si, (raw, sc) in enumerate(zip(spec["scenes"], r["scenes"]), 1):
        where = f"scene {si}"
        ids = [it.get("id") for it in raw.get("items", []) if it.get("id")]
        if len(ids) != len(set(ids)):
            errors.append(f"{where}: duplicate item ids")
        if not raw.get("items"):
            errors.append(f"{where}: no items")
        real = [it for it in sc["items"] if it["type"] != "arrow"]
        if len(real) > 9:
            warns.append(f"{where}: {len(real)} items; more than 9 on screen is hard to follow, split the scene")
        if raw.get("duration") and not 1.5 <= raw["duration"] <= 25:
            errors.append(f"{where}: duration {raw['duration']} s; keep scenes between 1.5 and 25 s")
        need = words(raw.get("say")) / WPS
        if raw.get("duration") and need > raw["duration"] + 0.3:
            errors.append(f"{where}: the narration needs about {need:.1f} s but the scene lasts {raw['duration']} s")
        if raw.get("say") and words(raw["say"]) > 60:
            warns.append(f"{where}: {words(raw['say'])} words of narration; over 60 in one scene loses people")
        byid = {it["id"]: it for it in sc["items"]}
        boxes = []
        for it in sc["items"]:
            t = it.get("type")
            name = f"{where} item {it['id']}"
            if t not in TYPES:
                errors.append(f"{name}: type must be one of {', '.join(TYPES)}")
                continue
            if it.get("enter", 0) > sc["dur"] - 0.3:
                errors.append(f"{name}: enters at {it['enter']} s, after the scene ends ({sc['dur']} s)")
            if it.get("style") and it["style"] not in ENTERS:
                errors.append(f"{name}: style must be one of {', '.join(ENTERS)}")
            for key in ("tone",):
                if it.get(key) and it[key] not in TONES:
                    errors.append(f"{name}: tone must be one of {', '.join(TONES)}")
            if it.get("icon") and it["icon"] not in ICONS:
                errors.append(f"{name}: unknown icon {it['icon']!r}; run `motion.py icons {it['icon'].split('-')[0]}`")
            for ac in it.get("then", []):
                if ac.get("do") not in ACTIONS:
                    errors.append(f"{name}: action must be one of {', '.join(ACTIONS)}")
                if ac.get("at", 0) < it.get("enter", 0):
                    errors.append(f"{name}: action {ac.get('do')} at {ac.get('at')} s happens before the item enters")
                if ac.get("at", 0) > sc["dur"]:
                    errors.append(f"{name}: action {ac.get('do')} at {ac.get('at')} s is after the scene ends")
                if ac.get("tone") and ac["tone"] not in TONES:
                    errors.append(f"{name}: action tone must be one of {', '.join(TONES)}")
            if t == "arrow":
                for end in ("from", "to"):
                    if it.get(end) not in byid:
                        errors.append(f"{name}: arrow {end} {it.get(end)!r} isn't an item in this scene")
                continue
            if t == "window":
                b = it.get("body") or {}
                if b and b.get("type") not in BODIES:
                    errors.append(f"{name}: body type must be one of {', '.join(BODIES)}")
                if len(it.get("title", "")) > 40:
                    warns.append(f"{name}: window title over 40 characters gets cut off")
                if b.get("type") == "code" and len(b.get("lines", [])) > 14:
                    warns.append(f"{name}: more than 14 code lines won't be readable; show the part that matters")
                if b.get("type") in ("list", "checklist", "tree") and len(b.get("items", [])) > 10:
                    warns.append(f"{name}: more than 10 rows; show fewer")
            if t in ("title", "text") and len(it.get("text", "")) > 70:
                warns.append(f"{name}: over 70 characters of on-screen text; say it instead")
            if t == "graph":
                nids = {n.get("id") for n in it.get("nodes", [])}
                for e in it.get("edges", []):
                    if e[0] not in nids or e[1] not in nids:
                        errors.append(f"{name}: edge {e} names a node that doesn't exist")
            (x, y), (w, h) = it["at"], it["size"]
            pad = 16
            if x - w / 2 < pad or x + w / 2 > W - pad or y - h / 2 < pad or y + h / 2 > H - pad:
                errors.append(f"{name}: sits partly outside the {W}x{H} frame (centre {x:.0f},{y:.0f}, size {w}x{h})")
            moved = any(a.get("do") in ("move", "exit") for a in it.get("then", []))
            boxes.append((name, x - w / 2, y - h / 2, x + w / 2, y + h / 2, moved))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ow = min(a[3], b[3]) - max(a[1], b[1])
                oh = min(a[4], b[4]) - max(a[2], b[2])
                if ow > 0 and oh > 0 and not (a[5] or b[5]):
                    share = ow * oh / min((a[3] - a[1]) * (a[4] - a[2]), (b[3] - b[1]) * (b[4] - b[2]))
                    if share > 0.08:
                        warns.append(f"{a[0]} and {b[0].split(' item ')[1]} overlap ({share:.0%}); move one or give it a move action")
    if r["duration"] > 240:
        warns.append(f"the video runs {r['duration']:.0f} s; social platforms favour under 90 s")
    return errors, warns


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{__VARS__}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);overflow:hidden;
font-family:Inter,"Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif}
#view{position:fixed;inset:0 0 56px 0;overflow:hidden}
body.film #view{inset:0}
#stage{position:absolute;left:50%;top:50%;width:__W__px;height:__H__px;transform-origin:center;background:var(--bg);overflow:hidden}
.scene{position:absolute;inset:0;display:none}
.scene>svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.it{position:absolute;will-change:transform,opacity}
.mono{font-family:"JetBrains Mono","SF Mono",Menlo,Consolas,"Liberation Mono",monospace}
.ico{display:inline-block;width:1em;height:1em;vertical-align:-.14em}
.ico svg{width:100%;height:100%;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.brand{position:absolute;top:26px;right:34px;font:600 22px/1 inherit;color:var(--muted);letter-spacing:.01em;z-index:5}
.cap{position:absolute;left:50%;bottom:44px;transform:translateX(-50%);max-width:80%;text-align:center;font-size:34px;
 line-height:1.3;background:rgba(0,0,0,.55);color:#fff;padding:10px 22px;border-radius:12px;z-index:6}
/* window */
.win{background:color-mix(in srgb,var(--tc,var(--card)) calc(var(--tint,0)*26%),var(--card));
 border:1.5px solid color-mix(in srgb,var(--tc,var(--line)) calc(var(--tint,0)*100%),var(--line));border-radius:12px;overflow:hidden;
 box-shadow:0 0 0 calc(var(--glow,0)*6px) color-mix(in srgb,var(--gc,#4c9aff) 35%,transparent);display:flex;flex-direction:column}
.win .bar{height:44px;flex:none;background:var(--bar);display:flex;align-items:center;gap:10px;padding:0 16px;font-size:19px;
 color:var(--ink);border-bottom:1px solid var(--line)}
.win .dots{display:flex;gap:7px}.win .dots i{width:11px;height:11px;border-radius:50%;background:#ff5f57}
.win .dots i:nth-child(2){background:#febc2e}.win .dots i:nth-child(3){background:#28c840}
.win .ttl{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.win .body{flex:1;padding:18px 22px;position:relative;overflow:hidden;font-size:22px}
.row{position:relative;display:flex;align-items:center;gap:12px;min-height:34px;padding:2px 8px;border-radius:6px}
.row .v{margin-left:auto;font-variant-numeric:tabular-nums;color:var(--green)}
.row .barw{width:32%;height:10px;border-radius:5px;background:color-mix(in srgb,var(--line) 60%,transparent);overflow:hidden;flex:none}
.row .barw b{display:block;height:100%;width:0;background:var(--green);border-radius:5px}
.row .strike{position:absolute;left:6px;top:50%;height:2px;background:var(--red);width:0}
.row.miss{border:1.5px dashed var(--red);color:var(--red);justify-content:center}
.code .row{min-height:30px;font-size:20px;white-space:pre;gap:18px}.code .ln{color:var(--muted);width:26px;text-align:right;flex:none}
.code .kw{color:var(--violet)}.code .str{color:var(--green)}.code .cm{color:var(--muted)}.code .fn{color:var(--blue)}
.chk{width:24px;height:24px;border-radius:6px;border:2px solid var(--muted);flex:none;display:grid;place-items:center;font-size:16px}
.chk.on{background:var(--green);border-color:var(--green);color:#10291c}
.note{color:var(--muted);margin-left:auto;font-size:19px}
table.tb{width:100%;border-collapse:collapse;font-size:20px}table.tb td,table.tb th{border:1px solid var(--line);padding:8px 12px;text-align:left}
table.tb th{color:var(--muted);font-weight:600;background:color-mix(in srgb,var(--bar) 60%,transparent)}
.inp{border:1.5px solid var(--blue);border-radius:8px;padding:10px 14px;min-height:48px;font-size:22px;background:var(--code)}
.caret{display:inline-block;width:2px;height:1em;background:var(--ink);vertical-align:-.15em;margin-left:2px}
.foot{position:absolute;right:20px;bottom:14px;font-size:34px;font-weight:600;font-variant-numeric:tabular-nums}
.corner{position:absolute;top:-22px;right:-22px;width:56px;height:56px;border-radius:50%;display:grid;place-items:center;
 font-size:32px;color:#0f1a14;transform:scale(0);z-index:3}
/* tiles, cards */
.tile{display:flex;flex-direction:column;align-items:center;gap:10px}
.tile .sq{width:96px;height:96px;border-radius:18px;display:grid;place-items:center;font-size:50px;
 border:2px solid var(--tc);background:color-mix(in srgb,var(--tc) 18%,var(--card));color:var(--tc)}
.tile.person .sq{background:transparent;border:none;font-size:72px}
.tile .lb{font-size:22px;color:var(--ink);white-space:nowrap}
.fcard{background:var(--card);border:1.5px solid var(--line);border-radius:12px;display:flex;flex-direction:column;align-items:center;
 justify-content:center;gap:12px;padding:14px;color:var(--tc)}
.fcard .ic{font-size:46px}.fcard .lb{font-size:17px;color:var(--ink)}.fcard .ln2{width:70%;height:6px;border-radius:3px;background:var(--tc);opacity:.8}
.fcard .ln2+.ln2{width:45%;opacity:.5}
.num{position:absolute;left:50%;bottom:-62px;transform:translateX(-50%);width:42px;height:42px;border-radius:50%;
 border:2px solid var(--green);color:var(--green);display:grid;place-items:center;font-weight:700;font-size:21px}
.badge{display:flex;align-items:center;justify-content:center;gap:12px;border-radius:14px;font-size:26px;font-weight:600;
 border:2px solid var(--tc);color:var(--tc);background:color-mix(in srgb,var(--tc) 14%,var(--card))}
.bubble{display:flex;align-items:center;justify-content:center;text-align:center;padding:14px 22px;border-radius:16px;font-size:26px;
 border:2px solid var(--tc);background:color-mix(in srgb,var(--tc) 12%,var(--card))}
.bubble:after{content:"";position:absolute;left:46px;bottom:-14px;width:22px;height:22px;background:inherit;border-right:2px solid var(--tc);
 border-bottom:2px solid var(--tc);transform:rotate(45deg)}
.counter{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.counter .n{font-size:84px;font-weight:700;color:var(--tc);font-variant-numeric:tabular-nums;line-height:1}
.counter .l{font-size:24px;color:var(--muted);margin-top:10px}
.title{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:16px}
.title h1{margin:0;font-size:64px;font-weight:700;letter-spacing:-.01em}.title p{margin:0;font-size:28px;color:var(--muted)}
.title .repo{font-size:22px;color:var(--muted);display:flex;gap:18px;align-items:center}.title .star{color:var(--amber)}
.text{display:flex;align-items:center;justify-content:center;text-align:center;font-size:46px;font-weight:600;color:var(--tc)}
.chips{display:flex;flex-wrap:wrap;gap:14px;align-content:center;justify-content:center}
.chip{display:flex;align-items:center;gap:10px;padding:12px 18px;border-radius:12px;border:1.5px solid var(--line);background:var(--card);
 font-size:21px}.chip .ico{color:var(--tc);font-size:26px}
.gnode{position:absolute;transform:translate(-50%,-50%);padding:10px 20px;border-radius:10px;border:2px solid var(--tc);
 background:color-mix(in srgb,var(--tc) 14%,var(--card));font-size:22px;white-space:nowrap}
.gnode.dot{width:46px;height:46px;padding:0;border-radius:50%;background:var(--tc)}
/* player */
#ctl{position:fixed;left:0;right:0;bottom:0;height:56px;display:flex;align-items:center;gap:14px;padding:0 16px;
 background:#111;color:#ddd;font:14px system-ui}#ctl button{background:#2a2a2a;color:#eee;border:1px solid #444;border-radius:8px;padding:6px 14px;font:inherit;cursor:pointer}
#ctl input{flex:1}body.film #ctl{display:none}
@media (prefers-reduced-motion:reduce){.caret{display:none}}
</style></head><body>
<div id="view"><div id="stage" role="img" aria-label="__TITLE__"></div></div>
<div id="ctl"><button id="pp" aria-label="Play or pause">Pause</button><span id="tm">0:00</span>
<input id="scrub" type="range" min="0" max="1000" value="0" aria-label="Seek"><span id="sc"></span></div>
<script>
const S=__SPEC__, ICONS=__ICONS__, W=S.W, H=S.H;
const stage=document.getElementById("stage");
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), prog=(t,s,l)=>l<=0?(t>=s?1:0):clamp((t-s)/l,0,1);
const eo=p=>1-Math.pow(1-p,3), eio=p=>p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;
const back=p=>{const c=1.70158,c3=c+1;return p<=0?0:1+c3*Math.pow(p-1,3)+c*Math.pow(p-1,2);};
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const ico=n=>ICONS[n]?`<span class="ico"><svg viewBox="0 0 24 24">${ICONS[n]}</svg></span>`:"";
const tone=n=>S.tones[n]||n||S.tones.blue;
const fmt=n=>Math.round(n).toLocaleString("en-US");
function hl(line){ // tiny one-pass highlighter: comments, strings, keywords, calls (never re-scans its own markup)
  const re=/(\/\/.*$|#.*$|--.*$)|("[^"]*"|'[^']*')|\b(const|let|var|function|return|if|else|for|while|import|from|export|async|await|def|class|select|where|insert|into|values|merge|using|when|matched|then|update|set|on|and|not|null|true|false|SELECT|FROM|WHERE|INSERT|INTO|VALUES|MERGE|USING|WHEN|MATCHED|THEN|UPDATE|SET|ON|AND|NOT|NULL)\b|\b([A-Za-z_]\w*)(?=\()/g;
  let out="",last=0,m;
  while((m=re.exec(line))){
    if(!m[0]){re.lastIndex++;continue;}
    const c=m[1]?"cm":m[2]?"str":m[3]?"kw":"fn";
    out+=esc(line.slice(last,m.index))+`<span class="${c}">${esc(m[0])}</span>`;last=re.lastIndex;}
  return out+esc(line.slice(last));}
function rows(b){
  const k=b.type;
  if(k==="code")return (b.lines||[]).map((l,i)=>`<div class="row" data-r="${i}"><span class="ln">${i+1}</span><span>${hl(l)}</span></div>`).join("");
  if(k==="list")return (b.items||[]).map((r,i)=>{r=typeof r==="string"?{text:r}:r;return `<div class="row" data-r="${i}">${ico(r.icon||"")}<span>${esc(r.text)}</span>${r.value!=null?`<span class="v" style="color:${tone(r.tone||"green")}">${esc(r.value)}</span>`:""}${r.bar!=null?`<span class="barw"><b data-bar="${r.bar}" style="background:${tone(r.tone||"green")}"></b></span>`:""}<span class="strike"></span></div>`}).join("");
  if(k==="checklist")return (b.items||[]).map((r,i)=>{r=typeof r==="string"?{text:r}:r;return r.state==="missing"?`<div class="row miss" data-r="${i}">${esc(r.text||"?")}</div>`:`<div class="row" data-r="${i}"><span class="chk ${r.state==="done"?"on":""}">${r.state==="done"?"✓":""}</span><span>${esc(r.text)}</span>${r.note?`<span class="note">${esc(r.note)}</span>`:""}<span class="strike"></span></div>`}).join("");
  if(k==="tree")return (b.items||[]).map((r,i)=>{r=typeof r==="string"?{text:r}:r;const d=(r.text.match(/^\s*/)[0].length);const t=r.text.trim();const dir=t.endsWith("/");
    const mk=r.mark==="x"?`<span class="v" style="color:var(--red)">✕</span>`:r.mark==="check"?`<span class="v">✓</span>`:r.mark?`<span class="v" style="color:var(--muted)">${esc(r.mark)}</span>`:"";
    return `<div class="row" data-r="${i}" style="padding-left:${8+d*14}px">${ico(dir?"folder":"file-text")}<span>${esc(t)}</span>${mk}<span class="strike"></span></div>`}).join("");
  if(k==="table"){const h=(b.columns||[]).map(c=>`<th>${esc(c)}</th>`).join("");
    return `<table class="tb"><tr>${h}</tr>${(b.rows||[]).map((r,i)=>`<tr class="row" data-r="${i}" style="display:table-row">${r.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</table>`;}
  if(k==="input")return `<div class="inp" data-type="${esc(b.text)}"><span class="typed"></span><span class="caret"></span></div>`;
  if(k==="chat")return `<div class="row" data-r="-1" style="gap:14px"><span style="font-size:34px;color:var(--amber)">${ico("user")}</span><div class="inp" style="flex:1" data-type="${esc(b.you)}"><span class="typed"></span><span class="caret"></span></div></div>`+
    (b.reply||[]).map((l,i)=>`<div class="row" data-r="${i}" style="color:${i===0?"var(--ink)":"var(--muted)"}">${i===0?`<span style="color:var(--orange)">${ico("sparkles")}</span>`:""}<span>${esc(l)}</span></div>`).join("");
  return (b.lines||[b.text||""]).map((l,i)=>`<div class="row" data-r="${i}">${esc(l)}</div>`).join("");}
function make(it){
  const d=document.createElement("div");d.className="it";const [w,h]=it.size||[0,0];
  d.style.width=w+"px";d.style.height=h+"px";d.style.setProperty("--tc",tone(it.tone));
  const T=it.type;
  if(T==="window"){const b=it.body||{};d.innerHTML=`<div class="win" style="width:100%;height:100%"><div class="bar"><span class="dots"><i></i><i></i><i></i></span>${ico(it.icon||"")}<span class="ttl">${esc(it.title||"")}</span></div><div class="body ${b.type==="code"?"code mono":""}" ${b.type==="code"?'style="background:var(--code)"':""}>${rows(b)}</div></div>${it.footer?`<div class="foot" style="color:${tone(it.footer.tone||"green")}"></div>`:""}`;}
  else if(T==="card")d.innerHTML=`<div class="fcard" style="width:100%;height:100%"><span class="ic">${ico(it.icon||"file-code")}</span><span class="lb mono">${esc(it.label||"")}</span><span class="ln2"></span><span class="ln2"></span></div>`;
  else if(T==="agent"||T==="icon"||T==="person"){if(T==="agent"&&!it.tone)d.style.setProperty("--tc",tone("orange"));if(T==="person"&&!it.tone)d.style.setProperty("--tc",tone("amber"));
    d.innerHTML=`<div class="tile ${T}"><div class="sq">${ico(it.icon||(T==="agent"?"sparkles":T==="person"?"user":"box"))}</div><div class="lb">${esc(it.label||(T==="agent"?"Agent":T==="person"?"You":""))}</div></div>`;}
  else if(T==="badge"){if(!it.tone)d.style.setProperty("--tc",tone("green"));d.innerHTML=`<div class="badge" style="width:100%;height:100%">${ico(it.icon||"")}<span>${esc(it.text)}</span></div>`;}
  else if(T==="bubble"){if(!it.tone)d.style.setProperty("--tc",tone("amber"));d.innerHTML=`<div class="bubble" style="width:100%;height:100%;position:relative">${esc(it.text)}</div>`;}
  else if(T==="counter"){if(!it.tone)d.style.setProperty("--tc",tone("green"));d.innerHTML=`<div class="counter" style="width:100%;height:100%"><div class="n"></div><div class="l">${esc(it.label||"")}</div></div>`;}
  else if(T==="title")d.innerHTML=`<div class="title" style="width:100%;height:100%"><h1>${esc(it.text)}</h1>${it.sub?`<p>${esc(it.sub)}</p>`:""}${it.repo?`<div class="repo">${ico("git-branch")}<span>${esc(it.repo)}</span>${it.stars!=null?`<span class="star">★ <span class="stars"></span></span>`:""}</div>`:""}</div>`;
  else if(T==="text"){if(!it.tone)d.style.setProperty("--tc","var(--ink)");d.innerHTML=`<div class="text" style="width:100%;height:100%">${ico(it.icon||"")}${esc(it.text)}</div>`;}
  else if(T==="chips")d.innerHTML=`<div class="chips" style="width:100%;height:100%">${(it.items||[]).map((c,i)=>{c=typeof c==="string"?{text:c}:c;return `<span class="chip" data-r="${i}" style="--tc:${tone(c.tone||it.tone||"blue")}">${ico(c.icon||"")}${esc(c.text)}</span>`}).join("")}</div>`;
  else if(T==="graph"){d.innerHTML=(it.nodes||[]).map((n,i)=>`<div class="gnode ${n.label?"":"dot"}" data-n="${i}" style="left:${w/2+n.at[0]}px;top:${h/2+n.at[1]}px;--tc:${tone(n.tone||it.tone||"green")}">${esc(n.label||"")}</div>`).join("");}
  if(it.num!=null)d.insertAdjacentHTML("beforeend",`<div class="num">${esc(it.num)}</div>`);
  d.insertAdjacentHTML("beforeend",`<div class="corner"></div>`);
  return d;}
const SCENES=S.scenes.map((sc,si)=>{
  const el=document.createElement("div");el.className="scene";
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox",`0 0 ${W} ${H}`);
  svg.innerHTML=`<defs>${Object.entries(S.tones).map(([k,c])=>`<marker id="ah${si}-${k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="${c}"/></marker>`).join("")}<marker id="ah${si}-ink" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" style="fill:var(--muted)"/></marker></defs>`;
  el.appendChild(svg);
  const items=sc.items.map(it=>{
    if(it.type==="arrow"){const p=document.createElementNS("http://www.w3.org/2000/svg","path");const c=it.tone?tone(it.tone):"var(--ink)";
      p.setAttribute("fill","none");p.style.stroke=it.tone?c:"var(--muted)";p.setAttribute("stroke-width","3");p.setAttribute("stroke-linecap","round");
      p.setAttribute("marker-end",`url(#ah${si}-${it.tone||"ink"})`);svg.appendChild(p);let lab=null;
      if(it.label){lab=document.createElementNS("http://www.w3.org/2000/svg","text");lab.setAttribute("text-anchor","middle");lab.style.fill="var(--muted)";lab.setAttribute("font-size","20");lab.textContent=it.label;svg.appendChild(lab);}
      return {it,p,lab};}
    const d=make(it);el.appendChild(d);
    const extra=[];
    if(it.type==="graph")(it.edges||[]).forEach(e=>{const p=document.createElementNS("http://www.w3.org/2000/svg","path");p.setAttribute("stroke",tone(it.tone||"green"));
      p.setAttribute("stroke-width","3");p.setAttribute("fill","none");svg.insertBefore(p,svg.firstChild.nextSibling);extra.push({e,p});});
    return {it,d,extra,rows:[...d.querySelectorAll("[data-r]")],nodes:[...d.querySelectorAll("[data-n]")]};});
  stage.appendChild(el);
  if(sc.caption){const c=document.createElement("div");c.className="cap";c.textContent=sc.caption;el.appendChild(c);}
  return {sc,el,items,byid:Object.fromEntries(items.map(x=>[x.it.id,x]))};});
if(S.brand){const b=document.createElement("div");b.className="brand";b.textContent=S.brand;stage.appendChild(b);}
function geom(x,t){ // position, scale, opacity of an item at local time t
  const it=x.it;let [cx,cy]=it.at,s=1,op=1,tx=0,ty=0;const st=it.style||(it.type==="window"||it.type==="card"?"grow":it.type==="badge"||it.type==="counter"?"pop":"fade-up");
  const p=prog(t,it.enter,st==="grow"?.5:.45);
  if(st==="grow"){s*=.25+.75*back(p);op=Math.min(1,p*2.2);}
  else if(st==="pop"){s*=back(p);op=Math.min(1,p*3);}
  else if(st==="fade-up"){ty+=(1-eo(p))*30;op=eo(p);}
  else if(st==="fade"){op=p;}
  else if(st==="slide-left"){tx+=(1-eo(p))*90;op=eo(p);}
  else if(st==="slide-right"){tx-=(1-eo(p))*90;op=eo(p);}
  else if(st==="none"){op=t>=it.enter?1:0;}
  for(const a of it.then||[]){if(t<a.at)continue;const q=prog(t,a.at,a.dur||.6);
    if(a.do==="move"){const to=a.to||[cx,cy];cx+=(to[0]-cx)*eio(q);cy+=(to[1]-cy)*eio(q);if(a.scale!=null)s*=1+(a.scale-1)*eio(q);}
    if(a.do==="dim")op*=1-.6*eo(q);
    if(a.do==="exit"){op*=1-eo(q);s*=1-.08*eo(q);}}
  return {cx:cx+tx,cy:cy+ty,s,op,w:it.size?it.size[0]:0,h:it.size?it.size[1]:0};}
function render(T){
  SCENES.forEach((Z,k)=>{const sc=Z.sc,t=T-sc.start,last=k===SCENES.length-1;
    if(t<0||t>sc.dur+(last?1e9:0)){Z.el.style.display="none";return;}
    Z.el.style.display="block";Z.el.style.opacity=last?1:1-eo(prog(t,sc.dur-sc.fade,sc.fade));
    const G={};
    Z.items.forEach(x=>{if(x.it.type==="arrow")return;const g=geom(x,t);G[x.it.id]=g;const d=x.d,it=x.it;
      d.style.left=(g.cx-g.w/2)+"px";d.style.top=(g.cy-g.h/2)+"px";d.style.opacity=g.op;d.style.transform=`scale(${g.s})`;
      const rs=it.enter+(it.type==="window"?.45:.25),b=it.body||{},gap=b.gap||(b.type==="code"?.09:it.type==="chips"?.08:.16);
      let typeEnd=rs;
      d.querySelectorAll("[data-type]").forEach(inp=>{const txt=inp.dataset.type,n=Math.floor(clamp((t-rs)*28,0,txt.length));
        inp.querySelector(".typed").textContent=txt.slice(0,n);const c=inp.querySelector(".caret");if(c)c.style.opacity=(n<txt.length&&t>=rs)||Math.floor(t*2)%2===0?1:0;typeEnd=rs+txt.length/28+.3;});
      x.rows.forEach(r=>{const i=+r.dataset.r;if(i<0){r.style.opacity=t>=rs?1:0;return;}const at=typeEnd+i*gap,q=prog(t,at,.25);r.style.opacity=q;r.style.transform=`translateY(${(1-eo(q))*8}px)`;
        const bar=r.querySelector("[data-bar]");if(bar)bar.style.width=(eo(prog(t,at+.1,.6))*bar.dataset.bar*100)+"%";});
      const revealEnd=typeEnd+Math.max(0,x.rows.filter(r=>+r.dataset.r>=0).length-1)*gap+.3;
      x.nodes.forEach((n,i)=>{const q=prog(t,it.enter+.2+i*(it.gap||.15),.35);n.style.opacity=Math.min(1,q*2);n.style.transform=`translate(-50%,-50%) scale(${back(q)})`;});
      const ft=d.querySelector(".foot");if(ft){const f=it.footer,q=eo(prog(t,f.at??revealEnd,1.1));ft.textContent=(f.prefix||"")+fmt((f.from||0)+((f.to||0)-(f.from||0))*q)+(f.suffix||"");ft.style.opacity=t>=(f.at??revealEnd)?1:0;}
      if(it.type==="counter"){const q=eo(prog(t,it.enter+.2,it.count_for||1.2));d.querySelector(".n").textContent=(it.prefix||"")+fmt((it.from||0)+((it.to||0)-(it.from||0))*q)+(it.suffix||"");}
      const stars=d.querySelector(".stars");if(stars){const q=eo(prog(t,it.enter+.3,1.5));stars.textContent=fmt((it.stars_from??it.stars*.9)+(it.stars-(it.stars_from??it.stars*.9))*q);}
      // actions on the item's look
      const win=d.querySelector(".win")||d.firstElementChild;let tint=0,tc=null,glow=0;const corner=d.querySelector(".corner");let cq=0,cc="";
      for(const a of it.then||[]){if(t<a.at)continue;const q=prog(t,a.at,a.dur||.4);
        if(a.do==="tint"){tint=eo(q);tc=tone(a.tone||"red");}
        if(a.do==="focus"){glow=eo(q);win.style.setProperty("--gc",tone(a.tone||"blue"));}
        if(a.do==="check"||a.do==="cross"){cq=back(prog(t,a.at,.4));cc=a.do;}
        if(a.do==="strike")(a.rows||[]).forEach((ri,j)=>{const r=x.rows.find(r=>+r.dataset.r===ri);if(r){const s=r.querySelector(".strike");if(s){s.style.width=(eo(prog(t,a.at+j*.25,.3))*96)+"%";s.style.background=tone(a.tone||"red");}}});
        if(a.do==="highlight")(a.rows||[]).forEach(ri=>{const r=x.rows.find(r=>+r.dataset.r===ri);if(r){const c=tone(a.tone||"red");r.style.background=`color-mix(in srgb,${c} ${eo(q)*28}%,transparent)`;r.style.color=q>.5?c:"";}});}
      if(win){win.style.setProperty("--tint",tint);if(tc)win.style.setProperty("--tc",tc);win.style.setProperty("--glow",glow);}
      if(corner){corner.style.transform=`scale(${cq})`;corner.style.background=cc==="cross"?tone("red"):tone("green");corner.innerHTML=cc?ico(cc==="cross"?"x":"check"):"";}
      x.extra.forEach(({e,p})=>{const ns=it.nodes,ia=ns.findIndex(n=>n.id===e[0]),ib=ns.findIndex(n=>n.id===e[1]);if(ia<0||ib<0)return;
        const s0=Math.max(ia,ib),q=prog(t,it.enter+.2+s0*(it.gap||.15)+.15,.35);const A=ns[ia].at,B=ns[ib].at;
        const ax=g.cx+A[0]*g.s,ay=g.cy+A[1]*g.s,bx=g.cx+B[0]*g.s,by=g.cy+B[1]*g.s;p.setAttribute("d",`M${ax},${ay}L${bx},${by}`);
        const L=Math.hypot(bx-ax,by-ay);p.style.strokeDasharray=L;p.style.strokeDashoffset=L*(1-eo(q));p.style.opacity=g.op;});});
    Z.items.forEach(x=>{if(x.it.type!=="arrow")return;const it=x.it,A=G[it.from],B=G[it.to];if(!A||!B)return;
      const dx=B.cx-A.cx,dy=B.cy-A.cy,horiz=Math.abs(dx)*H/W>=Math.abs(dy)*.6;let ax,ay,bx,by;const pad=16;
      if(horiz){const sx=Math.sign(dx)||1;ax=A.cx+sx*(A.w*A.s/2+pad);ay=A.cy;bx=B.cx-sx*(B.w*B.s/2+pad);by=B.cy;}
      else{const sy=Math.sign(dy)||1;ax=A.cx;ay=A.cy+sy*(A.h*A.s/2+pad);bx=B.cx;by=B.cy-sy*(B.h*B.s/2+pad);}
      x.p.setAttribute("d",`M${ax},${ay}L${bx},${by}`);if(it.style==="dashed")x.p.setAttribute("stroke-dasharray","10 10");
      const L=Math.hypot(bx-ax,by-ay),q=eo(prog(t,it.enter,.45));
      if(it.style!=="dashed"){x.p.style.strokeDasharray=L;x.p.style.strokeDashoffset=L*(1-q);}else x.p.style.opacity=q;
      x.p.style.visibility=q>0?"visible":"hidden";x.p.style.opacity=Math.min(A.op,B.op>0.05?1:A.op)*(it.style==="dashed"?q:1);
      if(x.lab){x.lab.setAttribute("x",(ax+bx)/2);x.lab.setAttribute("y",(ay+by)/2-14);x.lab.style.opacity=q;}});});
  document.getElementById("tm").textContent=`${Math.floor(T/60)}:${String(Math.floor(T%60)).padStart(2,"0")} / ${Math.floor(S.duration/60)}:${String(Math.floor(S.duration%60)).padStart(2,"0")}`;
  document.getElementById("scrub").value=Math.round(T/S.duration*1000);
  const k=SCENES.findIndex(Z=>T>=Z.sc.start&&T<Z.sc.start+Z.sc.dur);document.getElementById("sc").textContent=`scene ${(k<0?SCENES.length:k+1)} of ${SCENES.length}`;}
function fit(){const v=document.getElementById("view").getBoundingClientRect();const s=Math.min(v.width/W,v.height/H);stage.style.transform=`translate(-50%,-50%) scale(${s})`;}
addEventListener("resize",fit);
const Q=new URLSearchParams(location.search);if(Q.has("film"))document.body.classList.add("film");
let T=+(Q.get("t")||0),playing=!Q.has("film")&&!matchMedia("(prefers-reduced-motion: reduce)").matches,last=null;
function loop(now){if(playing){if(last!=null)T+=(now-last)/1000;if(T>=S.duration){T=S.duration;playing=false;pp.textContent="Replay";}}last=now;render(T);requestAnimationFrame(loop);}
const pp=document.getElementById("pp");pp.onclick=()=>{if(T>=S.duration)T=0;playing=!playing;pp.textContent=playing?"Pause":"Play";last=null;};
document.getElementById("scrub").oninput=e=>{T=e.target.value/1000*S.duration;playing=false;pp.textContent="Play";};
addEventListener("keydown",e=>{if(e.key===" "){e.preventDefault();pp.onclick();}
  const starts=S.scenes.map(s=>s.start);if(e.key==="ArrowRight"){T=starts.find(s=>s>T+.01)??S.duration;}if(e.key==="ArrowLeft"){T=[...starts].reverse().find(s=>s<T-.3)??0;}if(e.key==="Home")T=0;});
if(!playing)pp.textContent="Play";
window.__duration=S.duration;window.__fps=30;window.__scenes=S.scenes.map(s=>({start:s.start,dur:s.dur}));
window.__seek=t=>{T=t;playing=false;render(T);return T;};
window.__layout=()=>{ // for film.mjs --check: boxes of visible items, overflowing text
  const out=[];SCENES.forEach((Z,k)=>{if(Z.el.style.display==="none")return;Z.el.querySelectorAll(".it").forEach(d=>{const r=d.getBoundingClientRect();
    out.push({scene:k+1,x:r.left,y:r.top,w:r.width,h:r.height,op:+getComputedStyle(d).opacity});
    d.querySelectorAll(".ttl,.lb,.row,.badge span,.chip").forEach(e=>{if(e.scrollWidth>e.clientWidth+2&&+getComputedStyle(d).opacity>.5)out.push({scene:k+1,overflow:(e.textContent||"").trim().slice(0,40)});});});});
  const sr=stage.getBoundingClientRect();return {items:out,stage:{x:sr.left,y:sr.top,w:sr.width,h:sr.height},view:{w:innerWidth,h:innerHeight}};};
fit();render(T);requestAnimationFrame(loop);
</script></body></html>
"""


def build(spec):
    r = resolve(spec)
    th = r["theme"]
    css_vars = ";".join(f"--{k}:{v}" for k, v in {**th, **TONES}.items())
    used = set()

    def collect(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "icon" and isinstance(v, str):
                    used.add(v)
                collect(v)
        elif isinstance(o, list):
            for v in o:
                collect(v)
    collect(spec)
    used |= {"user", "sparkles", "box", "file-code", "file-text", "folder", "git-branch", "check", "x"}
    icons = {k: ICONS[k] for k in sorted(used) if k in ICONS}
    data = json.dumps(r, ensure_ascii=False).replace("</", "<\\/")
    page = (PAGE.replace("__SPEC__", data).replace("__ICONS__", json.dumps(icons)).replace("__VARS__", css_vars)
            .replace("__W__", str(r["W"])).replace("__H__", str(r["H"])).replace("__TITLE__", html.escape(r["title"])))
    return page, r


STARTER = {
    "title": "My explainer", "format": "16:9", "theme": "ink", "brand": "",
    "scenes": [
        {"say": "Here's the idea in one line.", "items": [
            {"type": "title", "text": "My explainer", "sub": "One idea, shown in motion"}]},
        {"say": "An agent writes a file, and the file appears line by line.", "layout": "row", "connect": True, "items": [
            {"id": "agent", "type": "agent"},
            {"id": "file", "type": "window", "title": "hello.py", "icon": "file-code",
             "body": {"type": "code", "lines": ["def hello(name):", "    return f'Hi {name}'"]},
             "then": [{"do": "check", "at": 3.2}]}]},
        {"say": "Then the change is counted.", "items": [
            {"type": "counter", "from": 0, "to": 3, "prefix": "+", "suffix": " lines", "label": "changed"}]}],
}


def load(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: {p}: {e}", file=sys.stderr)
        sys.exit(2)


def cmd_new(a):
    out = Path(a.out)
    if out.exists():
        print(f"error: {out} exists", file=sys.stderr)
        return 2
    spec = dict(STARTER, format=a.format, theme=a.theme)
    out.write_text(json.dumps(spec, indent=2) + "\n")
    print(f"wrote {out}; edit it, then: motion.py lint {out}")
    return 0


def cmd_lint(a):
    errors, warns = lint(load(a.spec))
    for e in errors:
        print(f"error: {e}")
    for w in warns:
        print(f"warn:  {w}")
    r = resolve(load(a.spec)) if not errors else None
    tail = f" ({len(r['scenes'])} scenes, {r['duration']:.1f} s)" if r else ""
    print(f"{len(errors)} errors, {len(warns)} warnings{tail}")
    return 1 if errors else 0


def cmd_build(a):
    spec = load(a.spec)
    errors, _ = lint(spec)
    if errors:
        for e in errors:
            print(f"error: {e}")
        print("fix the errors first (motion.py lint)")
        return 1
    page, r = build(spec)
    Path(a.out).write_text(page)
    print(f"wrote {a.out} ({len(page):,} bytes, {len(r['scenes'])} scenes, {r['duration']:.1f} s, {r['W']}x{r['H']})")
    return 0


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def cmd_script(a):
    r = resolve(load(a.spec))
    blocks = []
    for i, sc in enumerate(r["scenes"], 1):
        if sc["say"]:
            blocks.append(f"{len(blocks) + 1}\n{srt_time(sc['start'] + 0.2)} --> {srt_time(sc['start'] + sc['dur'] - 0.2)}\n{sc['say']}\n")
    text = "\n".join(blocks)
    if a.out:
        Path(a.out).write_text(text)
        print(f"wrote {a.out}: {len(blocks)} narration blocks over {r['duration']:.1f} s")
    else:
        print(text)
    return 0


def cmd_icons(a):
    names = [n for n in sorted(ICONS) if a.find in n]
    print(" ".join(names) or "no match")
    print(f"\n{len(names)} icons. Tones: {', '.join(TONES)}. Types: {', '.join(TYPES)}. Window bodies: {', '.join(BODIES)}. "
          f"Enters: {', '.join(ENTERS)}. Actions: {', '.join(ACTIONS)}. Formats: {', '.join(FORMATS)}.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new"); s.add_argument("-o", "--out", default="video.json")
    s.add_argument("--format", choices=sorted(FORMATS), default="16:9"); s.add_argument("--theme", choices=sorted(THEMES), default="ink")
    s.set_defaults(fn=cmd_new)
    s = sub.add_parser("lint"); s.add_argument("spec"); s.set_defaults(fn=cmd_lint)
    s = sub.add_parser("build"); s.add_argument("spec"); s.add_argument("-o", "--out", required=True); s.set_defaults(fn=cmd_build)
    s = sub.add_parser("script"); s.add_argument("spec"); s.add_argument("-o", "--out", default=""); s.set_defaults(fn=cmd_script)
    s = sub.add_parser("icons"); s.add_argument("find", nargs="?", default=""); s.set_defaults(fn=cmd_icons)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
