#!/bin/bash
# Every check a PR to this repo must pass. CI runs it (.github/workflows/ci.yml), and so can a
# Claude Code Stop hook or a person before pushing. Works from a fresh Ubuntu clone: it installs
# what's missing, runs every check even after one fails, and exits 1 if any failed.
#
#   bash scripts/check.sh          # everything (several minutes)
#   bash scripts/check.sh --quick  # skip the slow test suite: catalog, generated files, scripts, lint
#
# Tests are found, not listed: every tests/*/test_*.py runs, so a new test needs no CI edit.

cd "$(dirname "$0")/.." || exit 1
QUICK=0
[ "${1:-}" = "--quick" ] && QUICK=1
failed=()

step() {  # step NAME COMMAND...  (runs COMMAND with bash -c if it is one string)
  local name=$1; shift
  echo "== $name"
  if [ $# -eq 1 ]; then bash -c "$1"; else "$@"; fi || { echo "   FAILED: $name"; failed+=("$name"); }
}

need_pip() {  # need_pip MODULE PACKAGE
  python3 -c "import $1" 2>/dev/null || pip install --quiet "$2" 2>/dev/null \
    || pip install --quiet --break-system-packages "$2"
}

need_apt() {  # need_apt COMMAND PACKAGE
  command -v "$1" >/dev/null && return 0
  local sudo=""; [ "$(id -u)" -ne 0 ] && sudo="sudo"
  $sudo apt-get update -q >/dev/null && $sudo apt-get install -y -q "$2" >/dev/null
}

# --- catalog, generated files, scripts --------------------------------------------------------
step "catalog, pins and zips" python3 scripts/kit.py validate
step "generated files match catalog.json" '
  gen="install.sh verify.sh guide/index.html README.md THIRD_PARTY_NOTICES.md"
  before=$(cat $gen | sha256sum)
  python3 scripts/kit.py render >/dev/null || exit 1
  after=$(cat $gen | sha256sum)
  [ "$before" = "$after" ] ||
  { echo "Generated files were stale and have now been re-rendered: review and commit them."; exit 1; }'
step "shell scripts parse" '
  bash -n install.sh && bash -n verify.sh && bash -n scripts/check.sh &&
  ./install.sh --list >/dev/null && ./install.sh --status >/dev/null &&
  ./install.sh --dry-run row 1 row 5 >/dev/null && python3 -m py_compile scripts/kit.py'
if need_apt shellcheck shellcheck; then
  step "shellcheck" shellcheck -S error install.sh verify.sh scripts/check.sh
else
  echo "== shellcheck"; echo "   FAILED: could not install shellcheck"; failed+=("shellcheck")
fi
step "workflow templates" '
  cmp examples/sql-review-agent/checks.py templates/claude-code-action/sql_checks.py &&
  { command -v actionlint >/dev/null || pip install --quiet actionlint-py 2>/dev/null ||
    pip install --quiet --break-system-packages actionlint-py; } &&
  tmp=$(mktemp -d) && mkdir -p "$tmp/.github/workflows" &&
  cp templates/claude-code-action/*.yml "$tmp/.github/workflows/" &&
  (cd "$tmp" && git init -q && actionlint)'
step "skill lint (no findings beyond the baseline)" \
  python3 scripts/skill_lint.py plugins/ --baseline scripts/skill_lint_baseline.json
step "python scripts compile" python3 -m py_compile scripts/ab.py

# --- tests --------------------------------------------------------------------------------------
if [ "$QUICK" -eq 0 ]; then
  echo "== test dependencies"
  need_apt ffmpeg ffmpeg || failed+=("install ffmpeg")
  for dep in sqlglot:sqlglot claude_agent_sdk:claude-agent-sdk anthropic:anthropic librosa:librosa; do
    need_pip "${dep%%:*}" "${dep##*:}" || failed+=("install ${dep##*:}")
  done
  # Playwright for the explainer screenshot and film tests (uses a local Chrome; no browser download)
  if command -v npm >/dev/null && [ ! -d "$(npm root -g)/playwright" ]; then
    PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install -g --silent playwright@1 >/dev/null 2>&1 || true
  fi
  for t in tests/*/test_*.py; do
    step "$t" python3 "$t"
  done
fi

# --- summary --------------------------------------------------------------------------------------
echo
if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED (${#failed[@]}):"
  printf '  - %s\n' "${failed[@]}"
  exit 1
fi
echo "all checks passed"
