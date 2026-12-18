#!/bin/bash
# Every check a PR must pass. Run by the Stop hook (cloud sessions) and by CI, from a fresh
# clone on Ubuntu. Keep it fast (minutes, not tens of minutes); slow suites go to CI only.
# Starts what it needs, runs every check even after one fails, and exits 1 if any failed.

cd "$(dirname "$0")/.." || exit 1
failed=()

run() {  # run NAME COMMAND...
  local name=$1; shift
  echo "== $name"
  "$@" || failed+=("$name")
}

# --- setup, only when needed -------------------------------------------------------------
# [ -d node_modules ] || npm ci
# [ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
# pg_isready -q 2>/dev/null || sudo service postgresql start

# --- checks: replace these with your own --------------------------------------------------
run lint        echo "replace with your linter, e.g. ruff check . / npm run lint / sqlfluff lint models"
run unit-tests  echo "replace with your tests, e.g. pytest -q / npm test / dbt build --select state:modified+"
run acceptance  echo "replace with tests/acceptance, e.g. pytest -q tests/acceptance"

# --- summary --------------------------------------------------------------------------------
if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED: ${failed[*]}"
  exit 1
fi
echo "all checks passed"
