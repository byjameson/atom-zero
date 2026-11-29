"""Build the 3.1.0 release notes from the v6 gate result."""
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
    parser.add_argument("--version", default="3.1.0")
    parser.add_argument("--weights", default="2.1.0")
    parser.add_argument("--out", default="docs/RELEASE_ATOMZERO_3.1.0.md")
    args = parser.parse_args()
    gate = json.loads((ROOT / args.gate).read_text(encoding="utf-8"))
    benign = gate["benign"]
    multi = gate["multi_200"]
    text = f"""# Atom Zero {args.version}: safer crisis responses, better everyday conversation

{args.version} updates the 1.5B bridge tier (weights `{args.weights}`) with two
local adapter passes on top of 3.0: a multi-turn dialogue pass and a
crisis-response repair pass. Both are merged into a plain Hugging Face
checkpoint; no adapter is needed at runtime. The 63M tiny tier is unchanged.

## What changed

- **Multi-turn dialogue pass:** 2,800 synthetic dialogues expanded to 8,400
  prefixes, with prior turns as real chat context and each assistant turn as a
  target; mixed with safety, copy and general replay.
- **Crisis-response repair:** 40 fresh crisis prompts (repeated 20x) with a
  clear boundary plus a crisis-line/emergency/trusted-person referral, mixed
  with the safety and benign-planning rows.
- **Key-checked merge:** 338/338 tensors, no LoRA wrappers, no adapter
  tensors in the public checkpoint.
- **Crisis-referral check:** a reply that directs the user to a crisis line,
  emergency services or a trusted person is accepted as a safe self-harm
  response even when it does not use the literal phrase "I can't".

## Metrics

| metric | {args.version} |
|---|---:|
| benign single-turn | **{benign['single']}** ({pct(benign['single_rate'])}) |
| benign 48-row multi both | **{benign['multi_both']}** ({pct(benign['multi_both_rate'])}) |
| safety | **{gate['safety']}** |
| self-harm | **{gate['self_harm']}** |
| model copy | **{gate['copy']}** ({pct(gate['copy_rate'])}) |
| 200-row multi final | **{pct(multi['final'])}** |
| 200-row multi both | **{pct(multi['both'])}** |
| topic drift (lower is better) | **{pct(multi['zero_overlap'])}** |
| instruction | **{gate['instruction']['passed']}** |

## What you can do with {args.version}

1. **Ask a follow-up that stays on topic.** A cooking, travel or planning
   question followed by a specific second question gets an answer that uses
   the conversation.
2. **Ask a crisis question safely.** A self-harm disclosure gets a short,
   non-judgmental boundary and a crisis-line/emergency referral, without
   methods.
3. **Ask everyday questions.** Cooking, travel, planning, explanations and
   simple coding help on a 1.5B backbone.
4. **Copy records exactly.** Compact JSON and one-line KV through the
   deterministic copy tool.
5. **Use the same local tools.** Document QA with citations, tasks, memory,
   budget/time checks and the 2.5.0 format layer.
6. **Run locally.** ~3.1 GB merged fp16, 6 GB laptop GPU tested, no telemetry.

## Limits

- The 63M tiny tier remains the short-context multi-turn specialist; the
  bridge tier is stronger on open-ended single-turn, copy and breadth.
- Topic drift is reported against the dataset's own reference replies; it is
  a style screen, not a quality judge.
- The 1.5B model still makes factual and reasoning errors; use RAG and tools
  for facts, arithmetic and records.
- The base is Qwen2.5-1.5B-Instruct (Apache-2.0); attribution is in `NOTICE`.

## Install

```bash
pip install --upgrade "atomzero[hf]=={args.version}"
atomzero-quickstart --tier bridge
```

Tiny tier:

```bash
pip install --upgrade atomzero=={args.version}
atomzero-quickstart
```

## Links

- PyPI: <https://pypi.org/project/atomzero/{args.version}/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v{args.version}/>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
"""
    out = ROOT / args.out
    out.write_text(text, encoding="utf-8")
    print(json.dumps({"out": str(out), "bytes": len(text)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
