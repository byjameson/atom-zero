"""Joint-Embedding Predictive Architecture (JEPA) building blocks.

JEPA predicts the *representation* of a target from a context
representation instead of reconstructing the input (LeCun, 2022; I-JEPA,
Assran et al., 2023; V-JEPA, Bardes et al., 2024). Anti-collapse follows
LeJEPA's SIGReg (Balestriero and LeCun, 2025), the same regularizer used by
step-level JEPA for language models (StepJEPA, Elshabrawy et al., 2026,
arXiv:2611.40377).

Everything here is small and local: a step encoder that pools a block of token
states into K canonical slots, a causal latent predictor over previous slots,
the JEPA loss with a stopped target, EMA target updates and SIGReg. No model is
downloaded and no weights are changed by importing this module.
"""
from __future__ import annotations

from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.transformer import Block

__all__ = ["StepEncoder", "LatentPredictor", "HaltingHead", "jepa_loss",
           "halting_loss", "ema_update", "sigreg", "random_directions",
           "fit_linear_map", "rollout_latents", "vicreg_terms", "halt_steps",
           "save_jepa", "load_jepa", "excitation", "transmission",
           "sadl_supply", "collapse_metrics"]


class StepEncoder(nn.Module):
    """Pool one step's token states into K layer-normalized latent slots."""

    def __init__(self, dim: int, slots: int = 2, heads: int = 4):
        super().__init__()
        if dim % heads:
            raise ValueError("dim must be divisible by heads")
        if slots < 1:
            raise ValueError("slots must be >= 1")
        self.dim = int(dim)
        self.slots = int(slots)
        self.queries = nn.Parameter(torch.randn(slots, dim) * 0.02)
        self.attn = nn.MultiheadAttention(
            dim, heads, batch_first=True, dropout=0.0)
        self.ln = nn.LayerNorm(dim, elementwise_affine=False)

    def forward(self, tokens: torch.Tensor,
                mask: torch.Tensor | None = None) -> torch.Tensor:
        """(N, T, dim) token states -> (N, K, dim) canonical slots.

        ``mask`` is an optional (N, T) 0/1 tensor; padded tokens are excluded
        from the attention pooling.
        """
        if tokens.dim() != 3 or tokens.shape[-1] != self.dim:
            raise ValueError("tokens must be (N, T, dim)")
        query = self.queries.unsqueeze(0).expand(tokens.shape[0], -1, -1)
        padding = None
        if mask is not None:
            if mask.shape != tokens.shape[:2]:
                raise ValueError("mask must be (N, T)")
            padding = ~mask.to(torch.bool)
            if torch.all(padding):
                raise ValueError("every token is masked out")
        pooled, _ = self.attn(query, tokens, tokens, need_weights=False,
                             key_padding_mask=padding)
        return self.ln(pooled)


class LatentPredictor(nn.Module):
    """Causal predictor over a sequence of latent blocks.

    The K output slots of block ``t`` have attended to every slot of blocks
    ``0..t``, so they predict block ``t + 1``.
    """

    def __init__(self, dim: int, slots: int = 2, heads: int = 4,
                 ff: int | None = None, layers: int = 1):
        super().__init__()
        self.slots = int(slots)
        self.in_proj = nn.Linear(dim, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff or dim * 4, causal_sdpa=True)
             for _ in range(layers)])
        self.out_proj = nn.Linear(dim, dim)
        self.ln = nn.LayerNorm(dim, elementwise_affine=False)

    def forward(self, latents: torch.Tensor) -> torch.Tensor:
        """(B, S, K, dim) prior latents -> (B, S, K, dim) next-step estimates."""
        if latents.dim() != 4 or latents.shape[2] != self.slots:
            raise ValueError("latents must be (B, S, K, dim)")
        batch, steps, slots, dim = latents.shape
        x = self.in_proj(latents.reshape(batch, steps * slots, dim))
        for block in self.blocks:
            x = block(x)
        return self.ln(self.out_proj(x)).reshape(batch, steps, slots, dim)


def jepa_loss(prediction: torch.Tensor,
              target: torch.Tensor) -> torch.Tensor:
    """MSE between a prediction and a stop-gradient target."""
    if prediction.shape != target.shape:
        raise ValueError("prediction and target shapes must match")
    return F.mse_loss(prediction, target.detach())


