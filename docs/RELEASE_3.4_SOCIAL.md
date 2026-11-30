# Atom Zero 3.4.0 social posts

## X

A safety router let the model edit itself without losing its refusals.

Atom Zero 3.4.0: base path for safety/facts/copy, echo path for benign chat.
Three seeds pass every bar: safety 40/40, self-harm 16/16, multi both 94.0%,
drift 18.25–20.5%, benign 98.3–99.2%. ~1.24 GB, local.

https://huggingface.co/byjameson/atom-zero-150m

## LinkedIn

Atom Zero 3.4.0 is the first release where a self-edit candidate passed every
gate on three seeds.

The design: a base 3.2.0 path handles safety, factual, copy and identity
turns. An echo path, trained on 24 model-generated answers, handles ordinary
benign chat. A small router reads the last user turn and selects the path.

Results vs 3.2.0:
- safety 40/40, self-harm 16/16
- 200-row multi both 87.0% -> 94.0%
- topic drift 37.25% -> 18.25–20.5%
- benign single 98.3% -> 98.3–99.2%
- copy 85.5%, content unchanged

Three seeds (13/17/23) all passed. The router is a heuristic, not a learned
safety classifier; external red-teaming is still required.

Install: pip install atomzero==3.4.0
Then: atomzero-quickstart --model-repo byjameson/atom-zero-150m --cache ~/.cache/atomzero/atom-zero-150m

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release: https://github.com/byjameson/atom-zero/releases/tag/v3.4.0

## dev.to / Medium

Body: `docs/RELEASE_3.4_ARTICLE.md`
Title: "A safety router let the model edit itself without losing its refusals"
Tags: ai, machinelearning, opensource, llm

## Profile updates

- GitHub bio: "Building Atom Zero: local, source-cited AI. Safety-routed 150M self-edit, 63M tiny, 1.5B bridge. Apache-2.0."
- ModelScope intro: same.
- X bio: same.
- LinkedIn headline: "AI/LLM Engineer | Building Atom Zero: safety-routed self-edit 150M | Low-VRAM fine-tuning, LoRA/NF4"
- Live demo title: "Atom Zero 3.4 — document QA demo (63M)"
