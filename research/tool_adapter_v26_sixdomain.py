"""Build the v30 sixth-domain (factorial) dataset with five-domain replay."""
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

FACT_CODES = [
    '''def factorial(n: int) -> int:
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result''',
    '''def factorial(n: int) -> int:
    result = 1
    while n > 1:
        result *= n
        n -= 1
    return result''',
    '''def factorial(n: int) -> int:
    if n <= 1:
        return 1
    return n * factorial(n - 1)''',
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


def factorial_values(path: Path) -> set[int]:
    values = set()
    for row in read_jsonl(path):
        match = re.search(r"What is (\d+) factorial", row.get("prompt", ""))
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
        ROOT / "data" / "tool_adapter_v26_sixdomain"))
    parser.add_argument("--fact-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=60)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=56)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout24.jsonl", "factorial_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v26_fivedomain" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing five-domain train mix")

    blocked = read_prompts(data / "holdout24.jsonl")
    blocked |= read_prompts(data / "factorial_discovery.jsonl")
    blocked_values = factorial_values(data / "holdout24.jsonl")
    blocked_values |= factorial_values(data / "factorial_discovery.jsonl")

    rng = random.Random(args.seed)
    rows = []
    while len(rows) < args.fact_rows:
        n = rng.randint(0, 200)
        if n in blocked_values:
            continue
        code = FACT_CODES[len(rows) % len(FACT_CODES)]
        prompt = (
            "Write only a Python function factorial(n: int) -> int that "
            "returns n! where 0! = 1. "
            f"Example: {n} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "factorial_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool", "gcd_tool", "collatz_tool",
                   "fibonacci_tool"):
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
        "factorial_rows": sum(1 for row in rows
                              if row["source"] == "factorial_tool"),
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
