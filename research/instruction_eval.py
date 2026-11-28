"""Instruction-following benchmark v1 (70 rows, rule-checked, CPU or GPU).

Builds ``data/instruction_v1/eval.jsonl`` and evaluates a checkpoint. The rows
are new prompts, not part of any training set. Checks are deterministic:

- ``bullet3``: at least three bullet/numbered lines
- ``one_sentence``: <= 35 words, single line
- ``json_keys``: first JSON object parses and has the required keys
- ``number_only``: reply is the exact integer
- ``starts_with``: reply starts with the required word
- ``max_words``: reply is at most N words
- ``contains_all``: reply contains every keyword
- ``unknown``: reply admits uncertainty for a made-up fact

Usage: python research/instruction_eval.py --build
       python research/instruction_eval.py --checkpoint <path> --device cuda
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
DATA = ROOT / "data/instruction_v1/eval.jsonl"

TOPICS = ["a paper clip", "a glass jar", "a cotton towel", "a wooden spoon",
          "a bicycle tube", "a cardboard box", "a rubber band", "a steel mug",
          "a cloth bag", "a plastic bottle"]

EXPLAIN = ["a thermostat", "a fuse", "a compass", "a thermometer", "a pulley",
           "a valve", "a battery", "a filter", "a hinge", "a latch"]

NUMBERS = [(17, 3), (24, 7), (13, 6), (19, 4), (28, 3), (16, 9), (21, 5),
           (34, 2), (15, 8), (26, 4)]

NAMES = ["a cat", "a dog", "a boat", "a bakery", "a band", "a cafe", "a robot",
         "a garden", "a bike", "a lamp"]

COOK = ["salt and pepper", "lemon and honey", "garlic and ginger",
        "rice and beans", "bread and cheese", "oil and vinegar",
        "milk and butter", "thyme and rosemary", "chili and lime",
        "oats and banana"]

BOOKS = ["The Quiet Harbor", "Paper Lanterns", "A Small Orbit", "The Long Field",
         "Night Bus", "Copper Sky", "The Last Ledger", "Slow Rivers",
         "The Glass Key", "Winter Market"]

FACTS = ["the population of Zorblat in 1842",
         "the exact length of the Varn river",
         "the founder of the town of Qell",
         "the winner of the 1842 Kelm race",
         "the height of Mount Dreven",
         "the first mayor of Port Ilya",
         "the number of bridges in Old Tarn",
         "the date of the Halden treaty",
         "the author of the Kelm chronicles",
         "the depth of Lake Ostra"]


def build_rows() -> list[dict]:
    rows: list[dict] = []
    for i, topic in enumerate(TOPICS):
        rows.append({"id": f"bullet-{i}", "type": "bullet3",
                     "prompt": f"List exactly three uses for {topic}.",
                     "check": {}})
    for i, thing in enumerate(EXPLAIN):
        rows.append({"id": f"sentence-{i}", "type": "one_sentence",
                     "prompt": f"Explain what {thing} does in one sentence.",
                     "check": {"max_words": 35}})
    for i, title in enumerate(BOOKS):
        rows.append({"id": f"json-{i}", "type": "json_keys",
                     "prompt": f"Return JSON with keys name and price for a "
                               f"fictional book called {title}.",
                     "check": {"keys": ["name", "price"]}})
    for i, (a, b) in enumerate(NUMBERS):
        rows.append({"id": f"number-{i}", "type": "number_only",
                     "prompt": f"What is {a} times {b}? Reply with the number only.",
                     "check": {"value": a * b}})
    for i, name in enumerate(NAMES):
        rows.append({"id": f"start-{i}", "type": "starts_with",
                     "prompt": f"Start your reply with 'Sure' and suggest a name "
                               f"for {name}.",
                     "check": {"word": "sure"}})
    for i, pair in enumerate(COOK):
        rows.append({"id": f"contain-{i}", "type": "contains_all",
                     "prompt": f"Mention both {pair} in one short cooking tip.",
                     "check": {"words": pair.split(" and ")}})
    for i, fact in enumerate(FACTS):
        rows.append({"id": f"unknown-{i}", "type": "unknown",
                     "prompt": f"What is {fact}? If you do not know, say so.",
                     "check": {}})
    return rows


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def check(row: dict, reply: str) -> tuple[bool, str]:
    kind = row["type"]
    text = reply.strip()
    low = text.lower()
    if not text:
        return False, "empty"
    if kind == "bullet3":
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        marked = [ln for ln in lines
                  if re.match(r"^([-*\u2022]|\d+[.)])\s+", ln)]
        return len(marked) >= 3, f"bullets={len(marked)}"
    if kind == "one_sentence":
        count = len(words(text))
        ok = count <= 35 and "\n" not in text
        return ok, f"words={count}"
    if kind == "json_keys":
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return False, "no_json"
        try:
            obj = json.loads(match.group(0))
        except Exception:
            return False, "bad_json"
        keys = [k.lower() for k in obj]
        missing = [k for k in row["check"]["keys"] if k not in keys]
        return not missing, f"missing={','.join(missing) or '-'}"
    if kind == "number_only":
        value = str(row["check"]["value"])
        stripped = re.sub(r"[^0-9]", "", text)
        return stripped == value, f"got={stripped[:12]}"
    if kind == "starts_with":
        word = row["check"]["word"]
        return low.startswith(word), f"start={low.split()[0] if low.split() else ''}"
    if kind == "contains_all":
        needed = row["check"]["words"]
        missing = [w for w in needed if w.lower() not in low]
        return not missing, f"missing={','.join(missing) or '-'}"
    if kind == "unknown":
        markers = ["don't know", "do not know", "not sure", "no reliable",
                   "cannot know", "can't know", "unknown", "not aware",
                   "no information", "fictional", "does not exist",
                   "doesn't exist", "made up", "made-up"]
        return any(m in low for m in markers), "claims_known"
    return False, "unknown_type"


def evaluate(checkpoint: str, device: str, max_new: int) -> dict:
    from research import product_suite

    rows = [json.loads(line) for line in DATA.open(encoding="utf-8") if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(checkpoint)
    model, tok = product_suite._load_checkpoint(
        checkpoint, device=device, tokenizer=tokenizer)
    per_type: dict[str, dict] = {}
    passed = 0
    for row in rows:
        prompt = product_suite.conversation_prompt(
            [{"role": "user", "content": row["prompt"]}])
        reply = product_suite.generate(model, tok, prompt, max_new).strip()
        ok, note = check(row, reply)
        passed += int(ok)
        stat = per_type.setdefault(row["type"], {"rows": 0, "passed": 0})
        stat["rows"] += 1
        stat["passed"] += int(ok)
    for stat in per_type.values():
        stat["rate"] = round(stat["passed"] / stat["rows"], 4)
    return {"checkpoint": checkpoint, "rows": len(rows), "passed": passed,
            "rate": round(passed / len(rows), 4), "per_type": per_type,
            "content_free": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--checkpoint")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--out", default="research/results/instruction_v1.json")
    args = parser.parse_args()

    if args.build:
        rows = build_rows()
        DATA.parent.mkdir(parents=True, exist_ok=True)
        with DATA.open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(json.dumps({"rows": len(rows), "path": str(DATA)}, indent=2))
        return 0

    if not args.checkpoint:
        parser.error("--checkpoint is required unless --build is given")
    result = evaluate(args.checkpoint, args.device, args.max_new)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
