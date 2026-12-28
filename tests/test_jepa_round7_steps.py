"""Unit checks for the JEPA round7 small-step script (CPU, tiny batch)."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round7_small_steps as r7  # noqa: E402


def test_frozen_eval_sha_and_depths():
    suite = r7.frozen_eval_suite()
    assert r7.eval_sha256(suite) == (
        "60365e12cb0fc32069198283065af106d1660f1dcbd82c3b6a1112748a5c544e")
    assert set(suite) == set(r7.EVAL_DEPTHS)
    assert suite[1]["state_values"].shape == (512, 1)
    assert suite[16]["state_values"].shape == (512, 16)


def test_task_ops_and_shapes():
    batch = r7.make_batch(r7.random.Random(0), 4, (1, 2, 3))
    assert batch["state_values"].shape == (4, 3)
    assert int(batch["state_values"].min()) >= 0
    assert int(batch["state_values"].max()) < r7.STATES
    model = r7.RecurrentStepModel(16, 2, 32, slots=2, use_latent=True)
    h_seq, logits = model.rollout(
        batch["start_ids"], batch["start_mask"],
        batch["inst_ids"], batch["inst_mask"])
    assert h_seq.shape == (4, 3, 16)
    assert logits.shape == (4, 3, r7.STATES)
    loss, parts = r7.compute_loss(model, batch, torch.device("cpu"),
                                  use_latent=True)
    assert torch.isfinite(loss)
    assert {"ce", "jepa", "sigreg"} <= set(parts)


def test_recce_and_tokenlm_shapes():
    batch = r7.make_batch(r7.random.Random(1), 4, (1, 2))
    recce = r7.RecurrentStepModel(16, 2, 32, slots=2, use_latent=False)
    loss, parts = r7.compute_loss(recce, batch, torch.device("cpu"),
                                  use_latent=False)
    assert torch.isfinite(loss)
    assert set(parts) == {"ce"}
    lm = r7.TokenLM(16, 2, 32, layers=1, max_len=32)
    out = lm(batch["start_ids"], batch["inst_ids"],
             batch["inst_mask"], batch["lengths"])
    assert out.shape == (4, r7.STATES)
