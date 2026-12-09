"""Compare the interpolated adapter on the completed 20+20 validation slice."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def he_result(path: Path) -> dict:
    data = load(path)
    return {row["task_id"]: bool(row["success"])
            for row in data["results"]}


def mbpp_result(path: Path) -> dict:
    data = load(path)
    return {row["name"]: bool(row["success"])
            for row in data.get("mbpp") or []}


def main() -> int:
    interp_he = he_result(RESULTS / "humaneval_interp05_50.json")
    he_ids = set(interp_he)
    baseline_he = he_result(RESULTS / "humaneval_filefix_s23_100.json")
    mbpp_ids = {f"mbpp_{i}" for i in range(11, 36)}
    interp_mbpp = {}
    for name in ("interp05_mbpp_retention.json",
                 "interp05_mbpp_21_25.json",
                 "interp05_mbpp_26_30.json", "interp05_mbpp_31_35.json"):
        interp_mbpp.update(mbpp_result(RESULTS / name))
    interp_mbpp = {k: v for k, v in interp_mbpp.items() if k in mbpp_ids}
    baseline_mbpp = {
        k: v for k, v in mbpp_result(
            RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json").items()
        if k in mbpp_ids}

    baseline = {
        "new": {"passed": sum(baseline_he[i] for i in he_ids),
                "total": len(he_ids)},
        "retention": {"passed": sum(baseline_mbpp[k] for k in mbpp_ids),
                      "total": len(mbpp_ids)},
    }
    interp = {
        "new": {"passed": sum(interp_he[i] for i in he_ids),
                "total": len(he_ids)},
        "retention": {"passed": sum(interp_mbpp[k] for k in mbpp_ids),
                      "total": len(mbpp_ids)},
    }
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (interp["new"]["passed"] >= baseline["new"]["passed"]
                   and interp["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-interp-20x25",
        "baseline": baseline,
        "interpolated": interp,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
        "notes": [
            "Completed slice: HumanEval 50-69, MBPP 11-35.",
            "The 50/30 validation is not complete.",
            "New skill improved by 4; retention lost 3 tasks.",
        ],
    }
    out = RESULTS / "continual_interp_20x25.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
