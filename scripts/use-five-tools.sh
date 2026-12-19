#!/bin/bash
# Install the five tools from the "5 free tools before you use Claude Code" reel, then wire them into
# everyday Claude Code use. See playbooks/five-tools-from-a-reel.md for what each does and why.
#
#   bash scripts/use-five-tools.sh          show the plan and ask before each part
#   bash scripts/use-five-tools.sh --yes    run it all
#
# Installs (via ./install.sh): 105 Playwright MCP, 49 ccusage, 13 Headroom, 28 Humanizer (open-source
# stand-in for the email-gated anti-ai-writing), 116 Instagram Agent Skill pack. Then, in your own files
# only, with backups (*.bak-YYYYMMDD-HHMMSS):
#   - ccusage and Headroom telemetry off (both default to on)
#   - ccusage in the Claude Code status line, unless you already have a statusLine
#   - alias hclaude='headroom wrap claude' (your plain `claude` is left alone)
#   - ~/.claude/instagram/voice.md from the pack's template, if missing
#   - a short block in ~/.claude/CLAUDE.md telling Claude when to use each tool (between markers, so a
#     rerun replaces it instead of adding a second copy)
# Works with macOS's default bash 3.2. Needs: claude, node/npm, and uv or pipx (for Headroom).

set -u
cd "$(dirname "$0")/.." || exit 1
YES=0
[ "${1:-}" = "--yes" ] && YES=1
STAMP=$(date +%Y%m%d-%H%M%S)
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
RC="$HOME/.zshrc"
case "${SHELL:-}" in */bash) RC="$HOME/.bashrc" ;; esac

ask() {  # ask "question" -> 0 if yes
  [ "$YES" -eq 1 ] && return 0
  printf '%s [y/N] ' "$1"
  read -r a </dev/tty
  case "$a" in y|Y|yes) return 0 ;; *) return 1 ;; esac
}
backup() { [ -f "$1" ] && cp "$1" "$1.bak-$STAMP" && echo "   backup: $1.bak-$STAMP"; }

echo "== 0. prerequisites"
missing=""
command -v claude >/dev/null || missing="$missing claude"
command -v npm >/dev/null || missing="$missing node/npm"
command -v uv >/dev/null || command -v pipx >/dev/null || missing="$missing uv-or-pipx"
if [ -n "$missing" ]; then
  echo "   missing:$missing"
  echo "   claude: curl -fsSL https://claude.ai/install.sh | bash   node: https://nodejs.org   uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi
echo "   ok"

echo "== 1. install the five (Playwright MCP, ccusage, Headroom, Humanizer, Instagram pack)"
if ask "Run ./install.sh 105 49 13 28 116 (it shows each command first)?"; then
  if [ "$YES" -eq 1 ]; then ./install.sh --yes 105 49 13 28 116; else ./install.sh 105 49 13 28 116; fi \
    || echo "   some installs failed; the rest of this script still runs. ./install.sh --status shows details."
fi

echo "== 2. telemetry off"
if ask "Turn off ccusage telemetry and add HEADROOM_TELEMETRY=off to $RC?"; then
  command -v ccusage >/dev/null && ccusage telemetry disable >/dev/null 2>&1 && echo "   ccusage telemetry disabled"
  if ! grep -q 'HEADROOM_TELEMETRY=off' "$RC" 2>/dev/null; then
    backup "$RC"
    printf '\n# Headroom: no anonymous usage beacon\nexport HEADROOM_TELEMETRY=off\n' >>"$RC"
    echo "   added to $RC"
  fi
fi

echo "== 3. ccusage in the Claude Code status line"
SETTINGS="$CLAUDE_DIR/settings.json"
if ask "Add a ccusage status line to $SETTINGS (skipped if you already have one)?"; then
  mkdir -p "$CLAUDE_DIR"
  [ -f "$SETTINGS" ] || echo '{}' >"$SETTINGS"
  if node -e 'const s=require(process.argv[1]);process.exit(s.statusLine?0:1)' "$SETTINGS" 2>/dev/null; then
    echo "   you already have a statusLine; left it alone. To use ccusage instead set:"
    echo '   "statusLine": {"type": "command", "command": "ccusage statusline --visual-burn-rate emoji"}'
  else
    backup "$SETTINGS"
    node -e '
      const fs=require("fs"),p=process.argv[1];
      const s=JSON.parse(fs.readFileSync(p,"utf8")||"{}");
      s.statusLine={type:"command",command:"ccusage statusline --visual-burn-rate emoji",padding:0};
      fs.writeFileSync(p,JSON.stringify(s,null,2)+"\n");' "$SETTINGS" && echo "   statusLine set"
  fi
fi

echo "== 4. hclaude alias for Headroom"
if ask "Add alias hclaude='headroom wrap claude' to $RC?"; then
  if ! grep -q "alias hclaude=" "$RC" 2>/dev/null; then
    backup "$RC"
    printf "\n# Claude Code through Headroom's local compression proxy (plain 'claude' is unchanged)\nalias hclaude='headroom wrap claude'\n" >>"$RC"
    echo "   added; open a new terminal, then run: hclaude"
  else
    echo "   already there"
  fi
fi

echo "== 5. Instagram voice file"
VOICE="$CLAUDE_DIR/instagram/voice.md"
if [ -f "$VOICE" ]; then
  echo "   $VOICE exists; left alone"
elif ask "Create $VOICE from the pack's template (you fill it in once)?"; then
  mkdir -p "$(dirname "$VOICE")"
  src=$(ls -d "$CLAUDE_DIR"/plugins/cache/*/instagram-agent*/*/templates/voice.md 2>/dev/null | head -1)
  if [ -n "$src" ]; then cp "$src" "$VOICE"
  else curl -fsSL https://raw.githubusercontent.com/Jakeschincariol/instagram-agent-skill/main/templates/voice.md -o "$VOICE"; fi \
    && echo "   created; open it and fill it in"
fi

echo "== 6. tell Claude when to use them (~/.claude/CLAUDE.md)"
MD="$CLAUDE_DIR/CLAUDE.md"
if ask "Add or refresh the five-tools block in $MD?"; then
  mkdir -p "$CLAUDE_DIR"
  touch "$MD"
  backup "$MD"
  awk '/<!-- five-tools:start -->/{skip=1} !skip{print} /<!-- five-tools:end -->/{skip=0}' "$MD" >"$MD.tmp" && mv "$MD.tmp" "$MD"
  cat >>"$MD" <<'EOF'
<!-- five-tools:start -->
## Tools on this machine
- After building or changing anything with a UI, open it in the Playwright browser, click through it (and at phone width), and fix what's broken before calling it done, because you can't see my screen otherwise.
- Before a long job, run `ccusage blocks --active` and tell me how much of the five-hour window is used. If it's tight, split the job and report after each step so I know where to resume. ccusage reads local logs only: the weekly limit and usage from other devices are in Settings > Usage.
- Before I publish prose written as me (posts, captions, emails), offer to run /humanizer on it.
- For Instagram work use the instagram-agent skills; they read ~/.claude/instagram/voice.md.
<!-- five-tools:end -->
EOF
  echo "   done"
fi

echo
echo "Next: open a new terminal (for the alias and env var), start claude, and run /plugin to see the plugins."
echo "Check anytime: ./install.sh --status   |   npx ccusage@latest blocks --active"
