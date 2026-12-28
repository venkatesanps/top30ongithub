---
name: jargon-check
description: Catch misused AI terms in a doc, deck, prompt or post before it goes out, and define any of 58 AI terms in plain words with the common misreading and where to use it. Flags claims like "temperature 0 stops hallucinations", "MCP is secure", "embeddings are anonymized", "fine-tune it on our docs", "open-source model" for open weights, "RAG eliminates hallucinations", with line numbers, why it's wrong and better wording. Use when the user asks to check AI wording, explain an AI term, review a team update or slide about AI, or shares an AI glossary.
---

# Jargon check

Two jobs: **check** text for AI claims that are false or misleading as written, and **define** a
term in plain words. Both read one tested list: `references/terms.json` (58 terms) and
`references/rules.json` (20 misuse patterns, each with examples that must and must not flag).
The kit's [AI words guide](../../../../guide/ai-words/) is rendered from the same terms file.
Standard library only; nothing is sent anywhere.

```bash
J=scripts/jargon.py     # this skill's script
```

## 1. Check a draft

```bash
python3 $J check update.md slides.txt          # exit 1 if anything is 'wrong'
python3 $J check - --fail-on check < draft.txt # stricter: also fail on 'check'
python3 $J check notes.md --json               # for scripts
```

Expect one block per finding:

```text
update.md:12:9: [wrong] temperature-truth: "temperature to 0 so it stops hallucinating"
    why: Low temperature makes word choice less random; it doesn't make answers true.
    better: Ground the answer in a source and check figures in code; ...
```

- **wrong** means the claim is false as written. Fix it before sending.
- **check** means it's often misleading. Read the sentence; keep it if the context makes it true.
- Code blocks, inline code, text in double quotes (a cited example, not a claim) and lines
  containing `jargon-ok` are skipped; `--include-quotes` checks quoted text too. So are claims the writer
  is warning against ("Don't fine-tune to add facts" isn't flagged).
- `.html` has its tags stripped. For Word or PowerPoint, convert first:
  `pandoc deck.pptx -t plain -o deck.txt`.

When the user pastes text instead of a file, save it to a scratch file and run the check on that,
then rewrite the flagged sentences using the `better` line and show the before and after.

## 2. Define a term

```bash
python3 $J define "context window"
python3 $J define moe            # aliases work; near misses get suggestions
python3 $J list                  # all 58 by group
```

Expect the plain definition, a `Watch:` line with the usual misreading, a `Use it:` path to the
top30 skill that puts the term to work, and a source where the watch line needs one. Answer from
this output rather than from memory, so the wording stays consistent with the guide.

## 3. Add a term or a pattern

1. Add the term to `references/terms.json`, or the rule to `references/rules.json` with at least
   two `flag` and one `ok` example.
2. Run `python3 tests/jargon_check/test_jargon.py` (every example must behave), then
   `python3 $J check $(git ls-files 'guide/*.md')` to see that the repo's own docs stay clean.
3. Regenerate the guide's glossary:
   `python3 $J glossary --base ../../` between the markers in `guide/ai-words/README.md`
   (the guide test fails until they match).

## When it goes wrong

| Problem | Fix |
|---|---|
| a true sentence is flagged | add `jargon-ok` to that line, or tighten the rule and add the sentence to its `ok` examples |
| a misuse isn't caught | add it to the rule's `flag` examples, widen the pattern, rerun the test |
| `not in the glossary` | try `list`, or the suggested near match |
| a `.docx` or `.pptx` gives garbage | convert to text first; the script reads text only |

## Rules

- Findings are about wording, not about people. Suggest the fix; don't lecture.
- The terms and rules were checked in December 2026. Product facts (cache lifetimes, batch
  pricing) change: check the linked source before quoting a number.
