---
name: visual-course
description: Turn many stepped-explainer lessons and a folder of cheat-sheet posters into one course site - header with Tutorials and Reference tabs, chapter sidebar with progress rings, search across lessons, steps and sheets, light/dark, #/lesson/step links, and each lesson's animated isometric scene beside a step panel with type tags, callouts, stats, timelines, code and a "You'll learn" checklist. Modelled on a REA teardown of OS Visualized. course.py lints the course and every lesson and builds a static folder with no framework or network calls. Use for "make a course", "tutorial site", "put my lessons together", "interactive course like OS Visualized", "visual tutorials plus infographics", "/visual-course".
---

# visual-course

A course is a short JSON file that lists chapters, the lesson specs in each one, and optionally a
folder of posters. `scripts/course.py` builds one static folder: `index.html` (the course
shell), `lessons/*.html` (each a `stepped-explainer` page) and `reference/` (the posters). What
it copies from OS Visualized, and what it leaves out, is in
[references/teardown.md](references/teardown.md).

It needs the `stepped-explainer` skill next to it (same plugin). Lessons are ordinary
stepped-explainer specs, and the step extras (`short`, `kind`, `blocks`, `zoom`, `goals`) are
documented in that skill.

`V` below is `python3 "${CLAUDE_PLUGIN_ROOT}/skills/visual-course/scripts/course.py"` and `X` is
`python3 "${CLAUDE_PLUGIN_ROOT}/skills/stepped-explainer/scripts/explainer.py"`.

## 1. Plan the course

List the chapters and, under each, 1-12 lessons. Each lesson teaches one idea in 3-12 steps.
For every lesson write the promise and 2-6 goals, each tied to the step where it is met. Decide
which sheets go in Reference, for example the output of
`poster.py series notes/ -o notes/out` from cheatsheet-poster. Check that no two lessons answer
the same question; if they do, merge them.

## 2. Write the specs

```bash
$V new course.json
$X new lessons/first-lesson.json
```

`course.json` holds:
- `title` and `subtitle`;
- `chapters`, each `{title, icon, lessons: [relative paths]}` (icons: book, chart, cpu, db,
  flow, gear, layers, lock, search, shield);
- optionally `reference`, as `{title, subtitle, dir}`, where `dir` is a folder of `.svg`, `.png`
  or `.jpg` sheets, such as the `out/` folder of `cheatsheet-poster series`.

Lesson numbers, chapter names and "next lesson" links are filled in at build time, so don't set
them by hand.

Give steps a `kind` so readers can see the arc: concept, then how, then problem or example, then
recap. Use `zoom` (1.4-1.8) on steps whose `focus` is one or two places. Put a source on every
`number` block. Verify each lesson on its own with `$X states lessons/first-lesson.json`: every
line should match its caption.

## 3. Lint

```bash
$V lint course.json
```

It runs the stepped-explainer lint on every lesson, and checks for missing files, duplicate
lesson IDs and titles, empty chapters, unknown icons and an empty reference folder. It also
warns about lessons with no goals. Expect 0 errors, and fix the warnings before you build.

## 4. Build and look

```bash
$V build course.json -o site
cd site && python3 -m http.server 8000 --bind 127.0.0.1   # then open http://127.0.0.1:8000
```

Open it over http rather than as a file, because some browsers block the lesson-to-shell
messages on `file://`. Then check the page:
- click through one whole lesson, and confirm that the camera eases in on zoom steps and the
  goals tick off;
- on the last step, Next should open the next lesson;
- the sidebar ring should fill when a lesson is finished;
- searching for a step title should jump to that step;
- the Reference tab should show every sheet;
- try 1440px and phone widths, and both themes.

Run it until nothing looks off.

To publish, upload the `site` folder to any static host, such as GitHub Pages or a Claude
artifact with its files.

## When it fails

| Failure | Fix |
|---|---|
| "needs the stepped-explainer skill" | Install the whole `top30-ui` plugin; the course reuses its lesson engine. |
| A lesson file not found | Paths in `chapters[].lessons` are relative to `course.json`. |
| Progress doesn't save | The browser is blocking storage (private window). The course still works, it just forgets. |
| Next on the last step does nothing | Open the site over http. On `file://` the lesson can't message the shell. |
| Labels look huge on a zoom step | Lower `zoom` to 1.4-1.6, or focus on two places instead of one. |
| Reference tab missing | Add `reference.dir` with at least one `.svg` or `.png`; lint names the problem. |

## Don'ts

- Don't copy another course's art, lesson text, colours or branding. Rebuild the idea.
- Don't put numbers in captions or stats without a `source`.
- Don't call a lesson done until you've clicked through every step in the built site.

Example: [examples/data-in-motion/](examples/data-in-motion/). It has two chapters, a new
six-step lesson using every step extra, the stepped-explainer replay lesson, and three
cheat-sheet posters in Reference. The built site is in `site/`.
