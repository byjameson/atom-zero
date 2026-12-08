"""Contract tests for the evaluation/training harness.

These catch the bug classes that already cost us runs:

- prompt-format drift between SFT training and evaluation;
- a patch/test path that cannot pass a correct patch;
- missing pytest in the GPU eval environment;
- OOD MBPP 11-40 leaking into training;
- metric/release parsing mistakes.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]

from research.code_prompts import file_fix_prompt, generate_prompt  # noqa: E402
from research.compare_adapters import generation_prompt  # noqa: E402


def test_file_fix_prompt_contract() -> None:
    prompt = file_fix_prompt(
        "buggy.py", "def f():\n    raise NotImplementedError\n")
    assert prompt.startswith("Fix this Python file so the tests pass.")
    assert "File: buggy.py" in prompt
    assert "Tests:\nnot available" in prompt
    assert prompt.endswith("Test failure:\nnone")


def test_generate_prompt_contract() -> None:
    prompt = generate_prompt("Return one.", "def f():")
    assert prompt.startswith("Write a Python function for this task.")
    assert "Signature: def f():" in prompt
    assert "complete function code" in prompt


def test_dense_instruction_uses_file_fix() -> None:
    from research.dense_proposer import DenseProposer

    obj = object.__new__(DenseProposer)
    obj._trim = lambda text, limit: text[:limit]
    task = SimpleNamespace(target_file="buggy.py", source_dir=ROOT,
                           prompt="spec")
    first = obj.instruction(
        task, "def f():\n    raise NotImplementedError\n", "")
    assert "Fix this Python file" in first
    assert "File: buggy.py" in first
    assert "Test failure:\nnone" in first
    repair = obj.instruction(task, "def f():\n    return 1\n",
                             "AssertionError: 1 != 2")
    assert "Tests:" in repair
    assert "AssertionError: 1 != 2" in repair


def test_eval_generation_prompt_is_the_raw_user_row() -> None:
    assert generation_prompt({"user": "U"}) == "<|user|> U <|assistant|>"


def _controller_run(tmp_path: Path, code: str):
    import research.structured_controller as sc

    source = tmp_path / "src"
    source.mkdir()
    (source / "buggy.py").write_text(
        "def f():\n    raise NotImplementedError\n", encoding="utf-8")
    (source / "test_buggy.py").write_text(
        "from buggy import f\n\n\ndef test_f():\n    assert f() == 1\n",
        encoding="utf-8")
    test_command = f"{sys.executable} -m pytest test_buggy.py -q"
    calls = [
        {"tool": "read_file", "args": {"path": "buggy.py"}},
        {"tool": "apply_patch",
         "args": {"path": "buggy.py", "content": code}},
        {"tool": "run_tests", "args": {"command": test_command}},
        {"tool": "finish", "args": {"summary": "done"}},
    ]
    controller = sc.Controller(
        sc.ScriptedPolicy(calls), max_steps=4, target_file="buggy.py",
        test_command=test_command, test_timeout=30)
    return controller.run(source, spec="")


def test_scripted_correct_patch_passes(tmp_path: Path) -> None:
    result = _controller_run(tmp_path, "def f():\n    return 1\n")
    assert result["success"] is True
    assert result["final_tests"]["passed"] is True


def test_scripted_wrong_patch_fails(tmp_path: Path) -> None:
    result = _controller_run(tmp_path, "def f():\n    return 2\n")
    assert result["success"] is False
    assert result["final_tests"]["passed"] is False


def test_report_summary_reads_counts(tmp_path: Path) -> None:
    from scripts.report_6b_eval import summary

    data = {
        "fresh_passed": 1, "fresh_examples": 6,
        "fresh_valid_tool_tasks": 6, "fresh_clean_tool_tasks": 5,
        "fresh_patch_tasks": 3,
        "mbpp_passed": 2, "mbpp_examples": 30,
        "mbpp_valid_tool_tasks": 30, "mbpp_clean_tool_tasks": 28,
        "mbpp_patch_tasks": 26,
        "tool_gate": {"pass": True},
    }
    path = tmp_path / "eval.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    out = summary(path)
    assert out["fresh"]["passed"] == 1
    assert out["mbpp"]["passed"] == 2
    assert out["mbpp"]["clean"] == 28
    assert out["tool_gate"]["pass"] is True


def _task_id(task: str) -> int | None:
    if not task or not str(task).startswith("mbpp_"):
        return None
    try:
        return int(str(task).rsplit("_", 1)[1])
    except ValueError:
        return None


def test_ood_11_40_is_excluded_from_training() -> None:
    for name in ("data/mbpp_code_sft/train.jsonl",
                 "data/mbpp_code_sft/eval.jsonl",
                 "data/code_sft_v2/train.jsonl",
                 "data/repair_sft/train.jsonl"):
        if not (ROOT / name).is_file():
            pytest.skip(f"missing {name}")
        rows = [json.loads(line) for line in
                (ROOT / name).read_text(encoding="utf-8").splitlines()
                if line.strip()]
        ids = [tid for tid in (_task_id(row.get("task")) for row in rows)
               if tid is not None]
        leaked = [tid for tid in ids if 11 <= tid <= 40]
        assert not leaked, (name, leaked[:5])


def test_train_eval_tasks_are_disjoint() -> None:
    def tasks(name: str) -> set[str]:
        rows = [json.loads(line) for line in
                (ROOT / name).read_text(encoding="utf-8").splitlines()
                if line.strip()]
        return {str(row.get("task")) for row in rows if row.get("task")}

    for name in ("data/mbpp_code_sft/train.jsonl",
                 "data/mbpp_code_sft/eval.jsonl"):
        if not (ROOT / name).is_file():
            pytest.skip(f"missing {name}")
    assert not (tasks("data/mbpp_code_sft/train.jsonl")
                & tasks("data/mbpp_code_sft/eval.jsonl"))


def test_gpu_eval_scripts_install_pytest() -> None:
    names = [
        "vast/run_eval_6b.sh", "vast/run_sft_6b.sh",
        "vast/run_eval_sft_v2.sh", "nebius/run_eval_sft_v2.sh",
        "nebius/run_eval_15b_hf.sh", "nebius/run_code_reality.sh",
    ]
    present = [name for name in names if (ROOT / name).is_file()]
    if not present:
        pytest.skip("no GPU eval scripts in this checkout")
    for name in present:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "pytest" in text, name


def test_release_gate_blocks_equal_passes(tmp_path: Path) -> None:
    payload = {
        "fresh_passed": 0, "fresh_examples": 6,
        "fresh_valid_tool_tasks": 6, "fresh_clean_tool_tasks": 6,
        "fresh_patch_tasks": 3,
        "mbpp_passed": 0, "mbpp_examples": 30,
        "mbpp_valid_tool_tasks": 30, "mbpp_clean_tool_tasks": 29,
        "mbpp_patch_tasks": 26,
        "tool_gate": {"pass": True},
    }
    base = tmp_path / "base.json"
    sft = tmp_path / "sft.json"
    base.write_text(json.dumps(payload), encoding="utf-8")
    sft.write_text(json.dumps(payload), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "scripts/release_6b_gate.py",
         "--base-json", str(base), "--sft-json", str(sft)],
        cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == 0
    assert "NOT SUPPORTED" in proc.stdout
    assert "CANDIDATE ONLY" in proc.stdout


def test_job_runners_upload_before_delete() -> None:
    cases = (
        ("nebius/job_runner.sh", "compute instance delete"),
        ("vast/job_runner.sh", "destroy instance"),
    )
    for name, delete in cases:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "upload_status.py" in text, name
        assert "timeout 600" in text, name
        assert delete in text, name
        assert text.index("upload_status.py") < text.index(delete), name


def test_reaper_selects_only_stale_atom_zero() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "reap_instances", ROOT / "scripts" / "reap_instances.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    now = 1_000_000.0
    rows = [
        {"id": "old", "name": "atom-zero-old",
         "created_epoch": now - 7 * 3600},
        {"id": "young", "name": "atom-zero-young",
         "created_epoch": now - 1 * 3600},
        {"id": "other", "name": "other-old",
         "created_epoch": now - 7 * 3600},
        {"id": "unknown", "name": "atom-zero-unknown",
         "created_epoch": None},
    ]
    stale = module.select_stale(rows, 6, "atom-zero", now=now)
    assert [row["id"] for row in stale] == ["old"]


def test_440_gate_requires_two_of_three(tmp_path: Path) -> None:
    for seed, score in ((13, 10), (17, 11), (23, 9)):
        (tmp_path / f"pipeline_15b_lora_v2_s{seed}_ood_b.json").write_text(
            json.dumps({"mbpp_passed": score, "mbpp_examples": 30}),
            encoding="utf-8")
    cmd = [sys.executable, "scripts/release_440_gate.py",
           "--results-dir", str(tmp_path), "--bar", "10"]
    passed = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert passed.returncode == 0
    assert "GATE PASS" in passed.stdout
    assert "2/3" in passed.stdout

    (tmp_path / "pipeline_15b_lora_v2_s17_ood_b.json").write_text(
        json.dumps({"mbpp_passed": 4, "mbpp_examples": 30}),
        encoding="utf-8")
    failed = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert failed.returncode == 1
    assert "GATE FAIL" in failed.stdout


def test_finished_job_reaper_selects_matching_instance() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "reap_finished_jobs",
        ROOT / "scripts" / "reap_finished_jobs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    now = 1_000_000.0
    rows = [
        {"id": "123", "label": "atom-zero-v2-s23",
         "actual_status": "running"},
        {"id": "999", "label": "other", "actual_status": "running"},
    ]
    status = {"instance_id": "123", "status": "ok",
              "finished_epoch": now - 60}
    assert [row["id"] for row in module.select_finished(
        rows, status, 3600, now=now)] == ["123"]
    status["status"] = "running"
    assert module.select_finished(rows, status, 3600, now=now) == []


def test_440_gate_excludes_leaked_ood_b_tasks() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "release_440_gate", ROOT / "scripts" / "release_440_gate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = [{"name": f"mbpp_{task}", "success": task in {41, 49, 67}}
            for task in range(41, 71)]
    clean, examples = module.clean_ood_b(
        {"mbpp_passed": 3, "mbpp_examples": 30, "mbpp": rows})
    assert clean == 1
    assert examples == 28
