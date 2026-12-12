"""Freeze holdout17 for the v26 Atom Zero tool-adapter stage."""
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


def prompts(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return {json.loads(line)["prompt"] for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(
        ROOT / "data" / "skills_v26" / "holdout17.jsonl"))
    parser.add_argument("--rows", type=int, default=100)
    parser.add_argument("--seed", type=int, default=28)
    args = parser.parse_args(argv)
    out = Path(args.out)
    used = set()
    for name in ("discovery.jsonl", "holdout15.jsonl", "holdout16.jsonl"):
        used |= prompts(ROOT / "data" / "skills_v26" / name)
    rng = random.Random(args.seed)
    rows = []
    while len(rows) < args.rows:
        base = f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}"
        delta = rng.randint(0, 300)
        prompt = (f"What time is {base} plus {delta} minutes? "
                  "End with 'Answer: HH:MM'.")
        if prompt in used:
            continue
        used.add(prompt)
        answer = add_minutes(base, delta)
        rows.append({"id": f"time-holdout17-{len(rows):03d}",
                     "prompt": prompt, "answer": f"Answer: {answer}",
                     "final": answer,
                     "check": {"kind": "hhmm", "value": answer},
                     "split": "holdout17"})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                           for row in rows), encoding="utf-8", newline="\n")
    manifest = {"path": str(out.relative_to(ROOT)).replace("\\", "/"),
                "rows": len(rows),
                "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                "seed": args.seed}
    (out.parent / "holdout17_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
