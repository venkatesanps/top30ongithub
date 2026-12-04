# AI engineering in 9 concepts: an animated explainer

One page, [`index.html`](index.html), that animates nine concepts in three layers. Open it in
a browser, or on the field guide site at
<https://venkatesanps.github.io/top30ongithub/ai-engineering-9-concepts/>.

| Layer | Concepts | What each panel shows |
|---|---|---|
| Knowledge: what the model can use | Context engineering, embeddings, RAG | Pieces slot into the context window in order while stale logs are left out; "truck" lands beside "car" and "bus"; two passages are retrieved and copied into the prompt before the answer appears with its source |
| Action: what the model can do | Tool calling, MCP, agents | The model asks for `get_weather(Oslo)` and your code checks and runs it; three tools and three apps meet through one MCP hub; an agent loops think, act, check until the check passes, with a step cap |
| Reliability: whether you can trust it | Guardrails, evals, observability | An input check stops a prompt injection and an output check stops a leaked ID; 32 cases run on a new prompt, 30 pass and the new failure is outlined; a trace shows each step's time and the total cost |

Demos stop at the first two layers. Production lives in the third.

- **Controls:** Pause and Slow. With reduced motion turned on, every panel shows its finished
  state. Works in light and dark mode, on a phone and at 720 px.
- **No dependencies:** one self-contained file (Geist from Google Fonts, with system fallbacks);
  no scripts load from elsewhere.
- **Numbers are examples.** Concept list after "AI Engineering in 9 concepts" by
  @undefinedKi; the drawings and animation are original.

Related: [`agent-pattern-picker`](../../plugins/top30-agents/skills/agent-pattern-picker/) for
agent designs, [`scripts/ab.py`](../../scripts/ab.py) for evals with a noise band,
[`guide/claude-code-features/`](../claude-code-features/) for the Claude Code side.
