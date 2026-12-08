#!/usr/bin/env python3
"""stepped-explainer: one diagram, stepped through, with counters that can't lie.

  explainer.py new LESSON.json             write a starter lesson spec
  explainer.py lint LESSON.json            check structure, one idea per step, copy length, sources,
                                           legend, counters, translations, colour contrast, overlap
  explainer.py states LESSON.json          print every step's resolved state and counters
  explainer.py build LESSON.json -o OUT.html
                                           one self-contained page: isometric SVG scene, step panel,
                                           counters, legend, transcript, keyboard and #step-N links

Every step's full state is resolved here, at build time, and baked into the page, so Back, a deep
link to step 7 and the counters all show exactly what `states` prints. No framework, no CDN, no
network. Standard library only.
"""
import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

STATUSES = ("ok", "warn", "down")
OPS = ("add", "move", "remove", "turn", "status")
FACT_NUMBER = re.compile(r"\d[\d,.]*\s*(%|percent|ms\b|seconds?\b|minutes?\b|hours?\b|days?\b|years?\b|[KMGT]B\b|x\b)|\$\s?\d|\b(1[5-9]|20)\d\d\b", re.I)
VAGUE_START = re.compile(r"^(this|here|as you can see|now we|it)\b", re.I)
CHROME = {
    "en": {"lesson_of": "Lesson {n} of {of}", "min": "{m} min", "steps": "{n} steps", "step_of": "Step {k} / {n}",
           "prev": "Back", "next": "Next", "restart": "Start over", "transcript": "Read all steps as text",
           "rotate": "Turn sideways for a bigger view", "legend": "Key", "counters": "Live counts",
           "language": "Language", "sources": "Source"},
}
DEFAULT_THEME = {"paper": "#eef1f2", "panel": "#ffffff", "ink": "#1f2a30", "muted": "#5b6870", "line": "#c9d1d5",
                 "block": "#d9e1e4", "accent": "#0f6e8c", "warn": "#b45309", "down": "#b42318"}

STARTER = {
    "course": "Data in Motion",
    "chapter": {"n": 1, "title": "Pipelines"},
    "lesson": {"n": 1, "of": 3, "title": "A Row's Trip to the Warehouse", "minutes": 6, "level": "Beginner",
               "promise": "Follow three rows from an app database to a warehouse, and see where duplicates come from."},
    "kinds": {"row": {"label": "row", "color": "#0f6e8c"}},
    "places": [{"id": "app", "label": "App database", "at": [0, 0], "size": [2, 2, 2]},
               {"id": "log", "label": "Event log", "at": [4, 0], "size": [2, 2, 1]},
               {"id": "wh", "label": "Warehouse", "at": [8, 0], "size": [2, 2, 3]}],
    "links": [["app", "log"], ["log", "wh"]],
    "tokens": [{"id": "r1", "kind": "row", "at": "app"}],
    "counters": [{"id": "landed", "label": "Rows landed", "count": {"at": "wh"}}],
    "steps": [
        {"title": "A row is written", "caption": "An order is saved in the app database as one row.", "focus": ["app"]},
        {"title": "It enters the log", "caption": "Change data capture copies the new row into the event log.",
         "move": {"r1": "log"}, "focus": ["log"]},
        {"title": "It lands", "caption": "The loader reads the log and writes the row into the warehouse.",
         "move": {"r1": "wh"}, "focus": ["wh"]},
    ],
}


# ---------- spec helpers ----------

def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        die(f"can't read {path}: {e}")


def words(s):
    return len(re.findall(r"\S+", s or ""))


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def shade(h, f):
    r, g, b = hex_rgb(h)
    return "#" + "".join(f"{max(0, min(255, round(c * 255 * f))):02x}" for c in (r, g, b))


# ---------- state resolution (the single source of truth) ----------

