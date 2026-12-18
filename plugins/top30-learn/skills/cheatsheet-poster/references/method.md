# The cheat-sheet method

Notes from studying an 18-sheet "AI complete notes" infographic series (Adarsh Chetan, posted on
LinkedIn and X): a cover plus sheets on generative AI, AI vs ML vs DL, generative models, LLMs,
tokens, embeddings, transformers, prompting, decoding, RAG, advanced RAG, fine-tuning, function
calling, agents, multimodal AI and evaluation. What follows is the layout grammar in our own words.
Nothing here reuses its text or artwork.

## The grammar

| Element | What it does | In poster.py |
|---|---|---|
| Number + two-part title, two colours, wavy underline | Says where you are in the series and the topic's two halves ("RAG + Architecture") | `number`, `title: [a, b]`, `theme.title1/2` |
| Corner number badge | Lets a reader find a sheet in a carousel or a printed stack | drawn from `number` |
| One-line promise in a highlighter pill | The question the sheet answers | `subtitle` |
| Numbered panels, circled numbers, tinted title band | A reading order you don't have to think about | every panel, numbered in row order |
| Pastel fill per panel, stronger border in the same hue | Panels separate without heavy lines; colour cycles so neighbours differ | `PALETTE`, `mix()` |
| Panel 1: definition plus a dashed "Key idea" callout with a bulb | The one sentence to remember, on top | `bullets` + `key` |
| Panel 2: green check list | Benefits scan in seconds | `checks` |
| Flow strip: 3-6 coloured boxes, title, icon, one line, arrows, optional loop back | The process, left to right | `flow` (+ `loop`) |
| Tables with a tinted header and an icon column | Types, options, metrics side by side | `table` (+ `icons`) |
| Formula box with "what each symbol means" bullets | The math without a textbook | `formula` + `notes` |
| Bad vs good boxes, red X and green tick | Shows a rule by example | `compare` |
| Dark code block | Real schema or command | `code` |
| Real-world application tiles | Ties the concept to work | `icons` |
| Red-X challenges, green-tick best practices / takeaways | Ends on what to do | `checks` with `tone` |
| Footer pill | Series identity on every sheet | `footer` |

Rhythm: the first row answers *what* and *why*, the middle shows *how* (flow, architecture,
example), the lower rows compare and quantify, and the last row says what to remember or do.
Sheets are about 2:3 portrait, so they fit a phone screen and a carousel slide.

## What a series needs that a single sheet doesn't

The reference set also shows how a series slips when sheets are made one at a time. These are
the checks `poster.py series` runs:

- **Numbering.** Two sheets can end up with the same number and another number gets skipped.
  S01 flags duplicates and S02 flags gaps.
- **Copy-paste between sheets.** A table made for one topic, such as re-ranker models or
  "when to use what", can land on an unrelated sheet, and the same model table or
  planning-strategies table can appear on several sheets. S03 flags panels that are identical
  across sheets unless they're marked `reuse`.
- **Facts that date.** Model lists ("GPT-4o, Claude 3, Gemini 1.5") are out of date within a
  year. P11 asks for an `as_of` date on any sheet that names models.
- **Unsourced numbers.** Ranges like chunk sizes or parameter percentages are useful, but only
  with a source. P10 asks for `sources`.
- **Typos in dense text.** P17 catches doubled words. The reviewer agent reads for the rest.

## When not to use it

- One idea with one diagram: use `explainer-figures`.
- A hand-drawn, warm summary of a talk: use `sketchnotes`.
- A topic map with no order: use `mindmap`.
