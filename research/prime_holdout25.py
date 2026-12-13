"""Freeze the v31 prime-counting discovery set and fresh holdout25."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESERVED = {10, 20, 30, 40, 50, 60,
            100, 150, 200, 250, 300, 400}


def prime_count(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("non-negative integer required")
    if n < 2:
        return 0
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0:2] = b"\x00\x00"
    limit = int(n ** 0.5)
    for i in range(2, limit + 1):
        if sieve[i]:
            start = i * i
            sieve[start:n + 1:i] = b"\x00" * (((n - start) // i) + 1)
    return sum(sieve)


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
        n = rng.randint(0, 500)
        if n in used or n in RESERVED:
            continue
        used.add(n)
        value = prime_count(n)
        rows.append({
            "id": f"prime-{split}-{len(rows):03d}",
            "prompt": (f"How many primes are there up to {n}? "
                       "End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "prime_count", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=59)
    parser.add_argument("--discovery-seed", type=int, default=58)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[int] = set()
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout25", used)
    discovery_sha = write_jsonl(out / "prime_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout25.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "prime_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout25.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout25_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"prime_discovery": discovery_manifest,
                "holdout25": holdout_manifest}
    (out / "sevendomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
