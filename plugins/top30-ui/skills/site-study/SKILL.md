---
name: site-study
description: Study a website you admire and build your own page in its design language without copying its brand - read its tokens, type scale, components, layout and motion with a probe, write a design brief and neutral tokens.css, build your page with your own copy, then lint the result for leftover brand names, source assets, licensed fonts, pasted CSS and copied text. Use when the user wants pages "like" another site, "in the style of" it, or asks to clone a site they don't own. For a site they own, use the AI Website Cloner Template (item 115) instead.
---

# Site study

Cloning a site you own is a migration. Cloning someone else's is a copy of their brand, and it
can't go in a public repo. Most of what people like about a site is not the brand anyway: it's
a handful of rules (a warm paper background, a 4× jump from body to display type, mono labels
above headings, hairline cards, one button per section). This skill pulls the rules out, leaves
the brand behind, and checks you did.

Worked example: `examples/site-study-zeromark/` studies zeromark.io and rebuilds the kit's
field guide home page (`guide/home/`) from it.

## 1. Decide the mode

Ask whose site it is, unless the user said so.

- **The user's own site, or they have written permission:** full clone. Use the AI Website
  Cloner Template: `cd ~/site-cloner && claude`, then `/clone-website <url>`. Stop here.
- **Anyone else's site:** study mode, the steps below. Say so in one line.

Check: you can name the mode and why before probing anything.

## 2. Probe the page

Open the page in a visible browser tab at desktop size (1440×900 is the reference). Run
`scripts/design_probe.js` through a browser tool's "run JavaScript" or paste it into the DevTools
console, and save the returned JSON as `design.json`:

```bash
mkdir -p study && pbpaste > study/design.json   # or write the tool's result to the file
python3 -c "import json;d=json.load(open('study/design.json'));print(d['probe'],len(d['tokens']),'tokens')"
```

It is synchronous and read-only: no scrolling, timers, network or `getContext()`. Check that it
prints `design_probe/1` and a token count. Zero tokens is fine (some sites hard-code colours): the
report falls back to computed colours.

If the page has scroll-driven or canvas motion, also run the `motion-forensics` probe: this one
reads styles, not how motion is built.

## 3. Write the brief

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/site-study/scripts/study_report.py" brief study/design.json --out study --accent '#0f766e'
```

(Use the path inside this skill folder if `CLAUDE_PLUGIN_ROOT` isn't set.) It writes
`study/design-brief.md` (palette by role, type scale, components, layout, motion, what to leave
out), `study/tokens.css` (neutral names: `--bg`, `--surface`, `--line`, `--text`, `--accent`,
`--font-sans`, `--radius-card` ...) and `study/study.json`.

Pass `--accent` with the user's own colour: neutrals and rhythm are rules, a vivid accent is part
of an identity. Check the brief's **Leave out** list: brand words, asset hosts, licensed fonts,
class prefixes. The command prints any font to substitute.

## 4. Build your own page

Start from `tokens.css`. Write your own markup and CSS with your own class names, copy, images
and icons. Load only fonts the brief lists as open. Keep the structure the brief describes
(section order, grid columns, card and button shapes, label style, measure, easing), not the
words. Add reduced-motion handling if the brief says it wasn't found.

Never rebuild a sign-in, checkout or other page that could pass for the original.

Check: open the page at 1440×900 and 375×812 and compare the rhythm with the source screenshot.

## 5. Lint the result

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/site-study/scripts/study_report.py" lint path/to/page.html study/design.json
```

It exits 0 with `PASS` when the page has no brand words, no asset hosts from the source, no
licensed fonts it used, no reused class prefix or keyframe name, and none of its text samples of
three words or more. Fix every `FAIL` line; don't widen the rules to pass.

## 6. Hand over

Commit `design.json`, `design-brief.md` and `tokens.css` beside the page with a line naming the
source and the date probed. Report: the brief path, the page path, the lint result, and what you
changed on purpose (accent, display font substitute). Confirm with `git status` that the three
study files and the page are staged together, and that the lint from step 5 still passes.

## When it goes wrong

| Problem | Fix |
|---|---|
| Probe times out in a hidden or background tab | Bring the tab to the front, or set a 1440×900 viewport and run it again once the page has loaded; heavy canvas pages stall when hidden |
| `tokens` is empty | Fine: the palette comes from computed colours. Check `--bg` and `--text` in `tokens.css` look right against a screenshot |
| Palette has no `--accent` | The site is monochrome. Pick the user's accent and pass `--accent` |
| Brief lists the display font as licensed | Substitute an open grotesk with similar width (Space Grotesk, Instrument Sans, Schibsted Grotesk) and say so in the hand-over |
| Lint flags a brand word inside your own sentence | Reword the sentence. If it's a credit line you need (`design studied from ...`), put it in the README, not the page |
| Lint flags a class prefix | You pasted their CSS. Rename and rewrite the rules from the brief |
| `not a design_probe/1 result` | You saved the motion probe or a page dump. Run `design_probe.js` again |

## Rules

- Learn the rules; write your own code, copy and visuals. Reading a site's public CSS to
  understand it is fine; pasting it is not.
- No logos, wordmarks, product names, screenshots, images, icons or videos from the source.
- Open fonts only, loaded from their publisher or self-hosted with their license.
- Credit the inspiration in the README if you want to; the page itself carries only your brand.
