"""Build the v26 single multi-tool adapter dataset (time + date + small tools).

Balanced 300 time + 300 date + 150 small-function examples. Holdout19/20
prompts and their example values are excluded; no evaluation labels are shown.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.tool_adapter_v26 import TIME_CODES  # noqa: E402
from research.tool_adapter_v26_dates import DATE_CODES, SMALL_TOOLS  # noqa: E402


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


def time_values(path: Path) -> set[tuple[str, int]]:
    values = set()
    for row in read_jsonl(path):
        prompt = row.get("prompt", "")
        base = re.findall(r"(\d{2}:\d{2})", prompt)
        delta = re.search(r"plus (\d+) minutes", prompt)
        if base and delta:
            values.add((base[0], int(delta.group(1))))
    return values


def date_values(path: Path) -> set[str]:
    values = set()
    for row in read_jsonl(path):
        prompt = row.get("prompt", "")
        values |= set(re.findall(r"(\d{4}-\d{2}-\d{2})", prompt))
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
        ROOT / "data" / "tool_adapter_v26_multitool"))
    parser.add_argument("--time-rows", type=int, default=300)
    parser.add_argument("--date-rows", type=int, default=300)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--time-seed", type=int, default=37)
    parser.add_argument("--date-seed", type=int, default=38)
    args = parser.parse_args(argv)

    data = ROOT / "data" / "skills_v26"
    for required in ("holdout19.jsonl", "holdout20.jsonl"):
        if not (data / required).is_file():
            raise SystemExit(f"missing frozen holdout: {required}")
    blocked = set()
    for name in ("discovery.jsonl", "holdout15.jsonl", "holdout16.jsonl",
                 "holdout17.jsonl", "holdout18.jsonl", "holdout19.jsonl",
                 "holdout20.jsonl", "date_discovery.jsonl"):
        blocked |= read_prompts(data / name)
    blocked |= read_prompts(ROOT / "data" / "tool_adapter_v26"
                            / "train_mix.jsonl")
    blocked |= read_prompts(ROOT / "data" / "tool_adapter_v26_dates"
                            / "train_mix.jsonl")
    blocked_times = time_values(data / "holdout19.jsonl")
    blocked_dates = date_values(data / "holdout20.jsonl")

    rng = random.Random(args.time_seed)
    rows = []
    while len(rows) < args.time_rows:
        hh = rng.randint(0, 23)
        mm = rng.randint(0, 59)
        delta = rng.randint(0, 300)
        if (f"{hh:02d}:{mm:02d}", delta) in blocked_times:
            continue
        code = TIME_CODES[len(rows) % len(TIME_CODES)]
        prompt = (
            "Write only a Python function add_minutes(hhmm: str, minutes: int)"
            " -> str that adds minutes to a 24-hour HH:MM time, wraps past "
            f"midnight, and returns zero-padded HH:MM. Example: {hh:02d}:{mm:02d}"
            f" + {delta} -> ...")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "time_tool"})

    rng = random.Random(args.date_seed)
    lo = date(1900, 1, 1).toordinal()
    hi = date(2100, 12, 31).toordinal()
    date_rows = []
    while len(date_rows) < args.date_rows:
        value = date.fromordinal(rng.randint(lo, hi)).isoformat()
        if value in blocked_dates:
            continue
        code = DATE_CODES[len(date_rows) % len(DATE_CODES)]
        prompt = (
            "Write only a Python function weekday_of(value: str) -> str that "
            "returns the full English weekday name for a YYYY-MM-DD date. "
            f"Example: {value} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        date_rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "date_tool"})
    rows.extend(date_rows)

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
        "time_rows": sum(1 for row in rows if row["source"] == "time_tool"),
        "date_rows": sum(1 for row in rows if row["source"] == "date_tool"),
        "other_rows": sum(1 for row in rows
                          if row["source"] == "small_tool"),
        "blocked_holdout19_times": len(blocked_times),
        "blocked_holdout20_dates": len(blocked_dates),
        "time_seed": args.time_seed, "date_seed": args.date_seed,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
