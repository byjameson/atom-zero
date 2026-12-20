from __future__ import annotations

import json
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


def test_from_dict_rejects_malformed_payloads() -> None:
    with pytest.raises(TypeError):
        JobSpec.from_dict("not-an-object")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="missing required"):
        JobSpec.from_dict({"job_id": "eval-1"})
    with pytest.raises(TypeError):
        JobReceipt.from_dict([])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="missing required"):
        JobReceipt.from_dict({"job_id": "eval-1"})


@pytest.mark.parametrize("name", [
    "../secret.txt",
    "..\\secret.txt",
    "/etc/passwd",
    "C:/secret.txt",
    "a/../../b",
    "a//b",
    "",
])
def test_spec_rejects_unsafe_relative_paths(tmp_path: Path, name: str) -> None:
    assert spec(tmp_path, inputs={name: "a" * 64}).validate()
    assert spec(tmp_path, outputs=[name]).validate()


def test_spec_rejects_duplicate_outputs_and_bad_command(
        tmp_path: Path) -> None:
    duplicate = spec(tmp_path, outputs=["out.txt", "out.txt"])
    assert "duplicate output: out.txt" in duplicate.validate()
    bad_command = spec(tmp_path, command=[sys.executable, ""])
    assert "command entries must be non-empty strings" in bad_command.validate()


def test_spec_digest_is_canonical(tmp_path: Path) -> None:
    first = spec(tmp_path, inputs={"b.txt": "b" * 64, "a.txt": "a" * 64},
                 env={"B": "2", "A": "1"})
    second = spec(tmp_path, inputs={"a.txt": "a" * 64, "b.txt": "b" * 64},
                  env={"A": "1", "B": "2"})
    assert first.digest() == second.digest()
    again = JobSpec.from_dict(json.loads(json.dumps(first.to_dict())))
    assert again.digest() == first.digest()


def test_receipt_rejects_status_returncode_mismatch(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = JobReceipt(job_id=item.job_id, spec_digest=item.digest(),
                         provider="provider-1", status="ok", returncode=1)
    assert "status ok requires returncode 0" in receipt.validate()


def test_receipt_rejects_unsafe_output_path(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = JobReceipt(job_id=item.job_id, spec_digest=item.digest(),
                         provider="provider-1", status="ok", returncode=0,
                         outputs={"../outside.txt": "a" * 64})
    assert any("output path" in error for error in receipt.validate())


def test_verify_receipt_rejects_missing_output_hash(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    receipt.outputs.pop("out.txt")
    result = verify_receipt(item, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "missing output hash: out.txt" in result["problems"]


def test_verify_receipt_rejects_tampered_status(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    receipt.returncode = 3
    result = verify_receipt(item, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "receipt: status ok requires returncode 0" in result["problems"]


def test_verify_receipt_rejects_changed_spec(tmp_path: Path) -> None:
    item = spec(tmp_path)
    receipt = run_job(item, tmp_path)
    other = spec(tmp_path, command=[sys.executable, "-c",
                                    "open('out.txt','w').write('bye')"])
    result = verify_receipt(other, receipt, {"out.txt": tmp_path / "out.txt"})
    assert not result["ok"]
    assert "spec digest mismatch" in result["problems"]


def test_run_job_refuses_unsafe_input_path(tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("secret", encoding="utf-8")
    workdir = tmp_path / "work"
    item = spec(
        tmp_path,
        inputs={"../secret.txt": sha256_file(secret)},
        command=[sys.executable, "-c", "open('ran.txt','w').write('x')"],
        outputs=["ran.txt"],
    )
    with pytest.raises(ValueError, match="safe relative path"):
        run_job(item, workdir)
    assert not (workdir / "ran.txt").exists()


def test_safe_relative_name_rejects_windows_aliases():
    from atomzero.jobs import _safe_relative_name

    assert _safe_relative_name("out.txt")
    assert not _safe_relative_name(".. /secret.txt")
    assert not _safe_relative_name("out.txt.")
    assert not _safe_relative_name("dir /x")


def test_missing_declared_output_fails_the_job(tmp_path):
    import sys

    from atomzero.jobs import JobSpec, run_job

    spec = JobSpec(job_id="j", command=[sys.executable, "-c", "pass"],
                   image="img", outputs=["out.txt"])
    receipt = run_job(spec, tmp_path)
    assert receipt.status == "failed"
    assert receipt.outputs == {}


def test_verify_receipt_reports_an_unhashable_output_name():
    from atomzero.jobs import JobReceipt, JobSpec, verify_receipt

    spec = JobSpec(job_id="j", command=["x"], image="img", outputs=[["a"]])
    receipt = JobReceipt(job_id="j", spec_digest=spec.digest(), provider="p",
                         status="ok", returncode=0)
    report = verify_receipt(spec, receipt, {})
    assert report["ok"] is False
    assert any("safe relative path" in problem
               for problem in report["problems"])


def test_stale_outputs_are_not_attributed_to_the_run(tmp_path):
    import sys

    from atomzero.jobs import JobSpec, run_job

    (tmp_path / "out.txt").write_text("old result", encoding="utf-8")
    spec = JobSpec(job_id="j", command=[sys.executable, "-c", "pass"],
                   image="img", outputs=["out.txt"])
    receipt = run_job(spec, tmp_path)
    assert receipt.status == "failed"
    assert receipt.outputs == {}


"""Hidden tests for jobs._safe_relative_name reserved Windows device names."""

import pytest

from atomzero.jobs import JobReceipt, JobSpec, _safe_relative_name


@pytest.mark.parametrize("name", [
    "CON", "con.txt", "PRN", "aux.log", "NUL",
    "COM1", "LPT9", "sub/CON.txt"])
def test_safe_relative_name_rejects_reserved_device_names(name):
    assert _safe_relative_name(name) is False


def test_jobspec_validate_rejects_reserved_input_and_output_paths():
    spec = JobSpec(
        job_id="j", command=["x"], image="img",
        inputs={"NUL": "a" * 64}, outputs=["CON"])
    errors = spec.validate()
    assert any("input path" in error for error in errors)
    assert any("output path" in error for error in errors)


def test_jobreceipt_validate_rejects_reserved_output_path():
    spec = JobSpec(job_id="j", command=["x"], image="img")
    receipt = JobReceipt(
        job_id="j", spec_digest=spec.digest(), provider="p",
        status="ok", returncode=0, outputs={"aux.log": "b" * 64})
    errors = receipt.validate()
    assert any("output path" in error for error in errors)


def test_control_ordinary_names_still_accepted():
    for name in ("out.txt", "dir/out.txt", "console.txt",
                 "aux_file.txt", "COM10", "LPT10", "a.b.c"):
        assert _safe_relative_name(name) is True


def test_control_existing_unsafe_names_still_rejected():
    for name in ("../secret.txt", ".. /secret.txt", "/etc/passwd",
                 "C:/secret.txt", "a/../../b", "a//b", "",
                 "out.txt.", "dir /x", "..\\secret.txt"):
        assert _safe_relative_name(name) is False


def test_control_non_strings_and_valid_spec_unchanged():
    for bad in (None, 123, [], {}, object()):
        assert _safe_relative_name(bad) is False
    spec = JobSpec(
        job_id="j", command=["x"], image="img",
        inputs={"in.txt": "a" * 64}, outputs=["out.txt"])
    assert spec.validate() == []
    receipt = JobReceipt(
        job_id="j", spec_digest=spec.digest(), provider="p",
        status="ok", returncode=0, outputs={"out.txt": "b" * 64})
    assert receipt.validate() == []
