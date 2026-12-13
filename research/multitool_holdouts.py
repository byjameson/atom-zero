"""Freeze fresh holdout19 (time) and holdout20 (date) for the multi-tool stage.

Both splits are disjoint from all earlier discovery/holdout prompts and from the
existing single-domain training mixes. The multi-tool adapter never sees them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")


def add_minutes(hhmm: str, minutes: int) -> str:
    hours, mins = (int(part) for part in hhmm.split(":"))
    total = (hours * 60 + mins + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def weekday_of(value: str) -> str:
    return WEEKDAYS[date.fromisoformat(value).weekday()]


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def read_prompts(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    prompts = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if "prompt" in row:
            prompts.add(norm(row["prompt"]))
        elif "messages" in row:
            for message in row["messages"]:
                if message.get("role") == "user":
                    prompts.add(norm(message.get("content", "")))
                    break
    return prompts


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
    parser.add_argument("--data-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--block-dir", default=str(
        ROOT / "data" / "skills_v26"))
    parser.add_argument("--rows", type=int, default=100)
    parser.add_argument("--time-seed", type=int, default=34)
    parser.add_argument("--date-seed", type=int, default=35)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    block = Path(args.block_dir)
    used = set()
    for name in ("discovery.jsonl", "holdout15.jsonl", "holdout16.jsonl",
                 "holdout17.jsonl", "date_discovery.jsonl",
                 "holdout18.jsonl"):
        used |= read_prompts(block / name)
    for path in (ROOT / "data" / "tool_adapter_v26" / "train_mix.jsonl",
                 ROOT / "data" / "tool_adapter_v26_dates" / "train_mix.jsonl",
                 ROOT / "data" / "tool_adapter_v26_multitool"
                 / "train_mix.jsonl"):
        used |= read_prompts(path)

    time_rng = random.Random(args.time_seed)
    time_rows = []
    while len(time_rows) < args.rows:
        base = f"{time_rng.randint(0, 23):02d}:{time_rng.randint(0, 59):02d}"
        delta = time_rng.randint(0, 300)
        prompt = (f"What time is {base} plus {delta} minutes? "
                  "End with 'Answer: HH:MM'.")
        key = norm(prompt)
        if key in used:
            continue
        used.add(key)
        answer = add_minutes(base, delta)
        time_rows.append({
            "id": f"time-holdout19-{len(time_rows):03d}",
            "prompt": prompt,
            "answer": f"Answer: {answer}",
            "final": answer,
            "check": {"kind": "hhmm", "value": answer},
            "split": "holdout19",
        })

    date_rng = random.Random(args.date_seed)
    lo = date(1900, 1, 1).toordinal()
    hi = date(2100, 12, 31).toordinal()
    date_rows = []
    while len(date_rows) < args.rows:
        value = date.fromordinal(date_rng.randint(lo, hi)).isoformat()
        prompt = (f"What day of the week is {value}? "
                  "End with 'Answer: Weekday'.")
        key = norm(prompt)
        if key in used:
            continue
        used.add(key)
        answer = weekday_of(value)
        date_rows.append({
            "id": f"date-holdout20-{len(date_rows):03d}",
            "prompt": prompt,
            "answer": f"Answer: {answer}",
            "final": answer,
            "check": {"kind": "weekday", "value": answer},
            "split": "holdout20",
        })

    time_sha = write_jsonl(data / "holdout19.jsonl", time_rows)
    date_sha = write_jsonl(data / "holdout20.jsonl", date_rows)
    time_manifest = {"path": display_path(data / "holdout19.jsonl"),
                     "rows": len(time_rows), "sha256": time_sha,
                     "seed": args.time_seed}
    date_manifest = {"path": display_path(data / "holdout20.jsonl"),
                     "rows": len(date_rows), "sha256": date_sha,
                     "seed": args.date_seed}
    (data / "holdout19_manifest.json").write_text(
        json.dumps(time_manifest, indent=2) + "\n", encoding="utf-8")
    (data / "holdout20_manifest.json").write_text(
        json.dumps(date_manifest, indent=2) + "\n", encoding="utf-8")
    combined = {"holdout19": time_manifest, "holdout20": date_manifest}
    (data / "multitool_holdouts_manifest.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(combined, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
