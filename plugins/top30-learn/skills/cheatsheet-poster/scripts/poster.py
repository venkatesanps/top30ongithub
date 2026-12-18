#!/usr/bin/env python3
"""cheatsheet-poster: numbered-panel concept posters ("cheat sheets") from a JSON spec.

A poster is one topic broken into 6-14 numbered panels laid out in rows: what it is, why it
matters, a flow strip, a table, a formula, a checklist, takeaways. Several posters with
running numbers make a series, with a cover and a contents page.

  poster.py template [--kind KIND]            print a starter spec (or one panel of KIND)
  poster.py lint SPEC.json [--json]           check one poster (exit 1 on errors)
  poster.py render SPEC.json -o OUT.svg [--png]
  poster.py series DIR [-o OUTDIR] [--png] [--json]
                                              lint numbering and repeats across DIR/*.json,
                                              render every poster plus cover.svg
  poster.py icons -o icons.svg                the icon sheet
  poster.py png IN.svg [-o OUT.png]           rasterize with headless Chrome, if installed

Standard library only. Output is deterministic: the same spec gives the same bytes.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

W = 1200
MARGIN = 28
GAP = 16
PAD = 18
INK = "#1e2a4a"
MUTED = "#4b5675"
HEAD_FONT = "'Chalkboard SE','Comic Sans MS','Marker Felt','Segoe Print',cursive"
BODY_FONT = "'Avenir Next','Segoe UI',Helvetica,Arial,sans-serif"
MONO_FONT = "Menlo,Consolas,'DejaVu Sans Mono',monospace"
PALETTE = ["#2563eb", "#db2777", "#0d9488", "#ea580c", "#7c3aed", "#16a34a", "#ca8a04", "#dc2626"]
GOOD = "#16a34a"
BAD = "#dc2626"
KINDS = ("bullets", "checks", "flow", "table", "boxes", "formula", "icons", "compare", "code")

# 24x24 stroke icons, original line drawings.
ICONS = {
    "bulb": "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.6 1 2.5h6c0-.9.2-1.7 1-2.5A6 6 0 0 0 12 3z",
    "target": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10M12 11a1 1 0 1 0 0 2a1 1 0 1 0 0-2M12 12L20 4",
    "db": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "gear": "M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1",
    "doc": "M6 2h8l4 4v16H6zM14 2v4h4M9 11h6M9 15h6M9 19h4",
    "search": "M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14M15 15l6 6",
    "brain": "M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3V4zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3V4zM9 9h2M13 13h2",
    "chat": "M4 5h16v11H9l-5 4z M8 9h8M8 12h5",
    "tools": "M14 6a4 4 0 0 0 5 5l-9 9-3-3 9-9zM4 4l5 5M4 4l2-1 1 2",
    "check": "M4 12l5 5L20 6",
    "cross": "M6 6l12 12M18 6L6 18",
    "chart": "M4 20h16M6 20v-6M11 20V9M16 20v-9M21 20V5",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    "user": "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8M4 21c1-4 4-6 8-6s7 2 8 6",
    "layers": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5M3 17l9 5 9-5",
    "globe": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "api": "M4 8h16v8H4zM7 14l1.5-4 1.5 4M7.5 13h2M12 14v-4h1.5a1 1 0 0 1 0 2H12M17 10v4",
    "calc": "M6 2h12v20H6zM8 5h8v4H8zM8 12h2M11 12h2M14 12h2M8 15h2M11 15h2M14 15h2M8 18h2M11 18h5",
    "star": "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
    "clock": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v5l3 3",
    "lock": "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4M12 15v2",
    "eye": "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6",
    "refresh": "M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4",
    "rocket": "M12 2c4 3 5 8 3 13H9C7 10 8 5 12 2zM9 15l-3 3 1 3 3-2M15 15l3 3-1 3-3-2M12 8a1.5 1.5 0 1 0 0 3a1.5 1.5 0 1 0 0-3",
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
    "book": "M3 5c3-1 6-1 9 1 3-2 6-2 9-1v14c-3-1-6-1-9 1-3-2-6-2-9-1zM12 6v14",
    "cloud": "M7 18a4 4 0 0 1-.5-8A6 6 0 0 1 18 9a4.5 4.5 0 0 1-.5 9z",
    "money": "M3 7h18v10H3zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5M6 10v4M18 10v4",
    "card": "M3 6h18v12H3zM3 10h18M6 15h4",
    "warning": "M12 3l10 18H2zM12 10v5M12 18v.5",
    "flag": "M5 21V4M5 4h11l-2 4 2 4H5",
    "split": "M12 3v6M12 9l-7 6v6M12 9l7 6v6M12 9v12",
    "merge": "M5 3v6l7 6v6M19 3v6l-7 6",
    "funnel": "M3 4h18l-7 8v7l-4 2v-9z",
    "token": "M4 8h7v8H4zM13 8h7v8h-7zM7 11h1M16 11h1",
    "vector": "M4 20L20 4M20 4h-6M20 4v6M4 20h7M4 20v-7",
    "scale": "M12 3v18M5 21h14M4 7h16M4 7l-2 6a3 3 0 0 0 6 0zM20 7l-2 6a3 3 0 0 0 6 0z",
    "people": "M8 5a3 3 0 1 0 0 6a3 3 0 1 0 0-6M17 7a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5M2 20c.8-3.5 3-5 6-5s5.2 1.5 6 5M14 20c.5-2.5 1.8-4 4-4s3.5 1.5 4 4",
    "image": "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 6M15 8.5a1.5 1.5 0 1 0 0 3a1.5 1.5 0 1 0 0-3",
    "audio": "M4 12h2M8 8v8M12 4v16M16 8v8M20 11v2",
    "video": "M3 6h13v12H3zM16 10l5-3v10l-5-3",
    "store": "M3 9l2-5h14l2 5M3 9h18v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0zM5 13v8h14v-8M10 21v-5h4v5",
    "network": "M12 3a2 2 0 1 0 0 4a2 2 0 1 0 0-4M5 17a2 2 0 1 0 0 4a2 2 0 1 0 0-4M19 17a2 2 0 1 0 0 4a2 2 0 1 0 0-4M12 7v4M12 11l-6 6M12 11l6 6",
}
# Dated model names: a poster naming them should say when it was true.
DATED = re.compile(r"\b(GPT-?3(\.5)?|GPT-?4o?|GPT-?4\.1|Claude\s*[123](\.\d)?|Gemini\s*1(\.\d)?|Llama\s*[23](\.\d)?|PaLM\s*2?|Mixtral|DALL[-·]?E\s*[23]?|Sora|Whisper)\b", re.I)
NUMBERISH = re.compile(r"\d+(\.\d+)?\s*%|\b\d+(\.\d+)?\s*(ms|tokens|x|B|M|K|GB|MB|seconds?)\b|~\s*\d")
DOUBLED = re.compile(r"\b(\w{2,})\s+\1\b", re.I)


# ----------------------------------------------------------------------------- text helpers
def tw(text, size, bold=False, factor=0.53):
    """Estimated rendered width of text in px."""
    f = factor + (0.04 if bold else 0)
    wide = sum(1 for c in text if c in "MWmw@%#")
    narrow = sum(1 for c in text if c in "il.,:;'|!()[] ")
    return size * f * (len(text) + 0.35 * wide - 0.4 * narrow)


def wrap(text, width, size, bold=False, factor=0.53):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if not cur or tw(cand, size, bold, factor) <= width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def longest_word_overflow(text, width, size, bold=False, factor=0.53):
    return [w for w in str(text).split() if tw(w, size, bold, factor) > width]


def mix(hex_color, t):
    """Mix hex_color with white; t=1 is white."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (round(c + (255 - c) * t) for c in (r, g, b))
    return "#%02x%02x%02x" % (r, g, b)


