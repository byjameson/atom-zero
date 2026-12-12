"""Gate the v26 day-of-week tool-adapter stage and product regression.

Checks: failure cluster measured, accepted proposal with hidden tests, registry
provenance, fresh holdout18 reuse, packaged product route on holdout17 and
holdout18, v25 exact-skill non-regression, and no over-routing on chat holdout14.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.accepted_tools import load_tools, route_accepted_tool  # noqa: E402
from atomzero.skill_tools import parse_exact_skill  # noqa: E402
from atomzero.tool_registry import ToolRegistry, code_sha256  # noqa: E402
from research.chat_quality_holdout14 import CASES as H14  # noqa: E402
from research.date_tool_tests import HIDDEN  # noqa: E402
from research.skill_v24_router import matrix_report  # noqa: E402
from research.skill_v25_probes import PROBES  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def holdout_rows(path: Path, kind: str, function: str,
                 tools: dict) -> dict:
    rows = []
    for row in load_jsonl(path):
        if kind == "time":
            value = re.findall(r"(\d{2}:\d{2})", row["prompt"])[0]
            minutes = int(re.search(r"plus (\d+) minutes",
                                    row["prompt"]).group(1))
            got = tools[function]["fn"](value, minutes)
        else:
            value = re.findall(r"(\d{4}-\d{2}-\d{2})", row["prompt"])[0]
            got = tools[function]["fn"](value)
        rows.append({"id": row["id"], "prompt": row["prompt"],
                     "got": got, "expected": row["check"]["value"],
                     "passed": got == row["check"]["value"]})
    passed = sum(1 for item in rows if item["passed"])
    return {"total": len(rows), "passed": passed, "rows": rows}


def v25_report() -> dict:
    data = ROOT / "data" / "skills_v25"
    skills = {}
    for filename, label in (("arith_holdout.jsonl", "arith"),
                            ("date_holdout.jsonl", "date")):
        rows = load_jsonl(data / filename)
        passed = wrong = parsed_count = 0
        for row in rows:
            parsed = parse_exact_skill(row["prompt"])
            expected = str(row["check"]["value"])
            if parsed is not None:
                parsed_count += 1
                if parsed["final"] == expected:
                    passed += 1
                else:
                    wrong += 1
        skills[label] = {"total": len(rows), "passed": passed,
                         "wrong": wrong, "parsed": parsed_count}
    probes = [parse_exact_skill(probe["prompt"]) for probe in PROBES]
    matrix = matrix_report()
    return {"skills": skills,
            "probes": {"total": len(PROBES),
                       "wrong": sum(1 for item in probes if item is not None)},
            "router_matrix": {"passed": matrix["passed"],
                              "total": matrix["total"]}}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop", default=str(
        ROOT / "research" / "results" / "skill_v26_date_loop.json"))
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    loop = json.loads(Path(args.loop).read_text(encoding="utf-8"))
    reasons: list[str] = []
    if loop.get("stage") != "tool-adapter":
        reasons.append(f"stage_mismatch:{loop.get('stage')}")
    discovery = loop.get("discovery") or {}
    if discovery.get("rate", 1) >= 0.5:
        reasons.append("failure_cluster_not_measured")

    accepted = next((item for item in loop.get("attempts", [])
                     if item.get("accepted")), None)
    hidden = accepted.get("hidden") if accepted else None
    expected_hidden = None
    if accepted is None:
        reasons.append("accepted_attempt_missing")
    else:
        for name, total in (("public", 6), ("validation", 6)):
            result = accepted.get(name) or {}
            if result.get("passed") != total or result.get("total") != total:
                reasons.append(f"{name}_tests_failed")
        if not hidden or hidden.get("passed") != len(HIDDEN) or \
                hidden.get("total") != len(HIDDEN):
            reasons.append("hidden_tests_failed")
        expected_hidden = code_sha256(json.dumps(HIDDEN, sort_keys=True))
        if loop.get("function") != "weekday_of":
            reasons.append("wrong_function")

    holdout = loop.get("holdout18") or {}
    if holdout.get("total") != 100 or holdout.get("passed") != 100:
        reasons.append("holdout18_not_100")

    registry = ToolRegistry.from_dir(args.registry)
    entry = registry.get("date_weekday")
    if entry is None:
        reasons.append("registry_entry_missing")
    else:
        provenance = entry.get("provenance") or {}
        if entry.get("status") != "accepted":
            reasons.append("registry_status_not_accepted")
        if provenance.get("stage") != "tool-adapter":
            reasons.append("registry_stage_mismatch")
        if provenance.get("attempts", 0) < 1:
            reasons.append("registry_provenance_missing")
        if accepted is not None and entry.get("code") != accepted.get("code"):
            reasons.append("registry_code_mismatch")
        if entry.get("tests", {}).get("hidden_sha256") != expected_hidden:
            reasons.append("hidden_test_hash_mismatch")

    v25 = v25_report()
    for label, result in v25["skills"].items():
        if result["passed"] != result["total"] or result["wrong"] != 0:
            reasons.append(f"v25_{label}_regression")
    if v25["probes"]["wrong"] != 0:
        reasons.append("v25_probes_regression")
    if v25["router_matrix"]["passed"] != v25["router_matrix"]["total"]:
        reasons.append("v25_router_matrix_regression")

    tools = load_tools()
    for function in ("add_minutes", "weekday_of"):
        if function not in tools:
            reasons.append(f"product_tool_missing:{function}")
    product = {}
    if "add_minutes" in tools:
        product["holdout17"] = holdout_rows(
            ROOT / "data" / "skills_v26" / "holdout17.jsonl", "time",
            "add_minutes", tools)
        if product["holdout17"]["passed"] != 100:
            reasons.append("product_holdout17_not_100")
    if "weekday_of" in tools:
        product["holdout18"] = holdout_rows(
            ROOT / "data" / "skills_v26" / "holdout18.jsonl", "date",
            "weekday_of", tools)
        if product["holdout18"]["passed"] != 100:
            reasons.append("product_holdout18_not_100")

    overrouted = []
    for case in H14:
        routed = route_accepted_tool(case["prompt"], tools)
        if routed["handled"]:
            overrouted.append({"id": case["id"], "prompt": case["prompt"]})
    if overrouted:
        reasons.append("product_overrouting")

    if "weekday_of" in tools and entry is not None:
        packaged = next(item for item in json.loads(
            (ROOT / "src" / "atomzero" / "accepted_tools.json")
            .read_text(encoding="utf-8"))["tools"]
            if item["function"] == "weekday_of")
        if packaged["code"] != entry["code"]:
            reasons.append("product_code_mismatch")

    payload = {
        "loop": loop.get("loop"),
        "stage": loop.get("stage"),
        "function": loop.get("function"),
        "discovery": discovery,
        "attempts": len(loop.get("attempts", [])),
        "proposal_accepted": bool(accepted),
        "hidden": hidden,
        "holdout18": None if not holdout else {
            "passed": holdout.get("passed"),
            "total": holdout.get("total"),
        },
        "registry": None if entry is None else {
            "status": entry.get("status"),
            "stage": (entry.get("provenance") or {}).get("stage"),
            "code_sha256": entry.get("code_sha256"),
        },
        "v25": v25,
        "product": {
            "holdout17": None if "holdout17" not in product else {
                "passed": product["holdout17"]["passed"],
                "total": product["holdout17"]["total"]},
            "holdout18": None if "holdout18" not in product else {
                "passed": product["holdout18"]["passed"],
                "total": product["holdout18"]["total"]},
            "overrouted": overrouted,
        },
        "all_passed": not reasons,
        "reasons": reasons,
        "verdict": ("day-of-week tool-adapter stage and product route passed"
                    if not reasons else
                    "day-of-week tool-adapter stage rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("stage", "proposal_accepted", "hidden", "holdout18",
                       "v25", "product", "all_passed", "reasons")},
                     indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
