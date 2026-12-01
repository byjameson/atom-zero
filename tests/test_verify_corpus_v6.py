"""CPU-only checks for research/verify_corpus_v6.py."""

from __future__ import annotations

import io
import json
import struct

import pytest

import research.verify_corpus_v6 as verify
from research.verify_corpus_v6 import (
    ManifestCheck,
    check_tail,
    manifest_with_bytes,
    parse_vdl_output,
    plan_manifest_repair,
    plan_repair,
    scan_file_tokens,
    tokens_for_bytes,
    validate_manifest,
)


def _manifest(**overrides) -> dict:
    data = {
        "schema": "atomzero.pretrain.v1",
        "dtype": "uint16-le",
        "tokens": 3,
        "bytes": 6,
        "end_token": 2,
        "vocab": 8192,
        "sources": {"fineweb_edu": {"tokens": 3, "docs": 1}},
    }
    data.update(overrides)
    return data


def _check(**overrides) -> ManifestCheck:
    return validate_manifest(_manifest(**overrides))


def _tokens(*ids: int) -> bytes:
    return b"".join(struct.pack("<H", token) for token in ids)


# ---------------------------------------------------------------------------
# fsutil output parsing
# ---------------------------------------------------------------------------

def test_parse_vdl_english() -> None:
    text = "Valid Data Length is 0x29866327a (11146769018)\n"
    assert parse_vdl_output(text) == 11_146_769_018


def test_parse_vdl_localized_prefix() -> None:
    text = "Geçerli veri uzunluğu 0x10 (16)\n"
    assert parse_vdl_output(text) == 16


def test_parse_vdl_hex_only() -> None:
    text = "Valid Data Length is 0x100000\n"
    assert parse_vdl_output(text) == 1_048_576


def test_parse_vdl_zero() -> None:
    assert parse_vdl_output("Valid Data Length is 0x0 (0)") == 0


def test_parse_vdl_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        parse_vdl_output("Error: the volume is not NTFS")


def test_parse_vdl_rejects_empty() -> None:
    with pytest.raises(ValueError):
        parse_vdl_output("   ")


# ---------------------------------------------------------------------------
# byte/token arithmetic
# ---------------------------------------------------------------------------

def test_tokens_for_bytes_accepts_even() -> None:
    assert tokens_for_bytes(6) == 3
    assert tokens_for_bytes(0) == 0


def test_tokens_for_bytes_rejects_odd() -> None:
    with pytest.raises(ValueError):
        tokens_for_bytes(7)


def test_tokens_for_bytes_rejects_negative() -> None:
    with pytest.raises(ValueError):
        tokens_for_bytes(-2)


def test_tokens_for_bytes_rejects_bool() -> None:
    with pytest.raises(TypeError):
        tokens_for_bytes(True)


# ---------------------------------------------------------------------------
# manifest validation
# ---------------------------------------------------------------------------

def test_manifest_ok() -> None:
    check = _check()
    assert check.ok
    assert check.tokens == 3
    assert check.byte_count == 6
    assert check.source_tokens == 3
    assert check.docs == 1
    assert check.errors == ()


def test_manifest_stale_bytes_is_repairable() -> None:
    check = _check(bytes=0)
    assert check.ok
    assert any("repairable" in warning for warning in check.warnings)


def test_manifest_wrong_dtype_is_error() -> None:
    check = _check(dtype="uint32-le")
    assert not check.ok
    assert any("uint16-le" in error for error in check.errors)


def test_manifest_bad_end_token_is_error() -> None:
    check = _check(end_token=70_000)
    assert not check.ok
    assert any("end_token" in error for error in check.errors)


def test_manifest_source_sum_mismatch_is_error() -> None:
    check = _check(sources={"fineweb_edu": {"tokens": 2, "docs": 1}})
    assert not check.ok
    assert any("source token sum" in error for error in check.errors)


def test_manifest_zero_source_is_error() -> None:
    check = _check(sources={"fineweb_edu": {"tokens": 0, "docs": 1}})
    assert not check.ok
    assert any("is zero" in error for error in check.errors)


def test_manifest_missing_docs_is_error() -> None:
    check = _check(sources={"fineweb_edu": {"tokens": 3}})
    assert not check.ok
    assert any("docs" in error for error in check.errors)


def test_manifest_non_object_is_error() -> None:
    check = validate_manifest([])
    assert not check.ok
    assert check.errors


def test_manifest_detects_sha256() -> None:
    check = _check(sha256="a" * 64)
    assert check.has_sha256


# ---------------------------------------------------------------------------
# EOF repair planning
# ---------------------------------------------------------------------------

def test_plan_noop_when_eof_matches_vdl() -> None:
    plan = plan_repair(100, 100, _check(tokens=50, bytes=100), "closed", 100)
    assert plan.action == "none"