def luminance(hex_color):
    h = hex_color.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        vals.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def t(text, x, y, size, color=INK, weight="normal", anchor="start", font=BODY_FONT, italic=False):
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}"{style}>{escape(str(text))}</text>')


def icon(name, x, y, size, color, stroke=1.8):
    d = ICONS.get(name)
    s = size / 24
    if d is None:
        return t("?", x + size / 2, y + size * 0.75, size * 0.8, color, "bold", "middle")
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{stroke / s * s:.2f}" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></g>')


def rect(x, y, w, h, fill="none", stroke="none", r=14, sw=2, dash=None):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{da}/>')


def arrow(x1, y1, x2, y2, color=INK, sw=2.2):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - 9 * math.cos(a - 0.45), y2 - 9 * math.sin(a - 0.45)
    hx2, hy2 = x2 - 9 * math.cos(a + 0.45), y2 - 9 * math.sin(a + 0.45)
    return (f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f} M{hx1:.1f},{hy1:.1f} L{x2:.1f},{y2:.1f} '
            f'L{hx2:.1f},{hy2:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>')


# ----------------------------------------------------------------------------- panel layout
class Out:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)


def layout_items(items, width, size=18, lead=25, gap=6, indent=24):
    """(height, [(lines, y_offset)]) for a list of strings."""
    rows, y = [], 0
    for it in items:
        lines = wrap(it, width - indent, size)
        rows.append((lines, y))
        y += len(lines) * lead + gap
    return y - gap if items else 0, rows


