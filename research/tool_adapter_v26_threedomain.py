"""Build the v27 third-domain (GCD) adapter dataset with time/date replay.

650 rows: 300 GCD + 100 time replay + 100 date replay + 150 small functions.
Holdout21/GCD discovery pairs are excluded.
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

GCD_CODES = [
    '''def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a''',
    '''def gcd(a: int, b: int) -> int:
    if b == 0:
        return a
    return gcd(b, a % b)''',
    '''def gcd(a: int, b: int) -> int:
    while b != 0:
        a, b = b, divmod(a, b)[1]
    return a''',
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


def gcd_pairs(path: Path) -> set[tuple[int, int]]:
    pairs = set()
    for row in read_jsonl(path):
        prompt = row.get("prompt", "")
        match = re.search(
            r"greatest common divisor of (\d+) and (\d+)", prompt)
        if match:
            a, b = int(match.group(1)), int(match.group(2))
            pairs.add((a, b))
            pairs.add((b, a))
    return pairs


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
        ROOT / "data" / "tool_adapter_v26_threedomain"))
    parser.add_argument("--gcd-rows", type=int, default=300)
    parser.add_argument("--replay-each", type=int, default=100)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=45)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout21.jsonl", "gcd_discovery.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen split: {required}")
    base_mix = ROOT / "data" / "tool_adapter_v26_multitool" / "train_mix.jsonl"
    if not base_mix.is_file():
        raise SystemExit("missing multi-tool train mix")

    blocked = read_prompts(data / "holdout21.jsonl")
    blocked |= read_prompts(data / "gcd_discovery.jsonl")
    blocked_pairs = gcd_pairs(data / "holdout21.jsonl")
    blocked_pairs |= gcd_pairs(data / "gcd_discovery.jsonl")

    rng = random.Random(args.seed)
    rows = []
    while len(rows) < args.gcd_rows:
        a = rng.randint(2, 9999)
        b = rng.randint(2, 9999)
        if a == b or (a, b) in blocked_pairs:
            continue
        code = GCD_CODES[len(rows) % len(GCD_CODES)]
        prompt = (
            "Write only a Python function gcd(a: int, b: int) -> int that "
            "returns the greatest common divisor of two positive integers. "
            f"Example: {a}, {b} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "gcd_tool"})

    replay = read_jsonl(base_mix)
    for source in ("time_tool", "date_tool"):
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
        "gcd_rows": sum(1 for row in rows if row["source"] == "gcd_tool"),
        "time_replay": sum(1 for row in rows
                           if row["source"] == "time_tool"),
        "date_replay": sum(1 for row in rows
                           if row["source"] == "date_tool"),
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
