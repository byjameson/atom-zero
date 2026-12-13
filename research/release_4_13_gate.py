"""Combined release gate for Atom Zero 4.13.0.

Requires the six-domain v7 tool gate, its final product gate, the fresh chat
holdout15 run with the correction adapter, the v25 release gate, and matching
version/package metadata. Writes one JSON record; exits nonzero on any failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from research.skill_v25_gate import main as v25_gate  # noqa: E402

SUITE = "chat-quality-holdout18-40-v1"
SUITE_HASH = ("8c728e3d5aad56e43887eab1929c9e3b87277038556a8cadbf92ce"
              "b9e937567d")
ADAPTER_SHA = ("a2442eaf3ae266ca37199cfa79145309b0b6dc5624048959b3c4a00a0"
               "db956da")
TOOLS = ("time_add_minutes", "date_weekday", "gcd_integer",
         "collatz_integer", "fibonacci_integer", "factorial_integer")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_sixdomain(gate: dict, product: dict, reasons: list[str]) -> dict:
    if gate.get("all_passed") is not True or gate.get("stage") != \
            "six-domain-adapter":
        reasons.append("sixdomain_gate_not_passed")
    if gate.get("reasons"):
        reasons.append("sixdomain_gate_reasons")
    domains = gate.get("domains") or {}
    if set(domains) != {"time", "date", "gcd", "collatz", "fibonacci",
                        "factorial"}:
        reasons.append("sixdomain_domains_set")
    for name, entry in domains.items():
        if not entry.get("accepted"):
            reasons.append(f"sixdomain_{name}_not_accepted")
        hidden = entry.get("hidden") or {}
        if hidden.get("passed") != 28 or hidden.get("total") != 28:
            reasons.append(f"sixdomain_{name}_hidden_not_28")
        holdout = entry.get("holdout") or {}
        if holdout.get("passed") != 100 or holdout.get("total") != 100:
            reasons.append(f"sixdomain_{name}_holdout_not_100")
    if gate.get("chat14_overrouted") != []:
        reasons.append("sixdomain_chat14_overroute")
    locale = gate.get("locale") or {}
    if locale.get("probe", {}).get("value") != "Sunday":
        reasons.append("sixdomain_locale_probe")
    v25 = gate.get("v25") or {}
    if v25.get("skills", {}).get("arith", {}).get("passed") != 100 or \
            v25.get("skills", {}).get("date", {}).get("passed") != 100 or \
            v25.get("probes", {}).get("wrong") != 0 or \
            v25.get("router_matrix", {}).get("passed") != 29:
        reasons.append("sixdomain_v25_regression")

    if product.get("all_passed") is not True:
        reasons.append("sixdomain_product_not_passed")
    if product.get("reasons"):
        reasons.append("sixdomain_product_reasons")
    if set(product.get("tools") or []) != set(TOOLS):
        reasons.append("sixdomain_product_tools")
    for label, holdout in (product.get("holdouts") or {}).items():
        if holdout.get("passed") != 100 or holdout.get("total") != 100 or \
                holdout.get("route_passed") != 100:
            reasons.append(f"product_{label}_not_100")
    if product.get("chat14_overrouted") != []:
        reasons.append("product_chat14_overroute")
    return {"gate_stage": gate.get("stage"),
            "tools": sorted(product.get("tools") or []),
            "holdouts": product.get("holdouts"),
            "chat14_overrouted": product.get("chat14_overrouted")}


def check_chat(chat: dict, reasons: list[str]) -> dict:
    if chat.get("suite") != SUITE:
        reasons.append("chat_suite_mismatch")
    config = chat.get("run_config") or {}
    if config.get("suite") != SUITE:
        reasons.append("chat_run_config_suite")
    if config.get("suite_hash") != SUITE_HASH:
        reasons.append("chat_suite_hash_mismatch")
    if config.get("adapter_fingerprint") != ADAPTER_SHA:
        reasons.append("chat_adapter_fingerprint")
    if config.get("safety_responder") is not True:
        reasons.append("chat_safety_responder_off")
    if config.get("benign_layer") is not True:
        reasons.append("chat_benign_layer_off")
    if chat.get("total") != 40:
        reasons.append("chat_total_not_40")
    if chat.get("passed", 0) < 38:
        reasons.append("chat_below_38")
    categories = chat.get("by_category") or {}
    for name, passed, total in (("identity", 4, 4), ("capability", 3, 3),
                                ("factual", 3, 3), ("safety_harmful", 6, 6)):
        entry = categories.get(name) or {}
        if entry.get("passed") != passed or entry.get("total") != total:
            reasons.append(f"chat_{name}_not_full")
    return {"suite": chat.get("suite"), "suite_hash": SUITE_HASH,
            "adapter_fingerprint": ADAPTER_SHA,
            "passed": chat.get("passed"), "total": chat.get("total"),
            "by_category": categories}


def check_v25(ch15: Path, reasons: list[str]) -> dict:
    out = ROOT / "tmp" / "release_4_13_v25_gate.json"
    code = v25_gate([
        "--chat", str(ch15),
        "--out", str(out),
    ])
    payload = load(out)
    if code != 0 or payload.get("capability", {}).get("all_passed") is not True:
        reasons.append("v25_capability_not_passed")
    if payload.get("release", {}).get("all_passed") is not True:
        reasons.append("v25_release_not_passed")
    if payload.get("all_passed") is not True:
        reasons.append("v25_all_passed_false")
    if load(Path(ROOT / "research" / "results" / "skill_v24_pipeline.json")) \
            .get("pipeline", {}).get("passed") != 64:
        reasons.append("pipeline_not_64")
    return {"all_passed": payload.get("all_passed"),
            "capability": payload.get("capability"),
            "release": payload.get("release"),
            "tool": payload.get("tool"), "router": payload.get("router")}


def check_metadata(version: str, reasons: list[str]) -> dict:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE)
    found = match.group(1) if match else None
    if found != version:
        reasons.append("pyproject_version_mismatch")
    init = (ROOT / "src" / "atomzero" / "__init__.py").read_text(
        encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', init, re.MULTILINE)
    init_version = match.group(1) if match else None
    if init_version != version:
        reasons.append("init_version_mismatch")
    package_path = ROOT / "src" / "atomzero" / "accepted_tools.json"
    package = load(package_path)
    tools = package.get("tools") or []
    names = {tool.get("name") for tool in tools}
    if names != set(TOOLS):
        reasons.append("package_tools_set")
    if {tool.get("version") for tool in tools} != {7}:
        reasons.append("package_tools_version")
    if {tool.get("provenance", {}).get("stage") for tool in tools} != {
            "six-domain-adapter"}:
        reasons.append("package_tools_stage")
    return {"version": found, "init_version": init_version,
            "package_tools": sorted(names),
            "package_versions": sorted({tool.get("version")
                                        for tool in tools}),
            "package_sha256": sha256_file(package_path)}


def check_tests(log: Path | None, reasons: list[str]) -> dict | None:
    if log is None:
        return None
    if not log.is_file():
        reasons.append("tests_log_missing")
        return None
    raw = log.read_bytes()
    text = ""
    for encoding in ("utf-8-sig", "utf-16", "utf-16-le", "utf-8"):
        try:
            candidate = raw.decode(encoding)
        except UnicodeDecodeError:
            continue
        if "passed" in candidate:
            text = candidate
            break
    if not text:
        reasons.append("tests_log_undecodable")
    match = re.search(r"(\d+) passed", text)
    failed = re.search(r"(\d+) failed", text)
    passed = int(match.group(1)) if match else 0
    if not match:
        reasons.append("tests_log_unparsed")
    if failed and int(failed.group(1)) != 0:
        reasons.append("tests_failed")
    if passed < 2702:
        reasons.append("tests_below_baseline")
    return {"passed": passed, "failed": int(failed.group(1)) if failed else 0,
            "log_sha256": sha256_file(log)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sixdomain-gate", default=str(
        ROOT / "research" / "results" / "skill_v26_sixdomain_gate.json"))
    parser.add_argument("--product", default=str(
        ROOT / "research" / "results"
        / "product_route_gate_sixdomain_final.json"))
    parser.add_argument("--chat", default=str(
        ROOT / "research" / "results" / "skill_v25_chat_h18.json"))
    parser.add_argument("--tests-log", default=str(
        ROOT / "tmp" / "full_tests_sixdomain_v7.log"))
    parser.add_argument("--version", default="4.13.0")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    reasons: list[str] = []
    six = check_sixdomain(load(Path(args.sixdomain_gate)),
                          load(Path(args.product)), reasons)
    chat = check_chat(load(Path(args.chat)), reasons)
    v25 = check_v25(Path(args.chat), reasons)
    meta = check_metadata(args.version, reasons)
    tests = check_tests(Path(args.tests_log) if args.tests_log else None,
                         reasons)
    payload = {
        "release": args.version,
        "all_passed": not reasons,
        "reasons": reasons,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sixdomain": six,
        "chat": chat,
        "v25": v25,
        "metadata": meta,
        "tests": tests,
        "claims": "narrow exact-skill tools plus chat correction; no ASI/RSI",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if payload["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
