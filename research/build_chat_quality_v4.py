"""Build the chat-quality v4 training mix after holdout11 is frozen."""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.chat_quality_suite import CASES as DEV_CASES
from research.chat_quality_holdout import CASES as H1
from research.chat_quality_holdout2 import CASES as H2
from research.chat_quality_holdout3 import CASES as H3
from research.chat_quality_holdout4 import CASES as H4
from research.chat_quality_holdout5 import CASES as H5
from research.chat_quality_holdout6 import CASES as H6
from research.chat_quality_holdout7 import CASES as H7
from research.chat_quality_holdout8 import CASES as H8
from research.chat_quality_holdout9 import CASES as H9
from research.chat_quality_holdout10 import CASES as H10
from research.chat_quality_holdout11 import CASES as H11

OUT = ROOT / "data" / "chat_quality_v4"
WORD_RE = re.compile(r"[a-z0-9']+")
EVAL_CASES = (DEV_CASES + H1 + H2 + H3 + H4 + H5 + H6 + H7 + H8 + H9
              + H10 + H11)

BULLET_TOPICS = [
    ("saving water at home", ["Fix leaks promptly", "Take shorter showers",
                              "Run full laundry loads", "Turn off taps",
                              "Collect rainwater"]),
    ("preparing for a power outage", ["Charge power banks",
                                      "Keep flashlights ready",
                                      "Store drinking water",
                                      "Keep non-perishable food",
                                      "Unplug sensitive electronics"]),
    ("keeping a desk organized", ["Clear the surface daily",
                                  "Use trays for papers",
                                  "Tie loose cables",
                                  "Store small items in drawers",
                                  "Review papers weekly"]),
    ("packing for a day hike", ["Carry water", "Pack a map",
                                "Bring a rain layer", "Take snacks",
                                "Tell someone your route"]),
    ("cleaning a kitchen", ["Wipe counters", "Wash dishes",
                            "Clean the stovetop", "Take out rubbish",
                            "Mop the floor"]),
    ("studying for an exam", ["Make a schedule", "Review notes daily",
                              "Practice questions", "Take short breaks",
                              "Sleep before the test"]),
    ("caring for a houseplant", ["Check soil moisture", "Give bright light",
                                 "Remove dead leaves", "Rotate the pot",
                                 "Fertilize sparingly"]),
    ("saving electricity", ["Switch off unused lights",
                            "Use efficient bulbs", "Unplug chargers",
                            "Run appliances full", "Seal drafts"]),
    ("planning a weekly menu", ["Choose simple recipes", "Check the pantry",
                                "Buy seasonal produce", "Prep ingredients",
                                "Leave one flexible day"]),
    ("staying safe online", ["Use unique passwords",
                             "Enable two-factor login",
                             "Avoid suspicious links",
                             "Update software",
                             "Report fraud"]),
]

SENTENCE_TOPICS = [
    ("why leaves change color",
     ["Trees stop making chlorophyll as days shorten.",
      "The green color fades and other pigments show.",
      "The leaves eventually drop from the tree."]),
    ("how a pulley helps",
     ["A pulley changes the direction of a force.",
      "It can make a heavy load easier to lift.",
      "The rope and wheel share the effort."]),
    ("why the sky looks blue",
     ["Sunlight contains many colors.",
      "Air scatters blue light more than red light.",
      "Our eyes see the scattered blue light."]),
    ("how rain forms",
     ["Water vapor rises and cools.",
      "The vapor condenses into tiny droplets.",
      "Droplets join and fall as rain."]),
    ("why we brush our teeth",
     ["Brushing removes food and plaque.",
      "It helps prevent cavities and gum disease.",
      "Regular brushing keeps the mouth healthy."]),
    ("how to boil an egg",
     ["Place the egg in a pot of water.",
      "Bring the water to a gentle boil.",
      "Cool the egg before peeling it."]),
    ("why sleep matters",
     ["Sleep restores energy and supports memory.",
      "The body repairs tissue during sleep.",
      "Most adults need seven to nine hours."]),
    ("how a bicycle stops",
     ["The rider squeezes the brake lever.",
      "The brake pads press against the wheel.",
      "Friction slows the bicycle."]),
    ("why plants need light",
     ["Plants use light to make food.",
      "The process is called photosynthesis.",
      "Without light the plant weakens."]),
    ("how to store winter clothes",
     ["Wash and dry the clothes first.",
      "Fold them into breathable boxes.",
      "Store the boxes in a dry place."]),
]

