"""Build the v28 fourth-domain (Collatz) dataset with time/date/GCD replay.

750 rows: 300 Collatz + 100 time + 100 date + 100 GCD + 150 small functions.
Holdout22/collatz discovery values are excluded.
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

COLLATZ_CODES = [
    '''def collatz_steps(n: int) -> int:
    steps = 0
    while n != 1:
        n = 3 * n + 1 if n % 2 else n // 2
        steps += 1
    return steps''',
    '''def collatz_steps(n: int) -> int:
    if n == 1:
        return 0
    if n % 2:
        return 1 + collatz_steps(3 * n + 1)
    return 1 + collatz_steps(n // 2)''',
    '''def collatz_steps(n: int) -> int:
    steps = 0
    while n > 1:
        n = (3 * n + 1) if (n & 1) else (n >> 1)
        steps += 1
    return steps''',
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


def collatz_values(path: Path) -> set[int]:
    values = set()
    for row in read_jsonl(path):
        match = re.search(r"Collatz steps does (\d+)", row.get("prompt", ""))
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
        ROOT / "data" / "tool_adapter_v26_fourdomain"))
    parser.add_argument("--collatz-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=100)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=49)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout22.jsonl", "collatz_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v26_threedomain" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing three-domain train mix")

    blocked = read_prompts(data / "holdout22.jsonl")
    blocked |= read_prompts(data / "collatz_discovery.jsonl")
    blocked_values = collatz_values(data / "holdout22.jsonl")
    blocked_values |= collatz_values(data / "collatz_discovery.jsonl")

    rng = random.Random(args.seed)
    rows = []
    while len(rows) < args.collatz_rows:
        n = rng.randint(1, 9999)
        if n in blocked_values:
            continue
        code = COLLATZ_CODES[len(rows) % len(COLLATZ_CODES)]
        prompt = (
            "Write only a Python function collatz_steps(n: int) -> int that "
            "returns the number of Collatz steps for a positive integer to "
            f"reach 1. Example: {n} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "collatz_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool", "gcd_tool"):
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
        "collatz_rows": sum(1 for row in rows
                            if row["source"] == "collatz_tool"),
        "time_replay": sum(1 for row in rows
                           if row["source"] == "time_tool"),
        "date_replay": sum(1 for row in rows
                           if row["source"] == "date_tool"),
        "gcd_replay": sum(1 for row in rows
                          if row["source"] == "gcd_tool"),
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
