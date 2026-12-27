"""Applied Round16: soft outcome-distribution JEPA (frozen protocol core).

This module is the frozen Round16 implementation of the documented fallback
candidate #2 in ``docs/JEPA_POSTMORTEM_AND_REDESIGN.md`` and
``docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md``.  No GPU/E12 scoring claim is made
here; see ``docs/JEPA_APPLIED_ROUND16_PREREG.md`` for the frozen protocol.

Diagnosed Round14 limitation: the "JEPA" loss was a same-step MSE between a
learned predictor and the frozen dense teacher's full hidden state.  It was not
predictive, the step-0 (carried result) latent was only indirectly supervised,
and the arithmetic gain was dominated by readout margins.

Candidate #2 replaces that hidden-state MSE with direct supervision of the
dense teacher's per-step result-token outcome distribution:

1. Frozen dense teacher targets (stop-grad files, rolece_dense only):
   for every train example and every valid step t, run the frozen
   ``rolece_dense`` teacher on the masked step inputs and decode its per-step
   result-token logits with the same teacher-forced prefix that dense CE uses.
   Save only the top-k token ids and raw teacher logits per (step, result-token
   position), plus the k/position metadata.  No full 8192-vocab logits are
   stored.  The target is derived only from a teacher forward pass on the same
   result-token prefix used by dense CE (never from student outputs).

2. Student outcome head:
   the existing 2-layer non-residual ``jepa_predictor`` MLP (65,920 params,
   unchanged from Round14) maps student latent ``h_t`` to an outcome state;
   the student's shared result decoder + tied readout then produces the
   per-position result-token distribution from that state with the same
   teacher-forced prefix.  This reuses the student decoder/readout, so there
   is NO parameter increase over Round14 (rolejepa_final stays 1,791,872).

3. Soft-outcome objective (temperature-scaled top-k distillation):
   for every valid (step, result-token position),
       q = softmax(topk_teacher_logits / tau)      (renormalized over top-k)
       p = softmax(student_logits / tau)           (full 8193 vocab)
       l = tau^2 * CE(q, p) = tau^2 * (logsumexp(student/tau)
                                       - sum_i q_i * student_i/tau)
   jepa = mean over valid (step, result-token positions)
   loss = CE_final + 2.0 * jepa + 0.1 * SIGReg(h_valid)
   Arithmetic step 0 (the carried intermediate result) therefore gets direct
   result-level supervision; date single-step rows are supervised the same
   way; padded steps/result positions contribute nothing.  Controls receive
   no outcome loss and keep their frozen Round14 CE recipes.

Frozen Round16 protocol: seeds 40-44 and fresh frozen E12 split
``skills_v24_applied_candidate2_eval_v1`` / split seed 20261235; same 32,000
steps / batch 64 / dim 128 recipe; frozen prereg and manifest/prompt hashes are
in ``docs/JEPA_APPLIED_ROUND16_PREREG.md``.  Corrected target-file size note:
raw padded K=16 tensors are 20.57 MB per seed, while actual ``torch.save``
target files are ~41.45 MB per seed (~207 MB over 5 seeds) due to zip/pickle
storage framing; budget accordingly.  Research-only, default-off; no product
exposure and no capability claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import jepa_applied_round1_skill_fallback as fb  # noqa: E802
import jepa_applied_round16_eval as r16eval  # noqa: E802
import jepa_applied_round14_skill_fallback as r14  # noqa: E802

ROUND16_ROUND = 16
ROUND16_SCHEME = "jepa_applied_round16_soft_outcome"
ROUND16_TARGET_FORMAT = "jepa_candidate2_soft_outcome_topk_v1"
ROUND16_OUTCOME_LOSS = "topk_soft_ce"
ROUND16_JEPA_TARGET = "soft_outcome"
ROUND16_STEPS = 32000
ROUND16_DIM = 128
ROUND16_JEPA_WEIGHT = 2.0
ROUND16_SIGREG_WEIGHT = 0.1
ROUND16_TOPK = 16
ROUND16_TEMPERATURE = 1.0
ROUND16_VOCAB_SIZE = fb.VOCAB_SIZE
ROUND16_SHARED_PARAMS = 1725952
ROUND16_PREDICTOR_PARAMS = 65920
ROUND16_PARAMS = ROUND16_SHARED_PARAMS + ROUND16_PREDICTOR_PARAMS
ROUND16_SEEDS = (40, 41, 42, 43, 44)
ROUND16_MODELS = tuple(fb.MODELS)
ROUND16_E12_SPLIT_VERSION = "skills_v24_applied_candidate2_eval_v1"
ROUND16_E12_SPLIT_SEED = 20261235

if ROUND16_PARAMS != 1791872:  # exact parity with frozen Round14 rolejepa_final
    raise RuntimeError("Round16 rolejepa_final param count must match R14")

JEPA_TARGET_CHOICES = (ROUND16_JEPA_TARGET,)

# Reuse the frozen Round5/14 train-only augmentation manifest and generators.
AUG_VERSION = r14.AUG_VERSION
AUG_MANIFEST_PATH = r14.AUG_MANIFEST_PATH
DEFAULT_AUG_ARITH = r14.DEFAULT_AUG_ARITH
DEFAULT_AUG_DATE = r14.DEFAULT_AUG_DATE
EXPECTED_AUG_MANIFEST_SHA = r14.EXPECTED_AUG_MANIFEST_SHA
ARITH_STD_PER_TEMPLATE = r14.ARITH_STD_PER_TEMPLATE
ARITH_EXT_PER_TEMPLATE = r14.ARITH_EXT_PER_TEMPLATE
ARITH_TEMPLATES = r14.ARITH_TEMPLATES
DATE_TEMPLATE_QUOTAS = r14.DATE_TEMPLATE_QUOTAS

_R1_BUILD_MODEL = fb.build_model
_R1_COMPUTE_LOSS = fb.compute_loss
_R1_COLLATE_EXECUTOR = fb.collate_executor


# --------------------------------------------------------------------------
# Config / validation helpers
# --------------------------------------------------------------------------

def _validate_topk_config(topk, temperature) -> tuple[int, float]:
    try:
        k = int(topk)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"outcome top-k must be an integer, got {topk!r}") from exc
    if isinstance(topk, bool) or float(topk) != float(k):
        raise ValueError(f"outcome top-k must be an integer, got {topk!r}")
    if k < 1 or k > fb.VOCAB_SIZE:
        raise ValueError(
            f"outcome top-k must be in [1, {fb.VOCAB_SIZE}], got {k}")
    try:
        tau = float(temperature)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"outcome temperature must be a number, got {temperature!r}") from exc
    if not math.isfinite(tau) or tau <= 0.0:
        raise ValueError(
            f"outcome temperature must be finite and > 0, got {tau!r}")
    return k, tau


# --------------------------------------------------------------------------
# Frozen dense-teacher top-k outcome targets
# --------------------------------------------------------------------------

def step_result_topk_logits(model, h_seq: torch.Tensor,
                            result_ids: torch.Tensor,
                            topk: int = ROUND16_TOPK):
    """Teacher per-step result-token top-k logits/ids from hidden states.

    Mirrors the dense teacher's ``decode_logits(h_t, result_ids_t)``
    (BOS + teacher-forced gold result prefix, same prefix dense CE uses) and
    keeps only the top-k logits/ids per (step, result position).

    Args:
        model: executor model (teacher) with ``decode_logits``/``dim``/``vocab``.
        h_seq: (B, S, D) per-step hidden states.
        result_ids: (B, S, P) result-token ids (incl. EOS), padded as in collate.
        topk: number of top teacher logits to keep.

    Returns:
        (topk_logits, topk_ids) each (B, S, P, topk), descending by logit.
        No gradients are disabled here; callers save under ``torch.no_grad()``.
    """
    if h_seq.dim() != 3:
        raise ValueError("h_seq must be (B, S, D)")
    batch, steps, dim = h_seq.shape
    if dim != int(model.dim):
        raise ValueError(f"h_seq dim {dim} != model dim {model.dim}")
    if result_ids.dim() != 3:
        raise ValueError("result_ids must be (B, S, P)")
    if result_ids.shape[:2] != (batch, steps):
        raise ValueError("result_ids step shape must match h_seq")
    positions = int(result_ids.shape[2])
    if positions < 1:
        raise ValueError("result_ids must have at least one position")
    try:
        k = int(topk)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"topk must be an integer, got {topk!r}") from exc
    if k < 1 or k > int(model.vocab):
        raise ValueError(f"topk {k} outside [1, {int(model.vocab)}]")
    flat_h = h_seq.reshape(batch * steps, dim)
    flat_ids = result_ids.long().reshape(batch * steps, positions)
    logits = model.decode_logits(flat_h, flat_ids)  # (B*S, P, V)
    top_logits, top_ids = torch.topk(logits, k=k, dim=-1)
    return (
        top_logits.reshape(batch, steps, positions, k),
        top_ids.reshape(batch, steps, positions, k),
    )


def save_outcome_topk(model, train_examples, tokenizer, device, out_path,
                      topk: int = ROUND16_TOPK,
                      temperature: float = ROUND16_TEMPERATURE,
                      split_version: str = fb.SPLIT_VERSION,
                      split_seed: int = fb.SPLIT_SEED,
                      seed: int | None = None,
                      teacher_checkpoint_sha256: str = "",
                      model_name: str | None = None,
                      chunk_size: int = 64) -> str:
    """Compute and save frozen dense-teacher top-k outcome targets (CPU file).

    Must be run on the ``rolece_dense`` teacher.  Targets are produced in
    ``model.eval()`` + ``torch.no_grad()`` from teacher forward passes only;
    the gold result ids are used solely as the teacher-forced decoder prefix
    (identical to the dense CE forward).  Saved payload is a dict with format
    metadata and ``targets[example_id] = {topk_ids: int32[S,P,K],
    topk_logits: float32[S,P,K], result_lengths: int32[S]}`` (padded result
    positions are zero; only the first ``result_lengths[t]`` are valid).
    """
    k, tau = _validate_topk_config(topk, temperature)
    actual_model = str(getattr(model, "model_name", "") or "")
    candidate_name = str(model_name) if model_name is not None else actual_model
    if candidate_name and candidate_name != "rolece_dense":
        raise ValueError(
            f"save_outcome_topk requires rolece_dense, got {candidate_name!r}")
    if actual_model and actual_model != "rolece_dense":
        raise ValueError(
            f"save_outcome_topk requires rolece_dense model, got "
            f"{actual_model!r}")
    ckpt_sha = str(teacher_checkpoint_sha256 or "")
    if ckpt_sha and (len(ckpt_sha) != 64
                     or any(ch not in "0123456789abcdef" for ch in ckpt_sha)):
        raise ValueError("teacher_checkpoint_sha256 must be 64-hex or empty")
    if not train_examples:
        raise ValueError("train_examples must be non-empty")
    if int(chunk_size) < 1:
        raise ValueError("chunk_size must be >= 1")
    targets = {}
    total_steps = 0
    total_positions = 0
    ids_seen = set()
    was_training = model.training
    model.eval()
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with torch.no_grad():
            for start in range(0, len(train_examples), int(chunk_size)):
                chunk = train_examples[start:start + int(chunk_size)]
                batch = _R1_COLLATE_EXECUTOR(chunk, device=device)
                hs = model.rollout(
                    batch["prompt_ids"], batch["prompt_mask"],
                    batch["step_ids"], batch["step_mask"])
                result_ids = batch["result_ids"].to(device)
                result_mask = batch["result_mask"].to(device)
                top_logits, top_ids = step_result_topk_logits(
                    model, hs, result_ids, topk=k)
                for row, ex in enumerate(chunk):
                    ex_id = ex["id"]
                    if ex_id in ids_seen:
                        raise ValueError(f"duplicate train example id {ex_id!r}")
                    ids_seen.add(ex_id)
                    n_steps = len(ex["step_masked_ids"])
                    if n_steps < 1:
                        raise ValueError(f"example {ex_id} has no steps")
                    if n_steps > top_ids.shape[1]:
                        raise RuntimeError(
                            f"example {ex_id} step count exceeds collated steps")
                    result_lens = [len(ids) for ids in ex["step_result_ids"]]
                    if len(result_lens) != n_steps:
                        raise ValueError(
                            f"example {ex_id} step_result_ids length mismatch")
                    for t in range(n_steps):
                        if result_lens[t] < 1:
                            raise ValueError(
                                f"example {ex_id} step {t} has no result tokens")
                        masked_len = int(
                            (result_mask[row, t] > 0.5).sum().item())
                        if masked_len != result_lens[t]:
                            raise RuntimeError(
                                f"example {ex_id} step {t}: collated result "
                                f"length {masked_len} != {result_lens[t]}")
                    max_len = max(result_lens)
                    ex_ids = torch.zeros(
                        n_steps, max_len, k, dtype=torch.int32)
                    ex_logits = torch.zeros(
                        n_steps, max_len, k, dtype=torch.float32)
                    for t in range(n_steps):
                        L = result_lens[t]
                        ex_ids[t, :L] = top_ids[
                            row, t, :L].to(torch.int32).cpu()
                        ex_logits[t, :L] = top_logits[
                            row, t, :L].to(torch.float32).cpu()
                    targets[ex_id] = {
                        "topk_ids": ex_ids,
                        "topk_logits": ex_logits,
                        "result_lengths": torch.tensor(
                            result_lens, dtype=torch.int32),
                    }
                    total_steps += n_steps
                    total_positions += sum(result_lens)
    finally:
        model.train(was_training)
    if len(targets) != len(train_examples):
        raise RuntimeError("saved target count != train example count")
    ids_digest = hashlib.sha256(
        json.dumps(sorted(targets), separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8")).hexdigest()
    payload = {
        "format": ROUND16_TARGET_FORMAT,
        "round": ROUND16_ROUND,
        "scheme": ROUND16_SCHEME,
        "model": "rolece_dense",  # teacher only; enforced by CLI save flag
        "split_version": str(split_version),
        "split_seed": int(split_seed),
        "teacher_seed": (int(seed) if seed is not None else None),
        "teacher_checkpoint_sha256": ckpt_sha,
        "outcome_loss": ROUND16_OUTCOME_LOSS,
        "topk": int(k),
        "temperature": float(tau),
        "vocab_size": int(fb.VOCAB_SIZE),
        "example_count": len(targets),
        "step_outcome_count": int(total_steps),
        "result_position_count": int(total_positions),
        "example_ids_sha256": ids_digest,
        "targets": targets,
    }
    torch.save(payload, str(path))
    return str(out_path)


def load_outcome_topk(path, *, expected_k=None,
                      expected_temperature=None,
                      expected_split_version=None,
                      expected_split_seed=None,
                      expected_seed=None) -> dict:
    """Load and structurally validate a saved top-k outcome target file.

    Fails closed (``SystemExit``) on missing/unreadable files, wrong
    format/model/vocab, wrong top-k/temperature/split when expected values are
    given, malformed/mismatched tensor shapes, non-finite target logits,
    out-of-vocab token ids, or invalid result lengths.  Returned tensors are
    detached CPU copies as stored.
    """
    path = Path(path)
    if not path.is_file():
        raise SystemExit(f"outcome top-k target file missing: {path}")
    try:
        data = torch.load(str(path), map_location="cpu", weights_only=False)
    except Exception as exc:
        raise SystemExit(f"unreadable outcome top-k target file {path}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"outcome top-k target file is not a dict: {path}")
    if data.get("format") != ROUND16_TARGET_FORMAT:
        raise SystemExit(
            f"outcome top-k target format {data.get('format')!r} != "
            f"{ROUND16_TARGET_FORMAT!r}")
    if data.get("round") != ROUND16_ROUND:
        raise SystemExit(
            f"outcome top-k target round {data.get('round')!r} != "
            f"{ROUND16_ROUND}")
    if data.get("scheme") != ROUND16_SCHEME:
        raise SystemExit(
            f"outcome top-k target scheme {data.get('scheme')!r} != "
            f"{ROUND16_SCHEME!r}")
    if data.get("outcome_loss") != ROUND16_OUTCOME_LOSS:
        raise SystemExit(
            f"outcome top-k target outcome_loss {data.get('outcome_loss')!r} "
            f"!= {ROUND16_OUTCOME_LOSS!r}")
    if data.get("model") != "rolece_dense":
        raise SystemExit(
            f"outcome top-k targets must come from rolece_dense, got "
            f"{data.get('model')!r}")
    try:
        k = int(data["topk"])
        tau = float(data["temperature"])
    except (KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"outcome top-k metadata missing/invalid: {exc}")
    if k < 1 or k > fb.VOCAB_SIZE:
        raise SystemExit(f"outcome top-k metadata k={k} out of range")
    if not math.isfinite(tau) or tau <= 0.0:
        raise SystemExit(f"outcome top-k metadata temperature invalid: {tau!r}")
    if int(data.get("vocab_size", -1)) != fb.VOCAB_SIZE:
        raise SystemExit(
            f"outcome top-k vocab size {data.get('vocab_size')!r} != "
            f"{fb.VOCAB_SIZE}")
    if expected_k is not None and k != int(expected_k):
        raise SystemExit(
            f"outcome top-k file k={k} != expected {int(expected_k)}")
    if expected_temperature is not None and abs(
            tau - float(expected_temperature)) > 1e-12:
        raise SystemExit(
            f"outcome top-k file temperature {tau} != expected "
            f"{float(expected_temperature)}")
    if expected_split_version is not None and str(
            data.get("split_version")) != str(expected_split_version):
        raise SystemExit(
            f"outcome top-k file split_version "
            f"{data.get('split_version')!r} != expected "
            f"{str(expected_split_version)!r}")
    if expected_split_seed is not None and int(
            data.get("split_seed", -1)) != int(expected_split_seed):
        raise SystemExit(
            f"outcome top-k file split_seed {data.get('split_seed')!r} != "
            f"expected {int(expected_split_seed)}")
    if expected_seed is not None:
        stored_seed = data.get("teacher_seed")
        if stored_seed is None or int(stored_seed) != int(expected_seed):
            raise SystemExit(
                f"outcome top-k file teacher_seed {stored_seed!r} != "
                f"expected {int(expected_seed)}")
    targets = data.get("targets")
    if not isinstance(targets, dict) or not targets:
        raise SystemExit(f"outcome top-k targets missing/empty in {path}")
    if int(data.get("example_count", -1)) != len(targets):
        raise SystemExit(
            f"outcome top-k example_count {data.get('example_count')!r} != "
            f"stored {len(targets)}")
    if "teacher_checkpoint_sha256" not in data:
        raise SystemExit("outcome top-k missing teacher_checkpoint_sha256")
    ckpt_sha = data.get("teacher_checkpoint_sha256")
    if not isinstance(ckpt_sha, str) or (
            ckpt_sha and (len(ckpt_sha) != 64
                          or any(ch not in "0123456789abcdef" for ch in ckpt_sha))):
        raise SystemExit("outcome top-k invalid teacher_checkpoint_sha256")
    total_steps_check = 0
    total_positions_check = 0
    ids_digest = hashlib.sha256(
        json.dumps(sorted(targets), separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8")).hexdigest()
    if data.get("example_ids_sha256") != ids_digest:
        raise SystemExit(
            f"outcome top-k example_ids_sha256 mismatch in {path}")
    for key, entry in targets.items():
        if not isinstance(entry, dict):
            raise SystemExit(f"outcome top-k entry for {key!r} is not a dict")
        ids = entry.get("topk_ids")
        logits = entry.get("topk_logits")
        lengths = entry.get("result_lengths")
        if not (torch.is_tensor(ids) and torch.is_tensor(logits)
                and torch.is_tensor(lengths)):
            raise SystemExit(
                f"outcome top-k entry for {key!r} missing tensors")
        if ids.dim() != 3 or logits.shape != ids.shape:
            raise SystemExit(
                f"outcome top-k entry for {key!r} bad shape "
                f"{tuple(ids.shape)} / {tuple(logits.shape)}")
        if int(ids.shape[-1]) != k:
            raise SystemExit(
                f"outcome top-k entry for {key!r} k={ids.shape[-1]} != {k}")
        if ids.shape[0] < 1 or ids.shape[1] < 1:
            raise SystemExit(
                f"outcome top-k entry for {key!r} has empty step/position dim")
        if lengths.dim() != 1 or int(lengths.shape[0]) != int(ids.shape[0]):
            raise SystemExit(
                f"outcome top-k entry for {key!r} result_lengths shape bad")
        total_steps_check += int(ids.shape[0])
        for t in range(int(ids.shape[0])):
            L = int(lengths[t])
            if L < 1 or L > int(ids.shape[1]):
                raise SystemExit(
                    f"outcome top-k entry for {key!r} step {t} invalid "
                    f"result length {L} vs P={ids.shape[1]}")
            total_positions_check += L
            P = int(ids.shape[1])
            if P > L:
                if bool((ids[t, L:] != 0).any()) or bool(
                        (logits[t, L:] != 0).any()):
                    raise SystemExit(
                        f"outcome top-k entry for {key!r} step {t} padded "
                        f"positions are not zero")
            ids_t = ids[t, :L]
            if bool((ids_t < 0).any()) or bool(
                    (ids_t >= fb.VOCAB_SIZE).any()):
                raise SystemExit(
                    f"outcome top-k entry for {key!r} step {t} token id out "
                    f"of vocab range")
            if not bool(torch.isfinite(logits[t, :L]).all()):
                raise SystemExit(
                    f"outcome top-k entry for {key!r} step {t} non-finite "
                    f"teacher logits")
            if k > 1:
                for p_idx in range(L):
                    row_ids = ids_t[p_idx]
                    if int(torch.unique(row_ids).numel()) != int(k):
                        raise SystemExit(
                            f"outcome top-k entry for {key!r} step {t} "
                            f"position {p_idx} duplicate token ids")
                if not bool(
                        (logits[t, :L, :-1]
                         >= logits[t, :L, 1:] - 1e-5).all()):
                    raise SystemExit(
                        f"outcome top-k entry for {key!r} step {t} logits "
                        f"not descending top-k")
    if int(data.get("step_outcome_count", -1)) != total_steps_check:
        raise SystemExit(
            f"outcome top-k step_outcome_count "
            f"{data.get('step_outcome_count')!r} != stored {total_steps_check}")
    if int(data.get("result_position_count", -1)) != total_positions_check:
        raise SystemExit(
            f"outcome top-k result_position_count "
            f"{data.get('result_position_count')!r} != stored "
            f"{total_positions_check}")
    return data


def attach_outcome_topk(examples, path, *, expected_k=None,
                        expected_temperature=None,
                        expected_split_version=None,
                        expected_split_seed=None,
                        expected_seed=None) -> dict:
    """Attach validated frozen top-k teacher targets to examples by id.

    Fails closed on missing ids or per-example step-count/result-length
    mismatches, validating the whole example list before mutating anything.
    Attached tensors are detached CPU copies (stop-grad).
    """
    data = load_outcome_topk(
        path, expected_k=expected_k,
        expected_temperature=expected_temperature,
        expected_split_version=expected_split_version,
        expected_split_seed=expected_split_seed,
        expected_seed=expected_seed)
    targets = data["targets"]
    missing = []
    prepared = []
    for ex in examples:
        ex_id = ex.get("id")
        entry = targets.get(ex_id)
        if entry is None:
            missing.append(ex_id)
            continue
        n_steps = len(ex["step_masked_ids"])
        if int(entry["topk_ids"].shape[0]) != n_steps:
            raise SystemExit(
                f"outcome top-k step count mismatch for {ex_id!r}: "
                f"stored {entry['topk_ids'].shape[0]} vs example {n_steps}")
        result_lens = [len(ids) for ids in ex["step_result_ids"]]
        stored_lens = [int(v) for v in entry["result_lengths"].tolist()]
        if stored_lens != result_lens:
            raise SystemExit(
                f"outcome top-k result length mismatch for {ex_id!r}: "
                f"stored {stored_lens} vs example {result_lens}")
        if int(entry["topk_ids"].shape[1]) < max(result_lens):
            raise SystemExit(
                f"outcome top-k position dim too small for {ex_id!r}")
        prepared.append((ex, entry))
    if missing:
        raise SystemExit(
            f"outcome top-k targets missing {len(missing)} examples "
            f"e.g. {missing[:3]}")
    for ex, entry in prepared:
        ex["outcome_topk"] = {
            "topk_ids": entry["topk_ids"].detach().clone(),
            "topk_logits": entry["topk_logits"].detach().float().clone(),
            "result_lengths": entry["result_lengths"].detach().clone(),
        }
    return data


def outcome_topk_meta_from_data(data: dict) -> dict:
    """Return the validated provenance/meta fields of a top-k target dict."""
    if not isinstance(data, dict) or data.get("format") != ROUND16_TARGET_FORMAT:
        raise ValueError("invalid outcome top-k payload")
    return {
        "format": data.get("format"),
        "round": data.get("round"),
        "scheme": data.get("scheme"),
        "model": data.get("model"),
        "split_version": data.get("split_version"),
        "split_seed": data.get("split_seed"),
        "teacher_seed": data.get("teacher_seed"),
        "teacher_checkpoint_sha256": data.get("teacher_checkpoint_sha256"),
        "outcome_loss": data.get("outcome_loss"),
        "topk": int(data.get("topk")),
        "temperature": float(data.get("temperature")),
        "vocab_size": int(data.get("vocab_size")),
        "example_count": int(data.get("example_count")),
        "step_outcome_count": int(data.get("step_outcome_count")),
        "result_position_count": int(data.get("result_position_count")),
        "example_ids_sha256": data.get("example_ids_sha256"),
    }


def load_outcome_topk_meta(path, **kwargs) -> dict:
    """Validate/load a target file and return only its metadata."""
    return outcome_topk_meta_from_data(load_outcome_topk(path, **kwargs))


def round16_collate_executor(examples: list[dict], device=None) -> dict:
    """Round1 collate + padded per-position top-k outcome targets.

    Adds ``outcome_topk_ids`` (B,S,P,K) int64 and ``outcome_topk_logits``
    (B,S,P,K) float32.  All-or-none: if only some examples carry targets,
    raises ``ValueError``; if none carry targets, keys are omitted so the
    JEPA loss fails closed when targets are required.  Padded steps/positions
    are zero and ignored downstream via ``lengths`` and ``result_mask``.
    """
    if not examples:
        raise ValueError("empty batch")
    batch = _R1_COLLATE_EXECUTOR(examples, device=device)
    has_targets = ["outcome_topk" in ex for ex in examples]
    if any(has_targets) and not all(has_targets):
        raise ValueError(
            "outcome_topk present on only some examples in batch")
    if all(has_targets):
        batch_size = len(examples)
        steps = int(batch["step_ids"].shape[1])
        positions = int(batch["result_ids"].shape[2])
        first = examples[0]["outcome_topk"]
        if "topk_ids" not in first or "result_lengths" not in first:
            raise ValueError("outcome_topk entry missing topk_ids")
        k = int(first["topk_ids"].shape[-1])
        if k < 1:
            raise ValueError("outcome top-k width must be >= 1")
        ids = torch.zeros(
            batch_size, steps, positions, k, dtype=torch.long)
        logits = torch.zeros(
            batch_size, steps, positions, k, dtype=torch.float32)
        for row, ex in enumerate(examples):
            entry = ex["outcome_topk"]
            t_ids = entry["topk_ids"]
            t_logits = entry["topk_logits"]
            if t_ids.dim() != 3 or t_logits.shape != t_ids.shape:
                raise ValueError("outcome_topk tensors must be (S,P,K)")
            if int(t_ids.shape[-1]) != k:
                raise ValueError(
                    "outcome_topk k mismatch within batch")
            n_steps = len(ex["step_masked_ids"])
            if int(t_ids.shape[0]) != n_steps:
                raise ValueError(
                    f"outcome_topk step count mismatch for {ex.get('id')!r}")
            if int(t_ids.shape[1]) > positions:
                raise ValueError(
                    "outcome_topk position count exceeds collated result dim")
            for t in range(n_steps):
                L = len(ex["step_result_ids"][t])
                if int(entry["result_lengths"][t]) != L:
                    raise ValueError(
                        f"outcome_topk result length mismatch for "
                        f"{ex.get('id')!r} step {t}")
                if L > int(t_ids.shape[1]) or L > positions:
                    raise ValueError(
                        f"outcome_topk result length exceeds tensor dim for "
                        f"{ex.get('id')!r} step {t}")
                ids[row, t, :L] = t_ids[t, :L].long()
                logits[row, t, :L] = t_logits[t, :L].float()
        if device is not None:
            ids = ids.to(device)
            logits = logits.to(device)
        batch["outcome_topk_ids"] = ids
        batch["outcome_topk_logits"] = logits
    return batch


# --------------------------------------------------------------------------
# Model / loss hooks (do not edit frozen Round1 or Round14 files)
# --------------------------------------------------------------------------

def round16_build_model(model_name: str, config: dict):
    """Build via frozen Round1; keep exact R14 params/predictor for JEPA."""
    if str(model_name) not in ROUND16_MODELS:
        raise ValueError(f"unknown model {model_name!r}")
    if bool(config.get("jepa_predictor_residual", False)):
        raise ValueError(
            "Round16 uses the validated non-residual 2-layer predictor; "
            "jepa_predictor_residual must be absent/false")
    target = str(config.get("jepa_target", "state"))
    if model_name == "rolejepa_final" and target != ROUND16_JEPA_TARGET:
        raise ValueError(
            f"Round16 rolejepa_final requires "
            f"jepa_target={ROUND16_JEPA_TARGET!r}, got {target!r}")
    if model_name == "rolejepa_final":
        k, tau = _validate_topk_config(
            config.get("outcome_topk", ROUND16_TOPK),
            config.get("outcome_temperature", ROUND16_TEMPERATURE))
        base_config = dict(config)
        base_config["jepa_target"] = "teacher"
        model = _R1_BUILD_MODEL(model_name, base_config)
        model.jepa_target_mode = ROUND16_JEPA_TARGET
        model.outcome_topk_k = int(k)
        model.outcome_temperature = float(tau)
        if not hasattr(model, "jepa_predictor"):
            raise RuntimeError("soft outcome target requires jepa_predictor")
        pred_params = sum(
            p.numel() for p in model.jepa_predictor.parameters())
        if pred_params != ROUND16_PREDICTOR_PARAMS:
            raise RuntimeError(
                f"Round16 predictor params {pred_params} != "
                f"{ROUND16_PREDICTOR_PARAMS}")
        total_params = sum(p.numel() for p in model.parameters())
        if total_params != ROUND16_PARAMS:
            raise RuntimeError(
                f"Round16 total params {total_params} != "
                f"{ROUND16_PARAMS}")
        model.model_name = str(model_name)
        return model
    model = _R1_BUILD_MODEL(model_name, config)
    model.model_name = str(model_name)
    return model


def topk_soft_ce(student_logits: torch.Tensor, topk_ids: torch.Tensor,
                 topk_logits: torch.Tensor,
                 temperature: float = ROUND16_TEMPERATURE) -> torch.Tensor:
    """Per-position temperature-scaled distillation CE to top-k teacher.

    For each row n with k teacher top tokens:
        q_n = softmax(topk_logits_n / tau)          (renormalized top-k)
        p_n = softmax(student_logits_n / tau)       (full vocab)
        loss_n = tau^2 * CE(q_n, p_n)
               = tau^2 * (logsumexp(student/tau)
                          - sum_i q_{n,i} * student_{n,id_i}/tau)

    Teacher targets are detached (stop-grad).  Returns (N,) per-position loss.
    """
    if student_logits.dim() != 2:
        raise ValueError("student_logits must be (N, V)")
    if topk_ids.dim() != 2 or topk_logits.shape != topk_ids.shape:
        raise ValueError("topk_ids/topk_logits must both be (N, K)")
    if topk_ids.shape[0] != student_logits.shape[0]:
        raise ValueError("student and target batch sizes differ")
    if topk_ids.shape[1] < 1:
        raise ValueError("top-k width must be >= 1")
    _, tau = _validate_topk_config(1, temperature)
    target_dtype = student_logits.dtype
    q = torch.softmax(
        topk_logits.detach().to(target_dtype) / tau, dim=-1)
    scaled = student_logits / tau
    log_z = torch.logsumexp(scaled, dim=-1, keepdim=True)
    selected = torch.gather(scaled, dim=1, index=topk_ids.long())
    log_p_top = selected - log_z
    per_pos = -(q * log_p_top).sum(dim=-1) * (tau * tau)
    return per_pos


def outcome_distribution_loss(model, h_seq: torch.Tensor,
                              result_ids: torch.Tensor,
                              result_mask: torch.Tensor,
                              topk_ids: torch.Tensor,
                              topk_logits: torch.Tensor,
                              valid_steps: torch.Tensor) -> torch.Tensor:
    """Mean soft outcome-distribution loss over valid (step, result position).

    Student outcome state = ``jepa_predictor(h_t)``; its result-token logits
    are produced by the shared student decoder + tied readout using the same
    BOS/teacher-forced result prefix as dense CE:
        student_logits = decode_logits(jepa_predictor(h_valid), result_ids)
    Targets are top-k teacher logits/ids per valid (step, position), detached.
    Padded steps (``valid_steps`` False) and padded result positions
    (``result_mask <= .5``) contribute nothing.
    """
    if h_seq.dim() != 3:
        raise ValueError("h_seq must be (B, S, D)")
    batch, steps, dim = h_seq.shape
    if dim != int(model.dim):
        raise RuntimeError(
            f"student latent dim {dim} != model dim {model.dim}")
    if result_ids.dim() != 3:
        raise ValueError("result_ids must be (B, S, P)")
    if result_mask.shape != result_ids.shape:
        raise ValueError("result_mask shape must match result_ids")
    if result_ids.shape[:2] != (batch, steps):
        raise ValueError("result_ids step shape must match h_seq")
    positions = int(result_ids.shape[2])
    if positions < 1:
        raise ValueError("result_ids must have at least one position")
    if valid_steps.shape != (batch, steps):
        raise ValueError("valid_steps must be (B, S)")
    expected_k = int(getattr(model, "outcome_topk_k", -1))
    if expected_k < 1:
        raise RuntimeError("model.outcome_topk_k missing/invalid")
    tau = float(getattr(model, "outcome_temperature", 0.0))
    if not math.isfinite(tau) or tau <= 0.0:
        raise RuntimeError("model.outcome_temperature missing/invalid")
    if topk_ids.dim() != 4 or topk_ids.shape != topk_logits.shape:
        raise RuntimeError(
            "outcome top-k targets must be matching (B, S, P, K) tensors")
    if topk_ids.shape[:3] != (batch, steps, positions):
        raise RuntimeError(
            "outcome top-k step/result-position shape does not match rollout")
    if int(topk_ids.shape[3]) != expected_k:
        raise RuntimeError(
            f"outcome top-k width {int(topk_ids.shape[3])} != model target "
            f"k {expected_k}")

    device = h_seq.device
    valid = valid_steps.to(device=device, dtype=torch.bool)
    result_ids = result_ids.to(device=device)
    result_mask = result_mask.to(device=device)
    topk_ids = topk_ids.to(device=device)
    topk_logits = topk_logits.to(device=device)

    h_valid = h_seq[valid]
    if h_valid.shape[0] == 0:
        raise RuntimeError("no valid steps for outcome distribution loss")
    tids_valid = result_ids[valid].long()
    tmask_valid = result_mask[valid] > 0.5
    if not bool(tmask_valid.any()):
        raise RuntimeError("no valid result-token positions")
    ids_valid = topk_ids[valid].detach().long()
    logits_valid = topk_logits[valid].detach()

    outcome_state = model.jepa_predictor(h_valid)
    student_logits = model.decode_logits(outcome_state, tids_valid)
    vocab = int(student_logits.shape[-1])
    if vocab != int(model.vocab):
        raise RuntimeError("student logits vocab mismatch")
    flat_mask = tmask_valid.reshape(-1)
    flat_ids = ids_valid.reshape(-1, expected_k)[flat_mask]
    flat_logits = logits_valid.reshape(-1, expected_k)[flat_mask]
    flat_student = student_logits.reshape(-1, vocab)[flat_mask]
    per_pos = topk_soft_ce(
        flat_student, flat_ids, flat_logits, temperature=tau)
    return per_pos.mean()


def round16_compute_loss(model, batch: dict, device: torch.device,
                            use_latent: bool, dense_ce: bool = False,
                            sigreg_weight: float = fb.DEFAULT_SIGREG_WEIGHT,
                            jepa_weight: float = fb.DEFAULT_JEPA_WEIGHT
                            ) -> tuple[torch.Tensor, dict]:
    """Candidate #2 loss: CE + soft top-k outcome distribution + SIGReg.

    For valid steps ``t < lengths[i]``:
        jepa = mean_{valid (step, result position)} tau^2 * CE(q_T_topk, p_S)
        loss = CE_final + jepa_weight * jepa + sigreg_weight * SIGReg(h_valid)
    Controls (``use_latent=False``) use the frozen Round14 CE path unchanged
    (dense per-step CE for rolece_dense, final-answer CE otherwise).
    """
    prompt_ids = batch["prompt_ids"].to(device)
    prompt_mask = batch["prompt_mask"].to(device)
    step_ids = batch["step_ids"].to(device)
    step_mask = batch["step_mask"].to(device)
    result_ids = batch["result_ids"].to(device)
    result_mask = batch["result_mask"].to(device)
    lengths = batch["lengths"].to(device)
    batch_size, steps = step_ids.shape[:2]
    h_seq = model.rollout(prompt_ids, prompt_mask, step_ids, step_mask)
    valid_steps = (torch.arange(steps, device=device).unsqueeze(0)
                   < lengths.unsqueeze(1))
    if dense_ce:
        h_valid_steps = h_seq[valid_steps]
        tids = result_ids[valid_steps]
        mask = result_mask[valid_steps] > 0.5
        logits = model.decode_logits(h_valid_steps, tids)
        ce = F.cross_entropy(logits[mask], tids[mask])
    else:
        rows = torch.arange(batch_size, device=device)
        last = lengths - 1
        h_final = h_seq[rows, last]
        final_ids = result_ids[rows, last]
        final_mask = result_mask[rows, last]
        logits = model.decode_logits(h_final, final_ids)
        mask = final_mask > 0.5
        ce = F.cross_entropy(logits[mask], final_ids[mask])
    total = ce
    parts = {"ce": float(ce.detach())}
    if use_latent:
        mode = getattr(model, "jepa_target_mode", "state")
        if mode != ROUND16_JEPA_TARGET:
            raise RuntimeError(
                f"Round16 rolejepa_final requires "
                f"jepa_target_mode={ROUND16_JEPA_TARGET!r}, got {mode!r}")
        if ("outcome_topk_ids" not in batch
                or "outcome_topk_logits" not in batch):
            raise RuntimeError(
                "outcome_topk_ids/outcome_topk_logits missing from batch")
        jepa = outcome_distribution_loss(
            model, h_seq, result_ids, result_mask,
            batch["outcome_topk_ids"], batch["outcome_topk_logits"],
            valid_steps)
        h_valid = h_seq[valid_steps]
        sig = fb.sigreg(h_valid)
        total = (ce + float(jepa_weight) * jepa
                 + float(sigreg_weight) * sig)
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
    return total, parts


@contextmanager
def round16_r1_hooks():
    """Monkeypatch Round1 build/loss/collate during train_model only."""
    orig_build = fb.build_model
    orig_loss = fb.compute_loss
    orig_collate = fb.collate_executor
    fb.build_model = round16_build_model
    fb.compute_loss = round16_compute_loss
    fb.collate_executor = round16_collate_executor
    try:
        yield
    finally:
        fb.build_model = orig_build
        fb.compute_loss = orig_loss
        fb.collate_executor = orig_collate


def config_from_args(args) -> dict:
    config = fb.default_config(args)
    if int(getattr(args, "seed", 0)) not in ROUND16_SEEDS:
        raise SystemExit(
            f"Round16 training seed must be one of {ROUND16_SEEDS}, "
            f"got {args.seed!r}")
    if str(getattr(args, "model", "")) not in ROUND16_MODELS:
        raise SystemExit(
            f"Round16 model must be one of {ROUND16_MODELS}, "
            f"got {args.model!r}")
    if bool(getattr(args, "jepa_predictor_residual", False)) or bool(
            config.get("jepa_predictor_residual", False)):
        raise SystemExit(
            "Round16 uses the non-residual 2-layer predictor; residual "
            "flags must be absent/false")
    weight = float(getattr(args, "jepa_weight", ROUND16_JEPA_WEIGHT))
    if weight != ROUND16_JEPA_WEIGHT:
        raise SystemExit(
            f"Round16 jepa_weight must be {ROUND16_JEPA_WEIGHT!r}, "
            f"got {weight!r}")
    config["jepa_weight"] = ROUND16_JEPA_WEIGHT
    if int(args.steps) > 0:
        config["steps"] = int(args.steps)
    target = str(getattr(args, "jepa_target", ROUND16_JEPA_TARGET))
    if target != ROUND16_JEPA_TARGET:
        raise SystemExit(
            f"Round16 jepa_target must be {ROUND16_JEPA_TARGET!r}, "
            f"got {target!r}")
    config["jepa_target"] = target
    sigreg_weight = float(getattr(
        args, "sigreg_weight", ROUND16_SIGREG_WEIGHT))
    if sigreg_weight != ROUND16_SIGREG_WEIGHT:
        raise SystemExit(
            f"Round16 sigreg_weight must be "
            f"{ROUND16_SIGREG_WEIGHT!r}, got {sigreg_weight!r}")
    config["sigreg_weight"] = sigreg_weight
    try:
        k, tau = _validate_topk_config(
            getattr(args, "outcome_topk", ROUND16_TOPK),
            getattr(args, "outcome_temperature", ROUND16_TEMPERATURE))
    except ValueError as exc:
        raise SystemExit(str(exc))
    config["outcome_topk"] = int(k)
    config["outcome_temperature"] = float(tau)
    config["outcome_loss"] = ROUND16_OUTCOME_LOSS
    return config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=fb.MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=ROUND16_STEPS)
    parser.add_argument("--batch", type=int, default=fb.DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=ROUND16_DIM)
    parser.add_argument("--heads", type=int, default=fb.DEFAULT_HEADS)
    parser.add_argument("--layers", type=int, default=fb.DEFAULT_LAYERS)
    parser.add_argument("--ff", type=int, default=fb.DEFAULT_FF)
    parser.add_argument("--hidden", type=int, default=fb.DEFAULT_HIDDEN)
    parser.add_argument("--dec-hidden", type=int, default=fb.DEFAULT_DEC_HIDDEN)
    parser.add_argument("--max-seq", type=int, default=fb.DEFAULT_MAX_SEQ)
    parser.add_argument("--max-answer-tokens", type=int,
                        default=fb.DEFAULT_MAX_ANSWER_TOKENS)
    parser.add_argument("--lr", type=float, default=fb.DEFAULT_LR)
    parser.add_argument("--warmup-steps", type=int,
                        default=fb.DEFAULT_WARMUP_STEPS)
    parser.add_argument("--min-lr-ratio", type=float,
                        default=fb.DEFAULT_MIN_LR_RATIO)
    parser.add_argument("--weight-decay", type=float,
                        default=fb.DEFAULT_WEIGHT_DECAY)
    parser.add_argument("--grad-clip", type=float, default=fb.DEFAULT_GRAD_CLIP)
    parser.add_argument("--ema-decay", type=float, default=fb.DEFAULT_EMA_DECAY)
    parser.add_argument("--sigreg-weight", type=float,
                        default=ROUND16_SIGREG_WEIGHT)
    parser.add_argument("--jepa-weight", type=float,
                        default=ROUND16_JEPA_WEIGHT)
    parser.add_argument("--jepa-predictor-residual",
                        dest="jepa_predictor_residual",
                        action="store_true", default=False)
    parser.add_argument("--jepa-target", choices=JEPA_TARGET_CHOICES,
                        default=ROUND16_JEPA_TARGET)
    parser.add_argument("--outcome-topk", type=int, default=ROUND16_TOPK)
    parser.add_argument("--outcome-temperature", type=float,
                        default=ROUND16_TEMPERATURE)
    parser.add_argument("--teacher-outcome-topk", default="")
    parser.add_argument("--save-outcome-topk", default="")
    parser.add_argument("--save-model", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false", default=fb.DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=fb.DEFAULT_LOG_EVERY)
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--eval-manifest",
                        default=str(r16eval.E12_MANIFEST_PATH))
    parser.add_argument("--aug-manifest", default=str(AUG_MANIFEST_PATH))
    parser.add_argument("--aug-arith", type=int, default=DEFAULT_AUG_ARITH)
    parser.add_argument("--aug-date", type=int, default=DEFAULT_AUG_DATE)
    parser.add_argument("--freeze-aug", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    return parser


def _load_optional_eval_examples(args, tokenizer):
    """Load and verify the frozen E12 manifest via the pinned r16 evaluator.

    Mirrors the frozen Round15 trainer: manifest file SHA (LF-normalized),
    complete E12 provenance/leakage/helper verification and canonical eval SHA
    are pinned.  Passing ``--eval-manifest ""`` opts into diagnostic mode (no
    frozen evaluation); aggregate accepts only frozen_eval runs.
    """
    manifest_path = Path(args.eval_manifest)
    if not manifest_path.exists():
        raise SystemExit(f"E12 eval manifest missing: {manifest_path}")
    raw_manifest = manifest_path.read_bytes()
    manifest_sha = fb.sha256_bytes(raw_manifest.replace(b"\r\n", b"\n"))
    if manifest_sha != r16eval.EXPECTED_E12_MANIFEST_SHA:
        raise SystemExit(
            f"E12 eval manifest sha {manifest_sha} != frozen "
            f"{r16eval.EXPECTED_E12_MANIFEST_SHA}")
    try:
        manifest = json.loads(raw_manifest.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"unreadable E12 eval manifest: {exc}")
    try:
        provenance = r16eval.verify_e12_manifest(
            manifest, Path(args.data_dir), tokenizer=tokenizer,
            expected_manifest_sha=r16eval.EXPECTED_E12_MANIFEST_SHA,
            expected_canonical_sha=r16eval.EXPECTED_E12_CANONICAL_SHA)
    except ValueError as exc:
        raise SystemExit(f"E12 manifest verification failed: {exc}")
    split_version = r16eval.E12_SPLIT_VERSION
    split_seed = r16eval.E12_SEED
    eval_sha = provenance["canonical_eval_sha256"]
    if eval_sha != r16eval.EXPECTED_E12_CANONICAL_SHA:
        raise SystemExit(
            f"E12 eval sha {eval_sha} != frozen "
            f"{r16eval.EXPECTED_E12_CANONICAL_SHA}")
    eval_examples = []
    for family in fb.FAMILIES:
        eval_examples.extend(provenance["examples"][family])
    return (manifest, manifest_sha, split_version, split_seed, eval_sha,
            eval_examples)

def save_round16_checkpoint(model, model_name: str, seed: int,
                            config: dict, out_path: str) -> str:
    """Save a Round16 checkpoint including round/scheme metadata."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "round": ROUND16_ROUND,
        "scheme": ROUND16_SCHEME,
        "model": model_name,
        "seed": int(seed),
        "config": dict(config),
        "state_dict": model.state_dict(),
    }, str(path))
    return str(out_path)


