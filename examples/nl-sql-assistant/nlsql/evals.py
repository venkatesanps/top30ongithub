"""Score the assistant on questions with known-good SQL ("gold").

For each case the assistant answers the question; the gold SQL runs on the same read-only
connection; the two results are compared. Column names and extra columns don't matter: every
gold column must appear in the answer with the same values. Numbers may be rounded (ROUND(x, 2))
as long as the rounding step is within 0.5% of the value, and a rate may come back multiplied by
100. Order matters only for cases marked "ordered"; otherwise each column is compared as a sorted
list, which is loose about which row a value sits in but fine for a smoke test.

Each case also carries a "naive" query, the plausible wrong reading (refunds counted as sales,
approval rate from settled rows). The tests check that naive and gold differ on the demo data,
so a pass shows the business definitions were followed, not luck.
"""
import math
from decimal import Decimal
from numbers import Number


def _num(v):
    return isinstance(v, Number) and not isinstance(v, bool)


MIN_PRECISION = 0.005  # a rounded answer counts only if its rounding step is within 0.5% of the value


def _decimals(x):
    """Decimal places actually shown: 89.17 -> 2, 1970981.0 -> 0."""
    if isinstance(x, int):
        return 0
    exp_ = Decimal(repr(float(x))).normalize().as_tuple().exponent
    return max(-exp_, 0) if isinstance(exp_, int) else 0


def _close(have, want):
    """have is the answer's value, want the gold value. Numbers may be scaled by 100 (a rate given as a
    percentage) and rounded, as long as the rounding is fine enough to tell close answers apart."""
    if _num(have) and _num(want):
        have = float(have)
        for w in (float(want), float(want) * 100):
            if math.isclose(have, w, rel_tol=1e-6, abs_tol=1e-6):
                return True
            half_step = 0.5 * 10 ** -_decimals(have)
            if abs(have - w) <= half_step + 1e-9 and half_step <= MIN_PRECISION * abs(w):
                return True
        return False
    if have is None or want is None:
        return have is None and want is None
    return str(have).strip().lower() == str(want).strip().lower()


def _col(rows, j):
    return [r[j] for r in rows]


def _key(v):
    return (0, round(float(v), 6)) if _num(v) else (1, str(v).strip().lower())


def compare(gold_rows, got_rows, ordered=False):
    """Return (ok, reason)."""
    gold_rows, got_rows = [list(r) for r in gold_rows], [list(r) for r in got_rows]
    if len(gold_rows) != len(got_rows):
        return False, f"expected {len(gold_rows)} row(s), got {len(got_rows)}"
    if not gold_rows:
        return True, "both empty"
    width = len(got_rows[0])
    for j in range(len(gold_rows[0])):
        want = _col(gold_rows, j)
        found = False
        for k in range(width):
            have = _col(got_rows, k)
            # sorting each column on its own is enough: scaling by 100 keeps the order
            pairs = zip(want, have) if ordered else zip(sorted(want, key=_key), sorted(have, key=_key))
            if all(_close(h, w) for w, h in pairs):
                found = True
                break
        if not found:
            sample = want[:3]
            return False, f"no column in the answer matches expected column {j + 1} (e.g. {sample})"
    return True, "match"


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def run(assistant, cases, domain=None):
    """Ask every question, run its gold SQL on the same connection, compare. Returns a report dict."""
    results = []
    for c in cases:
        gold_sql = domain.render(c["gold"], assistant.schema) if domain else c["gold"]
        _, gold_rows = assistant.runner.run(gold_sql, assistant.max_rows)
        res = assistant.ask(c["question"])
        if not res.ok:
            ok, reason = False, "assistant failed: " + "; ".join(res.problems)[:200]
        else:
            ok, reason = compare(gold_rows, res.rows, c.get("ordered", False))
        results.append({"id": c.get("id", c["question"][:30]), "ok": ok, "reason": reason, "why": c.get("why", ""),
                        "sql": res.sql, "attempts": res.attempts})
    passed = sum(r["ok"] for r in results)
    return {"passed": passed, "total": len(results), "interval": wilson(passed, len(results)), "results": results}


def format_report(report):
    lines = []
    for r in report["results"]:
        lines.append(f"{'PASS' if r['ok'] else 'FAIL'}  {r['id']}: {r['reason']}")
        if not r["ok"]:
            lines.append(f"      tests: {r['why']}")
            lines.append(f"      SQL:   {r['sql'][:300]}")
    lo, hi = report["interval"]
    lines.append(f"\n{report['passed']}/{report['total']} passed (95% interval {lo:.0%}-{hi:.0%}). "
                 "A handful of questions is a smoke test, not a quality gate.")
    return "\n".join(lines)
