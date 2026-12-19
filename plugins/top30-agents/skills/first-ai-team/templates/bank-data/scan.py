#!/usr/bin/env python3
"""Find card numbers, national IDs, IBANs and secrets in text. Standard library only.

    python3 scan.py FILE...        report findings, exit 1 if any (use - for stdin)
    python3 scan.py --json FILE    findings as JSON

Used by the hooks (guard.py) and controls/verify.py. Card numbers must pass the Luhn check and
IBANs the mod-97 check, which keeps false positives low. Values listed in controls/policy.json
under scan.allow_values (the published test card numbers, by default) are not reported.

What it can't see: account numbers without a check digit, names and addresses, data inside
binary files or images, and anything encoded (base64, encrypted). Treat a clean scan as
"nothing obvious", not "no sensitive data".
"""
import json
import re
import sys
from pathlib import Path

CARD = re.compile(r"(?<![\d.-])(?:\d[ -]?){12,18}\d(?![\d-])")
SSN = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b")
SECRETS = [
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("connection-string-password", re.compile(r"(?i)\b(?:jdbc:|postgres(?:ql)?://|mysql://|mongodb(?:\+srv)?://|"
                                              r"sqlserver://|oracle:)[^\s'\"]*?:[^\s'\"@/]{4,}@")),
]
ASSIGN = re.compile(r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token|client[_-]?secret)\b"
                    r"[\"']?\s*[:=]\s*[\"']?([^\s\"',;]{8,})")
PLACEHOLDER = re.compile(r"^(\$|\{|<|%|\*)|example|placeholder|changeme|redacted|xxxx|dummy|your[_-]|\.\.\.|"
                         r"os\.environ|getenv|secrets\.|vault:|env\(", re.I)


def luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def iban_ok(s):
    s = s.replace(" ", "")
    if not 15 <= len(s) <= 34:
        return False
    n = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(n) % 97 == 1


def find(text, allow_values=()):
    """Return a list of {type, line, span, sample} for one text."""
    allow = {re.sub(r"[ -]", "", v) for v in allow_values}
    out = []

    def add(kind, m, value):
        if re.sub(r"[ -]", "", value) in allow:
            return
        line = text.count("\n", 0, m.start()) + 1
        masked = value[:4] + "…" + value[-2:] if len(value) > 8 else "…"
        out.append({"type": kind, "line": line, "span": [m.start(), m.end()], "sample": masked})

    for m in CARD.finditer(text):
        d = re.sub(r"[ -]", "", m.group())
        if 13 <= len(d) <= 19 and d[0] in "23456" and len(set(d)) > 2 and luhn(d):
            add("card-number", m, m.group())
    for m in SSN.finditer(text):
        add("us-ssn", m, m.group())
    for m in IBAN.finditer(text):
        if iban_ok(m.group()):
            add("iban", m, m.group())
    for kind, rx in SECRETS:
        for m in rx.finditer(text):
            add(kind, m, m.group())
    for m in ASSIGN.finditer(text):
        if not PLACEHOLDER.search(m.group(2)):
            add(f"{m.group(1).lower()}-assignment", m, m.group(2))
    return sorted(out, key=lambda f: f["span"][0])


def redact(text, allow_values=()):
    """Replace every finding with [REDACTED:type]."""
    for f in sorted(find(text, allow_values), key=lambda f: -f["span"][0]):
        a, b = f["span"]
        text = text[:a] + f"[REDACTED:{f['type']}]" + text[b:]
    return text


def read_text(path, limit=2_000_000):
    """Text of a file, or None for binaries and very large files."""
    p = Path(path)
    try:
        if p.stat().st_size > limit:
            return None
        raw = p.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace")


def main(argv):
    as_json = "--json" in argv
    paths = [a for a in argv if a != "--json"] or ["-"]
    allow = ()
    policy = Path(__file__).resolve().parents[2] / "controls" / "policy.json"
    if policy.is_file():
        try:
            allow = json.loads(policy.read_text()).get("scan", {}).get("allow_values", [])
        except (json.JSONDecodeError, AttributeError):
            pass
    results = {}
    for p in paths:
        text = sys.stdin.read() if p == "-" else read_text(p)
        if text:
            hits = find(text, allow)
            if hits:
                results[p] = hits
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for p, hits in results.items():
            for h in hits:
                print(f"{p}:{h['line']}: {h['type']} ({h['sample']})")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
