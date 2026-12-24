"""Contract tests for the frozen Cava Agent Memory V2 prereg and eval harness."""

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
EVAL_PATH = ROOT / "research" / "agent_memory_v2_eval.py"
MANIFEST_PATH = ROOT / "research" / "agent_memory_v2_eval_manifest.json"
BASELINE_PATH = ROOT / "research" / "results" / "agent_memory_v2_baseline.json"
PREREG_PATH = ROOT / "docs" / "PREREG_CAVA_AGENT_MEMORY_V2.md"


def _load_eval():
    spec = importlib.util.spec_from_file_location(
        "agent_memory_v2_eval_contract_tests", EVAL_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_manifest_verifies_and_pins_frozen_artifacts():
    ev = _load_eval()
    manifest = ev.verify_manifest(MANIFEST_PATH)
    assert manifest["schema"] == "cava-agent-memory-v2-eval-manifest-v1"
    assert manifest["experiment_id"] == "cava-agent-memory-v2-2026-12-24"
    assert manifest["freeze_date_utc"] == "2026-12-24"
    assert manifest["baseline_commit"] == "69da7eca"
    assert manifest["eval_script"]["path"] == "research/agent_memory_v2_eval.py"
    assert manifest["eval_script"]["sha256"] == _sha(EVAL_PATH)
    assert manifest["arms"]["v2"]["init_kwargs"]["archive_v2"] is True
    assert manifest["arms"]["v2"]["init_kwargs"]["memory_engine"] is True
    assert manifest["arms"]["v1"]["init_kwargs"] == {"memory_engine": True}
    assert manifest["arms"]["baseline"]["init_kwargs"] == {"memory_engine": False}
    assert manifest["v1_contamination_rules"]["v1_fixtures_used_only_for_equivalence"] is True
    prereg = PREREG_PATH.read_text(encoding="utf-8")
    assert _sha(MANIFEST_PATH) in prereg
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

    mutated2 = copy.deepcopy(original)
    first_fixture = next(iter(mutated2["fixtures"]))
    mutated2["fixtures"][first_fixture]["sha256"] = "0" * 64
    bad2 = tmp_path / "bad_manifest2.json"
    bad2.write_text(json.dumps(mutated2), encoding="utf-8")
    with pytest.raises(ValueError):
        ev.verify_manifest(bad2)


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


def test_leakage_and_hostile_query_controls_are_frozen():
    manifest = _json(MANIFEST_PATH)
    questions = manifest["questions"]
    questions_blob = json.dumps(questions, ensure_ascii=False)
    for marker in manifest["answer_markers"]:
        assert marker not in questions_blob
    assert any(q.startswith("\u0130") for q in questions)
    assert any(q.strip() == "" for q in questions)
    assert any("*" in q or '"' in q for q in questions)
    for name, fixture in manifest["fixtures"].items():
        path = ROOT / fixture["path"]
        assert path.exists(), name
        assert _sha(path) == fixture["sha256"]
        content = path.read_text(encoding="utf-8")
        if "marker_token" in fixture:
            marker = fixture["marker_token"]
            assert marker in content
            assert content.count(marker) == 1


def test_baseline_replay_matches_frozen_golden(tmp_path):
    out = tmp_path / "replay.json"
    proc = subprocess.run(
        [sys.executable, str(EVAL_PATH), "--manifest", str(MANIFEST_PATH), "--output", str(out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr
    golden = _json(BASELINE_PATH)
    replay = _json(out)
    golden.pop("timestamp_utc", None)
    replay.pop("timestamp_utc", None)
    assert replay == golden
    assert replay["decision"]["decision"] == "PENDING_INTEGRATION"
    assert "v2" in replay["decision"]["pending_arms"]
    assert replay["manifest"]["sha256"] == _sha(MANIFEST_PATH)
    assert replay["eval_script"]["sha256"] == _sha(EVAL_PATH)
    assert replay["determinism_check"]["timestamp_only_volatile"] is True
    assert replay["determinism_check"]["aggregation_repeat_matches"] is True


def test_frozen_baseline_environment_and_v1_references():
    baseline = _json(BASELINE_PATH)
    assert baseline["environment"]["fts5_available"] is True
    assert baseline["environment"]["python_version"] == "3.11.9"
    assert baseline["environment"]["sqlite_version"] == "3.45.1"
    assert baseline["manifest"]["sha256"] == _sha(MANIFEST_PATH)
    assert baseline["eval_script"]["sha256"] == _sha(EVAL_PATH)
    assert baseline["decision"]["decision"] == "PENDING_INTEGRATION"
    manifest = _json(MANIFEST_PATH)
    v1_refs = manifest["v1_frozen_reference"]["files"]
    assert v1_refs
    for rel, expected in v1_refs.items():
        path = ROOT / rel
        assert path.exists(), rel
        assert _sha(path) == expected
    fixture_refs = manifest["v1_frozen_reference"]["fixture_files"]
    assert fixture_refs
    for rel, expected in fixture_refs.items():
        path = ROOT / rel
        assert path.exists(), rel
        assert _sha(path) == expected


def test_manifest_has_no_consumed_eval_reuse_or_tuning_language():
    manifest = _json(MANIFEST_PATH)
    determinism = manifest["determinism"]
    assert determinism["deterministic_except_timestamp_utc"] is True
    assert determinism["no_randomness"] is True
    assert determinism["required_except_timestamp"] is True
    assert manifest["v1_contamination_rules"]["v2_arm_not_run_if_flag_absent"] is True
    assert manifest["baseline_protocol"]["v2_pending_marker"] == "PENDING_INTEGRATION"