def resolve(spec):
    """Return (states, problems). states[i] is the scene after step i+1: tokens, statuses, focus, counts."""
    places = {p["id"]: p for p in spec.get("places", [])}
    kinds = spec.get("kinds", {})
    tokens = {}
    problems = []
    for t in spec.get("tokens", []):
        tokens[t["id"]] = {"kind": t["kind"], "at": t["at"]}
    status = {pid: p.get("status", "ok") for pid, p in places.items()}
    states = []
    for i, st in enumerate(spec.get("steps", []), 1):
        where = f"step {i}"
        for t in st.get("add", []):
            if t.get("id") in tokens:
                problems.append(f"{where}: add {t.get('id')!r} already exists")
            tokens[t.get("id")] = {"kind": t.get("kind"), "at": t.get("at")}
        for tid, pid in st.get("move", {}).items():
            if tid not in tokens:
                problems.append(f"{where}: move {tid!r}, which isn't on the scene")
                continue
            if tokens[tid]["at"] == pid:
                problems.append(f"{where}: move {tid!r} to {pid!r}, where it already is")
            tokens[tid]["at"] = pid
        for tid, k in st.get("turn", {}).items():
            if tid not in tokens:
                problems.append(f"{where}: turn {tid!r}, which isn't on the scene")
                continue
            tokens[tid]["kind"] = k
        for tid in st.get("remove", []):
            if tokens.pop(tid, None) is None:
                problems.append(f"{where}: remove {tid!r}, which isn't on the scene")
        for pid, s in st.get("status", {}).items():
            if pid not in places:
                problems.append(f"{where}: status for unknown place {pid!r}")
            elif s not in STATUSES:
                problems.append(f"{where}: status {s!r} must be one of {', '.join(STATUSES)}")
            else:
                status[pid] = s
        for tid, t in tokens.items():
            if t["at"] not in places:
                problems.append(f"{where}: token {tid!r} is at unknown place {t['at']!r}")
            if t["kind"] not in kinds:
                problems.append(f"{where}: token {tid!r} has unknown kind {t['kind']!r}")
        counts = {}
        for c in spec.get("counters", []):
            q = c.get("count", {})
            if "status" in q:
                counts[c["id"]] = sum(1 for s in status.values() if s == q["status"])
            else:
                counts[c["id"]] = sum(1 for t in tokens.values()
                                      if ("kind" not in q or t["kind"] in (q["kind"] if isinstance(q["kind"], list) else [q["kind"]]))
                                      and ("at" not in q or t["at"] in (q["at"] if isinstance(q["at"], list) else [q["at"]])))
        states.append({"tokens": {k: dict(v) for k, v in tokens.items()}, "status": dict(status),
                       "focus": list(st.get("focus", [])), "counts": counts})
    return states, problems


# ---------- lint ----------

