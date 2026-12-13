"""Freeze the v29 Fibonacci discovery set and fresh holdout23."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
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


def make_rows(count: int, seed: int, split: str, used: set[int]) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    while len(rows) < count:
        n = rng.randint(0, 300)
        if n in used:
            continue
        used.add(n)
        value = fib(n)
        rows.append({
            "id": f"fib-{split}-{len(rows):03d}",
            "prompt": (f"What is F({n}) in the Fibonacci sequence, where "
                       "F(0)=0 and F(1)=1? End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "fibonacci", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=51)
    parser.add_argument("--discovery-seed", type=int, default=50)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[int] = set()
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout23", used)
    discovery_sha = write_jsonl(out / "fibonacci_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout23.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "fibonacci_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout23.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout23_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"fibonacci_discovery": discovery_manifest,
                "holdout23": holdout_manifest}
    (out / "fivedomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
