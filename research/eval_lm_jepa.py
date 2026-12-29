"""Trunk-only evaluation and T4 mechanism probes for LM-Latent-JEPA.

Evaluates a checkpoint's **trunk only** (the training-only JEPA head is never
used for logits and is dropped from the LM path):

* **E0**: exact ``research/eval_pretrain.py --windows 64 --seq 512`` protocol
  (same last-64 non-overlapping shard windows, x=ids[:-1], y=ids[1:],
  token-mean CE and bpb via ``research.adapter_runtime.evaluate_bpb``).
* **Fresh slice suite**: reads the frozen slice manifest, verifies each
  requested slice's raw bytes length and SHA-256 (local ``--slice-dir`` or
  HTTP Range fetch from the pinned full corpus), and computes per-slice
  token-mean CE/bpb, per-domain results, and the equal-weight six-domain
  macro ``fresh_macro`` when all six Stage 1 fresh slices are requested.
* **T4 mechanism probes** (latent arms only; checkpoint has ``jepa_head``):
  fixed first 8 E0 windows, ``atomzero.jepa.collapse_metrics`` of predicted
  and target latents, SmoothL1 prediction error vs copy baseline
  (``prediction_gain = 1 - L_latent / L_copy``), per-dim MSE/cosine,
  per-position errors, and an optional greedy latent-rollout acceptance
  diagnostic (non-gating).

The emitted JSON is fail-closed: it records checkpoint/config/trunk-hash,
corpus, tokenizer, slice and manifest SHA-256 pins plus exact fields the
Stage 0 aggregate consumes.  Any integrity failure exits nonzero with an
``ok: false`` error JSON (when ``--out`` is given).

Usage:
  python research/eval_lm_jepa.py --checkpoint CKPT_DIR \
    --corpus data/corpus_v6_shard_1gb.bin --tokenizer data/chat_en_bpe8k.json \
    --manifest research/jepa_newdirection_slices_manifest.json \
    --slices dev_fineweb --device cuda --out eval.json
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

from atomzero.jepa_lm import (  # noqa: E402
    END_ID,
    LatentDynamicsHead,
    count_head_params,
    hash_state_dict,
    latent_mechanism_probe,
)
from atomzero.transformer import transformer_from_config  # noqa: E402
from research.adapter_runtime import evaluate_bpb, load_tokenizer  # noqa: E402
from research.build_jepa_lm_slices import (  # noqa: E402
    BYTES_PER_SLICE,
    CORPUS_URL,
    FRESH_DOMAINS,
    SCHEMA as MANIFEST_SCHEMA,
    SLICE_ORDER,
    STAGE1_FRESH_SLICES,
    TOKENS_PER_SLICE,
    fetch_range_bytes,
    strict_json_loads,
)
from research.build_jepa_lm_slices import (  # noqa: E402
    sha256_bytes, sha256_file,
)

EVAL_SCHEMA = "atomzero.jepa_lm.eval.v1"
LATENT_JEPA_MODES = ("nextlat", "nextlat_sigreg", "perm")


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
    """Deterministic SHA-256 of a list of integer token-id tensors."""
    digest = hashlib.sha256()
    for tensor in tensors:
        arr = tensor.detach().to("cpu").numpy().astype("<i8", copy=False)
        digest.update(repr(tuple(int(x) for x in arr.shape)).encode("ascii"))
        digest.update(b"\x00")
        digest.update(arr.tobytes())
        digest.update(b"\x00")
    return digest.hexdigest()


def validate_eval_manifest(manifest) -> list[str]:
    """Loose internal-consistency validation for eval slice manifests.

    The frozen manifest's exact SHA-256 pins against the design preview are
    enforced by the Stage 0 runner/aggregate (``validate_manifest``); this
    check validates schema/status, protocol arithmetic, per-slice fields and
    disjoint/out-of-shard token ranges so eval works on small fixture
    manifests in CPU contract tests as well.
    """
    problems: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest is not an object"]
    if manifest.get("schema") != MANIFEST_SCHEMA:
        problems.append(f"manifest schema {manifest.get('schema')!r} mismatch")
    if manifest.get("status") != "frozen":
        problems.append(f"manifest status {manifest.get('status')!r} is not "
                        "frozen")
    corpus = manifest.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("manifest corpus missing")
    else:
        if corpus.get("vocab") != 8192:
            problems.append("manifest corpus vocab mismatch")
        if corpus.get("end_token_id") != END_ID:
            problems.append("manifest corpus end_token_id mismatch")
    protocol = manifest.get("protocol")
    if not isinstance(protocol, dict):
        problems.append("manifest protocol missing")
        return problems
    windows = protocol.get("windows")
    seq = protocol.get("seq")
    tokens_per_slice = protocol.get("tokens_per_slice")
    bytes_per_slice = protocol.get("bytes_per_slice")
    if not all(isinstance(v, int) and not isinstance(v, bool)
               for v in (windows, seq, tokens_per_slice, bytes_per_slice)):
        problems.append("manifest protocol fields must be integers")
        return problems
    if windows < 1 or seq < 2:
        problems.append("manifest protocol windows/seq out of range")
    if tokens_per_slice != windows * (seq + 1):
        problems.append("manifest protocol tokens_per_slice arithmetic")
    if bytes_per_slice != 2 * tokens_per_slice:
        problems.append("manifest protocol bytes_per_slice arithmetic")
    slices = manifest.get("slices")
    if not isinstance(slices, dict):
        problems.append("manifest slices missing")
        return problems
    train_shard_tokens = 500_000_000
    if isinstance(corpus, dict):
        shard = corpus.get("train_shard_1gb")
        if isinstance(shard, dict) and isinstance(shard.get("tokens"), int):
            train_shard_tokens = int(shard["tokens"])
    ranges = []
    for name, entry in slices.items():
        if not isinstance(name, str) or not name:
            problems.append("manifest slice name invalid")
            continue
        if not isinstance(entry, dict):
            problems.append(f"slice {name} not an object")
            continue
        for key in ("role", "domain", "sha256"):
            if not isinstance(entry.get(key), str) or not entry.get(key):
                problems.append(f"slice {name}.{key} missing")
        sha = entry.get("sha256")
        if isinstance(sha, str):
            if len(sha) != 64 or any(c not in "0123456789abcdef"
                                     for c in sha.lower()):
                problems.append(f"slice {name}.sha256 invalid hex")
        nums = [entry.get(k) for k in (
            "token_start", "token_end_exclusive", "byte_start",
            "byte_end_inclusive", "bytes")]
        if not all(isinstance(v, int) and not isinstance(v, bool)
                   for v in nums):
            problems.append(f"slice {name} range fields invalid")
            continue
        t0, t1, b0, b1, size = nums
        if t1 - t0 != tokens_per_slice:
            problems.append(f"slice {name} token span mismatch")
        if b0 != 2 * t0 or b1 != 2 * t1 - 1:
            problems.append(f"slice {name} byte range mismatch")
        if size != bytes_per_slice or b1 - b0 + 1 != size:
            problems.append(f"slice {name} byte size mismatch")
        if t0 < train_shard_tokens:
            problems.append(f"slice {name} overlaps training shard")
        ranges.append((name, t0, t1))
    for i in range(len(ranges)):
        for j in range(i + 1, len(ranges)):
            n1, s1, e1 = ranges[i]
            n2, s2, e2 = ranges[j]
            if s1 < e2 and s2 < e1:
                problems.append(f"slices overlap: {n1} and {n2}")
    return problems


def load_checkpoint_dir(checkpoint_path: str | Path) -> dict:
    """Load checkpoint, rebuild trunk and strict-load its trunk-only state."""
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
    head_params = 0
    if jepa_head_state is not None:
        if not isinstance(jepa_config, dict):
            raise EvalError("checkpoint has jepa_head without jepa_config")
        head_cfg = jepa_config.get("head")
        if not isinstance(head_cfg, dict) or not head_cfg.get("hidden"):
            raise EvalError("jepa_config.head missing hidden width")
        dim = int(config["dim"])
        if int(head_cfg.get("dim", dim)) != dim:
            raise EvalError("jepa head dim != model dim")
        head = LatentDynamicsHead(
            dim, int(head_cfg["hidden"]), token_embedding=model.tok)
        try:
            head.load_state_dict(jepa_head_state, strict=True)
        except RuntimeError as exc:
            raise EvalError(f"jepa_head state mismatch: {exc}") from exc
        head_params = count_head_params(head)
        declared = checkpoint.get("head_params")
        if declared is not None and int(declared) != head_params:
            raise EvalError(
                f"jepa_head params {head_params} != declared {declared}")
        if int(head_cfg.get("params", head_params)) != head_params:
            raise EvalError(
                f"jepa_config head params {head_cfg.get('params')} != "
                f"{head_params}")
    elif isinstance(jepa_config, dict) and jepa_config.get("mode") in \
            LATENT_JEPA_MODES:
        raise EvalError(
            "latent JEPA checkpoint missing jepa_head state")
    if jepa_head_state is None and jepa_config is not None:
        if isinstance(jepa_config, dict) and jepa_config.get("head_enabled"):
            raise EvalError("jepa_config says head_enabled but jepa_head "
                            "is missing")
    declared_trunk = checkpoint.get("trunk_params")
    if declared_trunk is not None and int(declared_trunk) != trunk_params:
        raise EvalError(
            f"trunk params {trunk_params} != declared {declared_trunk}")
    declared_head = checkpoint.get("head_params")
    if declared_head is None and jepa_head_state is None:
        declared_head = 0
    if declared_head is not None and int(declared_head) != head_params:
        raise EvalError(
            f"head params {head_params} != declared {declared_head}")
    declared_total = checkpoint.get("total_trainable_params")
    total = int(trunk_params + head_params)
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
        "head_params": head_params,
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


def evaluate_e0(model, tok, data, val_starts, seq: int, windows: int,
                device) -> tuple[dict, list[torch.Tensor], list[torch.Tensor]]:
    """Exact eval_pretrain.py protocol over the last ``windows`` chunks."""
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
        metrics = evaluate_bpb(model, tok, batches)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"E0 evaluation failed: {exc!r}") from exc
    for key in ("loss", "ppl", "bpb"):
        if not _finite_number(metrics.get(key)):
            raise EvalError(f"non-finite E0 {key}: {metrics.get(key)!r}")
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
                   actual_sha: str, manifest: dict, device) -> dict:
    protocol = manifest["protocol"]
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
        metrics = evaluate_bpb(model, tok, batches)
    except Exception as exc:  # noqa: BLE001
        raise EvalError(f"slice {name} evaluation failed: {exc!r}") from exc
    for key in ("loss", "ppl", "bpb"):
        if not _finite_number(metrics.get(key)):
            raise EvalError(
                f"non-finite slice {name} {key}: {metrics.get(key)!r}")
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
    }


def run_eval(*, checkpoint: str | Path, corpus: str | Path,
             tokenizer: str | Path, manifest_path: str | Path | None,
             seq: int, windows: int, device_name: str,
             slices_spec: str = "all",
             slice_dir: str | Path | None = None,
             slice_cache: str | Path | None = None,
             probe_windows: int = 8, no_probes: bool = False,
             no_rollout: bool = False,
             rollout_max_len: int = 8, rollout_max_starts: int = 128,
             expected_corpus_sha256: str = "",
             expected_tokenizer_sha256: str = "",
             expected_manifest_sha256: str = "",
             opener=None) -> dict:
    if seq < 2 or windows < 1:
        raise EvalError("seq must be >= 2 and windows >= 1")
    device = torch.device(
        device_name if (device_name == "cpu" or torch.cuda.is_available())
        else "cpu")
    if device_name not in ("cuda", "cpu"):
        raise EvalError(f"unsupported device {device_name!r}")
    if device_name == "cuda" and not torch.cuda.is_available():
        device = torch.device("cpu")
    # 1. Checkpoint (trunk-only strict load).
    ckpt = load_checkpoint_dir(checkpoint)
    model = ckpt["model"].to(device)
    model.eval()
    head = ckpt["head"]
    if head is not None:
        head = head.to(device)
        head.eval()
        # Rebind non-registered embedding reference to the moved trunk.
        object.__setattr__(head, "_token_embedding", model.tok)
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
    # 4. Slice suite from manifest.
    manifest = None
    manifest_sha = None
    manifest_path_resolved = None
    slice_results: dict = {}
    requested: list[str] = []
    if slices_spec and str(slices_spec).strip().lower() not in (
            "none", "off", ""):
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
        problems = validate_eval_manifest(manifest)
        if problems:
            raise EvalError(
                "slice manifest validation failed: " + "; ".join(problems))
        manifest_slices = manifest["slices"]
        spec = str(slices_spec).strip()
        if spec.lower() in ("all", "*"):
            requested = [name for name in SLICE_ORDER
                         if name in manifest_slices]
            missing_known = [n for n in SLICE_ORDER
                             if n not in manifest_slices]
            if missing_known:
                raise EvalError(
                    f"manifest missing slices: {missing_known}")
        else:
            requested = [tok.strip() for tok in spec.split(",")
                         if tok.strip()]
        for name in requested:
            if name not in manifest_slices:
                raise EvalError(f"requested slice {name!r} not in manifest")
        sdir = _resolve(slice_dir) if slice_dir else None
        cdir = _resolve(slice_cache) if slice_cache else None
        if cdir is not None:
            cdir.mkdir(parents=True, exist_ok=True)
        for name in requested:
            entry = manifest_slices[name]
            raw, actual_sha = _manifest_slice_bytes(
                name, entry, slice_dir=sdir, manifest=manifest,
                opener=opener, cache_dir=cdir)
            slice_results[name] = evaluate_slice(
                model, tok, name, entry, raw, actual_sha, manifest, device)
    # Fresh-domain macro only when all six Stage 1 fresh slices were scored.
    fresh_domains = {}
    fresh_macro = None
    if all(name in slice_results for name in STAGE1_FRESH_SLICES):
        for name in STAGE1_FRESH_SLICES:
            res = slice_results[name]
            fresh_domains[res["domain"]] = {
                "slice": name, "loss": res["loss"], "ppl": res["ppl"],
                "bpb": res["bpb"], "tokens": res["tokens"],
            }
        losses = [slice_results[name]["loss"]
                  for name in STAGE1_FRESH_SLICES]
        bpbs = [slice_results[name]["bpb"]
                for name in STAGE1_FRESH_SLICES]
        fresh_macro = {
            "loss": math.fsum(losses) / len(losses),
            "bpb": math.fsum(bpbs) / len(bpbs),
            "domains": list(FRESH_DOMAINS),
            "n_domains": len(FRESH_DOMAINS),
            "weighting": "equal-weight macro mean of per-slice token-mean CE",
        }
        fresh_macro_status = "ok"
    else:
        missing = [n for n in STAGE1_FRESH_SLICES if n not in slice_results]
        fresh_macro_status = (
            "incomplete: missing fresh slices " + ",".join(missing)
            if requested else "not_requested")
    # 5. T4 mechanism probes on fixed first 8 E0 windows.
    probe_status = "skipped_no_jepa_head"
    probes = None
    if no_probes:
        probe_status = "skipped_disabled"
    elif head is None:
        probe_status = "skipped_no_jepa_head"
    else:
        if probe_windows < 1 or probe_windows > len(val_starts):
            raise EvalError(
                f"probe_windows {probe_windows} invalid for "
                f"{len(val_starts)} E0 windows")
        x_stack = torch.cat(e0_xs[:probe_windows], dim=0)
        y_stack = torch.cat(e0_ys[:probe_windows], dim=0)
        window_t = torch.cat([x_stack, y_stack[:, -1:]], dim=1)
        window_sha = hash_tensor_windows([window_t])
        probe = latent_mechanism_probe(
            model, head, window_t.to(device), eos_id=END_ID,
            include_per_dim=True, include_per_position=True,
            include_rollout=not no_rollout,
            rollout_max_len=int(rollout_max_len),
            rollout_max_starts=int(rollout_max_starts))
        probe["probe_name"] = "fixed_first_8_e0_windows"
        probe["probe_windows"] = int(probe_windows)
        probe["windows"] = int(probe_windows)
        probe["seq"] = int(seq)
        probe["window_token_sha256"] = window_sha
        probe["head_params"] = int(ckpt["head_params"])
        probe["jepa_variant"] = (
            (ckpt["jepa_config"] or {}).get("variant")
            if isinstance(ckpt["jepa_config"], dict) else None)
        probe["eos_id"] = int(END_ID)
        probe.setdefault("rollout", None)
        _assert_all_finite(probe, "probes")
        probes = probe
        probe_status = "ok"
    jepa_cfg = ckpt["jepa_config"]
    report = {
        "schema": EVAL_SCHEMA,
        "harness": "jepa_round19",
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
        "total_trainable_params": ckpt["total_trainable_params"],
        "jepa_head_present": bool(head is not None),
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
            "path": str(manifest_path_resolved)
            if manifest_path_resolved is not None else None,
            "sha256": manifest_sha,
            "schema": manifest.get("schema") if manifest else None,
            "status": manifest.get("status") if manifest else None,
        },
        "manifest_sha256": manifest_sha,
        "slices_requested": requested,
        "slice_results": slice_results,
        "slices": slice_results,
        "dev_d0": slice_results.get("dev_fineweb"),
        "fresh_domains": fresh_domains,
        "fresh_macro": fresh_macro,
        "fresh_macro_status": fresh_macro_status,
        "e0": e0,
        "probe_status": probe_status,
        "probes": probes,
    }
    _assert_all_finite(report, "eval_report")
    return report


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checkpoint", required=True,
                    help="checkpoint directory (or model.pt path)")
    ap.add_argument("--corpus", default="data/corpus_v6_shard_1gb.bin")
    ap.add_argument("--tokenizer", default="data/chat_en_bpe8k.json")
    ap.add_argument("--manifest",
                    default="research/jepa_newdirection_slices_manifest.json")
    ap.add_argument("--seq", type=int, default=512)
    ap.add_argument("--windows", type=int, default=64)
    ap.add_argument("--device", default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--slices", default="all",
                    help="'all', comma-separated slice names, or 'none'")
    ap.add_argument("--slice-dir", default="",
                    help="local raw slice directory (<name>.bin); verified "
                         "against manifest SHA-256")
    ap.add_argument("--slice-cache", default="",
                    help="optional cache directory for fetched slice bytes")
    ap.add_argument("--probe-windows", type=int, default=8)
    ap.add_argument("--no-probes", action="store_true")
    ap.add_argument("--no-rollout", action="store_true")
    ap.add_argument("--rollout-max-len", type=int, default=8)
    ap.add_argument("--rollout-max-starts", type=int, default=128)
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
            probe_windows=args.probe_windows, no_probes=args.no_probes,
            no_rollout=args.no_rollout,
            rollout_max_len=args.rollout_max_len,
            rollout_max_starts=args.rollout_max_starts,
            expected_corpus_sha256=args.expected_corpus_sha256,
            expected_tokenizer_sha256=args.expected_tokenizer_sha256,
            expected_manifest_sha256=args.expected_manifest_sha256)
    except EvalError as exc:
        failure = {
            "schema": EVAL_SCHEMA,
            "harness": "jepa_round19",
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