def panel_body(p, x, y, w, color, out, measure_only=False):
    """Draw (or measure) the body of panel p inside width w starting at y. Returns height."""
    kind = p.get("kind", "bullets")
    inner = w - 2 * PAD
    x0 = x + PAD
    h = 0
    if p.get("intro"):
        lines = wrap(p["intro"], inner, 17)
        if not measure_only:
            for i, ln in enumerate(lines):
                out.add(t(ln, x0, y + 18 + i * 23, 17, MUTED, italic=True))
        h += len(lines) * 23 + 8

    if kind in ("bullets", "checks"):
        items = p.get("items", [])
        bh, rows = layout_items(items, inner, indent=30 if kind == "checks" else 24)
        if not measure_only:
            for (lines, off), raw in zip(rows, items):
                by = y + h + off
                if kind == "checks":
                    bad = p.get("tone") == "bad"
                    c = BAD if bad else GOOD
                    out.add(rect(x0, by + 3, 20, 20, mix(c, 0.85), c, r=4, sw=1.6))
                    out.add(icon("cross" if bad else "check", x0 + 2, by + 5, 16, c, 2.6))
                    tx = x0 + 30
                else:
                    out.add(f'<circle cx="{x0 + 7:.1f}" cy="{by + 13:.1f}" r="4.5" fill="{color}"/>')
                    tx = x0 + 24
                for i, ln in enumerate(lines):
                    out.add(t(ln, tx, by + 19 + i * 25, 18))
        h += bh
        if p.get("key"):
            h += 14
            k = p["key"]
            klines = wrap(k.get("text", ""), inner - 84, 17)
            kh = max(70, 34 + len(klines) * 23 + 14)
            if not measure_only:
                out.add(rect(x0, y + h, inner, kh, "#fffbe6", "#e0b100", r=12, sw=2, dash="7 5"))
                out.add(icon("bulb", x0 + 14, y + h + 16, 40, "#d69e00", 2))
                out.add(t(k.get("label", "Key idea:"), x0 + 70, y + h + 30, 21, color, "bold", font=HEAD_FONT))
                for i, ln in enumerate(klines):
                    out.add(t(ln, x0 + 70, y + h + 54 + i * 23, 17))
            h += kh
        return h

    if kind == "flow":
        steps = p.get("steps", [])
        n = max(1, len(steps))
        ag = 26
        bw = (inner - (n - 1) * ag) / n
        heights = []
        for s in steps:
            tl = wrap(s.get("title", ""), bw - 14, 17, True)
            xl = wrap(s.get("text", ""), bw - 14, 15)
            heights.append((tl, xl))
        bh = max((14 + len(tl) * 21 + (50 if True else 0) + len(xl) * 19 + 12) for tl, xl in heights) if steps else 0
        if not measure_only:
            for i, (s, (tl, xl)) in enumerate(zip(steps, heights)):
                c = PALETTE[i % len(PALETTE)]
                bx = x0 + i * (bw + ag)
                out.add(rect(bx, y + h, bw, bh, mix(c, 0.92), mix(c, 0.45), r=10, sw=2))
                ty = y + h + 22
                for j, ln in enumerate(tl):
                    out.add(t(ln, bx + bw / 2, ty + j * 21, 17, c, "bold", "middle"))
                iy = ty + len(tl) * 21 - 8
                out.add(icon(s.get("icon", "gear"), bx + bw / 2 - 19, iy, 38, INK, 1.7))
                for j, ln in enumerate(xl):
                    out.add(t(ln, bx + bw / 2, iy + 58 + j * 19, 15, INK, anchor="middle"))
                if i < n - 1:
                    out.add(arrow(bx + bw + 4, y + h + bh / 2, bx + bw + ag - 4, y + h + bh / 2, "#2b59c3"))
        h += bh
        if p.get("loop"):
            if not measure_only:
                ly = y + h + 26
                first = x0 + bw / 2
                last = x0 + (n - 1) * (bw + ag) + bw / 2
                out.add(f'<path d="M{last:.1f},{y + h:.1f} V{ly:.1f} H{first:.1f} V{y + h + 6:.1f}" fill="none" '
                        f'stroke="{INK}" stroke-width="2"/>')
                out.add(arrow(first, ly - 6, first, y + h + 4))
                lw = tw(p["loop"], 15, True) + 28
                out.add(rect((first + last) / 2 - lw / 2, ly - 15, lw, 30, mix(PALETTE[4], 0.9), PALETTE[4], r=15, sw=1.5))
                out.add(t(p["loop"], (first + last) / 2, ly + 5, 15, PALETTE[4], "bold", "middle"))
            h += 46
        return h

    if kind == "table":
        cols = p.get("columns", [])
        rows = p.get("rows", [])
        icons_col = p.get("icons")
        ic_w = 34 if icons_col else 0
        nc = max(1, len(cols))
        weights = []
        for ci in range(nc):
            cells = [str(cols[ci]) if ci < len(cols) else ""] + [str(r[ci]) for r in rows if ci < len(r)]
            weights.append(max(6, min(40, max(len(c) for c in cells))))
        fs, lead = 15, 19
        cw = table_widths(cols, rows, inner - ic_w, weights, fs)
        head = [wrap(c, cw[i] - 12, fs, True) for i, c in enumerate(cols)]
        hh = max((len(l) for l in head), default=1) * lead + 12
        body = []
        for r in rows:
            cells = [wrap(r[i] if i < len(r) else "", cw[i] - 12, fs, bold=(i == 0)) for i in range(nc)]
            body.append(cells)
        rhs = [max(len(c) for c in cells) * lead + 12 for cells in body]
        th = hh + sum(rhs)
        if not measure_only:
            ty = y + h
            out.add(rect(x0, ty, inner, th, "#ffffff", mix(color, 0.55), r=8, sw=1.5))
            out.add(f'<path d="M{x0 + 8:.1f},{ty:.1f} H{x0 + inner - 8:.1f} Q{x0 + inner:.1f},{ty:.1f} {x0 + inner:.1f},{ty + 8:.1f} '
                    f'V{ty + hh:.1f} H{x0:.1f} V{ty + 8:.1f} Q{x0:.1f},{ty:.1f} {x0 + 8:.1f},{ty:.1f}z" fill="{mix(color, 0.86)}"/>')
            cx = x0 + ic_w
            for i, lines in enumerate(head):
                for j, ln in enumerate(lines):
                    out.add(t(ln, cx + cw[i] / 2, ty + 20 + j * lead, fs, INK, "bold", "middle"))
                cx += cw[i]
            ry = ty + hh
            for ri, (cells, rh) in enumerate(zip(body, rhs)):
                out.add(f'<line x1="{x0:.1f}" y1="{ry:.1f}" x2="{x0 + inner:.1f}" y2="{ry:.1f}" stroke="{mix(color, 0.7)}" stroke-width="1"/>')
                if icons_col and ri < len(icons_col):
                    out.add(icon(icons_col[ri], x0 + 6, ry + rh / 2 - 11, 22, color, 1.8))
                cx = x0 + ic_w
                for i, lines in enumerate(cells):
                    if i:
                        out.add(f'<line x1="{cx:.1f}" y1="{ry:.1f}" x2="{cx:.1f}" y2="{ry + rh:.1f}" stroke="{mix(color, 0.8)}" stroke-width="1"/>')
                    for j, ln in enumerate(lines):
                        out.add(t(ln, cx + 8, ry + 19 + j * lead, fs, color if i == 0 else INK, "bold" if i == 0 else "normal"))
                    cx += cw[i]
                ry += rh
        return h + th

    if kind == "boxes":
        bxs = p.get("boxes", [])
        for i, b in enumerate(bxs):
            c = PALETTE[(i * 3 + 5) % len(PALETTE)] if not b.get("tone") else {"good": GOOD, "bad": BAD}.get(b["tone"], color)
            lines = wrap(b.get("text", ""), inner - 30 - (52 if b.get("icon") else 0), 20, True)
            bh = len(lines) * 27 + 26
            if not measure_only:
                out.add(rect(x0, y + h, inner, bh, mix(c, 0.92), mix(c, 0.4), r=12, sw=2))
                tx = x0 + inner / 2 + (24 if b.get("icon") else 0)
                if b.get("icon"):
                    out.add(icon(b["icon"], x0 + 16, y + h + bh / 2 - 19, 38, c, 1.8))
                for j, ln in enumerate(lines):
                    out.add(t(ln, tx, y + h + 33 + j * 27, 20, INK, "600", "middle"))
            h += bh + 12
        return h - 12 if bxs else h

    if kind == "formula":
        fl = wrap(p.get("formula", ""), inner - 30, 24, factor=0.5)
        fh = len(fl) * 32 + 28
        if not measure_only:
            out.add(rect(x0, y + h, inner, fh, mix(color, 0.93), color, r=12, sw=2))
            for j, ln in enumerate(fl):
                out.add(t(ln, x0 + inner / 2, y + h + 38 + j * 32, 24, INK, "normal", "middle", "Georgia,'Times New Roman',serif"))
        h += fh
        notes = p.get("notes", [])
        if notes:
            h += 12
            nh, rows = layout_items(notes, inner, 16, 22, 4)
            if not measure_only:
                for (lines, off), _ in zip(rows, notes):
                    out.add(f'<circle cx="{x0 + 7:.1f}" cy="{y + h + off + 12:.1f}" r="4" fill="{color}"/>')
                    for i, ln in enumerate(lines):
                        out.add(t(ln, x0 + 24, y + h + off + 17 + i * 22, 16))
            h += nh
        return h

    if kind == "icons":
        tiles = p.get("tiles", [])
        per = max(1, int((inner + 10) // 118))
        per = min(per, len(tiles)) or 1
        tw_ = (inner - (per - 1) * 10) / per
        rows_n = (len(tiles) + per - 1) // per
        lab = [wrap(tl.get("label", ""), tw_ - 10, 14, True) for tl in tiles]
        th = 50 + max((len(l) for l in lab), default=1) * 17 + 12
        if not measure_only:
            for i, tl in enumerate(tiles):
                r_, c_ = divmod(i, per)
                tx = x0 + c_ * (tw_ + 10)
                ty = y + h + r_ * (th + 10)
                c = PALETTE[i % len(PALETTE)]
                out.add(rect(tx, ty, tw_, th, mix(c, 0.93), mix(c, 0.5), r=10, sw=1.5))
                out.add(icon(tl.get("icon", "star"), tx + tw_ / 2 - 17, ty + 10, 34, c, 1.8))
                for j, ln in enumerate(lab[i]):
                    out.add(t(ln, tx + tw_ / 2, ty + 62 + j * 17, 14, INK, "600", "middle"))
        return h + rows_n * th + (rows_n - 1) * 10

    if kind == "compare":
        sides = [p.get("bad", {}), p.get("good", {})]
        half = (inner - 14) / 2
        content = []
        for s in sides:
            content.append(wrap(s.get("text", ""), half - 28, 17))
        bh = 46 + max(len(c) for c in content) * 23 + 16
        if not measure_only:
            for i, (s, lines) in enumerate(zip(sides, content)):
                c = BAD if i == 0 else GOOD
                bx = x0 + i * (half + 14)
                out.add(rect(bx, y + h, half, bh, mix(c, 0.94), c, r=12, sw=2, dash="6 4"))
                out.add(icon("cross" if i == 0 else "check", bx + 12, y + h + 12, 22, c, 3))
                out.add(t(s.get("label", "Weak" if i == 0 else "Strong"), bx + 42, y + h + 30, 18, c, "bold", font=HEAD_FONT))
                for j, ln in enumerate(lines):
                    out.add(t(ln, bx + 14, y + h + 62 + j * 23, 17))
        return h + bh

    if kind == "code":
        lines = [str(l) for l in p.get("lines", [])]
        ch = len(lines) * 19 + 24
        if not measure_only:
            out.add(rect(x0, y + h, inner, ch, "#1f2433", "none", r=10))
            for j, ln in enumerate(lines):
                out.add(t(ln.replace(" ", " "), x0 + 14, y + h + 24 + j * 19, 14, "#e8ecf6", font=MONO_FONT))
        return h + ch

    return h + 30


def table_widths(cols, rows, avail, weights, fs=15):
    """Column widths: each column at least as wide as its longest word, the rest by weight."""
    nc = len(weights)
    mins = []
    for ci in range(nc):
        cells = [str(cols[ci]) if ci < len(cols) else ""] + [str(r[ci]) for r in rows if ci < len(r)]
        longest = max((tw(w, fs, True, 0.6) for c in cells for w in c.split()), default=0)
        mins.append(longest + 18)
    spare = avail - sum(mins)
    if spare <= 0:
        return [avail * m / sum(mins) for m in mins]
    tot = sum(weights)
    return [m + spare * wt / tot for m, wt in zip(mins, weights)]


def panel_height(p, w):
    return 58 + panel_body(p, 0, 0, w, PALETTE[0], None, measure_only=True) + PAD


# ----------------------------------------------------------------------------- poster
def number_badge(cx, cy, n, r=17, color=INK):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff" stroke="{color}" stroke-width="2.6"/>'
            + t(n, cx, cy + 7, 21, color, "bold", "middle", HEAD_FONT))


def squiggle(x1, x2, y, color):
    d = f"M{x1:.1f},{y:.1f}"
    x = x1
    up = True
    while x < x2:
        nx = min(x2, x + 26)
        d += f" Q{(x + nx) / 2:.1f},{y + (-5 if up else 5):.1f} {nx:.1f},{y:.1f}"
        x, up = nx, not up
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.4" stroke-linecap="round"/>'


def row_widths(row):
    spans = [max(1, float(p.get("span", 1))) for p in row]
    avail = W - 2 * MARGIN - GAP * (len(row) - 1)
    return [avail * s / sum(spans) for s in spans]


def render_poster(spec):
    theme = spec.get("theme", {})
    c1 = theme.get("title1", "#1d4ed8")
    c2 = theme.get("title2", "#7c3aed")
    out = Out()
    num = spec.get("number")
    title = spec.get("title", ["Untitled"])
    if isinstance(title, str):
        title = [title]
    # header
    y = 30
    size = 54
    parts = []
    if num is not None:
        parts.append((f"{num}. ", INK))
    for i, tpart in enumerate(title):
        if i:
            parts.append((" + ", INK))
        parts.append((tpart.upper() if spec.get("caps", True) else tpart, c1 if i % 2 == 0 else c2))
    full = "".join(p for p, _ in parts)
    room = W - 2 * MARGIN - (330 if spec.get("icon") else 140)
    while tw(full, size, True, 0.62) > room and size > 30:
        size -= 2
    total = tw(full, size, True, 0.62)
    x = W / 2 - total / 2
    hy = y + size
    spans = []
    for text, col in parts:
        spans.append(f'<tspan fill="{col}">{escape(text)}</tspan>')
    out.add(f'<text x="{x:.1f}" y="{hy:.1f}" font-family="{HEAD_FONT}" font-size="{size}" font-weight="bold" '
            f'textLength="{total:.1f}" lengthAdjust="spacingAndGlyphs">{"".join(spans)}</text>')
    out.add(squiggle(x + 10, x + total - 10, hy + 14, "#e0435c"))
    if spec.get("icon"):
        out.add(icon(spec["icon"], 52, 34, 70, c1, 1.6))
        out.add(icon(spec.get("icon2", "bulb"), W - 170, 34, 70, "#e0a800", 1.6))
    if num is not None:
        out.add(number_badge(W - 46, 52, num, 24, c1))
    y = hy + 34
    if spec.get("subtitle"):
        sl = wrap(spec["subtitle"], W - 2 * MARGIN - 300, 19)
        sh = len(sl) * 25 + 18
        sw_ = max(tw(l, 19) for l in sl) + 60
        out.add(rect(W / 2 - sw_ / 2, y, sw_, sh, "#fdf6c9", "none", r=sh / 2 if len(sl) == 1 else 14))
        for i, ln in enumerate(sl):
            out.add(t(ln, W / 2, y + 28 + i * 25, 19, INK, "500", "middle"))
        y += sh + 22
    # rows
    counter = 0
    for ri, row in enumerate(spec.get("rows", [])):
        widths = row_widths(row)
        hs = [panel_height(p, w) for p, w in zip(row, widths)]
        rh = max(hs)
        x = MARGIN
        for p, w in zip(row, widths):
            counter += 1
            color = PALETTE[(counter - 1) % len(PALETTE)] if not p.get("color") else p["color"]
            out.add(rect(x, y, w, rh, mix(color, 0.965), mix(color, 0.55), r=16, sw=2))
            n = p.get("n", counter)
            out.add(number_badge(x + 30, y + 30, n))
            ttl = p.get("title", "")
            ttw = tw(ttl, 25, True, 0.6)
            out.add(rect(x + 52, y + 13, min(ttw + 24, w - 66), 36, mix(color, 0.86), "none", r=10))
            out.add(t(ttl, x + 62, y + 39, 25, INK, "bold", font=HEAD_FONT))
            panel_body(p, x, y + 58, w, color, out)
            x += w + GAP
        y += rh + GAP
    # footer
    y += 4
    ft = spec.get("footer", "")
    if ft:
        fw = tw(ft, 19, True) + 70
        out.add(rect(W / 2 - fw / 2, y, fw, 44, "#eef2ff", "#3b5bdb", r=22, sw=2))
        out.add(t(ft, W / 2, y + 29, 19, "#1d3a9e", "bold", "middle"))
        y += 56
    src = spec.get("sources") or []
    if src:
        line = "Sources: " + "; ".join(src)
        for ln in wrap(line, W - 2 * MARGIN, 13):
            out.add(t(ln, MARGIN, y + 14, 13, MUTED))
            y += 17
        y += 8
    if spec.get("as_of"):
        out.add(t(f"Accurate as of {spec['as_of']}", W - MARGIN, y + 4, 13, MUTED, anchor="end"))
        y += 14
    H = int(y + 18)
    label = escape(f"{num}. " if num is not None else "") + escape(" + ".join(title))
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>\n')
    return head + "\n".join(out.parts) + "\n</svg>\n", H


# ----------------------------------------------------------------------------- lint
def all_text(p):
    return " ".join(text_pieces(p))


def text_pieces(p):
    bits = [p.get("title", ""), p.get("intro", "")]
    bits += [str(i) for i in p.get("items", [])]
    for s in p.get("steps", []):
        bits += [s.get("title", ""), s.get("text", "")]
    bits += [str(c) for c in p.get("columns", [])]
    for r in p.get("rows", []):
        bits += [str(c) for c in r]
    for b in p.get("boxes", []):
        bits.append(b.get("text", ""))
    bits += [p.get("formula", "")] + [str(n) for n in p.get("notes", [])]
    for tl in p.get("tiles", []):
        bits.append(tl.get("label", ""))
    for side in ("bad", "good"):
        if isinstance(p.get(side), dict):
            bits.append(p[side].get("text", ""))
    if isinstance(p.get("key"), dict):
        bits.append(p["key"].get("text", ""))
    bits += [str(l) for l in p.get("lines", [])]
    return [b for b in bits if b]


def words(s):
    return len(re.findall(r"\w+", s))


def lint_poster(spec, name="poster"):
    f = []

    def add(rule, sev, msg, where=""):
        f.append({"rule": rule, "severity": sev, "where": where, "message": msg})

    title = spec.get("title")
    if not title:
        add("P01", "error", "no title")
    else:
        tt = " + ".join(title) if isinstance(title, list) else str(title)
        if len(tt) > 36:
            add("P01", "warning", f"title is {len(tt)} characters; over 36 the header shrinks and loses punch")
        if isinstance(title, list) and len(title) > 2:
            add("P01", "warning", "use one or two title parts ('Topic + Topic')")
    sub = spec.get("subtitle", "")
    if not sub:
        add("P02", "warning", "no subtitle: one line on what the reader will understand")
    elif len(sub) > 150:
        add("P02", "warning", f"subtitle is {len(sub)} characters; keep it under 150")
    rows = spec.get("rows")
    if not isinstance(rows, list) or not rows:
        add("P03", "error", "no rows")
        return f
    panels = [p for r in rows for p in r]
    if not 4 <= len(panels) <= 14:
        add("P03", "warning", f"{len(panels)} panels; a poster reads best with 6-14 (4 minimum)")
    for r_i, row in enumerate(rows, 1):
        if not 1 <= len(row) <= 3:
            add("P03", "warning", f"{len(row)} panels in one row; use 1-3", f"row {r_i}")
    titles = {}
    n = 0
    for r_i, row in enumerate(rows, 1):
        widths = row_widths(row)
        hs = []
        for p, w in zip(row, widths):
            n += 1
            where = f"panel {n} ({p.get('title', '?')})"
            kind = p.get("kind", "bullets")
            if kind not in KINDS:
                add("P08", "error", f"unknown kind '{kind}'; use one of {', '.join(KINDS)}", where)
                hs.append(100)
                continue
            if not p.get("title"):
                add("P12", "error", "panel has no title", where)
            else:
                key = p["title"].strip().lower()
                if key in titles:
                    add("P14", "warning", f"same title as panel {titles[key]}", where)
                titles[key] = n
                if tw(p["title"], 25, True, 0.6) > w - 80:
                    add("P09", "error", f"title is too wide for its panel ({w:.0f}px); shorten it or widen the span", where)
            wc = words(all_text(p))
            budget = {"table": 140, "flow": 70, "icons": 40, "code": 120}.get(kind, 75)
            if wc > budget:
                add("P04", "warning", f"{wc} words; a {kind} panel should stay under {budget}", where)
            if kind in ("bullets", "checks"):
                items = p.get("items", [])
                if not items:
                    add("P04", "error", "no items", where)
                if len(items) > 8:
                    add("P04", "warning", f"{len(items)} items; keep to 8", where)
                for it in items:
                    if words(str(it)) > 18:
                        add("P04", "warning", f"item over 18 words: '{str(it)[:50]}...'", where)
            if kind == "flow":
                steps = p.get("steps", [])
                if not 2 <= len(steps) <= 6:
                    add("P06", "error", f"{len(steps)} steps; a flow strip needs 2-6", where)
                bw = (w - 2 * PAD - (len(steps) - 1) * 26) / max(1, len(steps))
                for s in steps:
                    if longest_word_overflow(s.get("title", ""), bw - 14, 17, True):
                        add("P09", "error", f"step title '{s.get('title')}' has a word wider than its box ({bw:.0f}px)", where)
                    if words(s.get("text", "")) > 14:
                        add("P04", "warning", f"step '{s.get('title')}' text over 14 words", where)
                    if s.get("icon") and s["icon"] not in ICONS:
                        add("P07", "warning", f"unknown icon '{s['icon']}'", where)
            if kind == "table":
                cols = p.get("columns", [])
                if not cols:
                    add("P05", "error", "table has no columns", where)
                for k, r in enumerate(p.get("rows", []), 1):
                    if len(r) != len(cols):
                        add("P05", "error", f"row {k} has {len(r)} cells, header has {len(cols)}", where)
                    for c in r:
                        if words(str(c)) > 14:
                            add("P04", "warning", f"cell over 14 words in row {k}", where)
                nc = max(1, len(cols))
                mins = [max((tw(x, 15, True, 0.6) for c in [str(cols[ci]) if ci < len(cols) else ""] +
                             [str(r[ci]) for r in p.get("rows", []) if ci < len(r)] for x in c.split()), default=0) + 18
                        for ci in range(nc)]
                if sum(mins) > w - 2 * PAD - (34 if p.get("icons") else 0):
                    add("P09", "error", "table is too narrow for its longest words; widen the span or cut a column", where)
                if len(p.get("rows", [])) > 9:
                    add("P04", "warning", "more than 9 table rows; split the table", where)
                if len(cols) > 5:
                    add("P05", "warning", f"{len(cols)} columns; keep to 5", where)
                if p.get("icons") and len(p["icons"]) != len(p.get("rows", [])):
                    add("P05", "warning", "icons list length differs from the row count", where)
                for ic in p.get("icons") or []:
                    if ic not in ICONS:
                        add("P07", "warning", f"unknown icon '{ic}'", where)
            if kind == "icons":
                for tl in p.get("tiles", []):
                    if tl.get("icon") and tl["icon"] not in ICONS:
                        add("P07", "warning", f"unknown icon '{tl['icon']}'", where)
            if kind == "boxes":
                for b in p.get("boxes", []):
                    if b.get("icon") and b["icon"] not in ICONS:
                        add("P07", "warning", f"unknown icon '{b['icon']}'", where)
            if kind == "code":
                for ln in p.get("lines", []):
                    if len(str(ln)) * 14 * 0.6 > w - 2 * PAD - 28:
                        add("P09", "error", f"code line too wide for the panel: '{str(ln)[:40]}'", where)
                        break
            for piece in text_pieces(p):
                m = DOUBLED.search(piece)
                if m and m.group(1).lower() not in ("that", "had", "is"):
                    add("P17", "warning", f"doubled word '{m.group(0)}'", where)
                    break
            hs.append(panel_height(p, w))
        if len(hs) > 1 and min(hs) > 0 and max(hs) / min(hs) > 1.5:
            add("P15", "info", f"panel heights in this row differ {max(hs) / min(hs):.1f}x; the short one will have empty space. Move content or change spans", f"row {r_i}")
    text_all = " ".join(all_text(p) for p in panels) + " " + str(sub)
    if NUMBERISH.search(text_all) and not spec.get("sources"):
        add("P10", "warning", "the poster states numbers or percentages but has no sources list")
    dated = sorted({m.group(0) for m in DATED.finditer(text_all)})
    if dated and not spec.get("as_of"):
        add("P11", "warning", f"names models or products that date quickly ({', '.join(dated[:6])}); add \"as_of\": \"YYYY-MM\"")
    has_takeaway = any(p.get("key") for p in panels) or any(
        re.search(r"takeaway|best practice|golden rule|remember|key idea", p.get("title", ""), re.I) for p in panels)
    if not has_takeaway:
        add("P13", "info", "no takeaway: add a 'Key idea' callout or a 'Key takeaways' checks panel")
    theme = spec.get("theme", {})
    for k in ("title1", "title2"):
        c = theme.get(k)
        if c and re.fullmatch(r"#[0-9a-fA-F]{6}", c) and contrast(c, "#ffffff") < 3:
            add("P18", "warning", f"theme.{k} {c} has contrast {contrast(c, '#ffffff'):.1f}:1 on white; need 3:1 for the title")
    try:
        _, H = render_poster(spec)
        ratio = H / W
        if ratio > 2.0:
            add("P16", "warning", f"poster is {ratio:.2f}x as tall as wide; above 2.0 it stops reading as one sheet. Split it into two posters")
        elif ratio < 1.0:
            add("P16", "info", f"poster is wider than tall ({ratio:.2f}); the cheat-sheet format is portrait, about 1.4-1.6")
    except Exception as e:  # noqa: BLE001
        add("P19", "error", f"render failed: {e}")
    return f


def lint_series(specs):
    """specs: list of (name, spec). Cross-poster checks."""
    f = []

    def add(rule, sev, msg, where=""):
        f.append({"rule": rule, "severity": sev, "where": where, "message": msg})

    nums = {}
    for name, s in specs:
        n = s.get("number")
        if n is None:
            add("S01", "error", "poster has no number", name)
            continue
        nums.setdefault(n, []).append(name)
    for n, names in sorted(nums.items(), key=lambda x: str(x[0])):
        if len(names) > 1:
            add("S01", "error", f"number {n} is used by {', '.join(names)}")
    ints = sorted(n for n in nums if isinstance(n, int))
    if ints:
        missing = [i for i in range(ints[0], ints[-1] + 1) if i not in nums]
        if missing:
            add("S02", "error", f"numbers missing from the series: {', '.join(map(str, missing))}")
    seen = {}
    for name, s in specs:
        for p in (p for r in s.get("rows", []) for p in r):
            if p.get("reuse"):
                continue
            body = {k: v for k, v in p.items() if k not in ("title", "n", "span", "color")}
            h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]
            if len(json.dumps(body)) < 120:
                continue
            if h in seen and seen[h][0] != name:
                add("S03", "warning", f"panel '{p.get('title')}' repeats '{seen[h][1]}' from {seen[h][0]} word for word; "
                    "make it specific to this topic or mark it \"reuse\": true", name)
            else:
                seen.setdefault(h, (name, p.get("title")))
    footers = {s.get("footer", "") for _, s in specs}
    if len(footers) > 1:
        add("S04", "info", f"{len(footers)} different footers across the series; keep one")
    themes = {json.dumps(s.get("theme", {}), sort_keys=True) for _, s in specs}
    if len(themes) > 1:
        add("S04", "info", "posters use different themes; a series reads better with one")
    return f


