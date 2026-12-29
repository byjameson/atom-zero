"""Standalone per-window NLL diagnostics and paired bootstrap comparison.

This is opt-in research tooling.  It does not modify
``research/eval_pretrain.py``, the frozen eval protocol, or the existing
``eval.json`` schema, and it is **not** a promotion gate.

Token accounting
----------------
Input is a raw little-endian ``uint16`` token stream (no header, no implicit
BOS/EOS), such as ``data/corpus_v6_shard_1gb.bin`` or a verified slice from
``research/jepa_newdirection_slices_manifest.json``.

A full window of ``window_size`` scored targets reads ``window_size + 1``
consecutive tokens ``ids = tokens[start : start + window_size + 1]`` and uses
the same causal shift as ``research/eval_pretrain.py`` /
``research/adapter_runtime.evaluate_bpb``:

    x = ids[:-1]   # window_size context tokens
    y = ids[1:]    # window_size target tokens (next-token predictions)

The first raw token in each window is context-only and is never scored; every
target position predicts the following token.  Windows are non-overlapping
with stride ``window_size + 1``.  ``per_window_nll`` holds each window's
token-mean NLL in nats/target token, ``per_window_nll_sum`` holds its summed
NLL, and ``per_window_token_counts``/``per_window_bytes`` expose the window
weights.  Aggregate NLL (token-mean cross entropy in nats/target) is
``sum(window nll sums) / sum(target tokens)``, aggregate bpb is
``sum(window nll sums) / ln(2) / sum(decoded UTF-8 bytes of target rows)``,
and ppl is ``exp(min(nll, 20.0))``, matching ``evaluate_bpb``.

Window selection modes:

* ``pretrain-last`` (default): exactly the ``research/eval_pretrain.py`` grid
  ``starts = np.arange(0, len(tokens) - window_size - 1, window_size + 1)``,
  requiring more than ``windows + 8`` full chunks and selecting the last
  ``--windows`` chunks.  Trailing tokens after the last selected chunk are
  excluded and reported in ``unused_trailing_tokens``.  With
  ``--include-partial-last`` a short tail window (2..window_size remaining raw
  tokens, i.e. 1..window_size-1 targets) is appended; a full tail chunk left
  out by the eval_pretrain stop rule is not appended in this mode.
* ``all``: every full non-overlapping window from offset 0 (plus, with
  ``--include-partial-last``, one short tail window when 2..window_size raw
  tokens remain).  A single leftover token cannot form a target and is
  recorded in ``unused_trailing_tokens``.

For an included partial last window, ``per_window_nll`` is still nats per
target token for that window, while the aggregate remains token-weighted
(sum of NLL sums / sum of target tokens).  The paired comparison reports both
the unweighted paired window-mean delta and the token-weighted aggregate
delta.

Slice manifest mode
-------------------
``--slice-manifest`` + ``--slice`` reads one verified slice using
``--slice-dir`` (``<slice>.bin``), ``--slice-cache`` (``<slice>.bin``), or
``--full-corpus`` (local byte range).  The slice size, byte range, and SHA-256
are checked against the manifest, and the window layout must match the
manifest's frozen ``protocol.windows`` x ``protocol.seq`` grid.  Network fetch
is intentionally not attempted.

Comparison
----------
``compare`` (alias ``bootstrap``) strict-loads two single diagnostic JSONs,
verifies their checksums and internal arithmetic, fails closed on any
metadata mismatch (data, slice/manifest, tokenizer, model config, window
protocol/layout, token counts), and computes paired per-window deltas
(candidate - control; negative means candidate is better), sign counts, and a
deterministic paired percentile bootstrap CI over windows.  Reports carry
``diagnostic_only: true`` and ``promotion_gate: false``.

Usage
-----
    python research/eval_window_diagnostics.py single \\
        --checkpoint artifacts/arm_a \\
        --data data/corpus_v6_shard_1gb.bin \\
        --tokenizer data/chat_en_bpe8k.json \\
        --window-size 512 --windows 64 --device cpu --out single_a.json

    python research/eval_window_diagnostics.py compare \\
        single_control.json single_candidate.json \\
        --resamples 10000 --seed 0 --confidence 0.95 \\
        --out compare.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from research.build_jepa_lm_slices import (  # noqa: E402
    sha256_bytes,
    sha256_file,
    strict_json_loads,
)

SCHEMA_SINGLE = "atomzero.eval_window_diagnostics.single.v1"
SCHEMA_COMPARE = "atomzero.eval_window_diagnostics.compare.v1"
SCHEMA_VERSION = 1
TOOL_NAME = "research/eval_window_diagnostics.py"
DEFAULT_TOKENIZER = "data/chat_en_bpe8k.json"
DEFAULT_WINDOW_SIZE = 512
DEFAULT_WINDOWS = 64
DEFAULT_RESAMPLES = 10000
DEFAULT_BOOTSTRAP_SEED = 0
DEFAULT_CONFIDENCE = 0.95
LN2 = math.log(2.0)
PPL_CLAMP = 20.0
DISCLAIMER = (
    "Diagnostic only. Per-window NLL and paired bootstrap intervals quantify "
    "held-out window sampling noise; this report is not a promotion gate."
)

SINGLE_REQUIRED_KEYS = (
    "schema", "version", "kind", "tool", "created_utc", "diagnostic_only",
    "promotion_gate", "disclaimer", "checkpoint",
    "checkpoint_model_pt_sha256", "model_config", "model_config_sha256",
    "params", "tokenizer", "tokenizer_sha256", "data", "data_sha256",
    "data_tokens", "window_size", "raw_tokens_per_window", "window_mode",
    "include_partial_last", "windows", "full_windows", "partial_windows",
    "tokens", "bytes", "skipped_prefix_tokens", "unused_trailing_tokens",
    "window_starts", "window_token_counts", "windows_sha256", "protocol",
    "counts", "aggregate", "nll", "loss", "bpb", "ppl", "per_window_nll",
    "per_window_nll_sum", "per_window_token_counts", "per_window_bytes",
    "per_window", "checksum_sha256",
)


class DiagnosticError(RuntimeError):
    """Fail-closed diagnostic error."""


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _resolve(path: str | Path) -> Path:
    value = Path(path).expanduser()
    return value if value.is_absolute() else (ROOT / value)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _require_int(value, label: str, minimum: int | None = None,
                 maximum: int | None = None) -> int:
    if not _is_int(value):
        raise DiagnosticError(f"{label} must be an integer, got {value!r}")
    value = int(value)
    if minimum is not None and value < minimum:
        raise DiagnosticError(f"{label} {value} < {minimum}")
    if maximum is not None and value > maximum:
        raise DiagnosticError(f"{label} {value} > {maximum}")
    return value


def _require_finite(value, label: str) -> float:
    if not _finite_number(value):
        raise DiagnosticError(f"{label} must be a finite number, got "
                              f"{value!r}")
    return float(value)


def _require_sha256(value, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise DiagnosticError(f"{label} must be a 64-char sha256 hex string")
    if any(ch not in "0123456789abcdef" for ch in value):
        raise DiagnosticError(f"{label} must be lowercase sha256 hex")
    return value


def _approx_equal(left, right, label: str, *, rel: float = 1e-9,
                  abs_tol: float = 1e-9) -> None:
    a = _require_finite(left, f"{label} left")
    b = _require_finite(right, f"{label} right")
    if not math.isclose(a, b, rel_tol=rel, abs_tol=abs_tol):
        raise DiagnosticError(
            f"{label} is inconsistent: {a!r} != {b!r}")


def canonical_json_sha256(obj) -> str:
    """SHA-256 of compact sorted-key ASCII JSON (deterministic)."""
    text = json.dumps(obj, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def compute_report_checksum(report: dict) -> str:
    if not isinstance(report, dict):
        raise DiagnosticError("report must be a JSON object")
    body = {key: value for key, value in report.items()
            if key != "checksum_sha256"}
    try:
        return canonical_json_sha256(body)
    except (TypeError, ValueError) as exc:
        raise DiagnosticError(
            f"report is not canonical-JSON serializable: {exc}") from exc


def seal_report(report: dict) -> dict:
    """Return a copy with a fresh ``checksum_sha256``."""
    sealed = dict(report)
    sealed.pop("checksum_sha256", None)
    sealed["checksum_sha256"] = compute_report_checksum(sealed)
    return sealed


def atomic_write_json(path: str | Path, obj: dict) -> None:
    """Atomically write deterministic ASCII-safe JSON with a trailing LF."""
    path = Path(path)
    if not isinstance(obj, dict):
        raise DiagnosticError("output must be a JSON object")
    try:
        text = json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True,
                          allow_nan=False) + "\n"
        text.encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise DiagnosticError(f"cannot serialize report as ASCII JSON: "
                              f"{exc}") from exc
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="ascii", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Window planning
# ---------------------------------------------------------------------------
def _normalize_window_mode(mode: str) -> str:
    value = str(mode or "").strip().lower().replace("_", "-")
    aliases = {
        "pretrain-last": "pretrain-last",
        "eval-pretrain": "pretrain-last",
        "eval-pretrain-last": "pretrain-last",
        "last": "pretrain-last",
        "all": "all",
    }
    if value not in aliases:
        raise DiagnosticError(
            "window_mode must be 'pretrain-last' or 'all', got "
            f"{mode!r}")
    return aliases[value]


def build_window_plan(n_tokens: int, window_size: int, windows: int | None = None,
                      mode: str = "pretrain-last",
                      include_partial_last: bool = False) -> dict:
    """Build deterministic non-overlapping window starts/token counts.

    ``window_size`` is the number of scored targets in a full window; each
    full window consumes ``window_size + 1`` raw tokens (first token is
    context-only).  See the module docstring for exact token accounting.
    """
    n_tokens = _require_int(n_tokens, "n_tokens", minimum=0)
    window_size = _require_int(window_size, "window_size", minimum=2)
    if windows is not None:
        windows = _require_int(windows, "windows", minimum=1)
    mode = _normalize_window_mode(mode)
    if not isinstance(include_partial_last, bool):
        raise DiagnosticError("include_partial_last must be a bool")
    stride = window_size + 1
    if mode == "pretrain-last":
        requested = DEFAULT_WINDOWS if windows is None else windows
        if n_tokens - window_size - 1 <= 0:
            starts: list[int] = []
        else:
            starts = list(range(0, n_tokens - window_size - 1, stride))
        if len(starts) <= requested + 8:
            raise DiagnosticError(
                f"corpus has too few chunks: {len(starts)} full chunks <= "
                f"windows+8 ({requested}+8)")
        selected = starts[-requested:]
        specs = [{"start": int(start), "target_tokens": int(window_size)}
                 for start in selected]
        skipped_prefix = int(selected[0])
        tail_start = int(selected[-1]) + stride
        leftover = max(0, n_tokens - tail_start)
        if include_partial_last and 2 <= leftover <= window_size:
            specs.append({"start": tail_start,
                          "target_tokens": int(leftover - 1)})
            unused_trailing = 0
        else:
            unused_trailing = leftover
    else:
        if windows is not None:
            raise DiagnosticError(
                "--windows is only supported with --window-mode "
                "pretrain-last")
        if n_tokens < stride:
            raise DiagnosticError(
                f"token stream too short for one window: {n_tokens} tokens "
                f"< {stride} (window_size+1)")
        starts = list(range(0, n_tokens - window_size, stride))
        specs = [{"start": int(start), "target_tokens": int(window_size)}
                 for start in starts]
        skipped_prefix = 0
        tail_start = int(starts[-1]) + stride
        leftover = max(0, n_tokens - tail_start)
        if include_partial_last and leftover >= 2:
            specs.append({"start": tail_start,
                          "target_tokens": int(leftover - 1)})
            unused_trailing = 0
        else:
            unused_trailing = leftover
    counts = [spec["target_tokens"] for spec in specs]
    return {
        "window_mode": mode,
        "window_size": int(window_size),
        "raw_tokens_per_window": int(stride),
        "windows_requested": requested if mode == "pretrain-last" else None,
        "include_partial_last": bool(include_partial_last),
        "window_starts": [spec["start"] for spec in specs],
        "window_token_counts": counts,
        "windows": len(specs),
        "full_windows": sum(1 for count in counts if count == window_size),
        "partial_windows": sum(1 for count in counts
                               if count < window_size),
        "target_tokens": int(sum(counts)),
        "skipped_prefix_tokens": int(skipped_prefix),
        "unused_trailing_tokens": int(unused_trailing),
    }


# ---------------------------------------------------------------------------
# Data loading (raw token stream or frozen-slice manifest)
# ---------------------------------------------------------------------------
def _load_raw_tokens(path_arg: str | Path, expected_sha256: str = ""):
    import numpy as np

    path = _resolve(path_arg)
    if not path.is_file():
        raise DiagnosticError(f"data file missing: {path}")
    size = path.stat().st_size
    if size == 0:
        raise DiagnosticError(f"data file is empty: {path}")
    if size % 2:
        raise DiagnosticError(
            f"data file is not uint16-aligned ({size} bytes): {path}")
    sha = sha256_file(path)
    if expected_sha256 and sha != str(expected_sha256).lower():
        raise DiagnosticError(
            f"data sha256 {sha} != expected {expected_sha256}")
    tokens = np.memmap(path, dtype="<u2", mode="r")
    meta = {
        "source": "raw_token_file",
        "path": str(path),
        "source_descriptor": str(path),
        "sha256": sha,
        "bytes": int(size),
        "tokens": int(len(tokens)),
        "dtype": "uint16-le",
        "slice": None,
        "manifest": None,
    }
    return tokens, meta


def _load_slice_tokens(manifest_arg: str, slice_name: str, *,
                       slice_dir: str = "", slice_cache: str = "",
                       full_corpus: str = "", expected_sha256: str = "",
                       window_size: int = DEFAULT_WINDOW_SIZE,
                       windows: int | None = None):
    import numpy as np

    manifest_path = _resolve(manifest_arg)
    if not manifest_path.is_file():
        raise DiagnosticError(f"slice manifest missing: {manifest_path}")
    raw_manifest = manifest_path.read_bytes()
    manifest_sha = sha256_bytes(raw_manifest)
    try:
        manifest = strict_json_loads(raw_manifest, "slice_manifest")
    except ValueError as exc:
        raise DiagnosticError(str(exc)) from exc
    from research.eval_lm_jepa import validate_eval_manifest

    problems = validate_eval_manifest(manifest)
    if problems:
        raise DiagnosticError(
            "slice manifest validation failed: " + "; ".join(problems))
    protocol = manifest["protocol"]
    if int(window_size) != int(protocol["seq"]):
        raise DiagnosticError(
            f"slice manifest protocol requires --window-size "
            f"{protocol['seq']} (got {window_size})")
    if windows is not None and int(windows) != int(protocol["windows"]):
        raise DiagnosticError(
            f"slice manifest protocol requires --windows "
            f"{protocol['windows']} (got {windows})")
    slices = manifest["slices"]
    if slice_name not in slices:
        raise DiagnosticError(
            f"requested slice {slice_name!r} not in manifest")
    entry = slices[slice_name]
    if not isinstance(entry, dict):
        raise DiagnosticError(f"slice {slice_name!r} entry is not an object")

    data_bytes = None
    source_descriptor = None
    if slice_dir:
        candidate = _resolve(slice_dir) / f"{slice_name}.bin"
        if not candidate.is_file():
            raise DiagnosticError(
                f"slice {slice_name} missing in --slice-dir: {candidate}")
        data_bytes = candidate.read_bytes()
        source_descriptor = str(candidate)
    elif slice_cache:
        candidate = _resolve(slice_cache) / f"{slice_name}.bin"
        if not candidate.is_file():
            raise DiagnosticError(
                f"slice {slice_name} missing in --slice-cache: "
                f"{candidate}")
        data_bytes = candidate.read_bytes()
        source_descriptor = str(candidate)
    elif full_corpus:
        corpus_path = _resolve(full_corpus)
        if not corpus_path.is_file():
            raise DiagnosticError(
                f"full corpus missing: {corpus_path}")
        byte_start = _require_int(entry.get("byte_start"),
                                  "slice byte_start", minimum=0)
        byte_end = _require_int(entry.get("byte_end_inclusive"),
                                "slice byte_end_inclusive", minimum=0)
        want = byte_end - byte_start + 1
        if want <= 0:
            raise DiagnosticError("slice byte range is empty/invalid")
        if corpus_path.stat().st_size < byte_end + 1:
            raise DiagnosticError(
                f"full corpus too short for slice byte range "
                f"{byte_start}-{byte_end}")
        with corpus_path.open("rb") as handle:
            handle.seek(byte_start)
            data_bytes = handle.read(want)
        if len(data_bytes) != want:
            raise DiagnosticError(
                f"short read for slice {slice_name}: "
                f"{len(data_bytes)} != {want}")
        source_descriptor = f"{corpus_path}@{byte_start}-{byte_end}"
    else:
        raise DiagnosticError(
            "slice manifest mode requires one of --slice-dir, "
            "--slice-cache, or --full-corpus (network fetch is disabled)")

    want_bytes = _require_int(entry.get("bytes"), "slice bytes", minimum=1)
    if len(data_bytes) != want_bytes:
        raise DiagnosticError(
            f"slice {slice_name} bytes {len(data_bytes)} != manifest "
            f"{want_bytes}")
    want_sha = _require_sha256(str(entry.get("sha256", "")).lower(),
                               f"slice {slice_name} manifest sha256")
    actual_sha = sha256_bytes(data_bytes)
    if actual_sha != want_sha:
        raise DiagnosticError(
            f"slice {slice_name} sha256 {actual_sha} != manifest {want_sha}")
    if expected_sha256 and actual_sha != str(expected_sha256).lower():
        raise DiagnosticError(
            f"slice {slice_name} sha256 {actual_sha} != expected "
            f"{expected_sha256}")
    if len(data_bytes) % 2:
        raise DiagnosticError(
            f"slice {slice_name} byte length {len(data_bytes)} not even")
    tokens = np.frombuffer(data_bytes, dtype="<u2")
    expected_tokens = int(protocol["windows"]) * (int(protocol["seq"]) + 1)
    if len(tokens) != expected_tokens:
        raise DiagnosticError(
            f"slice {slice_name} tokens {len(tokens)} != manifest "
            f"{expected_tokens}")
    vocab = int((manifest.get("corpus") or {}).get("vocab", 8192))
    if len(tokens) and (int(tokens.min()) < 0 or int(tokens.max()) >= vocab):
        raise DiagnosticError(
            f"slice {slice_name} token ids out of [0,{vocab})")
    meta = {
        "source": "slice_manifest",
        "path": source_descriptor,
        "source_descriptor": source_descriptor,
        "sha256": actual_sha,
        "bytes": int(len(data_bytes)),
        "tokens": int(len(tokens)),
        "dtype": "uint16-le",
        "slice": {
            "name": slice_name,
            "role": entry.get("role"),
            "domain": entry.get("domain"),
            "token_start": int(entry["token_start"]),
            "token_end_exclusive": int(entry["token_end_exclusive"]),
            "byte_start": int(entry["byte_start"]),
            "byte_end_inclusive": int(entry["byte_end_inclusive"]),
            "bytes": want_bytes,
            "sha256": want_sha,
            "manifest_sha256": manifest_sha,
        },
        "manifest": {
            "path": str(manifest_path),
            "sha256": manifest_sha,
            "schema": manifest.get("schema"),
            "status": manifest.get("status"),
        },
    }
    return tokens, meta, protocol


# ---------------------------------------------------------------------------
# Single-checkpoint evaluation
# ---------------------------------------------------------------------------
def run_single(*, checkpoint: str | Path, data: str | Path | None = None,
               tokenizer: str | Path = DEFAULT_TOKENIZER,
               window_size: int = DEFAULT_WINDOW_SIZE,
               windows: int | None = None,
               window_mode: str = "pretrain-last",
               include_partial_last: bool = False,
               device: str = "cpu",
               slice_manifest: str = "", slice_name: str = "",
               slice_dir: str = "", slice_cache: str = "",
               full_corpus: str = "",
               expected_data_sha256: str = "",
               expected_tokenizer_sha256: str = "") -> dict:
    """Evaluate one checkpoint and return a sealed per-window report."""
    import numpy as np
    import torch
    import torch.nn.functional as F

    window_size = _require_int(window_size, "window_size", minimum=2)
    if windows is not None:
        windows = _require_int(windows, "windows", minimum=1)
    if device not in ("cpu", "cuda"):
        raise DiagnosticError(f"unsupported device {device!r}")
    if slice_manifest or slice_name:
        if data:
            raise DiagnosticError(
                "provide either --data or --slice-manifest/--slice, not both")
        if not (slice_manifest and slice_name):
            raise DiagnosticError(
                "--slice-manifest and --slice must be provided together")
        tokens, data_meta, slice_protocol = _load_slice_tokens(
            slice_manifest, slice_name, slice_dir=slice_dir,
            slice_cache=slice_cache, full_corpus=full_corpus,
            expected_sha256=expected_data_sha256, window_size=window_size,
            windows=windows)
        plan = build_window_plan(
            len(tokens), window_size, windows=None, mode="all",
            include_partial_last=False)
        expected_windows = int(slice_protocol["windows"])
        if plan["windows"] != expected_windows:
            raise DiagnosticError(
                f"slice produced {plan['windows']} windows != manifest "
                f"{expected_windows}")
        if plan["unused_trailing_tokens"] != 0:
            raise DiagnosticError("slice has unused trailing tokens")
    else:
        if not data:
            raise DiagnosticError(
                "provide --data PATH or --slice-manifest/--slice")
        tokens, data_meta = _load_raw_tokens(
            data, expected_sha256=expected_data_sha256)
        plan = build_window_plan(
            len(tokens), window_size, windows=windows,
            mode=window_mode, include_partial_last=include_partial_last)

    checkpoint_path = _resolve(checkpoint)
    if checkpoint_path.is_file() and checkpoint_path.name == "model.pt":
        checkpoint_path = checkpoint_path.parent
    if not checkpoint_path.is_dir():
        raise DiagnosticError(
            f"checkpoint directory missing: {checkpoint_path}")
    model_pt = checkpoint_path / "model.pt"
    if not model_pt.is_file():
        raise DiagnosticError(f"checkpoint model.pt missing: {model_pt}")
    model_sha = sha256_file(model_pt)
    from research.eval_pretrain import load_model

    try:
        model, config, checkpoint_obj = load_model(checkpoint_path)
    except Exception as exc:  # noqa: BLE001
        raise DiagnosticError(
            f"cannot load checkpoint {model_pt}: {exc!r}") from exc
    if not isinstance(config, dict):
        raise DiagnosticError("checkpoint config is not an object")
    try:
        config_sha = canonical_json_sha256(config)
    except (TypeError, ValueError) as exc:
        raise DiagnosticError(
            f"checkpoint config is not canonical JSON: {exc}") from exc

    tok_path = _resolve(tokenizer)
    if not tok_path.is_file():
        raise DiagnosticError(f"tokenizer missing: {tok_path}")
    tok_bytes = tok_path.stat().st_size
    tok_sha = sha256_file(tok_path)
    if expected_tokenizer_sha256 and tok_sha != \
            str(expected_tokenizer_sha256).lower():
        raise DiagnosticError(
            f"tokenizer sha256 {tok_sha} != expected "
            f"{expected_tokenizer_sha256}")
    from research.adapter_runtime import load_tokenizer

    try:
        tok = load_tokenizer(tok_path)
    except Exception as exc:  # noqa: BLE001
        raise DiagnosticError(
            f"cannot load tokenizer {tok_path}: {exc!r}") from exc

    device_obj = torch.device(
        device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
    model.to(device_obj)
    model.eval()
    params = int(sum(p.numel() for p in model.parameters()))
    vocab = int(getattr(model, "vocab", config.get("vocab", 0)))

    xs = []
    ys = []
    for start, count in zip(plan["window_starts"],
                            plan["window_token_counts"]):
        ids = np.asarray(tokens[start:start + count + 1], dtype=np.int64)
        if len(ids) != count + 1:
            raise DiagnosticError(
                f"window at {start} short read: {len(ids)} != {count + 1}")
        if len(ids) and int(ids.max()) >= vocab:
            raise DiagnosticError(
                f"token id {int(ids.max())} >= model vocab {vocab} at "
                f"window {start}")
        xs.append(torch.from_numpy(ids[:-1]).unsqueeze(0))
        ys.append(torch.from_numpy(ids[1:]).unsqueeze(0))
    from research.eval_lm_jepa import hash_tensor_windows

    windows_sha = hash_tensor_windows(xs + ys)

    per_window = []
    per_window_nll = []
    per_window_nll_sum = []
    per_window_token_counts = []
    per_window_bytes = []
    total_nll = 0.0
    total_tokens = 0
    total_bytes = 0
    with torch.no_grad():
        for index, (x_cpu, y_cpu) in enumerate(zip(xs, ys)):
            x = x_cpu.to(device_obj)
            y = y_cpu.to(device_obj)
            logits = model(x)
            raw_sum = float(F.cross_entropy(
                logits.reshape(-1, model.vocab), y.reshape(-1),
                reduction="sum"))
            if not math.isfinite(raw_sum):
                raise DiagnosticError(
                    f"non-finite NLL sum at window {index}: {raw_sum!r}")
            count = int(y.numel())
            nbytes = len(tok.decode(y_cpu[0].tolist()).encode("utf-8"))
            nll = raw_sum / count
            bpb = raw_sum / LN2 / max(nbytes, 1)
            if not all(math.isfinite(v) for v in (nll, bpb)):
                raise DiagnosticError(
                    f"non-finite per-window metric at window {index}")
            total_nll += raw_sum
            total_tokens += count
            total_bytes += nbytes
            per_window_nll_sum.append(raw_sum)
            per_window_nll.append(nll)
            per_window_token_counts.append(count)
            per_window_bytes.append(int(nbytes))
            per_window.append({
                "index": int(index),
                "start": int(plan["window_starts"][index]),
                "target_tokens": int(count),
                "bytes": int(nbytes),
                "nll_sum": float(raw_sum),
                "nll": float(nll),
                "bpb": float(bpb),
            })
    if total_tokens <= 0:
        raise DiagnosticError("no target tokens scored")
    loss = total_nll / total_tokens
    bpb = total_nll / LN2 / max(total_bytes, 1)
    ppl = math.exp(min(loss, PPL_CLAMP))
    aggregate = {
        "nll": float(loss),
        "loss": float(loss),
        "bpb": float(bpb),
        "ppl": float(ppl),
        "tokens": int(total_tokens),
        "bytes": int(total_bytes),
    }
    step = checkpoint_obj.get("step") if isinstance(checkpoint_obj, dict) \
        else None
    seen = checkpoint_obj.get("seen") if isinstance(checkpoint_obj, dict) \
        else None
    protocol_name = ("eval_pretrain_last_windows"
                     if plan["window_mode"] == "pretrain-last"
                     else "all_full_windows")
    report = {
        "schema": SCHEMA_SINGLE,
        "version": SCHEMA_VERSION,
        "kind": "single",
        "tool": TOOL_NAME,
        "created_utc": now_utc(),
        "diagnostic_only": True,
        "promotion_gate": False,
        "disclaimer": DISCLAIMER,
        "checkpoint": {
            "path": str(checkpoint_path),
            "model_pt": str(model_pt),
            "model_pt_sha256": model_sha,
            "model_pt_bytes": int(model_pt.stat().st_size),
            "config": config,
            "config_sha256": config_sha,
            "params": params,
            "step": step,
            "seen": seen,
        },
        "checkpoint_path": str(checkpoint_path),
        "checkpoint_model_pt_sha256": model_sha,
        "model_config": config,
        "model_config_sha256": config_sha,
        "params": params,
        "step": step,
        "seen": seen,
        "tokenizer": {
            "path": str(tok_path),
            "sha256": tok_sha,
            "bytes": int(tok_bytes),
        },
        "tokenizer_path": str(tok_path),
        "tokenizer_sha256": tok_sha,
        "data": data_meta,
        "data_path": data_meta.get("path"),
        "data_sha256": data_meta["sha256"],
        "data_bytes": int(data_meta["bytes"]),
        "data_tokens": int(data_meta["tokens"]),
        "window_size": int(window_size),
        "raw_tokens_per_window": int(window_size + 1),
        "window_mode": plan["window_mode"],
        "include_partial_last": bool(plan["include_partial_last"]),
        "windows": int(plan["windows"]),
        "full_windows": int(plan["full_windows"]),
        "partial_windows": int(plan["partial_windows"]),
        "tokens": int(total_tokens),
        "bytes": int(total_bytes),
        "skipped_prefix_tokens": int(plan["skipped_prefix_tokens"]),
        "unused_trailing_tokens": int(plan["unused_trailing_tokens"]),
        "window_starts": list(plan["window_starts"]),
        "window_token_counts": list(plan["window_token_counts"]),
        "windows_sha256": windows_sha,
        "protocol": {
            "name": protocol_name,
            "window_mode": plan["window_mode"],
            "window_size": int(window_size),
            "raw_tokens_per_window": int(window_size + 1),
            "include_partial_last": bool(plan["include_partial_last"]),
            "windows_requested": plan["windows_requested"],
            "windows": int(plan["windows"]),
            "full_windows": int(plan["full_windows"]),
            "partial_windows": int(plan["partial_windows"]),
            "tokens": int(plan["target_tokens"]),
            "skipped_prefix_tokens": int(plan["skipped_prefix_tokens"]),
            "unused_trailing_tokens": int(plan["unused_trailing_tokens"]),
            "window_starts": list(plan["window_starts"]),
            "window_token_counts": list(plan["window_token_counts"]),
            "windows_sha256": windows_sha,
            "first_token_scored": False,
            "target_shift": 1,
            "first_window_semantics": (
                "each window reads window_size+1 raw tokens; x=ids[:-1], "
                "y=ids[1:]; first raw token is context-only and unscored; "
                "targets are next tokens; windows are non-overlapping "
                "stride window_size+1"),
            "partial_last_semantics": (
                "tail window appended only with --include-partial-last when "
                "at least 2 raw tokens remain; targets=remaining_raw-1; "
                "aggregate is token-weighted sum(NLL)/sum(targets)"),
        },
        "counts": {
            "windows": int(plan["windows"]),
            "full_windows": int(plan["full_windows"]),
            "partial_windows": int(plan["partial_windows"]),
            "target_tokens": int(total_tokens),
            "decoded_bytes": int(total_bytes),
            "source_tokens": int(data_meta["tokens"]),
            "skipped_prefix_tokens": int(plan["skipped_prefix_tokens"]),
            "unused_trailing_tokens": int(plan["unused_trailing_tokens"]),
        },
        "aggregate": aggregate,
        "nll": float(loss),
        "loss": float(loss),
        "bpb": float(bpb),
        "ppl": float(ppl),
        "per_window_nll": per_window_nll,
        "per_window_nll_sum": per_window_nll_sum,
        "per_window_token_counts": per_window_token_counts,
        "per_window_bytes": per_window_bytes,
        "per_window": per_window,
    }
    return seal_report(report)


# ---------------------------------------------------------------------------
# Single report validation (fail closed on missing keys / tamper)
# ---------------------------------------------------------------------------
def validate_single_report(report, label: str = "report") -> dict:
    if not isinstance(report, dict):
        raise DiagnosticError(f"{label}: expected JSON object")
    missing = [key for key in SINGLE_REQUIRED_KEYS if key not in report]
    if missing:
        raise DiagnosticError(
            f"{label}: missing keys: {', '.join(sorted(missing))}")
    if report.get("schema") != SCHEMA_SINGLE:
        raise DiagnosticError(
            f"{label}: schema {report.get('schema')!r} != {SCHEMA_SINGLE!r}")
    if report.get("version") != SCHEMA_VERSION:
        raise DiagnosticError(
            f"{label}: unsupported version {report.get('version')!r}")
    if report.get("kind") != "single":
        raise DiagnosticError(f"{label}: kind must be 'single'")
    if report.get("diagnostic_only") is not True or \
            report.get("promotion_gate") is not False:
        raise DiagnosticError(
            f"{label}: diagnostic_only/promotion_gate flags invalid")
    checksum = _require_sha256(report.get("checksum_sha256"),
                               f"{label}.checksum_sha256")
    actual_checksum = compute_report_checksum(report)
    if checksum != actual_checksum:
        raise DiagnosticError(
            f"{label}: checksum_sha256 mismatch (corrupt or tampered)")

    checkpoint = report["checkpoint"]
    if not isinstance(checkpoint, dict):
        raise DiagnosticError(f"{label}.checkpoint must be an object")
    for key in ("model_pt_sha256", "config_sha256", "config", "params"):
        if key not in checkpoint:
            raise DiagnosticError(
                f"{label}.checkpoint missing key: {key}")
    _require_sha256(checkpoint["model_pt_sha256"],
                    f"{label}.checkpoint.model_pt_sha256")
    if checkpoint["model_pt_sha256"] != report["checkpoint_model_pt_sha256"]:
        raise DiagnosticError(
            f"{label}: checkpoint_model_pt_sha256 inconsistent")
    config_sha = _require_sha256(checkpoint["config_sha256"],
                                 f"{label}.checkpoint.config_sha256")
    if config_sha != report["model_config_sha256"]:
        raise DiagnosticError(
            f"{label}: model_config_sha256 inconsistent")
    try:
        actual_config_sha = canonical_json_sha256(checkpoint["config"])
    except (TypeError, ValueError) as exc:
        raise DiagnosticError(
            f"{label}: checkpoint config not canonical JSON: {exc}") from exc
    if actual_config_sha != config_sha:
        raise DiagnosticError(
            f"{label}: model_config_sha256 does not match checkpoint config")
    if checkpoint["config"] != report["model_config"]:
        raise DiagnosticError(f"{label}: model_config inconsistent")
    ckpt_params = _require_int(checkpoint.get("params"),
                               f"{label}.checkpoint.params", minimum=0)
    if ckpt_params != _require_int(report["params"], f"{label}.params",
                                   minimum=0):
        raise DiagnosticError(f"{label}: params inconsistent")

    tokenizer = report["tokenizer"]
    if not isinstance(tokenizer, dict):
        raise DiagnosticError(f"{label}.tokenizer must be an object")
    tok_sha = _require_sha256(tokenizer.get("sha256"),
                              f"{label}.tokenizer.sha256")
    if tok_sha != _require_sha256(report["tokenizer_sha256"],
                                  f"{label}.tokenizer_sha256"):
        raise DiagnosticError(f"{label}: tokenizer_sha256 inconsistent")

    data = report["data"]
    if not isinstance(data, dict):
        raise DiagnosticError(f"{label}.data must be an object")
    for key in ("source", "sha256", "bytes", "tokens", "dtype"):
        if key not in data:
            raise DiagnosticError(f"{label}.data missing key: {key}")
    data_sha = _require_sha256(data["sha256"], f"{label}.data.sha256")
    if data_sha != _require_sha256(report["data_sha256"],
                                   f"{label}.data_sha256"):
        raise DiagnosticError(f"{label}: data_sha256 inconsistent")
    data_bytes = _require_int(data["bytes"], f"{label}.data.bytes",
                              minimum=1)
    data_tokens = _require_int(data["tokens"], f"{label}.data.tokens",
                               minimum=1)
    if data_tokens != _require_int(report["data_tokens"],
                                   f"{label}.data_tokens", minimum=1):
        raise DiagnosticError(f"{label}: data_tokens inconsistent")
    if data.get("dtype") != "uint16-le":
        raise DiagnosticError(f"{label}: data.dtype must be 'uint16-le'")

    window_size = _require_int(report["window_size"],
                               f"{label}.window_size", minimum=2)
    raw_per_window = _require_int(report["raw_tokens_per_window"],
                                  f"{label}.raw_tokens_per_window",
                                  minimum=3)
    if raw_per_window != window_size + 1:
        raise DiagnosticError(
            f"{label}: raw_tokens_per_window != window_size+1")
    windows_count = _require_int(report["windows"], f"{label}.windows",
                                 minimum=1)
    full_windows = _require_int(report["full_windows"],
                                f"{label}.full_windows", minimum=0)
    partial_windows = _require_int(report["partial_windows"],
                                   f"{label}.partial_windows", minimum=0)
    if full_windows + partial_windows != windows_count:
        raise DiagnosticError(
            f"{label}: full_windows + partial_windows != windows")
    window_mode = report["window_mode"]
    if window_mode not in ("pretrain-last", "all"):
        raise DiagnosticError(f"{label}: invalid window_mode {window_mode!r}")
    include_partial = report["include_partial_last"]
    if not isinstance(include_partial, bool):
        raise DiagnosticError(f"{label}: include_partial_last must be bool")
    if partial_windows and not include_partial:
        raise DiagnosticError(
            f"{label}: partial windows present without include_partial_last")

    window_starts = report["window_starts"]
    window_token_counts = report["window_token_counts"]
    if not isinstance(window_starts, list) or not isinstance(
            window_token_counts, list):
        raise DiagnosticError(
            f"{label}: window_starts/window_token_counts must be lists")
    if len(window_starts) != windows_count or len(window_token_counts) != \
            windows_count:
        raise DiagnosticError(
            f"{label}: window_starts/window_token_counts length mismatch")
    for index, start in enumerate(window_starts):
        _require_int(start, f"{label}.window_starts[{index}]", minimum=0)
    for index, count in enumerate(window_token_counts):
        _require_int(count, f"{label}.window_token_counts[{index}]",
                     minimum=1, maximum=window_size)
    if window_starts[0] != _require_int(report["skipped_prefix_tokens"],
                                        f"{label}.skipped_prefix_tokens",
                                        minimum=0):
        raise DiagnosticError(f"{label}: skipped_prefix_tokens inconsistent")
    for index in range(1, windows_count):
        if window_starts[index] != window_starts[index - 1] + raw_per_window:
            raise DiagnosticError(
                f"{label}: window_starts must be contiguous stride "
                "window_size+1")
    last_end = window_starts[-1] + window_token_counts[-1] + 1
    unused_trailing = _require_int(report["unused_trailing_tokens"],
                                   f"{label}.unused_trailing_tokens",
                                   minimum=0)
    if last_end + unused_trailing != data_tokens:
        raise DiagnosticError(
            f"{label}: window layout does not account for all data tokens")
    if sum(1 for count in window_token_counts if count == window_size) != \
            full_windows:
        raise DiagnosticError(f"{label}: full_windows count inconsistent")
    if sum(1 for count in window_token_counts if count < window_size) != \
            partial_windows:
        raise DiagnosticError(f"{label}: partial_windows count inconsistent")

    protocol = report["protocol"]
    if not isinstance(protocol, dict):
        raise DiagnosticError(f"{label}.protocol must be an object")
    protocol_required = (
        "name", "window_mode", "window_size", "raw_tokens_per_window",
        "include_partial_last", "windows", "full_windows", "partial_windows",
        "tokens", "skipped_prefix_tokens", "unused_trailing_tokens",
        "window_starts", "window_token_counts", "windows_sha256",
        "first_token_scored", "target_shift")
    for key in protocol_required:
        if key not in protocol:
            raise DiagnosticError(f"{label}.protocol missing key: {key}")
    expected_protocol_name = ("eval_pretrain_last_windows"
                              if window_mode == "pretrain-last"
                              else "all_full_windows")
    if protocol["name"] != expected_protocol_name:
        raise DiagnosticError(f"{label}: protocol.name inconsistent")
    checks = (
        ("window_mode", window_mode),
        ("window_size", window_size),
        ("raw_tokens_per_window", raw_per_window),
        ("include_partial_last", include_partial),
        ("windows", windows_count),
        ("full_windows", full_windows),
        ("partial_windows", partial_windows),
        ("tokens", _require_int(report["tokens"], f"{label}.tokens",
                                minimum=1)),
        ("skipped_prefix_tokens", report["skipped_prefix_tokens"]),
        ("unused_trailing_tokens", unused_trailing),
        ("window_starts", window_starts),
        ("window_token_counts", window_token_counts),
        ("windows_sha256", report["windows_sha256"]),
    )
    for key, expected in checks:
        if protocol[key] != expected:
            raise DiagnosticError(
                f"{label}: protocol.{key} inconsistent with top-level")
    if protocol["first_token_scored"] is not False:
        raise DiagnosticError(f"{label}: protocol.first_token_scored must be "
                              "false")
    if protocol["target_shift"] != 1:
        raise DiagnosticError(f"{label}: protocol.target_shift must be 1")
    _require_sha256(report["windows_sha256"], f"{label}.windows_sha256")

    counts = report["counts"]
    if not isinstance(counts, dict):
        raise DiagnosticError(f"{label}.counts must be an object")
    for key in ("windows", "full_windows", "partial_windows",
                "target_tokens", "decoded_bytes"):
        if key not in counts:
            raise DiagnosticError(f"{label}.counts missing key: {key}")
    if counts["windows"] != windows_count or \
            counts["full_windows"] != full_windows or \
            counts["partial_windows"] != partial_windows:
        raise DiagnosticError(f"{label}: counts window numbers inconsistent")
    target_tokens = _require_int(report["tokens"], f"{label}.tokens",
                                 minimum=1)
    decoded_bytes = _require_int(report["bytes"], f"{label}.bytes",
                                 minimum=0)
    if counts["target_tokens"] != target_tokens or \
            counts["decoded_bytes"] != decoded_bytes:
        raise DiagnosticError(f"{label}: counts token/byte totals "
                              "inconsistent")
    if "source_tokens" in counts and counts["source_tokens"] != data_tokens:
        raise DiagnosticError(f"{label}: counts.source_tokens inconsistent")

    per_window = report["per_window"]
    if not isinstance(per_window, list) or len(per_window) != windows_count:
        raise DiagnosticError(f"{label}: per_window length mismatch")
    arrays = {}
    for key in ("per_window_nll", "per_window_nll_sum",
                "per_window_token_counts", "per_window_bytes"):
        value = report[key]
        if not isinstance(value, list) or len(value) != windows_count:
            raise DiagnosticError(f"{label}: {key} length mismatch")
        arrays[key] = value
    if arrays["per_window_token_counts"] != window_token_counts:
        raise DiagnosticError(
            f"{label}: per_window_token_counts inconsistent")
    totals_nll = 0.0
    totals_tokens = 0
    totals_bytes = 0
    for index, entry in enumerate(per_window):
        if not isinstance(entry, dict):
            raise DiagnosticError(f"{label}: per_window[{index}] not object")
        for key in ("index", "start", "target_tokens", "bytes", "nll_sum",
                    "nll", "bpb"):
            if key not in entry:
                raise DiagnosticError(
                    f"{label}: per_window[{index}] missing key: {key}")
        if entry["index"] != index:
            raise DiagnosticError(
                f"{label}: per_window[{index}].index mismatch")
        if entry["start"] != window_starts[index]:
            raise DiagnosticError(
                f"{label}: per_window[{index}].start mismatch")
        count = _require_int(entry["target_tokens"],
                             f"{label}.per_window[{index}].target_tokens",
                             minimum=1, maximum=window_size)
        if count != window_token_counts[index]:
            raise DiagnosticError(
                f"{label}: per_window[{index}].target_tokens mismatch")
        nbytes = _require_int(entry["bytes"],
                              f"{label}.per_window[{index}].bytes",
                              minimum=0)
        nll_sum = _require_finite(entry["nll_sum"],
                                  f"{label}.per_window[{index}].nll_sum")
        if nll_sum < 0:
            raise DiagnosticError(
                f"{label}: per_window[{index}].nll_sum negative")
        nll = _require_finite(entry["nll"],
                              f"{label}.per_window[{index}].nll")
        bpb = _require_finite(entry["bpb"],
                              f"{label}.per_window[{index}].bpb")
        _approx_equal(nll, nll_sum / count,
                      f"{label}.per_window[{index}].nll")
        _approx_equal(bpb, nll_sum / LN2 / max(nbytes, 1),
                      f"{label}.per_window[{index}].bpb")
        _approx_equal(arrays["per_window_nll"][index], nll,
                      f"{label}.per_window_nll[{index}]")
        _approx_equal(arrays["per_window_nll_sum"][index], nll_sum,
                      f"{label}.per_window_nll_sum[{index}]")
        if _require_int(arrays["per_window_bytes"][index],
                        f"{label}.per_window_bytes[{index}]",
                        minimum=0) != nbytes:
            raise DiagnosticError(
                f"{label}: per_window_bytes[{index}] mismatch")
        totals_nll += nll_sum
        totals_tokens += count
        totals_bytes += nbytes
    if totals_tokens != target_tokens:
        raise DiagnosticError(
            f"{label}: sum(per_window_token_counts) != tokens")
    if totals_bytes != decoded_bytes:
        raise DiagnosticError(f"{label}: sum(per_window_bytes) != bytes")
    aggregate = report["aggregate"]
    if not isinstance(aggregate, dict):
        raise DiagnosticError(f"{label}.aggregate must be an object")
    for key in ("nll", "loss", "bpb", "ppl", "tokens", "bytes"):
        if key not in aggregate:
            raise DiagnosticError(f"{label}.aggregate missing key: {key}")
    expected_nll = totals_nll / totals_tokens
    expected_bpb = totals_nll / LN2 / max(totals_bytes, 1)
    expected_ppl = math.exp(min(expected_nll, PPL_CLAMP))
    if aggregate["tokens"] != totals_tokens or \
            aggregate["bytes"] != totals_bytes:
        raise DiagnosticError(f"{label}: aggregate tokens/bytes inconsistent")
    _approx_equal(aggregate["nll"], expected_nll, f"{label}.aggregate.nll")
    _approx_equal(aggregate["loss"], expected_nll, f"{label}.aggregate.loss")
    _approx_equal(aggregate["bpb"], expected_bpb, f"{label}.aggregate.bpb")
    _approx_equal(aggregate["ppl"], expected_ppl, f"{label}.aggregate.ppl")
    _approx_equal(report["nll"], expected_nll, f"{label}.nll")
    _approx_equal(report["loss"], expected_nll, f"{label}.loss")
    _approx_equal(report["bpb"], expected_bpb, f"{label}.bpb")
    _approx_equal(report["ppl"], expected_ppl, f"{label}.ppl")
    return report


# ---------------------------------------------------------------------------
# Paired bootstrap comparison
# ---------------------------------------------------------------------------
def _quantile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        raise DiagnosticError("cannot compute quantile of empty list")
    if q <= 0.0:
        return float(sorted_values[0])
    if q >= 1.0:
        return float(sorted_values[-1])
    position = q * (len(sorted_values) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return float(sorted_values[lower])
    fraction = position - lower
    return float(sorted_values[lower] + fraction * (
        sorted_values[upper] - sorted_values[lower]))


def paired_bootstrap(deltas, *, resamples: int = DEFAULT_RESAMPLES,
                     seed: int = DEFAULT_BOOTSTRAP_SEED,
                     confidence: float = DEFAULT_CONFIDENCE) -> dict:
    """Deterministic paired percentile bootstrap over window deltas."""
    if not isinstance(deltas, (list, tuple)) or not deltas:
        raise DiagnosticError("deltas must be a non-empty list")
    values = []
    for index, value in enumerate(deltas):
        values.append(_require_finite(value, f"deltas[{index}]"))
    resamples = _require_int(resamples, "resamples", minimum=1)
    if not _is_int(seed):
        raise DiagnosticError(f"seed must be an integer, got {seed!r}")
    confidence = _require_finite(confidence, "confidence")
    if not (0.0 < confidence < 1.0):
        raise DiagnosticError("confidence must be in (0, 1)")
    count = len(values)
    mean = math.fsum(values) / count
    rng = random.Random(int(seed))
    bootstrap_means = []
    for _ in range(resamples):
        total = 0.0
        for _ in range(count):
            total += values[rng.randrange(count)]
        bootstrap_means.append(total / count)
    ordered = sorted(bootstrap_means)
    alpha = 1.0 - confidence
    ci_low = _quantile(ordered, alpha / 2.0)
    ci_high = _quantile(ordered, 1.0 - alpha / 2.0)
    boot_mean = math.fsum(bootstrap_means) / resamples
    variance = math.fsum(
        (value - boot_mean) ** 2 for value in bootstrap_means) / resamples
    return {
        "method": "paired_window_percentile_bootstrap",
        "unit": "window",
        "statistic": "mean_per_window_nll_delta",
        "resamples": int(resamples),
        "seed": int(seed),
        "confidence": float(confidence),
        "alpha": float(alpha),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "mean_delta": float(mean),
        "bootstrap_mean": float(boot_mean),
        "bootstrap_std_error": float(math.sqrt(max(variance, 0.0))),
        "min_resample_mean": float(ordered[0]),
        "max_resample_mean": float(ordered[-1]),
        "percentile_method": (
            "linear interpolation order statistic (type 7)"),
    }


def sign_counts(deltas) -> dict:
    better = worse = tied = 0
    for value in deltas:
        number = _require_finite(value, "delta")
        if number < 0.0:
            better += 1
        elif number > 0.0:
            worse += 1
        else:
            tied += 1
    return {
        "candidate_better": better,
        "candidate_worse": worse,
        "tied": tied,
        "total": len(deltas),
    }


def _short(value) -> str:
    text = repr(value)
    return text if len(text) <= 120 else text[:117] + "..."


def _compare_field(ctrl: dict, cand: dict, path: tuple[str, ...]):
    def get(report, keys):
        value = report
        for key in keys:
            if not isinstance(value, dict):
                return None
            value = value.get(key)
        return value

    return get(ctrl, path), get(cand, path)


def compare_reports(control_report: dict, candidate_report: dict, *,
                    control_label: str = "control",
                    candidate_label: str = "candidate",
                    control_path: str | None = None,
                    candidate_path: str | None = None,
                    resamples: int = DEFAULT_RESAMPLES,
                    seed: int = DEFAULT_BOOTSTRAP_SEED,
                    confidence: float = DEFAULT_CONFIDENCE) -> dict:
    """Compare two validated single reports; fail closed on metadata mismatch."""
    validate_single_report(control_report, control_label)
    validate_single_report(candidate_report, candidate_label)
    fields = (
        ("data_sha256",), ("data", "bytes"), ("data", "tokens"),
        ("data", "source"), ("data", "slice", "name"),
        ("data", "slice", "sha256"), ("data", "manifest", "sha256"),
        ("tokenizer_sha256",), ("model_config_sha256",),
        ("window_size",), ("raw_tokens_per_window",),
        ("window_mode",), ("protocol", "name"),
        ("include_partial_last",), ("windows",), ("tokens",),
        ("full_windows",), ("partial_windows",),
        ("window_starts",), ("window_token_counts",),
        ("windows_sha256",), ("skipped_prefix_tokens",),
        ("unused_trailing_tokens",),
    )
    mismatches = []
    for path in fields:
        left, right = _compare_field(control_report, candidate_report, path)
        if left != right:
            mismatches.append(
                f"{'.'.join(path)}: control={_short(left)} "
                f"candidate={_short(right)}")
    if mismatches:
        raise DiagnosticError(
            "metadata mismatch between control and candidate: "
            + "; ".join(mismatches))
    deltas = [
        float(candidate_report["per_window_nll"][index])
        - float(control_report["per_window_nll"][index])
        for index in range(int(control_report["windows"]))
    ]
    boot = paired_bootstrap(deltas, resamples=resamples, seed=seed,
                            confidence=confidence)
    signs = sign_counts(deltas)
    control_nll = float(control_report["aggregate"]["nll"])
    candidate_nll = float(candidate_report["aggregate"]["nll"])
    aggregate_delta = candidate_nll - control_nll
    if all(value == 0.0 for value in deltas):
        verdict = "no_difference"
    elif boot["ci_high"] < 0.0:
        verdict = "candidate_lower_nll_ci_excludes_zero"
    elif boot["ci_low"] > 0.0:
        verdict = "candidate_higher_nll_ci_excludes_zero"
    else:
        verdict = "inconclusive_ci_includes_zero"
    relative_delta = (
        aggregate_delta / control_nll if control_nll != 0.0 else None)
    control_summary = {
        "path": control_path,
        "checksum_sha256": control_report["checksum_sha256"],
        "checkpoint_model_pt_sha256":
            control_report["checkpoint_model_pt_sha256"],
        "model_config_sha256": control_report["model_config_sha256"],
        "aggregate": control_report["aggregate"],
        "window_mode": control_report["window_mode"],
        "window_size": control_report["window_size"],
        "windows": control_report["windows"],
        "tokens": control_report["tokens"],
    }
    candidate_summary = {
        "path": candidate_path,
        "checksum_sha256": candidate_report["checksum_sha256"],
        "checkpoint_model_pt_sha256":
            candidate_report["checkpoint_model_pt_sha256"],
        "model_config_sha256": candidate_report["model_config_sha256"],
        "aggregate": candidate_report["aggregate"],
        "window_mode": candidate_report["window_mode"],
        "window_size": candidate_report["window_size"],
        "windows": candidate_report["windows"],
        "tokens": candidate_report["tokens"],
    }
    report = {
        "schema": SCHEMA_COMPARE,
        "version": SCHEMA_VERSION,
        "kind": "compare",
        "tool": TOOL_NAME,
        "created_utc": now_utc(),
        "diagnostic_only": True,
        "promotion_gate": False,
        "disclaimer": DISCLAIMER,
        "control": control_summary,
        "candidate": candidate_summary,
        "compatibility": {
            "all_match": True,
            "checked_fields": [".".join(path) for path in fields],
            "data_sha256": control_report["data_sha256"],
            "tokenizer_sha256": control_report["tokenizer_sha256"],
            "model_config_sha256": control_report["model_config_sha256"],
            "window_size": control_report["window_size"],
            "window_mode": control_report["window_mode"],
            "protocol_name": control_report["protocol"]["name"],
            "windows": control_report["windows"],
            "tokens": control_report["tokens"],
            "window_starts": list(control_report["window_starts"]),
            "window_token_counts": list(
                control_report["window_token_counts"]),
            "windows_sha256": control_report["windows_sha256"],
        },
        "window_size": control_report["window_size"],
        "windows": control_report["windows"],
        "tokens": control_report["tokens"],
        "delta_convention": (
            "candidate - control; negative delta means candidate has lower "
            "NLL (better) on that window"),
        "mean_delta_nll": boot["mean_delta"],
        "aggregate_delta_nll": float(aggregate_delta),
        "control_aggregate_nll": control_nll,
        "candidate_aggregate_nll": candidate_nll,
        "relative_delta_nll": (float(relative_delta)
                               if relative_delta is not None else None),
        "ci_low": boot["ci_low"],
        "ci_high": boot["ci_high"],
        "sign_counts": signs,
        "per_window_delta_nll": [float(value) for value in deltas],
        "bootstrap": boot,
        "verdict": verdict,
        "verdict_scope": (
            "diagnostic observation only; not a promotion gate"),
        "notes": [
            "mean_delta_nll is the unweighted mean over paired windows",
            "aggregate_delta_nll is the token-weighted difference of "
            "aggregate token-mean NLL",
            "bootstrap resamples whole windows with replacement using a "
            "deterministic Python random.Random(seed)",
        ],
    }
    return seal_report(report)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def load_json_file(path: str | Path, label: str):
    path = _resolve(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise DiagnosticError(f"{label}: cannot read {path}: {exc}") from exc
    try:
        return strict_json_loads(raw, label)
    except ValueError as exc:
        raise DiagnosticError(str(exc)) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    single = sub.add_parser(
        "single", help="evaluate one checkpoint into per-window NLL JSON")
    single.add_argument("--checkpoint", required=True,
                        help="checkpoint directory (or model.pt path)")
    single.add_argument("--data", "--corpus", "--tokens", dest="data",
                        default=None,
                        help="raw uint16-le token stream file (no header)")
    single.add_argument("--tokenizer", default=DEFAULT_TOKENIZER,
                        help="tokenizers JSON file (default: "
                             "data/chat_en_bpe8k.json)")
    single.add_argument("--window-size", "--seq", dest="window_size",
                        type=int, default=DEFAULT_WINDOW_SIZE,
                        help="scored targets per full window; each window "
                             "reads window_size+1 tokens (default 512)")
    single.add_argument("--windows", type=int, default=None,
                        help="number of last windows for pretrain-last mode "
                             "(default 64); omit for all mode")
    single.add_argument("--window-mode",
                        choices=("pretrain-last", "all"),
                        default="pretrain-last",
                        help="pretrain-last matches eval_pretrain.py grid; "
                             "all scores every full window from offset 0")
    single.add_argument("--include-partial-last", action="store_true",
                        help="score one short trailing window when at least "
                             "2 raw tokens remain (not used in slice mode)")
    single.add_argument("--device", choices=("cpu", "cuda"), default="cpu",
                        help="evaluation device (default cpu)")
    single.add_argument("--slice-manifest", default="",
                        help="frozen/valid eval slice manifest JSON")
    single.add_argument("--slice", dest="slice_name", default="",
                        help="slice name inside --slice-manifest")
    single.add_argument("--slice-dir", default="",
                        help="local directory with <slice>.bin files")
    single.add_argument("--slice-cache", default="",
                        help="local cache directory with <slice>.bin files")
    single.add_argument("--full-corpus", default="",
                        help="local full corpus file for byte-range extraction")
    single.add_argument("--expected-data-sha256", default="",
                        help="optional expected data/slice SHA-256 pin")
    single.add_argument("--expected-tokenizer-sha256", default="",
                        help="optional expected tokenizer SHA-256 pin")
    single.add_argument("--out", default="",
                        help="atomic JSON output path (also printed to stdout)")

    compare = sub.add_parser(
        "compare", aliases=["bootstrap"],
        help="paired per-window delta + deterministic bootstrap CI")
    compare.add_argument("paths", nargs="*", metavar="JSON",
                         help="CONTROL_JSON CANDIDATE_JSON")
    compare.add_argument("--control", default=None,
                         help="control single diagnostic JSON")
    compare.add_argument("--candidate", default=None,
                         help="candidate single diagnostic JSON")
    compare.add_argument("--resamples", "--bootstrap-resamples",
                         dest="resamples", type=int,
                         default=DEFAULT_RESAMPLES,
                         help=f"bootstrap resamples (default "
                              f"{DEFAULT_RESAMPLES})")
    compare.add_argument("--seed", type=int, default=DEFAULT_BOOTSTRAP_SEED,
                         help="deterministic bootstrap seed (default 0)")
    compare.add_argument("--confidence", type=float,
                         default=DEFAULT_CONFIDENCE,
                         help="two-sided CI confidence in (0,1), default 0.95")
    compare.add_argument("--out", default="",
                         help="atomic JSON output path (also printed to stdout)")
    return parser


def _main_compare(args) -> dict:
    positional = list(args.paths or [])
    if args.control is not None or args.candidate is not None:
        if positional:
            raise DiagnosticError(
                "provide either positional CONTROL CANDIDATE or "
                "--control/--candidate, not both")
        if not (args.control and args.candidate):
            raise DiagnosticError(
                "both --control and --candidate are required")
        control_arg, candidate_arg = args.control, args.candidate
    else:
        if len(positional) != 2:
            raise DiagnosticError(
                "compare requires exactly two paths: CONTROL_JSON "
                "CANDIDATE_JSON (or --control/--candidate)")
        control_arg, candidate_arg = positional
    control_path = _resolve(control_arg)
    candidate_path = _resolve(candidate_arg)
    control_report = load_json_file(control_path, "control")
    candidate_report = load_json_file(candidate_path, "candidate")
    return compare_reports(
        control_report, candidate_report,
        control_label="control", candidate_label="candidate",
        control_path=str(control_path), candidate_path=str(candidate_path),
        resamples=args.resamples, seed=args.seed, confidence=args.confidence)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "single":
            report = run_single(
                checkpoint=args.checkpoint, data=args.data,
                tokenizer=args.tokenizer, window_size=args.window_size,
                windows=args.windows, window_mode=args.window_mode,
                include_partial_last=args.include_partial_last,
                device=args.device, slice_manifest=args.slice_manifest,
                slice_name=args.slice_name, slice_dir=args.slice_dir,
                slice_cache=args.slice_cache, full_corpus=args.full_corpus,
                expected_data_sha256=args.expected_data_sha256,
                expected_tokenizer_sha256=args.expected_tokenizer_sha256)
        elif args.command in ("compare", "bootstrap"):
            report = _main_compare(args)
        else:  # pragma: no cover - argparse enforces subcommands
            raise DiagnosticError(f"unknown command {args.command!r}")
        if args.out:
            atomic_write_json(Path(args.out), report)
        print(json.dumps(report, ensure_ascii=True, indent=2,
                         sort_keys=True))
        return 0
    except DiagnosticError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
