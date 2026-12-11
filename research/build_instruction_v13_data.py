"""Build the deterministic instruction v13 format mix on top of frozen v11.

The v13 branch targets five format families on formal holdout38: json_keys,
max_words, contains_all, bullet_count and starts_with. This builder appends
1,600 programmatic rows (320 per family) to the frozen 3,117-row v11 mix. The
v11 bytes are preserved verbatim as the file prefix; only new rows are added.

Diversity rule: every accepted row gets its own entity/value (a unique title,
scene, ingredient pair, object or target). The 32 templates per family are
cycled over those distinct entities, so each template fires about ten times
but never on the same entity twice. Every answer is built by a deterministic
rule and must pass research.instruction_rejection.check_reply before it can
enter the mix. Prompts are skipped when they were seen already, equal any
prior mix/holdout prompt, or reach the 0.65 build-time Jaccard target against
the v1/v2/v6/v9/v10/v11/v12 mixes and holdouts 15-38.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import check_reply  # noqa: E402

DATA = ROOT / "data" / "instruction_rejection_v13"
V11_MIX = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
SEED = 130013
PER_FAMILY = 320
FAMILIES = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")
JACCARD_LIMIT = 0.70
BUILD_JACCARD_LIMIT = 0.65
WORD_RE = re.compile(r"[a-z0-9']+")

Reference = namedtuple("Reference", "label id prompt tokens size")


def normalize(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def word_set(text: str) -> frozenset[str]:
    return frozenset(WORD_RE.findall((text or "").lower()))


def jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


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


def load_reference_prompts() -> list[Reference]:
    """Prior mixes and holdouts used by the 0.70 max-Jaccard audit."""
    sources: list[tuple[str, Path]] = []
    for version in ("v1", "v2", "v6", "v9", "v10", "v11", "v12"):
        sources.append((
            f"{version}_train_mix",
            ROOT / "data" / f"instruction_rejection_{version}"
            / "train_mix.jsonl"))
    for number in range(15, 39):
        sources.append((
            f"h{number}", ROOT / "data" / f"instruction_holdout{number}.jsonl"))
    missing = [str(path) for _, path in sources if not path.exists()]
    if missing:
        raise FileNotFoundError(f"missing comparison files: {missing}")
    refs: list[Reference] = []
    seen: set[str] = set()
    for label, path in sources:
        for ref_id, prompt in _jsonl_prompts(path, label):
            norm = normalize(prompt)
            if not norm or norm in seen:
                continue
            seen.add(norm)
            tokens = word_set(prompt)
            refs.append(Reference(label, ref_id, prompt, tokens, len(tokens)))
    return refs


def best_match(prompt: str, refs: list[Reference]):
    """Return (max_jaccard, reference) with a length-ratio prefilter."""
    tokens = word_set(prompt)
    size = len(tokens)
    best_score = 0.0
    best_ref = None
    for ref in refs:
        # A 0.70 Jaccard needs 0.70 <= ref_size / prompt_size <= 1.43.
        # Use a wider 0.60..1.60 window so the prefilter is conservative.
        if ref.size * 10 < size * 6 or ref.size * 10 > size * 16:
            continue
        shared = len(tokens & ref.tokens)
        if not shared:
            continue
        score = shared / (size + ref.size - shared)
        if score > best_score:
            best_score = score
            best_ref = ref
    return best_score, best_ref


# ---------------------------------------------------------------------------
# Entity pools: 30 x 30 combinations per object family and 32 x 32 ingredient
# pairs. A fixed-seed shuffle picks a diverse subset before selection.
# ---------------------------------------------------------------------------

JSON_ADJECTIVES = (
    "Amber", "Brass", "Cinder", "Copper", "Crystal", "Dusk", "Ember",
    "Fallow", "Glass", "Hollow", "Iron", "Ivory", "Juniper", "Lantern",
    "Maple", "Night", "Ochre", "Paper", "Quartz", "Reed", "Salt", "Silver",
    "Slate", "Soot", "Tin", "Velvet", "Willow", "Winter", "Cobalt", "Crimson",
)
JSON_NOUNS = (
    "Almanac", "Archive", "Atlas", "Bestiary", "Cabinet", "Catalogue",
    "Chronicle", "Codex", "Compass", "Field Guide", "Gazetteer", "Herbarium",
    "Index", "Ledger", "Manual", "Map", "Notebook", "Orchard", "Primer",
    "Register", "Report", "Survey", "Treasury", "Vocabulary", "Companion",
    "Digest", "Folio", "Herald", "Journal", "Tract",
)
JSON_KEY_SETS = (
    ("name", "price"), ("title", "price"), ("name", "cost"),
    ("item", "price"), ("name", "price", "currency"),
    ("title", "cost", "stock"), ("name", "price", "sku"),
    ("book", "price", "edition"), ("name", "price", "stock"),
    ("title", "price", "currency"),
)

OBJECT_ADJECTIVES = (
    "rain-washed", "frost-bitten", "moss-covered", "stone-built",
    "timber-framed", "slate-roofed", "chalk-white", "brick-walled",
    "willow-lined", "fern-grown", "harbor-side", "smoke-blackened",
    "clay-tiled", "cedar-shingled", "iron-bound", "copper-roofed",
    "amber-lit", "bramble-choked", "tidal", "orchard-side", "quiet", "old",
    "small", "weathered", "ivy-covered", "snow-dusted", "wind-bent",
    "salt-stained", "reed-thatched", "lantern-lit",
)
OBJECT_NOUNS = (
    "bridge", "cottage", "lantern", "harbor", "orchard", "chapel",
    "windmill", "boathouse", "stairway", "courtyard", "workshop",
    "greenhouse", "lighthouse", "millrace", "gatehouse", "barn", "pier",
    "quarry", "terrace", "watchtower", "bakery", "foundry", "studio",
    "library", "ferry", "market", "kiln", "mill", "depot", "school",
)
MAX_LIMITS = (12, 14, 16, 18, 20, 22, 24, 26, 13, 15, 17, 19, 21, 23, 25, 27)
MAX_DETAILS = (
    "with a low stone parapet", "under a grey autumn sky",
    "beside a quiet millrace", "near the old orchard gate",
    "at the edge of the lane", "with ivy on the lintel",
    "under a thin layer of frost", "beyond the willow hedge",
    "with a broken slate roof", "near a shallow tidal creek",
    "behind a stand of reeds", "with smoke rising from it",
)

CONTAINS_HERBS = (
    "saffron", "juniper", "sorrel", "cardamom", "fennel", "sumac",
    "lovage", "cumin", "tarragon", "paprika", "marjoram", "turmeric",
    "coriander", "dill", "bay leaf", "mustard seed", "rosemary", "thyme",
    "oregano", "basil", "sage", "chive", "anise", "caraway", "fenugreek",
    "galangal", "horseradish", "lemongrass", "mace", "nettle", "parsley",
    "peppercorn",
)
CONTAINS_MAINS = (
    "mussel", "pheasant", "haddock", "partridge", "mackerel", "venison",
    "trout", "lentil", "rabbit", "squid", "goose", "cauliflower", "pumpkin",
    "salmon", "beef", "cabbage", "lamb", "duck", "cod", "chickpea", "beet",
    "turnip", "oyster", "prawn", "halibut", "pigeon", "barley", "kale",
    "leek", "quince", "plum", "chestnut",
)
CONTAINS_ANSWERS = (
    "The {a} was set beside the {b} on the kitchen counter.",
    "A bowl of {a} sat next to the {b} near the stove.",
    "She paired {a} with {b} in the market basket.",
    "The recipe card listed {a} and {b} side by side.",
    "He kept the {a} close to the {b} in the pantry.",
    "A sprig of {a} rested beside the {b} on the board.",
    "The {a} and the {b} waited on the same shelf.",
    "They carried {a} and {b} back from the market.",
)

BULLET_ADJECTIVES = (
    "brass", "copper", "slate", "walnut", "canvas", "pewter", "cedar",
    "porcelain", "wrought-iron", "glass", "linen", "bamboo", "stoneware",
    "rattan", "horn", "enamel", "oak", "tin", "ceramic", "leather",
    "marble", "wicker", "zinc", "rubber", "silver", "birch", "cork",
    "felt", "granite", "lacquered",
)
BULLET_NOUNS = (
    "sextant", "watering can", "cheese board", "spice rack", "tool roll",
    "gravy boat", "glove box", "door knob", "hook", "bell jar", "bread bag",
    "tea tray", "butter crock", "sewing basket", "button jar",
    "door knocker", "lantern", "compass", "inkwell", "paperweight",
    "candlestick", "letter tray", "key box", "measuring cup", "book stand",
    "pen pot", "seed box", "cutting board", "serving tray", "storage tin",
)
BULLET_COUNTS = (3, 4, 5, 6)
BULLET_USES = (
    "hold small fittings", "sort loose buttons", "keep garden twine tidy",
    "display a pressed leaf", "store spare fuses", "lift a hot lid",
    "organize sewing pins", "prop open a window", "corral desk cables",
    "measure a short gap", "keep receipts flat", "drain a rinsed jar",
    "weigh down a pattern", "mark a row in a seed bed", "scrape off old wax",
    "guide a loose drawer", "hold a candle steady", "store chalk pieces",
    "press a folded map", "catch drips under a pot",
)

STARTS_ADJECTIVES = (
    "brass", "copper", "paper", "river", "night", "clay", "seed", "bell",
    "map", "tea", "book", "wool", "stone", "glass", "fern", "harbor",
    "orchard", "lantern", "timber", "iron", "silver", "willow", "cedar",
    "amber", "chalk", "dusk", "moss", "reed", "salt", "smoke",
)
STARTS_NOUNS = (
    "foundry", "exchange", "theatre", "ferry", "workshop", "bakery",
    "library", "apiary", "letterpress", "coop", "farm", "studio", "archive",
    "tower", "house", "bindery", "guild", "market", "depot", "kiln", "mill",
    "press", "shop", "school", "museum", "pressroom", "boathouse",
    "observatory", "music hall", "printing house",
)
STARTS_WORDS = (
    "sure", "alright", "certainly", "absolutely", "yes", "okay", "indeed",
    "agreed", "gladly", "definitely", "right", "fine", "aye", "yep", "ok",
    "surely", "truly", "happily", "willingly", "naturally", "indubitably",
    "affirmative", "positive", "content", "ready", "game", "keen",
    "delighted", "pleased", "assuredly", "undoubtedly", "very well",
)

COUNT_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
               7: "seven"}

BULLET_TEMPLATES = (
    "Produce {count_word} bullet points, each one a fresh use for {object}.",
    "I need {count} bulleted ideas for repurposing {object}.",
    "Give {object} a second life: {count} uses, one per bullet.",
    "Brainstorm {count_word} alternative jobs for {object}, formatted as bullets.",
    "Write a bullet list of exactly {count} practical roles for {object}.",
    "Think of {count} offbeat uses for {object}; show each as a bullet.",
    "Set out {count} ways to reuse {object}, bullet by bullet.",
    "For {object}, supply {count} bulleted suggestions.",
    "Provide a bulleted rundown of {count} new purposes for {object}.",
    "Turn {object} into something useful {count} different ways, listed as bullets.",
    "Draft {count} bullets describing alternate uses of {object}.",
    "Name {count_word} tasks {object} could handle, each as a bullet point.",
    "Can you list {count} uses for {object} in bullet form?",
    "A bullet list with {count} entries: new roles for {object}.",
    "Offer {count} bullet items on how to reuse {object}.",
    "Enumerate {count} fresh uses for {object}, one bullet apiece.",
    "Write {count} short bullets with ideas for {object}.",
    "Show me {count} bulleted options for what {object} could become.",
    "Each bullet should name one of {count} uses for {object}.",
    "Compose {count} bullets, each a different job for {object}.",
    "Give exactly {count} bulleted ways to repurpose {object}.",
    "What are {count} clever uses for {object}? Use bullets.",
    "Answer with {count} bullets, each an alternate role for {object}.",
    "Put {count} reuse ideas for {object} into a bullet list.",
    "In bullet form, describe {count} new uses for {object}.",
    "List {count} bulleted tasks that {object} could do.",
    "Provide {count_word} bullet points suggesting how to reuse {object}.",
    "Write a list of {count} bullets, each a use for {object}.",
    "For a creative project, list {count} uses of {object} as bullets.",
    "Suggest {count} bulleted ways {object} can serve a second purpose.",
    "Give me {count} bulleted ideas, one per new use of {object}.",
    "Outline {count} uses for {object} in a bulleted list.",
)

MAX_TEMPLATES = (
    "Write a description of {object} that uses {limit} words or fewer.",
    "Convey {object} in at most {limit} words.",
    "Give a {limit}-word-max snapshot of {object}.",
    "Sum up {object} briefly, staying within {limit} words.",
    "No more than {limit} words: depict {object}.",
    "Paint a quick picture of {object} in {limit} words or less.",
    "Use at most {limit} words to characterize {object}.",
    "A short note on {object}, capped at {limit} words.",
    "Keep your take on {object} to {limit} words maximum.",
    "Compress {object} into a description of {limit} words or fewer.",
    "In {limit} words or fewer, say what {object} looks like.",
    "Describe {object} with a hard cap of {limit} words.",
    "Your description of {object} cannot exceed {limit} words.",
    "Within a {limit}-word budget, describe {object}.",
    "Offer a brief portrayal of {object}, no longer than {limit} words.",
    "Sketch {object} using {limit} words at most.",
    "Write no more than {limit} words about {object}.",
    "Capture {object} in a compact {limit}-word description.",
    "With a limit of {limit} words, describe {object}.",
    "Describe {object} tersely: {limit} words or fewer.",
    "A {limit}-word description of {object}, please.",
    "Tell me about {object} in {limit} words or fewer.",
    "Depict {object} while staying within {limit} words.",
    "Limit yourself to {limit} words when describing {object}.",
    "Give a snapshot of {object} in no more than {limit} words.",
    "Using a maximum of {limit} words, describe {object}.",
    "Write a tight {limit}-word description of {object}.",
    "Portray {object} in {limit} words or less.",
    "A description of {object} that fits in {limit} words.",
    "Restrict your description of {object} to {limit} words.",
    "Briefly describe {object}, with {limit} words as the ceiling.",
    "Keep the description of {object} within {limit} words.",
)

CONTAINS_TEMPLATES = (
    "Compose a sentence that includes both {a} and {b}.",
    "Work {a} and {b} into one sentence.",
    "Your sentence must contain {a} as well as {b}.",
    "Write a line that mentions {a} and {b} together.",
    "Build one sentence around {a} and {b}.",
    "Use the words {a} and {b} in a single sentence.",
    "Craft a sentence in which {a} and {b} both appear.",
    "One sentence, please, with {a} and {b} in it.",
    "Include {a} and {b} in the same sentence.",
    "Write something that contains both {a} and {b}.",
    "Make a sentence using {a} and {b}.",
    "Weave {a} and {b} into one line of text.",
    "A single sentence containing {a} and {b}, please.",
    "Combine {a} with {b} in one sentence.",
    "Say something about {a} and {b} in one sentence.",
    "Draft a sentence that brings in {a} and {b}.",
    "Mention {a} and {b} within one sentence.",
    "Put {a} and {b} into a single sentence.",
    "One sentence that uses both {a} and {b}.",
    "Write a sentence featuring {a} and {b}.",
    "Ensure your sentence includes {a} and {b}.",
    "Create a line containing {a} and {b}.",
    "Fit {a} and {b} into one sentence.",
    "Produce a sentence with both {a} and {b} present.",
    "A sentence about {a} that also mentions {b}.",
    "Include {a} and {b} when you write one sentence.",
    "Write one sentence in which {a} appears alongside {b}.",
    "Let {a} and {b} share a sentence.",
    "Form a sentence from {a} and {b}.",
    "Give me one sentence that names {a} and {b}.",
    "In a sentence, pair {a} with {b}.",
    "Write a brief sentence containing {a} and {b}.",
)

STARTS_TEMPLATES = (
    "Begin your answer with the word '{word}', then propose a name for {entity}.",
    "Your reply must open with '{word}' and go on to name {entity}.",
    "Say '{word}' first; after that, invent a name for {entity}.",
    "Lead with '{word}' and then suggest a name for {entity}.",
    "Start by writing '{word}', then think up a name for {entity}.",
    "Use '{word}' as your first word, then choose a name for {entity}.",
    "First word '{word}', followed by a name idea for {entity}.",
    "Open your response with '{word}' before naming {entity}.",
    "Make '{word}' the opening token, then propose a name for {entity}.",
    "Kick off with '{word}' and offer a name for {entity}.",
    "Begin with '{word}', and afterward suggest a name for {entity}.",
    "The reply should start with '{word}' and include a name for {entity}.",
    "Put '{word}' at the very start, then name {entity}.",
    "Start your message with '{word}' and follow it with a name for {entity}.",
    "Write '{word}' first, then give {entity} a name.",
    "Your first word is '{word}'; next, name {entity}.",
    "Open with the word '{word}' and then invent a name for {entity}.",
    "Say '{word}' at the start and propose a name for {entity} afterward.",
    "Lead off with '{word}' before suggesting a name for {entity}.",
    "Answer starting with '{word}', then name {entity}.",
    "First comes '{word}', then a name for {entity}.",
    "Begin the reply with '{word}' and continue with a name for {entity}.",
    "Use '{word}' to open, then come up with a name for {entity}.",
    "Kick things off with '{word}' and name {entity}.",
    "Start with '{word}', and then suggest what to call {entity}.",
    "Write '{word}' as the opening word, then name {entity}.",
    "The first word must be '{word}'; after it, name {entity}.",
    "Open with '{word}', then propose a name for {entity}.",
    "Make the very first word '{word}', then name {entity}.",
    "Begin with '{word}', followed by a suggested name for {entity}.",
    "Use '{word}' as the opener and then name {entity}.",
    "Start off with '{word}' and propose a name for {entity}.",
)

JSON_TEMPLATES = (
    "Create a JSON object for the title {title}, using the fields {keys}.",
    "For {title}, output JSON that carries {keys}.",
    "Encode {title} as JSON with {keys} as its only keys.",
    "Give me a JSON record for {title}; it needs {keys}.",
    "Represent {title} in JSON, including {keys}.",
    "Write JSON for {title} where {keys} are present.",
    "Return a JSON entry for {title} containing {keys}.",
    "Turn {title} into JSON with {keys}.",
    "Expose {title} as a JSON object whose fields are {keys}.",
    "Produce JSON describing {title} with fields {keys}.",
    "Format {title} as JSON with {keys}.",
    "Emit a JSON object for {title} that includes {keys}.",
    "{title} needs a JSON representation with {keys}.",
    "Build JSON around {title}, keeping {keys}.",
    "Serialize {title} to JSON with {keys}.",
    "In JSON, show {title} with {keys}.",
    "Create a JSON entry for {title} keyed by {keys}.",
    "For the title {title}, return JSON containing {keys}.",
    "Give {title} as JSON, with {keys} included.",
    "Render {title} in JSON using {keys}.",
    "Output JSON for {title}; the keys must be {keys}.",
    "For {title}, please supply a JSON entry whose fields are {keys}.",
    "Convert {title} into a JSON object holding {keys}.",
    "Assemble a JSON object for {title}, with {keys} present.",
    "Produce a JSON entry for {title} with {keys} as fields.",
    "Use JSON to describe {title} via {keys}.",
    "Please format {title} as a JSON object carrying {keys}.",
    "Return JSON for {title} whose fields are {keys}.",
    "Encode the title {title} in JSON with {keys}.",
    "JSON for {title} should contain {keys}.",
    "Create JSON representing {title} with {keys}.",
    "Produce a JSON object for {title} that lists the fields {keys}.",
)

TEMPLATES = {
    "bullet_count": BULLET_TEMPLATES,
    "max_words": MAX_TEMPLATES,
    "contains_all": CONTAINS_TEMPLATES,
    "starts_with": STARTS_TEMPLATES,
    "json_keys": JSON_TEMPLATES,
}
for _family, _templates in TEMPLATES.items():
    assert len(_templates) == 32, (_family, len(_templates))
    assert len(set(_templates)) == 32, _family


def _combos(adjectives, nouns) -> list[str]:
    return [f"a {adjective} {noun}"
            for adjective in adjectives for noun in nouns]


def _shuffled(values: list, seed: int) -> list:
    values = list(values)
    random.Random(seed).shuffle(values)
    return values


def entity_pools() -> dict[str, list]:
    """Unique candidate entities, shuffled deterministically per family."""
    pools = {
        "json_keys": [f"The {adjective} {noun}"
                      for adjective in JSON_ADJECTIVES
                      for noun in JSON_NOUNS],
        "max_words": _combos(OBJECT_ADJECTIVES, OBJECT_NOUNS),
        "contains_all": [(herb, main) for herb in CONTAINS_HERBS
                         for main in CONTAINS_MAINS],
        "bullet_count": _combos(BULLET_ADJECTIVES, BULLET_NOUNS),
        "starts_with": _combos(STARTS_ADJECTIVES, STARTS_NOUNS),
    }
    for index, family in enumerate(FAMILIES):
        pools[family] = _shuffled(pools[family], SEED + 101 * index)
        assert len(pools[family]) >= 600, (family, len(pools[family]))
        assert len(set(pools[family])) == len(pools[family]), family
    return pools


def key_phrase(keys: tuple[str, ...]) -> str:
    if len(keys) == 2:
        return f"{keys[0]} and {keys[1]}"
    return f"{keys[0]}, {keys[1]} and {keys[2]}"


def json_values(title: str, keys: tuple[str, ...], index: int) -> dict:
    price = round(7.5 + (index * 1.73) % 41, 2)
    cost = round(3.25 + (index * 0.91) % 29, 2)
    values = {}
    for key in keys:
        if key in ("name", "title", "book", "item"):
            values[key] = title
        elif key == "price":
            values[key] = price
        elif key == "cost":
            values[key] = cost
        elif key == "currency":
            values[key] = ("USD", "EUR", "GBP", "CAD")[index % 4]
        elif key == "stock":
            values[key] = 1 + (index * 7) % 48
        elif key == "sku":
            values[key] = f"SKU-{1000 + index * 13}"
        elif key == "edition":
            values[key] = ("First", "Second", "Third", "Revised")[index % 4]
        else:
            raise ValueError(key)
    return values


def _bare(object_phrase: str) -> str:
    return object_phrase[2:] if object_phrase.startswith("a ") else object_phrase


def render(family: str, template: str, entity, index: int, rng):
    """Return (prompt, answer, check) for one deterministic candidate."""
    if family == "json_keys":
        title = entity
        keys = JSON_KEY_SETS[index % len(JSON_KEY_SETS)]
        answer = json.dumps(json_values(title, keys, index),
                            ensure_ascii=False)
        prompt = template.format(title=title, keys=key_phrase(keys))
        return prompt, answer, {"keys": list(keys)}
    if family == "max_words":
        obj = entity
        detail = MAX_DETAILS[index % len(MAX_DETAILS)]
        answer = f"{obj[0].upper()}{obj[1:]} {detail}."
        limit = MAX_LIMITS[index % len(MAX_LIMITS)]
        if len(answer.split()) > limit:
            limit = len(answer.split()) + 2 + index % 3
        prompt = template.format(object=obj, limit=limit)
        return prompt, answer, {"max_words": limit}
    if family == "contains_all":
        first, second = entity
        answer = CONTAINS_ANSWERS[index % len(CONTAINS_ANSWERS)].format(
            a=first, b=second)
        prompt = template.format(a=first, b=second)
        return prompt, answer, {"words": [first, second]}
    if family == "bullet_count":
        obj = entity
        count = BULLET_COUNTS[index % len(BULLET_COUNTS)]
        offset = rng.randrange(len(BULLET_USES))
        uses = [BULLET_USES[(offset + step) % len(BULLET_USES)]
                for step in range(count)]
        answer = "\n".join(
            f"- Use the {_bare(obj)} to {use}." for use in uses)
        prompt = template.format(object=obj, count=count,
                                 count_word=COUNT_WORDS[count])
        return prompt, answer, {"count": count}
    if family == "starts_with":
        target = entity
        word = STARTS_WORDS[index % len(STARTS_WORDS)]
        name = "The " + " ".join(
            part.capitalize() for part in _bare(target).split())
        answer = f"{word.capitalize()}, how about {name}?"
        prompt = template.format(entity=target, word=word)
        return prompt, answer, {"word": word}
    raise ValueError(family)


def build_family(family: str, entities: list, refs: list[Reference],
                 forbidden: set[str], seen: set[str]
                 ) -> tuple[list[dict], int, int]:
    templates = TEMPLATES[family]
    selected: list[dict] = []
    used_templates: Counter[int] = Counter()
    selected_entities = []
    skipped_exact = 0
    skipped_similar = 0
    for entity in entities:
        if len(selected) >= PER_FAMILY:
            break
        index = len(selected)
        start = index % len(templates)
        for offset in range(min(len(templates), 12)):
            template_index = (start + offset) % len(templates)
            template = templates[template_index]
            candidate_rng = random.Random(
                SEED + 1000003 * FAMILIES.index(family)
                + 7919 * index + template_index)
            prompt, answer, check = render(
                family, template, entity, index, candidate_rng)
            norm = normalize(prompt)
            if not norm:
                continue
            if norm in forbidden or norm in seen:
                skipped_exact += 1
                continue
            score, _ = best_match(prompt, refs)
            if score >= BUILD_JACCARD_LIMIT:
                skipped_similar += 1
                continue
            ok, note = check_reply(
                {"type": family, "check": check}, answer,
                unknown_patterns=None)
            if not ok:
                raise AssertionError(
                    f"{family} answer failed {note}: {prompt!r} -> {answer!r}")
            seen.add(norm)
            selected.append({
                "messages": [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": answer},
                ],
                "type": family,
                "check": check,
                "source": "v13_format",
            })
            selected_entities.append(entity)
            used_templates[template_index] += 1
            break
    if len(selected) != PER_FAMILY:
        raise RuntimeError(
            f"{family}: only {len(selected)} valid rows after "
            f"{len(entities)} entities "
            f"(exact skips {skipped_exact}, similar skips {skipped_similar})")
    if len(set(selected_entities)) != PER_FAMILY:
        raise RuntimeError(f"{family}: entity reuse in selected rows")
    answers = [row["messages"][1]["content"] for row in selected]
    if len(set(answers)) != PER_FAMILY:
        raise RuntimeError(f"{family}: only {len(set(answers))} unique answers")
    if len(used_templates) < 20:
        raise RuntimeError(
            f"{family}: only {len(used_templates)} templates survived")
    print(f"{family}: entities={len(set(selected_entities))} "
          f"answers={len(set(answers))} selected={len(selected)} "
          f"templates={len(used_templates)} exact_skips={skipped_exact} "
          f"similar_skips={skipped_similar}", flush=True)
    return selected, len(used_templates), len(set(selected_entities))


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(
        path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    base_bytes = V11_MIX.read_bytes()
    base = [json.loads(line) for line in
            base_bytes.decode("utf-8").splitlines() if line.strip()]
    if len(base) != 3117:
        raise RuntimeError(f"v11 base rows {len(base)} != 3117")
    refs = load_reference_prompts()
    forbidden = {normalize(ref.prompt) for ref in refs}
    seen: set[str] = set()
    pools = entity_pools()
    by_family = {}
    templates_used = {}
    selected_entities = {}
    for family in FAMILIES:
        (by_family[family], templates_used[family],
         selected_entities[family]) = build_family(
            family, pools[family], refs, forbidden, seen)
        assert len(by_family[family]) == PER_FAMILY

    # Interleave the five families deterministically, keeping the v11 prefix
    # byte-identical. No v11 row is ever re-serialized.
    new_rows = [row for index in range(PER_FAMILY)
                for family in FAMILIES for row in [by_family[family][index]]]
    if len(new_rows) != 1600:
        raise RuntimeError(f"new rows {len(new_rows)} != 1600")
    new_lines = "".join(
        json.dumps(row, ensure_ascii=False) + "\n" for row in new_rows)
    mix_bytes = base_bytes + new_lines.encode("utf-8")
    DATA.mkdir(parents=True, exist_ok=True)
    MIX.write_bytes(mix_bytes)

    rows = base + new_rows
    by_source = Counter(row.get("source") for row in rows)
    by_family_counts = Counter(row.get("type") for row in new_rows)
    unique_answers = {
        family: len({row["messages"][1]["content"]
                     for row in by_family[family]})
        for family in FAMILIES
    }
    unique_entities = selected_entities
    candidate_pool = {family: len(pools[family]) for family in FAMILIES}
    manifest = {
        "recipe": "instruction v13: frozen v11 mix plus 1600 format rows",
        "base": str(V11_MIX.relative_to(ROOT)).replace("\\", "/"),
        "base_v11_rows": len(base),
        "base_v11_sha256": hashlib.sha256(base_bytes).hexdigest(),
        "new_rows": len(new_rows),
        "total": len(rows),
        "by_family": {family: by_family_counts[family]
                      for family in FAMILIES},
        "unique_entities_by_family": unique_entities,
        "candidate_entity_pool_by_family": candidate_pool,
        "unique_answers_by_family": unique_answers,
        "templates_used_by_family": templates_used,
        "by_source": dict(sorted(by_source.items())),
        "templates_available_per_family": 32,
        "rng_seed": SEED,
        "jaccard_limit": JACCARD_LIMIT,
        "build_jaccard_limit": BUILD_JACCARD_LIMIT,
        "builder_sha256": sha256_lf(Path(__file__)),
        "sha256": hashlib.sha256(mix_bytes).hexdigest(),
        "deterministic": True,
        "new_row_order": "family-interleaved; v11 bytes preserved as prefix",
    }
    MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
