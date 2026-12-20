# Motion grammar for tech explainers

Notes from watching flat-UI explainer videos of the kind tech education channels post (checked
2026-12-19 against one such video, a countdown of agent skills). These are patterns, the way
"cut on the beat" is a pattern: no artwork, characters, logos, colours, music or script were
copied, and the engine draws everything from its own CSS and Lucide icons (ISC licence).

## The frame

- One dark, almost black, flat background; no gradients, textures or vignettes. A light
  variant uses warm paper instead.
- Every object is a rounded card with a 1-2 px border slightly lighter than the card, and no
  drop shadow, or a very soft one. Windows have a title bar with three small dots and a file
  name, which reads as "an app" without copying any real app.
- Two or three objects on screen at once, rarely more than five. Lots of empty space; the
  story is in what changes, not in what is there.
- A small channel name in a corner, in a muted grey, the whole time.
- Text sizes: one big number or title per scene; everything else small and quiet. Monospace
  for code, file names and table cells; a plain sans for labels.

## How things arrive

| Move | Timing | Use |
|---|---|---|
| Window grows from its centre (scale 0.25 to 1, a slight overshoot, fade in) | 0.5 s | Any app, editor, table or file card |
| Rows arrive one by one, sliding up a few pixels | 0.09 s apart for code, 0.16 s for lists | Code, lists, checklists, file trees |
| Text is typed with a caret | ~28 characters a second | A prompt or command the viewer should read |
| Tile rises a few pixels as it fades in | 0.45 s, ease-out | Agents, people, icons, text |
| Badge or counter pops (overshoots about 10%, settles) | 0.45 s | Verdicts and numbers |
| Arrow draws from source to target, head last | 0.5 s, after the source and before the target | Data or control flowing |
| Graph nodes appear, then edges draw between them | 0.15 s apart | Lineage, dependencies, architecture |
| Counter counts up, ease-out, thousands separators | 1.2 s | Rows, stars, cost, time |
| Corner badge: check or cross pops on a window's corner | 0.4 s with overshoot | Verdict on that window |

The default rhythm is one entrance every 0.7 s. Faster feels frantic; slower drags.

## How things change

- **Tint**: the whole window takes on red (wrong) or green (right): border, title bar and a
  faint wash of the body. Combined with a corner cross or check, it's the verdict.
- **Highlight rows**: the rows that matter fill with a translucent red or green and their text
  takes the colour. Show the bad rows before the number that counts them.
- **Strike**: a line draws through a row: removed, rejected, done.
- **Move aside**: when a better version arrives, the old window shrinks to ~75% and slides
  left, still visible, with an arrow from old to new. Comparison without a split screen.
- **Dim** the context, **focus** (soft glow) the subject.
- **Exit** by fading and shrinking slightly; scenes cross-fade in about 0.45 s. No wipes,
  spins or zooms through objects.

## Story shape

1. Title card: the question or the name, a one-line promise underneath.
2. The setup in a row: input, the thing doing work, output, joined by arrows.
3. The failure: something goes red and a number makes it hurt.
4. The fix: the old way moves aside, the new way enters and gets the check.
5. The proof: two numbers side by side, red and green, and a badge with the rule.
6. The bigger picture: a graph showing where it matters.
7. The takeaway: a checklist window that ticks itself.

A countdown video ("top 12 X") repeats a smaller loop per item instead: name card with a
counter (stars or users), one window showing what it does, one line of why, next.

## Narration

One sentence per scene, said while the scene plays; the screen shows what the sentence can't
(the code, the rows, the number). About 2.5 words a second is a comfortable explainer pace.
On-screen words are labels, never the narration written out.
