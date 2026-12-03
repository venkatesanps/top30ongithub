# Design study: https://www.zeromark.io/

Probed 2026-12-03 at 1440×900 with `design_probe.js`. This is a list of rules to build your own page with. It holds no copy, images, logos or code from the source.

## Palette by role

| Role | Value |
|---|---|
| `--bg` | `#faf7f0` |
| `--surface` | `#fffdf8` |
| `--line` | `#e2dacb` |
| `--text` | `#1c1917` |
| `--text-2` | `#44403c` |
| `--text-3` | `#6a645c` |
| `--accent` | `#2f4fd6` |
| `--accent-strong` | `#233fb3` |

The accent is yours (`#2f4fd6`), not the source's: the palette's neutrals are a rule, its accent is part of its identity.

## Type

| Element | Family | Size | Weight | Line height | Tracking | Case |
|---|---|---|---|---|---|---|
| h1 | Akmorn Grotesque | 62px | 700 | 64.48px | -1.86px | none |
| h2 | Space Grotesk | 24px | 700 | normal | -0.24px | none |
| h3 | Space Grotesk | 22px | 700 | normal | normal | none |
| p | Space Grotesk | 16px | 700 | normal | normal | none |

Eyebrow labels above headings: IBM Plex Mono, 14px, tracking 1.96px, uppercase, in the accent colour.
Display to body ratio: 3.9×. Large, tight display type over small, calm text is most of the look.

## Components

- **Primary button:** radius 999px, padding 14px 26px, 15px/700, filled accent, white text, one per section.
- **Pills:** radius 999px, padding 8px 16px, 1px hairline border, page-colour fill.
- **Cards:** radius 14px, border 1px solid rgb(226, 218, 203), padding 22px 22px 20px, no shadow, surface fill.

## Layout

- A 2-column grid of 4 with a 16px gap.
- Narrow text measure: max widths around 633.209px, 696.06px, 672px.
- Breakpoints: 360px, 520px, 640px, 641px, 700px, 701px, 900px.
- 4 top-level sections; tall scroll-told sections hold 6 canvases.

## Motion

- 13 CSS keyframe animations; easings: cubic-bezier(0.45, 0, 0.55, 1), cubic-bezier(0.32, 0.72, 0, 1), cubic-bezier(0.2, 0.9, 0.2, 1), cubic-bezier(0.2, 1.7, 0.4, 1), cubic-bezier(0.22, 1, 0.36, 1).
- Reduced motion handled: yes.
- 6 canvases: if any are animated, run `motion-forensics` before rebuilding them.

## Leave out

- **Brand words:** Zero Mark, ZeroMark. Use your own name and copy.
- **Assets from:** www.zeromark.io. Use your own images and icons.
- **Licensed or unknown fonts:** Akmorn Grotesque, Akmorn Grotesque Bold. Substitute an open font with similar metrics.
- **Open fonts you may use:** IBM Plex Mono, Instrument Sans, Source Serif 4, Space Grotesk (load them from Google Fonts or self-host).
- **Class prefixes and keyframe names:** zm-. Write your own CSS; don't paste theirs.

Check the page you build: `python3 study_report.py lint page.html design.json`.
