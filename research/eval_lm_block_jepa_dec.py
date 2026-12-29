"""Trunk-only evaluation and LC-BLJ probes for Round21.

Evaluates a checkpoint's **trunk only** (the training-only block/LC head is
never used for logits and is dropped from the LM path):

* **E0**: exact ``research/eval_pretrain.py --windows 64 --seq 512`` protocol
  (last 64 non-overlapping shard windows, x=ids[:-1], y=ids[1:], token-mean
  CE and bpb) as co-metric, plus per-window NLL array diagnostic.
* **Fresh R21 stage-0 slice**: ``dev_fineweb_r21`` from the frozen Round21
  slice manifest (token range [1,750,000,000, 1,750,032,832), SHA-256
  ``c26a8d08...4141741``), verified by raw bytes length + SHA-256 and scored
  exactly like ``eval_pretrain.py`` (64 windows x 513 tokens), plus
  per-window NLL array diagnostic.
* **BlockLatent-JEPA / LC-BLJ block probe** (block arms only): fixed first 8
  E0 windows, block-pair health (predicted/target 64-d latents: effective
  rank, energy fraction, mean cosine), block SmoothL1 loss vs copy baseline,
  prediction gain ``1 - L_block / L_copy``, SIGReg, plus a non-gating
  fresh-slice block probe diagnostic.
* **Decoder probe** (LC arms only; ``skipped_no_decoder`` for base/blj_only):
  truthful vs row-permuted next-block bag CE, uniform reference
  ``ln(8192)``, CE gain vs uniform, top-1/top-5 accuracy, target token
  entropy, prediction entropy sanity and a non-gating block-content ridge
  linear probe; fresh-slice decoder probe recorded as non-gating diagnostic.
* **Trunk hidden-rank probe** (all arms): final normalized hidden states
  ``h = model.ln(trunk(x))`` on the fixed first-8 E0 probe batch and on the
  64-window fresh slice; reports effective rank / energy fraction / mean
  cosine on non-EOS token positions.

The emitted JSON is fail-closed: records checkpoint/config/trunk-hash,
corpus, tokenizer, slice and manifest SHA-256 pins.  Any integrity failure
exits nonzero with an ``ok: false`` error JSON (when ``--out`` is given).

Usage:
  python research/eval_lm_block_jepa_dec.py --checkpoint CKPT_DIR \
    --corpus data/corpus_v6_shard_1gb.bin --tokenizer data/chat_en_bpe8k.json \
    --manifest research/jepa_round21_slices_manifest.json \
    --slices dev_fineweb_r21 --device cuda --out eval.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from atomzero.jepa_block import (  # noqa: E402
    END_ID,
    BlockJepaHead,
    block_mechanism_probe,
    count_all_params,
    count_ema_params,
    count_trainable_params,
    head_param_counts,
    trunk_hidden_rank_probe,
)
from atomzero.jepa_block_dec import (  # noqa: E402
    BlockJepaDecHead,
    block_dec_mechanism_probe,
    decoder_mechanism_probe,
    head_dec_param_counts,
)
from atomzero.jepa_lm import hash_state_dict  # noqa: E402
from atomzero.transformer import transformer_from_config  # noqa: E402
from research.adapter_runtime import load_tokenizer  # noqa: E402
from research.build_jepa_r21_slices import (  # noqa: E402
    CORPUS_URL,
    DEFAULT_MANIFEST_PATH,
    SCHEMA as MANIFEST_SCHEMA,
    SLICE_NAME,
    fetch_range_bytes,
    sha256_bytes,
    sha256_file,
    strict_json_loads,
    validate_manifest,
)

EVAL_SCHEMA = "atomzero.jepa_round21.eval.v1"
HARNESS = "jepa_round21"
BLOCK_MODES = ("block_next",)
LC_MODES = ("block_dec_next", "block_dec_perm")
JEPA_BLOCK_SCHEMA = "atomzero.jepa_block.config.v1"
JEPA_DEC_SCHEMA = "atomzero.jepa_block_dec.config.v1"


class EvalError(RuntimeError):
    """Fail-closed evaluation error."""


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def canonical_json_sha256(obj) -> str:
    data = json.dumps(obj, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _atomic_write_json(path: Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _resolve(path: str | Path) -> Path:
    p = Path(path).expanduser()
    return p if p.is_absolute() else (ROOT / p)


def _finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _assert_all_finite(obj, name: str) -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            _assert_all_finite(value, f"{name}.{key}")
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            _assert_all_finite(value, f"{name}[{idx}]")
    elif isinstance(obj, float):
        if not math.isfinite(obj):
            raise EvalError(f"non-finite value at {name}: {obj}")


def hash_tensor_windows(tensors: list[torch.Tensor]) -> str:
    digest = hashlib.sha256()
    for tensor in tensors:
        arr = tensor.detach().to("cpu").numpy().astype("<i8", copy=False)
        digest.update(repr(tuple(int(x) for x in arr.shape)).encode("ascii"))
        digest.update(b"\x00")
        digest.update(arr.tobytes())
        digest.update(b"\x00")
    return digest.hexdigest()


def load_checkpoint_dir(checkpoint_path: str | Path) -> dict:
    """Load checkpoint, rebuild trunk, strict-load trunk-only state and head."""
    ckpt_path = _resolve(checkpoint_path)
    model_pt = ckpt_path / "model.pt" if ckpt_path.is_dir() else ckpt_path
    if not model_pt.is_file():
        raise EvalError(f"checkpoint model.pt missing: {model_pt}")
    model_sha = sha256_file(model_pt)
    try:
        checkpoint = torch.load(model_pt, map_location="cpu",
                                weights_only=False)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"cannot load checkpoint {model_pt}: {exc!r}") from exc
    if not isinstance(checkpoint, dict) or "config" not in checkpoint \
            or "state" not in checkpoint:
        raise EvalError("checkpoint missing config/state")
    config = checkpoint["config"]
    if not isinstance(config, dict):
        raise EvalError("checkpoint config is not an object")
    try:
        model = transformer_from_config(config)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"cannot build model from config: {exc!r}") from exc
    try:
        model.load_state_dict(checkpoint["state"], strict=True)
    except RuntimeError as exc:
        raise EvalError(
            f"checkpoint state is not strict-loadable trunk state: {exc}"
        ) from exc
    trunk_params = int(sum(p.numel() for p in model.parameters()))
    trunk_state_sha = hash_state_dict(checkpoint["state"])
    config_sha = canonical_json_sha256(config)
    jepa_config = checkpoint.get("jepa_config")
    jepa_head_state = checkpoint.get("jepa_head")
    head = None
    head_kind = "none"
    head_params = 0
    ema_params = 0
    extra_params = 0
    decoder_params = 0
    if jepa_head_state is not None:
        if not isinstance(jepa_config, dict):
            raise EvalError("checkpoint has jepa_head without jepa_config")
        schema = jepa_config.get("schema")
        head_cfg = jepa_config.get("head")
        if not isinstance(head_cfg, dict):
            raise EvalError("jepa_config.head missing")
        dim = int(config["dim"])
        if int(head_cfg.get("trunk_dim", -1)) != dim:
            raise EvalError("jepa head trunk_dim != model dim")
        proj_dim = int(head_cfg.get("proj_dim", -1))
        pred_hidden = int(head_cfg.get("pred_hidden", -1))
        if proj_dim < 1 or pred_hidden < 1:
            raise EvalError("jepa head proj_dim/pred_hidden invalid")
        if schema == JEPA_BLOCK_SCHEMA:
            if jepa_config.get("mode") not in BLOCK_MODES:
                raise EvalError("jepa_config mode is not a Round20 block mode")
            expected_counts = head_param_counts(dim, proj_dim, pred_hidden)
            for key in ("projector_params", "predictor_params",
                        "head_trainable_params", "ema_projector_params",
                        "head_total_params_incl_frozen"):
                if int(head_cfg.get(key, -1)) != int(expected_counts[key]):
                    raise EvalError(
                        f"jepa_config.head.{key} != formula "
                        f"{expected_counts[key]}")
            head = BlockJepaHead(dim, proj_dim, pred_hidden)
            head_kind = "blj"
            if "decoder_params" in checkpoint or "decoder" in jepa_config:
                raise EvalError("Round20 BLJ checkpoint has decoder fields")
        elif schema == JEPA_DEC_SCHEMA:
            if jepa_config.get("mode") not in LC_MODES:
                raise EvalError("jepa_config mode is not an LC mode")
            expected_counts = head_dec_param_counts(
                dim, proj_dim, pred_hidden)
            for key in ("projector_params", "predictor_params",
                        "decoder_params", "head_trainable_params",
                        "ema_projector_params",
                        "head_total_params_incl_frozen",
                        "blj_head_trainable_params"):
                if int(head_cfg.get(key, -1)) != int(expected_counts[key]):
                    raise EvalError(
                        f"jepa_config.head.{key} != formula "
                        f"{expected_counts[key]}")
            dec_cfg = jepa_config.get("decoder")
            if not isinstance(dec_cfg, dict):
                raise EvalError("jepa_config.decoder missing")
            if int(dec_cfg.get("decoder_params", -1)) != int(
                    expected_counts["decoder_params"]):
                raise EvalError("jepa_config.decoder.decoder_params mismatch")
            if dec_cfg.get("tok_weight_detached") is not True or \
                    dec_cfg.get("embedding_params") is not False:
                raise EvalError("jepa_config.decoder leakage guards missing")
            if float(jepa_config.get("decoder_weight", -1.0)) != 0.1 or \
                    float(dec_cfg.get("weight", -1.0)) != 0.1:
                raise EvalError("jepa_config decoder weight must be 0.1")
            head = BlockJepaDecHead(dim, proj_dim, pred_hidden)
            head_kind = "lc"
            if "decoder_params" not in checkpoint:
                raise EvalError("LC checkpoint missing decoder_params")
            decoder_params = int(sum(p.numel()
                                     for p in head.decoder.parameters()))
            if decoder_params != int(expected_counts["decoder_params"]) or \
                    int(checkpoint.get("decoder_params", -1)) != \
                    decoder_params:
                raise EvalError("decoder params mismatch")
        else:
            raise EvalError(
                f"unsupported jepa_config schema {schema!r}")
        if set(jepa_head_state) != set(head.state_dict()):
            raise EvalError("jepa_head state keys mismatch")
        try:
            head.load_state_dict(jepa_head_state, strict=True)
        except RuntimeError as exc:
            raise EvalError(f"jepa_head state mismatch: {exc}") from exc
        for param in head.ema_projector.parameters():
            param.requires_grad_(False)
        head_params = count_trainable_params(head)
        ema_params = count_ema_params(head)
        extra_params = head_params + ema_params
        if head_params != int(expected_counts["head_trainable_params"]):
            raise EvalError(
                f"head trainable params {head_params} != "
                f"{expected_counts['head_trainable_params']}")
        if ema_params != int(expected_counts["ema_projector_params"]):
            raise EvalError("ema projector params mismatch")
        if count_all_params(head) != int(
                expected_counts["head_total_params_incl_frozen"]):
            raise EvalError("head total params mismatch")
        if any("tok" in k or "embed" in k for k in jepa_head_state):
            raise EvalError("jepa_head owns embedding params")
        declared = checkpoint.get("head_params")
        if declared is not None and int(declared) != head_params:
            raise EvalError(
                f"jepa_head params {head_params} != declared {declared}")
        if checkpoint.get("ema_projector_params") is not None and \
                int(checkpoint["ema_projector_params"]) != ema_params:
            raise EvalError("ema_projector_params != loaded EMA params")
        if checkpoint.get("extra_params_incl_frozen") is not None and \
                int(checkpoint["extra_params_incl_frozen"]) != extra_params:
            raise EvalError("extra_params_incl_frozen != loaded count")
    elif jepa_config is not None:
        raise EvalError("block checkpoint missing jepa_head state")
    else:
        if "decoder_params" in checkpoint:
            raise EvalError("base checkpoint has decoder_params")
    declared_trunk = checkpoint.get("trunk_params")
    if declared_trunk is not None and int(declared_trunk) != trunk_params:
        raise EvalError(
            f"trunk params {trunk_params} != declared {declared_trunk}")
    if checkpoint.get("head_params") is not None and \
            int(checkpoint["head_params"]) != head_params:
        raise EvalError("declared head_params mismatch")
    total = int(trunk_params + head_params)
    declared_total = checkpoint.get("total_trainable_params")
    if declared_total is not None and int(declared_total) != total:
        raise EvalError(
            f"total_trainable_params {total} != declared {declared_total}")
    return {
        "model_path": model_pt,
        "model_sha256": model_sha,
        "checkpoint": checkpoint,
        "model": model,
        "config": config,
        "config_sha256": config_sha,
        "trunk_params": trunk_params,
        "trunk_state_sha256": trunk_state_sha,
        "head": head,
        "head_kind": head_kind,
        "head_params": head_params,
        "ema_projector_params": ema_params,
        "decoder_params": decoder_params,
        "extra_params_incl_frozen": extra_params,
        "total_trainable_params": total,
        "jepa_config": jepa_config,
        "step": checkpoint.get("step"),
        "seen": checkpoint.get("seen"),
    }


def load_valid_starts(corpus_path: Path, seq: int, windows: int):
    if not corpus_path.is_file():
        raise EvalError(f"corpus shard missing: {corpus_path}")
    data = np.memmap(corpus_path, dtype=np.uint16, mode="r")
    if len(data) <= seq + 1:
        raise EvalError("corpus is shorter than one sequence")
    starts = np.arange(0, len(data) - seq - 1, seq + 1)
    if len(starts) <= windows + 8:
        raise EvalError("corpus has too few chunks")
    val_starts = starts[-windows:]
    return data, val_starts


def _evaluate_bpb_per_window(model, tok, batches) -> dict:
    """Same protocol/accumulation as adapter_runtime.evaluate_bpb plus a
    per-window token-mean NLL list (one entry per single-window batch)."""
    model.eval()
    nll = 0.0
    tokens = 0
    nbytes = 0
    per_window = []
    with torch.no_grad():
        for x, y in batches:
            logits = model(x)
            win_sum = float(torch.nn.functional.cross_entropy(
                logits.reshape(-1, model.vocab), y.reshape(-1),
                reduction="sum"))
            per_window.append(win_sum / max(int(y.numel()), 1))
            nll += win_sum
            tokens += y.numel()
            for row in y:
                nbytes += len(tok.decode(row.tolist()).encode("utf-8"))
    loss = nll / max(tokens, 1)
    return {
        "loss": loss,
        "ppl": math.exp(min(loss, 20.0)),
        "bpb": nll / math.log(2) / max(nbytes, 1),
        "tokens": tokens,
        "bytes": nbytes,
        "per_window_nll": per_window,
    }


def evaluate_e0(model, tok, data, val_starts, seq: int, windows: int,
                device) -> tuple[dict, list[torch.Tensor], list[torch.Tensor]]:
    xs = []
    ys = []
    batches = []
    for start in val_starts:
        ids = np.asarray(data[start:start + seq + 1], dtype=np.int64)
        x = torch.from_numpy(ids[:-1]).unsqueeze(0)
        y = torch.from_numpy(ids[1:]).unsqueeze(0)
        xs.append(x)
        ys.append(y)
        batches.append((x.to(device), y.to(device)))
    if len(batches) != windows:
        raise EvalError(
            f"E0 built {len(batches)} windows != requested {windows}")
    model.eval()
    try:
        metrics = _evaluate_bpb_per_window(model, tok, batches)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"E0 evaluation failed: {exc!r}") from exc
    for key in ("loss", "ppl", "bpb"):
        if not _finite_number(metrics.get(key)):
            raise EvalError(f"non-finite E0 {key}: {metrics.get(key)!r}")
    per_window = metrics["per_window_nll"]
    if len(per_window) != windows or \
            not all(_finite_number(v) for v in per_window):
        raise EvalError("E0 per-window NLL invalid")
    e0 = {
        "loss": float(metrics["loss"]),
        "ppl": float(metrics["ppl"]),
        "bpb": float(metrics["bpb"]),
        "tokens": int(metrics["tokens"]),
        "decoded_bytes": int(metrics["bytes"]),
        "windows": windows,
        "seq": seq,
        "windows_sha256": hash_tensor_windows(
            [t for t in xs] + [t for t in ys]),
        "per_window_nll": [float(v) for v in per_window],
        "params": int(sum(p.numel() for p in model.parameters())),
    }
    return e0, xs, ys


def _manifest_slice_bytes(name: str, entry: dict, *, slice_dir: Path | None,
                          manifest: dict, opener=None,
                          cache_dir: Path | None = None) -> tuple[bytes, str]:
    want_sha = str(entry["sha256"]).lower()
    want_len = int(entry["bytes"])
    data = None
    source = None
    if slice_dir is not None:
        candidate = Path(slice_dir) / f"{name}.bin"
        if candidate.is_file():
            data = candidate.read_bytes()
            source = str(candidate)
        else:
            raise EvalError(f"slice {name} missing in --slice-dir: {candidate}")
    elif cache_dir is not None:
        cached = cache_dir / f"{name}.bin"
        if cached.is_file():
            data = cached.read_bytes()
            source = str(cached)
    if data is None:
        url = str((manifest.get("corpus") or {}).get("url") or CORPUS_URL)
        try:
            data = fetch_range_bytes(
                url, int(entry["byte_start"]), int(entry["byte_end_inclusive"]),
                opener=opener, attempts=2, timeout=60.0)
        except Exception as exc:  # noqa: BLE001
            raise EvalError(f"slice {name} fetch failed: {exc}") from exc
        source = f"http-range:{url}:{entry['byte_start']}-"
        source += str(entry["byte_end_inclusive"])
    if len(data) != want_len:
        raise EvalError(
            f"slice {name} bytes {len(data)} != manifest {want_len}")
    actual_sha = sha256_bytes(data)
    if actual_sha != want_sha:
        raise EvalError(
            f"slice {name} sha256 {actual_sha} != manifest {want_sha}")
    if cache_dir is not None and source and not source.startswith(str(cache_dir)):
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = cache_dir / f"{name}.bin.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, cache_dir / f"{name}.bin")
    return data, actual_sha


def evaluate_slice(model, tok, name: str, entry: dict, raw: bytes,
                   actual_sha: str, protocol: dict, device) -> dict:
    windows = int(protocol["windows"])
    seq = int(protocol["seq"])
    ids = np.frombuffer(raw, dtype="<u2").astype(np.int64)
    expected_tokens = windows * (seq + 1)
    if len(ids) != expected_tokens:
        raise EvalError(
            f"slice {name} tokens {len(ids)} != {expected_tokens}")
    if int(ids.min()) < 0 or int(ids.max()) >= 8192:
        raise EvalError(f"slice {name} token ids out of [0,8192)")
    grid = ids.reshape(windows, seq + 1)
    batches = []
    for row in grid:
        x = torch.from_numpy(np.ascontiguousarray(row[:-1])).unsqueeze(0)
        y = torch.from_numpy(np.ascontiguousarray(row[1:])).unsqueeze(0)
        batches.append((x.to(device), y.to(device)))
    model.eval()
    try:
        metrics = _evaluate_bpb_per_window(model, tok, batches)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"slice {name} evaluation failed: {exc!r}") from exc
    for key in ("loss", "ppl", "bpb"):
        if not _finite_number(metrics.get(key)):
            raise EvalError(
                f"non-finite slice {name} {key}: {metrics.get(key)!r}")
    per_window = metrics["per_window_nll"]
    if len(per_window) != windows or \
            not all(_finite_number(v) for v in per_window):
        raise EvalError(f"slice {name} per-window NLL invalid")
    return {
        "name": name,
        "role": entry.get("role"),
        "domain": entry.get("domain"),
        "token_start": int(entry["token_start"]),
        "token_end_exclusive": int(entry["token_end_exclusive"]),
        "byte_start": int(entry["byte_start"]),
        "byte_end_inclusive": int(entry["byte_end_inclusive"]),
        "bytes": len(raw),
        "sha256": str(entry["sha256"]).lower(),
        "verified_sha256": actual_sha,
        "verified": actual_sha == str(entry["sha256"]).lower(),
        "loss": float(metrics["loss"]),
        "ppl": float(metrics["ppl"]),
        "bpb": float(metrics["bpb"]),
        "tokens": int(metrics["tokens"]),
        "decoded_bytes": int(metrics["bytes"]),
        "windows": windows,
        "seq": seq,
        "windows_sha256": hash_tensor_windows(
            [t for t in [x for x, _ in batches]]
            + [y for _, y in batches]),
        "per_window_nll": [float(v) for v in per_window],
    }


def _windows_tensor_from_slice(raw: bytes, protocol: dict) -> torch.Tensor:
    windows = int(protocol["windows"])
    seq = int(protocol["seq"])
    ids = np.frombuffer(raw, dtype="<u2").astype(np.int64)
    grid = ids.reshape(windows, seq + 1)
    return torch.from_numpy(np.ascontiguousarray(grid))


def run_eval(*, checkpoint: str | Path, corpus: str | Path,
             tokenizer: str | Path, manifest_path: str | Path | None,
             seq: int, windows: int, device_name: str,
             slices_spec: str = SLICE_NAME,
             slice_dir: str | Path | None = None,
             slice_cache: str | Path | None = None,
             probe_windows: int = 8, probe_batch_size: int = 8,
             expected_corpus_sha256: str = "",
             expected_tokenizer_sha256: str = "",
             expected_manifest_sha256: str = "",
             opener=None) -> dict:
    if seq < 2 or windows < 1:
        raise EvalError("seq must be >= 2 and windows >= 1")
    if probe_batch_size < 1:
        raise EvalError("probe_batch_size must be >= 1")
    if device_name not in ("cuda", "cpu"):
        raise EvalError(f"unsupported device {device_name!r}")
    device = torch.device(
        device_name if (device_name == "cpu" or torch.cuda.is_available())
        else "cpu")
    # 1. Checkpoint (trunk-only strict load; head loaded separately for probes).
    ckpt = load_checkpoint_dir(checkpoint)
    model = ckpt["model"].to(device)
    model.eval()
    head = ckpt["head"]
    if head is not None:
        head = head.to(device)
        head.eval()
    # 2. Corpus + E0 exact protocol.
    corpus_path = _resolve(corpus)
    corpus_sha = sha256_file(corpus_path) if corpus_path.is_file() else None
    if expected_corpus_sha256 and corpus_sha != expected_corpus_sha256:
        raise EvalError(
            f"corpus sha256 {corpus_sha} != expected "
            f"{expected_corpus_sha256}")
    data, val_starts = load_valid_starts(corpus_path, seq, windows)
    corpus_bytes = corpus_path.stat().st_size
    corpus_tokens = int(len(data))
    # 3. Tokenizer.
    tok_path = _resolve(tokenizer)
    if not tok_path.is_file():
        raise EvalError(f"tokenizer missing: {tok_path}")
    tok_sha = sha256_file(tok_path)
    if expected_tokenizer_sha256 and tok_sha != expected_tokenizer_sha256:
        raise EvalError(
            f"tokenizer sha256 {tok_sha} != expected "
            f"{expected_tokenizer_sha256}")
    try:
        tok = load_tokenizer(tok_path)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"cannot load tokenizer: {exc!r}") from exc
    e0, e0_xs, e0_ys = evaluate_e0(
        model, tok, data, val_starts, seq, windows, device)
    # 4. Slice suite from frozen R21 manifest (dev_fineweb_r21 only).
    if manifest_path is None:
        raise EvalError("--manifest required when evaluating slices")
    manifest_path_resolved = _resolve(manifest_path)
    if not manifest_path_resolved.is_file():
        raise EvalError(f"slice manifest missing: {manifest_path_resolved}")
    manifest_raw = manifest_path_resolved.read_bytes()
    manifest_sha = sha256_bytes(manifest_raw)
    if expected_manifest_sha256 and manifest_sha != expected_manifest_sha256:
        raise EvalError(
            f"manifest sha256 {manifest_sha} != expected "
            f"{expected_manifest_sha256}")
    try:
        manifest = strict_json_loads(manifest_raw, "slices_manifest")
    except ValueError as exc:
        raise EvalError(str(exc)) from exc
    problems = validate_manifest(manifest, require_frozen=True)
    if problems:
        raise EvalError(
            "slice manifest validation failed: " + "; ".join(problems))
    manifest_slices = manifest["slices"]
    spec = str(slices_spec).strip()
    if spec.lower() in ("all", "*"):
        requested = list(manifest_slices)
    elif spec.lower() in ("none", "off", ""):
        raise EvalError("Stage0 eval requires dev_fineweb_r21")
    else:
        requested = [tok_s.strip() for tok_s in spec.split(",")
                     if tok_s.strip()]
    if requested != [SLICE_NAME]:
        raise EvalError(
            f"Stage0 LC-BLJ eval may only score {SLICE_NAME}; reserved "
            "R19/R20 slices are not opened in Stage 0")
    for name in requested:
        if name not in manifest_slices:
            raise EvalError(f"requested slice {name!r} not in manifest")
    sdir = _resolve(slice_dir) if slice_dir else None
    cdir = _resolve(slice_cache) if slice_cache else None
    if cdir is not None:
        cdir.mkdir(parents=True, exist_ok=True)
    slice_results: dict = {}
    slice_raws: dict[str, bytes] = {}
    for name in requested:
        entry = manifest_slices[name]
        raw, actual_sha = _manifest_slice_bytes(
            name, entry, slice_dir=sdir, manifest=manifest,
            opener=opener, cache_dir=cdir)
        slice_raws[name] = raw
        slice_results[name] = evaluate_slice(
            model, tok, name, entry, raw, actual_sha, manifest["protocol"],
            device)
    fresh_slice_name = SLICE_NAME if SLICE_NAME in slice_results else None
    fresh_slice_res = slice_results.get(fresh_slice_name) if fresh_slice_name \
        else None
    # 5. Probes: fixed first 8 E0 windows (block + hidden + decoder), fresh
    # hidden and non-gating fresh block/decoder diagnostics.
    if probe_windows < 1 or probe_windows > len(val_starts):
        raise EvalError(
            f"probe_windows {probe_windows} invalid for "
            f"{len(val_starts)} E0 windows")
    x_stack = torch.cat(e0_xs[:probe_windows], dim=0)
    y_stack = torch.cat(e0_ys[:probe_windows], dim=0)
    window_t = torch.cat([x_stack, y_stack[:, -1:]], dim=1)
    probe_window_sha = hash_tensor_windows([window_t])
    hidden_probe_fixed = trunk_hidden_rank_probe(
        model, window_t.to(device), eos_id=END_ID, device=device,
        batch_size=probe_batch_size)
    fixed_window_sha = hash_tensor_windows([window_t])
    hidden_fixed_entry = {
        "name": "fixed_first_8_e0_windows",
        "probe_windows": int(probe_windows),
        "n_windows": int(hidden_probe_fixed["n_windows"]),
        "seq": int(hidden_probe_fixed["seq"]),
        "window_token_sha256": fixed_window_sha,
        "samples": int(hidden_probe_fixed["samples"]),
        "dim": int(hidden_probe_fixed["dim"]),
        "effective_rank": float(hidden_probe_fixed["effective_rank"]),
        "energy_fraction": float(hidden_probe_fixed["energy_fraction"]),
        "mean_cosine": float(hidden_probe_fixed["mean_cosine"]),
    }
    hidden_fresh_entry = None
    fresh_windows_t = None
    if fresh_slice_name is not None and fresh_slice_res is not None:
        fresh_windows_t = _windows_tensor_from_slice(
            slice_raws[fresh_slice_name], manifest["protocol"])
        hidden_probe_fresh = trunk_hidden_rank_probe(
            model, fresh_windows_t.to(device), eos_id=END_ID, device=device,
            batch_size=probe_batch_size)
        hidden_fresh_entry = {
            "name": fresh_slice_name,
            "n_windows": int(hidden_probe_fresh["n_windows"]),
            "seq": int(hidden_probe_fresh["seq"]),
            "windows_sha256": fresh_slice_res["windows_sha256"],
            "samples": int(hidden_probe_fresh["samples"]),
            "dim": int(hidden_probe_fresh["dim"]),
            "effective_rank": float(hidden_probe_fresh["effective_rank"]),
            "energy_fraction": float(hidden_probe_fresh["energy_fraction"]),
            "mean_cosine": float(hidden_probe_fresh["mean_cosine"]),
        }
    hidden_probe = {
        "schema": "atomzero.jepa_block.hidden_probe.v1",
        "eos_id": int(END_ID),
        "sample_rule": "non-EOS token positions of x=window[:, :-1]",
        "probe": hidden_fixed_entry,
        "fresh_slice": hidden_fresh_entry,
        "probe_window_token_sha256": fixed_window_sha,
        "fresh_slice_windows_sha256": (
            hidden_fresh_entry["windows_sha256"] if hidden_fresh_entry
            else None),
    }
    block_probe_status = "skipped_no_jepa_head"
    probes = None
    block_probe_fresh = None
    decoder_probe_status = "skipped_no_decoder"
    decoder_probe = None
    decoder_probe_fresh = None
    if head is not None:
        jepa_cfg = ckpt["jepa_config"] or {}
        block_size = int(jepa_cfg.get("block_size", 32))
        is_lc = ckpt["head_kind"] == "lc"

        def _block_probe(windows_in, *, fresh: bool):
            if is_lc:
                p = block_dec_mechanism_probe(
                    model, head, windows_in.to(device), tok_weight=None,
                    eos_id=END_ID, block_size=block_size, device=device,
                    batch_size=probe_batch_size)
            else:
                p = block_mechanism_probe(
                    model, head, windows_in.to(device), eos_id=END_ID,
                    block_size=block_size, device=device,
                    batch_size=probe_batch_size)
            p["head_params"] = int(ckpt["head_params"])
            p["ema_projector_params"] = int(ckpt["ema_projector_params"])
            p["jepa_variant"] = jepa_cfg.get("variant")
            p["eos_id"] = int(END_ID)
            if fresh:
                p["probe_name"] = fresh_slice_name
                p["windows"] = int(windows)
                p["seq"] = int(seq)
                p["windows_sha256"] = fresh_slice_res["windows_sha256"]
                _assert_all_finite(p, "block_probe_fresh_slice")
            else:
                p["probe_name"] = "fixed_first_8_e0_windows"
                p["probe_windows"] = int(probe_windows)
                p["windows"] = int(probe_windows)
                p["seq"] = int(seq)
                p["window_token_sha256"] = fixed_window_sha
                _assert_all_finite(p, "probes")
            return p

        def _decoder_probe(windows_in, *, fresh: bool):
            d = decoder_mechanism_probe(
                model, head, windows_in.to(device),
                tok_weight=model.tok.weight, eos_id=END_ID,
                block_size=block_size, device=device,
                batch_size=probe_batch_size)
            d["head_params"] = int(ckpt["head_params"])
            d["ema_projector_params"] = int(ckpt["ema_projector_params"])
            d["decoder_params"] = int(ckpt["decoder_params"])
            d["jepa_variant"] = jepa_cfg.get("variant")
            d["eos_id"] = int(END_ID)
            if fresh:
                d["probe_name"] = fresh_slice_name
                d["windows"] = int(windows)
                d["seq"] = int(seq)
                d["windows_sha256"] = fresh_slice_res["windows_sha256"]
                _assert_all_finite(d, "decoder_probe_fresh_slice")
            else:
                d["probe_name"] = "fixed_first_8_e0_windows"
                d["probe_windows"] = int(probe_windows)
                d["windows"] = int(probe_windows)
                d["seq"] = int(seq)
                d["window_token_sha256"] = fixed_window_sha
                _assert_all_finite(d, "decoder_probe")
            return d

        probes = _block_probe(window_t, fresh=False)
        block_probe_status = "ok"
        if fresh_windows_t is not None and fresh_slice_res is not None:
            block_probe_fresh = _block_probe(fresh_windows_t, fresh=True)
        if is_lc:
            decoder_probe = _decoder_probe(window_t, fresh=False)
            decoder_probe_status = "ok"
            if fresh_windows_t is not None and fresh_slice_res is not None:
                decoder_probe_fresh = _decoder_probe(
                    fresh_windows_t, fresh=True)
    jepa_cfg = ckpt["jepa_config"]
    report = {
        "schema": EVAL_SCHEMA,
        "harness": HARNESS,
        "created_utc": now_utc(),
        "ok": True,
        "problems": [],
        "checkpoint_dir": str(_resolve(checkpoint)),
        "checkpoint_model_pt_path": str(ckpt["model_path"]),
        "checkpoint_model_pt_sha256": ckpt["model_sha256"],
        "checkpoint_sha256": ckpt["model_sha256"],
        "checkpoint_config": ckpt["config"],
        "checkpoint_config_sha256": ckpt["config_sha256"],
        "config": ckpt["config"],
        "config_sha256": ckpt["config_sha256"],
        "checkpoint_step": ckpt["step"],
        "checkpoint_seen": ckpt["seen"],
        "step": ckpt["step"],
        "seen": ckpt["seen"],
        "trunk_params": ckpt["trunk_params"],
        "params": ckpt["trunk_params"],
        "trunk_state_sha256": ckpt["trunk_state_sha256"],
        "head_params": ckpt["head_params"],
        "ema_projector_params": ckpt["ema_projector_params"],
        "decoder_params": ckpt["decoder_params"],
        "extra_params_incl_frozen": ckpt["extra_params_incl_frozen"],
        "total_trainable_params": ckpt["total_trainable_params"],
        "jepa_head_present": bool(head is not None),
        "head_kind": ckpt["head_kind"],
        "jepa_config": jepa_cfg,
        "device": str(device),
        "corpus": {
            "path": str(corpus_path),
            "bytes": int(corpus_bytes),
            "tokens": int(corpus_tokens),
            "sha256": corpus_sha,
            "windows": int(windows),
            "seq": int(seq),
            "e0_windows_sha256": e0["windows_sha256"],
        },
        "tokenizer": {
            "path": str(tok_path),
            "bytes": tok_path.stat().st_size,
            "sha256": tok_sha,
        },
        "manifest": {
            "path": str(manifest_path_resolved),
            "sha256": manifest_sha,
            "schema": manifest.get("schema"),
            "status": manifest.get("status"),
        },
        "manifest_sha256": manifest_sha,
        "slices_requested": requested,
        "slice_results": slice_results,
        "slices": slice_results,
        "dev_r21": fresh_slice_res,
        "per_window_nll": {
            "e0": e0["per_window_nll"],
            SLICE_NAME: (fresh_slice_res["per_window_nll"]
                         if isinstance(fresh_slice_res, dict) else None),
        },
        "fresh_domains": {},
        "fresh_macro": None,
        "fresh_macro_status": (
            "not_applicable_stage0_reserved_r19_r20_slices_not_used"),
        "reserved_r19_slices_scored": [
            name for name in requested if name != SLICE_NAME],
        "e0": e0,
        "block_probe_status": block_probe_status,
        "probe_status": block_probe_status,
        "probes": probes,
        "block_probe_fresh_slice": block_probe_fresh,
        "decoder_probe_status": decoder_probe_status,
        "decoder_probe": decoder_probe,
        "decoder_probe_fresh_slice": decoder_probe_fresh,
        "hidden_probe_status": "ok",
        "hidden_probe": hidden_probe,
        "probe_batch_size": int(probe_batch_size),
    }
    _assert_all_finite(report, "eval_report")
    return report


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checkpoint", required=True,
                    help="checkpoint directory (or model.pt path)")
    ap.add_argument("--corpus", default="data/corpus_v6_shard_1gb.bin")
    ap.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST_PATH))
    ap.add_argument("--seq", type=int, default=512)
    ap.add_argument("--windows", type=int, default=64)
    ap.add_argument("--device", default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--slices", default=SLICE_NAME,
                    help="comma-separated slice names (Stage0: "
                         "dev_fineweb_r21 only)")
    ap.add_argument("--slice-dir", default="",
                    help="local raw slice directory (<name>.bin); verified "
                         "against manifest SHA-256")
    ap.add_argument("--slice-cache", default="",
                    help="optional cache directory for fetched slice bytes")
    ap.add_argument("--probe-windows", type=int, default=8)
    ap.add_argument("--probe-batch-size", type=int, default=8)
    ap.add_argument("--expected-corpus-sha256", default="")
    ap.add_argument("--expected-tokenizer-sha256", default="")
    ap.add_argument("--expected-manifest-sha256", default="")
    ap.add_argument("--out", default="")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        report = run_eval(
            checkpoint=args.checkpoint, corpus=args.corpus,
            tokenizer=args.tokenizer, manifest_path=args.manifest,
            seq=args.seq, windows=args.windows, device_name=args.device,
            slices_spec=args.slices, slice_dir=args.slice_dir or None,
            slice_cache=args.slice_cache or None,
            probe_windows=args.probe_windows,
            probe_batch_size=args.probe_batch_size,
            expected_corpus_sha256=args.expected_corpus_sha256,
            expected_tokenizer_sha256=args.expected_tokenizer_sha256,
            expected_manifest_sha256=args.expected_manifest_sha256)
    except EvalError as exc:
        failure = {
            "schema": EVAL_SCHEMA,
            "harness": HARNESS,
            "created_utc": now_utc(),
            "ok": False,
            "problems": [str(exc)],
            "error": str(exc),
        }
        if args.out:
            _atomic_write_json(Path(args.out), failure)
        print(json.dumps(failure, ensure_ascii=True, indent=2,
                         sort_keys=True))
        return 2
    if args.out:
        _atomic_write_json(Path(args.out), report)
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
