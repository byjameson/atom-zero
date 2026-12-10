"""Audit holdout18 against all prior holdouts including holdout17."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.instruction_holdout18 import CASES
from research.instruction_holdout17 import CASES as H17
from research.instruction_holdout16 import CASES as H16
from research.instruction_holdout15 import CASES as H15
from research.instruction_rejection import HOLDOUT as V1
from research.instruction_rejection_v2 import HOLDOUT as V2

ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def prior() -> list[tuple[str, str]]:
    import importlib

    rows = []
    for number in range(1, 14):
        name = ("research.chat_quality_holdout" if number == 1
                else f"research.chat_quality_holdout{number}")
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        rows.extend((f"h{number}", case["prompt"])
                    for case in getattr(module, "CASES", []))
    rows.extend(("h15", case["prompt"]) for case in H15)
    rows.extend(("h16", case["prompt"]) for case in H16)
    rows.extend(("h17", case["prompt"]) for case in H17)
    for label, path in (("v1", V1), ("v2", V2)):
        rows.extend((label, json.loads(line)["prompt"])
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.strip())
    return [(label, text) for label, text in rows if text]


def main() -> int:
    refs = [(label, words(text), text) for label, text in prior()]
    rows, failures = [], []
    for case in CASES:
        mine = words(case["prompt"])
        best = (0.0, "", "")
        for label, other, other_text in refs:
            score = jaccard(mine, other)
            if score > best[0]:
                best = (score, label, other_text)
        exact = any(case["prompt"].strip().lower() == text.strip().lower()
                    for _, text in prior())
        item = {"id": case["id"], "type": case["type"],
                "max_jaccard": round(best[0], 3), "nearest": best[1],
                "exact_duplicate": exact}
        if exact or best[0] >= 0.70:
            failures.append(item)
        rows.append(item)
    payload = {"rows": len(rows),
               "max_jaccard": max(item["max_jaccard"] for item in rows),
               "failures": failures, "details": rows}
    out = ROOT / "research" / "results" / "holdout18_audit.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("rows", "max_jaccard", "failures")}, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
