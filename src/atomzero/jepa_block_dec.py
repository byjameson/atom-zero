"""Latent-Coupled BlockLatent-JEPA (Round21, LC-BLJ): training-only
block-latent prediction with a light next-block token decoder.

This module is the additive Round21 sibling of the frozen Round20
``atomzero.jepa_block`` module (byte-identical, never modified).  It keeps the
Round20 BLJ backbone:

* fixed 32-token block mean-pool of the final normalized hidden state
  ``h = model.ln(trunk(x))`` into ``m_k`` (no parameters);
* online projector ``E = Linear(384 -> 64) + LayerNorm(64)`` (24,768
  trainable params for P15) and a frozen EMA copy ``E_ema`` (decay 0.996,
  24,768 params, updated after every optimizer step);
* block-causal predictor ``GRU(64 -> 64) + Linear(64 -> 64)`` (29,120
  trainable params) over ``z_k = E(m_k)`` for ``k = 0..S-2``;
* stop-gradient target ``z*_{k+1} = stopgrad(E_ema(m_{k+1}))`` with the
  Round20 EOS-pair mask (pair ``(k, k+1)`` valid iff both input blocks are
  EOS-free);
* ``L_block = mean_valid SmoothL1(pred_{k+1}, stopgrad(z*_{k+1}), beta=1.0)``
  and ``SIGReg`` (256 directions, seed 0, 17 knots, ``t_max = 3.0``) on the
  flattened valid predicted block latents.

Round21 adds one training-only component: a light linear decoder
``D: R^64 -> R^384`` (Linear(64 -> 384, bias), **24,960 trainable params**)
whose output is projected onto the frozen vocabulary basis with the tied token
embedding::

    logits_D(pred_{k+1}) = F.linear(D(pred_{k+1}), tok_weight.detach())

``tok_weight`` is detached (and this module always detaches it defensively),
the decoder owns **no embedding parameters**, and the head consumes no future
token ids or token embeddings as inputs.  The decoder loss is the next-block
bag-of-tokens cross entropy: for every valid pair ``(b, k)`` the single
``V=8192`` logit distribution is scored against the 32 EOS-free token ids of
the next block ``x[b, 32(k+1):32(k+2)]`` (labels only), averaged over valid
pairs and all 32 target tokens::

    L_dec_bag = mean_valid( mean_{j=0..31} -log softmax(logits_D)[target_{k+1,j}] )

The total objective is::

    L = CE + 1.0 * L_block + 0.1 * SIGReg(pred_valid) + 0.1 * L_dec_bag

``lc_perm`` keeps the same head/parameters/mask/loss profile as ``lc_dyn`` but
takes both the next-block EMA target and the decoder bag target from batch row
``(b+1) % B`` while the valid mask stays on row ``b`` (matching Round20
``block_perm`` semantics; ``B=1`` wraps to itself).

Parameter budget for P15 (dim=384, proj_dim=64, pred_hidden=64):

* online projector E: 24,768 trainable
* GRU predictor + output Linear: 24,960 + 4,160 = 29,120 trainable
* light decoder D: 384*64 + 384 = 24,960 trainable
* trainable LC head total: 78,848 (+0.572% of the 13,791,401 trunk)
* frozen EMA projector: 24,768
* total trainable: 13,870,249; all extra incl. frozen EMA: 103,616 (+0.751%)

This module is additive and default-off: importing it changes no model,
state_dict, optimizer or RNG state.  ``build_block_dec_head`` preserves the
global PyTorch RNG state and initializes from a separate seeded generator so
the trunk initialization is bit-identical across all arms for the same seed.
"""
from __future__ import annotations

import math
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.jepa import collapse_metrics, ema_update, random_directions, sigreg
from atomzero.jepa_block import (
    DEFAULT_BETA,
    DEFAULT_BLOCK_SIZE,
    DEFAULT_EMA_DECAY,
    DEFAULT_JEPA_WEIGHT,
    DEFAULT_PRED_HIDDEN,
    DEFAULT_PROJ_DIM,
    DEFAULT_SIGREG_WEIGHT,
    END_ID,
    JEPA_HEAD_SEED_OFFSET,
    SIGREG_DIRECTIONS,
    SIGREG_DIRECTION_SEED,
    SIGREG_KNOTS,
    SIGREG_T_MAX,
    BlockJepaHead,
    BlockPredictor,
    BlockProjector,
    block_has_eos,
    block_pair_valid_mask,
    block_pool_hidden,
    count_all_params,
    count_ema_params,
    count_trainable_params,
    trunk_hidden_rank_probe,
)

