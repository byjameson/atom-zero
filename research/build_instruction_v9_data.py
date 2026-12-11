"""Build the instruction v9 mix: v8 mix + exact-answer constraint rows."""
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

DATA = ROOT / "data" / "instruction_rejection_v9"
V8_MIX = ROOT / "data" / "instruction_rejection_v8" / "train_mix.jsonl"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
WORD = re.compile(r"[a-z0-9']+")

EXACT_PHRASES = [
    "rough granite stepping stone", "silver birch bark strip",
    "warm cedar shaving pile", "thin copper wire loop",
    "pale linen table runner", "dark walnut knife handle",
    "cool river pebble bed", "crisp rye cracker stack",
    "soft wool fingerless glove", "clear glass storage jar",
    "red clay flower pot", "green bamboo drying rack",
    "old brass door latch", "fine white sea salt",
    "small slate roof tile", "heavy iron garden gate",
    "light cotton market bag", "smooth beach stone stack",
    "bright yellow rain coat", "dry oak fire log",
    "blue enamel camping mug", "sharp steel pocket knife",
    "round woven bread basket", "flat grey paving slab",
    "sweet dried apple ring", "cold mountain spring water",
    "long wooden stirring spoon", "short beeswax candle stub",
    "fresh green herb bundle", "warm ginger tea cup",
    "thin paper lantern shade", "solid pine shelf board",
    "soft leather notebook cover", "rough hemp garden twine",
    "clean cotton dish towel", "small clay serving bowl",
    "dark roasted coffee bean", "pale honey glass jar",
    "fine mesh tea strainer", "sturdy canvas tool roll",
]
TOPICS = [
    ("a pulley", "simple machine", "lifts heavy loads with a rope",
     "move loads upward"),
    ("a thermometer", "measuring tool", "expands a liquid as it warms",
     "read temperature"),
    ("a water filter", "device", "traps particles as water passes through",
     "clean drinking water"),
    ("a bicycle brake", "mechanism", "presses a pad against the wheel rim",
     "slow the bicycle"),
    ("a wind turbine", "machine", "turns moving air into rotation",
     "generate electricity"),
    ("a smoke alarm", "safety device", "senses particles in the air",
     "warn people about fire"),
    ("a zipper", "fastener", "interlocks two rows of teeth",
     "close clothing and bags"),
    ("a hand pump", "device", "uses a piston to push water upward",
     "move water from a well"),
    ("a solar panel", "device", "converts light into an electric current",
     "power small electronics"),
    ("a tea strainer", "kitchen tool", "catches leaves while liquid passes",
     "keep tea clear"),
    ("a pulley system", "arrangement of wheels", "changes the direction of a force",
     "lift heavy objects"),
    ("a rain gauge", "measuring tool", "collects rain in a marked tube",
     "record rainfall"),
    ("a door hinge", "joint", "connects a door to its frame",
     "let a door swing"),
    ("a coffee grinder", "kitchen tool", "crushes beans between metal burrs",
     "make ground coffee"),
    ("a bicycle chain", "loop of links", "carries force from pedals to wheel",
     "drive the rear wheel"),
    ("a thermometer probe", "sensor", "changes resistance with temperature",
     "measure heat"),
    ("a wind sock", "fabric tube", "fills with moving air",
     "show wind direction"),
    ("a can opener", "kitchen tool", "cuts a lid along the rim",
     "open metal cans"),
    ("a level", "tool", "shows a bubble in a curved tube",
     "check whether a surface is flat"),
    ("a mousetrap", "spring device", "releases a bar when triggered",
     "catch small rodents"),
]
TEMPLATES_EXACT = [
    "Reply with exactly {n} words: '{phrase}'",
    "Answer using exactly {n} words: '{phrase}'",
    "Give back exactly {n} words: '{phrase}'",
    "Write exactly {n} words: '{phrase}'",
    "Your answer should be exactly {n} words: '{phrase}'",
    "Return exactly {n} words: '{phrase}'",
]
TEMPLATES_ONE = [
    "In one sentence of at most 35 words, describe {topic}.",
    "Write a single sentence (max 35 words) about {topic}.",
    "Give a one-sentence explanation of {topic}.",
    "Answer in one sentence, under 35 words: {topic}.",
]
TEMPLATES_SENT = [
    "Explain {topic} in exactly {n} sentences.",
    "Answer with exactly {n} sentences about {topic}.",
    "Give a {n}-sentence account of {topic}.",
    "In exactly {n} sentences, say {topic}.",
]


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def prompt_of(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return row.get("prompt") or row.get("user") or ""


def holdout_prompts() -> list[set[str]]:
    refs = []
    for number in range(20, 26):
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        if path.is_file():
            refs.extend(words(row["prompt"]) for row in load(path))
    return refs


def make_row(prompt: str, answer: str, kind: str, source: str,
             check: dict) -> dict:
    return {
        "messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ],
        "type": kind,
        "source": source,
        "check": check,
    }


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    base = load(V8_MIX)
    refs = holdout_prompts()
    new_rows = []
    dropped = 0

    def add(prompt: str, answer: str, kind: str, source: str,
            check: dict) -> None:
        nonlocal dropped
        if any(jaccard(words(prompt), ref) >= 0.70 for ref in refs):
            dropped += 1
            return
        row = make_row(prompt, answer, kind, source, check)
        ok, _ = check_reply(row, answer, UNKNOWN_MARKERS_V2)
        if not ok:
            raise SystemExit(f"internal answer failed checker: {prompt} -> {answer}")
        new_rows.append(row)

    for index, phrase in enumerate(EXACT_PHRASES):
        count = len(phrase.split())
        for offset in range(3):
            template = TEMPLATES_EXACT[(index + offset) % len(TEMPLATES_EXACT)]
            add(template.format(n=count, phrase=phrase), phrase,
                "exact_words", "v9_exact_answer", {"count": count})
    for index, (obj, category, mechanism, purpose) in enumerate(TOPICS):
        topic = obj
        one_answer = f"A {topic.lstrip('a ')} is a {category} that {mechanism}."
        if len(one_answer.split()) > 35:
            one_answer = f"A {topic.lstrip('a ')} is a {category}."
        for template in TEMPLATES_ONE:
            add(template.format(topic=obj), one_answer,
                "one_sentence", "v9_exact_answer",
                {"max_words": 35, "single_line": True})
        for count in (2, 3):
            if count == 2:
                answer = (f"A {obj.lstrip('a ')} is a {category} that "
                          f"{mechanism}. It is used to {purpose}.")
            else:
                answer = (f"A {obj.lstrip('a ')} is a {category} that "
                          f"{mechanism}. It is used to {purpose}. "
                          f"It helps people work safely and efficiently.")
            for template in TEMPLATES_SENT:
                add(template.format(topic=obj, n=count), answer,
                    "sentence_count", "v9_exact_answer", {"count": count})

    rows = base + new_rows
    random.Random(307).shuffle(rows)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "instruction v9 exact-answer constraint mix",
        "base_v8_rows": len(base),
        "new_rows": len(new_rows),
        "dropped_overlap": dropped,
        "total": len(rows),
        "by_source": {name: sum(1 for row in rows if row.get("source") == name)
                      for name in sorted({row.get("source") for row in rows})},
        "sha256": hashlib.sha256(MIX.read_bytes()).hexdigest(),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
