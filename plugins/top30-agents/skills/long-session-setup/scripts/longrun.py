#!/usr/bin/env python3
"""Check a repo against a ten-point setup for long, unattended Claude Code sessions, and test
its Stop hook. Standard library only; reads files, never changes the repo you point it at.

    longrun.py audit REPO [--user-settings ~/.claude/settings.json] [--json] [--fail-on error|warn|info]
    longrun.py hard-rules REPO [--json]
    longrun.py hook-test REPO [--hook .claude/hooks/on-stop.sh] [--runs 5] [--timeout 600]
    longrun.py init REPO [--write]

audit       the ten points (instructions, auto mode, deny rules, sandbox, cloud env, checks,
            Stop hook, CI + CODEOWNERS, review, project threads) and findings with file:line
hard-rules  every never/always/must line in CLAUDE.md, rules, skills and agents, with a guess
            at whether it should become a deny rule, a hook or CI check, or stay as judgment
hook-test   clones the repo's HEAD to a temp folder and runs its Stop hook as a cloud session
            would: once as is (expect 0), then with scripts/check.sh replaced by a failing stub
            (expect 2 until the retry cap, then 0). Runs your check.sh: use on your own repos.
init        lists the template files that are missing; --write copies them in (never overwrites)

Exit: 0 ok, 1 findings at --fail-on (audit) or a failed hook test, 2 bad input.
"""
import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
SEV = {"info": 0, "warn": 1, "error": 2}
POINTS = ["1 instructions", "2 auto mode", "3 deny rules", "4 sandbox", "5 cloud env", "6 checks",
          "7 stop hook", "8 CI + CODEOWNERS", "9 review", "10 project threads"]
SECRETISH = re.compile(r"(^|/)(\.env(\.[\w-]+)?|.*\.(pem|key|p12|pfx|jks|keystore)|id_(rsa|ed25519|ecdsa)|"
                       r".*credentials.*|.*secrets?\.(json|ya?ml|toml|env)|\.npmrc|\.pypirc|\.netrc|"
                       r"service[-_]account.*\.json|profiles\.yml)$", re.I)
SAFE_ENV = re.compile(r"\.(example|sample|template|dist)$", re.I)
IRREVERSIBLE_GIT = {
    "reset --hard": ["git reset --hard", "git * --hard"],
    "checkout --": ["git checkout --"],
    "clean": ["git clean"],
    "restore": ["git restore"],
    "stash drop/clear": ["git stash drop", "git stash clear"],
    "force push": ["git push --force", "git push -f", "git push * --force", "git push *"],
    "gh pr merge": ["gh pr merge", "gh api *merge"],
}
RISKY_ALLOW = re.compile(r"\b(push|merge|publish|deploy|release|rm\b|reset|clean|drop|delete|destroy|truncate|"
                         r"terraform|kubectl|helm|aws|gcloud|az\b|snow|snowsql|bq\b|docker push|npm publish|"
                         r"twine|curl|wget|ssh|scp)", re.I)
BROAD_ALLOW = re.compile(r"^Bash(\(\*\))?$|^Bash\((python3?|node|bash|sh|zsh|ruby|perl|npx|uvx|deno|bun)\s?\*\)$")
TEST_CMD = re.compile(r"(npm|pnpm|yarn|bun) (run )?test|pytest|python3? -m (pytest|unittest)|make (test|check)|"
                      r"go test|cargo test|gradlew? test|mvn (test|verify)|dbt (test|build)|scripts/check\.sh|tox|"
                      r"rspec|phpunit|dotnet test", re.I)
TEST_RUNNERS = re.compile(r"^(npm|pnpm|yarn|bun|pytest|python3?|make|go|cargo|gradle|gradlew|mvn|dbt|tox|docker|"
                          r"bash|sh|node|npx)\b", re.I)


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


def load_json(p):
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, None
    except json.JSONDecodeError as e:
        return None, f"{p.name} is not valid JSON ({e.msg} at line {e.lineno})"


def rel(root, p):
    try:
        return str(Path(p).relative_to(root))
    except ValueError:
        return str(p)


def git(root, *args):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def instruction_files(root):
    out = [root / n for n in ("CLAUDE.md", "AGENTS.md", ".claude/CLAUDE.md", "CLAUDE.local.md") if (root / n).is_file()]
    out += sorted((root / ".claude/rules").rglob("*.md")) if (root / ".claude/rules").is_dir() else []
    return out