__all__ = [
    "END_ID",
    "DEFAULT_BLOCK_SIZE",
    "DEFAULT_PROJ_DIM",
    "DEFAULT_PRED_HIDDEN",
    "DEFAULT_BETA",
    "DEFAULT_JEPA_WEIGHT",
    "DEFAULT_SIGREG_WEIGHT",
    "DEFAULT_EMA_DECAY",
    "DEFAULT_DEC_WEIGHT",
    "SIGREG_DIRECTIONS",
    "SIGREG_KNOTS",
    "SIGREG_T_MAX",
    "SIGREG_DIRECTION_SEED",
    "JEPA_HEAD_SEED_OFFSET",
    "P15_TRUNK_PARAMS",
    "P15_PROJECTOR_PARAMS",
    "P15_PREDICTOR_PARAMS",
    "P15_DECODER_PARAMS",
    "P15_LC_HEAD_TRAINABLE_PARAMS",
    "P15_LC_EMA_PARAMS",
    "P15_LC_TOTAL_TRAINABLE_PARAMS",
    "P15_LC_EXTRA_PARAMS_INCL_FROZEN",
    "P15_BLJ_HEAD_TRAINABLE_PARAMS",
    "P15_BLJ_TOTAL_TRAINABLE_PARAMS",
    "P15_BLJ_EXTRA_PARAMS_INCL_FROZEN",
    "BlockTokenDecoder",
    "BlockJepaDecHead",
    "decoder_param_count",
    "head_dec_param_counts",
    "build_block_dec_head",
    "init_block_dec_head_",
    "count_trainable_params",
    "count_ema_params",
    "count_all_params",
    "block_pool_hidden",
    "block_has_eos",
    "block_pair_valid_mask",
    "block_dec_jepa_loss",
    "block_dec_probe_bundle",
    "block_dec_mechanism_probe",
    "decoder_mechanism_probe",
    "trunk_hidden_rank_probe",
]

DEFAULT_DEC_WEIGHT = 0.1
DEFAULT_DECODER_RIDGE = 0.01

# Exact frozen P15 parameter counts (Round21 LC-BLJ).
P15_TRUNK_PARAMS = 13_791_401
P15_PROJECTOR_PARAMS = 24_768
P15_PREDICTOR_PARAMS = 29_120
P15_DECODER_PARAMS = 24_960
P15_LC_HEAD_TRAINABLE_PARAMS = 78_848
P15_LC_EMA_PARAMS = 24_768
P15_LC_TOTAL_TRAINABLE_PARAMS = 13_870_249
P15_LC_EXTRA_PARAMS_INCL_FROZEN = 103_616
P15_BLJ_HEAD_TRAINABLE_PARAMS = 53_888
P15_BLJ_TOTAL_TRAINABLE_PARAMS = 13_845_289
P15_BLJ_EXTRA_PARAMS_INCL_FROZEN = 78_656

_LC_VARIANTS = ("lc_dyn", "lc_perm")


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return int(value)


def _as_nonneg_float(value: Any, name: str) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))):
        raise ValueError(f"{name} must be a finite number")
    value = float(value)
    if value < 0:
        raise ValueError(f"{name} must be >= 0")
    return value


def _as_pos_float(value: Any, name: str) -> float:
    value = _as_nonneg_float(value, name)
    if value <= 0:
        raise ValueError(f"{name} must be > 0")
    return value


class BlockTokenDecoder(nn.Module):
    """Light next-block token decoder ``Linear(proj_dim -> dim, bias)``.

    It owns no embedding parameters.  Vocabulary logits are produced by
    ``F.linear(decoder(pred), tok_weight.detach())`` in
    :meth:`BlockJepaDecHead.decoder_logits`.
    """

    def __init__(self, proj_dim: int = DEFAULT_PROJ_DIM, dim: int = 384):
        super().__init__()
        proj_dim = _as_int(proj_dim, "proj_dim")
        dim = _as_int(dim, "dim")
        if proj_dim < 1 or dim < 1:
            raise ValueError("proj_dim and dim must be >= 1")
        self.proj_dim = proj_dim
        self.dim = dim
        self.linear = nn.Linear(proj_dim, dim)

    def forward(self, latent: torch.Tensor) -> torch.Tensor:
        if not torch.is_tensor(latent):
            raise ValueError("latent must be a tensor")
        if latent.dim() < 1 or latent.shape[-1] != self.proj_dim:
            raise ValueError(f"latent must end with dim {self.proj_dim}")
        return self.linear(latent)


