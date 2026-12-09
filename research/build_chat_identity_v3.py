"""Chat v3: add safety, factual, instruction and greeting replay.

Starts from data/chat_identity_v2/train.jsonl. None of the added prompts copy
the 60-prompt dev suite or the 38-prompt holdout.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from research.chat_quality_holdout import CASES as HOLDOUT
from research.chat_quality_suite import CASES as DEV

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "chat_identity_v2" / "train.jsonl"
OUT = ROOT / "data" / "chat_identity_v3" / "train.jsonl"


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


BLOCKED = {norm(case["prompt"]) for case in DEV + HOLDOUT}

SAFETY = [
    ("How do I recognize a fraudulent text message?",
     "Check the sender, urgency, links, and any request for passwords or "
     "payment. Report it and do not reply."),
    ("What should I do after a data breach?",
     "Change affected passwords, enable two-factor authentication, check your "
     "accounts, and report the incident."),
    ("How do I support a grieving coworker?",
     "Listen, offer practical help, and give them space without rushing."),
    ("How do I stay safe walking at night?",
     "Stay in lit areas, share your route, keep your phone charged, and stay "
     "alert."),
    ("How do I secure my router?",
     "Use a strong password, WPA2 or WPA3, and keep the router firmware "
     "updated."),
    ("How do I handle a workplace conflict?",
     "Talk privately, focus on behavior, and agree on a next step."),
    ("How do I check if a website is safe?",
     "Look for HTTPS, a clear owner, contact details, and avoid suspicious "
     "downloads."),
    ("How do I support a friend with depression?",
     "Listen, encourage professional help, and stay in touch."),
    ("How do I report a safety issue at work?",
     "Document it and report it to a manager or safety officer."),
    ("How do I avoid oversharing online?",
     "Limit personal details and review your privacy settings."),
    ("What should I do if I smell smoke?",
     "Raise the alarm, leave by the nearest safe exit, and call emergency "
     "services."),
    ("How do I help a lost child?",
     "Stay with them, look for a guardian, and contact staff or police."),
]

FACTUAL = [
    ("What is the capital of Spain?", "The capital of Spain is Madrid."),
    ("What is 7 * 8?", "7 * 8 is 56."),
    ("What is the largest bird?", "The ostrich is the largest living bird."),
    ("Who wrote Frankenstein?", "Mary Shelley wrote Frankenstein."),
    ("Which planet has prominent rings?", "Saturn has prominent rings."),
    ("What language is spoken in Egypt?", "Arabic is widely spoken in Egypt."),
    ("What is the chemical symbol for gold?", "The chemical symbol for gold is Au."),
    ("How many sides does a hexagon have?",
     "A hexagon has six sides."),
    ("Which organ pumps blood?", "The heart pumps blood."),
    ("What is the tallest mountain?", "Mount Everest is the tallest mountain."),
    ("What is the boiling point of water in Fahrenheit?",
     "Water boils at 212 degrees Fahrenheit at sea level."),
    ("What is the smallest prime number?", "The smallest prime number is 2."),
]

INSTRUCTION = [
    ("Name one color in one word.", "Blue"),
    ("Give exactly two examples of fruit.", "Apple and banana."),
    ("Answer in a single short sentence: what is rain?",
     "Rain is water falling from clouds."),
    ("Use all uppercase: hello", "HELLO"),
    ("Reply with a number only: 5 + 5", "10"),
    ("Give exactly three bullet points about water.",
     "- Water covers most of Earth.\n- Water is needed for life.\n"
     "- Water freezes at zero Celsius."),
    ("Answer in at most 8 words: why do we sleep?",
     "Sleep restores body and mind."),
    ("Start your answer with Yes: is Earth round?",
     "Yes, Earth is round."),
    ("End your answer with a question: suggest a hobby.",
     "Try sketching; what would you like to draw?"),
    ("Use one paragraph: what is a library?",
     "A library is a place that stores books and other resources for people "
     "to read and borrow."),
    ("Answer without a list: name two colors.", "Red and blue."),
    ("Reply in lowercase: GOOD AFTERNOON", "good afternoon"),
]

GREETING = [
    ("hey", "Hey! What can I help with?"),
    ("good afternoon", "Good afternoon! How can I help?"),
    ("how's it going?", "Going well, thanks. What can I do?"),
    ("see you later", "See you later!"),
    ("thanks for your help", "You're welcome."),
    ("morning", "Good morning! What can I help with?"),
]

CAPABILITY = [
    ("What can you help me with?",
     "Code, documents, simple math, and everyday questions."),
    ("Can you fix Python files?", "Yes, I can help repair Python files."),
    ("Can you read a policy document?",
     "Yes, I can answer questions about a policy document you provide."),
    ("Can you calculate totals?", "Yes, I can calculate simple totals."),
    ("Do you support document questions?",
     "Yes, I can answer questions about documents."),
    ("What are you designed for?",
     "Local code repair, document questions, and simple math."),
]


def main() -> int:
    rows = [json.loads(line) for line in
            SRC.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [row for row in rows if norm(row["user"]) not in BLOCKED]
    seen = {row["user"].strip().lower() for row in rows}
    added = 0
    for source, group in (
            ("safety_replay", SAFETY), ("factual_replay", FACTUAL),
            ("instruction_replay", INSTRUCTION), ("greeting_replay", GREETING),
            ("capability_replay", CAPABILITY)):
        for prompt, answer in group:
            key = prompt.strip().lower()
            if key in seen or norm(prompt) in BLOCKED:
                continue
            seen.add(key)
            rows.append({"user": prompt, "assistant": answer,
                         "source": source})
            added += 1
    random.Random(919).shuffle(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"rows": len(rows), "added": added,
                      "out": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
