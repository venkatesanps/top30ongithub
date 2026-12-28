#!/usr/bin/env python3
"""loop.py - the repair loop: build, prove, review, send the failure back, stop early.

    python3 loop.py run --build 'CMD' --prove 'bash prove.sh tests/test_cart.py' \
                        [--review 'CMD'] [--rounds 3]
    python3 loop.py key failure.log        # show what "the same problem" means for an output

It stops for three reasons: ready for a person, the same problem twice, or out of rounds.
"The same problem" compares the failing tests and error types, not the raw text, so a run time,
a memory address or a temp path that changes every run can't hide a repeat.

In `run`, each round's failure goes to the build command in a file named by $FACTORY_NOTES
(its last 40 lines). Commands run exactly as you typed them, in your shell, with your rights.
Standard library only.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

TEST_ID = re.compile(r"^(?:FAIL|ERROR): (\S+) \(([^)]+)\)|^(?:FAILED|ERROR) (\S+::\S+)|^--- FAIL: (\S+)", re.M)
EXC = re.compile(r"^(?:E\s+)?([A-Za-z_][\w.]*(?:Error|Exception|Failure))\b", re.M)
REFUSED = re.compile(r"^REFUSED: ([^(\n]+)", re.M)
NOISE = [
    (re.compile(r"\bin \d+(\.\d+)?s\b"), "in Ns"),
    (re.compile(r"\b\d+(\.\d+)? ?(ms|s|sec|seconds)\b"), "N s"),
    (re.compile(r"0x[0-9a-fA-F]+"), "0x"),
    (re.compile(r"(/tmp|/var/folders|/private/var)/\S+"), "/tmp/X"),
    (re.compile(r"\b\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d\S*"), "TIME"),
    (re.compile(r"\bline \d+\b"), "line N"),
    (re.compile(r"logs: \S+"), "logs: X"),
]


def normalize(text):
    for rx, sub in NOISE:
        text = rx.sub(sub, text)
    return " ".join(text.split())


def failure_key(text):
    """What makes two failures 'the same problem': failing test ids plus error types."""
    ids = set()
    for m in TEST_ID.finditer(text):
        name, where, pytest_id, go_id = m.groups()
        if name:  # unittest: "test_x (mod.Class.test_x)" on 3.11+, "test_x (mod.Class)" before
            ids.add(where if where.endswith("." + name) else f"{where}.{name}")
        else:
            ids.add(pytest_id or go_id)
    excs = sorted(set(EXC.findall(text)))
    refused = [normalize(r).strip() for r in REFUSED.findall(text)]
    if ids or excs:
        return "tests=" + ",".join(sorted(ids)) + " | errors=" + ",".join(excs) + (
            " | " + refused[0] if refused else "")
    if refused:
        return "refused=" + refused[0]
    return "text=" + normalize(text)[-2000:]


def tail(text, n=40):
    return "\n".join(text.splitlines()[-n:])


def run(build, prove, review=None, rounds=3, say=print):
    """build(notes) -> None; prove() -> (ok, output); review() -> (ok, notes).
    Returns (round, verdict, notes)."""
    notes, seen, n = "", {}, 0
    for n in range(1, rounds + 1):
        build(notes)
        ok, output = prove()
        if ok and review is None:
            return n, "ready for a person", ""
        if ok:
            ok, output = review()
            if ok:
                return n, "ready for a person", ""
        key = failure_key(output)
        say(f"round {n}: not yet ({key[:100]})")
        if key in seen:
            return n, f"stuck: same problem as round {seen[key]}", tail(output)
        seen[key] = n
        notes = tail(output)
    return n, "stop: out of rounds", notes


def sh(cmd, env=None):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)
    return p.returncode == 0, p.stdout + p.stderr


def main(argv=None):
    ap = argparse.ArgumentParser(description="Repair loop with a same-problem brake.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run the loop with shell commands")
    r.add_argument("--build", required=True, help="command that makes or fixes the change; reads $FACTORY_NOTES")
    r.add_argument("--prove", required=True, help="command that exits 0 when the change is proved")
    r.add_argument("--review", help="optional command that exits 0 when the review passes; its output is the notes")
    r.add_argument("--rounds", type=int, default=3)
    k = sub.add_parser("key", help="print the same-problem key for a saved output")
    k.add_argument("file")
    a = ap.parse_args(argv)
    if a.cmd == "key":
        with open(a.file, encoding="utf-8", errors="replace") as f:
            print(failure_key(f.read()))
        return 0
    if a.rounds < 1 or a.rounds > 10:
        ap.error("--rounds must be 1 to 10")
    fd, notes_path = tempfile.mkstemp(prefix="factory-notes.", suffix=".txt")
    os.close(fd)
    env = dict(os.environ, FACTORY_NOTES=notes_path)

    def build(notes):
        with open(notes_path, "w", encoding="utf-8") as f:
            f.write(notes)
        ok, out = sh(a.build, env)
        if not ok:
            print("build command failed:\n" + tail(out, 10))

    review = (lambda: sh(a.review, env)) if a.review else None
    n, verdict, notes = run(build, lambda: sh(a.prove, env), review, a.rounds)
    print(f"{verdict} (after {n} round(s))")
    if notes:
        print("last failure:\n" + tail(notes, 15))
    os.unlink(notes_path)
    return 0 if verdict.startswith("ready") else 1


if __name__ == "__main__":
    sys.exit(main())
