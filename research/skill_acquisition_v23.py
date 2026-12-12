"""Generate the v23 teacher-assisted skill-acquisition data.

Two narrow, verifiable skills:
  arith: two-step arithmetic word problems with a whole-number answer;
  date:  date offset in days/weeks with an ISO date answer.

The teacher is deterministic (Python arithmetic/datetime), not a model. Train
and holdout use disjoint template families and disjoint entity pools. Holdout
answers are computed by the same teacher and frozen with SHA-256.

Schemas:
  train row: {"id","skill","prompt","answer","template","split":"train"}
  holdout:   {"id","skill","prompt","answer","check","template","split":"holdout"}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TRAIN_ENTITIES = (
    "crates", "trays", "shelves", "pallets", "bags", "racks", "boxes",
    "drums", "totes", "bins", "carts", "cases",
)
HOLDOUT_ENTITIES = (
    "lockers", "hampers", "skids", "trolleys", "cabinets", "baskets",
    "canisters", "cupboards", "dollies", "caddies", "hod", "scuttles",
)
TRAIN_ITEMS = ("jars", "vials", "bolts", "tiles", "bottles", "parts", "tubes")
HOLDOUT_ITEMS = ("clips", "washers", "spools", "bricks", "caps", "pins", "labels")

TRAIN_DATES = (
    "2025-01-14", "2025-02-03", "2025-03-21", "2025-04-09",
    "2025-05-27", "2025-06-15", "2025-07-04", "2025-08-22",
    "2025-09-10", "2025-10-29", "2025-11-17", "2025-12-06",
)
HOLDOUT_DATES = (
    "2027-01-08", "2027-02-19", "2027-03-30", "2027-04-14",
    "2027-05-25", "2027-06-07", "2027-07-18", "2027-08-29",
    "2027-09-03", "2027-10-21", "2027-11-11", "2027-12-24",
)


def _arith_train(template: str, rng: random.Random) -> tuple[str, int] | None:
    a = rng.randint(4, 24)
    b = rng.randint(3, 19)
    c = rng.randint(2, 40)
    if template == "a1":
        return (f"{a} {rng.choice(TRAIN_ENTITIES)} hold {b} "
                f"{rng.choice(TRAIN_ITEMS)} each; {c} "
                f"{rng.choice(TRAIN_ITEMS)} are removed. How many remain? "
                "Reply with one whole number.", a * b - c)
    if template == "a2":
        return (f"{a} {rng.choice(TRAIN_ENTITIES)} hold {b} "
                f"{rng.choice(TRAIN_ITEMS)} each, plus {c} loose "
                f"{rng.choice(TRAIN_ITEMS)}. What is the total? "
                "Reply with one whole number.", a * b + c)
    if template == "a3":
        return (f"A tank starts with {a} litres and receives {b} cans of {c} "
                "litres. How many litres now? Reply with one whole number.",
                a + b * c)
    if template == "a4":
        return (f"A press makes {a} parts per hour for {b} hours, then {c} "
                "parts are rejected. How many good parts? Reply with one "
                "whole number.", a * b - c)
    if template == "a5":
        return (f"{a} shelves hold {b} boxes each; {c} boxes are added. What "
                "is the total? Reply with one whole number.", a * b + c)
    if template == "a6":
        return (f"A worker packs {a} bags with {b} bolts each and then uses "
                f"{c} bolts. How many remain? Reply with one whole number.",
                a * b - c)
    if template == "a7":
        return (f"A field has {a} rows of {b} plants; {c} plants are "
                "harvested. How many remain? Reply with one whole number.",
                a * b - c)
    if template == "a8":
        return (f"A depot receives {a} pallets of {b} tiles, then ships {c} "
                "tiles. How many remain? Reply with one whole number.",
                a * b - c)
    return None


def _arith_holdout(template: str, rng: random.Random) -> tuple[str, int] | None:
    a = rng.randint(5, 25)
    b = rng.randint(3, 18)
    c = rng.randint(2, 35)
    if template == "h1":
        return (f"A store gets {a} {rng.choice(HOLDOUT_ENTITIES)} of {b} "
                f"{rng.choice(HOLDOUT_ITEMS)}; {c} are sold. How many are "
                "left? Reply with one whole number.", a * b - c)
    if template == "h2":
        return (f"A lab has {a} {rng.choice(HOLDOUT_ENTITIES)} of {b} "
                f"{rng.choice(HOLDOUT_ITEMS)} and adds {c}. What is the "
                "total? Reply with one whole number.", a * b + c)
    if template == "h3":
        return (f"A kiln holds {a} tiles and {b} {rng.choice(HOLDOUT_ENTITIES)} "
                f"of {c} tiles are added. How many tiles now? Reply with one "
                "whole number.", a + b * c)
    if template == "h4":
        return (f"A machine fills {a} bottles per minute for {b} minutes; "
                f"{c} bottles fail. How many pass? Reply with one whole "
                "number.", a * b - c)
    return None


def _date_prompt(template: str, rng: random.Random,
                 pool: tuple[str, ...]) -> tuple[str, str] | None:
    base = date.fromisoformat(rng.choice(pool))
    n = rng.randint(2, 120)
    weeks = rng.randint(1, 16)
    if template == "d1":
        return (f"What date is {n} days after {base.isoformat()}? Answer as "
                "YYYY-MM-DD.", (base + timedelta(days=n)).isoformat())
    if template == "d2":
        return (f"What date is {n} days before {base.isoformat()}? Answer as "
                "YYYY-MM-DD.", (base - timedelta(days=n)).isoformat())
    if template == "d3":
        return (f"Add {weeks} weeks to {base.isoformat()}; answer as "
                "YYYY-MM-DD.", (base + timedelta(weeks=weeks)).isoformat())
    if template == "d4":
        return (f"Subtract {weeks} weeks from {base.isoformat()}; answer as "
                "YYYY-MM-DD.", (base - timedelta(weeks=weeks)).isoformat())
    if template == "d5":
        return (f"A review is due {n} days after {base.isoformat()}. What "
                "date? Answer as YYYY-MM-DD.",
                (base + timedelta(days=n)).isoformat())
    if template == "d6":
        return (f"{n} days before {base.isoformat()} is what date? Answer as "
                "YYYY-MM-DD.", (base - timedelta(days=n)).isoformat())
    if template == "d7":
        return (f"Shift {base.isoformat()} forward by {n} days. Answer as "
                "YYYY-MM-DD.", (base + timedelta(days=n)).isoformat())
    if template == "d8":
        return (f"Shift {base.isoformat()} back by {n} days. Answer as "
                "YYYY-MM-DD.", (base - timedelta(days=n)).isoformat())
    if template == "h1":
        return (f"What is the date {n} days later than {base.isoformat()}? "
                "Reply YYYY-MM-DD.", (base + timedelta(days=n)).isoformat())
    if template == "h2":
        return (f"What date falls {n} days earlier than {base.isoformat()}? "
                "Reply YYYY-MM-DD.", (base - timedelta(days=n)).isoformat())
    if template == "h3":
        return (f"Move {base.isoformat()} ahead by {weeks} weeks. Reply "
                "YYYY-MM-DD.", (base + timedelta(weeks=weeks)).isoformat())
    if template == "h4":
        return (f"Move {base.isoformat()} back by {weeks} weeks. Reply "
                "YYYY-MM-DD.", (base - timedelta(weeks=weeks)).isoformat())
    return None


def _write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(train_per_skill: int = 2400, holdout_per_skill: int = 100,
          seed: int = 23) -> dict:
    rng = random.Random(seed)
    arith_train_templates = ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8")
    date_train_templates = ("d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8")
    arith_holdout_templates = ("h1", "h2", "h3", "h4")
    date_holdout_templates = ("h1", "h2", "h3", "h4")

    arith_train = []
    while len(arith_train) < train_per_skill:
        template = rng.choice(arith_train_templates)
        made = _arith_train(template, rng)
        if made is None:
            continue
        prompt, value = made
        row = {"id": f"arith-train-{len(arith_train):05d}", "skill": "arith",
               "prompt": prompt, "answer": str(value), "template": template,
               "split": "train"}
        if value > 0:
            arith_train.append(row)
    date_train = []
    while len(date_train) < train_per_skill:
        template = rng.choice(date_train_templates)
        made = _date_prompt(template, rng, TRAIN_DATES)
        if made is None:
            continue
        prompt, answer = made
        date_train.append({
            "id": f"date-train-{len(date_train):05d}", "skill": "date",
            "prompt": prompt, "answer": answer, "template": template,
            "split": "train"})

    arith_holdout = []
    while len(arith_holdout) < holdout_per_skill:
        template = rng.choice(arith_holdout_templates)
        made = _arith_holdout(template, rng)
        if made is None:
            continue
        prompt, value = made
        if value <= 0:
            continue
        arith_holdout.append({
            "id": f"arith-holdout-{len(arith_holdout):03d}", "skill": "arith",
            "prompt": prompt, "answer": str(value),
            "check": {"kind": "integer", "value": value},
            "template": template, "split": "holdout"})
    date_holdout = []
    while len(date_holdout) < holdout_per_skill:
        template = rng.choice(date_holdout_templates)
        made = _date_prompt(template, rng, HOLDOUT_DATES)
        if made is None:
            continue
        prompt, answer = made
        date_holdout.append({
            "id": f"date-holdout-{len(date_holdout):03d}", "skill": "date",
            "prompt": prompt, "answer": answer,
            "check": {"kind": "iso_date", "value": answer},
            "template": template, "split": "holdout"})

    return {
        "arith_train": arith_train,
        "date_train": date_train,
        "arith_holdout": arith_holdout,
        "date_holdout": date_holdout,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "skills_v23"))
    parser.add_argument("--train-per-skill", type=int, default=2400)
    parser.add_argument("--holdout-per-skill", type=int, default=100)
    parser.add_argument("--seed", type=int, default=23)
    args = parser.parse_args(argv)
    data = build(args.train_per_skill, args.holdout_per_skill, args.seed)
    out = Path(args.out_dir)
    manifest = {}
    for name, rows in data.items():
        path = out / f"{name}.jsonl"
        manifest[name] = {
            "path": str(path.relative_to(ROOT)).replace("\\", "/"),
            "rows": len(rows),
            "sha256": _write_jsonl(path, rows),
            "templates": sorted({row["template"] for row in rows}),
        }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
