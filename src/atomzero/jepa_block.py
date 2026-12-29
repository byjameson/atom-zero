"""BlockLatent-JEPA (Round20): training-only block-level latent dynamics.

This module implements the Rank-1 recommendation of the independent design
report (``Design next JEPA branch``, session
``ses_d3dc75dc0ffe3EvgzAtfnbZyGr``) for the Atom Zero causal LM:

* Pool the final normalized hidden state ``h = model.ln(trunk(x))`` of every
  fixed 32-token block into one summary ``m_k`` (no parameters).
* Project ``m_k`` online with ``E = Linear(384 -> 64) + LayerNorm(64)``
  (24,768 trainable parameters for P15) and keep an EMA copy
  ``E_ema`` (decay 0.996, frozen, 24,768 parameters, updated after every
  optimizer step).
* Predict the next block latent from block-causal history only: a
  ``GRU(input=64, hidden=64, batch_first=True)`` over ``z_k = E(m_k)``
  followed by ``Linear(64 -> 64)`` (29,120 trainable parameters).
* Optimize ``L = CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)`` where
  ``L_block = mean_valid SmoothL1(pred_{k+1}, stopgrad(E_ema(m_{k+1})),
  beta=1.0)``.  A block pair ``(k, k+1)`` is valid iff neither block in the
  input token window contains ``END_ID = 2`` (both blocks must be EOS-free).
* The predictor consumes **no future token ids or token embeddings**; the
  head never touches the trunk's tied token embedding.  The target is
  detached and computed with the frozen EMA projector.

Parameter budget for P15 (dim=384, proj_dim=64, pred_hidden=64):

* online projector E: 24,768 trainable
* GRU predictor + output Linear: 24,960 + 4,160 = 29,120 trainable
* trainable head total: 53,888 (+0.391% of the 13,791,401 trunk)
* frozen EMA projector: 24,768
* total trainable: 13,845,289; all extra incl. frozen EMA: 78,656 (+0.570%)

This module is additive and default-off: importing it changes no model,
state_dict, optimizer or RNG state.  ``build_block_head`` preserves the
global PyTorch RNG state and initializes from a separate seeded generator so
the trunk initialization is bit-identical across arms for the same seed.
"""
from __future__ import annotations

import math
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.jepa import collapse_metrics, ema_update, random_directions, sigreg

__all__ = [
    "END_ID",
    "DEFAULT_BLOCK_SIZE",
    "DEFAULT_PROJ_DIM",
    "DEFAULT_PRED_HIDDEN",
    "DEFAULT_BETA",
    "DEFAULT_JEPA_WEIGHT",
    "DEFAULT_SIGREG_WEIGHT",
    "DEFAULT_EMA_DECAY",
    "SIGREG_DIRECTIONS",
    "SIGREG_KNOTS",
    "SIGREG_T_MAX",
    "SIGREG_DIRECTION_SEED",
    "JEPA_HEAD_SEED_OFFSET",
    "P15_TRUNK_PARAMS",
    "P15_HEAD_TRAINABLE_PARAMS",
    "P15_HEAD_PARAMS",
    "P15_PROJECTOR_PARAMS",
    "P15_PREDICTOR_PARAMS",
    "P15_EMA_PARAMS",
    "P15_TOTAL_TRAINABLE_PARAMS",
    "P15_BLOCK_TOTAL_PARAMS",
    "P15_EXTRA_PARAMS_INCL_FROZEN",
    "BlockProjector",
    "BlockPredictor",
    "BlockJepaHead",
    "projector_param_count",
    "predictor_param_count",
    "head_param_counts",
    "build_block_head",
    "init_block_head_",
    "count_trainable_params",
    "count_ema_params",
    "count_all_params",
    "block_pool_hidden",
    "block_has_eos",
    "block_pair_valid_mask",
    "block_jepa_loss",
    "block_mechanism_probe",
    "trunk_hidden_rank_probe",
    "block_probe_terms",
]

END_ID = 2
DEFAULT_BLOCK_SIZE = 32
DEFAULT_PROJ_DIM = 64
DEFAULT_PRED_HIDDEN = 64
DEFAULT_BETA = 1.0
DEFAULT_JEPA_WEIGHT = 1.0
DEFAULT_SIGREG_WEIGHT = 0.1
DEFAULT_EMA_DECAY = 0.996
SIGREG_DIRECTIONS = 256
SIGREG_KNOTS = 17
SIGREG_T_MAX = 3.0
SIGREG_DIRECTION_SEED = 0
JEPA_HEAD_SEED_OFFSET = 1_000_003

