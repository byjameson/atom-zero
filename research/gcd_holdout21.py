"""Freeze the v27 GCD discovery set and fresh holdout21.

Discovery measures the unfixed failure cluster; holdout21 is the frozen reuse
set. Pairs are disjoint and neither split is used to train the adapter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in rows),
                    encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def make_rows(count: int, seed: int, split: str, used: set[tuple[int, int]],
              low: int = 2) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    while len(rows) < count:
        a = rng.randint(low, 9999)
        b = rng.randint(low, 9999)
        if a == b or (a, b) in used:
            continue
        used.add((a, b))
        used.add((b, a))
        value = gcd(a, b)
        rows.append({
            "id": f"gcd-{split}-{len(rows):03d}",
            "prompt": (f"What is the greatest common divisor of {a} and {b}? "
                       "End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "gcd", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=44)
    parser.add_argument("--discovery-seed", type=int, default=42)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[tuple[int, int]] = set()
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used, low=12)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout21", used)
    discovery_sha = write_jsonl(out / "gcd_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout21.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "gcd_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout21.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout21_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"gcd_discovery": discovery_manifest,
                "holdout21": holdout_manifest}
    (out / "threedomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
