"""Verify, and conservatively repair, a uint16 corpus ``tokens.bin``.

Corpus v6 is written by ``research/make_corpus_v5.py`` with ``open("wb")``.
On Windows/NTFS the logical end of file (EOF) and the valid data length (VDL)
are separate pieces of metadata.  A stale directory view can report EOF 0
while the file's VDL already covers every appended byte.  That is a metadata
visibility problem, not proof that the data is gone.

This tool is read-only by default.  It:

* refuses to modify while any handle has ``tokens.bin`` open, and refuses
  even a read-only check when a Python writer is detected; non-writer system
  readers only add a snapshot warning;
* compares path-reported size, handle-reported EOF and ``fsutil`` VDL;
* checks the manifest (2 bytes per uint16 token, source sums, end token);
* checks the last token and samples head/middle/tail windows for invalid ids
  or an almost-all-zero tail (``--deep`` scans every token);
* with ``--fix``, raises EOF to VDL using ``fsutil file setEOF``, but only when
  the manifest proves VDL is a complete token stream and EOF <= VDL.  EOF is
  never lowered, so the command can never truncate token data;
* with ``--fix-manifest``, corrects only the manifest ``bytes`` field after the
  file is consistent, via an atomic replace.

If anything is ambiguous the tool prints the reason and exits non-zero instead
of modifying the file.

Usage:
  python research/verify_corpus_v6.py --dir data/scratch_corpus_v6
  python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --fix
  python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 \
      --fix-manifest
  python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --deep
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = "data/scratch_corpus_v6"
DEFAULT_END_TOKEN = 2
DEFAULT_SAMPLE_BYTES = 64 * 1024
DEEP_CHUNK_BYTES = 8 * 1024 * 1024
UINT16_MAX = 0xFFFF

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_REFUSED = 2


# ---------------------------------------------------------------------------
# Pure parsing / manifest validation
# ---------------------------------------------------------------------------

def parse_vdl_output(text: str) -> int:
    """Parse ``fsutil file queryValidData`` output.

    The English output is ``Valid Data Length is 0x... (12345)``.  Localized
    Windows keeps the hex value, so prefer the parenthesized decimal and fall
    back to the hex number.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty fsutil valid-data output")
    match = re.search(r"0x([0-9a-fA-F]+)\s*\(\s*(\d+)\s*\)", text)
    if match:
        value = int(match.group(2))
    else:
        match = re.search(r"0x([0-9a-fA-F]+)", text)
        if not match:
            raise ValueError(
                f"no valid-data length in fsutil output: {text.strip()!r}")
        value = int(match.group(1), 16)
    if value < 0:
        raise ValueError(f"negative valid-data length: {value}")
    return value


def tokens_for_bytes(byte_count: int) -> int:
    """Return uint16 token count, rejecting negative or odd byte counts."""
    if isinstance(byte_count, bool) or not isinstance(byte_count, int):
        raise TypeError("byte count must be an integer")
    if byte_count < 0:
        raise ValueError("byte count must be non-negative")
    if byte_count % 2:
        raise ValueError(f"{byte_count} bytes is not uint16-aligned")
    return byte_count // 2


def _manifest_int(container: dict, key: str) -> int | None:
    value = container.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


@dataclass(frozen=True)
class ManifestCheck:
    """Structural manifest check.

    ``ok`` deliberately ignores a ``bytes``/``tokens`` mismatch: ``bytes`` is
    derived from a post-close path stat and is the field this tool may repair.
    A missing, negative or non-integer ``bytes`` is still a hard error.
    """

    ok: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    tokens: int | None
    byte_count: int | None
    end_token: int | None
    vocab: int | None
    source_tokens: int | None
    docs: int | None
    has_sha256: bool


