"""Hidden audit tests for cava_function_agent: repair target filtering.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(os.environ.get(
    "AUDIT_REPO",
    r"C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean",
)).resolve()
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import research.cava_function_agent as agent  # noqa: E402


class FakeModel:
    """Return one fenced function per scripted body; record target names."""

    def __init__(self, variants):
        self.variants = {key: list(value) for key, value in variants.items()}
        self.index = {key: 0 for key in self.variants}
        self.calls: list[str] = []

    def __call__(self, prompt, url, max_new=agent.MAX_NEW, temperature=0.0):
        if max_new == 256:
            self.calls.append("plan")
            return "plan: change the failing return value"
        match = re.search(r"Action: \w+ `([^`]+)`", prompt)
        if not match:
            raise AssertionError("no target action/name in prompt")
        name = match.group(1)
        self.calls.append(name)
        bodies = self.variants.get(name)
        if not bodies:
            raise AssertionError(f"unexpected model target: {name}")
        index = self.index[name]
        self.index[name] = index + 1
        body = bodies[min(index, len(bodies) - 1)]
        return f"```python\ndef {name}():\n    {body}\n```"


def _install_fake_tests(monkeypatch, failure_output, pass_marker):
    def fake_tests(workspace, command):
        text = (Path(workspace) / "m.py").read_text(encoding="utf-8")
        passed = pass_marker in text
        return {
            "passed": passed,
            "output": "1 passed" if passed else failure_output,
            "tests_passed": 1 if passed else 0,
            "tests_failed": 0 if passed else 1,
        }

    monkeypatch.setattr(agent, "run_tests", fake_tests)


def _run_main(monkeypatch, tmp_path, source, model, target_args,
              failure_output, pass_marker):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "m.py").write_text(source, encoding="utf-8")
    (ws / "ISSUE.md").write_text(
        "make beta return 3 while keeping other functions stable\n",
        encoding="utf-8")
    monkeypatch.setattr(agent, "model", model)
    _install_fake_tests(monkeypatch, failure_output, pass_marker)
    out = tmp_path / "trace.json"
    code = agent.main([
        "--workspace", str(ws),
        "--issue", str(ws / "ISSUE.md"),
        "--test-cmd", "pytest -q",
        "--url", "http://fake/generate",
        "--max-repairs", "1",
        "--out", str(out),
        *target_args,
    ])
    payload = json.loads(out.read_text(encoding="utf-8"))
    repair_names = [
        step.get("name") for step in payload.get("steps", [])
        if step.get("phase") == "repair_model"
    ]
    return code, payload, repair_names, ws


SOURCE_TWO = (
    "def alpha():\n"
    "    return 1\n\n"
    "def beta():\n"
    "    return 2\n"
)

SOURCE_THREE = (
    "def alpha():\n"
    "    return 1\n\n"
    "def beta():\n"
    "    return 2\n\n"
    "def gamma():\n"
    "    return 2\n"
)

SOURCE_CLASS = (
    "class Widget:\n"
    "    def ping(self):\n"
    "        return 0\n\n"
    "def alpha():\n"
    "    return 1\n"
)

VARIANTS_TWO = {
    "alpha": ["return 1 + 0", "return 1 + 0 + 0"],
    "beta": ["return 4", "return 3"],
}


def test_repair_excludes_unmentioned_top_level_edit(tmp_path, monkeypatch):
    model = FakeModel(VARIANTS_TWO)
    code, payload, repair_names, ws = _run_main(
        monkeypatch, tmp_path, SOURCE_TWO, model,
        ["--replace", "m.py:alpha", "--replace", "m.py:beta"],
        "FAILED tests/test_mod.py::test_beta\nassert beta() == 3",
        "return 3")
    assert code == 0
    assert payload["passed"] is True
    assert repair_names == ["beta"]
    assert model.calls == ["plan", "alpha", "beta", "beta"]
    assert "return 3" in (ws / "m.py").read_text(encoding="utf-8")


def test_repair_excludes_unmentioned_edits_in_three_target_list(
        tmp_path, monkeypatch):
    variants = {
        "alpha": ["return 1 + 0", "return 1 + 0 + 0"],
        "beta": ["return 4", "return 3"],
        "gamma": ["return 2 + 0", "return 2 + 0 + 0"],
    }
    model = FakeModel(variants)
    code, payload, repair_names, _ = _run_main(
        monkeypatch, tmp_path, SOURCE_THREE, model,
        ["--replace", "m.py:alpha", "--replace", "m.py:beta",
         "--replace", "m.py:gamma"],
        "FAILED tests/test_mod.py::test_beta\nassert beta() == 3",
        "return 3")
    assert code == 0
    assert payload["passed"] is True
    assert repair_names == ["beta"]


def test_repair_targets_only_alpha_when_only_alpha_named(
        tmp_path, monkeypatch):
    variants = {
        "alpha": ["return 1 + 0", "return 7"],
        "beta": ["return 4", "return 3"],
    }
    model = FakeModel(variants)
    code, _payload, repair_names, _ = _run_main(
        monkeypatch, tmp_path, SOURCE_TWO, model,
        ["--replace", "m.py:alpha", "--replace", "m.py:beta"],
        "FAILED tests/test_mod.py::test_alpha\nassert alpha() == 7",
        "return 7")
    assert code == 0
    assert repair_names == ["alpha"]


def test_repair_keeps_class_name_match_for_method_edit(
        tmp_path, monkeypatch):
    variants = {
        "alpha": ["return 1 + 0", "return 1 + 0 + 0"],
        "delta": ["return 5", "return 6"],
    }
    model = FakeModel(variants)
    code, payload, repair_names, ws = _run_main(
        monkeypatch, tmp_path, SOURCE_CLASS, model,
        ["--replace", "m.py:alpha", "--add-method", "m.py:Widget.delta"],
        "FAILED tests/test_mod.py::test_widget_contract",
        "return 6")
    assert code == 0
    assert payload["passed"] is True
    assert repair_names == ["delta"]
    assert "return 6" in (ws / "m.py").read_text(encoding="utf-8")


def test_repair_falls_back_to_all_edits_when_no_name_named_control(
        tmp_path, monkeypatch):
    model = FakeModel(VARIANTS_TWO)
    code, _payload, repair_names, _ = _run_main(
        monkeypatch, tmp_path, SOURCE_TWO, model,
        ["--replace", "m.py:alpha", "--replace", "m.py:beta"],
        "FAILED tests/test_mod.py::test_smoke\nassert smoke()",
        "return 3")
    assert code == 0
    assert repair_names == ["alpha", "beta"]


def test_repair_includes_both_named_edits_control(tmp_path, monkeypatch):
    model = FakeModel(VARIANTS_TWO)
    code, _payload, repair_names, _ = _run_main(
        monkeypatch, tmp_path, SOURCE_TWO, model,
        ["--replace", "m.py:alpha", "--replace", "m.py:beta"],
        "FAILED tests/test_mod.py::test_alpha\nassert alpha() == 1\n"
        "FAILED tests/test_mod.py::test_beta\nassert beta() == 3",
        "return 3")
    assert code == 0
    assert repair_names == ["alpha", "beta"]
