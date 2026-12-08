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

# Exact MBPP solution code found in the v2 corpus during the contamination
# audit (research/audit_ood_contamination.py). Excluded from the clean score.
EXCLUDED_OOD_B = {49, 67}


def _task_id(row: dict) -> int | None:
    name = str(row.get("name", ""))
    match = re.search(r"mbpp_(\d+)$", name)
    return int(match.group(1)) if match else None


def clean_ood_b(data: dict) -> tuple[int, int]:
    """Pass count / examples after removing audited leaked tasks."""
    rows = data.get("mbpp") or []
    if not rows:
        return int(data.get("mbpp_passed", 0)), int(data.get("mbpp_examples", 30))
    kept = [r for r in rows if _task_id(r) not in EXCLUDED_OOD_B]
    return sum(int(r.get("success", 0)) for r in kept), len(kept)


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
            "clean": clean_ood_b(data)[0],
            "examples": int(data.get("mbpp_examples", 30)),
            "clean_examples": clean_ood_b(data)[1],
            "ood_a": ood_a,
            "path": str(path),
        }
    return rows


def evaluate(rows: dict[int, dict], bar: int, min_seeds: int) -> tuple[bool, list[int]]:
    passing = sorted(seed for seed, row in rows.items()
                     if row["clean"] >= bar)
    return len(passing) >= min_seeds, passing


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default="research/results")
    parser.add_argument("--bar", type=int, default=DEFAULT_BAR)
    parser.add_argument("--min-seeds", type=int, default=3)
    args = parser.parse_args(argv)

    rows = load_seeds(Path(args.results_dir))
    if not rows:
        print("no v2 OOD-B results found")
        return 1

    print(f"{'seed':>4} {'OOD-B raw':>10} {'OOD-B clean':>12} "
          f"{'OOD-A':>7}")
    for seed in sorted(rows):
        row = rows[seed]
        ood_a = "-" if row["ood_a"] is None else f"{row['ood_a']}/{row['examples']}"
        print(f"{seed:>4} {row['ood_b']:>3}/{row['examples']:<6} "
              f"{row['clean']:>3}/{row['clean_examples']:<8} {ood_a:>7}")

    ok, passing = evaluate(rows, args.bar, args.min_seeds)
    clean_examples = rows[sorted(rows)[0]]["clean_examples"]
    print(f"bar={args.bar}/{clean_examples} (clean, leaked 49/67 removed) "
          f"passing_seeds={passing} ({len(passing)}/{len(rows)})")
    if ok:
        print(f"GATE PASS: all {args.min_seeds} seeds met the frozen bar")
        return 0
    print(f"GATE FAIL: fewer than {args.min_seeds} seeds met the frozen bar")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
