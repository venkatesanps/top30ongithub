#!/usr/bin/env bash
# prove.sh - prove a change fixed something: the new test fails on the old code (red) for the
# right reason, passes on the new code (green), and every other test still passes.
#
#   bash prove.sh tests/test_cart.py
#
# Settings (environment):
#   PROVE_ONE    command that runs one test file   (default: python3 -m unittest)
#   PROVE_ALL    command that runs every test      (default: python3 -m unittest discover -s tests -q)
#   PROVE_BASE   branch the change starts from     (default: origin/main, else main)
#   PROVE_OUT    folder for the logs               (default: a new temp folder outside the repo)
#   PROVE_ALLOW_ERROR=1  accept red that came from an error (the test calls something new that
#                        doesn't exist yet) instead of a failed check; read before.log first
#
# Exit 0: PROVED. Exit 1: REFUSED (the reason is printed). Exit 2: wrong usage.
# Writes nothing inside the repo, so `git add -A` can't pick up its logs.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1  # no __pycache__ left behind in either copy

t=${1:-}
[ -n "$t" ] || { echo "usage: prove.sh TEST_FILE" >&2; exit 2; }
[ -f "$t" ] || { echo "no such test file: $t" >&2; exit 2; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "not inside a git repo" >&2; exit 2; }

one=${PROVE_ONE:-python3 -m unittest}
all=${PROVE_ALL:-python3 -m unittest discover -s tests -q}
base_ref=${PROVE_BASE:-}
if [ -z "$base_ref" ]; then
  for r in origin/main origin/master main master; do
    git rev-parse -q --verify "$r^{commit}" >/dev/null && { base_ref=$r; break; }
  done
fi
base=$(git merge-base "$base_ref" HEAD 2>/dev/null) || { echo "can't find where this branch starts from $base_ref" >&2; exit 2; }
out=${PROVE_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/prove.XXXXXX")}
mkdir -p "$out"
old=$(mktemp -d "${TMPDIR:-/tmp}/prove-old.XXXXXX")

cleanup() { git worktree remove --force "$old" >/dev/null 2>&1; rm -rf "$old"; git worktree prune >/dev/null 2>&1; }
trap cleanup EXIT

no() { echo "REFUSED: $1"; echo "logs: $out"; exit 1; }
none_ran() { grep -Eqi 'Ran 0 tests|NO TESTS RAN|no tests ran|collected 0 items' "$1"; }

git worktree add -q --detach "$old" "$base" || { echo "can't check out $base" >&2; exit 2; }
mkdir -p "$old/$(dirname "$t")"
cp "$t" "$old/$t"

# shellcheck disable=SC2086  # the commands are meant to split into words
(cd "$old" && $one "$t") >"$out/before.log" 2>&1; before=$?
# shellcheck disable=SC2086
$one "$t" >"$out/after.log" 2>&1; after=$?

none_ran "$out/before.log" && no "red for the wrong reason: no tests ran on the old code (see before.log)"
[ "$before" -eq 0 ] && no "the test passes without your change, so it proves nothing"
if ! grep -Eq 'FAILED \(failures=|[0-9]+ failed|AssertionError|^E +assert ' "$out/before.log"; then
  first=$(grep -Em1 '[A-Za-z]+(Error|Exception)\b' "$out/before.log" || true)
  if [ "${PROVE_ALLOW_ERROR:-0}" != 1 ]; then
    no "red came from an error, not a failed check (${first:-see before.log}). If the test calls something new that doesn't exist yet, read before.log, then rerun with PROVE_ALLOW_ERROR=1"
  fi
  echo "note: red came from an error, accepted because PROVE_ALLOW_ERROR=1 (${first:-see before.log})"
fi
none_ran "$out/after.log" && no "no tests ran on the new code (see after.log)"
[ "$after" -ne 0 ] && no "the test still fails with your change (see after.log)"
# shellcheck disable=SC2086
$all >"$out/all.log" 2>&1 || no "you broke another test (see all.log)"
echo "PROVED: red before, green after, everything else still green"
echo "logs: $out"