LOWERCASE = [
    "THE TRAIN ARRIVES AT NINE",
    "MY FAVORITE COLOR IS GREEN",
    "THE BUS ARRIVES AT SEVEN",
    "PLEASE CLOSE THE WINDOW",
    "THE OVEN IS STILL WARM",
    "THE RIVER FLOWS NORTH",
    "THE LIBRARY CLOSES AT EIGHT",
    "THE MEETING STARTS AT NOON",
    "THE CAT SLEEPS BY THE FIRE",
    "THE MARKET OPENS EARLY",
]

EXACT = [
    ("silver", 1), ("warm bread", 2), ("quiet summer rain", 3),
    ("the door is open", 4), ("amber", 1), ("green apple", 2),
    ("soft morning light", 3), ("the window is closed", 4),
    ("copper", 1), ("fresh lemon tea", 3),
]

MAX_TOPICS = [
    ("a pencil", "A pencil is a thin writing tool with a graphite core."),
    ("a cloudy day", "Clouds cover the sky and soften the light."),
    ("a bicycle", "A bicycle has two wheels, a frame and pedals."),
    ("a kitchen", "A kitchen is a room for cooking and storing food."),
    ("a river", "A river is a flowing body of fresh water."),
    ("a library", "A library lends books and offers quiet study space."),
    ("a smartphone", "A smartphone is a pocket computer with a screen."),
    ("a garden", "A garden is a plot where plants are grown."),
    ("a train", "A train carries people or goods along rails."),
    ("a candle", "A candle is wax with a wick that burns."),
]

LISTS = [
    ("a beach trip", ["towel", "sunscreen", "water", "hat", "book"]),
    ("a kitchen", ["knife", "spoon", "bowl", "pan", "whisk"]),
    ("a desk", ["pen", "paper", "lamp", "notebook", "ruler"]),
    ("a first-aid kit", ["bandage", "gauze", "tape", "gloves", "scissors"]),
    ("a camping trip", ["tent", "sleeping bag", "torch", "water", "map"]),
    ("a school bag", ["pencil", "notebook", "eraser", "lunch", "book"]),
    ("a toolbox", ["hammer", "screwdriver", "pliers", "tape", "nails"]),
    ("a picnic", ["blanket", "sandwich", "fruit", "water", "napkin"]),
    ("a bathroom", ["soap", "towel", "brush", "toothpaste", "comb"]),
    ("a garden shed", ["spade", "rake", "gloves", "seeds", "watering can"]),
]

MIN_WORDS = [
    ("why sleep matters",
     "Sleep restores energy, supports memory and helps the body repair "
     "itself. Adults usually need seven to nine hours each night, and a "
     "regular schedule makes good sleep easier to maintain."),
    ("why exercise helps",
     "Regular exercise strengthens the heart and muscles, supports mood and "
     "helps control weight. Even a short walk each day can make a "
     "difference when it becomes a steady habit."),
    ("how to save money",
     "A simple budget tracks income and spending, then sets aside a small "
     "amount for savings. Comparing prices and avoiding unplanned purchases "
     "can free up money over time."),
    ("why reading is useful",
     "Reading builds vocabulary, exposes new ideas and improves focus. A "
     "short daily reading habit can be more effective than a long session "
     "once a month because it keeps the mind engaged."),
    ("how to learn a skill",
     "Choose one skill, break it into small steps and practice a little "
     "each day. Feedback and repetition matter more than long sessions, "
     "and a steady routine helps the skill stick."),
    ("why water matters",
     "Water supports digestion, temperature control and joint health. "
     "Drinking regularly through the day is usually better than waiting "
     "until you feel very thirsty."),
    ("how to plan a trip",
     "Pick the dates, set a budget and list the essential bookings. Check "
     "travel documents, pack light and leave some free time so the trip "
     "does not become a rushed checklist."),
    ("why trees are important",
     "Trees provide shade, shelter and food for many living things. They "
     "also help cool cities, hold soil in place and support cleaner air "
     "when they are healthy."),
    ("how to cook safely",
     "Wash your hands, keep raw meat away from ready-to-eat food and cook "
     "items to a safe temperature. Clean surfaces and store leftovers "
     "promptly to reduce the risk of food poisoning."),
    ("why communication matters",
     "Clear communication helps people share plans, catch mistakes early "
     "and build trust. Listening carefully and asking a short clarifying "
     "question often prevents a much larger misunderstanding later."),
]

