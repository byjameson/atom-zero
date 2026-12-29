"""LM-Latent-JEPA (Round19): training-only next-latent dynamics head.

This module implements the training-time auxiliary objective proposed in
``docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md`` (H1, LM-Latent-JEPA):

    h_t        = final normalized hidden state at position t (pre-LM-head)
    pred_{t+1} = h_t + MLP(LayerNorm([h_t ; e(x_{t+1})]))
    L_latent   = mean_valid SmoothL1(pred_{t+1}, stopgrad(h_{t+1}), beta=1.0)
    L_total    = CE + lambda * L_latent [+ beta * SIGReg(pred_valid)]

Design invariants enforced here:

* ``LatentDynamicsHead`` does **not** own the token embedding; it only keeps a
  non-registered reference to the trunk's tied embedding (``model.tok``) and
  uses it for the ``e(x_{t+1})`` lookup.  Its ``state_dict`` contains only head
  parameters (exact counts: dim=384/hidden=96 -> 121,920; dim=768/hidden=192
  -> 483,456).
* Valid transitions exclude the final position ``t == T-1`` and any transition
  where the current token ``x_t`` or the next token ``x_{t+1}`` is ``END_ID``
  (2 in the Atom Zero corpus).
* The target ``h_{t+1}`` is detached (stop-gradient).  For the permuted
  control variant (``variant="latent_perm"``) the target row is paired with the
  shifted batch row ``(b + 1) % B`` while the mask is still computed from row
  ``b`` so the number of valid transitions and loss profile match the primary
  arm.  For the ``sigreg_only`` control there is no head and SIGReg is applied
  to the flattened final hidden states ``h_t`` on the same valid transition
  positions, matching ``CE + beta * SIGReg(h_valid)``.
* SIGReg uses ``atomzero.jepa.sigreg`` with 256 deterministic directions
  (seed 0), 17 knots and t_max 3.0.

This module is additive and default-off: importing it changes no model,
state_dict, optimizer or RNG state.  ``build_latent_head`` preserves the
global PyTorch RNG state and initializes the head from a separate seeded
``torch.Generator`` so trunk initialization is bit-identical across arms.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.jepa import (
    collapse_metrics,
    random_directions,
    sigreg,
)

__all__ = [
    "END_ID",
    "DEFAULT_BETA",
    "SIGREG_DIRECTIONS",
    "SIGREG_KNOTS",
    "SIGREG_T_MAX",
    "SIGREG_DIRECTION_SEED",
    "JEPA_HEAD_SEED_OFFSET",
    "LatentDynamicsHead",
    "build_latent_head",
    "init_latent_head_",
    "head_param_count",
    "count_head_params",
    "count_trunk_params",
    "latent_valid_mask",
    "lm_latent_loss",
    "latent_mechanism_probe",
    "latent_health_and_gain",
    "latent_rollout_acceptance",
    "P15_TRUNK_PARAMS",
    "P15_HEAD_PARAMS",
    "P15_TOTAL_PARAMS",
    "M63_TRUNK_PARAMS",
    "M63_HEAD_PARAMS",
    "M63_TOTAL_PARAMS",
    "hash_state_dict",
]

END_ID = 2
DEFAULT_BETA = 0.1
SIGREG_DIRECTIONS = 256
SIGREG_KNOTS = 17
SIGREG_T_MAX = 3.0
SIGREG_DIRECTION_SEED = 0
JEPA_HEAD_SEED_OFFSET = 1_000_003

# Exact frozen parameter counts from the Round19 design proposal (Section 5.1).
P15_TRUNK_PARAMS = 13_791_401
P15_HEAD_PARAMS = 121_920
P15_TOTAL_PARAMS = 13_913_321
M63_TRUNK_PARAMS = 63_027_047
M63_HEAD_PARAMS = 483_456
M63_TOTAL_PARAMS = 63_510_503

_HEAD_PARAM_COUNTS = {
    (384, 96): P15_HEAD_PARAMS,
    (768, 192): M63_HEAD_PARAMS,
}
_TOTAL_PARAM_COUNTS = {
    (384, 96): P15_TOTAL_PARAMS,
    (768, 192): M63_TOTAL_PARAMS,
}
_LATENT_VARIANTS = ("latent_dyn", "latent_dyn_sigreg", "latent_perm")
_ALL_VARIANTS = ("none", "base") + _LATENT_VARIANTS + ("sigreg_only",)


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return int(value)


def hash_state_dict(state: dict) -> str:
    """Deterministic SHA-256 of a model state dict (names/dtypes/shapes/bytes).

    Keys are sorted so dict insertion order cannot change the hash.  Tensor
    bytes are taken from a contiguous CPU copy in their native dtype, so the
    hash is independent of device and storage layout.  Non-tensor entries are
    rejected to avoid silently hashing an invalid state.
    """
    if not isinstance(state, dict):
        raise ValueError("state must be a dict")
    digest = hashlib.sha256()
    for key in sorted(state):
        tensor = state[key]
        if not torch.is_tensor(tensor):
            raise ValueError(f"state[{key!r}] is not a tensor")
        t = tensor.detach().to("cpu").contiguous()
        digest.update(str(key).encode("utf-8"))
        digest.update(b"\x00")
        digest.update(str(t.dtype).encode("ascii"))
        digest.update(b"\x00")
        digest.update(repr(tuple(int(x) for x in t.shape)).encode("ascii"))
        digest.update(b"\x00")
        digest.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
        digest.update(b"\x00")
    return digest.hexdigest()


class LatentDynamicsHead(nn.Module):
    """Training-only residual latent dynamics head.

    ``z = LayerNorm([h_t ; e(x_{t+1})])`` and
    ``pred = h_t + fc3(GELU(fc2(GELU(fc1(z)))))`` with shapes
    ``2d -> hidden -> hidden -> d`` and biases on every Linear layer.  The head
    never owns token embeddings: the tied embedding is passed as a non-module
    reference so it does not appear in ``state_dict()``/``parameters()``.
    """

    def __init__(self, dim: int, hidden: int | None = None,
                 token_embedding: Any | None = None):
        super().__init__()
        dim = _as_int(dim, "dim")
        if dim < 2:
            raise ValueError("dim must be >= 2")
        if hidden is None:
            if dim % 4:
                raise ValueError(
                    "dim must be divisible by 4 when hidden is None (d/4)")
            hidden = dim // 4
        hidden = _as_int(hidden, "hidden")
        if hidden < 1:
            raise ValueError("hidden must be >= 1")
        self.dim = dim
        self.hidden = hidden
        if token_embedding is not None:
            self._validate_embedding(token_embedding)
        # Bypass nn.Module.__setattr__ so the embedding is never registered as
        # a submodule/parameter of the head.
        object.__setattr__(self, "_token_embedding", token_embedding)
        self.norm = nn.LayerNorm(2 * dim)
        self.fc1 = nn.Linear(2 * dim, hidden)
        self.fc2 = nn.Linear(hidden, hidden)
        self.fc3 = nn.Linear(hidden, dim)

    @staticmethod
    def _validate_embedding(token_embedding: Any) -> None:
        if isinstance(token_embedding, nn.Embedding):
            if int(token_embedding.embedding_dim) < 2:
                raise ValueError("token_embedding embedding_dim is invalid")
        elif torch.is_tensor(token_embedding):
            if token_embedding.dim() != 2:
                raise ValueError(
                    "token_embedding tensor must be (vocab, dim)")
        elif not callable(token_embedding):
            raise ValueError(
                "token_embedding must be an nn.Embedding, a 2D tensor or a "
                "callable")

    @property
    def token_embedding(self) -> Any | None:
        return self._token_embedding

    def embed_tokens(self, token_ids: torch.Tensor) -> torch.Tensor:
        """Look up next-token embeddings using the trunk's tied embedding."""
        emb = self._token_embedding
        if emb is None:
            raise ValueError(
                "LatentDynamicsHead has no token_embedding reference; pass "
                "precomputed next-token embeddings or build the head with "
                "token_embedding=model.tok")
        if isinstance(emb, nn.Embedding):
            if emb.embedding_dim != self.dim:
                raise ValueError(
                    f"token_embedding dim {emb.embedding_dim} != head dim "
                    f"{self.dim}")
            return emb(token_ids)
        if torch.is_tensor(emb):
            if emb.shape[-1] != self.dim:
                raise ValueError(
                    f"token_embedding dim {emb.shape[-1]} != head dim "
                    f"{self.dim}")
            return F.embedding(token_ids, emb)
        out = emb(token_ids)
        if not torch.is_tensor(out) or out.shape[-1] != self.dim:
            raise ValueError("token_embedding callable returned invalid shape")
        return out

    def forward(self, h_t: torch.Tensor,
                next_tokens: torch.Tensor) -> torch.Tensor:
        """Predict ``h_{t+1}`` from ``h_t`` and next-token ids/embeddings.

        ``next_tokens`` may be integer token ids (looked up in the referenced
        tie embedding) or floating-point embeddings with the same shape as
        ``h_t``.
        """
        if h_t.dim() != 3 or h_t.shape[-1] != self.dim:
            raise ValueError(f"h_t must be (B, T, {self.dim})")
        if next_tokens.dim() not in (2, 3):
            raise ValueError("next_tokens must be token ids (B, T) or "
                             "embeddings (B, T, dim)")
        if next_tokens.is_floating_point():
            if next_tokens.shape != h_t.shape:
                raise ValueError(
                    "next-token embeddings must have the same shape as h_t")
            e_next = next_tokens
        else:
            if next_tokens.shape != h_t.shape[:2]:
                raise ValueError(
                    "next-token ids must have shape (B, T) matching h_t")
            e_next = self.embed_tokens(next_tokens)
        dtype = self.norm.weight.dtype
        h_src = h_t.to(dtype=dtype)
        e_next = e_next.to(dtype=dtype)
        z = self.norm(torch.cat([h_src, e_next], dim=-1))
        delta = self.fc3(F.gelu(self.fc2(F.gelu(self.fc1(z)))))
        return h_src + delta


