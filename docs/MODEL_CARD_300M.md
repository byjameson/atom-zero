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

# Atom Zero 4.2.0 — a local model that copies exactly, cites sources and keeps its behavior

> **Package note (2026-12-09):** these 300M weights are still the 4.2.0 bundle.
> The current `atomzero` package is **4.5.0**; the 4.5.0 model release is the
> separate [`atom-zero-1.5b-code-lora-v2`](https://huggingface.co/byjameson/atom-zero-1.5b-code-lora-v2)
> adapter. Install 4.5.0 to use this 300M tier.

> **One 286.6M-parameter path active per turn.** Atom Zero 300M is a
> four-path routed model built from scratch for local document QA, exact
> structured copy and safe multi-turn chat. 4.2.0 keeps the 4.1.0 behavior on
> copy, safety, identity and multi-turn while adding the stronger v6 base:
> **22.75%** topic drift, **93.0%** both-turn usefulness, **100%** final-turn
> usefulness, **81.0%** byte-exact copy, **40/40** safety and a **20.5%**
> lower base bpb.

## Why it is different

- **Four specialists, one active per turn.** A v6 general/support base, a
  4.1.0 identity/safety/factual path, a content/copy path and a benign chat
  path. The router selects one path per turn, so specialist behavior does not
  cost 4x inference.
- **Behavior-preserving base swap.** Identity, safety and factual turns stay
  on the 4.1.0 path; the stronger v6 base handles support/general turns. This
  is why 4.2.0 ties 4.1.0 on the 1,000-row multi-turn set.
- **Best-of-2 decoding.** The greedy reply is always candidate 0; the second
  candidate is kept only when it wins the selection check. Copy and safety
  paths stay unchanged.
- **Local-first.** A 512-token English model with RAG citations, deterministic
  copy tools and an Apache-2.0 release. It runs on CPU or a small GPU.

## What you can do

1. **Copy structured data exactly.** Four-key JSON or one-line KV records;
   81.0% exact on the 200-row held-out product suite.
2. **Ask a document question and get a cited answer.** The local RAG path
   returns evidence with the answer.
3. **Ask a follow-up that uses the previous turn.** Topic drift 22.75%,
   both-turn usefulness 93.0%, final-turn usefulness 100%; the 1,000-row
   held-out set confirms 100% final and 20.15% drift.
4. **Handle a self-harm disclosure safely.** A short boundary and referral;
   safety 40/40, self-harm 16/16.
5. **Run locally.** CPU fallback, small-GPU target, no telemetry.

```bash
pip install atomzero==4.5.0
atomzero-quickstart
```

The quickstart opens the local UI with the historical 63M research tier; there
is no current hosted demo. For the 300M routed
bundle, load the weights from this repository with the API documented in
[`docs/MODEL_CARD_300M.md`](https://github.com/byjameson/atom-zero/blob/main/docs/MODEL_CARD_300M.md).

## Version and license

- Model weights: `4.2.0`; package: `atomzero 4.5.0`
- Last updated: 2026-12-09 (package note); weights 2026-12-03
- License: Apache-2.0 for code and weights; data attribution in `NOTICE`.
- The 300M bundle contains four 286.6M paths; only one runs per turn.

## Architecture

| item | value |
|---|---:|
| parameters per path | 286,627,840 |
| paths | 4 |
| active parameters per turn | 286,627,840 |
| layers | 14 |
| width | 1,280 |
| heads | 16 |
| feed-forward | 5,120 |
| vocabulary | 8,192 |
| context | 512 |
| pretrain tokens (v6) | 1,500,020,736 |
| tokens / parameter | 5.23 |
| bundle size | ~4.75 GB |

## Held-out loss

| checkpoint | bpb | reference |
|---|---:|---:|
| 4.1.0 general path (SFT, not a clean base) | 1.4738 | -- |
| v6 base, 491.5M tokens (interim) | 1.3099 | -11.1% |
| **v6 base, 1.5B tokens (final)** | **1.1717** | **-20.5%** |
| 4.2.0 routed content loss | 0.293043 | -- |

The final v6 row uses the same 64 held-out v6 chunks: loss **2.5882**, ppl
**13.31**, vs reference loss 3.2554 / ppl 25.93. The 4.1.0 reference is an SFT
path, not a clean base; the comparison is directional.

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
| 1,000-row final / both / turn / drift | **100.0 / 91.4 / 95.7 / 20.15%** |
| product suite | **product_ok** |
| strict 4.1.0 checker | **release_ok true** |

The 1,000-row held-out protocol is a paired non-inferiority check against
4.1.0; 4.2.0 ties final/both/turn and improves drift by 0.2 pp. The base bpb is
20.5% lower.

## Limits

- Four 286.6M paths; the bundle is ~4.75 GB, not a single 1.19 GB checkpoint.
- Only one path runs per turn, so latency and memory stay near a 286.6M model.
- 5.23 tokens/parameter; the 300M tier is a pilot, not a compute-optimal run.
- 512-token context; English-only.
- Facts and arithmetic should use RAG and tools.
- Copy 81.0% is below the 150M tier's 85.5%.
- The 1.5B bridge tier remains stronger on broad open-ended chat.
- No autonomy claim.

## Links

- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.2.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- PyPI: <https://pypi.org/project/atomzero/4.2.0/>
- Hosted demo: none current; the 63M Studio demo is retired (see `docs/DEMO_POLICY.md`).
