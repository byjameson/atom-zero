"""Hidden tests for jobs.JobReceipt.validate trailing-newline spec digest.

Defect: JobReceipt.validate checks the spec digest with HEX64_RE.match(...)
where HEX64_RE is ``^[0-9a-f]{64}$``. Python's ``$`` matches before a single
trailing newline, so a 64-hex digest followed by '\n' passes validation even
though the contract requires exactly 64 hex characters.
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


def _receipt(**overrides) -> JobReceipt:
    payload = {
        "job_id": "eval-1",
        "spec_digest": "a" * 64,
        "provider": "provider-1",
        "status": "ok",
        "returncode": 0,
        "outputs": {},
    }
    payload.update(overrides)
    return JobReceipt(**payload)


def _digest_errors(receipt: JobReceipt) -> list[str]:
    return [error for error in receipt.validate()
            if error.startswith("spec_digest")]


def test_validate_rejects_spec_digest_with_trailing_newline():
    receipt = _receipt(spec_digest="a" * 64 + "\n")
    assert _digest_errors(receipt) == [
        "spec_digest must be 64 lowercase hex chars"]


def test_validate_rejects_uppercase_digest_with_trailing_newline():
    receipt = _receipt(spec_digest="A" * 64 + "\n")
    assert _digest_errors(receipt) == [
        "spec_digest must be 64 lowercase hex chars"]


def test_validate_rejects_mixed_hex_digest_with_trailing_newline():
    receipt = _receipt(spec_digest="0123456789abcdef" * 4 + "\n")
    assert _digest_errors(receipt) == [
        "spec_digest must be 64 lowercase hex chars"]


def test_validate_reports_only_the_digest_error():
    receipt = _receipt(spec_digest="a" * 64 + "\n")
    assert receipt.validate() == [
        "spec_digest must be 64 lowercase hex chars"]


def test_from_dict_with_trailing_newline_digest_is_rejected():
    payload = _receipt(spec_digest="b" * 64 + "\n").to_dict()
    receipt = JobReceipt.from_dict(payload)
    assert _digest_errors(receipt) == [
        "spec_digest must be 64 lowercase hex chars"]


def test_verify_receipt_reports_malformed_digest_with_trailing_newline():
    spec = _spec()
    receipt = _receipt(job_id=spec.job_id,
                       spec_digest=spec.digest() + "\n")
    report = verify_receipt(spec, receipt, {})
    assert report["ok"] is False
    assert any("spec_digest must be 64 lowercase hex chars" in problem
               for problem in report["problems"])


def test_control_valid_lowercase_and_uppercase_digest_accepted():
    assert _receipt(spec_digest="a" * 64).validate() == []
    assert _receipt(spec_digest="A" * 64).validate() == []
    assert _receipt(spec_digest="0123456789abcdef" * 4).validate() == []


def test_control_non_hex_and_wrong_length_digest_rejected():
    for value in ("a" * 63, "a" * 65, "g" * 64, None, 123):
        receipt = _receipt(spec_digest=value)
        assert _digest_errors(receipt), value


def test_control_multiple_trailing_newlines_rejected():
    receipt = _receipt(spec_digest="a" * 64 + "\n\n")
    assert _digest_errors(receipt)


def test_control_whitespace_around_digest_rejected():
    for value in (" " + "a" * 64, "a" * 64 + " ", "a" * 64 + "\t",
                  "a" * 64 + "\r\n"):
        receipt = _receipt(spec_digest=value)
        assert _digest_errors(receipt), repr(value)


def test_control_non_string_digest_rejected():
    for value in (None, 123, ["a" * 64], {"digest": "a" * 64}):
        receipt = _receipt(spec_digest=value)
        assert _digest_errors(receipt), repr(value)


def test_control_other_fields_validation_unchanged():
    assert "job_id is required" in _receipt(job_id="").validate()
    assert "provider is required" in _receipt(provider="").validate()
    assert "status must be ok or failed" in _receipt(status="maybe").validate()
    assert "returncode must be an integer" in _receipt(
        returncode=True).validate()
    assert "status ok requires returncode 0" in _receipt(
        status="ok", returncode=3).validate()


def test_control_valid_receipt_verify_still_works():
    spec = _spec()
    receipt = _receipt(job_id=spec.job_id, spec_digest=spec.digest())
    assert receipt.validate() == []
    assert verify_receipt(spec, receipt, {})["ok"] is True


def test_control_valid_outputs_hash_and_unsafe_path_unchanged():
    good = _receipt(outputs={"out.txt": "b" * 64})
    assert good.validate() == []
    bad = _receipt(outputs={"../outside.txt": "b" * 64})
    assert any("output path must be a safe relative path" in error
               for error in bad.validate())


def test_control_from_dict_roundtrip_valid_receipt():
    original = _receipt(outputs={"out.txt": "b" * 64})
    again = JobReceipt.from_dict(original.to_dict())
    assert again.validate() == []
    assert again.to_dict() == original.to_dict()