def decoder_param_count(dim: int, proj_dim: int = DEFAULT_PROJ_DIM) -> int:
    dim = _as_int(dim, "dim")
    proj_dim = _as_int(proj_dim, "proj_dim")
    if dim < 1 or proj_dim < 1:
        raise ValueError("invalid dim/proj_dim")
    return dim * proj_dim + dim


class BlockJepaDecHead(nn.Module):
    """Online projector E, GRU predictor, light decoder D, frozen EMA E_ema.

    ``state_dict()`` contains ``projector.*``, ``predictor.*``, ``decoder.*``
    (trainable) and ``ema_projector.*`` (frozen).  No token embedding lives
    here; the decoder vocabulary projection always detaches the trunk's tied
    token embedding.
    """

    def __init__(self, dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                 pred_hidden: int = DEFAULT_PRED_HIDDEN):
        super().__init__()
        self.dim = _as_int(dim, "dim")
        self.proj_dim = _as_int(proj_dim, "proj_dim")
        self.pred_hidden = _as_int(pred_hidden, "pred_hidden")
        if self.dim < 1 or self.proj_dim < 1 or self.pred_hidden < 1:
            raise ValueError("dim/proj_dim/pred_hidden must be >= 1")
        self.projector = BlockProjector(self.dim, self.proj_dim)
        self.predictor = BlockPredictor(self.proj_dim, self.pred_hidden)
        self.decoder = BlockTokenDecoder(self.proj_dim, self.dim)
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
        return self.encode_blocks(pooled)

    def predictor_forward(self, z_src: torch.Tensor) -> torch.Tensor:
        return self.predictor(z_src)

    def decoder_project(self, latent: torch.Tensor) -> torch.Tensor:
        """Map a 64-d latent to the 384-d vocabulary basis (no vocab yet)."""
        return self.decoder(latent)

    def decoder_logits(self, pred: torch.Tensor, tok_weight: torch.Tensor
                       ) -> torch.Tensor:
        """``F.linear(D(pred), tok_weight.detach())``; no embedding gradient."""
        if not isinstance(pred, torch.Tensor) or pred.dim() < 1:
            raise ValueError("pred must be a tensor")
        if int(pred.shape[-1]) != self.proj_dim:
            raise ValueError(
                f"pred last dim {pred.shape[-1]} != proj_dim {self.proj_dim}")
        if not isinstance(tok_weight, torch.Tensor) or tok_weight.dim() != 2:
            raise ValueError("tok_weight must be a (vocab, dim) tensor")
        if int(tok_weight.shape[1]) != self.dim:
            raise ValueError(
                f"tok_weight dim {tok_weight.shape[1]} != head dim {self.dim}")
        if int(tok_weight.shape[0]) < 5:
            raise ValueError("tok_weight vocab must be >= 5 for top-k probes")
        if tok_weight.is_floating_point() is False:
            raise ValueError("tok_weight must be floating point")
        # Always detach defensively: auxiliary decoder gradient must never
        # reach the tied token embedding.
        weight = tok_weight.detach()
        if weight.dtype != pred.dtype:
            weight = weight.to(dtype=pred.dtype)
        return F.linear(self.decoder(pred), weight)

    def trainable_parameters(self) -> list[nn.Parameter]:
        return [p for p in list(self.projector.parameters())
                + list(self.predictor.parameters())
                + list(self.decoder.parameters()) if p.requires_grad]

    def ema_parameters(self) -> list[nn.Parameter]:
        return list(self.ema_projector.parameters())

    def update_ema(self, decay: float = DEFAULT_EMA_DECAY) -> None:
        ema_update(self.ema_projector, self.projector, decay=decay)

    def sync_ema_from_online(self) -> None:
        with torch.no_grad():
            self.ema_projector.load_state_dict(self.projector.state_dict())
            for param in self.ema_projector.parameters():
                param.requires_grad_(False)


