# AI words, checked (December 2026)

Built from a ten-card set, "50 AI words to know before 2027" (an independent creator's cards,
read December 2026): fifty terms in ten groups, each with a one-line meaning and a line you'll
hear at work. Rewritten here in my own words, with the four that mislead corrected, a nuance
added where one line isn't enough, eight terms builders need that the set leaves out, and a
link from each term to the top30 piece that puts it to work.

**Verdict:** a very good set. The plain one-liners are about as accurate as one line allows.
Four would mislead someone acting on them (temperature, mixture of experts, knowledge cutoff,
weights). The list feeds the [`jargon-check`](../../plugins/top30-aieng/skills/jargon-check/)
skill, which flags those misreadings in your own drafts before they go out.

For warehouse teams there's a companion page: [the same words in data-team terms](data-team.md).

## How to use this

1. Skim [the corrections](#what-the-cards-get-wrong-or-leave-thin) first: they're the ones that cost money or trust.
2. Read [the glossary](#the-glossary) by group. Each **Watch** is the usual misreading; each
   **Use it** link is a top30 skill or guide that turns the term into something you can run.
3. Before sending an update about AI, run `python3 jargon.py check update.md` from the
   [`jargon-check`](../../plugins/top30-aieng/skills/jargon-check/) skill.
4. Try the [self-checks](#self-check).

## What the cards get wrong or leave thin

| The cards say | Checked against | Verdict |
|---|---|---|
| Temperature: turn it down when it gets "creative with the invoices" | research on output variation at temperature 0 ([arXiv](https://arxiv.org/html/2604.22411v1)) | misleading: low temperature cuts randomness, not errors, and even 0 can vary on a shared server. Ground the answer and check totals in code |
| Mixture of experts: only a few parts run, "so it costs less"; "most of it is asleep" | (how it works) | half true: it saves computing per token, but every expert must still be loaded, so it doesn't save memory |
| Knowledge cutoff: anything newer "it has to look up" | (how it works) | only with a search or fetch tool; without one it says it doesn't know, or guesses |
| Weights: "copy the weights and you have the model" | (how it works) | you also need the tokenizer, the architecture code and a license that allows the use |
| Time horizon: longest task it gets right about half the time, in human time | METR ([METR](https://metr.org/time-horizons/)) | correct; add that it's built mostly from software tasks, measures task difficulty rather than AI time, and is unreliable above about 16 hours |
| Prompt caching: "put the long rules first, so they get cached" | Claude docs ([Claude](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)) | correct: the cache matches the prompt from the start. Add that caches expire, five minutes by default or an hour at extra cost |
| Latency: often measured until the first word | (how it works) | correct; that's time to first token. Total time to the last word is a separate number |
| Tool call: the model asks another program to act | (how it works) | correct; the harness runs the call, which is why permissions live in the harness |
| Token: "unbelievable" splits as un / believ / able | (how it works) | illustrative: real splits differ by tokenizer. English is roughly 100 tokens per 75 words |
| Embedding: text turned into numbers | Morris et al., 2023 ([arXiv](https://arxiv.org/abs/2310.06816)) | correct; add that much of the text can be recovered from the numbers, so embeddings are as sensitive as the source |

Missing for anyone building: structured output, batch, LLM-as-judge, guardrail, hook, multimodal,
context rot and data retention. They're the last group below.

## The glossary

Rendered from the skill's `references/terms.json`; edit there, then regenerate (see the skill).

<!-- glossary:start -->
### Start here

- **Model.** The trained program that produces the text. The chat app is the wrapper; the model is the part a vendor swaps when it ships a new version. *Use it:* [`inside-a-tiny-gpt`](../../guide/inside-a-tiny-gpt/)
- **Token.** The unit a model reads and writes: a word, part of a word or a punctuation mark. Prices, limits and context sizes are all counted in tokens. *Watch:* A token is not a word. English runs at roughly 100 tokens per 75 words, and each model splits text its own way, so the same file costs different amounts on different models. *Use it:* [`inside-a-tiny-gpt`](../../guide/inside-a-tiny-gpt/)
- **Prompt.** Everything the model receives for one turn: the app's instructions, the conversation so far, attached files and your message. *Use it:* [`prompt-clinic`](../../plugins/top30-agents/skills/prompt-clinic/)
- **Context window.** The most tokens the model can take in for one turn, prompt and answer together. *Watch:* Fitting in the window isn't the same as being used well. Models miss details buried in very long inputs, so a short, relevant context often beats a full one. *Use it:* [`context-audit`](../../plugins/top30-aieng/skills/context-audit/)
- **Inference.** Running a trained model to get an answer. Training is paid for in big rounds; inference is paid for on every request.

### How a model is made

- **Pretraining.** The first and largest training stage: predict the next token across an enormous amount of text. Knowledge and fluency come from here; helpful behaviour is trained in afterwards. *Use it:* [`inside-a-tiny-gpt`](../../guide/inside-a-tiny-gpt/)
- **Weights.** The billions of learned numbers inside a model. *Watch:* Weights alone don't run. You also need the tokenizer, the code for the architecture, and a license that lets you use them.
- **Fine-tuning.** More training on your own examples to change how a model behaves on one job: a format, a tone, a narrow task. *Watch:* It's a poor way to add facts that change. For answers from your documents use RAG; fine-tune for behaviour once better prompts and evals have run out. *Use it:* [`finetune-planner`](../../plugins/top30-aieng/skills/finetune-planner/)
- **Reinforcement learning.** Training by reward: the model tries, a score says how well it did, and it shifts toward what scored well. *Watch:* It optimises the score, not your intent. A sloppy reward gets gamed, which is called reward hacking.
- **Distillation.** Training a smaller model to copy a bigger one's outputs. The small one keeps much of the skill and costs less to run.

### How it answers

- **System prompt.** Standing instructions the app or developer sends before your message. You usually don't see them. *Watch:* It's guidance, not a security wall. Users and injected text can sometimes talk a model out of it, so enforce hard limits in code and permissions.
- **Reasoning.** The model spends extra tokens working through a problem before it answers. Many models let you set how much (often called effort): slower and dearer, better on hard problems. *Watch:* The visible reasoning is a trace or summary, not a guaranteed account of why the model answered as it did. *Use it:* [`think-through`](../../plugins/top30-agents/skills/think-through/)
- **Temperature.** A setting for how random the word choice is. Low sticks to the most likely next word; high spreads out to less likely ones. *Watch:* Low temperature doesn't make answers true, and even 0 doesn't guarantee identical output from a shared server. Many reasoning models don't let you set it at all. For invoices, ground the answer and check totals in code. ([source](https://arxiv.org/html/2604.22411v1))
- **Knowledge cutoff.** The point where the model's training data stops. *Watch:* Without a search or fetch tool it can't look anything newer up. It either says it doesn't know, or it guesses.
- **Hallucination.** Fluent, confident output that isn't true: an invented quote, case, figure or link. *Watch:* Grounding, RAG and checks reduce it; nothing removes it. Verify anything that matters before you use it.

### Agents

- **Agent.** A model running in a loop with a goal and tools: it picks the next step, acts, looks at the result and carries on. *Use it:* [`agent-pattern-picker`](../../plugins/top30-agents/skills/agent-pattern-picker/)
- **Tool call.** The model asks, in a set format, for an action such as a search, a query or a send. The harness runs it and hands back the result. *Watch:* The model never executes anything itself. Permissions live in the harness, which is where you control them.
- **Loop.** Act, check, fix, repeat until the job is done or a limit is hit. *Watch:* Always set the stop: a round limit, a budget, and a 'same problem twice' brake. *Use it:* [`agent-loop`](../../plugins/top30-agents/skills/agent-loop/)
- **Subagent.** A helper agent with its own fresh context. It takes one piece of the job and returns a summary, which keeps the main context small. *Use it:* [`agent-graph-designer`](../../plugins/top30-agents/skills/agent-graph-designer/)
- **Human in the loop.** A step where the agent must stop for a person's yes before it acts. *Watch:* Put it before anything that can't be undone: sending, paying, deleting, merging. *Use it:* [`first-ai-team`](../../plugins/top30-agents/skills/first-ai-team/)

### Around the model

- **Harness.** The software around the model: tools, files, memory, rules, permissions and the loop. Two apps on the same model can feel very different because of it. *Use it:* [`harness-starter`](../../plugins/top30-agents/skills/harness-starter/)
- **Context engineering.** Deciding what goes into the context each turn: which files, which history, which instructions, and what to leave out. *Use it:* [`brief-and-memory`](../../plugins/top30-agents/skills/brief-and-memory/)
- **Skill.** A folder with a SKILL.md, and sometimes scripts, that teaches one task. Only its name and description sit in context until a task needs the rest. *Use it:* [`skill-evals`](../../plugins/top30-agents/skills/skill-evals/)
- **Memory.** Notes an app saves and brings back in later chats. *Watch:* It's a file the app chooses to load, not the model remembering. Check what's stored, and keep secrets out of it. *Use it:* [`agent-memory-audit`](../../plugins/top30-aieng/skills/agent-memory-audit/)
- **Compaction.** When a conversation nears the window limit, older turns are swapped for a summary so the work can go on. *Watch:* Whatever the summary leaves out is gone. Keep key facts in files, not only in the chat. *Use it:* [`long-session-setup`](../../plugins/top30-agents/skills/long-session-setup/)

### Plugging it in

- **API.** A way for one program to call another service directly, with no screen in between.
- **MCP.** Model Context Protocol: an open standard for connecting AI apps to tools and data through small servers. *Watch:* A standard isn't a safety check. Each MCP server is code acting with your access; review it like any dependency. *Use it:* [`mcp-server-lint`](../../plugins/top30-aieng/skills/mcp-server-lint/)
- **Computer use.** The model works a screen the way you would: screenshots, clicks and typing. *Watch:* It's the slowest and most fragile way in. Prefer an API or a connector when one exists.
- **Sandbox.** An isolated place where an agent can run code without reaching your real files or network. *Watch:* It's only as safe as its openings. Check which folders and network hosts it can still reach. *Use it:* [`agent-setup-audit`](../../plugins/top30-agents/skills/agent-setup-audit/)
- **Trigger.** What starts an agent without you: a time of day, a new email, a webhook, a file landing. *Watch:* A run nobody watches needs least access and a log it can't skip. *Use it:* [`agent-card`](../../plugins/top30-agents/skills/agent-card/)

### Your own data

- **Embedding.** A list of numbers standing for a piece of text, built so that similar meanings land near each other. *Watch:* Embeddings can be turned back into much of the original text, so treat them as sensitive as the text they came from. ([source](https://arxiv.org/abs/2310.06816))
- **Vector database.** A store that quickly finds the embeddings nearest to a query, so you search by meaning rather than exact words. *Watch:* You may not need a separate one. Major warehouses and Postgres have vector columns and similarity search; see the data-team page. *Use it:* [`data-team`](../../guide/ai-words/data-team.md)
- **RAG.** Retrieval-augmented generation: find the relevant passages first, put them in the prompt, then answer from them. *Watch:* It only helps when retrieval finds the right passage. Measure retrieval separately from the answer. *Use it:* [`rag-eval`](../../plugins/top30-aieng/skills/rag-eval/)
- **Chunk.** A piece of a long document, cut to a size that's easy to search and fits in a prompt. *Watch:* Too small loses the surrounding meaning; too big buries the answer. Test chunk size against your own questions. *Use it:* [`rag-eval`](../../plugins/top30-aieng/skills/rag-eval/)
- **Grounding.** Answering only from given sources, with each claim traceable to one you can open. *Watch:* A citation proves nothing until something checks that the source really says it.

### Cost and speed

- **Latency.** How long a response takes. Time to first token is how soon text starts appearing; total time runs until it finishes.
- **Prompt caching.** Reusing the already-processed start of a prompt that repeats, so later requests cost less and start faster. *Watch:* It matches from the beginning, exactly, so put stable material first. Caches expire: on Claude, five minutes by default, or an hour at extra cost. ([source](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)) *Use it:* [`context-audit`](../../plugins/top30-aieng/skills/context-audit/)
- **Routing.** Sending each request to the cheapest model that can handle it, and only the hard ones to a big model. *Watch:* Check the router with evals. A hard question sent to a small model fails quietly.
- **Quantization.** Storing weights with fewer digits so the model needs less memory and runs faster. *Watch:* Some quality is lost. How much depends on the model and the level, so measure it on your task.
- **Rate limit.** A provider's cap on requests or tokens per minute. Go over it and requests are refused until the window resets. *Watch:* Plan for it: retries with backoff, batches, queues.

### Can you trust it?

- **Eval.** Your own test set for your own task, rerun every time a prompt, model or tool changes. *Use it:* [`skill-evals`](../../plugins/top30-agents/skills/skill-evals/)
- **Benchmark.** A shared public test used to compare models. *Watch:* Models get tuned toward benchmarks, and test questions leak into training data. Your evals decide what works for you.
- **Sycophancy.** The model agreeing with you or flattering you instead of being right. *Use it:* [`sparring-partner`](../../plugins/top30-sparring/skills/sparring-partner/)
- **Prompt injection.** Instructions hidden in content the AI reads, such as an email, a web page, a file or a tool result, that it then obeys. *Watch:* No prompt wording fully stops it. Limit what the agent can do, and require approval for risky actions. *Use it:* [`prompt-clinic`](../../plugins/top30-agents/skills/prompt-clinic/)
- **Least privilege.** Give an agent only the access its job needs, and nothing more. *Use it:* [`agent-card`](../../plugins/top30-agents/skills/agent-card/)

### All over your feed

- **Open weights.** A model whose weights you can download and run yourself. *Watch:* Not the same as open source. Training data and code are often withheld, and the license can restrict use.
- **Mixture of experts.** A model with many expert sub-networks, where a router picks a few of them for each token. *Watch:* It saves computing per token, not memory: every expert still has to be loaded to serve the model.
- **Time horizon.** METR's measure: the length of task, in expert human time, that an AI agent completes about half the time. *Watch:* It's built mostly from software tasks, it measures task difficulty rather than how long the AI takes, and the 80%-reliable horizon is much shorter. ([source](https://metr.org/time-horizons/))
- **AGI.** Artificial general intelligence: AI that can do most kinds of work people can. *Watch:* There is no agreed test. Ask which definition someone means before arguing about it.
- **RSI.** Recursive self-improvement: AI systems helping build better AI systems, which help build the next ones. *Watch:* A forecast, not a fact. Today AI speeds up parts of AI research; it doesn't run it.

### Eight more for builders

- **Structured output.** Making the reply follow a set format, such as JSON that matches a schema, so code can read it. *Watch:* Valid JSON isn't correct data. Still validate the values.
- **Batch.** Sending many requests to run later in bulk, at a lower price, when nobody is waiting on the answer. *Watch:* Results can take hours. On Claude's Message Batches API, usage costs half the normal price and a batch finishes within 24 hours. ([source](https://platform.claude.com/docs/en/build-with-claude/batch-processing))
- **LLM-as-judge.** Using a model to grade another model's output against a rubric. *Watch:* Judges have biases: they favour longer answers, the first option, and their own style. Check a judge against human grades before trusting it. *Use it:* [`llm-judge`](../../plugins/top30-aieng/skills/llm-judge/)
- **Guardrail.** A check outside the model that blocks or fixes bad input or output: a filter, a validator, a policy rule. *Watch:* A guardrail written as an instruction in the prompt is a request, not a guardrail.
- **Hook.** Code the harness runs at fixed points, such as before a tool call, to allow, block or log it. *Watch:* Instructions can be ignored; hooks always run. Put hard rules in hooks. *Use it:* [`goal-writer`](../../plugins/top30-agents/skills/goal-writer/)
- **Multimodal.** A model that takes in or produces more than text: images, audio, video, documents.
- **Context rot.** Quality slipping as the context fills with long, stale or irrelevant material. *Watch:* Start fresh sessions and keep notes in files instead of one endless chat. *Use it:* [`long-session-setup`](../../plugins/top30-agents/skills/long-session-setup/)
- **Data retention.** How long a provider keeps your prompts and outputs, and whether it may use them for training. *Watch:* It depends on the plan and the contract, not the model. Check it before any customer data goes in. *Use it:* [`data-team`](../../guide/ai-words/data-team.md)
<!-- glossary:end -->

## Self-check

<details><summary>A teammate sets temperature to 0 "so the invoice totals are right". What do you say?</summary>

Temperature changes randomness, not truth: a wrong total just comes out the same way more often.
Give it the invoice lines as the source and add the totals up in code.
</details>

<details><summary>A vendor says their mixture-of-experts model is huge but "cheap to host". Is it?</summary>

Cheap per token to run, yes. Cheap to host, no: every expert has to be in memory. Size the
hardware for the full model.
</details>

<details><summary>"We'll fine-tune it on our policy docs so it knows them." Better plan?</summary> <!-- jargon-ok -->

RAG over the policy docs, so answers come from the current version and can cite it. Fine-tune
later, and only for behaviour such as format or tone, once prompts and evals have run out.
</details>

<details><summary>Someone suggests sharing embeddings with a partner because "they're just numbers". Safe?</summary>

No. Research has rebuilt most short texts exactly from their embeddings. Classify and protect them
like the text they came from.
</details>

## Sources

- The card set itself (independent creator, 2026); not linked, text and images not copied.
- The links in the corrections table and in the glossary's source links, read December 2026.
