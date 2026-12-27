"""Applied Round17: EMA solution-view JEPA (privileged gold-view target trunk).

Frozen research protocol (local-only, default-off; no product/capability claim).
All arms share the frozen Round14/R16 1.7M-parameter SkillLatentExecutor recipe
(steps=32000, batch=64, dim=128, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, lr=2e-3, warmup=100, min_lr_ratio=.05,
weight_decay=.01, grad_clip=1.0, tied embeddings, 50% date batches, frozen
Round5 train-only augmentation, fresh seeds 50-59, fresh E13 eval split).

Seven frozen arms:
  ce_final          final-answer CE only (R14 ``rolece_final`` recipe).
  ce_dense          dense per-step CE (R14 ``rolece_dense`` recipe).
  sigreg_only       CE_final + 0.1 * SIGReg(h_V); no predictor/target.
  margin_aux        CE_final + 0.2 * mean ReLU(1.0 - gold_margin) over final
                    answer tokens; no predictor/target; no SIGReg.
  ema_single        EMA target trunk on the masked context view; CE_final +
                    2.0 * L_align + 0.1 * (SIGReg(h_V) + SIGReg(p_V)).
  ema_multi         PRIMARY: EMA target trunk on the gold solution view
                    (prompt + step_gold_ids, step-causal); same objective.
  ema_multi_shuffled same as ema_multi but each row's target solution view is
                    replaced by a different same-family/same-length row's view
                    via a fresh per-step derangement (local RNG, never touching
                    the data-order RNG).

For EMA arms the target trunk T_xi = (encoder, cell, ln) is a frozen deepcopy
of the online trunk (1,561,216 params, requires_grad=False, eval mode, target
forward under torch.no_grad()) updated after every optimizer.step() with
decay 0.996: theta_t <- 0.996 * theta_t + 0.004 * theta_online.  The 2-layer
non-residual predictor P_phi (128->256 GELU->128 = 65,920 params) is trainable.
Trainable total rolejepa_final = 1,791,872 (1,725,952 shared + 65,920
predictor); frozen target trunk 1,561,216 is excluded from the AdamW
optimizer.  ``params``/``trainable`` in run JSON are the trainable total
(1,791,872 for EMA arms; 1,725,952 for ce_final/ce_dense/sigreg_only/
margin_aux), following R14/R16 convention; ``frozen_target_params`` and
``total_state_params`` record the full EMA state.

Loss for EMA arms: L = CE_final + 2.0 * L_align + 0.1 * (SIGReg(h_V) +
SIGReg(p_V)), with L_align = mean over valid steps of (1/128) * ||P(h_online)
- stopgrad(z_target)||^2 and h_V = online hidden states at valid steps, p_V =
P(h_V).  Gold target tokens enter only the frozen target trunk; the online
rollout/CE path reads only masked step inputs (plus the standard teacher-
forced final-result prefix in decode_logits, unchanged from R14).

This file wraps frozen Round1/Round14 helpers and never edits them.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import re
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
import jepa_applied_round14_skill_fallback as r14  # noqa: E802
import jepa_applied_round17_eval as r17eval  # noqa: E802

AUG_VERSION = "skills_v24_train_aug_round3_v1"
ROUND17_ROUND = 17
ROUND17_SCHEME = "jepa_applied_round17_ema_solution"
ROUND17_STEPS = 32000
ROUND17_DIM = 128

ROUND17_JEPA_TARGET = "ema_solution"
ROUND17_JEPA_WEIGHT = 2.0
ROUND17_SIGREG_WEIGHT = 0.1
ROUND17_MARGIN_AUX_WEIGHT = 0.2
ROUND17_MARGIN_AUX_TARGET = 1.0
ROUND17_TARGET_EMA_DECAY = 0.996
ROUND17_JEPA_PREDICTOR_LAYERS = 2
ROUND17_JEPA_PREDICTOR_RESIDUAL = False

ROUND17_SHARED_PARAMS = 1725952
ROUND17_PREDICTOR_PARAMS = 65920
ROUND17_TRUNK_PARAMS = 1561216
ROUND17_PARAMS = ROUND17_SHARED_PARAMS + ROUND17_PREDICTOR_PARAMS  # 1791872
ROUND17_CONTROL_PARAMS = ROUND17_SHARED_PARAMS                    # 1725952
ROUND17_EMA_STATE_PARAMS = ROUND17_PARAMS + ROUND17_TRUNK_PARAMS  # 3353088

ROUND17_SEEDS = (50, 51, 52, 53, 54, 55, 56, 57, 58, 59)
ROUND17_ARMS = (
    "ce_final",
    "ce_dense",
    "sigreg_only",
    "margin_aux",
    "ema_single",
    "ema_multi",
    "ema_multi_shuffled",
)
ROUND17_PRIMARY_ARM = "ema_multi"
ROUND17_EMA_ARMS = ("ema_single", "ema_multi", "ema_multi_shuffled")
ROUND17_PREDICTOR_ARMS = ROUND17_EMA_ARMS
ROUND17_TARGET_ARMS = ROUND17_EMA_ARMS
ROUND17_ARM_MODEL = {
    "ce_final": "rolece_final",
    "ce_dense": "rolece_dense",
    "sigreg_only": "rolejepa_final",
    "margin_aux": "rolejepa_final",
    "ema_single": "rolejepa_final",
    "ema_multi": "rolejepa_final",
    "ema_multi_shuffled": "rolejepa_final",
}
ROUND17_ARM_TRAINABLE_PARAMS = {
    arm: (ROUND17_PARAMS if arm in ROUND17_EMA_ARMS
          else ROUND17_CONTROL_PARAMS)
    for arm in ROUND17_ARMS
}
ROUND17_ARM_FROZEN_TARGET_PARAMS = {
    arm: (ROUND17_TRUNK_PARAMS if arm in ROUND17_EMA_ARMS else 0)
    for arm in ROUND17_ARMS
}
ROUND17_E13_SPLIT_VERSION = r17eval.E13_SPLIT_VERSION
ROUND17_E13_SPLIT_SEED = r17eval.E13_SEED

AUG_MANIFEST_PATH = HERE / "jepa_applied_round5_aug_manifest.json"
EXPECTED_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
DEFAULT_AUG_ARITH = r14.DEFAULT_AUG_ARITH
DEFAULT_AUG_DATE = r14.DEFAULT_AUG_DATE
ARITH_TEMPLATES = r14.ARITH_TEMPLATES
DATE_TEMPLATES = r14.DATE_TEMPLATES
ARITH_STD_PER_TEMPLATE = r14.ARITH_STD_PER_TEMPLATE
ARITH_EXT_PER_TEMPLATE = r14.ARITH_EXT_PER_TEMPLATE
DATE_TEMPLATE_QUOTAS = r14.DATE_TEMPLATE_QUOTAS

# Probe / calibration frozen constants.
PROBE_FOLDS = 5
PROBE_RIDGE_LAMBDA = 1.0
PROBE_INFORMATIVE_THRESHOLD = 0.50
PROBE_NEAR_CHANCE_FLOOR = 0.20
PROBE_NEAR_CHANCE_MARGIN = 0.05
ECE_BINS = 10
MARGIN_NEAR_TIE_NATS = 0.5

_R1_COMPUTE_LOSS = fb.compute_loss
_R1_COLLATE_EXECUTOR = fb.collate_executor


def _canonical_sha(payload) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------
# Target trunk (frozen EMA copy of online encoder + cell + ln)
# --------------------------------------------------------------------------

class EmaTargetTrunk(nn.Module):
    """Frozen EMA target trunk: encoder + cell + ln (1,561,216 params).

    Initialized as a deepcopy of the online trunk (no RNG consumed), all
    parameters requires_grad=False, and forwarded in eval mode under no_grad
    by :func:`target_view_states`.  ``target_view_states`` mirrors
    ``SkillLatentExecutor.rollout`` exactly, but runs only the target trunk and
    is step-causal: output step t depends only on the prompt and step inputs
    0..t.
    """

    def __init__(self, online_model: nn.Module):
        super().__init__()
        self.encoder = copy.deepcopy(online_model.encoder)
        self.cell = copy.deepcopy(online_model.cell)
        self.ln = copy.deepcopy(online_model.ln)
        for param in self.parameters():
            param.requires_grad_(False)
        self.eval()

    def forward(self, prompt_ids: torch.Tensor, prompt_mask: torch.Tensor,
                step_ids: torch.Tensor, step_mask: torch.Tensor) -> torch.Tensor:
        if prompt_ids.dim() != 2 or step_ids.dim() != 3:
            raise ValueError("prompt ids (B,T), step ids (B,S,L)")
        batch, steps = step_ids.shape[:2]
        prompt_state = self.encoder.encode_tokens(prompt_ids, prompt_mask)
        flat_ids = step_ids.reshape(batch * steps, step_ids.shape[2])
        flat_mask = step_mask.reshape(batch * steps, step_mask.shape[2])
        step_states = self.encoder.encode_tokens(
            flat_ids, flat_mask).reshape(batch, steps, self.encoder.dim)
        h = prompt_state
        hidden_steps = []
        for t in range(steps):
            u = step_states[:, t]
            h = self.ln(h + self.cell(torch.cat([h, u], dim=-1)))
            hidden_steps.append(h)
        return torch.stack(hidden_steps, dim=1)


def ema_update_target_trunk(target_trunk: EmaTargetTrunk,
                            online_model: nn.Module,
                            decay: float = ROUND17_TARGET_EMA_DECAY) -> None:
    """Exact EMA update of target (encoder, cell, ln) from online modules."""
    if not 0.0 <= float(decay) <= 1.0:
        raise ValueError(f"invalid EMA decay {decay!r}")
    from atomzero.jepa import ema_update
    with torch.no_grad():
        ema_update(target_trunk.encoder, online_model.encoder,
                   decay=float(decay))
        ema_update(target_trunk.cell, online_model.cell, decay=float(decay))
        ema_update(target_trunk.ln, online_model.ln, decay=float(decay))


def _derangement(n: int, rng: random.Random) -> list[int]:
    """Uniform random derangement of range(n) (n>=2) using local rng."""
    if int(n) < 2:
        raise ValueError("derangement requires at least 2 items")
    base = list(range(int(n)))
    for _ in range(10000):
        cand = base[:]
        rng.shuffle(cand)
        if all(cand[i] != i for i in range(int(n))):
            return cand
    # Deterministic derangement fallback for n >= 2.
    return [(i + 1) % int(n) for i in range(int(n))]


def shuffled_target_permutation(lengths, skills, shuffle_seed: int,
                                shuffle_step: int) -> list[int]:
    """Within-(skill,length)-group derangement permutation for a batch.

    Row i's target view is row ``perm[i]``'s target view.  The local RNG is
    seeded from sha256("<seed>|<step>|<skill>|<length>") and never consumes
    the shared data-order RNG.  Every group must contain at least 2 rows and
    the result is verified to have no fixed point.
    """
    if shuffle_seed is None or shuffle_step is None:
        raise RuntimeError(
            "ema_multi_shuffled requires shuffle_seed and shuffle_step")
    if skills is None:
        raise RuntimeError(
            "ema_multi_shuffled requires batch skill ids")
    if torch.is_tensor(lengths):
        lengths = lengths.detach().cpu().tolist()
    if torch.is_tensor(skills):
        skills = skills.detach().cpu().tolist()
    lengths = [int(v) for v in lengths]
    skills = [int(v) for v in skills]
    batch = len(lengths)
    if len(skills) != batch or batch < 2:
        raise ValueError("shuffled permutation requires matching lengths/skills")
    perm = list(range(batch))
    groups: dict[tuple[int, int], list[int]] = {}
    for row, (skill, length) in enumerate(zip(skills, lengths)):
        groups.setdefault((skill, length), []).append(row)
    for (skill, length), idx in sorted(groups.items()):
        if len(idx) < 2:
            raise RuntimeError(
                f"ema_multi_shuffled group (skill={skill}, length={length}) "
                f"has {len(idx)} row(s); need >= 2 for a derangement")
        material = (
            f"{int(shuffle_seed)}|{int(shuffle_step)}|{skill}|{length}"
        ).encode("utf-8")
        seed_int = int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
        rng = random.Random(seed_int)
        order = _derangement(len(idx), rng)
        for pos, row in enumerate(idx):
            perm[row] = idx[order[pos]]
    if any(perm[i] == i for i in range(batch)):
        raise RuntimeError("shuffled target permutation has a fixed point")
    return perm


def target_view_states(model, batch: dict, device: torch.device,
                       shuffle_seed: int | None = None,
                       shuffle_step: int | None = None) -> torch.Tensor:
    """Compute stop-grad target states (B,S,D) for the model's frozen arm.

    Target view definitions:
      ema_single         masked context view (step_ids/step_mask).
      ema_multi          gold solution view (prompt + step_gold_ids).
      ema_multi_shuffled gold solution view of a different same-family row
                         (derangement permutation; prompt + gold steps of the
                         partner row, no fixed points).
    Always runs the frozen target trunk in eval mode under torch.no_grad().
    """
    target = getattr(model, "target_trunk", None)
    if target is None:
        raise RuntimeError("target_trunk missing from model")
    arm = getattr(model, "arm", None)
    prompt_ids = batch["prompt_ids"].to(device)
    prompt_mask = batch["prompt_mask"].to(device)
    if arm == "ema_single":
        ids = batch["step_ids"].to(device)
        mask = batch["step_mask"].to(device)
    elif arm in ("ema_multi", "ema_multi_shuffled"):
        if "gold_ids" not in batch or "gold_mask" not in batch:
            raise RuntimeError("gold_ids/gold_mask missing from batch")
        ids = batch["gold_ids"].to(device)
        mask = batch["gold_mask"].to(device)
        if ids.dim() != 3 or mask.shape != ids.shape:
            raise ValueError("gold_ids/gold_mask must be matching (B,S,L)")
        if arm == "ema_multi_shuffled":
            perm = shuffled_target_permutation(
                batch["lengths"], batch.get("skills"), shuffle_seed,
                shuffle_step)
            perm_t = torch.tensor(perm, dtype=torch.long, device=device)
            prompt_ids = prompt_ids.index_select(0, perm_t)
            prompt_mask = prompt_mask.index_select(0, perm_t)
            ids = ids.index_select(0, perm_t)
            mask = mask.index_select(0, perm_t)
    else:
        raise RuntimeError(f"arm {arm!r} has no target trunk")
    target.eval()
    with torch.no_grad():
        states = target(prompt_ids, prompt_mask, ids, mask)
    if states.shape != (batch["step_ids"].shape[0],
                        batch["step_ids"].shape[1], model.dim):
        raise RuntimeError(
            f"target states shape {tuple(states.shape)} mismatch")
    return states.detach()


# --------------------------------------------------------------------------
# Collation / model build / param breakdown
# --------------------------------------------------------------------------

def round17_collate_executor(examples: list[dict], device=None) -> dict:
    """Round1 collate + skill ids and gold-view presence checks.

    ``skill_ids``: 0 for arith, 1 for date (used by the shuffled derangement
    groups).  Gold step ids/masks are produced by the frozen Round1 collate
    from ``parse_trace`` and are present for every example; the target trunk
    is the only consumer of gold tokens during training.
    """
    if not examples:
        raise ValueError("empty batch")
    batch = _R1_COLLATE_EXECUTOR(examples, device=device)
    for key in ("gold_ids", "gold_mask"):
        if key not in batch:
            raise RuntimeError(f"collate missing {key}")
    for ex in examples:
        if ex.get("skill") not in ("arith", "date"):
            raise ValueError(f"unknown skill {ex.get('skill')!r}")
        if "step_gold_ids" not in ex or len(ex["step_gold_ids"]) != len(
                ex["step_masked_ids"]):
            raise ValueError(
                f"example {ex.get('id')!r} missing step_gold_ids")
    skills = torch.tensor(
        [0 if ex["skill"] == "arith" else 1 for ex in examples],
        dtype=torch.long)
    if device is not None:
        skills = skills.to(device)
    batch["skills"] = skills
    return batch


def round17_build_model(arm: str, config: dict) -> nn.Module:
    """Build a frozen Round17 arm via the frozen Round1 builder."""
    if str(arm) not in ROUND17_ARMS:
        raise ValueError(f"unknown Round17 arm {arm!r}")
    if bool(config.get("jepa_predictor_residual", False)):
        raise ValueError(
            "Round17 uses the validated non-residual 2-layer predictor; "
            "jepa_predictor_residual must be absent/false")
    if str(config.get("jepa_target", "state")) != ROUND17_JEPA_TARGET:
        raise ValueError(
            f"Round17 requires jepa_target={ROUND17_JEPA_TARGET!r}, "
            f"got {config.get('jepa_target')!r}")
    cfg = dict(config)
    if arm == "ce_dense":
        model = fb.build_model("rolece_dense", cfg)
    elif arm in ("ce_final", "sigreg_only", "margin_aux"):
        # Executor without predictor/target_state (1,725,952 params).  Same
        # shared-module construction order as rolece_final/rolejepa_final so
        # same-seed initial weights are identical across all arms.
        cfg["jepa_target"] = "state"
        model = fb.build_model("rolece_final", cfg)
        model.use_latent = True
    else:  # ema_single / ema_multi / ema_multi_shuffled
        # Build with the frozen Round1 teacher mode so the 2-layer predictor
        # (65,920 params) is constructed after the shared modules.
        cfg["jepa_target"] = "teacher"
        model = fb.build_model("rolejepa_final", cfg)
        if not hasattr(model, "jepa_predictor"):
            raise RuntimeError("EMA arm requires jepa_predictor")
        pred_params = sum(p.numel() for p in model.jepa_predictor.parameters())
        if pred_params != ROUND17_PREDICTOR_PARAMS:
            raise RuntimeError(
                f"Round17 predictor params {pred_params} != "
                f"{ROUND17_PREDICTOR_PARAMS}")
        model.target_trunk = EmaTargetTrunk(model)
        trunk_params = sum(p.numel() for p in model.target_trunk.parameters())
        if trunk_params != ROUND17_TRUNK_PARAMS:
            raise RuntimeError(
                f"Round17 target trunk params {trunk_params} != "
                f"{ROUND17_TRUNK_PARAMS}")
    model.arm = str(arm)
    model.model_name = ROUND17_ARM_MODEL[str(arm)]
    model.jepa_target_mode = str(arm)
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    frozen = sum(p.numel() for p in model.parameters() if not p.requires_grad)
    if trainable != ROUND17_ARM_TRAINABLE_PARAMS[arm]:
        raise RuntimeError(
            f"Round17 {arm} trainable params {trainable} != "
            f"{ROUND17_ARM_TRAINABLE_PARAMS[arm]}")
    if frozen != ROUND17_ARM_FROZEN_TARGET_PARAMS[arm]:
        raise RuntimeError(
            f"Round17 {arm} frozen params {frozen} != "
            f"{ROUND17_ARM_FROZEN_TARGET_PARAMS[arm]}")
    if arm in ROUND17_EMA_ARMS:
        if trainable + frozen != ROUND17_EMA_STATE_PARAMS:
            raise RuntimeError(
                f"Round17 {arm} total state params "
                f"{trainable + frozen} != {ROUND17_EMA_STATE_PARAMS}")
    if not hasattr(model, "target_trunk") and arm in ROUND17_TARGET_ARMS:
        raise RuntimeError("EMA arm missing target_trunk")
    return model


def round17_param_breakdown(model: nn.Module) -> dict:
    """Same trainable buckets as Round1/Round16, with target_trunk grouped.

    ``trainable`` sums to 1,791,872 for EMA arms (1,725,952 + jepa_predictor
    65,920) and 1,725,952 for controls; ``frozen`` sums to 1,561,216
    (target_trunk) for EMA arms and is empty for non-EMA arms.
    """
    fb_breakdown = fb.param_breakdown(model)
    frozen = {}
    for name, param in model.named_parameters():
        if param.requires_grad:
            continue
        key = "target_trunk" if name.startswith("target_trunk.") else name
        frozen[key] = frozen.get(key, 0) + int(param.numel())
    return {
        "trainable": dict(sorted(fb_breakdown["trainable"].items())),
        "frozen": dict(sorted(frozen.items())),
    }


# --------------------------------------------------------------------------
# Loss
# --------------------------------------------------------------------------

def _ce_path(model, batch: dict, device: torch.device, arm: str):
    """Exact frozen Round14 CE math, plus the logits/mask for margin/calib."""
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
    if arm == "ce_dense":
        h_valid_steps = h_seq[valid_steps]
        tids = result_ids[valid_steps]
        mask = result_mask[valid_steps] > 0.5
        if int(mask.sum()) == 0:
            raise RuntimeError("no valid dense CE result-token positions")
        logits = model.decode_logits(h_valid_steps, tids)
        ce = F.cross_entropy(logits[mask], tids[mask])
        logits_for_margin = None
        final_ids = None
        final_mask = None
    else:
        rows = torch.arange(batch_size, device=device)
        last = lengths - 1
        h_final = h_seq[rows, last]
        final_ids = result_ids[rows, last]
        final_mask = result_mask[rows, last]
        logits = model.decode_logits(h_final, final_ids)
        mask = final_mask > 0.5
        if int(mask.sum()) == 0:
            raise RuntimeError("no valid final CE result-token positions")
        ce = F.cross_entropy(logits[mask], final_ids[mask])
        logits_for_margin = logits
    return (ce, h_seq, valid_steps, logits_for_margin, final_ids, final_mask,
            mask)


def round17_compute_loss(model, batch: dict, device: torch.device,
                         use_latent=None, dense_ce=None,
                         sigreg_weight: float = ROUND17_SIGREG_WEIGHT,
                         jepa_weight: float = ROUND17_JEPA_WEIGHT,
                         margin_aux_weight: float = (
                             ROUND17_MARGIN_AUX_WEIGHT),
                         shuffle_seed: int | None = None,
                         shuffle_step: int | None = None
                         ) -> tuple[torch.Tensor, dict]:
    """Frozen Round17 loss for every arm.

    ce_final:   CE_final only (bitwise Round14 rolece_final math).
    ce_dense:   dense per-step CE only (bitwise Round14 rolece_dense math).
    sigreg_only: CE_final + sigreg_weight * SIGReg(h_V).
    margin_aux: CE_final + margin_aux_weight * mean_valid ReLU(1 - (logit_gold
                - max_other_logit)) over final-answer tokens.
    ema_single / ema_multi / ema_multi_shuffled:
                CE_final + jepa_weight * L_align
                + sigreg_weight * (SIGReg(h_V) + SIGReg(p_V)),
                L_align = mean over valid steps of mean_dim((P(h) - sg(z))^2).
    """
    arm = getattr(model, "arm", None)
    if arm not in ROUND17_ARMS:
        raise RuntimeError(f"model.arm missing/invalid: {arm!r}")
    if dense_ce is not None and bool(dense_ce) != (arm == "ce_dense"):
        raise RuntimeError(
            "dense_ce flag does not match model.arm (frozen Round17 arm)")
    if use_latent is not None and bool(use_latent) != (
            arm in ("sigreg_only", "ema_single", "ema_multi",
                    "ema_multi_shuffled")):
        # margin_aux never uses latent; ce arms never; frozen trainer passes
        # no explicit use_latent flag (None) so this only guards callers.
        if not (arm == "margin_aux" and bool(use_latent) in (True, False)):
            raise RuntimeError("use_latent flag does not match Round17 arm")
    (ce, h_seq, valid_steps, logits, final_ids, final_mask,
     ce_mask) = _ce_path(model, batch, device, arm)
    parts = {"ce": float(ce.detach())}
    total = ce

    if arm in ("ce_final", "ce_dense"):
        if not bool(torch.isfinite(ce).item()):
            raise RuntimeError("non-finite CE loss")
        return total, parts

    if arm == "sigreg_only":
        h_valid = h_seq[valid_steps]
        if h_valid.shape[0] < 1:
            raise RuntimeError("no valid steps for sigreg_only")
        sig = fb.sigreg(h_valid)
        if not bool(torch.isfinite(sig).item()):
            raise RuntimeError("non-finite SIGReg(h_V)")
        total = ce + float(sigreg_weight) * sig
        parts["sigreg"] = float(sig.detach())
        if not bool(torch.isfinite(total).item()):
            raise RuntimeError("non-finite sigreg_only loss")
        return total, parts

    if arm == "margin_aux":
        if logits is None or final_ids is None or final_mask is None:
            raise RuntimeError("margin_aux requires final-answer logits")
        vocab = int(logits.shape[-1])
        if logits.dim() != 3 or logits.shape[0] != final_ids.shape[0] or \
                logits.shape[1] != final_ids.shape[1]:
            raise RuntimeError("margin_aux logits shape mismatch")
        final_ids_long = final_ids.long()
        gold = logits.gather(-1, final_ids_long.unsqueeze(-1)).squeeze(-1)
        others = logits.clone()
        others.scatter_(-1, final_ids_long.unsqueeze(-1),
                        float("-inf"))
        max_other = others.max(dim=-1).values
        gold_margin = gold - max_other
        mask = ce_mask
        if not bool(mask.any()):
            raise RuntimeError("margin_aux has no final-answer tokens")
        hinge = F.relu(float(ROUND17_MARGIN_AUX_TARGET) - gold_margin)
        margin_loss = hinge[mask].mean()
        if not bool(torch.isfinite(margin_loss).item()):
            raise RuntimeError("non-finite margin_aux loss")
        total = ce + float(margin_aux_weight) * margin_loss
        parts["margin_aux"] = float(margin_loss.detach())
        if not bool(torch.isfinite(total).item()):
            raise RuntimeError("non-finite margin_aux total loss")
        return total, parts

    # EMA arms: ema_single / ema_multi / ema_multi_shuffled.
    if not hasattr(model, "target_trunk") or not hasattr(
            model, "jepa_predictor"):
        raise RuntimeError(f"{arm} requires target_trunk and jepa_predictor")
    h_valid = h_seq[valid_steps]
    if h_valid.shape[0] < 2:
        raise RuntimeError(
            f"{arm} needs at least 2 valid steps for SIGReg/L_align")
    if not bool(torch.isfinite(h_valid).all()):
        raise RuntimeError(f"{arm} online hidden states non-finite")
    z_all = target_view_states(
        model, batch, device, shuffle_seed=shuffle_seed,
        shuffle_step=shuffle_step)
    if z_all.shape != h_seq.shape:
        raise RuntimeError(
            f"{arm} target state shape {tuple(z_all.shape)} != "
            f"online shape {tuple(h_seq.shape)}")
    z_valid = z_all[valid_steps].detach()
    if not bool(torch.isfinite(z_valid).all()):
        raise RuntimeError(f"{arm} target states non-finite")
    pred_valid = model.jepa_predictor(h_valid)
    if pred_valid.shape != z_valid.shape:
        raise RuntimeError(
            f"{arm} predictor shape {tuple(pred_valid.shape)} != target "
            f"shape {tuple(z_valid.shape)}")
    # mean over valid steps of (1/D) ||P(h) - sg(z)||^2 == elementwise MSE.
    align = F.mse_loss(pred_valid, z_valid)
    sig_h = fb.sigreg(h_valid)
    sig_p = fb.sigreg(pred_valid)
    info = sig_h + sig_p
    for name, val in (("align", align), ("sigreg_h", sig_h),
                      ("sigreg_p", sig_p)):
        if not bool(torch.isfinite(val).item()):
            raise RuntimeError(f"{arm} non-finite {name}")
    total = (ce + float(jepa_weight) * align
             + float(sigreg_weight) * info)
    if not bool(torch.isfinite(total).item()):
        raise RuntimeError(f"{arm} non-finite total loss")
    parts["align"] = float(align.detach())
    parts["sigreg_h"] = float(sig_h.detach())
    parts["sigreg_p"] = float(sig_p.detach())
    parts["sigreg"] = float(info.detach())
    return total, parts


@contextmanager
def round17_r1_hooks():
    """Monkeypatch Round1 build/loss/collate during alternate training."""
    orig_build = fb.build_model
    orig_loss = fb.compute_loss
    orig_collate = fb.collate_executor
    fb.build_model = round17_build_model
    fb.compute_loss = round17_compute_loss
    fb.collate_executor = round17_collate_executor
    try:
        yield
    finally:
        fb.build_model = orig_build
        fb.compute_loss = orig_loss
        fb.collate_executor = orig_collate


# --------------------------------------------------------------------------
# RNG/data-order-parity-preserving trainer with post-step EMA
# --------------------------------------------------------------------------

def train_round17_model(arm: str, seed: int, config: dict,
                        train_examples: list[dict], tokenizer,
                        device: torch.device, log_every: int = 0
                        ) -> tuple[nn.Module, int, int, float, dict, list[dict]]:
    """Mirror frozen Round1 ``train_model`` exactly, plus post-step EMA.

    Batch sampling uses the same ``random.Random(seed*101+17)`` stream, the
    same 32-arith-then-32-date draw order, the same lr schedule, grad clipping
    and AdamW hyperparameters as ``fb.train_model``.  EMA arms update the
    frozen target trunk after every ``optimizer.step()``; the optimizer is
    built only over ``requires_grad`` parameters (online trunk + decoder +
    predictor), so target trunk params are excluded and keep ``.grad is None``.
    Returns (model, params=trainable_total, trainable, elapsed, last_parts,
    train_log); total EMA state params are available on model.round17_info.
    """
    if str(arm) not in ROUND17_ARMS:
        raise ValueError(f"unknown Round17 arm {arm!r}")
    torch.manual_seed(int(seed))
    random.seed(int(seed))
    if device.type == "cuda":
        torch.cuda.manual_seed_all(int(seed))
    model = round17_build_model(arm, config).to(device)
    trainable_param_list = [p for p in model.parameters() if p.requires_grad]
    trainable = sum(p.numel() for p in trainable_param_list)
    frozen_target = sum(
        p.numel() for p in model.parameters() if not p.requires_grad)
    params = trainable  # convention: params/trainable are trainable total
    optimizer = torch.optim.AdamW(
        trainable_param_list,
        lr=float(config["lr"]),
        weight_decay=float(config["weight_decay"]))
    optimizer_ids = {
        id(p) for group in optimizer.param_groups for p in group["params"]}
    target_params = ([p for p in model.target_trunk.parameters()]
                     if hasattr(model, "target_trunk") else [])
    target_ids = {id(p) for p in target_params}
    if optimizer_ids & target_ids:
        raise RuntimeError("target trunk parameter leaked into optimizer")
    if target_params and any(p.requires_grad for p in target_params):
        raise RuntimeError("target trunk params must be frozen")
    if sum(p.numel() for p in optimizer.param_groups[0]["params"]) != params:
        raise RuntimeError("optimizer parameter count mismatch")
    arith = [ex for ex in train_examples if ex["skill"] == "arith"]
    date = [ex for ex in train_examples if ex["skill"] == "date"]
    if not arith:
        raise ValueError("train examples need arith rows")
    batch_size = int(config["batch"])
    if date:
        n_date = int(round(batch_size * float(config.get(
            "date_sample_fraction", 0.5))))
        n_date = max(1, min(batch_size - 1, n_date))
        n_arith = batch_size - n_date
    else:
        n_arith = batch_size
        n_date = 0
    rng = random.Random(int(seed) * 101 + 17)
    _ = fb.stream_sep_ids(tokenizer)
    started = time.time()
    last_parts = {}
    train_log = []
    total_steps = int(config["steps"])
    base_lr = float(config["lr"])
    warmup_steps = int(config["warmup_steps"])
    min_lr_ratio = float(config["min_lr_ratio"])
    log_every = int(log_every)
    ema_decay = float(config.get("target_ema_decay",
                                 ROUND17_TARGET_EMA_DECAY))
    model.train()
    if hasattr(model, "target_trunk"):
        model.target_trunk.eval()
    ema_updates = 0
    for step in range(total_steps):
        lr = base_lr * fb.lr_multiplier(
            step, total_steps, warmup_steps, min_lr_ratio)
        for group in optimizer.param_groups:
            group["lr"] = lr
        batch_examples = []
        for _ in range(n_arith):
            batch_examples.append(arith[rng.randrange(len(arith))])
        for _ in range(n_date):
            batch_examples.append(date[rng.randrange(len(date))])
        batch = round17_collate_executor(batch_examples, device=device)
        loss, parts = round17_compute_loss(
            model, batch, device,
            sigreg_weight=float(config["sigreg_weight"]),
            jepa_weight=float(config.get("jepa_weight",
                                         ROUND17_JEPA_WEIGHT)),
            margin_aux_weight=float(config.get("margin_aux_weight",
                                               ROUND17_MARGIN_AUX_WEIGHT)),
            shuffle_seed=int(seed), shuffle_step=int(step))
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            [p for p in model.parameters() if p.requires_grad],
            float(config["grad_clip"]))
        optimizer.step()
        if hasattr(model, "target_trunk"):
            ema_update_target_trunk(
                model.target_trunk, model, decay=ema_decay)
            ema_updates += 1
        last_parts = parts
        if log_every and ((step + 1) % log_every == 0
                          or step + 1 == total_steps):
            entry = {
                "step": step + 1,
                "lr": round(lr, 8),
                "elapsed": round(time.time() - started, 1),
                "parts": {key: round(float(value), 6)
                          for key, value in parts.items()},
            }
            train_log.append(entry)
            print(
                f"[{arm} s{seed}] step {step + 1}/{total_steps} "
                f"lr={lr:.3e} elapsed={entry['elapsed']:.1f}s "
                f"parts={entry['parts']}",
                file=sys.stderr, flush=True)
    elapsed = round(time.time() - started, 1)
    model.eval()
    if hasattr(model, "target_trunk"):
        model.target_trunk.eval()
    optimizer_numel = sum(
        p.numel() for group in optimizer.param_groups for p in group["params"])
    target_grad_none = all(p.grad is None for p in target_params)
    model.round17_info = {
        "optimizer_numel": int(optimizer_numel),
        "optimizer_tensors": len(optimizer_ids),
        "trainable_params": int(params),
        "frozen_target_params": int(frozen_target),
        "total_state_params": int(params + frozen_target),
        "target_tensors_in_optimizer": int(
            len(optimizer_ids & target_ids)),
        "target_grad_none_after_train": bool(target_grad_none),
        "ema_updates": int(ema_updates),
        "target_ema_decay": float(ema_decay),
        "ema_expected_updates": int(total_steps) if target_params else 0,
    }
    return model, params, trainable, elapsed, last_parts, train_log


# --------------------------------------------------------------------------
# Evaluation: exact/extraction/verifier + calibration, latent, probe metrics
# --------------------------------------------------------------------------

def _empty_family_bucket() -> dict:
    return {
        "exact": 0, "total": 0, "extracted": 0, "verifier_pass": 0,
        "by_template": {}, "rows": [],
    }


def _parse_int_text(text) -> int | None:
    if text is None:
        return None
    s = str(text).strip()
    if re.fullmatch(r"[+-]?\d+", s):
        try:
            return int(s)
        except ValueError:
            return None
    return None


def _decode_ids(ids_row, tokenizer):
    return fb._decode_ids(ids_row, tokenizer)


def ece_equal_mass(records: list[dict], n_bins: int = ECE_BINS) -> dict:
    """Equal-mass-binned sequence ECE.

    ``records``: list of {"id","confidence","correct"} with confidence =
    product of per-token top-1 probabilities over the final-answer token
    sequence (including EOS) and correct = 1 iff every final-answer token
    argmax equals the gold token (teacher-forced sequence accuracy).
    Sorted by (confidence, id); split into n_bins contiguous equal-count bins
    (boundaries i*n//n_bins); ECE = sum_b (n_b/n) * |mean_acc_b - mean_conf_b|.
    """
    n = len(records)
    if n == 0:
        return {"n": 0, "ece": 0.0, "bins": []}
    ordered = sorted(records, key=lambda r: (float(r["confidence"]),
                                             str(r["id"])))
    bins = []
    ece = 0.0
    for i in range(int(n_bins)):
        lo = i * n // int(n_bins)
        hi = (i + 1) * n // int(n_bins)
        if hi <= lo:
            continue
        chunk = ordered[lo:hi]
        mean_conf = sum(float(r["confidence"]) for r in chunk) / len(chunk)
        mean_acc = sum(float(r["correct"]) for r in chunk) / len(chunk)
        gap = abs(mean_acc - mean_conf)
        ece += (len(chunk) / n) * gap
        bins.append({
            "bin": i,
            "count": len(chunk),
            "mean_confidence": round(mean_conf, 6),
            "accuracy": round(mean_acc, 6),
            "abs_gap": round(gap, 6),
        })
    return {
        "n": n,
        "n_bins": int(n_bins),
        "ece": round(float(ece), 6),
        "bins": bins,
        "binning": "equal_mass_sorted_confidence_id",
    }


def _accumulate_calibration_stats(token_margins, token_confs,
                                  token_corrects, token_nlls):
    if not token_margins:
        return {
            "n_tokens": 0, "margin_mean": None, "margin_median": None,
            "margin_frac_lt_0p5": None, "gold_nll_mean": None,
            "top1_accuracy": None, "brier_token": None,
        }
    n = len(token_margins)
    margins = torch.tensor(token_margins, dtype=torch.float64)
    confs = torch.tensor(token_confs, dtype=torch.float64)
    corrects = torch.tensor(token_corrects, dtype=torch.float64)
    nlls = torch.tensor(token_nlls, dtype=torch.float64)
    return {
        "n_tokens": n,
        "margin_mean": round(float(margins.mean()), 6),
        "margin_median": round(float(margins.median()), 6),
        "margin_frac_lt_0p5": round(
            float((margins < MARGIN_NEAR_TIE_NATS).to(torch.float64).mean()),
            6),
        "gold_nll_mean": round(float(nlls.mean()), 6),
        "top1_accuracy": round(float(corrects.mean()), 6),
        "brier_token": round(
            float(((confs - corrects) ** 2).mean()), 6),
    }


def ridge_probe_cv(features: torch.Tensor, targets: torch.Tensor,
                   ids: list[str], n_folds: int = PROBE_FOLDS,
                   ridge_lambda: float = PROBE_RIDGE_LAMBDA) -> dict:
    """Deterministic K-fold ridge regression probe -> rounded exact accuracy.

    Features are standardized on each train fold (mean/std, std clamp 1e-6);
    targets centered on train-fold mean; closed-form ridge with fixed lambda;
    predictions rounded to nearest integer and scored by exact match against
    the gold integer intermediate result.  Folds are assigned by
    int(sha256(id).hexdigest(),16) % n_folds (deterministic, stratified only
    by hash).  majority_baseline_accuracy is the global majority-class rate.
    """
    if features.dim() != 2 or targets.dim() != 1:
        raise ValueError("features must be (N,D) and targets (N,)")
    if features.shape[0] != targets.shape[0] or len(ids) != features.shape[0]:
        raise ValueError("probe feature/target/id count mismatch")
    n = int(features.shape[0])
    if n < int(n_folds) * 2:
        raise ValueError("too few rows for ridge probe folds")
    x = features.detach().to(torch.float64).cpu()
    y = targets.detach().to(torch.float64).cpu()
    folds = [
        int(hashlib.sha256(str(rid).encode("utf-8")).hexdigest(), 16)
        % int(n_folds)
        for rid in ids
    ]
    preds = torch.zeros(n, dtype=torch.float64)
    tested = torch.zeros(n, dtype=torch.bool)
    for fold in range(int(n_folds)):
        test_idx = [i for i in range(n) if folds[i] == fold]
        train_idx = [i for i in range(n) if folds[i] != fold]
        if not test_idx or not train_idx:
            continue
        xtr = x[train_idx]
        ytr = y[train_idx]
        mean = xtr.mean(dim=0)
        std = xtr.std(dim=0, unbiased=False).clamp_min(1e-6)
        xtr_n = (xtr - mean) / std
        xte_n = (x[test_idx] - mean) / std
        y_mean = ytr.mean()
        gram = xtr_n.T @ xtr_n + float(ridge_lambda) * torch.eye(
            x.shape[1], dtype=torch.float64)
        weights = torch.linalg.solve(gram, xtr_n.T @ (ytr - y_mean))
        p = xte_n @ weights + y_mean
        for pos, row in enumerate(test_idx):
            preds[row] = p[pos]
            tested[row] = True
    if not bool(tested.all()):
        raise RuntimeError("ridge probe fold assignment left rows untested")
    y_rounded = torch.round(preds)
    correct = (y_rounded == y).to(torch.float64)
    # Majority baseline over integer targets.
    counts: dict[int, int] = {}
    for val in y.tolist():
        key = int(round(float(val)))
        counts[key] = counts.get(key, 0) + 1
    majority_correct = max(counts.values()) if counts else 0
    return {
        "n": n,
        "n_folds": int(n_folds),
        "ridge_lambda": float(ridge_lambda),
        "standardized": True,
        "ridge_accuracy": round(float(correct.mean()), 6),
        "ridge_mae": round(float((preds - y).abs().mean()), 6),
        "majority_baseline_accuracy": round(majority_correct / n, 6),
        "target": "gold_arith_step0_intermediate_result",
        "folds": "sha256(id) % n_folds",
    }


def _classify_arith_error(pred_text, gold: int, prompt: str,
                          step0_result: int | None) -> str:
    pred = _parse_int_text(pred_text)
    if pred is None:
        return "non_integer_or_missing"
    diff = abs(pred - gold)
    if diff == 1:
        return "plus_minus_1"
    if diff == 10:
        return "off_by_10"
    if step0_result is not None and pred == step0_result:
        return "equals_step0_intermediate"
    prompt_ints = {
        int(tok) for tok in re.findall(r"-?\d+", prompt or "")
        if _parse_int_text(tok) is not None}
    if pred in prompt_ints:
        return "copied_prompt_operand"
    if len(str(abs(pred))) == len(str(abs(gold))):
        return "same_length_digit"
    return "other_integer"


ARITH_ERROR_CATEGORIES = (
    "non_integer_or_missing",
    "plus_minus_1",
    "off_by_10",
    "equals_step0_intermediate",
    "copied_prompt_operand",
    "same_length_digit",
    "other_integer",
)


def arithmetic_error_decomposition(arith_examples: list[dict],
                                   arith_bucket: dict) -> dict:
    """Exhaustive mutually-exclusive arithmetic error decomposition."""
    by_id = {ex["id"]: ex for ex in arith_examples}
    counts = {key: 0 for key in ARITH_ERROR_CATEGORIES}
    by_template: dict[str, int] = {}
    total_errors = 0
    total_rows = int(arith_bucket.get("total", 0))
    for row in arith_bucket.get("rows", []):
        if row.get("passed"):
            continue
        total_errors += 1
        tpl = str(row.get("template", ""))
        by_template[tpl] = by_template.get(tpl, 0) + 1
        ex = by_id.get(row.get("id"))
        gold = _parse_int_text(row.get("expected"))
        if gold is None and ex is not None:
            gold = _parse_int_text(ex.get("final"))
        if gold is None:
            raise RuntimeError(
                f"arithmetic gold final unparseable for {row.get('id')}")
        step0 = None
        if ex is not None and ex.get("step_results"):
            step0 = _parse_int_text(ex["step_results"][0])
        cat = _classify_arith_error(
            row.get("final"), gold, row.get("prompt", ""), step0)
        counts[cat] += 1
    if sum(counts.values()) != total_errors:
        raise RuntimeError("arithmetic error decomposition sum mismatch")
    fractions = {
        key: (round(value / total_errors, 6) if total_errors else 0.0)
        for key, value in counts.items()
    }
    return {
        "total_rows": total_rows,
        "total_correct": int(arith_bucket.get("exact", 0)),
        "total_errors": total_errors,
        "error_rate": round(total_errors / total_rows, 6)
        if total_rows else 0.0,
        "counts": counts,
        "fractions_of_errors": fractions,
        "errors_by_template": dict(sorted(by_template.items())),
        "priority": list(ARITH_ERROR_CATEGORIES),
    }


def _latent_metric_bucket(tensor: torch.Tensor | None) -> dict | None:
    if tensor is None:
        return None
    if tensor.dim() != 2:
        raise ValueError("latent tensor must be (N,D)")
    if tensor.shape[0] < 2:
        raise ValueError("latent tensor needs at least 2 rows")
    if not bool(torch.isfinite(tensor).all()):
        return {
            "samples": int(tensor.shape[0]), "dim": int(tensor.shape[1]),
            "effective_rank": 0.0, "energy_fraction": 0.0,
            "mean_cosine": 1.0, "finite": False,
        }
    metrics = fb.collapse_metrics(tensor)
    out = {
        "samples": int(metrics["samples"]),
        "dim": int(metrics["dim"]),
        "effective_rank": round(float(metrics["effective_rank"]), 6),
        "energy_fraction": round(float(metrics["energy_fraction"]), 6),
        "mean_cosine": round(float(metrics["mean_cosine"]), 6),
        "finite": True,
    }
    return out


def evaluate_round17_examples(model, arm: str, examples: list[dict],
                              tokenizer, device: torch.device,
                              batch_size: int = fb.EVAL_BATCH,
                              max_new_tokens: int = (
                                  fb.DEFAULT_MAX_ANSWER_TOKENS),
                              collect_collapse: bool = True) -> dict:
    """Frozen R17 evaluation: R14 exact/extraction/verifier + required metrics.

    Adds (per family and combined where meaningful):
      * calibration: final-answer-token teacher-forced top1-top2 logit margin
        mean/median/fraction <0.5 nat, gold NLL mean, token top1 accuracy,
        per-token Brier using top1 confidence, sequence ECE over 10 equal-mass
        bins using per-sequence confidence = product of token top1 probs and
        correctness = all final-answer token argmaxes match gold.
      * latent metrics: effective_rank / energy_fraction / mean_cosine for
        h_V (online), z_V (target trunk if present), p_V (predictor if
        present), computed over valid steps of all eval examples.
      * probes: deterministic 5-fold ridge probe (rounded exact accuracy) from
        online h_0 and target z_0 to the gold arithmetic step-0 intermediate
        result, plus target-probe informativeness label.
      * arithmetic_error_decomposition on generated arithmetic outputs.
      * loss-independent health flags (collapsed latent or non-finite).
    Online/context view = masked inputs; CE path unchanged from R14.
    """
    arm = str(arm)
    if arm not in ROUND17_ARMS:
        raise ValueError(f"unknown arm {arm!r}")
    was_training = model.training
    model.eval()
    if hasattr(model, "target_trunk"):
        model.target_trunk.eval()

    # ---- 1. Generated-answer scoring (identical to Round1/R14 path) ----
    texts: list[str] = []
    with torch.no_grad():
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            batch = fb.collate_executor(chunk, device=device)
            chunk_texts, _ = fb.generate_executor_answers(
                model, batch, tokenizer, device, max_new_tokens,
                collect_latents=False)
            texts.extend(chunk_texts)
    if len(texts) != len(examples):
        raise RuntimeError("prediction count mismatch")
    families = {family: _empty_family_bucket() for family in fb.FAMILIES}
    for example, output in zip(examples, texts):
        family = example["skill"]
        bucket = families[family]
        scoring_row = {"check": example["check"], "final": example["final"]}
        passed = bool(fb.score(scoring_row, output))
        extracted = bool(fb.extract_ok(scoring_row, output))
        final_pred = fb.extract_final(output)
        bucket["total"] += 1
        bucket["exact"] += int(passed)
        bucket["extracted"] += int(extracted)
        bucket["verifier_pass"] += int(extracted)
        template = example["template"]
        tpl = bucket["by_template"].setdefault(
            template, {"exact": 0, "total": 0, "extracted": 0,
                       "verifier_pass": 0})
        tpl["total"] += 1
        tpl["exact"] += int(passed)
        tpl["extracted"] += int(extracted)
        tpl["verifier_pass"] += int(extracted)
        bucket["rows"].append({
            "id": example["id"],
            "template": template,
            "prompt": example["prompt"],
            "expected": example["final"],
            "output": output,
            "final": final_pred,
            "passed": passed,
            "extracted": extracted,
        })
    for bucket in families.values():
        bucket["exact_rate"] = (
            round(bucket["exact"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        bucket["extraction_rate"] = (
            round(bucket["extracted"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        bucket["verifier_pass_rate"] = (
            round(bucket["verifier_pass"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        for tpl in bucket["by_template"].values():
            tpl["exact_rate"] = (
                round(tpl["exact"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
            tpl["extraction_rate"] = (
                round(tpl["extracted"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
            tpl["verifier_pass_rate"] = (
                round(tpl["verifier_pass"] / tpl["total"], 4)
                if tpl["total"] else 0.0)

    # ---- 2. Teacher-forced final logits -> calibration / margins ----
    token_stats = {family: {"margins": [], "confs": [], "corrects": [],
                            "nlls": []} for family in fb.FAMILIES}
    seq_records = {family: [] for family in fb.FAMILIES}
    h_latent_chunks = []
    z_latent_chunks = [] if hasattr(model, "target_trunk") else None
    p_latent_chunks = [] if hasattr(model, "jepa_predictor") else None
    h0_arith, z0_arith, y_arith, id_arith = [], [], [], []
    model.eval()
    if hasattr(model, "target_trunk"):
        model.target_trunk.eval()
    with torch.no_grad():
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            batch = round17_collate_executor(chunk, device=device)
            prompt_ids = batch["prompt_ids"].to(device)
            prompt_mask = batch["prompt_mask"].to(device)
            step_ids = batch["step_ids"].to(device)
            step_mask = batch["step_mask"].to(device)
            result_ids = batch["result_ids"].to(device)
            result_mask = batch["result_mask"].to(device)
            lengths = batch["lengths"].to(device)
            B, S = step_ids.shape[:2]
            h_seq = model.rollout(prompt_ids, prompt_mask, step_ids,
                                  step_mask)
            valid_steps = (torch.arange(S, device=device).unsqueeze(0)
                           < lengths.unsqueeze(1))
            h_valid = h_seq[valid_steps]
            if collect_collapse:
                h_latent_chunks.append(h_valid.detach().cpu())
            if hasattr(model, "target_trunk"):
                if arm == "ema_single":
                    z_seq = target_view_states(model, batch, device)
                else:
                    # ema_multi / ema_multi_shuffled eval target view is the
                    # example's own gold solution view (shuffle is training-
                    # pairing only).
                    saved_arm = model.arm
                    model.arm = "ema_multi"
                    try:
                        z_seq = target_view_states(model, batch, device)
                    finally:
                        model.arm = saved_arm
                z_valid = z_seq[valid_steps]
                if collect_collapse:
                    z_latent_chunks.append(z_valid.detach().cpu())
            if hasattr(model, "jepa_predictor"):
                p_valid = model.jepa_predictor(h_valid)
                if collect_collapse:
                    p_latent_chunks.append(p_valid.detach().cpu())

            rows_idx = torch.arange(B, device=device)
            last = lengths - 1
            h_final = h_seq[rows_idx, last]
            final_ids_b = result_ids[rows_idx, last]
            final_mask_b = result_mask[rows_idx, last]
            logits = model.decode_logits(h_final, final_ids_b)  # (B,P,V)
            if logits.dim() != 3 or logits.shape[:2] != final_ids_b.shape:
                raise RuntimeError("calibration logits shape mismatch")
            probs = torch.softmax(logits, dim=-1)
            log_probs = torch.log_softmax(logits, dim=-1)
            top2 = torch.topk(logits, k=2, dim=-1).values
            margin_all = top2[..., 0] - top2[..., 1]
            conf_all, idx_all = probs.max(dim=-1)
            gold_log_prob = log_probs.gather(
                -1, final_ids_b.unsqueeze(-1)).squeeze(-1)
            nll_all = -gold_log_prob
            for row, ex in enumerate(chunk):
                family = ex["skill"]
                mask_t = final_mask_b[row] > 0.5
                if not bool(mask_t.any()):
                    raise RuntimeError(f"no final tokens for {ex.get('id')}")
                margins_r = margin_all[row][mask_t]
                confs_r = conf_all[row][mask_t]
                idxs_r = idx_all[row][mask_t]
                gold_r = final_ids_b[row][mask_t]
                nlls_r = nll_all[row][mask_t]
                correct_r = (idxs_r == gold_r)
                token_stats[family]["margins"].extend(
                    margins_r.detach().cpu().tolist())
                token_stats[family]["confs"].extend(
                    confs_r.detach().cpu().tolist())
                token_stats[family]["corrects"].extend(
                    correct_r.to(torch.float64).detach().cpu().tolist())
                token_stats[family]["nlls"].extend(
                    nlls_r.detach().cpu().tolist())
                seq_conf = float(torch.prod(confs_r).detach().cpu())
                seq_correct = 1.0 if bool(correct_r.all()) else 0.0
                seq_records[family].append({
                    "id": ex["id"], "confidence": seq_conf,
                    "correct": seq_correct,
                })
                if family == "arith":
                    y = _parse_int_text(ex["step_results"][0])
                    if y is None:
                        raise RuntimeError(
                            f"bad arithmetic step0 result for {ex.get('id')}")
                    h0_arith.append(h_seq[row, 0].detach().cpu())
                    y_arith.append(y)
                    id_arith.append(ex["id"])
                    if hasattr(model, "target_trunk"):
                        z0_arith.append(z_seq[row, 0].detach().cpu())

    calibration = {}
    for family in fb.FAMILIES:
        st = token_stats[family]
        entry = _accumulate_calibration_stats(
            st["margins"], st["confs"], st["corrects"], st["nlls"])
        ece = ece_equal_mass(seq_records[family], ECE_BINS)
        entry["ece_sequence"] = ece["ece"]
        entry["ece_sequence_bins"] = ece["bins"]
        entry["ece_binning"] = ece.get("binning")
        entry["n_sequences"] = len(seq_records[family])
        entry["teacher_forced_sequence_accuracy"] = round(
            sum(float(r["correct"]) for r in seq_records[family])
            / max(1, len(seq_records[family])), 6)
        entry["sequence_confidence_mean"] = round(
            sum(float(r["confidence"]) for r in seq_records[family])
            / max(1, len(seq_records[family])), 6)
        calibration[family] = entry
    all_margins = [v for f in fb.FAMILIES for v in token_stats[f]["margins"]]
    all_confs = [v for f in fb.FAMILIES for v in token_stats[f]["confs"]]
    all_corrects = [v for f in fb.FAMILIES
                    for v in token_stats[f]["corrects"]]
    all_nlls = [v for f in fb.FAMILIES for v in token_stats[f]["nlls"]]
    combined_entry = _accumulate_calibration_stats(
        all_margins, all_confs, all_corrects, all_nlls)
    all_seq_records = [r for f in fb.FAMILIES for r in seq_records[f]]
    ece_all = ece_equal_mass(all_seq_records, ECE_BINS)
    combined_entry["ece_sequence"] = ece_all["ece"]
    combined_entry["ece_sequence_bins"] = ece_all["bins"]
    combined_entry["ece_binning"] = ece_all.get("binning")
    combined_entry["n_sequences"] = len(all_seq_records)
    combined_entry["teacher_forced_sequence_accuracy"] = round(
        sum(float(r["correct"]) for r in all_seq_records)
        / max(1, len(all_seq_records)), 6)
    combined_entry["sequence_confidence_mean"] = round(
        sum(float(r["confidence"]) for r in all_seq_records)
        / max(1, len(all_seq_records)), 6)
    calibration["combined"] = combined_entry

    # ---- 3. Collapse / latent metrics ----
    collapse = None
    latent_metrics = {"h_V": None, "z_V": None, "p_V": None}
    if collect_collapse and h_latent_chunks:
        h_cat = torch.cat(h_latent_chunks, dim=0)
        z_cat = (torch.cat(z_latent_chunks, dim=0)
                 if z_latent_chunks else None)
        p_cat = (torch.cat(p_latent_chunks, dim=0)
                 if p_latent_chunks else None)
        collapse = fb.collapse_metrics(h_cat)
        latent_metrics["h_V"] = _latent_metric_bucket(h_cat)
        latent_metrics["z_V"] = _latent_metric_bucket(z_cat)
        latent_metrics["p_V"] = _latent_metric_bucket(p_cat)
    latent_health = {}
    for key in ("h_V", "z_V", "p_V"):
        m = latent_metrics.get(key)
        if m is None:
            latent_health[key] = None
        else:
            ok = bool(
                m.get("finite", False)
                and float(m.get("effective_rank", 0.0)) >= 3.0
                and float(m.get("energy_fraction", 0.0)) >= 0.05)
            latent_health[key] = {
                "ok": ok,
                "effective_rank_ok": float(m.get("effective_rank", 0.0))
                >= 3.0,
                "energy_fraction_ok": float(m.get("energy_fraction", 0.0))
                >= 0.05,
                "finite": bool(m.get("finite", False)),
            }
    latent_health["all_present_ok"] = all(
        v["ok"] for v in list(latent_health.values())
        if isinstance(v, dict))
    h_ok = bool((latent_health.get("h_V") or {}).get("ok", False))
    z_ok = bool((latent_health.get("z_V") or {}).get("ok", True))
    p_ok = bool((latent_health.get("p_V") or {}).get("ok", True))
    latent_health["collapse_ok"] = bool(h_ok and z_ok and p_ok)

    # ---- 4. Ridge probes: online h_0 and target z_0 -> arith step-0 result ----
    probes = {
        "arith_step0": {
            "n": len(y_arith),
            "online_h0": None,
            "target_z0": None,
            "target_probe_informative": None,
            "target_probe_label": "not_applicable",
            "target_view": {
                "ema_single": "masked_context",
                "ema_multi": "gold_solution",
                "ema_multi_shuffled": "gold_solution",
            }.get(arm),
        }
    }
    if y_arith:
        y_t = torch.tensor(y_arith, dtype=torch.float64)
        h0_t = torch.stack(h0_arith, dim=0)
        online_probe = ridge_probe_cv(h0_t, y_t, id_arith)
        probes["arith_step0"]["online_h0"] = online_probe
        if z0_arith:
            z0_t = torch.stack(z0_arith, dim=0)
            target_probe = ridge_probe_cv(z0_t, y_t, id_arith)
            acc = float(target_probe["ridge_accuracy"])
            majority = float(target_probe["majority_baseline_accuracy"])
            near_chance_thr = max(PROBE_NEAR_CHANCE_FLOOR,
                                  majority + PROBE_NEAR_CHANCE_MARGIN)
            informative = bool(acc >= PROBE_INFORMATIVE_THRESHOLD)
            if informative:
                label = "informative"
            elif acc <= near_chance_thr:
                label = "target view uninformative"
            else:
                label = "weakly informative"
            target_probe["near_chance_threshold"] = round(near_chance_thr, 6)
            target_probe["informative_threshold"] = float(
                PROBE_INFORMATIVE_THRESHOLD)
            target_probe["informative"] = informative
            target_probe["label"] = label
            probes["arith_step0"]["target_z0"] = target_probe
            probes["arith_step0"]["target_probe_informative"] = informative
            probes["arith_step0"]["target_probe_label"] = label

    # ---- 5. Arithmetic error decomposition ----
    arith_examples = [ex for ex in examples if ex["skill"] == "arith"]
    arith_errors = arithmetic_error_decomposition(
        arith_examples, families["arith"])

    if model.training != was_training:
        model.train(was_training)
        if hasattr(model, "target_trunk"):
            model.target_trunk.eval()

    return {
        "families": families,
        "collapse": collapse,
        "latent_metrics": latent_metrics,
        "latent_health": latent_health,
        "calibration": calibration,
        "probes": probes,
        "arithmetic_error_decomposition": arith_errors,
    }


# --------------------------------------------------------------------------
# CLI / config / checkpoint wrapper
# --------------------------------------------------------------------------

def config_from_args(args) -> dict:
    config = fb.default_config(args)
    if int(getattr(args, "seed", 0)) not in ROUND17_SEEDS:
        raise SystemExit(
            f"round17 training seed must be one of {ROUND17_SEEDS}, "
            f"got {args.seed!r}")
    arm = str(getattr(args, "arm", ""))
    if arm not in ROUND17_ARMS:
        raise SystemExit(
            f"round17 arm must be one of {ROUND17_ARMS}, got {arm!r}")
    if bool(getattr(args, "jepa_predictor_residual", False)) or bool(
            config.get("jepa_predictor_residual", False)):
        raise SystemExit(
            "round17 uses the non-residual 2-layer predictor; residual "
            "flags must be absent/false")
    weight = float(getattr(args, "jepa_weight", ROUND17_JEPA_WEIGHT))
    if weight != ROUND17_JEPA_WEIGHT:
        raise SystemExit(
            f"round17 jepa_weight must be {ROUND17_JEPA_WEIGHT!r}, "
            f"got {weight!r}")
    config["jepa_weight"] = ROUND17_JEPA_WEIGHT
    if int(args.steps) > 0:
        config["steps"] = int(args.steps)
    target = str(getattr(args, "jepa_target", ROUND17_JEPA_TARGET))
    if target != ROUND17_JEPA_TARGET:
        raise SystemExit(
            f"round17 jepa_target must be {ROUND17_JEPA_TARGET!r}, "
            f"got {target!r}")
    config["jepa_target"] = target
    sigreg_weight = float(getattr(
        args, "sigreg_weight", ROUND17_SIGREG_WEIGHT))
    if sigreg_weight != ROUND17_SIGREG_WEIGHT:
        raise SystemExit(
            f"round17 sigreg_weight must be "
            f"{ROUND17_SIGREG_WEIGHT!r}, got {sigreg_weight!r}")
    config["sigreg_weight"] = sigreg_weight
    margin_weight = float(getattr(
        args, "margin_aux_weight", ROUND17_MARGIN_AUX_WEIGHT))
    if margin_weight != ROUND17_MARGIN_AUX_WEIGHT:
        raise SystemExit(
            f"round17 margin_aux_weight must be "
            f"{ROUND17_MARGIN_AUX_WEIGHT!r}, got {margin_weight!r}")
    config["margin_aux_weight"] = margin_weight
    config["margin_aux_target"] = ROUND17_MARGIN_AUX_TARGET
    ema_decay = float(getattr(
        args, "target_ema_decay", ROUND17_TARGET_EMA_DECAY))
    if ema_decay != ROUND17_TARGET_EMA_DECAY:
        raise SystemExit(
            f"round17 target_ema_decay must be "
            f"{ROUND17_TARGET_EMA_DECAY!r}, got {ema_decay!r}")
    config["target_ema_decay"] = ema_decay
    config["arm"] = arm
    return config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=ROUND17_ARMS,
                        default=ROUND17_PRIMARY_ARM)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=ROUND17_STEPS)
    parser.add_argument("--batch", type=int, default=fb.DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=ROUND17_DIM)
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
    parser.add_argument("--target-ema-decay", type=float,
                        default=ROUND17_TARGET_EMA_DECAY)
    parser.add_argument("--sigreg-weight", type=float,
                        default=ROUND17_SIGREG_WEIGHT)
    parser.add_argument("--jepa-weight", type=float,
                        default=ROUND17_JEPA_WEIGHT)
    parser.add_argument("--margin-aux-weight", type=float,
                        default=ROUND17_MARGIN_AUX_WEIGHT)
    parser.add_argument("--jepa-predictor-residual",
                        dest="jepa_predictor_residual",
                        action="store_true", default=False)
    parser.add_argument("--jepa-target", choices=(ROUND17_JEPA_TARGET,),
                        default=ROUND17_JEPA_TARGET)
    parser.add_argument("--save-model", default="")
    parser.add_argument("--no-tie-embeddings", dest="tie_embeddings",
                        action="store_false", default=fb.DEFAULT_TIE_EMBEDDINGS)
    parser.add_argument("--log-every", type=int, default=fb.DEFAULT_LOG_EVERY)
    parser.add_argument("--data-dir", default=str(fb.DATA_DIR))
    parser.add_argument("--eval-manifest",
                        default=str(r17eval.E13_MANIFEST_PATH))
    parser.add_argument("--aug-manifest", default=str(AUG_MANIFEST_PATH))
    parser.add_argument("--aug-arith", type=int, default=DEFAULT_AUG_ARITH)
    parser.add_argument("--aug-date", type=int, default=DEFAULT_AUG_DATE)
    parser.add_argument("--freeze-aug", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    return parser


def _load_optional_eval_examples(args, tokenizer):
    """Load/verify frozen E13 manifest via pinned r17 evaluator."""
    manifest_path = Path(args.eval_manifest)
    if not manifest_path.exists():
        raise SystemExit(f"E13 eval manifest missing: {manifest_path}")
    raw_manifest = manifest_path.read_bytes()
    manifest_sha = fb.sha256_bytes(raw_manifest.replace(b"\r\n", b"\n"))
    if manifest_sha != r17eval.EXPECTED_E13_MANIFEST_SHA:
        raise SystemExit(
            f"E13 eval manifest sha {manifest_sha} != frozen "
            f"{r17eval.EXPECTED_E13_MANIFEST_SHA}")
    try:
        manifest = json.loads(raw_manifest.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"unreadable E13 eval manifest: {exc}")
    try:
        provenance = r17eval.verify_e13_manifest(
            manifest, Path(args.data_dir), tokenizer=tokenizer,
            expected_manifest_sha=r17eval.EXPECTED_E13_MANIFEST_SHA,
            expected_canonical_sha=r17eval.EXPECTED_E13_CANONICAL_SHA)
    except ValueError as exc:
        raise SystemExit(f"E13 manifest verification failed: {exc}")
    eval_sha = provenance["canonical_eval_sha256"]
    if eval_sha != r17eval.EXPECTED_E13_CANONICAL_SHA:
        raise SystemExit(
            f"E13 eval sha {eval_sha} != frozen "
            f"{r17eval.EXPECTED_E13_CANONICAL_SHA}")
    eval_examples = []
    for family in fb.FAMILIES:
        eval_examples.extend(provenance["examples"][family])
    return (manifest, manifest_sha, r17eval.E13_SPLIT_VERSION,
            r17eval.E13_SEED, eval_sha, eval_examples)


def save_round17_checkpoint(model, arm: str, seed: int, config: dict,
                            out_path: str) -> str:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "round": ROUND17_ROUND,
        "scheme": ROUND17_SCHEME,
        "arm": str(arm),
        "model": model.model_name,
        "seed": int(seed),
        "config": dict(config),
        "state_dict": model.state_dict(),
    }, str(path))
    return str(out_path)


def load_round17_checkpoint(path, device) -> tuple:
    data = torch.load(str(path), map_location="cpu", weights_only=False)
    if not isinstance(data, dict):
        raise SystemExit("unreadable Round17 checkpoint")
    cfg = data.get("config", {})
    if (data.get("round") != ROUND17_ROUND
            or data.get("scheme") != ROUND17_SCHEME):
        raise SystemExit(
            f"unsupported checkpoint round/scheme for Round17: "
            f"round={data.get('round')!r} scheme={data.get('scheme')!r}")
    arm = data.get("arm")
    if arm not in ROUND17_ARMS:
        raise SystemExit(f"checkpoint arm invalid: {arm!r}")
    if str(cfg.get("arm", arm)) != str(arm):
        raise SystemExit("checkpoint arm/config mismatch")
    rebuild_cfg = dict(cfg)
    rebuild_cfg["jepa_target"] = ROUND17_JEPA_TARGET
    rebuild_cfg["arm"] = arm
    model = round17_build_model(arm, rebuild_cfg)
    model.load_state_dict(data["state_dict"])
    model.to(device)
    model.eval()
    if hasattr(model, "target_trunk"):
        model.target_trunk.eval()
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
    if args.eval_manifest:
        (manifest, manifest_sha, split_version, split_seed, eval_sha,
         eval_examples) = _load_optional_eval_examples(args, tokenizer)
    else:
        manifest = None
        manifest_sha = ""
        split_version = ROUND17_E13_SPLIT_VERSION
        split_seed = ROUND17_E13_SPLIT_SEED
        eval_sha = ""
        eval_examples = None
    base_train, n_orig, n_aug = r14.build_train_examples(
        raw_splits, tokenizer, raw_aug)
    train_examples = [dict(ex) for ex in base_train]
    load_seconds = round(time.time() - load_started, 1)

    model, params, trainable, elapsed, last_parts, train_log = (
        train_round17_model(
            args.arm, args.seed, config, train_examples, tokenizer, device,
            log_every=int(args.log_every)))
    steps_completed = int(config["steps"])
    if train_log:
        last_logged_step = int(train_log[-1].get("step", -1))
        if int(args.log_every) > 0 and \
                last_logged_step != int(config["steps"]):
            raise RuntimeError(
                f"training stopped early: last logged step {last_logged_step}"
                f" != configured steps {int(config['steps'])}")
        steps_completed = last_logged_step
    info = dict(getattr(model, "round17_info", {}))
    if info.get("target_tensors_in_optimizer") != 0:
        raise RuntimeError("target trunk params in optimizer")
    if not info.get("target_grad_none_after_train", False):
        raise RuntimeError("target trunk received a gradient")
    if info.get("ema_updates") != info.get("ema_expected_updates"):
        raise RuntimeError("EMA update count mismatch")
    saved_model_sha = ""
    if args.save_model:
        save_round17_checkpoint(model, args.arm, args.seed, config,
                                args.save_model)
        saved_model_sha = fb.sha256_bytes(Path(args.save_model).read_bytes())
    if eval_examples is not None:
        report = evaluate_round17_examples(
            model, args.arm, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=True)
    else:
        report = {"families": {}}
    out = {
        "round": ROUND17_ROUND,
        "scheme": ROUND17_SCHEME,
        "arm": args.arm,
        "model": model.model_name,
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
            r17eval.E13_MANIFEST_REL if eval_examples is not None else ""),
        "eval_manifest_sha256": manifest_sha,
        "input_shas": source_shas,
        "tokenizer_sha256": source_shas["tokenizer"],
        "params": params,
        "trainable": trainable,
        "frozen_target_params": int(info.get("frozen_target_params", 0)),
        "total_state_params": int(info.get("total_state_params", params)),
        "optimizer_audit": {
            "optimizer_numel": int(info.get("optimizer_numel", params)),
            "optimizer_tensors": int(info.get("optimizer_tensors", 0)),
            "target_tensors_in_optimizer": int(
                info.get("target_tensors_in_optimizer", 0)),
            "target_grad_none_after_train": bool(
                info.get("target_grad_none_after_train", False)),
            "ema_updates": int(info.get("ema_updates", 0)),
            "ema_expected_updates": int(info.get("ema_expected_updates", 0)),
        },
        "param_breakdown": round17_param_breakdown(model),
        "device": str(device),
        "load_seconds": load_seconds,
        "seconds": elapsed,
        "steps_configured": int(config["steps"]),
        "steps_completed": int(steps_completed),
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
        "arm": args.arm, "seed": args.seed, "params": params,
        "frozen_target_params": out["frozen_target_params"],
        "seconds": elapsed,
        "exact": {f: report["families"][f]["exact_rate"]
                  for f in fb.FAMILIES} if report["families"] else {},
        "jepa_target": config["jepa_target"],
        "jepa_weight": config["jepa_weight"],
        "sigreg_weight": config["sigreg_weight"],
        "margin_aux_weight": config["margin_aux_weight"],
        "target_ema_decay": config["target_ema_decay"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
