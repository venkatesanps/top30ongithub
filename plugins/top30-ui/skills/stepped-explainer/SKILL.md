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
| `lesson` | `title`, `promise`, `minutes`, `level`, `n` and `of` (lesson n of m), optional `next` {`title`, `href`} for the last step's button, optional `goals` (2-6 of {`text`, `step`}: a "You'll learn" list that ticks off as the reader reaches each step) |
| `places` | `id`, `label` (18 characters or fewer), `at` [x, y] grid cell, `size` [w, d, h], `shape` (box, slab, cylinder, server, tower, person, building), optional `color` and `appear` (the step it first shows, so the scene builds up); no overlaps |
| `links` | `id`, `a`, `b`, optional `style` (solid or dashed), `appear` and starting `state` (open, locked, broken) |
| `kinds` | token kinds with a legend `label`, a `color` and an optional `dark` colour |
| `tokens` | starting tokens: `id`, `kind`, `at` (a place id) |
| `counters` | `id`, `label`, `count` (`{"kind", "at"}` counts tokens, `{"status": "down"}` places, `{"link": "locked"}` links), `format` (number, fraction with `of`, yesno), `good` (zero, nonzero, max) for the green or red edge, and `from` (a dash before that step) |
| `steps` | `title`, `caption`, and changes: `add`, `move` {token: place}, `remove`, `turn` {token: kind}, `status` {place: ok, warn or down}, `link` {link: open, locked or broken}; `flow` (links with messages travelling along them this step), `notes` ([{`at`, `text`, `tone`: info, good, warn or bad}], six words or fewer), `card` (a recap scorecard: `title` and 2 to 6 `rows` of `label`, `verdict` and `tone`), `focus` dims other places, `source` |
| step extras | `short` (1-3 word label shown on the current step chip), `kind` (concept, how, depth, example, problem, tradeoff, recap: a tag on the step panel), `more` (a second paragraph), `zoom` (1-3: the camera eases in on the `focus` places), `blocks` (up to 2 of: `{"type": "callout", "tone": "tip"/"insight"/"warning", "text"}`, `{"type": "number", "value", "text", "source"}`, `{"type": "strip", "label", "items": [{"text", "kind"}], "axis": "left|right"}`, `{"type": "code", "lines"}`). Captions, `more` and callouts accept `**bold**`, `*italic*` and `` `code` `` |
| `translations` | per language: every title, caption, note, card, label and counter, plus `chrome` for the buttons |

[examples/replay-duplicates.json](examples/replay-duplicates.json) is a complete lesson with a
Tamil translation: a loader crashes, replays events and duplicates rows, then MERGE fixes it. It uses
shapes, a person who appears at step 7, a broken link, flows, notes, all three counter formats and a
recap scorecard on the last step.
Confirm every `move`, `turn` and `remove` names a token that exists at that point; step 3 checks it.

Step extras, goals, zoom and the embedded layout were added after a REA teardown of a second
course by the same author, [OS Visualized](https://os-visualized.vercel.app/); see
`visual-course/references/teardown.md`. The `visual-course` skill puts many lessons in one course site.

## 3. Lint and check the states

```bash
python3 $X lint lessons/replay.json
python3 $X states lessons/replay.json
```

Expect 0 errors. `states` prints where every token is, every counter's value and tone, the flows and
the notes after each step:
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
opens a translation, `#step-6` opens a step, arrow keys and Home/End move between steps, the
scene has replay, pause and full-screen buttons, the moon button switches light and dark, and
"Read all steps as text" is the transcript. After publishing, verify the live link opens on your phone at `#step-1` and the language
switch works.

## Studying a reference explainer with REA

To see how someone else's stepped explainer behaves before writing your own, let
[REA](https://github.com/morluto/rea) (free, MIT, runs on your computer) click through it:

```bash
R=plugins/top30-ui/skills/stepped-explainer/scripts/rea_steps.py
python3 $R scenario https://example.com/lesson --steps 10 --viewport 390x844 -o phone.json
npx -y rea-agents@7.0.0 capture-browser-scenario phone.json --json > phone.out.json
python3 $R extract phone.out.json phone/
```

You get `phone/step-01.png` onward and `steps.md` with the text on screen at each step. The Next
button is found with `button:has-text("Next")`; pass `--next-css` if the page names it otherwise.
Repeat at `844x390` and `1280x900` for sideways and desktop. Record what you saw in a teardown
(observed, inferred, not seen), and take the pattern, never the text or art.

## When it fails

| Failure | Fix |
|---|---|
| `move 'r1', which isn't on the scene` | It was removed or never added; check the earlier steps with `states` |
| `places ... overlap at grid cell` | Move one place's `at`, or shrink its `size` |
| `counter ... never changes` | Make it count something the steps change, or drop it |
| `caption under 6 words` | Write a full sentence that makes sense in the transcript on its own |
| `translation ta: missing ...` | Add the listed strings; the build refuses partial translations |
| Labels overlap in the picture | Leave a gap of 2 grid cells between places, or shorten labels |
| REA's click times out on step 2 | The Next button has another label: find it in `step-01.txt` and pass `--next-css` |
| A token floats off its block | Give the place a larger `size`, since tokens are laid out on its top face |
| `flow on link ..., which isn't visible yet` | Give the link and both its places an `appear` no later than that step |
| A place's label hides behind another block | Move the places apart; labels draw on top, but blocks still hide tokens and notes |
