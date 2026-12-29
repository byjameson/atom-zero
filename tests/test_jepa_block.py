"""CPU contract tests for JEPA Round20 BlockLatent-JEPA (BLJ) Stage 0.

Covers exact parameter counts (13,791,401 trunk / 53,888 trainable head /
24,768 frozen EMA projector / 13,845,289 total trainable / 78,656 extra),
block/EOS masks, stop-gradient target and no auxiliary gradient into the tied
token embedding, EMA decay/update/exclusion, permuted batch-row pairing
determinism, block/hidden probes, frozen fresh-slice SHA/no-overlap/tamper,
config/schema/seed-scan contracts, aggregate PASS/NO-GO boundary/tamper
behavior, default-off baseline bit-exactness vs the Round19 trainer, and a
tiny 2-step CPU smoke (explicitly not gate evidence).
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
import torch.nn.functional as F

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from atomzero.jepa import random_directions, sigreg  # noqa: E402
from atomzero.jepa_block import (  # noqa: E402
    DEFAULT_BETA,
    DEFAULT_BLOCK_SIZE,
    DEFAULT_EMA_DECAY,
    DEFAULT_SIGREG_WEIGHT,
    END_ID,
    P15_BLOCK_TOTAL_PARAMS,
    P15_EMA_PARAMS,
    P15_EXTRA_PARAMS_INCL_FROZEN,
    P15_HEAD_PARAMS,
    P15_PREDICTOR_PARAMS,
    P15_PROJECTOR_PARAMS,
    P15_TRUNK_PARAMS,
    SIGREG_DIRECTIONS,
    SIGREG_DIRECTION_SEED,
    SIGREG_KNOTS,
    SIGREG_T_MAX,
    BlockJepaHead,
    block_has_eos,
    block_jepa_loss,
    block_mechanism_probe,
    block_pair_valid_mask,
    block_pool_hidden,
    build_block_head,
    count_all_params,
    count_ema_params,
    count_trainable_params,
    head_param_counts,
    init_block_head_,
    predictor_param_count,
    projector_param_count,
    trunk_hidden_rank_probe,
)
from atomzero.jepa_lm import hash_state_dict  # noqa: E402
from atomzero.transformer import TransformerLM  # noqa: E402
from research import build_jepa_blocklatent_slices as slices  # noqa: E402
from research import jepa_round20_stage0_aggregate as agg  # noqa: E402
from research import jepa_round20_stage0_runner as runner  # noqa: E402
from research import jepa_round20_stage0_schema as schema  # noqa: E402
from research import train_lm_block_jepa as trainer  # noqa: E402
from research import train_dense_lm as r19_trainer  # noqa: E402

CFG_PATH = REPO / "research" / "jepa_round20_stage0_config.json"
MANIFEST_PATH = REPO / "research" / "jepa_round20_slices_manifest.json"
R19_MANIFEST_PATH = REPO / "research" / "jepa_newdirection_slices_manifest.json"
PREGR_PATH = REPO / "docs" / "JEPA_ROUND20_STAGE0_PREREG.md"
DESIGN_PATH = REPO / "docs" / "JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cfg() -> dict:
    return schema.load_json_strict(CFG_PATH, "config")


def load_manifest() -> dict:
    return schema.load_json_strict(MANIFEST_PATH, "manifest")


def _tiny_model(dim: int = 32, layers: int = 2, seq: int = 64) -> TransformerLM:
    torch.manual_seed(0)
    return TransformerLM(64, dim, layers, 4, 48, max_seq=seq,
                         modern_block=True, causal_sdpa=True)


def _env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO), str(REPO / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


# ---------------------------------------------------------------------------
# Parameter counts / head layout / init
# ---------------------------------------------------------------------------
def test_exact_parameter_counts_head_layout_and_init():
    assert projector_param_count(384, 64) == P15_PROJECTOR_PARAMS == 24_768
    assert predictor_param_count(64, 64) == P15_PREDICTOR_PARAMS == 29_120
    assert head_param_counts(384, 64, 64) == {
        "trunk_dim": 384, "proj_dim": 64, "pred_hidden": 64,
        "projector_params": 24_768, "predictor_params": 29_120,
        "head_trainable_params": 53_888, "ema_projector_params": 24_768,
        "head_total_params_incl_frozen": 78_656,
    }
    assert P15_HEAD_PARAMS == 53_888
    assert P15_EMA_PARAMS == 24_768
    assert P15_EXTRA_PARAMS_INCL_FROZEN == 78_656
    assert P15_TRUNK_PARAMS + P15_HEAD_PARAMS == P15_BLOCK_TOTAL_PARAMS == \
        13_845_289
    assert 100.0 * P15_HEAD_PARAMS / P15_TRUNK_PARAMS == pytest.approx(
        0.3907362276, abs=1e-9)
    assert 100.0 * P15_EXTRA_PARAMS_INCL_FROZEN / P15_TRUNK_PARAMS == \
        pytest.approx(0.5703263940, abs=1e-9)
    torch.manual_seed(0)
    p15 = TransformerLM.from_config(dict(schema.P15_MODEL))
    trunk = int(sum(p.numel() for p in p15.parameters()))
    assert trunk == P15_TRUNK_PARAMS == 13_791_401
    # Global RNG preserved by build_block_head.
    torch.manual_seed(999)
    before = torch.random.get_rng_state()
    head = build_block_head(384, 64, 64, seed=123456)
    after = torch.random.get_rng_state()
    assert torch.equal(before, after), "head init consumed global RNG"
    assert count_trainable_params(head) == 53_888
    assert count_ema_params(head) == 24_768
    assert count_all_params(head) == 78_656
    assert len(head.trainable_parameters()) == 10
    assert sum(p.numel() for p in head.trainable_parameters()) == 53_888
    assert len(head.ema_parameters()) == 4
    assert sum(p.numel() for p in head.ema_parameters()) == 24_768
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    assert all(p.requires_grad for p in head.trainable_parameters())
    keys = set(head.state_dict())
    assert not any("tok" in k or "embed" in k for k in keys)
    assert any(k.startswith("projector.") for k in keys)
    assert any(k.startswith("predictor.gru.") for k in keys)
    assert any(k.startswith("ema_projector.") for k in keys)
    assert head.projector.norm.normalized_shape == (64,)
    assert head.predictor.gru.input_size == 64
    assert head.predictor.gru.hidden_size == 64
    assert head.predictor.gru.batch_first is True
    assert head.predictor.out.in_features == 64
    assert head.predictor.out.out_features == 64
    # E_ema initialized as exact copy of E; biases zero; LN affine 1/0.
    for name, p in head.projector.state_dict().items():
        assert torch.equal(p, head.ema_projector.state_dict()[name])
    for name, p in head.named_parameters():
        if "bias" in name.split(".")[-1]:
            assert torch.equal(p, torch.zeros_like(p)), f"nonzero bias {name}"
        if name.endswith("norm.weight"):
            assert torch.equal(p, torch.ones_like(p))
    # Explicitly cover GRU bias parameters (names do not end with '.bias').
    for bias_name in ("predictor.gru.bias_ih_l0",
                      "predictor.gru.bias_hh_l0"):
        assert bias_name in head.state_dict()
        assert torch.equal(head.state_dict()[bias_name],
                           torch.zeros_like(head.state_dict()[bias_name]))
    # Deterministic per seed; different seed differs.
    h2 = build_block_head(384, 64, 64, seed=123456)
    h3 = build_block_head(384, 64, 64, seed=123457)
    for k in head.state_dict():
        assert torch.equal(head.state_dict()[k], h2.state_dict()[k])
    assert any(not torch.equal(head.state_dict()[k], h3.state_dict()[k])
               for k in head.state_dict())
    assert torch.allclose(head.projector.linear.weight.detach(),
                          head.projector.linear.weight.detach(), atol=0)
    # 0.02-std normal weights.
    assert 0.0 < float(head.projector.linear.weight.detach().std()) < 0.05
    # Tied embedding not owned by head.
    emb_ids = {id(p) for p in p15.tok.parameters()}
    assert not any(id(p) in emb_ids for p in head.parameters())
    del p15, head, h2, h3


def _spec_block_head_state(dim: int, proj_dim: int, pred_hidden: int,
                           seed: int) -> dict:
    """Reference spec-compliant init stream: weights normal(0,0.02) in
    named-parameter order, biases zero, LayerNorm affine 1/0, EMA copy."""
    gen = torch.Generator(device="cpu").manual_seed(int(seed))
    state = {}
    state["projector.linear.weight"] = torch.empty(
        proj_dim, dim).normal_(0.0, 0.02, generator=gen)
    state["projector.linear.bias"] = torch.zeros(proj_dim)
    state["projector.norm.weight"] = torch.ones(proj_dim)
    state["projector.norm.bias"] = torch.zeros(proj_dim)
    state["predictor.gru.weight_ih_l0"] = torch.empty(
        3 * pred_hidden, proj_dim).normal_(0.0, 0.02, generator=gen)
    state["predictor.gru.weight_hh_l0"] = torch.empty(
        3 * pred_hidden, pred_hidden).normal_(0.0, 0.02, generator=gen)
    state["predictor.gru.bias_ih_l0"] = torch.zeros(3 * pred_hidden)
    state["predictor.gru.bias_hh_l0"] = torch.zeros(3 * pred_hidden)
    state["predictor.out.weight"] = torch.empty(
        proj_dim, pred_hidden).normal_(0.0, 0.02, generator=gen)
    state["predictor.out.bias"] = torch.zeros(proj_dim)
    for key in [k for k in list(state) if k.startswith("projector.")]:
        state["ema_projector." + key[len("projector."):]] = \
            state[key].clone()
    return state


def test_init_bias_zero_and_rng_stream_matches_spec():
    seed = 21261304
    head = build_block_head(32, 64, 64, seed=seed)
    expected = _spec_block_head_state(32, 64, 64, seed)
    actual = head.state_dict()
    assert set(actual) == set(expected)
    for key in expected:
        assert torch.equal(actual[key], expected[key]), (
            f"init state differs from spec stream at {key}")
    # GRU biases explicitly zero and out.weight is spec-stream aligned,
    # not shifted by generator draws for biases.
    assert torch.equal(
        actual["predictor.gru.bias_ih_l0"],
        torch.zeros_like(actual["predictor.gru.bias_ih_l0"]))
    assert torch.equal(
        actual["predictor.gru.bias_hh_l0"],
        torch.zeros_like(actual["predictor.gru.bias_hh_l0"]))
    assert torch.equal(actual["predictor.out.weight"],
                       expected["predictor.out.weight"])
    # GRU biases zero for the P15 dimensions too, and changing seed changes
    # the output weight.
    head_p15 = build_block_head(384, 64, 64, seed=123456)
    for key in ("predictor.gru.bias_ih_l0",
                "predictor.gru.bias_hh_l0"):
        assert torch.equal(head_p15.state_dict()[key],
                           torch.zeros_like(head_p15.state_dict()[key]))
    other = build_block_head(32, 64, 64, seed=seed + 1)
    assert not torch.equal(other.state_dict()["predictor.out.weight"],
                           actual["predictor.out.weight"])


# ---------------------------------------------------------------------------
# Block pooling and EOS mask
# ---------------------------------------------------------------------------
def test_block_pool_and_eos_pair_mask_precise():
    hidden = torch.arange(2 * 128 * 4, dtype=torch.float32).reshape(2, 128, 4)
    pooled = block_pool_hidden(hidden, block_size=32)
    assert pooled.shape == (2, 4, 4)
    manual = hidden.reshape(2, 4, 32, 4).mean(dim=2)
    assert torch.equal(pooled, manual)
    with pytest.raises(ValueError):
        block_pool_hidden(hidden, block_size=30)
    with pytest.raises(ValueError):
        block_pool_hidden(hidden[:, :32], block_size=32)
    # 5 blocks of 4 tokens for two rows.
    tokens = torch.tensor([
        [10, 11, 12, 13, 14, 15, 16, 17, END_ID, 19, 20, 21,
         22, 23, 24, 25, 26, 27, 28, 29],
        [30, 31, 32, 33, 34, 35, END_ID, 37, 38, 39, 40, 41,
         42, 43, 44, 45, 46, 47, 48, END_ID],
    ])
    has_eos = block_has_eos(tokens, block_size=4, eos_id=END_ID)
    expected_has = torch.tensor([
        [False, False, True, False, False],
        [False, True, False, False, True],
    ])
    assert torch.equal(has_eos, expected_has)
    pair_mask = block_pair_valid_mask(tokens, block_size=4, eos_id=END_ID)
    # Pair k=(k->k+1) valid iff BOTH blocks k and k+1 EOS-free:
    # row0: (0,1) yes, (1,2) no, (2,3) no, (3,4) yes
    # row1: (0,1) no, (1,2) no, (2,3) yes, (3,4) no
    expected_pairs = torch.tensor([
        [True, False, False, True],
        [False, False, True, False],
    ])
    assert torch.equal(pair_mask, expected_pairs)
    # EOS at final token of a block invalidates both adjacent pairs.
    t2 = torch.full((1, 12), 5, dtype=torch.long)
    t2[0, 3] = END_ID  # last token of block 0
    # pair (0->1) invalid; pair (1->2) is still valid (both blocks EOS-free)
    assert torch.equal(
        block_pair_valid_mask(t2, block_size=4),
        torch.tensor([[False, True]]))
    assert torch.equal(
        block_has_eos(t2, block_size=4),
        torch.tensor([[True, False, False]]))
    with pytest.raises(ValueError):
        block_has_eos(torch.zeros(2, 10, dtype=torch.long), block_size=4)
    with pytest.raises(ValueError):
        block_has_eos(torch.zeros(2, 8, dtype=torch.float32), block_size=4)
    with pytest.raises(ValueError):
        block_pair_valid_mask(torch.zeros(2, 4, dtype=torch.long),
                              block_size=4)


# ---------------------------------------------------------------------------
# Loss semantics, stop-gradient, no embedding input/grad
# ---------------------------------------------------------------------------
def test_block_loss_stop_gradient_sigreg_copy_gain_and_no_embedding_input():
    torch.manual_seed(3)
    model = _tiny_model(dim=32, layers=1, seq=64)
    head = build_block_head(32, 64, 64, seed=42)
    gen = torch.Generator().manual_seed(11)
    hidden = torch.randn(2, 64, 32, generator=gen, requires_grad=True)
    tokens = torch.randint(3, 64, (2, 64), generator=gen)
    # Insert EOS in row 1 block 0 so pair (0->1) invalid there.
    tokens[1, 5] = END_ID
    terms = block_jepa_loss(hidden, tokens, head=head, variant="block_dyn",
                            block_size=DEFAULT_BLOCK_SIZE, eos_id=END_ID,
                            jepa_weight=1.0, sigreg_weight=0.1)
    assert terms["valid_pairs"] == 1  # row0 only
    assert terms["candidate_pairs"] == 2
    assert terms["target_requires_grad"] is False
    assert terms["target"] is not None and not terms["target"].requires_grad
    assert terms["source"] is not None and not terms["source"].requires_grad
    assert terms["prediction"].requires_grad
    # Manual recomputation.
    pooled = block_pool_hidden(hidden.float(), 32)
    z_src = head.encode_blocks(pooled[:, :-1])
    pred = head.predictor_forward(z_src)
    target = head.encode_target(pooled[:, 1:])
    mask = block_pair_valid_mask(tokens, 32, END_ID).reshape(-1)
    manual_pred = pred.reshape(-1, 64)[mask]
    manual_target = target.reshape(-1, 64)[mask]
    manual_source = z_src.detach().reshape(-1, 64)[mask]
    assert torch.allclose(terms["prediction"], manual_pred, atol=1e-6)
    assert torch.allclose(terms["target"], manual_target, atol=1e-6)
    assert torch.allclose(terms["source"], manual_source, atol=1e-6)
    block_loss = F.smooth_l1_loss(manual_pred.float(),
                                  manual_target.float(), beta=1.0)
    copy_loss = F.smooth_l1_loss(manual_source.float(),
                                 manual_target.float(), beta=1.0)
    assert torch.allclose(terms["block_loss"], block_loss, atol=1e-6)
    assert terms["copy_loss"] == pytest.approx(float(copy_loss), rel=1e-5)
    expected_gain = 1.0 - float(block_loss.detach()) / float(copy_loss.detach())
    assert terms["prediction_gain"] == pytest.approx(expected_gain,
                                                     rel=1e-5, abs=1e-6)
    directions = random_directions(64, count=SIGREG_DIRECTIONS,
                                   seed=SIGREG_DIRECTION_SEED)
    expected_sig = sigreg(manual_pred.detach().float(), directions,
                          knots=SIGREG_KNOTS, t_max=SIGREG_T_MAX)
    assert torch.allclose(terms["sigreg_loss"], expected_sig, atol=1e-6)
    assert torch.allclose(
        terms["aux_loss"],
        terms["block_loss"] + 0.1 * terms["sigreg_loss"], atol=1e-6)
    assert (SIGREG_DIRECTIONS, SIGREG_KNOTS, SIGREG_T_MAX) == (256, 17, 3.0)
    assert DEFAULT_BETA == 1.0 and DEFAULT_SIGREG_WEIGHT == 0.1
    # Backward: gradients reach hidden/source and online E/predictor but never
    # target or frozen EMA projector; no tied-embedding involvement here.
    terms["aux_loss"].backward()
    assert hidden.grad is not None and torch.isfinite(hidden.grad).all()
    assert terms["target"].grad is None
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.projector.parameters())
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.predictor.parameters())
    assert all(p.grad is None for p in head.ema_projector.parameters())
    # No auxiliary gradient into the tied token embedding: the head never
    # receives token ids/embeddings and aux loss computed on a detached
    # hidden leaf writes zero grad to model.tok.weight.
    assert model.tok.weight.grad is None
    assert not any("tok" in k or "embed" in k for k in head.state_dict())
    # Token ids are used only for the EOS mask: changing non-EOS ids leaves
    # the prediction/loss identical (no token-id/embedding input to head).
    tokens_alt = tokens.clone()
    tokens_alt[tokens_alt != END_ID] = 7
    terms_alt = block_jepa_loss(hidden.detach(), tokens_alt, head=head,
                                variant="block_dyn")
    assert torch.allclose(terms_alt["block_loss"].detach(),
                          terms["block_loss"].detach(), atol=1e-6)
    # Shared hidden leaf independent of model: aux.backward leaves
    # model.tok.weight.grad None as well.
    h2 = torch.randn(2, 64, 32, requires_grad=True)
    t2 = block_jepa_loss(h2, tokens, head=head, variant="block_dyn")
    t2["aux_loss"].backward()
    assert model.tok.weight.grad is None
    # Zero valid pairs is finite and safe.
    h3 = torch.randn(2, 64, 32, requires_grad=True)
    all_eos = torch.full((2, 64), END_ID, dtype=torch.long)
    z = block_jepa_loss(h3, all_eos, head=head, variant="block_dyn")
    assert z["valid_pairs"] == 0 and z["candidate_pairs"] == 2
    assert float(z["block_loss"].detach()) == 0.0
    assert float(z["sigreg_loss"].detach()) == 0.0
    assert float(z["aux_loss"].detach()) == 0.0
    assert z["copy_loss"] is None and z["prediction_gain"] is None
    z["aux_loss"].backward()
    assert torch.isfinite(h3.grad).all()
    with pytest.raises(ValueError):
        block_jepa_loss(hidden, tokens, head=head, variant="bogus")
    with pytest.raises(ValueError):
        block_jepa_loss(hidden, tokens, head=None)


def test_perm_pairs_shifted_batch_row_deterministically():
    torch.manual_seed(9)
    head = build_block_head(8, 64, 64, seed=7)
    hidden = torch.randn(3, 64, 8, requires_grad=True)
    tokens = torch.randint(3, 50, (3, 64))
    tokens[1, 3] = END_ID  # invalidates row1 pair (block0 contains EOS)
    dyn = block_jepa_loss(hidden, tokens, head=head, variant="block_dyn",
                          block_size=32, eos_id=END_ID)
    perm = block_jepa_loss(hidden, tokens, head=head, variant="block_perm",
                           block_size=32, eos_id=END_ID)
    assert dyn["valid_pairs"] == perm["valid_pairs"] == 2  # rows 0 and 2
    assert perm["candidate_pairs"] == dyn["candidate_pairs"] == 3
    mask = block_pair_valid_mask(tokens, 32, END_ID).reshape(-1)
    pooled = block_pool_hidden(hidden.detach().float(), 32)
    target = head.encode_target(pooled[:, 1:])
    shifted = torch.roll(target, shifts=-1, dims=0)
    expected_target = shifted.reshape(-1, 64)[mask]
    assert torch.equal(perm["target"], expected_target)
    assert not perm["target"].requires_grad
    assert perm["target"].requires_grad is False
    # Deterministic across calls.
    perm2 = block_jepa_loss(hidden.detach(), tokens, head=head,
                            variant="block_perm", block_size=32, eos_id=END_ID)
    assert torch.equal(perm2["prediction"].detach(),
                       perm["prediction"].detach())
    assert torch.equal(perm2["target"], perm["target"])
    assert not torch.allclose(perm["block_loss"].detach(),
                              dyn["block_loss"].detach())
    # B=1 shift wraps to itself -> identical to truthful pairing.
    h1 = hidden[:1].detach().requires_grad_(True)
    t1 = tokens[:1]
    b1 = block_jepa_loss(h1, t1, head=head, variant="block_dyn",
                         block_size=32, eos_id=END_ID)
    p1 = block_jepa_loss(h1, t1, head=head, variant="block_perm",
                         block_size=32, eos_id=END_ID)
    assert torch.allclose(b1["block_loss"], p1["block_loss"], atol=1e-7)
    # Backward through perm loss reaches only predictions, not target.
    perm["aux_loss"].backward()
    assert hidden.grad is not None and torch.isfinite(hidden.grad).all()
    assert perm["target"].grad is None


def test_ema_update_decay_frozen_and_optimizer_exclusion():
    head = build_block_head(384, 64, 64, seed=55)
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    # Initial E_ema == E.
    for k, v in head.projector.state_dict().items():
        assert torch.equal(v, head.ema_projector.state_dict()[k])
    # Modify online parameters with a deterministic perturbation.
    with torch.no_grad():
        for i, p in enumerate(head.projector.parameters()):
            p.add_(torch.full_like(p, 0.25 * (i + 1)))
    old_ema = {k: v.detach().clone()
               for k, v in head.ema_projector.state_dict().items()}
    online = {k: v.detach().clone()
              for k, v in head.projector.state_dict().items()}
    head.update_ema(decay=DEFAULT_EMA_DECAY)
    assert DEFAULT_EMA_DECAY == 0.996
    for k, v in head.ema_projector.state_dict().items():
        expected = DEFAULT_EMA_DECAY * old_ema[k] + (
            1.0 - DEFAULT_EMA_DECAY) * online[k]
        assert torch.allclose(v, expected, atol=1e-7)
    # Online params unchanged by EMA update.
    for k, v in head.projector.state_dict().items():
        assert torch.equal(v, online[k])
    # Second update applies decay again.
    old2 = {k: v.detach().clone()
            for k, v in head.ema_projector.state_dict().items()}
    head.update_ema(decay=0.5)
    for k, v in head.ema_projector.state_dict().items():
        assert torch.allclose(v, 0.5 * old2[k] + 0.5 * online[k], atol=1e-7)
    # Head optimizer only sees the 10 trainable tensors / 53,888 params.
    opt = torch.optim.AdamW(head.trainable_parameters(), lr=6e-4)
    assert len(opt.param_groups) == 1
    assert len(opt.param_groups[0]["params"]) == 10
    assert sum(int(p.numel()) for g in opt.param_groups for p in g["params"]) \
        == 53_888
    ema_ids = {id(p) for p in head.ema_parameters()}
    assert not any(id(p) in ema_ids
                   for g in opt.param_groups for p in g["params"])
    # sync copy keeps EMA frozen.
    head.sync_ema_from_online()
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    assert all(p.grad is None for p in head.ema_projector.parameters())


# ---------------------------------------------------------------------------
# Hidden-rank / block probes
# ---------------------------------------------------------------------------
def test_hidden_rank_probe_and_block_mechanism_probe():
    model = _tiny_model(dim=32, layers=2, seq=64).eval()
    gen = torch.Generator().manual_seed(13)
    windows = torch.randint(3, 64, (2, 65), generator=gen)
    rank = trunk_hidden_rank_probe(model, windows, eos_id=END_ID)
    assert rank["schema"] == "atomzero.jepa_block.hidden_rank.v1"
    assert rank["samples"] == 2 * 64
    assert rank["dim"] == 32
    assert rank["n_windows"] == 2 and rank["seq"] == 64
    for key in ("effective_rank", "energy_fraction", "mean_cosine"):
        assert math.isfinite(rank[key])
    assert 0.0 <= rank["energy_fraction"] <= 1.0
    assert rank["sample_rule"] == "non-EOS token positions of x=window[:, :-1]"
    # EOS positions excluded from sample count.
    windows_eos = windows.clone()
    windows_eos[0, 0] = END_ID
    windows_eos[1, 5] = END_ID
    rank2 = trunk_hidden_rank_probe(model, windows_eos, eos_id=END_ID)
    assert rank2["samples"] == int((windows_eos[:, :-1] != END_ID).sum())
    assert rank2["samples"] == 2 * 64 - 2
    with pytest.raises(ValueError):
        trunk_hidden_rank_probe(model, torch.full((1, 65), END_ID))
    # Model training mode restored.
    model.train()
    trunk_hidden_rank_probe(model, windows)
    assert model.training
    model.eval()
    # Block probe.
    head = build_block_head(32, 64, 64, seed=21)
    probe = block_mechanism_probe(model, head, windows, eos_id=END_ID,
                                  block_size=32)
    assert probe["schema"] == "atomzero.jepa_block.probe.v1"
    assert probe["n_windows"] == 2 and probe["seq"] == 64
    assert probe["block_size"] == 32 and probe["num_blocks"] == 2
    assert probe["next_block_pairs"] == 1
    assert probe["candidate_pairs"] == 2 and probe["valid_pairs"] == 2
    assert probe["valid_transitions"] == 2
    assert probe["latent_dim"] == 64
    assert probe["pred"]["samples"] == 2 and probe["pred"]["dim"] == 64
    assert probe["target"]["samples"] == 2 and probe["target"]["dim"] == 64
    for key in ("block_loss", "latent_loss", "copy_loss", "prediction_gain",
                "sigreg_loss"):
        assert math.isfinite(probe[key])
    assert probe["block_loss"] == probe["latent_loss"]
    assert probe["prediction_gain"] == pytest.approx(
        1.0 - probe["block_loss"] / probe["copy_loss"], rel=1e-9)
    for prefix in ("pred", "target"):
        for key in ("effective_rank", "energy_fraction", "mean_cosine"):
            assert probe[f"{prefix}_{key}"] == probe[prefix][key]
    # EOS in one window's block removes its pair.
    win_eos = windows.clone()
    win_eos[0, 4] = END_ID
    probe2 = block_mechanism_probe(model, head, win_eos, eos_id=END_ID,
                                   block_size=32)
    assert probe2["valid_pairs"] == 1
    assert probe2["candidate_pairs"] == 2
    with pytest.raises(ValueError):
        block_mechanism_probe(model, None, windows)


# ---------------------------------------------------------------------------
# Slice manifest / builder contracts
# ---------------------------------------------------------------------------
def test_fresh_slice_manifest_sha_no_overlap_and_tamper():
    raw = MANIFEST_PATH.read_bytes()
    assert sha256_file(MANIFEST_PATH) == schema.EXPECTED_SLICE_MANIFEST_SHA256
    manifest = load_manifest()
    assert slices.validate_manifest(manifest, require_frozen=True) == []
    entry = manifest["slices"]["dev_fineweb_r20"]
    assert entry["sha256"] == schema.EXPECTED_SLICE_SHA256 == (
        "b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc")
    assert entry["token_start"] == 1_500_000_000
    assert entry["token_end_exclusive"] == 1_500_032_832
    assert entry["byte_start"] == 3_000_000_000
    assert entry["byte_end_inclusive"] == 3_000_065_663
    assert entry["bytes"] == 65_664
    assert slices.validate_r20_slice_ranges(entry) == []
    # R19 frozen manifest reference is pinned and untouched.
    r19_raw = R19_MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(r19_raw).hexdigest() == \
        schema.EXPECTED_R19_MANIFEST_SHA256
    r19_manifest = schema.strict_json_loads(r19_raw, "r19_manifest")
    assert set(r19_manifest["slices"]) == set(schema.EXPECTED_RESERVED_R19_SLICES)
    # Integer-disjoint from shard, D0, fresh_fineweb_far and all R19 slices.
    t0, t1 = entry["token_start"], entry["token_end_exclusive"]
    assert t0 >= schema.EXPECTED_SHARD_TOKENS
    for name in schema.EXPECTED_RESERVED_R19_SLICES:
        e = r19_manifest["slices"][name]
        assert t1 <= e["token_start"] or e["token_end_exclusive"] <= t0
    assert t1 <= r19_manifest["slices"]["dev_fineweb"]["token_start"] \
        or t0 >= r19_manifest["slices"]["dev_fineweb"][
            "token_end_exclusive"]
    # Tamper: range overlap with D0/shard/fresh_far detected.
    for name, bad_start in (("dev_fineweb", 1_000_000_000),
                            ("fresh_fineweb_far", 2_000_000_000),
                            ("shard", 500_000_000)):
        if name == "shard":
            bad = entry.copy()
            bad["token_start"] = 500_000_000
            bad["token_end_exclusive"] = 500_000_000 + 32_832
            bad["byte_start"] = 2 * bad["token_start"]
            bad["byte_end_inclusive"] = 2 * bad["token_end_exclusive"] - 1
            msg = slices.validate_r20_slice_ranges(bad)
            assert msg
        else:
            bad = entry.copy()
            start = r19_manifest["slices"][name]["token_start"]
            bad["token_start"] = start
            bad["token_end_exclusive"] = start + 32_832
            bad["byte_start"] = 2 * start
            bad["byte_end_inclusive"] = 2 * (start + 32_832) - 1
            assert slices.validate_r20_slice_ranges(bad)
    bad_sha = copy.deepcopy(manifest)
    bad_sha["slices"]["dev_fineweb_r20"]["sha256"] = "0" * 64
    assert slices.validate_manifest(bad_sha)
    bad_status = copy.deepcopy(manifest)
    bad_status["status"] = "draft"
    assert slices.validate_manifest(bad_status, require_frozen=True)
    bad_res = copy.deepcopy(manifest)
    bad_res["r19_reference"]["reserved_slices"][1]["sha256"] = "0" * 64
    assert slices.validate_manifest(bad_res)
    bad_overlap = copy.deepcopy(manifest)
    bad_overlap["overlap_checks"][
        "r20_slice_disjoint_from_r19_fresh_fineweb_far"] = False
    assert slices.validate_manifest(bad_overlap)
    # Frozen manifest verifies with expected pin; wrong pin fails.
    ok = slices.verify_existing_manifest(
        MANIFEST_PATH, expected_sha256=schema.EXPECTED_SLICE_MANIFEST_SHA256)
    assert ok["ok"] is True
    bad = slices.verify_existing_manifest(
        MANIFEST_PATH, expected_sha256="0" * 64)
    assert bad["ok"] is False
    # Cached wrong slice bytes fail closed in build_manifest.
    cache = MANIFEST_PATH.parent / "__nonexistent_cache__"
    # use tmp dir via fixture-free temp under pytest temp? create temp file
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        (cache / "dev_fineweb_r20.bin").write_bytes(b"0" * 65_664)
        with pytest.raises(slices.FreezeError):
            slices.build_manifest(slice_cache=cache)
    assert not cache.exists()


# ---------------------------------------------------------------------------
# Config / schema / runner preflight / seed scan contracts
# ---------------------------------------------------------------------------
def test_config_pins_schema_validation_and_runner_contracts():
    raw = CFG_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == schema.EXPECTED_CONFIG_SHA256
    assert schema.lf_normalized_sha256(raw) == schema.EXPECTED_CONFIG_SHA256_LF
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    assert schema.frozen_config_problems(cfg, raw) == []
    assert schema.verify_source_pins(cfg, REPO) == []
    assert cfg["seeds"] == [20261301, 20261302, 20261303]
    assert cfg["seed_freshness"]["reserved_stage1_seeds"] == [
        20261311, 20261312, 20261313]
    assert cfg["corpus"]["dev_slice"] == "dev_fineweb_r20"
    assert cfg["corpus"]["dev_slice_sha256"] == schema.EXPECTED_SLICE_SHA256
    assert cfg["corpus"]["slices_manifest_sha256"] == \
        schema.EXPECTED_SLICE_MANIFEST_SHA256
    assert 20261251 in [r[0] for r in
                        cfg["seed_freshness"]["forbidden_consumed_seed_ranges"]]
    # Config mutation rejection.
    mutations = [
        lambda c: c.__setitem__("seeds", [20261301, 20261302, 20261304]),
        lambda c: c.__setitem__("seeds", [20261301, 20261302, 20261311]),
        lambda c: c["arms"]["block_dyn"].__setitem__(
            "expected_head_params", 1),
        lambda c: c["arms"]["block_perm"].__setitem__(
            "expected_ema_projector_params", 0),
        lambda c: c["arms"]["base"].__setitem__(
            "jepa_cli_args", ["--jepa-mode", "block_next"]),
        lambda c: c["model"].__setitem__("dim", 385),
        lambda c: c["recipe"].__setitem__("block_size", 16),
        lambda c: c["recipe"].__setitem__("steps", 1525),
        lambda c: c["eval"].__setitem__("stage0_slices",
                                        ["dev_fineweb_r20", "fresh_code"]),
        lambda c: c["corpus"].__setitem__("dev_slice_sha256", "0" * 64),
        lambda c: c["corpus"].__setitem__("slices_manifest_sha256", "0" * 64),
        lambda c: c["decision"]["thresholds"].__setitem__(
            "mean_delta_fresh_nats", -0.01),
        lambda c: c["decision"]["thresholds"].__setitem__(
            "min_block_effective_rank", 3.0),
        lambda c: c["decision"].__setitem__("all_runs_required", 6),
        lambda c: c["gate_rule"].__setitem__("verdict_rule", "always PASS"),
        lambda c: c["budget"].__setitem__("cost_usd", 5.0),
        lambda c: c["runner"].__setitem__("require_cuda", False),
        lambda c: c["seed_freshness"]["required_seeds"].append(20261301),
        lambda c: c.__setitem__("extra_key", 1),
    ]
    for mutate in mutations:
        bad = copy.deepcopy(cfg)
        mutate(bad)
        assert schema.validate_config(bad), "mutation not rejected"
    pin_bad = copy.deepcopy(cfg)
    pin_bad["source_pins"]["src/atomzero/jepa_block.py"] = "0" * 64
    assert schema.verify_source_pins(pin_bad, REPO)
    assert schema.validate_config(pin_bad) == []
    assert schema.frozen_config_problems(cfg, raw + b" ")
    # Raw/canonical/design/pins.
    assert sha256_file(DESIGN_PATH) == cfg["design_proposal_sha256"]
    assert DESIGN_PATH.is_file() and PREGR_PATH.is_file()
    # CPU param audit / trainer config mirror / CLI help.
    audit = runner.cpu_param_audit(cfg)
    assert audit["ok"] is True, audit["problems"]
    assert audit["trunk_params"] == 13_791_401
    assert audit["head_params"] == 53_888
    assert audit["ema_projector_params"] == 24_768
    assert audit["extra_params_incl_frozen"] == 78_656
    assert audit["total_trainable_params"] == 13_845_289
    assert runner.audit_cli_help(REPO, cfg) == []
    # Command builders.
    ws = REPO
    corpus = ws / cfg["corpus"]["local_shard_path"]
    ckpt = REPO / "artifacts" / "x" / "ckpt"
    for arm in schema.EXPECTED_ARMS:
        cmd = runner.build_train_cmd(ws, cfg, arm, 20261301, corpus, ckpt)
        assert cmd[1].endswith("train_lm_block_jepa.py")
        flags = cmd[2:]
        assert flags[0:2] == ["--corpus", str(corpus)]
        assert flags[2:4] == ["--out", str(ckpt)]
        assert flags[4:] == schema.expected_trainer_flags(arm, 20261301)
        if arm == "base":
            assert not any(f.startswith("--jepa") or
                           f.startswith("--block") or
                           f in ("--ema-decay", "--proj-dim", "--pred-hidden")
                           for f in flags)
        else:
            assert "--jepa-mode" in flags and "--ema-decay" in flags
    eval_cmd = runner.build_eval_cmd(
        ws, cfg, ckpt, corpus, ws / "data" / "tok.json",
        MANIFEST_PATH, REPO / "artifacts" / "slices", REPO / "eval.json")
    for required in ("--checkpoint", "--corpus", "--tokenizer",
                     "--manifest", "--slice-dir", "--slices",
                     "dev_fineweb_r20", "--expected-corpus-sha256",
                     "--expected-tokenizer-sha256",
                     "--expected-manifest-sha256"):
        assert required in eval_cmd
    assert eval_cmd[eval_cmd.index("--slices") + 1] == "dev_fineweb_r20"
    # Trainer flag guards fail closed.
    p = trainer.build_parser()
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            ["--dim", "384", "--seq", "512", "--seed", "1",
             "--jepa-mode", "block_next", "--block-size", "16"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            ["--dim", "384", "--seq", "512", "--seed", "1",
             "--jepa-mode", "block_next", "--ema-decay", "0.99"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            ["--jepa-mode", "block_next", "--ddp"]))
    # Base mode default-off guard rejects non-default block flags.
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            ["--dim", "384", "--seq", "512", "--seed", "1",
             "--block-size", "16"]))


def test_seed_scan_semantics_and_artifact_validation(tmp_path: Path):
    allow = set(schema.SEED_FRESHNESS_SPEC["allowlist_paths"])
    seeds = [str(s) for s in schema.EXPECTED_SEEDS]
    reserved = [str(s) for s in schema.RESERVED_STAGE1_SEEDS]
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], check=True,
                   capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email",
                    "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"],
                   check=True)
    (repo / "research").mkdir()
    (repo / "docs").mkdir()
    (repo / ".gitignore").write_text("ignored/\n", encoding="utf-8")
    (repo / "research" / "bad.json").write_text(
        '{"seed": 20261301}\n', encoding="utf-8")
    (repo / "docs" / "JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md").write_text(
        "seed 20261302 and 20261311 declared by design\n", encoding="utf-8")
    (repo / "ignored").mkdir()
    (repo / "ignored" / "old_artifact.json").write_text(
        '{"seed": 20261303}\n', encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True,
                   capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "seed test"],
                   check=True, capture_output=True)
    allowed, forbidden, hits = runner.scan_worktree_files(
        repo, seeds + reserved, allow, "worktree")
    assert hits == 3  # bad.json + design doc line (2 seeds) ; ignored skipped
    assert len(forbidden) == 1 and forbidden[0]["seed"] == 20261301
    assert forbidden[0]["path"] == "research/bad.json"
    assert len(allowed) == 2
    # Untracked text file outside allowlist is detected.
    (repo / "research" / "untracked.py").write_text(
        "SEED = 20261312\n", encoding="utf-8")
    a2, f2, _ = runner.scan_worktree_files(
        repo, seeds + reserved, allow, "worktree")
    assert any(h["seed"] == 20261312 and
               h["path"] == "research/untracked.py" for h in f2)
    # Git history scan classifies allowlisted vs forbidden paths.
    ha, hf, commits, ok = runner.scan_git_history(
        repo, seeds + reserved, allow)
    assert ok is True and commits
    assert any(h["path"] == "research/bad.json" for h in hf)
    assert any(h["path"].endswith(
        "JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md") for h in ha)
    # Seed-scan artifact validation and tamper.
    roots = ["a", "b"]
    scan = {
        "schema": schema.SEED_SCAN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "created_utc": "2026-12-29T00:00:00Z",
        "ok": True,
        "required_seeds": list(schema.EXPECTED_SEEDS),
        "reserved_stage1_seeds": list(schema.RESERVED_STAGE1_SEEDS),
        "scanned_tokens": seeds + reserved,
        "allowlist_paths": schema.SEED_FRESHNESS_SPEC["allowlist_paths"],
        "scanned_roots": roots,
        "scanned_roots_sha256": schema.canonical_json_sha256(roots),
        "coverage": {
            "main_repo_scanned": True, "all_worktrees_scanned": True,
            "git_history_checked": True, "temp_top_level_scanned": True,
            "worktrees_scanned": 2},
        "allowlisted_hit_count": 0,
        "allowlisted_hits": [],
        "forbidden_hits": [],
        "errors": [],
    }
    assert schema.validate_seed_scan(scan) == []
    bad = copy.deepcopy(scan)
    bad["forbidden_hits"] = [{
        "seed": 20261301, "path": "x.json", "line": 1,
        "source": "untracked_text", "root": "r", "allowlisted": False}]
    assert schema.validate_seed_scan(bad)
    bad = copy.deepcopy(scan)
    bad["scanned_roots_sha256"] = "0" * 64
    assert schema.validate_seed_scan(bad)
    bad = copy.deepcopy(scan)
    bad["reserved_stage1_seeds"] = [20261311]
    assert schema.validate_seed_scan(bad)


# ---------------------------------------------------------------------------
# Default-off baseline bit-exactness
# ---------------------------------------------------------------------------
def test_default_off_baseline_bit_exact_vs_round19_trainer(tmp_path: Path):
    rng = np.random.default_rng(123)
    corpus = tmp_path / "corpus.bin"
    rng.integers(3, 64, size=20_000, dtype=np.uint16).tofile(corpus)
    common = [
        "--dim", "32", "--layers", "2", "--heads", "4", "--ff", "48",
        "--seq", "64", "--batch", "2", "--grad-accum", "1", "--steps", "2",
        "--lr", "0.001", "--warmup", "1", "--seed", "123", "--log-every",
        "1", "--save-every", "2", "--val-every", "0", "--causal-sdpa",
        "--no-checkpoint", "--modern-block", "--optimizer", "muon",
        "--device", "cpu", "--corpus", str(corpus)]
    out_a = tmp_path / "r19"
    out_b = tmp_path / "r20_none"
    env = _env()
    for script, out in (("research/train_dense_lm.py", out_a),
                        ("research/train_lm_block_jepa.py", out_b)):
        res = subprocess.run(
            [sys.executable, str(REPO / script), "--out", str(out)] + common,
            cwd=str(REPO), env=env, capture_output=True, text=True,
            timeout=300)
        assert res.returncode == 0, res.stdout + res.stderr
    # Checkpoint bytes are bit-identical (default-off consumes no extra RNG,
    # no head/optimizer and writes the baseline-exact payload).
    assert sha256_file(out_a / "model.pt") == sha256_file(out_b / "model.pt")
    ca = torch.load(out_a / "model.pt", map_location="cpu",
                    weights_only=False)
    cb = torch.load(out_b / "model.pt", map_location="cpu",
                    weights_only=False)
    assert set(ca) == set(cb)
    assert hash_state_dict(ca["state"]) == hash_state_dict(cb["state"])
    assert json.dumps(ca["optimizer"], sort_keys=True, default=str) == \
        json.dumps(cb["optimizer"], sort_keys=True, default=str)
    assert ca["sampler"] == cb["sampler"]
    assert torch.equal(ca["torch_rng"], cb["torch_rng"])
    assert ca["scaler"] == cb["scaler"]
    assert not any(k.startswith("jepa") for k in cb)
    assert not any(k in cb for k in (
        "trunk_params", "head_params", "ema_projector_params",
        "initial_trunk_hash", "final_trunk_hash"))
    # Baseline log rows are key-exact; deterministic fields match.
    rows_a = [json.loads(line) for line in
              (out_a / "train_log.jsonl").read_text().splitlines()]
    rows_b = [json.loads(line) for line in
              (out_b / "train_log.jsonl").read_text().splitlines()]
    assert len(rows_a) == len(rows_b) == 2
    for ra, rb in zip(rows_a, rows_b):
        assert set(ra) == set(rb) == {
            "step", "loss", "lr", "tokens", "tok_s", "elapsed_s"}
        for key in ("step", "loss", "lr", "tokens"):
            assert ra[key] == rb[key]
    # Block-mode config guards.
    assert trainer.resolve_jepa_config(
        trainer.build_parser().parse_args([
            "--dim", "32", "--seq", "64", "--seed", "1",
            "--jepa-mode", "block_next", "--jepa-weight", "1.0",
            "--jepa-sigreg-weight", "0.1", "--block-size", "32",
            "--proj-dim", "64", "--pred-hidden", "64",
            "--ema-decay", "0.996"]))["mode"] == "block_next"


# ---------------------------------------------------------------------------
# Tiny CPU 2-step block smoke (explicitly NOT gate evidence)
# ---------------------------------------------------------------------------
def test_tiny_cpu_block_smoke_2steps_not_gate_evidence(tmp_path: Path):
    rng = np.random.default_rng(11)
    corpus = tmp_path / "corpus.bin"
    rng.integers(3, 64, size=20_000, dtype=np.uint16).tofile(corpus)
    out = tmp_path / "block_smoke"
    env = _env()
    flags = [
        "--dim", "32", "--layers", "1", "--heads", "4", "--ff", "48",
        "--seq", "64", "--batch", "2", "--grad-accum", "1", "--steps", "2",
        "--lr", "0.001", "--warmup", "1", "--seed", "123", "--log-every",
        "1", "--save-every", "2", "--val-every", "0", "--causal-sdpa",
        "--no-checkpoint", "--modern-block", "--optimizer", "muon",
        "--device", "cpu", "--corpus", str(corpus),
        "--jepa-mode", "block_next", "--jepa-weight", "1.0",
        "--jepa-sigreg-weight", "0.1", "--block-size", "32",
        "--proj-dim", "64", "--pred-hidden", "64", "--ema-decay", "0.996"]
    res = subprocess.run(
        [sys.executable, str(REPO / "research" / "train_lm_block_jepa.py"),
         "--out", str(out)] + flags,
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr
    ckpt = torch.load(out / "model.pt", map_location="cpu",
                      weights_only=False)
    assert ckpt["step"] == 2
    assert ckpt["seen"] == 256
    assert ckpt["jepa_config"]["mode"] == "block_next"
    assert ckpt["jepa_config"]["variant"] == "block_dyn"
    assert ckpt["jepa_config"]["block_size"] == 32
    assert ckpt["jepa_config"]["proj_dim"] == 64
    assert ckpt["jepa_config"]["pred_hidden"] == 64
    assert ckpt["jepa_config"]["ema_decay"] == 0.996
    assert ckpt["head_params"] == 31_360  # dim32 projector 2240 + predictor
    assert ckpt["ema_projector_params"] == 2_240
    assert ckpt["extra_params_incl_frozen"] == 33_600
    assert ckpt["total_trainable_params"] == ckpt["trunk_params"] + 31_360
    assert ckpt["initial_trunk_hash"] != ckpt["final_trunk_hash"]
    assert ckpt["final_trunk_hash"] == hash_state_dict(ckpt["state"])
    # Head round-trips; EMA stayed frozen and was updated.
    head = BlockJepaHead(32, 64, 64)
    head.load_state_dict(ckpt["jepa_head"], strict=True)
    assert any(not torch.equal(
        head.projector.state_dict()[k],
        head.ema_projector.state_dict()[k])
        for k in head.projector.state_dict())
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    # Head optimizer state has only 10 trainable tensors, never EMA.
    opt = ckpt["jepa_head_optimizer"]
    assert len(opt["param_groups"]) == 1
    assert len(opt["param_groups"][0]["params"]) == 10
    assert len(opt["state"]) == 10
    rows = [json.loads(line) for line in
            (out / "train_log.jsonl").read_text().splitlines()]
    assert len(rows) == 2
    for row in rows:
        for key in ("ce_loss", "jepa_aux_loss", "block_loss", "sigreg_loss",
                    "head_lr", "jepa_valid_pairs"):
            assert key in row
        assert math.isfinite(row["loss"])
        assert row["jepa_valid_pairs"] > 0
    assert rows[-1]["step"] == 2 and rows[-1]["tokens"] == 256
    # This is a tiny build smoke only, explicitly not gate evidence.
    assert ckpt["config"]["dim"] == 32


# ---------------------------------------------------------------------------
# Aggregate contracts: PASS, NO-GO, boundary, tamper -> NO-DATA
# ---------------------------------------------------------------------------
def _write_json(path: Path, obj: dict) -> bytes:
    raw = (json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True) +
           "\n").encode("ascii")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return raw


def _collapse(samples: int, dim: int, rank: float, energy: float,
              cosine: float) -> dict:
    return {"samples": samples, "dim": dim, "effective_rank": rank,
            "energy_fraction": energy, "mean_cosine": cosine}


def _block_probe_dict(*, fresh: bool, variant: str,
                      block_rank: float = 12.0,
                      block_energy: float = 0.5,
                      block_cosine: float = 0.2,
                      target_rank: float = 14.0,
                      target_energy: float = 0.6,
                      target_cosine: float = 0.1,
                      block_loss: float = 0.5,
                      copy_loss: float = 1.0,
                      fixed_window_sha: str = "a" * 64,
                      fresh_window_sha: str = "b" * 64) -> dict:
    windows = 64 if fresh else 8
    valid = windows * 15
    gain = 1.0 - block_loss / copy_loss
    pred = _collapse(valid, 64, block_rank, block_energy, block_cosine)
    target = _collapse(valid, 64, target_rank, target_energy, target_cosine)
    out = {
        "schema": schema.BLOCK_PROBE_SCHEMA,
        "probe_name": "dev_fineweb_r20" if fresh else
        "fixed_first_8_e0_windows",
        "n_windows": windows, "windows": windows, "seq": 512,
        "eos_id": 2, "block_size": 32, "num_blocks": 16,
        "next_block_pairs": 15, "candidate_pairs": windows * 15,
        "valid_pairs": valid, "valid_transitions": valid, "latent_dim": 64,
        "head_params": 53_888, "ema_projector_params": 24_768,
        "jepa_variant": variant,
        "block_loss": block_loss, "latent_loss": block_loss,
        "copy_loss": copy_loss, "prediction_gain": gain, "sigreg_loss": 0.1,
        "pred": pred, "target": target,
        "pred_samples": valid, "pred_dim": 64,
        "pred_effective_rank": block_rank,
        "pred_energy_fraction": block_energy,
        "pred_mean_cosine": block_cosine,
        "target_samples": valid, "target_dim": 64,
        "target_effective_rank": target_rank,
        "target_energy_fraction": target_energy,
        "target_mean_cosine": target_cosine,
    }
    if fresh:
        out["windows_sha256"] = fresh_window_sha
    else:
        out["probe_windows"] = 8
        out["window_token_sha256"] = fixed_window_sha
    return out


def _hidden_probe_dict(*, probe_rank: float, probe_energy: float,
                       fresh_rank: float, fresh_energy: float,
                       fixed_window_sha: str = "a" * 64,
                       fresh_window_sha: str = "b" * 64) -> dict:
    return {
        "schema": schema.HIDDEN_PROBE_SCHEMA,
        "eos_id": 2,
        "sample_rule": "non-EOS token positions of x=window[:, :-1]",
        "probe": {
            "name": "fixed_first_8_e0_windows", "probe_windows": 8,
            "n_windows": 8, "seq": 512,
            "window_token_sha256": fixed_window_sha,
            "samples": 4096, "dim": 384,
            "effective_rank": probe_rank, "energy_fraction": probe_energy,
            "mean_cosine": 0.2,
        },
        "fresh_slice": {
            "name": "dev_fineweb_r20", "n_windows": 64, "seq": 512,
            "windows_sha256": fresh_window_sha,
            "samples": 32768, "dim": 384,
            "effective_rank": fresh_rank, "energy_fraction": fresh_energy,
            "mean_cosine": 0.2,
        },
        "probe_window_token_sha256": fixed_window_sha,
        "fresh_slice_windows_sha256": fresh_window_sha,
    }


def _make_aggregate_fixture(tmp_path: Path, *, overrides: dict | None = None
                            ) -> Path:
    """Build a schema-valid synthetic 9-run artifact tree (no torch load)."""
    overrides = overrides or {}
    cfg = load_cfg()
    manifest_sha = schema.EXPECTED_SLICE_MANIFEST_SHA256
    fixed_window_sha = overrides.get("fixed_window_sha", "a" * 64)
    fresh_window_sha = overrides.get("fresh_window_sha", "b" * 64)
    e0_sha = overrides.get("e0_sha", "c" * 64)
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    (artifacts / "slices").mkdir(exist_ok=True)
    roots = ["synthetic-root"]
    seed_scan = {
        "schema": schema.SEED_SCAN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "created_utc": "2026-12-29T00:00:00Z",
        "ok": True,
        "required_seeds": list(schema.EXPECTED_SEEDS),
        "reserved_stage1_seeds": list(schema.RESERVED_STAGE1_SEEDS),
        "scanned_tokens": [str(s) for s in list(schema.EXPECTED_SEEDS)
                           + list(schema.RESERVED_STAGE1_SEEDS)],
        "allowlist_paths": schema.SEED_FRESHNESS_SPEC["allowlist_paths"],
        "scanned_roots": roots,
        "scanned_roots_sha256": schema.canonical_json_sha256(roots),
        "coverage": {
            "main_repo_scanned": True, "all_worktrees_scanned": True,
            "git_history_checked": True, "temp_top_level_scanned": True,
            "worktrees_scanned": 2},
        "allowlisted_hit_count": 0, "allowlisted_hits": [],
        "forbidden_hits": [], "errors": [],
    }
    seed_scan_raw = _write_json(artifacts / "seed_scan.json", seed_scan)
    seed_scan_sha = hashlib.sha256(seed_scan_raw).hexdigest()
    for seed in schema.EXPECTED_SEEDS:
        init_hash = hashlib.sha256(f"init-{seed}".encode()).hexdigest()
        order_hash = hashlib.sha256(f"order-{seed}".encode()).hexdigest()
        sampler_hash = hashlib.sha256(f"sampler-{seed}".encode()).hexdigest()
        for arm in schema.EXPECTED_ARMS:
            run_id = schema.run_id_for(arm, seed)
            spec = schema.arm_spec(arm)
            # Per-arm/seed metrics; defaults satisfy all gates.
            base_loss = 4.0
            dyn_loss = base_loss - 0.01
            perm_loss = base_loss - 0.002
            loss = (base_loss if arm == "base" else
                    dyn_loss if arm == "block_dyn" else perm_loss)
            loss = overrides.get(f"{arm}_{seed}_loss", loss)
            probe_rank = overrides.get("block_rank", 12.0)
            probe_energy = overrides.get("block_energy", 0.5)
            probe_cosine = overrides.get("block_cosine", 0.2)
            target_rank = overrides.get("target_rank", 14.0)
            target_energy = overrides.get("target_energy", 0.6)
            target_cosine = overrides.get("target_cosine", 0.1)
            block_loss = overrides.get("block_loss", 0.5)
            copy_loss = overrides.get("copy_loss", 1.0)
            base_probe_rank = overrides.get("base_probe_rank", 180.0)
            base_probe_energy = overrides.get("base_probe_energy", 0.93)
            primary_probe_rank = overrides.get("primary_probe_rank", 170.0)
            primary_probe_energy = overrides.get(
                "primary_probe_energy", 0.92)
            base_fresh_rank = overrides.get("base_fresh_rank", 175.0)
            base_fresh_energy = overrides.get("base_fresh_energy", 0.93)
            primary_fresh_rank = overrides.get(
                "primary_fresh_rank", 165.0)
            primary_fresh_energy = overrides.get(
                "primary_fresh_energy", 0.92)
            if arm == "base":
                p_rank, p_energy = base_probe_rank, base_probe_energy
                f_rank, f_energy = base_fresh_rank, base_fresh_energy
            elif arm == "block_dyn":
                p_rank, p_energy = primary_probe_rank, primary_probe_energy
                f_rank, f_energy = primary_fresh_rank, primary_fresh_energy
            else:
                p_rank, p_energy = 160.0, 0.91
                f_rank, f_energy = 155.0, 0.91
            e0_loss = overrides.get(f"{arm}_{seed}_e0_loss", 4.05)
            trunk_hash = hashlib.sha256(
                f"trunk-{arm}-{seed}".encode()).hexdigest()
            ckpt_dir = artifacts / run_id / "ckpt"
            ckpt_dir.mkdir(parents=True, exist_ok=True)
            ckpt_bytes = f"ckpt-{run_id}".encode("ascii")
            (ckpt_dir / "model.pt").write_bytes(ckpt_bytes)
            ckpt_sha = hashlib.sha256(ckpt_bytes).hexdigest()
            hidden = _hidden_probe_dict(
                probe_rank=p_rank, probe_energy=p_energy,
                fresh_rank=f_rank, fresh_energy=f_energy,
                fixed_window_sha=fixed_window_sha,
                fresh_window_sha=fresh_window_sha)
            probes = None
            fresh_probe = None
            probe_summary = None
            fresh_probe_summary = None
            if arm == "base":
                probe_status = "skipped_no_jepa_head"
            else:
                probe_status = "ok"
                probes = _block_probe_dict(
                    fresh=False, variant=spec["variant"],
                    block_rank=probe_rank, block_energy=probe_energy,
                    block_cosine=probe_cosine, target_rank=target_rank,
                    target_energy=target_energy,
                    target_cosine=target_cosine, block_loss=block_loss,
                    copy_loss=copy_loss, fixed_window_sha=fixed_window_sha,
                    fresh_window_sha=fresh_window_sha)
                fresh_probe = _block_probe_dict(
                    fresh=True, variant=spec["variant"],
                    block_rank=probe_rank, block_energy=probe_energy,
                    block_cosine=probe_cosine, target_rank=target_rank,
                    target_energy=target_energy,
                    target_cosine=target_cosine, block_loss=block_loss,
                    copy_loss=copy_loss, fixed_window_sha=fixed_window_sha,
                    fresh_window_sha=fresh_window_sha)
                probe_summary = {
                    "pred_effective_rank": probe_rank,
                    "pred_energy_fraction": probe_energy,
                    "pred_mean_cosine": probe_cosine,
                    "target_effective_rank": target_rank,
                    "target_energy_fraction": target_energy,
                    "target_mean_cosine": target_cosine,
                    "prediction_gain": 1.0 - block_loss / copy_loss,
                    "block_loss": block_loss, "copy_loss": copy_loss,
                    "valid_pairs": 120,
                }
                fresh_probe_summary = {
                    "pred_effective_rank": probe_rank,
                    "pred_energy_fraction": probe_energy,
                    "pred_mean_cosine": probe_cosine,
                    "target_effective_rank": target_rank,
                    "target_energy_fraction": target_energy,
                    "target_mean_cosine": target_cosine,
                    "prediction_gain": 1.0 - block_loss / copy_loss,
                    "block_loss": block_loss, "copy_loss": copy_loss,
                    "valid_pairs": 960,
                }
            dev_loss = loss
            dev_obj = {
                "name": "dev_fineweb_r20",
                "role": "stage0_local_pilot_only", "domain": "fineweb_edu",
                "token_start": 1_500_000_000,
                "token_end_exclusive": 1_500_032_832,
                "byte_start": 3_000_000_000,
                "byte_end_inclusive": 3_000_065_663,
                "bytes": 65_664, "sha256": schema.EXPECTED_SLICE_SHA256,
                "verified_sha256": schema.EXPECTED_SLICE_SHA256,
                "verified": True, "loss": dev_loss,
                "ppl": math.exp(min(dev_loss, 20.0)),
                "bpb": dev_loss / math.log(2.0),
                "tokens": 32_768, "decoded_bytes": 65_536,
                "windows": 64, "seq": 512,
                "windows_sha256": fresh_window_sha,
            }
            e0 = {
                "loss": e0_loss, "ppl": math.exp(min(e0_loss, 20.0)),
                "bpb": e0_loss / math.log(2.0), "tokens": 32_768,
                "decoded_bytes": 65_536, "windows": 64, "seq": 512,
                "windows_sha256": e0_sha, "params": 13_791_401,
            }
            eval_obj = {
                "schema": schema.EVAL_SCHEMA, "harness": "jepa_round20",
                "created_utc": "2026-12-29T00:00:00Z", "ok": True,
                "problems": [],
                "checkpoint_dir": "ckpt", "checkpoint_model_pt_path": "ckpt",
                "checkpoint_model_pt_sha256": ckpt_sha,
                "checkpoint_sha256": ckpt_sha,
                "checkpoint_config": schema.P15_MODEL,
                "checkpoint_config_sha256": schema.canonical_json_sha256(
                    schema.P15_MODEL),
                "config": schema.P15_MODEL,
                "config_sha256": schema.canonical_json_sha256(
                    schema.P15_MODEL),
                "checkpoint_step": 1526, "checkpoint_seen": 50_003_968,
                "step": 1526, "seen": 50_003_968,
                "trunk_params": 13_791_401, "params": 13_791_401,
                "trunk_state_sha256": trunk_hash,
                "head_params": spec["expected_head_params"],
                "ema_projector_params":
                    spec["expected_ema_projector_params"],
                "extra_params_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "total_trainable_params":
                    spec["expected_total_trainable_params"],
                "jepa_head_present": arm != "base",
                "jepa_config": schema.arm_jepa_config(arm, seed),
                "device": "cuda",
                "corpus": {
                    "path": "corpus", "bytes": 1_000_000_000,
                    "tokens": 500_000_000,
                    "sha256": schema.EXPECTED_SHARD_SHA256,
                    "windows": 64, "seq": 512,
                    "e0_windows_sha256": e0_sha},
                "tokenizer": {"path": "tok", "bytes": 551_291,
                              "sha256": schema.EXPECTED_TOKENIZER_SHA256},
                "manifest": {
                    "path": "manifest",
                    "sha256": manifest_sha,
                    "schema": "atomzero.jepa_round20.slices.manifest.v1",
                    "status": "frozen"},
                "manifest_sha256": manifest_sha,
                "slices_requested": ["dev_fineweb_r20"],
                "slice_results": {"dev_fineweb_r20": dev_obj},
                "slices": {"dev_fineweb_r20": dev_obj},
                "dev_r20": dev_obj,
                "fresh_domains": {}, "fresh_macro": None,
                "fresh_macro_status": "not_applicable",
                "reserved_r19_slices_scored": [],
                "e0": e0,
                "block_probe_status": probe_status,
                "probe_status": probe_status,
                "probes": probes,
                "block_probe_fresh_slice": fresh_probe,
                "hidden_probe_status": "ok",
                "hidden_probe": hidden,
                "probe_batch_size": 8,
            }
            eval_raw = _write_json(
                artifacts / run_id / "eval.json", eval_obj)
            eval_sha = hashlib.sha256(eval_raw).hexdigest()
            exp_params = {
                "trunk": spec["expected_trunk_params"],
                "head_trainable": spec["expected_head_params"],
                "ema_projector_frozen":
                    spec["expected_ema_projector_params"],
                "extra_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "total_trainable":
                    spec["expected_total_trainable_params"],
            }
            row = {"step": 1526, "loss": 4.1, "lr": 6e-5,
                   "tokens": 50_003_968, "tok_s": 30_000.0,
                   "elapsed_s": 1500.0}
            if arm != "base":
                row.update({
                    "ce_loss": 3.6, "jepa_aux_loss": 0.5,
                    "block_loss": block_loss, "sigreg_loss": 0.1,
                    "latent_loss": block_loss, "copy_loss": copy_loss,
                    "block_prediction_gain": 1.0 - block_loss / copy_loss,
                    "prediction_gain": 1.0 - block_loss / copy_loss,
                    "jepa_valid_pairs": 3600,
                    "jepa_candidate_pairs": 3840,
                    "head_lr": 6e-5, "jepa_mode": spec["trainer_jepa_mode"],
                })
            hidden_summary = {
                "probe_effective_rank": p_rank,
                "probe_energy_fraction": p_energy,
                "probe_mean_cosine": 0.2, "probe_samples": 4096,
                "probe_window_token_sha256": fixed_window_sha,
                "fresh_effective_rank": f_rank,
                "fresh_energy_fraction": f_energy,
                "fresh_mean_cosine": 0.2, "fresh_samples": 32768,
                "fresh_windows_sha256": fresh_window_sha,
            }
            run_obj = {
                "schema": schema.RUN_SCHEMA,
                "harness": schema.EXPECTED_HARNESS,
                "round": schema.EXPECTED_ROUND,
                "stage": schema.EXPECTED_STAGE,
                "name": schema.EXPECTED_NAME,
                "run_id": run_id, "arm": arm, "seed": seed,
                "order_index": schema.expected_run_order().index(run_id),
                "config_sha256": schema.EXPECTED_CONFIG_SHA256,
                "config_sha256_lf": schema.EXPECTED_CONFIG_SHA256_LF,
                "config_canonical_sha256":
                    schema.EXPECTED_CONFIG_CANONICAL_SHA256,
                "slice_manifest_sha256": manifest_sha,
                "corpus_sha256": schema.EXPECTED_SHARD_SHA256,
                "tokenizer_sha256": schema.EXPECTED_TOKENIZER_SHA256,
                "model_config": schema.P15_MODEL,
                "trainer_flags": schema.expected_trainer_flags(arm, seed),
                "trainer_jepa_mode": spec["trainer_jepa_mode"],
                "variant": spec["variant"],
                "expected_trunk_params": 13_791_401,
                "expected_head_params": spec["expected_head_params"],
                "expected_ema_projector_params":
                    spec["expected_ema_projector_params"],
                "expected_extra_params_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "expected_total_trainable_params":
                    spec["expected_total_trainable_params"],
                "trunk_params": 13_791_401,
                "head_params": spec["expected_head_params"],
                "ema_projector_params":
                    spec["expected_ema_projector_params"],
                "extra_params_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "total_trainable_params":
                    spec["expected_total_trainable_params"],
                "expected_params": exp_params, "actual_params": exp_params,
                "step": 1526, "tokens": 50_003_968,
                "train_log_final_row": row,
                "train_log_sha256": hashlib.sha256(
                    f"log-{run_id}".encode()).hexdigest(),
                "final_train_loss": 4.1, "train_wall_seconds": 1500.0,
                "tok_s": 30_000.0, "peak_memory_mib": 2600.0,
                "peak_rss_mb": None, "eval_loss": dev_loss,
                "e0_loss": e0_loss,
                "eval_dev_slice_sha256": schema.EXPECTED_SLICE_SHA256,
                "probe_summary": probe_summary,
                "block_probe_fresh_slice_summary": fresh_probe_summary,
                "hidden_rank_summary": hidden_summary,
                "checkpoint_file": "ckpt/model.pt",
                "checkpoint_sha256": ckpt_sha,
                "checkpoint_size_bytes": len(ckpt_bytes),
                "eval_json_sha256": eval_sha,
                "initial_trunk_hash": init_hash,
                "final_trunk_hash": trunk_hash,
                "trunk_state_sha256": trunk_hash,
                "initial_trunk_hash_source": (
                    "cpu_instantiation" if arm == "base" else
                    "checkpoint_payload"),
                "payload_initial_trunk_hash": (
                    None if arm == "base" else init_hash),
                "payload_final_trunk_hash": (
                    None if arm == "base" else trunk_hash),
                "data_order_hash": order_hash,
                "sampler_state_sha256": sampler_hash,
                "data_order_replay": {
                    "draws": 1526 * 4 * 16, "seq": 512, "seed": seed,
                    "sampler_state_sha256": sampler_hash,
                    "data_order_hash": order_hash,
                    "first_draw": 0, "last_draw": 1, "epoch": 0,
                    "index": 0},
                "isolated_load_ok": True,
                "jepa_head_loaded_ok": arm != "base",
                "jepa_payload_verified": True,
                "seed_scan_ok": True,
                "seed_scan_sha256": seed_scan_sha,
                "status": "complete",
            }
            _write_json(artifacts / run_id / "run.json", run_obj)
    return artifacts


def test_aggregate_pass_no_go_boundary_and_tamper(tmp_path: Path):
    # Exact boundary helper semantics (+1e-12 pass direction).
    assert agg.pass_mean_delta_lte_threshold(-0.005 + 1e-12) is True
    assert agg.pass_mean_delta_lte_threshold(-0.005 + 2e-12) is False
    assert agg.pass_block_effective_rank_ge_threshold(5.0 - 1e-12) is True
    assert agg.pass_block_effective_rank_ge_threshold(5.0 - 2e-12) is False
    assert agg.pass_energy_fraction_ge_threshold(0.05 - 1e-12) is True
    assert agg.pass_energy_fraction_ge_threshold(0.05 - 2e-12) is False
    assert agg.pass_mean_cosine_le_threshold(0.95 + 1e-12) is True
    assert agg.pass_mean_cosine_le_threshold(0.95 + 2e-12) is False
    assert agg.pass_prediction_gain_ge_threshold(0.10 - 1e-12) is True
    assert agg.pass_prediction_gain_ge_threshold(0.10 - 2e-12) is False
    assert agg.pass_hidden_rank_ratio_ge_threshold(150.0, 200.0) is True
    assert agg.pass_hidden_rank_ratio_ge_threshold(
        150.0 - 1e-9, 200.0) is False
    assert agg.pass_hidden_energy_fraction_ge_threshold(0.85 - 1e-12) is True
    assert agg.pass_hidden_energy_fraction_ge_threshold(
        0.85 - 2e-12) is False
    assert agg.pass_base_fresh_nll_lt_threshold(5.999999) is True
    assert agg.pass_base_fresh_nll_lt_threshold(6.0) is False
    assert agg.pass_strict_negative(-1e-12) is True
    assert agg.pass_strict_negative(0.0) is False
    # Synthetic PASS fixture.
    art_pass = _make_aggregate_fixture(tmp_path / "pass")
    summary, problems = agg.aggregate(art_pass, CFG_PATH, MANIFEST_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["overall"]["gate_pass"] is True
    assert summary["gates"]["S0_G0"]["pass"] is True
    assert summary["gates"]["S0_G1"]["pass"] is True
    assert summary["gates"]["S0_G2"]["pass"] is True
    agg_block = summary["aggregate"]
    assert agg_block["n_runs_valid"] == 9
    assert agg_block["n_negative_seed_deltas_fresh"] == 3
    assert agg_block["mean_delta_fresh"] == pytest.approx(-0.01)
    # NO-GO fixture: directional delta non-negative (valid integrity).
    art_nogo = _make_aggregate_fixture(
        tmp_path / "nogo",
        overrides={"block_dyn_20261301_loss": 4.002,
                   "block_dyn_20261302_loss": 4.002,
                   "block_dyn_20261303_loss": 4.002})
    summary_nogo, problems_nogo = agg.aggregate(
        art_nogo, CFG_PATH, MANIFEST_PATH)
    assert problems_nogo == []
    assert summary_nogo["integrity_ok"] is True
    assert summary_nogo["overall"]["verdict"] == "NO-GO"
    assert summary_nogo["gates"]["S0_G0"]["pass"] is True
    assert summary_nogo["gates"]["S0_G2"]["pass"] is False
    # G1 hidden-rank failure -> NO-GO (integrity still valid).
    art_g1 = _make_aggregate_fixture(
        tmp_path / "g1fail",
        overrides={"primary_probe_rank": 120.0,
                   "primary_fresh_rank": 120.0})
    summary_g1, problems_g1 = agg.aggregate(art_g1, CFG_PATH, MANIFEST_PATH)
    assert problems_g1 == []
    assert summary_g1["integrity_ok"] is True
    assert summary_g1["overall"]["verdict"] == "NO-GO"
    assert summary_g1["gates"]["S0_G1"]["pass"] is False
    assert any("hidden_rank_preservation" in r
               for r in summary_g1["overall"]["no_go_reasons"])
    # G1 block-health failure (low prediction gain) -> NO-GO.
    art_gain = _make_aggregate_fixture(
        tmp_path / "gainfail",
        overrides={"block_loss": 0.95, "copy_loss": 1.0})
    summary_gain, problems_gain = agg.aggregate(
        art_gain, CFG_PATH, MANIFEST_PATH)
    assert problems_gain == []
    assert summary_gain["overall"]["verdict"] == "NO-GO"
    assert summary_gain["gates"]["S0_G1"]["pass"] is False
    # Tamper: modify eval.json without updating run hash -> NO-DATA.
    art_tamper = _make_aggregate_fixture(tmp_path / "tamper")
    ev_path = art_tamper / "block_dyn_s20261301" / "eval.json"
    ev = json.loads(ev_path.read_text())
    ev["slice_results"]["dev_fineweb_r20"]["loss"] -= 1.0
    ev_path.write_text(json.dumps(ev, sort_keys=True, indent=2) + "\n",
                       encoding="ascii")
    summary_t, problems_t = agg.aggregate(art_tamper, CFG_PATH, MANIFEST_PATH)
    assert summary_t["integrity_ok"] is False
    assert summary_t["overall"]["verdict"] == "NO-DATA"
    assert problems_t
    # Tamper: checkpoint bytes changed -> NO-DATA.
    art_ckpt = _make_aggregate_fixture(tmp_path / "tamper_ckpt")
    (art_ckpt / "base_s20261301" / "ckpt" / "model.pt").write_bytes(b"tamper")
    summary_c, problems_c = agg.aggregate(art_ckpt, CFG_PATH, MANIFEST_PATH)
    assert summary_c["integrity_ok"] is False
    assert summary_c["overall"]["verdict"] == "NO-DATA"
    assert problems_c
    # Tamper: seed scan forbidden hit -> NO-DATA.
    art_scan = _make_aggregate_fixture(tmp_path / "tamper_scan")
    scan = json.loads((art_scan / "seed_scan.json").read_text())
    scan["forbidden_hits"] = [{"seed": 20261301, "path": "x", "line": 1,
                               "source": "worktree", "root": "r",
                               "allowlisted": False}]
    _write_json(art_scan / "seed_scan.json", scan)
    summary_s, problems_s = agg.aggregate(art_scan, CFG_PATH, MANIFEST_PATH)
    assert summary_s["integrity_ok"] is False
    assert summary_s["overall"]["verdict"] == "NO-DATA"
    assert problems_s
    # Tamper: extra artifact entry -> NO-DATA.
    art_extra = _make_aggregate_fixture(tmp_path / "tamper_extra")
    (art_extra / "unexpected.txt").write_text("x", encoding="ascii")
    summary_e, problems_e = agg.aggregate(art_extra, CFG_PATH, MANIFEST_PATH)
    assert summary_e["integrity_ok"] is False
    assert summary_e["overall"]["verdict"] == "NO-DATA"
    assert problems_e
    # Tamper: config -> NO-DATA.
    bad_cfg = tmp_path / "bad_config.json"
    cfg = load_cfg()
    cfg["seeds"] = [20261301, 20261302, 20261304]
    bad_cfg.write_text(json.dumps(cfg, sort_keys=True, indent=2) + "\n",
                       encoding="utf-8")
    summary_badcfg, problems_badcfg = agg.aggregate(
        art_pass, bad_cfg, MANIFEST_PATH)
    assert summary_badcfg["integrity_ok"] is False
    assert summary_badcfg["overall"]["verdict"] == "NO-DATA"
    assert problems_badcfg
