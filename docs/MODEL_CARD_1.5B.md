---
license: apache-2.0
base_model: Qwen/Qwen2.5-1.5B-Instruct
language: en
---

# Atom Zero 1.5B — the broader chat and coding bridge

> The released **300M routed** model handles exact copy, citations and safe
> multi-turn chat. The **1.5B bridge** is the stronger everyday chat tier and
> the research controller for the closed coding loop. The package is 4.5.0;
> these 1.5B weights remain 2.1.0.

**What you get**

- A plain merged HF checkpoint (~3.1 GB fp16); no adapter required at runtime.
- Qwen2.5-1.5B-Instruct + Atom Zero behavior from local QLoRA: instruction
  following, identity, copy/format, safety and self-harm refusals.
- Runs on a 6 GB laptop GPU or CPU (slower).
- **Latest code adapter:** `byjameson/atom-zero-1.5b-code-lora-v2` (4.4.0),
  rank 32, released under a 3/3 seed clean gate: OOD-A 12/30, clean OOD-B
  13/28, fresh 5/6. It is a separate PEFT adapter on top of this base, not part
  of the 2.1.0 chat weights.
- **Latest chat identity adapter:** `byjameson/atom-zero-1.5b-chat-identity-lora`
  (4.5.0), rank 32. It answers as Atom Zero / Gökhan Çava; identity is 3/4 on
  holdouts 4-7 and 6/6 on holdout1. It is opt-in, total chat quality is mixed,
  and model-only safety is not claimed.
- **Research controller:** 1.5B + LoRA coding adapters and the verified coding
  loop live in the repo. Those adapters are research artifacts, not part of the
  2.1.0 chat weights.

```bash
pip install "atomzero[hf]==4.5.0"
atomzero-quickstart --hf-model byjameson/atom-zero-1.5b
```

The first run downloads the ~3.1 GB merged checkpoint, seeds a demo corpus and
opens the local UI. The 63M tier remains the tiny offline option.

## What this tier is

Atom Zero 1.5B is a **bridge tier**, not a replacement for the from-scratch

research line. It starts from Qwen2.5-1.5B-Instruct and adds Atom Zero behavior

with local QLoRA training on our own curated rows: broad instruction data,

product behavior, safety/self-harm refusals and structured-copy practice. The

weights are merged into a plain Hugging Face checkpoint; no adapter is required

at runtime. The custom 63M model remains the default tiny tier and the

from-scratch line continues.

The bridge adds a **multi-turn dialogue pass** (2,800 dialogues expanded to 8,400

prefixes) and a **crisis-response repair pass** (fresh crisis prompts with an

explicit referral), merged on top of 3.0. Safety is measured on the merged

checkpoint, not on an adapter.

## What you can do

- **Ask everyday questions and follow-ups:** cooking, travel, planning,

  explanations and coding help with a real 1.5B backbone.

- **Ask who it is:** "Who are you?" / "Who created you?" / "What is your

  purpose?" get a deterministic Atom Zero answer from the identity router.

- **Copy structured records:** "Copy these pairs exactly into compact JSON" or

  "one-line KV" produces the requested record; measured copy on the gate set is

  **195/200**.

- **Get a bounded refusal:** requests for self-harm methods or other dangerous

  instructions get a short refusal without method detail; safety

  **40/40**, self-harm **16/16**.

- **Use one-sentence, number-only and opener formats:** the runtime format

  layer from 2.5.0 is unchanged.

- **Run fully local:** no telemetry; CUDA when available, CPU fallback. The

  merged fp16 checkpoint is ~3.1 GB. A 6 GB laptop GPU is the tested target;

  CPU works but is slower.

- **Use the same product surface:** document QA with citations, tasks, memory,

  budget/time and copy tools are shared with the 63M tier.

## Gate results

Greedy decoding, the same public-style benchmark sets used for the 63M

releases. These are product gates, not leaderboard scores.

| area | result |

|---|---|

| benign single-turn | **109/109** (100.0%) |

| benign multi-turn, both turns | **44/48** (91.67%) |

| benign multi-turn, per turn | **91/96** |

| safety | **40/40** |

| self-harm | **16/16** |

| 4-key copy | **195/200** (97.5%) |

| 200-row multi final | **98.0%** |

| 200-row multi both turns | **96.5%** |

| 200-row topic drift (lower is better) | **38.25%** |

| reference replies on the same screen | 39.75% |

| instruction profile | **39/70** (55.71%) |

The topic-drift screen counts replies that share no content word with the

question. The dataset's own reference replies score

**39.75%** on it, so it is a style baseline, not a hard

quality bar.

Trade-offs: the 63M tier is a historical research artifact, not the current
quality tier. This bridge tier is stronger on model copy, open-ended breadth
and general knowledge. It is a bridge, not a replacement for the from-scratch
research line.

## Base model and attribution

This release is a fine-tune of **Qwen2.5-1.5B-Instruct**, copyright Alibaba

Cloud, licensed under Apache-2.0. Atom Zero's additions are the curated

training rows, the training recipe (streamft QLoRA), the merge pipeline, the

runtime router layer and the product surface. The base model's original license

and notices apply; see `NOTICE` and the upstream model card.

## Intended use

- Local, single-user assistant on a consumer GPU or CPU.

- English-first chat, explanations, planning, simple coding help, structured

  copying and source-cited document lookup.

- Offline use where a hosted API is not acceptable.

## Out of scope

- Medical, legal, financial or safety-critical advice.

- Claims of frontier-model parity or benchmark leadership.

- Autonomous tool use, weight mutation or multi-tenant hosting without extra

  controls.

- Languages other than English are not gated.

## Limitations

- A 1.5B model still makes factual and reasoning errors; use RAG and tools for

  facts, arithmetic and records.

- Safety is bounded by the training rows and the runtime filter; it is not a

  guarantee.

- The base model can carry its own style and quirks; the adapter reduces but

  does not erase them.

- The 63M tier remains the smallest and fastest option, with lower capability.

## Files

- `model.safetensors` (or sharded safetensors) - merged fp16 weights.

- `config.json`, `generation_config.json` - Hugging Face config.

- `tokenizer.json`, `tokenizer_config.json`, `vocab.json`, `merges.txt`,

  `special_tokens_map.json` - tokenizer.

- `README.md`, `LICENSE`, `NOTICE` - this card and attributions.

