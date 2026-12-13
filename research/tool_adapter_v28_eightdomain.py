"""Build the v32 eighth-domain (modular exponentiation) dataset
with seven-domain replay."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.tool_adapter_v26_dates import SMALL_TOOLS  # noqa: E402

MODPOW_CODES = [
    '''def mod_pow(base: int, exponent: int, modulus: int) -> int:
    if exponent == 0:
        return 1 % modulus
    half = mod_pow(base, exponent // 2, modulus)
    result = (half * half) % modulus
    if exponent % 2 == 1:
        result = (result * base) % modulus
    return result''',
    '''def mod_pow(base: int, exponent: int, modulus: int) -> int:
    result = 1
    base = base % modulus
    while exponent > 0:
        if exponent % 2 == 1:
            result = (result * base) % modulus
        base = (base * base) % modulus
        exponent = exponent // 2
    return result''',
    '''def mod_pow(base: int, exponent: int, modulus: int) -> int:
    result = 1
    for _ in range(exponent):
        result = (result * base) % modulus
    return result''',
]

RESERVED = {
    (2, 10, 1000), (3, 5, 7), (5, 0, 13), (10, 3, 17), (7, 2, 11),
    (123, 456, 789),
    (17, 23, 31), (99, 100, 101), (256, 12, 1000), (1000, 7, 9973),
    (42, 0, 97), (13, 37, 1000003),
}


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_prompts(path: Path) -> set[str]:
    prompts = set()
    for row in read_jsonl(path):
        if "prompt" in row:
            prompts.add(norm(row["prompt"]))
        elif "messages" in row:
            for message in row["messages"]:
                if message.get("role") == "user":
                    prompts.add(norm(message.get("content", "")))
                    break
    return prompts


def modpow_triples(path: Path) -> set[tuple[int, int, int]]:
    values: set[tuple[int, int, int]] = set()
    for row in read_jsonl(path):
        match = re.search(r"What is (\d+)\^(\d+) mod (\d+)",
                          row.get("prompt", ""))
        if match:
            values.add(tuple(int(part) for part in match.groups()))
    return values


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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(
        ROOT / "data" / "tool_adapter_v28_eightdomain"))
    parser.add_argument("--modpow-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=60)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=65)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout26.jsonl", "modpow_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v27_sevendomain" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing seven-domain train mix")

    blocked = read_prompts(data / "holdout26.jsonl")
    blocked |= read_prompts(data / "modpow_discovery.jsonl")
    blocked_triples = modpow_triples(data / "holdout26.jsonl")
    blocked_triples |= modpow_triples(data / "modpow_discovery.jsonl")
    blocked_triples |= set(RESERVED)

    rng = random.Random(args.seed)
    rows = []
    used: set[tuple[int, int, int]] = set()
    while len(rows) < args.modpow_rows:
        triple = (rng.randint(2, 50), rng.randint(0, 200),
                  rng.randint(2, 1000))
        if triple in blocked_triples or triple in used:
            continue
        used.add(triple)
        base, exponent, modulus = triple
        code = MODPOW_CODES[len(rows) % len(MODPOW_CODES)]
        prompt = (
            "Write only a Python function mod_pow(base: int, exponent: int, "
            "modulus: int) -> int that returns base ** exponent modulo "
            "modulus. "
            f"Example: {base}^{exponent} mod {modulus} -> ... "
            "Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "modpow_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool", "factorial_tool", "prime_tool"):
        selected = [row for row in replay if row["source"] == source]
        if len(selected) < args.replay_each:
            raise SystemExit(f"not enough replay rows: {source}")
        rows.extend(dict(row) for row in selected[:args.replay_each])

    for signature, body in SMALL_TOOLS:
        prompt = (f"Write only a Python function {signature} that does the "
                  "obvious thing indicated by its name. Return code only.")
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": f"def {signature}:\n    {body}"},
        ], "source": "small_tool"})
    small = [row for row in rows if row["source"] == "small_tool"]
    while sum(1 for row in rows if row["source"] == "small_tool") < args.other_rows:
        rows.append(dict(small[len(rows) % len(small)]))

    out = Path(args.out_dir)
    path = out / "train_mix.jsonl"
    sha = write_jsonl(path, rows)
    manifest = {
        "path": display_path(path), "rows": len(rows), "sha256": sha,
        "modpow_rows": sum(1 for row in rows
                           if row["source"] == "modpow_tool"),
        "time_replay": sum(1 for row in rows
                           if row["source"] == "time_tool"),
        "date_replay": sum(1 for row in rows
                           if row["source"] == "date_tool"),
        "gcd_replay": sum(1 for row in rows
                          if row["source"] == "gcd_tool"),
        "collatz_replay": sum(1 for row in rows
                              if row["source"] == "collatz_tool"),
        "fibonacci_replay": sum(1 for row in rows
                                if row["source"] == "fibonacci_tool"),
        "factorial_replay": sum(1 for row in rows
                                if row["source"] == "factorial_tool"),
        "prime_replay": sum(1 for row in rows
                             if row["source"] == "prime_tool"),
        "other_rows": sum(1 for row in rows
                          if row["source"] == "small_tool"),
        "seed": args.seed,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
