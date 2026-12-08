---
name: stepped-explainer
description: Build step-through animated explainer lessons - one isometric diagram per lesson that changes with each step, live counters computed from the scene, a legend of what moves, lesson metadata (chapter, minutes, level, steps), a transcript, translations and a sideways-phone layout - from a JSON lesson spec, as one self-contained HTML page with no framework. Lints for one idea per step, captions that read alone, sources for measured numbers, counters that actually change, legend coverage, contrast and translation gaps; every step's state is resolved at build time so Back, #step-N links and counters always agree. Use when asked for an interactive explainer, a course of animated diagrams, "something like Well-Kept Secrets", or to teach a system by stepping through it.
---

# Stepped explainer

A lesson is one scene (places on an isometric grid, tokens that move between them, statuses) and
a list of steps that change it. `scripts/explainer.py` lints the spec, resolves every step's full
state, and builds one HTML page. The pattern comes from a teardown of Well-Kept Secrets in
[references/teardown.md](references/teardown.md): read it for what was observed, inferred and not
seen. Standard library Python; the page has no dependencies and makes no network calls.

```bash
X=plugins/top30-ui/skills/stepped-explainer/scripts/explainer.py   # or wherever it's installed
```

## 1. Plan the lesson on paper first

One lesson teaches one idea in 3 to 12 steps. Write the promise (one sentence: what the reader
will watch happen), then the steps as title plus caption. Pick 2 to 4 counters that a reader
should watch change, such as "rows in the warehouse" or "duplicates". If a counter wouldn't
change, it's a label, not a counter. Check every fact you'll state against a source now; a
caption with a measured number (a %, unit, year or price) needs a `source` URL.

## 2. Write the spec

```bash
python3 $X new lessons/replay.json
```

| Field | What it holds |
|---|---|
| `lesson` | `title`, `promise`, `minutes`, `level`, `n` and `of` (lesson n of m) |
| `places` | `id`, `label` (18 characters or fewer), `at` [x, y] grid cell, `size` [w, d, h]; no overlaps |
| `links` | pairs of place ids, drawn as dashed ground paths |
| `kinds` | token kinds with a legend `label` and `#rrggbb` `color` |
| `tokens` | starting tokens: `id`, `kind`, `at` (a place id) |
| `counters` | `id`, `label`, `count`: `{"kind": ..., "at": ...}` counts tokens, `{"status": "down"}` counts places |
| `steps` | `title`, `caption`, and changes: `add`, `move` {token: place}, `remove`, `turn` {token: kind}, `status` {place: ok, warn or down}; `focus` dims other places; `source` |
| `translations` | per language: every title, caption, label, plus `chrome` for the buttons |

[examples/replay-duplicates.json](examples/replay-duplicates.json) is a complete lesson with a
Tamil translation: a loader crashes, replays events and duplicates rows, then MERGE fixes it.
Confirm every `move`, `turn` and `remove` names a token that exists at that point; step 3 checks it.

## 3. Lint and check the states

```bash
python3 $X lint lessons/replay.json
python3 $X states lessons/replay.json
```

Expect 0 errors. `states` prints where every token is and every counter's value after each step:
verify each line matches what the caption says, because that table is exactly what the page
will show.

## 4. Build and look at it

```bash
python3 $X build lessons/replay.json -o replay.html
```

Open the page at phone portrait, phone landscape and desktop, and step through it. Check that
labels don't collide, tokens sit on the right block, the focused place stands out, and the
sideways layout keeps the diagram and the step text on one screen. If the
`artifact-emulator` skill or Playwright is available, screenshot `replay.html#step-N` at
390x844 and 844x390 and look at the images rather than trusting string checks.

## 5. Ship

The page is one file: publish it as an artifact, or drop it in any static host. `?lang=ta`
opens a translation, `#step-6` opens a step, arrow keys and Home/End move between steps, and
"Read all steps as text" is the transcript. After publishing, verify the live link opens on your phone at `#step-1` and the language
switch works.

## When it fails

| Failure | Fix |
|---|---|
| `move 'r1', which isn't on the scene` | It was removed or never added; check the earlier steps with `states` |
| `places ... overlap at grid cell` | Move one place's `at`, or shrink its `size` |
| `counter ... never changes` | Make it count something the steps change, or drop it |
| `caption under 6 words` | Write a full sentence that makes sense in the transcript on its own |
| `translation ta: missing ...` | Add the listed strings; the build refuses partial translations |
| Labels overlap in the picture | Leave a gap of 2 grid cells between places, or shorten labels |
| A token floats off its block | Give the place a larger `size`, since tokens are laid out on its top face |
