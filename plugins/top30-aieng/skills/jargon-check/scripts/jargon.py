#!/usr/bin/env python3
"""jargon.py - catch misused AI terms before a doc, deck or prompt goes out, and define them plainly.

    python3 jargon.py check notes.md slides.txt      # findings with line numbers; exit 1 on 'wrong'
    python3 jargon.py check - < draft.txt --fail-on check
    python3 jargon.py define "context window"        # plain definition, the common misreading, where to use it
    python3 jargon.py list                           # every term by group
    python3 jargon.py glossary --base ../../         # the glossary as Markdown (used by guide/ai-words)

Reads .md, .txt and .html (tags stripped). For Word or PowerPoint, convert first
(e.g. `pandoc deck.pptx -t plain -o deck.txt`). Skips fenced code, inline code, text in double
quotes (cited examples; --include-quotes checks it too), any line with jargon-ok outside code,
and claims the writer warns against ("don't", "never", "avoid" just before the claim, or
"doesn't" inside it). Standard library only; reads files, writes nothing, calls nothing.
"""
import argparse
import difflib
import html
import json
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"
RANK = {"check": 1, "wrong": 2}
# A claim the writer is warning against isn't a misuse: "Don't fine-tune to add facts".
# ...or denied inside the claim itself: "low temperature doesn't stop made-up numbers".
DENIED = re.compile(r"\b(?:doesn'?t|does not|don'?t|do not|won'?t|will not|isn'?t|is not|aren'?t|cannot|can'?t|not)\b", re.I)
NEGATED = re.compile(r"\b(?:don'?t|do not|never|not|avoid|instead of|rather than|myth:?|wrong:?)\s+(?:\w+\s+){0,3}$", re.I)


def load():
    terms = json.loads((REF / "terms.json").read_text(encoding="utf-8"))
    rules = json.loads((REF / "rules.json").read_text(encoding="utf-8"))["rules"]
    for r in rules:
        r["rx"] = re.compile(r["pattern"], re.I)
    return terms, rules


def blank(m):
    return " " * len(m.group(0))


def clean_lines(text, is_html=False, quotes=False):
    """Yield (line_number, text) with code, quoted examples and opted-out lines blanked.
    Blanking keeps the length, so columns stay right."""
    if is_html:
        text = re.sub(r"(?is)<(script|style|code|pre)\b.*?</\1>", lambda m: "\n" * m.group(0).count("\n"), text)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    fence = False
    for n, line in enumerate(text.splitlines(), 1):
        if re.match(r"\s*(```|~~~)", line):
            fence = not fence
            continue
        if fence:
            continue
        line = re.sub(r"`[^`]*`", blank, line)
        if "jargon-ok" in line:
            continue
        if not quotes:
            line = re.sub(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d', blank, line)
        yield n, line


def check_text(text, rules, is_html=False, quotes=False):
    findings = []
    for n, line in clean_lines(text, is_html, quotes):
        for r in rules:
            for m in r["rx"].finditer(line):
                if NEGATED.search(line[:m.start()][-50:]):
                    continue
                if not r.get("negation_is_claim") and DENIED.search(m.group(0)):
                    continue
                findings.append({"line": n, "col": m.start() + 1, "id": r["id"], "severity": r["severity"],
                                 "term": r["term"], "quote": m.group(0).strip()[:120],
                                 "why": r["why"], "better": r["better"]})
    return sorted(findings, key=lambda f: (f["line"], f["col"]))


def find_term(terms, query):
    q = query.strip().lower()
    for t in terms["terms"]:
        names = [t["id"], t["term"].lower(), *[a.lower() for a in t.get("aliases", [])]]
        if q in names or q.replace(" ", "-") in names:
            return t, []
    names = {t["term"].lower(): t for t in terms["terms"]}
    for t in terms["terms"]:
        for a in t.get("aliases", []):
            names.setdefault(a.lower(), t)
    close = difflib.get_close_matches(q, list(names), n=3, cutoff=0.6)
    return None, sorted({names[c]["term"] for c in close})


def glossary(terms, base=""):
    out = []
    for g in terms["groups"]:
        items = [t for t in terms["terms"] if t["group"] == g["id"]]
        out.append(f"### {g['title']}\n")
        for t in items:
            line = f"- **{t['term']}.** {t['plain']}"
            if t.get("watch"):
                line += f" *Watch:* {t['watch']}"
            if t.get("source"):
                line += f" ([source]({t['source']}))"
            if t.get("use"):
                name = t["use"].rstrip("/").rsplit("/", 1)[-1].replace(".md", "")
                line += f" *Use it:* [`{name}`]({base}{t['use']})"
            out.append(line)
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check AI terms in text, or define them.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="flag misused AI terms")
    c.add_argument("files", nargs="+", help="files to check, or - for stdin")
    c.add_argument("--fail-on", choices=["wrong", "check", "never"], default="wrong",
                   help="exit 1 when a finding at this level or worse is found (default: wrong)")
    c.add_argument("--json", action="store_true")
    c.add_argument("--include-quotes", action="store_true",
                   help="also check text inside double quotes (skipped by default as cited examples)")
    d = sub.add_parser("define", help="plain definition of a term")
    d.add_argument("term", nargs="+")
    sub.add_parser("list", help="list every term")
    g = sub.add_parser("glossary", help="print the glossary as Markdown")
    g.add_argument("--base", default="", help="prefix for links to repo paths")
    a = ap.parse_args(argv)
    terms, rules = load()

    if a.cmd == "define":
        t, close = find_term(terms, " ".join(a.term))
        if not t:
            hint = f" Did you mean: {', '.join(close)}?" if close else " Try `jargon.py list`."
            print(f"not in the glossary: {' '.join(a.term)}.{hint}")
            return 1
        print(f"{t['term']}: {t['plain']}")
        if t.get("watch"):
            print(f"Watch: {t['watch']}")
        if t.get("use"):
            print(f"Use it: {t['use']}")
        if t.get("source"):
            print(f"Source: {t['source']}")
        return 0
    if a.cmd == "list":
        for grp in terms["groups"]:
            names = [t["term"] for t in terms["terms"] if t["group"] == grp["id"]]
            print(f"{grp['title']}: {', '.join(names)}")
        return 0
    if a.cmd == "glossary":
        sys.stdout.write(glossary(terms, a.base))
        return 0

    everything, worst = [], 0
    for f in a.files:
        try:
            text = sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8-sig", errors="replace")
        except OSError as e:
            print(f"can't read {f}: {e.strerror}", file=sys.stderr)
            return 2
        for item in check_text(text, rules, is_html=f.lower().endswith((".html", ".htm")), quotes=a.include_quotes):
            item["file"] = f
            everything.append(item)
            worst = max(worst, RANK[item["severity"]])
    if a.json:
        print(json.dumps(everything, indent=2))
    elif not everything:
        print("no misused AI terms found")
    else:
        for x in everything:
            print(f"{x['file']}:{x['line']}:{x['col']}: [{x['severity']}] {x['id']}: \"{x['quote']}\"")
            print(f"    why: {x['why']}")
            print(f"    better: {x['better']}  (jargon.py define {x['term']})")
        n_wrong = sum(x["severity"] == "wrong" for x in everything)
        print(f"{len(everything)} finding(s): {n_wrong} wrong, {len(everything) - n_wrong} to check")
    limit = {"wrong": 2, "check": 1, "never": 99}[a.fail_on]
    return 1 if worst >= limit else 0


if __name__ == "__main__":
    sys.exit(main())
