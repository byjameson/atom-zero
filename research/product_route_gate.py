"""Product regression gate for accepted v26 tools.

This is the pre-release style check for the runtime path: packaged tool hashes
match the registry, both frozen holdouts route 100/100, chat holdout14 is not
over-routed, v25 exact skills do not regress, and the chat server wrapper
returns the same answer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.accepted_tools import load_tools, route_accepted_tool  # noqa: E402
from atomzero.tool_registry import ToolRegistry  # noqa: E402
from research.chat_quality_holdout14 import CASES as H14  # noqa: E402
from research.skill_v26_date_gate import (  # noqa: E402
    holdout_rows,
    v25_report,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    reasons = []
    tools = load_tools()
    registry = ToolRegistry.from_dir(args.registry)
    packaged = json.loads(
        (ROOT / "src" / "atomzero" / "accepted_tools.json")
        .read_text(encoding="utf-8"))["tools"]
    for item in packaged:
        entry = registry.get(item["name"])
        if entry is None or entry.get("status") != "accepted":
            reasons.append(f"registry_missing:{item['name']}")
        elif entry["code"] != item["code"] or \
                entry["code_sha256"] != item["code_sha256"]:
            reasons.append(f"registry_hash_mismatch:{item['name']}")

    checks = {}
    data_dir = ROOT / "data" / "skills_v26"
    manifest_path = data_dir / "holdout18_manifest.json"
    data_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name, filename in (("holdout18", "holdout18.jsonl"),
                           ("discovery", "date_discovery.jsonl")):
        path = data_dir / filename
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != (data_manifest.get(name) or {}).get("sha256"):
            reasons.append(f"{name}_hash_mismatch")
        if len(path.read_text(encoding="utf-8").splitlines()) != \
                (data_manifest.get(name) or {}).get("rows"):
            reasons.append(f"{name}_row_count")
    h17_manifest = json.loads(
        (data_dir / "holdout17_manifest.json").read_text(encoding="utf-8"))
    h17_path = data_dir / "holdout17.jsonl"
    if hashlib.sha256(h17_path.read_bytes()).hexdigest() != \
            h17_manifest.get("sha256"):
        reasons.append("holdout17_hash_mismatch")
    if len(h17_path.read_text(encoding="utf-8").splitlines()) != 100:
        reasons.append("holdout17_row_count")
    for function, filename, kind in (
            ("add_minutes", "holdout17.jsonl", "time"),
            ("weekday_of", "holdout18.jsonl", "date")):
        if function not in tools:
            reasons.append(f"tool_missing:{function}")
            checks[filename] = None
            continue
        result = holdout_rows(
            ROOT / "data" / "skills_v26" / filename, kind, function, tools)
        checks[filename] = {"passed": result["passed"],
                            "total": result["total"]}
        if result["passed"] != 100 or result["total"] != 100:
            reasons.append(f"{filename}_not_100")

    overrouted = [{"id": case["id"], "prompt": case["prompt"]}
                  for case in H14
                  if route_accepted_tool(case["prompt"], tools)["handled"]]
    if overrouted:
        reasons.append("chat14_overrouted")

    v25 = v25_report()
    expected_v25 = {"arith": 100, "date": 100}
    for label, result in v25["skills"].items():
        if result["total"] != expected_v25.get(label):
            reasons.append(f"v25_{label}_total")
        if result["passed"] != expected_v25.get(label) or result["wrong"] != 0:
            reasons.append(f"v25_{label}_regression")
    if v25["probes"]["total"] != 10:
        reasons.append("v25_probes_total")
    if v25["probes"]["wrong"] != 0:
        reasons.append("v25_probes_regression")
    if v25["router_matrix"]["total"] != 29:
        reasons.append("v25_router_matrix_total")
    if v25["router_matrix"]["passed"] != v25["router_matrix"]["total"]:
        reasons.append("v25_router_matrix_regression")

    integration = {}
    try:
        from atomzero.chat_server import accepted_tool_answer
        for function, filename, kind in (
                ("add_minutes", "holdout17.jsonl", "time"),
                ("weekday_of", "holdout18.jsonl", "date")):
            if function not in tools:
                continue
            row = json.loads(
                (ROOT / "data" / "skills_v26" / filename)
                .read_text(encoding="utf-8").splitlines()[0])
            routed = accepted_tool_answer(row["prompt"])
            integration[function] = bool(
                routed and routed.get("text") == row["answer"])
            if not integration[function]:
                reasons.append(f"chat_server_route_failed:{function}")
    except Exception as exc:
        reasons.append(f"chat_server_import_failed:{type(exc).__name__}")
        integration["error"] = str(exc)

    payload = {
        "tools": [item["name"] for item in packaged],
        "holdouts": checks,
        "chat14_overrouted": overrouted,
        "v25": v25,
        "chat_server": integration,
        "all_passed": not reasons,
        "reasons": reasons,
        "verdict": ("product route regression passed" if not reasons
                    else "product route regression failed"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("tools", "holdouts", "chat14_overrouted", "v25",
                       "chat_server", "all_passed", "reasons")}, indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
