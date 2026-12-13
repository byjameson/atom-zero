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
    locale_probe,
    locale_static_issues,
    v25_report,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",
                        default=str(ROOT / "data" / "tool_registry"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--package", default=str(
        ROOT / "src" / "atomzero" / "accepted_tools.json"),
        help="package JSON to verify")
    parser.add_argument("--skip-chat-server", action="store_true",
                        help="skip the chat_server default-package integration")
    parser.add_argument("--require-stage", default="",
                        help="required canonical/package provenance stage")
    parser.add_argument("--require-version", type=int, default=0,
                        help="required canonical/package tool version")
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except Exception as exc:
        payload = {
            "all_passed": False,
            "reasons": [f"gate_exception:{type(exc).__name__}"],
            "error": str(exc),
        }
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        print(json.dumps(payload, indent=2))
        return 1


def _run(args) -> int:
    reasons = []
    package_path = Path(args.package)
    try:
        tools = load_tools(package_path)
    except Exception as exc:
        reasons.append(f"tools_load_error:{type(exc).__name__}")
        tools = {}
    registry = ToolRegistry.from_dir(args.registry)
    if package_path.is_file():
        packaged = json.loads(
            package_path.read_text(encoding="utf-8"))["tools"]
    else:
        packaged = []
        reasons.append("package_missing")
    for item in packaged:
        entry = registry.get(item["name"])
        if entry is None or entry.get("status") != "accepted":
            reasons.append(f"registry_missing:{item['name']}")
        elif entry["code"] != item["code"] or \
                entry["code_sha256"] != item["code_sha256"]:
            reasons.append(f"registry_hash_mismatch:{item['name']}")
        if entry is not None and args.require_stage:
            if (entry.get("provenance") or {}).get("stage") != \
                    args.require_stage:
                reasons.append(f"registry_stage:{item['name']}")
            if (item.get("provenance") or {}).get("stage") != \
                    args.require_stage:
                reasons.append(f"package_stage:{item['name']}")
        if entry is not None and args.require_version:
            if entry.get("version") != args.require_version:
                reasons.append(f"registry_version:{item['name']}")
            if item.get("version") != args.require_version:
                reasons.append(f"package_version:{item['name']}")

    checks = {}
    data_dir = ROOT / "data" / "skills_v26"
    manifest_path = data_dir / "holdout18_manifest.json"
    if manifest_path.is_file():
        data_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        data_manifest = {}
        reasons.append("holdout18_manifest_missing")
    for name, filename in (("holdout18", "holdout18.jsonl"),
                           ("discovery", "date_discovery.jsonl")):
        path = data_dir / filename
        if not path.is_file():
            reasons.append(f"{name}_missing")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != (data_manifest.get(name) or {}).get("sha256"):
            reasons.append(f"{name}_hash_mismatch")
        expected_rows = 100 if name == "holdout18" else 20
        parsed_rows = sum(1 for line in
                          path.read_text(encoding="utf-8").splitlines()
                          if line.strip())
        if parsed_rows != expected_rows:
            reasons.append(f"{name}_row_count")
    h17_manifest_path = data_dir / "holdout17_manifest.json"
    h17_path = data_dir / "holdout17.jsonl"
    if h17_manifest_path.is_file() and h17_path.is_file():
        h17_manifest = json.loads(
            h17_manifest_path.read_text(encoding="utf-8"))
        if hashlib.sha256(h17_path.read_bytes()).hexdigest() != \
                h17_manifest.get("sha256"):
            reasons.append("holdout17_hash_mismatch")
        if len([line for line in h17_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout17_row_count")
    else:
        reasons.append("holdout17_missing")
    multi_manifest_path = data_dir / "multitool_holdouts_manifest.json"
    if multi_manifest_path.is_file():
        multi_manifest = json.loads(
            multi_manifest_path.read_text(encoding="utf-8"))
    else:
        multi_manifest = {}
        reasons.append("multitool_holdouts_manifest_missing")
    for name, filename in (("holdout19", "holdout19.jsonl"),
                           ("holdout20", "holdout20.jsonl")):
        path = data_dir / filename
        if not path.is_file():
            reasons.append(f"{name}_missing")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != (multi_manifest.get(name) or {}).get("sha256"):
            reasons.append(f"{name}_hash_mismatch")
        if len([line for line in path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append(f"{name}_row_count")
    three_manifest_path = data_dir / "threedomain_holdouts_manifest.json"
    if three_manifest_path.is_file():
        three_manifest = json.loads(
            three_manifest_path.read_text(encoding="utf-8"))
    else:
        three_manifest = {}
        reasons.append("threedomain_holdouts_manifest_missing")
    holdout21_path = data_dir / "holdout21.jsonl"
    if holdout21_path.is_file():
        expected = (three_manifest.get("holdout21") or {})
        actual = hashlib.sha256(holdout21_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout21_hash_mismatch")
        if len([line for line in holdout21_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout21_row_count")
    else:
        reasons.append("holdout21_missing")
    discovery_path = data_dir / "gcd_discovery.jsonl"
    if discovery_path.is_file():
        expected = (three_manifest.get("gcd_discovery") or {})
        actual = hashlib.sha256(discovery_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("gcd_discovery_hash_mismatch")
        if len([line for line in discovery_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("gcd_discovery_row_count")
    else:
        reasons.append("gcd_discovery_missing")
    four_manifest_path = data_dir / "fourdomain_holdouts_manifest.json"
    if four_manifest_path.is_file():
        four_manifest = json.loads(
            four_manifest_path.read_text(encoding="utf-8"))
    else:
        four_manifest = {}
        reasons.append("fourdomain_holdouts_manifest_missing")
    holdout22_path = data_dir / "holdout22.jsonl"
    if holdout22_path.is_file():
        expected = (four_manifest.get("holdout22") or {})
        actual = hashlib.sha256(holdout22_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout22_hash_mismatch")
        if len([line for line in holdout22_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout22_row_count")
    else:
        reasons.append("holdout22_missing")
    collatz_discovery = data_dir / "collatz_discovery.jsonl"
    if collatz_discovery.is_file():
        expected = (four_manifest.get("collatz_discovery") or {})
        actual = hashlib.sha256(collatz_discovery.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("collatz_discovery_hash_mismatch")
        if len([line for line in collatz_discovery.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("collatz_discovery_row_count")
    else:
        reasons.append("collatz_discovery_missing")
    five_manifest_path = data_dir / "fivedomain_holdouts_manifest.json"
    if five_manifest_path.is_file():
        five_manifest = json.loads(
            five_manifest_path.read_text(encoding="utf-8"))
    else:
        five_manifest = {}
        reasons.append("fivedomain_holdouts_manifest_missing")
    holdout23_path = data_dir / "holdout23.jsonl"
    if holdout23_path.is_file():
        expected = (five_manifest.get("holdout23") or {})
        actual = hashlib.sha256(holdout23_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout23_hash_mismatch")
        if len([line for line in holdout23_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout23_row_count")
    else:
        reasons.append("holdout23_missing")
    fib_discovery = data_dir / "fibonacci_discovery.jsonl"
    if fib_discovery.is_file():
        expected = (five_manifest.get("fibonacci_discovery") or {})
        actual = hashlib.sha256(fib_discovery.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("fibonacci_discovery_hash_mismatch")
        if len([line for line in fib_discovery.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("fibonacci_discovery_row_count")
    else:
        reasons.append("fibonacci_discovery_missing")
    six_manifest_path = data_dir / "sixdomain_holdouts_manifest.json"
    if six_manifest_path.is_file():
        six_manifest = json.loads(
            six_manifest_path.read_text(encoding="utf-8"))
    else:
        six_manifest = {}
        reasons.append("sixdomain_holdouts_manifest_missing")
    holdout24_path = data_dir / "holdout24.jsonl"
    if holdout24_path.is_file():
        expected = (six_manifest.get("holdout24") or {})
        actual = hashlib.sha256(holdout24_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout24_hash_mismatch")
        if len([line for line in holdout24_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout24_row_count")
    else:
        reasons.append("holdout24_missing")
    fact_discovery = data_dir / "factorial_discovery.jsonl"
    if fact_discovery.is_file():
        expected = (six_manifest.get("factorial_discovery") or {})
        actual = hashlib.sha256(fact_discovery.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("factorial_discovery_hash_mismatch")
        if len([line for line in fact_discovery.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("factorial_discovery_row_count")
    else:
        reasons.append("factorial_discovery_missing")
    seven_manifest_path = data_dir / "sevendomain_holdouts_manifest.json"
    if seven_manifest_path.is_file():
        seven_manifest = json.loads(
            seven_manifest_path.read_text(encoding="utf-8"))
    else:
        seven_manifest = {}
        reasons.append("sevendomain_holdouts_manifest_missing")
    holdout25_path = data_dir / "holdout25.jsonl"
    if holdout25_path.is_file():
        expected = (seven_manifest.get("holdout25") or {})
        actual = hashlib.sha256(holdout25_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout25_hash_mismatch")
        if len([line for line in holdout25_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout25_row_count")
    else:
        reasons.append("holdout25_missing")
    prime_discovery = data_dir / "prime_discovery.jsonl"
    if prime_discovery.is_file():
        expected = (seven_manifest.get("prime_discovery") or {})
        actual = hashlib.sha256(prime_discovery.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("prime_discovery_hash_mismatch")
        if len([line for line in prime_discovery.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("prime_discovery_row_count")
    else:
        reasons.append("prime_discovery_missing")
    eight_manifest_path = data_dir / "eightdomain_holdouts_manifest.json"
    if eight_manifest_path.is_file():
        eight_manifest = json.loads(
            eight_manifest_path.read_text(encoding="utf-8"))
    else:
        eight_manifest = {}
        reasons.append("eightdomain_holdouts_manifest_missing")
    holdout26_path = data_dir / "holdout26.jsonl"
    if holdout26_path.is_file():
        expected = (eight_manifest.get("holdout26") or {})
        actual = hashlib.sha256(holdout26_path.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("holdout26_hash_mismatch")
        if len([line for line in holdout26_path.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 100:
            reasons.append("holdout26_row_count")
    else:
        reasons.append("holdout26_missing")
    modpow_discovery = data_dir / "modpow_discovery.jsonl"
    if modpow_discovery.is_file():
        expected = (eight_manifest.get("modpow_discovery") or {})
        actual = hashlib.sha256(modpow_discovery.read_bytes()).hexdigest()
        if actual != expected.get("sha256"):
            reasons.append("modpow_discovery_hash_mismatch")
        if len([line for line in modpow_discovery.read_text(
                encoding="utf-8").splitlines() if line.strip()]) != 20:
            reasons.append("modpow_discovery_row_count")
    else:
        reasons.append("modpow_discovery_missing")
    for function, filename, kind in (
            ("add_minutes", "holdout17.jsonl", "time"),
            ("add_minutes", "holdout19.jsonl", "time"),
            ("weekday_of", "holdout18.jsonl", "date"),
            ("weekday_of", "holdout20.jsonl", "date"),
            ("gcd", "holdout21.jsonl", "gcd"),
            ("collatz_steps", "holdout22.jsonl", "collatz"),
            ("fib", "holdout23.jsonl", "fibonacci"),
            ("factorial", "holdout24.jsonl", "factorial"),
            ("prime_count", "holdout25.jsonl", "prime"),
            ("mod_pow", "holdout26.jsonl", "modpow")):
        if function not in tools:
            reasons.append(f"tool_missing:{function}")
            checks[filename] = None
            continue
        path = data_dir / filename
        if not path.is_file():
            reasons.append(f"{filename}_missing")
            checks[filename] = None
            continue
        result = holdout_rows(path, kind, function, tools)
        route_rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            routed = route_accepted_tool(row["prompt"], tools)
            route_rows.append(bool(
                routed.get("handled") and
                routed.get("answer") == row["answer"]))
        checks[filename] = {"passed": result["passed"],
                            "total": result["total"],
                            "route_passed": sum(route_rows)}
        if result["passed"] != 100 or result["total"] != 100:
            reasons.append(f"{filename}_not_100")
        if len(route_rows) != 100 or sum(route_rows) != 100:
            reasons.append(f"{filename}_route_not_100")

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

    locale_info = {}
    for item in packaged:
        if item["function"] != "weekday_of":
            continue
        locale_info = {
            "static": locale_static_issues(item["code"]),
            "probe": locale_probe(item["code"]),
        }
        if locale_info["static"]:
            reasons.append("locale_static:" + ",".join(locale_info["static"]))
        if locale_info["probe"].get("available") and \
                not locale_info["probe"].get("ok"):
            reasons.append("locale_behavior")

    integration = {}
    if args.skip_chat_server:
        integration = {"skipped": True}
    else:
        try:
            from atomzero.chat_server import accepted_tool_answer
            for function, filename, kind in (
                    ("add_minutes", "holdout17.jsonl", "time"),
                    ("add_minutes", "holdout19.jsonl", "time"),
                    ("weekday_of", "holdout18.jsonl", "date"),
                    ("weekday_of", "holdout20.jsonl", "date"),
                    ("gcd", "holdout21.jsonl", "gcd"),
                    ("collatz_steps", "holdout22.jsonl", "collatz"),
                    ("fib", "holdout23.jsonl", "fibonacci"),
                    ("factorial", "holdout24.jsonl", "factorial"),
                    ("prime_count", "holdout25.jsonl", "prime"),
                    ("mod_pow", "holdout26.jsonl", "modpow")):
                if function not in tools:
                    continue
                path = ROOT / "data" / "skills_v26" / filename
                if not path.is_file():
                    reasons.append(f"chat_server_route_missing:{function}")
                    continue
                row = json.loads(path.read_text(encoding="utf-8")
                                 .splitlines()[0])
                routed = accepted_tool_answer(row["prompt"])
                integration[filename] = bool(
                    routed and routed.get("text") == row["answer"])
                if not integration[filename]:
                    reasons.append(f"chat_server_route_failed:{function}")
        except Exception as exc:
            reasons.append(f"chat_server_import_failed:{type(exc).__name__}")
            integration["error"] = str(exc)

    payload = {
        "tools": [item["name"] for item in packaged],
        "holdouts": checks,
        "chat14_overrouted": overrouted,
        "v25": v25,
        "locale": locale_info,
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
                       "locale", "chat_server", "all_passed", "reasons")},
                     indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
