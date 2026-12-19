# Teardown: OS Visualized (December 2026)

[OS Visualized](https://os-visualized.vercel.app/) by Dilum Sanjaya (@DilumSanjaya), who also
made Well-Kept Secrets, the course `stepped-explainer` was first modelled on. Its meta
description says it teaches operating systems in 55 animated lessons. No license was found, so
this file records structure and interaction only. No code, text, art or colours are reused.

## How it was examined

With [REA](https://github.com/morluto/rea) (`rea-agents` 6.10.1), driving headless Chrome over
a loopback DevTools port:

- `rea analyze-web-bundle` on `#/what-is-an-os/1`: two scripts, a 391-byte loader and one
  785,809-byte bundle (`assets/index-*.js`, sha256 `3ebf6eb6…`), with no source maps and no
  endpoints it could resolve. The bundle was then fetched once into an isolated folder as data
  (same hash) and read without being run.
- `rea capture-web-screenshot` of steps 1 and 4 at 1440x900.

## Observed

**Course shell.**
- Header: logo, course name, the tabs Tutorials, Playground, Exercises and Reference (the last
  three marked "soon" in the data), search with a Cmd-K hint, a language picker, a theme toggle
  and an author badge.
- Left sidebar: 10 chapters, each with an icon and a done/total count, collapsible lesson lists
  with status rings, and a Progress bar showing lessons done out of 55.
- Hash routes in the form `#/<lesson-id>/<step>`.

**Lesson view.**
- The title and a one-line summary, with breadcrumb chips on the right.
- One large isometric scene. Labelled slabs (Processes, Scheduling, Memory, I/O Devices) sit
  around a central OS block, joined by wires. Small tokens (P1, P2, P3) move along routes.
- **The camera zooms and pans per step.** Step 4 frames the CPU and scheduler. The data has
  `focus: [ids]` and `maxZoom` (1.6) on each step's scene.

**Step panel (right).**
- "Step k of N" and a coloured type tag. The tags are Concept, How it works, In depth, Example,
  Problem, Trade-off, Recap and In the works.
- A title, then one or two body paragraphs with `**bold**` key terms. A small renderer turns
  `**b**`, `*i*` and `` `code` `` into markup.
- `blocks` under the body:
  - callouts in three tones (Tip, Insight, Watch out), each with an icon;
  - named mini diagrams, such as a CPU timeline of time-slice chips;
  - a big-number stat ("1000s" plus a line of text);
  - code with a small syntax highlighter.

**"You'll learn" card.**
- The lesson's `goals`, each `{text, step}`, tick off as you reach their step (shown as "3/5").

**Bottom bar.**
- Lesson k of 55, minutes, the lesson title, numbered step chips (the current one widens to show
  a short label), and Previous and Next.

**Data model** (from the bundle's object literals):
- Chapters hold `{id, title, icon, lessons: [{id, title, steps}]}`.
- A lesson is `{id, title, summary, minutes, goals, steps}`.
- A step is `{short, kind, title, body: [paragraphs], blocks, scene: {entities, links, flows,
  focus, maxZoom}}`.
- Strings go through a translation function.

## What top30 took (rebuilt from scratch)

| Seen | Now in top30 |
|---|---|
| Step `kind` tag, `short` chip label, second paragraph, inline bold | `stepped-explainer` step fields `kind`, `short`, `more`, and a markdown-lite renderer |
| Callout, number and timeline blocks, code | `blocks`: `callout`, `number` (lint asks for a source), `strip`, `code` |
| Goals that tick off | `lesson.goals` and a "You'll learn" card; lint checks steps exist, are in order and that the last goal is near the end |
| Camera focus and zoom | `zoom` on a step with `focus`: the viewBox is computed at build time and eased in the page |
| Course shell, chapters, progress, search, hash routes | `visual-course`: sidebar, progress in the viewer's browser, search over lessons, steps and sheets, `#/lesson/step` |
| Reference tab ("soon" there) | The Reference tab shows `cheatsheet-poster` sheets, so tutorials and infographics live in one site |
| Scene on the left, step panel on the right | The embedded layout of `stepped-explainer` (`?embed`) at 1000px and wider |

## Not taken

- Its illustrated isometric objects (chips, RAM sticks, monitors) are art. `stepped-explainer`
  keeps its own simple shapes.
- Named bespoke mini diagrams. Our `strip` is one general block.
- The Playground and Exercises tabs (empty there too).
- The author badge and branding.
