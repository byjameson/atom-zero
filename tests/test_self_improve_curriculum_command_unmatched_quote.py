"""Hidden audit73 tests: self_improve._curriculum_command unmatched quote.

Target: atomzero/self_improve.py::_curriculum_command(). shlex.split() sits
outside the RunnerError wrapper around template formatting, so a shell string
with an unmatched quote raises raw ValueError and aborts _run_adapter_curriculum
/ run_loop instead of returning the documented status="error" block with
reasons=["command_invalid"]. Unmatched-quote templates must raise RunnerError
and become command_invalid blocks; valid shlex/list templates, placeholder
format errors, empty templates and normal curriculum execution stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.agent_runner import RunnerError
from atomzero.self_improve import (_curriculum_command, _run_adapter_curriculum,
                                   run_loop)


def _loop_args(tmp_path, command):
    return dict(
        signals={"adapter": {"promotable": 1, "candidates": 0}},
        allowed_files=[], checks=[], opt_in=True, approve=False,
        autonomous=True, repo_root=str(tmp_path),
        adapter_base="checkpoints/base",
        adapter_curriculum_command=command,
        adapter_curriculum_result=str(tmp_path / "result.json"),
        adapter_curriculum_out=str(tmp_path / "adapters"),
        adapter_curriculum_active_file=str(tmp_path / "active.json"),
        adapter_curriculum_final_eval=str(tmp_path / "mixed_eval.jsonl"),
        adapter_curriculum_data_dir=str(tmp_path / "data"),
    )


# ---------------------------------------------------------------- defects

def test_defect_single_unmatched_quote_raises_runner_error():
    with pytest.raises(RunnerError, match="invalid adapter curriculum command"):
        _curriculum_command("python run.py --arg 'unterminated", {})


def test_defect_double_unmatched_quote_raises_runner_error():
    with pytest.raises(RunnerError, match="invalid adapter curriculum command"):
        _curriculum_command('python run.py --arg "unterminated', {})


def test_defect_curriculum_block_unmatched_single_quote_is_command_invalid(tmp_path):
    block = _run_adapter_curriculum(
        command="python 'unterminated",
        repo_root=str(tmp_path),
        result_path=str(tmp_path / "result.json"))
    assert block["status"] == "error"
    assert block["reasons"] == ["command_invalid"]
    assert block["returncode"] is None
    assert block["gate_status"] is None
    assert block["elapsed_seconds"] == 0.0
    assert "invalid adapter curriculum command template" in block["error"]


def test_defect_curriculum_block_unmatched_double_quote_is_command_invalid(tmp_path):
    block = _run_adapter_curriculum(
        command='python "unterminated',
        repo_root=str(tmp_path),
        result_path=str(tmp_path / "result.json"))
    assert block["status"] == "error"
    assert block["reasons"] == ["command_invalid"]
    assert block["returncode"] is None
    assert "invalid adapter curriculum command template" in block["error"]


def test_defect_run_loop_unmatched_quote_records_curriculum_failed(tmp_path):
    out = run_loop(**_loop_args(tmp_path, "python 'unterminated"))
    assert out["status"] == "curriculum_failed"
    block = out["curriculum"]
    assert block["status"] == "error"
    assert block["reasons"] == ["command_invalid"]
    assert block["returncode"] is None
    assert "invalid adapter curriculum command template" in block["error"]
    assert not (tmp_path / "result.json").exists()


# ---------------------------------------------------------------- controls

def test_control_quoted_shlex_template_unchanged():
    argv = _curriculum_command(
        'python "a b.py" --base {base}', {"base": "ckpt"})
    assert argv == ["python", '"a b.py"', "--base", "ckpt"]


def test_control_list_template_and_nonstring_items_unchanged():
    assert _curriculum_command(
        ["python", "run.py", "--base", "{base}"], {"base": "B"}) == [
            "python", "run.py", "--base", "B"]
    assert _curriculum_command([1, "{base}"], {"base": "B"}) == ["1", "B"]


def test_control_missing_placeholder_and_format_error_still_runner_error():
    with pytest.raises(RunnerError, match="invalid adapter curriculum command template"):
        _curriculum_command("python {missing}", {})
    with pytest.raises(RunnerError, match="invalid adapter curriculum command template"):
        _curriculum_command("python {base", {"base": "x"})
    with pytest.raises(RunnerError, match="invalid adapter curriculum command template"):
        _curriculum_command("python {0}", {})


def test_control_empty_and_blank_templates_runner_error():
    for template in ("", "   ", [], ()):
        with pytest.raises(RunnerError, match="adapter curriculum command is empty"):
            _curriculum_command(template, {})


def test_control_valid_string_command_formatting_unchanged():
    argv = _curriculum_command(
        "python run.py --data-dir {data_dir} --base {base}",
        {"data_dir": "data/x", "base": "ckpt"})
    assert argv == ["python", "run.py", "--data-dir", "data/x",
                    "--base", "ckpt"]


def test_control_valid_list_command_runs_curriculum_block(tmp_path):
    block = _run_adapter_curriculum(
        command=["python", "-c", "pass"],
        repo_root=str(tmp_path),
        result_path=str(tmp_path / "missing_result.json"))
    assert block["status"] == "error"
    assert block["returncode"] == 0
    assert "result_missing" in block["reasons"]
    assert block["reasons"] != ["command_invalid"]
