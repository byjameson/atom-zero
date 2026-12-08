"""Compare flat transcript context with typed ConversationMemory.

This is a synthetic, deterministic benchmark, not a model eval. It measures
whether the context compiler keeps active constraints/tasks after many
distractor turns, and how many characters it uses.

    python research/eval_conversation_memory.py
"""
from __future__ import annotations

import json
from pathlib import Path

from atomzero.conversation_memory import ConversationMemory

ROOT = Path(__file__).resolve().parents[1]
DISTRACT = [
    ("user", "Bugün hava oldukça güzel."),
    ("agent", "Not aldım."),
    ("user", "Dosyayı okudum, yarın devam ederiz."),
    ("agent", "Tamam."),
    ("user", "Bu arada başka bir konu: belge dizinini düzenledim."),
    ("agent", "Kaydettim."),
    ("user", "Kısa bir mola verelim."),
    ("agent", "Olur."),
    ("user", "Akşam raporu gözden geçirelim."),
    ("agent", "Hazırım."),
]

SCENARIOS = [
    {
        "name": "constraint_after_distractors",
        "turns": [("user", "Asla ücretli GPU açma")] + DISTRACT,
        "query": "GPU",
        "must": ["ücretli GPU"],
        "must_not": [],
    },
    {
        "name": "task_after_distractors",
        "turns": [("user", "seed 23'ü çalıştır")] + DISTRACT,
        "query": "seed 23",
        "must": ["seed 23"],
        "must_not": [],
    },
    {
        "name": "cancelled_task_is_gone",
        "turns": [("user", "seed 23'ü çalıştır"),
                  ("user", "seed 23'ü iptal et")] + DISTRACT,
        "query": "seed 23",
        "must": [],
        "must_not": ["seed 23'ü çalıştır"],
    },
    {
        "name": "permission_supersedes_constraint",
        "turns": [("user", "3. seed bitmeden yayınlama"),
                  ("user", "artık yayınlayabilirsin")] + DISTRACT,
        "query": "yayın",
        "must": ["yayınlayabilirsin"],
        "must_not": ["bitmeden"],
    },
    {
        "name": "user_constraint_beats_agent_status",
        "turns": [("user", "Asla ücretli GPU açma"),
                  ("agent", "seed 23 çalışıyor")] + DISTRACT,
        "query": "GPU",
        "must": ["ücretli GPU"],
        "must_not": ["çalışıyor"],
    },
    {
        "name": "duplicate_constraint_single",
        "turns": [("user", "Asla ücretli GPU açma"),
                  ("user", "Asla ücretli GPU açma")] + DISTRACT,
        "query": "GPU",
        "must": ["ücretli GPU"],
        "must_not": [],
    },
]


def flat_context(turns: list[tuple[str, str]], max_chars: int = 800,
                 window: int = 6) -> str:
    text = "\n".join(f"{role}: {text}" for role, text in turns[-window:])
    return text[-max_chars:]


def score(text: str, must: list[str], must_not: list[str]) -> bool:
    low = text.lower()
    return (all(term.lower() in low for term in must)
            and not any(term.lower() in low for term in must_not))


def main() -> int:
    rows = []
    for scenario in SCENARIOS:
        memory = ConversationMemory(":memory:")
        for role, text in scenario["turns"]:
            source = "user" if role == "user" else "agent"
            memory.add_turn("s", role, text, source=source)
        typed = memory.context("s", query=scenario["query"], max_chars=800)
        flat = flat_context(scenario["turns"])
        rows.append({
            "name": scenario["name"],
            "typed_ok": score(typed, scenario["must"], scenario["must_not"]),
            "flat_ok": score(flat, scenario["must"], scenario["must_not"]),
            "typed_chars": len(typed),
            "flat_chars": len(flat),
        })
        memory.close()

    typed_pass = sum(row["typed_ok"] for row in rows)
    flat_pass = sum(row["flat_ok"] for row in rows)
    summary = {
        "scenarios": len(rows),
        "typed_pass": typed_pass,
        "flat_pass": flat_pass,
        "typed_avg_chars": round(
            sum(row["typed_chars"] for row in rows) / len(rows), 1),
        "flat_avg_chars": round(
            sum(row["flat_chars"] for row in rows) / len(rows), 1),
    }
    out = ROOT / "research" / "results" / "conversation_memory_eval.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2),
                   encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for row in rows:
        print(f"{row['name']:<38} typed={row['typed_ok']} "
              f"flat={row['flat_ok']} chars={row['typed_chars']}/"
              f"{row['flat_chars']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
