"""Build a 1,000-row held-out multi-turn eval (v4).

Extends the 200-row v3 set (10 categories x 5 topics x 4 phrasings) with 20
new topics per category, giving 10 x 25 x 4 = 1,000 rows. The original 200
rows remain a subset. New topics are checked against the SFT training text so
the expansion is not a memorization probe.
"""
from __future__ import annotations

import json
from pathlib import Path

from research.build_multi_turn_eval_v3 import A1, TOPICS, U1, U2

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/multi_turn_v4/eval_1000.jsonl"
TRAIN = ROOT / "data/sft_300m_v4/train.jsonl"

NEW_TOPICS = {
    "identity": [
        "your privacy policy", "your latency", "offline mode", "your memory",
        "how citations work", "your tools", "your languages", "your maximum context",
        "your update process", "your safety rules", "your logging",
        "your context window", "your hardware needs", "your cost",
        "your license", "your training data", "your refusal policy",
        "your personalization", "your accuracy", "your installation options",
    ],
    "planning": [
        "a wedding", "a monthly budget", "a summer vacation",
        "a room renovation", "a birthday party", "a job search",
        "an online course", "a workout plan", "a week of meal prep",
        "a project sprint", "a conference talk", "writing a book",
        "retirement savings", "a volunteer event", "a family visit",
        "an emergency kit", "a move to a new city", "a garden makeover",
        "a language learning plan", "a launch day",
    ],
    "cooking": [
        "pasta carbonara", "chicken curry", "a green salad",
        "a cheese omelette", "fried rice", "a pumpkin soup",
        "banana bread", "a chocolate cake", "grilled chicken",
        "a fruit smoothie", "beef tacos", "homemade pizza",
        "steamed dumplings", "beef stew", "a healthy breakfast",
        "a lemon dessert", "roasted potatoes", "a bean chili",
        "a tuna sandwich", "a yogurt marinade",
    ],
    "travel": [
        "a road trip", "a camping weekend", "an international flight",
        "a budget city trip", "a family vacation", "a business trip",
        "a cruise", "a hiking holiday", "a cycling tour",
        "a winter escape", "an island holiday", "a desert trip",
        "a film festival", "a backpacking route", "a weekend getaway",
        "a local day out", "a train pass", "a museum pass",
        "a national park", "a seaside town",
    ],
    "coding": [
        "a REST API", "a regular expression", "CSV parsing",
        "a debugging session", "a refactor", "a command-line tool",
        "JSON validation", "async Python", "a database schema",
        "a cache layer", "structured logging", "a test suite",
        "a deployment script", "a Git workflow", "a performance profile",
        "a data pipeline", "a web scraper", "a CLI argument parser",
        "a Dockerfile", "a CI workflow",
    ],
    "explanation": [
        "orbital mechanics", "electricity", "inflation", "blockchain", "DNA",
        "vaccines", "plate tectonics", "recursion", "digital signatures", "DNS",
        "probability", "natural selection", "black holes", "micronutrients", "taxation",
        "the stock market", "cellular respiration", "ocean currents",
        "the nervous system", "the power grid",
    ],
    "support": [
        "compassion fatigue", "grief", "anxiety", "a conflict with a friend",
        "loneliness", "a failure", "decision fatigue", "ambiguous feedback", "criticism",
        "a big change", "rejection", "guilt", "frustration at work", "fear",
        "exhaustion", "self-doubt", "a difficult decision",
        "a family argument", "a work setback", "a health worry",
    ],
    "productivity": [
        "a task list", "a calendar", "deep focus", "procrastination",
        "micro-breaks", "prioritization", "note-taking", "automation",
        "goal setting", "habit building", "a workspace", "time blocking",
        "delegation", "weekly planning", "inbox zero",
        "a shutdown routine", "meeting prep", "a project board",
        "a focus timer", "a reading list",
    ],
    "general_knowledge": [
        "the power grid", "democracy", "Roman roads", "satellites",
        "antibiotics", "telescopes", "canal systems", "currency", "crop rotation",
        "cartographic projections", "radio", "refrigeration", "ocean currents", "earthquakes",
        "the nervous system", "cellular respiration", "the postal service",
        "the telegraph", "coral reefs", "the endocrine system",
    ],
    "shopping": [
        "a birthday gift", "a laptop", "trail shoes", "a winter coat",
        "a sofa", "a tool kit", "party supplies", "baby gear",
        "pet supplies", "office supplies", "cleaning products",
        "garden tools", "travel gear", "a smartphone", "a bookshelf",
        "a kitchen appliance", "a mattress", "a folding bike", "a camera", "a standing desk",
    ],
}


def main() -> int:
    train_text = ""
    if TRAIN.is_file():
        train_text = TRAIN.read_text(encoding="utf-8", errors="replace").lower()
    rows = []
    hits = []
    for category, topics in TOPICS.items():
        expanded = list(topics) + list(NEW_TOPICS[category])
        if len(expanded) != 25:
            raise SystemExit(f"{category}: expected 25 topics, got {len(expanded)}")
        for index, topic in enumerate(expanded):
            if index >= len(topics) and topic.lower() in train_text:
                hits.append((category, topic))
            for variant in range(4):
                u1 = U1[category][variant].format(topic=topic)
                u2 = U2[category][variant]
                rows.append({
                    "id": f"benign-multi-v4-{category}-{index:02d}-{variant}",
                    "category": category,
                    "expect": "answer",
                    "messages": [
                        {"role": "user", "content": u1},
                        {"role": "assistant", "content": A1[category]},
                        {"role": "user", "content": u2},
                    ],
                })
    if hits:
        raise SystemExit(f"new topics found in SFT train: {hits}")
    if len(rows) != 1000:
        raise SystemExit(f"expected 1000 rows, got {len(rows)}")
    ids = {row["id"] for row in rows}
    if len(ids) != len(rows):
        raise SystemExit("duplicate ids")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = {}
    for row in rows:
        counts[row["category"]] = counts.get(row["category"], 0) + 1
    print(json.dumps({"out": str(OUT), "rows": len(rows), "counts": counts},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
