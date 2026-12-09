"""Independent-verifier continual-learning retention report.

Training: HumanEval 0-49 canonical solutions, 100 steps, rank 16, new adapter.
Evaluation (held out): HumanEval 50-59 and MBPP 11-20, real pytest.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def rate(rows: list[dict]) -> tuple[int, int]:
    return sum(bool(row.get("success")) for row in rows), len(rows)


def mbpp_slice(path: Path, ids: range) -> tuple[int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data.get("mbpp") or []
            if row.get("name") in {f"mbpp_{i}" for i in ids}]
    return rate(rows)


def main() -> int:
    base_he = json.loads(
        (RESULTS / "humaneval_filefix_s23_100.json").read_text(
            encoding="utf-8"))["results"]
    after_he = json.loads(
        (RESULTS / "humaneval_continual_holdout.json").read_text(
            encoding="utf-8"))["results"]
    base_rows = [row for row in base_he
                 if row["task_id"] in {f"HumanEval/{i}" for i in range(50, 60)}]
    base_pass = rate(base_rows)
    after_pass = rate(after_he)

    base_mbpp = mbpp_slice(
        RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json", range(11, 21))
    after_mbpp = mbpp_slice(
        RESULTS / "continual_mbpp_retention.json", range(11, 21))
    report = {
        "experiment": "humaneval-continual-v1",
        "training_rows": 50,
        "steps": 100,
        "rank": 16,
        "new_skill": {
            "name": "HumanEval 50-59",
            "before": {"passed": base_pass[0], "total": base_pass[1]},
            "after": {"passed": after_pass[0], "total": after_pass[1]},
        },
        "retention": {
            "name": "MBPP 11-20",
            "before": {"passed": base_mbpp[0], "total": base_mbpp[1]},
            "after": {"passed": after_mbpp[0], "total": after_mbpp[1]},
        },
        "verdict": "rejected",
        "reason": "new skill regressed and old MBPP retention dropped; "
                  "catastrophic interference",
    }
    out = RESULTS / "continual_learning_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
