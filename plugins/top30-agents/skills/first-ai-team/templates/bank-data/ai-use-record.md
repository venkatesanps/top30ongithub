# AI use record: [initiative]

A register entry for this use of AI agents, for the firm's AI and model risk inventory. Fill in
with the risk partner; review every [6 months] or when the model, tools or scope change.

| Field | Value |
|---|---|
| Use case | AI agents assisting data engineers and analysts to modernise [pipelines, marts, reports] |
| Business owner | [name, role] |
| Accountable engineering lead | [name] |
| Model and provider | [model name and version, how it is accessed] |
| Where it runs | [developer machines / managed environment], Claude Code [version] |
| Data it can see | Code, report definitions, and synthetic or approved masked data in the dev/ci warehouse only (controls/data-handling.md) |
| What it can do | Read the repo and legacy code, write code, tests and documents in this repo, run local commands |
| What it can't do | Deploy, merge, trigger jobs, publish reports, reach production warehouses, unload data, use non-allowlisted hosts (controls/policy.json) |
| Human oversight | People approve every change (two roles, maker-checker); agents never approve |
| Outputs relied on | Models, pipelines, metric definitions and reports, gated by parity tests, reconciliation, report parity and two reviews |
| Monitoring | Hash-chained audit trail per session; blocked and data-exposure events reviewed per change |
| Known limitations | Can invent rules not in the legacy code; can misread legacy semantics (NULLs, rounding, time zones); can define a metric differently from the business; sensitive-data detection is pattern-based |
| Framework mapping | [the firm's AI policy]; NIST AI RMF functions Govern, Map, Measure, Manage |
| Kill switch | `controls/STOP` (local), managed settings (organisation-wide) |
| Last reviewed | [date] by [name] |
