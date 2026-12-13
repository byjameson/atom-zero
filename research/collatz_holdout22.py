"""Freeze the v28 Collatz discovery set and fresh holdout22."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collatz_steps(n: int) -> int:
    steps = 0
    while n != 1:
        n = 3 * n + 1 if n % 2 else n // 2
        steps += 1
    return steps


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


def make_rows(count: int, seed: int, split: str, used: set[int],
              low: int = 1) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    while len(rows) < count:
        n = rng.randint(low, 9999)
        if n in used:
            continue
        used.add(n)
        value = collatz_steps(n)
        rows.append({
            "id": f"collatz-{split}-{len(rows):03d}",
            "prompt": (f"How many Collatz steps does {n} take to reach 1? "
                       "End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "collatz", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=48)
    parser.add_argument("--discovery-seed", type=int, default=46)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[int] = set()
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used, low=2)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout22", used)
    discovery_sha = write_jsonl(out / "collatz_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout22.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "collatz_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout22.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout22_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"collatz_discovery": discovery_manifest,
                "holdout22": holdout_manifest}
    (out / "fourdomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
