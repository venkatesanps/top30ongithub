# Data engineering, explained in six cards

Six phone-sized cards that follow one banana sale from the checkout to AI: where data is born,
how it's moved, where it's stored, how it's cleaned and how it's used. They summarise a short
explainer video by [@sdw_online](https://x.com/sdw_online/status/2125995790199918634) ("How I wish
data engineering was explained to me"), in our own words and drawings.

**How they were made.** The video's on-screen text was read frame by frame (OCR every 5 seconds);
most of the narration couldn't be recovered from the audio. So the cards cover what the video
shows, not everything it says, and nothing was added that the video doesn't support. Watch the
video for the full story.

Print or share: [data-engineering-explained.pdf](data-engineering-explained.pdf) (all six cards).

## The map

![Data engineering on one page](figures/0-map.svg)

## 1. Born: from a receipt to a database

Who needs the data (analysts, data scientists, reporting, AI), one sale as one line, why a
shared spreadsheet drifts into three answers, and why a database changes one row instead of
millions. Big questions don't run on the checkout system: copy the data somewhere else first.

![Born](figures/1-born.svg)

## 2. Moved: pipeline, orchestrator, streaming

A batch pipeline copies the day's data to one central place each night; an orchestrator runs
the steps in order, retries failures and is safe to rerun; streaming is for the things a night
is too late for.

![Moved](figures/2-moved.svg)

## 3. Stored: warehouse, lake, lakehouse

A warehouse runs on rules and is built for questions; a lake keeps any format cheaply with no
rules; keeping both makes reports disagree. A lakehouse is lake files plus a rulebook that
records which files make the table and every change.

![Stored](figures/3-stored.svg)

## 4. Cleaned: layers, shape, tests

Bronze (raw) to silver (clean) to gold (answers); ELT keeps the raw copy so you can transform
again. Facts in the middle, dimensions around them. Test the data before anyone uses it.

![Cleaned](figures/4-cleaned.svg)

## 5. Used: metrics and AI

One agreed definition per metric; AI needs gold data, tests and the asker's own access limits;
governance says who owns the data and who may see it.

![Used](figures/5-used.svg)

## Where to go next in this repo

- [Snowflake data engineering architecture](../snowflake-de-architecture/): the same stages on
  Snowflake, with a lab and flashcards.
- [NL SQL assistant](../../examples/nl-sql-assistant/): card 5 in practice, with metric
  definitions, a read-only role and personal data kept from the model.

## Rebuilding the cards

The cards are [figkit](../../plugins/top30-learn/skills/explainer-figures/) scripts:

```bash
FK=plugins/top30-learn/skills/explainer-figures/scripts/figkit.py
python3 $FK build guide/data-engineering-explained/figures/1-born.py --png   # SVG, plus PNG
python3 $FK lint guide/data-engineering-explained/figures/*.svg
```