# ----------------------------------------------------------------------------- cover
def render_cover(series, specs):
    out = Out()
    name = series.get("name", "Concept Notes")
    words_ = name.upper().split()
    y = 70
    lines = []
    cur = ""
    for w in words_:
        if tw((cur + " " + w).strip(), 92, True, 0.62) > W - 140 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    for i, ln in enumerate(lines):
        c = "#7c3aed" if i % 2 == 0 else "#1d4ed8"
        y += 96
        out.add(t(ln, W / 2, y, 92, c, "bold", "middle", HEAD_FONT))
    out.add(squiggle(W / 2 - 300, W / 2 + 300, y + 24, "#7c3aed"))
    y += 60
    if series.get("tagline"):
        out.add(t(series["tagline"].upper(), W / 2, y + 30, 40, INK, "bold", "middle", HEAD_FONT))
        y += 64
    if series.get("icon"):
        out.add(icon(series["icon"], W / 2 - 80, y, 160, "#1d4ed8", 1.3))
        y += 190
    feats = series.get("features", [])
    if feats:
        fw = (W - 2 * 80) / len(feats)
        for i, ft in enumerate(feats):
            fx = 80 + i * fw
            c = PALETTE[i % len(PALETTE)]
            out.add(icon(ft.get("icon", "star"), fx + fw / 2 - 26, y, 52, c, 1.8))
            for j, ln in enumerate(wrap(ft.get("label", ""), fw - 20, 20, True)):
                out.add(t(ln, fx + fw / 2, y + 84 + j * 24, 20, INK, "bold", "middle"))
            if i:
                out.add(f'<line x1="{fx:.1f}" y1="{y:.1f}" x2="{fx:.1f}" y2="{y + 110:.1f}" stroke="{MUTED}" stroke-width="1.5"/>')
        y += 150
    # contents
    out.add(t("Contents", MARGIN + 40, y + 30, 32, INK, "bold", font=HEAD_FONT))
    y += 50
    items = sorted(((s.get("number", 0), " + ".join(s["title"]) if isinstance(s.get("title"), list) else s.get("title", "")) for _, s in specs),
                   key=lambda x: (isinstance(x[0], str), x[0]))
    half = (len(items) + 1) // 2
    colw = (W - 2 * MARGIN - 80) / 2
    for i, (n, tt) in enumerate(items):
        col, row = divmod(i, half) if half else (0, i)
        cx = MARGIN + 40 + col * (colw + 20)
        cy = y + row * 44
        out.add(number_badge(cx + 18, cy + 18, n, 17))
        out.add(t(tt, cx + 46, cy + 25, 20, INK, "600"))
    y += max(1, half) * 44 + 30
    if series.get("footer"):
        ft = series["footer"]
        fw = tw(ft, 19, True) + 70
        out.add(rect(W / 2 - fw / 2, y, fw, 44, "#fdf6c9", "#3b5bdb", r=22, sw=2))
        out.add(t(ft, W / 2, y + 29, 19, "#1d3a9e", "bold", "middle"))
        y += 60
    H = int(y + 20)
    label = escape(name)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{label}">\n<title>{label}</title>\n<rect width="{W}" height="{H}" fill="#ffffff"/>\n'
            + "\n".join(out.parts) + "\n</svg>\n")