def init_latent_head_(head: LatentDynamicsHead, seed: int) -> LatentDynamicsHead:
    """Deterministically initialize head parameters with a local generator.

    Uses the same distribution family as ``TransformerLM._init`` (normal
    std=0.02 Linear weights, zero biases, LayerNorm affine weight=1/bias=0),
    but draws only from a fresh ``torch.Generator`` seeded with ``seed``; the
    global PyTorch RNG state is never consumed.
    """
    if not isinstance(head, LatentDynamicsHead):
        raise ValueError("head must be a LatentDynamicsHead")
    seed = _as_int(seed, "seed")
    if seed < 0:
        raise ValueError("seed must be >= 0")
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    with torch.no_grad():
        for name, param in head.named_parameters():
            if name.startswith("norm."):
                if name.endswith(".weight"):
                    param.fill_(1.0)
                elif name.endswith(".bias"):
                    param.zero_()
                else:  # pragma: no cover - defensive
                    raise ValueError(f"unexpected norm parameter {name}")
                continue
            if name.endswith(".bias"):
                param.zero_()
            else:
                # Draw on CPU for deterministic cross-device initialization.
                values = torch.empty(param.shape, dtype=torch.float32,
                                     device="cpu")
                values.normal_(mean=0.0, std=0.02, generator=generator)
                param.copy_(values.to(dtype=param.dtype,
                                      device=param.device))
    return head


