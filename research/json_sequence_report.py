"""Report the pre-registered JSON-family two-update sequence."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
AUDITED_LEAKS = ("mbpp_49", "mbpp_67")


def load_json_family(name: str) -> dict:
    data = json.loads((RESULTS / name).read_text(encoding="utf-8"))
    return {"passed": data["passed"], "total": data["examples"],
            "failures": [row["name"] for row in data["results"]
                         if not row["success"]]}


def he(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data["results"]
            if row["task_id"] in {f"HumanEval/{i}" for i in range(50, 100)}]
    return {"passed": sum(bool(row["success"]) for row in rows),
            "total": len(rows)}


def mbpp(path: Path) -> dict[str, bool]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {row["name"]: bool(row["success"])
            for row in data.get("mbpp") or []}


def total(paths: list[Path], exclude: tuple[str, ...] = ()) -> dict:
    values: dict[str, bool] = {}
    for path in paths:
        values.update(mbpp(path))
    if exclude:
        values = {name: success for name, success in values.items()
                  if name not in exclude}
    return {"passed": sum(values.values()), "total": len(values)}


def main() -> int:
    baseline = load_json_family("authored_json_baseline_kl2.json")
    update1 = load_json_family("authored_json_update1.json")
    family_gate = {
        "baseline": baseline,
        "update1": update1,
        "requires": baseline["passed"] + 2,
        "passed": update1["passed"] >= baseline["passed"] + 2,
    }
    parent = {"new": {"passed": 27, "total": 50},
              "retention": {"passed": 12, "total": 30},
              "clean": {"passed": 29, "total": 57},
              "clean_raw": {"passed": 30, "total": 59}}
    update_41_99 = [
        RESULTS / "mbpp_clean_json1_41_50.json",
        RESULTS / "mbpp_clean_json1_51_60.json",
        RESULTS / "mbpp_clean_json1_61_70.json",
        RESULTS / "mbpp_clean_json1_71_80.json",
        RESULTS / "mbpp_clean_json1_81_90.json",
        RESULTS / "mbpp_clean_json1_91_99.json",
    ]
    update = {
        "new": he(RESULTS / "humaneval_json_update1_holdout.json"),
        "retention": total([
            RESULTS / "json_update1_mbpp_11_20.json",
            RESULTS / "json_update1_mbpp_21_25.json",
            RESULTS / "json_update1_mbpp_26_30.json",
            RESULTS / "json_update1_mbpp_31_35.json",
            RESULTS / "json_update1_mbpp_36_40.json",
        ]),
        "clean": total(update_41_99, AUDITED_LEAKS),
        "clean_raw": total(update_41_99),
    }
    complete = {
        "human_eval_50": update["new"]["total"] == 50,
        "standard_mbpp_30": update["retention"]["total"] == 30,
        "clean_57": update["clean"]["total"] == 57,
    }
    retention_gate = {
        "new_min": parent["new"]["passed"],
        "retention_min": parent["retention"]["passed"],
        "clean_min": parent["clean"]["passed"],
        "complete": complete,
        "passed": (all(complete.values())
                   and update["new"]["passed"] >= parent["new"]["passed"]
                   and update["retention"]["passed"]
                   >= parent["retention"]["passed"]
                   and update["clean"]["passed"] >= parent["clean"]["passed"]),
    }
    report = {
        "experiment": "json-family-two-update-sequence",
        "preregistration": "docs/PREREG_THIRD_FAMILY.md",
        "family": "authored-json-20-v1",
        "clean_audit": {
            "audited_leaks": list(AUDITED_LEAKS),
            "definition": "clean MBPP 41-99 is 59 raw; corrected excludes "
                          "the audited leaked solutions mbpp_49 and mbpp_67",
        },
        "baseline": baseline,
        "update1": update1,
        "family_gate": family_gate,
        "retention": {"parent": parent, "update1": update,
                      "gate": retention_gate},
        "update2": {
            "run": False,
            "reason": "pre-registered stop: update1 did not reach "
                      "baseline + 2 on the 8-task JSON holdout",
        },
        "verdict": "rejected at update1",
        "claim_policy": "No scale, chat, ASI/RSI or general capability claim.",
    }
    out = RESULTS / "continual_json_sequence.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
