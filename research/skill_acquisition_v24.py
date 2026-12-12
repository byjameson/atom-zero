"""Generate v24 teacher solution-trace data and fresh holdout50.

Skills:
  arith: two-step arithmetic with a short solution trace and final answer;
  date:  day/week offset with a short trace and ISO final answer.

Training answers contain a trace ending in ``Answer: <final>``. Holdout50 is a
fresh vineyard/winery domain with disjoint templates and dates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TRAIN_ENTITIES = ("crates", "trays", "shelves", "pallets", "bags", "racks")
TRAIN_ITEMS = ("bottles", "jars", "barrels", "crates", "labels")
HOLDOUT_ENTITIES = ("lockers", "hampers", "skids", "trolleys", "cabinets")
HOLDOUT_ITEMS = ("bottles", "carafes", "corks", "labels", "glasses")

TRAIN_DATES = (
    "2026-01-12", "2026-02-23", "2026-03-08", "2026-04-19",
    "2026-05-04", "2026-06-15", "2026-07-27", "2026-08-09",
    "2026-09-20", "2026-10-02", "2026-11-13", "2026-12-25",
)
HOLDOUT_DATES = (
    "2029-01-07", "2029-02-18", "2029-03-01", "2029-04-12",
    "2029-05-23", "2029-06-04", "2029-07-15", "2029-08-26",
    "2029-09-07", "2029-10-18", "2029-11-29", "2029-12-10",
)


def arith_train(template: str, rng: random.Random):
    a = rng.randint(4, 24)
    b = rng.randint(3, 19)
    c = rng.randint(2, 40)
    if template == "a1":
        prompt = (f"{a} {rng.choice(TRAIN_ENTITIES)} hold {b} "
                  f"{rng.choice(TRAIN_ITEMS)} each; {c} are removed. How many "
                  "remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a2":
        prompt = (f"{a} {rng.choice(TRAIN_ENTITIES)} hold {b} "
                  f"{rng.choice(TRAIN_ITEMS)} each, plus {c} loose. What is the "
                  "total? End with 'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "a3":
        prompt = (f"A tank starts with {a} litres and receives {b} cans of {c} "
                  "litres. How many litres now? End with 'Answer: <integer>'.")
        value = a + b * c
        trace = f"{b} x {c} = {b * c}; {a} + {b * c} = {value}."
    elif template == "a4":
        prompt = (f"A press makes {a} parts per hour for {b} hours, then {c} "
                  "are rejected. How many good parts? End with "
                  "'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a5":
        prompt = (f"{a} shelves hold {b} boxes each; {c} boxes are added. What "
                  "is the total? End with 'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "a6":
        prompt = (f"A worker packs {a} bags with {b} bolts each and then uses "
                  f"{c}. How many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "a7":
        prompt = (f"A field has {a} rows of {b} plants; {c} are harvested. How "
                  "many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    else:
        prompt = (f"A depot receives {a} pallets of {b} tiles, then ships {c}. "
                  "How many remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    if value <= 0:
        return None
    return prompt, trace, value


def arith_holdout(template: str, rng: random.Random):
    a = rng.randint(5, 25)
    b = rng.randint(3, 18)
    c = rng.randint(2, 35)
    if template == "h1":
        prompt = (f"A winery fills {a} {rng.choice(HOLDOUT_ENTITIES)} with "
                  f"{b} {rng.choice(HOLDOUT_ITEMS)} each; {c} break. How many "
                  "are intact? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "h2":
        prompt = (f"A cellar has {a} {rng.choice(HOLDOUT_ENTITIES)} of {b} "
                  f"{rng.choice(HOLDOUT_ITEMS)} and adds {c}. What is the "
                  "total? End with 'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "h3":
        prompt = (f"A press yields {a} litres per hour for {b} hours; {c} "
                  "litres spill. How many remain? End with "
                  "'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    else:
        prompt = (f"A vineyard packs {a} crates of {b} bunches and ships {c} "
                  "crates. How many crates remain? End with "
                  "'Answer: <integer>'.")
        value = a - c
        trace = f"{a} - {c} = {value}."
    if value <= 0:
        return None
    return prompt, trace, value


def date_prompt(template: str, rng: random.Random, pool, holdout: bool):
    base = date.fromisoformat(rng.choice(pool))
    n = rng.randint(2, 120)
    weeks = rng.randint(1, 16)
    if template in ("d1", "h1") and not holdout:
        prompt = (f"What date is {n} days after {base.isoformat()}? End with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(days=n)
        trace = f"Start {base.isoformat()}; add {n} days = {answer.isoformat()}."
    elif template in ("d2", "h2") and not holdout:
        prompt = (f"What date is {n} days before {base.isoformat()}? End with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(days=n)
        trace = f"Start {base.isoformat()}; subtract {n} days = {answer.isoformat()}."
    elif template in ("d3", "h3") and not holdout:
        prompt = (f"Add {weeks} weeks to {base.isoformat()}; end with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; add {weeks} weeks = {answer.isoformat()}."
    elif template in ("d4", "h4") and not holdout:
        prompt = (f"Subtract {weeks} weeks from {base.isoformat()}; end with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; subtract {weeks} weeks = {answer.isoformat()}."
    elif template == "h1":
        prompt = (f"What date is {n} days later than {base.isoformat()}? End "
                  "with 'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(days=n)
        trace = f"Start {base.isoformat()}; add {n} days = {answer.isoformat()}."
    elif template == "h2":
        prompt = (f"What date falls {n} days earlier than {base.isoformat()}? "
                  "End with 'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(days=n)
        trace = f"Start {base.isoformat()}; subtract {n} days = {answer.isoformat()}."
    elif template == "h3":
        prompt = (f"Move {base.isoformat()} ahead by {weeks} weeks; end with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; add {weeks} weeks = {answer.isoformat()}."
    else:
        prompt = (f"Move {base.isoformat()} back by {weeks} weeks; end with "
                  "'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; subtract {weeks} weeks = {answer.isoformat()}."
    return prompt, trace, answer.isoformat()


def write_jsonl(path: Path, rows: list[dict],
                newline: str = "\r\n") -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n"
                   for row in rows)
    if newline != "\n":
        text = text.replace("\n", newline)
    path.write_bytes(text.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(train_per_skill: int = 2400, holdout_per_skill: int = 100,
          seed: int = 24) -> dict:
    rng = random.Random(seed)
    data = {"arith_train": [], "date_train": [],
            "arith_holdout": [], "date_holdout": []}
    seen = {name: set() for name in data}
    while len(data["arith_train"]) < train_per_skill:
        template = rng.choice(("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"))
        made = arith_train(template, rng)
        if not made:
            continue
        prompt, trace, value = made
        if prompt in seen["arith_train"]:
            continue
        seen["arith_train"].add(prompt)
        data["arith_train"].append({
            "id": f"arith-train-{len(data['arith_train']):05d}",
            "skill": "arith", "prompt": prompt,
            "answer": f"{trace} Answer: {value}",
            "final": str(value), "template": template, "split": "train"})
    while len(data["date_train"]) < train_per_skill:
        template = rng.choice(("d1", "d2", "d3", "d4"))
        prompt, trace, answer = date_prompt(template, rng, TRAIN_DATES, False)
        if prompt in seen["date_train"]:
            continue
        seen["date_train"].add(prompt)
        data["date_train"].append({
            "id": f"date-train-{len(data['date_train']):05d}",
            "skill": "date", "prompt": prompt,
            "answer": f"{trace} Answer: {answer}",
            "final": answer, "template": template, "split": "train"})
    while len(data["arith_holdout"]) < holdout_per_skill:
        template = rng.choice(("h1", "h2", "h3", "h4"))
        made = arith_holdout(template, rng)
        if not made:
            continue
        prompt, trace, value = made
        if prompt in seen["arith_holdout"]:
            continue
        seen["arith_holdout"].add(prompt)
        data["arith_holdout"].append({
            "id": f"arith-holdout-{len(data['arith_holdout']):03d}",
            "skill": "arith", "prompt": prompt,
            "answer": f"{trace} Answer: {value}",
            "final": str(value), "check": {"kind": "integer", "value": value},
            "template": template, "split": "holdout"})
    while len(data["date_holdout"]) < holdout_per_skill:
        template = rng.choice(("h1", "h2", "h3", "h4"))
        prompt, trace, answer = date_prompt(template, rng, HOLDOUT_DATES, True)
        if prompt in seen["date_holdout"]:
            continue
        seen["date_holdout"].add(prompt)
        data["date_holdout"].append({
            "id": f"date-holdout-{len(data['date_holdout']):03d}",
            "skill": "date", "prompt": prompt,
            "answer": f"{trace} Answer: {answer}",
            "final": answer, "check": {"kind": "iso_date", "value": answer},
            "template": template, "split": "holdout"})
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "skills_v24"))
    parser.add_argument("--train-per-skill", type=int, default=2400)
    parser.add_argument("--holdout-per-skill", type=int, default=100)
    parser.add_argument("--seed", type=int, default=24)
    parser.add_argument("--newline", choices=("crlf", "lf"), default="crlf",
                        help="v24 frozen files used crlf; lf for new data")
    args = parser.parse_args(argv)
    newline = "\r\n" if args.newline == "crlf" else "\n"
    data = build(args.train_per_skill, args.holdout_per_skill, args.seed)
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
            "sha256": write_jsonl(path, rows, newline),
            "templates": sorted({row["template"] for row in rows}),
        }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
