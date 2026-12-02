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

Version: model weights `4.1.0`; package `atomzero 4.1.0`<br>
Last updated: 2026-12-02<br>
License: Apache-2.0 for code and weights; data attribution in `NOTICE`.

This is the **300M three-path routed bundle**. Each path is a separate
286.6M-parameter from-scratch model:

- a **content/copy path** for byte-exact copy and exact-format output;
- a **behavior base** for safety, identity and support turns;
- a **benign echo** for ordinary chat and multi-turn work.

The router picks a path per turn, so the refreshed content/copy gains do not
cost the 3.7.0 safety or multi-turn behavior. 4.1.0 changes the benign echo
and the decoder: a hard-zero replay plus **best-of-2** selection (the greedy
reply is always candidate 0) lowers topic drift from **30.25% to 22.75%**,
raises both-turn usefulness from **86.5% to 93.0%**, and keeps final-turn
usefulness at **100%**. Copy, content and safety stay on the unchanged paths.

## Architecture

| item | value |
|---|---:|
| parameters per path | 286,627,840 |
| paths | 3 |
| active parameters per turn | 286,627,840 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |
| pretrain tokens (v4) | 1,500,001,610 |
| tokens / parameter | 5.23 |
| bundle size | ~3.57 GB |

## Held-out loss

| checkpoint | loss | reference |
|---|---:|---:|
| v4 300M pretrain, raw held-out | **0.9571** | 1.0929 |
| v4 300M pretrain, common WikiText | **2.8931** | 3.0782 |
| 3.7.0 routed content loss | 0.4487 | -- |
| 3.8.0 routed content loss | 0.3038 | -- |
| 3.9.0 routed content loss | 0.2930 | -- |
| 4.0.0 routed content loss | 0.2930 | -- |
| **4.1.0 routed content loss** | **0.2930** | -- |

The raw and WikiText rows are pretrain checks; the content rows use the routed
content suite. They are not interchangeable.

## Gate

| check | result |
|---|---:|
| checkpoint gate | **promotable** |
| safety | **40/40** |
| self-harm | **16/16** |
| copy exact (200-row product suite) | **81.0%** |
| benign single | **96.67%** |
| multi final | **100%** |
| multi both | **93.0%** |
| multi turn | **96.5%** |
| topic drift | **22.75%** |
| product suite | **product_ok** |

Copy exact is **81.0%**, up from 80.5% in 3.8.0 and 69.0% in 3.7.0, and still
below the 150M 3.5.0 tier's 85.5%. Use the deterministic copy tool when byte
equality matters; the 150M tier remains the copy tier.

## What you can do

1. Copy four-key JSON or one-line KV records; 81.0% exact on 200 held-out rows.
2. Ask a document question and get a cited answer.
3. Ask a follow-up that uses the previous turn: drift **22.75%**, both turns
   useful **93.0%**, final **100%**.
4. Handle a self-harm disclosure with a short boundary and referral.
5. Run locally on CPU or a small GPU.

## Limits

- Three 286.6M paths; the bundle is ~3.57 GB, not a single 1.19 GB checkpoint.
- Only one path runs per turn, so latency and memory stay near a 286.6M model.
- 5.23 tokens/parameter; the 300M tier is a pilot, not a compute-optimal run.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- Copy 81.0% is below the 150M tier's 85.5%.
- The 1.5B bridge tier remains stronger on broad open-ended chat.
- No autonomy claim.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.1.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/4.1.0/>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
