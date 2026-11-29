# Snowflake Interview Handbook, visual edition

A study and rehearsal page for the *Snowflake Engineer, Lead Data Engineer & Architect Interview
Handbook* (version 6.0, last verified 25 November 2026). The full text is the
[PDF](snowflake-interview-handbook-v6.pdf); the page turns it into something to prepare and
present from.

<img src="preview.jpg" alt="The chapter map: 35 tiles coloured by competency, with question counts and a role filter" width="640">

**Open it:** download [`index.html`](index.html) and open it in a browser (GitHub shows `.html`
files as code). It is one self-contained file: all 272 questions are inside it, and it works
offline apart from the web fonts.

## What's in it

| View | What it does |
|---|---|
| **Map** | All 31 chapters and 4 appendices as tiles: question count, a bar of the competencies tested (Core, Hands-on, Scenario, Architect, Leadership) and how many you've marked "got it". A role filter (Senior Engineer, Lead Data Engineer, Architect) dims the chapters outside that focus. |
| **Chapter** | A whiteboard diagram for the big idea, three talking points to say while you draw it ("Say it in 30 seconds"), then every question with its tag, answer, SQL (with Copy) and the follow-up interviewers usually ask. Tick *Quiz me* to hide answers until you reveal each one. |
| **Practice** | Shuffled flashcards by chapter, competency or role. *Timed, aloud* gives 60, 90 or 120 seconds per question and lights up the five parts of a strong answer (requirement, mechanism, design or SQL, failure modes, measure) as the clock runs. Rate each answer *Got it*, *Shaky* or *Missed*, then drill only the shaky ones. Keys: space, 1, 2, 3, →. |
| **How to answer** | Chapter 30's seven-step answer framework drawn as a path, the role expectations, and a short routine for presenting a diagram. |

Thirteen diagrams cover chapters 1, 3, 4, 6, 7, 8, 11, 12, 13, 14, 19, 22 and 30 (chapters 20 and
26 reuse the pipeline and Cortex diagrams): the three-layer architecture, pruning, scale up versus
out, slow-query triage, the three ingestion paths, Streams + Tasks versus Dynamic Tables, the role
hierarchy and policies, Time Travel to Fail-safe and regional DR, where credits go, the Cortex
suite, replay-safe SCD Type 2, the three caches and the answer framework. Every fact in them and in
the talking points comes from the handbook's own answers.

Ratings are kept in your browser's local storage only; *Clear my ratings* resets them.

## Caveats

- Independent study guide, not affiliated with or endorsed by Snowflake Inc. The handbook's SQL is
  illustrative and has not been run against a live account.
- The role focus is this edition's suggestion, derived from the handbook's role expectations; the
  presenting tips under *How to answer* are also this edition's, while the seven steps are the
  handbook's.
- Release-sensitive details (CoCo and CoWork names, Gen2 and Adaptive Warehouses, AI Guardrails) are
  as of the verification date; Appendix C lists the official pages to re-check.

## Rebuilding after a new handbook version

The page is generated from the PDF. In `src/`:

```bash
pdftotext -layout ../snowflake-interview-handbook-v6.pdf layout.txt   # poppler-utils
pip install pymupdf
python3 extract.py ../snowflake-interview-handbook-v6.pdf             # chapters, 272 tagged questions, tables, code
python3 refs.py                                                        # appendix B/C links (URLs wrap in the PDF)
python3 build.py && mv index.html ..                                   # inlines handbook.json into template.html
```

`extract.py` reads fonts to tell headings, tagged questions, answers, follow-ups, SQL and tables
apart, joins paragraphs across page breaks and stitches the one table that splits across pages
(22.2). Diagrams and talking points live in `template.html` (the `FIG` object), so check them
against the new text when the handbook changes.
