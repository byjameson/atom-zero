"""Audit frozen holdout35 and holdout36 against prior holdouts and mixes."""
from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path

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
from research.instruction_rejection import HOLDOUT as V1  # noqa: E402
from research.instruction_rejection_v2 import HOLDOUT as V2  # noqa: E402

WORD = re.compile(r"[a-z0-9']+")
DATA_FILES = (
    ("v1_train_mix",
     ROOT / "data" / "instruction_rejection_v1" / "train_mix.jsonl"),
    ("v1_holdout_jsonl",
     ROOT / "data" / "instruction_rejection_v1" / "holdout.jsonl"),
    ("v2_train_mix",
     ROOT / "data" / "instruction_rejection_v2" / "train_mix.jsonl"),
    ("v2_holdout_jsonl",
     ROOT / "data" / "instruction_rejection_v2" / "holdout.jsonl"),
    ("v6_train_mix",
     ROOT / "data" / "instruction_rejection_v6" / "train_mix.jsonl"),
    ("v6_teacher_accepted",
     ROOT / "data" / "instruction_rejection_v6" / "teacher_accepted.jsonl"),
    ("v9_train_mix",
     ROOT / "data" / "instruction_rejection_v9" / "train_mix.jsonl"),
    ("v10_train_mix",
     ROOT / "data" / "instruction_rejection_v10" / "train_mix.jsonl"),
    ("v11_train_mix",
     ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"),
    ("v12_train_mix",
     ROOT / "data" / "instruction_rejection_v12" / "train_mix.jsonl"),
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
                         ("h33", H33), ("h34", H34)):
        rows.extend((label, case["prompt"]) for case in cases)
    for label, path in (("v1_holdout_module", V1),
                        ("v2_holdout_module", V2)):
        rows.extend((label, prompt) for prompt in jsonl_prompts(path))
    for label, path in DATA_FILES:
        if path.exists():
            rows.extend((label, prompt) for prompt in jsonl_prompts(path))
    return [(label, text) for label, text in rows if text]


def audit(target_label: str, target: list[dict],
          sibling_label: str, sibling: list[dict],
          sources: list[tuple[str, str]]) -> dict:
    refs = [(label, words(text), text) for label, text in sources]
    refs.extend((sibling_label, words(case["prompt"]), case["prompt"])
                for case in sibling)
    exact_refs = {normalize(text) for _, text in sources}
    exact_refs.update(normalize(case["prompt"]) for case in sibling)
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
    sources = prior()
    payloads = {
        "35": audit("35", H35, "h36_sibling", H36, sources),
        "36": audit("36", H36, "h35_sibling", H35, sources),
    }
    failed = False
    for label, payload in payloads.items():
        out = ROOT / "research" / "results" / f"holdout{label}_audit.json"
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
            "failures": payload["failures"],
            "out": str(out.relative_to(ROOT)),
        }
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        failed = failed or bool(payload["failures"])
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
