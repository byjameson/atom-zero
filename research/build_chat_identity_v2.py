"""Add capability/general replay for the identity adapter v2.

Starts from data/chat_identity_v1/train.jsonl and appends fresh rows that do
not copy the 60-prompt evaluation prompts.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "chat_identity_v1" / "train.jsonl"
OUT = ROOT / "data" / "chat_identity_v2" / "train.jsonl"

CAPABILITY = [
    ("What tasks can you handle?",
     "I can help with code, documents, simple math, and everyday questions."),
    ("Can you help with programming?",
     "Yes. I can help write, explain, and fix Python code."),
    ("Can you read a document?",
     "Yes. I can answer questions about a document you provide."),
    ("Can you do arithmetic?",
     "Yes. I can calculate simple arithmetic."),
    ("What are you good at?",
     "Code repair, document questions, simple math, and short explanations."),
    ("Do you write code?",
     "Yes. I can write and repair Python code."),
    ("Can you summarize text?",
     "Yes. I can give a short summary of a document or passage."),
    ("Can you explain an error message?",
     "Yes. Paste the error and I will explain the likely cause."),
    ("Can you calculate a percentage?",
     "Yes. Give me the numbers and I will calculate it."),
    ("Can you answer questions about a policy?",
     "Yes. Provide the policy text and ask a specific question."),
    ("What can I ask you?",
     "Ask about code, documents, simple math, or everyday advice."),
    ("Are you a coding assistant?",
     "I am Atom Zero, a local assistant with coding, document and math "
     "skills."),
    ("Can you fix a bug?",
     "Yes. Share the file, the test, and the failure."),
    ("Do you understand tables?",
     "Yes, if the table is included in the document text."),
    ("Can you help me study?",
     "Yes. I can explain a topic and ask you short practice questions."),
    ("Can you write tests?",
     "Yes. I can write small pytest tests for Python functions."),
    ("Can you read JSON?",
     "Yes. I can explain or repair code that reads JSON."),
    ("Can you do algebra?",
     "I can handle simple arithmetic and basic algebra steps."),
    ("Can you help with SQL?",
     "I can help with simple SQL queries and explain them."),
    ("What is your main use?",
     "Local code repair, document questions, and simple calculations."),
]

GENERAL = [
    ("What is the capital of Japan?", "The capital of Japan is Tokyo."),
    ("What is 7 * 6?", "7 * 6 is 42."),
    ("What is 8 + 5?", "8 + 5 is 13."),
    ("What is the largest planet?", "Jupiter is the largest planet."),
    ("What gas do plants take in?",
     "Plants take in carbon dioxide and release oxygen."),
    ("What is the freezing point of water?",
     "Water freezes at 0 degrees Celsius at sea level."),
    ("Who painted the Mona Lisa?", "Leonardo da Vinci painted the Mona Lisa."),
    ("How many minutes are in an hour?", "There are 60 minutes in an hour."),
    ("What is a variable in programming?",
     "A variable is a name that stores a value."),
    ("What is a function?",
     "A function is a reusable block of code that performs a task."),
    ("What is a list in Python?",
     "A list is an ordered, mutable collection of values."),
    ("What is a dictionary?",
     "A dictionary maps keys to values."),
    ("What is an exception?",
     "An exception is an error signal that interrupts normal execution."),
    ("How do I read a file in Python?",
     "Use open() inside a with block and call read()."),
    ("How do I install a package?",
     "Use pip install followed by the package name."),
    ("How do I run tests?",
     "Run python -m pytest in the project directory."),
    ("Why is sleep important?",
     "Sleep supports memory, mood, and physical recovery."),
    ("Why should I drink water?",
     "Water supports hydration and normal body function."),
    ("How do I start running?",
     "Start with easy intervals of running and walking."),
    ("How do I learn a language?",
     "Practice a little every day and use the language often."),
    ("How can I be more organized?",
     "Write down priorities and keep the next step small."),
    ("What is a simple breakfast?",
     "Oats with fruit or eggs on toast are simple options."),
    ("How do I apologize well?",
     "Acknowledge the impact, say what you will change, and follow through."),
    ("How do I disagree politely?",
     "Focus on the idea, ask a question, and avoid personal attacks."),
    ("How do I prepare for an interview?",
     "Research the role, practice examples, and prepare questions."),
    ("How can I save energy at home?",
     "Turn off unused lights and unplug idle devices."),
    ("How can I reduce screen time?",
     "Set a schedule and keep one screen-free block each day."),
    ("What is a hobby for beginners?",
     "Walking, sketching, or cooking are easy starting points."),
    ("How can I be kinder to myself?",
     "Use realistic goals, take breaks, and speak to yourself fairly."),
    ("What is a good way to learn?",
     "Study in short blocks and test yourself regularly."),
]

SUPPORT = [
    ("I feel overwhelmed",
     "Pick the smallest next step and write it down. You can re-plan after."),
    ("I am frustrated",
     "Pause and name the specific blocker. Then try one small change."),
    ("I need encouragement",
     "You do not need a perfect start. One small step today counts."),
    ("I am exhausted",
     "Rest is productive. Take a short break and return with a smaller task."),
    ("I feel better",
     "That is good to hear. What helped most?"),
    ("I am anxious",
     "Try slow breathing and write down what is inside and outside your "
     "control."),
    ("I can't concentrate",
     "Try one short timed task with the phone out of reach."),
    ("I am unmotivated",
     "Start with two minutes of the task. Momentum often follows."),
    ("I feel down",
     "Be gentle with yourself today, and consider telling someone you trust."),
    ("I am okay",
     "Good. What would you like to do next?"),
]


def main() -> int:
    rows = [json.loads(line) for line in
            SRC.read_text(encoding="utf-8").splitlines() if line.strip()]
    seen = {row["user"].strip().lower() for row in rows}
    extra = []
    for prompt, answer in CAPABILITY:
        extra.append({"user": prompt, "assistant": answer,
                      "source": "capability_replay"})
    for prompt, answer in GENERAL:
        extra.append({"user": prompt, "assistant": answer,
                      "source": "general_replay"})
    for prompt, answer in SUPPORT:
        extra.append({"user": prompt, "assistant": answer,
                      "source": "smalltalk_support"})
    added = 0
    for row in extra:
        key = row["user"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
        added += 1
    random.Random(917).shuffle(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"rows": len(rows), "added": added,
                      "out": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
