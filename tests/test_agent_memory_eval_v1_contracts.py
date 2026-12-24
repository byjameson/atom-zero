"""Contract tests for the frozen Agent Memory Gate V1 eval harness."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "research" / "agent_memory_eval.py"
BASELINE_PATH = ROOT / "research" / "results" / "agent_memory_v1_baseline.json"
MANIFEST_PATH = ROOT / "research" / "agent_memory_v1_eval_manifest.json"


def _load_eval():
    spec = importlib.util.spec_from_file_location(
        "agent_memory_eval_v1_contracts", EVAL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ev = _load_eval()


@pytest.fixture(scope="module")
def manifest() -> dict:
    return ev.load_manifest(MANIFEST_PATH)


@pytest.fixture(scope="module")
def golden_baseline() -> dict:
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fresh_baseline(manifest: dict) -> dict:
    return ev.run_arm("baseline", manifest, MANIFEST_PATH)


def _strip_timestamp(result: dict) -> dict:
    clean = copy.deepcopy(result)
    clean.pop("timestamp_utc", None)
    return clean


def test_manifest_fixtures_verify(manifest: dict) -> None:
    fixtures = ev.verify_manifest_fixtures(manifest, ROOT)
    assert set(fixtures) == {
        "build_log", "test_log", "deploy_log", "config_dump"}
    for fixture_id, spec in manifest["fixtures"].items():
        text = fixtures[fixture_id]
        assert len(text.splitlines()) == spec["lines"]
        assert text.splitlines()[spec["marker_line"] - 1] == spec["marker"]
        assert ev.estimate_tokens(text) == (len(text) + 3) // 4


def test_manifest_fixture_tamper_fails_closed(manifest: dict) -> None:
    tampered = copy.deepcopy(manifest)
    tampered["fixtures"]["build_log"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="sha256 mismatch"):
        ev.verify_manifest_fixtures(tampered, ROOT)


def test_token_estimator_is_frozen_chars_div_4_ceil() -> None:
    assert ev.estimate_tokens("") == 0
    assert ev.estimate_tokens("a") == 1
    assert ev.estimate_tokens("abcd") == 1
    assert ev.estimate_tokens("abcde") == 2
    sample = "x" * 4001
    assert ev.estimate_tokens(sample) == 1001
    assert manifest_estimator_id() == "chars_div_4_ceil"


def manifest_estimator_id() -> str:
    manifest = ev.load_manifest(MANIFEST_PATH)
    return manifest["token_estimator"]["id"]


def test_fresh_baseline_matches_committed_golden(
        fresh_baseline: dict, golden_baseline: dict) -> None:
    assert fresh_baseline["arm"] == "baseline"
    assert fresh_baseline["gate_id"] == golden_baseline["gate_id"]
    assert fresh_baseline["base_commit"] == golden_baseline["base_commit"]
    assert fresh_baseline["branch"] == golden_baseline["branch"]
    assert fresh_baseline["token_estimator"] == (
        golden_baseline["token_estimator"])
    assert fresh_baseline["limits"] == golden_baseline["limits"]
    assert fresh_baseline["thresholds"] == golden_baseline["thresholds"]
    assert fresh_baseline["frozen"] == golden_baseline["frozen"]
    assert fresh_baseline["scenarios"] == golden_baseline["scenarios"]
    assert fresh_baseline["gate_decision"]["decision"] == (
        "PENDING_INTEGRATION")
    env = fresh_baseline["environment"]
    assert env["network_used"] is False
    assert env["llm_used"] is False
    assert env["node_used"] is False
    assert env["atomzero_module"] == "src/atomzero/__init__.py"


def test_baseline_rerun_is_deterministic_apart_from_timestamp(
        manifest: dict, fresh_baseline: dict) -> None:
    second = ev.run_arm("baseline", manifest, MANIFEST_PATH)
    assert _strip_timestamp(second) == _strip_timestamp(fresh_baseline)


def test_baseline_gaps_are_real(golden_baseline: dict) -> None:
    scenarios = golden_baseline["scenarios"]
    long_tool = scenarios["long_tool_output"]
    assert long_tool["metrics"]["recovery_pass_count"] == 1
    assert long_tool["checks"]["all_recovery_effective"] is False
    compaction = scenarios["compaction_reconstruction"]
    assert compaction["metrics"]["compaction_available"] is False
    assert compaction["metrics"]["plain_context_truncated"] is True
    assert compaction["checks"]["facts_preserved"] is False
    assert compaction["checks"]["recent_user_request_preserved"] is False
    assert compaction["checks"]["archive_pointer_present"] is False
    cross = scenarios["cross_session_recall"]
    assert cross["checks"]["typed_recall_all"] is True
    assert cross["checks"]["archive_marker_recalled"] is False
    assert cross["metrics"]["raw_tool_event_persisted"] is True
    short = scenarios["short_control"]
    assert short["checks"]["constraint_extracted"] is True
    assert short["checks"]["constraint_in_context"] is True
    assert short["checks"]["constraint_in_session_prompt"] is True
    assert short["metrics"]["context_tokens"] == 16
    assert short["metrics"]["session_prompt_tokens"] == 30


def test_integrated_arm_is_unavailable_and_nogo_on_baseline(
        manifest: dict) -> None:
    mods = ev._import_worktree_atomzero()
    contract = ev.contract_status(mods)
    assert contract["available"] is False
    assert contract["missing"] == [
        "ConversationMemory.__init__(memory_engine=...)",
        "CavaAgent.retrieve_archive",
        "CavaAgent.compact",
    ]
    result = ev.run_arm(
        "integrated", manifest, MANIFEST_PATH, BASELINE_PATH)
    assert result["scenarios"] == {}
    decision = result["gate_decision"]
    assert decision["decision"] == "NO-GO"
    assert any("integration contract missing" in failure
               for failure in decision["correctness_failures"])


def _synthetic_integrated(golden: dict) -> dict:
    base = golden["scenarios"]
    long_metrics = base["long_tool_output"]["metrics"]
    short_metrics = base["short_control"]["metrics"]
    return {
        "arm": "integrated",
        "scenarios": {
            "long_tool_output": {
                "checks": {
                    "all_recovery_effective": True,
                    "required_recovery_pass_count_met": True,
                    "archive_retrieval_bounded": True,
                    "retrieval_errors_none": True,
                },
                "metrics": {
                    "recovery_pass_count": 3,
                    "sum_effective_context_tokens": max(
                        1, int(long_metrics[
                            "sum_direct_context_tokens"] * 0.4)),
                    "sum_effective_prompt_tokens": max(
                        1, int(long_metrics[
                            "sum_flat_reference_tokens"] * 0.4)),
                },
            },
            "compaction_reconstruction": {
                "checks": {
                    "compaction_available": True,
                    "compaction_result_valid": True,
                    "facts_preserved": True,
                    "recent_user_request_preserved": True,
                    "archive_pointer_present": True,
                    "archive_retrieval_available": True,
                    "bounded_chars": True,
                    "bounded_tokens": True,
                    "retrieval_bounded": True,
                    "retrieval_errors_none": True,
                    "deterministic_repeat": True,
                    "deterministic_reopen": True,
                },
                "metrics": {
                    "context_chars": 900,
                    "context_tokens": 225,
                    "budget_chars": 1200,
                    "budget_tokens": 300,
                    "required_facts_present": 7,
                    "required_facts_total": 7,
                    "archive_ref_count": 3,
                },
            },
            "cross_session_recall": {
                "checks": {
                    "typed_constraint_recalled": True,
                    "typed_decision_recalled": True,
                    "typed_fact_recalled": True,
                    "typed_recall_all": True,
                    "archive_marker_recalled": True,
                    "archive_retrieval_bounded": True,
                    "retrieval_errors_none": True,
                },
                "metrics": {
                    "typed_queries": {},
                    "archive_marker_in_context": False,
                    "archive_marker_in_retrieval": True,
                    "archive_marker_in_search": False,
                },
            },
            "short_control": {
                "checks": {
                    "constraint_extracted": True,
                    "constraint_in_context": True,
                    "constraint_in_session_prompt": True,
                },
                "metrics": {
                    "context_tokens": short_metrics["context_tokens"],
                    "session_prompt_tokens": (
                        short_metrics["session_prompt_tokens"]),
                },
            },
        },
    }


def test_gate_decision_rule_pass_partial_nogo(
        manifest: dict, golden_baseline: dict) -> None:
    integrated = _synthetic_integrated(golden_baseline)
    gate = ev.evaluate_gate(manifest, golden_baseline, integrated)
    assert gate["decision"] == "PASS"
    assert gate["correctness_failures"] == []
    assert gate["efficiency_failures"] == []

    partial = copy.deepcopy(integrated)
    partial["scenarios"]["short_control"]["metrics"]["context_tokens"] += 1000
    gate_partial = ev.evaluate_gate(manifest, golden_baseline, partial)
    assert gate_partial["decision"] == "PARTIAL"
    assert gate_partial["correctness_failures"] == []
    assert gate_partial["efficiency_failures"]

    partial_long = copy.deepcopy(integrated)
    partial_long["scenarios"]["long_tool_output"]["metrics"][
        "sum_effective_context_tokens"] = 999999
    gate_partial_long = ev.evaluate_gate(
        manifest, golden_baseline, partial_long)
    assert gate_partial_long["decision"] == "PARTIAL"

    nogo = copy.deepcopy(integrated)
    nogo["scenarios"]["compaction_reconstruction"]["checks"][
        "deterministic_reopen"] = False
    gate_nogo = ev.evaluate_gate(manifest, golden_baseline, nogo)
    assert gate_nogo["decision"] == "NO-GO"
    assert any("deterministic_reopen" in failure
               for failure in gate_nogo["correctness_failures"])