def build_latent_head(dim: int, hidden: int | None, token_embedding: Any,
                      seed: int) -> LatentDynamicsHead:
    """Build and initialize a head without touching the global RNG state."""
    state = torch.random.get_rng_state()
    try:
        head = LatentDynamicsHead(dim=dim, hidden=hidden,
                                  token_embedding=token_embedding)
        init_latent_head_(head, seed)
        return head
    finally:
        torch.random.set_rng_state(state)


def head_param_count(dim: int, hidden: int | None = None) -> int:
    """Exact parameter count of :class:`LatentDynamicsHead` (formula)."""
    dim = _as_int(dim, "dim")
    if hidden is None:
        if dim % 4:
            raise ValueError("dim must be divisible by 4 for default hidden")
        hidden = dim // 4
    hidden = _as_int(hidden, "hidden")
    if dim < 2 or hidden < 1:
        raise ValueError("invalid dim/hidden")
    # LayerNorm(2d): 2 * 2d ; Linear(2d,H): 2d*H + H ;
    # Linear(H,H): H*H + H ; Linear(H,d): H*d + d
    return (4 * dim) + (2 * dim * hidden + hidden) + (
        hidden * hidden + hidden) + (hidden * dim + dim)


def count_head_params(head: nn.Module) -> int:
    """Count trainable parameters of a head module (unique parameters)."""
    seen: set[int] = set()
    total = 0
    for param in head.parameters():
        if id(param) in seen:
            continue
        seen.add(id(param))
        total += int(param.numel())
    return total