def skill_agent_files(root):
    out = sorted((root / ".claude/skills").rglob("SKILL.md")) if (root / ".claude/skills").is_dir() else []
    out += sorted((root / ".claude/agents").glob("*.md")) if (root / ".claude/agents").is_dir() else []
    return out


def rules_of(settings, key):
    if not isinstance(settings, dict):
        return []
    v = (settings.get("permissions") or {}).get(key) or []
    return [r for r in v if isinstance(r, str)]


def strip_anchor(b):
    """Remove a leading './' or '/' (not '//' or '~'), keeping dots that belong to the name."""
    b = b.strip()
    if b.startswith("./"):
        return b[2:]
    if b.startswith("/") and not b.startswith("//"):
        return b[1:]
    return b


def rule_body(rule, tool):
    m = re.fullmatch(rf"{tool}\((.*)\)", rule.strip())
    return m.group(1) if m else None


def read_rule_covers(rules, relpath):
    """Does any Read(...) deny rule cover relpath (repo-relative)? Gitignore-ish matching."""
    name = relpath.split("/")[-1]
    for r in rules:
        body = rule_body(r, "Read")
        if body is None:
            continue
        b = body.strip()
        if b.startswith("//") or b.startswith("~"):
            continue
        anchored = b.startswith("/") or b.startswith("./")
        b = strip_anchor(b)
        if anchored:
            if fnmatch.fnmatch(relpath, b) or fnmatch.fnmatch(relpath, b.replace("**/", "")):
                return True
        else:
            if "/" not in b.rstrip("/*"):
                if fnmatch.fnmatch(name, b) or fnmatch.fnmatch(relpath, b):
                    return True
            elif fnmatch.fnmatch(relpath, b) or fnmatch.fnmatch(relpath, "*/" + b):
                return True
    return False


def bash_denied(rules, phrase_variants):
    bodies = [rule_body(r, "Bash") for r in rules]
    bodies = [b for b in bodies if b]
    for v in phrase_variants:
        for b in bodies:
            if fnmatch.fnmatch(v + " x", b) or fnmatch.fnmatch(v, b) or b.startswith(v):
                return True
    return False


def edit_denied(rules, relpath):
    for r in rules:
        body = rule_body(r, "Edit") or rule_body(r, "Write")
        if body is None:
            continue
        b = strip_anchor(body)
        if fnmatch.fnmatch(relpath, b) or fnmatch.fnmatch(relpath + "/x", b) or relpath.startswith(b.rstrip("*").rstrip("/") + "/") \
                or b.rstrip("*") == relpath:
            return True
    return False


def stop_hooks(settings):
    out = []
    for grp in ((settings or {}).get("hooks") or {}).get("Stop") or []:
        for h in (grp or {}).get("hooks") or []:
            if h.get("type", "command") == "command":
                out.append(h)
    return out


def hook_script_path(root, h):
    parts = [h.get("command", "")] + [str(a) for a in h.get("args") or []]
    for p in parts:
        for tok in re.split(r"\s+", p):
            tok = tok.strip("'\"").replace("${CLAUDE_PROJECT_DIR}", str(root)).replace("$CLAUDE_PROJECT_DIR", str(root))
            if tok.endswith((".sh", ".py", ".bash")):
                q = Path(tok)
                return q if q.is_absolute() else root / q
    return None


# ---------------------------------------------------------------- audit