# ----------------------------------------------------------------------------- png
def find_chrome():
    for c in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium", shutil.which("google-chrome"),
              shutil.which("chromium"), shutil.which("chromium-browser"), shutil.which("chrome")):
        if c and os.path.exists(c):
            return c
    return None


def to_png(svg_path, png_path=None):
    svg_path = Path(svg_path).resolve()
    png_path = Path(png_path or svg_path.with_suffix(".png")).resolve()
    m = re.search(r'height="(\d+)"', svg_path.read_text()[:400])
    h = int(m.group(1)) if m else 1800
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run([rsvg, "-o", str(png_path), str(svg_path)], check=True)
        return png_path
    chrome = find_chrome()
    if not chrome:
        raise SystemExit("no PNG renderer: install rsvg-convert or Chrome, or open the SVG in a browser")
    with tempfile.TemporaryDirectory() as prof:
        html = Path(prof) / "page.html"
        html.write_text(f'<!doctype html><html><body style="margin:0;background:#fff">'
                        f'<img src="{svg_path.as_uri()}" width="{W}" height="{h}"></body></html>')
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}",
                        "--allow-file-access-from-files", f"--window-size={W},{h}", f"--screenshot={png_path}",
                        html.as_uri()], check=True, capture_output=True, timeout=90)
    return png_path


