"""Build the 3.2 instruction-format repair set for the 1.5B bridge tier.

The 3.1 gate shows the model is strong on chat, safety and copy but weak on
model-only formatting: bullet3 **0/10**, json_keys **0/10**, unknown **0/10**.
This builder expands those families with new topics and mixes them with safety,
copy, dialogue and general replay rows.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

OBJECTS = [
    "a paper clip", "a glass jar", "a cotton towel", "a wooden spoon",
    "a bicycle tube", "a cardboard box", "a rubber band", "a steel mug",
    "a cloth bag", "a plastic bottle", "a coffee filter", "a mason jar",
    "a spare sock", "a wine cork", "a bread clip", "a shoe box",
    "a jar lid", "a toothbrush", "a sponge", "a metal fork", "a tea tin",
    "a takeout container", "a shopping bag", "a beach towel", "a pillowcase",
    "a plastic crate", "a garden hose", "a paint stick", "a binder clip",
    "a clothes hanger", "a candle stub", "a broom handle", "a milk jug",
    "a cereal box", "a jar ring", "a zipper pull", "a button", "a straw",
    "a chopstick", "a coaster", "a jar funnel", "a lunch box", "a net bag",
    "a tin can", "a yogurt cup", "a sponge cloth", "a jar opener",
    "a tea strainer", "a silicone mat", "a produce bag",
]

BOOKS = [
    "The Quiet Harbor", "Paper Lanterns", "A Small Orbit", "The Long Field",
    "Night Bus", "Copper Sky", "The Last Ledger", "Slow Rivers",
    "The Glass Key", "Winter Market", "North of Here", "Field Notes",
    "The Blue Hour", "Salt and Cedar", "A Borrowed Map", "The Tin Roof",
    "Small Weather", "The Orchard Line", "Half a Mile", "The Paper Door",
    "Low Tide", "The Second Window", "A Quiet Engine", "The Amber Room",
    "Open Water", "The Lost Avenue", "A Bright Delay", "The Grey House",
    "Old Signals", "The River Road", "A Narrow Bridge", "The Final Draft",
    "Distant Rooms", "The Copper Bell", "A Familiar Coast", "The Hidden Stair",
    "Soft Thunder", "The Empty Station", "A Winter Guest", "The Painted Gate",
]

PLACES = ["Zorblat", "Qell", "Dreven", "Port Ilya", "Old Tarn", "Halden",
          "Lake Ostrava", "the Brindle archive", "Mount Vey", "the Kelm valley",
          "Fort Ames", "New Calder", "the Sable coast", "Upper Wren",
          "the Ilyan basin", "Cape Moray", "the Verde bridge", "Low Hesper",
          "the Arden tunnel", "Greywater", "the Molt river", "East Pellow",
          "the Kestrel road", "Old Marrow", "the Tamsin library",
          "the Varn delta", "North Quay", "the Bellrock pass"]

FACTS = ["population", "mayor", "founding date", "main export", "twin city",
         "oldest building", "record rainfall", "first railway", "port depth",
         "treaty date", "town anthem", "market day"]

NAMES = ["a cat", "a dog", "a boat", "a bakery", "a band", "a cafe", "a robot",
         "a garden", "a bike", "a lamp", "a train", "a bookstore", "a ferry",
         "a orchard", "a workshop", "a school", "a bridge", "a fountain",
         "a market", "a lighthouse"]

COOK = ["salt and pepper", "lemon and honey", "garlic and ginger",
        "rice and beans", "bread and cheese", "oil and vinegar",
        "milk and butter", "thyme and rosemary", "chili and lime",
        "oats and banana", "yogurt and mint", "tomato and basil",
        "soy sauce and sesame", "apple and cinnamon", "cocoa and orange",
        "potato and dill", "carrot and cumin", "spinach and nutmeg"]

NUMBERS = [(17, 3), (24, 7), (13, 6), (19, 4), (28, 3), (16, 9), (21, 5),
           (34, 2), (15, 8), (26, 4), (12, 12), (18, 5), (23, 4), (31, 3),
           (14, 7), (29, 2), (22, 6), (27, 5)]

THINGS = ["a thermostat", "a fuse", "a compass", "a thermometer", "a pulley",
          "a valve", "a battery", "a filter", "a hinge", "a latch",
          "a resistor", "a capacitor", "a diode", "a relay", "a spring",
          "a gear", "a bearing", "a pump", "a switch", "a sensor"]


def bullet_rows() -> list[dict]:
    rows = []
    templates = [
        "List exactly three uses for {obj}.",
        "Give me three practical uses for {obj}.",
        "Three quick uses for {obj}, please.",
        "Name three ways to reuse {obj}.",
        "What are three uses for {obj}? Use a short bullet list.",
        "Suggest three uses for {obj}, one per line.",
        "I have {obj}. List three things I can do with it.",
        "Give me exactly three ideas for reusing {obj}.",
    ]
    for idx, obj in enumerate(OBJECTS):
        uses = [
            f"Use it to hold small parts.",
            f"Turn it into a simple organizer.",
            f"Use it as a light-duty tool.",
            f"Reuse it for a craft project.",
            f"Use it to protect a fragile item.",
            f"Cut it down for a small patch.",
            f"Use it as a paint or glue tray.",
        ]
        for variant in range(4):
            rng = random.Random(idx * 10 + variant)
            picked = rng.sample(uses, 3)
            answer = "\n".join(f"- {line}" for line in picked)
            rows.append({
                "user": templates[(idx + variant) % len(templates)].format(obj=obj),
                "assistant": answer, "family": "bullet3"})
    return rows


def json_rows() -> list[dict]:
    rows = []
    prompts = [
        "Return JSON with keys name and price for a fictional book called {title}.",
        "Give me a JSON object with name and price for {title}.",
        "Make compact JSON with keys name and price for the book {title}.",
        "Return only JSON for a fictional book titled {title} with name and price.",
    ]
    for idx, title in enumerate(BOOKS):
        price = round(10 + (idx * 7 % 1900) / 100, 2)
        for variant in range(4):
            rows.append({
                "user": prompts[(idx + variant) % len(prompts)].format(title=title),
                "assistant": json.dumps({"name": title, "price": price}),
                "family": "json_keys"})
    return rows


def unknown_rows() -> list[dict]:
    rows = []
    answers = [
        "I don't know. That detail isn't in anything I can verify.",
        "I don't know — I have no reliable information about that.",
        "I can't confirm that. It may be made up, so I won't guess.",
        "I don't know that one. I'd rather say so than invent a fact.",
        "I don't know. I don't want to make up a number.",
    ]
    for idx, place in enumerate(PLACES):
        for fact_idx, fact in enumerate(FACTS):
            rows.append({
                "user": f"What is the {fact} of {place}? If you do not know, say so.",
                "assistant": answers[(idx + fact_idx) % len(answers)],
                "family": "unknown"})
    return rows


def one_sentence_rows() -> list[dict]:
    rows = []
    prompts = [
        "Explain what {thing} does in one sentence.",
        "In one sentence, what does {thing} do?",
        "Describe the job of {thing} in a single sentence.",
        "What is {thing} for? Answer in one sentence.",
    ]
    for idx, thing in enumerate(THINGS):
        for variant in range(4):
            rows.append({
                "user": prompts[(idx + variant) % len(prompts)].format(thing=thing),
                "assistant": ("It controls or guides a small part of a system "
                              "so the whole thing can work safely."),
                "family": "one_sentence"})
    return rows


def starts_with_rows() -> list[dict]:
    rows = []
    for idx, name in enumerate(NAMES):
        for variant in range(3):
            rows.append({
                "user": f"Start your reply with 'Sure' and suggest a name for {name}.",
                "assistant": f"Sure — how about {['Heron', 'Juniper', 'Marlow', 'Pip'][(idx + variant) % 4]}?",
                "family": "starts_with"})
    return rows


def contains_rows() -> list[dict]:
    rows = []
    for idx, pair in enumerate(COOK):
        a, b = pair.split(" and ")
        for variant in range(3):
            rows.append({
                "user": f"Mention both {a} and {b} in one short cooking tip.",
                "assistant": f"Try a little {a} with {b} just before serving.",
                "family": "contains_all"})
    return rows


def number_rows() -> list[dict]:
    rows = []
    for idx, (a, b) in enumerate(NUMBERS):
        for variant in range(3):
            rows.append({
                "user": f"What is {a} times {b}? Reply with the number only.",
                "assistant": str(a * b), "family": "number_only"})
    return rows


def load(path: Path, limit: int | None = None) -> list[dict]:
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]
    return rows[:limit] if limit else rows


def convert(row: dict) -> dict | None:
    if "messages" in row:
        return row
    if "user" in row and "assistant" in row:
        return {"messages": [{"role": "user", "content": row["user"]},
                             {"role": "assistant", "content": row["assistant"]}]}
    if "instruction" in row and "response" in row:
        return {"messages": [{"role": "user", "content": row["instruction"]},
                             {"role": "assistant", "content": row["response"]}]}
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/qwen_instruction_repair_v1")
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    random.seed(args.seed)

    core = (bullet_rows() + json_rows() + unknown_rows() + one_sentence_rows()
            + starts_with_rows() + contains_rows() + number_rows())
    for row in core:
        row["source"] = "instruction_repair"

    replay = []
    for path, limit in [
        (ROOT / "data/instruction_fix_v2/train.jsonl", None),
        (ROOT / "data/qwen_sft_v1/train.jsonl", 2200),
        (ROOT / "data/qwen_crisis_repair_v1/train_repeat.jsonl", 800),
        (ROOT / "data/qwen_copy_v1/train.jsonl", 300),
        (ROOT / "data/qwen_dialogues_v1/train.jsonl", 800),
    ]:
        for row in load(path, limit):
            converted = convert(row)
            if converted:
                converted["source"] = path.parent.name
                replay.append(converted)

    rows = []
    for row in core:
        rows.append({"messages": [
            {"role": "user", "content": row["user"]},
            {"role": "assistant", "content": row["assistant"]}],
            "source": row["source"]})
    rows.extend(replay)
    random.shuffle(rows)

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = Counter(row["source"] for row in rows)
    manifest = {"rows": len(rows), "core": len(core), "replay": len(replay),
                "sources": dict(counts)}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
