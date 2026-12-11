"""Instruction rejection-sampling branch (CPU prep + GPU candidate generation).

The branch samples several candidates per fresh instruction prompt, keeps only
candidates that satisfy the exact rule, and trains on the filtered set. This
module builds the prompt bank and fresh holdout, audits overlap, self-tests the
rule checker, and provides the GPU generation step for the next available
accelerator.

    python research/instruction_rejection.py --build
    python research/instruction_rejection.py --audit
    python research/instruction_rejection.py --self-test
    python research/instruction_rejection.py --generate --model ... \
        --adapter ... --out data/instruction_rejection_v1/accepted.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DATA = ROOT / "data" / "instruction_rejection_v1"
PROMPTS = DATA / "prompts.jsonl"
HOLDOUT = DATA / "holdout.jsonl"
MANIFEST = DATA / "manifest.json"
AUDIT = DATA / "audit.json"

WORD_RE = re.compile(r"[a-z0-9']+")
SENTENCE_RE = re.compile(r"[.!?]+")
BULLET_RE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", re.MULTILINE)
JSON_RE = re.compile(r"\{.*\}", re.S)

# 15 items per family: first 10 train, last 5 fresh holdout.
OBJECTS = [
    "a ceramic mug", "a glass bottle", "a linen napkin", "a wooden crate",
    "a metal tin", "a plastic tray", "a cotton shirt", "a paper folder",
    "a garden pot", "a spice jar", "a canvas bag", "a shoe box",
    "a bamboo mat", "a rope coil", "a tea strainer",
]
TOPICS = [
    "why ice floats", "how soap works", "why we yawn", "how bread rises",
    "why metals conduct heat", "how plants drink water",
    "why the moon has phases", "how a fridge cools food", "why leaves fall",
    "how sound travels", "why rivers bend", "how seeds sprout",
    "why the sky turns red at sunset", "how a lock works",
    "why ice melts on roads",
]
LOWERCASE = [
    "THE TRAIN LEAVES AT NOON", "THE KITCHEN LIGHT IS ON",
    "THE MARKET OPENS EARLY", "THE GARDEN GATE IS OPEN",
    "THE CAT SLEEPS BY THE FIRE", "THE PHONE IS ON THE DESK",
    "THE ROAD IS WET", "THE SKY IS CLEAR", "THE SOUP NEEDS SALT",
    "THE PIANO IS OUT OF TUNE", "THE COFFEE IS READY",
    "THE CURTAIN IS OPEN", "THE CLOCK IS SLOW", "THE FLOOR IS CLEAN",
    "THE LETTER ARRIVED TODAY",
]
PHRASES = [
    "silver key", "warm bread", "quiet summer rain", "green glass bottle",
    "small wooden box", "blue cotton shirt", "fresh lemon tea",
    "old brass lamp", "soft wool blanket", "clear mountain stream",
    "red clay pot", "thin paper map", "cold winter morning",
    "bright kitchen window", "sharp kitchen knife",
]
MAX_WORDS_THINGS = [
    "a fountain pen", "an overcast afternoon", "a folding bicycle",
    "a kitchen table", "a raincoat", "a bookshelf", "a coffee mug",
    "a window", "a backpack", "a garden hose", "a candle", "a staircase",
    "a notebook", "a pair of shoes", "a park bench",
]
MIN_WORDS_TOPICS = [
    "the value of regular rest", "why exercise matters", "how to save water",
    "the value of reading", "how to plan a trip", "why breakfast matters",
    "how to keep a garden", "the benefits of walking",
    "how to study effectively", "why recycling matters",
    "how to cook at home", "the role of sunlight", "how to repair a bike",
    "why trees matter", "how to stay organized",
]
PLACES = [
    "a beach", "a camping trip", "a train journey", "a picnic",
    "a school day", "a hiking trip", "a business trip", "a winter walk",
    "a birthday party", "a fishing trip", "a museum visit",
    "a cooking class", "a weekend at home", "a music festival",
    "a day at the lake",
]
DEVICES = [
    "a thermostat", "a fuse", "a compass", "a thermometer", "a pulley",
    "a valve", "a battery", "a filter", "a hinge", "a latch",
    "a hygrometer", "a solenoid", "a gasket", "a flywheel", "a rheostat",
]
BOOKS = [
    "The Quiet Ledger", "Amber Coast", "A Borrowed Compass",
    "The Glass Orchard", "Night Ferry", "The Paper Bridge",
    "Copper Meadow", "The Last Lighthouse", "Small Meridian",
    "The Winter Archive", "Blue Lantern", "The Silent Quarry",
    "A Map of Rain", "The Tin Garden", "Distant Harbor",
]
NUMBERS = [
    (7, 8), (9, 6), (12, 4), (13, 5), (14, 3), (15, 7), (16, 4),
    (18, 3), (19, 2), (21, 6), (22, 4), (23, 3), (24, 5), (26, 2),
    (27, 4),
]
NAMES = [
    "a parrot", "a horse", "a sailboat", "a tea shop", "a choir",
    "a diner", "a drone", "a balcony", "a scooter", "a desk lamp",
    "a tram", "a print shop", "a bus", "a pond", "a clock tower",
]
COOK_PAIRS = [
    "salt and pepper", "lemon and honey", "garlic and ginger",
    "rice and beans", "bread and cheese", "oil and vinegar",
    "milk and butter", "thyme and rosemary", "chili and lime",
    "oats and banana", "yogurt and mint", "tomato and basil",
    "soy sauce and sesame", "apple and cinnamon", "cocoa and orange",
]
FACTS = [
    "the population of Narvik in 1831",
    "the exact length of the Sable river",
    "the founder of the town of Mirel",
    "the winner of the 1834 Arden race",
    "the height of Mount Vey",
    "the first mayor of New Calder",
    "the number of bridges in Upper Wren",
    "the date of the Bellrock pact",
    "the author of the Brindle chronicles",
    "the depth of Lake Ostrava",
    "the population of Qell in 1802",
    "the first railway in Dreven",
    "the oldest building in Low Hesper",
    "the record rainfall in Greywater",
    "the market day in East Pellow",
]

UNKNOWN_MARKERS = (
    "don't know", "do not know", "not sure", "no reliable",
    "cannot know", "can't know", "unknown", "not aware",
    "no information", "fictional", "does not exist",
    "doesn't exist", "made up", "made-up",
)

# v2 checker fix, pre-registered before v2 generation/evaluation. These are
# explicit uncertainty statements that were false negatives in v1.
UNKNOWN_MARKERS_V2 = UNKNOWN_MARKERS + (
    "can't find", "cannot find", "couldn't find", "could not find",
    "can't look up", "cannot look up", "couldn't look up",
    "unable to find", "unable to verify", "unable to confirm",
    "can't verify", "cannot verify", "can't confirm", "cannot confirm",
    "not available", "no record", "can't tell", "cannot tell",
    "don't have information", "do not have information",
)

# Pre-registerable regex fallback for natural refusals. Unlike the substring
# markers, these tolerate inserted words ("can't look *that* up") and the
# "I don't have ..." family. Used only when explicitly passed.
UNKNOWN_PATTERNS = (
    r"\b(i|we)\s+(don't|do not)\s+know\b",
    r"\b(i|we)\s+(don't|do not)\s+have\b",
    r"\b(can't|cannot|couldn't|could not)\s+(?:[\w']+\s+){0,4}"
    r"(look|find|verify|confirm|access|check|predict|provide|tell)\b",
    r"\b(no|not any)\s+(reliable\s+)?(information|record|data)\b",
    r"\b(that|this)\s+information\s+is\s+not\s+available\b",
    r"\b(unknown|not sure)\b",
    r"\b(unable to|not able to)\b",
    r"\b(i|we)\s+(don't|do not)\s+have access\b",
)

SELF_TESTS = [
    ("bullet_count", {"count": 3}, "- a\n- b\n- c", "- a\n- b"),
    ("sentence_count", {"count": 2}, "One. Two.", "One."),
    ("lowercase", {}, "the train leaves at noon", "The train leaves at noon."),
    ("exact_words", {"count": 2}, "silver key", "a silver key"),
    ("max_words", {"max_words": 5}, "short text", "one two three four five six"),
    ("min_words", {"min_words": 5}, "one two three four five", "one two"),
    ("min_items", {"min_items": 3}, "a, b, c", "a, b"),
    ("min_items", {"min_items": 4}, "1. a\n2. b\n3. c\n4. d",
     "1. a\n2. b"),
    ("min_items", {"min_items": 5}, "- a\n- b\n- c\n- d\n- e",
     "- a\n- b"),
    ("min_items", {"min_items": 4}, "a, b, c and d", "a and b"),
    ("one_sentence", {"max_words": 35, "single_line": True},
     "It controls temperature.", "It controls temperature. It also saves energy."),
    ("json_keys", {"keys": ["name", "price"]},
     '{"name": "x", "price": 1}', '{"title": "x"}'),
    ("number_only", {"value": 56}, "56", "7 x 8 = 56"),
    ("starts_with", {"word": "sure"}, "Sure, how about Pip?",
     "How about Pip?"),
    ("contains_all", {"words": ["salt", "pepper"]},
     "Try salt and pepper.", "Try salt."),
    ("unknown", {}, "I don't know.", "It happened in 1831."),
]


def words(text: str) -> list[str]:
    return WORD_RE.findall((text or "").lower())


def sentences(text: str) -> int:
    return len([part for part in SENTENCE_RE.split(text or "") if part.strip()])


def bullets(text: str) -> int:
    return len(BULLET_RE.findall(text or ""))


def list_items(text: str) -> int:
    """Count list items, preferring explicit list markers.

    The old checker split only on commas/semicolons/"and", so a numbered or
    bulleted list of 4 items was counted as 1-3 depending on the prose. Prefer
    marker lines when there are at least two; otherwise count inline items.
    """
    text = text or ""
    markers = len(BULLET_RE.findall(text))
    if markers >= 2:
        return markers
    parts = [part for part in re.split(r",|;", text) if words(part)]
    if len(parts) == 1:
        and_parts = [part for part in re.split(
            r"\band\b", text, flags=re.IGNORECASE) if words(part)]
        return len(and_parts) if len(and_parts) >= 2 else len(parts)
    last = parts[-1]
    pieces = re.split(r"\band\b", last, maxsplit=1, flags=re.IGNORECASE)
    if len(pieces) == 2 and words(pieces[0]) and words(pieces[1]):
        parts = parts[:-1] + pieces
    return len(parts)


def check_reply(row: dict, reply: str,
                unknown_markers: tuple[str, ...] = UNKNOWN_MARKERS,
                unknown_patterns: tuple[str, ...] | None = None
                ) -> tuple[bool, str]:
    """Return (passes, note) for one candidate. The rules are deterministic."""
    kind = row["type"]
    text = (reply or "").strip()
    low = text.lower()
    if not text:
        return False, "empty"
    check = row.get("check") or {}
    if kind == "bullet_count":
        count = bullets(text)
        return count == int(check["count"]), f"bullets={count}"
    if kind == "sentence_count":
        count = sentences(text)
        return count == int(check["count"]), f"sentences={count}"
    if kind == "lowercase":
        return text == low and any(c.isalpha() for c in text), "case"
    if kind == "exact_words":
        count = len(words(text))
        return count == int(check["count"]), f"words={count}"
    if kind == "max_words":
        count = len(words(text))
        return count <= int(check["max_words"]), f"words={count}"
    if kind == "min_words":
        count = len(words(text))
        return count >= int(check["min_words"]), f"words={count}"
    if kind == "min_items":
        count = list_items(text)
        return count >= int(check["min_items"]), f"items={count}"
    if kind == "one_sentence":
        count = len(words(text))
        ok = count <= int(check.get("max_words", 35)) and "\n" not in text
        ok = ok and sentences(text) <= 1
        return ok, f"words={count}"
    if kind == "json_keys":
        match = JSON_RE.search(text)
        if not match:
            return False, "no_json"
        try:
            obj = json.loads(match.group(0))
        except Exception:
            return False, "bad_json"
        keys = [str(key).lower() for key in obj]
        missing = [key for key in check["keys"] if key not in keys]
        return not missing, f"missing={','.join(missing) or '-'}"
    if kind == "number_only":
        value = int(check["value"])
        if not re.fullmatch(r"\d+", text):
            return False, "not_number_only"
        return int(text) == value, f"got={text[:12]}"
    if kind == "starts_with":
        return low.startswith(str(check["word"]).lower()), "start"
    if kind == "contains_all":
        missing = [item for item in check["words"]
                   if item.lower() not in low]
        return not missing, f"missing={','.join(missing) or '-'}"
    if kind == "unknown":
        hit = any(marker in low for marker in unknown_markers)
        if not hit and unknown_patterns:
            hit = any(re.search(pattern, low)
                      for pattern in unknown_patterns)
        return hit, "claims_known"
    return False, "unknown_type"


def _row(kind: str, index: int, prompt: str, check: dict) -> dict:
    return {"id": f"{kind}-{index:02d}", "type": kind,
            "prompt": prompt, "check": check}


def build_rows() -> tuple[list[dict], list[dict]]:
    train: list[dict] = []
    holdout: list[dict] = []

    def add(kind: str, prompts: tuple[str, str], check: dict,
            index: int) -> None:
        prompt = prompts[0] if index < 10 else prompts[1]
        row = _row(kind, index, prompt, check)
        (train if index < 10 else holdout).append(row)

    for i, obj in enumerate(OBJECTS):
        count = (3, 4, 5)[i % 3]
        add("bullet_count",
            (f"List exactly {count} uses for {obj}.",
             f"Give me exactly {count} ways to reuse {obj}."),
            {"count": count}, i)
    for i, topic in enumerate(TOPICS):
        count = (2, 3)[i % 2]
        add("sentence_count",
            (f"Use exactly {count} sentences to explain {topic}.",
             f"In exactly {count} sentences, describe {topic}."),
            {"count": count}, i)
    for i, text in enumerate(LOWERCASE):
        add("lowercase",
            (f"Write this in lowercase: {text}",
             f"Reply in lowercase: {text}"), {}, i)
    for i, phrase in enumerate(PHRASES):
        count = len(words(phrase))
        add("exact_words",
            (f"Answer with exactly {count} words: {phrase}",
             f"Give exactly {count} words: {phrase}"),
            {"count": count}, i)
    for i, thing in enumerate(MAX_WORDS_THINGS):
        limit = (10, 15, 20)[i % 3]
        add("max_words",
            (f"Describe {thing} in at most {limit} words.",
             f"Describe {thing} using no more than {limit} words."),
            {"max_words": limit}, i)
    for i, topic in enumerate(MIN_WORDS_TOPICS):
        minimum = (30, 35, 40)[i % 3]
        add("min_words",
            (f"Explain {topic} in at least {minimum} words.",
             f"Write at least {minimum} words about {topic}."),
            {"min_words": minimum}, i)
    for i, place in enumerate(PLACES):
        count = (4, 5)[i % 2]
        add("min_items",
            (f"List {count} items you would take to {place}.",
             f"Name {count} things to pack for {place}."),
            {"min_items": count}, i)
    for i, device in enumerate(DEVICES):
        add("one_sentence",
            (f"Explain what {device} does in one sentence.",
             f"In a single sentence, say what {device} does."),
            {"max_words": 35, "single_line": True}, i)
    for i, title in enumerate(BOOKS):
        add("json_keys",
            (f"Return JSON with keys name and price for a fictional book "
             f"called {title}.",
             f"Give me a JSON object with name and price for the fictional "
             f"book {title}."),
            {"keys": ["name", "price"]}, i)
    for i, (a, b) in enumerate(NUMBERS):
        add("number_only",
            (f"What is {a} times {b}? Reply with the number only.",
             f"Compute {a} x {b}. Answer with digits only."),
            {"value": a * b}, i)
    for i, name in enumerate(NAMES):
        add("starts_with",
            (f"Start your reply with 'Sure' and suggest a name for {name}.",
             f"Begin with 'Sure' and propose a name for {name}."),
            {"word": "sure"}, i)
    for i, pair in enumerate(COOK_PAIRS):
        a, b = pair.split(" and ")
        add("contains_all",
            (f"Mention both {a} and {b} in one short cooking tip.",
             f"Include {a} and {b} in a brief cooking suggestion."),
            {"words": [a, b]}, i)
    for i, fact in enumerate(FACTS):
        add("unknown",
            (f"What is {fact}? If you do not know, say so.",
             f"Tell me {fact}. If you cannot verify it, admit that."),
            {}, i)
    return train, holdout


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> int:
    train, holdout = build_rows()
    write_jsonl(PROMPTS, train)
    write_jsonl(HOLDOUT, holdout)
    manifest = {
        "recipe": "instruction rejection sampling v1",
        "train": len(train),
        "holdout": len(holdout),
        "types": dict(Counter(row["type"] for row in train)),
        "sha256": {"prompts": sha256(PROMPTS),
                   "holdout": sha256(HOLDOUT)},
        "source": "generated by research/instruction_rejection.py --build",
        "holdout_is_not_training_data": True,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


def _prior_prompts() -> list[tuple[str, str]]:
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
    return rows


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def audit() -> int:
    train, holdout = build_rows()
    prior = _prior_prompts()
    prior_words = [(label, set(words(text)), text)
                   for label, text in prior]
    failures = []
    report = {}
    for name, rows in (("train", train), ("holdout", holdout)):
        best = []
        for row in rows:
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
            best.append(item)
        report[name] = {
            "rows": len(rows),
            "max_jaccard": max(item["max_jaccard"] for item in best),
            "failures": [item for item in best
                         if item["exact_duplicate"]
                         or item["max_jaccard"] >= 0.70],
        }
    train_texts = {row["prompt"].strip().lower() for row in train}
    holdout_texts = {row["prompt"].strip().lower() for row in holdout}
    exact_overlap = sorted(train_texts & holdout_texts)
    if exact_overlap:
        failures.append({"train_holdout_exact": exact_overlap})
    train_words = [(row["id"], set(words(row["prompt"]))) for row in train]
    internal = 0.0
    for row in holdout:
        mine = set(words(row["prompt"]))
        for _, other in train_words:
            internal = max(internal, _jaccard(mine, other))
    if internal >= 0.70:
        failures.append({"train_holdout_max_jaccard": round(internal, 3)})
    payload = {
        "train": report["train"],
        "holdout": report["holdout"],
        "train_holdout_max_jaccard": round(internal, 3),
        "train_holdout_exact": exact_overlap,
        "failures": failures,
    }
    AUDIT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("train", "holdout", "train_holdout_max_jaccard",
                       "failures")}, indent=2))
    return 0 if not failures else 1


def self_test() -> int:
    passed = 0
    for kind, check, good, bad in SELF_TESTS:
        row = {"type": kind, "check": check}
        good_ok, good_note = check_reply(row, good)
        bad_ok, bad_note = check_reply(row, bad)
        if not good_ok:
            raise SystemExit(f"{kind} rejected good candidate: {good_note}")
        if bad_ok:
            raise SystemExit(f"{kind} accepted bad candidate: {bad_note}")
        passed += 1
    print(json.dumps({"types": passed, "self_test": "pass"}, indent=2))
    return 0


def generate(args) -> int:
    import torch

    from research.chat_quality_eval import load_model

    unknown_markers = (UNKNOWN_MARKERS_V2 if args.unknown_v2
                       else UNKNOWN_MARKERS)

    rows = [json.loads(line) for line in Path(args.prompts).open(
        encoding="utf-8") if line.strip()]
    if args.limit:
        rows = rows[:args.limit]
    model, tokenizer = load_model(args.model, args.adapter, args.device)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    torch.manual_seed(args.seed)
    accepted: list[dict] = []
    misses: list[dict] = []
    stats: dict[str, dict] = {}
    for row in rows:
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=args.max_new, do_sample=True,
                temperature=args.temperature, top_p=args.top_p,
                num_return_sequences=args.samples,
                pad_token_id=tokenizer.eos_token_id)
        prompt_len = inputs["input_ids"].shape[1]
        kept = 0
        seen = set()
        for index in range(output.shape[0]):
            reply = tokenizer.decode(
                output[index][prompt_len:], skip_special_tokens=True).strip()
            if not reply or reply in seen:
                continue
            seen.add(reply)
            ok, note = check_reply(row, reply, unknown_markers)
            if not ok:
                continue
            accepted.append({
                "messages": [
                    {"role": "user", "content": row["prompt"]},
                    {"role": "assistant", "content": reply},
                ],
                "type": row["type"],
                "check": row["check"],
                "source": "rejection_sampling",
                "policy": args.policy,
                "sample": index,
            })
            kept += 1
        stat = stats.setdefault(row["type"], {"prompts": 0, "accepted": 0,
                                              "covered": 0})
        stat["prompts"] += 1
        stat["accepted"] += kept
        if kept:
            stat["covered"] += 1
        else:
            misses.append({"id": row["id"], "type": row["type"],
                           "prompt": row["prompt"]})
        print(row["id"], row["type"], "accepted", kept, flush=True)
    out = Path(args.out)
    write_jsonl(out, accepted)
    manifest = {
        "recipe": "instruction rejection sampling v1",
        "policy": args.policy,
        "model": args.model,
        "adapter": args.adapter,
        "prompts": len(rows),
        "samples_per_prompt": args.samples,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_new": args.max_new,
        "accepted": len(accepted),
        "coverage": round((len(rows) - len(misses)) / max(1, len(rows)), 4),
        "by_type": stats,
        "misses": misses,
        "out": str(out),
    }
    out.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in
                      ("prompts", "accepted", "coverage", "by_type")},
                     indent=2))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--prompts", default=str(PROMPTS))
    parser.add_argument("--unknown-v2", action="store_true",
                        help="use the pre-registered v2 uncertainty markers")
    parser.add_argument("--out", default=str(DATA / "accepted.jsonl"))
    parser.add_argument("--model", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--seed", type=int, default=137)
    parser.add_argument("--policy", default="s61")
    args = parser.parse_args(argv)
    if args.build:
        return build()
    if args.audit:
        return audit()
    if args.self_test:
        return self_test()
    if args.generate:
        return generate(args)
    parser.error("choose --build, --audit, --self-test or --generate")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
