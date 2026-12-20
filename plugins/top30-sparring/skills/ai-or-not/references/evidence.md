# Why the checks are what they are

Checked 2026-12-19. Two controlled studies shape the rules in `ai_or_not.py`. Both are about
older models than you're using now, so treat them as reasons to test your own tasks, not as
fixed numbers.

## The jagged frontier (Harvard, Wharton, MIT and BCG, 2023; journal version 2026)

[Dell'Acqua et al., "Navigating the Jagged Technological Frontier"](https://doi.org/10.1287/orsc.2025.21838)
(working paper: [SSRN 4573321](https://papers.ssrn.com/abstract=4573321)). In a preregistered
experiment, 758 BCG consultants did realistic tasks with no AI, with GPT-4, or with GPT-4 and a
short prompting overview.

- On 18 tasks inside the model's abilities, the AI groups finished about 12% more tasks, about
  25% faster, and the quality of their work was rated much higher.
- On one task designed to sit just outside (a business problem that needed careful reading of
  spreadsheet data and interview notes), consultants using AI were 19 percentage points less
  likely to get the right answer.
- The two kinds of task looked similarly hard to the consultants. Nothing about a task tells
  you which side it's on.

What the skill takes from it: the `kind` question and its inside / edge / outside lists; the
rule that an outside task keeps AI out of the answer; and the advice to test a new kind of task
before trusting it.

## Developers expected a speed-up and got a slow-down (METR, 2025)

[Becker et al., "Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer
Productivity"](https://arxiv.org/abs/2507.09089), with METR's
[summary](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/). 16
experienced developers did 246 real issues in large projects they knew well, each issue randomly
allowed or barred from AI tools (mostly Cursor with Claude 3.5/3.7 Sonnet).

- With AI allowed, issues took 19% longer.
- Before starting, the developers expected AI to save them 24%; afterwards they still believed it
  had saved about 20%.
- The authors caution against reading it as "AI slows everyone down": it's one setting, expert
  developers on code they knew deeply, with tools from early 2025.

What the skill takes from it: the optional `minutes` question and the time comparison; the
"code-change in a large codebase you know well" kind sitting on the edge, not inside; and the
note to time the first few runs instead of trusting the feeling of speed.

## The rest is judgment, stated plainly

- **Data first.** If the material isn't allowed in the tool, nothing else matters. That's
  policy, not research.
- **Can you judge it?** Both studies found people trusting confident output; a wrong answer you
  can't spot is the expensive case. If you can't judge it and a mistake costs something, the
  verdict is "do it yourself" (with someone who can judge it).
- **What's lost** (practice, your voice, a relationship, accountability) caps the verdict however
  good the fit is: these are reasons people give for not delegating to anyone, not only to AI.

The idea of a check like this came from a newsletter whose angle is telling readers when not to
use AI (The Ergon Brief). Its library isn't open, so nothing here is taken from it.