def audit(root, user_settings_path):
    F = []
    status = {p: "ok" for p in POINTS}

    def add(point, sev, msg, file=None, line=None):
        F.append({"point": point, "severity": sev, "message": msg, "file": file, "line": line})
        if sev in ("warn", "error"):
            status[point] = "gap"

    proj, perr = load_json(root / ".claude/settings.json")
    local, lerr = load_json(root / ".claude/settings.local.json")
    for e in (perr, lerr):
        if e:
            add("3 deny rules", "error", e, ".claude/")
    user = None
    if user_settings_path:
        user, uerr = load_json(Path(user_settings_path).expanduser())
        if uerr:
            add("4 sandbox", "error", uerr, str(user_settings_path))
        elif user is None:
            add("4 sandbox", "info", f"{user_settings_path} not found; user-level checks skipped")

    # 1 instructions
    p = "1 instructions"
    ins = instruction_files(root)
    if not ins:
        add(p, "warn", "no CLAUDE.md or AGENTS.md: write down what Claude can't see from the code, and the "
            "exact test command")
    all_text = ""
    for f in ins:
        lines = f.read_text(encoding="utf-8", errors="replace").split("\n")
        all_text += "\n".join(lines)
        caps = [(i, m.group(0)) for i, ln in enumerate(lines, 1)
                for m in [re.search(r"\b(IMPORTANT|MUST|NEVER|ALWAYS|CRITICAL|DO NOT)\b", ln)] if m]
        if caps:
            add(p, "warn", f"{len(caps)} all-caps emphasis words ({', '.join(sorted({c for _, c in caps}))}). Newer "
                "models apply these too widely; keep the rule as a normal sentence with its reason.",
                rel(root, f), caps[0][0])
        for i, ln in enumerate(lines, 1):
            if re.search(r"\b(think (hard|harder|deeply|carefully)|ultrathink|be (very )?thorough|take your time)\b",
                         ln, re.I):
                add(p, "warn", "effort words in instructions; set the effort level instead", rel(root, f), i)
                break
        tree = [i for i, ln in enumerate(lines, 1) if re.search(r"[├└│]──|^\s*[│├└]", ln)]
        if len(tree) >= 3:
            add(p, "info", "folder tree in instructions: Claude reads the code itself and the tree goes stale",
                rel(root, f), tree[0])
        run = best = start = 0
        for i, ln in enumerate(lines, 1):
            if re.match(r"\s*\d+[.)]\s", ln):
                run += 1
                if run > best:
                    best, start = run, i - run + 1
            elif ln.strip():
                run = 0
        if best >= 6:
            add(p, "info", f"{best}-step procedure in instructions: give the goal, and move a real procedure "
                "(a release) into a skill", rel(root, f), start)
    if ins and not TEST_CMD.search(all_text):
        add(p, "warn", "no test command named in CLAUDE.md/AGENTS.md; give the exact command")

    # 2 auto mode
    p = "2 auto mode"
    for name, s in ((".claude/settings.json", proj), (".claude/settings.local.json", local)):
        if not s:
            continue
        if "autoMode" in s:
            add(p, "warn", f"autoMode in {name} is ignored (the classifier reads it only from user or managed "
                "settings); move it to ~/.claude/settings.json", name)
        for r in rules_of(s, "allow"):
            body = rule_body(r, "Bash") or ""
            if BROAD_ALLOW.match(r.strip()):
                add(p, "info", f"allow rule {r} is dropped in auto mode; delete it", name)
            elif body and RISKY_ALLOW.search(body):
                add(p, "warn", f"allow rule {r} runs matching commands without the classifier seeing them "
                    "(including forms like --force); remove it or move it to ask", name)
    if user is not None:
        am = user.get("autoMode") or {}
        if not am:
            add(p, "info", "no autoMode in user settings; run /auto-mode-setup and read the draft", user_settings_path)
        for k in ("environment", "allow", "soft_deny", "hard_deny"):
            v = am.get(k)
            if isinstance(v, list) and v and "$defaults" not in v:
                add(p, "error", f"autoMode.{k} has no \"$defaults\", so it replaces the built-in rules",
                    user_settings_path)
        for r in rules_of(user, "allow"):
            body = rule_body(r, "Bash") or ""
            if body and RISKY_ALLOW.search(body) and not BROAD_ALLOW.match(r.strip()):
                add(p, "warn", f"user allow rule {r} skips the classifier", user_settings_path)

    # 3 deny rules
    p = "3 deny rules"
    deny = rules_of(proj, "deny")
    udeny = rules_of(user, "deny") if user else []
    if not deny:
        add(p, "error", "no permissions.deny in .claude/settings.json; nothing irreversible is blocked "
            "deterministically", ".claude/settings.json")
    ignored = git(root, "ls-files", "--others", "--ignored", "--exclude-standard")
    if ignored is None:
        cand = [rel(root, x) for x in root.rglob("*") if x.is_file() and ".git" not in x.parts
                and "node_modules" not in x.parts]
    else:
        cand = [x for x in ignored.split("\n") if x]
    secrets = [x for x in cand if SECRETISH.search(x) and not SAFE_ENV.search(x)]
    uncovered = [x for x in secrets if not read_rule_covers(deny, x)]
    if uncovered:
        add(p, "error", f"ignored files that look like secrets with no Read deny rule: {', '.join(uncovered[:8])}"
            f"{' ...' if len(uncovered) > 8 else ''}. Add e.g. Read(.env) / Read(**/*.pem)", ".claude/settings.json")
    missing = [k for k, v in IRREVERSIBLE_GIT.items() if not bash_denied(deny + udeny, v)]
    if missing:
        add(p, "warn", f"no Bash deny rule for: {', '.join(missing)}. These throw away work or merge; a deny "
            "rule blocks them before auto mode is asked", ".claude/settings.json")
    pub = []
    pkg, _ = load_json(root / "package.json")
    if isinstance(pkg, dict):
        pub += [f"npm run {k}" for k in (pkg.get("scripts") or {}) if re.search(r"publish|deploy|release", k)]
    mk = root / "Makefile"
    if mk.is_file():
        pub += [f"make {t}" for t in re.findall(r"^([\w-]*(?:deploy|publish|release)[\w-]*):", mk.read_text(
            errors="replace"), re.M)]
    pub_open = [c for c in pub if not bash_denied(deny, [c])]
    if pub_open:
        add(p, "warn", f"publish/deploy commands with no deny rule: {', '.join(pub_open[:6])}", ".claude/settings.json")
    protect = [".claude/hooks", ".claude/settings.json", "scripts/check.sh"]
    protect += [d for d in ("tests/acceptance", "test/acceptance", "acceptance") if (root / d).is_dir()]
    unprot = [x for x in protect if (root / x).exists() and not edit_denied(deny, x)]
    if unprot:
        add(p, "warn", f"Claude can edit what decides 'done': {', '.join(unprot)}. Add Edit deny rules "
            "(e.g. Edit(/.claude/hooks/**), Edit(/scripts/check.sh))", ".claude/settings.json")
    if user is not None:
        home = [x for x in ("~/.ssh/**", "~/.aws/**") if not any(x.split("/")[0] in r and x.split("/")[1][:4] in r
                                                                 for r in udeny if r.startswith("Read("))]
        if home:
            add(p, "info", f"no user Read deny for {', '.join(home)}", user_settings_path)

    # 4 sandbox
    p = "4 sandbox"
    if proj and isinstance(proj.get("sandbox"), dict):
        sb = proj["sandbox"]
        if sb.get("enabled") is False or sb.get("allowUnsandboxedCommands") is True or sb.get("excludedCommands"):
            add(p, "warn", "the repo's settings loosen the sandbox (enabled false, unsandboxed retries or "
                "excludedCommands); a repo shouldn't decide that", ".claude/settings.json")
    if user is None:
        status[p] = "not checked"
    else:
        sb = user.get("sandbox") or {}
        want = [("enabled", True), ("failIfUnavailable", True), ("allowUnsandboxedCommands", False)]
        bad = [f"{k}={json.dumps(v)}" for k, v in want if sb.get(k) is not v]
        if bad:
            add(p, "warn", f"sandbox settings to set: {', '.join(bad)}", user_settings_path)
        if sb.get("autoAllowBashIfSandboxed") is True:
            add(p, "warn", "autoAllowBashIfSandboxed is true: on older versions sandboxed commands skip your rules "
                "and the classifier", user_settings_path)
        if not ((sb.get("credentials") or {}).get("envVars")):
            add(p, "info", "no sandbox.credentials.envVars: tokens exported in your shell stay readable by commands",
                user_settings_path)
        for c in sb.get("excludedCommands") or []:
            if TEST_RUNNERS.match(str(c)) or str(c).strip() in ("*", "docker *"):
                add(p, "error", f"excludedCommands has '{c}': that runs your tests (and their dependencies) with "
                    "no sandbox", user_settings_path)

    # 5 cloud env
    status["5 cloud env"] = "not checked"
    add("5 cloud env", "info", "cloud environment settings live on claude.ai, not in the repo: Limited network with "
        "only the hosts you need, setup script under ~5 min, test values as variables, real keys as network secrets")

    # 6 checks
    p = "6 checks"
    chk = root / "scripts/check.sh"
    if not chk.is_file():
        add(p, "warn", "no scripts/check.sh: one script with every check a PR must pass, for the hook and CI")
    else:
        t = chk.read_text(errors="replace")
        r = subprocess.run(["bash", "-n", str(chk)], capture_output=True, text=True)
        if r.returncode:
            add(p, "error", f"scripts/check.sh has a syntax error: {r.stderr.strip()[:200]}", "scripts/check.sh")
        if not re.search(r"set -e|exit [1-9]|exit \"?\$|\|\| *exit|exit \$\w+|\bfail", t):
            add(p, "warn", "scripts/check.sh never exits non-zero on purpose; a failing check must fail the script",
                "scripts/check.sh")
        if not TEST_CMD.search(t.replace("scripts/check.sh", "")):
            add(p, "info", "scripts/check.sh runs no recognisable test command", "scripts/check.sh")
    if not (root / ".claude/skills/verify/SKILL.md").is_file():
        add(p, "warn", "no .claude/skills/verify/SKILL.md: how to really run the project, from a fresh clone, "
            "headless, with test data")
    if not any((root / d).is_dir() for d in ("tests/acceptance", "test/acceptance", "acceptance", "e2e", "tests/e2e")):
        add(p, "info", "no acceptance or e2e test folder; write what 'done' means as tests before the first big task")

    # 7 stop hook
    p = "7 stop hook"
    hooks = stop_hooks(proj)
    if not hooks:
        add(p, "error", "no Stop hook in .claude/settings.json: nothing makes Claude run the checks before it "
            "stops", ".claude/settings.json")
    for h in hooks:
        sp = hook_script_path(root, h)
        if sp is None:
            add(p, "info", f"Stop hook runs '{h.get('command')}' (no script file to inspect)", ".claude/settings.json")
            continue
        if not sp.is_file():
            add(p, "error", f"Stop hook script {rel(root, sp)} doesn't exist", ".claude/settings.json")
            continue
        t = sp.read_text(errors="replace")
        rp = rel(root, sp)
        if not re.search(r"exit 2\b", t):
            add(p, "error", "hook never exits 2. Only exit 2 sends Claude back; exit 1 counts as a broken hook and "
                "Claude just stops", rp)
        if ">&2" not in t and "1>&2" not in t and "/dev/stderr" not in t:
            add(p, "warn", "hook writes nothing to stderr; on exit 2 stderr is what Claude reads", rp)
        if not re.search(r"tries|attempt|retry|count", t, re.I):
            add(p, "warn", "no retry cap: a check that can never pass keeps the session busy for hours", rp)
        if "CLAUDE_CODE_REMOTE" not in t:
            add(p, "info", "hook runs locally too; hooks run outside the sandbox, so local runs reach everything", rp)
        if re.search(r"check\.sh\s*>&2\s*\|\|", t) or not re.search(r"^\s*echo [^>]*$", t, re.M):
            add(p, "info", "end with a plain echo to stdout; an empty stdout plus 'no such file' on stderr can "
                "read as a missing script", rp)
        if h.get("timeout") is None:
            add(p, "info", "no timeout on the hook; the default is 600 s, after which Claude can just stop",
                ".claude/settings.json")

    # 8 CI + CODEOWNERS
    p = "8 CI + CODEOWNERS"
    wf = sorted((root / ".github/workflows").glob("*.y*ml")) if (root / ".github/workflows").is_dir() else []
    runs = [f for f in wf if "check.sh" in f.read_text(errors="replace")]
    if not wf:
        add(p, "warn", "no GitHub Actions workflows: nothing re-checks every PR the same way")
    elif not runs:
        add(p, "warn", "no workflow runs scripts/check.sh", ".github/workflows/")
    for f in wf:
        t = f.read_text(errors="replace")
        r_ = rel(root, f)
        if "pull_request_target" in t:
            add(p, "warn", "pull_request_target runs with secrets on code from the PR branch", r_)
        if re.search(r"pull_request", t) and re.search(r"secrets\.\w*(DEPLOY|PROD|AWS|SNOWFLAKE|TOKEN|KEY|PASSWORD)",
                                                      t, re.I):
            add(p, "warn", "a PR-triggered workflow reads deploy-looking secrets; move them to an environment only "
                "the default branch can use", r_)
        if f in runs:
            lines = t.split("\n")
            ci = next((i for i, ln in enumerate(lines) if "check.sh" in ln), 0)
            job_start = max((i for i in range(ci) if re.match(r"^  [\w-]+:\s*$", lines[i])), default=0)
            if any(re.match(r"^\s{4}if:", ln) for ln in lines[job_start:ci]):
                add(p, "warn", "the job that runs check.sh has an if: condition; a skipped job counts as passed", r_,
                    job_start + 1)
    co = next((root / c for c in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS") if (root / c).is_file()), None)
    if not co:
        add(p, "warn", "no CODEOWNERS: changes to the checks themselves can merge unseen")
    else:
        owned = [ln.split()[0] for ln in co.read_text(errors="replace").split("\n") if ln.strip()
                 and not ln.startswith("#")]
        need = [".claude/", ".github/", "scripts/check.sh", "REVIEW.md"]
        need += [d + "/" for d in ("tests/acceptance",) if (root / d).is_dir()]

        def owned_by(path):
            return any(o.strip("/") and (path.strip("/").startswith(o.strip("/")) or fnmatch.fnmatch(path, o.lstrip("/")))
                       or o == "*" for o in owned)
        gaps = [n for n in need if (root / n.rstrip("/")).exists() and not owned_by(n)]
        if gaps:
            add(p, "warn", f"CODEOWNERS doesn't cover {', '.join(gaps)}", rel(root, co))
    add(p, "info", "branch rules aren't in the repo: require a PR, the CI job by name, code-owner review, resolved "
        "conversations and an up-to-date branch, also for admins")

    # 9 review
    p = "9 review"
    rv = root / "REVIEW.md"
    if not rv.is_file():
        add(p, "warn", "no REVIEW.md: tell the reviewer what failure means here and cap nits")
    else:
        t = rv.read_text(errors="replace")
        if not re.search(r"nit", t, re.I) or not re.search(r"\b(\d+|three|four|five)\b[^\n]{0,40}nit|nit[^\n]{0,60}"
                                                         r"\b(\d+|three|four|five)\b", t, re.I):
            add(p, "warn", "REVIEW.md doesn't cap nits; an uncapped reviewer and an eager fixer can loop for dozens "
                "of rounds", "REVIEW.md")
        if not re.search(r"file.{0,20}line|line.{0,20}evidence|evidence", t, re.I):
            add(p, "info", "REVIEW.md doesn't ask for file:line evidence", "REVIEW.md")

    # 10 project threads
    status["10 project threads"] = "not checked"
    add("10 project threads", "info", "cloud Project threads don't load the repo's deny rules or hooks: write 'done' "
        "and 'off limits' into the project instructions, and let CI catch the rest")
    return status, F


def cmd_audit(a):
    root = Path(a.repo).resolve()
    if not root.is_dir():
        die(f"{a.repo} is not a folder")
    us = a.user_settings
    if us is None:
        d = Path("~/.claude/settings.json").expanduser()
        us = str(d) if d.is_file() else None
    status, F = audit(root, us)
    worst = max((SEV[f["severity"]] for f in F), default=-1)
    if a.json:
        print(json.dumps({"repo": str(root), "user_settings": us, "points": status, "findings": F}, indent=2))
    else:
        print(f"{root}   user settings: {us or 'not checked (pass --user-settings)'}")
        for pnt in POINTS:
            n = sum(1 for f in F if f["point"] == pnt and f["severity"] != "info")
            print(f"  {pnt:20} {status[pnt]:12}{'' if not n else f'{n} to fix'}")
        print()
        order = {"error": 0, "warn": 1, "info": 2}
        for f in sorted(F, key=lambda f: (order[f["severity"]], POINTS.index(f["point"]))):
            loc = f" [{f['file']}{':' + str(f['line']) if f['line'] else ''}]" if f["file"] else ""
            print(f"{f['severity']:5} {f['point'].split(' ', 1)[1]:16} {f['message']}{loc}")
    return 1 if worst >= SEV[a.fail_on] else 0


# ---------------------------------------------------------------- hard rules

HARD = re.compile(r"\b(never|always|must|must not|don'?t|do not|under no circumstances|forbidden|required to)\b", re.I)
DENYISH = re.compile(r"\b(push|merge|deploy|publish|release|delete|drop|truncate|rm\b|reset|force|\.env|secret|key|"
                     r"credential|token|password|prod|production)\b", re.I)
HOOKISH = re.compile(r"\b(format|lint|prettier|black|ruff|eslint|flake8|isort|gofmt|sqlfluff|type ?check|mypy|tsc|"
                     r"run (the )?tests?|tests? (pass|before)|commit message|conventional commits?|license header)\b",
                     re.I)


def cmd_hard_rules(a):
    root = Path(a.repo).resolve()
    out = []
    for f in instruction_files(root) + skill_agent_files(root):
        scope = "always loaded" if f in instruction_files(root) else (
            "only in skill " + f.parent.name if f.name == "SKILL.md" else "only in agent " + f.stem)
        in_code = False
        for i, ln in enumerate(f.read_text(errors="replace").split("\n"), 1):
            if ln.strip().startswith("```"):
                in_code = not in_code
            if in_code or not HARD.search(ln) or ln.strip().startswith(("name:", "description:")):
                continue
            kind = ("deny rule" if DENYISH.search(ln) else "hook or CI check" if HOOKISH.search(ln)
                    else "judgment: keep as a plain sentence with its reason")
            why = bool(re.search(r"\b(because|since|so that|otherwise|as it|to avoid)\b", ln, re.I))
            out.append({"file": rel(root, f), "line": i, "scope": scope, "text": ln.strip()[:160], "suggest": kind,
                        "has_reason": why})
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    if not out:
        print("no never/always/must lines found")
        return 0
    for r in out:
        print(f"{r['file']}:{r['line']}  [{r['suggest']}{'' if r['has_reason'] else '; add the why'}] "
              f"({r['scope']})\n    {r['text']}")
    print(f"\n{len(out)} lines. A rule that must never break becomes a deny rule, a hook or a CI check; keep one "
          "plain sentence in CLAUDE.md as well, since auto mode and cloud threads read it. A deny rule applies to "
          "every session, so a rule that only matters inside one skill or agent may not fit.")
    return 0


# ---------------------------------------------------------------- hook test


def run_hook(cmd, env, cwd, timeout):
    try:
        r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return "timeout", "", ""


def cmd_hook_test(a):
    root = Path(a.repo).resolve()
    if git(root, "rev-parse", "HEAD") is None:
        die(f"{a.repo} is not a git repo with a commit; the test clones HEAD")
    dirty = git(root, "status", "--porcelain") or ""
    tmp = Path(tempfile.mkdtemp(prefix="longrun-hooktest-"))
    clone = tmp / "clone"
    r = subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(root), str(clone)], capture_output=True,
                       text=True)
    if r.returncode:
        die(f"clone failed: {r.stderr.strip()}")
    proj, _ = load_json(clone / ".claude/settings.json")
    hooks = stop_hooks(proj)
    if a.hook:
        script = clone / a.hook
        cmd = ["bash", str(script)]
    elif hooks:
        h = hooks[0]
        script = hook_script_path(clone, h)
        if h.get("args"):
            cmd = [h["command"]] + [str(x).replace("${CLAUDE_PROJECT_DIR}", str(clone)) for x in h["args"]]
        else:
            cmd = ["bash", "-c", h["command"].replace("${CLAUDE_PROJECT_DIR}", str(clone))]
    else:
        shutil.rmtree(tmp, ignore_errors=True)
        die("no Stop hook in the committed .claude/settings.json and no --hook given")
    if script is not None and not script.is_file():
        shutil.rmtree(tmp, ignore_errors=True)
        die(f"hook script {rel(clone, script)} isn't in the committed tree")
    tmpdir = tmp / "tmp"
    tmpdir.mkdir()
    shared_tries = Path("/tmp/check.tries")
    had_shared = shared_tries.exists()
    env = dict(os.environ, CLAUDE_CODE_REMOTE="true", CLAUDE_PROJECT_DIR=str(clone), TMPDIR=str(tmpdir))
    results = {"clone": str(clone), "uncommitted_changes_not_tested": bool(dirty.strip())}
    print(f"testing the Stop hook from a fresh clone of HEAD ({clone})")
    if dirty.strip():
        print("  note: you have uncommitted changes; only committed files are tested")
    c0, o0, e0 = run_hook(cmd, env, clone, a.timeout)
    results["as_is"] = c0
    print(f"1. checks as committed          exit {c0}   (expect 0 if your checks pass today)")
    if c0 not in (0, "timeout"):
        print("   stderr: " + e0.strip()[-400:].replace("\n", "\n           "))
    local_env = dict(env)
    local_env.pop("CLAUDE_CODE_REMOTE")
    cl, _, _ = run_hook(cmd, local_env, clone, 60)
    results["local_skip"] = cl
    print(f"2. outside a cloud session      exit {cl}   (0 means it skips locally, where hooks run unsandboxed)")
    chk = clone / "scripts/check.sh"
    chk.parent.mkdir(parents=True, exist_ok=True)
    chk.write_text("#!/bin/bash\necho 'deliberate failure from longrun.py hook-test' >&2\nexit 1\n")
    codes, sys_msg, saw_text = [], False, False
    for _ in range(a.runs):
        c, o, e = run_hook(cmd, env, clone, a.timeout)
        codes.append(c)
        saw_text = saw_text or "deliberate failure" in e
        sys_msg = sys_msg or "systemMessage" in o
        if c == 0:
            break
    results["failing_runs"] = codes
    print(f"3. with a failing check.sh      exits {codes}   (expect 2 a few times, then 0 when it gives up)")
    ok_conv = bool(codes) and codes[0] == 2
    ok_text = saw_text
    ok_cap = 0 in codes[1:]
    print(f"   failure sends Claude back (exit 2): {'yes' if ok_conv else 'NO: exit 1 counts as a broken hook'}")
    print(f"   Claude sees what failed (stderr):   {'yes' if ok_text else 'NO: put the check output on stderr'}")
    print(f"   gives up after a few tries:         {'yes' + (' (with a systemMessage)' if sys_msg else '') if ok_cap else 'no cap within ' + str(a.runs) + ' runs'}")
    if not had_shared and shared_tries.exists():
        shared_tries.unlink()
    shutil.rmtree(tmp, ignore_errors=True)
    results.update(exit2=ok_conv, stderr=ok_text, cap=ok_cap)
    return 0 if ok_conv and ok_text else 1


