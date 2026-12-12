"""Generate the v26 time-arithmetic discovery and fresh holdout15.

Domain: add a number of minutes to an HH:MM time, 24-hour, zero-padded. The
discovery set is used to detect the model's failure cluster; holdout15 is frozen
before the model proposes a tool and is used only to test reuse.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def add_minutes(hhmm: str, minutes: int) -> str:
    hours, mins = (int(part) for part in hhmm.split(":"))
    total = (hours * 60 + mins + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def write_jsonl(path: Path, rows: list[dict], newline: str = "\n") -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if newline != "\n":
        text = text.replace("\n", newline)
    path.write_bytes(text.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(discovery: int = 20, holdout: int = 100, seed: int = 26) -> dict:
    rng = random.Random(seed)
    data = {"discovery": [], "holdout15": []}
    seen = {"discovery": set(), "holdout15": set()}

    def make(split: str, index: int) -> dict:
        while True:
            hours = rng.randint(0, 23)
            mins = rng.randint(0, 59)
            delta = rng.randint(1, 300)
            base = f"{hours:02d}:{mins:02d}"
            prompt = (f"What time is {base} plus {delta} minutes? "
                      "End with 'Answer: HH:MM'.")
            if prompt not in seen[split]:
                seen[split].add(prompt)
                break
        answer = add_minutes(base, delta)
        return {
            "id": f"time-{split}-{index:03d}",
            "prompt": prompt,
            "answer": f"Answer: {answer}",
            "final": answer,
            "check": {"kind": "hhmm", "value": answer},
            "split": split,
        }

    for index in range(discovery):
        data["discovery"].append(make("discovery", index))
    for index in range(holdout):
        data["holdout15"].append(make("holdout15", index))
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "skills_v26"))
    parser.add_argument("--discovery", type=int, default=20)
    parser.add_argument("--holdout", type=int, default=100)
    parser.add_argument("--seed", type=int, default=26)
    args = parser.parse_args(argv)
    data = build(args.discovery, args.holdout, args.seed)
    out = Path(args.out_dir)
    manifest = {}
    for name, rows in data.items():
        path = out / f"{name}.jsonl"
        try:
            shown = path.resolve().relative_to(ROOT.resolve())
        except ValueError:
            shown = path
        manifest[name] = {
            "path": str(shown).replace("\\", "/"),
            "rows": len(rows),
            "sha256": write_jsonl(path, rows),
        }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
