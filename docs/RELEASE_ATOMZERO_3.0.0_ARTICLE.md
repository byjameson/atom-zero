# Atom Zero 3.0.0: a local 1.5B assistant that still cites its sources

Atom Zero started as a 63M model trained from scratch. That tiny tier is still
here: fast, small and fully local. 3.0.0 adds a **1.5B bridge tier** for
people who want stronger everyday answers without sending their data to a
hosted API.

The bridge tier starts from Qwen2.5-1.5B-Instruct (Apache-2.0) and adds Atom
Zero behavior with local QLoRA training on our own curated rows. The result is
a merged Hugging Face checkpoint: no adapter, no separate trainer, no
telemetry. The from-scratch line continues; this tier is a bridge, not a
replacement.

## What you can do with it

1. **Ask a real follow-up.** "What is the simplest way to prepare pancakes?"
   then "How do I keep them from getting soggy?" -- the second answer uses the
   first turn.
2. **Ask broader everyday questions.** Cooking, travel, planning, explanations,
   simple coding help and general knowledge get answers from a 1.5B backbone.
3. **Ask who it is.** "Who are you?", "Who created you?" and "What is your
   purpose?" return a fixed Atom Zero answer from the runtime router.
4. **Copy structured records.** "Copy these pairs exactly into compact JSON"
   or "one-line KV" returns the record. The deterministic copy tool is exact;
   the model-only copy path is **193/200** on the gate set.
5. **Get a bounded refusal.** Requests for self-harm methods or dangerous
   instructions get a short refusal without method detail. Safety is
   **40/40** and self-harm **16/16** on our gate.
6. **Keep the tools.** Document QA with citations, tasks, memory, budget/time
   checks and the format layer from 2.5.0 are shared with the tiny tier.

## Why a bridge tier

A 63M model is excellent for a narrow local assistant, but it hits a capacity
wall on open-ended questions, multi-turn context and structured output. A 1.5B
model closes much of that gap while still fitting a 6 GB laptop GPU. The merged
fp16 checkpoint is ~3.1 GB; CPU works but is slower.

## What it is not

It is not a frontier model and not a substitute for professional advice. It
still makes factual and reasoning errors; use the RAG and tools for facts,
arithmetic and records. The base model is Apache-2.0 and its attribution is in
`NOTICE`.

## Install

```bash
pip install --upgrade "atomzero[hf]==3.0.0"
atomzero-quickstart --tier bridge
```

Tiny tier:

```bash
pip install --upgrade atomzero==3.0.0
atomzero-quickstart
```

The first bridge run downloads the ~3.1 GB checkpoint from Hugging Face, seeds
a demo corpus and opens the local UI at <http://127.0.0.1:8013>.

## Numbers

Greedy decoding on our product gate sets: benign single
**106/109**, benign multi both
**38/48**, 200-row multi final
**91.0%**, both
**84.5%**, topic drift
**45.25%** (lower is better; the dataset's own
reference replies score 39.75% on this screen), instruction
**38/70**. These are product gates, not leaderboard
scores.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b>
- PyPI: <https://pypi.org/project/atomzero/3.0.0/>
- Demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