def validate_manifest(data: object) -> ManifestCheck:
    """Validate the parts of ``manifest.json`` the corpus depends on."""
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return ManifestCheck(
            False, ("manifest root is not a JSON object",), (), None, None,
            None, None, None, None, False)

    tokens = _manifest_int(data, "tokens")
    byte_count = _manifest_int(data, "bytes")
    end_token = _manifest_int(data, "end_token")
    vocab = _manifest_int(data, "vocab")

    if tokens is None:
        errors.append("manifest.tokens missing or not an integer")
    elif tokens < 0:
        errors.append(f"manifest.tokens is negative ({tokens})")
    if byte_count is None:
        errors.append("manifest.bytes missing or not an integer")
    elif byte_count < 0:
        errors.append(f"manifest.bytes is negative ({byte_count})")
    if end_token is None:
        errors.append("manifest.end_token missing or not an integer")
    elif not 0 <= end_token <= UINT16_MAX:
        errors.append(f"manifest.end_token out of uint16 range ({end_token})")

    if data.get("dtype") != "uint16-le":
        errors.append(
            f"manifest.dtype is {data.get('dtype')!r}, expected 'uint16-le'")
    schema = data.get("schema")
    if schema is None:
        warnings.append("manifest.schema is missing")
    elif schema != "atomzero.pretrain.v1":
        warnings.append(f"unexpected manifest.schema {schema!r}")

    if vocab is not None and not 1 <= vocab <= UINT16_MAX + 1:
        errors.append(f"manifest.vocab out of range ({vocab})")

    if tokens is not None and byte_count is not None:
        if byte_count != tokens * 2:
            # ``bytes`` is the field written from a post-close stat().  If
            # EOF was stale/0, this field is wrong even though the token
            # accounting is sound.  Keep it repairable instead of treating
            # it as a structural manifest failure.
            warnings.append(
                f"manifest.bytes {byte_count} != 2 * tokens {tokens} "
                "(bytes is repairable)")

    source_tokens: int | None = None
    docs: int | None = None
    sources = data.get("sources")
    if not isinstance(sources, dict) or not sources:
        errors.append("manifest.sources missing or empty")
    else:
        total = 0
        doc_total = 0
        usable = True
        for name, entry in sources.items():
            if not isinstance(entry, dict):
                errors.append(f"manifest.sources.{name} is not an object")
                usable = False
                continue
            entry_tokens = _manifest_int(entry, "tokens")
            entry_docs = _manifest_int(entry, "docs")
            if entry_tokens is None or entry_tokens < 0:
                errors.append(
                    f"manifest.sources.{name}.tokens missing/invalid")
                usable = False
            else:
                total += entry_tokens
                if entry_tokens == 0:
                    errors.append(
                        f"manifest.sources.{name}.tokens is zero")
            if entry_docs is None or entry_docs < 0:
                errors.append(
                    f"manifest.sources.{name}.docs missing/invalid")
                usable = False
            else:
                doc_total += entry_docs
        if usable:
            source_tokens = total
            docs = doc_total
            if tokens is not None and total != tokens:
                errors.append(
                    f"source token sum {total} != manifest.tokens {tokens}")

    has_sha256 = isinstance(data.get("sha256"), str) and bool(
        str(data["sha256"]).strip())
    return ManifestCheck(
        not errors, tuple(errors), tuple(warnings), tokens, byte_count,
        end_token, vocab, source_tokens, docs, has_sha256)


# ---------------------------------------------------------------------------
# Repair planning (pure)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RepairPlan:
    action: str  # "none" | "set_eof" | "refuse"
    target: int | None
    reasons: tuple[str, ...]


def plan_repair(
    eof: int,
    vdl: int | None,
    manifest: ManifestCheck | None,
    writer_state: str,
    path_bytes: int | None = None,
) -> RepairPlan:
    """Decide whether raising EOF to VDL is safe.

    The only write this tool can perform on ``tokens.bin`` is
    ``setEOF(path, VDL)`` with ``EOF < VDL``.  It never lowers EOF.
    """
    if writer_state == "open":
        return RepairPlan(
            "refuse", None, ("a writer/other handle has the file open",))
    if writer_state in {"unknown", "unsupported"}:
        return RepairPlan(
            "refuse", None,
            ("cannot prove that no process is appending to the file",))
    # "readers" is allowed for read-only planning; main refuses to modify
    # while any non-writer handle is still open.
    if vdl is None:
        return RepairPlan("refuse", None, ("valid data length is unavailable",))
    if eof < 0 or vdl < 0:
        return RepairPlan("refuse", None, ("negative file metadata",))
    if eof == 0 and vdl == 0:
        return RepairPlan(
            "refuse", None,
            ("EOF and VDL are both 0; there are no valid bytes to expose",))
    if eof == vdl:
        return RepairPlan("none", None, ("EOF already equals VDL",))
    if eof > vdl:
        return RepairPlan(
            "refuse", None,
            (f"EOF {eof} exceeds VDL {vdl}; lowering EOF would truncate data",
             "do not upload or truncate this file; inspect it first"))
    if eof < vdl:
        if eof % 2:
            return RepairPlan(
                "refuse", None, (f"EOF {eof} is not uint16-aligned",))
        if vdl % 2:
            return RepairPlan(
                "refuse", None, (f"VDL {vdl} is not uint16-aligned",))
        if manifest is None:
            return RepairPlan(
                "refuse", None,
                ("manifest.json is missing; cannot prove VDL is a complete "
                 "token stream",))
        if not manifest.ok:
            return RepairPlan(
                "refuse", None,
                ("manifest validation failed; fix the manifest first",))
        if (manifest.tokens is None or manifest.byte_count is None
                or manifest.end_token is None):
            return RepairPlan(
                "refuse", None, ("manifest lacks tokens/bytes/end_token",))
        if manifest.tokens * 2 != vdl:
            return RepairPlan(
                "refuse", None,
                (f"VDL/2 is {vdl // 2} tokens but manifest says "
                 f"{manifest.tokens}; refusing to expose an unverified tail",))
        if manifest.byte_count not in {0, eof, vdl}:
            return RepairPlan(
                "refuse", None,
                (f"manifest.bytes {manifest.byte_count} is not 0, current "
                 f"EOF {eof}, or VDL {vdl}",))
        if path_bytes is not None and path_bytes != eof:
            return RepairPlan(
                "refuse", None,
                (f"path-reported length {path_bytes} != handle EOF {eof}; "
                 "stale metadata, retry the check",))
        return RepairPlan(
            "set_eof", vdl,
            (f"EOF {eof} < VDL {vdl}; VDL matches manifest tokens",))
    return RepairPlan("refuse", None, ("unclassified EOF/VDL state",))


