"""Unit tests for verifier-guided patch search and repair memory.

Every model/apply/test function here is a deterministic fake: no network, no
real model, and the only filesystem writes go through pytest's tmp_path.
"""
from __future__ import annotations

import hashlib
import json

from research.verified_search import (
    RepairMemory, prompt_for, search_patches, strategy_for)

TASK = {
    "name": "src/calc.py:double",
    "issue": "double must return twice its input and empty input must return 0.",
    "test_text": (
        "def test_double():\n"
        "    assert double(3) == 6\n"
        "    assert double(0) == 0\n"),
    "function_source": "def double(value):\n    return value\n",
}

BLOCK_BAD = "def double(value):\n    return value\n"
BLOCK_GOOD = "def double(value):\n    return value * 2\n"
BLOCK_BEST = "def double(value):\n    return (value or 0) * 2\n"


def scripted(blocks, calls=None):
    """Return a fake model_fn that serves blocks by attempt index."""
    def model_fn(prompt, attempt):
        if calls is not None:
            calls.append((prompt, attempt))
        return blocks[attempt]
    return model_fn


def apply_identity(block):
    if not block.strip():
        raise ValueError("empty block")
    return block


def verifier_good(source):
    passed = ("return value * 2" in source
              and "(value or 0)" not in source)
    return {"passed": passed,
            "output": "assert double(3) == 6" if passed
            else "AssertionError: assert 3 == 6"}


def verifier_best(source):
    passed = "(value or 0)" in source
    return {"passed": passed,
            "output": "ok" if passed else "AssertionError: assert 0 == 0"}


def verifier_never(source):
    return {"passed": False, "output": "AssertionError: still wrong"}


def fake_result(passed=False, source="", strategy="direct", tail=""):
    record = {
        "attempt": 0, "applied": True, "error": "",
        "passed": passed, "output_tail": tail,
    }
    return {
        "passed": passed, "best_source": source or None,
        "attempts": [record], "selected": 0, "strategy": strategy,
    }


def task_for(function, issue):
    return {
        "name": f"src/mod.py:{function}",
        "issue": issue,
        "test_text": (
            f"def test_{function}():\n"
            f"    assert {function}(1) == 1\n"),
        "function_source": f"def {function}(value):\n    return value\n",
    }


def test_first_passing_candidate_is_selected():
    calls = []
    model = scripted([BLOCK_BAD, BLOCK_GOOD], calls)
    result = search_patches(
        TASK, model, apply_identity, verifier_good, attempts=4)

    assert result["passed"] is True
    assert result["selected"] == 1
    assert result["best_source"] == BLOCK_GOOD
    assert result["strategy"] == "graph_retry"
    assert [item["passed"] for item in result["attempts"]] == [False, True]
    assert [item["applied"] for item in result["attempts"]] == [True, True]
    assert [item["attempt"] for item in result["attempts"]] == [0, 1]
    assert len(calls) == 2
    assert "Attempt index: 0" in calls[0][0]
    assert "Attempt index: 1" in calls[1][0]


def test_no_candidate_passes_returns_last_valid_source():
    model = scripted([BLOCK_BAD, BLOCK_GOOD, BLOCK_BEST])
    result = search_patches(
        TASK, model, apply_identity, verifier_never, attempts=3)

    assert result["passed"] is False
    assert result["selected"] == 2
    assert result["best_source"] == BLOCK_BEST
    assert result["strategy"] == "failure_focus"
    assert len(result["attempts"]) == 3
    assert [item["passed"] for item in result["attempts"]] == [
        False, False, False]
    assert result["attempts"][-1]["passed"] is False
    assert result["attempts"][-1]["output_tail"]


def test_apply_fn_raising_is_recorded_and_skipped():
    seen = []

    def apply_with_reject(block):
        if "not a function" in block:
            raise ValueError("bad block shape")
        return block

    def test_recording(source):
        seen.append(source)
        return verifier_best(source)

    blocks = [BLOCK_BAD, "not a function", BLOCK_BEST]
    result = search_patches(
        TASK, scripted(blocks), apply_with_reject, test_recording, attempts=3)

    assert result["passed"] is True
    assert result["selected"] == 2
    failed_apply = result["attempts"][1]
    assert failed_apply["attempt"] == 1
    assert failed_apply["applied"] is False
    assert failed_apply["passed"] is False
    assert "bad block shape" in failed_apply["error"]
    assert failed_apply["output_tail"] == ""
    assert [item["applied"] for item in result["attempts"]] == [
        True, False, True]
    assert seen == [BLOCK_BAD, BLOCK_BEST]


def test_search_stops_after_a_pass():
    calls = []
    model = scripted([BLOCK_GOOD, BLOCK_BAD, BLOCK_BAD], calls)
    result = search_patches(
        TASK, model, apply_identity, verifier_good, attempts=4)

    assert result["passed"] is True
    assert result["selected"] == 0
    assert result["strategy"] == "direct"
    assert len(result["attempts"]) == 1
    assert len(calls) == 1
    assert result["best_source"] == BLOCK_GOOD


