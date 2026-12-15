"""Tests for the repair round budget after an applied-but-failing repair."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import research.cava_function_agent as agent


def test_repair_round_budget_allows_one_extra_round():
    assert agent.repair_round_budget(1, 0, True) is True
    assert agent.repair_round_budget(1, 1, True) is True
    assert agent.repair_round_budget(1, 2, True) is False
    assert agent.repair_round_budget(1, 1, False) is False
    assert agent.repair_round_budget(0, 0, True) is False


def test_extra_repair_round_after_applied_but_failing_repair(
        tmp_path, monkeypatch):
    ws = tmp_path
    (ws / "m.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
    (ws / "ISSUE.md").write_text("make f return x + 1", encoding="utf-8")
    state = {"calls": 0}
    blocks = [
        "```python\ndef f(x):\n    return x * 1\n```",
        "```python\ndef f(x):\n    return x + 0\n```",
        "```python\ndef f(x):\n    return x + 1\n```",
    ]

    def fake_model(prompt, url, max_new=agent.MAX_NEW):
        state["calls"] += 1
        if max_new == 256:
            return "plan: adjust the return expression"
        index = min(state["calls"] - 2, len(blocks) - 1)
        return blocks[index]

    def fake_tests(workspace, cmd):
        text = (Path(workspace) / "m.py").read_text(encoding="utf-8")
        passed = "return x + 1" in text
        output = "1 passed" if passed else "FAILED tests/test_x.py::test_f"
        return {"passed": passed, "output": output}

    monkeypatch.setattr(agent, "model", fake_model)
    monkeypatch.setattr(agent, "run_tests", fake_tests)
    code = agent.main([
        "--workspace", str(ws),
        "--issue", str(ws / "ISSUE.md"),
        "--test-cmd", "pytest -q",
        "--url", "http://fake/generate",
        "--max-repairs", "1",
        "--out", str(ws / "trace.json"),
        "--replace", "m.py:f",
    ])
    assert code == 0
    assert state["calls"] == 4
    assert "return x + 1" in (ws / "m.py").read_text(encoding="utf-8")