@dataclass(frozen=True)
class ManifestRepairPlan:
    action: str  # "none" | "update" | "refuse"
    target: int | None
    reasons: tuple[str, ...]


def plan_manifest_repair(
    manifest: ManifestCheck | None,
    eof: int,
    vdl: int | None,
    writer_state: str,
    last_token: int | None,
    path_bytes: int | None = None,
    previous_eof: int | None = None,
) -> ManifestRepairPlan:
    """Decide whether only ``manifest.bytes`` may be corrected."""
    if writer_state != "closed":
        return ManifestRepairPlan(
            "refuse", None,
            (f"writer state is {writer_state!r}, not 'closed'",))
    if vdl is None or vdl != eof:
        return ManifestRepairPlan(
            "refuse", None,
            (f"EOF {eof} and VDL {vdl} are not equal; repair the file first",))
    if eof <= 0 or eof % 2:
        return ManifestRepairPlan(
            "refuse", None, (f"unusable EOF {eof}",))
    if manifest is None:
        return ManifestRepairPlan(
            "refuse", None, ("manifest.json is missing or unparsable",))
    if not manifest.ok:
        return ManifestRepairPlan(
            "refuse", None, ("manifest validation failed",))
    if manifest.tokens is None or manifest.tokens * 2 != eof:
        return ManifestRepairPlan(
            "refuse", None,
            (f"manifest.tokens {manifest.tokens} != EOF/2 {eof // 2}",))
    if manifest.end_token is None or last_token != manifest.end_token:
        return ManifestRepairPlan(
            "refuse", None,
            (f"last token {last_token} != manifest end_token "
             f"{manifest.end_token}",))
    if path_bytes is not None and path_bytes != eof:
        return ManifestRepairPlan(
            "refuse", None,
            (f"path length {path_bytes} != handle EOF {eof}",))
    if manifest.byte_count == eof:
        return ManifestRepairPlan(
            "none", None, ("manifest.bytes already equals EOF",))
    if manifest.has_sha256:
        return ManifestRepairPlan(
            "refuse", None,
            ("manifest already has sha256; changing bytes would invalidate "
             "it, rerun finalize instead",))
    allowed = {0, eof}
    if previous_eof is not None:
        allowed.add(previous_eof)
    if manifest.byte_count not in allowed:
        return ManifestRepairPlan(
            "refuse", None,
            (f"manifest.bytes {manifest.byte_count} does not match any "
             f"observed EOF ({sorted(allowed)})",))
    return ManifestRepairPlan(
        "update", eof,
        (f"manifest.bytes {manifest.byte_count} -> {eof}",))


def manifest_with_bytes(manifest: dict, byte_count: int) -> dict:
    """Return a copy with only ``bytes`` replaced."""
    updated = dict(manifest)
    updated["bytes"] = byte_count
    return updated


# ---------------------------------------------------------------------------
# File inspection (read-only)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TailCheck:
    ok: bool
    errors: tuple[str, ...]
    last_token: int | None
    sampled_tokens: int
    sampled_invalid: int
    sampled_zero: int
    tail_zero_ratio: float


def _even_window(offset: int, length: int) -> int:
    if offset % 2:
        offset -= 1
    return max(0, min(offset, length))