def lint(spec):
    errors, warns = [], []
    for key in ("lesson", "kinds", "places", "steps"):
        if not spec.get(key):
            errors.append(f"missing {key}")
    if errors:
        return errors, warns
    les = spec["lesson"]
    for k in ("title", "promise", "minutes", "level"):
        if not les.get(k):
            errors.append(f"lesson.{k} is missing")
    if words(les.get("promise")) > 25:
        warns.append(f"promise is {words(les['promise'])} words; one sentence under 25 says what the reader will see")
    if words(les.get("title")) > 7:
        warns.append("lesson title over 7 words")

    ids = {}
    for group in ("places", "tokens"):
        for x in spec.get(group, []):
            if not x.get("id") or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", x["id"]):
                errors.append(f"{group}: id {x.get('id')!r} must be lowercase letters, digits, - or _")
            if x.get("id") in ids:
                errors.append(f"duplicate id {x.get('id')!r}")
            ids[x.get("id")] = group
    for s in spec["steps"]:
        for t in s.get("add", []):
            if t.get("id") in ids and ids[t["id"]] == "places":
                errors.append(f"token id {t['id']!r} clashes with a place")

    places = {p["id"]: p for p in spec["places"]}
    cells = {}
    for p in spec["places"]:
        at, size = p.get("at"), p.get("size", [2, 2, 1])
        if not (isinstance(at, list) and len(at) == 2) or not (isinstance(size, list) and len(size) == 3):
            errors.append(f"place {p.get('id')}: at must be [x, y] and size [w, d, h]")
            continue
        if words(p.get("label")) == 0:
            errors.append(f"place {p['id']}: no label")
        elif len(p["label"]) > 18:
            warns.append(f"place {p['id']}: label over 18 characters crowds the isometric view")
        for x in range(at[0], at[0] + size[0]):
            for y in range(at[1], at[1] + size[1]):
                if (x, y) in cells:
                    errors.append(f"places {cells[(x, y)]} and {p['id']} overlap at grid cell ({x}, {y})")
                cells[(x, y)] = p["id"]
    for link in spec.get("links", []):
        if len(link) != 2 or any(e not in places for e in link):
            errors.append(f"link {link} must join two known places")

    theme = {**DEFAULT_THEME, **spec.get("theme", {})}
    for k, v in spec["kinds"].items():
        if not v.get("label"):
            errors.append(f"kind {k}: no label for the legend")
        col = v.get("color", "")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", col):
            errors.append(f"kind {k}: color must be #rrggbb")
        elif contrast(col, theme["paper"]) < 3:
            warns.append(f"kind {k}: {col} is under 3:1 against the paper {theme['paper']}; tokens will be hard to see")
    for k in ("ink", "muted"):
        if contrast(theme[k], theme["paper"]) < 4.5:
            warns.append(f"theme {k} {theme[k]} is under 4.5:1 against the paper: text won't meet WCAG AA")

    n = len(spec["steps"])
    if not 3 <= n <= 12:
        warns.append(f"{n} steps; 3 to 12 keeps one lesson to one idea (split it into two lessons)")
    for i, st in enumerate(spec["steps"], 1):
        unknown = set(st) - {"title", "caption", "focus", "source", *OPS}
        if unknown:
            errors.append(f"step {i}: unknown field(s) {', '.join(sorted(unknown))}")
        if not st.get("title"):
            errors.append(f"step {i}: no title")
        elif words(st["title"]) > 6:
            warns.append(f"step {i}: title over 6 words")
        cap = st.get("caption", "")
        if words(cap) < 6:
            errors.append(f"step {i}: caption under 6 words; it has to stand alone in the transcript")
        elif words(cap) > 45:
            warns.append(f"step {i}: caption is {words(cap)} words; over 45 and readers stop watching the diagram")
        if VAGUE_START.match(cap):
            warns.append(f"step {i}: caption starts with {VAGUE_START.match(cap).group(0)!r}; name the thing so the transcript reads alone")
        changes = (len(st.get("add", [])) + len(st.get("move", {})) + len(st.get("remove", []))
                   + len(st.get("turn", {})) + len(st.get("status", {})))
        if i > 1 and changes == 0 and not st.get("focus"):
            warns.append(f"step {i}: nothing on the diagram changes; a step should show something")
        if changes > 6:
            warns.append(f"step {i}: {changes} changes at once; split it so each step shows one idea")
        for f in st.get("focus", []):
            if f not in places:
                errors.append(f"step {i}: focus {f!r} isn't a place")
        if FACT_NUMBER.search(cap) and not st.get("source"):
            warns.append(f"step {i}: the caption states a measured number (a %, unit, year or price) but has no source")

    states, problems = resolve(spec)
    errors += problems
    used = {t["kind"] for s in states for t in s["tokens"].values()}
    for k in spec["kinds"]:
        if k not in used:
            warns.append(f"kind {k} never appears; drop it from the legend")
    for c in spec.get("counters", []):
        if not c.get("id") or not c.get("label") or not isinstance(c.get("count"), dict):
            errors.append(f"counter {c.get('id')}: needs id, label and count")
            continue
        q = c["count"]
        for kk in ("kind", "at"):
            for v in (q.get(kk) if isinstance(q.get(kk), list) else [q.get(kk)]) if kk in q else []:
                if (kk == "kind" and v not in spec["kinds"]) or (kk == "at" and v not in places):
                    errors.append(f"counter {c['id']}: unknown {kk} {v!r}")
        vals = {s["counts"].get(c["id"]) for s in states}
        if len(vals) == 1:
            warns.append(f"counter {c['id']} never changes; a fixed number is chrome, not a live count")

    base = {"title", "promise"}
    for lang, tr in spec.get("translations", {}).items():
        miss = [k for k in base if not tr.get(k)]
        miss += [f"steps[{i + 1}]" for i in range(n) if i >= len(tr.get("steps", [])) or not all(tr["steps"][i].get(k) for k in ("title", "caption"))]
        miss += [f"places.{p}" for p in places if p not in tr.get("places", {})]
        miss += [f"kinds.{k}" for k in spec["kinds"] if k not in tr.get("kinds", {})]
        miss += [f"counters.{c['id']}" for c in spec.get("counters", []) if c.get("id") not in tr.get("counters", {})]
        if miss:
            errors.append(f"translation {lang}: missing {', '.join(miss[:6])}{' ...' if len(miss) > 6 else ''}")
        if lang not in CHROME and not tr.get("chrome"):
            warns.append(f"translation {lang}: no chrome strings (buttons, labels); English ones will show")
    if les.get("minutes") and n and les["minutes"] > n * 2:
        warns.append(f"{les['minutes']} minutes for {n} steps; check the estimate")
    return errors, warns


# ---------- build ----------

