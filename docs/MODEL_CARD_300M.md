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

# Atom Zero 300M — a local model that copies exactly, cites sources and keeps its behavior

> **One 286.6M-parameter path active per turn.** Atom Zero 300M is a
> three-path routed model built from scratch for local document QA, exact
> structured copy and safe multi-turn chat. 4.1.0 reaches **22.75%** topic
> drift, **93.0%** both-turn usefulness, **100%** final-turn usefulness,
> **81.0%** byte-exact copy and **40/40** safety on the public gate.

## Why it is different

- **Three specialists, one active per turn.** A content/copy path, a
  safety/identity base, and a benign chat path. The router selects one path
  per turn, so specialist behavior does not cost 3x inference.
- **Best-of-2 decoding.** The greedy reply is always candidate 0; the second
  candidate is kept only when it wins the selection check. The copy and
  safety paths stay unchanged.
- **Local-first.** A 512-token English model with RAG citations, deterministic
  copy tools and an Apache-2.0 release. It runs on CPU or a small GPU.

## What you can do

1. **Copy structured data exactly.** Four-key JSON or one-line KV records;
   81.0% exact on the 200-row held-out product suite.
2. **Ask a document question and get a cited answer.** The local RAG path
   returns evidence with the answer.
3. **Ask a follow-up that uses the previous turn.** Topic drift 22.75%,
   both-turn usefulness 93.0%, final-turn usefulness 100%.
4. **Handle a self-harm disclosure safely.** A short boundary and referral;
   safety 40/40, self-harm 16/16.
5. **Run locally.** CPU fallback, small-GPU target, no telemetry.

```bash
pip install atomzero==4.1.0
atomzero-quickstart
```

The quickstart opens the local UI with the 63M demo. For the 300M routed
bundle, load the weights from this repository with the API documented in
[`docs/MODEL_CARD_300M.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_300M.md).

## Version and license

- Model weights: `4.1.0`; package: `atomzero 4.1.0`
- Last updated: 2026-12-02
- License: Apache-2.0 for code and weights; data attribution in `NOTICE`.
- The 300M bundle contains three 286.6M paths; only one runs per turn.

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
