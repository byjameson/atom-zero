"""Applied Round15 redesign: Outcome-Latent Rollout JEPA (OLR-JEPA).

This is the *proposal / core implementation* for Round15, following Round14
conventions.  It is NOT frozen and no Round15/E11 scoring claim is made here.

Diagnosed failure of Round14 (see docs/JEPA_POSTMORTEM_AND_REDESIGN.md):
the applied "JEPA" loss was a same-step hidden-state MSE from a frozen dense
teacher through a joint 2-layer predictor.  It was not predictive, allocated
half of the arithmetic loss mass to the final step that is redundant with the
final CE, and let the learned predictor absorb student/teacher coordinate
differences.  The result was a real but small (~+.08) arithmetic margin,
dominated by removing near-tie last-digit errors, with seed sd ~.095.

Round15 replaces what is predicted and how latent steps are connected:

1. Outcome-latent target (stop-grad, frozen dense teacher):
   for every valid step t, the dense teacher produces its decoder query state
   after ingesting BOS at step t,

       u_t^T = dec_ln^T(h_t^T + dec_cell^T([h_t^T, tok^T(BOS)]))

   which is exactly the 128-d latent that emits the teacher's step-result
   token logits under tied readout.  It summarises the step outcome
   (intermediate product on arithmetic step 0, final result on the last step,
   date answer on the single date step) instead of the context-laden hidden
   state h_t^T.  u_t^T is produced by the frozen rolece_dense teacher of the
   same seed and is stop-gradient (detached, offline saved).

2. Same-step outcome alignment for all valid steps:
       L_same = mean_{valid (i,t)} mean_dim MSE(
                    P(h_{i,t} + e[role_final? 1 : 0]), sg(u_{i,t}^T) )
   P is the validated 2-layer non-residual predictor MLP (65,920 params).

3. Cross-step latent rollout (future outcome prediction):
   for every ordered pair of valid steps t < j in a row, roll the student's
   latent at step t forward through a separate 2-layer non-residual rollout
   MLP R without consuming any future step tokens:
       z_t^{(0)} = h_{i,t}
       z_t^{(d)} = R(z_t^{(d-1)} + e[2 + min(d - 1, K - 1)])
       L_roll = mean_{(i,t<j)} mean_dim MSE(z_t^{(j-t)}, sg(u_{i,j}^T))
   For 2-step arithmetic this adds the pair (0 -> 1): h_0 must predict the
   teacher's final outcome latent before seeing step 1.  For 1-step date rows
   there is no pair, so L_roll = 0 and only the outcome-latent same-step term
   applies (preserving the single-step regularization that made date strong).

4. Total objective:
       jepa_15 = L_same + 1.0 * L_roll
       loss = CE_final + 2.0 * jepa_15 + 0.1 * SIGReg(h_valid)
   Non-final arithmetic step 0 naturally receives two terms (its own outcome
   plus its future rollout) while the final step receives one; there is no
   tunable auxiliary non-final coefficient.  Controls receive no latent loss.

New parameters: rollout predictor R (65,920) and role embedding table
(2 + K) x dim with K = 4 (768 params); total rolejepa_final = 1,858,560.
Fresh proposed seeds 35-39; proposed fresh E11 split seed 20261234 (E11
manifest/generator/aggregate are future work; this module provides the core
training/CLI hooks and objective tests).

Research-only, default-off; no product exposure and no product claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import jepa_applied_round1_skill_fallback as fb  # noqa: E802
import jepa_applied_round14_eval as r14eval  # noqa: E802
import jepa_applied_round14_skill_fallback as r14  # noqa: E802

ROUND15_ROUND = 15
ROUND15_STEPS = 32000
ROUND15_DIM = 128
ROUND15_JEPA_TARGET = "outcome_rollout"
ROUND15_JEPA_WEIGHT = 2.0
ROUND15_SIGREG_WEIGHT = 0.1
ROUND15_ROLLOUT_WEIGHT = 1.0
ROUND15_MAX_ROLLOUT_HORIZON = 4
ROUND15_JEPA_PREDICTOR_LAYERS = 2
ROUND15_JEPA_PREDICTOR_RESIDUAL = False
ROUND15_PREDICTOR_PARAMS = 65920
ROUND15_ROLLOUT_PARAMS = 65920
ROUND15_ROLE_EMBED_PARAMS = (2 + ROUND15_MAX_ROLLOUT_HORIZON) * ROUND15_DIM
ROUND15_PARAMS = 1725952 + ROUND15_PREDICTOR_PARAMS + \
    ROUND15_ROLLOUT_PARAMS + ROUND15_ROLE_EMBED_PARAMS  # 1,858,560
ROUND15_SEEDS = (35, 36, 37, 38, 39)
ROUND15_MODELS = tuple(fb.MODELS)
ROUND15_E11_SPLIT_VERSION = "skills_v24_applied_round15_eval_v1"
ROUND15_E11_SPLIT_SEED = 20261234

JEPA_TARGET_CHOICES = (ROUND15_JEPA_TARGET,)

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
# Outcome-latent targets (frozen dense teacher, stop-grad)
# --------------------------------------------------------------------------

def step_outcome_latents(model, h_seq: torch.Tensor) -> torch.Tensor:
    """Map hidden states (B, S, D) to the decoder query states after BOS.

    Mirrors the first decoded position of ``SkillLatentExecutor.decode_logits``:
    the returned state is the 128-d latent that produces the first result-token
    logits of each step under the tied readout.  No gradients are disabled here
    by itself; callers must use ``torch.no_grad()`` / detach for targets.
    """
    if h_seq.dim() != 3:
        raise ValueError("h_seq must be (B, S, D)")
    batch, steps, dim = h_seq.shape
    if dim != int(model.dim):
        raise ValueError(
            f"h_seq dim {dim} != model dim {model.dim}")
    flat = h_seq.reshape(batch * steps, dim)
    bos = torch.full(
        (batch * steps,), int(fb.BOS_ID), dtype=torch.long,
        device=h_seq.device)
    emb = model.encoder.tok(bos)
    state = model.dec_ln(
        flat + model.dec_cell(torch.cat([flat, emb], dim=-1)))
    return state.reshape(batch, steps, dim)


def save_outcome_latents(model, train_examples, tokenizer, device, out_path,
                         split_version: str = fb.SPLIT_VERSION,
                         split_seed: int = fb.SPLIT_SEED) -> str:
    """Compute and save per-step dense-teacher outcome latents (CPU file).

    Saved as ``{"round": 15, "model": "rolece_dense", "outcome_latents":
    {example_id: tensor[S, D]}}``.  Padded steps are not stored (only valid
    ``step_masked_ids`` steps).
    """
    model.eval()
    by_id = {}
    batch_size = 128
    with torch.no_grad():
        for start in range(0, len(train_examples), batch_size):
            chunk = train_examples[start:start + batch_size]
            batch = _R1_COLLATE_EXECUTOR(chunk, device=device)
            hs = model.rollout(
                batch["prompt_ids"], batch["prompt_mask"],
                batch["step_ids"], batch["step_mask"])
            outcome = step_outcome_latents(model, hs)
            for row, ex in enumerate(chunk):
                steps = len(ex["step_masked_ids"])
                by_id[ex["id"]] = outcome[row, :steps].detach().cpu()
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "round": ROUND15_ROUND,
        "model": "rolece_dense",
        "split_version": split_version,
        "split_seed": int(split_seed),
        "outcome_latents": by_id,
    }, str(path))
    return str(out_path)


def attach_outcome_latents(examples, path) -> None:
    """Attach saved per-step outcome latents to train examples by id."""
    data = torch.load(str(path), map_location="cpu", weights_only=False)
    by_id = data.get("outcome_latents") if isinstance(data, dict) else {}
    if not isinstance(by_id, dict) or not by_id:
        raise SystemExit(f"outcome latents missing/empty in {path}")
    missing = []
    for ex in examples:
        latent = by_id.get(ex["id"])
        if latent is None:
            missing.append(ex["id"])
        else:
            ex["outcome_latent"] = latent
    if missing:
        raise SystemExit(
            "outcome latents missing "
            f"{len(missing)} examples e.g. {missing[:3]}")


def round15_collate_executor(examples: list[dict], device=None) -> dict:
    """Round1 collate + padded `outcome_latents` (zeros when absent)."""
    batch = _R1_COLLATE_EXECUTOR(examples, device=device)
    has_outcome = all("outcome_latent" in ex for ex in examples)
    steps = max(len(ex["step_masked_ids"]) for ex in examples)
    if has_outcome:
        dim = int(examples[0]["outcome_latent"].shape[-1])
        outcome = torch.zeros(
            len(examples), steps, dim, dtype=torch.float32)
        for row, ex in enumerate(examples):
            latent = ex["outcome_latent"]
            if int(latent.shape[-1]) != dim:
                raise ValueError("outcome_latent dim mismatch within batch")
            n = min(int(latent.shape[0]), len(ex["step_masked_ids"]), steps)
            outcome[row, :n] = latent[:n].float()
    else:
        outcome = torch.zeros(len(examples), steps, 1, dtype=torch.float32)
    batch["outcome_latents"] = (
        outcome.to(device) if device is not None else outcome)
    return batch


# --------------------------------------------------------------------------
# Model / loss hooks (do not edit frozen Round1 or Round14 files)
# --------------------------------------------------------------------------

def round15_build_model(model_name: str, config: dict):
    """Build via frozen Round1; add rollout predictor + role embeddings."""
    if bool(config.get("jepa_predictor_residual", False)):
        raise ValueError(
            "Round15 OLR-JEPA uses non-residual 2-layer predictors; "
            "jepa_predictor_residual must be absent/false")
    target = str(config.get("jepa_target", "state"))
    if model_name == "rolejepa_final" and target != ROUND15_JEPA_TARGET:
        raise ValueError(
            f"Round15 rolejepa_final requires "
            f"jepa_target={ROUND15_JEPA_TARGET!r}, got {target!r}")
    if model_name == "rolejepa_final":
        # Build the Round1 teacher-mode model to obtain the frozen-layout
        # 2-layer predictor, then switch the declared target mode and attach
        # the new rollout predictor and role-embedding table.
        base_config = dict(config)
        base_config["jepa_target"] = "teacher"
        model = _R1_BUILD_MODEL(model_name, base_config)
        dim = int(config["dim"])
        hidden = int(config["hidden"])
        model.jepa_rollout = nn.Sequential(
            nn.Linear(dim, hidden),
            nn.GELU(),
            nn.Linear(hidden, dim),
        )
        model.jepa_role_embed = nn.Embedding(
            2 + ROUND15_MAX_ROLLOUT_HORIZON, dim)
        with torch.no_grad():
            model.jepa_role_embed.weight.zero_()
        model.jepa_target_mode = ROUND15_JEPA_TARGET
        if not hasattr(model, "jepa_predictor"):
            raise RuntimeError("outcome rollout target requires jepa_predictor")
        pred_params = sum(
            p.numel() for p in model.jepa_predictor.parameters())
        if pred_params != ROUND15_PREDICTOR_PARAMS:
            raise RuntimeError(
                f"round15 predictor params {pred_params} != "
                f"{ROUND15_PREDICTOR_PARAMS}")
        rollout_params = sum(
            p.numel() for p in model.jepa_rollout.parameters())
        if rollout_params != ROUND15_ROLLOUT_PARAMS:
            raise RuntimeError(
                f"round15 rollout params {rollout_params} != "
                f"{ROUND15_ROLLOUT_PARAMS}")
        role_params = sum(
            p.numel() for p in model.jepa_role_embed.parameters())
        if role_params != ROUND15_ROLE_EMBED_PARAMS:
            raise RuntimeError(
                f"round15 role embed params {role_params} != "
                f"{ROUND15_ROLE_EMBED_PARAMS}")
        total_params = sum(p.numel() for p in model.parameters())
        if total_params != ROUND15_PARAMS:
            raise RuntimeError(
                f"round15 total params {total_params} != {ROUND15_PARAMS}")
        return model
    return _R1_BUILD_MODEL(model_name, config)


def _rollout_outcome_loss(model, h_seq: torch.Tensor,
                          target_all: torch.Tensor,
                          valid_steps: torch.Tensor) -> torch.Tensor:
    """Cross-step rollout loss over all ordered valid pairs t < j.

    For each source step t and future step j, z starts from the student's
    ``h_seq[:, t]`` and is updated by the rollout MLP ``R`` (with role
    embedding 2 + min(horizon - 1, K - 1)) for each future step.  Masked
    (padded) steps contribute nothing.  Returns a scalar equal to the mean
    squared error per dim over all active (row, t<j) pairs, or zero when no
    pair exists (e.g. a date-only batch).
    """
    batch, steps, dim = h_seq.shape
    total = h_seq.new_zeros(())
    count = 0
    role_table = model.jepa_role_embed
    max_horizon = ROUND15_MAX_ROLLOUT_HORIZON
    for t in range(steps - 1):
        src_valid = valid_steps[:, t]
        if not bool(src_valid.any()):
            continue
        z = h_seq[:, t]
        for j in range(t + 1, steps):
            active = src_valid & valid_steps[:, j]
            if not bool(active.any()):
                break
            horizon = j - t
            role = 2 + min(horizon - 1, max_horizon - 1)
            role_ids = torch.full(
                (batch,), role, dtype=torch.long, device=h_seq.device)
            z = model.jepa_rollout(z + role_table(role_ids))
            diff = z[active] - target_all[active, j].detach()
            total = total + (diff ** 2).sum()
            count += int(active.sum().item()) * dim
    if count == 0:
        return h_seq.new_zeros(())
    return total / float(count)


def round15_compute_loss(model, batch: dict, device: torch.device,
                         use_latent: bool, dense_ce: bool = False,
                         sigreg_weight: float = fb.DEFAULT_SIGREG_WEIGHT,
                         jepa_weight: float = fb.DEFAULT_JEPA_WEIGHT
                         ) -> tuple[torch.Tensor, dict]:
    """Round15 OLR-JEPA loss: CE + same-step outcome + cross-step rollout.

    For valid steps ``t < lengths[i]`` with student states ``h_{i,t}`` and
    stop-grad teacher outcome latents ``u^T_{i,t}``:

        L_same = mean_{valid (i,t)} mean_dim MSE(
                     jepa_predictor(h_{i,t} + e[1 if final else 0]),
                     u^T_{i,t})
        L_roll = mean_{valid (i,t<j)} mean_dim MSE(
                     R^{(j-t)}(h_{i,t}), u^T_{i,j})
        L_jepa = L_same + 1.0 * L_roll

    with role embeddings e[0]=same-step non-final, e[1]=same-step final,
    e[2+min(d-1, K-1)]=rollout horizon d, K=4.  Date (1 valid step) batches
    have no ordered pairs, so L_roll = 0.  Controls (use_latent=False) train
    with final-answer CE (or dense CE for rolece_dense) exactly as in Round14.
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
        if mode != ROUND15_JEPA_TARGET:
            raise RuntimeError(
                f"Round15 rolejepa_final requires "
                f"jepa_target_mode={ROUND15_JEPA_TARGET!r}, got {mode!r}")
        if "outcome_latents" not in batch:
            raise RuntimeError("outcome_latents missing from batch")
        target_all = batch["outcome_latents"].to(device)
        if target_all.shape[-1] != int(model.dim):
            raise RuntimeError(
                "outcome latents missing or wrong dim for outcome target")
        if target_all.shape[:2] != h_seq.shape[:2]:
            raise RuntimeError(
                "outcome latents step shape does not match rollout")
        target_all = target_all.detach()
        h_valid = h_seq[valid_steps]
        target_valid = target_all[valid_steps]
        positions = torch.arange(steps, device=device).unsqueeze(0)
        final_mask_2d = valid_steps & (
            positions == (lengths - 1).unsqueeze(1))
        role_ids = torch.where(
            final_mask_2d[valid_steps],
            torch.ones(h_valid.shape[0], dtype=torch.long, device=device),
            torch.zeros(h_valid.shape[0], dtype=torch.long, device=device))
        pred_same = model.jepa_predictor(
            h_valid + model.jepa_role_embed(role_ids))
        l_same = F.mse_loss(pred_same, target_valid)
        l_roll = _rollout_outcome_loss(
            model, h_seq, target_all, valid_steps)
        jepa = l_same + float(ROUND15_ROLLOUT_WEIGHT) * l_roll
        sig = fb.sigreg(h_valid)
        total = ce + float(jepa_weight) * jepa + float(sigreg_weight) * sig
        parts["jepa"] = float(jepa.detach())
        parts["jepa_same"] = float(l_same.detach())
        parts["jepa_rollout"] = float(l_roll.detach())
        parts["sigreg"] = float(sig.detach())
    return total, parts