# ---------------------------------------------------------------- init

INIT = [("on-stop.sh", ".claude/hooks/on-stop.sh"), ("check.sh", "scripts/check.sh"),
        ("verify.SKILL.md", ".claude/skills/verify/SKILL.md"), ("CODEOWNERS.txt", ".github/CODEOWNERS"),
        ("check.workflow.yml", ".github/workflows/check.yml"), ("REVIEW.md", "REVIEW.md"),
        ("prompt.txt", "prompt.txt")]
PRINT_ONLY = [("settings.repo.json", ".claude/settings.json (merge by hand)"),
              ("settings.user.json", "~/.claude/settings.json (merge by hand; yours, not the repo's)"),
              ("project-instructions.md", "Project settings > General (claude.ai)")]


def cmd_init(a):
    root = Path(a.repo).resolve()
    if not root.is_dir():
        die(f"{a.repo} is not a folder")
    for src, dst in INIT:
        target = root / dst
        if target.exists():
            print(f"  keep    {dst} (exists)")
            continue
        if a.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TEMPLATES / src, target)
            if dst.endswith(".sh"):
                target.chmod(0o755)
            print(f"  wrote   {dst}")
        else:
            print(f"  missing {dst}  (template: templates/{src})")
    for src, dst in PRINT_ONLY:
        print(f"  merge   templates/{src} -> {dst}")
    if not a.write:
        print("dry run: pass --write to copy the missing files. Nothing is committed; edit them, then commit.")
    else:
        print("Edit the placeholders ([...]) before you commit. Add the deny rules last: they apply at once and "
              "block edits to the hook and check.sh.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("audit")
    s.add_argument("repo")
    s.add_argument("--user-settings")
    s.add_argument("--fail-on", choices=list(SEV), default="error")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("hard-rules")
    s.add_argument("repo")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("hook-test")
    s.add_argument("repo")
    s.add_argument("--hook")
    s.add_argument("--runs", type=int, default=5)
    s.add_argument("--timeout", type=int, default=600)
    s = sub.add_parser("init")
    s.add_argument("repo")
    s.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    return {"audit": cmd_audit, "hard-rules": cmd_hard_rules, "hook-test": cmd_hook_test, "init": cmd_init}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
