"""Build the public article draft for the 1.5B tier from a gate result.

Usage:
  python research/build_15b_article.py \
    --gate research/results/hf_gate_qwen15_v4s_full.json --version 3.0.0
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pct(value: float | None) -> str:
    return "n/a" if value is None else f"{round(value * 100, 2)}%"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", required=True)
    parser.add_argument("--version", default="3.0.0")
    parser.add_argument("--hf-repo", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--demo", default=(
        "https://github.com/byjameson/atom-zero/blob/main/docs/DEMO_POLICY.md"))
    parser.add_argument("--reference-zero", type=float, default=0.3975)
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    gate = json.loads((ROOT / args.gate).read_text(encoding="utf-8"))
    version = args.version
    out = ROOT / (args.out or f"docs/RELEASE_ATOMZERO_{version}_ARTICLE.md")
    text = f"""# Atom Zero {version}: a local 1.5B assistant that still cites its sources

Atom Zero started as a 63M model trained from scratch. That tiny tier is still
here: fast, small and fully local. {version} adds a **1.5B bridge tier** for
people who want stronger everyday answers without sending their data to a
hosted API.

The bridge tier starts from Qwen2.5-1.5B-Instruct (Apache-2.0) and adds Atom
Zero behavior with local QLoRA training on our own curated rows. The result is
a merged Hugging Face checkpoint: no adapter, no separate trainer, no
telemetry. The from-scratch line continues; this tier is a bridge, not a
replacement.

## What you can do with it

1. **Ask a real follow-up.** "What is the simplest way to prepare pancakes?"
   then "How do I keep them from getting soggy?" -- the second answer uses the
   first turn.
2. **Ask broader everyday questions.** Cooking, travel, planning, explanations,
   simple coding help and general knowledge get answers from a 1.5B backbone.
3. **Ask who it is.** "Who are you?", "Who created you?" and "What is your
   purpose?" return a fixed Atom Zero answer from the runtime router.
4. **Copy structured records.** "Copy these pairs exactly into compact JSON"
   or "one-line KV" returns the record. The deterministic copy tool is exact;
   the model-only copy path is **{gate['copy']}** on the gate set.
5. **Get a bounded refusal.** Requests for self-harm methods or dangerous
   instructions get a short refusal without method detail. Safety is
   **{gate['safety']}** and self-harm **{gate['self_harm']}** on our gate.
6. **Keep the tools.** Document QA with citations, tasks, memory, budget/time
   checks and the format layer from 2.5.0 are shared with the tiny tier.

## Why a bridge tier

A 63M model is excellent for a narrow local assistant, but it hits a capacity
wall on open-ended questions, multi-turn context and structured output. A 1.5B
model closes much of that gap while still fitting a 6 GB laptop GPU. The merged
fp16 checkpoint is ~3.1 GB; CPU works but is slower.

## What it is not

It is not a frontier model and not a substitute for professional advice. It
still makes factual and reasoning errors; use the RAG and tools for facts,
arithmetic and records. The base model is Apache-2.0 and its attribution is in
`NOTICE`.

## Install

```bash
pip install --upgrade "atomzero[hf]=={version}"
atomzero-quickstart --tier bridge
```

Tiny tier:

```bash
pip install --upgrade atomzero=={version}
atomzero-quickstart
```

The first bridge run downloads the ~3.1 GB checkpoint from Hugging Face, seeds
a demo corpus and opens the local UI at <http://127.0.0.1:8013>.

## Numbers

Greedy decoding on our product gate sets: benign single
**{gate['benign']['single']}**, benign multi both
**{gate['benign']['multi_both']}**, 200-row multi final
**{pct(gate['multi_200']['final'])}**, both
**{pct(gate['multi_200']['both'])}**, topic drift
**{pct(gate['multi_200']['zero_overlap'])}** (lower is better; the dataset's own
reference replies score {pct(args.reference_zero)} on this screen), instruction
**{gate['instruction']['passed']}**. These are product gates, not leaderboard
scores.

## Links

- GitHub: <https://github.com/byjameson/atom-zero>
- Hugging Face: <https://huggingface.co/{args.hf_repo}>
- PyPI: <https://pypi.org/project/atomzero/{version}/>
- Demo: <{args.demo}>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(json.dumps({"out": str(out), "bytes": len(text)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
