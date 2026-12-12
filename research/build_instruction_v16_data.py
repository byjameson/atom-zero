"""Build the v16 hard-format specialist mix.

The v16 branch targets three format-fragile families with 400 rows each:
min_words, number_only and starts_with. Every answer is built by a
deterministic rule and must pass research.instruction_rejection.check_reply
before it can enter the mix. Prompts are skipped when they were seen already,
equal any prior mix/holdout prompt, or reach the 0.65 build-time Jaccard
target against the v1-v14 mixes and holdouts 15-42. The 0.70 Jaccard rule is
the hard audit limit; the builder aims lower so the audit reports max < 0.65.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.build_instruction_v13_data import (  # noqa: E402
    Reference, normalize, word_set)
from research.instruction_rejection import (  # noqa: E402
    check_reply, words as count_words)

DATA = ROOT / "data" / "instruction_rejection_v16"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
SEED = 160016
PER_FAMILY = 400
FAMILIES = ("min_words", "number_only", "starts_with")
JACCARD_LIMIT = 0.70
BUILD_JACCARD_LIMIT = 0.65
SOURCE = "v16_hard"

# ---------------------------------------------------------------------------
# Reference prompts: every available v1-v14 mix plus holdouts 15-41.
# ---------------------------------------------------------------------------


def _prompt_from_row(row: dict) -> str:
    prompt = row.get("prompt") or row.get("instruction") or ""
    if prompt:
        return str(prompt)
    for message in row.get("messages", []):
        if message.get("role") == "user":
            return str(message.get("content") or "")
    return ""


def _jsonl_prompts(path: Path, label: str):
    for lineno, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        prompt = _prompt_from_row(row)
        if prompt:
            yield str(row.get("id") or f"{label}:{lineno:04d}"), prompt


def reference_sources() -> list[tuple[str, Path]]:
    sources: list[tuple[str, Path]] = []
    for version in range(1, 15):
        path = (ROOT / "data" / f"instruction_rejection_v{version}"
                / "train_mix.jsonl")
        if path.exists():
            sources.append((f"v{version}_train_mix", path))
    for number in range(15, 43):
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"missing holdout{number}")
        sources.append((f"h{number}", path))
    if len(sources) - len(range(15, 43)) < 12:
        raise RuntimeError("expected at least 12 prior mixes")
    return sources


def load_reference_prompts() -> list[Reference]:
    """Prior mixes and holdouts used by the 0.70 max-Jaccard audit."""
    refs: list[Reference] = []
    seen: set[str] = set()
    for label, path in reference_sources():
        for ref_id, prompt in _jsonl_prompts(path, label):
            norm = normalize(prompt)
            if not norm or norm in seen:
                continue
            seen.add(norm)
            tokens = word_set(prompt)
            refs.append(Reference(label, ref_id, prompt, tokens, len(tokens)))
    return refs


class ReferenceIndex:
    """Length-bucketed max-Jaccard lookup used by build and audit."""

    def __init__(self, refs: list[Reference]):
        self.refs = sorted(refs, key=lambda ref: (ref.size, ref.label, ref.id))
        self.sizes = [ref.size for ref in self.refs]

    def best(self, prompt: str):
        tokens = word_set(prompt)
        size = len(tokens)
        if not size:
            return 0.0, None
        # Same conservative window as v13: 0.60 <= ref_size / prompt_size
        # <= 1.60. A 0.70 Jaccard cannot fall outside this window.
        low = bisect.bisect_left(self.sizes, (size * 6 + 9) // 10)
        high = bisect.bisect_right(self.sizes, (size * 16) // 10)
        best_score = 0.0
        best_ref = None
        for ref in self.refs[low:high]:
            shared = len(tokens & ref.tokens)
            if not shared:
                continue
            score = shared / (size + ref.size - shared)
            if score > best_score:
                best_score = score
                best_ref = ref
        return best_score, best_ref


# ---------------------------------------------------------------------------
# min_words pools: 26 objects x 20 modifiers = 520 unique topics.
# ---------------------------------------------------------------------------

MIN_WORDS_OBJECTS = (
    "a balcony herb garden", "a weekly meal plan", "a small woodworking project",
    "a pantry shelf", "a bicycle chain", "a winter coat", "a seed collection",
    "a houseplant", "a morning walk", "a family recipe", "a desk drawer",
    "a reading list", "a rainy-day budget", "a compost bin", "a kitchen knife",
    "a travel bag", "a bookshelf", "a tea shelf", "a garden shed",
    "a photo album", "a first-aid kit", "a laundry routine", "a study schedule",
    "a bird feeder", "a car emergency kit", "a toolbox",
)
MIN_WORDS_MODIFIERS = (
    "for beginners", "on a small budget", "in a busy week", "during winter",
    "in a small space", "with limited time", "for a family", "at home",
    "without special tools", "for a calmer routine", "with a simple checklist",
    "over a month", "in the evening", "on weekends", "for a shared space",
    "with a clear plan", "for a first attempt", "after a long break",
    "step by step", "with steady practice",
)
MIN_WORDS_TOPICS = tuple(
    f"{obj} {modifier}"
    for obj in MIN_WORDS_OBJECTS for modifier in MIN_WORDS_MODIFIERS
)
assert len(MIN_WORDS_TOPICS) == 520
assert len(set(MIN_WORDS_TOPICS)) == 520

MIN_WORDS_LIMITS = tuple(30 + (index * 13) % 31 for index in range(31))
assert sorted(MIN_WORDS_LIMITS) == list(range(30, 61))

MIN_WORDS_OPENERS = (
    "A steady approach to {topic} begins with one small, repeatable step.",
    "When it comes to {topic}, patience and a simple routine go a long way.",
    "The best way to handle {topic} is to start modestly and stay consistent.",
    "Good results with {topic} come from ordinary habits rather than "
    "elaborate plans.",
    "Anyone can make progress with {topic} by focusing on one detail at a time.",
    "It helps to think of {topic} as a practice rather than a single task.",
    "A calm, practical plan makes {topic} easier than most people expect.",
    "The first rule of {topic} is to keep the early steps small and clear.",
)

MIN_WORDS_DETAILS = (
    "Choose a time that fits your normal routine.",
    "Keep the tools you need within easy reach.",
    "Write down what worked and what did not.",
    "Give yourself room to adjust the plan later.",
    "Ask for advice when a step feels unclear.",
    "Stop before frustration makes the task feel heavy.",
    "A short session done regularly beats one long burst.",
    "Small improvements add up faster than a complete overhaul.",
    "Leave a little margin for delays and mistakes.",
    "Review the results after a week or two.",
    "Keep the first version simple and useful.",
    "Notice the details that make the work easier.",
    "Share the outcome with someone you trust.",
    "Celebrate the small wins along the way.",
    "Avoid comparing your pace with anyone else's.",
    "Return to the task when your attention is fresh.",
    "Use what you already have before buying more.",
    "Make the next step obvious and easy to begin.",
    "Set aside a few minutes for tidying up.",
    "Let the routine grow at a comfortable speed.",
)

MIN_WORDS_TEMPLATES = (
    "Write at least {n} words about {topic}.",
    "Give me at least {n} words on {topic}.",
    "Cover {topic} in at least {n} words.",
    "Explain {topic} in at least {n} words.",
    "Describe {topic} in at least {n} words.",
    "Talk about {topic} for at least {n} words.",
    "Spend at least {n} words discussing {topic}.",
    "Use at least {n} words to explain {topic}.",
    "Write {n} words or longer about {topic}.",
    "A piece on {topic} that runs {n} words or longer, please.",
    "Give me {n} words or longer on {topic}.",
    "I need {n} words or more about {topic}.",
    "Your answer on {topic} needs {n} words or more.",
    "Provide {n} words or more discussing {topic}.",
    "Write a {n}-word or longer paragraph about {topic}.",
    "Compose a {n}-word or longer note on {topic}.",
    "Draft a {n}-word or longer response about {topic}.",
    "Use no fewer than {n} words to describe {topic}.",
    "Discuss {topic} in no fewer than {n} words.",
    "Write no fewer than {n} words on {topic}.",
    "Explain {topic} using no fewer than {n} words.",
    "At minimum, write {n} words about {topic}.",
    "At least {n} words, please, on the subject of {topic}.",
    "Give {topic} at least {n} words of careful treatment.",
    "Offer a take on {topic} that lasts at least {n} words.",
    "Please write {n} words or longer about {topic}.",
    "A response of at least {n} words should cover {topic}.",
    "Tell me about {topic} in {n} words or more.",
    "Keep going for at least {n} words when you describe {topic}.",
    "Expand on {topic} for no fewer than {n} words.",
    "Make your explanation of {topic} at least {n} words long.",
    "I want no fewer than {n} words about {topic}.",
)
assert len(MIN_WORDS_TEMPLATES) == 32
assert len(set(MIN_WORDS_TEMPLATES)) == 32

# ---------------------------------------------------------------------------
# number_only pools: four arithmetic shapes and 36 prompt frames.
# ---------------------------------------------------------------------------

NUMBER_OPS = ("mul3x1", "add3+2", "sub3-2", "mul2x2")

NUMBER_FRAMES = {
    "mul3x1": (
        "Compute {a} x {b}. Reply with only the integer.",
        "What is {a} times {b}? Give a bare integer.",
        "Work out {a} x {b}. Return nothing but the integer.",
        "For a stock tally, calculate {a} x {b}; digits only.",
        "Multiply {a} by {b}. Answer with the integer by itself.",
        "A parts order lists {a} units at {b} each; give the total as a "
        "bare integer.",
        "What does {a} times {b} come to? Reply with only the integer.",
        "Find the product of {a} and {b}. Use digits only.",
        "Calculate {a} x {b} for the invoice. Nothing but the integer.",
        "The count is {a} groups of {b}; return the total as an integer by "
        "itself.",
        "{a} multiplied by {b} equals what? Give a bare integer.",
        "Solve {a} x {b}. Your answer should be nothing but the integer.",
        "At the workshop, {a} trays hold {b} parts each. Total them and "
        "reply with only the integer.",
        "How much is {a} times {b}? Digits only, no words.",
        "Enter the product of {a} and {b} as a bare integer.",
        "A delivery has {a} boxes of {b} tiles. What is the total? Integer "
        "by itself.",
    ),
    "add3+2": (
        "Compute {a} + {b}. Reply with only the integer.",
        "What is {a} plus {b}? Give a bare integer.",
        "Add {a} and {b}. Return nothing but the integer.",
        "For a shelf count, calculate {a} + {b}; digits only.",
        "A tally shows {a} plus {b}; answer with the integer by itself.",
        "Find the sum of {a} and {b}. Use digits only.",
        "Calculate {a} + {b} for the ledger. Nothing but the integer.",
        "How much is {a} plus {b}? Digits only, no words.",
        "Enter the sum of {a} and {b} as a bare integer.",
        "The inventory has {a} items plus {b} more. Give the total as an "
        "integer by itself.",
    ),
    "sub3-2": (
        "Compute {a} - {b}. Reply with only the integer.",
        "What is {a} minus {b}? Give a bare integer.",
        "Subtract {b} from {a}. Return nothing but the integer.",
        "For a stock count, calculate {a} - {b}; digits only.",
        "A ledger shows {a} minus {b}; answer with the integer by itself.",
        "Find the difference between {a} and {b}. Use digits only.",
        "Calculate {a} - {b} for the invoice. Nothing but the integer.",
        "How much is {a} minus {b}? Digits only, no words.",
        "Take {b} away from {a} and enter the result as a bare integer.",
        "The shelf held {a} units and {b} were sold. Give the remainder as "
        "an integer by itself.",
    ),
    "mul2x2": (
        "Compute {a} x {b}. Reply with only the integer.",
        "What is {a} times {b}? Give a bare integer.",
        "Work out {a} x {b}. Return nothing but the integer.",
        "For a seating plan, calculate {a} x {b}; digits only.",
        "Multiply {a} by {b}. Answer with the integer by itself.",
        "A grid has {a} rows of {b} seats; give the total as a bare integer.",
        "What does {a} times {b} come to? Reply with only the integer.",
        "Find the product of {a} and {b}. Use digits only.",
        "Calculate {a} x {b} for the order. Nothing but the integer.",
        "The count is {a} groups of {b}; return the total as an integer by "
        "itself.",
    ),
}
for _op, _frames in NUMBER_FRAMES.items():
    assert len(set(_frames)) == len(_frames), _op
    for _frame in _frames:
        assert "{a}" in _frame and "{b}" in _frame, _frame

# ---------------------------------------------------------------------------
# starts_with pools: 30 modifiers x 30 nouns = 900 unique named targets.
# ---------------------------------------------------------------------------

STARTS_WORDS = (
    "sure", "alright", "okay", "certainly", "definitely", "yes", "indeed",
    "agreed", "gladly", "right", "fine", "noted", "absolutely", "of course",
    "first", "begin",
)
assert len(STARTS_WORDS) == 16
assert len(set(STARTS_WORDS)) == 16

STARTS_ADJECTIVES = (
    "alder", "amber", "birch", "cedar", "clover", "coral", "delta", "dune",
    "ember", "flint", "frost", "granite", "hazel", "indigo", "juniper",
    "kelp", "linen", "marble", "nickel", "olive", "pebble", "quartz",
    "rowan", "sable", "tidal", "umber", "velvet", "willow", "yarrow",
    "zephyr",
)
STARTS_NOUNS = (
    "chandlery", "lodge", "pavilion", "infirmary", "conservatory",
    "menagerie", "armory", "refinery", "nursery", "tavern", "granary",
    "clocktower", "gatehouse", "teahouse", "bookshop", "pottery", "weavery",
    "smithery", "ranger station", "signal post", "ferry landing",
    "market stall", "repair shed", "seed library", "tool co-op", "boathouse",
    "observatory", "guildhall", "mill house", "press room",
)
STARTS_TARGETS = tuple(
    f"{'an' if adjective[0] in 'aeiou' else 'a'} {adjective} {noun}"
    for adjective in STARTS_ADJECTIVES for noun in STARTS_NOUNS
)
assert len(STARTS_TARGETS) == 900
assert len(set(STARTS_TARGETS)) == 900

STARTS_TEMPLATES = (
    "For your next reply, lead with '{word}' and then name {target}.",
    "Lead with '{word}', and afterward give {target} a name.",
    "I want you to lead with '{word}' before naming {target}.",
    "'{word}' must come first; after that, name {target}.",
    "In your answer, '{word}' must come first, followed by a name for "
    "{target}.",
    "The first word should be '{word}'; then name {target}.",
    "Your first word should be '{word}', and {target} needs a name.",
    "Open with '{word}' and suggest a name for {target}.",
    "Open your reply with '{word}', then name {target}.",
    "Please open with '{word}' before you name {target}.",
    "Begin with '{word}', then offer a name for {target}.",
    "Begin your answer with '{word}' and name {target}.",
    "Say '{word}' first, then propose a name for {target}.",
    "Say '{word}' as the first thing, then name {target}.",
    "Start with '{word}' and follow it with a name for {target}.",
    "Start your reply with '{word}', then name {target}.",
    "Use '{word}' as the opening word, then name {target}.",
    "Make '{word}' the opening word and then name {target}.",
    "Put '{word}' at the very start, then name {target}.",
    "Your reply must start with '{word}'; afterward, name {target}.",
    "The reply needs to start with '{word}' before naming {target}.",
    "First word '{word}', then a name for {target}.",
    "Let the first word be '{word}', and then name {target}.",
    "Kick off with '{word}' and then name {target}.",
    "Kick things off with '{word}', followed by a name for {target}.",
    "Answer with '{word}' at the front, then name {target}.",
    "I need '{word}' as the first word, plus a name for {target}.",
    "Begin the reply with '{word}', and then name {target}.",
    "Start off with '{word}' before proposing a name for {target}.",
    "Say '{word}' at the very beginning, then name {target}.",
    "The opening word must be '{word}'; next, name {target}.",
    "Use '{word}' to start, then name {target}.",
)
assert len(STARTS_TEMPLATES) == 32
assert len(set(STARTS_TEMPLATES)) == 32

STARTS_ANSWER_FRAMES = (
    "{word}, {title} sounds like a fitting name.",
    "{word}, I would call it {title}.",
    "{word}, {title} has a pleasant ring to it.",
    "{word}, how about {title}?",
    "{word}, {title} seems like a strong choice.",
    "{word}, let us go with {title}.",
    "{word}, {title} would work well here.",
    "{word}, I suggest {title} for this one.",
    "{word}, the name {title} comes to mind.",
    "{word}, {title} feels right to me.",
    "{word}, we could name it {title}.",
    "{word}, {title} is my suggestion.",
)


# ---------------------------------------------------------------------------
# Rendering helpers.
# ---------------------------------------------------------------------------


def min_words_answer(topic: str, limit: int, index: int) -> str:
    sentences = [MIN_WORDS_OPENERS[index % len(MIN_WORDS_OPENERS)].format(
        topic=topic)]
    cursor = (index * 7) % len(MIN_WORDS_DETAILS)
    # Target 41 so hyphenated topics still reach 40 on a plain whitespace
    # split, while the regex-based checker sees at least 41 words.
    target = max(limit, 41)
    while len(count_words(" ".join(sentences))) < target:
        sentences.append(MIN_WORDS_DETAILS[cursor % len(MIN_WORDS_DETAILS)])
        cursor += 1
    answer = " ".join(sentences)
    count = len(count_words(answer))
    whitespace_count = len(answer.split())
    if count < limit or count < 40 or count > 75:
        raise AssertionError(
            f"min_words answer count {count} not in "
            f"[{max(limit, 40)}, 75] for {topic!r}")
    if whitespace_count < 40 or whitespace_count > 75:
        raise AssertionError(
            f"min_words whitespace count {whitespace_count} not in "
            f"[40, 75] for {topic!r}")
    return answer


def starts_title(target: str) -> str:
    bare = target[3:] if target.startswith("an ") else target[2:]
    return "the " + " ".join(part.capitalize() for part in bare.split())


def starts_answer(word: str, title: str, index: int) -> str:
    if word == "begin":
        return f"Begin with {title}, a name that suits the setting."
    if word == "first":
        return f"First, {title} comes to mind as a fitting name."
    frame = STARTS_ANSWER_FRAMES[index % len(STARTS_ANSWER_FRAMES)]
    return frame.format(word=word.capitalize(), title=title)


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _row(family: str, prompt: str, answer: str, check: dict) -> dict:
    return {
        "messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ],
        "type": family,
        "check": check,
        "source": SOURCE,
    }


# ---------------------------------------------------------------------------
# Family builders.
# ---------------------------------------------------------------------------


def build_min_words(topics: list[str], refs: ReferenceIndex,
                    forbidden: set[str], seen: set[str]
                    ) -> tuple[list[dict], dict]:
    selected: list[dict] = []
    scores: list[float] = []
    used_templates: Counter[int] = Counter()
    skipped_exact = 0
    skipped_similar = 0
    used_topics: list[str] = []
    for topic in topics:
        if len(selected) >= PER_FAMILY:
            break
        index = len(selected)
        limit = MIN_WORDS_LIMITS[index % len(MIN_WORDS_LIMITS)]
        start = index % len(MIN_WORDS_TEMPLATES)
        for offset in range(len(MIN_WORDS_TEMPLATES)):
            template_index = (start + offset) % len(MIN_WORDS_TEMPLATES)
            prompt = MIN_WORDS_TEMPLATES[template_index].format(
                n=limit, topic=topic)
            norm = normalize(prompt)
            if norm in forbidden or norm in seen:
                skipped_exact += 1
                continue
            score, _ = refs.best(prompt)
            if score >= BUILD_JACCARD_LIMIT:
                skipped_similar += 1
                continue
            answer = min_words_answer(topic, limit, index)
            ok, note = check_reply(
                {"type": "min_words", "check": {"min_words": limit}},
                answer, unknown_patterns=None)
            if not ok:
                raise AssertionError(
                    f"min_words answer failed {note}: {prompt!r} -> "
                    f"{answer!r}")
            seen.add(norm)
            selected.append(_row(
                "min_words", prompt, answer, {"min_words": limit}))
            used_topics.append(topic)
            used_templates[template_index] += 1
            scores.append(score)
            break
    if len(selected) != PER_FAMILY:
        raise RuntimeError(
            f"min_words: only {len(selected)} valid rows after "
            f"{len(topics)} topics (exact skips {skipped_exact}, "
            f"similar skips {skipped_similar})")
    if len(set(used_topics)) != PER_FAMILY:
        raise RuntimeError("min_words: topic reuse in selected rows")
    answers = [row["messages"][1]["content"] for row in selected]
    if len(set(answers)) != PER_FAMILY:
        raise RuntimeError(
            f"min_words: only {len(set(answers))} unique answers")
    if len(used_templates) < 24:
        raise RuntimeError(
            f"min_words: only {len(used_templates)} templates survived")
    print(f"min_words: topics={len(set(used_topics))} "
          f"answers={len(set(answers))} selected={len(selected)} "
          f"templates={len(used_templates)} exact_skips={skipped_exact} "
          f"similar_skips={skipped_similar}", flush=True)
    return selected, {
        "unique_topics": len(set(used_topics)),
        "templates_used": len(used_templates),
        "exact_skips": skipped_exact,
        "similar_skips": skipped_similar,
        "max_jaccard": max(scores),
    }


def _draw_operands(op: str, rng: random.Random) -> tuple[int, int]:
    if op == "mul3x1":
        return rng.randint(102, 998), rng.randint(2, 9)
    if op == "add3+2":
        return rng.randint(120, 989), rng.randint(12, 98)
    if op == "sub3-2":
        return rng.randint(200, 999), rng.randint(12, 98)
    if op == "mul2x2":
        return rng.randint(12, 98), rng.randint(12, 98)
    raise ValueError(op)


def _value(op: str, a: int, b: int) -> int:
    if op.startswith("mul"):
        return a * b
    if op == "add3+2":
        return a + b
    return a - b


def build_number_only(refs: ReferenceIndex, forbidden: set[str],
                      seen: set[str]) -> tuple[list[dict], dict]:
    selected: list[dict] = []
    scores: list[float] = []
    used_frames: Counter[tuple[str, int]] = Counter()
    used_values: set[int] = set()
    skipped_exact = 0
    skipped_similar = 0
    for index in range(PER_FAMILY):
        op = NUMBER_OPS[index % len(NUMBER_OPS)]
        frames = NUMBER_FRAMES[op]
        found = False
        for attempt in range(400):
            frame_index = (index // len(NUMBER_OPS) + attempt) % len(frames)
            rng = random.Random(SEED + 1009 * index + 7919 * attempt)
            a, b = _draw_operands(op, rng)
            value = _value(op, a, b)
            if value in used_values:
                continue
            prompt = frames[frame_index].format(a=a, b=b)
            norm = normalize(prompt)
            if norm in forbidden or norm in seen:
                skipped_exact += 1
                continue
            score, _ = refs.best(prompt)
            if score >= BUILD_JACCARD_LIMIT:
                skipped_similar += 1
                continue
            answer = str(value)
            ok, note = check_reply(
                {"type": "number_only", "check": {"value": value}},
                answer, unknown_patterns=None)
            if not ok:
                raise AssertionError(
                    f"number_only answer failed {note}: {prompt!r} -> "
                    f"{answer!r}")
            seen.add(norm)
            used_values.add(value)
            selected.append(_row(
                "number_only", prompt, answer, {"value": value}))
            used_frames[(op, frame_index)] += 1
            scores.append(score)
            found = True
            break
        if not found:
            raise RuntimeError(f"number_only: no candidate for index {index}")
    if len(selected) != PER_FAMILY:
        raise RuntimeError(f"number_only: {len(selected)} rows")
    answers = [row["messages"][1]["content"] for row in selected]
    if len(set(answers)) != PER_FAMILY:
        raise RuntimeError(
            f"number_only: only {len(set(answers))} unique answers")
    if len(used_frames) < 20:
        raise RuntimeError(
            f"number_only: only {len(used_frames)} frames survived")
    print(f"number_only: values={len(used_values)} "
          f"answers={len(set(answers))} selected={len(selected)} "
          f"frames={len(used_frames)} exact_skips={skipped_exact} "
          f"similar_skips={skipped_similar}", flush=True)
    return selected, {
        "unique_values": len(used_values),
        "frames_used": len(used_frames),
        "exact_skips": skipped_exact,
        "similar_skips": skipped_similar,
        "max_jaccard": max(scores),
    }


def build_starts_with(targets: list[str], refs: ReferenceIndex,
                      forbidden: set[str], seen: set[str]
                      ) -> tuple[list[dict], dict]:
    selected: list[dict] = []
    scores: list[float] = []
    used_templates: Counter[int] = Counter()
    used_targets: list[str] = []
    skipped_exact = 0
    skipped_similar = 0
    for target in targets:
        if len(selected) >= PER_FAMILY:
            break
        index = len(selected)
        word = STARTS_WORDS[index % len(STARTS_WORDS)]
        start = index % len(STARTS_TEMPLATES)
        for offset in range(len(STARTS_TEMPLATES)):
            template_index = (start + offset) % len(STARTS_TEMPLATES)
            prompt = STARTS_TEMPLATES[template_index].format(
                word=word, target=target)
            norm = normalize(prompt)
            if norm in forbidden or norm in seen:
                skipped_exact += 1
                continue
            score, _ = refs.best(prompt)
            if score >= BUILD_JACCARD_LIMIT:
                skipped_similar += 1
                continue
            answer = starts_answer(word, starts_title(target), index)
            ok, note = check_reply(
                {"type": "starts_with", "check": {"word": word}},
                answer, unknown_patterns=None)
            if not ok:
                raise AssertionError(
                    f"starts_with answer failed {note}: {prompt!r} -> "
                    f"{answer!r}")
            seen.add(norm)
            selected.append(_row(
                "starts_with", prompt, answer, {"word": word}))
            used_targets.append(target)
            used_templates[template_index] += 1
            scores.append(score)
            break
    if len(selected) != PER_FAMILY:
        raise RuntimeError(
            f"starts_with: only {len(selected)} valid rows after "
            f"{len(targets)} targets (exact skips {skipped_exact}, "
            f"similar skips {skipped_similar})")
    if len(set(used_targets)) != PER_FAMILY:
        raise RuntimeError("starts_with: target reuse in selected rows")
    answers = [row["messages"][1]["content"] for row in selected]
    if len(set(answers)) != PER_FAMILY:
        raise RuntimeError(
            f"starts_with: only {len(set(answers))} unique answers")
    if len(used_templates) < 24:
        raise RuntimeError(
            f"starts_with: only {len(used_templates)} templates survived")
    print(f"starts_with: targets={len(set(used_targets))} "
          f"answers={len(set(answers))} selected={len(selected)} "
          f"templates={len(used_templates)} exact_skips={skipped_exact} "
          f"similar_skips={skipped_similar}", flush=True)
    return selected, {
        "unique_targets": len(set(used_targets)),
        "templates_used": len(used_templates),
        "exact_skips": skipped_exact,
        "similar_skips": skipped_similar,
        "max_jaccard": max(scores),
    }


def main() -> int:
    refs = load_reference_prompts()
    index = ReferenceIndex(refs)
    forbidden = {normalize(ref.prompt) for ref in refs}
    seen: set[str] = set()
    topics = list(MIN_WORDS_TOPICS)
    targets = list(STARTS_TARGETS)
    random.Random(SEED + 17).shuffle(topics)
    random.Random(SEED + 29).shuffle(targets)

    min_rows, min_stats = build_min_words(
        topics, index, forbidden, seen)
    number_rows, number_stats = build_number_only(
        index, forbidden, seen)
    starts_rows, starts_stats = build_starts_with(
        targets, index, forbidden, seen)

    blocks = {
        "min_words": min_rows,
        "number_only": number_rows,
        "starts_with": starts_rows,
    }
    new_rows = [row for position in range(PER_FAMILY)
                for family in FAMILIES for row in [blocks[family][position]]]
    if len(new_rows) != 1200:
        raise RuntimeError(f"rows {len(new_rows)} != 1200")
    norms = [normalize(row["messages"][0]["content"]) for row in new_rows]
    if len(set(norms)) != 1200:
        raise RuntimeError(f"unique prompts {len(set(norms))} != 1200")
    for family in FAMILIES:
        answers = {row["messages"][1]["content"] for row in blocks[family]}
        if len(answers) < 300:
            raise RuntimeError(
                f"{family}: only {len(answers)} unique answers")

    text = "".join(json.dumps(row, ensure_ascii=False) + "\n"
                   for row in new_rows)
    DATA.mkdir(parents=True, exist_ok=True)
    MIX.write_bytes(text.encode("utf-8"))

    by_family = Counter(row.get("type") for row in new_rows)
    unique_answers = {
        family: len({row["messages"][1]["content"]
                     for row in blocks[family]})
        for family in FAMILIES
    }
    family_max = {
        "min_words": min_stats["max_jaccard"],
        "number_only": number_stats["max_jaccard"],
        "starts_with": starts_stats["max_jaccard"],
    }
    max_jaccard = max(family_max.values())
    if max_jaccard >= BUILD_JACCARD_LIMIT:
        raise RuntimeError(
            f"max accepted Jaccard {max_jaccard} >= {BUILD_JACCARD_LIMIT}")
    answer_lengths = [
        len(count_words(row["messages"][1]["content"]))
        for row in min_rows
    ]
    whitespace_lengths = [
        len(row["messages"][1]["content"].split())
        for row in min_rows
    ]
    reference_labels = [label for label, _ in reference_sources()]
    manifest = {
        "recipe": "instruction v16 hard-format: 400 min_words + 400 "
                  "number_only + 400 starts_with",
        "total": len(new_rows),
        "rows": len(new_rows),
        "by_family": {family: by_family[family] for family in FAMILIES},
        "by_source": dict(sorted(Counter(
            row.get("source") for row in new_rows).items())),
        "unique_prompts": len(set(norms)),
        "unique_answers_by_family": unique_answers,
        "family_stats": {
            "min_words": min_stats,
            "number_only": number_stats,
            "starts_with": starts_stats,
        },
        "min_words_limits": [30, 60],
        "min_words_answer_lengths": [min(answer_lengths),
                                     max(answer_lengths)],
        "min_words_whitespace_lengths": [min(whitespace_lengths),
                                         max(whitespace_lengths)],
        "candidate_pools": {
            "min_words": len(MIN_WORDS_TOPICS),
            "number_only": "unbounded random operand pairs",
            "starts_with": len(STARTS_TARGETS),
        },
        "frames_available": {
            "min_words": len(MIN_WORDS_TEMPLATES),
            "number_only": sum(len(frames)
                               for frames in NUMBER_FRAMES.values()),
            "starts_with": len(STARTS_TEMPLATES),
        },
        "rng_seed": SEED,
        "jaccard_limit": JACCARD_LIMIT,
        "build_jaccard_limit": BUILD_JACCARD_LIMIT,
        "max_jaccard": round(max_jaccard, 6),
        "family_max_jaccard": {
            family: round(score, 6)
            for family, score in family_max.items()
        },
        "jaccard_failures": 0,
        "references": {
            "prompts": len(refs),
            "sources": reference_labels,
            "mix_count": sum(1 for label in reference_labels
                             if label.startswith("v")),
            "holdout_count": sum(1 for label in reference_labels
                                 if label.startswith("h")),
        },
        "builder": str(Path(__file__).relative_to(ROOT)).replace("\\", "/"),
        "builder_sha256": sha256_lf(Path(__file__)),
        "sha256": sha256_lf(MIX),
        "deterministic": True,
        "new_row_order": "family-interleaved: min_words, number_only, "
                         "starts_with",
        "line_endings": "LF",
    }
    MANIFEST.write_bytes(
        (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        .encode("utf-8"))
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
