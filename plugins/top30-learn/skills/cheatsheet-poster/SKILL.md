---
name: cheatsheet-poster
description: Make numbered cheat-sheet posters - one topic per portrait sheet, broken into 6-14 numbered panels (definition with a key-idea callout, why-it-matters checklist, a flow strip with icons, comparison tables, a formula box, good-vs-bad prompts, code, takeaways) under a two-tone "N. TOPIC + TOPIC" header - and whole numbered series with a cover and contents page. Claude writes a JSON spec; poster.py lints it (word budgets, text too wide for its box, broken tables, unbalanced rows, numbers with no sources, model names with no as-of date, duplicate or missing series numbers, panels copy-pasted across posters) and renders deterministic SVG and PNG. Optional REA visual diff between versions. Use for "/cheatsheet", "cheat sheet", "concept poster", "infographic notes", "one-page notes series", "explain X as an infographic", "AI notes like the LinkedIn carousels".
---

# cheatsheet-poster

A cheat-sheet poster teaches one topic on one portrait sheet. It works because every sheet in
a series repeats the same grammar, so readers know where to look: the number and two-part title
on top, a one-line promise under it, then numbered panels that go from *what* to *why* to *how*
to *compare* to *remember*. The method and what the linter checks are in
[references/method.md](references/method.md); the panel kinds are in
[references/panels.md](references/panels.md).

Studied from a popular 18-sheet "AI complete notes" infographic series (Adarsh Chetan). The layout
grammar is general; no text, artwork or branding from it is used here.

`P` below is `python3 "${CLAUDE_PLUGIN_ROOT}/skills/cheatsheet-poster/scripts/poster.py"`.

## 1. Plan the sheet

Write the arc before any panel: the question the sheet answers (that's the subtitle), then
6-14 panels in this order, skipping what the topic doesn't need:

1. **What is it?** bullets plus a key-idea callout
2. **Why it matters** checks
3. **How it works** a flow strip of 3-6 steps, with a loop label if it repeats
4. **Options or types** a table (3-5 columns, at most 9 rows)
5. **The math or the example** a formula with notes, code, or a worked flow
6. **Traps** checks with `"tone": "bad"`, or a weak-vs-strong `compare`
7. **Key takeaways** checks

Check: each panel answers a different question. If two panels could swap titles, merge them.
For a series, number the sheets first and check that no two sheets share a panel (`P series` flags it).

## 2. Write the spec

```bash
$P template > 01-topic.json          # full starter
$P template --kind flow              # one panel of a kind
```

Rows hold 1-3 panels; `span` sets relative width. Put every source in `sources` and add
`"as_of": "YYYY-MM"` when the sheet names models, prices or products. Facts come from the user's
material or a named source, never from memory alone. Verify each number against its source before
you render.

## 3. Lint until clean

```bash
$P lint 01-topic.json
```

Errors exit 1 and block `render`. Make sure warnings are fixed or deliberate: P04 (too many words)
is the one that matters most, since a cheat sheet that needs reading isn't one. Run it until it
shows 0 errors.

## 4. Render and look

```bash
$P render 01-topic.json -o 01-topic.svg --png
$P series notes/ -o notes/out --png  # every sheet + cover.svg, after series checks
```

PNG uses rsvg-convert or headless Chrome, whichever exists. Open the PNG and look for: a row
with one short panel (P15 info), text touching a border, a flow strip too cramped to read, and
an icon that doesn't match its step. Fix the spec and re-render until it passes that look.

## 5. Diff versions with REA (optional)

When updating a published series, compare old and new renders pixel by pixel with
[REA](https://github.com/morluto/rea) (`rea-agents`):

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/cheatsheet-poster/scripts/rea_snap.py" snap notes/out -o snaps/new
python3 "${CLAUDE_PLUGIN_ROOT}/skills/cheatsheet-poster/scripts/rea_snap.py" diff snaps/old snaps/new
```

It serves the SVGs on 127.0.0.1, drives headless Chrome over a loopback DevTools port, and
uses `rea capture-web-screenshot` and `rea compare-web-screenshots`. Expect `identical` for
sheets you didn't touch; any other sheet that changed is a regression to explain. REA comes
through npx on first use, so ask the user before the first run.

## When it fails

| Failure | Fix |
|---|---|
| P09 text too wide for its box | Shorten the title or word, raise the panel's `span`, or drop a table column. |
| P15 one panel in a row is much shorter | Move a panel into that row's short side, or give the tall one more `span`. |
| P16 sheet taller than 2x its width | Split into two numbered sheets; past 2:1 it stops reading as one sheet. |
| P10 / P11 no sources or as-of date | Add `sources` and `as_of`; if you can't name a source, cut the number. |
| S01 / S02 duplicate or missing number | Renumber files and `number` fields; the cover's contents follow. |
| S03 panel repeated from another sheet | Rewrite it for this topic, or mark `"reuse": true` if it is meant to repeat. |
| PNG step says no renderer | Install nothing: open the SVG in a browser, or run on a machine with Chrome. |
| `rea_snap.py` REA error | Run `npx -y -p node@26 -p rea-agents@6.10.1 -- rea doctor`; it needs Node 22.23+/24.22+ (npx fetches node@26). |

## Don'ts

- Don't copy another series' text, mascot, layout art or handle. Credit the idea, write your own.
- Don't put more than ~75 words in a panel; cut to the phrase.
- Don't state a number without a source on the sheet.
- Don't call a sheet done until you've looked at the PNG.

Example series (three sheets and a cover, all lint clean):
[examples/ai-eng-notes/](examples/ai-eng-notes/). The read-only `cheatsheet-reviewer` agent
checks a finished series against its sources.
