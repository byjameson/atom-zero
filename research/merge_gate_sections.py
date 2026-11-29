"""Merge gate result files, preferring the latest sections.

Usage:
  python research/merge_gate_sections.py --base a.json --override b.json \
    --out final.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--override", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    base = json.loads((ROOT / args.base).read_text(encoding="utf-8"))
    override = json.loads((ROOT / args.override).read_text(encoding="utf-8"))
    merged = dict(base)
    for key, value in override.items():
        if key in {"model", "sections"}:
            continue
        merged[key] = value
    merged["model"] = override.get("model", base.get("model"))
    merged["sections"] = sorted(set(base.get("sections", [])) |
                                set(override.get("sections", [])))
    out = ROOT / args.out
    out.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "sections": merged["sections"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
