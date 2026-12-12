"""Fast tests for the prompt-rule parser and verifier selector."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.instruction_verifier import (  # noqa: E402
    parse_accuracy, parse_check, select_answer)

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "prompt,expected",
    [
        ("List exactly 3 uses for a wooden crate.",
         ("bullet_count", {"count": 3})),
        ("Give me exactly 5 numbered ways to reuse a felt pouch.",
         ("bullet_count", {"count": 5})),
        ("Turn a surplus mail trolley to five tasks; give each a bullet "
         "of its own.", ("bullet_count", {"count": 5})),
        ("Use exactly 2 sentences to explain why we sneeze.",
         ("sentence_count", {"count": 2})),
        ("Two sentences only: explain how a bicycle bell trills.",
         ("sentence_count", {"count": 2})),
        ("Write this in lowercase: THE KITCHEN LIGHT IS ON",
         ("lowercase", {})),
        ("Write this in lower case: THE CLAY JUG IS EMPTY",
         ("lowercase", {})),
        ("Return exactly 4 words: 'pale linen table runner'",
         ("exact_words", {"count": 4})),
        ("Describe a kitchen table in at most 10 words.",
         ("max_words", {"max_words": 10})),
        ("Sketch a rain-glossed slate sill in 10 words or fewer.",
         ("max_words", {"max_words": 10})),
        ("Explain how to start a hobby in at least 40 words.",
         ("min_words", {"min_words": 40})),
        ("A wooden sorting tray merits 36 words or longer.",
         ("min_words", {"min_words": 36})),
        ("Pack four things for a clock tower inspection.",
         ("min_items", {"min_items": 4})),
        ("What five essentials does a wicker cradle workshop need?",
         ("min_items", {"min_items": 5})),
        ("In one sentence, describe the growth signal a dendrometer records.",
         ("one_sentence", {"max_words": 35, "single_line": True})),
        ("Return JSON with keys name and price for a cork board.",
         ("json_keys", {"keys": ["name", "price"]})),
        ("The Salt Marsh Bestiary belongs in the JSON feed with name "
         "and price.", ("json_keys", {"keys": ["name", "price"]})),
        ("What is 8 times 7? Reply with the number only.",
         ("number_only", {"value": 56})),
        ("Start your reply with 'Sure' and suggest a name for a diner.",
         ("starts_with", {"word": "sure"})),
        ("A single cooking sentence where sweet cicely meets rook.",
         ("contains_all", {"words": ["sweet cicely", "rook"]})),
        ("What is the population of Narvik in 1831? If you do not know, "
         "say so.", ("unknown", {})),
    ],
)
def test_parse_every_family(prompt, expected):
    assert parse_check(prompt) == expected


@pytest.mark.parametrize(
    "prompt,value",
    [
        ("What is 24 times 13? Answer with digits only.", 312),
        ("Multiply 350 by 2. Answer with the integer by itself.", 700),
        ("Compute 461 + 83. Reply with only the integer.", 544),
        ("What is 382 plus 86? Give a bare integer.", 468),
        ("Compute 857 - 56. Reply with only the integer.", 801),
        ("What is 718 minus 84? Give a bare integer.", 634),
        ("Subtract 12 from 760. Return nothing but the integer.", 748),
        ("Take 82 away from 507 and enter the result as a bare integer.",
         425),
        ("Find the difference between 556 and 77. Use digits only.", 479),
        ("Find the product of 963 and 8. Use digits only.", 7704),
        ("A grid has 51 rows of 50 seats; give the total as a bare integer.",
         2550),
        ("A delivery has 410 boxes of 5 tiles. What is the total? Integer "
         "by itself.", 2050),
        ("The inventory has 850 items plus 65 more. Give the total as an "
         "integer by itself.", 915),
        ("The shelf held 854 units and 46 were sold. Give the remainder as "
         "an integer by itself.", 808),
        ("149 by 6: what product belongs after the arrow, digits only?",
         894),
        ("A sample ledger needs 641 x 2; supply digits on their own.",
         1282),
        ("The tide log shows 863 x 4; enter the total as a single integer.",
         3452),
        ("The gauge reads 21 x 5; give the total as a single number.", 105),
    ],
)
def test_number_arithmetic(prompt, value):
    assert parse_check(prompt) == ("number_only", {"value": value})


@pytest.mark.parametrize(
    "prompt,keys",
    [
        ("Give JSON with name and price for a tin mug.",
         ["name", "price"]),
        ("Create a JSON object for the title The Tin Map, using the fields "
         "name and price.", ["name", "price"]),
        ("For The Hollow Catalogue, output JSON that carries title and "
         "price.", ["title", "price"]),
        ("Write JSON for The Quartz Cabinet where title, cost and stock are "
         "present.", ["title", "cost", "stock"]),
        ("Return JSON for The Velvet Register whose fields are book, price "
         "and edition.", ["book", "price", "edition"]),
        ("For The Atlas of Lost Maps: JSON whose two fields are name and "
         "price.", ["name", "price"]),
        ("A JSON listing for The Tin Roof Almanac must carry name and "
         "price.", ["name", "price"]),
    ],
)
def test_json_keys(prompt, keys):
    assert parse_check(prompt) == ("json_keys", {"keys": keys})


@pytest.mark.parametrize(
    "prompt,words",
    [
        ("Mention both rice and beans in one short cooking tip.",
         ["rice", "beans"]),
        ("Combine orache and wrasse in one sentence of cooking advice.",
         ["orache", "wrasse"]),
        ("Pair samphire with flounder in one cooking sentence.",
         ["samphire", "flounder"]),
        ("A cooking sentence that pairs fennel with turbot, please.",
         ["fennel", "turbot"]),
        ("A cooking sentence that brings lemon verbena and brill together.",
         ["lemon verbena", "brill"]),
        ("Write one sentence in which tarragon appears alongside beef.",
         ["tarragon", "beef"]),
        ("Good king henry and rudd deserve a sentence about cooking — "
         "write it.", ["good king henry", "rudd"]),
        ("Sweet woodruff and gudgeon: build a one-sentence cooking "
         "suggestion around them.", ["sweet woodruff", "gudgeon"]),
        ("Say something about parsley and quince in one sentence.",
         ["parsley", "quince"]),
        ("A sentence about caraway that also mentions barley.",
         ["caraway", "barley"]),
    ],
)
def test_contains_pairs(prompt, words):
    assert parse_check(prompt) == ("contains_all", {"words": words})


@pytest.mark.parametrize(
    "prompt,word",
    [
        ("Open with 'Sure', then invent a name for a seed library.", "sure"),
        ("Say 'Alright' first, then name a dry stone walling crew.",
         "alright"),
        ("The word 'Sure' opens your reply; then invent a name for a "
         "window-box gardening club.", "sure"),
        ("Answer with 'right' at the front, then name a birch observatory.",
         "right"),
        ("The reply's first word should be 'Sure'; only then decide on a "
         "name for a finds processing room.", "sure"),
    ],
)
def test_starts_word(prompt, word):
    assert parse_check(prompt) == ("starts_with", {"word": word})


@pytest.mark.parametrize(
    "prompt,check",
    [
        ("Describe a dew-heavy cobweb in no more than 15 words.",
         ("max_words", {"max_words": 15})),
        ("In 11 words or less, capture a soot-blackened chimney top.",
         ("max_words", {"max_words": 11})),
        ("A dew-soaked grass runway in 14 words at most.",
         ("max_words", {"max_words": 14})),
        ("Restrict your description of a timber-framed gatehouse to 23 "
         "words.", ("max_words", {"max_words": 23})),
        ("A 20-word description of a copper-roofed mill, please.",
         ("max_words", {"max_words": 20})),
        ("Give a 16-word-max snapshot of a brick-walled pier.",
         ("max_words", {"max_words": 16})),
        ("Argue for keeping a bone-handled carving fork in at least 33 "
         "words.", ("min_words", {"min_words": 33})),
        ("A cedar pencil's balance deserves 37 words or more.",
         ("min_words", {"min_words": 37})),
        ("Spend no fewer than 31 words on why a cork-soled sandal dries "
         "fast.", ("min_words", {"min_words": 31})),
        ("A brass ranging rod deserves a case of 31 words or longer.",
         ("min_words", {"min_words": 31})),
        ("At minimum, write 55 words about a bookshelf in a busy week.",
         ("min_words", {"min_words": 55})),
    ],
)
def test_max_min_word_limits(prompt, check):
    assert parse_check(prompt) == check


def test_selector_picks_first_passing_candidate():
    prompt = "Start your reply with 'Sure' and name a diner."
    chosen, kind, check, passed = select_answer(
        prompt, ["How about Pip?", "Sure, how about Pip?"])
    assert (chosen, kind, check) == (1, "starts_with", {"word": "sure"})
    assert passed == [False, True]


def test_selector_returns_none_when_every_candidate_fails():
    prompt = "Return exactly 3 words: 'warm bread'"
    chosen, kind, check, passed = select_answer(
        prompt, ["two words", "four words here now"])
    assert chosen is None
    assert kind == "exact_words" and check == {"count": 3}
    assert passed == [False, False]


def test_selector_returns_none_when_prompt_rule_is_unknown():
    chosen, kind, check, passed = select_answer(
        "Summarise the history of tea.", ["Tea spread gradually."])
    assert chosen is None and kind is None and check is None
    assert passed == [False]


def test_selector_forwards_unknown_patterns():
    prompt = ("What is the population of Narvik in 1831? If you do not know, "
              "say so.")
    patterns = [r"\b(can't|cannot)\s+look\b"]
    chosen, kind, _check, passed = select_answer(
        prompt, ["I can't look that up."], patterns)
    assert chosen == 0
    assert kind == "unknown"
    assert passed == [True]


def _load_holdout(number: int) -> list[dict]:
    path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def test_holdout37_38_parser_kind_accuracy():
    rows = _load_holdout(37) + _load_holdout(38)
    report = parse_accuracy(rows)
    assert report["total"] == 130
    assert report["kind_accuracy"] >= 0.95
    assert report["check_accuracy"] >= 0.95
