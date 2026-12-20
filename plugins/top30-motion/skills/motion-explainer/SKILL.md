---
name: motion-explainer
description: Make a short motion-graphics explainer video from a JSON scene list - the flat dark UI style of tech explainer channels - where app windows grow open, code and lists arrive line by line, arrows draw between cards, counters count up, checkmarks and crosses pop, rows highlight red, windows tint and slide aside, and node graphs draw edge by edge. Builds one self-contained HTML page that plays it, checks every scene for overlaps and cut-off text, films it frame by frame to an MP4 (16:9, 9:16 or 1:1) with an optional voiceover, and writes the narration as SRT. Use for "make an explainer video", "animate how X works", "a ByteByteGo-style video", a YouTube or Shorts explainer of a tool, pipeline or idea, or turning a stepped explainer into a film. Not for 3D scenes (stepped-explainer), maths (Manim) or a brand launch film (motion-director).
---

# Motion explainer

Explainer channels tell a technical story with a small kit: a card or window enters, something
happens to it, an arrow says what follows. This skill is that kit as a JSON spec and a player.
You write scenes; `motion.py` places, times and lints them; `film.mjs` checks every scene and
films the page one exact frame at a time, so the video is smooth on any machine.

```bash
M="python3 ${CLAUDE_PLUGIN_ROOT}/skills/motion-explainer/scripts/motion.py"   # or this folder's scripts/
F="node ${CLAUDE_PLUGIN_ROOT}/skills/motion-explainer/scripts/film.mjs"
```

Needs Python 3.9+, Node 18+, Playwright (`npm i -D playwright`, or global) with Chromium or a
local Chrome, and ffmpeg. `examples/retry-safe-loads.json` is a full 7-scene, 54-second video
that uses most of the kit; read it before writing your first spec.

## Steps

### 1. Write the story before the spec

One idea, 4-8 scenes, 30-90 seconds. Each scene gets one
sentence of narration (`say`) and one change on screen: a problem appears, the fix replaces it,
the result is counted. Open on a title, end on the takeaway (a checklist, a badge, one line).
*Check:* you can read the `say` lines aloud in order and they make the whole argument.

### 2. Start a spec and fill it in

`$M new -o video.json` (add `--format 9:16` for Shorts or Reels, `--theme paper` for a light
look), then `$M icons` for icon names and `$M icons data` to search them.
*Check:* every scene has `say` and `items`; ids are unique within each scene.

### 3. Lint until clean

`$M lint video.json`
*Check:* `0 errors`. Errors: items outside the frame, actions before an item
enters or after its scene ends, arrows to missing ids, unknown types, styles, icons and tones, and
a fixed `duration` too short for its `say` (scenes otherwise stretch to fit it at 2.6 words a
second). Warnings: items that overlap where they start (a later `move` or `exit` may clear
them; step 5 judges the settled frame), more than 9 items in a scene, over 60 words of narration, over 14 code lines
or 10 rows, long window titles and on-screen text over 70 characters.

### 4. Build and watch it

`$M build video.json -o video.html`, open it in a browser. Space plays,
arrow keys step scenes, the bar scrubs.
*Check:* each scene says what its `say` line says, with nothing on screen you have to explain.

### 5. Check every scene

`$F video.html --check --out shots/`
*Check:* `0 errors` and exit 0. It renders each scene's settled frame (just before it fades),
fails on items outside the frame, text cut off inside a card, visible items overlapping by more
than 8%, a stage that doesn't fit the window, and console errors, and writes `shots/contact.png`.
Open the contact sheet: the checks catch collisions, not a weak story.

### 6. Look at moments that move

`$F video.html --stills 6.5,14.2,26 --out shots/` for frames
mid-animation (a window growing, a counter mid-count, an arrow half drawn).
*Check:* nothing jumps, flashes or lands on top of something else.

### 7. Film it

