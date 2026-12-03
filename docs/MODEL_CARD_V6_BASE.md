---
language: en
license: apache-2.0
library_name: atomzero
tags:
- text-generation
- base-model
- 300m
- atom-zero
---

# Atom Zero 300M v6 — 1.5B-token base checkpoint

> **Base checkpoint, not a chat product.** This is the v6-mix general path
> used to build Atom Zero 4.2.0. It has no router, no SFT and no safety
> tuning; use the routed `byjameson/atom-zero-300m` release for chat.

## What this is

- A 286.6M-parameter dense transformer trained from scratch on the v6 corpus
  mix for **1.5B tokens** on one Modal A100-40GB.
- The same architecture as the 300M routed tier: 14 layers, width 1,280,
  16 heads, FF 5,120, vocabulary 8,192, context 512.
- A de-risking run for the 6B-token budget, not the final 6B base.

## Held-out loss

| checkpoint | bpb | reference |
|---|---:|---:|
| 4.1.0 general path (SFT, not a clean base) | 1.4738 | -- |
| v6 base, 491.5M tokens (interim) | 1.3099 | -11.1% |
| **v6 base, 1.5B tokens (final, step 45,777)** | **1.1717** | **-20.5%** |

The final row is the v6 base on the same 64 held-out v6 chunks as the
reference (seq 512, 327,680 scored tokens): loss **2.5882**, ppl **13.31**,
vs reference loss 3.2554 / ppl 25.93. The comparison is directional: the
4.1.0 reference is an SFT path, not a clean base.

## Training

- Corpus: `byjameson/atom-zero-corpus-v6` (6,000,003,750 tokens).
- Schedule: 45,777 steps × 32,768 tokens, cosine decay, lr 3e-4, warmup 300.
- Precision: fp16 autocast with GradScaler; no gradient checkpointing.
- Hardware: Modal A100-40GB, ~56k tokens/s.
- Checkpoint: optimizer/scaler/RNG stripped; fp16 weights in `model.pt`.

## Use

This checkpoint is intended for full fine-tuning or as a base for the routed
4.2.0 bundle:

```bash
pip install atomzero
python -c "from atomzero.transformer import TransformerLM; print('load model.pt with research/adapter_runtime.load_model')"
```

For chat, use the routed release:

```bash
pip install atomzero
atomzero-quickstart --model-repo byjameson/atom-zero-300m
```

## Limits

- No instruction tuning, no safety tuning, no router.
- 512-token context, English-focused corpus.
- 1.5B tokens is a de-risking budget; the full 6B run is separate.
- Not AGI/ASI and not autonomously self-improving.

## Files

- `model.pt` — fp16 state dict + config (optimizer stripped)
- `chat_en_bpe8k.json` — tokenizer
- `config.json` — architecture config
- `manifest.json` — bytes and SHA-256

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Corpus: <https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6>
- Routed model: <https://huggingface.co/byjameson/atom-zero-300m>
