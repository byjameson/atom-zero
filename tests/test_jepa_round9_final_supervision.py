"""Unit checks for the JEPA round9 final-supervision comparison (CPU, tiny)."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round9_final_supervision as r9  # noqa: E402


def test_frozen_eval_sha_and_depths():
    suite = r9.frozen_eval_suite()
    assert r9.eval_sha256(suite) == (
        "1440db3eadc8e6f3a89426c2a13cf54381a1bfd3059b72de2df04e8c15cb63e5")
    assert set(suite) == set(r9.EVAL_DEPTHS)
    assert suite[1]["state_values"].shape == (512, 1)
    assert suite[16]["state_values"].shape == (512, 16)


def test_final_ce_vs_dense_ce_and_jepa_parts():
    batch = r9.make_batch(r9.random.Random(0), 4, (1, 2, 3))
    jepa = r9.RoleLatentModel(16, 32, use_latent=True)
    loss, parts = r9.compute_loss(jepa, batch, torch.device("cpu"),
                                  use_latent=True, dense_ce=False)
    assert torch.isfinite(loss)
    assert {"ce", "jepa", "sigreg"} <= set(parts)
    ce_only = r9.RoleLatentModel(16, 32, use_latent=False)
    loss2, parts2 = r9.compute_loss(ce_only, batch, torch.device("cpu"),
                                    use_latent=False, dense_ce=False)
    assert torch.isfinite(loss2)
    assert set(parts2) == {"ce"}
    loss3, parts3 = r9.compute_loss(ce_only, batch, torch.device("cpu"),
                                    use_latent=False, dense_ce=True)
    assert torch.isfinite(loss3)
    assert set(parts3) == {"ce"}
    assert jepa.target_latents(batch["state_values"]).shape == (4, 3, 16)
    assert loss2.shape == torch.Size([]) and loss3.shape == torch.Size([])


def test_tokenlm_shape_and_curriculum():
    batch = r9.make_batch(r9.random.Random(1), 4, (1, 2))
    lm = r9.TokenLM(16, 2, 32, layers=1, max_len=32)
    out = lm(batch["start_ids"], batch["inst_ids"],
             batch["inst_mask"], batch["lengths"])
    assert out.shape == (4, r9.STATES)
    assert r9.curriculum_depths(1, 1000) == (1,)
    assert r9.curriculum_depths(300, 1000) == (1, 2)
    assert r9.curriculum_depths(700, 1000) == (1, 2, 3)