# Exact frozen P15 BlockLatent-JEPA parameter counts.
P15_TRUNK_PARAMS = 13_791_401
P15_PROJECTOR_PARAMS = 24_768
P15_PREDICTOR_PARAMS = 29_120
P15_HEAD_TRAINABLE_PARAMS = 53_888
P15_HEAD_PARAMS = P15_HEAD_TRAINABLE_PARAMS
P15_EMA_PARAMS = 24_768
P15_TOTAL_TRAINABLE_PARAMS = 13_845_289
P15_BLOCK_TOTAL_PARAMS = P15_TOTAL_TRAINABLE_PARAMS
P15_EXTRA_PARAMS_INCL_FROZEN = 78_656

_BLOCK_VARIANTS = ("block_dyn", "block_perm")


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return int(value)


def _as_positive_float(value: Any, name: str) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))):
        raise ValueError(f"{name} must be a finite number")
    value = float(value)
    if value < 0:
        raise ValueError(f"{name} must be >= 0")
    return value


def _check_device_dtype(reference: torch.Tensor) -> tuple[torch.device, torch.dtype]:
    if not torch.is_tensor(reference) or not reference.is_floating_point():
        raise ValueError("hidden must be a floating-point tensor")
    return reference.device, reference.dtype


class BlockProjector(nn.Module):
    """``Linear(dim -> proj_dim) + LayerNorm(proj_dim)`` (per-block latent)."""

    def __init__(self, dim: int, proj_dim: int = DEFAULT_PROJ_DIM):
        super().__init__()
        dim = _as_int(dim, "dim")
        proj_dim = _as_int(proj_dim, "proj_dim")
        if dim < 1 or proj_dim < 1:
            raise ValueError("dim and proj_dim must be >= 1")
        self.dim = dim
        self.proj_dim = proj_dim
        self.linear = nn.Linear(dim, proj_dim)
        self.norm = nn.LayerNorm(proj_dim)

    def forward(self, pooled: torch.Tensor) -> torch.Tensor:
        if pooled.dim() != 3 or pooled.shape[-1] != self.dim:
            raise ValueError(f"pooled must be (B, S, {self.dim})")
        return self.norm(self.linear(pooled))


class BlockPredictor(nn.Module):
    """Causal GRU over block latents + output projection ``Linear(H -> P)``."""

    def __init__(self, proj_dim: int = DEFAULT_PROJ_DIM,
                 pred_hidden: int = DEFAULT_PRED_HIDDEN):
        super().__init__()
        proj_dim = _as_int(proj_dim, "proj_dim")
        pred_hidden = _as_int(pred_hidden, "pred_hidden")
        if proj_dim < 1 or pred_hidden < 1:
            raise ValueError("proj_dim and pred_hidden must be >= 1")
        self.proj_dim = proj_dim
        self.pred_hidden = pred_hidden
        self.gru = nn.GRU(proj_dim, pred_hidden, num_layers=1,
                          batch_first=True)
        self.out = nn.Linear(pred_hidden, proj_dim)

    def forward(self, latents: torch.Tensor) -> torch.Tensor:
        if latents.dim() != 3 or latents.shape[-1] != self.proj_dim:
            raise ValueError(f"latents must be (B, K, {self.proj_dim})")
        out, _ = self.gru(latents)
        return self.out(out)


def projector_param_count(dim: int, proj_dim: int = DEFAULT_PROJ_DIM) -> int:
    dim = _as_int(dim, "dim")
    proj_dim = _as_int(proj_dim, "proj_dim")
    if dim < 1 or proj_dim < 1:
        raise ValueError("invalid dim/proj_dim")
    # Linear(dim, proj_dim) with bias + LayerNorm(proj_dim) affine.
    return dim * proj_dim + proj_dim + 2 * proj_dim


