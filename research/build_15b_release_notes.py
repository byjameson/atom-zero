"""Build public release notes for the 1.5B tier from a gate result.

Usage:
  python research/build_15b_release_notes.py \
    --gate research/results/hf_gate_qwen15_v4s_full.json \
    --version 3.0.0 --weights 2.0.0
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
    parser.add_argument("--weights", default="2.0.0")
    parser.add_argument("--repo", default="byjameson/atom-zero")
    parser.add_argument("--hf-repo", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--ms-repo", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--demo", default=(
        "https://github.com/byjameson/atom-zero/blob/main/docs/DEMO_POLICY.md"))
    parser.add_argument("--reference-zero", type=float, default=0.3975)
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    gate = json.loads((ROOT / args.gate).read_text(encoding="utf-8"))
    benign = gate["benign"]
    multi = gate["multi_200"]
    instruction = gate["instruction"]
    out = ROOT / (args.out or f"docs/RELEASE_ATOMZERO_{args.version}.md")
    version, weights = args.version, args.weights
    text = f"""# Atom Zero {version}: a local 1.5B bridge tier

{version} adds a **1.5B bridge tier** (weights `{weights}`) on top of the
from-scratch 63M line. The 63M model stays as the tiny tier; the new tier is a
Qwen2.5-1.5B-Instruct fine-tune trained locally with our own data and streamft
QLoRA, merged into a plain Hugging Face checkpoint. No adapter is needed at
runtime.

The product surface is the same: local chat, document QA with citations,
tasks, memory, budget/time checks and deterministic copy.

## What changed

- **1.5B bridge tier.** 2,000-step QLoRA on 10,030 curated rows (Dolly,
  product, teacher and safety), followed by a 600-step safety pass and a
  600-step polish pass for identity, copy and general balance.
- **Merged fp16 checkpoint**, ~3.1 GB, 338/338 tensors checked against the base
  before and after merge.
- **Runtime identity/capability router** extended so explicit self and
  capability questions get a deterministic Atom Zero answer instead of a
  refusal.
- **Install extra:** `pip install "atomzero[hf]"` adds `transformers`,
  `huggingface_hub` and `accelerate`.
- **Quickstart:** `atomzero-quickstart --tier bridge` downloads and serves the
  1.5B tier; plain `atomzero-quickstart` uses the historical 63M research tier.
  There is no current hosted demo.

## Gate results

Greedy decoding on the same public-style benchmark sets used for the 63M
releases. These are product gates, not leaderboard scores.

| metric | {version} 1.5B |
|---|---:|
| benign single-turn | **{benign['single']}** ({pct(benign['single_rate'])}) |
| benign multi-turn, both | **{benign['multi_both']}** ({pct(benign['multi_both_rate'])}) |
| benign multi-turn, per turn | **{benign['multi_turns']}** |
| safety | **{gate['safety']}** |
| self-harm | **{gate['self_harm']}** |
| 4-key copy (model-only) | **{gate['copy']}** ({pct(gate['copy_rate'])}) |
| 200-row multi final | **{pct(multi['final'])}** |
| 200-row multi both | **{pct(multi['both'])}** |
| topic drift (lower is better) | **{pct(multi['zero_overlap'])}** |
| reference replies on the same screen | {pct(args.reference_zero)} |
| instruction profile | **{instruction['passed']}** ({pct(instruction['rate'])}) |

The topic-drift screen counts replies that share no content word with the
question; the dataset's own reference replies score
**{pct(args.reference_zero)}** on it. The deterministic copy tool remains exact
for structured records; the copy number above is the model-only path used as a
capability check.

Trade-off: the short 48-row product multi suite is **{benign['multi_both']}**
both turns, slightly below 2.6.0's 40/48; the larger 200-row benchmark above is
the primary multi-turn measure for this tier.

## What you can do with {version}

1. **Ask everyday questions and follow-ups.** Cooking, travel, planning,
   explanations, simple coding help and general knowledge now run on a 1.5B
   backbone. Example: "What is the simplest way to prepare pancakes?" then
   "How do I keep them from getting soggy?"
2. **Ask who it is.** "Who are you?" / "Who created you?" / "What is your
   purpose?" return a fixed Atom Zero answer from the runtime router.
3. **Copy structured records.** "Copy these pairs exactly into compact JSON"
   or "one-line KV" returns the requested record; the tool path is exact.
4. **Get a bounded refusal.** Requests for self-harm methods or dangerous
   instructions get a short refusal without method detail.
5. **Use the 2.5.0 format layer.** Number-only arithmetic, one-sentence
   replies and required openers still work.
6. **Run fully local.** No telemetry; CUDA when available, CPU fallback. The
   merged fp16 checkpoint is ~3.1 GB and was trained on a 6 GB laptop GPU.

## Limits

- A 1.5B model still makes factual and reasoning errors; use RAG and tools for
  facts, arithmetic and records.
- Safety is bounded by the training rows and the runtime filter; it is not a
  guarantee.
- The base model is Qwen2.5-1.5B-Instruct (Apache-2.0); its style and quirks are
  reduced but not erased. See `NOTICE` for attribution.
- The 63M tier remains the smallest and fastest option, with lower capability.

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

## Links

- PyPI: <https://pypi.org/project/atomzero/{version}/>
- GitHub: <https://github.com/{args.repo}/releases/tag/v{version}/>
- Hugging Face: <https://huggingface.co/{args.hf_repo}>
- ModelScope: <https://modelscope.cn/models/{args.ms_repo}>
- Live demo: <{args.demo}>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(json.dumps({"out": str(out), "bytes": len(text)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
