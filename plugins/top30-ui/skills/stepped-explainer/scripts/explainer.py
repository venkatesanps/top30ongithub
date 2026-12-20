#!/usr/bin/env python3
"""stepped-explainer: one diagram, stepped through, with counters that can't lie.

  explainer.py new LESSON.json             write a starter lesson spec
  explainer.py lint LESSON.json            check structure, one idea per step, copy length, sources,
                                           legend, counters, notes, links, translations, contrast
  explainer.py states LESSON.json          print every step's resolved scene and counters
  explainer.py icons [WORD]                list the icons a place can carry (and colours, shapes, themes)
  explainer.py build LESSON.json -o OUT.html
                                           one self-contained page: isometric SVG scene that builds
                                           up step by step, live counter cards, flows along links,
                                           notes, step rail, sticky Next, transcript, dark mode

Every step's full state (visible places and links, link states, tokens, flows, notes, counters)
is resolved here, at build time, and baked into the page, so Back, a deep link to step 7 and the
counters all show exactly what `states` prints. No framework, no CDN, no network calls.
Standard library only.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

STATUSES = ("ok", "warn", "down")
LINK_STATES = ("open", "locked", "broken")
SHAPES = ("box", "slab", "cylinder", "server", "tower", "person", "building", "laptop", "phone", "cloud", "vault", "queue",
          "bucket", "gateway")
# Named colours for places (light theme); dark mode darkens them. A place may also give #rrggbb.
PALETTE = {"slate": "#cfd8dc", "blue": "#a9c9ec", "teal": "#97d3c9", "green": "#b1dba6", "amber": "#f3d38f",
           "orange": "#f4b88f", "rose": "#f1b1bd", "violet": "#cbbcec", "sand": "#e8d7b9", "ink": "#5b6a72"}
ICON_FILE = Path(__file__).resolve().parent / "icons.json"   # Lucide icons (ISC), see LUCIDE-LICENSE.txt
ICONS = json.loads(ICON_FILE.read_text()) if ICON_FILE.exists() else {}
# Which face carries a place's icon decal: left (front-left side), top, flat (upright, unskewed) or none.
DECAL_FACE = {"box": "left", "building": "left", "server": "top", "slab": "top", "cylinder": "flat", "laptop": "screen",
              "phone": "screen", "cloud": "flat", "bucket": "flat", "gateway": "flat", "queue": "none", "vault": "none",
              "tower": "none", "person": "none"}
TONES = ("info", "good", "warn", "bad")
STEP_FIELDS = {"title", "caption", "focus", "source", "add", "move", "remove", "turn", "status", "link", "flow", "notes", "card",
               "short", "kind", "more", "blocks", "zoom"}
STEP_KINDS = ("concept", "how", "depth", "example", "problem", "tradeoff", "recap")
BLOCK_TYPES = ("callout", "number", "strip", "code")
CALLOUT_TONES = ("tip", "insight", "warning")
FACT_NUMBER = re.compile(r"\d[\d,.]*\s*(%|percent|ms\b|seconds?\b|minutes?\b|hours?\b|days?\b|years?\b|[KMGT]B\b|x\b)|\$\s?\d|\b(1[5-9]|20)\d\d\b", re.I)
VAGUE_START = re.compile(r"^(this|here|as you can see|now we|it)\b", re.I)
CHROME = {
    "en": {"lesson_of": "Lesson {n} of {of}", "min": "{m} min", "steps": "{n} steps", "step_of": "Step {k} of {n}",
           "prev": "Back", "next": "Next: {t}", "restart": "Start over", "transcript": "Read all steps as text",
           "rotate": "Turn sideways for a bigger view", "legend": "Key", "counters": "Live counts",
           "language": "Language", "sources": "Source", "in_lesson": "In this lesson", "not_yet": "–",
           "yes": "yes", "no": "no", "of": "{k} of {n}", "replay": "Replay this step", "pause": "Pause motion",
           "play": "Play motion", "full": "Full screen", "theme": "Switch light and dark",
           "goals": "You'll learn", "concept": "Concept", "how": "How it works", "depth": "In depth",
           "example": "Example", "problem": "Problem", "tradeoff": "Trade-off", "recap": "Recap",
           "tip": "Tip", "insight": "Insight", "warning": "Watch out"},
}
LIGHT = {"paper": "#eef1f2", "panel": "#ffffff", "ink": "#1f2a30", "muted": "#56636b", "line": "#c9d1d5",
         "block": "#d9e1e4", "accent": "#0f6e8c", "good": "#2f7d4f", "bad": "#b42318", "warn": "#b45309"}
DARK = {"paper": "#12181b", "panel": "#1a2226", "ink": "#e7edf0", "muted": "#a3b0b7", "line": "#34434a",
        "block": "#46555c", "accent": "#5cb8d6", "good": "#6cc08b", "bad": "#f0806f", "warn": "#f0a65a"}
# Theme presets: "theme": "paper" (warm editorial), "mist" (the default) or {"preset": ..., "light": {...}, "dark": {...}}.
PRESETS = {
    "mist": (LIGHT, DARK),
    "paper": ({"paper": "#f6f0e6", "panel": "#fffdf8", "ink": "#2b2520", "muted": "#6a5f55", "line": "#dccfbe",
               "block": "#e8dccb", "accent": "#b4532a", "good": "#2f7d4f", "bad": "#b42318", "warn": "#a35a0c"},
              {"paper": "#1b1714", "panel": "#24201c", "ink": "#f1e9de", "muted": "#bcae9f", "line": "#3d352e",
               "block": "#5a4f45", "accent": "#e8875a", "good": "#6cc08b", "bad": "#f0806f", "warn": "#f0a65a"}),
}


def themes(spec):
    """(light, dark) colour dicts for a spec: preset, then overrides."""
    th = spec.get("theme") or {}
    if isinstance(th, str):
        th = {"preset": th}
    light, dark = PRESETS.get(th.get("preset", "mist"), PRESETS["mist"])
    return {**light, **th.get("light", {})}, {**dark, **th.get("dark", {})}


def place_color(p):
    c = p.get("color", "#d9e1e4")
    return PALETTE.get(c, c)

STARTER = {
    "course": "Data in Motion",
    "chapter": {"n": 1, "title": "Pipelines"},
    "lesson": {"n": 1, "of": 3, "title": "A Row's Trip to the Warehouse", "minutes": 6, "level": "Beginner",
               "promise": "Follow one row from an app database to a warehouse."},
    "kinds": {"row": {"label": "row", "color": "#0f6e8c", "dark": "#5cb8d6"}},
    "places": [{"id": "app", "label": "App database", "at": [0, 0], "size": [2, 2, 2], "shape": "cylinder"},
               {"id": "log", "label": "Event log", "at": [4, 0], "size": [2, 2, 1], "shape": "slab"},
               {"id": "wh", "label": "Warehouse", "at": [8, 0], "size": [2, 2, 3], "shape": "building"}],
    "links": [{"id": "l1", "a": "app", "b": "log"}, {"id": "l2", "a": "log", "b": "wh"}],
    "tokens": [{"id": "r1", "kind": "row", "at": "app"}],
    "counters": [{"id": "landed", "label": "Rows landed", "count": {"at": "wh"}}],
    "steps": [
        {"title": "A row is written", "caption": "An order is saved in the app database as one row.", "focus": ["app"]},
        {"title": "It enters the log", "caption": "Change data capture copies the new row into the event log.",
         "move": {"r1": "log"}, "flow": ["l1"], "focus": ["log"]},
        {"title": "It lands", "caption": "The loader reads the log and writes the row into the warehouse.",
         "move": {"r1": "wh"}, "flow": ["l2"], "focus": ["wh"]},
    ],
}


# ---------- helpers ----------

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


def links_of(spec):
    out = []
    for i, l in enumerate(spec.get("links", [])):
        if isinstance(l, list):
            l = {"id": f"link{i + 1}", "a": l[0] if l else None, "b": l[1] if len(l) > 1 else None}
        out.append({"style": "solid", "appear": 1, "state": "open", **l})
    return out


def as_list(v):
    return v if isinstance(v, list) else [v]


# ---------- state resolution (the single source of truth) ----------

def resolve(spec):
    """Return (states, problems). states[i] is the scene after step i+1."""
    places = {p["id"]: p for p in spec.get("places", [])}
    links = {l["id"]: l for l in links_of(spec)}
    kinds = spec.get("kinds", {})
    tokens = {t["id"]: {"kind": t["kind"], "at": t["at"]} for t in spec.get("tokens", [])}
    status = {pid: p.get("status", "ok") for pid, p in places.items()}
    lstate = {lid: l["state"] for lid, l in links.items()}
    problems, states = [], []
    for i, st in enumerate(spec.get("steps", []), 1):
        where = f"step {i}"
        visible = {pid for pid, p in places.items() if p.get("appear", 1) <= i}
        vlinks = {lid for lid, l in links.items() if l["appear"] <= i and l["a"] in visible and l["b"] in visible}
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
            else:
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
        for lid, s in st.get("link", {}).items():
            if lid not in links:
                problems.append(f"{where}: unknown link {lid!r}")
            elif s not in LINK_STATES:
                problems.append(f"{where}: link state {s!r} must be one of {', '.join(LINK_STATES)}")
            else:
                lstate[lid] = s
        for lid in st.get("flow", []):
            if lid not in links:
                problems.append(f"{where}: flow on unknown link {lid!r}")
            elif lid not in vlinks:
                problems.append(f"{where}: flow on link {lid!r}, which isn't visible yet")
        for n in st.get("notes", []):
            if n.get("at") not in places:
                problems.append(f"{where}: note at unknown place {n.get('at')!r}")
            elif n["at"] not in visible:
                problems.append(f"{where}: note at {n['at']!r}, which isn't visible yet")
            if n.get("tone", "info") not in TONES:
                problems.append(f"{where}: note tone must be one of {', '.join(TONES)}")
        for tid, t in tokens.items():
            if t["at"] not in places:
                problems.append(f"{where}: token {tid!r} is at unknown place {t['at']!r}")
            elif t["at"] not in visible:
                problems.append(f"{where}: token {tid!r} is at {t['at']!r}, which isn't visible yet")
            if t["kind"] not in kinds:
                problems.append(f"{where}: token {tid!r} has unknown kind {t['kind']!r}")
        counts = {}
        for c in spec.get("counters", []):
            q = c.get("count", {})
            if "status" in q:
                n = sum(1 for p, s in status.items() if s == q["status"] and p in visible)
            elif "link" in q:
                n = sum(1 for l, s in lstate.items() if s == q["link"] and l in vlinks)
            else:
                n = sum(1 for t in tokens.values()
                        if ("kind" not in q or t["kind"] in as_list(q["kind"]))
                        and ("at" not in q or t["at"] in as_list(q["at"])))
            counts[c["id"]] = n
        states.append({"tokens": {k: dict(v) for k, v in tokens.items()}, "status": dict(status),
                       "links": {l: lstate[l] for l in sorted(vlinks)}, "visible": sorted(visible),
                       "flow": list(st.get("flow", [])), "notes": [dict(n) for n in st.get("notes", [])],
                       "focus": list(st.get("focus", [])), "counts": counts})
    return states, problems


def counter_view(c, n, step):
    """What a counter card shows at a step: (text_key, value, tone)."""
    if step < c.get("from", 1):
        return "not_yet", None, ""
    fmt = c.get("format", "number")
    good = c.get("good")
    tone = ""
    if good == "zero":
        tone = "good" if n == 0 else "bad"
    elif good == "nonzero":
        tone = "good" if n > 0 else "bad"
    elif good == "max":
        tone = "good" if n >= c.get("of", n) else ""
    if fmt == "yesno":
        return ("yes" if n > 0 else "no"), None, tone
    if fmt == "fraction":
        return "of", [n, c.get("of", 0)], tone
    return "number", n, tone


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
    n = len(spec["steps"])

    ids = {}
    for group in ("places", "tokens"):
        for x in spec.get(group, []):
            if not x.get("id") or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", x["id"]):
                errors.append(f"{group}: id {x.get('id')!r} must be lowercase letters, digits, - or _")
            if x.get("id") in ids:
                errors.append(f"duplicate id {x.get('id')!r}")
            ids[x.get("id")] = group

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
        if p.get("shape", "box") not in SHAPES:
            errors.append(f"place {p['id']}: shape must be one of {', '.join(SHAPES)}")
        if not 1 <= p.get("appear", 1) <= n:
            errors.append(f"place {p['id']}: appear must be a step number from 1 to {n}")
        if p.get("color") and not re.fullmatch(r"#[0-9a-fA-F]{6}", p["color"]) and p["color"] not in PALETTE:
            errors.append(f"place {p['id']}: color must be #rrggbb or one of {', '.join(PALETTE)}")
        if p.get("icon") and p["icon"] not in ICONS:
            close = [k for k in ICONS if p["icon"].split("-")[0] in k][:6]
            errors.append(f"place {p['id']}: unknown icon {p['icon']!r}" + (f"; try {', '.join(close)}" if close else
                                                                             "; run `explainer.py icons` for the list"))
        for x in range(at[0], at[0] + size[0]):
            for y in range(at[1], at[1] + size[1]):
                if (x, y) in cells:
                    errors.append(f"places {cells[(x, y)]} and {p['id']} overlap at grid cell ({x}, {y})")
                cells[(x, y)] = p["id"]
    lids = set()
    for l in links_of(spec):
        if l.get("id") in lids:
            errors.append(f"duplicate link id {l.get('id')!r}")
        lids.add(l.get("id"))
        if l.get("a") not in places or l.get("b") not in places:
            errors.append(f"link {l.get('id')}: a and b must be known places")
        if l["style"] not in ("solid", "dashed"):
            errors.append(f"link {l.get('id')}: style must be solid or dashed")
        if l["state"] not in LINK_STATES:
            errors.append(f"link {l.get('id')}: state must be one of {', '.join(LINK_STATES)}")

    th = spec.get("theme")
    if isinstance(th, str) and th not in PRESETS or isinstance(th, dict) and th.get("preset", "mist") not in PRESETS:
        errors.append(f"theme must be one of {', '.join(PRESETS)} or an object with preset, light and dark")
    for theme_name, theme in zip(("light", "dark"), themes(spec)):
        for k in ("ink", "muted"):
            if contrast(theme[k], theme["paper"]) < 4.5:
                warns.append(f"{theme_name} theme {k} is under 4.5:1 against the paper: text won't meet WCAG AA")
        for k, v in spec["kinds"].items():
            col = v.get("dark", v.get("color", "")) if theme_name == "dark" else v.get("color", "")
            if re.fullmatch(r"#[0-9a-fA-F]{6}", col) and contrast(col, theme["panel"]) < 3:
                warns.append(f"kind {k}: {col} is under 3:1 against the {theme_name} panel; tokens will be hard to see")
    for k, v in spec["kinds"].items():
        if not v.get("label"):
            errors.append(f"kind {k}: no label for the legend")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", v.get("color", "")):
            errors.append(f"kind {k}: color must be #rrggbb")
        if "dark" in v and not re.fullmatch(r"#[0-9a-fA-F]{6}", v["dark"]):
            errors.append(f"kind {k}: dark must be #rrggbb")

    if not 3 <= n <= 12:
        warns.append(f"{n} steps; 3 to 12 keeps one lesson to one idea (split it into two lessons)")
    for i, st in enumerate(spec["steps"], 1):
        unknown = set(st) - STEP_FIELDS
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
                   + len(st.get("turn", {})) + len(st.get("status", {})) + len(st.get("link", {})))
        appearing = sum(1 for p in spec["places"] if p.get("appear", 1) == i and i > 1)
        if i > 1 and changes == 0 and appearing == 0 and not st.get("flow") and not st.get("notes") and not st.get("focus"):
            warns.append(f"step {i}: nothing on the diagram changes; a step should show something")
        if changes > 6:
            warns.append(f"step {i}: {changes} changes at once; split it so each step shows one idea")
        if len(st.get("notes", [])) > 3:
            warns.append(f"step {i}: more than 3 notes compete for attention")
        for note in st.get("notes", []):
            if words(note.get("text")) == 0:
                errors.append(f"step {i}: a note has no text")
            elif words(note["text"]) > 6:
                warns.append(f"step {i}: note {note['text']!r} over 6 words; notes are labels, the caption explains")
        for f in st.get("focus", []):
            if f not in places:
                errors.append(f"step {i}: focus {f!r} isn't a place")
        card = st.get("card")
        if card is not None:
            rows = card.get("rows", []) if isinstance(card, dict) else []
            if not isinstance(card, dict) or not card.get("title") or not 2 <= len(rows) <= 6:
                errors.append(f"step {i}: a card needs a title and 2 to 6 rows")
            for r in rows:
                if not r.get("label") or not r.get("verdict"):
                    errors.append(f"step {i}: every card row needs a label and a verdict")
                elif words(r["label"]) > 5 or words(r["verdict"]) > 3:
                    warns.append(f"step {i}: card row {r['label']!r} is long; a label of 5 words and a verdict of 3 scan best")
                if r.get("tone", "info") not in TONES:
                    errors.append(f"step {i}: card row tone must be one of {', '.join(TONES)}")
        if st.get("kind") is not None and st["kind"] not in STEP_KINDS:
            errors.append(f"step {i}: kind must be one of {', '.join(STEP_KINDS)}")
        if st.get("short") is not None and not 1 <= words(st["short"]) <= 3:
            warns.append(f"step {i}: short label should be 1-3 words; it sits in the step rail")
        if words(st.get("more")) > 45:
            warns.append(f"step {i}: second paragraph is {words(st['more'])} words; keep it under 45")
        blocks = st.get("blocks", [])
        if not isinstance(blocks, list):
            errors.append(f"step {i}: blocks must be a list")
            blocks = []
        if len(blocks) > 2:
            warns.append(f"step {i}: {len(blocks)} blocks; more than 2 crowd the step panel")
        for b in blocks:
            bt = b.get("type") if isinstance(b, dict) else None
            if bt not in BLOCK_TYPES:
                errors.append(f"step {i}: block type must be one of {', '.join(BLOCK_TYPES)}")
                continue
            if bt == "callout":
                if b.get("tone", "insight") not in CALLOUT_TONES:
                    errors.append(f"step {i}: callout tone must be one of {', '.join(CALLOUT_TONES)}")
                if words(b.get("text")) < 4:
                    errors.append(f"step {i}: callout text under 4 words")
                elif words(b["text"]) > 35:
                    warns.append(f"step {i}: callout is {words(b['text'])} words; one or two sentences")
            elif bt == "number":
                if not b.get("value") or not b.get("text"):
                    errors.append(f"step {i}: a number block needs value and text")
                elif len(str(b["value"])) > 8:
                    warns.append(f"step {i}: number value {b['value']!r} is long; a stat reads at a glance")
                if not (b.get("source") or st.get("source")):
                    warns.append(f"step {i}: number block {b.get('value')!r} has no source (on the block or the step)")
            elif bt == "strip":
                items = b.get("items", [])
                if not 2 <= len(items) <= 12:
                    errors.append(f"step {i}: a strip needs 2 to 12 items")
                for it in items:
                    if not isinstance(it, dict) or not it.get("text"):
                        errors.append(f"step {i}: strip items are {{text, kind}}")
                        break
                    if it.get("kind") and it["kind"] not in spec["kinds"]:
                        errors.append(f"step {i}: strip item kind {it['kind']!r} isn't in kinds")
                    if len(it["text"]) > 10:
                        warns.append(f"step {i}: strip item {it['text']!r} over 10 characters")
            elif bt == "code":
                lines = b.get("lines", [])
                if not lines:
                    errors.append(f"step {i}: a code block needs lines")
                if len(lines) > 12:
                    warns.append(f"step {i}: code block over 12 lines")
                if any(len(str(x)) > 56 for x in lines):
                    warns.append(f"step {i}: a code line over 56 characters wraps in the step panel")
        if st.get("zoom") is not None:
            z = st["zoom"]
            if not isinstance(z, (int, float)) or not 1 <= z <= 3:
                errors.append(f"step {i}: zoom must be a number from 1 to 3")
            if not st.get("focus"):
                errors.append(f"step {i}: zoom needs focus places to zoom to")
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
            for v in as_list(q[kk]) if kk in q else []:
                if (kk == "kind" and v not in spec["kinds"]) or (kk == "at" and v not in places):
                    errors.append(f"counter {c['id']}: unknown {kk} {v!r}")
        if "link" in q and q["link"] not in LINK_STATES:
            errors.append(f"counter {c['id']}: link must be one of {', '.join(LINK_STATES)}")
        if c.get("format", "number") not in ("number", "fraction", "yesno"):
            errors.append(f"counter {c['id']}: format must be number, fraction or yesno")
        if c.get("format") == "fraction" and not isinstance(c.get("of"), int):
            errors.append(f"counter {c['id']}: a fraction needs an integer 'of'")
        if c.get("good") not in (None, "zero", "nonzero", "max"):
            errors.append(f"counter {c['id']}: good must be zero, nonzero or max")
        shown = [counter_view(c, s["counts"][c["id"]], i) for i, s in enumerate(states, 1)]
        if len({json.dumps(v) for v in shown}) == 1:
            warns.append(f"counter {c['id']} never changes; a fixed number is chrome, not a live count")
        if c.get("format") == "fraction" and any(s["counts"][c["id"]] > c.get("of", 0) for s in states):
            errors.append(f"counter {c['id']}: the count goes above its 'of'")

    for lang, tr in spec.get("translations", {}).items():
        miss = [k for k in ("title", "promise") if not tr.get(k)]
        for i, st in enumerate(spec["steps"]):
            ts = tr.get("steps", [])[i] if i < len(tr.get("steps", [])) else {}
            if not (ts.get("title") and ts.get("caption")):
                miss.append(f"steps[{i + 1}]")
            elif len(ts.get("notes", [])) != len(st.get("notes", [])):
                miss.append(f"steps[{i + 1}].notes")
            elif st.get("short") and not ts.get("short"):
                miss.append(f"steps[{i + 1}].short")
            elif st.get("more") and not ts.get("more"):
                miss.append(f"steps[{i + 1}].more")
            elif len(ts.get("blocks", [])) != len(st.get("blocks", [])):
                miss.append(f"steps[{i + 1}].blocks")
            elif st.get("card") and (not ts.get("card", {}).get("title")
                                     or len(ts["card"].get("rows", [])) != len(st["card"].get("rows", []))
                                     or not all(r.get("label") and r.get("verdict") for r in ts["card"]["rows"])):
                miss.append(f"steps[{i + 1}].card")
        if les.get("goals") and len(tr.get("goals", [])) != len(les["goals"]):
            miss.append("goals")
        miss += [f"places.{p}" for p in places if p not in tr.get("places", {})]
        miss += [f"kinds.{k}" for k in spec["kinds"] if k not in tr.get("kinds", {})]
        miss += [f"counters.{c['id']}" for c in spec.get("counters", []) if c.get("id") not in tr.get("counters", {})]
        if les.get("next") and not tr.get("next"):
            miss.append("next")
        if miss:
            errors.append(f"translation {lang}: missing {', '.join(miss[:6])}{' ...' if len(miss) > 6 else ''}")
        if lang not in CHROME and not tr.get("chrome"):
            warns.append(f"translation {lang}: no chrome strings (buttons, labels); English ones will show")
        elif tr.get("chrome"):
            gaps = [k for k in CHROME["en"] if k not in tr["chrome"]]
            if gaps:
                warns.append(f"translation {lang}: chrome missing {', '.join(gaps[:5])}; English shows there")
    goals = les.get("goals")
    if goals is not None:
        if not isinstance(goals, list) or not 2 <= len(goals) <= 6:
            errors.append("lesson.goals: 2 to 6 goals, each {text, step}")
        else:
            last = 0
            for g in goals:
                if not isinstance(g, dict) or not g.get("text") or not isinstance(g.get("step"), int):
                    errors.append("lesson.goals: each goal needs text and an integer step")
                    continue
                if not 1 <= g["step"] <= n:
                    errors.append(f"goal {g['text']!r}: step {g['step']} isn't a step of this lesson")
                if g["step"] < last:
                    warns.append(f"goal {g['text']!r}: goals should be in step order")
                last = g["step"]
                if words(g["text"]) > 10:
                    warns.append(f"goal {g['text']!r}: over 10 words")
            if goals and isinstance(goals[-1], dict) and goals[-1].get("step", 0) < n - 2:
                warns.append("the last goal is met well before the last step; what do the final steps teach?")
    if les.get("minutes") and n and les["minutes"] > n * 2:
        warns.append(f"{les['minutes']} minutes for {n} steps; check the estimate")
    return errors, warns


# ---------- drawing ----------

TW, TH, ZH = 56, 28, 22


def iso(x, y, z):
    return ((x - y) * TW / 2, (x + y) * TH / 2 - z * ZH)


def pts(ps):
    return " ".join(f"{a:.1f},{b:.1f}" for a, b in ps)


def prism(x, y, w, d, z0, z1, base):
    top = [iso(x, y, z1), iso(x + w, y, z1), iso(x + w, y + d, z1), iso(x, y + d, z1)]
    left = [iso(x, y + d, z1), iso(x + w, y + d, z1), iso(x + w, y + d, z0), iso(x, y + d, z0)]
    right = [iso(x + w, y, z1), iso(x + w, y + d, z1), iso(x + w, y + d, z0), iso(x + w, y, z0)]
    return (f'<polygon class="face top" points="{pts(top)}" fill="{shade(base, 1.06)}"/>'
            f'<polygon class="face left" points="{pts(left)}" fill="{shade(base, 0.86)}"/>'
            f'<polygon class="face right" points="{pts(right)}" fill="{shade(base, 0.72)}"/>')


def top_of(p):
    w, d, h = p.get("size", [2, 2, 1])
    return {"slab": 0.45, "tower": h * 1.8, "person": 2.2, "building": h, "queue": 0.8,
            "gateway": h + 0.4}.get(p.get("shape", "box"), h)


def shape_svg(p, base):
    x, y = p["at"]
    w, d, h = p.get("size", [2, 2, 1])
    s = p.get("shape", "box")
    if s == "slab":
        return prism(x + 0.1, y + 0.1, w - 0.2, d - 0.2, 0, 0.45, base)
    if s == "server":
        out = ""
        units = max(2, round(h * 1.6))
        dark = shade(base, 0.42) if luminance(base) > 0.2 else base
        for u in range(units):
            z0, z1 = u * h / units, (u + 1) * h / units - 0.05
            out += prism(x + 0.2, y + 0.2, w - 0.4, d - 0.4, z0, z1, dark)
            a, b = iso(x + 0.45, y + d - 0.2, (z0 + z1) / 2), iso(x + w - 0.7, y + d - 0.2, (z0 + z1) / 2)
            out += f'<line class="slit" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>'
            lx, ly = iso(x + w - 0.4, y + d - 0.2, (z0 + z1) / 2)
            out += f'<circle class="led" cx="{lx:.1f}" cy="{ly:.1f}" r="1.6"/>'
        return out
    if s == "building":
        body = prism(x + 0.1, y + 0.2, w - 0.2, d - 0.4, 0, h * 0.75, base)
        ra, rb = iso(x + 0.1, y + d / 2, h), iso(x + w - 0.1, y + d / 2, h)
        e1, e2 = iso(x + 0.1, y + d - 0.2, h * 0.75), iso(x + w - 0.1, y + d - 0.2, h * 0.75)
        b2 = iso(x + w - 0.1, y + 0.2, h * 0.75)
        b1 = iso(x + 0.1, y + 0.2, h * 0.75)
        roof = (f'<polygon class="face" points="{pts([b1, b2, rb, ra])}" fill="{shade(base, 0.96)}"/>'
                f'<polygon class="face" points="{pts([ra, rb, e2, e1])}" fill="{shade(base, 0.8)}"/>'
                f'<polygon class="face" points="{pts([e2, rb, b2])}" fill="{shade(base, 0.68)}"/>')
        cols = ""
        nc = max(3, int(w * 2))
        for k in range(1, nc):
            fx = x + 0.1 + k * (w - 0.2) / nc
            a, b = iso(fx, y + d - 0.2, h * 0.68), iso(fx, y + d - 0.2, 0.08)
            cols += f'<line class="col" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>'
        return body + cols + roof
    if s == "cylinder":
        cx, cy = iso(x + w / 2, y + d / 2, 0)
        rx = (w + d) * TW / 4 * 0.62
        ry = rx / 2
        ty = cy - h * ZH
        body = (f'<path class="face left" fill="{shade(base, 0.84)}" d="M{cx - rx:.1f},{ty:.1f}L{cx - rx:.1f},{cy:.1f}'
                f'A{rx:.1f},{ry:.1f} 0 0 0 {cx + rx:.1f},{cy:.1f}L{cx + rx:.1f},{ty:.1f}Z"/>')
        bands = "".join(f'<path class="band" d="M{cx - rx:.1f},{ty + k * h * ZH / 3:.1f}A{rx:.1f},{ry:.1f} 0 0 0 {cx + rx:.1f},{ty + k * h * ZH / 3:.1f}"/>'
                        for k in (1, 2))
        return body + bands + f'<ellipse class="face top" cx="{cx:.1f}" cy="{ty:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{shade(base, 1.06)}"/>'
    if s == "tower":
        pad = prism(x + 0.5, y + 0.5, w - 1, d - 1, 0, 0.2, base)
        bx, by = iso(x + w / 2, y + d / 2, 0.2)
        tx, ty = iso(x + w / 2, y + d / 2, h * 1.8)
        lx, rx_ = bx - 11, bx + 11
        path = f"M{lx:.1f},{by:.1f}L{tx:.1f},{ty:.1f}L{rx_:.1f},{by:.1f}"
        for k in range(1, 5):
            f = k / 5
            ya = by + (ty - by) * f
            path += f"M{lx + (tx - lx) * f:.1f},{ya:.1f}L{rx_ + (tx - rx_) * f:.1f},{ya:.1f}"
        waves = "".join(f'<path class="wave" d="M{tx - r:.1f},{ty - r * 0.6:.1f}A{r},{r} 0 0 0 {tx - r:.1f},{ty + r * 0.6:.1f}'
                        f'M{tx + r:.1f},{ty - r * 0.6:.1f}A{r},{r} 0 0 1 {tx + r:.1f},{ty + r * 0.6:.1f}"/>' for r in (6, 11))
        return pad + f'<path class="mast" d="{path}"/>' + waves
    if s == "person":
        cx, cy = iso(x + w / 2, y + d / 2, 0)
        col = place_color(p) if p.get("color") else "#4a7c8c"
        return (f'<ellipse cx="{cx:.1f}" cy="{cy + 2:.1f}" rx="15" ry="7.5" fill="{shade(col, 0.6)}"/>'
                f'<ellipse cx="{cx:.1f}" cy="{cy - 1:.1f}" rx="15" ry="7.5" fill="{shade(col, 0.85)}"/>'
                f'<rect x="{cx - 7:.1f}" y="{cy - 30:.1f}" width="14" height="26" rx="6" fill="{col}"/>'
                f'<circle cx="{cx:.1f}" cy="{cy - 38:.1f}" r="7.5" fill="#e9c9a8" stroke="{shade(col, 0.5)}" stroke-width="1"/>')
    if s == "laptop":
        sh = max(1.0, min(h, 1.8))
        base_ = prism(x + 0.15, y + 0.45, w - 0.3, d - 0.6, 0, 0.12, shade(base, 0.92))
        keys = "".join(f'<line class="key" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>'
                       for k in (0.35, 0.55, 0.75)
                       for a, b in [(iso(x + 0.4, y + 0.45 + k * (d - 0.6), 0.13), iso(x + w - 0.4, y + 0.45 + k * (d - 0.6), 0.13))])
        lid = prism(x + 0.15, y + 0.3, w - 0.3, 0.12, 0.12, 0.12 + sh, shade(base, 0.8))
        sy_ = y + 0.42
        scr = [iso(x + 0.3, sy_, 0.12 + sh - 0.12), iso(x + w - 0.3, sy_, 0.12 + sh - 0.12), iso(x + w - 0.3, sy_, 0.27), iso(x + 0.3, sy_, 0.27)]
        return base_ + keys + lid + f'<polygon class="screen" points="{pts(scr)}"/>'
    if s == "phone":
        px, py, pw, pd = x + w / 2 - 0.35, y + d / 2 - 0.15, 0.7, 0.3
        body = prism(px, py, pw, pd, 0, h, "#3a464d")
        fy = py + pd
        scr = [iso(px + 0.08, fy, h - 0.12), iso(px + pw - 0.08, fy, h - 0.12), iso(px + pw - 0.08, fy, 0.15), iso(px + 0.08, fy, 0.15)]
        return body + f'<polygon class="screen" points="{pts(scr)}"/>'
    if s == "cloud":
        cx, cy = iso(x + w / 2, y + d / 2, h * 0.55)
        gx, gy = iso(x + w / 2, y + d / 2, 0)
        r = (w + d) * 6.2
        blobs = [(-0.95, 0.18, 0.72), (0, -0.32, 1.0), (0.98, 0.15, 0.7), (0.4, 0.32, 0.75), (-0.4, 0.34, 0.75)]
        back = "".join(f'<circle cx="{cx + a * r:.1f}" cy="{cy + b * r + 5:.1f}" r="{c * r:.1f}"/>' for a, b, c in blobs)
        front = "".join(f'<circle cx="{cx + a * r:.1f}" cy="{cy + b * r:.1f}" r="{c * r:.1f}"/>' for a, b, c in blobs)
        return (f'<ellipse class="shadow" cx="{gx:.1f}" cy="{gy:.1f}" rx="{r * 1.4:.1f}" ry="{r * 0.55:.1f}"/>'
                f'<g class="face left" fill="{shade(base, 0.8)}">{back}</g><g class="face top" fill="{shade(base, 1.06)}">{front}</g>')
    if s == "vault":
        return prism(x, y, w, d, 0, h, base) + face_group(p, "left", min(w, h) * 0.78, VAULT_DOOR, "door")
    if s == "queue":
        out = prism(x, y + 0.25, w, d - 0.5, 0, 0.3, shade(base, 0.9))
        n_ = max(3, int(w * 2))
        step = (w - 0.3) / n_
        for k in range(n_):
            out += prism(x + 0.15 + k * step, y + 0.45, step * 0.72, d - 0.9, 0.3, 0.75, base if k % 2 else shade(base, 1.08))
        return out
    if s == "bucket":
        cx, cy = iso(x + w / 2, y + d / 2, 0)
        rt = (w + d) * TW / 4 * 0.64
        rb = rt * 0.72
        ty = cy - h * ZH
        body = (f'<path class="face left" fill="{shade(base, 0.82)}" d="M{cx - rt:.1f},{ty:.1f}L{cx - rb:.1f},{cy:.1f}'
                f'A{rb:.1f},{rb / 2:.1f} 0 0 0 {cx + rb:.1f},{cy:.1f}L{cx + rt:.1f},{ty:.1f}Z"/>')
        rim = (f'<ellipse class="face top" cx="{cx:.1f}" cy="{ty:.1f}" rx="{rt:.1f}" ry="{rt / 2:.1f}" fill="{shade(base, 1.05)}"/>'
               f'<ellipse class="inner" cx="{cx:.1f}" cy="{ty + 1:.1f}" rx="{rt * 0.84:.1f}" ry="{rt * 0.4:.1f}" fill="{shade(base, 0.7)}"/>')
        return body + rim
    if s == "gateway":
        pw_ = min(0.55, w * 0.25)
        return (prism(x + 0.1, y + 0.2, pw_, d - 0.4, 0, h, shade(base, 0.95))
                + prism(x + w - 0.1 - pw_, y + 0.2, pw_, d - 0.4, 0, h, shade(base, 0.95))
                + prism(x + 0.05, y + 0.15, w - 0.1, d - 0.3, h, h + 0.4, base))
    return prism(x, y, w, d, 0, h, base)


VAULT_DOOR = ('<circle cx="12" cy="12" r="9.5" class="ring"/><circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="1.6" class="hub"/>'
              '<path d="M12 5.5v4.9M12 13.6v4.9M5.5 12h4.9M13.6 12h4.9"/>')


def face_group(p, face, k, inner, cls="decal"):
    """`inner` (24x24 icon space) mapped onto a face of the place's box, k grid units across."""
    x, y = p["at"]
    w, d, h = p.get("size", [2, 2, 1])
    s = k / 24
    shape = p.get("shape", "box")
    hh = {"slab": 0.45, "building": h * 0.75}.get(shape, h)
    if face == "left":
        cz = hh / 2
        ex, ey = iso(x + w / 2 - k / 2, y + d, cz + k / 2)
        m = (28 * s, 14 * s, 0, ZH * s, ex, ey)
    elif face == "screen":
        if shape == "laptop":
            sh = max(1.0, min(h, 1.8))
            cz, fy = 0.2 + sh / 2, y + 0.42
        else:
            cz, fy = h / 2, y + d / 2 + 0.15
        ex, ey = iso(x + w / 2 - k / 2, fy, cz + k / 2)
        m = (28 * s, 14 * s, 0, ZH * s, ex, ey)
    elif face == "top":
        ex, ey = iso(x + w / 2 - k / 2, y + d / 2 - k / 2, top_of(p) + 0.01)
        m = (28 * s, 14 * s, -28 * s, 14 * s, ex, ey)
    else:  # flat: upright, unskewed, centred on the body
        z = {"cloud": h * 0.5, "gateway": h + 0.2, "bucket": h * 0.45, "cylinder": h * 0.5}.get(shape, h / 2)
        cx, cy = iso(x + w / 2, y + d / 2, z)
        if shape in ("cylinder", "bucket"):
            cy += (w + d) * TH / 8
        px_ = k * 24 / 24 * 22
        s = px_ / 24
        m = (s, 0, 0, s, cx - px_ / 2, cy - px_ / 2)
    return f'<g class="{cls}" transform="matrix({",".join(f"{v:.3f}" for v in m)})">{inner}</g>'


