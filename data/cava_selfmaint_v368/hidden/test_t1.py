"""Hidden tests for jobs.JobReceipt.validate trailing-newline output hashes.

Defect: JobReceipt.validate checks output hashes with HEX64_RE.match(...) where
HEX64_RE is ``^[0-9a-f]{64}$``. Python's ``$`` matches before one trailing
newline, so a 64-hex output hash followed by '\n' passes validation even though
the contract requires exactly 64 hex characters.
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


def _output_errors(receipt: JobReceipt) -> list[str]:
    return [error for error in receipt.validate()
            if error.startswith("output hash invalid:")]


def test_validate_rejects_lowercase_output_hash_with_trailing_newline():
    receipt = _receipt(outputs={"out.txt": "b" * 64 + "\n"})
    assert receipt.validate() == ["output hash invalid: out.txt"]


def test_validate_rejects_uppercase_output_hash_with_trailing_newline():
    receipt = _receipt(outputs={"out.txt": "B" * 64 + "\n"})
    assert receipt.validate() == ["output hash invalid: out.txt"]


def test_validate_rejects_mixed_hex_output_hash_with_trailing_newline():
    receipt = _receipt(
        outputs={"out.txt": "0123456789abcdef" * 4 + "\n"})
    assert receipt.validate() == ["output hash invalid: out.txt"]


def test_validate_reports_only_the_bad_output_hash():
    receipt = _receipt(outputs={
        "good.txt": "a" * 64,
        "bad.txt": "b" * 64 + "\n",
    })
    assert receipt.validate() == ["output hash invalid: bad.txt"]


def test_validate_reports_every_bad_output_hash():
    receipt = _receipt(outputs={
        "one.txt": "a" * 64 + "\n",
        "two.txt": "b" * 64 + "\n",
    })
    assert receipt.validate() == [
        "output hash invalid: one.txt",
        "output hash invalid: two.txt",
    ]


def test_from_dict_with_trailing_newline_output_hash_is_rejected():
    payload = _receipt(outputs={"out.txt": "b" * 64 + "\n"}).to_dict()
    receipt = JobReceipt.from_dict(payload)
    assert _output_errors(receipt) == ["output hash invalid: out.txt"]


def test_verify_receipt_reports_output_hash_with_trailing_newline():
    spec = _spec(outputs=["out.txt"])
    receipt = _receipt(
        job_id=spec.job_id,
        spec_digest=spec.digest(),
        outputs={"out.txt": "b" * 64 + "\n"},
    )
    report = verify_receipt(spec, receipt, {})
    assert report["ok"] is False
    assert report["problems"] == [
        "receipt: output hash invalid: out.txt",
        "missing output: out.txt",
    ]


def test_control_valid_lowercase_uppercase_and_mixed_output_hashes_accepted():
    assert _receipt(outputs={"out.txt": "b" * 64}).validate() == []
    assert _receipt(outputs={"out.txt": "B" * 64}).validate() == []
    assert _receipt(
        outputs={"out.txt": "0123456789abcdef" * 4}).validate() == []


def test_control_non_hex_and_wrong_length_output_hashes_rejected():
    for value in ("b" * 63, "b" * 65, "g" * 64, None, 123):
        receipt = _receipt(outputs={"out.txt": value})
        assert _output_errors(receipt) == ["output hash invalid: out.txt"]


def test_control_whitespace_and_multiple_newlines_rejected():
    for value in (" " + "b" * 64, "b" * 64 + " ", "b" * 64 + "\t",
                  "b" * 64 + "\r\n", "b" * 64 + "\n\n"):
        receipt = _receipt(outputs={"out.txt": value})
        assert _output_errors(receipt) == ["output hash invalid: out.txt"]


def test_control_unsafe_output_path_unchanged():
    receipt = _receipt(outputs={"../outside.txt": "b" * 64})
    assert any("output path must be a safe relative path" in error
               for error in receipt.validate())


def test_control_from_dict_roundtrip_valid_outputs_receipt():
    original = _receipt(outputs={"out.txt": "b" * 64})
    again = JobReceipt.from_dict(original.to_dict())
    assert again.validate() == []
    assert again.to_dict() == original.to_dict()
