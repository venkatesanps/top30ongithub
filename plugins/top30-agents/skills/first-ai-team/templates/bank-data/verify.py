#!/usr/bin/env python3
"""Deterministic checks behind the data AI team's controls. Standard library only; runs locally and in CI.

    python3 controls/verify.py audit [--quiet]                 verify every hash chain under audit/
    python3 controls/verify.py scan PATH... [--quiet]          card numbers, IDs, secrets in files
    python3 controls/verify.py scan-changes [--base REF]       same, for files changed since REF
    python3 controls/verify.py team-checks                     run the checks listed in team.json
    python3 controls/verify.py evidence CHANGE [--base REF] [--skip-checks]
                                                               build changes/CHANGE/evidence/
    python3 controls/verify.py ci [--base REF] [--change ID]   the pull-request gate

Exit 0 ok, 1 a check failed, 2 bad input.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".claude/hooks"))
try:
    import scan
except ImportError:
    scan = None
GENESIS = "0" * 64
APPROVAL = re.compile(r"^\s*Approved-by:\s*(?P<name>[^<|]+?)\s*<(?P<email>[^>\s]+)>\s*\|\s*role:\s*(?P<role>[\w-]+)"
                      r"\s*\|\s*date:\s*(?P<date>\d{4}-\d{2}-\d{2})", re.I | re.M)


def policy():
    return json.loads((ROOT / "controls/policy.json").read_text())


def team():
    try:
        return json.loads((ROOT / "team.json").read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def match_any(path, globs):
    for g in globs:
        if fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g.replace("**/", "")) or \
                (g.endswith("/**") and (path == g[:-3] or path.startswith(g[:-2]))):
            return True
    return False


# ---------- audit ----------

def record_hash(prev, rec):
    body = json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256((prev + "\n" + body).encode()).hexdigest()


def verify_chain(path):
    """(ok, records, head_hash, problem)."""
    prev, n, recs = GENESIS, 0, []
    for i, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            return False, recs, prev, f"line {i}: not JSON"
        h = rec.pop("hash", None)
        if rec.get("prev") != prev:
            return False, recs, prev, f"line {i}: prev hash doesn't match the record before it (deleted or reordered)"
        if rec.get("seq") != n:
            return False, recs, prev, f"line {i}: seq {rec.get('seq')} where {n} was expected"
        if record_hash(prev, rec) != h:
            return False, recs, prev, f"line {i}: content doesn't match its hash (edited)"
        rec["hash"] = h
        recs.append(rec)
        prev, n = h, n + 1
    return True, recs, prev, ""


def audit_files(adir=None):
    d = ROOT / (adir or policy().get("audit", {}).get("dir") or "audit")
    return sorted(d.glob("*.jsonl")) if d.is_dir() else []


def cmd_audit(a):
    files = audit_files()
    bad = 0
    for f in files:
        ok, recs, head, problem = verify_chain(f)
        if not ok:
            bad += 1
            print(f"BROKEN {f.relative_to(ROOT)}: {problem}")
        elif not a.quiet:
            print(f"ok     {f.relative_to(ROOT)}: {len(recs)} records, head {head[:16]}")
    print(f"{len(files) - bad}/{len(files)} audit chains verify" if files else "no audit files yet")
    return 1 if bad else 0


# ---------- scanning ----------

def scan_paths(paths):
    if scan is None:
        print("error: .claude/hooks/scan.py is missing", file=sys.stderr)
        sys.exit(2)
    pol = policy().get("scan", {})
    found = {}
    for p in paths:
        rp = Path(p)
        relp = rp.resolve().relative_to(ROOT).as_posix() if rp.resolve().is_relative_to(ROOT) else str(p)
        if match_any(relp, pol.get("allow_paths", [])) or relp.startswith("audit/") or "/evidence/" in relp:
            continue
        text = scan.read_text(rp)
        if text:
            hits = scan.find(text, pol.get("allow_values", []))
            if hits:
                found[relp] = hits
    return found


def changed_files(base):
    names = set()
    if base:
        names |= set(git("diff", "--name-only", "--diff-filter=d", base).splitlines())
    names |= set(git("diff", "--name-only", "--diff-filter=d", "HEAD").splitlines())
    names |= set(git("ls-files", "--others", "--exclude-standard").splitlines())
    return sorted(n for n in names if n and (ROOT / n).is_file())


def default_base():
    for ref in ("origin/main", "origin/master", "main", "master"):
        mb = git("merge-base", "HEAD", ref)
        if mb:
            return mb
    return ""


def report_scan(found, quiet=False):
    for f, hits in found.items():
        for h in hits:
            print(f"FOUND  {f}:{h['line']}: {h['type']} ({h['sample']})")
    if not found and not quiet:
        print("no card numbers, national IDs or secrets found")
    return 1 if found else 0


def cmd_scan(a):
    return report_scan(scan_paths(a.paths), a.quiet)


def cmd_scan_changes(a):
    base = a.base or default_base()
    files = changed_files(base)
    found = scan_paths([ROOT / f for f in files])
    if not a.quiet:
        print(f"scanned {len(files)} changed files since {base[:12] or 'HEAD'}")
    return report_scan(found, a.quiet)


# ---------- team checks ----------

def cmd_team_checks(a):
    checks = team().get("checks") or []
    if not checks:
        print("warn   no team checks configured (team.json \"checks\"); parity and unit tests aren't gating yet")
        return 0
    fail = 0
    for c in checks:
        try:
            r = subprocess.run(["bash", "-c", c["run"]], cwd=ROOT, capture_output=True, text=True,
                               timeout=int(team().get("check_timeout_seconds", 900)))
            ok, out = r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-15:]
        except subprocess.TimeoutExpired:
            ok, out = False, ["timed out"]
        print(f"{'ok  ' if ok else 'FAIL'}   {c.get('name', c['run'])}")
        if not ok:
            fail = 1
            print("\n".join("       " + x for x in out))
    return fail


# ---------- evidence ----------

def parse_approvals(text):
    return [m.groupdict() for m in APPROVAL.finditer(text)]


def check_approvals(text, makers, pol):
    """(ok, notes, approvals)."""
    cfg = pol.get("approvals", {})
    apps = parse_approvals(text)
    notes = []
    if cfg.get("maker_cannot_approve", True):
        for ap in apps:
            if ap["email"].lower() in makers:
                notes.append(f"{ap['email']} ran agent sessions for this change and can't also approve it")
        apps_ok = [ap for ap in apps if ap["email"].lower() not in makers]
    else:
        apps_ok = apps
    used = set()
    for role in cfg.get("required_roles", []):
        hit = next((ap for ap in apps_ok if ap["role"].lower() == role.lower() and ap["email"].lower() not in used), None)
        if hit:
            used.add(hit["email"].lower())
        else:
            notes.append(f"no approval from a distinct person with role '{role}'")
    if not apps:
        notes.append("no 'Approved-by: Name <email> | role: <role> | date: YYYY-MM-DD' lines")
    return not notes, notes, apps


def change_type(cdir):
    plan = cdir / "plan.md"
    if plan.is_file():
        m = re.search(r"(?im)^\s*Type:\s*(\w+)", plan.read_text())
        if m:
            return m.group(1).lower()
    return "pipeline"


def cmd_evidence(a):
    pol = policy()
    cid = a.change
    if not re.search(pol.get("change_id_pattern", ".+"), cid):
        print(f"error: '{cid}' doesn't match change_id_pattern in controls/policy.json", file=sys.stderr)
        return 2
    cdir = ROOT / "changes" / cid
    if not cdir.is_dir():
        print(f"error: changes/{cid}/ doesn't exist", file=sys.stderr)
        return 2
    ctype = change_type(cdir)
    required = pol.get("evidence", {}).get("types", {}).get(ctype)
    if required is None:
        print(f"error: plan.md says Type: {ctype}, which controls/policy.json evidence.types doesn't define",
              file=sys.stderr)
        return 2
    edir = cdir / "evidence"
    if edir.exists():
        shutil.rmtree(edir)
    (edir / "audit").mkdir(parents=True)
    missing = []

    # audit trail for this change
    sessions, makers, agents, models, policies = [], set(), set(), set(), set()
    calls = blocks = exposures = 0
    for f in audit_files():
        ok, recs, head, problem = verify_chain(f)
        mine = [r for r in recs if r.get("change") == cid]
        if not mine and ok:
            continue
        if not ok and not any(r.get("change") == cid for r in recs):
            continue
        shutil.copy2(f, edir / "audit" / f.name)
        sessions.append({"file": f"audit/{f.name}", "records": len(recs), "head_hash": head, "verified": ok,
                         "problem": problem})
        if not ok:
            missing.append(f"audit chain {f.name} is broken: {problem}")
        for r in recs:
            if r.get("event") == "SessionStart":
                ex = r.get("extra", {})
                models.add(ex.get("model") or "unreported")
                policies.add(ex.get("policy_sha256", "")[:16])
        for r in mine:
            if r.get("event") in ("PreToolUse", "PostToolUse") and r.get("user"):
                makers.add(r["user"].lower())
            if r.get("agent"):
                agents.add(r["agent"])
            calls += r.get("event") == "PreToolUse" and r.get("decision") == "allow"
            blocks += r.get("decision") == "block"
            exposures += r.get("decision") == "data-exposure"
    if not sessions:
        missing.append("no audit records carry this change ID; was the work done through ./run.sh --change?")

    # required artifacts
    artifacts, approvals = [], []
    for item in required:
        p = cdir / item["file"]
        entry = {"file": f"changes/{cid}/{item['file']}", "title": item.get("title", item["file"])}
        if not p.is_file():
            entry.update(ok=False, note="missing")
        else:
            text = p.read_text(errors="replace")
            entry["sha256"] = sha256(p)
            entry["ok"], entry["note"] = True, ""
            if item.get("must_match") and not re.search(item["must_match"], text):
                entry.update(ok=False, note=f"doesn't contain {item['must_match']}")
            if item.get("approvals"):
                ok, notes, approvals = check_approvals(text, makers, pol)
                if not ok:
                    entry.update(ok=False, note="; ".join(notes))
        if not entry["ok"]:
            missing.append(f"{entry['title']}: {entry['note']}")
        artifacts.append(entry)

    # changed files, scan, checks
    base = a.base or default_base()
    files = [f for f in changed_files(base) if not f.startswith(f"changes/{cid}/evidence/") and not f.startswith("audit/")
             and not f.startswith(".team/")]
    found = scan_paths([ROOT / f for f in files])
    if found:
        missing.append(f"sensitive data found in {len(found)} changed file(s): {', '.join(sorted(found))}")
    checks = {"ran": False, "passed": None}
    if not a.skip_checks and (ROOT / "controls/checks.sh").is_file():
        r = subprocess.run(["bash", "controls/checks.sh"], cwd=ROOT, capture_output=True, text=True,
                           env=dict(os.environ, TEAM_CHANGE_ID=cid))
        checks = {"ran": True, "passed": r.returncode == 0, "output_tail": (r.stdout + r.stderr).strip()[-2000:]}
        if r.returncode:
            missing.append("controls/checks.sh fails")
    team_checks = bool(team().get("checks"))
    if ctype == "pipeline" and not team_checks:
        missing.append("team.json lists no checks (parity and unit tests), so nothing gated the code")

    manifest = {
        "change": cid, "type": ctype, "status": "COMPLETE" if not missing else "INCOMPLETE", "missing": missing,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generated_by": git("config", "user.email") or os.environ.get("USER", "unknown"),
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "base": base},
        "policy_sha256": sha256(ROOT / "controls/policy.json"),
        "initiative": team().get("initiative", ""),
        "artifacts": artifacts, "approvals": approvals,
        "changed_files": [{"file": f, "sha256": sha256(ROOT / f)} for f in files],
        "audit": {"sessions": sessions, "tool_calls_allowed": calls, "blocked": blocks, "data_exposure_events": exposures,
                  "agents": sorted(agents), "makers": sorted(makers), "models": sorted(models),
                  "policy_versions": sorted(policies)},
        "scan": {"files": len(files), "findings": {f: [h["type"] for h in hs] for f, hs in found.items()}},
        "checks": checks, "team_checks_configured": team_checks,
    }
    (edir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    lines = [f"# Evidence: {cid} ({ctype})", "", f"Status: **{manifest['status']}**  ",
             f"Generated {manifest['generated_at']} by {manifest['generated_by']} at {manifest['git']['head'][:12]}.", "",
             "| Item | OK | Note |", "|---|---|---|"]
    lines += [f"| {x['title']} | {'yes' if x['ok'] else 'NO'} | {x['note']} |" for x in artifacts]
    lines += ["", f"Audit: {len(sessions)} session(s), {calls} tool calls allowed, {blocks} blocked, "
                  f"{exposures} data-exposure events. Agents: {', '.join(sorted(agents)) or 'none recorded'}. "
                  f"Makers: {', '.join(sorted(makers)) or 'none'}. Models: {', '.join(sorted(models)) or 'unreported'}.",
              "", "Audit chain heads (record these in the change ticket so later edits are detectable):", ""]
    lines += [f"- `{s['file']}` {s['head_hash']}" for s in sessions]
    if missing:
        lines += ["", "## Missing", ""] + [f"- {m}" for m in missing]
    (edir / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if not missing else 1


# ---------- CI gate ----------

def find_change(pol, hint):
    for tok in re.split(r"[/_\s:]+", hint or ""):
        for cand in {tok, tok.upper()}:
            if cand and re.search(pol.get("change_id_pattern", r"^$"), cand):
                return cand
    return ""


def cmd_ci(a):
    pol = policy()
    fails = []
    hint = a.change or os.environ.get("TEAM_CHANGE_ID") or os.environ.get("GITHUB_HEAD_REF") or \
        git("rev-parse", "--abbrev-ref", "HEAD")
    cid = a.change or find_change(pol, hint) or find_change(pol, os.environ.get("PR_TITLE", ""))
    base = a.base or default_base()
    files = changed_files(base)
    restricted = [f for f in files if match_any(f, pol.get("restricted_write", []))
                  and not f.startswith("changes/") and not f.startswith("audit/")]
    if restricted:
        print("note   controlled files changed (CODEOWNERS approval required): " + ", ".join(restricted))
    found = scan_paths([ROOT / f for f in files])
    if found:
        report_scan(found)
        fails.append("sensitive data in changed files")
    touches_code = [f for f in files if not f.startswith(("changes/", "docs/", "memory/", "audit/"))
                    and f not in restricted]
    if not cid:
        if touches_code:
            fails.append(f"no change ID in the branch name or PR title ('{hint}'); name the branch ai/<CHANGE-ID>-...")
        else:
            print("ok     no code changed and no change ID; nothing more to check")
    else:
        mf = ROOT / "changes" / cid / "evidence" / "manifest.json"
        if not mf.is_file():
            fails.append(f"changes/{cid}/evidence/manifest.json missing; run python3 controls/verify.py evidence {cid}")
        else:
            m = json.loads(mf.read_text())
            if m.get("status") != "COMPLETE":
                fails.append(f"evidence is {m.get('status')}: " + "; ".join(m.get("missing", [])))
            for art in m.get("artifacts", []):
                p = ROOT / art["file"]
                if art.get("sha256") and (not p.is_file() or sha256(p) != art["sha256"]):
                    fails.append(f"{art['file']} changed after the evidence was built")
            listed = {x["file"]: x["sha256"] for x in m.get("changed_files", [])}
            for f in files:
                if f.startswith((f"changes/{cid}/evidence/", "audit/", ".team/")) or f in \
                        {x["file"] for x in m.get("artifacts", [])}:
                    continue
                if f not in listed:
                    fails.append(f"{f} changed but isn't in the evidence; rebuild it")
                elif sha256(ROOT / f) != listed[f]:
                    fails.append(f"{f} changed after the evidence was built; rebuild it")
            for s in m.get("audit", {}).get("sessions", []):
                p = ROOT / "changes" / cid / "evidence" / s["file"]
                ok, _, head, problem = verify_chain(p) if p.is_file() else (False, [], "", "missing")
                if not ok or head != s["head_hash"]:
                    fails.append(f"evidence audit copy {s['file']} doesn't verify: {problem or 'head hash differs'}")
            print(f"ok     evidence for {cid} read: {m.get('status')}, {len(m.get('artifacts', []))} artifacts")
    for f in fails:
        print(f"FAIL   {f}")
    print("CI gate " + ("failed" if fails else "passed"))
    return 1 if fails else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("audit")
    s.add_argument("--quiet", action="store_true")
    s = sub.add_parser("scan")
    s.add_argument("paths", nargs="+")
    s.add_argument("--quiet", action="store_true")
    s = sub.add_parser("scan-changes")
    s.add_argument("--base", default="")
    s.add_argument("--quiet", action="store_true")
    sub.add_parser("team-checks")
    s = sub.add_parser("evidence")
    s.add_argument("change")
    s.add_argument("--base", default="")
    s.add_argument("--skip-checks", action="store_true")
    s = sub.add_parser("ci")
    s.add_argument("--base", default="")
    s.add_argument("--change", default="")
    a = p.parse_args(argv)
    return {"audit": cmd_audit, "scan": cmd_scan, "scan-changes": cmd_scan_changes, "team-checks": cmd_team_checks,
            "evidence": cmd_evidence, "ci": cmd_ci}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
