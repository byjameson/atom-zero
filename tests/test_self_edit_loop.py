"""Tests for the self-edit generate/filter/train/gate loop."""
from __future__ import annotations

import json
from pathlib import Path

from research.self_edit_loop import propose_edits, run_loop
from research.self_feed import SelfFeedFilter


def test_propose_filters_and_varies_directives() -> None:
    replies = {"p1": "a useful four word answer",
               "p2": "too short",
               "p3": "another useful four word answer"}
    edits = propose_edits(list(replies), lambda p: replies[p], candidates=3,
                          row_filter=SelfFeedFilter(min_words=4))
    assert len(edits) == 3
    assert all(len(edit.rows) == 2 for edit in edits)
    assert len({(e.lr, e.epochs, e.target) for e in edits}) >= 2


def test_run_loop_selects_best_and_writes_report(tmp_path: Path) -> None:
    replies = {"p1": "a useful four word answer"}
    trained = []

    def train(edit):
        trained.append(edit.name)
        return edit.name

    def gate(artifact):
        return {"score": 0.2 if artifact == "edit-0" else 0.8}

    out = tmp_path / "report.json"
    report = run_loop(list(replies), lambda p: replies[p], train, gate,
                      out, candidates=3)
    assert trained == ["edit-0", "edit-1", "edit-2"]
    assert report["best"] in {"edit-1", "edit-2"}
    assert report["best_score"] == 0.8
    disk = json.loads(out.read_text(encoding="utf-8"))
    assert disk["best"] == report["best"]
    assert len(disk["results"]) == 3


def test_empty_candidates_are_skipped(tmp_path: Path) -> None:
    report = run_loop(["p"], lambda p: "no", lambda e: e,
                      lambda a: {"score": 1.0}, tmp_path / "r.json",
                      candidates=2)
    assert report["results"] == []
    assert report["best"] is None
