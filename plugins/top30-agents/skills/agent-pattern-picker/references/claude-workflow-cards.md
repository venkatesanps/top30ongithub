# Eight Claude agent pattern cards, mapped to this kit

An eight-card "Claude agent patterns" series (Dec 2026) presents Anthropic's workflow
patterns from *Building effective agents*, plus the harness and evals, with a model tier
for each role. The cards say they are "based on Anthropic docs"; they aren't an Anthropic
publication, so their "rule" lines are the card author's summaries. This table maps each
card to the pattern in `pattern_kit.py` and the part of this kit that builds it.

| Card | Pattern here | Model tiers (`pattern_kit.py pick` prints them) | Build it with |
|---|---|---|---|
| Single agent | `single` | agent on sonnet; opus only when evals show the plan is the problem | one session or skill, few tools, a turn cap |
| Prompt chaining | `sequential` (alias `prompt-chaining`) | each stage sonnet; the gate between stages is code first | `agent-graph-designer` (named variables on each arrow), `claude -p` steps |
| Routing | `coordinator` (alias `routing`) | router haiku or plain code; lanes per class | subagents chosen by description, an "unclear: ask" lane |
| Parallelization | `parallel` (aliases `sectioning`, `voting`) | workers sonnet; merge or vote count in code | several subagents in one message, `/batch`, a merge step |
| Orchestrator | `hierarchical` (alias `orchestrator-workers`) | orchestrator and synthesis opus, workers sonnet | plan, one subagent per angle, synthesis; `first-ai-team` |
| Evaluator-optimizer | `refine` (alias `evaluator-optimizer`), `review` for one round | generator sonnet, evaluator code or a different model | `agent_loop.py` with a scoring script, `harness-evaluator` |
| The harness | not a pattern: the setup every pattern runs in | none: tools, hooks and permissions are code and config | `agent-setup-audit` (config, MCP, permissions, sandbox, hooks, Bash guard), `harness-starter` |
| Evals | not a pattern: how you decide any change | grader: code first, then a model with written criteria | `scripts/ab.py` (paired runs, blind judge, noise band), `agentic-evals-error-analysis` |

## Corrections and cautions

| Card says | Here |
|---|---|
| Single agent: return tool results "as tool output, not as a new user turn" | In the Messages API a tool result *is* sent in a `user` message, as `tool_result` blocks that come first in its content. The real rule: send a `tool_result` block with the matching `tool_use_id`, never the result pasted as plain user text. |
| The harness: hooks and sandbox on Haiku | Hooks are scripts that run on every tool call; no model is involved, which is why they can be trusted to block secrets. Use a model only for a hook that has to judge (a `prompt` hook), and keep blocking rules in code. |
| Routing: let Haiku pick the lane | Anthropic's post gives easy questions to a smaller model and hard ones to a larger model. If the classes are keywords or form fields, route in code and skip the model call. Log the class either way so you can check the split. |
| Evaluator-optimizer: Sonnet drafts, Opus grades | Any evaluator that isn't the writer works; the point is a different context and written criteria. Prefer a script when "good" is countable. Cap the rounds (the card says 3). |
| Evals: "never trust a single-run result" | Agreed, and measure the noise: run the unchanged version several times and only believe a gain bigger than that spread (`ab.py --noise-runs`). |
| Orchestrator: skip it for coding where workers share state | Matches Anthropic's multi-agent research write-up. For code, split by files that don't overlap (`batch-scout`) or keep one agent. |
| Model names (Haiku, Sonnet, Opus 5.5) | Use the `haiku` / `sonnet` / `opus` aliases in subagent frontmatter so roles follow model upgrades; change a role's tier only when an eval shows it helps. |
