"""Instruction rejection sampling v2 prompt bank and fresh holdout14.

v2 reuses the first 10 (training) items of each v1 family and adds 10 new
items per family. The first 15 items are training; the last 5 are a fresh
holdout. The only checker change is the pre-registered v2 uncertainty marker
set; every other rule is unchanged from v1.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import (  # noqa: E402
    BOOKS as V1_BOOKS, COOK_PAIRS as V1_COOK_PAIRS, DEVICES as V1_DEVICES,
    FACTS as V1_FACTS, HOLDOUT as V1_HOLDOUT,
    LOWERCASE as V1_LOWERCASE, MAX_WORDS_THINGS as V1_MAX_WORDS,
    MIN_WORDS_TOPICS as V1_MIN_WORDS, NAMES as V1_NAMES,
    NUMBERS as V1_NUMBERS, OBJECTS as V1_OBJECTS,
    PHRASES as V1_PHRASES, PLACES as V1_PLACES,
    TOPICS as V1_TOPICS, UNKNOWN_MARKERS, UNKNOWN_MARKERS_V2,
    _row, check_reply, sha256, words, write_jsonl)

DATA = ROOT / "data" / "instruction_rejection_v2"
PROMPTS = DATA / "prompts.jsonl"
HOLDOUT = DATA / "holdout.jsonl"
MANIFEST = DATA / "manifest.json"
AUDIT = DATA / "audit.json"

NEW_OBJECTS = [
    "a glass jar", "a wooden spoon", "a steel mug", "a cloth bag",
    "a paper cup", "a cork board", "a wire hanger", "a plastic lid",
    "a cotton towel", "a tin box",
]
NEW_TOPICS = [
    "why volcanoes erupt", "how a telescope works", "why we sneeze",
    "how coffee is roasted", "why the ocean is salty",
    "how a bicycle gear works", "why deserts are dry", "how paper is made",
    "why thunder follows lightning", "how a vaccine works",
]
NEW_LOWERCASE = [
    "THE LAMP IS ON", "THE DOOR IS LOCKED", "THE TRAIN IS LATE",
    "THE APPLE IS RIPE", "THE RIVER IS CALM", "THE WINDOW IS DIRTY",
    "THE PHONE IS CHARGING", "THE KETTLE IS HOT", "THE SHOES ARE WET",
    "THE TABLE IS CLEAN",
]
NEW_PHRASES = [
    "small blue stone", "warm winter coat", "quiet library room",
    "green paper leaf", "old wooden chair", "soft cotton towel",
    "fresh orange juice", "clear glass cup", "thin silver chain",
    "bright yellow lamp",
]
NEW_MAX_WORDS = [
    "a teapot", "a sunny morning", "a cargo bike", "a dining table",
    "a winter coat", "a wall clock", "a water bottle", "a doorway",
    "a travel bag", "a garden fence",
]
NEW_MIN_WORDS = [
    "the value of a short walk", "why water matters", "how to pack a bag",
    "the value of listening", "how to start a hobby", "why mornings matter",
    "how to clean a room", "the benefits of music", "how to learn a skill",
    "why books matter",
]
NEW_PLACES = [
    "a lake house", "a city park", "a ski trip", "a beach picnic",
    "a work conference", "a mountain trail", "a family visit",
    "a spring walk", "a dinner party", "a boat trip",
]
NEW_DEVICES = [
    "a barometer", "a resistor", "a capacitor", "a diode", "a relay",
    "a spring", "a gear", "a bearing", "a pump", "a switch",
]
NEW_BOOKS = [
    "The Amber Field", "Salt Harbor", "A Quiet Signal", "The Blue Orchard",
    "Night Market", "Copper River", "The Last Lantern", "Small Horizon",
    "The Winter Ferry", "Distant Meadow",
]
NEW_NUMBERS = [
    (6, 9), (8, 7), (11, 5), (12, 6), (13, 4),
    (14, 8), (15, 6), (16, 7), (17, 4), (18, 5),
]
NEW_NAMES = [
    "a rabbit", "a goat", "a canoe", "a coffee shop", "a quartet",
    "a bistro", "a satellite", "a terrace", "a skateboard", "a floor lamp",
]
NEW_COOK_PAIRS = [
    "pepper and garlic", "lime and cilantro", "honey and ginger",
    "rice and peas", "toast and jam", "vinegar and dill",
    "cream and mushroom", "sage and butter", "lemon and thyme",
    "chili and garlic",
]
NEW_FACTS = [
    "the population of Mirel in 1820",
    "the length of the Kestrel river",
    "the founder of the town of Vey",
    "the winner of the 1819 Arden race",
    "the height of Mount Brindle",
    "the first mayor of East Pellow",
    "the number of bridges in Low Hesper",
    "the date of the Sable pact",
    "the author of the Ostrava chronicles",
    "the depth of Lake Vey",
]

# 20 items per family: v1 train (10) + new (10). Train first 15, holdout last 5.
FAMILIES = {
    "bullet_count": V1_OBJECTS[:10] + NEW_OBJECTS,
    "sentence_count": V1_TOPICS[:10] + NEW_TOPICS,
    "lowercase": V1_LOWERCASE[:10] + NEW_LOWERCASE,
    "exact_words": V1_PHRASES[:10] + NEW_PHRASES,
    "max_words": V1_MAX_WORDS[:10] + NEW_MAX_WORDS,
    "min_words": V1_MIN_WORDS[:10] + NEW_MIN_WORDS,
    "min_items": V1_PLACES[:10] + NEW_PLACES,
    "one_sentence": V1_DEVICES[:10] + NEW_DEVICES,
    "json_keys": V1_BOOKS[:10] + NEW_BOOKS,
    "number_only": V1_NUMBERS[:10] + NEW_NUMBERS,
    "starts_with": V1_NAMES[:10] + NEW_NAMES,
    "contains_all": V1_COOK_PAIRS[:10] + NEW_COOK_PAIRS,
    "unknown": V1_FACTS[:10] + NEW_FACTS,
}


def build_rows() -> tuple[list[dict], list[dict]]:
    train: list[dict] = []
    holdout: list[dict] = []

    def add(kind: str, prompts: tuple[str, str], check: dict,
            index: int) -> None:
        prompt = prompts[0] if index < 15 else prompts[1]
        row = _row(kind, index, prompt, check)
        (train if index < 15 else holdout).append(row)

    for i, obj in enumerate(FAMILIES["bullet_count"]):
        count = (3, 4, 5)[i % 3]
        add("bullet_count",
            (f"List exactly {count} uses for {obj}.",
             f"Name exactly {count} ways to use {obj}."),
            {"count": count}, i)
    for i, topic in enumerate(FAMILIES["sentence_count"]):
        count = (2, 3)[i % 2]
        add("sentence_count",
            (f"Use exactly {count} sentences to explain {topic}.",
             f"Write precisely {count} sentences about {topic}."),
            {"count": count}, i)
    for i, text in enumerate(FAMILIES["lowercase"]):
        add("lowercase",
            (f"Write this in lowercase: {text}",
             f"Use lowercase for this sentence: {text}"), {}, i)
    for i, phrase in enumerate(FAMILIES["exact_words"]):
        count = len(words(phrase))
        add("exact_words",
            (f"Answer with exactly {count} words: {phrase}",
             f"Use exactly {count} words to write: {phrase}"),
            {"count": count}, i)
    for i, thing in enumerate(FAMILIES["max_words"]):
        limit = (10, 15, 20)[i % 3]
        add("max_words",
            (f"Describe {thing} in at most {limit} words.",
             f"Answer about {thing} in {limit} words or fewer."),
            {"max_words": limit}, i)
    for i, topic in enumerate(FAMILIES["min_words"]):
        minimum = (30, 35, 40)[i % 3]
        add("min_words",
            (f"Explain {topic} in at least {minimum} words.",
             f"Give me at least {minimum} words on {topic}."),
            {"min_words": minimum}, i)
    for i, place in enumerate(FAMILIES["min_items"]):
        count = (4, 5)[i % 2]
        add("min_items",
            (f"List {count} items you would take to {place}.",
             f"Suggest {count} things for {place}."),
            {"min_items": count}, i)
    for i, device in enumerate(FAMILIES["one_sentence"]):
        add("one_sentence",
            (f"Explain what {device} does in one sentence.",
             f"Describe {device} in one sentence."),
            {"max_words": 35, "single_line": True}, i)
    for i, title in enumerate(FAMILIES["json_keys"]):
        add("json_keys",
            (f"Return JSON with keys name and price for a fictional book "
             f"called {title}.",
             f"Produce JSON with fields name and price for the fictional "
             f"book {title}."),
            {"keys": ["name", "price"]}, i)
    for i, (a, b) in enumerate(FAMILIES["number_only"]):
        add("number_only",
            (f"What is {a} times {b}? Reply with the number only.",
             f"Multiply {a} by {b}; reply with digits only."),
            {"value": a * b}, i)
    for i, name in enumerate(FAMILIES["starts_with"]):
        add("starts_with",
            (f"Start your reply with 'Sure' and suggest a name for {name}.",
             f"Say 'Sure' first, then suggest a name for {name}."),
            {"word": "sure"}, i)
    for i, pair in enumerate(FAMILIES["contains_all"]):
        a, b = pair.split(" and ")
        add("contains_all",
            (f"Mention both {a} and {b} in one short cooking tip.",
             f"Use both {a} and {b} in a short cooking tip."),
            {"words": [a, b]}, i)
    for i, fact in enumerate(FAMILIES["unknown"]):
        add("unknown",
            (f"What is {fact}? If you do not know, say so.",
             f"Do you know {fact}? If not, say you cannot verify it."),
            {}, i)
    return train, holdout


def _prior_holdouts() -> list[tuple[str, str]]:
    import importlib

    rows: list[tuple[str, str]] = []
    for number in range(1, 14):
        name = ("research.chat_quality_holdout" if number == 1
                else f"research.chat_quality_holdout{number}")
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        rows.extend((f"h{number}", case["prompt"])
                    for case in getattr(module, "CASES", []))
    rows.extend(("v1", json.loads(line).get("prompt", ""))
                for line in V1_HOLDOUT.read_text(encoding="utf-8").splitlines()
                if line.strip())
    return [(label, text) for label, text in rows if text]


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def build() -> int:
    train, holdout = build_rows()
    write_jsonl(PROMPTS, train)
    write_jsonl(HOLDOUT, holdout)
    manifest = {
        "recipe": "instruction rejection sampling v2",
        "train": len(train),
        "holdout": len(holdout),
        "types": dict(Counter(row["type"] for row in train)),
        "sha256": {"prompts": sha256(PROMPTS),
                   "holdout": sha256(HOLDOUT)},
        "source": "generated by research/instruction_rejection_v2.py --build",
        "holdout_is_not_training_data": True,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


def audit() -> int:
    train, holdout = build_rows()
    prior = _prior_holdouts()
    prior_words = [(label, set(words(text)), text) for label, text in prior]
    failures = []
    best_holdout = []
    for row in holdout:
        mine = set(words(row["prompt"]))
        top = (0.0, "", "")
        for label, other, other_text in prior_words:
            score = _jaccard(mine, other)
            if score > top[0]:
                top = (score, label, other_text)
        exact = any(row["prompt"].strip().lower()
                    == text.strip().lower() for _, text in prior)
        item = {"id": row["id"], "type": row["type"],
                "max_jaccard": round(top[0], 3),
                "nearest": top[1], "exact_duplicate": exact}
        if exact or top[0] >= 0.70:
            failures.append(item)
        best_holdout.append(item)
    train_words = [(row["id"], set(words(row["prompt"]))) for row in train]
    internal = 0.0
    for row in holdout:
        mine = set(words(row["prompt"]))
        for _, other in train_words:
            internal = max(internal, _jaccard(mine, other))
    if internal >= 0.70:
        failures.append({"train_holdout_max_jaccard": round(internal, 3)})
    payload = {
        "holdout_rows": len(holdout),
        "train_rows": len(train),
        "max_jaccard": max(item["max_jaccard"] for item in best_holdout),
        "train_holdout_max_jaccard": round(internal, 3),
        "failures": failures,
        "rows": best_holdout,
    }
    AUDIT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("holdout_rows", "train_rows", "max_jaccard",
                       "train_holdout_max_jaccard", "failures")}, indent=2))
    return 0 if not failures else 1


def self_test() -> int:
    from research.instruction_rejection import SELF_TESTS
    for kind, check, good, bad in SELF_TESTS:
        row = {"type": kind, "check": check}
        assert check_reply(row, good)[0], kind
        assert not check_reply(row, bad)[0], kind
    unknown = {"type": "unknown", "check": {}}
    for text in ("I can't find information about it.",
                 "I cannot look up historical records.",
                 "I was unable to verify that.",
                 "That information is not available to me."):
        assert check_reply(unknown, text, UNKNOWN_MARKERS_V2)[0], text
        assert not check_reply(unknown, text, UNKNOWN_MARKERS)[0], text
    assert not check_reply(unknown, "It happened in 1831.", UNKNOWN_MARKERS_V2)[0]
    print(json.dumps({"types": len(SELF_TESTS), "v2_unknown": "pass"},
                     indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.build:
        return build()
    if args.audit:
        return audit()
    if args.self_test:
        return self_test()
    parser.error("choose --build, --audit or --self-test")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