def decal_svg(p):
    face = p.get("decal", DECAL_FACE.get(p.get("shape", "box"), "left")) if p.get("icon") else "none"
    if face in (None, False, "none") or p.get("icon") not in ICONS:
        return ""
    w, d, h = p.get("size", [2, 2, 1])
    shape = p.get("shape", "box")
    k = {"left": min(w, h * 0.9, 1.6) * 0.75, "top": min(w, d) * 0.55, "screen": 0.75 if shape == "phone" else min(w - 0.8, 1.1)}.get(
        face, min(w, d) * 0.62 if shape != "gateway" else 0.8)
    if shape == "cloud":
        k = (w + d) * 0.3
    return face_group(p, face, max(k, 0.45), ICONS[p["icon"]])


def pill(cx, cy, text, cls, data="", icon=None):
    ico = ICONS.get(icon) if icon else None
    wpx = max(36, 6.4 * len(text) + 18 + (16 if ico else 0))
    glyph = (f'<g class="pico" transform="translate({-wpx / 2 + 7:.1f},-6) scale(.5)">{ico}</g>' if ico else "")
    tx = 8 if ico else 0
    return (f'<g class="pill {cls}" transform="translate({cx:.1f},{cy:.1f})"{data}><g class="pin">'
            f'<rect x="{-wpx / 2:.1f}" y="-10" width="{wpx:.1f}" height="20" rx="10"/>{glyph}'
            f'<text text-anchor="middle" x="{tx}" y="4">{html.escape(text)}</text></g></g>')


