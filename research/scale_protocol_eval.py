"""CPU-testable held-out evaluation for the scale protocol.

Two pre-registered modes:

* ``frozen_scale_slices`` (S2/S3/S4): score the seven frozen 64x513 slices
  (six fresh domains + diagnostic dev_fineweb) and the frozen E0 last-64-window
  slice.  Primary metric = equal-weight fresh six-domain macro NLL
  (``fresh_macro_nll``); E0 NLL is co-primary/required report.  Manifest byte
  size, offsets, SHA-256 pins and token-id ranges are checked fail-closed.
* ``dev_tail64_only_non_gate`` (S1 only): token-mean CE over the last 64
  non-overlapping 513-token chunks of corpus-v6 (the sampler val chunks).
  This is non-gate and never touches frozen eval slices.

The module works on CPU (``--device cpu``) and CUDA (``--device cuda``); it
never requires a GPU.  Evaluation is deterministic and read-only: it never
writes checkpoints and never tunes anything on frozen evaluation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

try:
    from research import scale_protocol_schema as schema
    from research.adapter_runtime import evaluate_bpb, load_tokenizer
except ImportError:  # pragma: no cover - direct script fallback
    from scale_protocol_schema import EXPECTED_EVAL_MANIFEST_SHA256  # type: ignore
    from adapter_runtime import evaluate_bpb, load_tokenizer  # type: ignore
    import scale_protocol_schema as schema  # type: ignore

EVAL_SCHEMA = "atomzero.scale_protocol.eval.v1"


class EvalError(RuntimeError):
    pass


def now_utc() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _finite(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def hash_windows(rows: list[np.ndarray]) -> str:
    """Deterministic SHA-256 over flattened uint16/uint32 window ids."""
    h = hashlib.sha256()
    for row in rows:
        arr = np.ascontiguousarray(row.astype("<u2", copy=False))
        h.update(len(arr).to_bytes(8, "little"))
        h.update(arr.tobytes())
    return h.hexdigest()


def resolve_path(path: str | Path, root: str | Path | None = None) -> Path:
    p = Path(path)
    if p.is_absolute() or root is None:
        return p
    return Path(root) / p


def load_model_checkpoint(path: str | Path, device: str | torch.device = "cpu"):
    """Load a trainer checkpoint (model.pt file or checkpoint directory)."""
    p = Path(path)
    if p.is_dir():
        p = p / "model.pt"
    if not p.is_file():
        raise EvalError(f"checkpoint missing: {p}")
    try:
        ckpt = torch.load(p, map_location="cpu", weights_only=False)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"cannot load checkpoint {p}: {exc!r}") from exc
    if not isinstance(ckpt, dict) or "config" not in ckpt or "state" not in ckpt:
        raise EvalError(f"checkpoint {p} missing config/state")
    try:
        from atomzero.transformer import transformer_from_config
    except ImportError as exc:  # pragma: no cover
        raise EvalError(
            "cannot import atomzero.transformer; set PYTHONPATH to workspace/src"
        ) from exc
    model = transformer_from_config(ckpt["config"])
    try:
        model.load_state_dict(ckpt["state"])
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"checkpoint state_dict mismatch: {exc!r}") from exc
    model.to(torch.device(device))
    model.eval()
    return model, ckpt, p


def checkpoint_info(path: str | Path) -> dict:
    """Extract fail-closed validation metadata from a trainer model.pt."""
    p = Path(path)
    if p.is_dir():
        p = p / "model.pt"
    try:
        ckpt = torch.load(p, map_location="cpu", weights_only=False)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"cannot load checkpoint: {exc!r}",
                "path": str(p)}
    if not isinstance(ckpt, dict):
        return {"ok": False, "error": "checkpoint is not an object",
                "path": str(p)}
    optim = ckpt.get("optimizer")
    param_groups = ((optim or {}).get("param_groups")
                    if isinstance(optim, dict) else None)
    # Summarize live optimizer groups where present, else saved metadata.
    oc = ckpt.get("optimizer_config")
    info = {
        "ok": True,
        "path": str(p),
        "bytes": p.stat().st_size if p.is_file() else None,
        "sha256": schema.sha256_file(p) if p.is_file() else None,
        "step": ckpt.get("step"),
        "total_steps": ckpt.get("total_steps"),
        "seen": ckpt.get("seen"),
        "base_lr": ckpt.get("base_lr"),
        "warmup": ckpt.get("warmup"),
        "optimizer_name": ckpt.get("optimizer_name"),
        "optimizer_config": oc,
        "config": ckpt.get("config"),
        "has_optimizer_state": bool(ckpt.get("optimizer")),
        "has_sampler_state": bool(ckpt.get("sampler") or ckpt.get("samplers")),
        "has_scaler_state": bool(ckpt.get("scaler")),
        "has_torch_rng": bool(ckpt.get("torch_rng") is not None
                              or ckpt.get("torch_rngs")),
    }
    if isinstance(oc, dict):
        for key in ("betas", "eps", "weight_decay", "muon_lr",
                    "muon_momentum", "muon_ns_steps", "muon_nesterov",
                    "muon_wd", "muon_scale"):
            if key in oc:
                info.setdefault(key, oc[key])
    if isinstance(param_groups, list):
        muon_groups = [g for g in param_groups if g.get("use_muon")]
        adam_groups = [g for g in param_groups if not g.get("use_muon")]
        if muon_groups:
            g = muon_groups[0]
            info["live_muon_params"] = {
                "muon_momentum": g.get("muon_momentum"),
                "muon_ns_steps": g.get("muon_ns_steps"),
                "muon_nesterov": g.get("muon_nesterov"),
                "muon_scale": g.get("muon_scale"),
                "weight_decay": g.get("weight_decay"),
            }
        if adam_groups:
            g = adam_groups[0]
            info["live_adamw_params"] = {
                "betas": list(g.get("betas", [])),
                "eps": g.get("eps"),
                "weight_decay": g.get("weight_decay"),
            }
    return info


def validate_manifest_for_eval(root: str | Path | None,
                               manifest_path: str | Path | None = None):
    root_path = Path(root) if root is not None else Path.cwd()
    mpath = (Path(manifest_path) if manifest_path is not None
             else root_path / "research" / schema.EVAL_MANIFEST_FILE)
    if not Path(mpath).is_absolute() and not Path(mpath).is_file():
        mpath = root_path / mpath
    if not mpath.is_file():
        raise EvalError(f"eval manifest missing: {mpath}")
    raw = mpath.read_bytes()
    raw_sha = sha256_bytes(raw)
    if raw_sha != schema.EXPECTED_EVAL_MANIFEST_SHA256:
        raise EvalError(
            f"eval manifest sha256 {raw_sha} != pinned "
            f"{schema.EXPECTED_EVAL_MANIFEST_SHA256}")
    try:
        manifest = schema.strict_json_loads(raw, "eval_manifest")
    except ValueError as exc:
        raise EvalError(str(exc)) from exc
    if schema.canonical_json_sha256(manifest) != schema.EXPECTED_EVAL_MANIFEST_CANONICAL_SHA256:
        raise EvalError("eval manifest canonical sha256 mismatch")
    problems = schema.validate_eval_manifest(manifest)
    if problems:
        raise EvalError("eval manifest validation failed: " + "; ".join(problems))
    src = root_path / "research" / schema.SLICES_MANIFEST_FILE
    if not src.is_file():
        raise EvalError(f"source slices manifest missing: {src}")
    src_sha = schema.sha256_file(src)
    if src_sha != schema.EXPECTED_SLICES_MANIFEST_SHA256:
        raise EvalError(
            f"source slices manifest sha256 {src_sha} != pinned "
            f"{schema.EXPECTED_SLICES_MANIFEST_SHA256}")
    return manifest, raw_sha


def load_slice_bytes(name: str, entry: dict, root: str | Path,
                     slice_dir: str | Path | None = None) -> tuple[bytes, str]:
    if slice_dir is not None:
        p = Path(slice_dir) / f"{name}.bin"
    else:
        rel = entry.get("file") or schema.SLICE_FILES[name]
        p = Path(root) / rel
    if not p.is_file():
        raise EvalError(f"frozen slice missing: {p}")
    raw = p.read_bytes()
    if len(raw) != schema.SLICE_BYTES or len(raw) != int(entry.get("bytes", -1)):
        raise EvalError(
            f"slice {name} bytes {len(raw)} != manifest/pinned {schema.SLICE_BYTES}")
    sha = sha256_bytes(raw)
    want = str(entry.get("sha256", "")).lower()
    if sha != want or sha != schema.EXPECTED_SLICE_SHA256[name]:
        raise EvalError(f"slice {name} sha256 {sha} != pinned {want}")
    if len(raw) % 2 != 0:
        raise EvalError(f"slice {name} byte length not even")
    ids = np.frombuffer(raw, dtype="<u2")
    if int(ids.size) != schema.SLICE_TOKENS:
        raise EvalError(f"slice {name} tokens {ids.size} != {schema.SLICE_TOKENS}")
    if int(ids.min()) < 0 or int(ids.max()) >= schema.EXPECTED_VOCAB:
        raise EvalError(f"slice {name} token ids outside [0,8192)")
    return raw, sha


def _score_rows(model, tok, rows: list[np.ndarray], seq: int,
                device: torch.device) -> dict:
    batches = []
    for row in rows:
        if len(row) != seq + 1:
            raise EvalError(f"window length {len(row)} != {seq + 1}")
        x = torch.from_numpy(np.ascontiguousarray(row[:-1]).astype(np.int64)).unsqueeze(0)
        y = torch.from_numpy(np.ascontiguousarray(row[1:]).astype(np.int64)).unsqueeze(0)
        batches.append((x.to(device), y.to(device)))
    model.eval()
    try:
        with torch.no_grad():
            metrics = evaluate_bpb(model, tok, batches)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"evaluation forward failed: {exc!r}") from exc
    for key in ("loss", "ppl", "bpb"):
        if not _finite(metrics.get(key)):
            raise EvalError(f"non-finite eval metric {key}: {metrics.get(key)!r}")
    return {
        "loss": float(metrics["loss"]),
        "ppl": float(metrics["ppl"]),
        "bpb": float(metrics["bpb"]),
        "tokens": int(metrics["tokens"]),
        "decoded_bytes": int(metrics["bytes"]),
    }


def evaluate_slice(model, tok, name: str, entry: dict, raw: bytes,
                   verified_sha: str, device: torch.device) -> dict:
    ids = np.frombuffer(raw, dtype="<u2").astype(np.int64)
    grid = ids.reshape(schema.SLICE_WINDOWS, schema.SLICE_SEQ + 1)
    rows = [np.ascontiguousarray(grid[i]) for i in range(grid.shape[0])]
    metrics = _score_rows(model, tok, rows, schema.SLICE_SEQ, device)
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
        "verified_sha256": verified_sha,
        "verified": verified_sha == str(entry["sha256"]).lower(),
        "loss": metrics["loss"],
        "ppl": metrics["ppl"],
        "bpb": metrics["bpb"],
        "tokens": metrics["tokens"],
        "decoded_bytes": metrics["decoded_bytes"],
        "windows": schema.SLICE_WINDOWS,
        "seq": schema.SLICE_SEQ,
        "windows_sha256": hash_windows(rows),
    }


def _check_model_vocab(model, tok) -> None:
    if int(getattr(model, "vocab", -1)) != schema.EXPECTED_VOCAB:
        raise EvalError(f"model vocab {getattr(model, 'vocab', None)} != 8192")
    try:
        tok_id = tok.decode([0, 1, 2])
        if not isinstance(tok_id, str):
            raise TypeError("tokenizer decode did not return str")
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"tokenizer sanity decode failed: {exc!r}") from exc


def evaluate_frozen_slices(*, checkpoint: str | Path, tokenizer: str | Path,
                           root: str | Path, manifest_path: str | Path | None = None,
                           slice_dir: str | Path | None = None,
                           device: str = "cpu", phase_key: str | None = None,
                           cfg: dict | None = None,
                           expected_manifest_sha256: str | None = None,
                           strict_checkpoint_meta: bool = True) -> dict:
    """Score all frozen slices + E0, fail-closed on manifest/slice pins."""
    root = Path(root)
    manifest, manifest_sha = validate_manifest_for_eval(root, manifest_path)
    if expected_manifest_sha256 and manifest_sha != expected_manifest_sha256:
        raise EvalError("eval manifest sha mismatch vs expected")
    tok_path = Path(tokenizer)
    if not tok_path.is_absolute() and not tok_path.is_file():
        tok_path = root / tok_path
    if not tok_path.is_file():
        raise EvalError(f"tokenizer missing: {tok_path}")
    tok_sha = schema.sha256_file(tok_path)
    if tok_sha != schema.EXPECTED_TOKENIZER_SHA256:
        raise EvalError(f"tokenizer sha256 {tok_sha} != pinned")
    tok = load_tokenizer(tok_path)
    device_obj = torch.device(
        "cuda" if (str(device) == "cuda" and torch.cuda.is_available()) else "cpu")
    if str(device) not in ("cpu", "cuda"):
        raise EvalError(f"unsupported device {device!r}")
    model, ckpt, ckpt_path = load_model_checkpoint(checkpoint, device_obj)
    _check_model_vocab(model, tok)
    params = int(sum(p.numel() for p in model.parameters()))
    if cfg is not None:
        variant = schema.EXPECTED_PHASE_VARIANT[cfg["phase_key"]]
        spec = schema.MODEL_SPECS[variant]
        if ckpt.get("config") != spec["expected_config_subset"]:
            raise EvalError("checkpoint config != frozen expected config")
        if params != spec["expected_params"]:
            raise EvalError(f"checkpoint params {params} != expected {spec['expected_params']}")
        if strict_checkpoint_meta:
            info = checkpoint_info(ckpt_path)
            probs = schema.validate_checkpoint_metadata(info, cfg)
            if probs:
                raise EvalError("checkpoint metadata validation failed: " + "; ".join(probs))
        if phase_key is None:
            phase_key = cfg["phase_key"]
    slice_results = {}
    for name in schema.ALL_EVAL_SLICES:
        entry = manifest["slices"][name]
        raw, sha = load_slice_bytes(name, entry, root, slice_dir=slice_dir)
        slice_results[name] = evaluate_slice(
            model, tok, name, entry, raw, sha, device_obj)
    fresh_losses = [slice_results[n]["loss"] for n in schema.FRESH_SLICES]
    fresh_bpbs = [slice_results[n]["bpb"] for n in schema.FRESH_SLICES]
    primary = {
        "name": "fresh_macro_nll",
        "loss": math.fsum(fresh_losses) / len(schema.FRESH_SLICES),
        "bpb": math.fsum(fresh_bpbs) / len(schema.FRESH_SLICES),
        "slices": list(schema.FRESH_SLICES),
        "n_domains": len(schema.FRESH_SLICES),
        "weighting": "equal-weight macro mean of per-slice token-mean CE",
    }
    e0 = slice_results[schema.E0_SLICE]
    result = {
        "schema": EVAL_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "mode": "frozen_scale_slices",
        "phase_key": phase_key,
        "eval_manifest_sha256": manifest_sha,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "tokenizer_sha256": tok_sha,
        "checkpoint_path": str(ckpt_path),
        "checkpoint_step": ckpt.get("step"),
        "checkpoint_seen": ckpt.get("seen"),
        "checkpoint_sha256": schema.sha256_file(ckpt_path),
        "params": params,
        "model_config": ckpt.get("config"),
        "protocol": manifest["protocol"],
        "slice_results": slice_results,
        "primary_metric": primary,
        "co_primary_metric": {
            "name": "e0_nll", "slice": schema.E0_SLICE,
            "loss": e0["loss"], "ppl": e0["ppl"], "bpb": e0["bpb"],
        },
        "fresh_domain_losses": {
            slice_results[n]["domain"]: {
                "slice": n, "loss": slice_results[n]["loss"],
                "bpb": slice_results[n]["bpb"],
            } for n in schema.FRESH_SLICES
        },
        "diagnostic_slices": ["dev_fineweb"],
        "frozen_eval_slices_scored": True,
        "no_tuning_on_frozen_eval": True,
        "all_finite": True,
        "created_utc": now_utc(),
        "problems": [],
    }
    return result


def evaluate_dev_tail64(*, checkpoint: str | Path, corpus: str | Path,
                        tokenizer: str | Path, root: str | Path | None = None,
                        device: str = "cpu", phase_key: str | None = None,
                        cfg: dict | None = None,
                        expected_corpus_bytes: int | None = None) -> dict:
    """Non-gate S1 dev eval on last 64 chunks of corpus-v6."""
    tok_path = Path(tokenizer)
    if root is not None and not tok_path.is_absolute() and not tok_path.is_file():
        tok_path = Path(root) / tok_path
    if not tok_path.is_file():
        raise EvalError(f"tokenizer missing: {tok_path}")
    tok_sha = schema.sha256_file(tok_path)
    if tok_sha != schema.EXPECTED_TOKENIZER_SHA256:
        raise EvalError(f"tokenizer sha256 {tok_sha} != pinned")
    tok = load_tokenizer(tok_path)
    corpus_path = Path(corpus)
    if expected_corpus_bytes is not None:
        if not corpus_path.is_file() or corpus_path.stat().st_size != expected_corpus_bytes:
            raise EvalError("corpus size mismatch for dev tail-64 eval")
    if not corpus_path.is_file():
        raise EvalError(f"corpus missing for dev eval: {corpus_path}")
    data = np.memmap(corpus_path, dtype=np.uint16, mode="r")
    starts = np.arange(0, len(data) - schema.SLICE_SEQ - 1, schema.SLICE_SEQ + 1)
    val_starts = starts[-schema.SLICE_WINDOWS:]
    token_start = int(val_starts[0])
    token_end = int(val_starts[-1]) + schema.SLICE_SEQ + 1
    if expected_corpus_bytes == schema.EXPECTED_CORPUS_BYTES:
        if token_start != schema.DEV_TAIL64_TOKEN_START \
                or token_end != schema.DEV_TAIL64_TOKEN_END_EXCLUSIVE:
            raise EvalError(
                f"dev tail64 range [{token_start},{token_end}) != frozen "
                f"[{schema.DEV_TAIL64_TOKEN_START},{schema.DEV_TAIL64_TOKEN_END_EXCLUSIVE})")
    # Ensure dev tail does not overlap any frozen eval slice.
    for name in schema.ALL_EVAL_SLICES:
        ts, te = schema.EXPECTED_SLICE_RANGES[name][:2]
        if token_start < te and ts < token_end:
            raise EvalError(f"dev tail64 overlaps frozen slice {name}")
    device_obj = torch.device(
        "cuda" if (str(device) == "cuda" and torch.cuda.is_available()) else "cpu")
    model, ckpt, ckpt_path = load_model_checkpoint(checkpoint, device_obj)
    _check_model_vocab(model, tok)
    params = int(sum(p.numel() for p in model.parameters()))
    if cfg is not None:
        variant = schema.EXPECTED_PHASE_VARIANT[cfg["phase_key"]]
        spec = schema.MODEL_SPECS[variant]
        if ckpt.get("config") != spec["expected_config_subset"]:
            raise EvalError("checkpoint config != frozen expected config")
        if params != spec["expected_params"]:
            raise EvalError(f"checkpoint params {params} != expected {spec['expected_params']}")
        info = checkpoint_info(ckpt_path)
        probs = schema.validate_checkpoint_metadata(info, cfg)
        if probs:
            raise EvalError("checkpoint metadata validation failed: " + "; ".join(probs))
        if phase_key is None:
            phase_key = cfg["phase_key"]
    rows = []
    for start in val_starts:
        ids = np.asarray(data[start:start + schema.SLICE_SEQ + 1], dtype=np.int64)
        rows.append(ids)
    metrics = _score_rows(model, tok, rows, schema.SLICE_SEQ, device_obj)
    return {
        "schema": EVAL_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "mode": "dev_tail64_only_non_gate",
        "phase_key": phase_key,
        "eval_manifest_sha256": schema.EXPECTED_EVAL_MANIFEST_SHA256,
        "corpus_sha256": schema.EXPECTED_CORPUS_SHA256,
        "tokenizer_sha256": tok_sha,
        "checkpoint_path": str(ckpt_path),
        "checkpoint_step": ckpt.get("step"),
        "checkpoint_seen": ckpt.get("seen"),
        "checkpoint_sha256": schema.sha256_file(ckpt_path),
        "params": params,
        "model_config": ckpt.get("config"),
        "dev_tail64": {
            "metric": "dev_tail64_nll",
            "loss": metrics["loss"], "ppl": metrics["ppl"], "bpb": metrics["bpb"],
            "tokens": metrics["tokens"], "decoded_bytes": metrics["decoded_bytes"],
            "windows": len(rows), "seq": schema.SLICE_SEQ,
            "chunk_indices": [int(val_starts[0] // (schema.SLICE_SEQ + 1)),
                              int(val_starts[-1] // (schema.SLICE_SEQ + 1))],
            "token_start": token_start, "token_end_exclusive": token_end,
            "windows_sha256": hash_windows(rows),
        },
        "primary_metric": {
            "name": "dev_tail64_nll", "loss": metrics["loss"],
            "note": "non-gate S1 LR-dev metric only; not used for S2/S3/S4 gates",
        },
        "frozen_eval_slices_scored": False,
        "no_tuning_on_frozen_eval": True,
        "all_finite": True,
        "created_utc": now_utc(),
        "problems": [],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=("frozen_scale_slices", "dev_tail64_only_non_gate"),
                    default="frozen_scale_slices")
    ap.add_argument("--workspace", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--slice-dir", default="")
    ap.add_argument("--corpus", default="data/corpus_v6_tokens.bin")
    ap.add_argument("--config", default="")
    ap.add_argument("--phase-key", default="")
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    root = Path(args.workspace).resolve()
    cfg = None
    if args.config:
        cfg_path = Path(args.config)
        if not cfg_path.is_absolute() and not cfg_path.is_file():
            cfg_path = root / cfg_path
        cfg, raw = schema.load_config_file(cfg_path)
        pk = args.phase_key or cfg.get("phase_key")
        probs = schema.validate_config(cfg, pk, raw=raw)
        if probs:
            print(json.dumps({"ok": False, "problems": probs}, indent=2))
            return 2
    try:
        if args.mode == "frozen_scale_slices":
            result = evaluate_frozen_slices(
                checkpoint=args.checkpoint, tokenizer=args.tokenizer,
                root=root, manifest_path=(args.manifest or None),
                slice_dir=(args.slice_dir or None), device=args.device,
                phase_key=(args.phase_key or None), cfg=cfg)
        else:
            result = evaluate_dev_tail64(
                checkpoint=args.checkpoint, corpus=args.corpus,
                tokenizer=args.tokenizer, root=root, device=args.device,
                phase_key=(args.phase_key or None), cfg=cfg,
                expected_corpus_bytes=(schema.EXPECTED_CORPUS_BYTES
                                       if not cfg or args.corpus.endswith("corpus_v6_tokens.bin")
                                       else None))
    except EvalError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 2
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = root / out
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        os.replace(tmp, out)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
