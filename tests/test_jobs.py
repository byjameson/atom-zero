from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

from atomzero.jobs import (JobReceipt, JobSpec, run_job, sha256_file,
                           verify_receipt)


def spec(tmp_path: Path, **overrides) -> JobSpec:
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


def test_spec_validate_and_digest(tmp_path: Path) -> None:
    item = spec(tmp_path)
    assert item.validate() == []
    again = JobSpec.from_dict(item.to_dict())
    assert again.digest() == item.digest()


def test_spec_rejects_bad_input_hash(tmp_path: Path) -> None:
    item = spec(tmp_path, inputs={"in.txt": "nope"})
    assert item.validate()


def test_run_and_verify(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    assert receipt.status == "ok"
    result = verify_receipt(item, receipt, {"out.txt": tmp_path / "out.txt"})
    assert result["ok"]
    assert receipt.outputs["out.txt"] == sha256_file(tmp_path / "out.txt")


def test_tampered_output_fails(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    (tmp_path / "out.txt").write_text("tampered")
    result = verify_receipt(item, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "output hash mismatch: out.txt" in result["problems"]


def test_missing_output_fails(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    (tmp_path / "out.txt").unlink()
    result = verify_receipt(item, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "missing output: out.txt" in result["problems"]


def test_spec_digest_mismatch_fails(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    other = spec(tmp_path, job_id="eval-2")
    result = verify_receipt(other, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "job_id mismatch" in result["problems"]


def test_failed_command_is_reported(tmp_path: Path) -> None:
    item = spec(tmp_path, command=[sys.executable, "-c", "raise SystemExit(3)"],
                outputs=[])
    receipt = run_job(item, tmp_path)
    assert receipt.status == "failed"
    assert receipt.returncode == 3