def place_svg(p):
    base = place_color(p) if p.get("shape") != "person" else "#d9e1e4"
    x, y = p["at"]
    w, d, _ = p.get("size", [2, 2, 1])
    cx, cy = iso(x + w / 2, y + d / 2, top_of(p))
    lx, ly = iso(x + w, y + d, 0)
    mark = f'<g class="mark" transform="translate({cx:.1f},{cy - 6:.1f})"><circle r="9"/><path d="M-4,-4L4,4M4,-4L-4,4"/></g>'
    return f'<g class="place" data-id="{p["id"]}">{shape_svg(p, base)}{decal_svg(p)}{mark}</g>'


def label_svg(p):
    x, y = p["at"]
    w, d, _ = p.get("size", [2, 2, 1])
    lx, ly = iso(x + w, y + d, 0)
    return pill(lx - TW / 4, ly + 16, p["label"], "plabel", f' data-i18n-place="{p["id"]}" data-for="{p["id"]}"',
                p.get("icon"))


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
    t1 = exit_t(pa, ax, ay, dx, dy) + 0.08
    t2 = 1 - exit_t(pb, bx, by, -dx, -dy) - 0.12
    return (ax + t1 * dx, ay + t1 * dy), (ax + t2 * dx, ay + t2 * dy)


def link_svg(l, pmap):
    (ax, ay), (bx, by) = link_ends(pmap[l["a"]], pmap[l["b"]])
    x1, y1 = iso(ax, ay, 0)
    x2, y2 = iso(bx, by, 0)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    return (f'<g class="link {l["style"]}" data-id="{l["id"]}">'
            f'<path id="lp-{l["id"]}" d="M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}" marker-end="url(#arrow)"/>'
            f'<g class="badge" transform="translate({mx:.1f},{my - 12:.1f})"><circle r="8"/>'
            f'<path class="lock" d="M-3.5,-0.5h7v5h-7zM-2,-0.5v-2a2,2 0 0 1 4,0v2"/>'
            f'<path class="cross" d="M-3,-3L3,3M3,-3L-3,3"/></g></g>')


