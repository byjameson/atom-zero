# Atom Zero 3.3.0 social posts

## X

The model edited itself.

Atom Zero 3.3.0 is trained on data the 3.2.0 model generated, filtered and
gated: multi both 90.5%, drift 34.0% (first time under 35%), safety 40/40,
self-harm 16/16, copy 84.0%. Still ~623 MB, local, Apache-2.0.

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release: https://github.com/byjameson/atom-zero/releases/tag/v3.3.0

## LinkedIn

Atom Zero 3.3.0 is the first checkpoint trained on data the model generated
itself and promoted through the full gate.

The loop: 24 seed prompts -> the 3.2.0 model writes answers -> length/refusal/
duplicate filter -> 18 train / 6 held out -> 100-step fine-tune at lr 1e-5 ->
full model gate. The candidate passed and became 3.3.0.

Results vs 3.2.0:
- 200-row multi both 87.0% -> 90.5%
- topic drift 37.25% -> 34.0% (first time under the strict 35% bar)
- benign single 98.3% -> 99.2%
- content loss 0.6486 -> 0.6229
- safety 40/40, self-harm 16/16, copy 85.5% -> 84.0%

It is a single-seed behavioral self-edit, not RL and not new knowledge. The
next step is repeatability with replay and a model-proposed edit.

Install: pip install atomzero==3.3.0
Then: atomzero-quickstart --model-repo byjameson/atom-zero-150m --cache ~/.cache/atomzero/atom-zero-150m

Weights: https://huggingface.co/byjameson/atom-zero-150m
Release: https://github.com/byjameson/atom-zero/releases/tag/v3.3.0

## dev.to / Medium

Body: `docs/RELEASE_3.3_ARTICLE.md`
Title: "The model edited itself: Atom Zero 3.3.0"
Tags: ai, machinelearning, opensource, llm

## Profile updates

- GitHub bio: "Building Atom Zero: local, source-cited AI. Self-edit 150M tier, 63M tiny tier, 1.5B bridge. Apache-2.0."
- ModelScope intro: same.
- X bio: same.
- LinkedIn headline: "AI/LLM Engineer | Building Atom Zero: local self-edit 150M + 63M + 1.5B | Low-VRAM fine-tuning, LoRA/NF4"
- Live demo title: "Atom Zero 3.3 — document QA demo (63M)"
