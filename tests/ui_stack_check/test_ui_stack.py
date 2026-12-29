#!/usr/bin/env python3
"""ui-stack-check: the library table is complete and its patterns compile; check flags renamed,
retired, outdated, loose and overlapping packages and stale code only for the versions it applies
to; skips node_modules and ui-stack-ok lines; exit codes follow --fail-on; prompt and card print
what an agent needs; --live is the only path that runs npm.

python3 tests/ui_stack_check/test_ui_stack.py   (no dependencies, no network)
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/top30-ui/skills/ui-stack-check"
sys.path.insert(0, str(SKILL / "scripts"))
import ui_stack  # noqa: E402

FAIL = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def project(tmp, name, deps, files=None, installed=None, dirs=()):
    root = Path(tmp) / name
    root.mkdir()
    (root / "package.json").write_text(json.dumps({"name": name, "dependencies": deps}))
    for pkg, version in (installed or {}).items():
        d = root / "node_modules" / pkg
        d.mkdir(parents=True)
        (d / "package.json").write_text(json.dumps({"name": pkg, "version": version}))
    for d in dirs:
        (root / d).mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


def ids(found, sev=None):
    return [f["id"] for f in found if sev is None or f["severity"] == sev]


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = ui_stack.main(list(args))
    return code, out.getvalue()


def main():
    data = ui_stack.load()
    libs = data["libraries"]
    ok(len(libs) == 13 and len({l["id"] for l in libs}) == 13, "thirteen libraries, unique ids")
    ok(re.fullmatch(r"\d{4}-\d\d-\d\d", data["checked"]) is not None, "a checked date")
    for l in libs:
        ok(re.fullmatch(r"\d+\.\d+\.\d+", l["checked_version"]) is not None, f"{l['id']}: checked version is x.y.z")
        ok(l["docs"].startswith("https://") and l["watch"] and l["a11y"], f"{l['id']}: docs, watch and a11y")
        ok(bool(l.get("pre1")) == l["checked_version"].startswith("0."), f"{l['id']}: pre1 flag matches the version")
        for r in l.get("stale", []):
            re.compile(r["pattern"])
            ok(r["severity"] in ("wrong", "check") and r["files"] in ("code", "css") and r["fix"] and r["since"],
               f"{l['id']}/{r['id']}: complete rule")
    ok(set(data["retired"]) >= {"react-beautiful-dnd", "@base-ui-components/react", "popper.js"}, "retired packages listed")

    with tempfile.TemporaryDirectory() as tmp:
        clean = project(tmp, "clean", {"@tanstack/react-table": "^9.3.0", "@base-ui/react": "^1.10.0", "sonner": "^2.0.8"},
                        {"src/T.tsx": "import { useTable, tableFeatures, createCoreRowModel } from '@tanstack/react-table'\n"
                                      "import { useLegacyTable, getCoreRowModel } from '@tanstack/react-table/legacy'\n"
                                      "import { Popover } from '@base-ui/react/popover'\n"},
                        installed={"@tanstack/react-table": "9.3.8", "@base-ui/react": "1.10.0", "sonner": "2.0.8"})
        found = ui_stack.check(clean, data)
        ok(not ids(found, "wrong") and not ids(found, "check"), f"current code on current versions is clean {ids(found)}")
        code, _ = run("check", str(clean))
        ok(code == 0, "clean project exits 0")

        v8 = project(tmp, "v8", {"@tanstack/react-table": "^8.21.0"},
                     {"src/T.tsx": "import { useReactTable, getCoreRowModel } from '@tanstack/react-table'\n"})
        found = ui_stack.check(v8, data)
        ok("tanstack-v8-hook" not in ids(found) and "behind" in ids(found), "a v8 project's v8 code isn't wrong, but it's behind")

        v9 = project(tmp, "v9", {"@tanstack/react-table": "^9.3.0"},
                     {"src/T.tsx": "import {\n  useReactTable,\n  getCoreRowModel,\n} from '@tanstack/react-table'\n"})
        found = ui_stack.check(v9, data)
        ok("tanstack-v8-hook" in ids(found, "wrong"), "v8 hooks imported from v9 are wrong, even across lines")

        base = project(tmp, "base", {"@base-ui-components/react": "1.0.0-rc.0"},
                       {"src/P.tsx": "import { Popover } from '@base-ui-components/react/popover'\n"})
        found = ui_stack.check(base, data)
        ok(ids(found, "wrong").count("retired") == 1 and "base-ui-old-import" in ids(found, "wrong"),
           "the deprecated Base UI name is flagged in package.json and in imports")
        loose_import = project(tmp, "noimportdep", {}, {"src/P.tsx": "import { Dialog } from \"@base-ui-components/react/dialog\"\n"})
        ok("base-ui-old-import" in ids(ui_stack.check(loose_import, data)), "an old Base UI import is flagged even without the dependency")

        dp = "export const D = () => <DayPicker\n  mode=\"single\"\n  fromMonth={new Date()}\n/>\n"
        dp10 = project(tmp, "dp10", {"react-day-picker": "^10.0.0"},
                       {"src/D.tsx": "import 'react-day-picker/dist/style.css'\n" + dp + "<DayPicker onDayPointerEnter={f} />\n"})
        found = ui_stack.check(dp10, data)
        where = {f["id"]: f["where"] for f in found}
        ok(where.get("daypicker-old-nav") == "src/D.tsx:2", f"removed v10 prop found on the right line ({where.get('daypicker-old-nav')})")
        ok({"daypicker-old-css", "daypicker-pointer-props"} <= set(ids(found, "wrong")), "old CSS path and pointer props flagged")
        ok("retired" in ids(found, "check"), "react-day-picker is reported as the legacy name")
        dp9 = project(tmp, "dp9", {"react-day-picker": "^9.4.0"}, {"src/D.tsx": dp})
        ok("daypicker-old-nav" not in ids(ui_stack.check(dp9, data)), "v9 projects aren't told about v10 removals")

        cm = project(tmp, "cmdk", {"cmdk": "^1.1.1"},
                     {"src/menu.css": "[cmdk-item][aria-selected] {}\n[cmdk-item][data-selected=\"true\"] {}\n",
                      "src/x.css": "[cmdk-item][data-disabled] { opacity: .5 } /* ui-stack-ok */\n"})
        found = [f for f in ui_stack.check(cm, data) if f["id"] == "cmdk-attr-presence"]
        ok([f["where"] for f in found] == ["src/menu.css:1"], f"presence selector flagged, value selector and ui-stack-ok left alone {found}")

        nf = project(tmp, "nf", {"@number-flow/react": "^0.6.2", "recharts": "^3.11.0"},
                     {"src/N.tsx": "<NumberFlow value={n} respectMotionPreference={false} />\n<LineChart accessibilityLayer={false} />\n"})
        found = ui_stack.check(nf, data)
        ok({"number-flow-motion-off", "recharts-a11y-off"} <= set(ids(found, "check")), "motion and accessibility switched off are flagged")
        ok("pre-1.0" in ids(found, "info"), "pre-1.0 package noted")
        rc2 = project(tmp, "rc2", {"recharts": "^2.15.0"}, {"src/C.tsx": "import { CategoricalChartState } from 'recharts'\n"})
        found = ui_stack.check(rc2, data)
        ok("recharts-chart-state" not in ids(found) and "behind" in ids(found), "Recharts 2 code isn't wrong on Recharts 2")
        rc3 = project(tmp, "rc3", {"recharts": "^3.2.0"}, {"src/C.tsx": "import type { CategoricalChartState } from 'recharts'\n"})
        ok("recharts-chart-state" in ids(ui_stack.check(rc3, data), "wrong"), "CategoricalChartState on Recharts 3 is wrong")

        mix = project(tmp, "mix", {"sonner": "latest", "react-hot-toast": "^2.6.0", "react-beautiful-dnd": "^13.1.1",
                                   "@dnd-kit/react": "^0.5.4", "@dnd-kit/core": "^6.3.1"},
                      {"src/K.tsx": "import { DndContext } from '@dnd-kit/core'\n",
                       "node_modules/x/bad.tsx": "import { Popover } from '@base-ui-components/react/popover'\n"})
        found = ui_stack.check(mix, data)
        ok("loose-range" in ids(found, "check"), "'latest' is a loose range")
        overl = [f["message"] for f in found if f["id"] == "overlap"]
        ok(any("toasts" in m for m in overl) and any("drag and drop" in m for m in overl), f"overlaps found {overl}")
        ok(any(f["id"] == "retired" and "react-beautiful-dnd" in f["message"] and f["severity"] == "wrong" for f in found),
           "react-beautiful-dnd is retired")
        ok("dnd-mixed-apis" in ids(found), "classic dnd kit import flagged when the new API is also installed")
        ok(not any("node_modules" in f["where"] for f in found), "node_modules isn't scanned")

        docs = project(tmp, "docs", {"@tanstack/react-table": "^9.3.0"}, installed={"@tanstack/react-table": "9.3.8"},
                       dirs=["node_modules/@tanstack/react-table/skills"])
        ok(any(f["id"] == "agent-docs" and "skills" in f["message"] for f in ui_stack.check(docs, data)), "in-package agent docs pointed out")

        code, out = run("check", str(base))
        ok(code == 1 and "[wrong] retired" in out, "wrong findings exit 1")
        code, _ = run("check", str(mix), "--fail-on", "never")
        ok(code == 0, "--fail-on never exits 0")
        code, _ = run("check", str(cm), "--fail-on", "check")
        ok(code == 1, "--fail-on check exits 1 on a check finding")
        code, out = run("check", str(v9), "--json")
        ok(code == 1 and json.loads(out)[0]["id"] == "tanstack-v8-hook", "--json lists findings worst first")
        code, _ = run("check", str(Path(tmp) / "missing"))
        ok(code == 2, "no package.json is a usage error")

        calls = []
        real = subprocess.run

        def fake(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="10.0.0\n", stderr="")
        ui_stack.subprocess.run = fake
        try:
            ui_stack.check(clean, data)
            ok(calls == [], "no npm call without --live")
            found = ui_stack.check(clean, data, live=True)
            ok(calls and calls[0][:2] == ["npm", "view"], "--live asks npm")
            ok("card-outdated" in ids(found), "a newer npm major says the card may be out of date")
        finally:
            ui_stack.subprocess.run = real

        code, out = run("prompt", str(dp10))
        ok(code == 0 and "React DayPicker" in out and "still uses react-day-picker" in out and "cmdk" not in out,
           "prompt covers only this project's libraries and names the old package")
        code, out = run("prompt")
        ok(out.count("\n- ") == 13, "prompt without a folder covers all thirteen")
    for q in ("tanstack table", "tanstack-table", "@tanstack/react-table", "react-table", "Base UI", "@base-ui-components/react"):
        code, out = run("card", *q.split())
        ok(code == 0 and "install:" in out, f"card finds {q!r}")
    code, out = run("card", "jquery")
    ok(code == 1, "unknown card exits 1")
    code, out = run("list")
    ok(len(out.strip().splitlines()) == 13, "list shows thirteen")
    skill = (SKILL / "SKILL.md").read_text()
    ok(skill.startswith("---\nname: ui-stack-check\n"), "SKILL.md names itself")
    for agent in ("ui-component-builder", "ui-component-reviewer"):
        text = (ROOT / f"plugins/top30-ui/agents/{agent}.md").read_text()
        ok("ui_stack.py" in text, f"{agent} runs ui_stack.py")
    print(f"\n{len(FAIL)} failure(s)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
