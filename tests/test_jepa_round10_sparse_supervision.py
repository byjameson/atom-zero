"""Unit checks for the JEPA round10 sparse-supervision comparison (CPU, tiny)."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round10_sparse_supervision as r10  # noqa: E402


def test_frozen_eval_sha_and_depths():
    suite = r10.frozen_eval_suite()
    assert r10.eval_sha256(suite) == (
        "3306516007357d82436da43ea667a3043ab10fc7ceed4ef0da8ec1d221887059")
    assert set(suite) == set(r10.EVAL_DEPTHS)
    assert suite[4]["state_values"].shape == (512, 4)
    assert suite[32]["state_values"].shape == (512, 32)


def test_final_vs_dense_loss_and_jepa_parts():
    batch = r10.make_batch(r10.random.Random(0), 4, 4)
    jepa = r10.RoleLatentModel(16, 32, use_latent=True)
    loss, parts = r10.compute_loss(jepa, batch, torch.device("cpu"),
                                   use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert {"ce", "jepa", "sigreg"} <= set(parts)
    ce_only = r10.RoleLatentModel(16, 32, use_latent=False)
    loss2, parts2 = r10.compute_loss(ce_only, batch, torch.device("cpu"),
                                     use_latent=False, dense_ce=False)
    assert torch.isfinite(loss2)
    assert set(parts2) == {"ce"}
    loss3, parts3 = r10.compute_loss(ce_only, batch, torch.device("cpu"),
                                     use_latent=False, dense_ce=True)
    assert torch.isfinite(loss3)
    assert set(parts3) == {"ce"}
    assert jepa.target_latents(batch["state_values"]).shape == (4, 4, 16)


def test_tokenlm_shape():
    batch = r10.make_batch(r10.random.Random(1), 4, 4)
    lm = r10.TokenLM(16, 2, 32, layers=1, max_len=64)
    out = lm(batch["start_ids"], batch["inst_ids"],
             batch["inst_mask"], batch["lengths"])
    assert out.shape == (4, r10.STATES)
