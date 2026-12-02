from __future__ import annotations

import json

from research import agent_loop_suite


def test_scripted_suite_passes_all_tasks(tmp_path):
    out = tmp_path / "suite.json"
    code = agent_loop_suite.main(
        ["--proposer", "scripted", "--out", str(out)])
    assert code == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["tasks"] == 3
    assert summary["pass_at_1"] == 3
    assert summary["pass_at_k"] == 3
