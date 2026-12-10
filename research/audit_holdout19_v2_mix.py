"""Audit holdout19 against the v2 instruction training data."""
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
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    holdout = load(ROOT / "data" / "instruction_holdout19.jsonl")
    files = [
        ("v2_train_mix", ROOT / "data" / "instruction_rejection_v2" / "train_mix.jsonl"),
        ("v2_accepted", ROOT / "data" / "instruction_rejection_v2" / "accepted.jsonl"),
        ("v2_prompts", ROOT / "data" / "instruction_rejection_v2" / "prompts.jsonl"),
    ]
    refs = []
    for label, path in files:
        if not path.is_file():
            continue
        rows = load(path)
        for row in rows:
            text = prompt_of(row)
            if text:
                refs.append((label, text))
    rows = []
    for case in holdout:
        mine = words(case["prompt"])
        best = (0.0, "", "")
        for label, text in refs:
            score = jaccard(mine, words(text))
            if score > best[0]:
                best = (score, label, text)
        rows.append({"id": case["id"], "type": case["type"],
                     "max_jaccard": round(best[0], 3),
                     "nearest": best[1],
                     "nearest_prompt": best[2][:180]})
    rows.sort(key=lambda item: item["max_jaccard"], reverse=True)
    failures = [row for row in rows if row["max_jaccard"] >= 0.70]
    by_type = {}
    for row in rows:
        item = by_type.setdefault(row["type"], {"max": 0.0, "fails": 0})
        item["max"] = max(item["max"], row["max_jaccard"])
        item["fails"] += row["max_jaccard"] >= 0.70
    payload = {"refs": len(refs), "max_jaccard": rows[0]["max_jaccard"],
               "failures": failures, "by_type": by_type, "top": rows[:12]}
    out = ROOT / "research" / "results" / "holdout19_v2_mix_audit.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