def iso(x, y, z, tw=56, th=28, zh=22):
    return ((x - y) * tw / 2, (x + y) * th / 2 - z * zh)


def box_svg(p, theme):
    x, y = p["at"]
    w, d, h = p.get("size", [2, 2, 1])
    top = [iso(x, y, h), iso(x + w, y, h), iso(x + w, y + d, h), iso(x, y + d, h)]
    left = [iso(x, y + d, h), iso(x + w, y + d, h), iso(x + w, y + d, 0), iso(x, y + d, 0)]
    right = [iso(x + w, y, h), iso(x + w, y + d, h), iso(x + w, y + d, 0), iso(x + w, y, 0)]
    pts = lambda ps: " ".join(f"{a:.1f},{b:.1f}" for a, b in ps)
    base = p.get("color", theme["block"])
    cx, cy = iso(x + w / 2, y + d / 2, h)
    lx, ly = iso(x + w, y + d, 0)
    label = html.escape(p["label"])
    return (f'<g class="place" id="place-{p["id"]}" data-id="{p["id"]}">'
            f'<polygon class="face top" points="{pts(top)}" fill="{shade(base, 1.06)}"/>'
            f'<polygon class="face left" points="{pts(left)}" fill="{shade(base, 0.86)}"/>'
            f'<polygon class="face right" points="{pts(right)}" fill="{shade(base, 0.74)}"/>'
            f'<g class="mark" transform="translate({cx:.1f},{cy - 4:.1f})"><circle r="9"/><path d="M-4,-4L4,4M4,-4L-4,4"/></g>'
            f'<text class="plabel" x="{lx:.1f}" y="{ly + 18:.1f}" text-anchor="middle" data-i18n-place="{p["id"]}">{label}</text></g>')


