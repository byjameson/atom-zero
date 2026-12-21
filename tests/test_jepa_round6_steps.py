"""Unit checks for the JEPA round6 latent-instruction script (CPU, tiny batch)."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round6_adaptive_steps as r6  # noqa: E402


def test_frozen_eval_sha_is_stable():
    suite = r6.frozen_eval_suite()
    sha = r6.eval_sha256(suite)
    assert sha == "1281d111ff8892184c0b72746cc15d8f879313271a3efed2e182fe86cfe27fd4"
    assert suite[4]["state_values"].shape == (512, 4)
    assert int(suite[4]["lengths"][0]) == 4


def test_recurrent_model_shapes_and_losses():
    torch.manual_seed(0)
    batch = r6.make_batch(r6.random.Random(3), 4, (2, 3, 4))
    model = r6.RecurrentStepModel(16, 2, 32, slots=2, use_latent=True)
    h_seq, logits = model.rollout(
        batch["start_ids"], batch["start_mask"],
        batch["inst_ids"], batch["inst_mask"])
    assert h_seq.shape == (4, 3, 16)
    assert logits.shape == (4, 3, 32)
    loss, parts = r6.compute_loss(model, batch, torch.device("cpu"),
                                  use_latent=True)
    assert torch.isfinite(loss)
    assert {"ce", "jepa", "sigreg"} <= set(parts)


def test_tokenlm_shape_and_recce_no_latent_target():
    torch.manual_seed(0)
    batch = r6.make_batch(r6.random.Random(5), 4, (2, 3))
    model = r6.TokenLM(16, 2, 32, layers=1, max_len=32)
    out = model(batch["start_ids"], batch["inst_ids"],
                batch["inst_mask"], batch["lengths"])
    assert out.shape == (4, 32)
    recce = r6.RecurrentStepModel(16, 2, 32, slots=2, use_latent=False)
    loss, parts = r6.compute_loss(recce, batch, torch.device("cpu"),
                                  use_latent=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}
    assert not hasattr(recce, "target_encoder")