def head_dec_param_counts(dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                          pred_hidden: int = DEFAULT_PRED_HIDDEN) -> dict:
    projector = dim * proj_dim + proj_dim + 2 * proj_dim
    gru = 3 * (proj_dim * pred_hidden + pred_hidden * pred_hidden
               + pred_hidden + pred_hidden)
    predictor = gru + pred_hidden * proj_dim + proj_dim
    decoder = decoder_param_count(dim, proj_dim)
    trainable = projector + predictor + decoder
    return {
        "trunk_dim": int(dim),
        "proj_dim": int(proj_dim),
        "pred_hidden": int(pred_hidden),
        "projector_params": int(projector),
        "predictor_params": int(predictor),
        "decoder_params": int(decoder),
        "head_trainable_params": int(trainable),
        "ema_projector_params": int(projector),
        "head_total_params_incl_frozen": int(trainable + projector),
        "blj_head_trainable_params": int(projector + predictor),
    }


def init_block_dec_head_(head: BlockJepaDecHead, seed: int
                         ) -> BlockJepaDecHead:
    """Deterministically initialize LC head params with a local generator.

    Online projector, predictor and decoder weights are drawn from
    normal(0, 0.02) in ``named_parameters`` order; all biases (Linear bias,
    decoder bias, GRU ``bias_ih_l0``/``bias_hh_l0``) are exactly zero and
    LayerNorm affine is weight=1/bias=0.  Zero/fill operations never draw
    from the RNG.  The EMA projector is an exact copy of the online projector.
    A fresh CPU ``torch.Generator`` seeded with ``seed`` is used; the global
    PyTorch RNG state is never consumed.
    """
    if not isinstance(head, BlockJepaDecHead):
        raise ValueError("head must be a BlockJepaDecHead")
    seed = _as_int(seed, "seed")
    if seed < 0:
        raise ValueError("seed must be >= 0")
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    with torch.no_grad():
        for name, param in head.named_parameters():
            if name.startswith("ema_projector."):
                continue
            if name.startswith(("projector.", "predictor.", "decoder.")):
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
                    # Covers Linear/decoder ``.bias`` and GRU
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


def build_block_dec_head(dim: int = 384, proj_dim: int = DEFAULT_PROJ_DIM,
                         pred_hidden: int = DEFAULT_PRED_HIDDEN,
                         seed: int = 0) -> BlockJepaDecHead:
    """Build and initialize an LC head without touching global RNG state."""
    state = torch.random.get_rng_state()
    try:
        head = BlockJepaDecHead(dim=dim, proj_dim=proj_dim,
                                pred_hidden=pred_hidden)
        init_block_dec_head_(head, seed)
        return head
    finally:
        torch.random.set_rng_state(state)


def _sigreg_directions(dim: int, device, dtype) -> torch.Tensor:
    return random_directions(dim, count=SIGREG_DIRECTIONS,
                             seed=SIGREG_DIRECTION_SEED).to(
                                 device=device, dtype=dtype)


def _empty_loss(reference: torch.Tensor) -> torch.Tensor:
    return reference.sum() * 0.0


def _block_target_ids(token_ids: torch.Tensor, blocks: int,
                      block_size: int) -> tuple[torch.Tensor, torch.Tensor]:
    """Return truthful and row-permuted ``(B, S-1, K)`` next-block ids."""
    if int(token_ids.shape[1]) != blocks * block_size:
        raise ValueError("token length does not match blocks * block_size")
    block_ids = token_ids.reshape(int(token_ids.shape[0]), blocks,
                                  block_size)
    truth = block_ids[:, 1:, :]
    perm = torch.roll(truth, shifts=-1, dims=0)
    return truth, perm