class HaltingHead(nn.Module):
    """Predict a per-step stop probability from latent block means."""

    def __init__(self, dim: int):
        super().__init__()
        self.proj = nn.Linear(int(dim), 1)

    def forward(self, latents: torch.Tensor) -> torch.Tensor:
        """(B, S, K, dim) latent blocks -> (B, S) stop probabilities."""
        if latents.dim() != 4:
            raise ValueError("latents must be (B, S, K, dim)")
        means = latents.mean(dim=2)
        return torch.sigmoid(self.proj(means)).squeeze(-1)


def halting_loss(probabilities: torch.Tensor,
                 lengths: torch.Tensor) -> torch.Tensor:
    """Binary cross-entropy: stop at the last step of each example.

    ``probabilities`` is ``(B, S)`` and ``lengths`` is ``(B,)`` with the
    number of steps per example, so the target is 1 at index ``length - 1``
    and 0 everywhere before it.
    """
    if probabilities.dim() != 2:
        raise ValueError("probabilities must be (B, S)")
    if lengths.shape != (probabilities.shape[0],):
        raise ValueError("lengths must be (B,)")
    steps = probabilities.shape[1]
    if torch.any(lengths < 1) or torch.any(lengths > steps):
        raise ValueError("lengths must be in 1..S")
    targets = torch.zeros_like(probabilities)
    targets[torch.arange(probabilities.shape[0], device=targets.device),
            lengths - 1] = 1.0
    return F.binary_cross_entropy(
        probabilities.clamp(1e-6, 1 - 1e-6), targets)


def halt_steps(probabilities: torch.Tensor,
               threshold: float = 0.5) -> list[int]:
    """Return the 1-based step where each example first stops.

    ``probabilities`` is ``(B, S)`` from :class:`HaltingHead`. An example with
    no probability above ``threshold`` halts at the last step ``S``.
    """
    if probabilities.dim() != 2:
        raise ValueError("probabilities must be (B, S)")
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be in [0, 1]")
    steps = []
    for row in probabilities:
        hits = (row > threshold).nonzero(as_tuple=False)
        steps.append(int(hits[0]) + 1 if len(hits) else int(row.shape[0]))
    return steps


def rollout_latents(predictor: nn.Module, latents: torch.Tensor,
                    steps: int = 1) -> torch.Tensor:
    """Closed-loop latent rollout with detached feedback.

    ``latents`` is a ``(B, T, K, dim)`` prefix of ground-truth blocks. The
    predictor first runs teacher-forced; each extra pass replaces the prefix
    with its own predictions (detached) except for the first block, so the
    final output is trained on its own inputs without backpropagating through
    the whole chain. ``steps=0`` is exactly one teacher-forced pass.
    """
    if steps < 0:
        raise ValueError("steps must be >= 0")
    output = predictor(latents)
    for _ in range(steps):
        prefix = torch.cat([latents[:, :1], output.detach()], dim=1)[:, :-1]
        output = predictor(prefix)
    return output


@torch.no_grad()
def ema_update(target: nn.Module, source: nn.Module,
               decay: float = 0.996) -> None:
    """Move ``target`` toward ``source`` (an EMA target encoder)."""
    if not 0.0 <= decay <= 1.0:
        raise ValueError("decay must be in [0, 1]")
    target_params = list(target.parameters())
    source_params = list(source.parameters())
    if len(target_params) != len(source_params):
        raise ValueError(
            "target and source must have the same number of parameters")
    for target_param, source_param in zip(target_params, source_params):
        if target_param.shape != source_param.shape:
            raise ValueError(
                "target and source parameter shapes must match")
    for target_param, source_param in zip(target_params, source_params):
        target_param.mul_(decay).add_(source_param.detach(), alpha=1 - decay)


def random_directions(dim: int, count: int = 256,
                      seed: int = 0) -> torch.Tensor:
    """Deterministic unit vectors used by :func:`sigreg`."""
    generator = torch.Generator().manual_seed(int(seed))
    vectors = torch.randn(int(count), int(dim), generator=generator)
    return vectors / vectors.norm(dim=1, keepdim=True).clamp_min(1e-12)