def predictor_param_count(proj_dim: int = DEFAULT_PROJ_DIM,
                          pred_hidden: int = DEFAULT_PRED_HIDDEN) -> int:
    proj_dim = _as_int(proj_dim, "proj_dim")
    pred_hidden = _as_int(pred_hidden, "pred_hidden")
    if proj_dim < 1 or pred_hidden < 1:
        raise ValueError("invalid proj_dim/pred_hidden")
    # GRU(input=proj_dim, hidden=pred_hidden, 1 layer, bias=True):
    # 3 * (input*hidden + hidden*hidden + bias_ih + bias_hh)
    gru = 3 * (proj_dim * pred_hidden + pred_hidden * pred_hidden
               + pred_hidden + pred_hidden)
    # Linear(pred_hidden -> proj_dim) with bias.
    linear = pred_hidden * proj_dim + proj_dim
    return gru + linear


def head_param_counts(dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                      pred_hidden: int = DEFAULT_PRED_HIDDEN) -> dict:
    projector = projector_param_count(dim, proj_dim)
    predictor = predictor_param_count(proj_dim, pred_hidden)
    trainable = projector + predictor
    return {
        "trunk_dim": int(dim),
        "proj_dim": int(proj_dim),
        "pred_hidden": int(pred_hidden),
        "projector_params": int(projector),
        "predictor_params": int(predictor),
        "head_trainable_params": int(trainable),
        "ema_projector_params": int(projector),
        "head_total_params_incl_frozen": int(trainable + projector),
    }


class BlockJepaHead(nn.Module):
    """Online projector E, causal GRU predictor, frozen EMA projector E_ema.

    ``state_dict()`` contains both the trainable head (E + predictor) and the
    frozen EMA copy of E.  The EMA parameters have ``requires_grad=False`` and
    are excluded from ``trainable_parameters()`` and the head optimizer.
    """

    def __init__(self, dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                 pred_hidden: int = DEFAULT_PRED_HIDDEN):
        super().__init__()
        self.dim = _as_int(dim, "dim")
        self.proj_dim = _as_int(proj_dim, "proj_dim")
        self.pred_hidden = _as_int(pred_hidden, "pred_hidden")
        self.projector = BlockProjector(self.dim, self.proj_dim)
        self.predictor = BlockPredictor(self.proj_dim, self.pred_hidden)
        self.ema_projector = BlockProjector(self.dim, self.proj_dim)
        for param in self.ema_projector.parameters():
            param.requires_grad_(False)

    def encode_blocks(self, pooled: torch.Tensor) -> torch.Tensor:
        """Online projection ``z_k = E(m_k)``."""
        return self.projector(pooled)

    @torch.no_grad()
    def encode_target(self, pooled_next: torch.Tensor) -> torch.Tensor:
        """Stop-gradient EMA target ``z*_{k+1} = E_ema(m_{k+1})``."""
        if not isinstance(pooled_next, torch.Tensor):
            raise ValueError("pooled_next must be a tensor")
        return self.ema_projector(pooled_next.detach()).detach()

    def forward(self, pooled: torch.Tensor) -> torch.Tensor:
        """Convenience: online projection ``E(m)`` (no future token input)."""
        return self.encode_blocks(pooled)

    def predictor_forward(self, z_src: torch.Tensor) -> torch.Tensor:
        return self.predictor(z_src)

    def trainable_parameters(self) -> list[nn.Parameter]:
        return [p for p in list(self.projector.parameters())
                + list(self.predictor.parameters()) if p.requires_grad]

    def ema_parameters(self) -> list[nn.Parameter]:
        return list(self.ema_projector.parameters())

    def update_ema(self, decay: float = DEFAULT_EMA_DECAY) -> None:
        """``E_ema <- decay * E_ema + (1 - decay) * E`` (all params)."""
        ema_update(self.ema_projector, self.projector, decay=decay)

    def sync_ema_from_online(self) -> None:
        """Copy online E into E_ema (used at initialization only)."""
        with torch.no_grad():
            self.ema_projector.load_state_dict(self.projector.state_dict())
            for param in self.ema_projector.parameters():
                param.requires_grad_(False)


