# Playbook: animated explainers and infographics like Well-Kept Secrets (December 2026)

[Well-Kept Secrets](https://well-kept-secrets.vercel.app/) by Dilum Sanjaya teaches security
through lessons that are each one illustrated isometric diagram, stepped through with Next: the
scene builds up, small messages travel along links, counters turn red or green, and short notes
appear beside the objects. Nothing found says its code or art is open source, so this kit copies
the **pattern**, not the page: `stepped-explainer`'s
[teardown](../plugins/top30-ui/skills/stepped-explainer/references/teardown.md) records what was
observed, inferred and not seen.

This playbook says which tool to reach for, which open-source projects the kit uses and why, and
the build-and-check loop.

## Pick the tool

| You want | Use | Where |
|---|---|---|
| A system that changes step by step (a payment, a breach, a pipeline retry) | `stepped-explainer` | top30-ui |
| Several lessons as a course with progress, search and cheat sheets | `visual-course` | top30-ui |
| One page of facts: steps, a list, a comparison, a hierarchy, SWOT, a chart | AntV Infographic skills | `./install.sh 117` |
| A long read with small playable demos, or a slide deck | `html-explainer` | `./install.sh 118` |
| A 15 to 60 second video of a lesson for Reels, Shorts or a talk | `stepped-explainer`'s `film.mjs`, then `ship-video` | top30-ui, top30-motion |
| A narrated explainer video in the flat UI style of tech channels: windows grow open, code types in, arrows draw, counters count, checks and crosses pop | `motion-explainer`, then `ship-video` | top30-motion |
| Someone to choose and run all of this | the `explainer-builder` agent | top30-ui |

## The open source behind it

| Project | Licence | What the kit takes |
|---|---|---|
| [Lucide](https://github.com/lucide-icons/lucide) | ISC | 118 icons, vendored with their licence, drawn on label pills and mapped onto each object's face in isometric perspective |
| [AntV Infographic](https://github.com/antvis/Infographic) | MIT | Catalog item 117: its syntax and creator skills, about 200 templates, rendered as editable SVG |
| [html-explainer](https://github.com/ds-vibe/html-explainer) | MIT | Catalog item 118, and the idea behind `shoot.mjs`: render the page, look at it, fix, repeat |
| [Playwright](https://github.com/microsoft/playwright) | Apache-2.0 | Drives a local Chrome for screenshots, collision checks and video |
| [FFmpeg](https://ffmpeg.org/) | LGPL/GPL | Turns the recording into H.264 MP4 and GIF |

Looked at and not used: Isoflow (MIT, a React isometric diagram editor) because its cloud icon
packs are under varying vendor terms and it needs React; zdog (MIT) because it hasn't changed
since 2022 and the kit's own SVG shapes cover the need; Motion Canvas (MIT) as a heavier
alternative for programmatic video that you can still use beside this.

## The loop

```bash
S=plugins/top30-ui/skills/stepped-explainer/scripts
python3 $S/explainer.py new lesson.json        # then write places, links, tokens, counters, steps
python3 $S/explainer.py icons lock             # find icon names
python3 $S/explainer.py lint lesson.json       # 0 errors before anything else
python3 $S/explainer.py states lesson.json     # every step's counters against its caption
python3 $S/explainer.py build lesson.json -o lesson.html
node $S/shoot.mjs lesson.html --out shots/     # every step, three sizes, collision checks, contact sheets
node $S/film.mjs lesson.html --format 9:16 --gif
```

`shoot.mjs` needs Playwright (`npm i -D playwright`) and a Chromium (`npx playwright install
chromium`, or it finds a local Chrome). `film.mjs` also needs ffmpeg.

### The video loop (motion-explainer)

For a narrated explainer video rather than a stepped lesson (the flat UI look of tech channels'
"how X works" and "top N tools" videos), write scenes instead of steps:

```bash
V=plugins/top30-motion/skills/motion-explainer/scripts
python3 $V/motion.py new -o video.json --format 16:9   # or 9:16, 1:1; --theme paper for light
python3 $V/motion.py lint video.json                    # frame bounds, timing, icons, narration fit
python3 $V/motion.py build video.json -o video.html     # plays in a browser; space, arrows, scrub bar
node $V/film.mjs video.html --check --out shots/        # settled frame of every scene, collision checks
node $V/film.mjs video.html -o video.mp4                # every frame seeked exactly, then H.264
python3 $V/motion.py script video.json -o video.srt     # narration timed to the scenes
```

Its [style notes](../plugins/top30-motion/skills/motion-explainer/references/style-notes.md)
record the motion grammar (how windows enter, how a verdict is shown, how a fix replaces a
mistake) as patterns with timings, watched in one such video on 2026-12-19; no artwork, logos,
music or script were copied.

## What makes it look illustrated rather than schematic

- Give every place the shape it is: laptop, phone, cloud, vault, queue, bucket, gateway, server,
  building, person, not a grey box.
- Give every place an icon and a named colour; keep three or four colours per lesson, and use the
  red and green only for the counters and notes that mean bad and good.
- Use the `paper` theme for a warm editorial page, the default for a cool technical one.
- Let the scene build up: `appear` places on the step they matter, so step 1 shows a few objects.
- Notes are six words or fewer and sit on the object they're about.
- Leave two grid cells between places; notes stack above their place and labels sit below it.

## Checks a person still does

`shoot.mjs` fails on overlapping pills, clipped labels, sideways scrolling and console errors.
It can't tell whether a token sits on the wrong block, whether the focused object stands out,
whether the colours fight, or whether the story makes sense. Read the contact sheet for each size,
step through on a real phone, and read the transcript aloud once.

## Using it at work

The pages make no network calls and work offline. AntV's creator skill loads its library from a
CDN at view time (pin the version). A video or page about your firm's systems is still internal
material: build from synthetic names and numbers, and check what your firm allows before sharing
it outside.