def fit_linear_map(source: torch.Tensor, target: torch.Tensor,
                   ridge: float = 1e-3) -> torch.Tensor:
    """Closed-form ridge map ``W`` with ``source @ W ~= target``.

    ``source`` is ``(N, d_in)`` and ``target`` is ``(N, d_out)``; the result is
    ``(d_in, d_out)``. This is the single linear map that Platonic Reasoning
    fits on a handful of paired examples between a frozen anchor encoder and a
    text-trained JEPA.
    """
    if source.dim() != 2 or target.dim() != 2:
        raise ValueError("source and target must be 2-D")
    if source.shape[0] != target.shape[0]:
        raise ValueError("source and target must have the same rows")
    if source.shape[0] == 0:
        raise ValueError("at least one pair is required")
    if (isinstance(ridge, bool)
            or not isinstance(ridge, (int, float))
            or ridge != ridge
            or ridge in (float("inf"), float("-inf"))
            or ridge < 0):
        raise ValueError("ridge must be >= 0")
    x = source.to(torch.float64)
    y = target.to(torch.float64)
    gram = x.T @ x + float(ridge) * torch.eye(
        x.shape[1], dtype=x.dtype, device=x.device)
    weights = torch.linalg.solve(gram, x.T @ y)
    return weights.to(source.dtype)


def sigreg(z: torch.Tensor, directions: torch.Tensor | None = None,
           knots: int = 17, t_max: float = 3.0) -> torch.Tensor:
    """Sketched Isotropic Gaussian Regularization (LeJEPA).

    Projects embeddings onto random unit directions and matches their
    empirical characteristic function to a standard normal with the
    Epps-Pulley statistic and a Gaussian weighting. A collapsed embedding
    matrix (all rows equal) has a large value; an isotropic Gaussian sample
    has a small one.
    """
    if z.dim() != 2:
        raise ValueError("z must be (N, dim)")
    if directions is None:
        directions = random_directions(z.shape[1]).to(z)
    elif (not torch.is_tensor(directions) or directions.dim() != 2
          or directions.shape[1] != z.shape[1]):
        raise ValueError("directions must be (M, dim)")
    if z.shape[0] < 2:
        return z.new_zeros(())
    x = z @ directions.T
    t = torch.linspace(0.0, float(t_max), int(knots),
                      device=z.device, dtype=z.dtype)
    tx = x.unsqueeze(2) * t.unsqueeze(0).unsqueeze(0)
    cos = torch.cos(tx).mean(dim=0)
    sin = torch.sin(tx).mean(dim=0)
    target = torch.exp(-0.5 * t * t)
    statistic = ((cos - target) ** 2 + sin ** 2) * target.unsqueeze(0)
    return statistic.mean()


def vicreg_terms(z: torch.Tensor,
                 eps: float = 1e-4) -> tuple[torch.Tensor, torch.Tensor]:
    """Variance and covariance terms of VICReg for ``(N, dim)`` embeddings.

    The variance term is a hinge that keeps every dimension's standard
    deviation at or above 1; the covariance term drives the off-diagonal
    covariance to zero. Both are zero for a healthy, isotropic batch and
    large for collapsed or redundant embeddings.
    """
    if z.dim() != 2:
        raise ValueError("z must be (N, dim)")
    if z.shape[0] < 2:
        zero = z.new_zeros(())
        return zero, zero
    std = torch.sqrt(z.var(dim=0, unbiased=False) + eps)
    variance = F.relu(1.0 - std).mean()
    centered = z - z.mean(dim=0)
    covariance = (centered.T @ centered) / (z.shape[0] - 1)
    off_diagonal = covariance - torch.diag(torch.diagonal(covariance))
    invariance = (off_diagonal ** 2).sum() / z.shape[1]
    return variance, invariance