def token_xy(places, at, slot):
    p = places[at]
    x, y = p["at"]
    w, d, h = p.get("size", [2, 2, 1])
    cols = max(1, min(4, w * 2))
    sx, sy = slot % cols, slot // cols
    gx = x + (sx + 0.5) * (w / cols)
    gy = y + d / 2 - 0.5 + (sy % 2) * 0.9
    lift = h + 0.35 + (sy // 2) * 0.7
    return iso(gx, gy, lift)


def link_ends(pa, pb):
    """Ground points where the centre line between two places leaves A's footprint and enters B's,
    so a link never runs under a block (it would show through a dimmed one)."""
    def centre(p):
        w, d, _ = p.get("size", [2, 2, 1])
        return p["at"][0] + w / 2, p["at"][1] + d / 2

    def exit_t(p, ox, oy, dx, dy):
        w, d, _ = p.get("size", [2, 2, 1])
        x0, y0 = p["at"]
        ts = []
        for lo, hi, o, dd in ((x0, x0 + w, ox, dx), (y0, y0 + d, oy, dy)):
            if dd:
                ts += [(lo - o) / dd, (hi - o) / dd]
        inside = [t for t in ts if t > 0 and x0 - 1e-9 <= ox + t * dx <= x0 + w + 1e-9 and y0 - 1e-9 <= oy + t * dy <= y0 + d + 1e-9]
        return min(inside) if inside else 0

    (ax, ay), (bx, by) = centre(pa), centre(pb)
    dx, dy = bx - ax, by - ay
    t1 = exit_t(pa, ax, ay, dx, dy) + 0.06
    t2 = 1 - exit_t(pb, bx, by, -dx, -dy) - 0.06
    return (ax + t1 * dx, ay + t1 * dy), (ax + t2 * dx, ay + t2 * dy)


def bake(spec):
    states, _ = resolve(spec)
    places = {p["id"]: p for p in spec["places"]}
    baked = []
    for s in states:
        slots, pos = {}, {}
        for tid in sorted(s["tokens"], key=lambda t: (s["tokens"][t]["at"], t)):
            t = s["tokens"][tid]
            k = slots.get(t["at"], 0)
            slots[t["at"]] = k + 1
            x, y = token_xy(places, t["at"], k)
            pos[tid] = {"x": round(x, 1), "y": round(y, 1), "kind": t["kind"], "at": t["at"]}
        baked.append({"tokens": pos, "status": s["status"], "focus": s["focus"], "counts": s["counts"]})
    return baked


def bounds(spec):
    xs, ys = [], []
    for p in spec["places"]:
        x, y = p["at"]
        w, d, h = p.get("size", [2, 2, 1])
        for gx, gy, gz in ((x, y, h + 1.4), (x + w, y, 0), (x, y + d, 0), (x + w, y + d, 0), (x + w, y + d, h + 1.4)):
            a, b = iso(gx, gy, gz)
            xs.append(a)
            ys.append(b)
    pad = 28
    return min(xs) - pad, min(ys) - pad, max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad + 24


def lesson_strings(spec):
    out = {"en": {"title": spec["lesson"]["title"], "promise": spec["lesson"]["promise"],
                  "steps": [{"title": s["title"], "caption": s["caption"]} for s in spec["steps"]],
                  "places": {p["id"]: p["label"] for p in spec["places"]},
                  "kinds": {k: v["label"] for k, v in spec["kinds"].items()},
                  "counters": {c["id"]: c["label"] for c in spec.get("counters", [])},
                  "chapter": spec.get("chapter", {}).get("title", ""), "course": spec.get("course", ""),
                  "level": spec["lesson"].get("level", ""), "chrome": CHROME["en"]}}
    for lang, tr in spec.get("translations", {}).items():
        merged = json.loads(json.dumps(out["en"]))
        merged.update({k: v for k, v in tr.items() if k != "chrome"})
        merged["chrome"] = {**CHROME["en"], **CHROME.get(lang, {}), **tr.get("chrome", {})}
        out[lang] = merged
    return out


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__PROMISE__">
<style>
:root{--paper:__paper__;--panel:__panel__;--ink:__ink__;--muted:__muted__;--line:__line__;--accent:__accent__;--warn:__warn__;--down:__down__;--move:600ms}
@media (prefers-reduced-motion: reduce){:root{--move:0ms}}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:20px 16px 40px;display:grid;gap:14px}
.eyebrow{font:600 12px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.crumb+.crumb::before{content:"/";margin-right:10px;opacity:.5}
.eyebrow select{font:inherit;text-transform:none;letter-spacing:0;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:2px 6px;margin-left:auto}
h1{font-size:clamp(26px,5vw,40px);line-height:1.1;margin:0;letter-spacing:-.01em}
.meta{display:flex;gap:8px;flex-wrap:wrap}
.chip{font-size:13px;border:1px solid var(--line);border-radius:999px;padding:2px 10px;color:var(--muted);background:var(--panel)}
.promise{margin:0;max-width:60ch;color:var(--muted)}
.bar{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;font-size:14px}
.counter{display:flex;gap:6px;align-items:baseline}
.counter b{font:600 18px/1 ui-monospace,SFMono-Regular,Menlo,monospace;min-width:1.6ch;text-align:right}
.counter b.bump{color:var(--accent)}
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;transform:rotate(45deg);margin-right:6px;vertical-align:middle}
.stage{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden}
svg{display:block;width:100%;height:auto;max-height:62vh}
.link{stroke:var(--line);stroke-width:3;stroke-dasharray:2 7;stroke-linecap:round;fill:none}
.place{transition:opacity var(--move) ease}
.place .face{stroke:rgba(0,0,0,.18);stroke-width:1;transition:fill var(--move)}
.place.dim{opacity:.38}
.place .mark{display:none}
.place.down .mark{display:block}.place.down .mark circle{fill:var(--down)}.place.down .mark path{stroke:#fff;stroke-width:2}
.place.warn .face.top{fill:color-mix(in srgb,var(--warn) 30%,white)}
.place.down .face{filter:grayscale(1) brightness(.92)}
.plabel{font:600 12px ui-sans-serif,system-ui,sans-serif;fill:var(--ink);paint-order:stroke;stroke:var(--panel);stroke-width:4px}
.token{transition:transform var(--move) cubic-bezier(.2,.7,.2,1),opacity calc(var(--move)/2)}
.token.gone{opacity:0}
.panel{display:grid;gap:8px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.stepno{font:600 12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--muted)}
.panel h2{font-size:20px;margin:0}
.panel p{margin:0;max-width:65ch}
.src{font-size:12px;color:var(--muted)}
.src a{color:var(--accent)}
.nav{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button{font:600 15px system-ui,sans-serif;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:10px 16px;min-height:44px;cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
button:disabled{opacity:.4;cursor:default}
button:focus-visible,.dots a:focus-visible,select:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.dots{display:flex;gap:6px;flex-wrap:wrap;margin-left:auto}
.dots a{width:12px;height:12px;border-radius:50%;background:var(--line);display:block}
.dots a[aria-current="step"]{background:var(--accent)}
.rotate{display:none;font-size:13px;color:var(--muted);text-align:center}
@media (orientation:portrait) and (max-width:600px){.rotate{display:block}}
@media (orientation:landscape) and (max-height:520px){
.wrap{grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);padding-top:10px;gap:8px 14px;max-width:none}
.wrap>*{grid-column:1/-1}h1{font-size:22px}.meta,.promise{display:none}
.stage{grid-column:1;grid-row:3/span 3}.bar{grid-column:2;grid-row:3}.legend{grid-column:2;grid-row:4}
.panel{grid-column:2;grid-row:5;align-self:start}svg{max-height:80vh}.panel h2{font-size:17px}.panel p{font-size:15px}}
details{font-size:15px}details ol{padding-left:20px}details li{margin:6px 0}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
</style>
</head>
<body>
<main class="wrap">
  <div class="eyebrow"><span class="crumb" id="course"></span><span class="crumb" id="chapter"></span><span class="crumb" id="lessonof"></span>__LANG__</div>
  <h1 id="title"></h1>
  <div class="meta"><span class="chip" id="minutes"></span><span class="chip" id="level"></span><span class="chip" id="nsteps"></span></div>
  <p class="promise" id="promise"></p>
  <div class="bar"><span class="sr" id="counters-label"></span><div class="bar" id="counters" aria-live="polite" aria-labelledby="counters-label"></div></div>
  <div class="legend" id="legend" aria-label="Key"></div>
  <div class="stage">
    <svg id="scene" viewBox="__VIEWBOX__" role="img" aria-labelledby="steptitle stepcap">
      <g id="links">__LINKS__</g><g id="places">__PLACES__</g><g id="tokens"></g>
    </svg>
  </div>
  <p class="rotate" id="rotate"></p>
  <section class="panel" aria-live="polite">
    <div class="stepno" id="stepno"></div>
    <h2 id="steptitle"></h2>
    <p id="stepcap"></p>
    <div class="src" id="src"></div>
    <div class="nav">
      <button id="prev"></button><button id="next" class="primary"></button>
      <nav class="dots" id="dots" aria-label="Steps"></nav>
    </div>
  </section>
  <details><summary id="tlabel"></summary><ol id="transcript"></ol></details>
</main>
<script>
const STATES=__STATES__, STR=__STRINGS__, KINDS=__KINDS__, COUNTERS=__COUNTERS__, SOURCES=__SOURCES__, N=STATES.length;
const $=id=>document.getElementById(id), NS="http://www.w3.org/2000/svg";
let lang=(new URLSearchParams(location.search).get("lang"))||"en"; if(!STR[lang])lang="en";
let k=0, prevCounts=null;
const fmt=(s,o)=>s.replace(/\\{(\\w+)\\}/g,(_,x)=>o[x]);
function text(){
  const S=STR[lang], C=S.chrome; document.documentElement.lang=lang;
  $("course").textContent=S.course; $("chapter").textContent=S.chapter;
  $("lessonof").textContent=fmt(C.lesson_of,__LESSONOF__);
  $("title").textContent=S.title; document.title=S.title; $("promise").textContent=S.promise;
  $("minutes").textContent=fmt(C.min,{m:__MINUTES__}); $("level").textContent=S.level; $("nsteps").textContent=fmt(C.steps,{n:N});
  $("prev").textContent=C.prev; $("rotate").textContent=C.rotate; $("tlabel").textContent=C.transcript;
  $("counters-label").textContent=C.counters; $("legend").setAttribute("aria-label",C.legend);
  document.querySelectorAll("[data-i18n-place]").forEach(e=>e.textContent=S.places[e.dataset.i18nPlace]);
  const used=new Set(STATES.flatMap(s=>Object.values(s.tokens).map(t=>t.kind)));
  $("legend").innerHTML=""; for(const kd of Object.keys(KINDS)) if(used.has(kd)){const s=document.createElement("span");s.innerHTML=`<i style="background:${KINDS[kd]}"></i>`;s.append(S.kinds[kd]);$("legend").append(s);}
  $("transcript").innerHTML=""; S.steps.forEach(st=>{const li=document.createElement("li");const b=document.createElement("b");b.textContent=st.title+". ";li.append(b,st.caption);$("transcript").append(li);});
  $("dots").innerHTML=""; for(let i=0;i<N;i++){const a=document.createElement("a");a.href="#step-"+(i+1);a.setAttribute("aria-label",fmt(C.step_of,{k:i+1,n:N}));$("dots").append(a);}
  show(k,true);
}
function show(i,instant){
  k=Math.max(0,Math.min(N-1,i)); const s=STATES[k], S=STR[lang], C=S.chrome;
  $("stepno").textContent=fmt(C.step_of,{k:k+1,n:N}); $("steptitle").textContent=S.steps[k].title; $("stepcap").textContent=S.steps[k].caption;
  $("src").innerHTML=""; if(SOURCES[k]){const a=document.createElement("a");a.href=SOURCES[k];a.textContent=SOURCES[k].replace(/^https?:\\/\\//,"").slice(0,60);a.rel="noopener";$("src").append(C.sources+": ",a);}
  $("prev").disabled=k===0; $("next").textContent=k===N-1?C.restart:C.next;
  [...$("dots").children].forEach((a,j)=>{if(j===k)a.setAttribute("aria-current","step");else a.removeAttribute("aria-current");});
  document.querySelectorAll(".place").forEach(g=>{const id=g.dataset.id;g.classList.toggle("dim",s.focus.length>0&&!s.focus.includes(id));g.classList.remove("ok","warn","down");g.classList.add(s.status[id]);});
  const layer=$("tokens"), seen=new Set();
  for(const [id,t] of Object.entries(s.tokens)){
    let g=layer.querySelector(`[data-id="${id}"]`);
    if(!g){g=document.createElementNS(NS,"g");g.setAttribute("class","token gone");g.dataset.id=id;
      const p=document.createElementNS(NS,"polygon");p.setAttribute("points","0,-9 10,-4 0,1 -10,-4");g.append(p);
      const q=document.createElementNS(NS,"polygon");q.setAttribute("points","-10,-4 0,1 0,9 -10,4");g.append(q);
      const r=document.createElementNS(NS,"polygon");r.setAttribute("points","10,-4 0,1 0,9 10,4");g.append(r);
      g.style.transform=`translate(${t.x}px,${t.y}px)`;layer.append(g);requestAnimationFrame(()=>g.classList.remove("gone"));}
    const c=KINDS[t.kind]; const ps=g.querySelectorAll("polygon"); ps[0].setAttribute("fill",c);ps[1].setAttribute("fill",shade(c,.8));ps[2].setAttribute("fill",shade(c,.65));
    g.style.transform=`translate(${t.x}px,${t.y}px)`; seen.add(id);
  }
  layer.querySelectorAll(".token").forEach(g=>{if(!seen.has(g.dataset.id)){g.classList.add("gone");setTimeout(()=>{if(!STATES[k].tokens[g.dataset.id])g.remove();},700);}});
  [...layer.children].sort((a,b)=>tokY(a)-tokY(b)).forEach(g=>layer.append(g));
  $("counters").innerHTML=""; COUNTERS.forEach(c=>{const d=document.createElement("span");d.className="counter";const b=document.createElement("b");b.textContent=s.counts[c];
    if(prevCounts&&prevCounts[c]!==s.counts[c]&&!instant)b.className="bump";d.append(b,S.counters[c]);$("counters").append(d);});
  prevCounts=s.counts;
  if(location.hash!=="#step-"+(k+1))history.replaceState(null,"","#step-"+(k+1)+location.search.replace(/^\\?/,"?"));
}
function tokY(g){return STATES[k].tokens[g.dataset.id]?STATES[k].tokens[g.dataset.id].y:0}
function shade(h,f){const n=parseInt(h.slice(1),16);const c=[n>>16,(n>>8)&255,n&255].map(v=>Math.round(Math.min(255,v*f)));return"#"+c.map(v=>v.toString(16).padStart(2,"0")).join("")}
$("prev").onclick=()=>show(k-1); $("next").onclick=()=>show(k===N-1?0:k+1);
$("dots").addEventListener("click",e=>{if(e.target.tagName==="A"){e.preventDefault();show([...$("dots").children].indexOf(e.target));}});
document.addEventListener("keydown",e=>{if(e.target.closest("select,input,textarea"))return;
  if(e.key==="ArrowRight"||e.key===" "&&!e.target.closest("button")){e.preventDefault();show(k+1)} else if(e.key==="ArrowLeft"){e.preventDefault();show(k-1)}
  else if(e.key==="Home")show(0); else if(e.key==="End")show(N-1);});
window.addEventListener("hashchange",()=>{const m=location.hash.match(/step-(\\d+)/);if(m)show(+m[1]-1);});
const lsel=$("langsel"); if(lsel){lsel.value=lang;lsel.onchange=()=>{lang=lsel.value;const u=new URL(location);u.searchParams.set("lang",lang);history.replaceState(null,"",u);text();};}
const m0=location.hash.match(/step-(\\d+)/); k=m0?Math.max(0,Math.min(N-1,+m0[1]-1)):0; text();
</script>
</body>
</html>
"""


def build(spec):
    theme = {**DEFAULT_THEME, **spec.get("theme", {})}
    places = sorted(spec["places"], key=lambda p: (p["at"][0] + p["at"][1], p["at"][0]))
    pmap = {p["id"]: p for p in spec["places"]}
    links = []
    for a, b in spec.get("links", []):
        (ax, ay), (bx_, by_) = link_ends(pmap[a], pmap[b])
        x1, y1 = iso(ax, ay, 0)
        x2, y2 = iso(bx_, by_, 0)
        links.append(f'<path class="link" d="M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}"/>')
    bx, by, bw, bh = bounds(spec)
    langs = lesson_strings(spec)
    lang_ui = ""
    if len(langs) > 1:
        opts = "".join(f'<option value="{l}">{l}</option>' for l in langs)
        lang_ui = f'<label class="sr" for="langsel">Language</label><select id="langsel">{opts}</select>'
    les = spec["lesson"]
    rep = {
        "__TITLE__": html.escape(les["title"]), "__PROMISE__": html.escape(les["promise"]),
        "__VIEWBOX__": f"{bx:.0f} {by:.0f} {bw:.0f} {bh:.0f}", "__LINKS__": "".join(links),
        "__PLACES__": "".join(box_svg(p, theme) for p in places), "__LANG__": lang_ui,
        "__STATES__": json.dumps(bake(spec), separators=(",", ":")),
        "__STRINGS__": json.dumps(langs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "__KINDS__": json.dumps({k: v["color"] for k, v in spec["kinds"].items()}),
        "__COUNTERS__": json.dumps([c["id"] for c in spec.get("counters", [])]),
        "__SOURCES__": json.dumps([s.get("source") for s in spec["steps"]]),
        "__LESSONOF__": json.dumps({"n": les.get("n", 1), "of": les.get("of", 1)}),
        "__MINUTES__": json.dumps(les["minutes"]),
    }
    out = PAGE
    for k, v in theme.items():
        out = out.replace(f"__{k}__", v)
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


# ---------- commands ----------

def cmd_new(a):
    p = Path(a.lesson)
    if p.exists():
        die(f"{p} exists; not overwriting")
    p.write_text(json.dumps(STARTER, indent=2) + "\n")
    print(f"wrote {p}: change the places, tokens and steps, then `explainer.py lint {p}`")


def cmd_lint(a):
    errors, warns = lint(load(a.lesson))
    for e in errors:
        print("error", e)
    for w in warns:
        print("warn ", w)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors or (a.strict and warns) else 0)


def cmd_states(a):
    spec = load(a.lesson)
    states, problems = resolve(spec)
    if problems:
        die("\n".join(problems))
    for i, (st, s) in enumerate(zip(spec["steps"], states), 1):
        counts = ", ".join(f"{c['label']} {s['counts'][c['id']]}" for c in spec.get("counters", []))
        where = {}
        for tid, t in sorted(s["tokens"].items()):
            where.setdefault(t["at"], []).append(f"{tid}:{t['kind']}")
        flags = ", ".join(f"{p} {v}" for p, v in s["status"].items() if v != "ok")
        print(f"{i:2}. {st['title']}  [{counts}]" + (f"  ({flags})" if flags else ""))
        for pid, toks in where.items():
            print(f"      {pid}: {' '.join(toks)}")


def cmd_build(a):
    spec = load(a.lesson)
    errors, warns = lint(spec)
    if errors:
        die("lint errors; fix these first:\n  " + "\n  ".join(errors))
    Path(a.out).write_text(build(spec))
    print(f"wrote {a.out} ({Path(a.out).stat().st_size:,} bytes, {len(spec['steps'])} steps"
          + (f", {len(warns)} lint warnings" if warns else "") + ")")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new"); s.add_argument("lesson"); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("lint"); s.add_argument("lesson"); s.add_argument("--strict", action="store_true"); s.set_defaults(fn=cmd_lint)
    s = sub.add_parser("states"); s.add_argument("lesson"); s.set_defaults(fn=cmd_states)
    s = sub.add_parser("build"); s.add_argument("lesson"); s.add_argument("-o", "--out", required=True); s.set_defaults(fn=cmd_build)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
