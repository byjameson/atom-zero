"""Freeze the v32 modular-exponentiation discovery set and fresh holdout26."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESERVED = [
    (2, 10, 1000), (3, 5, 7), (5, 0, 13), (10, 3, 17), (7, 2, 11),
    (123, 456, 789),
    (17, 23, 31), (99, 100, 101), (256, 12, 1000), (1000, 7, 9973),
    (42, 0, 97), (13, 37, 1000003),
]


def mod_pow(base: int, exponent: int, modulus: int) -> int:
    if isinstance(base, bool) or not isinstance(base, int) or base < 0:
        raise ValueError("non-negative integer base required")
    if isinstance(exponent, bool) or not isinstance(exponent, int) \
            or exponent < 0:
        raise ValueError("non-negative integer exponent required")
    if isinstance(modulus, bool) or not isinstance(modulus, int) \
            or modulus < 1:
        raise ValueError("positive integer modulus required")
    return pow(base, exponent, modulus)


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


def make_rows(count: int, seed: int, split: str,
              used: set[tuple[int, int, int]]) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    while len(rows) < count:
        triple = (rng.randint(2, 500), rng.randint(0, 2000),
                  rng.randint(2, 100000))
        if triple in used:
            continue
        used.add(triple)
        base, exponent, modulus = triple
        value = mod_pow(base, exponent, modulus)
        rows.append({
            "id": f"modpow-{split}-{len(rows):03d}",
            "prompt": (f"What is {base}^{exponent} mod {modulus}? "
                       "End with 'Answer: <integer>'."),
            "answer": f"Answer: {value}",
            "final": str(value),
            "check": {"kind": "mod_pow", "value": value},
            "split": split,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=63)
    parser.add_argument("--discovery-seed", type=int, default=62)
    args = parser.parse_args(argv)

    out = Path(args.data_dir)
    used: set[tuple[int, int, int]] = set(RESERVED)
    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout26", used)
    discovery_sha = write_jsonl(out / "modpow_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout26.jsonl", holdout)
    discovery_manifest = {
        "path": display_path(out / "modpow_discovery.jsonl"),
        "rows": len(discovery), "sha256": discovery_sha,
        "seed": args.discovery_seed,
    }
    holdout_manifest = {
        "path": display_path(out / "holdout26.jsonl"),
        "rows": len(holdout), "sha256": holdout_sha,
        "seed": args.seed,
    }
    (out / "holdout26_manifest.json").write_text(
        json.dumps(holdout_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"modpow_discovery": discovery_manifest,
                "holdout26": holdout_manifest}
    (out / "eightdomain_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