def init_block_head_(head: BlockJepaHead, seed: int) -> BlockJepaHead:
    """Deterministically initialize head params with a local generator.

    Online projector and predictor weights are drawn from normal(0, 0.02),
    all biases are zero, LayerNorm affine is weight=1/bias=0; the EMA
    projector is an exact copy of the online projector.  A fresh CPU
    ``torch.Generator`` seeded with ``seed`` is used; the global PyTorch RNG
    state is never consumed.
    """
    if not isinstance(head, BlockJepaHead):
        raise ValueError("head must be a BlockJepaHead")
    seed = _as_int(seed, "seed")
    if seed < 0:
        raise ValueError("seed must be >= 0")
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    with torch.no_grad():
        for name, param in head.named_parameters():
            if name.startswith("ema_projector."):
                continue
            if name.startswith(("projector.", "predictor.")):
                last = name.split(".")[-1]
                if ".norm." in name:
                    if last == "weight":
                        param.fill_(1.0)
                    elif "bias" in last:
                        param.zero_()
                    else:  # pragma: no cover - defensive
                        raise ValueError(f"unexpected norm parameter {name}")
                    continue
                if "bias" in last:
                    # Covers Linear ``.bias`` and GRU
                    # ``bias_ih_l0`` / ``bias_hh_l0`` (no RNG draws).
                    param.zero_()
                else:
                    values = torch.empty(param.shape, dtype=torch.float32,
                                         device="cpu")
                    values.normal_(mean=0.0, std=0.02, generator=generator)
                    param.copy_(values.to(dtype=param.dtype,
                                          device=param.device))
            else:  # pragma: no cover - defensive
                raise ValueError(f"unexpected head parameter {name}")
    head.sync_ema_from_online()
    return head


def build_block_head(dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                     pred_hidden: int = DEFAULT_PRED_HIDDEN,
                     seed: int = 0) -> BlockJepaHead:
    """Build and initialize a head without touching the global RNG state."""
    state = torch.random.get_rng_state()
    try:
        head = BlockJepaHead(dim=dim, proj_dim=proj_dim,
                             pred_hidden=pred_hidden)
        init_block_head_(head, seed)
        return head
    finally:
        torch.random.set_rng_state(state)


def count_trainable_params(head: nn.Module) -> int:
    seen: set[int] = set()
    total = 0
    for param in head.parameters():
        if not param.requires_grad or id(param) in seen:
            continue
        seen.add(id(param))
        total += int(param.numel())
    return total


def count_ema_params(head: nn.Module) -> int:
    seen: set[int] = set()
    total = 0
    for param in head.parameters():
        if param.requires_grad or id(param) in seen:
            continue
        seen.add(id(param))
        total += int(param.numel())
    return total


def count_all_params(head: nn.Module) -> int:
    seen: set[int] = set()
    total = 0
    for param in head.parameters():
        if id(param) in seen:
            continue
        seen.add(id(param))
        total += int(param.numel())
    return total


def block_pool_hidden(hidden: torch.Tensor,
                      block_size: int = DEFAULT_BLOCK_SIZE) -> torch.Tensor:
    """Mean-pool ``(B, T, d)`` final hidden states into ``(B, S, d)`` blocks."""
    if not torch.is_tensor(hidden) or hidden.dim() != 3:
        raise ValueError("hidden must be (B, T, d)")
    block_size = _as_int(block_size, "block_size")
    if block_size < 1:
        raise ValueError("block_size must be >= 1")
    length = int(hidden.shape[1])
    if length % block_size != 0:
        raise ValueError(
            f"sequence length {length} not divisible by block_size "
            f"{block_size}")
    blocks = length // block_size
    if blocks < 2:
        raise ValueError("need at least 2 blocks for next-block pairs")
    return hidden.reshape(hidden.shape[0], blocks, block_size,
                          hidden.shape[2]).mean(dim=2)


def block_has_eos(token_ids: torch.Tensor,
                  block_size: int = DEFAULT_BLOCK_SIZE,
                  eos_id: int = END_ID) -> torch.Tensor:
    """Boolean ``(B, S)``: block k contains ``eos_id`` anywhere."""
    if not torch.is_tensor(token_ids):
        raise ValueError("token_ids must be a tensor")
    if token_ids.dim() != 2:
        raise ValueError("token_ids must be (B, T)")
    if token_ids.dtype.is_floating_point:
        raise ValueError("token_ids must be integer")
    block_size = _as_int(block_size, "block_size")
    eos_id = _as_int(eos_id, "eos_id")
    if block_size < 1 or eos_id < 0:
        raise ValueError("block_size must be >= 1 and eos_id >= 0")
    length = int(token_ids.shape[1])
    if length % block_size != 0:
        raise ValueError(
            f"token length {length} not divisible by block_size {block_size}")
    blocks = length // block_size
    if blocks < 2:
        raise ValueError("need at least 2 blocks for next-block pairs")
    return (token_ids.reshape(token_ids.shape[0], blocks, block_size)
            == eos_id).any(dim=2)