Draft: `$F video.html -o draft.mp4 --scale 0.5`. Final:
`$F video.html -o video.mp4` (1920x1080 at 30 fps for 16:9; `--fps 60`, `--from 10 --to 20`
for a part, `--audio voice.mp3` to mux a voiceover, `--gif` for a GIF too).
*Check:* `ffprobe -v error -show_entries stream=width,height,codec_name -of csv=p=0 video.mp4`
prints `h264,1920,1080` (or your format's size), and a sheet of
`ffmpeg -i video.mp4 -vf fps=1/4,scale=480:-1,tile=4x4 sheet.png` looks right.

### 8. Narration and delivery

`$M script video.json -o video.srt` writes each scene's `say` as
SRT timed to the scenes: a script to record against, or captions. Record or synthesise the
voice, then film with `--audio`. For platform files and loudness use `ship-video`
(`ship.py run --in video.mp4 --preset shorts --subs video.srt`).
*Check:* `ship.py check` passes.

## The spec

Top level: `title`, `format` (`16:9`, `9:16`, `1:1`), `theme` (`ink` dark, `paper` light),
`brand` (small text top right), `scenes`.

A scene: `say`, `items`, optional `duration`, `caption` (a lower-third line), `fade`, and
auto-layout: `layout` (`row` or `column`) places items that have no `at` evenly around the
centre, `gap` sets the space, `connect: true` draws arrows between them in order, `x`/`y` shift
the group.

Every item: `type`, `id`, `at` ([x, y] centre in frame pixels), `size` ([w, h]), `enter` (seconds
into the scene; default one after another), `style` (how it enters: `grow`, `fade-up`, `pop`,
`fade`, `slide-left`, `slide-right`, `draw`, `none`), `tone`, `then` (actions).

| Type | Fields |
|---|---|
| `title` | `text`, `sub`, `repo`, `stars` (counts up), `stars_from` |
| `window` | `title`, `icon`, `body`, `footer` {`from`, `to`, `prefix`, `suffix`, `tone`} (counts up) |
| `card` | `label`, `icon` (a file card) |
| `agent`, `person`, `icon` | `label`, `icon` (a tile; agent is orange, person amber) |
| `arrow` | `from`, `to` (item ids), `label` (draws between live boxes, follows moves) |
| `graph` | `nodes` [{`id`, `label`, `at` relative to the graph centre, `tone`}], `edges` [[a, b]], `gap` |
| `counter` | `from`, `to`, `prefix`, `suffix`, `label`, `count_for` (seconds) |
| `badge`, `bubble`, `text` | `text`, `icon` |
| `chips` | `items` [text or {`text`, `icon`, `tone`}] |

Window bodies (`body.type`): `code` (`lines`, highlighted), `list` (`items` with `icon`,
`value`, `bar` 0-1, `tone`), `checklist` (`items` with `state` `done`/`missing`, `note`),
`table` (`columns`, `rows`), `input` (`text`, typed out), `tree` (`items`, indented with two
spaces, folders end in `/`, `mark` `x`/`check`), `text`, `chat` (`you` typed, `reply` lines).
Rows arrive one after another; `gap` sets the stagger.

Actions (`then`: [{`do`, `at`, ...}], `at` in scene seconds): `check`, `cross` (corner mark),
`tint` (`tone`; the window takes the colour), `highlight` (`rows`, `tone`), `strike` (`rows`),
`move` (`to` [x, y], `scale`), `dim`, `exit`, `focus` (glow, `tone`).

Tones: green, red, amber, blue, violet, teal, orange, pink, muted. Icons: 142 from Lucide (ISC).

## Style rules that make it read

- One thing moves at a time; give the eye 0.5-0.8 s between entrances (the default hold is 0.7).
- Colour is meaning: red for the problem, green for the fix, one accent otherwise.
- Show, then count: the duplicate rows turn red, then the counter says how many.
- Replace, don't stack: shrink the old window aside (`move` with `scale` 0.75) before the new
  one enters.
- Text on screen is what the narration doesn't say: labels, code, numbers. Never subtitles of
  the voice inside a card.

`references/style-notes.md` has the motion grammar this follows, with timings.

## When it fails

| Symptom | Fix |
|---|---|
| `sits partly outside the frame` | Move `at`, shrink `size`, or use `layout` so it centres; 9:16 is only 1080 wide |
| `overlaps` | More `gap`, a `column` layout, or `exit` the old item before the new one enters |
| `text cut off` in `--check` | Fewer or shorter lines, or a taller `size`; code wider than ~48 characters needs a wider window |
| `narration needs about N s` | Cut words from `say`, or drop or raise the scene's `duration` |
| Action does nothing | Its `at` is before the item's `enter` or after the scene ends (lint says which) |
| `Playwright isn't installed` | `npm i -D playwright`; `npx playwright install chromium` or `--chrome /path/to/chrome` |
| Video is choppy | It can't be: frames are seeked, not recorded. Check the player instead with `--stills` |
| Film is slow | `--scale 0.5` for drafts; a minute of 1080p takes about 1.5 minutes on two cores |

## Don't

- Don't copy another channel's artwork, logo, characters, music or script. The motion grammar
  is free to use; their videos are not.
- Don't put real company names or customer data on screen without permission; use invented
  tables and ids.
- Don't skip step 5 because the page looked fine in your browser: the check runs at the exact
  output size.
