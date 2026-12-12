"""Build the v26 tool-proposal adapter dataset.

The assistant target is correct Python code. Time examples teach the exact
HH:MM + minutes contract; the other functions keep the adapter from collapsing
to one template. Holdout17 prompts are excluded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TIME_CODES = [
    """def add_minutes(hhmm: str, minutes: int) -> str:
    hh, mm = map(int, hhmm.split(":"))
    total = (hh * 60 + mm + minutes) % 1440
    return f"{total // 60:02d}:{total % 60:02d}\"""",
    """def add_minutes(hhmm: str, minutes: int) -> str:
    hours, mins = [int(part) for part in hhmm.split(":")]
    total = (hours * 60 + mins + minutes) % (24 * 60)
    new_hours, new_mins = divmod(total, 60)
    return str(new_hours).zfill(2) + ":" + str(new_mins).zfill(2)""",
    """def add_minutes(hhmm: str, minutes: int) -> str:
    hours = int(hhmm[:2])
    mins = int(hhmm[3:])
    total = (hours * 60 + mins + minutes) % 1440
    return "%02d:%02d" % (total // 60, total % 60)""",
]

OTHER = [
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


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "tool_adapter_v26"))
    parser.add_argument("--time-rows", type=int, default=300)
    parser.add_argument("--other-rows", type=int, default=150)
    parser.add_argument("--seed", type=int, default=30)
    args = parser.parse_args(argv)
    rng = random.Random(args.seed)
    blocked = set()
    holdout17 = ROOT / "data" / "skills_v26" / "holdout17.jsonl"
    if holdout17.is_file():
        blocked = {norm(json.loads(line)["prompt"]) for line in
                   holdout17.read_text(encoding="utf-8").splitlines()
                   if line.strip()}

    rows = []
    for index in range(args.time_rows):
        hh = rng.randint(0, 23)
        mm = rng.randint(0, 59)
        delta = rng.randint(0, 300)
        code = TIME_CODES[index % len(TIME_CODES)]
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

    for index, (signature, body) in enumerate(OTHER):
        name = signature.split("(")[0]
        prompt = (f"Write only a Python function {signature} that does the "
                  "obvious thing indicated by its name. Return code only.")
        code = f"def {signature}:\n    {body}"
        rows.append({"messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": code},
        ], "source": "small_tool"})

    # Repeat the small tools to the requested count.
    small = [row for row in rows if row["source"] == "small_tool"]
    while sum(1 for row in rows if row["source"] == "small_tool") < args.other_rows:
        rows.append(dict(small[len(rows) % len(small)]))
    out = Path(args.out_dir)
    path = out / "train_mix.jsonl"
    sha = write_jsonl(path, rows)
    manifest = {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "rows": len(rows), "sha256": sha,
                "time_rows": args.time_rows,
                "other_rows": sum(1 for row in rows
                                  if row["source"] == "small_tool")}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
