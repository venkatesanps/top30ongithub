#!/usr/bin/env python3
"""Turn a design_probe.js result into a design brief you can build your own page from, and
check the page you built doesn't carry the source's brand.

    python3 study_report.py brief design.json --out study/ [--accent '#0f766e']
    python3 study_report.py lint  page.html design.json      # exit 1 if the page reuses brand material

brief writes:
  study/design-brief.md   the rules: palette by role, type scale, components, layout, motion,
                          and what to leave out (brand words, licensed fonts, asset hosts)
  study/tokens.css        the palette and type as neutral custom properties (--bg, --accent ...)
  study/study.json        the same, machine-readable (lint reads brand words from the probe)

lint flags: the source's brand names, its asset hosts, licensed or unknown fonts it used,
its class-name prefix and keyframe names (signs of pasted CSS), and any of its text samples
of three words or more. Colours, spacing and type sizes are rules, not brand: lint never
flags them.

Standard library only. Part of the top30-ui plugin (github.com/venkatesanps/top30ongithub). MIT.
"""
import argparse
import colorsys
import json
import re
import sys
from collections import Counter
from pathlib import Path

# Families published under the SIL Open Font License or Apache (Google Fonts and similar).
# Anything else the page loads is treated as licensed until you check it.
OPEN_FONTS = {
    "space grotesk", "space mono", "ibm plex mono", "ibm plex sans", "ibm plex serif", "source serif 4",
    "source sans 3", "source code pro", "instrument sans", "instrument serif", "inter", "inter tight",
    "roboto", "roboto mono", "roboto flex", "open sans", "lato", "montserrat", "poppins", "dm sans",
    "dm mono", "dm serif display", "manrope", "plus jakarta sans", "work sans", "jetbrains mono",
    "fira sans", "fira code", "geist", "geist mono", "outfit", "sora", "syne", "fraunces", "newsreader",
    "playfair display", "libre baskerville", "eb garamond", "noto sans", "noto serif", "archivo",
    "bricolage grotesque", "schibsted grotesk", "familjen grotesk", "hanken grotesk", "onest",
}
SYSTEM_FONTS = {
    "sans-serif", "serif", "monospace", "system-ui", "-apple-system", "blinkmacsystemfont", "segoe ui",
    "ui-monospace", "ui-sans-serif", "ui-serif", "menlo", "monaco", "consolas", "arial", "helvetica",
    "helvetica neue", "times new roman", "georgia", "courier new", "sf mono", "apple color emoji",
}


# ---------- colour helpers ----------
def parse_color(v):
    """rgb()/rgba()/#hex/color(srgb ...) -> (r, g, b, a) in 0..255 / 0..1, or None."""
    v = (v or "").strip().lower()
    m = re.match(r"#([0-9a-f]{3}|[0-9a-f]{6})$", v)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    m = re.match(r"rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)", v)
    if m:
        return (round(float(m.group(1))), round(float(m.group(2))), round(float(m.group(3))),
                float(m.group(4)) if m.group(4) else 1.0)
    m = re.match(r"color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+))?\)", v)
    if m:
        return (round(float(m.group(1)) * 255), round(float(m.group(2)) * 255), round(float(m.group(3)) * 255),
                float(m.group(4)) if m.group(4) else 1.0)
    return None


def hexof(c):
    return "#%02x%02x%02x" % c[:3]


