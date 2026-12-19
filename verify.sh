#!/usr/bin/env bash
# Checks that installed plugins work. ./verify.sh (all)  or  ./verify.sh 5 30
set -u
verify_cmd() {
  case "$1" in
    1) echo 'claude plugin list | grep -q andrej-karpathy-skills' ;;
    2) echo 'claude plugin list | grep -q mattpocock-skills' ;;
    3) echo 'claude plugin list | grep -q '\''ecc@ecc'\''' ;;
    4) echo 'claude plugin list | grep -q agent-skills@addy-agent-skills' ;;
    5) echo 'claude plugin list | grep -q superpowers@' ;;
    6) echo 'claude plugin list | grep -q ponytail@ponytail' ;;
    7) echo 'test -f ~/career-ops/package.json && test -d ~/career-ops/node_modules' ;;
    8) echo 'rea --version && rea doctor' ;;
    9) echo 'graphify --version' ;;
    10) echo 'claude plugin list | grep -q understand-anything' ;;
    11) echo 'claude plugin list | grep -q last30days' ;;
    12) echo 'agent-reach doctor' ;;
    13) echo 'headroom --version' ;;
    14) echo 'test -d .claude && ls .claude' ;;
    15) echo 'claude plugin list | grep -q claude-mem@thedotmack' ;;
    16) echo 'test -f ~/.claude/skills/gstack/SKILL.md' ;;
    17) echo 'claude plugin list | grep -q caveman@caveman' ;;
    18) echo 'ls ~/.claude/skills | grep -q gsd-help' ;;
    19) echo 'claude plugin list | grep -q taste-skill' ;;
    20) echo 'node ~/.claude/skills/archify/bin/archify.mjs doctor' ;;
    21) echo 'claude plugin list | grep -q diagram-design' ;;
    22) echo 'claude plugin list | grep -q impeccable@impeccable' ;;
    23) echo 'claude plugin list | grep -q ui-ux-pro-max' ;;
    24) echo 'claude plugin list | grep -q ppt-master' ;;
    25) echo 'claude plugin list | grep -q marketing-skills' ;;
    26) echo 'claude plugin list | grep -q document-skills' ;;
    27) echo 'cd ~/OpenMontage && make preflight' ;;
    28) echo 'claude plugin list | grep -q humanizer@humanizer' ;;
    29) echo 'npx -y hyperframes doctor' ;;
    30) echo 'claude plugin list | grep -q i-have-adhd' ;;
    31) echo 'claude plugin list | grep -q snowflake-cortex-code' ;;
    32) echo 'claude plugin list | grep -q '\''dbt@dbt-agent-marketplace'\''' ;;
    33) echo 'command -v dbt-mcp' ;;
    34) echo 'claude plugin list | grep -q astronomer-data' ;;
    35) echo 'grep -q dbt_snowflake_monitoring packages.yml' ;;
    36) echo 'edr --help >/dev/null' ;;
    37) echo 'python3 -c '\''import great_expectations'\''' ;;
    38) echo 'claude plugin list | grep -q aws-data-analytics' ;;
    39) echo 'command -v awslabs.cloudwatch-mcp-server' ;;
    40) echo '~/sqlcl/bin/sql -V' ;;
    41) echo 'python3 -c "import sqlglot; print(sqlglot.transpile('\''SELECT NVL(a, 0), SYSDATE FROM dual'\'', read='\''oracle'\'', write='\''snowflake'\'')[0])"' ;;
    42) echo 'sqlfluff version' ;;
    43) echo 'claude plugin list | grep -q informatica-for-claude-platform' ;;
    44) echo 'claude plugin list | grep -q '\''engineering@knowledge-work-plugins'\''' ;;
    45) echo 'mcp-atlassian --help >/dev/null' ;;
    46) echo 'cd ~/devlake && docker compose ps --status running | grep -q devlake' ;;
    47) echo 'docker ps --filter name=middleware --filter status=running | grep -q middleware' ;;
    48) echo 'test -f ~/claude-code-monitoring-guide/claude_code_roi_full.md' ;;
    49) echo 'ccusage --help >/dev/null' ;;
    50) echo 'docker ps --filter name=lgtm --filter status=running | grep -q lgtm' ;;
    51) echo 'command -v mcp-grafana' ;;
    52) echo 'cd ~/keep && docker compose ps --status running | grep -q keep' ;;
    53) echo 'holmes version' ;;
    54) echo 'docker ps --filter name=uptime-kuma --filter status=running | grep -q uptime-kuma' ;;
    55) echo 'claude plugin list | grep -q '\''dynatrace@dynatrace-for-ai'\''' ;;
    56) echo 'claude mcp get pagerduty >/dev/null' ;;
    57) echo 'claude plugin list | grep -q '\''top30-ops@top30ongithub'\'' && claude plugin list | grep -q '\''datadog@knowledge-work-plugins'\''' ;;
    58) echo 'claude plugin list | grep -q ruflo-core@ruflo' ;;
    59) echo 'claude plugin list | grep -q data-engineering@claude-code-workflows' ;;
    60) echo 'claude plugin list | grep -q planning-with-files@' ;;
    61) echo 'rtk --version' ;;
    62) echo 'claude plugin list | grep -q context-mode@context-mode' ;;
    63) echo 'test -f ~/.claude/skills/video-shotcraft/SKILL.md' ;;
    64) echo 'test -d /Applications/CC\ Switch.app || command -v cc-switch' ;;
    65) echo 'claude plugin list | grep -q pm-execution@pm-skills' ;;
    66) echo 'claude plugin list | grep -q vpe-advisor@claude-code-skills' ;;
    67) echo 'jupyter-lab --version && test -f ~/claude-learn/prompt-eng-interactive-tutorial/'\''Anthropic 1P'\''/09_Complex_Prompts_from_Scratch.ipynb && ! grep -rq claude-3- ~/claude-learn/prompt-eng-interactive-tutorial/'\''Anthropic 1P'\''' ;;
    68) echo 'test -d ~/claude-learn/claude-quickstarts/financial-data-analyst && test -d ~/claude-learn/claude-quickstarts/managed-agents/daily-brief' ;;
    69) echo '~/claude-learn/agent-venv/bin/python -c '\''import claude_agent_sdk, sqlglot'\''' ;;
    70) echo 'claude --version' ;;
    71) echo 'test -s ~/claude-learn/claude-code-action/claude.yml && test -s ~/claude-learn/claude-code-action/sql-review-bedrock.yml' ;;
    72) echo 'claude plugin list | grep -q obsidian@obsidian-skills' ;;
    73) echo 'test -f ~/.claude/skills/notebooklm/SKILL.md' ;;
    74) echo 'test -f ~/.claude/skills/huggingface-papers/SKILL.md && test -f ~/.claude/skills/hf-mem/SKILL.md' ;;
    75) echo 'claude plugin list | grep -q n8n-mcp-skills@n8n-mcp-skills' ;;
    76) echo 'test -f ~/.claude/skills/deploy-to-vercel/SKILL.md && test -f ~/.claude/skills/web-design-guidelines/SKILL.md' ;;
    77) echo 'claude plugin list | grep -q modern-python@trailofbits' ;;
    78) echo 'claude plugin list | grep -q context-engineering@context-engineering-marketplace' ;;
    79) echo 'test -f components/ui/magnetic-button.tsx || test -f src/components/ui/magnetic-button.tsx' ;;
    80) echo 'claude plugin list | grep -q interfaces@interfaces' ;;
    81) echo 'test -f ~/.claude/skills/busabase/SKILL.md' ;;
    82) echo 'test -f components/amicro/fade-in.tsx || test -f src/components/amicro/fade-in.tsx || ls components/ui/fade-in.tsx src/components/ui/fade-in.tsx 2>/dev/null | grep -q .' ;;
    83) echo 'ls components/ui/shift-card.tsx src/components/ui/shift-card.tsx 2>/dev/null | grep -q .' ;;
    84) echo 'test -f ~/.claude/skills/reanimate/SKILL.md' ;;
    85) echo 'test -f ~/.claude/skills/motion-design/SKILL.md' ;;
    86) echo 'test -f ~/mg-styles-15/rubric.md && ls ~/mg-styles-15/prompts | grep -q .' ;;
    87) echo 'test -f ~/.claude/skills/huashu-art-motion/SKILL.md' ;;
    88) echo 'claude plugin list | grep -q anidoodle@alexgreensh-anidoodle' ;;
    89) echo 'claude plugin list | grep -q cinetic@cinetic' ;;
    90) echo 'test -f ~/.claude/skills/motionmaxxing/SKILL.md' ;;
    91) echo 'manim --version' ;;
    92) echo 'claude plugin list | grep -q blender-agent-skills@blender-agent-skills' ;;
    93) echo 'test -d ~/motion-lab/node_modules/three.quarks' ;;
    94) echo 'test -d ~/motion-lab/node_modules/@react-three/postprocessing' ;;
    95) echo 'test -d ~/motion-lab/node_modules/tweakpane' ;;
    96) echo 'command -v effectcraft-cli >/dev/null || test -d /Applications/EffectCraft.app' ;;
    97) echo 'claude plugin list | grep -q top30-motion@top30ongithub' ;;
    98) echo 'python3 -c '\''import librosa'\''' ;;
    99) echo 'whisperx --help >/dev/null' ;;
    100) echo 'test -f ~/.claude/skills/remotion-best-practices/SKILL.md' ;;
    101) echo 'ffmpeg -version >/dev/null && ffprobe -version >/dev/null' ;;
    102) echo 'specify --help >/dev/null' ;;
    103) echo 'claude plugin list | grep -q tdd-guard@tdd-guard' ;;
    104) echo 'serena --help >/dev/null && claude mcp get serena >/dev/null' ;;
    105) echo 'claude mcp get playwright >/dev/null' ;;
    106) echo 'PATH="$HOME/.local/bin:$PATH" cs version >/dev/null' ;;
    107) echo 'command -v ccstatusline >/dev/null' ;;
    108) echo 'test -f .claude/agents/data-engineer.md' ;;
    109) echo 'claude plugin list | grep -q boardui@boardui' ;;
    110) echo 'cd ~/penpot && docker compose -p penpot -f docker-compose.yaml ps --status running | grep -q penpot-frontend' ;;
    111) echo 'claude mcp get shadcn >/dev/null' ;;
    112) echo 'test -d .storybook' ;;
    113) echo 'test -d ~/ui-lab/node_modules/axe-core && test -d ~/ui-lab/node_modules/@axe-core/playwright' ;;
    114) echo 'cd ~/ui-lab && npx playwright --version >/dev/null' ;;
    115) echo 'test -f ~/site-cloner/.agents/skills/clone-website/SKILL.md && test -f ~/site-cloner/node_modules/next/package.json' ;;
    116) echo 'claude plugin list | grep -q instagram-agent@instagram-agent-skill' ;;
    117) echo 'test -f ~/.claude/skills/infographic-syntax-creator/SKILL.md' ;;
    118) echo 'test -f ~/.claude/skills/html-explainer/SKILL.md' ;;
  esac
}
NAMES=('Karpathy Skills' 'Matt Pocock Skills' 'ECC (Everything Claude Code)' 'Agent Skills (Addy Osmani)' Superpowers Ponytail 'Career Ops' 'REA (Reverse Engineer Anything)' Graphify 'Understand Anything' 'Last 30 Days' 'Agent Reach' Headroom 'BMAD Method' Claude-Mem gstack Caveman 'GSD (Get Shit Done)' Taste Archify 'Diagram Design' Impeccable 'UI UX Pro Max' 'PPT Master' 'Marketing Skills' 'Skills by Anthropic' OpenMontage Humanizer HyperFrames 'I Have ADHD' 'Snowflake AI Kit (Cortex Code)' 'dbt Agent Skills' 'dbt MCP server' 'Astronomer Airflow agents' 'Snowflake cost monitoring (dbt)' 'Elementary (data observability)' 'Great Expectations' 'Agent Toolkit for AWS' 'AWS MCP servers (data & ops)' 'Oracle SQLcl MCP server' SQLGlot SQLFluff 'Informatica for Claude (IDMC)' 'Anthropic knowledge-work plugins' 'Jira & Confluence MCP (Data Center)' 'Apache DevLake (DORA dashboards)' 'Middleware (DORA metrics)' 'Claude Code ROI monitoring' ccusage 'Grafana OTel LGTM (all-in-one)' 'Grafana MCP server' 'Keep (alert hub & AIOps)' 'HolmesGPT (AI SRE agent)' 'Uptime Kuma (status pages)' 'Dynatrace for AI (plugin + MCP)' 'PagerDuty MCP server (hosted)' 'Datadog app investigator' 'Ruflo (agent swarms)' 'wshobson agents (plugin packs)' planning-with-files 'rtk (OSS edition)' context-mode video-shotcraft 'CC Switch (desktop)' pm-skills 'claude-skills (380+ skills)' 'Prompt engineering tutorial' 'Claude quickstarts' 'Claude Agent SDK (Python)' 'Claude Code (the CLI)' 'Claude Code Action (GitHub)' 'Obsidian Skills' 'NotebookLM skill' 'Hugging Face skills' 'n8n skills' 'Vercel agent skills' 'Trail of Bits skills' 'Context engineering skills' EasyUI 'Interfaces skills' Busabase Amicro 'Cult UI' reanimate 'Motion Design Skill (LottieFiles)' '15 Motion Design Styles' huashu-art-motion anidoodle cinetic motionmaxxing 'Manim (Community)' 'Blender Agent Skills' three.quarks 'React Postprocessing' Tweakpane EffectCraft Openverse librosa WhisperX 'Remotion Skills' FFmpeg 'Spec Kit' 'TDD Guard' Serena 'Playwright MCP' 'Claude Squad' ccstatusline 'Claude Code Templates' BoardUI Penpot shadcn/ui Storybook axe-core Playwright 'AI Website Cloner Template' 'Instagram Agent Skill pack' 'AntV Infographic skills' 'HTML Explainer skill')
SEL="$*"; [ -z "$SEL" ] && SEL=$(seq 1 ${#NAMES[@]})
pass=0; fail=0
for n in $SEL; do
  c=$(verify_cmd "$n"); [ -z "$c" ] && continue
  if ( eval "$c" ) >/dev/null 2>&1; then printf '  \033[32mPASS\033[0m %2d %s\n' "$n" "${NAMES[$((n-1))]}"; pass=$((pass+1))
  else printf '  \033[90m----\033[0m %2d %s  (not installed or check failed: %s)\n' "$n" "${NAMES[$((n-1))]}" "$c"; fail=$((fail+1)); fi
done
echo "$pass passed, $fail not detected."
