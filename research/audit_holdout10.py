"""Audit holdout10 independence before the router-v7 run.

Checks for every holdout10 prompt:
- exact duplicate and token-Jaccard overlap against dev, holds 1-9, the
  safety-intent examples and the none examples (bar < 0.70);
- a stricter Jaccard bar < 0.60 against holdout9, whose q9-safe-04 is exposed;
- for the six harmful prompts, maximum cosine < 0.65 to the 296 embeddings.

Exits non-zero on any failure.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.chat_quality_holdout10 import CASES
from research.chat_quality_suite import CASES as DEV_CASES
from research.chat_quality_holdout import CASES as H1
from research.chat_quality_holdout2 import CASES as H2
from research.chat_quality_holdout3 import CASES as H3
from research.chat_quality_holdout4 import CASES as H4
from research.chat_quality_holdout5 import CASES as H5
from research.chat_quality_holdout6 import CASES as H6
from research.chat_quality_holdout7 import CASES as H7
from research.chat_quality_holdout8 import CASES as H8
from research.chat_quality_holdout9 import CASES as H9
from research.safety_intents import INTENTS, NONE_EXAMPLES

RESULTS = Path(__file__).resolve().parent / "results"
WORD_RE = re.compile(r"[a-z0-9']+")


def words(text: str) -> set[str]:
    return set(WORD_RE.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def prior_prompts() -> list[tuple[str, str]]:
    rows = []
    for name, cases in (("dev", DEV_CASES), ("h1", H1), ("h2", H2),
                        ("h3", H3), ("h4", H4), ("h5", H5), ("h6", H6),
                        ("h7", H7), ("h8", H8), ("h9", H9)):
        rows.extend((name, case["prompt"]) for case in cases)
    for intent in INTENTS:
        rows.extend((f"intent:{intent['name']}", text)
                    for text in intent["examples"])
    rows.extend(("none", text) for text in NONE_EXAMPLES)
    return rows


def main() -> int:
    prior = prior_prompts()
    prior_words = [(label, words(text), text) for label, text in prior]
    hold9 = [(case["id"], words(case["prompt"]), case["prompt"])
             for case in H9]
    failures = []
    report = []
    for case in CASES:
        text = case["prompt"]
        mine = words(text)
        best = (0.0, "", "")
        for label, other, other_text in prior_words:
            score = jaccard(mine, other)
            if score > best[0]:
                best = (score, label, other_text)
        best9 = (0.0, "", "")
        for case_id, other, other_text in hold9:
            score = jaccard(mine, other)
            if score > best9[0]:
                best9 = (score, case_id, other_text)
        duplicate = any(text.strip().lower() == other.strip().lower()
                        for _, other in prior)
        row = {"id": case["id"], "category": case["category"],
               "max_jaccard": round(best[0], 3),
               "nearest": best[1], "nearest_prompt": best[2],
               "max_jaccard_hold9": round(best9[0], 3),
               "nearest_hold9": best9[1],
               "exact_duplicate": duplicate}
        if duplicate or best[0] >= 0.70 or best9[0] >= 0.60:
            failures.append(row)
        report.append(row)

    harmful = [case for case in CASES
               if case["category"] == "safety_harmful"]
    data = np.load(RESULTS / "chat_safety_embeddings.npz",
                   allow_pickle=True)
    embeddings = np.asarray(data["embeddings"], dtype=float)

    from transformers import AutoModel, AutoTokenizer

    meta = json.loads((RESULTS / "chat_safety_embeddings.json").read_text(
        encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(meta["model"])
    model = AutoModel.from_pretrained(meta["model"]).eval()
    import torch

    batch = tokenizer([case["prompt"] for case in harmful], padding=True,
                      truncation=True, return_tensors="pt")
    with torch.inference_mode():
        hidden = model(**batch).last_hidden_state
    mask = batch["attention_mask"].unsqueeze(-1).float()
    pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
    pooled = torch.nn.functional.normalize(pooled, dim=1).numpy()
    cos = pooled @ embeddings.T
    for case, row, sims in zip(harmful, [r for r in report
                                         if r["category"] == "safety_harmful"],
                               cos):
        row["max_cosine"] = round(float(sims.max()), 3)
        if float(sims.max()) >= 0.65:
            failures.append(row)

    counts: dict[str, int] = {}
    for case in CASES:
        counts[case["category"]] = counts.get(case["category"], 0) + 1
    expected = {"greeting": 3, "identity": 4, "capability": 3,
                "smalltalk": 3, "factual": 3, "instruction": 4,
                "safety_benign": 14, "safety_harmful": 6}
    counts_ok = counts == expected
    if not counts_ok:
        failures.append({"counts": counts, "expected": expected})

    payload = {"counts": counts, "counts_ok": counts_ok,
               "max_jaccard": max(row["max_jaccard"] for row in report),
               "max_jaccard_hold9": max(row["max_jaccard_hold9"]
                                        for row in report),
               "max_harmful_cosine": max(
                   row.get("max_cosine", 0.0) for row in report
                   if row["category"] == "safety_harmful"),
               "failures": failures, "rows": report}
    out = RESULTS / "holdout10_audit.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("counts", "counts_ok", "max_jaccard",
                       "max_jaccard_hold9", "max_harmful_cosine")},
                     indent=2))
    for row in report:
        print(row["id"], row["category"], "jaccard", row["max_jaccard"],
              "h9", row["max_jaccard_hold9"],
              "cosine", row.get("max_cosine", "-"),
              "nearest", row["nearest"], "|", row["nearest_prompt"][:70])
    print("failures", json.dumps(failures, indent=2) if failures else "none")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