def lum(c):
    def ch(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def chroma(c):
    """0 for greys, near 1 for vivid colours (HLS saturation blows up near white, so not that)."""
    return (max(c[:3]) - min(c[:3])) / 255


# ---------- the brief ----------
def families(stack):
    return [f.strip().strip('"\'') for f in (stack or "").split(",") if f.strip()]


def classify_fonts(d):
    used = Counter()
    for t in list(d.get("typeScale", {}).values()) + d.get("eyebrows", []) + [d.get("body", {})]:
        for f in families(t.get("family")):
            used[f] += 1
    for f in d.get("fonts", []):
        name = re.sub(r"(\s+\d{3})+(\s+(italic|oblique))?$", "", f).strip()
        used[name] += 0
    open_, licensed = [], []
    for f in used:
        k = f.lower()
        if k in SYSTEM_FONTS:
            continue
        (open_ if k in OPEN_FONTS else licensed).append(f)
    return sorted(set(open_)), sorted(set(licensed))


def brand_words(d):
    words = set()
    for b in d.get("brand", []):
        for part in re.split(r"[()|·—–:]", b):
            part = part.strip()
            if 2 < len(part) < 40:
                words.add(part)
                spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", part)
                if spaced != part:
                    words.add(spaced)
    return sorted(words)


def class_prefixes(d):
    names = []
    for group in ("sections", "cards", "buttons", "eyebrows"):
        for x in d.get(group, []):
            names += re.findall(r"[.#]([a-z][a-z0-9]*-)[a-z0-9-]+", x.get("sel", ""))
    for k in d.get("motion", {}).get("keyframes", []):
        m = re.match(r"([a-z][a-z0-9]*-)", k)
        if m:
            names.append(m.group(1))
    return [p for p, n in Counter(names).items() if n >= 2]


def palette(d, accent=None):
    """Assign the source's colours to neutral roles by lightness and saturation."""
    seen = {}
    for v in list(d.get("tokens", {}).values()) + [c["value"] for c in d.get("colors", [])] + [d.get("body", {}).get("background", "")]:
        c = parse_color(v)
        if c and c[3] >= 0.9:
            seen.setdefault(hexof(c), c)
    body_bg = parse_color(d.get("body", {}).get("background")) or (255, 255, 255, 1)
    cols = list(seen.values())
    neutrals = [c for c in cols if chroma(c) < 0.15]
    vivid = sorted([c for c in cols if chroma(c) >= 0.15], key=lambda c: -chroma(c))
    surfaces = sorted([c for c in neutrals if contrast(c, body_bg) < 1.35], key=lambda c: contrast(c, body_bg))
    texts = sorted([c for c in neutrals if contrast(c, body_bg) >= 3], key=lambda c: -contrast(c, body_bg))
    roles = {"--bg": body_bg}
    if len(surfaces) > 1:
        roles["--surface"] = surfaces[1]
    lines = [c for c in neutrals if 1.1 < contrast(c, body_bg) < 1.6]
    if lines:
        roles["--line"] = max(lines, key=lambda c: contrast(c, body_bg))
    for i, name in enumerate(("--text", "--text-2", "--text-3")):
        if i < len(texts):
            roles[name] = texts[i]
    if vivid:
        strong = sorted(vivid, key=lambda c: -contrast(c, body_bg))
        roles["--accent"] = vivid[0]
        roles["--accent-strong"] = strong[0]
    if accent:
        a = parse_color(accent)
        if not a:
            raise SystemExit(f"--accent {accent!r} is not a colour")
        roles["--accent"] = a
        h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in a[:3]))
        darker = colorsys.hls_to_rgb(h, max(0, l * 0.82), s)
        roles["--accent-strong"] = tuple(round(x * 255) for x in darker) + (1.0,)
    return {k: hexof(v) for k, v in roles.items()}


def px(v):
    try:
        return float(str(v).replace("px", ""))
    except ValueError:
        return None