@contextmanager
def round15_r1_hooks():
    """Monkeypatch Round1 build/loss/collate during train_model only."""
    orig_build = fb.build_model
    orig_loss = fb.compute_loss
    orig_collate = fb.collate_executor
    fb.build_model = round15_build_model
    fb.compute_loss = round15_compute_loss
    fb.collate_executor = round15_collate_executor
    try:
        yield
    finally:
        fb.build_model = orig_build
        fb.compute_loss = orig_loss
        fb.collate_executor = orig_collate


def config_from_args(args) -> dict:
    config = fb.default_config(args)
    if int(getattr(args, "seed", 0)) not in ROUND15_SEEDS:
        raise SystemExit(
            f"round15 training seed must be one of {ROUND15_SEEDS}, "
            f"got {args.seed!r}")
    if str(getattr(args, "model", "")) not in ROUND15_MODELS:
        raise SystemExit(
            f"round15 model must be one of {ROUND15_MODELS}, "
            f"got {args.model!r}")
    if bool(getattr(args, "jepa_predictor_residual", False)) or bool(
            config.get("jepa_predictor_residual", False)):
        raise SystemExit(
            "round15 uses non-residual 2-layer predictors; residual flags "
            "must be absent/false")
    weight = float(getattr(args, "jepa_weight", ROUND15_JEPA_WEIGHT))
    if weight != ROUND15_JEPA_WEIGHT:
        raise SystemExit(
            f"round15 jepa_weight must be {ROUND15_JEPA_WEIGHT!r}, "
            f"got {weight!r}")
    config["jepa_weight"] = ROUND15_JEPA_WEIGHT
    if int(args.steps) > 0:
        config["steps"] = int(args.steps)
    target = str(getattr(args, "jepa_target", ROUND15_JEPA_TARGET))
    if target != ROUND15_JEPA_TARGET:
        raise SystemExit(
            f"round15 jepa_target must be {ROUND15_JEPA_TARGET!r}, "
            f"got {target!r}")
    config["jepa_target"] = target
    rollout_weight = float(getattr(
        args, "jepa_rollout_weight", ROUND15_ROLLOUT_WEIGHT))
    if rollout_weight != ROUND15_ROLLOUT_WEIGHT:
        raise SystemExit(
            f"round15 jepa_rollout_weight must be "
            f"{ROUND15_ROLLOUT_WEIGHT!r}, got {rollout_weight!r}")
    config["jepa_rollout_weight"] = rollout_weight
    sigreg_weight = float(getattr(
        args, "sigreg_weight", ROUND15_SIGREG_WEIGHT))
    if sigreg_weight != ROUND15_SIGREG_WEIGHT:
        raise SystemExit(
            f"round15 sigreg_weight must be {ROUND15_SIGREG_WEIGHT!r}, "
            f"got {sigreg_weight!r}")
    config["sigreg_weight"] = sigreg_weight
    return config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=fb.MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=ROUND15_STEPS)
    parser.add_argument("--batch", type=int, default=fb.DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=ROUND15_DIM)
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
                        default=ROUND15_SIGREG_WEIGHT)
    parser.add_argument("--jepa-weight", type=float,
                        default=ROUND15_JEPA_WEIGHT)
    parser.add_argument("--jepa-rollout-weight", type=float,
                        default=ROUND15_ROLLOUT_WEIGHT)
    parser.add_argument("--jepa-predictor-residual",
                        dest="jepa_predictor_residual",
                        action="store_true", default=False)
    parser.add_argument("--jepa-target", choices=JEPA_TARGET_CHOICES,
                        default=ROUND15_JEPA_TARGET)
    parser.add_argument("--teacher-latents", default="")
    parser.add_argument("--teacher-outcome-latents", default="")
    parser.add_argument("--save-train-latents", default="")
    parser.add_argument("--save-outcome-latents", default="")
    parser.add_argument("--save-model", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false", default=fb.DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=fb.DEFAULT_LOG_EVERY)
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--eval-manifest", default="")
    parser.add_argument("--aug-manifest", default=str(AUG_MANIFEST_PATH))
    parser.add_argument("--aug-arith", type=int, default=DEFAULT_AUG_ARITH)
    parser.add_argument("--aug-date", type=int, default=DEFAULT_AUG_DATE)
    parser.add_argument("--freeze-aug", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    return parser


def _load_optional_eval_examples(args, tokenizer):
    """Load prepared E11 examples from a manifest rows dict (proposal path).

    Round15's E11 generator/verifier is not frozen yet; this generic loader
    prepares rows with the frozen Round1 parser and verifies the manifest's own
    canonical SHA if present.  Full SHA/leakage pinning belongs to the future
    Round15 eval module/prereg freeze.
    """
    manifest_path = Path(args.eval_manifest)
    raw_manifest = manifest_path.read_bytes()
    manifest_sha = fb.sha256_bytes(raw_manifest.replace(b"\r\n", b"\n"))
    manifest = json.loads(raw_manifest.decode("utf-8"))
    rows_by_family = manifest.get("rows")
    if not isinstance(rows_by_family, dict):
        raise SystemExit("eval manifest missing rows dict")
    examples_by_family = r14eval.prepare_e10_examples(
        rows_by_family, tokenizer)
    split_version = str(manifest.get(
        "split_version", ROUND15_E11_SPLIT_VERSION))
    split_seed = int(manifest.get("split_seed", ROUND15_E11_SPLIT_SEED))
    eval_sha = r14eval.canonical_eval_sha(
        examples_by_family, split_version=split_version, seed=split_seed)
    declared = manifest.get("canonical_eval_sha256")
    if declared is not None and declared != eval_sha:
        raise SystemExit(
            f"eval canonical sha mismatch: {eval_sha} != {declared}")
    eval_examples = []
    for family in fb.FAMILIES:
        eval_examples.extend(examples_by_family[family])
    return (manifest, manifest_sha, split_version, split_seed, eval_sha,
            eval_examples)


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
    if args.model == "rolejepa_final":
        if not args.teacher_outcome_latents:
            raise SystemExit(
                "--teacher-outcome-latents is required for rolejepa_final "
                "outcome rollout target")
    if args.eval_manifest:
        (manifest, manifest_sha, split_version, split_seed, eval_sha,
         eval_examples) = _load_optional_eval_examples(args, tokenizer)
    else:
        manifest = None
        manifest_sha = ""
        split_version = ROUND15_E11_SPLIT_VERSION
        split_seed = ROUND15_E11_SPLIT_SEED
        eval_sha = ""
        eval_examples = None
    base_train, n_orig, n_aug = r14.build_train_examples(
        raw_splits, tokenizer, raw_aug)
    train_examples = [dict(ex) for ex in base_train]
    if args.teacher_latents:
        fb.attach_teacher_latents(train_examples, args.teacher_latents)
    if args.teacher_outcome_latents:
        attach_outcome_latents(train_examples, args.teacher_outcome_latents)
    load_seconds = round(time.time() - load_started, 1)

    with round15_r1_hooks():
        model, params, trainable, elapsed, last_parts, train_log = (
            fb.train_model(
                args.model, args.seed, config, train_examples, tokenizer,
                device, log_every=int(args.log_every)))
    if args.save_train_latents:
        fb.save_train_latents(model, base_train, tokenizer, device,
                              args.save_train_latents)
    if args.save_outcome_latents:
        save_outcome_latents(
            model, base_train, tokenizer, device, args.save_outcome_latents,
            split_version=split_version, split_seed=split_seed)
    if args.save_model:
        fb.save_model_checkpoint(model, args.model, args.seed, config,
                                 args.save_model)
    if eval_examples is not None:
        report = fb.evaluate_examples(
            model, args.model, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
    else:
        report = {"families": {}}
    out = {
        "round": ROUND15_ROUND,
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
        "eval_manifest": args.eval_manifest,
        "eval_manifest_sha256": manifest_sha,
        "input_shas": source_shas,
        "tokenizer_sha256": source_shas["tokenizer"],
        "params": params,
        "trainable": trainable,
        "param_breakdown": fb.param_breakdown(model),
        "device": str(device),
        "load_seconds": load_seconds,
        "seconds": elapsed,
        "saved_train_latents_sha256": (
            fb.sha256_bytes(Path(args.save_train_latents).read_bytes())
            if args.save_train_latents else ""),
        "teacher_latents_sha256": (
            fb.sha256_bytes(Path(args.teacher_latents).read_bytes())
            if args.teacher_latents else ""),
        "saved_outcome_latents_sha256": (
            fb.sha256_bytes(Path(args.save_outcome_latents).read_bytes())
            if args.save_outcome_latents else ""),
        "teacher_outcome_latents_sha256": (
            fb.sha256_bytes(Path(args.teacher_outcome_latents).read_bytes())
            if args.teacher_outcome_latents else ""),
        "saved_model_sha256": (
            fb.sha256_bytes(Path(args.save_model).read_bytes())
            if args.save_model else ""),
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
        "jepa_rollout_weight": config["jepa_rollout_weight"],
        "jepa_weight": config["jepa_weight"],
        "sigreg_weight": config["sigreg_weight"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