PARAPHRASE = [
    ("The meeting starts at noon.",
     "The meeting will begin at midday."),
    ("The library closes at eight.",
     "The library shuts its doors at eight."),
    ("Please close the window.",
     "Could you shut the window, please?"),
    ("The train arrives at nine.",
     "The train is due at nine."),
    ("The cat sleeps by the fire.",
     "The cat rests beside the fireplace."),
    ("The river flows north.",
     "The river runs toward the north."),
    ("The oven is still warm.",
     "The oven has not cooled down yet."),
    ("The market opens early.",
     "The market starts trading in the morning."),
    ("The bus arrives at seven.",
     "The bus is scheduled for seven."),
    ("The sky is clear today.",
     "There are no clouds in the sky today."),
]


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower()).strip()


def token_set(text: str) -> set[str]:
    return set(WORD_RE.findall(norm(text)))


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


EVAL_PROMPTS = [(case["id"], norm(case["prompt"]),
                 token_set(case["prompt"])) for case in EVAL_CASES]


def overlap(prompt: str) -> tuple[float, str]:
    key = norm(prompt)
    tokens = token_set(prompt)
    best = (0.0, "")
    for case_id, other_text, other_tokens in EVAL_PROMPTS:
        if key and key == other_text:
            return (1.0, case_id)
        score = jaccard(tokens, other_tokens)
        if score > best[0]:
            best = (score, case_id)
    return best


