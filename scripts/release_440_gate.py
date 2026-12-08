"""4.4.0 2-of-3 gate for the v2 code LoRA seeds.

Reads ``pipeline_15b_lora_v2_s<seed>_ood_b.json`` (and optional
``_ood_a.json``) from a results directory, applies the frozen OOD-B bar
(10/30), and exits 0 only when at least two seeds meet it.

Usage:
    python scripts/release_440_gate.py --results-dir research/results
    python scripts/release_440_gate.py --bar 10 --min-seeds 2
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DEFAULT_BAR = 10


def load_seeds(results_dir: Path) -> dict[int, dict]:
    rows: dict[int, dict] = {}
    for path in sorted(results_dir.glob("pipeline_15b_lora_v2_s*_ood_b.json")):
        match = re.search(r"_s(\d+)_ood_b\.json$", path.name)
        if not match:
            continue
        seed = int(match.group(1))
        data = json.loads(path.read_text(encoding="utf-8"))
        ood_a_path = path.with_name(
            path.name.replace("_ood_b.json", "_ood_a.json"))
        ood_a = None
        if ood_a_path.is_file():
            ood_a = json.loads(
                ood_a_path.read_text(encoding="utf-8")).get("mbpp_passed")
        rows[seed] = {
            "ood_b": int(data.get("mbpp_passed", 0)),
            "examples": int(data.get("mbpp_examples", 30)),
            "ood_a": ood_a,
            "path": str(path),
        }
    return rows


def evaluate(rows: dict[int, dict], bar: int, min_seeds: int) -> tuple[bool, list[int]]:
    passing = sorted(seed for seed, row in rows.items()
                     if row["ood_b"] >= bar)
    return len(passing) >= min_seeds, passing


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default="research/results")
    parser.add_argument("--bar", type=int, default=DEFAULT_BAR)
    parser.add_argument("--min-seeds", type=int, default=2)
    args = parser.parse_args(argv)

    rows = load_seeds(Path(args.results_dir))
    if not rows:
        print("no v2 OOD-B results found")
        return 1

    print(f"{'seed':>4} {'OOD-B':>7} {'OOD-A':>7}  path")
    for seed in sorted(rows):
        row = rows[seed]
        ood_a = "-" if row["ood_a"] is None else f"{row['ood_a']}/{row['examples']}"
        print(f"{seed:>4} {row['ood_b']:>3}/{row['examples']:<3} "
              f"{ood_a:>7}  {row['path']}")

    ok, passing = evaluate(rows, args.bar, args.min_seeds)
    print(f"bar={args.bar}/{rows[sorted(rows)[0]]['examples']} "
          f"passing_seeds={passing} ({len(passing)}/{len(rows)})")
    if ok:
        print("GATE PASS: 2-of-3 OOD-B rule satisfied")
        return 0
    print("GATE FAIL: fewer than 2 seeds met the frozen bar")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