def test_memory_round_trip_is_identical_jsonl(tmp_path):
    memory = RepairMemory()
    search_result = search_patches(
        TASK, scripted([BLOCK_BAD, BLOCK_GOOD]), apply_identity,
        verifier_good, attempts=2)
    second_task = task_for("parse", "parse must ignore blank lines")
    second_result = fake_result(
        False, BLOCK_BAD, strategy="conservative",
        tail="AssertionError: blank line kept")
    memory.add(TASK, search_result)
    memory.add(second_task, second_result)
    assert len(memory) == 2

    first_path = tmp_path / "memory_a.jsonl"
    second_path = tmp_path / "memory_b.jsonl"
    memory.save(first_path)

    lines = first_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    for line in lines:
        record = json.loads(line)
        assert "function_source" not in record
        assert "return value" not in line
        assert "best_source" not in record

    loaded = RepairMemory()
    loaded.load(first_path)
    assert loaded.records == memory.records
    assert RepairMemory(first_path).records == memory.records

    loaded.save(second_path)
    assert first_path.read_bytes() == second_path.read_bytes()
    assert json.loads(lines[0])["passed"] is True
    assert json.loads(lines[1])["passed"] is False


def test_memory_retrieval_prefers_same_function_name():
    memory = RepairMemory()
    memory.add(
        task_for("other", "cache invalidation race condition"),
        fake_result(False, BLOCK_BAD))
    memory.add(
        task_for("target", "unrelated pointer arithmetic"),
        fake_result(False, BLOCK_BAD))
    memory.add(
        task_for("target", "cache invalidation race condition"),
        fake_result(True, BLOCK_BEST, "graph_retry"))

    found = memory.find(
        function_name="target", issue="cache invalidation race condition")
    assert [item["function"] for item in found] == [
        "target", "target", "other"]
    expected_hash = hashlib.sha256(
        b"cache invalidation race condition").hexdigest()[:12]
    assert found[0]["issue_hash"] == expected_hash
    assert found[0]["strategy"] == "graph_retry"
    assert found[1]["issue_terms"] == [
        "unrelated", "pointer", "arithmetic"]

    # Without a function filter, issue overlap decides.
    by_issue = memory.find(issue="cache invalidation race condition")
    assert by_issue[0]["function"] == "target"
    assert by_issue[0]["issue_hash"] == expected_hash
    assert by_issue[-1]["function"] == "target"
    assert by_issue[-1]["issue_terms"] == [
        "unrelated", "pointer", "arithmetic"]


def test_prompt_contains_required_context_and_memory_hints():
    prompt = prompt_for(TASK, 1)
    assert "double must return twice its input" in prompt
    assert "assert double(3) == 6" in prompt
    assert "`double`" in prompt
    assert "Attempt index: 1" in prompt
    assert len(prompt) <= 3000

    memory = RepairMemory()
    memory.add(
        TASK, fake_result(False, BLOCK_BAD, "direct",
                          "AssertionError: expected 6"))
    hinted = prompt_for(TASK, 1, memory=memory)
    assert "Repair memory" in hinted
    assert "AssertionError: expected 6" in hinted
    assert "direct" in hinted
    assert len(hinted) <= 3000


def test_prompt_works_when_task_graph_is_unavailable(monkeypatch):
    import research.verified_search as verified_search

    monkeypatch.setattr(verified_search, "_build_graph", None)
    prompt = verified_search.prompt_for(TASK, 0)
    assert "double must return twice its input" in prompt
    assert "assert double(3) == 6" in prompt
    assert "`double`" in prompt
    assert "Attempt index: 0" in prompt
    assert "TASK GRAPH" not in prompt
    assert len(prompt) <= 3000


def test_memory_record_is_compact_and_redacts_secrets():
    raw_token = "sk-abcdefgh12345678"
    attempts = [{
        "attempt": 0, "applied": True, "error": "", "passed": False,
        "output_tail": f"AssertionError: token {raw_token} failed " + "x" * 400,
    }]
    result = {
        "passed": False,
        "best_source": "def double(value):\n    return SECRET_SOURCE\n",
        "attempts": attempts,
        "selected": 0,
        "strategy": "direct",
    }
    memory = RepairMemory()
    record = memory.add(TASK, result)

    assert len(record["signature"]) <= 200
    assert "<redacted>" in record["signature"]
    assert raw_token not in json.dumps(record)
    assert "SECRET_SOURCE" not in json.dumps(record)
    assert record["name"] == "src/calc.py:double"
    assert record["function"] == "double"
    assert record["attempts"] == 1
    assert record["passed"] is False
    assert record["strategy"] == "direct"
    assert record["issue_hash"] == hashlib.sha256(
        TASK["issue"].encode("utf-8")).hexdigest()[:12]


def test_verifier_crash_is_recorded_and_not_selected():
    def test_crash(source):
        raise RuntimeError("test runner broke")

    result = search_patches(
        TASK, scripted([BLOCK_GOOD]), apply_identity, test_crash, attempts=1)
    assert result["passed"] is False
    assert result["best_source"] is None
    assert result["selected"] is None
    assert result["strategy"] == "none"
    record = result["attempts"][0]
    assert record["applied"] is True
    assert record["passed"] is False
    assert "test runner broke" in record["error"]


def test_zero_attempts_and_model_failure_are_handled():
    result = search_patches(
        TASK, scripted([BLOCK_GOOD]), apply_identity, verifier_good,
        attempts=0)
    assert result == {
        "passed": False, "best_source": None, "attempts": [],
        "selected": None, "strategy": "none",
    }

    def offline(prompt, attempt):
        raise RuntimeError("model offline")

    failed = search_patches(
        TASK, offline, apply_identity, verifier_good, attempts=2)
    assert failed["passed"] is False
    assert failed["best_source"] is None
    assert failed["selected"] is None
    assert [item["applied"] for item in failed["attempts"]] == [False, False]
    assert [item["error"] for item in failed["attempts"]] == [
        "model_fn: model offline", "model_fn: model offline"]


def test_strategy_labels_are_deterministic():
    assert [strategy_for(index) for index in range(5)] == [
        "direct", "graph_retry", "failure_focus", "conservative",
        "conservative"]
