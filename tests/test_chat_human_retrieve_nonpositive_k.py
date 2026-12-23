"""Hidden audit65 tests: ChatHuman.retrieve non-positive k still returns a hit.

Target: atomzero/chat_human.py::ChatHuman.retrieve(). The match loop appends
the first unique match before checking len(out) >= k, so k<=0 returns one item
instead of an empty list. Non-positive k must return []; positive k ordering,
duplicate suppression and memory data stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.chat_human import ChatHuman


def _memory(tmp_path):
    mem = ChatHuman(tmp_path / "memory.json")
    mem.add_fact("name", "Alex")
    mem.add_fact("location", "Alex city")
    mem.add_task("call Alex")
    return mem


# ---------------------------------------------------------------- defects

def test_defect_retrieve_zero_k_returns_empty(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex", k=0) == []


def test_defect_retrieve_negative_one_k_returns_empty(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex", k=-1) == []


def test_defect_retrieve_large_negative_k_returns_empty(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex", k=-5) == []
    assert mem.retrieve("Alex", k=-100) == []


def test_defect_retrieve_nonpositive_k_with_episodes(tmp_path):
    mem = _memory(tmp_path)
    mem.add_episode("user", "Alex called earlier")
    assert mem.retrieve("Alex", k=0) == []
    assert mem.retrieve("Alex", k=-2) == []


def test_defect_retrieve_nonpositive_k_single_match(tmp_path):
    mem = ChatHuman(tmp_path / "memory.json")
    mem.add_fact("name", "Alex")
    assert mem.retrieve("Alex", k=0) == []
    assert mem.retrieve("Alex", k=-1) == []


# ---------------------------------------------------------------- controls

def test_control_k_one_returns_best_match(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex", k=1) == ["name: Alex"]


def test_control_k_two_returns_ordered_matches(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex", k=2) == [
        "name: Alex", "location: Alex city"]


def test_control_default_k_returns_all_matches(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("Alex") == [
        "name: Alex", "location: Alex city", "task 1: call Alex"]


def test_control_nonmatching_query_returns_empty(tmp_path):
    mem = _memory(tmp_path)
    assert mem.retrieve("unrelated", k=0) == []
    assert mem.retrieve("unrelated", k=5) == []


def test_control_closed_task_not_returned(tmp_path):
    mem = _memory(tmp_path)
    tid = mem.add_task("call Alex later")
    mem.complete_task(tid)
    results = mem.retrieve("call", k=5)
    assert "task 2: call Alex later" not in results


def test_control_duplicate_fact_not_returned_twice(tmp_path):
    mem = _memory(tmp_path)
    mem.add_fact("name", "Alex")
    results = mem.retrieve("Alex", k=10)
    assert results.count("name: Alex") == 1
