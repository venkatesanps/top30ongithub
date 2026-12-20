# Teardown: Well-Kept Secrets (December 2026)

[Well-Kept Secrets](https://well-kept-secrets.vercel.app/) by Dilum Sanjaya (@DilumSanjaya) is a
cybersecurity course: by its author's description, 80 lessons in 21 languages, from early ciphers
to RSA, elliptic curves, Bitcoin, quantum computers and post-quantum TLS. Nothing found says its
code or art is open source, so this file records the **interaction pattern only**: no copy,
lesson titles, art, colours or code from it are used in this skill.

Evidence: the page's public text (title, meta tags, indexed text, the author's post), then ten
phone screenshots of one lesson, steps 1 to 10, taken by the user in portrait, and one wide screenshot of
that lesson's last step. The page renders
in JavaScript, so no real-browser probe was possible from here.

## Observed

**Page frame (portrait phone)**

- A top bar: menu button, logo, site name, search, and a light/dark theme toggle.
- The lesson title large, then three pill chips with icons, each its own soft colour: minutes,
  level, step count. Then a one-to-two sentence promise in muted text.
- A monospaced type throughout, with chunky outlined buttons that have a hard offset shadow.
- A warm paper background.

**The scene card**

- Counter cards across the top of the card, each an icon, an upper-case label and a value. Values
  are numbers, yes/no, or "k of n", and show a dash before they apply. A coloured bar on the
  card's left edge, and coloured value text, mark the state: green when good, red when bad.
- An isometric scene on a faint grid floor. Objects are detailed illustrations on the grid
  (people on round bases, a mast with signal arcs, server racks, a columned building, vehicles
  of data such as satellites), each with a small pill label underneath that has an icon.
- **The scene builds up.** Step 1 shows a few objects; step 2 fills in the rest of the scene;
  later steps add characters (an eavesdropper, an attacker, a bot) and new objects.
- Arrows link the objects: solid for wired paths, dashed for wireless or eavesdropping paths.
- **Motion within a step:** small message icons travel along the links continuously.
- **Link badges:** once a link is protected, a small padlock badge sits on it; when protection
  fails, the badges turn red and crossed.
- **Notes:** short pill notes appear beside a character or object for that step only, red for
  a bad outcome and green for a good one, a few words each.
- A row of foundation blocks under the scene, each labelled; in a failure step some turn pink
  and cracked, with tags above them.
- Below the scene: a legend (icons for each message state) and three icon buttons: replay,
  pause, full screen.

**Step navigation**

- An "in this lesson" panel: numbered circles joined by a line, past steps filled and joined in
  green, the current one ringed with an offset shadow and its short title underneath, and
  "Step k of n" at the right.
- A sticky bottom bar: Back, and a wide primary button "Next: <next step's title>". On the last
  step it names the next lesson instead.

**Wide layout, last step**

- The scene card spans the width; the counter cards sit in a row at its top left.
- **A scorecard** sits over the right side of the scene on the recap step: a heavy-bordered
  panel with a titled list, each row an icon, a short label and a verdict pill in one of three
  levels (green, amber, red).
- The legend spells out every token kind with its icon, along the bottom of the scene card.
- The pause button shows a play icon, highlighted, when motion is stopped.
- The last step's wide button carries the next lesson's title, without "Next:".

## Inferred (likely, not confirmed)

- Each step's state is fixed (Back returns the scene exactly), since counters and badges match
  the step on every screenshot.
- The step's explanatory text sits below the rail, under the sticky bar, off the first screen.

## Not seen

(To fill these in, step the page with REA on a computer that can open it: see "Studying a
reference explainer with REA" in SKILL.md.) A phone turned sideways, the course menu, search, the dark theme, step body text, timing
and easing, keyboard handling, deep links, reduced-motion handling, a text alternative, and the
tech stack.

## What this skill takes from it, and what it guarantees on top

Taken (pattern, re-implemented): one scene per lesson that builds up; counter cards with good and
bad states, "k of n", yes/no and a not-yet dash; links that become locked or broken with badges;
messages flowing along links within a step; per-step notes with a tone; a numbered step rail; a
sticky "Next: <title>" bar that names the next lesson on the last step; a recap scorecard with
three-level verdicts; replay, pause and full-screen controls; a theme toggle; a
portrait-phone hint.

Not taken: the illustrations, the typeface, the colours, the chips' styling, any text.

Guaranteed by the lint and build (claims about this skill only, not about the original): every
step's state resolved at build time so Back, `#step-N` links and counters agree; a check that
counters change, notes are short and placed on visible objects, and flows run on visible links;
keyboard (arrows, Home, End) and visible focus; reduced motion stops the flows; a transcript of
every step; translations checked for completeness, buttons included; a compact sideways layout.

## Added later (December 2026)

The illustrated look was the biggest gap between this skill and the reference: its objects are
detailed drawings with an icon on every label pill, where ours were grey blocks. This skill now
draws 14 shapes of its own, puts an icon from Lucide (ISC licence, `scripts/LUCIDE-LICENSE.txt`) on
each label pill and maps it onto the object's face in isometric perspective, and offers named
colours and a warm paper theme. These are re-implementations of the pattern: no artwork, icon set
or colour from the reference is used. `shoot.mjs` and `film.mjs` borrow the render-and-look loop
from the MIT-licensed html-explainer skill (catalog item 118) and add collision checks and video.
