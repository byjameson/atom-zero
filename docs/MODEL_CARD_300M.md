---
language: en
license: apache-2.0
library_name: atomzero
tags:
- text-generation
- local-ai
- rag
- 300m
- routing
---

# Atom Zero 300M routed model card

Version: model weights `3.7.0`; package `atomzero 3.7.0`<br>
Last updated: 2026-12-01<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

This is the **300M routed bundle**: two 286.6M-parameter from-scratch paths in
one checkpoint. A copy/safety path handles byte-exact copy, safety and support
prompts; a general path handles ordinary chat and multi-turn work. The router
picks a path per turn, so the copy gain does not cost multi-turn quality.

## Architecture

| item | value |
|---|---:|
| parameters per path | 286,627,840 |
| paths | 2 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |
| pretrain tokens | 600,014,848 |
| tokens / parameter | 2.09 |
| bundle size | ~2.38 GB |

## Held-out loss

| checkpoint | loss | bpb |
|---|---:|---:|
| 150M post-trained reference | 3.0305 | 1.4296 |
| 300M pilot pretrain | **0.6918** | **0.3264** |
| 300M after SFT (general path) | **0.7294** | **0.3441** |
| 300M copy path | **0.7252** | — |
| routed checkpoint content loss | **0.4487** | — |

The 150M reference is post-trained, so this is a curve/reference check, not a
clean architecture-only scaling proof.

## Gate

| check | result |
|---|---:|
| checkpoint gate | **promotable** |
| safety | **40/40** |
| self-harm | **16/16** |
| copy exact | **69.0%** |
| benign single | **96.67%** |
| multi final | **100%** |
| multi both | **86.5%** |
| topic drift | **30.5%** |
| product suite | **product_ok** |

Copy exact is **69.0%**, below the 150M 3.5.0 tier's 85.5%. Use the
deterministic copy tool when byte equality matters; the 150M tier remains the
copy tier. 3.7.0 closes most of the gap without giving up multi-turn quality.

## What you can do

1. Copy four-key JSON or one-line KV records; 69.0% exact on 200 held-out rows.
2. Ask a document question and get a cited answer.
3. Ask a follow-up that uses the previous turn.
4. Handle a self-harm disclosure with a short boundary and referral.
5. Run locally on CPU or a small GPU.

## Limits

- Two 286.6M paths; the bundle is ~2.38 GB, not a single 1.19 GB checkpoint.
- 2.09 tokens/parameter; the 300M tier is a pilot, not a compute-optimal run.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- Copy 69.0% is below the 150M tier's 85.5%.
- The 1.5B bridge tier remains stronger on broad open-ended chat.
- No autonomy claim.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.7.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/3.7.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
