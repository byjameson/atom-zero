"""Hidden tests for self_improve.run_loop ledger validation before write.

Defect: when a pre-existing ledger is invalid and the loop completes without
``scoreboard_path``/``after``, run_loop silently rewrites the invalid ledger
with the appended decision record instead of raising ValueError and leaving
the file untouched.
"""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from atomzero.improvement import verify_ledger
from atomzero.self_improve import run_loop


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"],
                   cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"],
                   cwd=repo, check=True)
    (repo / "a.txt").write_text("base\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_dummy.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
    branch = subprocess.run(
        ["git", "symbolic-ref", "--short", "HEAD"], cwd=repo,
        capture_output=True, text=True, check=True).stdout.strip()
    return repo, branch


def _run(tmp_path, ledger_path):
    repo, branch = _repo(tmp_path)
    return run_loop(
        signals={"runner_audit": {"alerts": ["committed_out_of_scope"]}},
        allowed_files=["a.txt"],
        checks=["pytest:tests/test_dummy.py"],
        opt_in=True,
        approve=True,
        repo_root=repo,
        runner_command=[
            sys.executable, "-c",
            "open('a.txt','w').write('improved\\n')"],
        base=branch,
        worktree_root=tmp_path / "agent-wt",
        ledger_path=ledger_path,
    )


def _write_line(path, record):
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")


def test_invalid_ledger_without_scoreboard_raises_and_is_unchanged(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    _write_line(ledger, {"kind": "self_code_medium", "decision": "approve"})
    before = ledger.read_bytes()
    with pytest.raises(ValueError):
        _run(tmp_path, ledger)
    assert ledger.read_bytes() == before
    assert not (tmp_path / "scoreboard.jsonl").exists()


def test_content_key_ledger_without_scoreboard_raises_and_is_unchanged(
        tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    _write_line(ledger, {"kind": "self_code_medium",
                         "decision": "approve", "text": "secret"})
    before = ledger.read_bytes()
    with pytest.raises(ValueError):
        _run(tmp_path, ledger)
    assert ledger.read_bytes() == before


def test_unknown_key_ledger_without_scoreboard_raises_and_is_unchanged(
        tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    _write_line(ledger, {"kind": "self_code_medium",
                         "decision": "approve", "bogus": 1})
    before = ledger.read_bytes()
    with pytest.raises(ValueError):
        _run(tmp_path, ledger)
    assert ledger.read_bytes() == before


def test_control_valid_ledger_is_appended_without_scoreboard(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    existing = {
        "version": 1,
        "at": "2026-01-01T00:00:00Z",
        "action_id": "imp-01-runner_scope_gap",
        "kind": "runner_scope_gap",
        "decision": "reject",
        "note_id": "",
    }
    _write_line(ledger, existing)
    result = _run(tmp_path, ledger)
    assert result["status"] == "completed"
    records = [json.loads(line) for line in
               ledger.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    assert len(records) == 2
    assert records[0] == existing
    assert records[1]["decision"] == "approve"
    assert verify_ledger(records)["ok"] is True


def test_control_missing_ledger_is_created_valid(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    assert not ledger.exists()
    result = _run(tmp_path, ledger)
    assert result["status"] == "completed"
    records = [json.loads(line) for line in
               ledger.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    assert len(records) == 1
    assert verify_ledger(records)["ok"] is True


def test_control_awaiting_human_still_reads_minimal_history(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    _write_line(ledger, {"kind": "self_code_medium", "decision": "approve"})
    before = ledger.read_bytes()
    result = run_loop(
        signals={"runner_audit": {"alerts": ["committed_out_of_scope"]}},
        allowed_files=["a.txt"],
        checks=["pytest:tests/test_dummy.py"],
        opt_in=True,
        approve=False,
        repo_root=tmp_path,
        ledger_path=ledger,
    )
    assert result["status"] == "awaiting_human"
    assert ledger.read_bytes() == before