def check_tail(
    handle: BinaryIO,
    expected_last: int | None,
    sample_bytes: int = DEFAULT_SAMPLE_BYTES,
    vocab: int | None = None,
) -> TailCheck:
    """Check the last token and sample head/middle/tail uint16 windows."""
    errors: list[str] = []
    if sample_bytes < 2 or sample_bytes % 2:
        raise ValueError("sample_bytes must be an even integer >= 2")
    try:
        saved = handle.tell()
    except (OSError, AttributeError):
        saved = None
    try:
        handle.seek(0, os.SEEK_END)
        length = handle.tell()
        if length < 2:
            return TailCheck(
                False, ("file is shorter than one uint16 token",), None,
                0, 0, 0, 0.0)
        if length % 2:
            return TailCheck(
                False, (f"file length {length} is not uint16-aligned",), None,
                0, 0, 0, 0.0)

        handle.seek(length - 2)
        raw = handle.read(2)
        if len(raw) != 2:
            return TailCheck(
                False, ("could not read the final uint16 token",), None,
                0, 0, 0, 0.0)
        last_token = struct.unpack("<H", raw)[0]
        if expected_last is not None and last_token != expected_last:
            errors.append(
                f"last token {last_token} != expected end token "
                f"{expected_last}")

        window = min(sample_bytes, length)
        if window % 2:
            window -= 1
        offsets = [
            0,
            _even_window((length - window) // 2, length),
            _even_window(length - window, length),
        ]
        seen: set[int] = set()
        sampled = 0
        invalid = 0
        zero = 0
        tail_zero = 0
        tail_tokens = 0
        for offset in offsets:
            if offset in seen:
                continue
            seen.add(offset)
            handle.seek(offset)
            data = handle.read(window)
            if len(data) != window or len(data) % 2:
                errors.append(f"short sample at byte offset {offset}")
                continue
            is_tail = offset == offsets[-1]
            for (token,) in struct.iter_unpack("<H", data):
                sampled += 1
                if token == 0:
                    zero += 1
                if vocab is not None and token >= vocab:
                    invalid += 1
                if is_tail:
                    tail_tokens += 1
                    if token == 0:
                        tail_zero += 1
        if invalid:
            errors.append(
                f"{invalid} sampled token ids are >= vocab {vocab}")
        tail_ratio = (tail_zero / tail_tokens) if tail_tokens else 0.0
        if tail_tokens >= 32 and tail_ratio >= 0.99:
            errors.append(
                "tail sample is >=99% zero tokens; possible zero-fill or "
                "truncation")
        return TailCheck(
            not errors, tuple(errors), last_token, sampled, invalid, zero,
            tail_ratio)
    finally:
        if saved is not None:
            handle.seek(saved)


@dataclass(frozen=True)
class DeepScan:
    ok: bool
    errors: tuple[str, ...]
    tokens: int
    invalid: int
    end_tokens: int
    last_token: int | None


def scan_file_tokens(
    path: Path,
    expected_last: int,
    vocab: int | None = None,
    chunk_bytes: int = DEEP_CHUNK_BYTES,
) -> DeepScan:
    """Read every token with numpy and check alignment/range/end token."""
    try:
        import numpy as np
    except Exception as exc:  # pragma: no cover - numpy is a project dep
        return DeepScan(
            False, (f"deep scan needs numpy: {exc}",), 0, 0, 0, None)
    errors: list[str] = []
    total = 0
    invalid = 0
    end_tokens = 0
    last_token: int | None = None
    carry = b""
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_bytes)
            if not chunk:
                break
            data = carry + chunk if carry else chunk
            usable = len(data) & ~1
            if usable:
                tokens = np.frombuffer(data[:usable], dtype="<u2")
                total += int(tokens.size)
                if vocab is not None:
                    invalid += int(np.count_nonzero(tokens >= vocab))
                end_tokens += int(np.count_nonzero(tokens == expected_last))
                last_token = int(tokens[-1])
            carry = data[usable:]
    if carry:
        errors.append(f"{len(carry)} trailing byte(s) are not uint16-aligned")
    if total == 0:
        errors.append("file contains no tokens")
    elif last_token != expected_last:
        errors.append(
            f"last token {last_token} != expected end token {expected_last}")
    if invalid:
        errors.append(f"{invalid} token ids are >= vocab {vocab}")
    return DeepScan(
        not errors, tuple(errors), total, invalid, end_tokens, last_token)


def read_lengths(path: Path) -> tuple[int, int]:
    """Return (path-reported bytes, handle-reported bytes)."""
    path_bytes = path.stat().st_size
    with path.open("rb") as handle:
        handle_bytes = os.fstat(handle.fileno()).st_size
    return path_bytes, handle_bytes


# ---------------------------------------------------------------------------
# Windows metadata / repairs
# ---------------------------------------------------------------------------

def query_vdl(path: Path) -> int:
    """Query NTFS valid data length through ``fsutil``."""
    if os.name != "nt":
        raise RuntimeError("fsutil is only available on Windows")
    proc = subprocess.run(
        ["fsutil", "file", "queryValidData", str(path)],
        capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"fsutil queryValidData failed ({proc.returncode}): {detail}")
    return parse_vdl_output(proc.stdout)