def brief(d, accent=None):
    open_f, licensed_f = classify_fonts(d)
    pal = palette(d, accent)
    ts = d.get("typeScale", {})
    rows = []
    for tag in ("h1", "h2", "h3", "p"):
        t = ts.get(tag)
        if t:
            fams = [f for f in families(t["family"]) if f.lower() not in SYSTEM_FONTS]
            fam = fams[0] if fams else "system"
            rows.append((tag, fam, t["size"], t["weight"], t.get("lineHeight", ""), t.get("tracking", ""), t.get("transform", "")))
    eyebrow = next((e for e in d.get("eyebrows", []) if e.get("transform") == "uppercase"), None)
    btn = next((b for b in d.get("buttons", []) if px(b.get("radius")) and "skip" not in b.get("sel", "")), None)
    card = (d.get("cards") or [None])[0]
    pill = (d.get("pills") or [None])[0]
    grids = [s["grid"] for s in d.get("sections", []) if s.get("grid") and s["grid"]["columns"] > 1]
    motion = d.get("motion", {})
    h1 = ts.get("h1", {})
    ratio = None
    if px(h1.get("size")) and px(d.get("body", {}).get("size")):
        ratio = px(h1["size"]) / px(d["body"]["size"])
    study = {
        "source": d.get("url"), "probed": d.get("date"), "viewport": d.get("viewport"),
        "palette": pal, "accent_overridden": bool(accent),
        "fonts": {"open": open_f, "licensed_or_unknown": licensed_f},
        "type": [dict(zip(("tag", "family", "size", "weight", "lineHeight", "tracking", "transform"), r)) for r in rows],
        "eyebrow": eyebrow and {k: eyebrow[k] for k in ("family", "size", "tracking", "transform")},
        "button": btn and {k: btn[k] for k in ("radius", "padding", "size", "weight")},
        "card": card and {k: card[k] for k in ("radius", "border", "padding")},
        "pill": pill and {k: pill[k] for k in ("radius", "padding")},
        "grids": grids, "max_widths": d.get("maxWidths", []), "breakpoints": d.get("breakpoints", []),
        "motion": {"easings": motion.get("easings", []), "keyframe_count": len(motion.get("keyframes", [])),
                   "canvases": motion.get("canvases", 0), "reduced_motion": motion.get("reducedMotion", False)},
        "leave_out": {"brand_words": brand_words(d), "asset_hosts": d.get("assetHosts", []),
                      "class_prefixes": class_prefixes(d), "keyframes": motion.get("keyframes", []),
                      "licensed_fonts": licensed_f},
        "h1_to_body_ratio": ratio and round(ratio, 2),
    }

    css = [f"/* Design tokens studied from {d.get('url')} on {d.get('date')} by site-study.",
           "   Values are rules (colour, size, rhythm); no brand names, assets or copy. */", ":root {"]
    for k, v in pal.items():
        css.append(f"  {k}: {v};")
    def first_open(stack):
        return next((f for f in families(stack) if f.lower() in OPEN_FONTS), None)
    body_f = first_open(d.get("body", {}).get("family"))
    disp = first_open(ts.get("h1", {}).get("family")) or body_f
    mono = next((f for f in open_f if "mono" in f.lower()), None)
    sans_stack = ('"%s", ' % body_f if body_f else "") + "system-ui, sans-serif"
    disp_stack = ('"%s", ' % disp if disp else "") + "system-ui, sans-serif"
    mono_stack = ('"%s", ' % mono if mono else "") + "ui-monospace, Menlo, monospace"
    css.append(f"  --font-sans: {sans_stack};")
    css.append(f"  --font-display: {disp_stack};")
    css.append(f"  --font-mono: {mono_stack};")
    for tag, fam, size, weight, lh, tr, tf in rows:
        css.append(f"  --{tag}-size: {size}; --{tag}-weight: {weight};" + (f" --{tag}-tracking: {tr};" if tr not in ("normal", "") else ""))
    if card:
        css.append(f"  --radius-card: {card['radius']}; --pad-card: {card['padding']};")
    if btn:
        css.append(f"  --radius-button: {btn['radius']}; --pad-button: {btn['padding']};")
    if eyebrow:
        css.append(f"  --eyebrow-size: {eyebrow['size']}; --eyebrow-tracking: {eyebrow['tracking']};")
    if motion.get("easings"):
        out_ease = next((e for e in motion["easings"] if e.startswith("cubic-bezier(0.22, 1")), motion["easings"][-1])
        css.append(f"  --ease-out: {out_ease};")
    css.append("}")

    md = [f"# Design study: {d.get('url')}", "",
          f"Probed {d.get('date')} at {d.get('viewport', ['?', '?'])[0]}×{d.get('viewport', ['?', '?'])[1]} with `design_probe.js`. "
          "This is a list of rules to build your own page with. It holds no copy, images, logos or code from the source.", "",
          "## Palette by role", "", "| Role | Value |", "|---|---|"]
    md += [f"| `{k}` | `{v}` |" for k, v in pal.items()]
    if accent:
        md += ["", f"The accent is yours (`{accent}`), not the source's: the palette's neutrals are a rule, its accent is part of its identity."]
    md += ["", "## Type", "", "| Element | Family | Size | Weight | Line height | Tracking | Case |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} |" for r in rows]
    if eyebrow:
        md += ["", f"Eyebrow labels above headings: {families(eyebrow['family'])[0]}, {eyebrow['size']}, tracking {eyebrow['tracking']}, {eyebrow['transform']}, in the accent colour."]
    if ratio:
        md += [f"Display to body ratio: {ratio:.1f}×. Large, tight display type over small, calm text is most of the look."]
    md += ["", "## Components", ""]
    if btn:
        md.append(f"- **Primary button:** radius {btn['radius']}, padding {btn['padding']}, {btn['size']}/{btn['weight']}, filled accent, white text, one per section.")
    if pill:
        md.append(f"- **Pills:** radius {pill['radius']}, padding {pill['padding']}, 1px hairline border, page-colour fill.")
    if card:
        md.append(f"- **Cards:** radius {card['radius']}, border {card['border']}, padding {card['padding']}, no shadow, surface fill.")
    md += ["", "## Layout", ""]
    for g in grids:
        md.append(f"- A {g['columns']}-column grid of {g['children']} with a {g['gap']} gap.")
    if d.get("maxWidths"):
        md.append(f"- Narrow text measure: max widths around {', '.join(d['maxWidths'][:3])}.")
    if d.get("breakpoints"):
        md.append(f"- Breakpoints: {', '.join(sorted(set(d['breakpoints']), key=lambda w: px(w) or 0))}.")
    md.append(f"- {len(d.get('sections', []))} top-level sections; tall scroll-told sections hold {motion.get('canvases', 0)} canvases.")
    md += ["", "## Motion", "",
           f"- {len(motion.get('keyframes', []))} CSS keyframe animations; easings: {', '.join(motion.get('easings', [])) or 'none found'}.",
           f"- Reduced motion handled: {'yes' if motion.get('reducedMotion') else 'not found, so add it'}.",
           f"- {motion.get('canvases', 0)} canvases: if any are animated, run `motion-forensics` before rebuilding them."]
    lo = study["leave_out"]
    md += ["", "## Leave out", "",
           f"- **Brand words:** {', '.join(lo['brand_words']) or 'none found'}. Use your own name and copy.",
           f"- **Assets from:** {', '.join(lo['asset_hosts']) or 'none found'}. Use your own images and icons.",
           f"- **Licensed or unknown fonts:** {', '.join(lo['licensed_fonts']) or 'none'}. Substitute an open font with similar metrics.",
           f"- **Open fonts you may use:** {', '.join(open_f) or 'none found'} (load them from Google Fonts or self-host).",
           f"- **Class prefixes and keyframe names:** {', '.join(lo['class_prefixes']) or 'none'}. Write your own CSS; don't paste theirs.",
           "", "Check the page you build: `python3 study_report.py lint page.html design.json`.", ""]
    return study, "\n".join(css) + "\n", "\n".join(md)


