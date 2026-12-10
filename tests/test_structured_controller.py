from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

from research import controller_eval as ce
from research import structured_controller as sc


def _task(tmp_path: Path) -> Path:
    task = tmp_path / "task"
    task.mkdir()
    (task / "buggy.py").write_text(
        "def add(a, b):\n    return a - b\n", encoding="utf-8")
    (task / "test_buggy.py").write_text(
        "from buggy import add\n\n\ndef test_add():\n"
        "    assert add(2, 3) == 5\n", encoding="utf-8")
    return task


def test_parse_tool_call_json_and_code_fallback():
    call = sc.parse_tool_call('{"tool":"read_file","args":{"path":"buggy.py"}}')
    assert call["tool"] == "read_file"
    assert call["args"]["path"] == "buggy.py"
    fallback = sc.parse_tool_call("```python\ndef add(a, b):\n    return a + b\n```")
    assert fallback["tool"] == "apply_patch"
    assert "return a + b" in fallback["args"]["content"]


def test_parse_tool_call_repairs_invalid_single_quote_escape():
    raw = ('{"tool": "apply_patch", "args": {"path": "buggy.py", '
           '"content": "x = \\\'a\\\'\\n"}}')
    call = sc.parse_tool_call(raw)
    assert call["tool"] == "apply_patch"
    assert call["args"]["content"] == "x = 'a'\n"


def test_truncated_patch_fallback_is_two_model_only():
    raw = ('{"tool": "apply_patch", "args": {"path": "buggy.py", '
           '"content": "def f(')
    with pytest.raises(sc.ToolError):
        sc.parse_tool_call(raw)
    call = sc.parse_tool_call(raw, allow_truncated_patch=True)
    assert call["tool"] == "apply_patch"
    assert call["args"] == {"path": "buggy.py", "content": ""}
    with pytest.raises(sc.ToolError):
        sc.parse_tool_call('{"tool": "run_tests", "args": {"command": "pytest',
                           allow_truncated_patch=True)


def test_tool_session_read_search_patch_finish(tmp_path):
    session = sc.ToolSession(_task(tmp_path))
    assert "return a - b" in session.read_file("buggy.py")["content"]
    assert session.search("def add")["hits"]
    session.apply_patch("buggy.py", find="a - b", replace="a + b")
    assert "a + b" in session.read_file("buggy.py")["content"]
    assert session.finish("done")["finished"] is True


def test_controller_scripted_success(tmp_path):
    source = _task(tmp_path)
    python = Path(sys.executable).as_posix()
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "read_file", "args": {"path": "test_buggy.py"}},
        {"tool": "apply_patch", "args": {
            "path": "buggy.py",
            "content": "def add(a, b):\n    return a + b\n",
        }},
        {"tool": "run_tests", "args": {
            "command": f"{python} -m pytest test_buggy.py -q",
        }},
        {"tool": "finish", "args": {"summary": "fixed"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=6,
        test_command=f"{python} -m pytest test_buggy.py -q")
    result = controller.run(source)
    assert result["success"] is True
    assert result["error"] == ""
    assert result["steps"] == 5
    assert result["final_tests"]["tests_passed"] == 1


def test_patch_provider_supplies_two_model_content(tmp_path):
    source = _task(tmp_path)
    python = Path(sys.executable).as_posix()
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "apply_patch", "args": {
            "path": "buggy.py", "content": "def add(a, b):\n    return 0\n"}},
        {"tool": "run_tests", "args": {
            "command": f"{python} -m pytest test_buggy.py -q"}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=5,
        test_command=f"{python} -m pytest test_buggy.py -q",
        patch_provider=lambda target, current, spec: (
            "def add(a, b):\n    return a + b\n"))
    result = controller.run(source)
    assert result["success"] is True
    assert result["final_code"].strip().endswith("return a + b")


def test_two_model_path_uses_code_proposer(tmp_path):
    source = _task(tmp_path)
    python = Path(sys.executable).as_posix()
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "apply_patch", "args": {
            "path": "buggy.py", "content": "def add(a, b):\n    return 0\n"}},
        {"tool": "run_tests", "args": {
            "command": f"{python} -m pytest test_buggy.py -q"}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]

    class FakeTool:
        def __init__(self):
            self.i = 0

        def __call__(self, messages):
            call = calls[min(self.i, len(calls) - 1)]
            self.i += 1
            return json.dumps(call)

    result = ce._run_two(
        FakeTool(), lambda task, current, error: "def add(a, b):\n    return a + b\n",
        source, "buggy.py", f"{python} -m pytest test_buggy.py -q", "")
    assert result["success"] is True
    assert result["patch_calls"] == 1
    assert "apply_patch" in result["trace_tools"]


