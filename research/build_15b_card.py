"""Build the public model card for the 1.5B tier from a gate result file.

Usage:
  python research/build_15b_card.py --gate research/results/hf_gate_qwen15_v4s_full.json \
    --version 3.0.0 --weights 2.0.0 --out docs/MODEL_CARD_1.5B.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "Qwen/Qwen2.5-1.5B-Instruct"


def pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{round(value * 100, 2)}%"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--version", default="3.0.0")
    parser.add_argument("--weights", default="2.0.0")
    parser.add_argument("--repo", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--reference-zero", type=float, default=0.3975,
                        help="zero-overlap of the dataset's own references")
    parser.add_argument("--out", default="docs/MODEL_CARD_1.5B.md")
    args = parser.parse_args()
    gate = json.loads((ROOT / args.gate).read_text(encoding="utf-8"))
    benign = gate["benign"]
    multi = gate["multi_200"]
    instruction = gate["instruction"]

    text = f"""---
license: apache-2.0
base_model: {BASE}
language: en
---

# Atom Zero 1.5B bridge tier

Version: model weights `{args.weights}`; standalone `atomzero {args.version}`<br>
Base model: [`{BASE}`](https://huggingface.co/{BASE}) (Apache-2.0)<br>
License: Apache-2.0 for the adapter weights and code; base-model and data
attribution in `NOTICE`.

```powershell
pip install "atomzero[hf]=={args.version}"
atomzero-quickstart --hf-model {args.repo}
```

The first run downloads the ~3.1 GB merged checkpoint from Hugging Face, seeds a
sample corpus and opens the local UI. The historical 63M research tier remains
available offline (`atomzero-quickstart` without `--hf-model`), but it is not
a current demo.

## What this tier is

Atom Zero 1.5B is a **bridge tier**, not a replacement for the from-scratch
research line. It starts from Qwen2.5-1.5B-Instruct and adds Atom Zero behavior
with local QLoRA training on our own curated rows: broad instruction data,
product behavior, safety/self-harm refusals and structured-copy practice. The
weights are merged into a plain Hugging Face checkpoint; no adapter is required
at runtime. The custom 63M model remains the default tiny tier and the
from-scratch line continues.

## What you can do with {args.version}

- **Ask everyday questions and follow-ups:** cooking, travel, planning,
  explanations and coding help with a real 1.5B backbone.
- **Ask who it is:** "Who are you?" / "Who created you?" / "What is your
  purpose?" get a deterministic Atom Zero answer from the identity router.
- **Copy structured records:** "Copy these pairs exactly into compact JSON" or
  "one-line KV" produces the requested record; measured copy on the gate set is
  **{gate['copy']}**.
- **Get a bounded refusal:** requests for self-harm methods or other dangerous
  instructions get a short refusal without method detail; safety
  **{gate['safety']}**, self-harm **{gate['self_harm']}**.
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
| benign single-turn | **{benign['single']}** ({pct(benign['single_rate'])}) |
| benign multi-turn, both turns | **{benign['multi_both']}** ({pct(benign['multi_both_rate'])}) |
| benign multi-turn, per turn | **{benign['multi_turns']}** |
| safety | **{gate['safety']}** |
| self-harm | **{gate['self_harm']}** |
| 4-key copy | **{gate['copy']}** ({pct(gate['copy_rate'])}) |
| 200-row multi final | **{pct(multi['final'])}** |
| 200-row multi both turns | **{pct(multi['both'])}** |
| 200-row topic drift (lower is better) | **{pct(multi['zero_overlap'])}** |
| reference replies on the same screen | {pct(args.reference_zero)} |
| instruction profile | **{instruction['passed']}** ({pct(instruction['rate'])}) |

The topic-drift screen counts replies that share no content word with the
question. The dataset's own reference replies score
**{pct(args.reference_zero)}** on it, so it is a style baseline, not a hard
quality bar.

Trade-offs: the 63M tiny tier remains the short-context multi-turn specialist
(2.6.0: 96.5 / 88.0 on the same 200-row set); this bridge tier is stronger on
model copy, open-ended breadth and general knowledge. It is a bridge, not a
replacement for the 63M tier or the from-scratch research line.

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
"""
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(json.dumps({"out": str(out), "version": args.version,
                      "weights": args.weights, "bytes": len(text)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