def load_round16_checkpoint(path, device) -> tuple:
    """Load a Round16 checkpoint or legacy round=1 soft_outcome checkpoint.

    Legacy Round1 saver checkpoints (``round=1``) written by candidate2 have
    ``config["jepa_target"] == "soft_outcome"``; they are accepted and rebuilt
    through ``round16_build_model``.  Round15 OLR-JEPA checkpoints
    (``outcome_rollout``) are rejected fail-closed.
    """
    data = torch.load(str(path), map_location="cpu", weights_only=False)
    cfg = data.get("config", {}) if isinstance(data, dict) else {}
    is_legacy_soft = (
        data.get("round") == 1
        and str(cfg.get("jepa_target", "")) == ROUND16_JEPA_TARGET)
    is_round16 = (
        data.get("round") == ROUND16_ROUND
        and data.get("scheme") == ROUND16_SCHEME)
    if not (is_legacy_soft or is_round16):
        raise SystemExit(
            f"unsupported checkpoint round/scheme for Round16: "
            f"round={data.get('round')!r} scheme={data.get('scheme')!r} "
            f"jepa_target={cfg.get('jepa_target')!r}")
    if data.get("model") not in ROUND16_MODELS:
        raise SystemExit(f"checkpoint model invalid: {data.get('model')!r}")
    model = round16_build_model(data["model"], cfg)
    model.load_state_dict(data["state_dict"])
    model.to(device)
    model.eval()
    return model, data


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    data_dir = Path(args.data_dir)
    tokenizer = fb.load_tokenizer(data_dir)
    load_started = time.time()
    raw_splits, source_shas = fb.load_split_data(
        data_dir, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    if args.freeze_aug:
        raw_aug = r14.generate_raw_augmentation(
            raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
        manifest = r14.augmentation_manifest(
            raw_aug, raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
        out_path = Path(args.aug_manifest)
        out_path.write_bytes(
            (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(
                "utf-8"))
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0
    if args.aug_arith != DEFAULT_AUG_ARITH or \
            args.aug_date != DEFAULT_AUG_DATE:
        raise SystemExit(
            f"aug counts must be frozen {DEFAULT_AUG_ARITH}/"
            f"{DEFAULT_AUG_DATE}")
    aug_manifest_path = Path(args.aug_manifest)
    aug_manifest, aug_file_sha = r14.load_aug_manifest(aug_manifest_path)
    if aug_file_sha != EXPECTED_AUG_MANIFEST_SHA:
        raise SystemExit(
            f"aug manifest sha {aug_file_sha} != frozen "
            f"{EXPECTED_AUG_MANIFEST_SHA}")
    raw_aug = r14.generate_raw_augmentation(
        raw_splits, n_arith=args.aug_arith, n_date=args.aug_date)
    r14.verify_augmentation(aug_manifest, raw_aug, raw_splits,
                            args.aug_arith, args.aug_date)
    config = config_from_args(args)
    if config["steps"] < 0 or config["batch"] < 2:
        raise SystemExit("steps must be >= 0 and batch >= 2")
    device = fb.resolve_device(args.device)
    if args.model == "rolejepa_final" and not args.teacher_outcome_topk:
        raise SystemExit(
            "--teacher-outcome-topk is required for rolejepa_final soft "
            "outcome target")
    if args.teacher_outcome_topk and args.model != "rolejepa_final":
        raise SystemExit(
            "--teacher-outcome-topk is only valid with --model "
            "rolejepa_final")
    if args.save_outcome_topk and args.model != "rolece_dense":
        raise SystemExit(
            "--save-outcome-topk is only valid with --model rolece_dense "
            "(frozen dense teacher)")
    if args.eval_manifest:
        (manifest, manifest_sha, split_version, split_seed, eval_sha,
         eval_examples) = _load_optional_eval_examples(args, tokenizer)
    else:
        manifest = None
        manifest_sha = ""
        split_version = ROUND16_E12_SPLIT_VERSION
        split_seed = ROUND16_E12_SPLIT_SEED
        eval_sha = ""
        eval_examples = None
    base_train, n_orig, n_aug = r14.build_train_examples(
        raw_splits, tokenizer, raw_aug)
    train_examples = [dict(ex) for ex in base_train]
    outcome_topk_meta = None
    if args.teacher_outcome_topk:
        teacher_data = attach_outcome_topk(
            train_examples, args.teacher_outcome_topk,
            expected_k=config["outcome_topk"],
            expected_temperature=config["outcome_temperature"],
            expected_split_version=fb.SPLIT_VERSION,
            expected_split_seed=fb.SPLIT_SEED,
            expected_seed=int(args.seed))
        outcome_topk_meta = outcome_topk_meta_from_data(teacher_data)
    load_seconds = round(time.time() - load_started, 1)

    with round16_r1_hooks():
        model, params, trainable, elapsed, last_parts, train_log = (
            fb.train_model(
                args.model, args.seed, config, train_examples, tokenizer,
                device, log_every=int(args.log_every)))
    steps_completed = int(config["steps"])
    if train_log:
        last_logged_step = int(train_log[-1].get("step", -1))
        if int(args.log_every) > 0 and \
                last_logged_step != int(config["steps"]):
            raise RuntimeError(
                f"training stopped early: last logged step {last_logged_step} "
                f"!= configured steps {int(config['steps'])}")
        steps_completed = last_logged_step
    saved_model_sha = ""
    if args.save_model:
        save_round16_checkpoint(model, args.model, args.seed, config,
                                args.save_model)
        saved_model_sha = fb.sha256_bytes(
            Path(args.save_model).read_bytes())
    if args.save_outcome_topk:
        save_outcome_topk(
            model, base_train, tokenizer, device, args.save_outcome_topk,
            topk=config["outcome_topk"],
            temperature=config["outcome_temperature"],
            split_version=fb.SPLIT_VERSION, split_seed=fb.SPLIT_SEED,
            seed=int(args.seed),
            teacher_checkpoint_sha256=saved_model_sha,
            model_name=args.model)
    if args.save_outcome_topk:
        outcome_topk_meta = load_outcome_topk_meta(
            args.save_outcome_topk,
            expected_k=config["outcome_topk"],
            expected_temperature=config["outcome_temperature"],
            expected_split_version=fb.SPLIT_VERSION,
            expected_split_seed=fb.SPLIT_SEED,
            expected_seed=int(args.seed))
    if eval_examples is not None:
        report = fb.evaluate_examples(
            model, args.model, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
    else:
        report = {"families": {}}
    out = {
        "round": ROUND16_ROUND,
        "scheme": ROUND16_SCHEME,
        "model": args.model,
        "seed": args.seed,
        **config,
        "diagnostic": (eval_examples is None),
        "frozen_eval": (eval_examples is not None),
        "eval_split": "eval" if eval_examples is not None else "",
        "split_version": split_version,
        "split_seed": split_seed,
        "eval_sha256": eval_sha,
        "eval_canonical_sha256": eval_sha,
        "eval_manifest": (
            r16eval.E12_MANIFEST_REL if eval_examples is not None else ""),
        "eval_manifest_sha256": manifest_sha,
        "input_shas": source_shas,
        "tokenizer_sha256": source_shas["tokenizer"],
        "params": params,
        "trainable": trainable,
        "param_breakdown": fb.param_breakdown(model),
        "device": str(device),
        "load_seconds": load_seconds,
        "seconds": elapsed,
        "steps_configured": int(config["steps"]),
        "steps_completed": int(steps_completed),
        "outcome_topk_meta": outcome_topk_meta,
        "saved_outcome_topk_sha256": (
            fb.sha256_bytes(Path(args.save_outcome_topk).read_bytes())
            if args.save_outcome_topk else ""),
        "teacher_outcome_topk_sha256": (
            fb.sha256_bytes(Path(args.teacher_outcome_topk).read_bytes())
            if args.teacher_outcome_topk else ""),
        "saved_model_sha256": saved_model_sha,
        "train_log": train_log,
        "last_loss_parts": last_parts,
        "augmentation": {
            "version": AUG_VERSION,
            "manifest_sha256": aug_file_sha,
            "canonical_sha256": aug_manifest["canonical_sha256"],
            "rows_sha256": aug_manifest["rows_sha256"],
            "original_train_rows": n_orig,
            "augmented_rows": n_aug,
            "total_train_rows": n_orig + n_aug,
            "arith_rows": sum(1 for ex in base_train
                              if ex["skill"] == "arith"),
            "date_rows": sum(1 for ex in base_train
                             if ex["skill"] == "date"),
            "arith_std_rows": ARITH_STD_PER_TEMPLATE * len(ARITH_TEMPLATES),
            "arith_ext_rows": ARITH_EXT_PER_TEMPLATE * len(ARITH_TEMPLATES),
            "date_template_rows": dict(DATE_TEMPLATE_QUOTAS),
        },
        **report,
    }
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(
            (json.dumps(out, indent=2, ensure_ascii=False) + "\n").encode(
                "utf-8"))
    print(json.dumps({
        "model": args.model, "seed": args.seed, "params": params,
        "seconds": elapsed,
        "exact": {f: report["families"][f]["exact_rate"]
                  for f in fb.FAMILIES} if report["families"] else {},
        "jepa_target": config["jepa_target"],
        "outcome_topk": config["outcome_topk"],
        "outcome_temperature": config["outcome_temperature"],
        "jepa_weight": config["jepa_weight"],
        "sigreg_weight": config["sigreg_weight"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
