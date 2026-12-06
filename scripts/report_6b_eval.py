"""Summarize a two-model 6B eval JSON (Gate 1 or Gate 2).

The JSON is produced by research/controller_eval.py. This script prints the
fresh/MBPP pass, valid, clean and patch counts plus the tool gate. It does not
infer a capability claim from a protocol-only result.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def summary(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for prefix in ("fresh", "mbpp"):
        out[prefix] = {
            "passed": data.get(f"{prefix}_passed"),
            "examples": data.get(f"{prefix}_examples"),
            "valid": data.get(f"{prefix}_valid_tool_tasks"),
            "clean": data.get(f"{prefix}_clean_tool_tasks"),
            "patch": data.get(f"{prefix}_patch_tasks"),
        }
    out["tool_gate"] = data.get("tool_gate")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json", type=Path)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--require-tool-gate", action="store_true")
    args = parser.parse_args()

    current = summary(args.json)
    print(f"eval {args.json}")
    for prefix in ("fresh", "mbpp"):
        row = current[prefix]
        print(f"{prefix:5s} pass {row['passed']}/{row['examples']}  "
              f"valid {row['valid']}  clean {row['clean']}  "
              f"patch {row['patch']}")
    gate = current["tool_gate"] or {}
    print("tool_gate", json.dumps(gate, sort_keys=True))
    print("note: pass counts are task-test counts; valid/clean/patch and "
          "tool_gate are protocol checks, not a capability claim")

    if args.baseline:
        base = summary(args.baseline)
        print(f"baseline {args.baseline}")
        for prefix in ("fresh", "mbpp"):
            for key in ("passed", "valid", "clean", "patch"):
                delta = (current[prefix][key] or 0) - (base[prefix][key] or 0)
                print(f"delta {prefix}.{key} {delta:+d}")

    if args.require_tool_gate and not gate.get("pass"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
