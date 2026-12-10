"""Check holdout18 for contamination against the v6 training mix."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def prompt_of(row: dict) -> str:
    if row.get("prompt"):
        return row["prompt"]
    if row.get("instruction"):
        return row["instruction"]
    messages = row.get("messages") or []
    for message in messages:
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    holdout = load(ROOT / "data" / "instruction_holdout18.jsonl")
    mix = load(ROOT / "data" / "instruction_rejection_v6" / "train_mix.jsonl")
    teacher = load(
        ROOT / "data" / "instruction_rejection_v6" / "teacher_accepted.jsonl")
    refs = [("mix", prompt_of(row)) for row in mix]
    refs += [("teacher", prompt_of(row)) for row in teacher]
    refs = [(label, text) for label, text in refs if text]
    rows = []
    for case in holdout:
        mine = words(case["prompt"])
        best = (0.0, "", "")
        for label, text in refs:
            score = jaccard(mine, words(text))
            if score > best[0]:
                best = (score, label, text)
        rows.append({"id": case["id"], "max_jaccard": round(best[0], 3),
                     "nearest": best[1], "nearest_prompt": best[2][:160]})
    rows.sort(key=lambda item: item["max_jaccard"], reverse=True)
    failures = [row for row in rows if row["max_jaccard"] >= 0.70]
    payload = {
        "holdout": "instruction_holdout18",
        "refs": {"mix": len(mix), "teacher": len(teacher)},
        "max_jaccard": rows[0]["max_jaccard"] if rows else 0.0,
        "failures": failures,
        "top": rows[:10],
    }
    out = ROOT / "research" / "results" / "holdout18_v6_mix_audit.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