# ----------------------------------------------------------------------------- cli
TEMPLATE = {
    "number": 1,
    "title": ["Topic", "Subtopic"],
    "subtitle": "One line: what the reader will understand after this sheet.",
    "icon": "brain",
    "rows": [
        [{"title": "What is it?", "kind": "bullets", "span": 1.2,
          "items": ["One-sentence definition.", "What it is for, in plain words."],
          "key": {"label": "Key idea:", "text": "The sentence to remember."}},
         {"title": "Why it matters", "kind": "checks", "items": ["Benefit one", "Benefit two", "Benefit three"]}],
        [{"title": "How it works", "kind": "flow", "steps": [
            {"title": "1. Input", "icon": "doc", "text": "What comes in"},
            {"title": "2. Process", "icon": "gear", "text": "What happens"},
            {"title": "3. Output", "icon": "chart", "text": "What comes out"}]}],
        [{"title": "Options compared", "kind": "table", "columns": ["Option", "How it works", "Use when"],
          "rows": [["A", "...", "..."], ["B", "...", "..."]]},
         {"title": "Key takeaways", "kind": "checks", "items": ["Takeaway one", "Takeaway two"]}],
    ],
    "footer": "Series name - notes 1 of N",
    "sources": ["Name the document or page every number came from"],
}
KIND_TEMPLATES = {
    "bullets": {"title": "...", "kind": "bullets", "items": ["..."], "key": {"label": "Key idea:", "text": "..."}},
    "checks": {"title": "...", "kind": "checks", "items": ["..."], "tone": "good | bad"},
    "flow": {"title": "...", "kind": "flow", "steps": [{"title": "1. ...", "icon": "doc", "text": "..."}], "loop": "Repeat until ..."},
    "table": {"title": "...", "kind": "table", "columns": ["A", "B"], "rows": [["a", "b"]], "icons": ["db"]},
    "boxes": {"title": "...", "kind": "boxes", "boxes": [{"text": "...", "icon": "bulb", "tone": "good | bad"}]},
    "formula": {"title": "...", "kind": "formula", "formula": "a = b / c", "notes": ["what each symbol means"]},
    "icons": {"title": "...", "kind": "icons", "tiles": [{"icon": "store", "label": "..."}]},
    "compare": {"title": "...", "kind": "compare", "bad": {"label": "Vague", "text": "..."}, "good": {"label": "Clear", "text": "..."}},
    "code": {"title": "...", "kind": "code", "lines": ["{", "  \"name\": \"...\"", "}"]},
}