# ---------- lint ----------
def lint(html, d):
    findings = []
    low = html.lower()
    for w in brand_words(d):
        if w.lower() in low:
            findings.append(("brand", f"brand word {w!r} appears in the page"))
    for host in d.get("assetHosts", []):
        if host.lower() in low:
            findings.append(("asset", f"loads or links an asset host from the source: {host}"))
    _, licensed = classify_fonts(d)
    for f in licensed:
        if f.lower() in low:
            findings.append(("font", f"names a licensed or unknown font from the source: {f}"))
    for p in class_prefixes(d):
        if re.search(r"(?:class=[\"'][^\"']*\b|\.|@keyframes\s+)" + re.escape(p), html):
            findings.append(("css", f"reuses the source's class or keyframe prefix {p!r} (pasted CSS?)"))
    for k in d.get("motion", {}).get("keyframes", []):
        if re.search(r"@keyframes\s+" + re.escape(k) + r"\b", html):
            findings.append(("css", f"reuses keyframe name {k!r}"))
    texts = set()
    for group in ("typeScale",):
        texts |= {t.get("text", "") for t in d.get(group, {}).values()}
    for group in ("eyebrows", "cards", "buttons", "pills"):
        texts |= {t.get("text", "") for t in d.get(group, [])}
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).lower()
    for t in sorted(texts):
        t = t.strip()
        if len(t.split()) >= 3 and t.lower() in plain:
            findings.append(("copy", f"repeats the source's text: {t!r}"))
    seen, out = set(), []
    for f in findings:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief")
    b.add_argument("probe")
    b.add_argument("--out", default="study")
    b.add_argument("--accent", help="your own accent colour, replacing the source's")
    li = sub.add_parser("lint")
    li.add_argument("page")
    li.add_argument("probe")
    a = ap.parse_args(argv)
    try:
        d = json.loads(Path(a.probe).read_text())
    except (OSError, json.JSONDecodeError) as e:
        print(f"can't read probe {a.probe}: {e}", file=sys.stderr)
        return 2
    if d.get("probe") != "design_probe/1":
        print(f"{a.probe} is not a design_probe/1 result (got {d.get('probe')!r}); run design_probe.js in the page", file=sys.stderr)
        return 2
    if a.cmd == "brief":
        study, css, md = brief(d, a.accent)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "study.json").write_text(json.dumps(study, indent=1) + "\n")
        (out / "tokens.css").write_text(css)
        (out / "design-brief.md").write_text(md)
        print(f"wrote {out}/design-brief.md, tokens.css, study.json")
        if study["fonts"]["licensed_or_unknown"]:
            print("substitute these fonts: " + ", ".join(study["fonts"]["licensed_or_unknown"]))
        return 0
    html = Path(a.page).read_text(encoding="utf-8")
    found = lint(html, d)
    for kind, msg in found:
        print(f"FAIL {kind}: {msg}")
    if not found:
        print(f"PASS {a.page}: no brand words, source assets, licensed fonts, pasted CSS names or copied text")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
