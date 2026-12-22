"""Self-contained hidden tests for AgentSession._preview_prune_reports."""
from __future__ import annotations

import json

from atomzero.agent_runtime import AgentSession


def _entry(root, index, *, missing):
    path = root / f"report-{index}.md"
    if not missing:
        path.write_text("# Existing report\n", encoding="utf-8")
    return {
        "id": f"w{index + 1:04d}",
        "title": f"Report {index}",
        "name": path.name,
        "path": str(path),
        "generated": "",
        "exported_at": f"2026-12-{(index % 28) + 1:02d}T00:00:00Z",
        "period_days": 7,
        "tag": "all",
        "task_counts": {},
        "pending_gap_count": 0,
        "recent_source_count": 0,
        "entities": 0,
        "connections": 0,
        "size_bytes": 1,
        "sha256": "a" * 64,
    }


def _write_index(tmp_path, entries):
    index = tmp_path / "weekly_reports.json"
    index.write_text(json.dumps({"version": 1, "reports": entries}),
                     encoding="utf-8")
    return index


def _agent(index):
    agent = AgentSession.__new__(AgentSession)
    agent.weekly_reports_path = str(index)
    agent.pending_report_action = None
    return agent


def test_prune_preview_lists_all_missing_entries_over_100(tmp_path):
    entries = [_entry(tmp_path, index, missing=True) for index in range(105)]
    index = _write_index(tmp_path, entries)
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    assert preview["tool_calls"] == [{
        "name": "preview_weekly_reports", "action": "prune", "matches": 105}]
    assert len(preview["reports"]) == 105
    assert preview["reply"].splitlines()[0] == "Missing report entries (105):"
    assert agent.pending_report_action == {"action": "prune"}


def test_prune_preview_count_matches_actual_prune(tmp_path):
    entries = [_entry(tmp_path, index, missing=True) for index in range(120)]
    index = _write_index(tmp_path, entries)
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    preview_count = preview["tool_calls"][0]["matches"]
    applied = agent._apply_report_action()
    removed = applied["tool_calls"][0]["removed"]
    assert preview_count == removed == 120
    assert preview.get("reports") is not None
    assert len(preview["reports"]) == 120


def test_prune_preview_mixed_existing_and_missing_over_100(tmp_path):
    entries = [_entry(tmp_path, index, missing=False) for index in range(3)]
    entries.extend(
        _entry(tmp_path, 100 + index, missing=True) for index in range(102))
    index = _write_index(tmp_path, entries)
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    assert preview["tool_calls"][0]["matches"] == 102
    assert len(preview["reports"]) == 102
    assert all(item["exists"] is False for item in preview["reports"])
    applied = agent._apply_report_action()
    assert applied["tool_calls"][0]["removed"] == 102
    remaining = json.loads(index.read_text(encoding="utf-8"))["reports"]
    assert len(remaining) == 3
    assert {item["id"] for item in remaining} == {"w0001", "w0002", "w0003"}


def test_control_small_missing_set_preview_and_apply(tmp_path):
    entries = [
        _entry(tmp_path, 1, missing=False),
        _entry(tmp_path, 2, missing=True),
        _entry(tmp_path, 3, missing=True),
    ]
    index = _write_index(tmp_path, entries)
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    assert preview["tool_calls"][0]["matches"] == 2
    assert len(preview["reports"]) == 2
    assert preview["reply"].splitlines()[0] == "Missing report entries (2):"
    assert all("[missing]" in line for line in preview["reply"].splitlines()[1:3])
    applied = agent._apply_report_action()
    assert applied["tool_calls"][0]["name"] == "prune_weekly_reports"
    assert applied["tool_calls"][0]["removed"] == 2
    remaining = json.loads(index.read_text(encoding="utf-8"))["reports"]
    assert [item["id"] for item in remaining] == ["w0002"]


def test_control_no_missing_entries(tmp_path):
    entries = [_entry(tmp_path, index, missing=False) for index in range(2)]
    index = _write_index(tmp_path, entries)
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    assert preview["reply"] == "No missing report entries to prune."
    assert preview["tool_calls"] == [{
        "name": "preview_weekly_reports", "action": "prune", "matches": 0}]
    assert "reports" not in preview
    assert agent.pending_report_action is None


def test_control_preview_does_not_mutate_index_before_confirm(tmp_path):
    entries = [_entry(tmp_path, index, missing=True) for index in range(5)]
    index = _write_index(tmp_path, entries)
    before = index.read_bytes()
    agent = _agent(index)
    agent._preview_prune_reports()
    assert index.read_bytes() == before
    assert len(json.loads(index.read_text(encoding="utf-8"))["reports"]) == 5


def test_control_malformed_archive_reports_error(tmp_path):
    index = tmp_path / "weekly_reports.json"
    index.write_text('{"version": 1, "reports": "oops"}', encoding="utf-8")
    agent = _agent(index)
    preview = agent._preview_prune_reports()
    assert "report archive error" in preview["reply"]
    assert preview["tool_calls"] == []
    assert agent.pending_report_action is None