def print_findings(findings, as_json, name=""):
    if as_json:
        print(json.dumps({"file": name, "findings": findings}, indent=2))
    else:
        for x in findings:
            w = f" [{x['where']}]" if x["where"] else ""
            print(f"{x['severity']:7} {x['rule']}{w} {x['message']}")
        e = sum(1 for x in findings if x["severity"] == "error")
        wn = sum(1 for x in findings if x["severity"] == "warning")
        print(f"{name}: {e} error(s), {wn} warning(s), {len(findings) - e - wn} info")


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path}: not valid JSON: {e}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("template")
    s.add_argument("--kind", choices=KINDS)
    s = sub.add_parser("lint")
    s.add_argument("spec")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("render")
    s.add_argument("spec")
    s.add_argument("-o", "--out")
    s.add_argument("--png", action="store_true")
    s = sub.add_parser("series")
    s.add_argument("dir")
    s.add_argument("-o", "--out")
    s.add_argument("--png", action="store_true")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("icons")
    s.add_argument("-o", "--out", default="icons.svg")
    s = sub.add_parser("png")
    s.add_argument("svg")
    s.add_argument("-o", "--out")
    a = ap.parse_args(argv)

    if a.cmd == "template":
        print(json.dumps(KIND_TEMPLATES[a.kind] if a.kind else TEMPLATE, indent=2))
        return 0
    if a.cmd == "lint":
        f = lint_poster(load(a.spec), a.spec)
        print_findings(f, a.json, a.spec)
        return 1 if any(x["severity"] == "error" for x in f) else 0
    if a.cmd == "render":
        spec = load(a.spec)
        f = [x for x in lint_poster(spec, a.spec) if x["severity"] == "error"]
        if f:
            print_findings(f, False, a.spec)
            return 1
        svg, _ = render_poster(spec)
        out = Path(a.out or Path(a.spec).with_suffix(".svg"))
        out.write_text(svg)
        print(f"wrote {out}")
        if a.png:
            print(f"wrote {to_png(out)}")
        return 0
    if a.cmd == "series":
        d = Path(a.dir)
        series = {}
        if (d / "series.json").exists():
            series = load(d / "series.json")
        specs = [(p.name, load(p)) for p in sorted(d.glob("*.json")) if p.name != "series.json"]
        if not specs:
            raise SystemExit(f"no poster specs in {d}")
        findings = lint_series(specs)
        per = {name: lint_poster(sp, name) for name, sp in specs}
        if a.json:
            print(json.dumps({"series": findings, "posters": per}, indent=2))
        else:
            for name, f in per.items():
                print_findings(f, False, name)
            print_findings(findings, False, "series")
        errors = any(x["severity"] == "error" for x in findings) or any(
            x["severity"] == "error" for f in per.values() for x in f)
        if a.out and not errors:
            od = Path(a.out)
            od.mkdir(parents=True, exist_ok=True)
            for name, sp in specs:
                svg, _ = render_poster(sp)
                p = od / (Path(name).stem + ".svg")
                p.write_text(svg)
                if a.png:
                    to_png(p)
            (od / "cover.svg").write_text(render_cover(series, specs))
            if a.png:
                to_png(od / "cover.svg")
            if not a.json:
                print(f"wrote {len(specs) + 1} SVGs to {od}")
        return 1 if errors else 0
    if a.cmd == "icons":
        names = sorted(ICONS)
        cols = 8
        rows_n = (len(names) + cols - 1) // cols
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols * 120}" height="{rows_n * 110 + 20}" '
               f'viewBox="0 0 {cols * 120} {rows_n * 110 + 20}"><title>icons</title>'
               f'<rect width="100%" height="100%" fill="#fff"/>']
        for i, nme in enumerate(names):
            r, c = divmod(i, cols)
            out.append(icon(nme, c * 120 + 40, r * 110 + 20, 40, INK))
            out.append(t(nme, c * 120 + 60, r * 110 + 86, 14, MUTED, anchor="middle"))
        Path(a.out).write_text("\n".join(out) + "</svg>\n")
        print(f"wrote {a.out} ({len(names)} icons)")
        return 0
    if a.cmd == "png":
        print(f"wrote {to_png(a.svg, a.out)}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