def save_jepa(path, model: nn.Module, metadata: dict | None = None) -> Path:
    """Persist a JEPA module and its metadata to ``path``."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state": model.state_dict(), "metadata": dict(metadata or {})},
               target)
    return target


def load_jepa(path, model: nn.Module) -> dict:
    """Load a saved JEPA module into ``model``; returns its metadata."""
    payload = torch.load(Path(path), map_location="cpu", weights_only=False)
    model.load_state_dict(payload["state"])
    return dict(payload.get("metadata") or {})


def _centered_covariance(z: torch.Tensor) -> torch.Tensor:
    centered = z - z.mean(dim=0)
    return centered.T @ centered / max(z.shape[0], 1)


def excitation(z: torch.Tensor, gamma: float = 1.0,
               eps: float = 1e-6) -> torch.Tensor:
    """SADL excitation score F_exc in [0, 1].

    Measures how much of the batch's energy is sample variation and how
    isotropic that variation is: 1 for a full-rank isotropic batch, near 0
    when a shared component dominates or the spread collapses.
    """
    if z.dim() != 2:
        raise ValueError("z must be (N, dim)")
    if gamma <= 0:
        raise ValueError("gamma must be > 0")
    if z.shape[0] < 2:
        return z.new_zeros(())
    samples, dim = z.shape
    m = min(dim, samples - 1)
    energy = z.pow(2).mean().clamp_min(eps)
    cov = _centered_covariance(z)
    eye = torch.eye(dim, dtype=z.dtype, device=z.device)
    sign, logdet = torch.linalg.slogdet(eye + gamma * cov / energy)
    denom = m * torch.log(
        torch.tensor(1.0 + gamma * dim / m, dtype=z.dtype, device=z.device))
    score = logdet / denom
    return score.clamp(0.0, 1.0)


def transmission(hidden: torch.Tensor, endpoint: torch.Tensor,
                 gamma: float = 1.0, ridge: float = 0.1,
                 eps: float = 1e-6) -> torch.Tensor:
    """SADL transmission score F_tr in [0, 1] between ``hidden`` and
    ``endpoint`` (endpoint is detached, as in SADL).

    Reads regularized canonical correlations: 1 when the endpoint carries all
    the sample variation of the hidden representation, 0 when they are
    independent. The hidden side keeps its ridge-scale gradient so the score
    is invariant to rescaling ``hidden``.
    """
    if hidden.dim() != 2 or endpoint.dim() != 2:
        raise ValueError("hidden and endpoint must be 2-D")
    if hidden.shape[0] != endpoint.shape[0]:
        raise ValueError("hidden and endpoint must have the same rows")
    if gamma <= 0 or ridge <= 0:
        raise ValueError("gamma and ridge must be > 0")
    hidden = hidden
    endpoint = endpoint.detach()
    samples = hidden.shape[0]
    if samples < 2:
        return hidden.new_zeros(())
    centered_h = hidden - hidden.mean(dim=0)
    centered_z = endpoint - endpoint.mean(dim=0)
    cov_h = centered_h.T @ centered_h / samples
    cov_z = centered_z.T @ centered_z / samples
    eta_h = cov_h.diagonal().mean().clamp_min(eps)
    eta_z = cov_z.diagonal().mean().clamp_min(eps)
    eye_h = torch.eye(hidden.shape[1], dtype=hidden.dtype, device=hidden.device)
    eye_z = torch.eye(endpoint.shape[1], dtype=endpoint.dtype,
                      device=endpoint.device)
    cross = centered_h.T @ centered_z / samples
    # Canonical correlations via Cholesky whitening (stable gradients even
    # when the hidden batch is rank-deficient).
    chol_h = torch.linalg.cholesky(
        cov_h + (ridge * eta_h + eps) * eye_h)
    chol_z = torch.linalg.cholesky(
        cov_z.detach() + (ridge * eta_z.detach() + eps) * eye_z)
    whitened = torch.linalg.solve_triangular(chol_h, cross, upper=False)
    canonical = torch.linalg.solve_triangular(
        chol_z, whitened.T, upper=False).T
    singular = torch.linalg.svdvals(canonical)
    m = min(hidden.shape[1], endpoint.shape[1], samples - 1)
    if m < 1:
        return hidden.new_zeros(())
    singular = singular[:m]
    denominator = torch.log(
        torch.tensor(1.0 + gamma, dtype=hidden.dtype, device=hidden.device))
    score = torch.log1p(gamma * singular * singular).mean() / denominator
    return score.clamp(0.0, 1.0)


def sadl_supply(hidden: torch.Tensor, endpoint: torch.Tensor,
                demand_reg: torch.Tensor | float,
                demand_zero: torch.Tensor | float, *,
                gamma: float = 1.0, ridge: float = 0.1,
                alpha: float = 0.5, eps: float = 1e-6) -> torch.Tensor:
    """SADL Supply Regularizer [log((q + eps)/(k + eps))]_+^2.

    ``demand_reg`` is the demand regularizer D(Z) and ``demand_zero`` its
    value on a zero input, D(0). The demand capacity q combines the regularizer
    readout and the endpoint excitation with exponent ``alpha`` (0.5 in
    SADL); the supply capacity k is the weaker of hidden excitation and
    transmission. The loss is zero whenever supply meets demand and acts only
    on ``hidden``.
    """
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in [0, 1]")
    if hidden.dim() != 2 or endpoint.dim() != 2:
        raise ValueError("hidden and endpoint must be 2-D")
    if hidden.shape[0] != endpoint.shape[0]:
        raise ValueError("hidden and endpoint must have the same rows")
    with torch.no_grad():
        zero_value = torch.as_tensor(
            demand_zero, dtype=endpoint.dtype, device=endpoint.device)
        if not bool(torch.isfinite(zero_value)) or float(zero_value) <= 0:
            raise ValueError("demand_zero must be positive")
        reg_value = torch.as_tensor(
            demand_reg, dtype=endpoint.dtype, device=endpoint.device)
        q_reg = (1.0 - reg_value / zero_value).clamp(0.0, 1.0)
        q_exc = excitation(endpoint, gamma=gamma, eps=eps)
        if alpha == 0.5:
            demand = torch.sqrt(q_reg * q_exc)
        else:
            demand = q_reg.pow(1.0 - alpha) * q_exc.pow(alpha)
    supply_exc = excitation(hidden, gamma=gamma, eps=eps)
    supply_tr = transmission(hidden, endpoint, gamma=gamma, ridge=ridge,
                             eps=eps)
    supply = torch.minimum(supply_exc, supply_tr)
    deficit = torch.log((demand + eps) / (supply + eps)).clamp_min(0.0)
    return deficit * deficit


def collapse_metrics(z: torch.Tensor, eps: float = 1e-8) -> dict:
    """Report how healthy an embedding batch is, following SADL's probe.

    Returns ``samples``, ``dim``, ``energy_fraction`` (share of energy carried
    by sample variation, ``tr(cov)/(dim * mean(z^2))``), ``effective_rank``
    (exp of the covariance eigenvalue entropy) and ``mean_cosine`` (mean
    off-diagonal cosine of the raw rows). A collapsed batch has
    ``energy_fraction`` near 0, low ``effective_rank`` and ``mean_cosine``
    near 1.
    """
    if z.dim() != 2:
        raise ValueError("z must be (N, dim)")
    z = z.detach()
    samples, dim = z.shape
    if samples < 2:
        return {"samples": samples, "dim": dim, "energy_fraction": 0.0,
                "effective_rank": 0.0, "mean_cosine": 1.0}
    centered = z - z.mean(dim=0)
    cov = centered.T @ centered / samples
    energy = z.pow(2).mean().clamp_min(eps)
    fraction = (cov.trace() / (dim * energy)).clamp(0.0, 1.0)
    eigenvalues = torch.linalg.eigvalsh(cov).clamp_min(0.0)
    total = eigenvalues.sum()
    if float(total) <= eps:
        effective_rank = 0.0
    else:
        probabilities = eigenvalues / total
        entropy = -(probabilities * probabilities.clamp_min(eps).log()).sum()
        effective_rank = float(torch.exp(entropy))
    norms = z.norm(dim=1).clamp_min(eps)
    unit = z / norms[:, None]
    cosine = unit @ unit.T
    mean_cosine = float((cosine.sum() - samples) / (samples * (samples - 1)))
    return {
        "samples": samples,
        "dim": dim,
        "energy_fraction": float(fraction),
        "effective_rank": effective_rank,
        "mean_cosine": mean_cosine,
    }
