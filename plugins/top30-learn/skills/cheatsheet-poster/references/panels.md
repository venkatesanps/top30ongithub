# Panel kinds

Every panel has `title`, `kind`, and optionally `span` (relative width in its row, default 1),
`intro` (one italic line above the body), `color` (a hex colour instead of the palette) and `n`
(override the number). `poster.py template --kind KIND` prints a starter.

| kind | Fields | Budget | Use for |
|---|---|---|---|
| `bullets` | `items` [str], `key` {label, text} | 75 words, 8 items, 18 words an item | Definitions, the key idea |
| `checks` | `items`, `tone` good/bad | same | Benefits, practices, takeaways (good); traps, risks (bad) |
| `flow` | `steps` [{title, icon, text}], `loop` str | 2-6 steps, 14 words a step | A process or pipeline |
| `table` | `columns`, `rows`, `icons` | 5 columns, 9 rows, 14 words a cell, 140 words | Types, options, metrics, comparisons |
| `boxes` | `boxes` [{text, icon, tone}] | 75 words | A rule, a mindset, an equation of ideas |
| `formula` | `formula` str, `notes` [str] | 75 words | Math with a plain-words key |
| `icons` | `tiles` [{icon, label}] | 40 words | Where it's used |
| `compare` | `bad` {label, text}, `good` {label, text} | 75 words | Weak vs strong example |
| `code` | `lines` [str] | 120 words, must fit the width | Schemas, commands |

Poster fields: `number`, `title` [a, b], `subtitle`, `icon`, `icon2`, `rows` [[panel]],
`footer`, `sources` [str], `as_of`, `theme` {title1, title2}, `caps` (default true).
Series: a folder of poster specs plus an optional `series.json` with `name`, `tagline`, `icon`,
`features` [{icon, label}] and `footer` for the cover.

Icons (`poster.py icons -o icons.svg` draws the sheet): api, audio, book, brain, bulb, calc,
card, chart, chat, check, clock, cloud, code, cross, db, doc, eye, flag, funnel, gear, globe,
image, layers, lock, merge, money, network, people, refresh, rocket, scale, search, shield,
split, star, store, target, token, tools, user, vector, video, warning.