def block_dec_jepa_loss(hidden: torch.Tensor, token_ids: torch.Tensor, *,
                        head: BlockJepaDecHead,
                        tok_weight: torch.Tensor,
                        variant: str = "lc_dyn",
                        block_size: int = DEFAULT_BLOCK_SIZE,
                        eos_id: int = END_ID,
                        jepa_weight: float = DEFAULT_JEPA_WEIGHT,
                        sigreg_weight: float = DEFAULT_SIGREG_WEIGHT,
                        dec_weight: float = DEFAULT_DEC_WEIGHT,
                        distance_beta: float = DEFAULT_BETA) -> dict:
    """Masked LC-BLJ loss terms and diagnostics.

    ``variant`` is ``"lc_dyn"`` (truthful next-block EMA and bag targets) or
    ``"lc_perm"`` (both targets rolled to batch row ``(b+1) % B``; valid mask
    stays on row ``b``).

    Returns differentiable loss tensors (``block_loss``, ``sigreg_loss``,
    ``decoder_ce`` raw L_dec_bag, ``decoder_loss`` weighted ``dec_weight *
    decoder_ce``, ``aux_loss``) plus detached diagnostics (``copy_loss``,
    ``prediction_gain``, ``decoder_perm_ce`` for the opposite pairing,
    ``decoder_top1`` against the arm's optimized bag target,
    ``decoder_target_entropy`` in nats, valid/candidate pair counts) and valid
    flattened tensors.
    """
    if variant not in _LC_VARIANTS:
        raise ValueError(f"unknown LC-BLJ variant {variant!r}")
    if not isinstance(head, BlockJepaDecHead):
        raise ValueError("block_dec_jepa_loss requires a BlockJepaDecHead")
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
    if not torch.is_tensor(tok_weight) or tok_weight.dim() != 2 or \
            int(tok_weight.shape[1]) != head.dim or \
            int(tok_weight.shape[0]) < 5:
        raise ValueError("tok_weight must be (vocab>=5, head.dim)")
    block_size = _as_int(block_size, "block_size")
    eos_id = _as_int(eos_id, "eos_id")
    jepa_weight = _as_nonneg_float(jepa_weight, "jepa_weight")
    sigreg_weight = _as_nonneg_float(sigreg_weight, "sigreg_weight")
    dec_weight = _as_nonneg_float(dec_weight, "dec_weight")
    distance_beta = _as_pos_float(distance_beta, "distance_beta")
    if block_size < 1 or eos_id < 0:
        raise ValueError("invalid block_size/eos_id")

    hidden_f = hidden.float()
    pooled = block_pool_hidden(hidden_f, block_size)
    batch, blocks, _dim = pooled.shape
    z_src = head.encode_blocks(pooled[:, :-1])
    prediction_all = head.predictor_forward(z_src)
    target_true_all = head.encode_target(pooled[:, 1:])
    if variant == "lc_perm":
        target_all = torch.roll(target_true_all, shifts=-1, dims=0)
    else:
        target_all = target_true_all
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

    truth_ids_all, perm_ids_all = _block_target_ids(
        token_ids.long(), blocks, block_size)
    if variant == "lc_perm":
        bag_ids_all, alt_ids_all = perm_ids_all, truth_ids_all
    else:
        bag_ids_all, alt_ids_all = truth_ids_all, perm_ids_all
    flat_mask_ids = flat_mask
    bag_valid = bag_ids_all.reshape(-1, block_size)[flat_mask_ids]
    alt_valid = alt_ids_all.reshape(-1, block_size)[flat_mask_ids]
    vocab = int(tok_weight.shape[0])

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
        logits = head.decoder_logits(pred_f, tok_weight)
        log_probs = F.log_softmax(logits, dim=-1)
        bag_ids = bag_valid.to(device=logits.device, dtype=torch.long)
        alt_ids = alt_valid.to(device=logits.device, dtype=torch.long)
        nll = -log_probs.gather(1, bag_ids)
        decoder_ce = nll.mean()
        decoder_loss = float(dec_weight) * decoder_ce
        with torch.no_grad():
            logp_d = log_probs.detach()
            decoder_perm_ce = float(
                (-logp_d.gather(1, alt_ids)).mean().item())
            pred1 = logp_d.argmax(dim=-1, keepdim=True)
            decoder_top1 = float(
                (pred1 == bag_ids).float().mean().item())
            counts = torch.bincount(
                bag_ids.reshape(-1), minlength=vocab).float()
            probs = counts / counts.sum().clamp_min(1.0)
            nz = probs > 0
            decoder_target_entropy = float(
                (-(probs[nz] * probs[nz].log()).sum()).item())
    else:
        block_loss = _empty_loss(prediction_all)
        sigreg_loss = _empty_loss(prediction_all)
        decoder_ce = _empty_loss(prediction_all)
        decoder_loss = float(dec_weight) * decoder_ce
        copy_loss = None
        prediction_gain = None
        decoder_perm_ce = 0.0
        decoder_top1 = 0.0
        decoder_target_entropy = 0.0
    aux_loss = (float(jepa_weight) * block_loss
                + float(sigreg_weight) * sigreg_loss
                + decoder_loss)
    return {
        "variant": variant,
        "eos_id": eos_id,
        "block_size": block_size,
        "num_blocks": int(blocks),
        "head_trainable_params": count_trainable_params(head),
        "block_loss": block_loss,
        "sigreg_loss": sigreg_loss,
        "decoder_ce": decoder_ce,
        "decoder_loss": decoder_loss,
        "decoder_perm_ce": decoder_perm_ce,
        "decoder_top1": decoder_top1,
        "decoder_target_entropy": decoder_target_entropy,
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
        "bag_target_ids": bag_valid.detach(),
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


def _block_content_linear_probe(pred: torch.Tensor, source: torch.Tensor,
                                target_emb: torch.Tensor,
                                ridge: float = DEFAULT_DECODER_RIDGE) -> dict:
    """Non-gating deterministic ridge probe from latent to next-block mean
    token embedding (even train / odd test split)."""
    n = int(pred.shape[0])
    if n < 2:
        return {
            "schema": "atomzero.jepa_block_dec.linear_probe.v1",
            "ridge": float(ridge),
            "train_pairs": n,
            "test_pairs": 0,
            "mse_pred": None,
            "mse_source": None,
            "r2_pred": None,
            "r2_source": None,
            "gain_vs_source": None,
            "status": "insufficient_pairs",
        }
    idx = torch.arange(n)
    train_mask = (idx % 2 == 0)
    test_mask = ~train_mask
    if int(test_mask.sum()) == 0:
        train_mask = idx < max(1, n - 1)
        test_mask = ~train_mask
    p = pred.float().cpu().double()
    s = source.float().cpu().double()
    y = target_emb.float().cpu().double()

    def _fit_eval(x_in):
        xtr = torch.cat([x_in[train_mask],
                         torch.ones(int(train_mask.sum()), 1,
                                    dtype=torch.float64)], dim=1)
        ytr = y[train_mask]
        reg = torch.eye(xtr.shape[1], dtype=torch.float64) * float(ridge)
        reg[-1, -1] = 0.0  # do not regularize bias
        w = torch.linalg.solve(xtr.T @ xtr + reg, xtr.T @ ytr)
        xte = torch.cat([x_in[test_mask],
                         torch.ones(int(test_mask.sum()), 1,
                                    dtype=torch.float64)], dim=1)
        yhat = xte @ w
        yte = y[test_mask]
        return float(((yhat - yte) ** 2).mean().item())

    mse_pred = _fit_eval(p)
    mse_source = _fit_eval(s)
    yte = y[test_mask]
    var = float(((yte - yte.mean(dim=0)) ** 2).mean().item())
    r2_pred = (1.0 - mse_pred / var) if var > 0 else None
    r2_source = (1.0 - mse_source / var) if var > 0 else None
    gain = ((1.0 - mse_pred / mse_source)
            if mse_source > 0 else None)
    return {
        "schema": "atomzero.jepa_block_dec.linear_probe.v1",
        "ridge": float(ridge),
        "split": "even_valid_pairs_train_odd_test_in_window_order",
        "train_pairs": int(train_mask.sum()),
        "test_pairs": int(test_mask.sum()),
        "mse_pred": mse_pred,
        "mse_source": mse_source,
        "r2_pred": r2_pred,
        "r2_source": r2_source,
        "gain_vs_source": gain,
        "status": "ok",
    }


@torch.no_grad()
def block_dec_probe_bundle(model, head: BlockJepaDecHead | None, windows, *,
                           tok_weight: torch.Tensor | None = None,
                           eos_id: int = END_ID,
                           block_size: int = DEFAULT_BLOCK_SIZE,
                           device=None, batch_size: int = 8) -> dict:
    """Collect truthful block-latent predictions/targets and (optionally)
    decoder probe statistics over ``windows`` in one pass.

    Returns ``{"block": <R20-compatible block probe dict with raw tensors>,
    "decoder": <decoder probe dict or None>}``.  The block probe always uses
    the truthful next-block pairing regardless of which arm trained the head.
    """
    if head is None:
        raise ValueError("block_dec_probe_bundle requires a head")
    if not isinstance(head, BlockJepaDecHead):
        raise ValueError("head must be a BlockJepaDecHead")
    if not hasattr(model, "forward_with_hidden"):
        raise ValueError("model must provide forward_with_hidden(x)")
    model_was_training = model.training
    model.eval()
    try:
        dev = (torch.device(device) if device is not None
               else next(model.parameters()).device)
        window_t = _as_window_tensor(windows, dev)
        batch_size = max(1, _as_int(batch_size, "batch_size"))
        need_decoder = tok_weight is not None
        if need_decoder:
            if not torch.is_tensor(tok_weight) or tok_weight.dim() != 2 or \
                    int(tok_weight.shape[1]) != head.dim or \
                    int(tok_weight.shape[0]) < 5:
                raise ValueError("tok_weight must be (vocab>=5, head.dim)")
            vocab = int(tok_weight.shape[0])
            tok_w = tok_weight.detach().float()
        else:
            vocab = None
            tok_w = None
        preds: list[torch.Tensor] = []
        targets: list[torch.Tensor] = []
        sources: list[torch.Tensor] = []
        target_embeds: list[torch.Tensor] = []
        valid_total = 0
        candidate_total = 0
        truth_nll_sum = 0.0
        perm_nll_sum = 0.0
        top1_correct = 0
        top5_correct = 0
        token_total = 0
        pair_count = 0
        pred_entropy_sum = 0.0
        target_counts = None
        n_windows = int(window_t.shape[0])
        for start in range(0, n_windows, batch_size):
            chunk = window_t[start:start + batch_size]
            x = chunk[:, :-1]
            _, hidden = model.forward_with_hidden(x)
            pooled = block_pool_hidden(hidden.float(), block_size)
            z_src = head.encode_blocks(pooled[:, :-1])
            pred_all = head.predictor_forward(z_src)
            target_all = head.encode_target(pooled[:, 1:])
            mask = block_pair_valid_mask(x, block_size=block_size,
                                         eos_id=eos_id)
            flat_mask = mask.reshape(-1)
            valid = int(flat_mask.sum().item())
            candidate_total += int(mask.numel())
            if valid <= 0:
                continue
            batch, blocks = int(x.shape[0]), int(x.shape[1]) // block_size
            pred = pred_all.reshape(-1, head.proj_dim)[flat_mask].detach()
            target = target_all.reshape(-1, head.proj_dim)[flat_mask].detach()
            source = z_src.reshape(-1, head.proj_dim)[flat_mask].detach()
            preds.append(pred.float().cpu())
            targets.append(target.float().cpu())
            sources.append(source.float().cpu())
            valid_total += valid
            if need_decoder:
                truth_ids_all, perm_ids_all = _block_target_ids(
                    x.long(), blocks, block_size)
                truth_ids = truth_ids_all.reshape(-1, block_size)[flat_mask]
                perm_ids = perm_ids_all.reshape(-1, block_size)[flat_mask]
                truth_ids = truth_ids.to(device=pred.device, dtype=torch.long)
                perm_ids = perm_ids.to(device=pred.device, dtype=torch.long)
                logits = head.decoder_logits(pred.float(), tok_w)
                logp = F.log_softmax(logits, dim=-1)
                truth_nll_sum += float(
                    (-logp.gather(1, truth_ids)).sum().item())
                perm_nll_sum += float(
                    (-logp.gather(1, perm_ids)).sum().item())
                pred1 = logp.argmax(dim=-1, keepdim=True)
                top1_correct += int((pred1 == truth_ids).sum().item())
                top5 = logp.topk(5, dim=-1).indices
                top5_correct += int(
                    (top5.unsqueeze(1) == truth_ids.unsqueeze(2))
                    .any(dim=-1).sum().item())
                token_total += int(truth_ids.numel())
                pair_count += valid
                probs = logp.exp()
                ent = -(probs * logp).sum(dim=-1)
                pred_entropy_sum += float(ent.sum().item())
                counts = torch.bincount(
                    truth_ids.reshape(-1), minlength=int(vocab)).cpu()
                target_counts = counts if target_counts is None else \
                    target_counts + counts
                emb = tok_w.to(device=truth_ids.device)[truth_ids].mean(dim=1)
                target_embeds.append(emb.float().cpu())
        if valid_total <= 0:
            raise ValueError("probe windows contain no valid block pairs")
        pred_cat = torch.cat(preds, dim=0)
        target_cat = torch.cat(targets, dim=0)
        source_cat = torch.cat(sources, dim=0)
        block_out = {
            "prediction": pred_cat,
            "target": target_cat,
            "source": source_cat,
            "valid_pairs": int(valid_total),
            "candidate_pairs": int(candidate_total),
            "n_windows": n_windows,
            "seq": int(window_t.shape[1]) - 1,
            "block_size": int(block_size),
            "num_blocks": int((window_t.shape[1] - 1) // block_size),
            "eos_id": int(eos_id),
        }
        decoder_out = None
        if need_decoder:
            tokens_total = max(int(token_total), 1)
            uniform_ce = math.log(int(vocab))
            ce_truth = truth_nll_sum / tokens_total
            ce_perm = perm_nll_sum / tokens_total
            counts_f = target_counts.double()
            probs = counts_f / counts_f.sum().clamp_min(1.0)
            nz = probs > 0
            target_entropy = float(
                (-(probs[nz] * probs[nz].log()).sum()).item())
            pred_entropy = pred_entropy_sum / max(int(pair_count), 1)
            emb_cat = torch.cat(target_embeds, dim=0)
            decoder_out = {
                "schema": "atomzero.jepa_block_dec.decoder_probe.v1",
                "n_windows": n_windows,
                "seq": int(window_t.shape[1]) - 1,
                "block_size": int(block_size),
                "num_blocks": int((window_t.shape[1] - 1) // block_size),
                "next_block_pairs": int((window_t.shape[1] - 1)
                                        // block_size - 1),
                "candidate_pairs": int(candidate_total),
                "valid_pairs": int(valid_total),
                "latent_dim": int(head.proj_dim),
                "vocab_size": int(vocab),
                "eos_id": int(eos_id),
                "decoder_ce_truthful": float(ce_truth),
                "decoder_ce_permuted": float(ce_perm),
                "decoder_perm_ce_gap": float(ce_perm - ce_truth),
                "decoder_uniform_ce": float(uniform_ce),
                "decoder_ce_gain_vs_uniform": float(
                    1.0 - ce_truth / uniform_ce),
                "decoder_top1_accuracy": float(
                    top1_correct / tokens_total),
                "decoder_top5_accuracy": float(
                    top5_correct / tokens_total),
                "target_token_entropy": float(target_entropy),
                "prediction_entropy_mean": float(pred_entropy),
                "decoder_ce_minus_prediction_entropy": float(
                    ce_truth - pred_entropy),
                "block_content_linear_probe": _block_content_linear_probe(
                    pred_cat, source_cat, emb_cat),
            }
        return {"block": block_out, "decoder": decoder_out}
    finally:
        if model_was_training:
            model.train()


@torch.no_grad()
def block_dec_mechanism_probe(model, head: BlockJepaDecHead | None, windows,
                              *, tok_weight: torch.Tensor | None = None,
                              eos_id: int = END_ID,
                              block_size: int = DEFAULT_BLOCK_SIZE,
                              device=None, batch_size: int = 8) -> dict:
    """Round20-compatible block-latent health/prediction-gain probe for LC."""
    bundle = block_dec_probe_bundle(
        model, head, windows, tok_weight=tok_weight, eos_id=eos_id,
        block_size=block_size, device=device, batch_size=batch_size)
    terms = bundle["block"]
    pred = terms["prediction"]
    target = terms["target"]
    source = terms["source"]
    if pred.shape != target.shape or pred.shape != source.shape or \
            pred.dim() != 2 or pred.shape[0] != terms["valid_pairs"]:
        raise ValueError("probe tensors have inconsistent shapes")
    block_loss = float(F.smooth_l1_loss(
        pred.float(), target.float(), beta=float(DEFAULT_BETA),
        reduction="mean").item())
    copy_loss = float(F.smooth_l1_loss(
        source.float(), target.float(), beta=float(DEFAULT_BETA),
        reduction="mean").item())
    gain = (1.0 - block_loss / copy_loss) if copy_loss > 0.0 else None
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
        "candidate_pairs": int(terms["candidate_pairs"]),
        "valid_pairs": int(terms["valid_pairs"]),
        "valid_transitions": int(terms["valid_pairs"]),
        "latent_dim": int(pred.shape[1]),
        "block_loss": block_loss,
        "latent_loss": block_loss,
        "copy_loss": copy_loss,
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
def decoder_mechanism_probe(model, head: BlockJepaDecHead | None, windows,
                            *, tok_weight: torch.Tensor | None,
                            eos_id: int = END_ID,
                            block_size: int = DEFAULT_BLOCK_SIZE,
                            device=None, batch_size: int = 8) -> dict:
    """Decoder CE / top-k / entropy / linear-probe diagnostic for LC arms."""
    if tok_weight is None:
        raise ValueError("decoder_mechanism_probe requires tok_weight")
    bundle = block_dec_probe_bundle(
        model, head, windows, tok_weight=tok_weight, eos_id=eos_id,
        block_size=block_size, device=device, batch_size=batch_size)
    return bundle["decoder"]