def floor_svg(spec):
    xs, ys = [], []
    for p in spec["places"]:
        w, d, _ = p.get("size", [2, 2, 1])
        xs += [p["at"][0], p["at"][0] + w]
        ys += [p["at"][1], p["at"][1] + d]
    x0, x1, y0, y1 = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
    lines = []
    for gx in range(x0, x1 + 1):
        a, b = iso(gx, y0, 0), iso(gx, y1, 0)
        lines.append(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}")
    for gy in range(y0, y1 + 1):
        a, b = iso(x0, gy, 0), iso(x1, gy, 0)
        lines.append(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}")
    return f'<path class="floor" d="{"".join(lines)}"/>'


def token_xy(places, at, slot):
    p = places[at]
    x, y = p["at"]
    w, d, h = p.get("size", [2, 2, 1])
    if p.get("shape") == "person":
        return iso(x + w - 0.1 + (slot % 3) * 0.55, y + d / 2 + 0.5, 0.45 + (slot // 3) * 0.6)
    top = {"slab": 0.45, "tower": 0.2, "building": h + 0.05, "laptop": 0.12, "queue": 0.75, "gateway": 0.05,
           "cloud": h * 0.85}.get(p.get("shape", "box"), h)
    cols = max(1, min(4, w * 2))
    sx, sy = slot % cols, slot // cols
    gx = x + (sx + 0.5) * (w / cols)
    gy = y + d / 2 - 0.5 + (sy % 2) * 0.9
    if p.get("shape") == "building":
        gy = y + d / 2
    return iso(gx, gy, top + 0.35 + (sy // 2) * 0.7)


def place_box(p):
    x, y = p["at"]
    w, d, _ = p.get("size", [2, 2, 1])
    hh = top_of(p)
    xs, ys = [], []
    for gx, gy, gz in ((x, y, hh + 1.3), (x + w, y, 0), (x, y + d, 0), (x + w, y + d, 0), (x + w, y + d, hh + 1.3), (x, y, 0)):
        a, b = iso(gx, gy, gz)
        xs.append(a)
        ys.append(b)
    return min(xs), min(ys), max(xs), max(ys)


def camera(spec, focus, zoom):
    """viewBox [x, y, w, h] that frames the focus places, zoomed in by at most `zoom`."""
    bx, by, bw, bh = bounds(spec)
    if not zoom or not focus:
        return [round(bx, 1), round(by, 1), round(bw, 1), round(bh, 1)]
    pm = {p["id"]: p for p in spec["places"]}
    boxes = [place_box(pm[f]) for f in focus if f in pm]
    if not boxes:
        return [round(bx, 1), round(by, 1), round(bw, 1), round(bh, 1)]
    x0 = min(b[0] for b in boxes) - 50
    y0 = min(b[1] for b in boxes) - 40
    x1 = max(b[2] for b in boxes) + 50
    y1 = max(b[3] for b in boxes) + 40
    sc = max((x1 - x0) / bw, (y1 - y0) / bh, 1 / zoom)
    sc = min(sc, 1)
    w, h = bw * sc, bh * sc
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vx = min(max(cx - w / 2, bx), bx + bw - w)
    vy = min(max(cy - h / 2, by), by + bh - h)
    return [round(vx, 1), round(vy, 1), round(w, 1), round(h, 1)]


def bake(spec):
    states, _ = resolve(spec)
    places = {p["id"]: p for p in spec["places"]}
    baked = []
    for i, s in enumerate(states, 1):
        slots, pos = {}, {}
        for tid in sorted(s["tokens"], key=lambda t: (s["tokens"][t]["at"], t)):
            t = s["tokens"][tid]
            k = slots.get(t["at"], 0)
            slots[t["at"]] = k + 1
            x, y = token_xy(places, t["at"], k)
            pos[tid] = {"x": round(x, 1), "y": round(y, 1), "kind": t["kind"], "at": t["at"]}
        cards = []
        for c in spec.get("counters", []):
            key, val, tone = counter_view(c, s["counts"][c["id"]], i)
            cards.append({"id": c["id"], "key": key, "val": val, "tone": tone})
        notes, stack = [], {}
        for j, n in enumerate(s["notes"]):
            p = places[n["at"]]
            x, y = p["at"]
            w, d, _ = p.get("size", [2, 2, 1])
            nx, ny = iso(x + w / 2, y + d / 2, top_of(p) + (0.3 if p.get("shape") == "person" else 0.9))
            k = stack.get(n["at"], 0)
            stack[n["at"]] = k + 1
            notes.append({"x": round(nx, 1), "y": round(ny - 16 - k * 24, 1), "tone": n.get("tone", "info"), "i": j})
        card = spec["steps"][i - 1].get("card")
        baked.append({"tokens": pos, "status": s["status"], "links": s["links"], "visible": s["visible"],
                      "flow": s["flow"], "notes": notes, "focus": s["focus"], "cards": cards,
                      "card": [r.get("tone", "info") for r in card["rows"]] if card else None,
                      "view": camera(spec, s["focus"], spec["steps"][i - 1].get("zoom")),
                      "kind": spec["steps"][i - 1].get("kind"),
                      "blocks": [{k: v for k, v in b.items() if k in ("type", "tone", "value", "source", "lang")}
                                 | ({"kinds": [it.get("kind") for it in b.get("items", [])]} if b.get("type") == "strip" else {})
                                 for b in spec["steps"][i - 1].get("blocks", [])]})
    return baked


def bounds(spec):
    xs, ys = [], []
    for p in spec["places"]:
        x, y = p["at"]
        w, d, _ = p.get("size", [2, 2, 1])
        hh = top_of(p)
        for gx, gy, gz in ((x, y, hh + 1.3), (x + w, y, 0), (x, y + d, 0), (x + w, y + d, 0), (x + w, y + d, hh + 1.3)):
            a, b = iso(gx, gy, gz)
            xs.append(a)
            ys.append(b)
        lx, ly = iso(x + w, y + d, 0)          # the label pill under the place, so it is never cut off
        half = (6.4 * len(p.get("label", "")) + 34 + (16 if p.get("icon") else 0)) / 2 * 1.35
        xs += [lx - TW / 4 - half + 36 + 24, lx - TW / 4 + half - 36 - 24]
        ys.append(ly + 16 + 14 - 36)
    pad = 36
    return min(xs) - pad - 24, min(ys) - pad, max(xs) - min(xs) + 2 * pad + 48, max(ys) - min(ys) + 2 * pad + 30


def block_strings(b):
    t = b.get("type")
    if t == "strip":
        return {"label": b.get("label", ""), "items": [it.get("text", "") for it in b.get("items", [])], "axis": b.get("axis", "")}
    if t == "code":
        return {"lines": [str(x) for x in b.get("lines", [])]}
    return {"text": b.get("text", "")}


def lesson_strings(spec):
    les = spec["lesson"]
    en = {"title": les["title"], "promise": les["promise"],
          "goals": [g["text"] for g in les.get("goals", [])],
          "steps": [{"title": s["title"], "caption": s["caption"], "notes": [n["text"] for n in s.get("notes", [])],
                     "short": s.get("short", ""), "more": s.get("more", ""),
                     "blocks": [block_strings(b) for b in s.get("blocks", [])],
                     "card": ({"title": s["card"]["title"], "rows": [{"label": r["label"], "verdict": r["verdict"]} for r in s["card"]["rows"]]}
                              if s.get("card") else None)} for s in spec["steps"]],
          "places": {p["id"]: p["label"] for p in spec["places"]},
          "kinds": {k: v["label"] for k, v in spec["kinds"].items()},
          "counters": {c["id"]: c["label"] for c in spec.get("counters", [])},
          "chapter": spec.get("chapter", {}).get("title", ""), "course": spec.get("course", ""),
          "level": les.get("level", ""), "next": (les.get("next") or {}).get("title", ""), "chrome": CHROME["en"]}
    out = {"en": en}
    for lang, tr in spec.get("translations", {}).items():
        merged = json.loads(json.dumps(en))
        merged.update({k: v for k, v in tr.items() if k not in ("chrome", "steps")})
        merged["steps"] = [{"title": t.get("title", ""), "caption": t.get("caption", ""), "notes": t.get("notes", []),
                            "card": t.get("card"), "short": t.get("short", en["steps"][j]["short"] if j < len(en["steps"]) else ""),
                            "more": t.get("more", en["steps"][j]["more"] if j < len(en["steps"]) else ""),
                            "blocks": t.get("blocks", en["steps"][j]["blocks"] if j < len(en["steps"]) else [])}
                           for j, t in enumerate(tr.get("steps", []))]
        merged["chrome"] = {**CHROME["en"], **CHROME.get(lang, {}), **tr.get("chrome", {})}
        out[lang] = merged
    return out


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__PROMISE__">
<style>
:root{__LIGHT__;--move:600ms;color-scheme:light}
:root[data-theme=dark]{__DARK__;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){__DARK__;color-scheme:dark}}
@media (prefers-reduced-motion:reduce){:root{--move:0ms}}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:14px 16px 110px;display:grid;gap:12px}
.top{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.crumb+.crumb::before{content:"/";margin-right:10px;opacity:.5}
.top .tools{margin-left:auto;display:flex;gap:6px}
h1{font-size:clamp(26px,5vw,40px);line-height:1.1;margin:0;letter-spacing:-.01em;text-wrap:balance}
.meta{display:flex;gap:8px;flex-wrap:wrap}
.chip{font-size:13px;border:1px solid var(--line);border-radius:999px;padding:3px 11px;background:var(--panel)}
.promise{margin:0;max-width:62ch;color:var(--muted)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.counts{display:grid;grid-template-columns:repeat(auto-fit,minmax(98px,1fr));gap:8px;padding:10px}
@media (max-width:480px){.ctr b{font-size:18px}.ctr{padding:6px 8px}#course{display:none}#course+.crumb::before{content:none}}
.ctr{border:1px solid var(--line);border-left:4px solid var(--line);border-radius:10px;padding:7px 10px;display:grid;gap:2px}
.ctr span{font-size:12px;color:var(--muted);line-height:1.25}
.ctr b{font:600 22px/1.1 ui-monospace,SFMono-Regular,Menlo,monospace;display:inline-block;justify-self:start}
.ctr.good{border-left-color:var(--good)}.ctr.bad{border-left-color:var(--bad)}.ctr.bad b{color:var(--bad)}
.ctr b.bump{animation:bump var(--move)}@keyframes bump{50%{transform:scale(1.2)}}
svg.scene{display:block;width:100%;height:auto;max-height:64vh;color:var(--muted)}
.tag{font-size:12px;font-weight:600;border-radius:999px;padding:2px 10px;border:1px solid var(--line);color:var(--accent);background:color-mix(in srgb,var(--accent) 10%,var(--panel))}
.tag:empty{display:none}.lhead span{display:flex;gap:8px;align-items:center}
.lesson strong{color:var(--ink)}.lesson code,.codeb{font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,monospace}
.lesson p code{background:color-mix(in srgb,var(--accent) 10%,var(--panel));padding:1px 5px;border-radius:5px}
#blocks{display:grid;gap:10px}#blocks:empty{display:none}
.callout{display:flex;gap:10px;border:1px solid var(--line);border-radius:12px;padding:10px 12px;background:color-mix(in srgb,var(--accent) 6%,var(--panel));font-size:15px}
.callout b{color:var(--accent)}.callout.warning{background:color-mix(in srgb,var(--warn) 9%,var(--panel))}.callout.warning b{color:var(--warn)}
.callout.tip b{color:var(--good)}.callout svg{flex:none;width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;margin-top:2px}
.stat{display:flex;gap:12px;align-items:baseline;border:1px dashed var(--line);border-radius:12px;padding:10px 12px}
.stat b{font:700 30px/1 ui-sans-serif,system-ui,sans-serif;color:var(--accent);flex:none}.stat span{color:var(--muted);font-size:14px}
.strip{border:1px solid var(--line);border-radius:12px;padding:8px 10px 6px;font-size:12px;color:var(--muted)}
.strip ol{list-style:none;display:flex;gap:4px;margin:6px 0 4px;padding:0;flex-wrap:wrap}
.strip li{flex:1 0 34px;text-align:center;border-radius:5px;padding:3px 4px;font:600 12px ui-monospace,monospace;color:var(--ink);border:1px solid var(--line)}
.strip .axis{display:flex;justify-content:space-between;border-top:1px solid var(--line);padding-top:3px}
.codeb{background:#1d2427;color:#e7edf0;border-radius:10px;padding:10px 12px;margin:0;overflow-x:auto;white-space:pre}
.goals{padding:12px 14px}.goals h3{margin:0 0 6px;font-size:15px;display:flex;justify-content:space-between}
.goals h3 span{color:var(--muted);font-weight:500}.goals ul{list-style:none;margin:0;padding:0;display:grid;gap:4px}
.goals li{display:flex;gap:8px;align-items:flex-start;color:var(--muted);font-size:14px}
.goals li i{flex:none;width:16px;height:16px;border-radius:50%;border:1.5px solid var(--line);margin-top:3px;display:grid;place-items:center}
.goals li.now{color:var(--ink)}.goals li.now i{border-color:var(--accent)}
.goals li.met{color:var(--ink)}.goals li.met i{background:var(--accent);border-color:var(--accent)}
.goals li.met i::after{content:"";width:6px;height:3px;border:solid #fff;border-width:0 0 2px 2px;transform:rotate(-45deg) translate(1px,-1px)}
.goals[hidden]{display:none}
.rail a.lab{width:auto;border-radius:999px;padding:0 12px;gap:6px;display:flex;align-items:center}
html.embed .top .crumb,html.embed #theme{display:none}html.embed .wrap{padding-top:10px}
@media (min-width:1000px){html.embed .wrap{max-width:1500px;grid-template-columns:minmax(0,1.7fr) minmax(320px,1fr);align-items:start}
html.embed .wrap>*{grid-column:1/-1}html.embed .stage{grid-column:1;grid-row:5/span 4}
html.embed .lesson{grid-column:2;grid-row:5}html.embed #goals{grid-column:2;grid-row:6}html.embed details{grid-column:2;grid-row:7}
html.embed .rotate{display:none}html.embed svg.scene{max-height:calc(100vh - 330px)}}
.floor{stroke:var(--line);stroke-width:.6;opacity:.6;fill:none}
.link>path{stroke:var(--muted);stroke-width:1.6;fill:none}
.link.dashed>path{stroke-dasharray:4 4}
.link .badge{display:none}.link.locked .badge,.link.broken .badge{display:block}
.link.locked .badge circle{fill:var(--panel);stroke:var(--good);stroke-width:1.5}.link.locked .lock{stroke:var(--good);fill:none;stroke-width:1.4}.link.locked .cross{display:none}
.link.broken .badge circle{fill:var(--panel);stroke:var(--bad);stroke-width:1.5}.link.broken .cross{stroke:var(--bad);stroke-width:1.6}.link.broken .lock{display:none}
.link.broken>path{stroke:var(--bad)}
.link,.place,.plabel{transition:opacity var(--move) ease}
.link.hidden,.place.hidden,.plabel.hidden{opacity:0}.plabel.dim{opacity:.55}
.place .face{stroke:rgba(0,0,0,.22);stroke-width:.8}
.place .slit{stroke:#8fa3ad;stroke-width:1}.place .led{fill:#6cc08b}.place .col{stroke:rgba(0,0,0,.28);stroke-width:1.2}
.place .band{stroke:rgba(0,0,0,.18);fill:none}.place .mast{stroke:var(--ink);stroke-width:1.3;fill:none}.place .wave{stroke:var(--accent);stroke-width:1.4;fill:none}
.place.dim{opacity:.4}.place.hidden.dim,.plabel.hidden.dim{opacity:0}
.place .mark{display:none}.place.down .mark{display:block}.place.down .mark circle{fill:var(--bad)}.place.down .mark path{stroke:#fff;stroke-width:2}
.place.down .face{filter:grayscale(1) brightness(.9)}
.pill rect{fill:var(--panel);stroke:var(--ink);stroke-width:1}
.pill .pico{fill:none;stroke:var(--ink);stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.place .decal{fill:none;stroke:rgba(20,28,32,.62);stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.place .screen{fill:#1f2d35;stroke:rgba(0,0,0,.35);stroke-width:.8}.place .screen~.decal{stroke:#9fdcf2}
.place .key{stroke:rgba(0,0,0,.18);stroke-width:1}.place .shadow{fill:rgba(0,0,0,.07)}
.place .door{fill:none;stroke:rgba(20,28,32,.55);stroke-width:1.6}.place .door .ring{fill:rgba(255,255,255,.28)}
.place .door .hub{fill:rgba(20,28,32,.55)}.place g.face circle{stroke:none}
@media (max-width:600px){#scene .pill .pin{transform:scale(1.35)}}
.pill text{font:600 11px ui-sans-serif,system-ui,sans-serif;fill:var(--ink)}
.note.bad rect{fill:color-mix(in srgb,var(--bad) 14%,var(--panel));stroke:var(--bad)}.note.bad text{fill:var(--bad)}
.note.warn rect{fill:color-mix(in srgb,var(--warn) 14%,var(--panel));stroke:var(--warn)}.note.warn text{fill:var(--warn)}
.note.good rect{fill:color-mix(in srgb,var(--good) 14%,var(--panel));stroke:var(--good)}.note.good text{fill:var(--good)}
.note{animation:pop var(--move) both}@keyframes pop{from{opacity:0}}
.token{transition:transform var(--move) cubic-bezier(.2,.7,.2,1),opacity calc(var(--move)/2)}
.token.gone{opacity:0}
.packet rect{fill:var(--panel);stroke:var(--ink);stroke-width:1}.packet path{stroke:var(--ink);fill:none;stroke-width:.8}
.stage{position:relative}
.scorecard{margin:0 10px 10px;border:2px solid var(--ink);border-radius:14px;background:var(--panel);padding:10px 12px;box-shadow:0 4px 0 var(--ink)}
.scorecard h3{margin:0 0 6px;font:600 13px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.04em;text-transform:uppercase;color:var(--muted)}
.scorecard ul{list-style:none;margin:0;padding:0;display:grid}
.scorecard li{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:7px 0;border-top:1px solid var(--line)}
.verdict{flex:none;font-weight:600;font-size:14px;border-radius:999px;padding:3px 12px;border:1.5px solid var(--line)}
.verdict.good{color:var(--good);border-color:var(--good);background:color-mix(in srgb,var(--good) 12%,var(--panel))}
.verdict.warn{color:var(--warn);border-color:var(--warn);background:color-mix(in srgb,var(--warn) 12%,var(--panel))}
.verdict.bad{color:var(--bad);border-color:var(--bad);background:color-mix(in srgb,var(--bad) 12%,var(--panel))}
@media (min-width:760px){#scorecard{position:absolute;right:14px;top:96px;width:min(380px,42%);margin:0;animation:pop var(--move) both}}
.scorecard.side{display:none}
.scenebar{display:flex;gap:8px 12px;align-items:center;flex-wrap:wrap;padding:8px 12px;border-top:1px solid var(--line)}
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--muted);margin-right:auto}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;transform:rotate(45deg);margin-right:6px;vertical-align:middle}
.icon{width:44px;height:44px;border-radius:10px;border:1px solid var(--line);background:var(--panel);color:var(--ink);display:grid;place-items:center;cursor:pointer;padding:0}
.icon svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.lesson{padding:12px 14px;display:grid;gap:10px}
.lhead{display:flex;justify-content:space-between;gap:10px;font-size:13px;color:var(--muted)}
.lhead b{color:var(--ink)}
.rail{display:flex;align-items:center;overflow-x:auto;padding:4px 2px 7px}
.rail a{flex:none;width:34px;height:34px;border-radius:50%;border:1.5px solid var(--line);display:grid;place-items:center;font:600 13px ui-monospace,monospace;color:var(--ink);text-decoration:none;background:var(--panel)}
.rail a.done{background:color-mix(in srgb,var(--good) 20%,var(--panel));border-color:var(--good)}
.rail a[aria-current=step]{border:2.5px solid var(--ink);background:color-mix(in srgb,var(--good) 38%,var(--panel));box-shadow:0 3px 0 var(--ink)}
.rail i{flex:1 0 8px;height:2px;background:var(--line)}.rail i.done{background:var(--good)}
.lesson h2{font-size:20px;margin:0}.lesson p{margin:0;max-width:65ch}
.src{font-size:12px;color:var(--muted)}.src a{color:var(--accent)}
.dock{position:fixed;left:0;right:0;bottom:0;background:color-mix(in srgb,var(--paper) 92%,transparent);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);border-top:1px solid var(--line);padding:10px 16px calc(10px + env(safe-area-inset-bottom))}
.dock>div{max-width:1080px;margin:0 auto;display:flex;gap:10px}
.dock button{font:600 16px system-ui,sans-serif;border-radius:12px;border:1.5px solid var(--ink);background:var(--panel);color:var(--ink);padding:10px 16px;min-height:48px;cursor:pointer}
.dock #next{flex:1;display:flex;justify-content:space-between;gap:10px;text-align:left;background:color-mix(in srgb,var(--good) 28%,var(--panel));box-shadow:0 3px 0 var(--ink)}
.dock #next span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
button:disabled{opacity:.4;cursor:default}
button:focus-visible,.rail a:focus-visible,select:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
select{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:6px 8px;min-height:44px}
.rotate{display:none;font-size:13px;color:var(--muted);text-align:center;margin:0}
@media (orientation:portrait) and (max-width:600px){.rotate{display:block}}
@media (orientation:landscape) and (max-height:520px){
.wrap{grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:8px 12px;max-width:none;padding:8px 16px 76px}
.wrap>*{grid-column:1/-1}.meta,.promise,.crumb{display:none}h1{font-size:19px;grid-column:1;grid-row:1}
.top{grid-column:2;grid-row:1;justify-content:flex-end}
.stage{grid-column:1;grid-row:2/span 2;position:relative}.lesson{grid-column:2;grid-row:2;align-self:start;padding:10px 12px;gap:6px}
.counts{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;padding:6px}.ctr{display:flex;flex-wrap:wrap;gap:0 6px;align-items:baseline;padding:4px 8px}.ctr b{font-size:16px}
svg.scene{max-height:calc(100vh - 190px)}.scenebar{position:absolute;right:4px;top:54px;border:0;padding:2px;flex-direction:column;gap:6px}.legend{display:none}.scenebar .icon{width:40px;height:40px}
.lesson h2{font-size:17px}.lesson p{font-size:14px}.rail a{width:30px;height:30px}
#scorecard{display:none!important}.scorecard.side{display:block;margin:2px 0 0;padding:6px 10px;box-shadow:0 2px 0 var(--ink)}.scorecard li{padding:3px 0;font-size:13px}.verdict{font-size:12px;padding:1px 8px}
.scorecard.side[hidden]{display:none}
.dock{padding-top:6px;padding-bottom:calc(6px + env(safe-area-inset-bottom))}.dock button{min-height:44px;padding:8px 14px}}
@media (max-width:480px){.legend{flex-basis:100%}}
.stage:fullscreen{background:var(--panel);display:grid;align-content:center}
details{font-size:15px}details ol{padding-left:20px}details li{margin:6px 0}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
</style>
</head>
<body>
<main class="wrap">
  <div class="top"><span class="crumb" id="course"></span><span class="crumb" id="chapter"></span><span class="crumb" id="lessonof"></span>
    <span class="tools">__LANG__<button class="icon" id="theme"><svg viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button></span></div>
  <h1 id="title"></h1>
  <div class="meta"><span class="chip" id="minutes"></span><span class="chip" id="level"></span><span class="chip" id="nsteps"></span></div>
  <p class="promise" id="promise"></p>
  <section class="card stage" id="stage">
    <div class="counts" id="counters" aria-live="polite"></div>
    <svg class="scene" id="scene" viewBox="__VIEWBOX__" role="img" aria-labelledby="steptitle stepcap">
      <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="currentColor"/></marker></defs>
      <g id="floor">__FLOOR__</g><g id="links">__LINKS__</g><g id="places">__PLACES__</g><g id="packets"></g><g id="tokens"></g><g id="labels">__LABELS__</g><g id="notes"></g>
    </svg>
    <div class="scorecard" id="scorecard" hidden></div>
    <div class="scenebar"><div class="legend" id="legend"></div>
      <button class="icon" id="replay"><svg viewBox="0 0 24 24"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg></button>
      <button class="icon" id="pause"><svg viewBox="0 0 24 24"><path id="pauseicon" d="M9 5v14M15 5v14"/></svg></button>
      <button class="icon" id="full"><svg viewBox="0 0 24 24"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg></button></div>
  </section>
  <p class="rotate" id="rotate"></p>
  <section class="card lesson" aria-live="polite">
    <div class="lhead"><b id="inlesson"></b><span><span class="tag" id="tag"></span><span id="stepno"></span></span></div>
    <nav class="rail" id="rail" aria-label="Steps"></nav>
    <h2 id="steptitle"></h2>
    <p id="stepcap"></p>
    <p id="stepmore" hidden></p>
    <div id="blocks"></div>
    <div class="src" id="src"></div>
    <div class="scorecard side" id="scorecard2" hidden></div>
  </section>
  <section class="card goals" id="goals" hidden><h3><span id="goalslabel"></span><span id="goalsn"></span></h3><ul id="goallist"></ul></section>
  <details><summary id="tlabel"></summary><ol id="transcript"></ol></details>
</main>
<div class="dock"><div><button id="prev"></button><button id="next"><span id="nextlabel"></span><span aria-hidden="true">&rarr;</span></button></div></div>
<script>
{
const EMBED=new URLSearchParams(location.search).has("embed"); if(EMBED)document.documentElement.classList.add("embed");
const STATES=__STATES__, STR=__STRINGS__, KINDS=__KINDS__, SOURCES=__SOURCES__, NEXT=__NEXT__, N=STATES.length;
// Size each pill to its rendered text (fonts differ by machine and language); room for the icon if any.
function fitPills(root){if(!root)return;root.querySelectorAll(".pill").forEach(g=>{const t=g.querySelector("text"),r=g.querySelector("rect"),ic=g.querySelector(".pico");
  if(!t||!r)return;let tw=0;try{tw=t.getComputedTextLength();}catch(e){}if(!tw)return;const w=Math.max(36,tw+20+(ic?18:0));
  r.setAttribute("x",-w/2);r.setAttribute("width",w);if(ic){ic.setAttribute("transform",`translate(${-w/2+7},-6) scale(.5)`);t.setAttribute("x",9);}});}
const $=id=>document.getElementById(id), NS="http://www.w3.org/2000/svg", root=document.documentElement;
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
let lang=new URLSearchParams(location.search).get("lang")||"en"; if(!STR[lang])lang="en";
let k=0, prev=null, paused=false;
const fmt=(s,o)=>String(s).replace(/\{(\w+)\}/g,(_,x)=>o[x]);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const md=s=>esc(s).replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/\*(.+?)\*/g,"<em>$1</em>").replace(/`(.+?)`/g,"<code>$1</code>");
const plain=s=>String(s).replace(/\*\*(.+?)\*\*/g,"$1").replace(/\*(.+?)\*/g,"$1").replace(/`(.+?)`/g,"$1");
const ICO={tip:'<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.6 1 2.5h6c0-.9.2-1.7 1-2.5A6 6 0 0 0 12 3z"/>',
  insight:'<path d="M12 3l1.8 5.4L19 10l-5.2 1.6L12 17l-1.8-5.4L5 10l5.2-1.6z"/>',warning:'<path d="M12 3l10 18H2zM12 10v5M12 18v.5"/>'};
let view=null, camRaf=0;
function setView(v,instant){const svg=$("scene");if(!v)return;
  if(instant||reduce||!view){view=v.slice();svg.setAttribute("viewBox",v.join(" "));return;}
  const from=view.slice(),t0=performance.now(),dur=650;cancelAnimationFrame(camRaf);
  const tick=now=>{const p=Math.min(1,(now-t0)/dur),e=p<.5?2*p*p:1-Math.pow(-2*p+2,2)/2;
    view=from.map((a,i)=>a+(v[i]-a)*e);svg.setAttribute("viewBox",view.map(x=>x.toFixed(1)).join(" "));if(p<1)camRaf=requestAnimationFrame(tick);};
  camRaf=requestAnimationFrame(tick);}
function blockHtml(b,t,C){if(b.type==="callout"){const tone=b.tone||"insight";return `<div class="callout ${tone}"><svg viewBox="0 0 24 24">${ICO[tone]}</svg><div><b>${esc(C[tone])}.</b> ${md(t.text)}</div></div>`;}
  if(b.type==="number")return `<div class="stat"><b>${esc(b.value)}</b><span>${md(t.text)}</span></div>`;
  if(b.type==="strip")return `<div class="strip">${esc(t.label)}<ol>${t.items.map((x,j)=>{const kd=b.kinds[j];const c=kd&&KINDS[kd]?KINDS[kd][0]:"#d9e1e4";return `<li style="background:color-mix(in srgb,${c} 30%,var(--panel));border-color:${c}">${esc(x)}</li>`}).join("")}</ol>${t.axis?`<div class="axis"><span>${esc(t.axis.split("|")[0]||"")}</span><span>${esc(t.axis.split("|")[1]||"")}</span></div>`:""}</div>`;
  if(b.type==="code")return `<pre class="codeb">${esc(t.lines.join("\n"))}</pre>`;return "";}
try{const t=localStorage.getItem("explainer-theme");if(t)root.dataset.theme=t;}catch(e){}
const isDark=()=>root.dataset.theme?root.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
const kc=x=>KINDS[x][isDark()?1:0];
function shade(h,f){const n=parseInt(h.slice(1),16);return"#"+[n>>16,(n>>8)&255,n&255].map(v=>Math.round(Math.min(255,v*f)).toString(16).padStart(2,"0")).join("")}
function text(){
  const S=STR[lang], C=S.chrome; root.lang=lang;
  $("course").textContent=S.course; $("chapter").textContent=S.chapter; $("lessonof").textContent=fmt(C.lesson_of,__LESSONOF__);
  $("title").textContent=S.title; document.title=S.title; $("promise").textContent=S.promise;
  $("minutes").textContent=fmt(C.min,{m:__MINUTES__}); $("level").textContent=S.level; $("nsteps").textContent=fmt(C.steps,{n:N});
  $("prev").textContent=C.prev; $("rotate").textContent=C.rotate; $("tlabel").textContent=C.transcript; $("inlesson").textContent=C.in_lesson;
  for(const [id,key] of [["replay","replay"],["full","full"],["theme","theme"]]){$(id).setAttribute("aria-label",C[key]);$(id).title=C[key];}
  document.querySelectorAll("[data-i18n-place]").forEach(g=>{g.querySelector("text").textContent=S.places[g.dataset.i18nPlace];});
  fitPills(document.getElementById("labels"));
  const used=new Set(STATES.flatMap(s=>Object.values(s.tokens).map(t=>t.kind)));
  $("legend").innerHTML=Object.keys(KINDS).filter(x=>used.has(x)).map(x=>`<span><i data-k="${x}" style="background:${kc(x)}"></i>${esc(S.kinds[x])}</span>`).join("");
  $("legend").setAttribute("aria-label",C.legend);
  $("goalslabel").textContent=C.goals; $("goals").hidden=!(S.goals&&S.goals.length);
  $("transcript").innerHTML=S.steps.map(st=>`<li><b>${esc(st.title)}.</b> ${esc(plain(st.caption))}`+(st.more?` ${esc(plain(st.more))}`:"")+
    (st.card?` ${esc(st.card.title)}: ${st.card.rows.map(r=>esc(r.label+": "+r.verdict)).join("; ")}.`:"")+`</li>`).join("");
  $("rail").innerHTML=STATES.map((_,i)=>(i?`<i data-i="${i}"></i>`:"")+`<a href="#step-${i+1}" data-i="${i}" aria-label="${esc(fmt(C.step_of,{k:i+1,n:N}))}: ${esc(S.steps[i].title)}">${i+1}<span class="short" hidden>${esc(S.steps[i].short||"")}</span></a>`).join("");
  prev=null; show(k,true); setPauseLabel();
}
function card(c,S,C){const v=c.key==="number"?c.val:c.key==="of"?fmt(C.of,{k:c.val[0],n:c.val[1]}):c.key==="not_yet"?C.not_yet:C[c.key];
  return `<div class="ctr ${c.tone}"><span>${esc(S.counters[c.id])}</span><b>${esc(v)}</b></div>`}
function show(i,instant){
  k=Math.max(0,Math.min(N-1,i)); const s=STATES[k], S=STR[lang], C=S.chrome;
  $("stepno").textContent=fmt(C.step_of,{k:k+1,n:N}); $("steptitle").textContent=S.steps[k].title; $("stepcap").innerHTML=md(S.steps[k].caption);
  const more=S.steps[k].more||""; $("stepmore").hidden=!more; $("stepmore").innerHTML=md(more);
  $("tag").textContent=s.kind?C[s.kind]:"";
  $("blocks").innerHTML=(s.blocks||[]).map((b,j)=>blockHtml(b,(S.steps[k].blocks||[])[j]||{},C)).join("");
  const G=__GOALS__; if(G.length){const met=G.filter(g=>g<=k+1).length;$("goalsn").textContent=`${met}/${G.length}`;
    $("goallist").innerHTML=G.map((g,j)=>`<li class="${g<=k+1?"met":(j===met?"now":"")}"><i></i>${esc(S.goals[j]||"")}</li>`).join("");}
  setView(s.view,instant);
  $("src").innerHTML=SOURCES[k]?`${esc(C.sources)}: <a href="${esc(SOURCES[k])}" rel="noopener">${esc(SOURCES[k].replace(/^https?:\/\//,"").slice(0,60))}</a>`:"";
  $("prev").disabled=k===0;
  $("nextlabel").textContent=k<N-1?fmt(C.next,{t:S.steps[k+1].title}):(S.next||C.restart);
  document.querySelectorAll("#rail a").forEach(a=>{const j=+a.dataset.i,sh=a.querySelector(".short");a.classList.toggle("done",j<k);
    const on=j===k&&sh&&sh.textContent;a.classList.toggle("lab",!!on);if(sh)sh.hidden=!on;if(j===k)a.setAttribute("aria-current","step");else a.removeAttribute("aria-current");});
  document.querySelectorAll("#rail i").forEach(x=>x.classList.toggle("done",+x.dataset.i<=k));
  const cur=document.querySelector("#rail a[aria-current]"),rail=$("rail"); if(cur)rail.scrollLeft=cur.offsetLeft-rail.clientWidth/2;
  document.querySelectorAll(".place,.plabel").forEach(g=>{const id=g.dataset.id||g.dataset.for;g.classList.toggle("hidden",!s.visible.includes(id));
    g.classList.toggle("dim",s.focus.length>0&&!s.focus.includes(id));g.classList.remove("ok","warn","down");g.classList.add(s.status[id]);});
  document.querySelectorAll(".link").forEach(g=>{const st=s.links[g.dataset.id];g.classList.toggle("hidden",!st);g.classList.remove("open","locked","broken");if(st)g.classList.add(st);});
  const layer=$("tokens"), seen=new Set();
  for(const [id,t] of Object.entries(s.tokens)){
    let g=layer.querySelector(`[data-id="${id}"]`);
    if(!g){g=document.createElementNS(NS,"g");g.setAttribute("class","token gone");g.dataset.id=id;
      g.innerHTML='<polygon points="0,-9 10,-4 0,1 -10,-4"/><polygon points="-10,-4 0,1 0,9 -10,4"/><polygon points="10,-4 0,1 0,9 10,4"/>';
      g.style.transform=`translate(${t.x}px,${t.y}px)`;layer.append(g);requestAnimationFrame(()=>requestAnimationFrame(()=>g.classList.remove("gone")));}
    const c=kc(t.kind),ps=g.querySelectorAll("polygon");ps[0].setAttribute("fill",c);ps[1].setAttribute("fill",shade(c,.8));ps[2].setAttribute("fill",shade(c,.62));
    g.style.transform=`translate(${t.x}px,${t.y}px)`;seen.add(id);}
  layer.querySelectorAll(".token").forEach(g=>{if(!seen.has(g.dataset.id)){g.classList.add("gone");setTimeout(()=>{if(!STATES[k].tokens[g.dataset.id])g.remove();},700);}});
  [...layer.children].sort((a,b)=>(s.tokens[a.dataset.id]?.y||0)-(s.tokens[b.dataset.id]?.y||0)).forEach(g=>layer.append(g));
  $("packets").innerHTML=s.flow.map(lid=>[0,1].map(h=>`<g class="packet"><rect x="-6" y="-4.5" width="12" height="9" rx="1.5"/><path d="M-6,-4.5L0,0.5L6,-4.5"/>`+
    (reduce?`<animateMotion dur="0.01s" fill="freeze" keyPoints="0.5;0.5" keyTimes="0;1" calcMode="linear"><mpath href="#lp-${lid}"/></animateMotion>`
           :`<animateMotion dur="2.4s" begin="${h*1.2}s" repeatCount="indefinite"><mpath href="#lp-${lid}"/></animateMotion>`)+`</g>`).join("")).join("");
  $("notes").innerHTML=s.notes.map(n=>{const t=S.steps[k].notes[n.i]||"";const w=Math.max(36,6.2*t.length+18);
    return `<g class="pill note ${n.tone}" transform="translate(${n.x},${n.y})"><g class="pin"><rect x="${-w/2}" y="-10" width="${w}" height="20" rx="10"/><text text-anchor="middle" y="4">${esc(t)}</text></g></g>`}).join("");fitPills($("notes"));
  $("counters").innerHTML=s.cards.map(c=>card(c,S,C)).join("");
  const tc=S.steps[k].card, html=(s.card&&tc)?`<h3>${esc(tc.title)}</h3><ul>`+tc.rows.map((r,j)=>`<li><span>${esc(r.label)}</span><span class="verdict ${s.card[j]}">${esc(r.verdict)}</span></li>`).join("")+`</ul>`:"";
  for(const sc of [$("scorecard"),$("scorecard2")]){sc.hidden=!html;sc.innerHTML=html;}
  if(prev&&!instant)s.cards.forEach((c,j)=>{if(JSON.stringify(c)!==JSON.stringify(prev[j]))$("counters").children[j].querySelector("b").classList.add("bump");});
  prev=s.cards;
  const svg=$("scene"); try{svg.setCurrentTime(0); if(paused)svg.pauseAnimations();}catch(e){}
  const h="#step-"+(k+1); if(location.hash!==h)history.replaceState(null,"",location.pathname+location.search+h);
  try{if(window.parent!==window)window.parent.postMessage({type:"explainer-step",step:k+1,of:N},"*");}catch(e){}
}
function setPauseLabel(){const C=STR[lang].chrome;$("pause").setAttribute("aria-label",paused?C.play:C.pause);$("pause").title=paused?C.play:C.pause;}
$("prev").onclick=()=>show(k-1); $("next").onclick=()=>{if(k<N-1)show(k+1);
  else if(window.parent!==window&&EMBED){window.parent.postMessage({type:"explainer-next"},"*");}
  else if(NEXT)location.href=NEXT;else show(0);};
$("rail").addEventListener("click",e=>{const a=e.target.closest("a");if(a){e.preventDefault();show(+a.dataset.i);}});
$("replay").onclick=()=>show(k,true);
$("pause").onclick=()=>{paused=!paused;const svg=$("scene");try{paused?svg.pauseAnimations():svg.unpauseAnimations();}catch(e){}
  $("pauseicon").setAttribute("d",paused?"M7 4l13 8-13 8z":"M9 5v14M15 5v14");setPauseLabel();};
if(!document.fullscreenEnabled)$("full").hidden=true;
$("full").onclick=()=>{try{document.fullscreenElement?document.exitFullscreen():$("stage").requestFullscreen();}catch(e){}};
$("theme").onclick=()=>{const dark=root.dataset.theme?root.dataset.theme==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme=dark?"light":"dark";try{localStorage.setItem("explainer-theme",root.dataset.theme);}catch(e){}
  document.querySelectorAll("#legend i").forEach(i=>i.style.background=kc(i.dataset.k));show(k,true);};
document.addEventListener("keydown",e=>{if(e.target.closest("select,input,textarea"))return;
  if(e.key==="ArrowRight"){e.preventDefault();show(k+1)}else if(e.key==="ArrowLeft"){e.preventDefault();show(k-1)}
  else if(e.key==="Home")show(0);else if(e.key==="End")show(N-1);});
window.addEventListener("hashchange",()=>{const m=location.hash.match(/step-(\d+)/);if(m)show(+m[1]-1);});
const lsel=$("langsel"); if(lsel){lsel.value=lang;lsel.onchange=()=>{lang=lsel.value;const u=new URL(location);u.searchParams.set("lang",lang);history.replaceState(null,"",u);text();};}
const m0=location.hash.match(/step-(\d+)/); k=m0?Math.max(0,Math.min(N-1,+m0[1]-1)):0; text();
}
</script>
</body>
</html>
"""


def css_vars(t):
    return ";".join(f"--{k}:{v}" for k, v in t.items())


def build(spec):
    light, dark = themes(spec)
    pmap = {p["id"]: p for p in spec["places"]}
    order = sorted(spec["places"], key=lambda p: (p["at"][0] + p["at"][1], p["at"][0]))
    bx, by, bw, bh = bounds(spec)
    langs = lesson_strings(spec)
    lang_ui = ""
    if len(langs) > 1:
        opts = "".join(f'<option value="{l}">{l}</option>' for l in langs)
        lang_ui = f'<label class="sr" for="langsel">Language</label><select id="langsel">{opts}</select>'
    les = spec["lesson"]
    rep = {
        "__TITLE__": html.escape(les["title"]), "__PROMISE__": html.escape(les["promise"]),
        "__LIGHT__": css_vars(light), "__DARK__": css_vars(dark),
        "__VIEWBOX__": f"{bx:.0f} {by:.0f} {bw:.0f} {bh:.0f}", "__FLOOR__": floor_svg(spec),
        "__LINKS__": "".join(link_svg(l, pmap) for l in links_of(spec)),
        "__PLACES__": "".join(place_svg(p) for p in order), "__LANG__": lang_ui,
        "__LABELS__": "".join(label_svg(p) for p in order),
        "__STATES__": json.dumps(bake(spec), separators=(",", ":")),
        "__STRINGS__": json.dumps(langs, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "__KINDS__": json.dumps({k: [v["color"], v.get("dark", v["color"])] for k, v in spec["kinds"].items()}),
        "__SOURCES__": json.dumps([s.get("source") for s in spec["steps"]]),
        "__NEXT__": json.dumps((les.get("next") or {}).get("href")),
        "__LESSONOF__": json.dumps({"n": les.get("n", 1), "of": les.get("of", 1)}),
        "__MINUTES__": json.dumps(les["minutes"]),
        "__GOALS__": json.dumps([g.get("step", 1) for g in les.get("goals", [])]),
    }
    out = PAGE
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


def cmd_icons(a):
    names = sorted(ICONS)
    if a.find:
        names = [n for n in names if a.find in n]
    print(" ".join(names) if names else "no match")
    print(f"\n{len(names)} icons (Lucide, ISC licence). Colours: {', '.join(PALETTE)}. Shapes: {', '.join(SHAPES)}. "
          f"Themes: {', '.join(PRESETS)}.")
    return 0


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
        shown = []
        for c in spec.get("counters", []):
            key, val, tone = counter_view(c, s["counts"][c["id"]], i)
            v = val if key == "number" else f"{val[0]} of {val[1]}" if key == "of" else "-" if key == "not_yet" else key
            shown.append(f"{c['label']} {v}" + (f" ({tone})" if tone else ""))
        flags = [f"{p} {v}" for p, v in s["status"].items() if v != "ok" and p in s["visible"]]
        flags += [f"{l} {v}" for l, v in s["links"].items() if v != "open"]
        print(f"{i:2}. {st['title']}  [{', '.join(shown)}]" + (f"  ({', '.join(flags)})" if flags else ""))
        where = {}
        for tid, t in sorted(s["tokens"].items()):
            where.setdefault(t["at"], []).append(f"{tid}:{t['kind']}")
        for pid, toks in where.items():
            print(f"      {pid}: {' '.join(toks)}")
        if s["flow"]:
            print(f"      flow: {', '.join(s['flow'])}")
        for n in s["notes"]:
            print(f"      note at {n['at']} ({n.get('tone', 'info')}): {n['text']}")
        if st.get("card"):
            print(f"      card: {st['card']['title']}: " + "; ".join(f"{r['label']} = {r['verdict']} ({r.get('tone', 'info')})" for r in st["card"]["rows"]))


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
    s = sub.add_parser("icons"); s.add_argument("find", nargs="?", default=""); s.set_defaults(fn=cmd_icons)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
