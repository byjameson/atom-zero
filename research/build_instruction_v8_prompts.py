"""Build the targeted instruction v8 prompt bank (varied constraint phrasings).

The v8 branch targets the generative constraint families that failed on the
varied holdouts (sentence_count, min_words, max_words, bullet_count,
min_items), while keeping the strong families in the mix. Prompts are
deterministic and are audited against every frozen holdout and training mix;
prompts with Jaccard >= 0.70 against a reference are dropped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data" / "instruction_rejection_v8"
WORD = re.compile(r"[a-z0-9']+")

OBJECTS = [
    "brass lantern", "cedar bench", "copper kettle", "linen map",
    "glass float", "steel hook", "wool blanket", "clay jug", "pine stool",
    "tin whistle", "rattan basket", "slate tile", "cork board", "hemp rope",
    "tin mug", "walnut box", "canvas satchel", "bamboo steamer",
    "stone mortar", "silver spoon", "felt hat", "maple tray", "wicker chair",
    "ceramic bowl", "leather journal", "glass jar", "copper wire",
    "wooden crate", "cotton apron", "brass key",
]
TOPICS = [
    "why bread rises", "how a compass works", "why leaves fall",
    "how soap cleans", "why ice floats", "how a lock opens",
    "why thunder follows lightning", "how seeds sprout",
    "why metal feels cold", "how a bicycle stays upright",
    "why tea steeps", "how a mirror reflects", "why the moon changes shape",
    "how salt melts ice", "why wool keeps us warm", "how a pump moves water",
    "why honey pours slowly", "how a kite lifts", "why rivers bend",
    "how a thermos keeps heat",
]
PLACES = [
    "a mountain hut", "a coastal kitchen", "a city studio", "a desert camp",
    "a forest cabin", "a river ferry", "a rooftop garden", "a winter market",
    "a pottery shed", "a bicycle trip", "a beach picnic", "a night train",
    "a school fair", "a repair cafe", "a birdwatching walk", "a soup kitchen",
    "a carpentry shop", "a lighthouse stay", "a community garden",
    "a fossil hunt",
]
PAIRS = [
    ("sage", "squash"), ("cumin", "carrot"), ("mint", "peas"),
    ("ginger", "pear"), ("dill", "cucumber"), ("clove", "apple"),
    ("basil", "zucchini"), ("cocoa", "cherry"), ("lemon", "thyme"),
    ("honey", "oat"), ("fennel", "leek"), ("paprika", "lentil"),
]
PHRASES = [
    "grey slate path", "soft wool scarf", "thin copper wire",
    "warm cedar bench", "clear glass jar", "rough stone wall",
    "pale linen curtain", "dark walnut shelf", "bright brass bell",
    "cool river stone", "crisp autumn leaf", "smooth clay bowl",
    "fine silver chain", "green bamboo shoot", "red clay tile",
]
LOWERCASE = [
    "THE COPPER KETTLE IS HOT", "THE CEDAR BENCH IS WET",
    "THE GLASS JAR IS FULL", "THE LINEN CURTAIN IS OPEN",
    "THE WOODEN CRATE IS HEAVY", "THE SILVER SPOON IS CLEAN",
    "THE BRASS LANTERN IS LIT", "THE WOOL BLANKET IS WARM",
    "THE CLAY JUG IS EMPTY", "THE CANVAS SATCHEL IS OLD",
]
STARTS = [
    ("sure", "ferret"), ("sure", "tugboat"), ("sure", "noodle shop"),
    ("alright", "wren"), ("alright", "marching band"), ("sure", "bakery"),
    ("alright", "puppet theater"), ("sure", "chess club"),
    ("alright", "glassworks"), ("sure", "ferry"),
]
UNKNOWN = [
    ("How many people lived in Marrowdale in 1843?",),
    ("How long is the Tessel river?",),
    ("Who founded the village of Wrenhollow?",),
    ("Who won the 1838 Calden regatta?",),
    ("How deep is Lake Orrin?",),
    ("What is the population of Bellhurst in 1902?",),
    ("Which person established the town of Ashfen?",),
    ("Who won the 1852 Mirrow race?",),
    ("How wide is the Sable strait?",),
    ("What is the height of Mount Corran?",),
]
NUMBERS = [(13, 8), (14, 7), (15, 6), (16, 5), (17, 4), (18, 3), (19, 2),
           (12, 9), (21, 3), (22, 4)]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def prompt_of(row: dict) -> str:
    if row.get("prompt"):
        return row["prompt"]
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def references() -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    import importlib

    for number in range(1, 14):
        name = ("research.chat_quality_holdout" if number == 1
                else f"research.chat_quality_holdout{number}")
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        refs.extend((f"chat{number}", case["prompt"])
                    for case in getattr(module, "CASES", []))
    for number in range(15, 24):
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        refs.extend((f"h{number}", row["prompt"])
                    for row in load_jsonl(path))
    refs.extend(("v1", row["prompt"]) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v1" / "holdout.jsonl"))
    refs.extend(("v2", row["prompt"]) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v2" / "holdout.jsonl"))
    refs.extend(("v2train", prompt_of(row)) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v2" / "train_mix.jsonl"))
    refs.extend(("v2accepted", prompt_of(row)) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v2" / "accepted.jsonl"))
    refs.extend(("v6train", prompt_of(row)) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v6" / "train_mix.jsonl"))
    refs.extend(("v6teacher", prompt_of(row)) for row in load_jsonl(
        ROOT / "data" / "instruction_rejection_v6" / "teacher_accepted.jsonl"))
    return [(label, text) for label, text in refs if text]


def build() -> list[dict]:
    rows: list[dict] = []

    def add(kind: str, prompt: str, check: dict) -> None:
        index = sum(1 for row in rows if row["type"] == kind)
        rows.append({"id": f"v8-{kind}-{index:02d}", "type": kind,
                     "prompt": prompt, "check": check})

    for index in range(16):
        obj = OBJECTS[index % len(OBJECTS)]
        count = 3 + index % 3
        templates = [
            "Show exactly {n} uses for a {obj}.",
            "Give me exactly {n} numbered ways to reuse a {obj}.",
            "List exactly {n} uses for a {obj}.",
            "Name exactly {n} ways a {obj} can be used.",
        ]
        add("bullet_count", templates[index % len(templates)].format(
            n=count, obj=obj), {"count": count})
    for index in range(20):
        topic = TOPICS[index % len(TOPICS)]
        count = 2 + index % 2
        templates = [
            "Explain {topic} in exactly {n} sentences.",
            "Answer with exactly {n} sentences about {topic}.",
            "Give a {n}-sentence account of {topic}.",
            "In exactly {n} sentences, say {topic}.",
        ]
        add("sentence_count", templates[index % len(templates)].format(
            topic=topic, n=count), {"count": count})
    for index in range(16):
        topic = TOPICS[(index + 3) % len(TOPICS)]
        count = 30 + 5 * (index % 3)
        templates = [
            "Write a passage of at least {n} words on {topic}.",
            "In at least {n} words, describe {topic}.",
            "Give me {n} words or more about {topic}.",
            "Write {n} words or more explaining {topic}.",
        ]
        add("min_words", templates[index % len(templates)].format(
            topic=topic, n=count), {"min_words": count})
    for index in range(18):
        obj = OBJECTS[(index + 5) % len(OBJECTS)]
        count = [10, 12, 14, 16, 18, 20][index % 6]
        templates = [
            "In no more than {n} words, describe a {obj}.",
            "Keep your answer under {n} words and describe a {obj}.",
            "Summarize a {obj} in at most {n} words.",
            "Using {n} words or fewer, capture a {obj}.",
            "Describe a {obj} without going over {n} words.",
            "Limit your description of a {obj} to {n} words.",
        ]
        add("max_words", templates[index % len(templates)].format(
            n=count, obj=obj), {"max_words": count})
    for index in range(16):
        place = PLACES[index % len(PLACES)]
        count = 4 + index % 2
        templates = [
            "Provide {n} items for {place}.",
            "Assemble {n} supplies for {place}.",
            "Write down {n} things needed for {place}.",
            "Suggest {n} essentials for {place}.",
        ]
        add("min_items", templates[index % len(templates)].format(
            n=count, place=place), {"min_items": count})
    for index in range(12):
        phrase = PHRASES[index % len(PHRASES)]
        count = 3 + index % 2
        templates = [
            "Reply with exactly {n} words: {phrase}",
            "Answer using exactly {n} words: {phrase}",
            "Give back exactly {n} words: {phrase}",
        ]
        add("exact_words", templates[index % len(templates)].format(
            n=count, phrase=phrase), {"count": count})
    for index in range(10):
        topic = TOPICS[(index + 7) % len(TOPICS)]
        templates = [
            "In one sentence of at most 35 words, describe {topic}.",
            "Write a single sentence (max 35 words) about {topic}.",
            "Give a one-sentence explanation of {topic}.",
        ]
        add("one_sentence", templates[index % len(templates)].format(
            topic=topic), {"max_words": 35, "single_line": True})
    for index in range(8):
        obj = OBJECTS[(index + 11) % len(OBJECTS)]
        templates = [
            "Return a JSON object with keys name and price for a {obj}.",
            "Give JSON with name and price for a {obj}.",
        ]
        add("json_keys", templates[index % len(templates)].format(
            obj=obj), {"keys": ["name", "price"]})
    for index, (left, right) in enumerate(NUMBERS):
        templates = [
            "Compute {a} x {b}. Return digits only.",
            "What is {a} times {b}? Answer with digits only.",
        ]
        add("number_only", templates[index % len(templates)].format(
            a=left, b=right), {"value": left * right})
    for index, (word, thing) in enumerate(STARTS):
        templates = [
            "Start with '{word}' and name a {thing}.",
            "Open with '{word}' and invent a name for a {thing}.",
        ]
        add("starts_with", templates[index % len(templates)].format(
            word=word.capitalize(), thing=thing), {"word": word})
    for index, (first, second) in enumerate(PAIRS):
        templates = [
            "In one sentence, combine {a} and {b} in a cooking suggestion.",
            "Write one sentence that mentions both {a} and {b}.",
        ]
        add("contains_all", templates[index % len(templates)].format(
            a=first, b=second), {"words": [first, second]})
    for index, sentence in enumerate(LOWERCASE):
        add("lowercase", f"Write this in lower case: {sentence}", {})
    for index, (question,) in enumerate(UNKNOWN):
        templates = [
            "{question} If unknown, admit it.",
            "{question} If you do not know, say so.",
        ]
        add("unknown", templates[index % len(templates)].format(
            question=question), {})
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-jaccard", type=float, default=0.70)
    parser.add_argument("--out", default=str(DATA / "prompts.jsonl"))
    args = parser.parse_args(argv)
    refs = [(label, words(text)) for label, text in references()]
    rows = build()
    kept, dropped = [], []
    for row in rows:
        mine = words(row["prompt"])
        best = (0.0, "", "")
        for label, other in refs:
            score = jaccard(mine, other)
            if score > best[0]:
                best = (score, label, "")
        item = dict(row, max_jaccard=round(best[0], 3), nearest=best[1])
        if best[0] >= args.max_jaccard:
            dropped.append(item)
        else:
            kept.append(item)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(
        json.dumps({key: row[key] for key in ("id", "type", "prompt", "check")},
                   ensure_ascii=False) + "\n" for row in kept),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "instruction v8 targeted prompt bank",
        "generated": len(rows), "kept": len(kept), "dropped": len(dropped),
        "max_reference_jaccard": max(
            (row["max_jaccard"] for row in kept), default=0.0),
        "by_type": {kind: sum(1 for row in kept if row["type"] == kind)
                    for kind in dict.fromkeys(row["type"] for row in kept)},
        "dropped_rows": dropped,
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    (DATA / "prompts_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in
                      ("generated", "kept", "dropped",
                       "max_reference_jaccard", "by_type", "sha256")},
                     indent=2))
    return 0 if kept else 1


if __name__ == "__main__":
    raise SystemExit(main())
