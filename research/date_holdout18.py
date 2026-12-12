"""Freeze the v26 day-of-week discovery set and fresh holdout18.

Discovery measures the unfixed failure cluster; holdout18 is the frozen reuse
set. Neither is used to train the adapter. Date prompts are disjoint.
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


def weekday_of(value: str) -> str:
    return WEEKDAYS[date.fromisoformat(value).weekday()]


def read_prompts(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {json.loads(line)["prompt"] for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()}


def make_rows(count: int, seed: int, split: str,
              used: set[str]) -> list[dict]:
    rng = random.Random(seed)
    lo = date(1900, 1, 1).toordinal()
    hi = date(2100, 12, 31).toordinal()
    rows = []
    while len(rows) < count:
        value = date.fromordinal(rng.randint(lo, hi)).isoformat()
        prompt = (f"What day of the week is {value}? "
                  "End with 'Answer: Weekday'.")
        if prompt in used:
            continue
        used.add(prompt)
        answer = weekday_of(value)
        rows.append({
            "id": f"date-{split}-{len(rows):03d}",
            "prompt": prompt,
            "answer": f"Answer: {answer}",
            "final": answer,
            "check": {"kind": "weekday", "value": answer},
            "split": split,
        })
    return rows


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
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--holdout-rows", type=int, default=100)
    parser.add_argument("--discovery-rows", type=int, default=20)
    parser.add_argument("--seed", type=int, default=29)
    parser.add_argument("--discovery-seed", type=int, default=32)
    args = parser.parse_args(argv)

    out = Path(args.out_dir)
    used = set()
    for name in ("discovery.jsonl", "holdout15.jsonl", "holdout16.jsonl",
                 "holdout17.jsonl"):
        used |= read_prompts(out / name)

    discovery = make_rows(args.discovery_rows, args.discovery_seed,
                          "discovery", used)
    holdout = make_rows(args.holdout_rows, args.seed, "holdout18", used)
    discovery_sha = write_jsonl(out / "date_discovery.jsonl", discovery)
    holdout_sha = write_jsonl(out / "holdout18.jsonl", holdout)
    manifest = {
        "discovery": {"path": display_path(out / "date_discovery.jsonl"),
                      "rows": len(discovery), "sha256": discovery_sha,
                      "seed": args.discovery_seed},
        "holdout18": {"path": display_path(out / "holdout18.jsonl"),
                      "rows": len(holdout), "sha256": holdout_sha,
                      "seed": args.seed},
    }
    (out / "holdout18_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
