# Site study: zeromark.io

The worked example for the `top30-ui` **site-study** skill and **site-cloner** agent's study
mode. zeromark.io is the same site `motion-forensics` was built from; this time the question
is its design language rather than its motion.

| File | What it is |
|---|---|
| `design.json` | `design_probe.js` run in the page at 1440×900 on 3 December 2026 |
| `design-brief.md` | the rules: palette by role, type, components, layout, motion, what to leave out |
| `tokens.css` | the same as neutral custom properties, with our accent (`--accent #2f4fd6`) |
| `study.json` | machine-readable brief |

Built from it: the [field guide home page](../../guide/home/).

Regenerate:

```bash
python3 plugins/top30-ui/skills/site-study/scripts/study_report.py brief examples/site-study-zeromark/design.json --out examples/site-study-zeromark --accent '#2f4fd6'
```

**What was kept:** the warm paper and ink neutrals, hairline 14px cards, 999px pill buttons and
tags, uppercase mono labels in the accent, a big display-to-body jump, a 2×2 feature grid, the
`cubic-bezier(0.22, 1, 0.36, 1)` ease with a 120 ms stagger, and the idea of a scroll-told
canvas scene with large mono counters.

**What was left out:** the name, logo, copy, images and product mockups; its licensed display
font (substituted with Space Grotesk); its vivid accent (we use the field guide's cobalt); and
all of its CSS and script: the page's CSS and canvas scene are written fresh, the scene on the
pattern of this kit's own `scroll-scene.js`.

Clone vs study: a full clone with the AI Website Cloner Template (catalog item 115) is for a
site you own. A copy of another company's site can't be published as yours; its rules can.
