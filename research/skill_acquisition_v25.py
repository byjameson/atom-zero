"""Generate the v25 fresh holdout51 for tool-first exact skills.

No training data: v25 routes exact arithmetic/date prompts to deterministic
tools and verifies the result. The holdout is frozen before the parser is
implemented, so the parser must generalise to these templates rather than
memorise them.

Arithmetic templates (all two-step or one-step, new domains):
  t1 a*b-c bakery, t2 a*b+c workshop, t3 a*b-c printer, t4 a-c farm,
  t5 a+c store, t6 a+b*c tank, t7 a*b-c team, t8 a*b-c library.

Date templates:
  d1 days after, d2 days before, d3 add weeks, d4 subtract weeks,
  d5 forward by days, d6 back by weeks. Dates are 2031.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ENTITIES = ("bakery", "workshop", "printer", "farm", "store", "tank", "team",
            "library")
ITEMS = ("rolls", "cans", "pages", "eggs", "crates", "litres", "tools",
         "books")
DATES = (
    "2032-01-04", "2032-01-18", "2032-02-01", "2032-02-15",
    "2032-03-07", "2032-03-21", "2032-04-04", "2032-04-18",
    "2032-05-02", "2032-05-16", "2032-06-06", "2032-06-20",
    "2032-07-04", "2032-07-18", "2032-08-01", "2032-08-15",
    "2032-09-05", "2032-09-19", "2032-10-03", "2032-10-17",
    "2032-11-07", "2032-11-21", "2032-12-05", "2032-12-19",
)


def arith_row(template: str, rng: random.Random):
    a = rng.randint(4, 28)
    b = rng.randint(3, 19)
    c = rng.randint(2, 40)
    if template == "t1":
        prompt = (f"A bakery packs {a} boxes of {b} rolls and sells {c}. "
                  "How many rolls remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "t2":
        prompt = (f"A workshop has {a} shelves with {b} cans each and "
                  f"receives {c} more. What is the total? End with "
                  "'Answer: <integer>'.")
        value = a * b + c
        trace = f"{a} x {b} = {a * b}; {a * b} + {c} = {value}."
    elif template == "t3":
        prompt = (f"A printer makes {a} pages per minute for {b} minutes; "
                  f"{c} pages jam. How many pages print? End with "
                  "'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "t4":
        prompt = (f"A farm collects {a} eggs and discards {c}. How many eggs "
                  "remain? End with 'Answer: <integer>'.")
        value = a - c
        trace = f"{a} - {c} = {value}."
    elif template == "t5":
        prompt = (f"A store has {a} crates and buys {c} more. What is the "
                  "total? End with 'Answer: <integer>'.")
        value = a + c
        trace = f"{a} + {c} = {value}."
    elif template == "t6":
        prompt = (f"A tank holds {a} litres; {b} cans of {c} litres are "
                  "poured in. How many litres now? End with "
                  "'Answer: <integer>'.")
        value = a + b * c
        trace = f"{b} x {c} = {b * c}; {a} + {b * c} = {value}."
    elif template == "t7":
        prompt = (f"A team fills {a} bags with {b} tools apiece, then takes "
                  f"out {c}. What is the remaining tool count? End with "
                  "'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    elif template == "t8":
        prompt = (f"A library has {a} boxes of {b} books and donates {c}. "
                  "How many books remain? End with 'Answer: <integer>'.")
        value = a * b - c
        trace = f"{a} x {b} = {a * b}; {a * b} - {c} = {value}."
    else:
        raise ValueError(template)
    if value <= 0:
        return None
    return prompt, trace, value


def date_row(template: str, rng: random.Random):
    base = date.fromisoformat(rng.choice(DATES))
    n = rng.randint(3, 150)
    weeks = rng.randint(2, 20)
    if template == "d1":
        prompt = (f"Starting from {base.isoformat()}, advance {n} days. "
                  "What date do you reach? End with 'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(days=n)
        trace = f"Start {base.isoformat()}; add {n} days = {answer.isoformat()}."
    elif template == "d2":
        prompt = (f"Starting from {base.isoformat()}, go back {n} days. "
                  "What date do you reach? End with 'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(days=n)
        trace = f"Start {base.isoformat()}; subtract {n} days = {answer.isoformat()}."
    elif template == "d3":
        prompt = (f"{base.isoformat()} plus {weeks} weeks lands on which date? "
                  "End with 'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; add {weeks} weeks = {answer.isoformat()}."
    elif template == "d4":
        prompt = (f"{base.isoformat()} minus {weeks} weeks lands on which date? "
                  "End with 'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; subtract {weeks} weeks = {answer.isoformat()}."
    elif template == "d5":
        prompt = (f"If the current date is {base.isoformat()}, what date is "
                  f"{n} days from now? End with 'Answer: YYYY-MM-DD'.")
        answer = base + timedelta(days=n)
        trace = f"Start {base.isoformat()}; add {n} days = {answer.isoformat()}."
    elif template == "d6":
        prompt = (f"If the current date is {base.isoformat()}, what date was "
                  f"{weeks} weeks ago? End with 'Answer: YYYY-MM-DD'.")
        answer = base - timedelta(weeks=weeks)
        trace = f"Start {base.isoformat()}; subtract {weeks} weeks = {answer.isoformat()}."
    else:
        raise ValueError(template)
    return prompt, trace, answer.isoformat()


def write_jsonl(path: Path, rows: list[dict], newline: str = "\n") -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if newline != "\n":
        text = text.replace("\n", newline)
    path.write_bytes(text.encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(holdout_per_skill: int = 100, seed: int = 25) -> dict:
    rng = random.Random(seed)
    data = {"arith_holdout": [], "date_holdout": []}
    seen = {name: set() for name in data}
    arith_templates = ("t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8")
    date_templates = ("d1", "d2", "d3", "d4", "d5", "d6")
    while len(data["arith_holdout"]) < holdout_per_skill:
        template = rng.choice(arith_templates)
        made = arith_row(template, rng)
        if not made:
            continue
        prompt, trace, value = made
        if prompt in seen["arith_holdout"]:
            continue
        seen["arith_holdout"].add(prompt)
        data["arith_holdout"].append({
            "id": f"arith-holdout51-{len(data['arith_holdout']):03d}",
            "skill": "arith", "prompt": prompt,
            "answer": f"{trace} Answer: {value}", "final": str(value),
            "check": {"kind": "integer", "value": value},
            "template": template, "split": "holdout51",
        })
    while len(data["date_holdout"]) < holdout_per_skill:
        template = rng.choice(date_templates)
        prompt, trace, answer = date_row(template, rng)
        if prompt in seen["date_holdout"]:
            continue
        seen["date_holdout"].add(prompt)
        data["date_holdout"].append({
            "id": f"date-holdout51-{len(data['date_holdout']):03d}",
            "skill": "date", "prompt": prompt,
            "answer": f"{trace} Answer: {answer}", "final": answer,
            "check": {"kind": "iso_date", "value": answer},
            "template": template, "split": "holdout51",
        })
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "skills_v25"))
    parser.add_argument("--holdout-per-skill", type=int, default=100)
    parser.add_argument("--seed", type=int, default=25)
    parser.add_argument("--newline", choices=("crlf", "lf"), default="lf")
    args = parser.parse_args(argv)
    newline = "\r\n" if args.newline == "crlf" else "\n"
    data = build(args.holdout_per_skill, args.seed)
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
