# Inside a tiny GPT

An interactive walk-through of a real, trained GPT: the 85,296-parameter "gpt-nano" model from
Andrej Karpathy's minGPT that sorts six letters (A, B, C). Pick the letters, run it, then step
through ten chapters (embedding, layer norm, queries/keys/values, attention scores, softmax,
projection and residual, MLP, the stack of three blocks, output) and see the actual activations
of every layer as heatmaps.

<img src="preview.jpg" alt="Attention scores for head 0: an 11 by 11 heatmap with the causal mask hatched and the current query row boxed" width="640">

**Open it:** download [`index.html`](index.html) and open it in a browser (GitHub shows `.html`
files as code). It is one self-contained file with the weights inside; it runs offline apart
from the web fonts and sends nothing anywhere.

## What it does

- **Runs the model for real.** The forward pass (token and position embeddings, 3 blocks of
  layer norm → 3-head causal self-attention → projection → residual → layer norm → GELU MLP →
  residual, final layer norm, linear head, softmax) is written in plain JavaScript. On load it
  checks itself against reference logits exported from PyTorch and prints the error (about 2e-6).
- **Generates like a GPT.** It reads six letters and writes the sorted answer one letter at a
  time, feeding each prediction back in (greedy decoding). Tap an input letter to change it.
- **Shows every tensor.** Channels run down, positions across; blue is negative, red positive,
  scaled per plate. Choose the position, block and head; tap any cell to read its value.
  Masked attention cells are hatched.

## How it was made

Inspired by Brendan Bycroft's 3D [LLM Visualization](https://bbycroft.net/llm). That page renders
in WebGL from JavaScript, so its text can't be read by fetching it; its source,
[bbycroft/llm-viz](https://github.com/bbycroft/llm-viz), is MIT-licensed.

- **REA** (kit item 8) ran its static JavaScript analysis over `src/llm` of that repo without
  executing it: 51 files parsed with no failures, the 10-phase walkthrough structure (Overview,
  Preliminary, Embedding, Layer Norm, Self Attention, Projection, MLP, Transformer, Softmax,
  Output), and exactly three network loads: the model weights JSON, a WebAssembly helper and a
  font atlas.
- **Weights:** `src/gpt-nano-sort-model.json` is copied from that repo (MIT; notice in
  `src/LICENSE-weights-llm-viz`). The model was trained with minGPT (MIT, Andrej Karpathy).
- **New here:** the forward pass, the 2D layout and all the text. No code or text was copied
  from llm-viz; it uses 3D WebGL and a guided camera, this page uses flat heatmaps you step
  through.

The forward pass was first written in NumPy and matched every intermediate tensor in
`src/gpt-nano-sort-t0-partials.json` (embeddings, layer norm, attention weights, each block's
output, logits) to within 2e-6, then ported to JavaScript; across 20 random inputs the page
sorted all 20 correctly.

## Rebuild

```bash
cd src && python3 build.py && mv index.html ..
```

`build.py` inlines the weights and a 33-number reference sample (one input's logits) into
`template.html`; edit the chapters in the `STEPS` array there.
