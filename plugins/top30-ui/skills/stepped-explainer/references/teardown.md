# Teardown: Well-Kept Secrets (December 2026)

[Well-Kept Secrets](https://well-kept-secrets.vercel.app/) by Dilum Sanjaya (@DilumSanjaya) is a
cybersecurity course: by its author's description, 80 lessons in 21 languages, from early ciphers
to RSA, elliptic curves, Bitcoin, quantum computers and post-quantum TLS. Nothing found says its
code or art is open source, so this file records the **interaction pattern only**: no copy,
lesson titles, art, colours or code from it are used in this skill.

The page renders everything in JavaScript. This teardown was made from its public text (page
title, meta tags, the text a search engine indexed and the author's post), **not** from a
rendered page, so it is labelled by what was seen.

## Observed (in the page's own text)

- **Course, chapter, lesson.** A header like "01. Chapter name / Lesson 1 of 4", then the
  lesson title, then three facts: minutes, level, number of steps.
- **One promise line** under the title: what you'll see, in one or two short sentences.
- **Live counters** above the diagram, each a short label and a value that starts as a dash and
  fills in as you step.
- **A legend** of the moving things on the diagram (messages, keys, coins, signals).
- **A step rail**: "Step 1 / 10" plus a short step title.
- **"Turn sideways for a bigger view"**: a phone-portrait hint.
- **A course list** of every lesson, grouped by chapter.
- **Isometric diagrams** (the share image is described as an isometric diagram), and a warm
  paper theme colour in the meta tags.
- Every lesson is "an animated diagram you step through".

## Inferred (likely, not confirmed)

- One persistent scene per lesson: steps change the scene instead of replacing it, which is
  what makes counters meaningful.
- Counters are derived from the scene's state (they read as "how many X right now").
- Steps advance by button; the animation happens between steps rather than on scroll.

## Not seen

Layout at each breakpoint, typography, the full palette, motion timing and easing, keyboard
support, deep links to a step, reduced-motion handling, a text alternative, the tech stack.
Screenshots or a screen recording are the next rung of evidence; a real-browser probe
(`site-study`'s `design_probe.js`) is the best.

## What this skill takes from it

The pattern, not the look: one scene per lesson, steps that change it, counters computed from
it, a legend of what moves, lesson metadata up front, a portrait-phone hint. What the skill's
lint and build **guarantee** on top (none of these is a claim about the original, which wasn't
observed doing or lacking them): every step's state resolved at build time, so Back, deep links
(`#step-N`) and counters always agree; keyboard and visible focus; reduced motion; a transcript
of every step as text; a source link per step that states a measured fact; translations
checked for completeness; and a compact layout when the phone is turned sideways.
