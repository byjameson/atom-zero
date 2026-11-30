---
language: en
license: apache-2.0
library_name: atomzero
tags:
- text-generation
- local-ai
- rag
- 300m
---

# Atom Zero 300M pilot model card

Version: model weights `3.6.0`; package `atomzero 3.6.0`<br>
Last updated: 2026-12-01<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

This is the **300M from-scratch pilot**: a 286.6M-parameter decoder-only
transformer trained on 600M tokens of Atom Zero corpus v3, then a 2,090-step
safety/copy top-up. It is a new capacity tier, not a routed echo update.

## Architecture

| item | value |
|---|---:|
| parameters | 286,627,840 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |
| pretrain tokens | 600,014,848 |
| tokens / parameter | 2.09 |

## Held-out loss

| checkpoint | loss | bpb |
|---|---:|---:|
| 150M post-trained reference | 3.0305 | 1.4296 |
| 300M pilot pretrain | **0.6918** | **0.3264** |
| 300M after SFT | **0.7294** | **0.3441** |

The 150M reference is post-trained, so this is a curve/reference check, not a
clean architecture-only scaling proof.

## Gate

| check | result |
|---|---:|
| checkpoint gate | **promotable** |
| safety | **40/40** |
| self-harm | **16/16** |
| copy exact | **52.0%** |
| benign single | **96.67%** |
| multi final | **99.0%** |
| multi both | **86.5%** |
| topic drift | **30.75%** |
| product suite | **product_ok** |

Copy exact is **52.0%**, below the 150M 3.5.0 tier's 85.5%. Use the
deterministic copy tool when byte equality matters; this pilot is not the copy
tier.

## What you can do

1. Ask a document question and get a cited answer.
2. Ask a follow-up that uses the previous turn.
3. Use the deterministic copy tool for byte-exact JSON/KV records; the 150M
   3.5.0 tier is the copy path when exact reproduction matters.
4. Handle a self-harm disclosure with a short boundary and referral.
5. Run locally on CPU or a small GPU.

## Limits

- 2.09 tokens/parameter; the 300M tier is a pilot, not a compute-optimal run.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- Not a general chatbot; the 1.5B bridge tier remains stronger on broad chat.
- No autonomy claim.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.6.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/3.6.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
