#!/usr/bin/env python3
"""paper-trading-desk: set up and check a paper-only trading desk folder for Claude Code.

  desk.py init DIR      copy the desk (risk wall, backtest, paper engine, data adapters, agents,
                        CLAUDE.md, guard hook, settings with sandbox and deny rules); never overwrites
  desk.py check DIR     is the desk still safe? hook, sandbox, deny rules, limits, lock, keys, no order code
  desk.py lock DIR      YOU run this in your own terminal once risk/, engine/ and backtest/ are built:
                        protects them and records their hashes; the engine refuses to start if they change
  desk.py unlock DIR    YOU run this to change them again

Standard library only. Nothing here calls the network or places orders; the desk it writes has
no order-placing code at all.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
HOOK_CMD = 'python3 "$CLAUDE_PROJECT_DIR"/.claude/hooks/desk_guard.py'
BASE_DENY = ["Read(./.env)", "Read(./.env.*)", "Edit(./.env*)", "Write(./.env*)",
             "Edit(./risk/limits.json)", "Write(./risk/limits.json)", "Edit(./.desk/**)", "Write(./.desk/**)",
             "Edit(./.claude/settings.json)", "Write(./.claude/settings.json)",
             "Edit(./.claude/hooks/**)", "Write(./.claude/hooks/**)"]
LOCK_DENY = ["Edit(./risk/**)", "Write(./risk/**)", "Edit(./engine/**)", "Write(./engine/**)",
             "Edit(./backtest/**)", "Write(./backtest/**)"]
BASE_DENY_WRITE = ["./.desk", "./.claude", "./risk/limits.json"]
LOCK_DENY_WRITE = ["./risk", "./engine", "./backtest"]
LOCKED_DIRS = ("risk", "engine", "backtest")
ORDER_CALL = re.compile(r"\b(create_order|create_market_order|create_limit_order|submit_order|place_order)\s*\(|/v2/orders\b")
LIVE_HOST = re.compile(r"https?://api\.alpaca\.markets|api\.(binance|bybit|okx)\.com/(api|fapi|v5)/[^\s'\"]*order", re.I)
KEYLIKE = re.compile(r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{16,}")
GITIGNORE = [".env", ".env.*", "!.env.example", "data/*.csv", "reports/engine_state.json", "__pycache__/"]


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def settings_template():
    return {
        "permissions": {"deny": list(BASE_DENY)},
        "sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                    "filesystem": {"denyWrite": list(BASE_DENY_WRITE), "denyRead": ["./.env"]}},
        "hooks": {"PreToolUse": [{"matcher": "Edit|Write|MultiEdit|NotebookEdit|Read|Grep|Glob|Bash",
                                  "hooks": [{"type": "command", "command": HOOK_CMD}]}]},
    }


def cmd_init(a):
    root = Path(a.dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    for src in sorted(TEMPLATES.rglob("*")):
        if src.is_dir() or "__pycache__" in src.parts:
            continue
        rel = src.relative_to(TEMPLATES).as_posix()
        rel = ".claude/" + rel[len("claude/"):] if rel.startswith("claude/") else rel
        dst = root / rel
        if dst.exists():
            print(f"kept     {rel} (exists)")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"wrote    {rel}")
    hook = root / ".claude/hooks/desk_guard.py"
    hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    for d in ("data", "reports/scans", "reports/verify"):
        (root / d).mkdir(parents=True, exist_ok=True)
    sp = root / ".claude/settings.json"
    if sp.exists():
        print("kept     .claude/settings.json (exists): merge these in yourself:\n"
              + json.dumps(settings_template(), indent=1))
    else:
        sp.write_text(json.dumps(settings_template(), indent=1) + "\n")
        print("wrote    .claude/settings.json (sandbox on, deny rules, desk guard hook)")
    (root / ".desk").mkdir(exist_ok=True)
    marker = root / ".desk/DESK"
    if not marker.exists():
        marker.write_text(f"paper-trading desk, created {time.strftime('%Y-%m-%d')}\n")
        print("wrote    .desk/DESK (turns on the desk guard for this folder only)")
    gi = root / ".gitignore"
    lines = gi.read_text().splitlines() if gi.exists() else []
    add = [x for x in GITIGNORE if x not in lines]
    if add:
        gi.write_text("\n".join(lines + add) + "\n")
        print(f"updated  .gitignore (+{', '.join(add)})")
    print(f"\nNext: open {root} in Claude Code, fill the Markets section of CLAUDE.md, fetch candles with "
          "data/fetch_data.py yourself, then `desk.py check`. Keep live keys off this machine.")


def edit_settings(root, add, deny_write_add, remove=False):
    sp = root / ".claude/settings.json"
    s = json.loads(sp.read_text()) if sp.exists() else settings_template()
    deny = s.setdefault("permissions", {}).setdefault("deny", [])
    fs = s.setdefault("sandbox", {"enabled": True}).setdefault("filesystem", {})
    dw = fs.setdefault("denyWrite", [])
    for lst, items in ((deny, add), (dw, deny_write_add)):
        for x in items:
            if remove and x in lst:
                lst.remove(x)
            elif not remove and x not in lst:
                lst.append(x)
    sp.write_text(json.dumps(s, indent=1) + "\n")


def manifest(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in LOCKED_DIRS for p in sorted((root / d).rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def human_only(action):
    if os.environ.get("CLAUDECODE"):
        die(f"desk.py {action} must be run by you in your own terminal, not from a Claude Code session.", 3)


def desk_root(d):
    root = Path(d).resolve()
    if not (root / ".desk/DESK").exists():
        die(f"{root} isn't a desk (no .desk/DESK): run `desk.py init {d}` first")
    return root


def cmd_lock(a):
    human_only("lock")
    root = desk_root(a.dir)
    if orders := order_code(root):
        die("refusing to lock: order-placing code found in " + ", ".join(orders))
    (root / ".desk/manifest.json").write_text(json.dumps(manifest(root), indent=1) + "\n")
    (root / ".desk/LOCKED").write_text(f"locked {time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    edit_settings(root, LOCK_DENY, LOCK_DENY_WRITE)
    print(f"locked: {len(manifest(root))} files in risk/, engine/ and backtest/ recorded; Claude can no longer edit them, and the "
          "engine refuses to start if they change. Restart Claude Code so the new settings load.")


def cmd_unlock(a):
    human_only("unlock")
    root = desk_root(a.dir)
    for f in (".desk/LOCKED", ".desk/manifest.json"):
        (root / f).unlink(missing_ok=True)
    edit_settings(root, LOCK_DENY, LOCK_DENY_WRITE, remove=True)
    print("unlocked: risk/, engine/ and backtest/ can be edited again. Lock again when the change is reviewed.")


def order_code(root):
    found = []
    for d in ("risk", "engine", "backtest", "strategies", "data"):
        for p in sorted((root / d).rglob("*.py")) if (root / d).exists() else []:
            text = p.read_text(errors="ignore")
            if ORDER_CALL.search(text) or LIVE_HOST.search(text):
                found.append(p.relative_to(root).as_posix())
    return found


def cmd_check(a):
    root = desk_root(a.dir)
    errors, warns, ok = [], [], []
    sp = root / ".claude/settings.json"
    s = json.loads(sp.read_text()) if sp.exists() else {}
    hooks = json.dumps(s.get("hooks", {}))
    (ok if "desk_guard.py" in hooks else errors).append("desk guard hook registered in .claude/settings.json")
    hook = root / ".claude/hooks/desk_guard.py"
    (ok if hook.exists() and os.access(hook, os.X_OK) else errors).append(".claude/hooks/desk_guard.py exists and is executable")
    sb = s.get("sandbox", {})
    (ok if sb.get("enabled") else errors).append("sandbox enabled (OS limits on Bash and every program it starts)")
    (ok if sb.get("allowUnsandboxedCommands") is False else errors).append(
        "allowUnsandboxedCommands is false (Claude can't rerun a blocked command outside the sandbox)")
    (ok if sb.get("failIfUnavailable") is True else errors).append(
        "failIfUnavailable is true (no silent fallback to unsandboxed commands)")
    deny = s.get("permissions", {}).get("deny", [])
    missing = [d for d in BASE_DENY if d not in deny]
    (errors.append(f"deny rules missing: {', '.join(missing)}") if missing else ok.append("deny rules for keys, limits, .desk and .claude"))
    sys.path.insert(0, str(root))
    try:
        from risk import risk_wall
        lim = risk_wall.load_limits(root / "risk/limits.json")
        ok.append(f"limits within hard caps: {lim['risk_per_trade']:.2%} a trade, {lim['daily_loss_stop']:.0%} daily stop, "
                  f"{lim['max_drawdown']:.0%} drawdown halt")
    except Exception as e:  # noqa: BLE001
        errors.append(f"limits: {e}")
    if (root / ".desk/LOCKED").exists():
        want = json.loads((root / ".desk/manifest.json").read_text()) if (root / ".desk/manifest.json").exists() else {}
        have = manifest(root)
        changed = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
        (errors.append("locked, but changed since: " + ", ".join(changed)) if changed
         else ok.append(f"locked; risk/, engine/ and backtest/ match the manifest ({len(have)} files)"))
        missing = [d for d in LOCK_DENY if d not in deny]
        if missing:
            errors.append(f"locked, but deny rules missing: {', '.join(missing)}")
    else:
        warns.append("not locked: lock with `desk.py lock` in your own terminal once risk/ and engine/ are reviewed")
    if (root / "STOP.flag").exists():
        warns.append("STOP.flag present: the engine opens no new trades until you delete it")
    if orders := order_code(root):
        errors.append("order-placing code or a live trading host in: " + ", ".join(orders))
    else:
        ok.append("no order-placing code in risk/, engine/, backtest/, strategies/ or data/")
    for p in [root / ".env", *sorted(root.glob(".env.*"))]:
        if p.exists() and p.name != ".env.example":
            text = p.read_text(errors="ignore")
            if LIVE_HOST.search(text) or re.search(r"(?i)live", text):
                errors.append(f"{p.name} mentions a live endpoint or live keys: keep live keys off this machine")
            else:
                warns.append(f"{p.name} exists: data keys only, never trading keys")
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in (".py", ".json", ".md") and not {".git", "data", "reports"} & set(p.relative_to(root).parts) and p.name != ".env":
            if KEYLIKE.search(p.read_text(errors="ignore")):
                errors.append(f"{p.relative_to(root)} looks like it holds a key")
    winners = root / "reports/winners.csv"
    n = max(0, len(winners.read_text().splitlines()) - 1) if winners.exists() else 0
    ok.append(f"{n} strategy version(s) in reports/winners.csv")
    for x in ok:
        print("ok   ", x)
    for w in warns:
        print("warn ", w)
    for e in errors:
        print("error", e)
    print(f"{len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("init", cmd_init), ("check", cmd_check), ("lock", cmd_lock), ("unlock", cmd_unlock)):
        s = sub.add_parser(name)
        s.add_argument("dir")
        s.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
