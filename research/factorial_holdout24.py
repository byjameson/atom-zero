"""Freeze the v30 factorial discovery set and fresh holdout24."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def factorial(n: int) -> int:
    return math.factorial(n)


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


def make_rows(count: int, seed: int, split: str, used: set[int]) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    while len(rows) < count:
        n = rng.randint(0, 200)
        if n in used:
            continue
        used.add(n)
        value = factorial(n)
        rows.append({
            "id": f"factorial-{split}-{len(rows):03d}",
            "prompt": (f"What is {n} factorial? "
                       "End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "factorial", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=55)
    parser.add_argument("--discovery-seed", type=int, default=54)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[int] = set()
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout24", used)
    discovery_sha = write_jsonl(out / "factorial_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout24.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "factorial_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout24.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout24_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"factorial_discovery": discovery_manifest,
                "holdout24": holdout_manifest}
    (out / "sixdomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
