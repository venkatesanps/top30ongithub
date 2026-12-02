"""Score the assistant on questions with known-good SQL ("gold").

For each case the assistant answers the question; the gold SQL runs on the same read-only
connection; the two results are compared. Column names and extra columns don't matter: every
gold column must appear in the answer with the same values (numbers within 1e-6 relative, and a
rate may also come back multiplied by 100). Order matters only for cases marked "ordered".

Each case also carries a "naive" query, the plausible wrong reading (refunds counted as sales,
approval rate from settled rows). The tests check that naive and gold differ on the demo data,
so a pass shows the business definitions were followed, not luck.
"""
import math
from numbers import Number


def _num(v):
    return isinstance(v, Number) and not isinstance(v, bool)


def _close(a, b):
    if _num(a) and _num(b):
        a, b = float(a), float(b)
        return any(math.isclose(a, x, rel_tol=1e-6, abs_tol=1e-6) for x in (b, b * 100))
    if a is None or b is None:
        return a is None and b is None
    return str(a).strip().lower() == str(b).strip().lower()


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
            if all(_close(b, a) for a, b in pairs):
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
