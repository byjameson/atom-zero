"""Gate the v26 day-of-week tool-adapter stage and product regression.

Checks: failure cluster measured, accepted proposal with hidden tests, registry
provenance, fresh holdout18 reuse, packaged product route on holdout17 and
holdout18, v25 exact-skill non-regression, and no over-routing on chat holdout14.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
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
from research.date_tool_tests import HIDDEN, PUBLIC, VALIDATION  # noqa: E402
from research.skill_v24_router import matrix_report  # noqa: E402
from research.skill_v25_probes import PROBES  # noqa: E402
from research.tool_loop_v26_dates import INITIAL_PROMPT  # noqa: E402
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    run_tests,
    static_check,
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def locale_static_issues(code: str) -> list[str]:
    """Reject weekday code that depends on the process locale."""
    issues = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return ["syntax"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "strftime":
            issues.append("strftime")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and "%A" in node.value:
            issues.append("%A")
        if isinstance(node, ast.FormattedValue) and node.format_spec is not None:
            if any(isinstance(item, (ast.Name, ast.BinOp, ast.FormattedValue))
                   for item in ast.walk(node.format_spec)):
                issues.append("dynamic_format_spec")
    return sorted(set(issues))


LOCALE_HARNESS = r"""
import json
import locale
import sys

data = json.load(sys.stdin)
try:
    locale.setlocale(locale.LC_TIME, "tr_TR.UTF-8")
except Exception as exc:
    print(json.dumps({"available": False, "error": type(exc).__name__}))
    sys.exit(0)
try:
    namespace = {}
    exec(compile(data["code"], "<locale-probe>", "exec"), namespace)
    value = namespace["weekday_of"]("2026-12-13")
except Exception as exc:
    print(json.dumps({"available": True, "ok": False,
                      "error": f"{type(exc).__name__}: {exc}"}))
    sys.exit(0)
print(json.dumps({"available": True, "ok": value == "Sunday",
                  "value": value}))
