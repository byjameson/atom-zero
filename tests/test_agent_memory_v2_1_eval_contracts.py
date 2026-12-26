"""Contract tests for the frozen Cava Agent Memory V2.1 prereg and eval harness."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "research" / "agent_memory_v2_1_eval.py"
MANIFEST_PATH = ROOT / "research" / "agent_memory_v2_1_eval_manifest.json"
PREREG_PATH = ROOT / "docs" / "PREREG_CAVA_AGENT_MEMORY_V2_1.md"
V2_MANIFEST_PATH = ROOT / "research" / "agent_memory_v2_eval_manifest.json"
FIXTURE_DIR = ROOT / "research" / "fixtures" / "agent_memory_v2_1"


def _load_eval():
    spec = importlib.util.spec_from_file_location(
        "agent_memory_v2_1_eval_contract_tests", EVAL_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _lf_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_verifies_and_pins_frozen_artifacts():
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    assert manifest["schema"] == "cava-agent-memory-v2-1-eval-manifest-v1"
    assert manifest["experiment_id"] == "cava-agent-memory-v2-1-2026-12-25"
    assert manifest["freeze_date_utc"] == "2026-12-25"
    assert manifest["baseline_commit"] == "91ffb3a5"
    assert manifest["top1_basis"] == "center_line_of_exact_centered_slice"
    assert manifest["eval_script"]["path"] == "research/agent_memory_v2_1_eval.py"
    assert manifest["eval_script"]["sha256"] == _lf_sha(EVAL_PATH)
    assert manifest["arms"]["v2"]["init_kwargs"]["archive_v2"] is True
    assert manifest["arms"]["v2"]["init_kwargs"]["memory_engine"] is True
    assert manifest["arms"]["v1"]["init_kwargs"] == {"memory_engine": True}
    assert manifest["arms"]["baseline"]["init_kwargs"] == {"memory_engine": False}
    assert manifest["v1_contamination_rules"]["v1_fixtures_used_only_for_equivalence"] is True
    prereg = PREREG_PATH.read_text(encoding="utf-8")
    assert _lf_sha(MANIFEST_PATH) in prereg
    assert manifest["eval_script"]["sha256"] in prereg


def test_manifest_tampering_is_rejected(tmp_path):
    ev = _load_eval()
    original = _json(MANIFEST_PATH)

    mutated = copy.deepcopy(original)
    mutated["thresholds"]["G1_top1_hits"] = 2
    bad = tmp_path / "bad_manifest.json"
    bad.write_text(json.dumps(mutated), encoding="utf-8")
    with pytest.raises(ValueError):
        ev.verify_manifest(bad)

    mutated_top1 = copy.deepcopy(original)
    mutated_top1["top1_basis"] = "first_line_of_slice"
    bad_top1 = tmp_path / "bad_manifest_top1.json"
    bad_top1.write_text(json.dumps(mutated_top1), encoding="utf-8")
    with pytest.raises(ValueError):
        ev.verify_manifest(bad_top1)

    mutated2 = copy.deepcopy(original)
    first_fixture = next(iter(mutated2["fixtures"]))
    mutated2["fixtures"][first_fixture]["sha256"] = "0" * 64
    bad2 = tmp_path / "bad_manifest2.json"
    bad2.write_text(json.dumps(mutated2), encoding="utf-8")
    with pytest.raises(ValueError):
        ev.verify_manifest(bad2)

    mutated3 = copy.deepcopy(original)
    first_query = mutated3["scenarios"]["archive_fts_recall"]["questions"][0]["query"]
    mutated3["questions"] = [q for q in mutated3["questions"] if q != first_query]
    bad3 = tmp_path / "bad_manifest3.json"
    bad3.write_text(json.dumps(mutated3, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        ev.verify_manifest(bad3)


def test_cli_verify_only_and_self_test():
    proc = subprocess.run(
        [sys.executable, str(EVAL_PATH), "--manifest", str(MANIFEST_PATH), "--verify-only"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert "MANIFEST_OK" in proc.stdout
    proc2 = subprocess.run(
        [sys.executable, str(EVAL_PATH), "--manifest", str(MANIFEST_PATH), "--self-test"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc2.returncode == 0, proc2.stderr
    assert "SELF_TEST" in (proc2.stdout + proc2.stderr)


def test_gates_thresholds_and_decision_rule_are_frozen():
    manifest = _json(MANIFEST_PATH)
    assert list(manifest["gates"].keys()) == ["G1", "G2", "G3", "G4", "G5", "G6"]
    thresholds = manifest["thresholds"]
    assert thresholds["G1_slice_radius"] == 1
    assert thresholds["G1_questions"] == 3
    assert thresholds["G1_decoy_queries"] == 3
    assert thresholds["G1_top1_hits"] == 3
    assert thresholds["G1_decoy_marker_hits_max"] == 0
    assert thresholds["G2_snippet_chars_max"] == 240
    assert thresholds["G2_total_note_chars_max"] == 600
    assert thresholds["G2_context_archive_section_max_chars"] == 600
    assert thresholds["G2_flat_reference_prompt_ratio_max"] == 0.5
    assert thresholds["G3_compact_chars_max"] == 1200
    assert thresholds["G3_compact_tokens_max"] == 300
    assert thresholds["G3_typed_facts_required"] == 7
    assert thresholds["G4_cross_session_marker_leaks_max"] == 0
    assert thresholds["G5_overhead_ratio"] == 0.1
    assert thresholds["G5_overhead_floor_tokens"] == 8
    assert manifest["limits"]["max_retrieval_chars"] == 600
    assert manifest["limits"]["message_note_snippet_chars"] == 240
    assert manifest["limits"]["notes_total_chars"] == 600
    rule = manifest["gate_decision_rule"]
    assert rule["PASS"] == "all G1-G6 gates pass for every required arm"
    assert "G5" in rule["PARTIAL"]
    assert "G1,G2,G3,G4,G6" in rule["NO-GO"]
    assert any("fresh" in item.lower() for item in manifest["workflow_constraints"])
    assert manifest["v1_contamination_rules"]["v1_recorded_in_new_fixtures"] is False


def test_fresh_fixtures_pins_bounds_and_hostile_query_controls():
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    radius = manifest["thresholds"]["G1_slice_radius"]
    assert manifest["thresholds"]["G1_questions"] == len(
        manifest["scenarios"]["archive_fts_recall"]["questions"]
    )
    assert manifest["thresholds"]["G1_decoy_queries"] == len(
        manifest["scenarios"]["archive_fts_recall"]["decoy_queries"]
    )
    for name, fixture in manifest["fixtures"].items():
        path = ROOT / fixture["path"]
        assert path.exists(), name
        assert path.resolve().is_relative_to(FIXTURE_DIR.resolve()), name
        assert _lf_sha(path) == fixture["sha256"], name
        assert path.stat().st_size == fixture["bytes"], name
        content = path.read_text(encoding="utf-8")
        assert len(content.splitlines()) == fixture["line_count"], name
        if "marker_token" in fixture:
            marker = fixture["marker_token"]
            assert content.count(marker) == 1, name
            line = fixture["marker_line"]
            assert 1 <= line - radius, name
            assert line + radius <= fixture["line_count"], name
    questions = manifest["questions"]
    questions_blob = json.dumps(questions, ensure_ascii=False)
    for marker in manifest["answer_markers"]:
        assert marker not in questions_blob
    for q in manifest["scenarios"]["archive_fts_recall"]["questions"]:
        spec = manifest["fixtures"][q["fixture"]]
        assert q["expected_marker"] == spec["marker_token"]
        assert q["marker_line"] == spec["marker_line"]
        assert q["expected_slice_start"] == spec["marker_line"] - radius
        assert q["expected_slice_end"] == spec["marker_line"] + radius
        assert 1 <= q["expected_slice_start"] and q["expected_slice_end"] <= spec["line_count"]
    assert any(q.startswith("\u0130") for q in questions)
    assert any(q.strip() == "" for q in questions)
    assert any("*" in q or '"' in q for q in questions)
    assert any("NEAR" in q for q in questions)
    assert manifest["thresholds"]["G2_flat_reference_prompt_ratio_max"] == 0.5
    v2 = _json(V2_MANIFEST_PATH)
    assert manifest["experiment_id"] != v2["experiment_id"]
    assert set(manifest["fixtures"]) != set(v2["fixtures"])


def test_g1_centered_top1_recall_on_fresh_fixtures(tmp_path):
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    arm = manifest["arms"]["v2"]
    result = ev.run_archive_fts_recall(
        arm["init_kwargs"],
        manifest["scenarios"]["archive_fts_recall"],
        manifest,
        tmp_path,
    )
    assert result["no_errors"] is True
    assert result["top1_basis"] == "center_line_of_exact_centered_slice"
    assert result["radius"] == manifest["thresholds"]["G1_slice_radius"]
    assert result["top1_marker_hits"] == 3
    assert result["top1_marker_hits_3_of_3"] is True
    assert result["marker_in_excerpt_3_of_3"] is True
    assert result["decoy_top1_marker_hits"] == 0
    assert result["decoy_top1_marker_0_of_3"] is True
    assert result["decoy_excerpts_nonempty_3_of_3"] is True
    assert result["slice_exact_all_recalled"] is True
    assert result["retrieval_chars_le_600"] is True
    for q in result["questions"]:
        assert q["top1_basis"] == "center_line_of_exact_centered_slice"
        assert q["top1_line"] == q["excerpt"].splitlines()[1]
        assert q["expected_marker"] in q["top1_line"]
        assert q["expected_marker"] not in q["first_rendered_line"]


def test_g1_scenario_is_deterministic_except_no_volatile_fields(tmp_path):
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    arm = manifest["arms"]["v2"]
    sc = manifest["scenarios"]["archive_fts_recall"]
    first = ev.run_archive_fts_recall(arm["init_kwargs"], sc, manifest, tmp_path / "a")
    second = ev.run_archive_fts_recall(arm["init_kwargs"], sc, manifest, tmp_path / "b")
    assert ev.canonical_json(first) == ev.canonical_json(second)


def test_v1_equivalence_golden_and_reopen_controls(tmp_path):
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    result = ev.run_v1_equivalence(
        manifest["arms"]["v1"]["init_kwargs"],
        manifest["scenarios"]["v1_equivalence"],
        manifest,
        tmp_path,
    )
    assert result["no_errors"] is True, result["errors"]
    assert result["baseline_golden_match"] is True
    assert result["integrated_golden_match"] is True
    assert result["integrated_gate_pass"] is True
    assert result["integrated_gate_decision"] == "PASS"
    assert result["default_off_creates_no_v2_objects"] is True
    assert result["default_off_preserves_v1_schema"] is True
    assert result["v1_reopen_schema_unchanged"] is True
    assert result["v1_reopen_creates_no_v2_objects"] is True
    assert result["v2_reopen_v1_db_ran"] is True
    assert result["v2_reopen_v1_db_has_v2_schema"] is True
    assert result["v2_reopen_idempotent_no_dup_rows"] is True
    assert result["v1_equivalence_passed"] is True
    golden = manifest["v1_equivalence_goldens"]
    assert result["baseline_scenarios_canonical_sha256"] == (
        golden["baseline_scenarios_canonical_sha256"]
    )
    assert result["integrated_scenarios_canonical_sha256"] == (
        golden["integrated_scenarios_canonical_sha256"]
    )


def test_manifest_has_no_tuning_or_consumed_eval_reuse_language():
    manifest = _json(MANIFEST_PATH)
    determinism = manifest["determinism"]
    assert determinism["deterministic_except_timestamp_utc"] is True
    assert determinism["no_randomness"] is True
    assert determinism["required_except_timestamp"] is True
    assert manifest["v1_contamination_rules"]["v2_arm_not_run_if_flag_absent"] is True
    assert manifest["v1_contamination_rules"]["v1_fixtures_used_only_for_equivalence"] is True
    assert manifest["v1_contamination_rules"]["v1_recorded_in_new_fixtures"] is False
    assert manifest["top1_basis"] == "center_line_of_exact_centered_slice"
    assert manifest["prereg_doc"]["path"] == "docs/PREREG_CAVA_AGENT_MEMORY_V2_1.md"
    assert manifest["eval_script"]["path"] == "research/agent_memory_v2_1_eval.py"
    assert manifest["baseline_commit"] == "91ffb3a5"
    assert manifest["v1_contract_tests"]["must_remain_green"] is True
    assert manifest["required_environment"]["fts5_required"] is True
