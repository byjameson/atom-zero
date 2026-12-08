"""Deterministic training and noisy-evaluation sets for the router.

The router is a domain classifier, not a fact model. Training rows are
synthetic or drawn from MBPP ranges that are not used by the 200-task pilot.
The noisy evaluation set mixes each domain with a distractor from another
domain, plus vague/chat prompts that should abstain.
"""
from __future__ import annotations

import random

from research.code_prompts import file_fix_prompt

DOC_NAMES = ["policy", "manual", "warranty", "handbook", "guideline",
             "travel policy", "claim policy", "retention standard",
             "launch policy", "visitor policy", "security standard"]
FIELDS = ["warranty period", "claim code prefix", "response target",
          "launch window", "backup window", "retention period",
          "approval threshold", "escalation owner", "badge color",
          "review cycle", "encryption method", "vendor notice period"]
TOPICS = ["water damage", "late delivery", "visitor access", "data retention",
          "incident response", "production access", "travel approval",
          "invoice payment", "audit logs", "security issues"]
MATH_EXPRESSIONS = [
    "12 + 30", "84 - 19", "7 * 8", "144 / 12", "2 ** 8", "50 % 7",
    "17 + 28", "64 - 19", "6 * 7", "99 / 3", "15 + 27", "81 - 36",
    "12 * 12", "225 / 15", "3 ** 4", "18 + 24", "72 / 8", "11 * 11",
    "169 / 13", "45 + 55", "200 - 75", "14 * 5", "96 / 4", "8 ** 3",
    "37 + 63", "1000 - 999", "13 * 7", "84 / 7", "29 + 13", "54 - 12",
]
ABSTAIN = [
    "hello", "hi", "thanks", "ok", "continue", "do the thing", "fix it",
    "make it better", "what now", "the usual", "please", "go on",
    "sounds good", "what do you think?", "can you help?", "I am not sure",
    "let's talk", "tell me more", "why?", "how?", "okay", "yes", "no",
    "maybe", "not now", "later", "good", "nice", "hmm", "alright",
    "who are you?", "what can you do?", "how are you?", "tell me a joke.",
    "what is the weather?", "good morning", "good night", "see you",
    "one moment", "hold on",
]

CODE_DISTRACTORS = [
    "The parser is in parser.py and the tests are failing.",
    "Return only the complete fixed Python file.",
    "Fix this Python file if the tests fail.",
    "Test failure: AssertionError in test_parser.",
]
DOC_DISTRACTORS = [
    "The warranty manual says 24 months.",
    "The policy document covers the claim.",
    "According to the manual, water damage is excluded.",
]
MATH_DISTRACTORS = [
    "Calculate 24 / 2 before answering.",
    "What is 12 + 30?",
    "Compute 6 * 7.",
]


def _code_prompt(row: dict) -> str:
    return file_fix_prompt(
        f"mbpp_{row['task_id']}.py", row.get("code", ""),
        "\n".join(row.get("test_list") or []))


def _code_rows(rows, start: int, stop: int, rng: random.Random,
               distract: bool) -> list[tuple[str, str]]:
    out = []
    distractions = [
        "The policy manual says the warranty period is 24 months.",
        "According to the document, the claim code prefix is AC-.",
        "Calculate 24 - 6 for the warranty period.",
        "Which section covers water damage?",
    ]
    for row in rows.select(range(start, stop)):
        text = _code_prompt(row)
        if distract:
            text += "\n\n" + rng.choice(distractions)
        out.append((text, "code"))
    return out


def _doc_text(rng: random.Random) -> str:
    template = rng.choice([
        "According to the {doc}, what is the {field}?",
        "Which section of the {doc} covers {topic}?",
        "How many {unit} does the {doc} allow?",
        "Who owns the {process} in the {doc}?",
        "When does the {doc} require {action}?",
        "What is the {field} in the {doc}?",
        "Where is {topic} described in the {doc}?",
        "Does the {doc} cover {topic}?",
        "How long does the {doc} keep {topic}?",
        "What does the {doc} say about {topic}?",
    ])
    return template.format(
        doc=rng.choice(DOC_NAMES), field=rng.choice(FIELDS),
        topic=rng.choice(TOPICS), unit=rng.choice(["days", "months", "hours"]),
        process=rng.choice(["claim", "rollback", "escalation", "review"]),
        action=rng.choice(["approval", "a receipt", "a signature", "review"]))


def _math_text(rng: random.Random) -> str:
    expression = rng.choice(MATH_EXPRESSIONS)
    template = rng.choice([
        "Calculate: {expr}", "What is {expr}?", "How much is {expr}?",
        "Compute {expr}", "What is {expr} for the invoice?",
    ])
    return template.format(expr=expression)


def train_rows() -> list[tuple[str, str]]:
    from datasets import load_dataset

    rng = random.Random(13)
    rows = load_dataset("google-research-datasets/mbpp", "full", split="test")
    out = _code_rows(rows, 140, 440, rng, distract=False)
    out += _code_rows(rows, 140, 240, rng, distract=True)
    out += _code_rows(rows, 240, 340, rng, distract=True)
    for _ in range(300):
        out.append((_doc_text(rng), "document"))
    for _ in range(300):
        out.append((_math_text(rng), "math"))
    # Hard negatives: the primary domain plus a distractor from another one.
    for _ in range(200):
        kind = rng.choice(["document", "math"])
        if kind == "document":
            text = _doc_text(rng) + " " + rng.choice(
                CODE_DISTRACTORS + MATH_DISTRACTORS)
            out.append((text, "document"))
        else:
            text = _math_text(rng) + " " + rng.choice(
                CODE_DISTRACTORS + DOC_DISTRACTORS)
            out.append((text, "math"))
    for _ in range(300):
        out.append((rng.choice(ABSTAIN), "abstain"))
    return out


def noisy_eval_rows(*, seed: int = 29, code_start: int = 60,
                    code_stop: int = 140, n_doc: int = 80,
                    n_math: int = 80, n_abstain: int = 40
                    ) -> list[tuple[str, str]]:
    from datasets import load_dataset

    rng = random.Random(seed)
    rows = load_dataset("google-research-datasets/mbpp", "full", split="test")
    out = _code_rows(rows, code_start, code_stop, rng, distract=True)
    for _ in range(n_doc):
        text = _doc_text(rng)
        text += " " + rng.choice([
            "The parser is in parser.py and the tests are failing.",
            "Calculate 24 / 2 before answering.",
            "Return only the complete fixed Python file.",
        ])
        out.append((text, "document"))
    for _ in range(n_math):
        text = _math_text(rng)
        text += " " + rng.choice([
            "The warranty manual says 24 months.",
            "The policy document covers the claim.",
            "Fix this Python file if the tests fail.",
        ])
        out.append((text, "math"))
    for _ in range(n_abstain):
        out.append((rng.choice(ABSTAIN), "abstain"))
    return out
