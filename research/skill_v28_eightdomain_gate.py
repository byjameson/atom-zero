"""Gate the v32 eight-domain adapter stage (time + date + GCD + Collatz + Fibonacci + factorial + prime counting + modular exponentiation)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.accepted_tools import (  # noqa: E402
    _compile,
    load_tools,
    route_accepted_tool,
)
from atomzero.tool_registry import ToolRegistry, code_sha256  # noqa: E402
from research import collatz_tool_tests as collatz_tests  # noqa: E402
from research import date_tool_tests as date_tests  # noqa: E402
from research import factorial_tool_tests as factorial_tests  # noqa: E402
from research import prime_tool_tests as prime_tests  # noqa: E402
from research import modpow_tool_tests as modpow_tests  # noqa: E402
from research import fibonacci_tool_tests as fibonacci_tests  # noqa: E402
from research import gcd_tool_tests as gcd_tests  # noqa: E402
from research import time_tool_tests as time_tests  # noqa: E402
from research.adapter_hash import adapter_bundle_sha256  # noqa: E402
from research.chat_quality_holdout14 import CASES as H14  # noqa: E402
from research.skill_v26_date_gate import (  # noqa: E402
    locale_probe,
    locale_static_issues,
    v25_report,
)
from research.skill_v26_multitool_gate import (  # noqa: E402
    load_jsonl,
    route_holdout,
    sha256_file,
)
from research.tool_loop_v26 import INITIAL_PROMPT as TIME_PROMPT  # noqa: E402
from research.tool_loop_v26_dates import INITIAL_PROMPT as DATE_PROMPT  # noqa: E402
from research.tool_loop_v26_fivedomain import FIB_PROMPT  # noqa: E402
from research.tool_loop_v26_fourdomain import COLLATZ_PROMPT  # noqa: E402
from research.tool_loop_v26_sixdomain import FACT_PROMPT  # noqa: E402
from research.tool_loop_v28_eightdomain import MODPOW_PROMPT  # noqa: E402
from research.tool_loop_v28_eightdomain import PRIME_PROMPT  # noqa: E402
from research.tool_loop_v26_threedomain import GCD_PROMPT  # noqa: E402
from research.tool_sandbox import (  # noqa: E402
    ToolSandboxError,
    run_tests,
    static_check,
)

STAGE = "eight-domain-adapter"
EXPECTED_HIDDEN = 28
EXPECTED_TRAIN_MIX_SHA = (
    "02d6d36d8f03912f628a0499510d568c54d219c77c5a0cec557a923daff3f245")
DOMAINS = {
    "time": {
        "function": "add_minutes",
        "registry_name": "oct_time_add_minutes",
        "holdout": "holdout19", "filename": "holdout19.jsonl",
        "public": time_tests.PUBLIC,
        "validation": time_tests.VALIDATION,
        "hidden": time_tests.HIDDEN,
        "prompt": TIME_PROMPT, "kind": "time",
    },
    "date": {
        "function": "weekday_of",
        "registry_name": "oct_date_weekday",
        "holdout": "holdout20", "filename": "holdout20.jsonl",
        "public": date_tests.PUBLIC,
        "validation": date_tests.VALIDATION,
        "hidden": date_tests.HIDDEN,
        "prompt": DATE_PROMPT, "kind": "date",
    },
    "gcd": {
        "function": "gcd",
        "registry_name": "oct_gcd_integer",
        "holdout": "holdout21", "filename": "holdout21.jsonl",
        "public": gcd_tests.PUBLIC,
        "validation": gcd_tests.VALIDATION,
        "hidden": gcd_tests.HIDDEN,
        "prompt": GCD_PROMPT, "kind": "gcd",
    },
    "collatz": {
        "function": "collatz_steps",
        "registry_name": "oct_collatz_steps",
        "holdout": "holdout22", "filename": "holdout22.jsonl",
        "public": collatz_tests.PUBLIC,
        "validation": collatz_tests.VALIDATION,
        "hidden": collatz_tests.HIDDEN,
        "prompt": COLLATZ_PROMPT, "kind": "collatz",
    },
    "fibonacci": {
        "function": "fib",
        "registry_name": "oct_fibonacci_integer",
        "holdout": "holdout23", "filename": "holdout23.jsonl",
        "public": fibonacci_tests.PUBLIC,
        "validation": fibonacci_tests.VALIDATION,
        "hidden": fibonacci_tests.HIDDEN,
        "prompt": FIB_PROMPT, "kind": "fibonacci",
    },
    "factorial": {
        "function": "factorial",
        "registry_name": "oct_factorial_integer",
        "holdout": "holdout24", "filename": "holdout24.jsonl",
        "public": factorial_tests.PUBLIC,
        "validation": factorial_tests.VALIDATION,
        "hidden": factorial_tests.HIDDEN,
        "prompt": FACT_PROMPT, "kind": "factorial",
    },
    "prime": {
        "function": "prime_count",
        "registry_name": "oct_prime_count",
        "holdout": "holdout25", "filename": "holdout25.jsonl",
        "public": prime_tests.PUBLIC,
        "validation": prime_tests.VALIDATION,
        "hidden": prime_tests.HIDDEN,
        "prompt": PRIME_PROMPT, "kind": "prime",
    },
    "modpow": {
        "function": "mod_pow",
        "registry_name": "oct_mod_pow",
        "holdout": "holdout26", "filename": "holdout26.jsonl",
        "public": modpow_tests.PUBLIC,
        "validation": modpow_tests.VALIDATION,
        "hidden": modpow_tests.HIDDEN,
        "prompt": MODPOW_PROMPT, "kind": "mod_pow",
    },
}


def build_tools(registry: ToolRegistry) -> dict[str, dict]:
    tools = {}
    for spec in DOMAINS.values():
        entry = registry.get(spec["registry_name"])
        if entry is None or entry.get("status") != "accepted":
            continue
        item = {
            "name": entry["name"], "function": spec["function"],
            "version": entry.get("version", 1), "code": entry["code"],
            "code_sha256": entry["code_sha256"],
            "provenance": dict(entry.get("provenance") or {}),
        }
        tools[spec["function"]] = _compile(item)
    return tools


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop", default=str(
        ROOT / "research" / "results" / "skill_v28_eightdomain_loop.json"))
    parser.add_argument("--registry", default=str(
        ROOT / "data" / "tool_registry_eightdomain"))
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "eightdomain_adapter_v28" / "adapter"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except Exception as exc:
        payload = {"all_passed": False,
                   "reasons": [f"gate_exception:{type(exc).__name__}"],
                   "error": str(exc)}
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8")
        print(json.dumps(payload, indent=2))
        return 1


def _run(args) -> int:
    loop_path = Path(args.loop)
    if not loop_path.is_file():
        payload = {"all_passed": False, "reasons": ["loop_missing"]}
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, indent=2) + "\n",
                       encoding="utf-8")
        print(json.dumps(payload, indent=2))
        return 1
    loop = json.loads(loop_path.read_text(encoding="utf-8"))
    reasons: list[str] = []
    if loop.get("stage") != STAGE:
        reasons.append(f"stage_mismatch:{loop.get('stage')}")
    if "eight-domain" not in str(loop.get("adapter", "")):
        reasons.append("adapter_label_mismatch")

    train_mix = ROOT / "data" / "tool_adapter_v28_eightdomain" / "train_mix.jsonl"
    train_sha = sha256_file(train_mix) if train_mix.is_file() else None
    if not train_sha:
        reasons.append("train_mix_missing")
    elif train_sha != EXPECTED_TRAIN_MIX_SHA:
        reasons.append("train_mix_frozen_hash_mismatch")
    elif loop.get("train_mix_sha256") != train_sha:
        reasons.append("train_mix_loop_hash_mismatch")
    train_manifest = train_mix.parent / "manifest.json"
    if not train_manifest.is_file():
        reasons.append("train_mix_manifest_missing")
    else:
        manifest = json.loads(train_manifest.read_text(encoding="utf-8"))
        if manifest.get("sha256") != train_sha:
            reasons.append("train_mix_manifest_hash_mismatch")
        if manifest.get("rows") != 870:
            reasons.append("train_mix_manifest_rows")
        if manifest.get("modpow_rows") != 300:
            reasons.append("train_mix_manifest_modpow_rows")
    if train_mix.is_file():
        mix_rows = load_jsonl(train_mix)
        if len(mix_rows) != 870:
            reasons.append("train_mix_rows")
        sources = Counter(row.get("source") for row in mix_rows)
        for source, expected in (("modpow_tool", 300), ("time_tool", 60),
                                 ("date_tool", 60), ("gcd_tool", 60),
                                 ("collatz_tool", 60), ("fibonacci_tool", 60),
                                 ("factorial_tool", 60), ("prime_tool", 60),
                                 ("small_tool", 150)):
            if sources.get(source) != expected:
                reasons.append(f"train_mix_{source}")
        blocked_triples = set()
        for filename in ("holdout26.jsonl", "modpow_discovery.jsonl"):
            for row in load_jsonl(ROOT / "data" / "skills_v26" / filename):
                match = re.search(r"What is (\d+)\^(\d+) mod (\d+)",
                                  row["prompt"])
                if match:
                    blocked_triples.add(tuple(int(part)
                                              for part in match.groups()))
        for row in mix_rows:
            if row.get("source") != "modpow_tool":
                continue
            prompt = row["messages"][0]["content"]
            match = re.search(r"Example: (\d+)\^(\d+) mod (\d+) ->", prompt)
            if match and tuple(int(part) for part in match.groups()) in \
                    blocked_triples:
                reasons.append("train_mix_modpow_value_leak")
        trained_triples = set()
        for row in mix_rows:
            if row.get("source") != "modpow_tool":
                continue
            match = re.search(r"Example: (\d+)\^(\d+) mod (\d+) ->",
                              row["messages"][0]["content"])
            if match:
                trained_triples.add(tuple(int(part)
                                          for part in match.groups()))
        hidden_triples = {tuple(case["args"]) for case in modpow_tests.HIDDEN}
        supervised_triples = {tuple(case["args"]) for case in
                              modpow_tests.PUBLIC + modpow_tests.VALIDATION}
        if trained_triples and (
                max(t[0] for t in trained_triples) > 50 or
                max(t[1] for t in trained_triples) > 200 or
                max(t[2] for t in trained_triples) > 1000):
            reasons.append("train_mix_modpow_value_range")
        if supervised_triples & trained_triples:
            reasons.append("modpow_public_validation_train_overlap")
        if hidden_triples & blocked_triples:
            reasons.append("modpow_hidden_holdout_overlap")
        if hidden_triples & trained_triples:
            reasons.append("modpow_hidden_train_overlap")
        if supervised_triples & blocked_triples:
            reasons.append("modpow_public_validation_holdout_overlap")
        if hidden_triples & supervised_triples:
            reasons.append("modpow_hidden_supervised_overlap")
    adapter_sha = adapter_bundle_sha256(Path(args.adapter))
    if not adapter_sha:
        reasons.append("adapter_file_missing")
    elif loop.get("adapter_sha256") != adapter_sha:
        reasons.append("adapter_file_hash_mismatch")

    data = ROOT / "data" / "skills_v26"
    data_hashes = {}
    multi_manifest_path = data / "multitool_holdouts_manifest.json"
    three_manifest_path = data / "threedomain_holdouts_manifest.json"
    four_manifest_path = data / "fourdomain_holdouts_manifest.json"
    five_manifest_path = data / "fivedomain_holdouts_manifest.json"
    six_manifest_path = data / "sixdomain_holdouts_manifest.json"
    seven_manifest_path = data / "sevendomain_holdouts_manifest.json"
    eight_manifest_path = data / "eightdomain_holdouts_manifest.json"
    if not multi_manifest_path.is_file() or not three_manifest_path.is_file() \
            or not four_manifest_path.is_file() \
            or not five_manifest_path.is_file() \
            or not six_manifest_path.is_file() \
            or not seven_manifest_path.is_file() \
            or not eight_manifest_path.is_file():
        reasons.append("holdout_manifest_missing")
    else:
        multi_manifest = json.loads(
            multi_manifest_path.read_text(encoding="utf-8"))
        three_manifest = json.loads(
            three_manifest_path.read_text(encoding="utf-8"))
        four_manifest = json.loads(
            four_manifest_path.read_text(encoding="utf-8"))
        five_manifest = json.loads(
            five_manifest_path.read_text(encoding="utf-8"))
        six_manifest = json.loads(
            six_manifest_path.read_text(encoding="utf-8"))
        seven_manifest = json.loads(
            seven_manifest_path.read_text(encoding="utf-8"))
        eight_manifest = json.loads(
            eight_manifest_path.read_text(encoding="utf-8"))
        manifests = {
            "holdout19": ("holdout19.jsonl",
                          multi_manifest.get("holdout19") or {}),
            "holdout20": ("holdout20.jsonl",
                          multi_manifest.get("holdout20") or {}),
            "holdout21": ("holdout21.jsonl",
                          three_manifest.get("holdout21") or {}),
            "holdout22": ("holdout22.jsonl",
                          four_manifest.get("holdout22") or {}),
            "holdout23": ("holdout23.jsonl",
                          five_manifest.get("holdout23") or {}),
            "holdout24": ("holdout24.jsonl",
                          six_manifest.get("holdout24") or {}),
            "holdout25": ("holdout25.jsonl",
                          seven_manifest.get("holdout25") or {}),
            "holdout26": ("holdout26.jsonl",
                          eight_manifest.get("holdout26") or {}),
        }
        for key, (filename, expected) in manifests.items():
            path = data / filename
            if not path.is_file():
                reasons.append(f"{key}_missing")
                continue
            data_hashes[key] = sha256_file(path)
            if data_hashes[key] != expected.get("sha256"):
                reasons.append(f"{key}_hash_mismatch")
            if expected.get("rows") != 100:
                reasons.append(f"{key}_manifest_rows")
            if len(load_jsonl(path)) != 100:
                reasons.append(f"{key}_row_count")
        discovery_path = data / "gcd_discovery.jsonl"
        discovery_expected = three_manifest.get("gcd_discovery") or {}
        if not discovery_path.is_file():
            reasons.append("gcd_discovery_missing")
        else:
            data_hashes["gcd_discovery"] = sha256_file(discovery_path)
            if data_hashes["gcd_discovery"] != discovery_expected.get(
                    "sha256"):
                reasons.append("gcd_discovery_hash_mismatch")
            if discovery_expected.get("rows") != 20:
                reasons.append("gcd_discovery_manifest_rows")
        collatz_discovery = data / "collatz_discovery.jsonl"
        collatz_expected = four_manifest.get("collatz_discovery") or {}
        if not collatz_discovery.is_file():
            reasons.append("collatz_discovery_missing")
        else:
            data_hashes["collatz_discovery"] = sha256_file(collatz_discovery)
            if data_hashes["collatz_discovery"] != collatz_expected.get(
                    "sha256"):
                reasons.append("collatz_discovery_hash_mismatch")
            if collatz_expected.get("rows") != 20:
                reasons.append("collatz_discovery_manifest_rows")
            if len(load_jsonl(collatz_discovery)) != 20:
                reasons.append("collatz_discovery_row_count")
        fib_discovery = data / "fibonacci_discovery.jsonl"
        fib_expected = five_manifest.get("fibonacci_discovery") or {}
        if not fib_discovery.is_file():
            reasons.append("fibonacci_discovery_missing")
        else:
            data_hashes["fibonacci_discovery"] = sha256_file(fib_discovery)
            if data_hashes["fibonacci_discovery"] != fib_expected.get(
                    "sha256"):
                reasons.append("fibonacci_discovery_hash_mismatch")
            if fib_expected.get("rows") != 20:
                reasons.append("fibonacci_discovery_manifest_rows")
            if len(load_jsonl(fib_discovery)) != 20:
                reasons.append("fibonacci_discovery_row_count")
        fact_discovery = data / "factorial_discovery.jsonl"
        fact_expected = six_manifest.get("factorial_discovery") or {}
        if not fact_discovery.is_file():
            reasons.append("factorial_discovery_missing")
        else:
            data_hashes["factorial_discovery"] = sha256_file(fact_discovery)
            if data_hashes["factorial_discovery"] != fact_expected.get(
                    "sha256"):
                reasons.append("factorial_discovery_hash_mismatch")
            if fact_expected.get("rows") != 20:
                reasons.append("factorial_discovery_manifest_rows")
            if len(load_jsonl(fact_discovery)) != 20:
                reasons.append("factorial_discovery_row_count")
        prime_discovery = data / "prime_discovery.jsonl"
        prime_expected = seven_manifest.get("prime_discovery") or {}
        if not prime_discovery.is_file():
            reasons.append("prime_discovery_missing")
        else:
            data_hashes["prime_discovery"] = sha256_file(prime_discovery)
            if data_hashes["prime_discovery"] != prime_expected.get(
                    "sha256"):
                reasons.append("prime_discovery_hash_mismatch")
            if prime_expected.get("rows") != 20:
                reasons.append("prime_discovery_manifest_rows")
            if len(load_jsonl(prime_discovery)) != 20:
                reasons.append("prime_discovery_row_count")
        modpow_discovery = data / "modpow_discovery.jsonl"
        modpow_expected = eight_manifest.get("modpow_discovery") or {}
        if not modpow_discovery.is_file():
            reasons.append("modpow_discovery_missing")
        else:
            data_hashes["modpow_discovery"] = sha256_file(modpow_discovery)
            if data_hashes["modpow_discovery"] != modpow_expected.get(
                    "sha256"):
                reasons.append("modpow_discovery_hash_mismatch")
            if modpow_expected.get("rows") != 20:
                reasons.append("modpow_discovery_manifest_rows")
            if len(load_jsonl(modpow_discovery)) != 20:
                reasons.append("modpow_discovery_row_count")
    for label, filename in (("holdout17", "holdout17.jsonl"),
                            ("holdout18", "holdout18.jsonl")):
        path = data / filename
        manifest_file = data / f"{label}_manifest.json"
        if not path.is_file() or not manifest_file.is_file():
            reasons.append(f"{label}_missing")
            continue
        expected = json.loads(manifest_file.read_text(encoding="utf-8"))
        if label == "holdout18":
            expected = expected.get("holdout18") or {}
        data_hashes[label] = sha256_file(path)
        if data_hashes[label] != expected.get("sha256"):
            reasons.append(f"{label}_hash_mismatch")
        if len(load_jsonl(path)) != 100:
            reasons.append(f"{label}_row_count")

    registry = ToolRegistry.from_dir(args.registry)
    domain_results = {}
    reruns = {}
    locale_info = {}
    for name, spec in DOMAINS.items():
        domain = (loop.get("domains") or {}).get(name) or {}
        accepted = domain.get("accepted") is True
        if len(spec["hidden"]) != EXPECTED_HIDDEN:
            reasons.append(f"{name}_hidden_count_config")
        if not accepted:
            reasons.append(f"{name}_not_accepted")
        for test_name, expected in (("public", 6), ("validation", 6),
                                    ("hidden", EXPECTED_HIDDEN)):
            result = domain.get(test_name) or {}
            if result.get("passed") != expected or \
                    result.get("total") != expected:
                reasons.append(f"{name}_{test_name}_failed")
        holdout = domain.get("holdout") or {}
        if holdout.get("passed") != 100 or holdout.get("total") != 100:
            reasons.append(f"{name}_holdout_not_100")

        entry = registry.get(spec["registry_name"])
        if entry is None:
            reasons.append(f"{name}_registry_missing")
            continue
        provenance = entry.get("provenance") or {}
        if entry.get("status") != "accepted":
            reasons.append(f"{name}_registry_not_accepted")
        if provenance.get("stage") != STAGE:
            reasons.append(f"{name}_registry_stage")
        if provenance.get("domain") != name:
            reasons.append(f"{name}_registry_domain")
        if provenance.get("attempts", 0) < 1:
            reasons.append(f"{name}_provenance_missing")
        if provenance.get("hidden_tests") != EXPECTED_HIDDEN:
            reasons.append(f"{name}_provenance_hidden_count")
        if domain.get("code") != entry.get("code"):
            reasons.append(f"{name}_registry_code_mismatch")
        if provenance.get("holdout") != spec["holdout"]:
            reasons.append(f"{name}_provenance_holdout")
        if provenance.get("holdout_sha256") != data_hashes.get(
                spec["holdout"]):
            reasons.append(f"{name}_provenance_holdout_hash")
        if provenance.get("train_mix_sha256") != train_sha:
            reasons.append(f"{name}_provenance_train_mix")
        if provenance.get("adapter_sha256") != adapter_sha:
            reasons.append(f"{name}_adapter_sha")
        if provenance.get("prompt_sha256") != hashlib.sha256(
                spec["prompt"].encode()).hexdigest():
            reasons.append(f"{name}_initial_prompt_hash")
        accepted_prompt = domain.get("accepted_prompt")
        if not accepted_prompt or provenance.get(
                "accepted_prompt_sha256") != hashlib.sha256(
                accepted_prompt.encode()).hexdigest():
            reasons.append(f"{name}_accepted_prompt_hash")
        if entry.get("tests", {}).get("hidden_sha256") != code_sha256(
                json.dumps(spec["hidden"], sort_keys=True)):
            reasons.append(f"{name}_hidden_hash")
        try:
            static_check(entry["code"], spec["function"])
            reruns[name] = {
                key: run_tests(entry["code"], spec[key],
                               function=spec["function"])
                for key in ("public", "validation", "hidden")
            }
            for key, expected in (("public", 6), ("validation", 6),
                                  ("hidden", EXPECTED_HIDDEN)):
                result = reruns[name][key]
                if result.get("passed") != expected or \
                        result.get("total") != expected:
                    reasons.append(f"{name}_rerun_{key}")
        except ToolSandboxError as exc:
            reasons.append(f"{name}_rerun_sandbox:{exc}")
        if name == "date":
            locale_info = {
                "static": locale_static_issues(entry["code"]),
                "probe": locale_probe(entry["code"]),
            }
            if locale_info["static"]:
                reasons.append("locale_static:" + ",".join(
                    locale_info["static"]))
            if locale_info["probe"].get("available") and not \
                    locale_info["probe"].get("ok"):
                reasons.append("locale_behavior")

        domain_results[name] = {
            "function": spec["function"], "accepted": accepted,
            "attempts": domain.get("attempts"), "hidden": domain.get("hidden"),
            "holdout": None if not holdout else {
                "passed": holdout.get("passed"),
                "total": holdout.get("total")},
            "registry": {"status": entry.get("status"),
                         "code_sha256": entry.get("code_sha256")},
        }

    tools = build_tools(registry)
    for function in ("add_minutes", "weekday_of", "gcd", "collatz_steps",
                     "fib", "factorial", "prime_count", "mod_pow"):
        if function not in tools:
            reasons.append(f"tools_missing:{function}")
    product = {}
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
        path = data / filename
        if not path.is_file():
            reasons.append(f"product_{filename}_missing")
            continue
        result = route_holdout(path, kind, function, tools)
        product[filename] = {"passed": result["passed"],
                             "total": result["total"]}
        if result["passed"] != 100 or result["total"] != 100:
            reasons.append(f"product_{filename}_not_100")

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

    packaged = {}
    try:
        current = load_tools()
        for function, filename, kind in (
                ("add_minutes", "holdout17.jsonl", "time"),
                ("add_minutes", "holdout19.jsonl", "time"),
                ("weekday_of", "holdout18.jsonl", "date"),
                ("weekday_of", "holdout20.jsonl", "date"),
                ("gcd", "holdout21.jsonl", "gcd"),
                ("collatz_steps", "holdout22.jsonl", "collatz"),
                ("fib", "holdout23.jsonl", "fibonacci"),
                ("factorial", "holdout24.jsonl", "factorial"),
                ("prime_count", "holdout25.jsonl", "prime")):
            if function not in current:
                reasons.append(f"packaged_missing:{function}")
                continue
            path = data / filename
            if path.is_file():
                result = route_holdout(path, kind, function, current)
                packaged[filename] = {"passed": result["passed"],
                                      "total": result["total"]}
                if result["passed"] != 100 or result["total"] != 100:
                    reasons.append(f"packaged_{filename}_not_100")
    except Exception as exc:
        reasons.append(f"packaged_load_error:{type(exc).__name__}")

    payload = {
        "loop": loop.get("loop"), "stage": loop.get("stage"),
        "loop_sha256": sha256_file(loop_path),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "adapter": loop.get("adapter"), "adapter_sha256": adapter_sha,
        "train_mix_sha256": train_sha,
        "domains": domain_results, "data_hashes": data_hashes,
        "sandbox_rerun": reruns, "locale": locale_info, "product": product,
        "packaged_current": packaged, "chat14_overrouted": overrouted,
        "v25": v25, "all_passed": not reasons, "reasons": reasons,
        "verdict": ("eight-domain adapter stage passed" if not reasons
                    else "eight-domain adapter stage rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({key: payload[key] for key in
                      ("stage", "adapter", "domains", "product",
                       "packaged_current", "chat14_overrouted", "v25",
                       "all_passed", "reasons")}, indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