def count_trunk_params(model: nn.Module) -> int:
    """Count unique trainable parameters of a trunk model."""
    return count_head_params(model)


def latent_valid_mask(current_ids: torch.Tensor, next_ids: torch.Tensor,
                      eos_id: int = END_ID) -> torch.Tensor:
    """Boolean ``(B, T)`` mask of valid transitions ``(t -> t+1)``.

    Column ``t`` is true iff ``t < T-1``, ``current_ids[:, t] != eos_id`` and
    ``next_ids[:, t] != eos_id``.  The last column is always false because
    there is no ``h_{t+1}`` in the window.  ``next_ids[:, t]`` is the token at
    position ``t+1`` (``y[:, t]`` in the trainer).
    """
    if not torch.is_tensor(current_ids) or not torch.is_tensor(next_ids):
        raise ValueError("current_ids and next_ids must be tensors")
    if current_ids.dim() != 2 or next_ids.dim() != 2:
        raise ValueError("current_ids and next_ids must be 2-D (B, T)")
    if current_ids.shape != next_ids.shape:
        raise ValueError("current_ids and next_ids shapes must match")
    if current_ids.dtype.is_floating_point or next_ids.dtype.is_floating_point:
        raise ValueError("token ids must be integer tensors")
    if current_ids.shape[1] < 2:
        raise ValueError("need at least 2 positions for a transition")
    eos_id = _as_int(eos_id, "eos_id")
    if eos_id < 0:
        raise ValueError("eos_id must be >= 0")
    mask = torch.ones(current_ids.shape, dtype=torch.bool,
                      device=current_ids.device)
    mask[:, -1] = False
    mask = mask & (current_ids != eos_id) & (next_ids != eos_id)
    return mask


def _sigreg_directions(dim: int, device, dtype) -> torch.Tensor:
    return random_directions(dim, count=SIGREG_DIRECTIONS,
                             seed=SIGREG_DIRECTION_SEED).to(
                                 device=device, dtype=dtype)


def _empty_loss(reference: torch.Tensor) -> torch.Tensor:
    """Differentiable zero scalar when no transition is valid."""
    return reference.sum() * 0.0


