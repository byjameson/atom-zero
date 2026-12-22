"""Unit checks for the JEPA round8 role-slot latent executor (CPU, tiny)."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round8_role_latent as r8  # noqa: E402


def test_frozen_eval_sha_and_depths():
    suite = r8.frozen_eval_suite()
    assert r8.eval_sha256(suite) == (
        "bd5b9879d85481ced1c70cea32ccb470bc70c23b8281a90b29c109959bde4180")
    assert set(suite) == set(r8.EVAL_DEPTHS)
    assert suite[1]["state_values"].shape == (512, 1)
    assert suite[16]["state_values"].shape == (512, 16)


def test_role_model_shapes_and_latent_loss():
    torch.manual_seed(0)
    batch = r8.make_batch(r8.random.Random(0), 4, (1, 2, 3))
    model = r8.RoleLatentModel(16, 32, use_latent=True)
    h_seq, logits = model.rollout(
        batch["start_ids"], batch["start_mask"],
        batch["inst_ids"], batch["inst_mask"])
    assert h_seq.shape == (4, 3, 16)
    assert logits.shape == (4, 3, r8.STATES)
    loss, parts = r8.compute_loss(model, batch, torch.device("cpu"),
                                  use_latent=True)
    assert torch.isfinite(loss)
    assert {"ce", "jepa", "sigreg"} <= set(parts)
    assert model.target_latents(batch["state_values"]).shape == (4, 3, 16)
    assert all(not p.requires_grad for p in model.target_amt.parameters())


def test_rolece_and_tokenlm_controls():
    batch = r8.make_batch(r8.random.Random(1), 4, (1, 2))
    recce = r8.RoleLatentModel(16, 32, use_latent=False)
    loss, parts = r8.compute_loss(recce, batch, torch.device("cpu"),
                                  use_latent=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}
    lm = r8.TokenLM(16, 2, 32, layers=1, max_len=32)
    out = lm(batch["start_ids"], batch["inst_ids"],
             batch["inst_mask"], batch["lengths"])
    assert out.shape == (4, r8.STATES)