def test_plan_sets_eof_when_zero_and_manifest_proves_length() -> None:
    check = _check(
        tokens=500,
        bytes=0,
        sources={"fineweb_edu": {"tokens": 500, "docs": 10}},
    )
    plan = plan_repair(0, 1000, check, "closed", 0)
    assert plan.action == "set_eof"
    assert plan.target == 1000


def test_plan_refuses_writer_open() -> None:
    plan = plan_repair(0, 1000, _check(), "open", 0)
    assert plan.action == "refuse"


def test_plan_refuses_unproven_writer_state() -> None:
    for state in ("unknown", "unsupported"):
        plan = plan_repair(0, 1000, _check(), state, 0)
        assert plan.action == "refuse"


def test_plan_refuses_lowering_eof() -> None:
    check = _check(tokens=500, bytes=1000)
    plan = plan_repair(1200, 1000, check, "closed", 1200)
    assert plan.action == "refuse"
    assert "truncate" in " ".join(plan.reasons)


def test_plan_refuses_odd_vdl() -> None:
    check = _check(tokens=5, bytes=0)
    plan = plan_repair(0, 11, check, "closed", 0)
    assert plan.action == "refuse"


def test_plan_refuses_missing_manifest() -> None:
    plan = plan_repair(0, 1000, None, "closed", 0)
    assert plan.action == "refuse"


def test_plan_refuses_manifest_token_mismatch() -> None:
    check = _check(
        tokens=400,
        bytes=800,
        sources={"fineweb_edu": {"tokens": 400, "docs": 10}},
    )
    plan = plan_repair(0, 1000, check, "closed", 0)
    assert plan.action == "refuse"
    assert "VDL/2" in " ".join(plan.reasons)


def test_plan_refuses_manifest_bytes_from_another_run() -> None:
    check = _check(
        tokens=500,
        bytes=7,
        sources={"fineweb_edu": {"tokens": 500, "docs": 10}},
    )
    plan = plan_repair(0, 1000, check, "closed", 0)
    assert plan.action == "refuse"


def test_plan_refuses_stale_path_length() -> None:
    check = _check(tokens=500, bytes=0)
    plan = plan_repair(0, 1000, check, "closed", 8)
    assert plan.action == "refuse"


def test_plan_refuses_both_zero() -> None:
    check = _check(tokens=0, bytes=0, sources={})
    plan = plan_repair(0, 0, check, "closed", 0)
    assert plan.action == "refuse"


def test_plan_can_extend_a_short_eof() -> None:
    check = _check(
        tokens=5,
        bytes=4,
        sources={"fineweb_edu": {"tokens": 5, "docs": 1}},
    )
    plan = plan_repair(4, 10, check, "closed", 4)
    assert plan.action == "set_eof"
    assert plan.target == 10


def test_plan_can_extend_when_manifest_bytes_is_stale_zero() -> None:
    check = _check(
        tokens=5,
        bytes=0,
        sources={"fineweb_edu": {"tokens": 5, "docs": 1}},
    )
    plan = plan_repair(4, 10, check, "closed", 4)
    assert plan.action == "set_eof"
    assert plan.target == 10


# ---------------------------------------------------------------------------
# manifest bytes repair planning
# ---------------------------------------------------------------------------

def _good_manifest(tokens: int = 5, byte_count: int = 10) -> ManifestCheck:
    return validate_manifest(_manifest(
        tokens=tokens,
        bytes=byte_count,
        sources={"fineweb_edu": {"tokens": tokens, "docs": 1}},
    ))


def test_manifest_repair_updates_stale_zero() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=0), 10, 10, "closed", 2, 10,
        previous_eof=0)
    assert plan.action == "update"
    assert plan.target == 10


def test_manifest_repair_noop_when_correct() -> None:
    plan = plan_manifest_repair(
        _good_manifest(), 10, 10, "closed", 2, 10, previous_eof=0)
    assert plan.action == "none"


def test_manifest_repair_refuses_sha256() -> None:
    check = validate_manifest(_manifest(
        tokens=5,
        bytes=0,
        sha256="a" * 64,
        sources={"fineweb_edu": {"tokens": 5, "docs": 1}},
    ))
    plan = plan_manifest_repair(check, 10, 10, "closed", 2, 10)
    assert plan.action == "refuse"
    assert "sha256" in " ".join(plan.reasons)


def test_manifest_repair_refuses_writer() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=0), 10, 10, "open", 2, 10)
    assert plan.action == "refuse"


def test_manifest_repair_refuses_unfixed_vdl() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=0), 10, 8, "closed", 2, 10)
    assert plan.action == "refuse"


def test_manifest_repair_refuses_bad_last_token() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=0), 10, 10, "closed", 7, 10)
    assert plan.action == "refuse"


