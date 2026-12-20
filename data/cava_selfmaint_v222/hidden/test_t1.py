"""Hidden tests for jobs._safe_relative_name reserved Windows device names."""
from __future__ import annotations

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
