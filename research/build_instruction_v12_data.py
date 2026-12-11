"""Build the instruction v12 targeted mix on top of the frozen v11 mix.

Targets the five families still at 4/5 on holdout34: lowercase, max_words,
min_items, number_only and contains_all. Answers are programmatic and must
pass the exact-rule checker.
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import check_reply  # noqa: E402

DATA = ROOT / "data" / "instruction_rejection_v12"
V11_MIX = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"

PHRASES = [
    "THE OBSERVATORY IS SHUT", "A SILVER KEY ON THE TABLE",
    "THE RIVER FLOWS NORTH", "MEET ME AT THE STATION",
    "THE OVEN IS STILL WARM", "BRING THE BLUE NOTEBOOK",
    "THE LAMP IS ON THE DESK", "CLOSE THE GARDEN GATE",
    "THE TRAIN LEAVES AT NOON", "A COPPER LANTERN BY THE DOOR",
    "THE MARKET OPENS EARLY", "KEEP THE WINDOW OPEN",
    "THE BRIDGE IS UNDER REPAIR", "SEND THE LETTER TODAY",
    "THE KETTLE IS BOILING", "A SMALL BOAT ON THE LAKE",
    "THE PATH TURNS LEFT", "PACK THE WOOL BLANKET",
    "THE CLOCK HAS STOPPED", "A GREEN BOTTLE ON THE SHELF",
]

SCENES = [
    ("a copper lantern", "A small copper lantern with a warm, even glow."),
    ("a willow basket", "A woven willow basket with a sturdy handle."),
    ("a slate coaster", "A flat slate coaster with a soft, matte edge."),
    ("a linen runner", "A pale linen runner with a simple hem."),
    ("a brass compass", "A small brass compass with a hinged lid."),
    ("a cedar box", "A cedar box with a close-fitting lid."),
    ("a glass flask", "A clear glass flask with a narrow neck."),
    ("an iron trivet", "A black iron trivet with three short feet."),
    ("a wool mitt", "A thick wool mitt with a ribbed cuff."),
    ("a clay pitcher", "A clay pitcher with a wide, easy handle."),
    ("an oak shelf", "A plain oak shelf with two hidden brackets."),
    ("a tin flask", "A dented tin flask with a screw cap."),
    ("a rattan tray", "A light rattan tray with raised edges."),
    ("a stone pestle", "A smooth stone pestle with a rounded tip."),
    ("a canvas apron", "A heavy canvas apron with deep pockets."),
    ("a maple bowl", "A turned maple bowl with a soft rim."),
    ("a bamboo mat", "A rolled bamboo mat tied with cord."),
    ("a felt pouch", "A small felt pouch with a drawstring."),
    ("a walnut stand", "A dark walnut stand with a square top."),
    ("a ceramic jar", "A glazed ceramic jar with a cork lid."),
]

ITEMS = [
    ("root vegetables", "carrot, potato, turnip, beet, parsnip"),
    ("citrus fruits", "orange, lemon, lime, grapefruit, tangerine"),
    ("desk supplies", "pen, pencil, ruler, eraser, stapler"),
    ("hand tools", "hammer, chisel, file, clamp, level"),
    ("tea varieties", "green tea, black tea, oolong, white tea, rooibos"),
    ("garden flowers", "rose, tulip, daisy, lavender, marigold"),
    ("kitchen knives", "chef knife, paring knife, bread knife, boning knife, utility knife"),
    ("rain gear", "coat, boots, umbrella, hat, gloves"),
    ("board games", "chess, checkers, backgammon, scrabble, dominoes"),
    ("paint colors", "red, blue, yellow, green, ochre"),
    ("breakfast foods", "oats, eggs, toast, yogurt, fruit"),
    ("travel documents", "passport, ticket, visa, insurance, itinerary"),
    ("art supplies", "brush, palette, canvas, charcoal, easel"),
    ("sewing tools", "needle, thread, scissors, thimble, pin"),
    ("camping gear", "tent, stove, lantern, rope, mat"),
    ("office chairs", "task chair, stool, bench, armchair, drafting chair"),
    ("winter clothes", "coat, scarf, gloves, hat, sweater"),
    ("spices", "pepper, cumin, paprika, cinnamon, ginger"),
    ("sports balls", "football, tennis ball, cricket ball, rugby ball, golf ball"),
    ("cleaning tools", "broom, mop, sponge, bucket, cloth"),
]

WORDS = [
    ("salt", "pepper"), ("river", "bridge"), ("silver", "moon"),
    ("candle", "window"), ("copper", "kettle"), ("paper", "ink"),
    ("garden", "gate"), ("winter", "coat"), ("harbor", "boat"),
    ("orchard", "apple"), ("lantern", "path"), ("letter", "stamp"),
    ("music", "room"), ("forest", "trail"), ("market", "bread"),
    ("clock", "tower"), ("stone", "wall"), ("cloud", "rain"),
    ("engine", "wheel"), ("pencil", "notebook"),
]

NUMBERS = [
    (17, 6), (23, 4), (19, 3), (28, 5), (34, 7), (41, 2),
    (16, 9), (27, 8), (36, 6), (45, 3), (52, 4), (63, 7),
    (14, 12), (25, 11), (32, 13), (48, 5), (56, 9), (72, 4),
    (81, 3), (64, 8),
]


def add(rows: list[dict], prompt: str, answer: str, kind: str,
        check: dict) -> None:
    row = {"messages": [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": answer},
    ], "type": kind, "check": check, "source": "v12_targeted"}
    ok, note = check_reply(
        {"type": kind, "check": check}, answer,
        unknown_patterns=None)
    assert ok, (kind, prompt, answer, note)
    rows.append(row)


def main() -> int:
    base = [json.loads(line) for line in V11_MIX.open(encoding="utf-8")
            if line.strip()]
    new_rows: list[dict] = []

    for index, phrase in enumerate(PHRASES):
        for offset, template in enumerate((
                "Switch this phrase into lowercase letters: {p}",
                "Write this in lowercase only: {p}",
                "Lowercase this line: {p}",
                "Return the lowercase form of: {p}")):
            add(new_rows, template.format(p=phrase), phrase.lower(),
                "lowercase", {})

    for index, (obj, answer) in enumerate(SCENES):
        for limit in (10, 12, 14, 16):
            candidate = (answer if len(answer.split()) <= limit
                         else f"A simple {obj}.")
            assert len(candidate.split()) <= limit
            add(new_rows,
                f"Describe {obj} in no more than {limit} words.",
                candidate, "max_words", {"max_words": limit})

    for index, (kind, items) in enumerate(ITEMS):
        values = [item.strip() for item in items.split(",")]
        for count in (4, 5):
            answer = ", ".join(values[:count]) + "."
            for template in (
                    "List at least {n} {kind}, separated by commas.",
                    "Name {n} or more {kind}, separated by commas."):
                add(new_rows, template.format(n=count, kind=kind),
                    answer, "min_items", {"min_items": count})

    for index, (left, right) in enumerate(NUMBERS):
        for offset, template in enumerate((
                "{a} multiplied by {b}: give the number alone, no words.",
                "{a} times {b}: answer with only the number.",
                "What is {a} multiplied by {b}? Return only the digits.",
                "Give the product of {a} and {b} as a number and nothing else.")):
            answer = str(left * right)
            add(new_rows, template.format(a=left, b=right), answer,
                "number_only", {"value": left * right})

    for index, (first, second) in enumerate(WORDS):
        for offset, template in enumerate((
                "Write one sentence that contains both '{a}' and '{b}'.",
                "Use both '{a}' and '{b}' in a single sentence.",
                "Make a sentence with '{a}' and '{b}' in it.",
                "One sentence, containing '{a}' and '{b}'.")):
            answer = f"The {first} was near the {second}."
            add(new_rows, template.format(a=first, b=second), answer,
                "contains_all", {"words": [first, second]})

    assert len(new_rows) == 400, len(new_rows)
    rows = base + new_rows
    random.Random(512).shuffle(rows)
    DATA.mkdir(parents=True, exist_ok=True)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8", newline="\n")
    by_source = {}
    for row in rows:
        by_source[row.get("source")] = by_source.get(row.get("source"), 0) + 1
    manifest = {
        "recipe": "instruction v12: frozen v11 mix plus 400 targeted rows",
        "base_v11_rows": len(base),
        "new_rows": len(new_rows),
        "total": len(rows),
        "by_source": dict(sorted(by_source.items())),
        "sha256": hashlib.sha256(MIX.read_bytes()).hexdigest(),
        "deterministic": True,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
