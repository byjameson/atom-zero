"""Build the v29 fifth-domain (Fibonacci) dataset with four-domain replay.

750 rows: 300 Fibonacci + 75 time + 75 date + 75 GCD + 75 Collatz + 150 small.
Holdout23/Fibonacci discovery values are excluded.
"""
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

FIB_CODES = [
    '''def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a''',
    '''def fib(n: int) -> int:
    a, b = 0, 1
    while n > 0:
        a, b = b, a + b
        n -= 1
    return a''',
    '''def fib(n: int) -> int:
    memo = {0: 0, 1: 1}
    def _fib(k):
        if k not in memo:
            memo[k] = _fib(k - 1) + _fib(k - 2)
        return memo[k]
    return _fib(n)''',
]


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


def fib_values(path: Path) -> set[int]:
    values = set()
    for row in read_jsonl(path):
        match = re.search(r"What is F\((\d+)\)", row.get("prompt", ""))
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
        ROOT / "data" / "tool_adapter_v26_fivedomain"))
    parser.add_argument("--fib-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=75)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=52)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout23.jsonl", "fibonacci_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v26_fourdomain" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing four-domain train mix")

    blocked = read_prompts(data / "holdout23.jsonl")
    blocked |= read_prompts(data / "fibonacci_discovery.jsonl")
    blocked_values = fib_values(data / "holdout23.jsonl")
    blocked_values |= fib_values(data / "fibonacci_discovery.jsonl")

    rng = random.Random(args.seed)
    rows = []
    while len(rows) < args.fib_rows:
        n = rng.randint(0, 300)
        if n in blocked_values:
            continue
        code = FIB_CODES[len(rows) % len(FIB_CODES)]
        prompt = (
            "Write only a Python function fib(n: int) -> int that returns "
            "F(n) where F(0)=0 and F(1)=1. "
            f"Example: {n} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "fibonacci_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool"):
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
        "fibonacci_rows": sum(1 for row in rows
                              if row["source"] == "fibonacci_tool"),
        "time_replay": sum(1 for row in rows
                           if row["source"] == "time_tool"),
        "date_replay": sum(1 for row in rows
                           if row["source"] == "date_tool"),
        "gcd_replay": sum(1 for row in rows
                          if row["source"] == "gcd_tool"),
        "collatz_replay": sum(1 for row in rows
                              if row["source"] == "collatz_tool"),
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
