# Playbook: the "5 free tools before you use Claude Code" reel, checked and wired in (checked December 2026)

A creator's reel and landing page recommend five free tools for new Claude Code users. Four of them were
already in this kit; one is new here. This page records what was checked, what changed, and a script
that installs all five and wires them into everyday Claude Code use.

```bash
bash scripts/use-five-tools.sh          # asks before each part
bash scripts/use-five-tools.sh --yes    # runs it all
```

## The five, checked on 2026-12-19

| Reel's pick | In this kit | Checked |
|---|---|---|
| Playwright: "Claude checks what it built" | 105 Playwright MCP (and 114 Playwright, the test runner) | `playwright@claude-plugins-official` exists, in the marketplace's third-party section; it runs the same `@playwright/mcp` server item 105 installs with `claude mcp add`. Either works; don't install both. |
| ccusage: "See your limit before it hits" | 49 ccusage | `ccusage blocks` reports Claude Code's five-hour blocks from local logs. Pro and Max also have a weekly limit (and Max a separate Fable limit), which local logs can't show: Settings > Usage does. `ccusage statusline` puts it in Claude Code's status line. **Telemetry is on by default**: `ccusage telemetry disable`. |
| Headroom: "your limit lasts longer" | 13 Headroom | `headroom wrap claude` starts a local proxy and routes Claude Code through it; compression runs locally and requests still go to Anthropic. Apache 2.0. **An anonymous beacon is on by default** (ratios, counts, model ids, OS; no prompts or code): `HEADROOM_TELEMETRY=off`. A proxy in the path of every request is a no for work machines. |
| anti-ai-writing: "strip the AI tells" | 28 Humanizer instead | The reel's skill is a zip handed out after an email sign-up, with no public source, so it can't be reviewed or pinned. Humanizer (MIT, open source, based on Wikipedia's Signs of AI writing) does the same job; the Instagram pack's `ig-human` is a second option. |
| Instagram Agent Skill pack | **116, new** | MIT, 13 skills, `instagram-agent@instagram-agent-skill`. Code read before adding: six standard-library Python scripts, no network calls, no hooks, no MCP servers, writes only to paths you give it. It never logs in, scrapes or posts; `ig-viral` reads accounts through your own logged-in browser while you watch. Only two commits (Sep 2026), so the daily check watches it like any other item. |

The reel's install lines for Claude Code itself (`curl -fsSL https://claude.ai/install.sh | bash`,
`irm https://claude.ai/install.ps1 | iex`) match the official setup page. Claude Code needs Pro, Max,
Ultra, Team, Enterprise or a Console account; the free plan doesn't include it.

## What the script does

1. Installs items 105, 49, 13, 28 and 116 with `./install.sh` (each command shown first).
2. Turns off ccusage and Headroom telemetry.
3. Puts `ccusage statusline` in `~/.claude/settings.json` as the status line, unless you already have one.
4. Adds `alias hclaude='headroom wrap claude'`; plain `claude` is untouched, so Headroom is opt-in per
   session.
5. Creates `~/.claude/instagram/voice.md` from the pack's template, if missing.
6. Adds a short block to `~/.claude/CLAUDE.md`, between `five-tools` markers, telling Claude when to use
   each: check UI work in the Playwright browser before saying done, check `ccusage blocks --active`
   before a long job, offer `/humanizer` before you publish prose, use the Instagram skills for Instagram.

Every file it changes is backed up first (`*.bak-YYYYMMDD-HHMMSS`), and a rerun replaces its own block
rather than adding a second one. Tested in a throwaway home on 2026-12-19: all five installed and
verified, telemetry off, status line set, rerun clean.

## At work

Don't run this on a work machine without checking your firm's rules: Headroom puts a proxy in front of
every Claude Code request, the plugins come from personal GitHub accounts, and `ig-viral` drives a
logged-in browser. See [Before you try this at work](before-you-try-at-work.md).