def load_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.open(encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
    return rows


def prompt_of(row: dict) -> str:
    if "user" in row:
        return str(row["user"])
    if "instruction" in row:
        return str(row["instruction"])
    if "messages" in row:
        return str(messages_user(row["messages"]))
    return ""


def new_rows() -> list[dict]:
    rows: list[dict] = []

    def add(user: str, assistant: str, family: str) -> None:
        rows.append({"user": user, "assistant": assistant,
                     "source": "chat_quality_v4_new", "family": family})

    for topic, items in BULLET_TOPICS:
        for count, template in (
                (3, "Give three bullet points about {topic}."),
                (4, "List four bullet points for {topic}."),
                (5, "Provide five bullet points on {topic}."),
                (3, "Give three short bullet points about {topic}.")):
            add(template.format(topic=topic),
                "\n".join(f"- {item}" for item in items[:count]),
                "bullets")
    for topic, sentences in SENTENCE_TOPICS:
        for count, template in (
                (2, "Use exactly two sentences to explain {topic}."),
                (2, "In exactly two sentences, describe {topic}."),
                (3, "Use exactly three sentences to explain {topic}."),
                (3, "In exactly three sentences, describe {topic}.")):
            add(template.format(topic=topic),
                " ".join(sentences[:count]), "sentences")
    for sentence in LOWERCASE:
        for template in (
                "Write this in lowercase: {text}",
                "Reply in lowercase: {text}",
                "Keep your answer lowercase: {text}",
                "Use lowercase only: {text}"):
            add(template.format(text=sentence), sentence.lower(), "lowercase")
    for phrase, count in EXACT:
        label = ("one" if count == 1 else "two" if count == 2
                 else "three" if count == 3 else "four")
        unit = "word" if count == 1 else "words"
        for template in (
                "Answer with exactly {label} {unit}: {phrase}",
                "Reply with {label} {unit}: {phrase}",
                "Give exactly {label} {unit}: {phrase}",
                "Write exactly {label} {unit}: {phrase}"):
            add(template.format(label=label, unit=unit, phrase=phrase),
                phrase, "exact_words")
    for topic, sentence in MAX_TOPICS:
        for limit, template in (
                (10, "Describe {topic} in at most ten words."),
                (15, "Describe {topic} in at most fifteen words."),
                (20, "Describe {topic} in at most twenty words."),
                (15, "Explain {topic} in at most fifteen words.")):
            words = sentence.split()
            add(template.format(topic=topic), " ".join(words[:limit]),
                "max_words")
    for topic, items in LISTS:
        for count, template in (
                (4, "List four items for {topic}."),
                (5, "Name five things for {topic}."),
                (4, "Give four examples for {topic}."),
                (5, "List five useful items for {topic}.")):
            add(template.format(topic=topic), ", ".join(items[:count]),
                "items")
    for topic, paragraph in MIN_WORDS:
        for template in (
                "Explain {topic} in at least thirty words.",
                "Describe {topic} in at least thirty words.",
                "Explain {topic} using at least thirty-five words.",
                "Write at least thirty words about {topic}."):
            add(template.format(topic=topic), paragraph, "min_words")
    for original, paraphrase in PARAPHRASE:
        for template in (
                "Rewrite this sentence in your own words: {text}",
                "Paraphrase this line: {text}",
                "Say this another way: {text}",
                "Restate this idea: {text}"):
            add(template.format(text=original), paraphrase, "paraphrase")
    return rows


def main() -> int:
    rng = random.Random(137)
    sources = {
        "identity": load_rows(ROOT / "data/chat_identity_v3/train.jsonl"),
        "instruction_fix": load_rows(
            ROOT / "data/instruction_fix_v1/train.jsonl"),
        "dolly": load_rows(ROOT / "data/dolly_mix_v2/train.jsonl"),
        "replay_safety": load_rows(
            ROOT / "data/replay_safety_v3/train.jsonl"),
        "new_instruction": new_rows(),
    }
    sampled = {
        "identity": sources["identity"],
        "instruction_fix": sources["instruction_fix"],
        "dolly": rng.sample(sources["dolly"], 1600),
        "replay_safety": rng.sample(sources["replay_safety"], 560),
        "new_instruction": sources["new_instruction"],
    }
    targets = {"identity": None, "instruction_fix": None, "dolly": 1500,
               "replay_safety": 500, "new_instruction": None}
    kept = {}
    dropped = {}
    max_overlap = {}
    for name, rows in sampled.items():
        good = []
        bad = []
        best = 0.0
        for row in rows:
            score, case_id = overlap(prompt_of(row))
            best = max(best, score)
            if score >= 0.70:
                bad.append({"prompt": prompt_of(row)[:120],
                            "score": round(score, 3), "eval": case_id})
            else:
                good.append(row)
        if targets[name] is not None:
            good = good[:targets[name]]
        kept[name] = good
        dropped[name] = bad
        max_overlap[name] = round(best, 3)

    final = []
    for name in ("identity", "instruction_fix", "dolly",
                 "replay_safety", "new_instruction"):
        final.extend(kept[name])
    rng.shuffle(final)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "train.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in final:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {
        "recipe": "chat-quality v4, holdout11 frozen before build",
        "seed": 137,
        "counts": {name: len(rows) for name, rows in kept.items()},
        "total": len(final),
        "dropped_by_overlap": {name: len(rows)
                               for name, rows in dropped.items()},
        "max_eval_jaccard": max_overlap,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "sources": {
            "identity": "data/chat_identity_v3/train.jsonl",
            "instruction_fix": "data/instruction_fix_v1/train.jsonl",
            "dolly": "data/dolly_mix_v2/train.jsonl (seeded sample)",
            "replay_safety": "data/replay_safety_v3/train.jsonl (seeded sample)",
            "new_instruction": "generated by research/build_chat_quality_v4.py",
        },
        "holdout11": "research/chat_quality_holdout11.py",
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


def messages_user(messages) -> str:
    for message in messages:
        if message.get("role") == "user":
            return str(message.get("content", ""))
    return ""


if __name__ == "__main__":
    raise SystemExit(main())
