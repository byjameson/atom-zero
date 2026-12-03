"""Summarize multi-turn seeds and compare a candidate with a baseline.

Reads JSON files produced by ``research/multi_turn_eval_v3.py``. The default
patterns expect files named ``v24_s43_multi.json`` / ``v25_s43_multi.json``.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import re
from pathlib import Path

METRICS = ("final_rate", "both_rate", "turn_rate", "zero_overlap_rate")


def _seed(path: Path) -> int:
    match = re.search(r"_s(\d+)_", path.name)
    return int(match.group(1)) if match else -1


def _load(pattern: str) -> dict[int, dict]:
    rows = {}
    for name in sorted(glob.glob(pattern)):
        path = Path(name)
        data = json.loads(path.read_text(encoding="utf-8"))
        rows[_seed(path)] = {key: float(data[key]) for key in METRICS}
    return rows


def _summary(values: list[float]) -> dict:
    mean = sum(values) / len(values)
    if len(values) > 1:
        var = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
        stdev = math.sqrt(var)
        half = 1.96 * stdev / math.sqrt(len(values))
    else:
        stdev = half = 0.0
    return {"mean": round(mean, 4), "stdev": round(stdev, 4),
            "ci95": round(half, 4), "n": len(values)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default="tmp/v24_s*_multi.json")
    parser.add_argument("--candidate", default="tmp/v25_s*_multi.json")
    args = parser.parse_args()
    baseline = _load(args.baseline)
    candidate = _load(args.candidate)
    seeds = sorted(set(baseline) & set(candidate))
    if not seeds:
        raise SystemExit("no matching seeds")
    print("seed  metric                 baseline  candidate  delta")
    for seed in seeds:
        for metric in METRICS:
            b = baseline[seed][metric]
            c = candidate[seed][metric]
            print(f"{seed:4d}  {metric:20s} {b:8.4f}  {c:8.4f}  {c - b:+.4f}")
    print()
    for metric in METRICS:
        b = _summary([baseline[seed][metric] for seed in seeds])
        c = _summary([candidate[seed][metric] for seed in seeds])
        print(f"{metric:20s} baseline={b} candidate={c}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
