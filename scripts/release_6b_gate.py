"""Gate 3 checklist for the 6B SFT candidate.

Reads the Gate 1 base JSON and Gate 2 SFT JSON, checks the tool gates and task
pass deltas, and prints the remaining release checklist. This is a candidate
report, not an automatic release approval.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from report_6b_eval import summary

CHECKLIST = (
    "final -vast-190600 verified (13 parts + manifest + internal step 190600 + finite state)",
    "Gate 1 dense eval recorded",
    "Gate 2 SFT eval recorded",
    "tool gates pass for base and SFT",
    "task-test pass improvement (required for a coding-capability claim)",
    "2-of-3 seed rule (not satisfied by a single SFT seed)",
    "model cards, model/release docs and reproducible commands",
    "VM tests, verify_release.py, HF/PyPI/GitHub/ModelScope/dev.to/LinkedIn/X",
    "no ASI/RSI claim",
)


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-json", type=Path, required=True)
    parser.add_argument("--sft-json", type=Path, required=True)
    args = parser.parse_args()

    for path in (args.base_json, args.sft_json):
        if not path.is_file():
            print(f"missing: {path}")
            return 2

    base = summary(args.base_json)
    sft = summary(args.sft_json)
    print("base", args.base_json)
    print("sft ", args.sft_json)
    for label, row in (("base", base), ("sft", sft)):
        print(f"{label} fresh {row['fresh']}")
        print(f"{label} mbpp  {row['mbpp']}")
        print(f"{label} tool_gate {row['tool_gate']}")

    base_gate = bool((base["tool_gate"] or {}).get("pass"))
    sft_gate = bool((sft["tool_gate"] or {}).get("pass"))
    print("tool_gate_pass", base_gate, sft_gate)

    base_pass = (base["fresh"]["passed"] or 0) + (base["mbpp"]["passed"] or 0)
    sft_pass = (sft["fresh"]["passed"] or 0) + (sft["mbpp"]["passed"] or 0)
    print("task_pass base", base_pass, "sft", sft_pass,
          "delta", sft_pass - base_pass)
    if sft_pass <= base_pass:
        print("coding_capability_claim: NOT SUPPORTED (no task-pass improvement)")

    for key in ("valid", "clean", "patch"):
        for family in ("fresh", "mbpp"):
            delta = ((sft[family][key] or 0) - (base[family][key] or 0))
            print(f"delta {family}.{key} {delta:+d}")

    print("release_checklist:")
    for item in CHECKLIST:
        print(" [ ]", item)
    print("CANDIDATE ONLY: human release decision required; no ASI/RSI claim")
    return 0 if base_gate and sft_gate else 3


if __name__ == "__main__":
    raise SystemExit(main())
