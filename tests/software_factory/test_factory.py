#!/usr/bin/env python3
"""software-factory: each script is tested on the inputs that broke the workbook's versions.

risk.py: an empty change, a test moved out of tests/ and weakened, agent rules, CI, dependencies,
a submodule pointer, a file mode, a small image and docs/authors.md. prove.sh: logs stay out of
the repo, red from an import error is refused, a passing or still-failing test is refused.
loop.py: the same failure with a different run time is the same problem. new.sh: starts from
origin/main when local main is stale, refuses duplicate and unsafe names, never copies .env.
score.py: the cost-per-merged-change arithmetic.

python3 tests/software_factory/test_factory.py   (needs git; no network)
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/top30-agents/skills/software-factory"
S = SKILL / "scripts"
sys.path.insert(0, str(S))
import loop  # noqa: E402
import risk  # noqa: E402
import score  # noqa: E402

FAIL = []
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@example.com", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           PYTHONDONTWRITEBYTECODE="1")
for k in ("PROVE_ONE", "PROVE_ALL", "PROVE_BASE", "PROVE_OUT", "PROVE_ALLOW_ERROR", "FACTORY_BASE"):
    ENV.pop(k, None)


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def sh(cmd, cwd, env=None, check=True):
    p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True,
                       env=env or ENV)
    if check and p.returncode:
        raise RuntimeError(f"{cmd} failed: {p.stdout}{p.stderr}")
    return p


def write(repo, path, text):
    p = Path(repo) / path
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        p.write_bytes(text)
    else:
        p.write_text(text)


def commit(repo, msg="c"):
    sh(["git", "add", "-A"], repo)
    sh(["git", "commit", "-qm", msg, "--allow-empty"], repo)


SHOP = {
    "shop/__init__.py": "",
    "shop/cart.py": "def total(prices):\n    return sum(prices) + 1\n",
    "tests/__init__.py": "",
    "tests/test_one.py": "import unittest\n\n\nclass T(unittest.TestCase):\n"
                         "    def test_ok(self):\n        self.assertEqual(2 + 2, 4)\n",
    "README.md": "# shop\n",
    "docs/guide.md": "hello\n",
}


def make_repo(tmp, name="repo", files=SHOP):
    repo = Path(tmp) / name
    repo.mkdir()
    sh(["git", "init", "-q", "-b", "main"], repo)
    for p, t in files.items():
        write(repo, p, t)
    commit(repo, "init")
    return repo


def branch(repo, name="job"):
    sh(["git", "checkout", "-q", "-b", name], repo)


def judge(repo, *args):
    cwd = os.getcwd()
    os.chdir(repo)
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = risk.main(["--base", "main", *args])
        return code, buf.getvalue()
    finally:
        os.chdir(cwd)


def test_risk(tmp):
    def fresh(n):
        repo = make_repo(tmp, f"risk{n}")
        branch(repo)
        return repo

    repo = fresh(1)
    code, out = judge(repo)
    ok(out.startswith("high: empty change"), f"empty diff is high, not low ({out.splitlines()[0]})")

    repo = fresh(2)
    write(repo, "docs/authors.md", "Ana\n")
    commit(repo)
    ok(judge(repo)[1].startswith("low:"), "docs/authors.md is low (auth matched as a whole word only)")

    repo = fresh(3)
    write(repo, "README.md", "# shop\nmore\n")
    commit(repo)
    ok(judge(repo)[1].startswith("low:"), "README change is low by default")
    ok(judge(repo, "--low-path", "guide/**")[1].startswith("medium:"), "--low-path keeps README out of low")

    repo = fresh(4)
    write(repo, "shop/cart.py", "def total(prices):\n    return sum(prices)\n")
    commit(repo)
    ok(judge(repo)[1].startswith("medium:"), "ordinary code is medium")

    repo = fresh(5)
    sh(["git", "mv", "tests/test_one.py", "shop/test_one.py"], repo)
    write(repo, "shop/test_one.py", "import unittest\n\n\nclass T(unittest.TestCase):\n"
                                    "    def test_ok(self):\n        self.assertTrue(True)\n")
    commit(repo)
    code, out = judge(repo)
    ok(out.startswith("high:"), "test moved out of tests/ and weakened is high")
    ok("tests/test_one.py: test lines removed" in out, "the move shows as removed test lines")
    ok("test weakened: self.assertTrue(True)" in out, "assertTrue(True) is named")

    repo = fresh(6)
    write(repo, "tests/test_one.py", SHOP["tests/test_one.py"].replace(
        "    def test_ok", "    @unittest.skip('later')\n    def test_ok"))
    commit(repo)
    ok("test weakened" in judge(repo)[1], "an added skip is a weakened test")

    for n, (path, text) in enumerate([("AGENTS.md", "rules\n"), (".claude/settings.json", "{}\n"),
                                      ("requirements.txt", "requests\n"), ("package.json", "{}\n"),
                                      ("tests/conftest.py", "x = 1\n"), ("factory/risk.py", "x = 1\n"),
                                      ("app/auth/login.py", "x = 1\n"),
                                      ("db/migrations/0002.sql", "select 1;\n")]):
        repo = fresh(10 + n)
        write(repo, path, text)
        commit(repo)
        ok(judge(repo)[1].startswith("high:"), f"{path} is high")

    repo = fresh(30)
    write(repo, "docs/logo.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + bytes(40))
    commit(repo)
    out = judge(repo)[1]
    ok(out.startswith("medium:") and "binary" in out, f"a small image is medium, not 'too big' ({out.splitlines()[0]})")

    repo = fresh(31)
    write(repo, "shop/big.py", "".join(f"x{i} = {i}\n" for i in range(401)))
    commit(repo)
    ok(judge(repo)[1].startswith("high: too big"), "over 400 lines is high")

    repo = fresh(32)
    sha = sh(["git", "rev-parse", "HEAD"], repo).stdout.strip()
    sh(["git", "update-index", "--add", "--cacheinfo", f"160000,{sha},vendor/lib"], repo)
    sh(["git", "commit", "-qm", "submodule"], repo)
    ok("submodule pointer" in judge(repo)[1], "a submodule pointer change is high")

    repo = fresh(33)
    os.chmod(repo / "shop/cart.py", 0o755)
    commit(repo)
    out = judge(repo)[1]
    ok(out.startswith("high:") and "file mode changed" in out, "a mode-only change is high")

    repo = fresh(34)
    write(repo, "shop/cart.py", "def total(p):\n    return 0\n")
    commit(repo)
    ok(judge(repo, "--high", "shop/**")[1].startswith("high:"), "--high marks repo-specific paths")
    code, out = judge(repo, "--json")
    data = json.loads(out)
    ok(data["level"] == "medium" and data["files"] == 1, "--json gives level and counts")
    cwd = os.getcwd()
    os.chdir(repo)
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = risk.main(["--base", "no-such-branch"])
    finally:
        os.chdir(cwd)
    ok(code == 2 and buf.getvalue().startswith("high: could not read"), "an unreadable diff fails closed")


def prove(repo, test, **env):
    e = dict(ENV, **env)
    return sh(["bash", str(S / "prove.sh"), test], repo, env=e, check=False)


NEW_TEST = ("import unittest\nfrom shop.cart import total\n\n\nclass T(unittest.TestCase):\n"
            "    def test_total(self):\n        self.assertEqual(total([2, 3]), 5)\n")


def test_prove(tmp):
    repo = make_repo(tmp, "prove1")
    branch(repo)
    write(repo, "tests/test_cart.py", NEW_TEST)
    write(repo, "shop/cart.py", "def total(prices):\n    return sum(prices)\n")
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 0 and "PROVED" in p.stdout, "red before, green after: PROVED")
    status = sh(["git", "status", "--porcelain", "--ignored"], repo).stdout
    ok(status.strip() == "", f"no logs or caches left in the repo ({status.strip()[:80]})")
    logs = p.stdout.split("logs: ")[-1].strip()
    ok(all((Path(logs) / f).is_file() for f in ("before.log", "after.log", "all.log")), "logs in the temp folder")
    worktrees = sh(["git", "worktree", "list"], repo).stdout.strip().splitlines()
    ok(len(worktrees) == 1, "the old-code worktree is removed")

    repo = make_repo(tmp, "prove2")
    branch(repo)
    write(repo, "tests/test_cart.py", NEW_TEST.replace("[2, 3]), 5", "[2, 3]), 6"))
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 1 and "passes without your change" in p.stdout, "a test that already passes is refused")

    repo = make_repo(tmp, "prove3")
    branch(repo)
    write(repo, "tests/test_cart.py", NEW_TEST.replace("import total", "import total, discount")
          + "\n    def test_discount(self):\n        self.assertEqual(discount(10), 9)\n")
    write(repo, "shop/cart.py", "def total(prices):\n    return sum(prices)\n\n\ndef discount(x):\n    return x - 1\n")
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 1 and "red came from an error" in p.stdout and "ImportError" in p.stdout,
       "red from an import error is refused and named")
    p = prove(repo, "tests/test_cart.py", PROVE_ALLOW_ERROR="1")
    ok(p.returncode == 0 and "PROVED" in p.stdout, "PROVE_ALLOW_ERROR=1 accepts it after reading the log")

    repo = make_repo(tmp, "prove4")
    branch(repo)
    write(repo, "tests/test_cart.py", NEW_TEST)
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 1 and "still fails" in p.stdout, "a test still failing with the change is refused")

    repo = make_repo(tmp, "prove5")
    branch(repo)
    write(repo, "tests/test_cart.py", NEW_TEST)
    write(repo, "shop/cart.py", "def total(prices):\n    return sum(prices)\n")
    write(repo, "tests/test_one.py", SHOP["tests/test_one.py"] + "\n    def test_old(self):\n"
                                     "        from shop.cart import total\n        self.assertEqual(total([1]), 2)\n")
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 1 and "broke another test" in p.stdout, "breaking another test is refused")

    repo = make_repo(tmp, "prove6")
    branch(repo)
    write(repo, "tests/test_cart.py", "import unittest\n")
    commit(repo)
    p = prove(repo, "tests/test_cart.py")
    ok(p.returncode == 1 and "no tests ran" in p.stdout, "a file with no tests is refused")

    p = prove(repo, "tests/missing.py")
    ok(p.returncode == 2, "a missing test file is a usage error")


def test_new(tmp):
    origin = Path(tmp) / "origin.git"
    sh(["git", "init", "-q", "--bare", "-b", "main", str(origin)], tmp)
    seed = make_repo(tmp, "seed")
    sh(["git", "remote", "add", "origin", str(origin)], seed)
    sh(["git", "push", "-q", "origin", "main"], seed)
    sh(["git", "clone", "-q", str(origin), "work"], tmp)
    work = Path(tmp) / "work"
    write(seed, "shop/cart.py", "def total(prices):\n    return sum(prices)\n")
    commit(seed, "newer")
    sh(["git", "push", "-q", "origin", "main"], seed)
    newest = sh(["git", "rev-parse", "HEAD"], seed).stdout.strip()
    write(work, ".env", "LIVE_KEY=real\n")
    write(work, ".env.test", "LIVE_KEY=test\n")
    write(work, ".git/info/exclude", ".env\n.env.test\n")

    p = sh(["bash", str(S / "new.sh"), "fix-total"], work, check=False)
    ok(p.returncode == 0 and "station ready" in p.stdout, "new.sh makes a station")
    job = Path(tmp) / "fix-total"
    started = sh(["git", "rev-parse", "HEAD"], job).stdout.strip()
    ok(started == newest, "it starts from origin/main, not the stale local main")
    ok((job / ".env.test").is_file() and not (job / ".env").exists(), ".env.test copied, .env never")
    ok("not copied: .env" in p.stdout, "it says .env was left behind")
    upstream = sh(["git", "rev-parse", "--abbrev-ref", "fix-total@{upstream}"], job, check=False)
    ok(upstream.returncode != 0, "the job branch doesn't track main, so a bare push can't hit main")

    p = sh(["bash", str(S / "new.sh"), "fix-total"], work, check=False)
    ok(p.returncode == 1 and "already exists" in p.stderr, "a duplicate name fails with how to fix it")
    for bad in ("../escape", "a/b", "x..y", "-rf"):
        p = sh(["bash", str(S / "new.sh"), bad], work, check=False)
        ok(p.returncode == 2, f"unsafe name {bad!r} is refused")

    local = make_repo(tmp, "local-only")
    p = sh(["bash", str(S / "new.sh"), "job1"], local, check=False)
    ok(p.returncode == 0 and "local main, which may be behind" in p.stderr, "no origin: warns, uses local main")


def test_loop(tmp):
    a = ("F\n======\nFAIL: test_total (tests.test_cart.T.test_total)\n------\nTraceback:\n"
         '  File "/tmp/prove-old.ab12/tests/test_cart.py", line 7, in test_total\n'
         "AssertionError: 6 != 5\n------\nRan 1 test in 0.003s\n\nFAILED (failures=1)\n"
         "REFUSED: the test still fails with your change (see after.log)\nlogs: /tmp/prove.X1\n")
    b = a.replace("0.003s", "0.011s").replace("ab12", "zz99").replace("prove.X1", "prove.Q7").replace("line 7", "line 9")
    ok(a != b and loop.failure_key(a) == loop.failure_key(b), "same failure, different time and paths: same key")
    c = a.replace("test_total (tests.test_cart.T.test_total)", "test_tax (tests.test_cart.T.test_tax)")
    ok(loop.failure_key(a) != loop.failure_key(c), "a different failing test: a different key")
    old_a = "FAIL: test_a (tests.test_cart.T)\nAssertionError: x\n"
    old_b = "FAIL: test_b (tests.test_cart.T)\nAssertionError: x\n"
    ok(loop.failure_key(old_a) != loop.failure_key(old_b), "Python 3.10-style ids keep the test name")
    ok("tests.test_cart.T.test_a" in loop.failure_key(old_a), "old and new unittest ids read the same way")
    py = "FAILED tests/test_cart.py::test_total - assert 6 == 5\n1 failed in 0.02s\n"
    ok("tests/test_cart.py::test_total" in loop.failure_key(py), "pytest test ids are read")

    outputs = iter([a, b, a])
    n, verdict, _ = loop.run(lambda notes: None, lambda: (False, next(outputs)), rounds=3, say=lambda s: None)
    ok(n == 2 and verdict.startswith("stuck: same problem as round 1"), f"repeat with new timings stops at round 2 ({verdict})")
    outputs = iter([a, c, a.replace("AssertionError", "TypeError")])
    n, verdict, _ = loop.run(lambda notes: None, lambda: (False, next(outputs)), rounds=3, say=lambda s: None)
    ok(n == 3 and verdict == "stop: out of rounds", "different problems run to the round limit")
    seen_notes = []
    results = iter([(False, a), (True, "PROVED")])
    n, verdict, _ = loop.run(seen_notes.append, lambda: next(results), rounds=3, say=lambda s: None)
    ok(n == 2 and verdict == "ready for a person", "proved on round 2: ready")
    ok(seen_notes[0] == "" and "AssertionError" in seen_notes[1], "the failure goes back to the builder")
    reviews = iter([(False, "naming is unclear"), (True, "")])
    n, verdict, _ = loop.run(lambda n: None, lambda: (True, "PROVED"), lambda: next(reviews), rounds=3, say=lambda s: None)
    ok(n == 2 and verdict == "ready for a person", "a failed review sends notes back, then passes")

    work = Path(tmp) / "loopcli"
    work.mkdir()
    prove = "python3 -c \"import time,sys; print('FAIL: test_x (t.T.test_x)'); print('AssertionError: no'); print('Ran 1 test in %.4fs' % time.time()); sys.exit(1)\""
    p = sh([sys.executable, str(S / "loop.py"), "run", "--build", "cat \"$FACTORY_NOTES\" >> seen.txt", "--prove", prove,
            "--rounds", "3"], work, check=False)
    ok(p.returncode == 1 and "stuck: same problem as round 1" in p.stdout, "CLI: real run with changing times stops")
    ok("AssertionError" in (work / "seen.txt").read_text(), "CLI: $FACTORY_NOTES carries the last failure")
    (work / "f.log").write_text(a)
    p = sh([sys.executable, str(S / "loop.py"), "key", "f.log"], work)
    ok("tests.test_cart.T.test_total" in p.stdout, "CLI: key shows what it compares")


def test_score(tmp):
    def log(name, ai_total, merged, thrown):
        n = merged + thrown
        path = Path(tmp) / name
        lines = ["date,job,outcome,ai_cost,human_minutes"]
        for i in range(n):
            lines.append(f"2027-01-{4 + i % 5:02d},job{i},{'merged' if i < merged else 'thrown'},"
                         f"{ai_total / n:.10f},{450 / n:.10f}")
        path.write_text("\n".join(lines) + "\n")
        return path

    a = score.score(score.load(log("a.csv", 180, 27, 3)), 60)
    b = score.score(score.load(log("b.csv", 60, 10, 0)), 60)
    ok(a["cost_per_kept"] == 23.33, f"($180 + $450) / 27 = $23.33 ({a['cost_per_kept']})")
    ok(b["cost_per_kept"] == 51.00, f"($60 + $450) / 10 = $51.00 ({b['cost_per_kept']})")
    ok(a["ai_per_kept"] == 6.67 and b["ai_per_kept"] == 6.00, "AI cost per merged change about the same")
    ok(a["wasted_ai_share"] == 0.1, "10% of AI spend went to thrown-away work")
    bad = Path(tmp) / "bad.csv"
    bad.write_text("date,job,outcome,ai_cost,human_minutes\n2027-01-04,x,maybe,1,1\n")
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        code = score.main([str(bad)])
    ok(code == 2 and "merged, thrown or reverted" in buf.getvalue(), "an unknown outcome is refused")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        score.main([str(Path(tmp) / "b.csv"), "--rate", "60"])
    ok("too few to compare" in out.getvalue(), "under 20 attempts says too few")


def test_files():
    skill = (SKILL / "SKILL.md").read_text()
    ok(skill.startswith("---\nname: software-factory\n"), "SKILL.md names itself")
    for f in ("templates/order.md", "templates/pr-card.md", "templates/risk-label.yml"):
        ok((SKILL / f).is_file(), f"{f} ships")
    wf = (SKILL / "templates/risk-label.yml").read_text()
    ok("pull_request_target" not in wf.split("on:", 1)[1].split("permissions:", 1)[0], "template uses pull_request")
    ok("git show \"$BASE_SHA:$SORTER\"" in wf and "persist-credentials: false" in wf, "sorter read from the base branch")
    ok("${{" not in "".join(l for l in wf.splitlines() if l.strip().startswith(("python3", "gh ", "echo", "if "))),
       "no ${{ }} inside run commands")
    if shutil.which("shellcheck"):
        p = subprocess.run(["shellcheck", "-S", "warning", str(S / "new.sh"), str(S / "prove.sh")],
                           capture_output=True, text=True)
        ok(p.returncode == 0, "shellcheck clean " + p.stdout[:300])
    else:
        print("SKIP shellcheck not installed")
    lint = shutil.which("actionlint")
    if lint:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".github/workflows").mkdir(parents=True)
            shutil.copy(SKILL / "templates/risk-label.yml", Path(d) / ".github/workflows/risk-label.yml")
            shutil.copy(ROOT / ".github/workflows/risk-label.yml", Path(d) / ".github/workflows/repo-risk.yml")
            sh(["git", "init", "-q"], d)
            p = subprocess.run([lint], cwd=d, capture_output=True, text=True)
            ok(p.returncode == 0, "actionlint clean " + p.stdout[:300])
    else:
        print("SKIP actionlint not installed")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name, fn in (("risk", test_risk), ("prove", test_prove), ("new", test_new),
                         ("loop", test_loop), ("score", test_score)):
            d = Path(tmp) / name
            d.mkdir()
            fn(d)
    test_files()
    print(f"\n{len(FAIL)} failure(s)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
