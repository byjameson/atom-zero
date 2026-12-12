"""Build the v26 day-of-week tool-proposal adapter dataset.

The assistant target is correct Python code. Date examples teach the exact
weekday contract; small functions keep the adapter from collapsing to one
template. Holdout18 and the date discovery prompts are excluded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATE_CODES = [
    '''from datetime import date

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")


def weekday_of(value: str) -> str:
    return WEEKDAYS[date.fromisoformat(value).weekday()]''',
    '''import datetime

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
        "Saturday", "Sunday"]


def weekday_of(value: str) -> str:
    return DAYS[datetime.date.fromisoformat(value).weekday()]''',
    '''from datetime import date

NAMES = {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday",
         4: "Friday", 5: "Saturday", 6: "Sunday"}


def weekday_of(value: str) -> str:
    parsed = date.fromisoformat(value)
    return NAMES[parsed.weekday()]''',
]

SMALL_TOOLS = [
    ("add(a, b)", "return a + b"),
    ("sub(a, b)", "return a - b"),
    ("mul(a, b)", "return a * b"),
    ("maximum(a, b)", "return a if a >= b else b"),
    ("minimum(a, b)", "return a if a <= b else b"),
    ("is_even(n)", "return n % 2 == 0"),
    ("reverse_text(text)", "return text[::-1]"),
    ("count_vowels(text)", "return sum(1 for ch in text.lower() if ch in \"aeiou\")"),
    ("rectangle_area(width, height)", "return width * height"),
    ("celsius_to_fahrenheit(c)", "return c * 9 / 5 + 32"),
    ("km_to_miles(km)", "return km * 0.621371"),
    ("miles_to_km(miles)", "return miles * 1.609344"),
    ("clamp(value, low, high)", "return max(low, min(value, high))"),
    ("absolute(n)", "return -n if n < 0 else n"),
    ("sum_list(values)", "return sum(values)"),
    ("first_item(values)", "return values[0] if values else None"),
    ("last_item(values)", "return values[-1] if values else None"),
    ("word_count(text)", "return len(text.split())"),
    ("starts_with(text, prefix)", "return text.startswith(prefix)"),
    ("ends_with(text, suffix)", "return text.endswith(suffix)"),
    ("square(n)", "return n * n"),
    ("cube(n)", "return n * n * n"),
    ("average(values)", "return sum(values) / len(values) if values else 0"),
    ("min_list(values)", "return min(values) if values else None"),
    ("max_list(values)", "return max(values) if values else None"),
]


def norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def read_prompts(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {norm(json.loads(line)["prompt"]) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()}


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "tool_adapter_v26_dates"))
    parser.add_argument("--date-rows", type=int, default=300)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=33)
    args = parser.parse_args(argv)
    rng = random.Random(args.seed)
    blocked = set()
    for name in ("holdout18.jsonl", "date_discovery.jsonl"):
        blocked |= read_prompts(ROOT / "data" / "skills_v26" / name)
    lo = date(1900, 1, 1).toordinal()
    hi = date(2100, 12, 31).toordinal()

    rows = []
    while len(rows) < args.date_rows:
        value = date.fromordinal(rng.randint(lo, hi)).isoformat()
        code = DATE_CODES[len(rows) % len(DATE_CODES)]
        prompt = (
            "Write only a Python function weekday_of(value: str) -> str that "
            "returns the full English weekday name for a YYYY-MM-DD date. "
            f"Example: {value} -> ... Return code only, no explanation.")
        if norm(prompt) in blocked:
            continue
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "date_tool"})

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
    manifest = {"path": display_path(path),
                "rows": len(rows), "sha256": sha,
                "date_rows": args.date_rows,
                "other_rows": sum(1 for row in rows
                                  if row["source"] == "small_tool")}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