def block_pair_valid_mask(token_ids: torch.Tensor,
                          block_size: int = DEFAULT_BLOCK_SIZE,
                          eos_id: int = END_ID) -> torch.Tensor:
    """Boolean ``(B, S-1)`` mask of valid next-block pairs ``(k -> k+1)``.

    Pair ``k`` is valid iff block ``k`` and block ``k+1`` both contain no
    ``eos_id`` (both blocks of the pair must be EOS-free).
    """
    has_eos = block_has_eos(token_ids, block_size=block_size, eos_id=eos_id)
    return (~has_eos[:, :-1]) & (~has_eos[:, 1:])


def _sigreg_directions(dim: int, device, dtype) -> torch.Tensor:
    return random_directions(dim, count=SIGREG_DIRECTIONS,
                             seed=SIGREG_DIRECTION_SEED).to(
                                 device=device, dtype=dtype)


def _empty_loss(reference: torch.Tensor) -> torch.Tensor:
    return reference.sum() * 0.0


def block_jepa_loss(hidden: torch.Tensor, token_ids: torch.Tensor, *,
                    head: BlockJepaHead,
                    variant: str = "block_dyn",
                    block_size: int = DEFAULT_BLOCK_SIZE,
                    eos_id: int = END_ID,
                    jepa_weight: float = DEFAULT_JEPA_WEIGHT,
                    sigreg_weight: float = DEFAULT_SIGREG_WEIGHT,
                    distance_beta: float = DEFAULT_BETA) -> dict:
    """Masked BlockLatent-JEPA loss terms and diagnostics.

    Parameters
    ----------
    hidden : (B, T, d) tensor
        Final normalized hidden states ``h = model.ln(trunk(x))``.
    token_ids : (B, T) integer tensor
        Input tokens ``x`` whose hidden states are ``hidden``.  The mask uses
        ``token_ids`` only to exclude blocks containing ``END_ID``; no token
        ids/embeddings are fed to E or the GRU predictor.
    head : BlockJepaHead
        Online projector + GRU predictor + frozen EMA projector.
    variant : {"block_dyn", "block_perm"}
        ``block_dyn`` predicts the next block's EMA-projected latent;
        ``block_perm`` pairs the same prediction/mask with target row
        ``(b + 1) % B`` (same mask/params/loss profile).
    jepa_weight, sigreg_weight : float
        Weights used to assemble ``aux_loss = jepa_weight * block_loss +
        sigreg_weight * sigreg_loss`` (frozen Stage 0: 1.0 and 0.1).
    distance_beta : float
        SmoothL1 beta (frozen: 1.0).

    Returns
    -------
    dict
        Raw differentiable loss parts (``block_loss``, ``sigreg_loss``,
        ``aux_loss``), detached diagnostics (``copy_loss``,
        ``prediction_gain``, ``valid_pairs``, ``candidate_pairs``) and valid
        flattened tensors ``prediction`` (keeps graph), ``target``/``source``
        (detached), plus ``target_requires_grad`` and ``mask``.
    """
    if variant not in _BLOCK_VARIANTS:
        raise ValueError(f"unknown block variant {variant!r}")
    if not isinstance(head, BlockJepaHead):
        raise ValueError("block_jepa_loss requires a BlockJepaHead")
    if not torch.is_tensor(hidden) or hidden.dim() != 3:
        raise ValueError("hidden must be a (B, T, d) tensor")
    if not torch.is_tensor(token_ids) or token_ids.dim() != 2:
        raise ValueError("token_ids must be a (B, T) tensor")
    if token_ids.dtype.is_floating_point:
        raise ValueError("token_ids must be integer")
    if token_ids.shape != hidden.shape[:2]:
        raise ValueError("token_ids (B, T) must match hidden (B, T)")
    if token_ids.device != hidden.device:
        raise ValueError("token_ids and hidden must be on the same device")
    if int(hidden.shape[-1]) != head.dim:
        raise ValueError(f"hidden dim {hidden.shape[-1]} != head.dim "
                         f"{head.dim}")
    block_size = _as_int(block_size, "block_size")
    eos_id = _as_int(eos_id, "eos_id")
    jepa_weight = _as_positive_float(jepa_weight, "jepa_weight")
    sigreg_weight = _as_positive_float(sigreg_weight, "sigreg_weight")
    distance_beta = _as_positive_float(distance_beta, "distance_beta")
    if distance_beta <= 0:
        raise ValueError("distance_beta must be > 0")
    if not torch.is_grad_enabled() and hidden.requires_grad:
        # No-op guard: callers may use no_grad for probes; loss remains valid.
        pass
    hidden_f = hidden.float()
    pooled = block_pool_hidden(hidden_f, block_size)
    batch, blocks, _dim = pooled.shape
    # Online projector applies only to source blocks 0..S-2; predictor is
    # block-causal (GRU over z_0..z_{S-2}) and outputs predictions for
    # blocks 1..S-1.  No future token ids/embeddings are inputs.
    z_src = head.encode_blocks(pooled[:, :-1])
    prediction_all = head.predictor_forward(z_src)
    # Target: stop-gradient EMA projection of next blocks S-1 pairs.
    target_all = head.encode_target(pooled[:, 1:])
    if variant == "block_perm":
        target_all = torch.roll(target_all, shifts=-1, dims=0)
    assert not target_all.requires_grad
    target_requires_grad = bool(target_all.requires_grad)
    mask = block_pair_valid_mask(token_ids, block_size=block_size,
                                 eos_id=eos_id)
    flat_mask = mask.reshape(-1)
    valid_pairs = int(flat_mask.sum().item())
    candidate_pairs = int(batch * (blocks - 1))
    proj_dim = head.proj_dim
    pred_flat = prediction_all.reshape(-1, proj_dim)
    target_flat = target_all.reshape(-1, proj_dim)
    source_flat = z_src.detach().reshape(-1, proj_dim)
    pred_valid = pred_flat[flat_mask]
    target_valid = target_flat[flat_mask]
    source_valid = source_flat[flat_mask]
    if valid_pairs > 0:
        pred_f = pred_valid.float()
        target_f = target_valid.float()
        source_f = source_valid.float()
        block_loss = F.smooth_l1_loss(
            pred_f, target_f, beta=float(distance_beta), reduction="mean")
        with torch.no_grad():
            copy_loss_t = F.smooth_l1_loss(
                source_f, target_f, beta=float(distance_beta),
                reduction="mean")
        copy_loss = float(copy_loss_t.item())
        block_value = float(block_loss.detach().item())
        prediction_gain = ((1.0 - block_value / copy_loss)
                           if copy_loss > 0.0 else None)
        sigreg_loss = sigreg(
            pred_f, _sigreg_directions(proj_dim, pred_f.device, pred_f.dtype),
            knots=SIGREG_KNOTS, t_max=SIGREG_T_MAX)
    else:
        block_loss = _empty_loss(prediction_all)
        sigreg_loss = _empty_loss(prediction_all)
        copy_loss = None
        prediction_gain = None
    aux_loss = jepa_weight * block_loss + sigreg_weight * sigreg_loss
    return {
        "variant": variant,
        "eos_id": eos_id,
        "block_size": block_size,
        "num_blocks": int(blocks),
        "head_trainable_params": count_trainable_params(head),
        "block_loss": block_loss,
        "sigreg_loss": sigreg_loss,
        "aux_loss": aux_loss,
        "copy_loss": copy_loss,
        "prediction_gain": prediction_gain,
        "valid_pairs": valid_pairs,
        "candidate_pairs": candidate_pairs,
        "target_requires_grad": target_requires_grad,
        "mask": mask.detach(),
        "prediction": pred_valid,
        "target": target_valid,
        "source": source_valid,
    }