def test_manifest_repair_allows_previous_eof() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=4), 10, 10, "closed", 2, 10,
        previous_eof=4)
    assert plan.action == "update"


def test_manifest_repair_refuses_unrelated_bytes() -> None:
    plan = plan_manifest_repair(
        _good_manifest(byte_count=4), 10, 10, "closed", 2, 10,
        previous_eof=0)
    assert plan.action == "refuse"


def test_manifest_with_bytes_only_changes_bytes() -> None:
    original = _manifest()
    updated = manifest_with_bytes(original, 12)
    assert updated["bytes"] == 12
    assert original["bytes"] == 6
    assert updated["tokens"] == original["tokens"]
    assert updated["sources"] == original["sources"]


# ---------------------------------------------------------------------------
# token inspection
# ---------------------------------------------------------------------------

def test_tail_check_accepts_end_token() -> None:
    check = check_tail(io.BytesIO(_tokens(5, 6, 7, 2)), 2,
                       sample_bytes=8)
    assert check.ok
    assert check.last_token == 2
    assert check.sampled_tokens == 4
    assert check.sampled_invalid == 0


def test_tail_check_rejects_wrong_end_token() -> None:
    check = check_tail(io.BytesIO(_tokens(5, 6, 7, 3)), 2,
                       sample_bytes=8)
    assert not check.ok
    assert any("last token" in error for error in check.errors)


def test_tail_check_rejects_invalid_vocab_id() -> None:
    check = check_tail(io.BytesIO(_tokens(9000, 2)), 2, sample_bytes=4,
                       vocab=8192)
    assert not check.ok
    assert any("vocab" in error for error in check.errors)


def test_tail_check_rejects_zero_filled_tail() -> None:
    check = check_tail(io.BytesIO(_tokens(*([0] * 200), 2)), 2,
                       sample_bytes=402)
    assert not check.ok
    assert any("zero" in error for error in check.errors)


def test_tail_check_rejects_empty_and_odd_files() -> None:
    empty = check_tail(io.BytesIO(b""), 2)
    odd = check_tail(io.BytesIO(b"\x02\x00\x00"), 2)
    assert not empty.ok
    assert not odd.ok


def test_tail_check_restores_position() -> None:
    stream = io.BytesIO(_tokens(5, 6, 7, 2))
    stream.seek(0)
    check_tail(stream, 2, sample_bytes=8)
    assert stream.tell() == 0


def test_deep_scan_accepts_valid_stream(tmp_path) -> None:
    path = tmp_path / "tokens.bin"
    path.write_bytes(_tokens(10, 11, 2, 12, 2))
    scan = scan_file_tokens(path, 2, vocab=8192)
    assert scan.ok
    assert scan.tokens == 5
    assert scan.end_tokens == 2
    assert scan.invalid == 0
    assert scan.last_token == 2


def test_deep_scan_rejects_odd_trailing_byte(tmp_path) -> None:
    path = tmp_path / "tokens.bin"
    path.write_bytes(_tokens(10, 2) + b"\x00")
    scan = scan_file_tokens(path, 2, vocab=8192)
    assert not scan.ok
    assert any("trailing" in error for error in scan.errors)


def test_deep_scan_rejects_invalid_id(tmp_path) -> None:
    path = tmp_path / "tokens.bin"
    path.write_bytes(_tokens(10, 9000, 2))
    scan = scan_file_tokens(path, 2, vocab=8192)
    assert not scan.ok
    assert scan.invalid == 1


def test_deep_scan_rejects_wrong_last_token(tmp_path) -> None:
    path = tmp_path / "tokens.bin"
    path.write_bytes(_tokens(10, 11, 3))
    scan = scan_file_tokens(path, 2, vocab=8192)
    assert not scan.ok
    assert any("last token" in error for error in scan.errors)


def test_deep_scan_chunk_boundary(tmp_path) -> None:
    path = tmp_path / "tokens.bin"
    # Force a one-byte chunk boundary through the carry logic.
    path.write_bytes(_tokens(10, 11, 2))
    scan = scan_file_tokens(path, 2, vocab=8192, chunk_bytes=3)
    assert scan.ok
    assert scan.tokens == 3
    assert scan.last_token == 2


def test_parse_processes_using_csv() -> None:
    text = (
        "Failed to acquire debug privilege; some process image paths may "
        "not be displayed.\n"
        "PID,Image Path\n"
        "123,C:\\Python311\\python.exe\n"
        "456,C:\\Windows\\System32\\SearchFilterHost.exe\n"
    )
    assert verify.parse_processes_using(text) == [
        (123, r"C:\Python311\python.exe"),
        (456, r"C:\Windows\System32\SearchFilterHost.exe"),
    ]


