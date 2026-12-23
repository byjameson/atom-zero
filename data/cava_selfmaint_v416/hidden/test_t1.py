"""Hidden audit64 tests: verify_receipt ignores undeclared receipt outputs.

Target: atomzero/jobs.py::verify_receipt(). It checks every declared spec
output hash but never rejects extra keys in receipt.outputs, so a receipt that
claims an undeclared output (even when spec.outputs is empty) verifies as
{"ok": True, "problems": []}. Undeclared receipt output keys must be reported
and make ok false; declared hash matching/mismatch/missing behavior stays
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import sys

from atomzero.jobs import JobReceipt, JobSpec, run_job, sha256_file, verify_receipt


def _spec(tmp_path, **overrides):
    payload = {
        "job_id": "eval-1",
        "command": [sys.executable, "-c",
                    "open('out.txt','w').write('hello')"],
        "image": "python:3.11",
        "inputs": {},
        "outputs": ["out.txt"],
        "timeout_s": 30,
        "redundancy": 2,
    }
    payload.update(overrides)
    return JobSpec(**payload)


def _run(tmp_path, **overrides):
    item = _spec(tmp_path, **overrides)
    receipt = run_job(item, tmp_path)
    return item, receipt


def _verify(item, receipt, tmp_path, files=None):
    return verify_receipt(item, receipt,
                          files if files is not None
                          else {"out.txt": tmp_path / "out.txt"})


# ---------------------------------------------------------------- defects

def test_defect_extra_receipt_output_is_rejected(tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs["extra.txt"] = "a" * 64
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    assert any("unexpected output: extra.txt" in problem
               for problem in result["problems"])


def test_defect_extra_receipt_output_when_spec_has_no_outputs(tmp_path):
    item, receipt = _run(tmp_path, outputs=[])
    receipt.outputs["secret.txt"] = "b" * 64
    result = _verify(item, receipt, tmp_path, files={})
    assert result["ok"] is False
    assert any("unexpected output: secret.txt" in problem
               for problem in result["problems"])


def test_defect_multiple_extra_outputs_all_reported(tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs["extra1.txt"] = "c" * 64
    receipt.outputs["extra2.txt"] = "d" * 64
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    text = "\n".join(result["problems"])
    assert "unexpected output: extra1.txt" in text
    assert "unexpected output: extra2.txt" in text


def test_defect_extra_nested_output_is_rejected(tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs["sub/extra.txt"] = "e" * 64
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    assert any("unexpected output: sub/extra.txt" in problem
               for problem in result["problems"])


def test_defect_extra_output_with_declared_mismatch_still_fails_both(
        tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs["out.txt"] = "0" * 64
    receipt.outputs["extra.txt"] = "f" * 64
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    text = "\n".join(result["problems"])
    assert "output hash mismatch: out.txt" in text
    assert "unexpected output: extra.txt" in text


# ---------------------------------------------------------------- controls

def test_control_valid_declared_receipt_passes(tmp_path):
    item, receipt = _run(tmp_path)
    result = _verify(item, receipt, tmp_path)
    assert result == {"ok": True, "problems": []}
    assert receipt.outputs["out.txt"] == sha256_file(tmp_path / "out.txt")


def test_control_tampered_declared_hash_fails(tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs["out.txt"] = "0" * 64
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    assert "output hash mismatch: out.txt" in result["problems"]


def test_control_missing_receipt_hash_fails(tmp_path):
    item, receipt = _run(tmp_path)
    receipt.outputs.clear()
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    assert "missing output hash: out.txt" in result["problems"]


def test_control_missing_declared_file_fails(tmp_path):
    item, receipt = _run(tmp_path)
    (tmp_path / "out.txt").unlink()
    result = _verify(item, receipt, tmp_path)
    assert result["ok"] is False
    assert "missing output: out.txt" in result["problems"]


def test_control_receipt_validate_keeps_safe_hash_checks(tmp_path):
    item, receipt = _run(tmp_path)
    assert receipt.validate() == []
    receipt.outputs["../escape.txt"] = "a" * 64
    assert receipt.validate()


def test_control_declared_multiple_outputs_pass(tmp_path):
    item = JobSpec(
        job_id="eval-2",
        command=[sys.executable, "-c",
                 "open('a.txt','w').write('a'); open('b.txt','w').write('b')"],
        image="python:3.11", inputs={}, outputs=["a.txt", "b.txt"],
        timeout_s=30, redundancy=1)
    receipt = run_job(item, tmp_path)
    files = {"a.txt": tmp_path / "a.txt", "b.txt": tmp_path / "b.txt"}
    assert verify_receipt(item, receipt, files) == {
        "ok": True, "problems": []}
