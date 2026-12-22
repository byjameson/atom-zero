"""Hidden tests for JobSpec.validate trailing-newline input hashes.

Defect: JobSpec.validate checks input hashes with HEX64_RE.match(value.lower())
where HEX64_RE uses '^...$'. Python's '$' matches before a trailing newline, so
a value of 64 hex characters plus '\n' passes validation (and verify_receipt can
accept a spec carrying that malformed hash) instead of reporting an invalid
input hash.
"""
from __future__ import annotations

import pytest

from atomzero.jobs import JobReceipt, JobSpec, verify_receipt


def _spec(**overrides) -> JobSpec:
    payload = {
        "job_id": "eval-1",
        "command": ["run"],
        "image": "python:3.11",
        "inputs": {},
        "outputs": [],
        "timeout_s": 30,
        "redundancy": 1,
    }
    payload.update(overrides)
    return JobSpec(**payload)


def test_validate_rejects_input_hash_with_trailing_newline():
    spec = _spec(inputs={"in.txt": "a" * 64 + "\n"})
    errors = spec.validate()
    assert any("input hash invalid" in error for error in errors)


def test_validate_rejects_uppercase_hash_with_trailing_newline():
    spec = _spec(inputs={"in.txt": "A" * 64 + "\n"})
    errors = spec.validate()
    assert any("input hash invalid" in error for error in errors)


def test_validate_rejects_hash_with_multiple_trailing_newlines():
    spec = _spec(inputs={"in.txt": "a" * 64 + "\n\n"})
    errors = spec.validate()
    assert any("input hash invalid" in error for error in errors)


def test_validate_reports_only_the_malformed_input_name():
    spec = _spec(inputs={
        "good.txt": "a" * 64,
        "bad.txt": "b" * 64 + "\n",
    })
    errors = spec.validate()
    assert len(errors) == 1
    assert "bad.txt" in errors[0]


def test_verify_receipt_rejects_spec_with_trailing_newline_hash():
    spec = _spec(inputs={"in.txt": "a" * 64 + "\n"})
    receipt = JobReceipt(
        job_id=spec.job_id,
        spec_digest=spec.digest(),
        provider="provider-1",
        status="ok",
        returncode=0,
        outputs={},
    )
    report = verify_receipt(spec, receipt, {})
    assert report["ok"] is False
    assert any("input hash invalid" in problem
               for problem in report["problems"])


def test_control_valid_lowercase_and_uppercase_hashes_accepted():
    assert _spec(inputs={"a.txt": "a" * 64}).validate() == []
    assert _spec(inputs={"a.txt": "A" * 64}).validate() == []
    assert _spec(inputs={"a.txt": "0123456789abcdef" * 4}).validate() == []


def test_control_non_hex_and_wrong_length_hashes_rejected():
    for value in ("a" * 63, "a" * 65, "g" * 64, "a" * 64 + " ", " " + "a" * 64,
                  None, 123):
        errors = _spec(inputs={"a.txt": value}).validate()
        assert any("input hash invalid" in error for error in errors), value


def test_control_unsafe_input_path_still_rejected():
    spec = _spec(inputs={"../secret.txt": "a" * 64})
    errors = spec.validate()
    assert any("safe relative path" in error for error in errors)


def test_control_valid_spec_and_receipt_verify():
    spec = _spec(inputs={"in.txt": "a" * 64}, outputs=["out.txt"])
    assert spec.validate() == []
    receipt = JobReceipt(
        job_id=spec.job_id,
        spec_digest=spec.digest(),
        provider="provider-1",
        status="ok",
        returncode=0,
        outputs={},
    )
    report = verify_receipt(spec, receipt, {})
    assert report["ok"] is False  # missing output is still reported
    assert all("input hash invalid" not in problem
               for problem in report["problems"])


def test_control_duplicate_outputs_and_bad_command_unchanged():
    duplicate = _spec(outputs=["out.txt", "out.txt"])
    assert "duplicate output: out.txt" in duplicate.validate()
    bad_command = _spec(command=["run", ""])
    assert "command entries must be non-empty strings" in bad_command.validate()