"""


def locale_probe(code: str, timeout: int = 15) -> dict:
    proc = subprocess.run(
        [sys.executable, "-I", "-c", LOCALE_HARNESS],
        input=json.dumps({"code": code}), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)
    if proc.returncode != 0:
        return {"available": True, "ok": False,
                "error": (proc.stderr or proc.stdout)[-300:]}
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"available": True, "ok": False,
                "error": "bad locale probe output"}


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
        elif kind == "date":
            value = re.findall(r"(\d{4}-\d{2}-\d{2})", row["prompt"])[0]
            got = tools[function]["fn"](value)
        elif kind == "gcd":
            match = re.search(
                r"greatest common divisor of (\d+) and (\d+)",
                row["prompt"])
            got = tools[function]["fn"](int(match.group(1)),
                                        int(match.group(2)))
        elif kind == "collatz":
            match = re.search(r"Collatz steps does (\d+)", row["prompt"])
            got = tools[function]["fn"](int(match.group(1)))
        elif kind == "fibonacci":
            match = re.search(r"What is F\((\d+)\)", row["prompt"])
            got = tools[function]["fn"](int(match.group(1)))
        elif kind == "prime":
            match = re.search(r"up to (\d+)", row["prompt"])
            got = tools[function]["fn"](int(match.group(1)))
        elif kind == "modpow":
            match = re.search(r"What is (\d+)\^(\d+) mod (\d+)",
                              row["prompt"])
            got = tools[function]["fn"](int(match.group(1)),
                                       int(match.group(2)),
                                       int(match.group(3)))
        else:
            match = re.search(r"What is (\d+) factorial", row["prompt"])
            got = tools[function]["fn"](int(match.group(1)))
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
        path = data / filename
        if not path.is_file():
            skills[label] = {"total": 0, "passed": 0, "wrong": 0,
                             "parsed": 0}
            continue
        rows = load_jsonl(path)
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

    loop_path = Path(args.loop)
    if not loop_path.is_file():
        print(json.dumps({"all_passed": False,
                          "reasons": ["loop_missing"]}, indent=2))
        return 1
    loop = json.loads(loop_path.read_text(encoding="utf-8"))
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

    data_dir = ROOT / "data" / "skills_v26"
    holdout_path = data_dir / "holdout18.jsonl"
    discovery_path = data_dir / "date_discovery.jsonl"
    manifest_path = data_dir / "holdout18_manifest.json"
    data_hashes = {}
    if not holdout_path.is_file() or not discovery_path.is_file() or \
            not manifest_path.is_file():
        reasons.append("holdout18_data_missing")
    else:
        data_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        data_hashes = {"holdout18": sha256_file(holdout_path),
                       "discovery": sha256_file(discovery_path)}
        if data_hashes["holdout18"] != \
                (data_manifest.get("holdout18") or {}).get("sha256"):
            reasons.append("holdout18_hash_mismatch")
        if data_hashes["discovery"] != \
                (data_manifest.get("discovery") or {}).get("sha256"):
            reasons.append("discovery_hash_mismatch")
        if len(load_jsonl(holdout_path)) != 100:
            reasons.append("holdout18_row_count")
        if len(load_jsonl(discovery_path)) != 20:
            reasons.append("discovery_row_count")
        h17_path = data_dir / "holdout17.jsonl"
        h17_manifest_path = data_dir / "holdout17_manifest.json"
        if not h17_path.is_file() or not h17_manifest_path.is_file():
            reasons.append("holdout17_data_missing")
        else:
            h17_manifest = json.loads(
                h17_manifest_path.read_text(encoding="utf-8"))
            if sha256_file(h17_path) != h17_manifest.get("sha256"):
                reasons.append("holdout17_hash_mismatch")
            if len(load_jsonl(h17_path)) != 100:
                reasons.append("holdout17_row_count")

    registry = ToolRegistry.from_dir(args.registry)
    entry = registry.get("date_weekday")
    rerun = None
    locale_info = {}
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
        if provenance.get("prompt_sha256") != hashlib.sha256(
                INITIAL_PROMPT.encode()).hexdigest():
            reasons.append("provenance_initial_prompt_mismatch")
        if accepted is not None and provenance.get(
                "accepted_prompt_sha256") != hashlib.sha256(
                accepted["prompt"].encode()).hexdigest():
            reasons.append("provenance_accepted_prompt_mismatch")
        if accepted is not None and entry.get("code") != accepted.get("code"):
            reasons.append("registry_code_mismatch")
        if entry.get("tests", {}).get("hidden_sha256") != expected_hidden:
            reasons.append("hidden_test_hash_mismatch")
        if "strftime" in entry.get("code", "") or \
                "%A" in entry.get("code", ""):
            reasons.append("locale_dependent_weekday")
        locale_info = {
            "static": locale_static_issues(entry["code"]),
            "probe": locale_probe(entry["code"]),
        }
        if locale_info["static"]:
            reasons.append("locale_static:" + ",".join(locale_info["static"]))
        if locale_info["probe"].get("available") and \
                not locale_info["probe"].get("ok"):
            reasons.append("locale_behavior")
        if data_hashes:
            if provenance.get("holdout18_sha256") != data_hashes["holdout18"]:
                reasons.append("provenance_holdout18_hash_mismatch")
            if provenance.get("discovery_sha256") != data_hashes["discovery"]:
                reasons.append("provenance_discovery_hash_mismatch")
        train_path = (ROOT / "data" / "tool_adapter_v26_dates"
                      / "train_mix.jsonl")
        if not train_path.is_file() or provenance.get(
                "train_mix_sha256") != sha256_file(train_path):
            reasons.append("provenance_train_mix_hash_mismatch")
        try:
            static_check(entry["code"], "weekday_of")
            rerun = {
                "public": run_tests(entry["code"], PUBLIC,
                                    function="weekday_of"),
                "validation": run_tests(entry["code"], VALIDATION,
                                        function="weekday_of"),
                "hidden": run_tests(entry["code"], HIDDEN,
                                    function="weekday_of"),
            }
            for name, expected in (("public", 6), ("validation", 6),
                                   ("hidden", len(HIDDEN))):
                result = rerun[name]
                if result.get("passed") != expected or \
                        result.get("total") != expected:
                    reasons.append(f"rerun_{name}_failed")
        except ToolSandboxError as exc:
            reasons.append(f"rerun_sandbox_error:{exc}")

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

    try:
        tools = load_tools()
    except Exception as exc:
        reasons.append(f"product_tools_error:{type(exc).__name__}")
        tools = {}
    for function in ("add_minutes", "weekday_of"):
        if function not in tools:
            reasons.append(f"product_tool_missing:{function}")
    product = {}
    h17_path = ROOT / "data" / "skills_v26" / "holdout17.jsonl"
    h18_path = ROOT / "data" / "skills_v26" / "holdout18.jsonl"
    if "add_minutes" in tools and h17_path.is_file():
        product["holdout17"] = holdout_rows(
            h17_path, "time", "add_minutes", tools)
        if product["holdout17"]["passed"] != 100 or \
                product["holdout17"]["total"] != 100:
            reasons.append("product_holdout17_not_100")
    elif "add_minutes" in tools:
        reasons.append("product_holdout17_missing")
    if "weekday_of" in tools and h18_path.is_file():
        product["holdout18"] = holdout_rows(
            h18_path, "date", "weekday_of", tools)
        if product["holdout18"]["passed"] != 100 or \
                product["holdout18"]["total"] != 100:
            reasons.append("product_holdout18_not_100")
    elif "weekday_of" in tools:
        reasons.append("product_holdout18_missing")

    overrouted = []
    for case in H14:
        routed = route_accepted_tool(case["prompt"], tools)
        if routed["handled"]:
            overrouted.append({"id": case["id"], "prompt": case["prompt"]})
    if overrouted:
        reasons.append("product_overrouting")

    package_path = ROOT / "src" / "atomzero" / "accepted_tools.json"
    if "weekday_of" in tools and entry is not None:
        if not package_path.is_file():
            reasons.append("product_package_missing")
        else:
            packaged = next((item for item in json.loads(
                package_path.read_text(encoding="utf-8"))["tools"]
                if item["function"] == "weekday_of"), None)
            if packaged is None or packaged["code"] != entry["code"]:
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
        "data_hashes": data_hashes,
        "sandbox_rerun": rerun,
        "locale": locale_info,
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
