"""Build the v31 seventh-domain (prime counting) dataset with six-domain replay."""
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

PRIME_CODES = [
    '''def prime_count(n: int) -> int:
    if n < 2:
        return 0
    sieve = [True] * (n + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            for j in range(i * i, n + 1, i):
                sieve[j] = False
    return sum(sieve)''',
    '''def prime_count(n: int) -> int:
    if n < 2:
        return 0
    is_prime = [1] * (n + 1)
    is_prime[0] = is_prime[1] = 0
    for i in range(2, n + 1):
        if is_prime[i]:
            for j in range(i * 2, n + 1, i):
                is_prime[j] = 0
    return sum(is_prime)''',
    '''def prime_count(n: int) -> int:
    if n < 2:
        return 0
    total = 0
    for value in range(2, n + 1):
        prime = True
        divisor = 2
        while divisor * divisor <= value:
            if value % divisor == 0:
                prime = False
                break
            divisor += 1
        if prime:
            total += 1
    return total''',
]

RESERVED = {10, 20, 30, 40, 50, 60,
            100, 150, 200, 250, 300, 400}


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


def prime_values(path: Path) -> set[int]:
    values = set()
    for row in read_jsonl(path):
        match = re.search(r"up to (\d+)", row.get("prompt", ""))
        if match:
            values.add(int(match.group(1)))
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
        ROOT / "data" / "tool_adapter_v27_sevendomain"))
    parser.add_argument("--prime-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=60)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=61)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout25.jsonl", "prime_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v26_sixdomain" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing six-domain train mix")

    blocked = read_prompts(data / "holdout25.jsonl")
    blocked |= read_prompts(data / "prime_discovery.jsonl")
    blocked_values = prime_values(data / "holdout25.jsonl")
    blocked_values |= prime_values(data / "prime_discovery.jsonl")
    blocked_values |= RESERVED

    rng = random.Random(args.seed)
    rows = []
    used_values: set[int] = set()
    while len(rows) < args.prime_rows:
        n = rng.randint(0, 500)
        if n in blocked_values or n in used_values:
            continue
        used_values.add(n)
        code = PRIME_CODES[len(rows) % len(PRIME_CODES)]
        prompt = (
            "Write only a Python function prime_count(n: int) -> int that "
            "returns the number of primes less than or equal to n. "
            f"Example: {n} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "prime_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool", "factorial_tool"):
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
        "prime_rows": sum(1 for row in rows
                          if row["source"] == "prime_tool"),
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