def lm_latent_loss(hidden: torch.Tensor, current_ids: torch.Tensor,
                   next_ids: torch.Tensor, *, variant: str = "latent_dyn",
                   head: LatentDynamicsHead | None = None,
                   eos_id: int = END_ID,
                   sigreg_weight: float | None = None) -> dict:
    """Masked LM-Latent-JEPA loss terms and diagnostics.

    Parameters
    ----------
    hidden : (B, T, d) tensor
        Final normalized hidden states ``h = model.ln(trunk(x))``.
    current_ids, next_ids : (B, T) integer tensors
        Input tokens ``x`` and shifted tokens ``y`` (``next_ids[:, t]`` is the
        token at position ``t+1`` for ``t < T-1``).
    variant : {"latent_dyn", "latent_dyn_sigreg", "latent_perm",
               "sigreg_only"}
        * ``latent_dyn`` / ``nextlat``: SmoothL1 to stop-grad ``h_{t+1}``.
        * ``latent_dyn_sigreg``: ``latent_dyn`` + SIGReg on ``pred_valid``.
        * ``latent_perm``: target is ``h_{t+1}`` of row ``(b+1) % B``.
        * ``sigreg_only``: no head; SIGReg on flattened ``h_t`` at valid
          transition positions.
    head : LatentDynamicsHead
        Required for latent variants; ignored/forbidden for ``sigreg_only``.
    eos_id : int
        Corpus end token id (default 2).
    sigreg_weight : optional float
        Accepted for API completeness but only validated; weights are applied
        by the caller (trainer) so raw loss parts are returned unweighted.

    Returns
    -------
    dict
        Raw tensor loss parts plus detached diagnostics and tensors needed by
        tests/probes:

        * ``variant``, ``eos_id``, ``head_params``
        * ``latent_loss`` (tensor or None), ``sigreg_loss`` (tensor or None),
          ``loss`` (``latent_loss + sigreg_weight * sigreg_loss`` when weight
          given; otherwise raw latent when present else sigreg)
        * ``copy_loss`` (float or None), ``prediction_gain`` (float or None)
        * ``valid_transitions``, ``candidate_transitions``
        * ``target_requires_grad`` (always False)
        * ``prediction`` / ``target`` / ``source`` flattened valid tensors
          (detached for target/source; ``prediction`` keeps graph for latent
          variants) or None for ``sigreg_only``.
    """
    if variant not in _ALL_VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    if sigreg_weight is not None:
        if (isinstance(sigreg_weight, bool)
                or not isinstance(sigreg_weight, (int, float))
                or not math.isfinite(float(sigreg_weight))
                or float(sigreg_weight) < 0):
            raise ValueError("sigreg_weight must be a finite number >= 0")
    if eos_id is not None:
        eos_id = _as_int(eos_id, "eos_id")
        if eos_id < 0:
            raise ValueError("eos_id must be >= 0")
    if not torch.is_tensor(hidden) or hidden.dim() != 3:
        raise ValueError("hidden must be a (B, T, d) tensor")
    if current_ids.dim() != 2 or next_ids.dim() != 2:
        raise ValueError("current_ids and next_ids must be 2-D")
    if current_ids.shape != next_ids.shape:
        raise ValueError("current_ids and next_ids shapes must match")
    batch, length = current_ids.shape
    if hidden.shape[:2] != (batch, length):
        raise ValueError(
            "hidden (B, T) must match current_ids/next_ids (B, T)")
    if length < 2:
        raise ValueError("need at least 2 positions for a transition")
    if current_ids.device != hidden.device or next_ids.device != hidden.device:
        raise ValueError("ids and hidden must be on the same device")
    dim = int(hidden.shape[-1])
    mask = latent_valid_mask(current_ids, next_ids, eos_id=eos_id)
    transition_mask = mask[:, :-1].reshape(-1)
    candidate = int(batch * (length - 1))
    valid_count = int(transition_mask.sum().item())
    source_all = hidden[:, :-1]
    target_all = hidden[:, 1:]

    if variant in ("none", "base"):
        # Default-off baseline placeholder: no head, no auxiliary objective.
        if head is not None:
            raise ValueError(
                f"variant {variant!r} must not receive a head")
        zero = _empty_loss(hidden)
        return {
            "variant": variant,
            "eos_id": eos_id,
            "head_params": 0,
            "latent_loss": None,
            "sigreg_loss": None,
            "loss": zero,
            "copy_loss": None,
            "prediction_gain": None,
            "valid_transitions": valid_count,
            "candidate_transitions": candidate,
            "target_requires_grad": False,
            "prediction": None,
            "target": None,
            "source": None,
        }

    if variant == "sigreg_only":
        if head is not None:
            raise ValueError("sigreg_only variant must not receive a head")
        source_flat = source_all.reshape(-1, dim)[transition_mask]
        if valid_count > 0:
            z = source_flat.float()
            sig = sigreg(z, _sigreg_directions(dim, z.device, z.dtype),
                         knots=SIGREG_KNOTS, t_max=SIGREG_T_MAX)
        else:
            sig = _empty_loss(source_all)
        loss = (float(sigreg_weight) * sig if sigreg_weight is not None
                else sig)
        return {
            "variant": variant,
            "eos_id": eos_id,
            "head_params": 0,
            "latent_loss": None,
            "sigreg_loss": sig,
            "loss": loss,
            "copy_loss": None,
            "prediction_gain": None,
            "valid_transitions": valid_count,
            "candidate_transitions": candidate,
            "target_requires_grad": False,
            "prediction": None,
            "target": None,
            "source": None,
        }

    if not isinstance(head, LatentDynamicsHead):
        raise ValueError(f"variant {variant!r} requires a LatentDynamicsHead")
    if head.dim != dim:
        raise ValueError(f"head.dim {head.dim} != hidden dim {dim}")
    # Predictor input is h_t (source) conditioned on e(x_{t+1}); for positions
    # t=0..T-2 the next token id is next_ids[:, t] == x[:, t+1].
    next_ids_t = next_ids[:, :-1]
    prediction_all = head(source_all, next_ids_t)
    # Stop-gradient target: h_{t+1} detached; perm variant shifts batch row.
    if variant == "latent_perm":
        target_all_used = torch.roll(target_all, shifts=-1, dims=0)
    else:
        target_all_used = target_all
    target_detached = target_all_used.detach()
    # Ensure target is explicitly detached in every case.
    assert not target_detached.requires_grad
    target_requires_grad = bool(target_detached.requires_grad)

    pred_flat = prediction_all.reshape(-1, dim)
    target_flat = target_detached.reshape(-1, dim)
    source_flat = source_all.detach().reshape(-1, dim)
    pred_valid = pred_flat[transition_mask]
    target_valid = target_flat[transition_mask]
    source_valid = source_flat[transition_mask]

    if valid_count > 0:
        pred_f = pred_valid.float()
        target_f = target_valid.float()
        source_f = source_valid.float()
        latent_loss = F.smooth_l1_loss(pred_f, target_f, beta=1.0,
                                       reduction="mean")
        with torch.no_grad():
            copy_loss_t = F.smooth_l1_loss(source_f, target_f, beta=1.0,
                                           reduction="mean")
        copy_loss = float(copy_loss_t.item())
        latent_value = float(latent_loss.detach().item())
        prediction_gain = ((1.0 - latent_value / copy_loss)
                           if copy_loss > 0.0 else None)
    else:
        latent_loss = _empty_loss(prediction_all)
        copy_loss = None
        prediction_gain = None

    sigreg_loss = None
    if variant == "latent_dyn_sigreg":
        if valid_count > 0:
            z = pred_valid.float()
            sigreg_loss = sigreg(
                z, _sigreg_directions(dim, z.device, z.dtype),
                knots=SIGREG_KNOTS, t_max=SIGREG_T_MAX)
        else:
            sigreg_loss = _empty_loss(prediction_all)

    if sigreg_weight is not None:
        if sigreg_loss is not None:
            loss = latent_loss + float(sigreg_weight) * sigreg_loss
        else:
            loss = latent_loss
    else:
        loss = (latent_loss if sigreg_loss is None
                else latent_loss + sigreg_loss)
    return {
        "variant": variant,
        "eos_id": eos_id,
        "head_params": count_head_params(head),
        "latent_loss": latent_loss,
        "sigreg_loss": sigreg_loss,
        "loss": loss,
        "copy_loss": copy_loss,
        "prediction_gain": prediction_gain,
        "valid_transitions": valid_count,
        "candidate_transitions": candidate,
        "target_requires_grad": target_requires_grad,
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
def latent_mechanism_probe(model, head: LatentDynamicsHead | None,
                           windows, *, eos_id: int = END_ID,
                           device=None, include_per_dim: bool = True,
                           include_per_position: bool = True,
                           include_rollout: bool = False,
                           rollout_max_len: int = 8,
                           rollout_max_starts: int = 128) -> dict:
    """T4-style fixed-batch latent health and prediction-gain probe.

    Evaluates ``model.forward_with_hidden(x)`` on ``windows`` (B, seq+1),
    predicts next latents with ``head`` paired to the *true* next hidden state
    (regardless of whether the head was trained on a permuted target), and
    returns collapse metrics for predicted and target latents, SmoothL1
    prediction error vs the copy baseline ``SmoothL1(h_t, h_{t+1})``, optional
    per-dimension / per-position diagnostics and an optional greedy latent
    rollout acceptance diagnostic.  Runs on CPU or GPU; CPU-capable for tests.
    """
    if head is None:
        raise ValueError("latent_mechanism_probe requires a head")
    if not isinstance(head, LatentDynamicsHead):
        raise ValueError("head must be a LatentDynamicsHead")
    if not hasattr(model, "forward_with_hidden"):
        raise ValueError("model must provide forward_with_hidden(x)")
    model_was_training = model.training
    model.eval()
    try:
        dev = (torch.device(device) if device is not None
               else next(model.parameters()).device)
        window_t = _as_window_tensor(windows, dev)
        seq = int(window_t.shape[1]) - 1
        x = window_t[:, :-1]
        y = window_t[:, 1:]
        _, hidden = model.forward_with_hidden(x)
        terms = lm_latent_loss(
            hidden, x, y, variant="latent_dyn", head=head, eos_id=eos_id)
        valid_count = int(terms["valid_transitions"])
        if valid_count <= 0:
            raise ValueError("probe batch has no valid transitions")
        pred = terms["prediction"].detach().float().cpu()
        target = terms["target"].detach().float().cpu()
        source = terms["source"].detach().float().cpu()
        latent_loss = float(terms["latent_loss"].detach().float().item())
        copy_loss = float(terms["copy_loss"])
        gain = (1.0 - latent_loss / copy_loss) if copy_loss > 0 else None
        pred_health = collapse_metrics(pred)
        target_health = collapse_metrics(target)
        result: dict[str, Any] = {
            "schema": "atomzero.jepa_lm.probe.v1",
            "n_windows": int(window_t.shape[0]),
            "seq": seq,
            "eos_id": int(eos_id),
            "valid_transitions": valid_count,
            "candidate_transitions": int(terms["candidate_transitions"]),
            "latent_loss": latent_loss,
            "copy_loss": copy_loss,
            "prediction_gain": gain,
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
        if include_per_dim:
            diff = pred - target
            per_dim_mse = (diff * diff).mean(dim=0)
            # Per-coordinate cosine across valid samples: cos(pred[:, j],
            # target[:, j]).  Zero-variance coordinates report 0.0.
            p = pred - pred.mean(dim=0)
            t = target - target.mean(dim=0)
            num = (p * t).sum(dim=0)
            den = p.norm(dim=0) * t.norm(dim=0)
            per_dim_cos = torch.where(
                den > 1e-12, num / den.clamp_min(1e-12),
                torch.zeros_like(num))
            result["per_dim_mse"] = per_dim_mse.tolist()
            result["per_dim_cosine"] = per_dim_cos.tolist()
        if include_per_position:
            # Recompute aligned per-position errors on valid transitions.
            mask = latent_valid_mask(x, y, eos_id=eos_id)[:, :-1].cpu()
            pred_all = head(hidden[:, :-1], y[:, :-1]).detach().float().cpu()
            target_all = hidden[:, 1:].detach().float().cpu()
            source_all = hidden[:, :-1].detach().float().cpu()
            with torch.no_grad():
                err = F.smooth_l1_loss(
                    pred_all, target_all, beta=1.0, reduction="none").mean(-1)
                copy_err = F.smooth_l1_loss(
                    source_all, target_all, beta=1.0,
                    reduction="none").mean(-1)
            counts = mask.sum(dim=0)
            pos_err = (err * mask).sum(dim=0) / counts.clamp_min(1)
            pos_copy = (copy_err * mask).sum(dim=0) / counts.clamp_min(1)
            result["per_position_latent_error"] = pos_err.tolist()
            result["per_position_copy_error"] = pos_copy.tolist()
            result["per_position_valid_count"] = [
                int(v) for v in counts.tolist()]
        if include_rollout:
            result["rollout"] = latent_rollout_acceptance(
                model, head, window_t, eos_id=eos_id,
                max_len=int(rollout_max_len),
                max_starts=int(rollout_max_starts))
        return result
    finally:
        if model_was_training:
            model.train()


@torch.no_grad()
def latent_health_and_gain(model, head: LatentDynamicsHead | None,
                           windows, device=None, **kwargs) -> dict:
    """Alias for :func:`latent_mechanism_probe` (design proposal name)."""
    return latent_mechanism_probe(
        model, head, windows, device=device, **kwargs)


@torch.no_grad()
def latent_rollout_acceptance(model, head: LatentDynamicsHead,
                              windows, *, eos_id: int = END_ID,
                              max_len: int = 8,
                              max_starts: int = 128) -> dict:
    """Optional non-gating greedy latent-rollout acceptance diagnostic.

    For deterministic start positions where a full horizon of transitions is
    valid, predicts next latents with ``head`` and decodes draft tokens with
    the tied LM head (``model.head``; logits are soft-capped like ``forward``
    when ``model.logit_softcap > 0``).  A draft from predicted latent at
    position ``p+1`` is compared with the actual token ``x_{p+2}``.

    Two rollouts are reported:

    * ``actual_token``: each step conditions on the actual next token
      ``x_{p+k+1}`` (teacher-forced conditioning, draft acceptance measured
      against actual tokens);
    * ``self_sampled``: step k >= 1 feeds the previous greedy draft token as
      the conditioning token instead of the actual token.

    ``mean_accepted_by_max_len[L-1]`` is the mean number of accepted leading
    draft tokens over starts for horizon ``L`` (1..``max_len``).  The
    diagnostic is deterministic (evenly spaced starts capped at
    ``max_starts``) and never gates Stage 0.
    """
    if max_len < 1 or max_len > 32:
        raise ValueError("max_len must be in [1, 32]")
    if max_starts < 1:
        raise ValueError("max_starts must be >= 1")
    if not hasattr(model, "forward_with_hidden"):
        raise ValueError("model must provide forward_with_hidden(x)")
    model_was_training = model.training
    model.eval()
    try:
        dev = next(model.parameters()).device
        window_t = _as_window_tensor(windows, dev)
        batch, width = window_t.shape
        seq = width - 1
        x = window_t[:, :-1]
        y = window_t[:, 1:]
        _, hidden = model.forward_with_hidden(x)
        valid = latent_valid_mask(x, y, eos_id=eos_id)[:, :-1]
        # Start position p (0..seq-2) needs valid transitions p..p+max_len-1
        # plus target token at p+max_len+1 within the window (<= seq).
        positions: list[tuple[int, int]] = []
        for b in range(batch):
            row = valid[b]
            for p in range(0, max(0, seq - max_len)):
                if p + max_len >= valid.shape[1]:
                    continue
                if bool(row[p:p + max_len + 1].all().item()):
                    positions.append((b, p))
        if not positions:
            return {
                "schema": "atomzero.jepa_lm.rollout.v1",
                "max_len": int(max_len),
                "max_starts": int(max_starts),
                "n_starts": 0,
                "actual_token": {"mean_accepted_by_max_len": None,
                                 "mean_accepted": None,
                                 "acceptance_rate": None},
                "self_sampled": {"mean_accepted_by_max_len": None,
                                 "mean_accepted": None,
                                 "acceptance_rate": None},
            }
        stride = max(1, len(positions) // int(max_starts))
        chosen = positions[::stride][:int(max_starts)]
        b_idx = torch.tensor([p[0] for p in chosen], dtype=torch.long,
                             device=dev)
        p_idx = torch.tensor([p[1] for p in chosen], dtype=torch.long,
                             device=dev)
        start_latent = hidden[b_idx, p_idx].detach()
        # Tokens x at positions 0..seq-1 (T-1 tokens); hidden positions 0..T-1.
        def _decode_draft(latent: torch.Tensor) -> torch.Tensor:
            logits = model.head(latent)
            if getattr(model, "logit_softcap", 0.0):
                logits = model.apply_logit_softcap(logits)
            return logits.argmax(dim=-1)

        def _run(self_sampled: bool) -> dict:
            prev_latent = start_latent
            cond_tokens = x[b_idx, p_idx + 1]
            prefix_ok = torch.ones(len(chosen), dtype=torch.bool, device=dev)
            accepted_prefix = torch.zeros(len(chosen), dtype=torch.long,
                                          device=dev)
            for k in range(int(max_len)):
                pred = head(prev_latent.unsqueeze(1),
                            cond_tokens.unsqueeze(1)).squeeze(1)
                draft = _decode_draft(pred)
                target_tok = x[b_idx, p_idx + k + 2]
                match = draft == target_tok
                hit = prefix_ok & match
                accepted_prefix += hit.long()
                prefix_ok = prefix_ok & match
                prev_latent = pred
                if self_sampled:
                    cond_tokens = draft
                else:
                    # Next conditioning token is x_{p+k+2}; valid mask above
                    # guarantees it exists in x for all chosen starts.
                    cond_tokens = x[b_idx, p_idx + k + 2]
            prefix_list = accepted_prefix.detach().cpu().tolist()
            by_len = []
            for length in range(1, int(max_len) + 1):
                vals = [min(int(v), length) for v in prefix_list]
                by_len.append(float(sum(vals)) / len(vals))
            return {
                "mean_accepted_by_max_len": by_len,
                "mean_accepted": float(sum(min(int(v), int(max_len))
                                           for v in prefix_list)
                                       / len(prefix_list)),
                "acceptance_rate": float(sum(1 for v in prefix_list if v >= 1)
                                         / len(prefix_list)),
            }

        return {
            "schema": "atomzero.jepa_lm.rollout.v1",
            "max_len": int(max_len),
            "max_starts": int(max_starts),
            "n_starts": len(chosen),
            "actual_token": _run(False),
            "self_sampled": _run(True),
        }
    finally:
        if model_was_training:
            model.train()
