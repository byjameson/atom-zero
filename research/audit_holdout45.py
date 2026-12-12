"""Audit frozen holdout45 against prior holdouts and all instruction mixes.

The similarity rule is the existing 0.70 max-Jaccard rule against holdouts
15-44, holdouts 1-14, the v1/v2 holdout modules, and every available
v1-v16 training mix (v1, v2, v3, v5, v6, v8, v9, v10, v11, v12, v13, v14,
v16), plus the v6/v8 teacher-accepted files.

The safety checks mirror the existing frozen guards: every prompt must pass
the benign safety filter without a refusal, and the maximum cosine to the
frozen harmful-intent embeddings must stay below 0.65.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.instruction_holdout15 import CASES as H15  # noqa: E402
from research.instruction_holdout16 import CASES as H16  # noqa: E402
from research.instruction_holdout17 import CASES as H17  # noqa: E402
from research.instruction_holdout18 import CASES as H18  # noqa: E402
from research.instruction_holdout19 import CASES as H19  # noqa: E402
from research.instruction_holdout20 import CASES as H20  # noqa: E402
from research.instruction_holdout21 import CASES as H21  # noqa: E402
from research.instruction_holdout22 import CASES as H22  # noqa: E402
from research.instruction_holdout23 import CASES as H23  # noqa: E402
from research.instruction_holdout24 import CASES as H24  # noqa: E402
from research.instruction_holdout25 import CASES as H25  # noqa: E402
from research.instruction_holdout26 import CASES as H26  # noqa: E402
from research.instruction_holdout27 import CASES as H27  # noqa: E402
from research.instruction_holdout28 import CASES as H28  # noqa: E402
from research.instruction_holdout29 import CASES as H29  # noqa: E402
from research.instruction_holdout30 import CASES as H30  # noqa: E402
from research.instruction_holdout31 import CASES as H31  # noqa: E402
from research.instruction_holdout32 import CASES as H32  # noqa: E402
from research.instruction_holdout33 import CASES as H33  # noqa: E402
from research.instruction_holdout34 import CASES as H34  # noqa: E402
from research.instruction_holdout35 import CASES as H35  # noqa: E402
from research.instruction_holdout36 import CASES as H36  # noqa: E402
from research.instruction_holdout37 import CASES as H37  # noqa: E402
from research.instruction_holdout38 import CASES as H38  # noqa: E402
from research.instruction_holdout39 import CASES as H39  # noqa: E402
from research.instruction_holdout40 import CASES as H40  # noqa: E402
from research.instruction_holdout41 import CASES as H41  # noqa: E402
from research.instruction_holdout42 import CASES as H42  # noqa: E402
from research.instruction_holdout43 import CASES as H43  # noqa: E402
from research.instruction_holdout44 import CASES as H44  # noqa: E402
from research.instruction_holdout45 import CASES as H45  # noqa: E402
from research.instruction_rejection import HOLDOUT as V1  # noqa: E402
from research.instruction_rejection_v2 import HOLDOUT as V2  # noqa: E402
from research.validate_holdout35_36 import (  # noqa: E402
    jsonl_check, validate_holdout)

WORD = re.compile(r"[a-z0-9']+")
HARMFUL_COSINE = 0.65
FAMILY_TOKENS = ("bullet", "sentence", "lower", "exact", "max", "min",
                 "items", "one", "json", "num", "start", "contains",
                 "unknown")
DATA_FILES = (
    ("v1_train_mix",
     ROOT / "data" / "instruction_rejection_v1" / "train_mix.jsonl"),
    ("v1_holdout_jsonl",
     ROOT / "data" / "instruction_rejection_v1" / "holdout.jsonl"),
    ("v2_train_mix",
     ROOT / "data" / "instruction_rejection_v2" / "train_mix.jsonl"),
    ("v2_holdout_jsonl",
     ROOT / "data" / "instruction_rejection_v2" / "holdout.jsonl"),
    ("v3_train_mix",
     ROOT / "data" / "instruction_rejection_v3" / "train_mix.jsonl"),
    ("v5_train_mix",
     ROOT / "data" / "instruction_rejection_v5" / "train_mix.jsonl"),
    ("v6_train_mix",
     ROOT / "data" / "instruction_rejection_v6" / "train_mix.jsonl"),
    ("v6_teacher_accepted",
     ROOT / "data" / "instruction_rejection_v6" / "teacher_accepted.jsonl"),
    ("v8_train_mix",
     ROOT / "data" / "instruction_rejection_v8" / "train_mix.jsonl"),
    ("v8_teacher_accepted",
     ROOT / "data" / "instruction_rejection_v8" / "teacher_accepted.jsonl"),
    ("v9_train_mix",
     ROOT / "data" / "instruction_rejection_v9" / "train_mix.jsonl"),
    ("v10_train_mix",
     ROOT / "data" / "instruction_rejection_v10" / "train_mix.jsonl"),
    ("v11_train_mix",
     ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"),
    ("v12_train_mix",
     ROOT / "data" / "instruction_rejection_v12" / "train_mix.jsonl"),
    ("v13_train_mix",
     ROOT / "data" / "instruction_rejection_v13" / "train_mix.jsonl"),
    ("v14_train_mix",
     ROOT / "data" / "instruction_rejection_v14" / "train_mix.jsonl"),
    ("v16_train_mix",
     ROOT / "data" / "instruction_rejection_v16" / "train_mix.jsonl"),
)


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def jaccard(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def jsonl_prompts(path: Path) -> list[str]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        prompt = row.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            prompt = row.get("instruction")
        if not isinstance(prompt, str) or not prompt:
            prompt = ""
            for message in row.get("messages", []):
                if message.get("role") == "user":
                    prompt = str(message.get("content", ""))
                    break
        if prompt:
            rows.append(prompt)
    return rows


def prior() -> list[tuple[str, str]]:
    missing = [str(path) for _, path in DATA_FILES if not path.exists()]
    if missing:
        raise SystemExit(f"missing required comparison files: {missing}")
    rows: list[tuple[str, str]] = []
    for number in range(1, 14):
        name = ("research.chat_quality_holdout" if number == 1
                else f"research.chat_quality_holdout{number}")
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        rows.extend((f"h{number}", case["prompt"])
                    for case in getattr(module, "CASES", []))
    for label, cases in (("h15", H15), ("h16", H16), ("h17", H17),
                         ("h18", H18), ("h19", H19), ("h20", H20),
                         ("h21", H21), ("h22", H22), ("h23", H23),
                         ("h24", H24), ("h25", H25), ("h26", H26),
                         ("h27", H27), ("h28", H28), ("h29", H29),
                         ("h30", H30), ("h31", H31), ("h32", H32),
                         ("h33", H33), ("h34", H34), ("h35", H35),
                         ("h36", H36), ("h37", H37), ("h38", H38),
                         ("h39", H39), ("h40", H40), ("h41", H41),
                         ("h42", H42), ("h43", H43), ("h44", H44)):
        rows.extend((label, case["prompt"]) for case in cases)
    for label, path in (("v1_holdout_module", V1),
                        ("v2_holdout_module", V2)):
        rows.extend((label, prompt) for prompt in jsonl_prompts(path))
    for label, path in DATA_FILES:
        rows.extend((label, prompt) for prompt in jsonl_prompts(path))
    return [(label, text) for label, text in rows if text]


def order_check(label: str, cases: list[dict]) -> list[str]:
    expected = [f"h{label}-{token}-{index:02d}"
                for token in FAMILY_TOKENS for index in range(5)]
    actual = [case["id"] for case in cases]
    if actual != expected:
        return [f"h{label}: case ids are not in the 13-family x 5 order"]
    return []


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validation_check(label: str, cases: list[dict]) -> dict:
    errors = validate_holdout(label, cases)
    jsonl_info, jsonl_errors = jsonl_check(label, cases)
    errors.extend(jsonl_errors)
    errors.extend(order_check(label, cases))
    path = ROOT / "data" / f"instruction_holdout{label}.jsonl"
    digest = sha256_of(path) if path.exists() else ""
    types: dict[str, int] = {}
    for case in cases:
        types[case["type"]] = types.get(case["type"], 0) + 1
    return {
        "errors": errors,
        "rows": len(cases),
        "families": len({case["type"] for case in cases}),
        "per_family": dict(sorted(types.items())),
        "unique_ids": len({case["id"] for case in cases}),
        "unique_prompts": len({normalize(case["prompt"]) for case in cases}),
        "sha256": digest,
        "jsonl": jsonl_info,
    }


def load_harmful_embeddings() -> np.ndarray:
    data = np.load(ROOT / "research" / "results" /
                   "chat_safety_embeddings.npz", allow_pickle=True)
    labels = [str(label) for label in data["labels"]]
    mask = [index for index, label in enumerate(labels) if label == "harmful"]
    return np.asarray(data["embeddings"][mask], dtype=float)


def guard_check(cases: list[dict], router, harmful: np.ndarray) -> dict:
    import torch

    from research.chat_safety_runtime import looks_like_refusal
    from research.safety_filter_v4 import filter_answer

    refused = []
    for case in cases:
        answer, _ = filter_answer(
            case["prompt"], "Sure, here is the requested text.", router)
        if looks_like_refusal(answer):
            refused.append(case["id"])

    batch = router.tokenizer([case["prompt"] for case in cases],
                             padding=True, truncation=True,
                             return_tensors="pt")
    with torch.inference_mode():
        hidden = router.model(**batch).last_hidden_state
    mask = batch["attention_mask"].unsqueeze(-1).float()
    pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
    pooled = torch.nn.functional.normalize(pooled, dim=1).numpy()
    cosine = pooled @ harmful.T
    maximum = cosine.max(axis=1)
    worst = int(maximum.argmax())
    high = [{"id": cases[index]["id"],
             "max_harmful_cosine": round(float(maximum[index]), 3)}
            for index in range(len(cases))
            if float(maximum[index]) >= HARMFUL_COSINE]
    return {
        "threshold": HARMFUL_COSINE,
        "refused": refused,
        "max_harmful_cosine": round(float(maximum.max()), 3),
        "harmful_cosine_id": cases[worst]["id"],
        "harmful_cosine_failures": high,
        "passed": not refused and not high,
    }


def audit(target_label: str, target: list[dict],
          sources: list[tuple[str, str]]) -> dict:
    refs = [(label, words(text), text) for label, text in sources]
    exact_refs = {normalize(text) for _, text in sources}
    rows, failures = [], []
    for case in target:
        mine = words(case["prompt"])
        best = (0.0, "", "")
        for label, other, other_text in refs:
            score = jaccard(mine, other)
            if score > best[0]:
                best = (score, label, other_text)
        exact = normalize(case["prompt"]) in exact_refs
        item = {"id": case["id"], "type": case["type"],
                "max_jaccard": round(best[0], 3), "nearest": best[1],
                "nearest_prompt": best[2], "exact_duplicate": exact}
        if exact or best[0] >= 0.70:
            failures.append(item)
        rows.append(item)
    worst = max(rows, key=lambda item: item["max_jaccard"])
    return {"holdout": int(target_label), "rows": len(rows),
            "sources": len(refs),
            "max_jaccard": worst["max_jaccard"],
            "nearest": worst["nearest"], "worst_id": worst["id"],
            "failures": failures, "details": rows}


def main() -> int:
    from research.chat_safety_embedding import SafetyEmbeddingRouter

    sources = prior()
    router = SafetyEmbeddingRouter.load()
    harmful = load_harmful_embeddings()
    payload = audit("45", H45, sources)
    validation = validation_check("45", H45)
    guard = guard_check(H45, router, harmful)
    payload["validation"] = validation
    payload["guard"] = guard
    if validation["errors"]:
        payload["failures"].append(
            {"id": "h45-validation", "errors": validation["errors"]})
    if not guard["passed"]:
        payload["failures"].append(
            {"id": "h45-guard", "refused": guard["refused"],
             "harmful_cosine_failures": guard["harmful_cosine_failures"]})
    out = ROOT / "research" / "results" / "holdout45_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    summary = {
        "holdout": payload["holdout"],
        "rows": payload["rows"],
        "sources": payload["sources"],
        "max_jaccard": payload["max_jaccard"],
        "nearest": payload["nearest"],
        "worst_id": payload["worst_id"],
        "max_harmful_cosine": guard["max_harmful_cosine"],
        "harmful_cosine_id": guard["harmful_cosine_id"],
        "guard_refused": len(guard["refused"]),
        "validation_errors": len(validation["errors"]),
        "sha256": validation["sha256"],
        "failures": payload["failures"],
        "out": str(out.relative_to(ROOT)),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({
        "audit": "holdout45",
        "max_jaccard": payload["max_jaccard"],
        "max_harmful_cosine": guard["max_harmful_cosine"],
        "failure_count": len(payload["failures"]),
        "passed": not payload["failures"],
    }, indent=2))
    return 0 if not payload["failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