def set_eof(path: Path, size: int) -> None:
    """Set EOF with ``fsutil file setEOF`` (never used to lower EOF)."""
    if os.name != "nt":
        raise RuntimeError("fsutil is only available on Windows")
    if size <= 0:
        raise ValueError("refusing a non-positive EOF")
    proc = subprocess.run(
        ["fsutil", "file", "setEOF", str(path), str(size)],
        capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(
            f"fsutil file setEOF failed ({proc.returncode}): {detail}")


def probe_exclusive(path: Path) -> str:
    """Try to open the file denying all sharing.

    Returns ``open`` (a handle exists), ``closed`` (exclusive open succeeded),
    ``unknown`` (could not prove either way) or ``unsupported`` off Windows.
    """
    if os.name != "nt":
        return "unsupported"
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_file = kernel32.CreateFileW
    create_file.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create_file.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    generic_read = 0x80000000
    open_existing = 3
    file_attribute_normal = 0x80
    invalid = ctypes.c_void_p(-1).value
    handle = create_file(
        str(path), generic_read, 0, None, open_existing,
        file_attribute_normal, None)
    if handle in (None, invalid):
        error = ctypes.get_last_error()
        if error == 32:  # ERROR_SHARING_VIOLATION
            return "open"
        return "unknown"
    kernel32.CloseHandle(wintypes.HANDLE(handle))
    return "closed"


def parse_processes_using(text: str) -> list[tuple[int, str]]:
    """Parse ``fsutil file queryProcessesUsing /C`` output.

    Returns ``(pid, image_path)`` rows.  The table (non-CSV) form is accepted
    as a fallback.  This is a pure function so it can be tested off Windows.
    """
    rows: list[tuple[int, str]] = []
    for raw in text.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line:
            continue
        match = re.match(r"^(\d+),(.*)$", line)
        if match:
            image = match.group(2).strip().strip('"')
            rows.append((int(match.group(1)), image))
            continue
        match = re.match(r"^(\d+)\s+(.+\.exe)\s*$", line, re.IGNORECASE)
        if match:
            rows.append((int(match.group(1)), match.group(2).strip()))
    return rows


def query_processes_using(path: Path) -> list[tuple[int, str]] | None:
    """Return processes holding ``path`` open, or ``None`` if unknown."""
    if os.name != "nt":
        return None
    commands = [
        ["fsutil", "file", "queryProcessesUsing", "/C", str(path)],
        ["fsutil", "file", "queryProcessesUsing", str(path)],
    ]
    for command in commands:
        try:
            proc = subprocess.run(
                command, capture_output=True, text=True, errors="replace")
        except OSError:
            return None
        if proc.returncode == 0:
            return parse_processes_using(proc.stdout)
    return None


def is_python_process(image_path: str) -> bool:
    name = image_path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name in {"python.exe", "pythonw.exe", "py.exe"} or (
        name.startswith("python") and name.endswith(".exe"))


def classify_holders(holders: list[tuple[int, str]] | None) -> str:
    """Classify open handles as ``writer``, ``reader``, ``none`` or unknown."""
    if holders is None:
        return "unknown"
    if not holders:
        return "none"
    if any(is_python_process(image) for _, image in holders):
        return "writer"
    if any(not image.strip() for _, image in holders):
        return "unknown"
    return "reader"


def describe_holders(holders: list[tuple[int, str]]) -> str:
    return ", ".join(
        f"PID {pid} ({image or 'unknown image'})" for pid, image in holders)


def write_manifest_atomic(path: Path, manifest: dict) -> None:
    """Atomically replace manifest.json; never touches tokens.bin."""
    payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Verification report
# ---------------------------------------------------------------------------

@dataclass
class Verification:
    file_path: Path
    manifest_path: Path
    writer_state: str
    path_bytes: int | None = None
    handle_bytes: int | None = None
    vdl_bytes: int | None = None
    manifest_data: dict | None = None
    manifest: ManifestCheck | None = None
    tail: TailCheck | None = None
    deep: DeepScan | None = None
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    repair: RepairPlan = field(
        default_factory=lambda: RepairPlan(
            "refuse", None, ("verification did not run",)))

    @property
    def status(self) -> str:
        if self.writer_state == "open":
            return "refused"
        return "issues" if self.failures else "ok"


def collect(
    file_path: Path,
    manifest_path: Path,
    writer_state: str,
    deep: bool = False,
    sample_bytes: int = DEFAULT_SAMPLE_BYTES,
) -> Verification:
    result = Verification(file_path, manifest_path, writer_state)
    if not file_path.is_file():
        result.failures.append(f"file not found: {file_path}")
        result.repair = RepairPlan("refuse", None, ("file not found",))
        return result

    try:
        result.path_bytes, result.handle_bytes = read_lengths(file_path)
    except OSError as exc:
        result.failures.append(f"cannot stat file: {exc}")

    try:
        result.vdl_bytes = query_vdl(file_path)
    except (RuntimeError, ValueError) as exc:
        result.failures.append(f"valid-data query failed: {exc}")

    if manifest_path.is_file():
        try:
            result.manifest_data = json.loads(
                manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            result.failures.append(f"cannot read manifest.json: {exc}")
        else:
            result.manifest = validate_manifest(result.manifest_data)
            result.warnings.extend(result.manifest.warnings)
            result.failures.extend(
                f"manifest: {error}" for error in result.manifest.errors)
    else:
        result.failures.append(f"manifest.json not found: {manifest_path}")

    if (result.handle_bytes is not None and result.path_bytes is not None
            and result.path_bytes != result.handle_bytes):
        result.failures.append(
            f"path-reported length {result.path_bytes} != handle EOF "
            f"{result.handle_bytes}; stale directory metadata")

    if result.handle_bytes is None:
        result.repair = RepairPlan("refuse", None, ("file metadata missing",))
        return result

    eof = result.handle_bytes
    if eof == 0:
        result.failures.append(
            "logical EOF is 0; appended bytes are not exposed by the path")
    elif eof % 2:
        result.failures.append(f"EOF {eof} is not uint16-aligned")

    expected_last = (result.manifest.end_token
                     if result.manifest is not None
                     and result.manifest.end_token is not None
                     else DEFAULT_END_TOKEN)
    vocab = result.manifest.vocab if result.manifest is not None else None
    if eof >= 2 and eof % 2 == 0:
        try:
            with file_path.open("rb") as handle:
                result.tail = check_tail(
                    handle, expected_last, sample_bytes, vocab)
        except OSError as exc:
            result.failures.append(f"cannot read file tail: {exc}")
        else:
            result.failures.extend(
                f"file: {error}" for error in result.tail.errors)
    else:
        result.failures.append("cannot check the final token at the current EOF")

    if (deep and result.tail is not None
            and result.handle_bytes is not None
            and result.handle_bytes > 0 and result.handle_bytes % 2 == 0):
        result.deep = scan_file_tokens(file_path, expected_last, vocab)
        result.failures.extend(
            f"deep: {error}" for error in result.deep.errors)
        if (result.deep.ok and result.manifest is not None
                and result.manifest.docs is not None
                and result.deep.end_tokens < result.manifest.docs):
            result.failures.append(
                f"deep: only {result.deep.end_tokens} end tokens for "
                f"{result.manifest.docs} manifest documents")

    if result.manifest is not None and result.manifest.ok:
        if result.manifest.byte_count != eof:
            result.failures.append(
                f"manifest.bytes {result.manifest.byte_count} != EOF {eof}")
        expected_tokens = eof // 2 if eof % 2 == 0 else None
        if (expected_tokens is not None
                and result.manifest.tokens != expected_tokens):
            result.failures.append(
                f"manifest.tokens {result.manifest.tokens} != EOF/2 "
                f"{expected_tokens}")

    if (result.vdl_bytes is not None
            and result.vdl_bytes != result.handle_bytes):
        if result.vdl_bytes > result.handle_bytes:
            result.failures.append(
                f"VDL {result.vdl_bytes} exceeds EOF {result.handle_bytes} "
                f"by {result.vdl_bytes - result.handle_bytes}; data is "
                "present but not exposed")
        else:
            result.failures.append(
                f"EOF {result.handle_bytes} exceeds VDL {result.vdl_bytes} "
                f"by {result.handle_bytes - result.vdl_bytes}; bytes past "
                "VDL are not initialized (do not upload or truncate)")

    result.repair = plan_repair(
        result.handle_bytes, result.vdl_bytes, result.manifest,
        writer_state, result.path_bytes)
    return result


def _human_report(
    result: Verification, changes: list[str], fix_requested: bool,
    manifest_fix_requested: bool,
) -> None:
    print("corpus v6 verification")
    print(f"  file:      {result.file_path}")

    def number(value: int | None) -> str:
        return "?" if value is None else f"{value:,}"

    eof_text = number(result.handle_bytes)
    if result.handle_bytes is not None and result.handle_bytes % 2 == 0:
        eof_text += f" bytes ({result.handle_bytes // 2:,} tokens)"
    print(f"  EOF:       {eof_text}")
    print(f"  path size: {number(result.path_bytes)} bytes")
    print(f"  VDL:       {number(result.vdl_bytes)} bytes")
    print(f"  writer:    {result.writer_state}")
    if result.manifest is not None:
        print(
            f"  manifest:  {number(result.manifest.tokens)} tokens, "
            f"{number(result.manifest.byte_count)} bytes, "
            f"end={result.manifest.end_token}, vocab={result.manifest.vocab}")
    elif result.manifest_data is not None:
        print("  manifest:  present but invalid")
    else:
        print("  manifest:  missing or unreadable")

    if result.tail is not None:
        print(
            f"  tail:      last token {result.tail.last_token}, "
            f"{result.tail.sampled_tokens:,} sampled, "
            f"{result.tail.sampled_invalid} invalid, "
            f"{result.tail.tail_zero_ratio:.2%} tail zeros")
    if result.deep is not None:
        print(
            f"  deep:      {result.deep.tokens:,} tokens, "
            f"{result.deep.end_tokens:,} end tokens, "
            f"{result.deep.invalid} invalid")
    if result.repair.action == "set_eof":
        print(f"  repair:    safe candidate: setEOF {result.repair.target}")
    elif result.repair.action == "refuse":
        print(f"  repair:    refused ({'; '.join(result.repair.reasons)})")
    else:
        print("  repair:    not needed")

    for warning in result.warnings:
        print(f"[warn] {warning}")
    for failure in result.failures:
        print(f"[fail] {failure}")
    for change in changes:
        print(f"[done] {change}")
    if result.status == "ok" and not changes:
        print("[ok] file, VDL and manifest are consistent")
    elif result.status == "ok":
        print("[ok] repair verified; re-run the dry check")
    if not fix_requested and result.repair.action == "set_eof":
        print("[hint] a dry run does not write; add --fix to raise EOF to VDL")
    if (not manifest_fix_requested and result.manifest is not None
            and result.manifest.ok and result.handle_bytes is not None
            and result.manifest.byte_count != result.handle_bytes):
        print("[hint] add --fix-manifest to correct manifest.bytes")
    print()


def _report_dict(
    result: Verification, changes: list[str],
) -> dict:
    def manifest_dict() -> dict | None:
        if result.manifest is None:
            return None
        return {
            "ok": result.manifest.ok,
            "errors": list(result.manifest.errors),
            "warnings": list(result.manifest.warnings),
            "tokens": result.manifest.tokens,
            "bytes": result.manifest.byte_count,
            "end_token": result.manifest.end_token,
            "vocab": result.manifest.vocab,
            "source_tokens": result.manifest.source_tokens,
            "docs": result.manifest.docs,
            "has_sha256": result.manifest.has_sha256,
        }

    return {
        "file": str(result.file_path),
        "manifest_file": str(result.manifest_path),
        "writer_state": result.writer_state,
        "path_bytes": result.path_bytes,
        "handle_bytes": result.handle_bytes,
        "vdl_bytes": result.vdl_bytes,
        "manifest": manifest_dict(),
        "tail": None if result.tail is None else {
            "ok": result.tail.ok,
            "last_token": result.tail.last_token,
            "sampled_tokens": result.tail.sampled_tokens,
            "sampled_invalid": result.tail.sampled_invalid,
            "sampled_zero": result.tail.sampled_zero,
            "tail_zero_ratio": result.tail.tail_zero_ratio,
        },
        "deep": None if result.deep is None else {
            "ok": result.deep.ok,
            "tokens": result.deep.tokens,
            "end_tokens": result.deep.end_tokens,
            "invalid": result.deep.invalid,
            "last_token": result.deep.last_token,
        },
        "repair": {
            "action": result.repair.action,
            "target": result.repair.target,
            "reasons": list(result.repair.reasons),
        },
        "failures": list(result.failures),
        "warnings": list(result.warnings),
        "changes": list(changes),
        "status": result.status,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def inspect_open_state(
    path: Path, fix_requested: bool,
) -> tuple[str, str | None]:
    """Resolve ``closed`` / ``readers`` / ``open`` without guessing.

    A failed exclusive open is followed by ``fsutil file queryProcessesUsing``
    so a Windows Search/Defender reader does not look like the corpus writer.
    A Python image is treated as a possible writer; any unidentified image is
    treated as unsafe.  Modification always requires ``closed``.
    """
    exclusive = probe_exclusive(path)
    if exclusive == "closed":
        return "closed", None
    if exclusive != "open":
        return exclusive, (
            f"cannot prove the file is closed (probe state: {exclusive})")
    holders = query_processes_using(path)
    kind = classify_holders(holders)
    if kind == "none":
        # The handle may have closed between the two queries.
        if probe_exclusive(path) == "closed":
            return "closed", None
        return "open", (
            "an open handle exists but no owning process was reported; "
            "retry the check")
    described = describe_holders(holders or [])
    if kind == "writer":
        return "open", f"writer process has the file open: {described}"
    if kind == "unknown":
        return "open", (
            "file is open by process(es) that cannot be classified: "
            f"{described or 'unknown image'}")
    if fix_requested:
        return "open", (
            "non-writer process(es) have the file open; refusing to modify: "
            f"{described}")
    return "readers", (
        "file is open by non-writer process(es) "
        f"({described}); the report is a snapshot")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default=DEFAULT_DIR,
                        help=f"corpus directory (default: {DEFAULT_DIR})")
    parser.add_argument("--file", default=None,
                        help="override tokens.bin path")
    parser.add_argument("--manifest", default=None,
                        help="override manifest.json path")
    parser.add_argument("--fix", action="store_true",
                        help="raise EOF to VDL with fsutil file setEOF")
    parser.add_argument("--fix-manifest", action="store_true",
                        help="correct only manifest.bytes after the file is "
                             "consistent")
    parser.add_argument("--deep", action="store_true",
                        help="read every token (slow, ~12 GB)")
    parser.add_argument("--sample-bytes", type=int,
                        default=DEFAULT_SAMPLE_BYTES,
                        help="bytes per sampled window (default: 65536)")
    parser.add_argument("--json", action="store_true",
                        help="print the report as JSON")
    return parser.parse_args(argv)


def _resolve(path_text: str | None, fallback: Path) -> Path:
    if path_text is None:
        return fallback
    path = Path(path_text)
    return path if path.is_absolute() else ROOT / path


def _apply_eof_fix(
    result: Verification, target: int, sample_bytes: int,
) -> tuple[list[str], list[str]]:
    changes: list[str] = []
    errors: list[str] = []
    if result.handle_bytes is not None and target <= result.handle_bytes:
        return [], [
            f"refusing to lower EOF from {result.handle_bytes} to {target}"]
    if probe_exclusive(result.file_path) != "closed":
        return [], ["file gained an open handle; no repair attempted"]
    try:
        path_bytes, handle_bytes = read_lengths(result.file_path)
        if handle_bytes != result.handle_bytes or path_bytes != handle_bytes:
            return [], [
                f"file changed while fixing (EOF {handle_bytes}, path "
                f"{path_bytes}); no repair attempted"]
        vdl = query_vdl(result.file_path)
        if vdl != target:
            return [], [
                f"VDL changed from {target} to {vdl}; no repair attempted"]
        set_eof(result.file_path, target)
        changes.append(f"setEOF {result.file_path} {target}")
        new_path, new_handle = read_lengths(result.file_path)
        new_vdl = query_vdl(result.file_path)
        if new_handle != target or new_path != target:
            errors.append(
                f"post-fix length mismatch: handle {new_handle}, path "
                f"{new_path}, target {target}")
        if new_vdl != target:
            errors.append(
                f"post-fix VDL {new_vdl} != target {target}")
        tail = None
        if new_handle >= 2 and new_handle % 2 == 0:
            with result.file_path.open("rb") as handle:
                tail = check_tail(
                    handle,
                    result.manifest.end_token
                    if result.manifest is not None
                    and result.manifest.end_token is not None
                    else DEFAULT_END_TOKEN,
                    sample_bytes=sample_bytes,
                    vocab=result.manifest.vocab
                    if result.manifest is not None else None)
            errors.extend(f"post-fix tail: {error}" for error in tail.errors)
        else:
            errors.append("post-fix file has no readable tail")
    except (OSError, RuntimeError, ValueError) as exc:
        errors.append(f"EOF repair failed: {exc}")
    return changes, errors


def _reload_manifest(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _apply_manifest_fix(
    result: Verification, target: int,
) -> tuple[list[str], list[str]]:
    changes: list[str] = []
    errors: list[str] = []
    if probe_exclusive(result.file_path) != "closed":
        return [], ["file gained an open handle; no manifest change attempted"]
    if result.manifest_data is None:
        return [], ["manifest data is not loaded"]
    fresh = _reload_manifest(result.manifest_path)
    if fresh != result.manifest_data:
        return [], ["manifest.json changed while checking; retry"]
    try:
        path_bytes, handle_bytes = read_lengths(result.file_path)
        vdl = query_vdl(result.file_path)
    except (OSError, RuntimeError, ValueError) as exc:
        return [], [f"manifest repair check failed: {exc}"]
    if handle_bytes != target or path_bytes != target:
        return [], [
            f"file changed while fixing manifest (EOF {handle_bytes}, path "
            f"{path_bytes}, target {target})"]
    if vdl != target:
        return [], ["VDL changed while fixing manifest; retry"]
    if result.tail is None or not result.tail.ok:
        return [], ["file tail did not pass verification; manifest untouched"]
    updated = manifest_with_bytes(result.manifest_data, target)
    try:
        write_manifest_atomic(result.manifest_path, updated)
    except OSError as exc:
        return [], [f"manifest write failed: {exc}"]
    changes.append(
        f"manifest bytes {result.manifest.byte_count} -> {target} "
        f"({result.manifest_path})")
    return changes, errors


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    directory = Path(args.dir)
    if not directory.is_absolute():
        directory = ROOT / directory
    file_path = _resolve(args.file, directory / "tokens.bin")
    manifest_path = _resolve(args.manifest, directory / "manifest.json")

    if args.sample_bytes < 2 or args.sample_bytes % 2:
        print("error: --sample-bytes must be an even integer >= 2",
              file=sys.stderr)
        return EXIT_ISSUES
    if not file_path.is_file():
        print(f"error: {file_path} does not exist; nothing to verify",
              file=sys.stderr)
        return EXIT_ISSUES

    fix_requested = bool(args.fix or args.fix_manifest)
    writer_state, holder_message = inspect_open_state(
        file_path, fix_requested)
    if writer_state == "open":
        print(
            f"refusing: {holder_message or 'another handle has the file open'}; "
            "wait for the build process to exit",
            file=sys.stderr)
        return EXIT_REFUSED
    if fix_requested and writer_state != "closed":
        print(
            f"refusing to modify: {holder_message or writer_state}; cannot "
            "prove the build has exited", file=sys.stderr)
        return EXIT_REFUSED

    result = collect(
        file_path, manifest_path, writer_state, deep=args.deep,
        sample_bytes=args.sample_bytes)
    if holder_message:
        result.warnings.insert(0, holder_message)
    original_eof = result.handle_bytes
    changes: list[str] = []
    post_errors: list[str] = []

    if args.fix:
        if result.repair.action == "set_eof":
            assert result.repair.target is not None
            fix_changes, fix_errors = _apply_eof_fix(
                result, result.repair.target, args.sample_bytes)
            changes.extend(fix_changes)
            post_errors.extend(fix_errors)
        elif result.repair.action == "refuse":
            post_errors.append(
                "EOF repair refused: " + "; ".join(result.repair.reasons))
        result = collect(
            file_path, manifest_path, writer_state, deep=args.deep,
            sample_bytes=args.sample_bytes)

    if args.fix_manifest:
        plan = plan_manifest_repair(
            result.manifest, result.handle_bytes or -1, result.vdl_bytes,
            writer_state,
            result.tail.last_token if result.tail is not None else None,
            result.path_bytes, previous_eof=original_eof)
        if plan.action == "update":
            assert plan.target is not None
            manifest_changes, manifest_errors = _apply_manifest_fix(
                result, plan.target)
            changes.extend(manifest_changes)
            post_errors.extend(manifest_errors)
            result = collect(
                file_path, manifest_path, writer_state, deep=args.deep,
                sample_bytes=args.sample_bytes)
        elif plan.action == "refuse":
            post_errors.append(
                "manifest repair refused: " + "; ".join(plan.reasons))

    if changes and probe_exclusive(file_path) != "closed":
        post_errors.append(
            "file gained an open handle during repair; verify before use")

    result.failures.extend(post_errors)
    if args.json:
        print(json.dumps(_report_dict(result, changes), indent=2,
                         sort_keys=True))
    else:
        _human_report(
            result, changes, fix_requested=args.fix,
            manifest_fix_requested=args.fix_manifest)
    return EXIT_OK if result.status == "ok" else EXIT_ISSUES


if __name__ == "__main__":
    raise SystemExit(main())