def test_controller_forces_patch_before_tests(tmp_path):
    source = _task(tmp_path)
    python = Path(sys.executable).as_posix()
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "run_tests", "args": {
            "command": f"{python} -m pytest test_buggy.py -q"}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=5,
        test_command=f"{python} -m pytest test_buggy.py -q",
        patch_provider=lambda target, current, spec: (
            "def add(a, b):\n    return a + b\n"))
    result = controller.run(source)
    tools = [item["tool"] for item in result["trace"]]
    assert tools[:2] == ["read_file", "apply_patch"]
    assert result["success"] is True


def test_controller_repairs_a_failed_patch(tmp_path):
    source = _task(tmp_path)
    python = Path(sys.executable).as_posix()
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "apply_patch", "args": {
            "path": "buggy.py", "content": "def add(a, b):\n    return 0\n"}},
        {"tool": "run_tests", "args": {
            "command": f"{python} -m pytest test_buggy.py -q"}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]
    seen = []

    def repair(target, current, spec, error):
        seen.append(error)
        return "def add(a, b):\n    return a + b\n"

    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=6,
        test_command=f"{python} -m pytest test_buggy.py -q",
        patch_provider=lambda target, current, spec: (
            "def add(a, b):\n    return 0\n"),
        repair_provider=repair,
        repair_attempts=1)
    result = controller.run(source)
    tools = [item["tool"] for item in result["trace"]]
    assert tools.count("apply_patch") == 2
    assert tools.count("run_tests") == 2
    assert seen and "assert" in seen[0].lower()
    assert result["success"] is True


def test_controller_removes_workspace_unless_kept(tmp_path):
    source = _task(tmp_path)
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]
    transient = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=2, keep=False).run(source)
    assert not Path(transient["workspace"]).exists()

    kept = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=2, keep=True).run(source)
    assert Path(kept["workspace"]).is_dir()
    shutil.rmtree(kept["workspace"], ignore_errors=True)


def test_approval_timestamp_is_not_hardcoded(tmp_path):
    packet = sc._packet(
        {"name": "task", "spec": "fix add", "repository": "."},
        allowed_files=["buggy.py"], checks=["pytest:test_buggy.py"])
    data = sc.write_approval(packet, tmp_path / "approval.json")
    assert data["approved_at"] != "2026-12-04T00:00:00Z"
    datetime.strptime(data["approved_at"], "%Y-%m-%dT%H:%M:%SZ")


def test_approval_rejects_missing_or_tampered(tmp_path):
    packet = sc._packet(
        {"name": "task", "spec": "fix add", "repository": "."},
        allowed_files=["buggy.py"], checks=["pytest:test_buggy.py"])
    approval = tmp_path / "approval.json"
    with pytest.raises(sc.ToolError):
        sc.verify_approval(packet, approval)
    sc.write_approval(packet, approval)
    assert sc.verify_approval(packet, approval)["decision"] == "approve"
    data = json.loads(approval.read_text(encoding="utf-8"))
    data["packet_sha256"] = "0" * 64
    approval.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(sc.ToolError):
        sc.verify_approval(packet, approval)


def test_apply_gated_requires_approval_and_copies_only_allowed(
        monkeypatch, tmp_path):
    source = _task(tmp_path)
    result = {"workspace": str(tmp_path), "success": True}
    # The simulated controller wrote the fixed file into its workspace.
    (tmp_path / "buggy.py").write_text(
        "def add(a, b):\n    return a + b\n", encoding="utf-8")
    packet = sc._packet(
        {"name": "task", "spec": "fix add", "repository": "."},
        allowed_files=["buggy.py"], checks=["pytest:test_buggy.py"])
    worktree = tmp_path / "wt"
    seen = {}

    def fake_prepare(packet, *, repo_root, base="main", worktree_root=None):
        worktree.mkdir()
        return {"worktree": str(worktree), "status": "prepared"}

    def fake_verify(packet, *, worktree, base="main"):
        seen["worktree"] = Path(worktree)
        return {"status": "verified", "changed": ["buggy.py"]}

    monkeypatch.setattr(sc.agent_runner, "prepare", fake_prepare)
    monkeypatch.setattr(sc.agent_runner, "verify", fake_verify)
    with pytest.raises(sc.ToolError):
        sc.apply_gated(packet, tmp_path / "missing.json",
                       repo=tmp_path, result=result)
    approval = tmp_path / "approval.json"
    sc.write_approval(packet, approval)
    applied = sc.apply_gated(packet, approval, repo=tmp_path, result=result)
    assert applied["auto_merged"] is False
    assert (worktree / "buggy.py").read_text(encoding="utf-8").endswith("a + b\n")
    assert seen["worktree"] == worktree