def _as_window_tensor(windows, device) -> torch.Tensor:
    if torch.is_tensor(windows):
        tensor = windows.detach().to(dtype=torch.long, device=device)
    else:
        tensor = torch.as_tensor(windows, dtype=torch.long, device=device)
    if tensor.dim() != 2:
        raise ValueError("windows must be a 2-D array/tensor (B, seq+1)")
    if tensor.shape[0] < 1 or tensor.shape[1] < 3:
        raise ValueError("windows need B >= 1 and seq >= 2")
    return tensor


@torch.no_grad()
def block_probe_terms(model, head: BlockJepaHead | None, windows, *,
                      eos_id: int = END_ID,
                      block_size: int = DEFAULT_BLOCK_SIZE,
                      device=None, batch_size: int = 8) -> dict:
    """Collect valid block-pair predictions/targets over ``windows``.

    Uses ``model.forward_with_hidden(x)`` on ``x = windows[:, :-1]`` and the
    truthful next-block pairing (``variant="block_dyn"``) regardless of which
    arm trained the head.  Windows are processed in chunks to bound peak
    memory.  Returns detached CPU tensors and pair counts.
    """
    if head is None:
        raise ValueError("block_probe_terms requires a head")
    if not isinstance(head, BlockJepaHead):
        raise ValueError("head must be a BlockJepaHead")
    if not hasattr(model, "forward_with_hidden"):
        raise ValueError("model must provide forward_with_hidden(x)")
    model_was_training = model.training
    model.eval()
    try:
        dev = (torch.device(device) if device is not None
               else next(model.parameters()).device)
        window_t = _as_window_tensor(windows, dev)
        batch_size = max(1, _as_int(batch_size, "batch_size"))
        preds: list[torch.Tensor] = []
        targets: list[torch.Tensor] = []
        sources: list[torch.Tensor] = []
        valid_total = 0
        candidate_total = 0
        n_windows = int(window_t.shape[0])
        for start in range(0, n_windows, batch_size):
            chunk = window_t[start:start + batch_size]
            x = chunk[:, :-1]
            _, hidden = model.forward_with_hidden(x)
            terms = block_jepa_loss(
                hidden.float(), x, head=head, variant="block_dyn",
                block_size=block_size, eos_id=eos_id)
            valid_total += int(terms["valid_pairs"])
            candidate_total += int(terms["candidate_pairs"])
            if int(terms["valid_pairs"]) > 0:
                preds.append(terms["prediction"].detach().float().cpu())
                targets.append(terms["target"].detach().float().cpu())
                sources.append(terms["source"].detach().float().cpu())
        if valid_total <= 0:
            raise ValueError("probe windows contain no valid block pairs")
        pred = torch.cat(preds, dim=0)
        target = torch.cat(targets, dim=0)
        source = torch.cat(sources, dim=0)
        return {
            "prediction": pred,
            "target": target,
            "source": source,
            "valid_pairs": int(valid_total),
            "candidate_pairs": int(candidate_total),
            "n_windows": n_windows,
            "seq": int(window_t.shape[1]) - 1,
            "block_size": int(block_size),
            "num_blocks": int((window_t.shape[1] - 1) // block_size),
            "eos_id": int(eos_id),
        }
    finally:
        if model_was_training:
            model.train()


@torch.no_grad()
def block_mechanism_probe(model, head: BlockJepaHead | None, windows, *,
                          eos_id: int = END_ID,
                          block_size: int = DEFAULT_BLOCK_SIZE,
                          device=None, batch_size: int = 8) -> dict:
    """BlockLatent-JEPA health and block prediction-gain probe.

    Computes collapse metrics for predicted and target 64-d block latents
    (``effective_rank``, ``energy_fraction``, ``mean_cosine``), SmoothL1 block
    prediction loss vs the copy baseline (current block latent ``z_k`` as the
    prediction of target ``z*_{k+1}``) and ``prediction_gain = 1 -
    L_block / L_copy`` on all valid EOS-free next-block pairs.
    """
    if head is None:
        raise ValueError("block_mechanism_probe requires a head")
    terms = block_probe_terms(
        model, head, windows, eos_id=eos_id, block_size=block_size,
        device=device, batch_size=batch_size)
    pred = terms["prediction"]
    target = terms["target"]
    source = terms["source"]
    if pred.shape != target.shape or pred.shape != source.shape or \
            pred.dim() != 2 or pred.shape[0] != terms["valid_pairs"]:
        raise ValueError("probe tensors have inconsistent shapes")
    block_loss = F.smooth_l1_loss(
        pred.float(), target.float(), beta=float(DEFAULT_BETA),
        reduction="mean")
    copy_loss = F.smooth_l1_loss(
        source.float(), target.float(), beta=float(DEFAULT_BETA),
        reduction="mean")
    block_value = float(block_loss.item())
    copy_value = float(copy_loss.item())
    gain = (1.0 - block_value / copy_value) if copy_value > 0.0 else None
    pred_health = collapse_metrics(pred)
    target_health = collapse_metrics(target)
    directions = _sigreg_directions(pred.shape[1], pred.device, pred.dtype)
    sig = float(sigreg(pred.float(), directions, knots=SIGREG_KNOTS,
                       t_max=SIGREG_T_MAX).item())
    return {
        "schema": "atomzero.jepa_block.probe.v1",
        "n_windows": terms["n_windows"],
        "seq": terms["seq"],
        "eos_id": int(eos_id),
        "block_size": int(block_size),
        "num_blocks": terms["num_blocks"],
        "next_block_pairs": int(terms["num_blocks"] - 1),
        "candidate_pairs": terms["candidate_pairs"],
        "valid_pairs": terms["valid_pairs"],
        "valid_transitions": terms["valid_pairs"],
        "latent_dim": int(pred.shape[1]),
        "block_loss": block_value,
        "latent_loss": block_value,
        "copy_loss": copy_value,
        "prediction_gain": gain,
        "sigreg_loss": sig,
        "pred": pred_health,
        "target": target_health,
        "pred_samples": pred_health["samples"],
        "pred_dim": pred_health["dim"],
        "pred_effective_rank": pred_health["effective_rank"],
        "pred_energy_fraction": pred_health["energy_fraction"],
        "pred_mean_cosine": pred_health["mean_cosine"],
        "target_samples": target_health["samples"],
        "target_dim": target_health["dim"],
        "target_effective_rank": target_health["effective_rank"],
        "target_energy_fraction": target_health["energy_fraction"],
        "target_mean_cosine": target_health["mean_cosine"],
    }


@torch.no_grad()
def trunk_hidden_rank_probe(model, windows, *, eos_id: int = END_ID,
                            device=None, batch_size: int = 8) -> dict:
    """Final-hidden state rank/energy probe on ``h = model.ln(trunk(x))``.

    Collects final normalized hidden states at non-EOS token positions of
    ``x = windows[:, :-1]`` across all windows (chunked to bound memory) and
    reports ``collapse_metrics`` (effective rank, energy fraction, mean
    cosine).  This is the trunk hidden-rank preservation diagnostic.
    """
    if not hasattr(model, "forward_with_hidden"):
        raise ValueError("model must provide forward_with_hidden(x)")
    model_was_training = model.training
    model.eval()
    try:
        dev = (torch.device(device) if device is not None
               else next(model.parameters()).device)
        window_t = _as_window_tensor(windows, dev)
        batch_size = max(1, _as_int(batch_size, "batch_size"))
        chunks: list[torch.Tensor] = []
        n_windows = int(window_t.shape[0])
        for start in range(0, n_windows, batch_size):
            chunk = window_t[start:start + batch_size]
            x = chunk[:, :-1]
            _, hidden = model.forward_with_hidden(x)
            hidden_f = hidden.detach().float()
            keep = (x != int(eos_id))
            if bool(keep.any().item()):
                chunks.append(hidden_f[keep].cpu())
        if not chunks:
            raise ValueError("probe windows contain no non-EOS token positions")
        samples = torch.cat(chunks, dim=0)
        metrics = collapse_metrics(samples)
        return {
            "schema": "atomzero.jepa_block.hidden_rank.v1",
            "n_windows": n_windows,
            "seq": int(window_t.shape[1]) - 1,
            "eos_id": int(eos_id),
            "sample_rule": "non-EOS token positions of x=window[:, :-1]",
            "samples": int(metrics["samples"]),
            "dim": int(metrics["dim"]),
            "effective_rank": float(metrics["effective_rank"]),
            "energy_fraction": float(metrics["energy_fraction"]),
            "mean_cosine": float(metrics["mean_cosine"]),
        }
    finally:
        if model_was_training:
            model.train()
