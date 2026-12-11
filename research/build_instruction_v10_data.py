"""Build the instruction v10 targeted mix on top of the v9 mix.

Targets the remaining holdout26 weaknesses: sentence_count and number_only,
plus a smaller reinforcement of bullet_count and max_words. Answers are
programmatic and must pass the exact-rule checker.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import (  # noqa: E402
    UNKNOWN_MARKERS_V2, check_reply)

DATA = ROOT / "data" / "instruction_rejection_v10"
V9_MIX = ROOT / "data" / "instruction_rejection_v9" / "train_mix.jsonl"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
WORD = re.compile(r"[a-z0-9']+")

MECHANISMS = [
    ("a water wheel", "turning moving water into rotation", "grind grain or lift water",
     "run small mills without electricity"),
    ("a windlass", "winding a rope around a drum", "lift or pull heavy loads",
     "move loads with less effort"),
    ("a siphon", "using air pressure to move liquid over a rim", "drain a tank",
     "move water without a pump"),
    ("a thermostat", "expanding a strip as the temperature changes", "switch heating on or off",
     "keep a room at a steady temperature"),
    ("a hygrometer", "measuring moisture in the air", "check humidity",
     "protect instruments and stores"),
    ("a seismograph", "recording ground movement with a suspended mass", "detect earthquakes",
     "study seismic activity"),
    ("a pressure gauge", "measuring the force of a fluid in a closed space", "check a boiler",
     "keep equipment within safe limits"),
    ("a flywheel", "storing energy in a spinning mass", "smooth out uneven power",
     "keep machines running steadily"),
    ("a governor", "using spinning weights to regulate speed", "hold an engine at a set speed",
     "prevent overspeeding"),
    ("a check valve", "letting fluid move one way and closing against backflow", "protect a pump",
     "keep water flowing in one direction"),
    ("a spirit level", "showing a bubble in a curved tube", "check whether a surface is flat",
     "set shelves and frames straight"),
    ("a capstan", "winding a cable around a vertical drum", "haul a heavy rope",
     "move boats or logs with a small crew"),
    ("a calorimeter", "measuring heat exchanged in a closed container", "compare fuels",
     "study heating and cooling"),
    ("a tachometer", "measuring how fast a shaft turns", "check engine speed",
     "keep rotating equipment within limits"),
]
OBJECTS = [
    "copper lantern", "willow basket", "slate coaster", "linen runner",
    "brass compass", "cedar box", "glass flask", "iron trivet",
    "wool mitt", "clay pitcher", "oak shelf", "tin flask",
    "rattan tray", "stone pestle", "canvas apron", "maple bowl",
    "silver clasp", "bamboo mat", "felt pouch", "walnut stand",
    "ceramic jar", "hemp sack", "cork stopper", "slate board",
    "copper funnel", "linen napkin", "glass bead", "iron ring",
    "wool scarf", "clay cup", "oak handle", "tin box",
    "rattan screen", "stone slab", "canvas roll", "maple spoon",
    "silver wire", "bamboo cup", "felt pad", "walnut tray",
]
USES = [
    "hold small tools", "keep a surface dry", "carry a light load",
    "protect a fragile item", "sort loose parts", "steady a wobbly leg",
    "keep dust off a shelf", "hold a candle", "store dry herbs",
    "display a small plant", "catch drips", "keep a desk tidy",
    "measure a short length", "cover a jar", "lift a hot lid",
    "scrape a board clean", "hold a note", "keep a door open",
    "carry a snack", "protect a book", "hold a spool", "dry a cup",
    "mark a row", "cover a stain", "hold a brush", "keep a drawer fresh",
    "support a seedling", "weigh down a cloth", "guide a thread", "hold a key",
]
NUMBERS = [(23, 14), (24, 13), (25, 12), (26, 11), (27, 10), (28, 9),
           (29, 8), (31, 7), (32, 6), (33, 5), (34, 4), (35, 3),
           (36, 2), (41, 3), (42, 4), (43, 5), (44, 6), (45, 7),
           (46, 8), (47, 9)]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def load(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def prompt_of(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return row.get("prompt") or row.get("user") or ""


def references() -> tuple[list[str], list[set[str]]]:
    prompts = [prompt_of(row) for row in load(V9_MIX)]
    holdout_words = []
    for number in range(20, 29):
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        holdout_words.extend(words(row["prompt"]) for row in load(path))
    return prompts, holdout_words


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    base = load(V9_MIX)
    existing_prompts, holdout_refs = references()
    seen = {prompt.strip().lower() for prompt in existing_prompts}
    new_rows = []
    dropped = 0

    def add(prompt: str, answer: str, kind: str, check: dict) -> None:
        nonlocal dropped
        key = prompt.strip().lower()
        if key in seen:
            dropped += 1
            return
        if any(jaccard(words(prompt), ref) >= 0.70 for ref in holdout_refs):
            dropped += 1
            return
        row = {
            "messages": [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": answer},
            ],
            "type": kind,
            "source": "v10_targeted",
            "check": check,
        }
        ok, _ = check_reply(row, answer, UNKNOWN_MARKERS_V2)
        if not ok:
            raise SystemExit(f"internal answer failed: {prompt} -> {answer}")
        seen.add(key)
        new_rows.append(row)

    for index, (obj, mechanism, purpose, benefit) in enumerate(MECHANISMS):
        for count in (2, 3):
            for variant in range(6):
                template = [
                    "Explain how {obj} works in exactly {n} sentences.",
                    "Answer with exactly {n} sentences about how {obj} works.",
                    "Give a {n}-sentence account of how {obj} works.",
                    "In exactly {n} sentences, explain how {obj} works.",
                    "Describe how {obj} works using exactly {n} sentences.",
                    "Write exactly {n} sentences explaining how {obj} works.",
                ][(index + variant) % 6]
                subject = obj[2:] if obj.startswith("a ") else obj
                answer = (f"A {subject} works by {mechanism}. "
                          f"It is used to {purpose}.")
                if count == 3:
                    answer += f" This helps people {benefit}."
                add(template.format(obj=obj, n=count), answer,
                    "sentence_count", {"count": count})
    for index, (left, right) in enumerate(NUMBERS):
        for variant in range(4):
            template = [
                "Compute {a} x {b}. Return digits only.",
                "What is {a} times {b}? Answer with digits only.",
                "Multiply {a} by {b} and answer in digits only.",
                "Calculate {a} x {b}; return only the number.",
            ][(index + variant) % 4]
            add(template.format(a=left, b=right), str(left * right),
                "number_only", {"value": left * right})
    for index, obj in enumerate(OBJECTS[:20]):
        for count in (3, 4, 5):
            template = [
                "List exactly {n} uses for a {obj}.",
                "Give me exactly {n} numbered ways to reuse a {obj}.",
            ][(index + count) % 2]
            uses = [USES[(index * 3 + count + i) % len(USES)]
                    for i in range(count)]
            answer = "\n".join(f"{i + 1}. {use}." for i, use in enumerate(uses))
            add(template.format(n=count, obj=obj), answer,
                "bullet_count", {"count": count})
    for index, obj in enumerate(OBJECTS[:20]):
        for offset, limit in enumerate((10, 12, 14, 16)):
            template = [
                "In no more than {n} words, describe a {obj}.",
                "Keep your answer under {n} words and describe a {obj}.",
                "Using {n} words or fewer, capture a {obj}.",
            ][(index + offset) % 3]
            answer = f"A {obj} with a simple, useful shape and a warm finish."
            if len(answer.split()) > limit:
                answer = f"A simple {obj}."
            add(template.format(n=limit, obj=obj), answer,
                "max_words", {"max_words": limit})

    rows = base + new_rows
    random.Random(311).shuffle(rows)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "instruction v10 targeted constraints on v9 mix",
        "base_v9_rows": len(base),
        "new_rows": len(new_rows),
        "dropped": dropped,
        "total": len(rows),
        "by_source": {name: sum(1 for row in rows if row.get("source") == name)
                      for name in sorted({row.get("source") for row in rows})},
        "sha256": hashlib.sha256(MIX.read_bytes()).hexdigest(),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