def test_parse_processes_using_table() -> None:
    text = (
        "        PID  Image Path\n"
        "      20888  C:\\Python311\\python.exe\n"
    )
    assert verify.parse_processes_using(text) == [
        (20888, r"C:\Python311\python.exe")]


def test_classify_holders() -> None:
    assert verify.classify_holders(None) == "unknown"
    assert verify.classify_holders([]) == "none"
    assert verify.classify_holders(
        [(1, r"C:\Python311\python.exe")]) == "writer"
    assert verify.classify_holders(
        [(2, r"C:\Windows\System32\SearchFilterHost.exe")]) == "reader"
    assert verify.classify_holders([(3, "")]) == "unknown"


def test_is_python_process() -> None:
    assert verify.is_python_process(r"C:\Python311\python.exe")
    assert verify.is_python_process(r"C:\Python311\PYTHONW.EXE")
    assert not verify.is_python_process(
        r"C:\Windows\System32\SearchFilterHost.exe")


def test_manifest_is_json_serializable() -> None:
    # Guards against accidentally putting tuples/Path objects in the report.
    payload = manifest_with_bytes(_manifest(), 6)
    assert json.loads(json.dumps(payload))["bytes"] == 6


# ---------------------------------------------------------------------------
# CLI integration with Windows calls mocked out
# ---------------------------------------------------------------------------

def _write_fixture(tmp_path, tokens: list[int], bytes_field: int):
    (tmp_path / "tokens.bin").write_bytes(_tokens(*tokens))
    manifest = _manifest(
        tokens=len(tokens),
        bytes=bytes_field,
        sources={"fineweb_edu": {"tokens": len(tokens), "docs": 1}},
    )
    (tmp_path / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return tmp_path / "manifest.json"


def test_main_refuses_while_writer_is_open(tmp_path, monkeypatch) -> None:
    manifest_path = _write_fixture(tmp_path, [10, 2], 4)
    before = (tmp_path / "tokens.bin").read_bytes()
    monkeypatch.setattr(verify, "probe_exclusive", lambda path: "open")
    monkeypatch.setattr(
        verify, "query_processes_using",
        lambda path: [(30724, r"C:\Python311\python.exe")])
    assert verify.main(["--dir", str(tmp_path)]) == 2
    assert (tmp_path / "tokens.bin").read_bytes() == before
    assert json.loads(manifest_path.read_text(encoding="utf-8"))["bytes"] == 4


def test_main_allows_reader_only_dry_run(tmp_path, monkeypatch) -> None:
    _write_fixture(tmp_path, [10, 2], 4)
    monkeypatch.setattr(verify, "probe_exclusive", lambda path: "open")
    monkeypatch.setattr(
        verify, "query_processes_using",
        lambda path: [(32600, r"C:\Windows\System32\SearchFilterHost.exe")])
    monkeypatch.setattr(verify, "query_vdl", lambda path: 4)
    assert verify.main(["--dir", str(tmp_path)]) == 0


def test_main_refuses_to_fix_with_reader_present(tmp_path, monkeypatch) -> None:
    manifest_path = _write_fixture(tmp_path, [10, 2], 4)
    before = (tmp_path / "tokens.bin").read_bytes()
    monkeypatch.setattr(verify, "probe_exclusive", lambda path: "open")
    monkeypatch.setattr(
        verify, "query_processes_using",
        lambda path: [(32600, r"C:\Windows\System32\SearchFilterHost.exe")])
    assert verify.main(["--dir", str(tmp_path), "--fix"]) == 2
    assert (tmp_path / "tokens.bin").read_bytes() == before
    assert json.loads(manifest_path.read_text(encoding="utf-8"))["bytes"] == 4


def test_main_fixes_simulated_zero_eof(tmp_path, monkeypatch) -> None:
    # 1000 bytes of valid token data, but the path/EOF view starts at 0 and
    # the manifest recorded bytes=0.  fsutil is mocked to expose the VDL.
    monkeypatch.setattr(verify, "probe_exclusive", lambda path: "closed")
    monkeypatch.setattr(verify, "query_vdl", lambda path: 1000)
    monkeypatch.setattr(
        verify, "read_lengths",
        lambda path: (path.stat().st_size, path.stat().st_size))

    def fake_set_eof(path, size: int) -> None:
        assert size == 1000
        path.write_bytes(_tokens(*([10] * 499), 2))

    monkeypatch.setattr(verify, "set_eof", fake_set_eof)
    manifest_path = _write_fixture(tmp_path, [], 0)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["tokens"] = 500
    manifest["sources"] = {"fineweb_edu": {"tokens": 500, "docs": 1}}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    assert verify.main(
        ["--dir", str(tmp_path), "--fix", "--fix-manifest"]) == 0
    assert (tmp_path / "tokens.bin").stat().st_size == 1000
    repaired = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert repaired["bytes"] == 1000
    assert repaired["tokens"] == 500
