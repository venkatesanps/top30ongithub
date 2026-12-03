# Field guide home

A landing page for the kit that puts the newest guides first: data engineering in six cards,
the observability study guide, the tiny GPT, the interview handbook, Built to Settle and the
Snowflake query explainer. Published with the field guide at
https://venkatesanps.github.io/top30ongithub/home/ (after the next daily refresh).

**Design.** Studied from zeromark.io on 3 December 2026 with the `top30-ui` `site-study` skill:
warm paper background, hairline cards, mono uppercase labels above headings, one pill button per
section, a 2×2 grid, big mono counters, and a scroll-driven canvas scene. The brief and tokens
are in [`examples/site-study-zeromark/`](../../examples/site-study-zeromark/). The page keeps the
rules and none of the brand: our own accent (the field guide's cobalt `#2f4fd6`), open fonts
only (Space Grotesk, IBM Plex Mono), our own copy and images, and our own CSS. It passes
`study_report.py lint` against the source probe.

**The sorting scene.** Each square is a catalog item. Scroll and they move from a scatter into
the nine lists, then fill in with their status from the last daily check (cobalt OK, orange
needs attention, outlined checked by hand). The page loads `catalog.json` from this repo on
GitHub for live counts and falls back to a 2 December snapshot. It draws one still frame under
reduced motion and only runs a frame loop for the idle drift at the start.

**Update it.** New guide: add a card to the "Latest pages" grid (newest first, `new` class on
this week's) and use the guide's own preview image. Then:

```bash
python3 plugins/top30-ui/skills/site-study/scripts/study_report.py lint guide/home/index.html examples/site-study-zeromark/design.json
python3 tests/site_study/test_site_study.py
```
