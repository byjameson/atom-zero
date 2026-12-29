"""CPU contract tests for JEPA Round21 LC-BLJ (Latent-Coupled BlockLatent-JEPA)
Stage 0.

Covers exact parameter counts (13,791,401 trunk / blj_only 53,888 head /
24,768 EMA / 78,656 extra; lc_dyn/lc_perm 78,848 LC head incl 24,960 decoder /
24,768 EMA / 103,616 extra), block/EOS masks, stop-gradient target,
detached-tied-vocabulary decoder and no auxiliary embedding gradient,
EMA decay/update/exclusion, lc_perm batch-row target pairing, block/decoder/
hidden probes, frozen fresh-slice SHA/no-overlap/tamper, config/schema/
seed-scan contracts, aggregate PASS/NO-GO/boundaries/tamper -> NO-DATA,
default-off + blj_only bit-exactness vs frozen Round20 trainer, and tiny
2-step CPU smoke (explicitly not gate evidence).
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
import torch.nn as nn
import torch.nn.functional as F

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from atomzero.jepa import random_directions, sigreg  # noqa: E402
from atomzero.jepa_block import (  # noqa: E402
    END_ID,
    BlockJepaHead,
    block_mechanism_probe,
    build_block_head,
    count_all_params,
    count_ema_params,
    count_trainable_params,
    head_param_counts,
    trunk_hidden_rank_probe,
)
from atomzero.jepa_block_dec import (  # noqa: E402
    DEFAULT_DEC_WEIGHT,
    P15_BLJ_EXTRA_PARAMS_INCL_FROZEN,
    P15_BLJ_HEAD_TRAINABLE_PARAMS,
    P15_BLJ_TOTAL_TRAINABLE_PARAMS,
    P15_DECODER_PARAMS,
    P15_LC_EMA_PARAMS,
    P15_LC_EXTRA_PARAMS_INCL_FROZEN,
    P15_LC_HEAD_TRAINABLE_PARAMS,
    P15_LC_TOTAL_TRAINABLE_PARAMS,
    P15_PREDICTOR_PARAMS,
    P15_PROJECTOR_PARAMS,
    P15_TRUNK_PARAMS,
    SIGREG_DIRECTIONS,
    SIGREG_DIRECTION_SEED,
    SIGREG_KNOTS,
    SIGREG_T_MAX,
    BlockJepaDecHead,
    BlockTokenDecoder,
    block_dec_jepa_loss,
    block_dec_mechanism_probe,
    block_dec_probe_bundle,
    block_has_eos,
    block_pair_valid_mask,
    block_pool_hidden,
    build_block_dec_head,
    decoder_mechanism_probe,
    decoder_param_count,
    head_dec_param_counts,
    init_block_dec_head_,
)
from atomzero.jepa_lm import hash_state_dict  # noqa: E402
from atomzero.transformer import TransformerLM  # noqa: E402
from research import build_jepa_r21_slices as slices  # noqa: E402
from research import jepa_round21_stage0_aggregate as agg  # noqa: E402
from research import jepa_round21_stage0_runner as runner  # noqa: E402
from research import jepa_round21_stage0_schema as schema  # noqa: E402
from research import train_lm_block_jepa as r20_trainer  # noqa: E402
from research import train_lm_block_jepa_dec as trainer  # noqa: E402
from research import train_dense_lm as baseline_trainer  # noqa: E402

CFG_PATH = REPO / "research" / "jepa_round21_stage0_config.json"
MANIFEST_PATH = REPO / "research" / "jepa_round21_slices_manifest.json"
R19_MANIFEST_PATH = REPO / "research" / "jepa_newdirection_slices_manifest.json"
R20_MANIFEST_PATH = REPO / "research" / "jepa_round20_slices_manifest.json"
PREGR_PATH = REPO / "docs" / "JEPA_ROUND21_LC_BLJ_PREREG.md"
DESIGN_PATH = REPO / "docs" / "JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cfg() -> dict:
    return schema.load_json_strict(CFG_PATH, "config")


def load_manifest() -> dict:
    return schema.load_json_strict(MANIFEST_PATH, "manifest")


def _tiny_model(dim: int = 32, layers: int = 2, seq: int = 64,
                vocab: int = 64) -> TransformerLM:
    torch.manual_seed(0)
    return TransformerLM(vocab, dim, layers, 4, 48, max_seq=seq,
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
    assert decoder_param_count(384, 64) == P15_DECODER_PARAMS == 24_960
    assert head_dec_param_counts(384, 64, 64) == {
        "trunk_dim": 384, "proj_dim": 64, "pred_hidden": 64,
        "projector_params": 24_768, "predictor_params": 29_120,
        "decoder_params": 24_960, "head_trainable_params": 78_848,
        "ema_projector_params": 24_768,
        "head_total_params_incl_frozen": 103_616,
        "blj_head_trainable_params": 53_888,
    }
    assert P15_LC_HEAD_TRAINABLE_PARAMS == 78_848
    assert P15_LC_EMA_PARAMS == 24_768
    assert P15_LC_EXTRA_PARAMS_INCL_FROZEN == 103_616
    assert P15_TRUNK_PARAMS + P15_LC_HEAD_TRAINABLE_PARAMS == \
        P15_LC_TOTAL_TRAINABLE_PARAMS == 13_870_249
    assert P15_BLJ_HEAD_TRAINABLE_PARAMS == 53_888
    assert P15_BLJ_EXTRA_PARAMS_INCL_FROZEN == 78_656
    assert P15_BLJ_TOTAL_TRAINABLE_PARAMS == 13_845_289
    assert 100.0 * P15_LC_HEAD_TRAINABLE_PARAMS / P15_TRUNK_PARAMS == \
        pytest.approx(0.571718, abs=1e-5)
    assert 100.0 * P15_LC_EXTRA_PARAMS_INCL_FROZEN / P15_TRUNK_PARAMS == \
        pytest.approx(0.751308, abs=1e-5)
    torch.manual_seed(0)
    p15 = TransformerLM.from_config(dict(schema.P15_MODEL))
    assert sum(p.numel() for p in p15.parameters()) == P15_TRUNK_PARAMS
    torch.manual_seed(999)
    before = torch.random.get_rng_state()
    head = build_block_dec_head(384, 64, 64, seed=123456)
    assert torch.equal(before, torch.random.get_rng_state()), \
        "LC head init consumed global RNG"
    assert count_trainable_params(head) == 78_848
    assert count_ema_params(head) == 24_768
    assert count_all_params(head) == 103_616
    assert len(head.trainable_parameters()) == 12
    assert sum(p.numel() for p in head.trainable_parameters()) == 78_848
    assert len(head.ema_parameters()) == 4
    assert sum(p.numel() for p in head.ema_parameters()) == 24_768
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    keys = set(head.state_dict())
    assert not any("tok" in k or "embed" in k for k in keys)
    assert any(k.startswith("projector.") for k in keys)
    assert any(k.startswith("predictor.gru.") for k in keys)
    assert any(k.startswith("decoder.linear.") for k in keys)
    assert any(k.startswith("ema_projector.") for k in keys)
    assert isinstance(head.decoder, BlockTokenDecoder)
    assert head.decoder.linear.in_features == 64
    assert head.decoder.linear.out_features == 384
    assert sum(p.numel() for p in head.decoder.parameters()) == 24_960
    for name, p in head.projector.state_dict().items():
        assert torch.equal(p, head.ema_projector.state_dict()[name])
    for name, p in head.named_parameters():
        last = name.split(".")[-1]
        if "bias" in last:
            assert torch.equal(p, torch.zeros_like(p)), f"nonzero bias {name}"
        if name.endswith(("projector.norm.weight", "ema_projector.norm.weight")):
            assert torch.equal(p, torch.ones_like(p))
    for bias_name in ("predictor.gru.bias_ih_l0",
                      "predictor.gru.bias_hh_l0",
                      "decoder.linear.bias"):
        assert bias_name in head.state_dict()
        assert torch.equal(head.state_dict()[bias_name],
                           torch.zeros_like(head.state_dict()[bias_name]))
    h2 = build_block_dec_head(384, 64, 64, seed=123456)
    h3 = build_block_dec_head(384, 64, 64, seed=123457)
    for k in head.state_dict():
        assert torch.equal(head.state_dict()[k], h2.state_dict()[k])
    assert any(not torch.equal(head.state_dict()[k], h3.state_dict()[k])
               for k in head.state_dict())
    assert 0.0 < float(head.decoder.linear.weight.detach().std()) < 0.05
    emb_ids = {id(p) for p in p15.tok.parameters()}
    assert not any(id(p) in emb_ids for p in head.parameters())
    del p15, head, h2, h3


def _spec_dec_head_state(dim: int, proj_dim: int, pred_hidden: int,
                         seed: int) -> dict:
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
    state["decoder.linear.weight"] = torch.empty(
        dim, proj_dim).normal_(0.0, 0.02, generator=gen)
    state["decoder.linear.bias"] = torch.zeros(dim)
    for key in [k for k in list(state) if k.startswith("projector.")]:
        state["ema_projector." + key[len("projector."):]] = \
            state[key].clone()
    return state


def test_init_bias_zero_and_rng_stream_matches_spec():
    seed = 21270454
    head = build_block_dec_head(32, 64, 64, seed=seed)
    expected = _spec_dec_head_state(32, 64, 64, seed)
    actual = head.state_dict()
    assert set(actual) == set(expected)
    for key in expected:
        assert torch.equal(actual[key], expected[key]), (
            f"init state differs from spec stream at {key}")
    assert torch.equal(actual["predictor.gru.bias_ih_l0"],
                       torch.zeros_like(actual["predictor.gru.bias_ih_l0"]))
    assert torch.equal(actual["predictor.gru.bias_hh_l0"],
                       torch.zeros_like(actual["predictor.gru.bias_hh_l0"]))
    assert torch.equal(actual["decoder.linear.bias"],
                       torch.zeros_like(actual["decoder.linear.bias"]))
    other = build_block_dec_head(32, 64, 64, seed=seed + 1)
    assert not torch.equal(other.state_dict()["decoder.linear.weight"],
                           actual["decoder.linear.weight"])
    # P15 dimensions too.
    head_p15 = build_block_dec_head(384, 64, 64, seed=123456)
    for key in ("predictor.gru.bias_ih_l0", "predictor.gru.bias_hh_l0",
                "decoder.linear.bias"):
        assert torch.equal(head_p15.state_dict()[key],
                           torch.zeros_like(head_p15.state_dict()[key]))


# ---------------------------------------------------------------------------
# Block pooling / EOS mask
# ---------------------------------------------------------------------------
def test_block_pool_and_eos_pair_mask_precise():
    hidden = torch.arange(2 * 128 * 4, dtype=torch.float32).reshape(2, 128, 4)
    pooled = block_pool_hidden(hidden, block_size=32)
    assert pooled.shape == (2, 4, 4)
    assert torch.equal(pooled, hidden.reshape(2, 4, 32, 4).mean(dim=2))
    tokens = torch.tensor([
        [10, 11, 12, 13, 14, 15, 16, 17, END_ID, 19, 20, 21,
         22, 23, 24, 25, 26, 27, 28, 29],
        [30, 31, 32, 33, 34, 35, END_ID, 37, 38, 39, 40, 41,
         42, 43, 44, 45, 46, 47, 48, END_ID],
    ])
    assert torch.equal(block_has_eos(tokens, block_size=4, eos_id=END_ID),
                       torch.tensor([[False, False, True, False, False],
                                     [False, True, False, False, True]]))
    assert torch.equal(
        block_pair_valid_mask(tokens, block_size=4, eos_id=END_ID),
        torch.tensor([[True, False, False, True],
                      [False, False, True, False]]))
    t2 = torch.full((1, 12), 5, dtype=torch.long)
    t2[0, 3] = END_ID
    assert torch.equal(block_pair_valid_mask(t2, block_size=4),
                       torch.tensor([[False, True]]))
    with pytest.raises(ValueError):
        block_has_eos(torch.zeros(2, 10, dtype=torch.long), block_size=4)
    with pytest.raises(ValueError):
        block_has_eos(torch.zeros(2, 8, dtype=torch.float32), block_size=4)
    with pytest.raises(ValueError):
        block_pair_valid_mask(torch.zeros(2, 4, dtype=torch.long),
                              block_size=4)


# ---------------------------------------------------------------------------
# Loss / decoder / stop-gradient / no embedding grad
# ---------------------------------------------------------------------------
def test_lc_loss_mask_stopgrad_decoder_formula_and_no_embedding_grad():
    torch.manual_seed(3)
    model = _tiny_model(dim=32, layers=1, seq=64, vocab=64)
    head = build_block_dec_head(32, 64, 64, seed=42)
    gen = torch.Generator().manual_seed(11)
    hidden = torch.randn(2, 64, 32, generator=gen, requires_grad=True)
    tokens = torch.randint(3, 60, (2, 64), generator=gen)
    tokens[1, 5] = END_ID  # invalidates row1 pair (block0 has EOS)
    tok_weight = model.tok.weight  # requires_grad True (64, 32)
    terms = block_dec_jepa_loss(
        hidden, tokens, head=head, tok_weight=tok_weight,
        variant="lc_dyn", block_size=32, eos_id=END_ID,
        jepa_weight=1.0, sigreg_weight=0.1, dec_weight=DEFAULT_DEC_WEIGHT)
    assert terms["valid_pairs"] == 1
    assert terms["candidate_pairs"] == 2
    assert terms["target_requires_grad"] is False
    assert not terms["target"].requires_grad
    assert not terms["source"].requires_grad
    assert terms["prediction"].requires_grad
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
    # Decoder target bag: truthful next block tokens of the valid row0 pair.
    truth_ids = tokens.reshape(2, 2, 32)[:, 1:, :].reshape(2, 32)[mask]
    assert torch.equal(terms["bag_target_ids"], truth_ids)
    logits = F.linear(head.decoder_project(manual_pred), tok_weight.detach())
    assert torch.allclose(head.decoder_logits(manual_pred, tok_weight),
                          logits, atol=1e-6)
    logp = F.log_softmax(logits, dim=-1)
    expected_dec_ce = (-logp.gather(1, truth_ids)).mean()
    assert torch.allclose(terms["decoder_ce"], expected_dec_ce, atol=1e-6)
    assert torch.allclose(terms["decoder_loss"],
                          DEFAULT_DEC_WEIGHT * expected_dec_ce, atol=1e-6)
    assert torch.allclose(
        terms["aux_loss"],
        terms["block_loss"] + 0.1 * terms["sigreg_loss"]
        + terms["decoder_loss"], atol=1e-6)
    assert terms["decoder_top1"] == pytest.approx(
        float((logits.argmax(dim=-1, keepdim=True) == truth_ids)
              .float().mean()), abs=1e-6)
    assert 0.0 <= terms["decoder_target_entropy"] <= math.log(64)
    # Backward: hidden and head params get grads; detached tok_weight gets NONE.
    assert tok_weight.grad is None
    terms["aux_loss"].backward()
    assert hidden.grad is not None and torch.isfinite(hidden.grad).all()
    assert tok_weight.grad is None, "aux gradient leaked into token embedding"
    assert terms["target"].grad is None
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.projector.parameters())
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.predictor.parameters())
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.decoder.parameters())
    assert all(p.grad is None for p in head.ema_projector.parameters())
    # Even if a caller passes a raw weight tensor with requires_grad=True,
    # decoder_logits detaches defensively.
    head.zero_grad(set_to_none=True)
    w = tok_weight.detach().clone().requires_grad_(True)
    t2 = block_dec_jepa_loss(hidden.detach().requires_grad_(True), tokens,
                             head=head, tok_weight=w, variant="lc_dyn")
    t2["aux_loss"].backward()
    assert w.grad is None
    # Task-specific embedding gradient test: aux-only backward on a detached
    # hidden leaf never writes model.tok.weight.grad.
    assert not any("tok" in k or "embed" in k for k in head.state_dict())
    # Zero valid pairs -> finite zero aux loss and finite gradient.
    head.zero_grad(set_to_none=True)
    h3 = torch.randn(2, 64, 32, requires_grad=True)
    all_eos = torch.full((2, 64), END_ID, dtype=torch.long)
    z = block_dec_jepa_loss(h3, all_eos, head=head, tok_weight=tok_weight,
                            variant="lc_dyn")
    assert z["valid_pairs"] == 0 and z["candidate_pairs"] == 2
    assert float(z["block_loss"].detach()) == 0.0
    assert float(z["sigreg_loss"].detach()) == 0.0
    assert float(z["decoder_ce"].detach()) == 0.0
    assert float(z["decoder_loss"].detach()) == 0.0
    assert float(z["aux_loss"].detach()) == 0.0
    assert z["copy_loss"] is None and z["prediction_gain"] is None
    z["aux_loss"].backward()
    assert torch.isfinite(h3.grad).all()
    with pytest.raises(ValueError):
        block_dec_jepa_loss(hidden, tokens, head=head, tok_weight=tok_weight,
                            variant="bogus")
    with pytest.raises(ValueError):
        block_dec_jepa_loss(hidden, tokens, head=None, tok_weight=tok_weight)
    with pytest.raises(ValueError):
        block_dec_jepa_loss(hidden, tokens, head=BlockJepaHead(32, 64, 64),
                            tok_weight=tok_weight)
    with pytest.raises(ValueError):
        block_dec_jepa_loss(hidden, tokens, head=head,
                            tok_weight=tok_weight[:, :31])


def test_lc_perm_shifts_ema_and_bag_targets_with_row_b_mask():
    torch.manual_seed(9)
    head = build_block_dec_head(8, 64, 64, seed=7)
    tok_weight = torch.randn(50, 8)
    hidden = torch.randn(3, 64, 8, requires_grad=True)
    tokens = torch.randint(3, 45, (3, 64))
    tokens[1, 3] = END_ID  # invalidates row1 pair; mask row stays row
    dyn = block_dec_jepa_loss(hidden, tokens, head=head,
                              tok_weight=tok_weight, variant="lc_dyn",
                              block_size=32, eos_id=END_ID)
    perm = block_dec_jepa_loss(hidden, tokens, head=head,
                               tok_weight=tok_weight, variant="lc_perm",
                               block_size=32, eos_id=END_ID)
    assert dyn["valid_pairs"] == perm["valid_pairs"] == 2
    assert perm["candidate_pairs"] == dyn["candidate_pairs"] == 3
    mask = block_pair_valid_mask(tokens, 32, END_ID).reshape(-1)
    pooled = block_pool_hidden(hidden.detach().float(), 32)
    target = head.encode_target(pooled[:, 1:])
    shifted = torch.roll(target, shifts=-1, dims=0)
    expected_target = shifted.reshape(-1, 64)[mask]
    assert torch.equal(perm["target"], expected_target)
    assert not perm["target"].requires_grad
    assert not torch.allclose(perm["block_loss"].detach(),
                              dyn["block_loss"].detach())
    truth_ids = tokens.reshape(3, 2, 32)[:, 1:, :].reshape(3, 32)[mask]
    perm_ids = torch.roll(
        tokens.reshape(3, 2, 32)[:, 1:, :], shifts=-1, dims=0
    ).reshape(3, 32)[mask]
    assert torch.equal(dyn["bag_target_ids"], truth_ids)
    assert torch.equal(perm["bag_target_ids"], perm_ids)
    # Manual decoder CE on permuted target ids (same logits).
    pred_flat = dyn["prediction"].detach()
    logp = F.log_softmax(
        head.decoder_logits(pred_flat, tok_weight.detach()), dim=-1)
    want_ce = (-logp.gather(1, perm_ids)).mean()
    assert torch.allclose(perm["decoder_ce"], want_ce, atol=1e-6)
    # Deterministic.
    perm2 = block_dec_jepa_loss(hidden.detach(), tokens, head=head,
                                tok_weight=tok_weight, variant="lc_perm",
                                block_size=32, eos_id=END_ID)
    assert torch.equal(perm2["target"], perm["target"])
    assert torch.allclose(perm2["decoder_ce"].detach(),
                          perm["decoder_ce"].detach())
    # B=1 wraps to itself -> lc_perm equals lc_dyn.
    h1 = hidden[:1].detach().requires_grad_(True)
    t1 = tokens[:1]
    b1 = block_dec_jepa_loss(h1, t1, head=head, tok_weight=tok_weight,
                             variant="lc_dyn", block_size=32, eos_id=END_ID)
    p1 = block_dec_jepa_loss(h1, t1, head=head, tok_weight=tok_weight,
                             variant="lc_perm", block_size=32, eos_id=END_ID)
    assert torch.allclose(b1["block_loss"], p1["block_loss"], atol=1e-7)
    assert torch.allclose(b1["decoder_ce"], p1["decoder_ce"], atol=1e-7)
    assert torch.equal(b1["bag_target_ids"], p1["bag_target_ids"])
    perm["aux_loss"].backward()
    assert hidden.grad is not None and torch.isfinite(hidden.grad).all()
    assert perm["target"].grad is None


def test_decoder_detached_tied_weight_no_aux_embedding_grad_with_model():
    # Use the real model's tied token weight as tok_weight; aux-only backward
    # leaves model.tok.weight.grad None, while a CE path does train it.
    model = _tiny_model(dim=32, layers=1, seq=64, vocab=64)
    head = build_block_dec_head(32, 64, 64, seed=5)
    x = torch.randint(3, 60, (2, 64))
    _, hidden = model.forward_with_hidden(x)
    tokens = torch.randint(3, 60, (2, 64))
    model.zero_grad(set_to_none=True)
    head.zero_grad(set_to_none=True)
    # Detached hidden leaf isolates auxiliary-path gradients (per R19/R20
    # contract): aux-only backward must not write to the tied embedding.
    hidden_leaf = hidden.detach().float().requires_grad_(True)
    terms = block_dec_jepa_loss(hidden_leaf, tokens, head=head,
                                tok_weight=model.tok.weight,
                                variant="lc_dyn")
    terms["aux_loss"].backward()
    assert hidden_leaf.grad is not None and \
        torch.isfinite(hidden_leaf.grad).all()
    assert model.tok.weight.grad is None
    # Independent CE path still trains model.tok.weight.
    model.zero_grad(set_to_none=True)
    logits = model(x)
    ce = F.cross_entropy(logits.reshape(-1, model.vocab), tokens.reshape(-1))
    ce.backward()
    assert model.tok.weight.grad is not None and \
        model.tok.weight.grad.abs().sum() > 0


def test_ema_update_decay_frozen_and_optimizer_exclusion_lc():
    head = build_block_dec_head(384, 64, 64, seed=55)
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    for k, v in head.projector.state_dict().items():
        assert torch.equal(v, head.ema_projector.state_dict()[k])
    with torch.no_grad():
        for i, p in enumerate(head.projector.parameters()):
            p.add_(torch.full_like(p, 0.25 * (i + 1)))
    old_ema = {k: v.detach().clone()
               for k, v in head.ema_projector.state_dict().items()}
    online = {k: v.detach().clone()
              for k, v in head.projector.state_dict().items()}
    head.update_ema(decay=0.996)
    for k, v in head.ema_projector.state_dict().items():
        expected = 0.996 * old_ema[k] + 0.004 * online[k]
        assert torch.allclose(v, expected, atol=1e-7)
    for k, v in head.projector.state_dict().items():
        assert torch.equal(v, online[k])
    opt = torch.optim.AdamW(head.trainable_parameters(), lr=6e-4)
    assert len(opt.param_groups) == 1
    assert len(opt.param_groups[0]["params"]) == 12
    assert sum(int(p.numel()) for g in opt.param_groups
               for p in g["params"]) == 78_848
    ema_ids = {id(p) for p in head.ema_parameters()}
    assert not any(id(p) in ema_ids for g in opt.param_groups
                   for p in g["params"])
    # Decoder params are in the head optimizer group.
    dec_ids = {id(p) for p in head.decoder.parameters()}
    opt_ids = {id(p) for g in opt.param_groups for p in g["params"]}
    assert dec_ids.issubset(opt_ids)
    head.sync_ema_from_online()
    assert all(not p.requires_grad for p in head.ema_projector.parameters())
    assert all(p.grad is None for p in head.ema_projector.parameters())


# ---------------------------------------------------------------------------
# Probes
# ---------------------------------------------------------------------------
class _ZeroHiddenModel(nn.Module):
    """Stub model for deterministic controlled decoder probe tests."""

    def __init__(self, dim: int = 8):
        super().__init__()
        self.dim = dim
        self.dummy = nn.Parameter(torch.zeros(1))

    def forward_with_hidden(self, x):
        h = torch.zeros(x.shape[0], x.shape[1], self.dim,
                        device=x.device, dtype=torch.float32)
        return None, h


def test_probes_block_decoder_linear_hidden():
    model = _tiny_model(dim=32, layers=2, seq=64, vocab=64).eval()
    gen = torch.Generator().manual_seed(13)
    windows = torch.randint(3, 60, (2, 65), generator=gen)
    windows[0, 4] = END_ID
    head = build_block_dec_head(32, 64, 64, seed=21)
    rank = trunk_hidden_rank_probe(model, windows, eos_id=END_ID)
    assert rank["schema"] == "atomzero.jepa_block.hidden_rank.v1"
    assert rank["samples"] == int((windows[:, :-1] != END_ID).sum())
    assert rank["dim"] == 32
    probe_b = block_dec_mechanism_probe(
        model, head, windows, tok_weight=None, eos_id=END_ID, block_size=32)
    assert probe_b["schema"] == "atomzero.jepa_block.probe.v1"
    assert probe_b["valid_pairs"] == 1
    assert probe_b["candidate_pairs"] == 2
    assert probe_b["latent_dim"] == 64
    for key in ("block_loss", "copy_loss", "prediction_gain", "sigreg_loss"):
        assert math.isfinite(probe_b[key])
    assert probe_b["prediction_gain"] == pytest.approx(
        1.0 - probe_b["block_loss"] / probe_b["copy_loss"], rel=1e-9)
    # Decoder probe requires tok_weight.
    with pytest.raises(ValueError):
        decoder_mechanism_probe(model, head, windows, tok_weight=None)
    dec = decoder_mechanism_probe(
        model, head, windows, tok_weight=model.tok.weight, eos_id=END_ID,
        block_size=32)
    assert dec["schema"] == "atomzero.jepa_block_dec.decoder_probe.v1"
    assert dec["valid_pairs"] == 1 and dec["vocab_size"] == 64
    assert dec["decoder_uniform_ce"] == pytest.approx(math.log(64), rel=1e-12)
    for key in ("decoder_ce_truthful", "decoder_ce_permuted",
                "decoder_ce_gain_vs_uniform", "decoder_top1_accuracy",
                "decoder_top5_accuracy", "target_token_entropy",
                "prediction_entropy_mean"):
        assert math.isfinite(dec[key])
    assert 0.0 <= dec["decoder_top1_accuracy"] <= \
        dec["decoder_top5_accuracy"] <= 1.0
    lin = dec["block_content_linear_probe"]
    assert lin["schema"] == "atomzero.jepa_block_dec.linear_probe.v1"
    # Single valid pair -> insufficient pairs path, still finite/status set.
    assert lin["status"] in ("ok", "insufficient_pairs")
    bundle = block_dec_probe_bundle(
        model, head, windows, tok_weight=model.tok.weight, eos_id=END_ID,
        block_size=32)
    assert bundle["decoder"]["decoder_ce_truthful"] == \
        dec["decoder_ce_truthful"]
    # Controlled memorized synthetic case: decoder bias favors token 7;
    # row0 truthful next block is all 7, row1 (invalid mask) next block all 9.
    stub = _ZeroHiddenModel(dim=8)
    ctrl_head = build_block_dec_head(8, 64, 64, seed=3)
    with torch.no_grad():
        ctrl_head.decoder.linear.weight.zero_()
        ctrl_head.decoder.linear.bias.zero_()
        ctrl_head.decoder.linear.bias[0] = 10.0
    tok_w = torch.zeros(16, 8)
    tok_w[7, 0] = 1.0  # only vocabulary item 7 sees the high decoder dim
    ctrl_tokens = torch.full((2, 65), 3, dtype=torch.long)
    ctrl_tokens[0, 32:64] = 7
    ctrl_tokens[1, 5] = END_ID
    ctrl_tokens[1, 32:64] = 9
    ctrl_dec = decoder_mechanism_probe(
        stub, ctrl_head, ctrl_tokens, tok_weight=tok_w, eos_id=END_ID,
        block_size=32)
    assert ctrl_dec["valid_pairs"] == 1
    assert ctrl_dec["decoder_ce_truthful"] <= 8.0
    assert ctrl_dec["decoder_ce_truthful"] + 1e-12 < \
        ctrl_dec["decoder_ce_permuted"]
    assert ctrl_dec["decoder_top1_accuracy"] == 1.0
    assert ctrl_dec["decoder_top5_accuracy"] == 1.0
    assert ctrl_dec["target_token_entropy"] == pytest.approx(0.0, abs=1e-9)
    assert ctrl_dec["decoder_ce_gain_vs_uniform"] > 0
    # Consistency helpers for gate thresholds.
    assert agg.pass_decoder_ce_le_threshold(8.0 + 1e-12) is True
    assert agg.pass_decoder_ce_le_threshold(8.0 + 2e-12) is False
    assert agg.pass_decoder_lt_permuted(7.0, 7.0 + 2e-12) is True
    assert agg.pass_decoder_lt_permuted(7.0, 7.0 + 1e-12) is False


# ---------------------------------------------------------------------------
# Slice manifest / builder
# ---------------------------------------------------------------------------
def test_fresh_slice_manifest_sha_no_overlap_and_tamper():
    raw = MANIFEST_PATH.read_bytes()
    assert sha256_file(MANIFEST_PATH) == schema.EXPECTED_SLICE_MANIFEST_SHA256
    manifest = load_manifest()
    assert slices.validate_manifest(manifest, require_frozen=True) == []
    entry = manifest["slices"]["dev_fineweb_r21"]
    assert entry["sha256"] == schema.EXPECTED_SLICE_SHA256 == (
        "c26a8d08b4daf01b203089b9cec9dc505b95f4f7ab857758292d8612d4141741")
    assert entry["token_start"] == 1_750_000_000
    assert entry["token_end_exclusive"] == 1_750_032_832
    assert entry["byte_start"] == 3_500_000_000
    assert entry["byte_end_inclusive"] == 3_500_065_663
    assert entry["bytes"] == 65_664
    assert slices.validate_r21_slice_ranges(entry) == []
    # Frozen R19 and R20 references untouched.
    assert sha256_file(R19_MANIFEST_PATH) == \
        schema.EXPECTED_R19_MANIFEST_SHA256
    assert sha256_file(R20_MANIFEST_PATH) == \
        schema.EXPECTED_R20_MANIFEST_SHA256
    r19 = schema.strict_json_loads(R19_MANIFEST_PATH.read_bytes(), "r19")
    assert set(r19["slices"]) == set(schema.EXPECTED_RESERVED_R19_SLICES)
    t0, t1 = entry["token_start"], entry["token_end_exclusive"]
    assert t0 >= schema.EXPECTED_SHARD_TOKENS
    for name in schema.EXPECTED_RESERVED_R19_SLICES:
        e = r19["slices"][name]
        assert t1 <= e["token_start"] or e["token_end_exclusive"] <= t0
    assert t1 <= 1_500_000_000 or t0 >= 1_500_032_832  # R20 slice disjoint
    # Range tamper detections.
    bad_shard = dict(entry)
    bad_shard.update({"token_start": 500_000_000,
                      "token_end_exclusive": 500_000_000 + 32_832,
                      "byte_start": 1_000_000_000,
                      "byte_end_inclusive": 1_000_065_663})
    assert slices.validate_r21_slice_ranges(bad_shard)
    bad_r20 = dict(entry)
    bad_r20.update({"token_start": 1_500_000_000,
                    "token_end_exclusive": 1_500_032_832,
                    "byte_start": 3_000_000_000,
                    "byte_end_inclusive": 3_000_065_663})
    assert slices.validate_r21_slice_ranges(bad_r20)
    for mutate in (
            lambda m: m["slices"]["dev_fineweb_r21"].__setitem__(
                "sha256", "0" * 64),
            lambda m: m.__setitem__("status", "draft"),
            lambda m: m["r19_reference"]["reserved_slices"][1].__setitem__(
                "sha256", "0" * 64),
            lambda m: m["r20_reference"]["slice"].__setitem__(
                "sha256", "0" * 64),
            lambda m: m["overlap_checks"].__setitem__(
                "r21_slice_disjoint_from_r20_dev_fineweb_r20", False),
            lambda m: m["slices"]["dev_fineweb_r21"].__setitem__(
                "decoded_prefix", "tampered")):
        bad = copy.deepcopy(manifest)
        mutate(bad)
        assert slices.validate_manifest(bad, require_frozen=True)
    ok = slices.verify_existing_manifest(
        MANIFEST_PATH, expected_sha256=schema.EXPECTED_SLICE_MANIFEST_SHA256)
    assert ok["ok"] is True
    bad = slices.verify_existing_manifest(
        MANIFEST_PATH, expected_sha256="0" * 64)
    assert bad["ok"] is False
    with pytest.raises(slices.FreezeError):
        # Wrong cached slice bytes must fail closed in build_manifest.
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            cache = Path(td)
            (cache / "dev_fineweb_r21.bin").write_bytes(b"0" * 65_664)
            slices.build_manifest(slice_cache=cache)


# ---------------------------------------------------------------------------
# Config / schema / runner contracts
# ---------------------------------------------------------------------------
def test_config_pins_schema_validation_and_runner_contracts():
    raw = CFG_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == schema.EXPECTED_CONFIG_SHA256
    assert schema.lf_normalized_sha256(raw) == schema.EXPECTED_CONFIG_SHA256_LF
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    assert schema.frozen_config_problems(cfg, raw) == []
    assert schema.verify_source_pins(cfg, REPO) == []
    assert cfg["seeds"] == [20270451, 20270452, 20270453]
    assert cfg["seed_freshness"]["reserved_stage1_seeds"] == [
        20270461, 20270462, 20270463]
    assert cfg["corpus"]["dev_slice"] == "dev_fineweb_r21"
    assert cfg["corpus"]["dev_slice_sha256"] == schema.EXPECTED_SLICE_SHA256
    assert cfg["corpus"]["slices_manifest_sha256"] == \
        schema.EXPECTED_SLICE_MANIFEST_SHA256
    assert cfg["decision"]["all_runs_required"] == 12
    assert len(cfg["decision"]["run_order"]) == 12
    assert cfg["decision"]["run_order"][:4] == [
        "base_s20270451", "blj_only_s20270451",
        "lc_dyn_s20270451", "lc_perm_s20270451"]
    for seed in (0, 20261251, 20261301, 20270101, 20270212):
        assert schema.is_forbidden_consumed_seed(seed)
    for seed in schema.EXPECTED_SEEDS + schema.RESERVED_STAGE1_SEEDS:
        assert not schema.is_forbidden_consumed_seed(seed)
    # Config mutation rejection.
    mutations = [
        lambda c: c.__setitem__("seeds", [20270451, 20270452, 20270454]),
        lambda c: c.__setitem__("seeds", [20270451, 20270452, 20270461]),
        lambda c: c.__setitem__("seeds", [20270451, 20270452, 20261301]),
        lambda c: c["arms"]["lc_dyn"].__setitem__(
            "expected_head_params", 53_888),
        lambda c: c["arms"]["lc_dyn"].__setitem__(
            "expected_decoder_params", 0),
        lambda c: c["arms"]["lc_perm"].__setitem__("jepa_dec_weight", None),
        lambda c: c["arms"]["blj_only"].__setitem__(
            "expected_ema_projector_params", 0),
        lambda c: c["arms"]["base"].__setitem__(
            "jepa_cli_args", ["--jepa-mode", "block_next"]),
        lambda c: c["model"].__setitem__("dim", 385),
        lambda c: c["recipe"].__setitem__("block_size", 16),
        lambda c: c["recipe"].__setitem__("jepa_dec_weight", 0.2),
        lambda c: c["eval"].__setitem__("stage0_slices",
                                        ["dev_fineweb_r21", "fresh_code"]),
        lambda c: c["corpus"].__setitem__("dev_slice_sha256", "0" * 64),
        lambda c: c["corpus"].__setitem__("slices_manifest_sha256", "0" * 64),
        lambda c: c["decision"]["thresholds"].__setitem__(
            "max_decoder_ce_truthful", 9.0),
        lambda c: c["decision"]["thresholds"].__setitem__(
            "min_block_effective_rank", 3.0),
        lambda c: c["decision"].__setitem__("all_runs_required", 9),
        lambda c: c["gate_rule"].__setitem__("verdict_rule", "always PASS"),
        lambda c: c["budget"].__setitem__("runs", 9),
        lambda c: c["runner"].__setitem__("require_cuda", False),
        lambda c: c["seed_freshness"]["required_seeds"].append(20270451),
        lambda c: c.__setitem__("extra_key", 1),
    ]
    for mutate in mutations:
        bad = copy.deepcopy(cfg)
        mutate(bad)
        assert schema.validate_config(bad), "mutation not rejected"
    pin_bad = copy.deepcopy(cfg)
    pin_bad["source_pins"]["src/atomzero/jepa_block_dec.py"] = "0" * 64
    assert schema.verify_source_pins(pin_bad, REPO)
    assert schema.frozen_config_problems(cfg, raw + b" ")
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
    assert audit["decoder_params"] == 24_960
    assert audit["lc_head_params"] == 78_848
    assert audit["lc_extra_params_incl_frozen"] == 103_616
    assert audit["lc_total_trainable_params"] == 13_870_249
    assert runner.audit_cli_help(REPO, cfg) == []
    # Command builders.
    ws = REPO
    corpus = ws / cfg["corpus"]["local_shard_path"]
    ckpt = REPO / "artifacts" / "x" / "ckpt"
    for arm in schema.EXPECTED_ARMS:
        cmd = runner.build_train_cmd(ws, cfg, arm, 20270451, corpus, ckpt)
        assert cmd[1].endswith("train_lm_block_jepa_dec.py")
        flags = cmd[2:]
        assert flags[0:2] == ["--corpus", str(corpus)]
        assert flags[2:4] == ["--out", str(ckpt)]
        assert flags[4:] == schema.expected_trainer_flags(arm, 20270451)
        if arm == "base":
            assert not any(f.startswith("--jepa") or
                           f.startswith("--block") or
                           f in ("--ema-decay", "--proj-dim", "--pred-hidden")
                           for f in flags)
        elif arm == "blj_only":
            assert "--jepa-mode" in flags and \
                "--jepa-dec-weight" not in flags
        else:
            assert "--jepa-mode" in flags and "--jepa-dec-weight" in flags
            assert flags[flags.index("--jepa-dec-weight") + 1] == "0.1"
    eval_cmd = runner.build_eval_cmd(
        ws, cfg, ckpt, corpus, ws / "data" / "tok.json",
        MANIFEST_PATH, REPO / "artifacts" / "slices", REPO / "eval.json")
    assert eval_cmd[1].endswith("eval_lm_block_jepa_dec.py")
    for required in ("--checkpoint", "--corpus", "--tokenizer",
                     "--manifest", "--slice-dir", "--slices",
                     "dev_fineweb_r21", "--expected-corpus-sha256",
                     "--expected-tokenizer-sha256",
                     "--expected-manifest-sha256"):
        assert required in eval_cmd
    assert eval_cmd[eval_cmd.index("--slices") + 1] == "dev_fineweb_r21"
    # Trainer flag guards fail closed.
    p = trainer.build_parser()
    base_args = ["--dim", "384", "--seq", "512", "--seed", "1"]
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_dec_next",
                         "--jepa-dec-weight", "0.1", "--block-size", "16"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_dec_next",
                         "--jepa-dec-weight", "0.1", "--ema-decay", "0.99"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_dec_next",
                         "--jepa-dec-weight", "0.1", "--ddp"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_dec_next"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_dec_next",
                         "--jepa-dec-weight", "0.2"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-dec-weight", "0.1"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--jepa-mode", "block_next",
                         "--jepa-dec-weight", "0.1"]))
    with pytest.raises(ValueError):
        trainer.resolve_jepa_config(p.parse_args(
            base_args + ["--block-size", "16"]))
    # Schema/trainer config mirror all arms.
    for arm in schema.EXPECTED_ARMS:
        flags = schema.expected_trainer_flags(arm, 20270451)
        args = p.parse_args(flags)
        res = trainer.resolve_jepa_config(args)
        if arm == "base":
            assert res["mode"] == "none" and res["head_enabled"] is False
            assert schema.arm_jepa_config(arm, 20270451) is None
        else:
            assert res == schema.arm_jepa_config(arm, 20270451)
    # R20 frozen trainer parser still exposes block_next baseline for
    # blj_only bit parity.
    r20p = r20_trainer.build_parser()
    a20 = r20p.parse_args(schema.expected_trainer_flags(
        "blj_only", 20270451))
    assert r20_trainer.resolve_jepa_config(a20) == \
        schema.arm_jepa_config("blj_only", 20270451)


# ---------------------------------------------------------------------------
# Seed scan
# ---------------------------------------------------------------------------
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
        '{"seed": 20270451}\n', encoding="utf-8")
    (repo / "docs" / "JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md").write_text(
        "seed 20270452 and 20270461 declared by design\n", encoding="utf-8")
    (repo / "ignored").mkdir()
    (repo / "ignored" / "old_artifact.json").write_text(
        '{"seed": 20270453}\n', encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True,
                   capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "seed test"],
                   check=True, capture_output=True)
    allowed, forbidden, hits = runner.scan_worktree_files(
        repo, seeds + reserved, allow, "worktree")
    assert hits == 3
    assert len(forbidden) == 1 and forbidden[0]["seed"] == 20270451
    assert forbidden[0]["path"] == "research/bad.json"
    assert len(allowed) == 2
    (repo / "research" / "untracked.py").write_text(
        "SEED = 20270462\n", encoding="utf-8")
    a2, f2, _ = runner.scan_worktree_files(
        repo, seeds + reserved, allow, "worktree")
    assert any(h["seed"] == 20270462 and
               h["path"] == "research/untracked.py" for h in f2)
    ha, hf, commits, ok = runner.scan_git_history(
        repo, seeds + reserved, allow)
    assert ok is True and commits
    assert any(h["path"] == "research/bad.json" for h in hf)
    assert any(h["path"].endswith(
        "JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md") for h in ha)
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
    for mutate in (
            lambda s: s.__setitem__("forbidden_hits", [{
                "seed": 20270451, "path": "x.json", "line": 1,
                "source": "untracked_text", "root": "r",
                "allowlisted": False}]),
            lambda s: s.__setitem__("scanned_roots_sha256", "0" * 64),
            lambda s: s.__setitem__("reserved_stage1_seeds", [20270461]),
            lambda s: s.__setitem__("required_seeds", [20270451])):
        bad = copy.deepcopy(scan)
        mutate(bad)
        assert schema.validate_seed_scan(bad)
    # Existing seed_scan artifact reuse + strict tamper fail-closed.
    art = tmp_path / "artifacts"
    art.mkdir()
    fresh = copy.deepcopy(scan)
    fresh["scanned_roots"] = [str(tmp_path)]
    fresh["scanned_roots_sha256"] = schema.canonical_json_sha256(
        [str(tmp_path)])
    used, sha = runner.resolve_seed_scan_artifact(art, fresh)
    assert used == fresh and sha == sha256_file(art / "seed_scan.json")
    again, sha2 = runner.resolve_seed_scan_artifact(art, fresh)
    assert again == fresh and sha2 == sha
    (art / "seed_scan.json").write_text('{"dup": 1, "dup": 2}',
                                        encoding="utf-8")
    with pytest.raises(runner.RunnerError):
        runner.resolve_seed_scan_artifact(art, fresh)
    # classify_existing_run partial checkpoint fails closed; complete reuses.
    cfg = load_cfg()
    run_dir = tmp_path / "base_s20270451"
    ckpt_dir = run_dir / "ckpt"
    ckpt_dir.mkdir(parents=True)
    partial = {
        "config": copy.deepcopy(schema.P15_MODEL),
        "state": {"w": torch.zeros(1)}, "step": 10,
        "total_steps": schema.EXPECTED_STEPS,
        "seen": 10 * schema.EXPECTED_TOKENS_PER_STEP,
        "warmup": schema.EXPECTED_WARMUP, "base_lr": schema.EXPECTED_LR,
        "optimizer_name": "muon", "optimizer": {}, "sampler": {},
    }
    torch.save(partial, ckpt_dir / "model.pt")
    cls = runner.classify_existing_run(run_dir, "base", 20270451, cfg)
    assert cls["action"] == "fail" and "partial checkpoint" in cls["reason"]
    partial["step"] = schema.EXPECTED_STEPS
    partial["seen"] = schema.EXPECTED_TOKENS
    torch.save(partial, ckpt_dir / "model.pt")
    cls2 = runner.classify_existing_run(run_dir, "base", 20270451, cfg)
    assert cls2["action"] == "reuse_checkpoint"


# ---------------------------------------------------------------------------
# Default-off / blj_only bit-exactness vs frozen R20/R19 trainers
# ---------------------------------------------------------------------------
def test_default_off_and_blj_only_bit_exact_vs_round20_trainer(
        tmp_path: Path):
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
    env = _env()
    # Base default-off vs frozen Round20 trainer base path (the R19/R20 P15
    # base spec; current main train_dense_lm adds an explicit default-off
    # depth_mix metadata key, so the frozen R20 trainer is the bit parity ref).
    out_r19 = tmp_path / "r20_base"
    out_none = tmp_path / "r21_none"
    for script, out in (("research/train_lm_block_jepa.py", out_r19),
                        ("research/train_lm_block_jepa_dec.py", out_none)):
        res = subprocess.run(
            [sys.executable, str(REPO / script), "--out", str(out)]
            + common, cwd=str(REPO), env=env, capture_output=True, text=True,
            timeout=300)
        assert res.returncode == 0, res.stdout + res.stderr
    assert sha256_file(out_r19 / "model.pt") == \
        sha256_file(out_none / "model.pt")
    ca = torch.load(out_r19 / "model.pt", map_location="cpu",
                    weights_only=False)
    cb = torch.load(out_none / "model.pt", map_location="cpu",
                    weights_only=False)
    assert set(ca) == set(cb)
    assert not any(k.startswith("jepa") for k in cb)
    assert not any(k in cb for k in (
        "trunk_params", "head_params", "decoder_params",
        "ema_projector_params", "initial_trunk_hash", "final_trunk_hash"))
    assert hash_state_dict(ca["state"]) == hash_state_dict(cb["state"])
    rows_a = [json.loads(line) for line in
              (out_r19 / "train_log.jsonl").read_text().splitlines()]
    rows_b = [json.loads(line) for line in
              (out_none / "train_log.jsonl").read_text().splitlines()]
    assert len(rows_a) == len(rows_b) == 2
    for ra, rb in zip(rows_a, rows_b):
        assert set(ra) == set(rb) == {
            "step", "loss", "lr", "tokens", "tok_s", "elapsed_s"}
        for key in ("step", "loss", "lr", "tokens"):
            assert ra[key] == rb[key]
    # blj_only (--jepa-mode block_next) vs frozen Round20 trainer block_next.
    blj_flags = common + [
        "--jepa-mode", "block_next", "--jepa-weight", "1.0",
        "--jepa-sigreg-weight", "0.1", "--block-size", "32",
        "--proj-dim", "64", "--pred-hidden", "64", "--ema-decay", "0.996"]
    out_r20 = tmp_path / "r20_block"
    out_blj = tmp_path / "r21_blj"
    for script, out in (("research/train_lm_block_jepa.py", out_r20),
                        ("research/train_lm_block_jepa_dec.py", out_blj)):
        res = subprocess.run(
            [sys.executable, str(REPO / script), "--out", str(out)]
            + blj_flags, cwd=str(REPO), env=env, capture_output=True,
            text=True, timeout=300)
        assert res.returncode == 0, res.stdout + res.stderr
    assert sha256_file(out_r20 / "model.pt") == \
        sha256_file(out_blj / "model.pt")
    c20 = torch.load(out_r20 / "model.pt", map_location="cpu",
                     weights_only=False)
    cblj = torch.load(out_blj / "model.pt", map_location="cpu",
                      weights_only=False)
    assert set(c20) == set(cblj)
    assert not any(k == "decoder_params" for k in cblj)
    assert c20["jepa_config"] == cblj["jepa_config"]
    assert c20["jepa_config"]["schema"] == "atomzero.jepa_block.config.v1"
    assert c20["jepa_config"]["mode"] == "block_next"
    assert c20["jepa_config"]["variant"] == "block_dyn"
    assert hash_state_dict(c20["state"]) == hash_state_dict(cblj["state"])
    r20_rows = [json.loads(line) for line in
                (out_r20 / "train_log.jsonl").read_text().splitlines()]
    blj_rows = [json.loads(line) for line in
                (out_blj / "train_log.jsonl").read_text().splitlines()]
    assert len(r20_rows) == len(blj_rows) == 2
    for ra, rb in zip(r20_rows, blj_rows):
        assert set(ra) == set(rb)
        for key in ("step", "loss", "lr", "tokens", "ce_loss",
                    "jepa_aux_loss", "block_loss", "sigreg_loss",
                    "jepa_valid_pairs"):
            assert ra[key] == rb[key]
        assert not any(k.startswith("decoder_") for k in rb)


# ---------------------------------------------------------------------------
# Tiny CPU LC smoke (explicitly NOT gate evidence)
# ---------------------------------------------------------------------------
def test_tiny_cpu_lc_smoke_2steps_not_gate_evidence(tmp_path: Path):
    rng = np.random.default_rng(11)
    corpus = tmp_path / "corpus.bin"
    rng.integers(3, 64, size=20_000, dtype=np.uint16).tofile(corpus)
    env = _env()
    flags = [
        "--dim", "32", "--layers", "1", "--heads", "4", "--ff", "48",
        "--seq", "64", "--batch", "2", "--grad-accum", "1", "--steps", "2",
        "--lr", "0.001", "--warmup", "1", "--seed", "123", "--log-every",
        "1", "--save-every", "2", "--val-every", "0", "--causal-sdpa",
        "--no-checkpoint", "--modern-block", "--optimizer", "muon",
        "--device", "cpu", "--corpus", str(corpus),
        "--jepa-mode", "block_dec_next", "--jepa-dec-weight", "0.1",
        "--jepa-weight", "1.0", "--jepa-sigreg-weight", "0.1",
        "--block-size", "32", "--proj-dim", "64", "--pred-hidden", "64",
        "--ema-decay", "0.996"]
    out = tmp_path / "lc_smoke"
    res = subprocess.run(
        [sys.executable, str(REPO / "research" / "train_lm_block_jepa_dec.py"),
         "--out", str(out)] + flags,
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr
    ckpt = torch.load(out / "model.pt", map_location="cpu", weights_only=False)
    assert ckpt["step"] == 2 and ckpt["seen"] == 256
    cfg = ckpt["jepa_config"]
    assert cfg["schema"] == "atomzero.jepa_block_dec.config.v1"
    assert cfg["mode"] == "block_dec_next" and cfg["variant"] == "lc_dyn"
    counts = head_dec_param_counts(32, 64, 64)
    expected_dec = 32 * 64 + 32
    assert counts["decoder_params"] == expected_dec
    assert ckpt["decoder_params"] == expected_dec
    assert ckpt["head_params"] == counts["head_trainable_params"] == 33_440
    assert ckpt["ema_projector_params"] == 2_240
    assert ckpt["extra_params_incl_frozen"] == 35_680
    assert ckpt["total_trainable_params"] == ckpt["trunk_params"] + 33_440
    assert ckpt["initial_trunk_hash"] != ckpt["final_trunk_hash"]
    assert ckpt["final_trunk_hash"] == hash_state_dict(ckpt["state"])
    head = BlockJepaDecHead(32, 64, 64)
    head.load_state_dict(ckpt["jepa_head"], strict=True)
    assert any(not torch.equal(
        head.projector.state_dict()[k],
        head.ema_projector.state_dict()[k])
        for k in head.projector.state_dict())
    assert len(ckpt["jepa_head"]) == 16
    opt = ckpt["jepa_head_optimizer"]
    assert len(opt["param_groups"]) == 1
    assert len(opt["param_groups"][0]["params"]) == 12
    assert len(opt["state"]) == 12
    assert ckpt["jepa_optimizer_groups"]["head"]["decoder_params"] == \
        expected_dec
    assert ckpt["jepa_optimizer_groups"]["head"]["decoder_weight"] == 0.1
    rows = [json.loads(line) for line in
            (out / "train_log.jsonl").read_text().splitlines()]
    assert len(rows) == 2
    for row in rows:
        for key in ("ce_loss", "jepa_aux_loss", "block_loss",
                    "sigreg_loss", "decoder_loss", "decoder_ce",
                    "decoder_perm_ce", "decoder_top1",
                    "decoder_target_entropy", "head_lr", "jepa_valid_pairs"):
            assert key in row
            if key not in ("head_lr",):
                assert math.isfinite(float(row[key]))
        assert row["decoder_loss"] == pytest.approx(
            0.1 * row["decoder_ce"], abs=2e-6)
        assert 0.0 <= row["decoder_top1"] <= 1.0
        assert 0.0 <= row["decoder_target_entropy"] <= math.log(8192)
        assert row["jepa_mode"] == "block_dec_next"
        assert row["jepa_valid_pairs"] > 0
    assert rows[-1]["step"] == 2 and rows[-1]["tokens"] == 256
    # Tiny lc_perm smoke (1 step) confirms perm mode runs end-to-end.
    out_perm = tmp_path / "lc_perm_smoke"
    pflags = list(flags)
    pflags[pflags.index("block_dec_next")] = "block_dec_perm"
    pflags[pflags.index("--steps") + 1] = "1"
    pflags[pflags.index("--save-every") + 1] = "1"
    res2 = subprocess.run(
        [sys.executable, str(REPO / "research" / "train_lm_block_jepa_dec.py"),
         "--out", str(out_perm)] + pflags,
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=300)
    assert res2.returncode == 0, res2.stdout + res2.stderr
    ck2 = torch.load(out_perm / "model.pt", map_location="cpu",
                     weights_only=False)
    assert ck2["jepa_config"]["mode"] == "block_dec_perm"
    assert ck2["jepa_config"]["variant"] == "lc_perm"
    row2 = json.loads((out_perm / "train_log.jsonl").read_text()
                      .splitlines()[-1])
    assert row2["jepa_mode"] == "block_dec_perm"
    assert math.isfinite(float(row2["decoder_ce"]))
    # Strict eval checkpoint loader accepts LC checkpoint and rejects tamper.
    from research import eval_lm_block_jepa_dec as ev
    info = ev.load_checkpoint_dir(out)
    assert info["head_kind"] == "lc"
    assert info["decoder_params"] == expected_dec
    assert info["head_params"] == 33_440
    for mutate_name, mut in (
            ("bad_decoder_field", lambda c: c.__setitem__(
                "decoder_params", expected_dec + 1)),
            ("embedding_key", lambda c: c["jepa_head"].__setitem__(
                "tok.weight", torch.zeros(1))),
            ("bad_schema", lambda c: c["jepa_config"].__setitem__(
                "schema", "atomzero.jepa_block.config.v1"))):
        bad_dir = tmp_path / mutate_name
        bad_dir.mkdir()
        bad_ck = copy.deepcopy(ckpt)
        mut(bad_ck)
        torch.save(bad_ck, bad_dir / "model.pt")
        with pytest.raises(ev.EvalError):
            ev.load_checkpoint_dir(bad_dir)
    # Tiny per-window NLL evaluation helper (protocol directly, not gate).
    tiny = _tiny_model(dim=32, layers=1, seq=8, vocab=64).eval()
    ids = np.random.default_rng(5).integers(
        3, 60, size=2 * 9, dtype=np.uint16)
    raw = ids.tobytes()
    entry = {"name": "tiny", "role": "test", "domain": "test",
             "token_start": 0, "token_end_exclusive": 18,
             "byte_start": 0, "byte_end_inclusive": 35,
             "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    class _Tok:
        def decode(self, ids_):
            return "x" * len(ids_)
    res_slice = ev.evaluate_slice(
        tiny, _Tok(), "tiny", entry, raw,
        entry["sha256"], {"windows": 2, "seq": 8}, torch.device("cpu"))
    assert len(res_slice["per_window_nll"]) == 2
    assert all(math.isfinite(v) for v in res_slice["per_window_nll"])
    assert res_slice["loss"] == pytest.approx(
        sum(res_slice["per_window_nll"]) / 2, abs=1e-9)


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
                      head_params: int = 53_888,
                      fixed_window_sha: str = "a" * 64,
                      fresh_window_sha: str = "b" * 64) -> dict:
    windows = 64 if fresh else 8
    valid = windows * 15
    gain = 1.0 - block_loss / copy_loss
    pred = _collapse(valid, 64, block_rank, block_energy, block_cosine)
    target = _collapse(valid, 64, target_rank, target_energy, target_cosine)
    out = {
        "schema": schema.BLOCK_PROBE_SCHEMA,
        "probe_name": schema.EXPECTED_SLICE_NAME if fresh else
        "fixed_first_8_e0_windows",
        "n_windows": windows, "windows": windows, "seq": 512,
        "eos_id": 2, "block_size": 32, "num_blocks": 16,
        "next_block_pairs": 15, "candidate_pairs": windows * 15,
        "valid_pairs": valid, "valid_transitions": valid, "latent_dim": 64,
        "head_params": head_params, "ema_projector_params": 24_768,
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


def _decoder_probe_dict(*, fresh: bool, variant: str,
                        ce_truth: float = 5.0, ce_perm: float = 7.0,
                        fixed_window_sha: str = "a" * 64,
                        fresh_window_sha: str = "b" * 64,
                        decoder_params: int = 24_960) -> dict:
    windows = 64 if fresh else 8
    valid = windows * 15
    uniform = math.log(8192)
    entropy = 4.0
    out = {
        "schema": schema.DECODER_PROBE_SCHEMA,
        "probe_name": schema.EXPECTED_SLICE_NAME if fresh else
        "fixed_first_8_e0_windows",
        "n_windows": windows, "windows": windows, "seq": 512,
        "eos_id": 2, "block_size": 32, "num_blocks": 16,
        "next_block_pairs": 15, "candidate_pairs": windows * 15,
        "valid_pairs": valid, "latent_dim": 64, "vocab_size": 8192,
        "decoder_ce_truthful": ce_truth,
        "decoder_ce_permuted": ce_perm,
        "decoder_perm_ce_gap": ce_perm - ce_truth,
        "decoder_uniform_ce": uniform,
        "decoder_ce_gain_vs_uniform": 1.0 - ce_truth / uniform,
        "decoder_top1_accuracy": 0.2,
        "decoder_top5_accuracy": 0.5,
        "target_token_entropy": entropy,
        "prediction_entropy_mean": 4.5,
        "decoder_ce_minus_prediction_entropy": ce_truth - 4.5,
        "block_content_linear_probe": {
            "schema": "atomzero.jepa_block_dec.linear_probe.v1",
            "ridge": 0.01,
            "split": "even_valid_pairs_train_odd_test_in_window_order",
            "train_pairs": valid // 2, "test_pairs": valid - valid // 2,
            "mse_pred": 0.5, "mse_source": 0.7, "r2_pred": 0.4,
            "r2_source": 0.2, "gain_vs_source": 0.2857, "status": "ok",
        },
        "head_params": 78_848, "ema_projector_params": 24_768,
        "decoder_params": decoder_params,
        "jepa_variant": variant,
    }
    if fresh:
        out["windows_sha256"] = fresh_window_sha
    else:
        out["probe_windows"] = 8
        out["window_token_sha256"] = fixed_window_sha
    return out


def _hidden_probe_dict(*, probe_rank: float = 180.0,
                       probe_energy: float = 0.93,
                       fresh_rank: float = 175.0,
                       fresh_energy: float = 0.93,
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
            "name": schema.EXPECTED_SLICE_NAME, "n_windows": 64, "seq": 512,
            "windows_sha256": fresh_window_sha,
            "samples": 32768, "dim": 384,
            "effective_rank": fresh_rank, "energy_fraction": fresh_energy,
            "mean_cosine": 0.2,
        },
        "probe_window_token_sha256": fixed_window_sha,
        "fresh_slice_windows_sha256": fresh_window_sha,
    }


def _per_window_nll(base: float, delta: float = 0.0):
    # 64 per-window losses whose mean equals base (+ delta).
    vals = [base + delta] * 64
    return vals


def _make_aggregate_fixture(tmp_path: Path, *, overrides: dict | None = None
                            ) -> Path:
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
            base_loss = 3.50
            blj_loss = overrides.get(f"blj_only_{seed}_loss", 3.497)
            dyn_loss = overrides.get(f"lc_dyn_{seed}_loss", 3.49)
            perm_loss = overrides.get(f"lc_perm_{seed}_loss", 3.494)
            loss = {"base": base_loss, "blj_only": blj_loss,
                    "lc_dyn": dyn_loss, "lc_perm": perm_loss}[arm]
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
            primary_fresh_rank = overrides.get("primary_fresh_rank", 165.0)
            primary_fresh_energy = overrides.get(
                "primary_fresh_energy", 0.92)
            if arm == "base":
                p_rank, p_energy = base_probe_rank, base_probe_energy
                f_rank, f_energy = base_fresh_rank, base_fresh_energy
            elif arm == "lc_dyn":
                p_rank, p_energy = primary_probe_rank, primary_probe_energy
                f_rank, f_energy = primary_fresh_rank, primary_fresh_energy
            else:
                p_rank, p_energy = 160.0, 0.91
                f_rank, f_energy = 155.0, 0.91
            e0_loss = overrides.get(f"{arm}_{seed}_e0_loss", 4.05)
            dec_truth = overrides.get("decoder_ce_truthful", 5.0)
            dec_perm = overrides.get("decoder_ce_permuted", 7.0)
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
            is_lc = arm in ("lc_dyn", "lc_perm")
            probes = None
            fresh_probe = None
            probe_summary = None
            fresh_probe_summary = None
            dec_probe = None
            fresh_dec_probe = None
            dec_summary = None
            fresh_dec_summary = None
            if arm == "base":
                probe_status = "skipped_no_jepa_head"
                dec_status = "skipped_no_decoder"
            else:
                probe_status = "ok"
                probes = _block_probe_dict(
                    fresh=False, variant=spec["variant"],
                    block_rank=probe_rank, block_energy=probe_energy,
                    block_cosine=probe_cosine, target_rank=target_rank,
                    target_energy=target_energy,
                    target_cosine=target_cosine, block_loss=block_loss,
                    copy_loss=copy_loss, head_params=spec[
                        "expected_head_params"],
                    fixed_window_sha=fixed_window_sha,
                    fresh_window_sha=fresh_window_sha)
                fresh_probe = _block_probe_dict(
                    fresh=True, variant=spec["variant"],
                    block_rank=probe_rank, block_energy=probe_energy,
                    block_cosine=probe_cosine, target_rank=target_rank,
                    target_energy=target_energy,
                    target_cosine=target_cosine, block_loss=block_loss,
                    copy_loss=copy_loss, head_params=spec[
                        "expected_head_params"],
                    fixed_window_sha=fixed_window_sha,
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
                if is_lc:
                    dec_status = "ok"
                    dec_probe = _decoder_probe_dict(
                        fresh=False, variant=spec["variant"],
                        ce_truth=dec_truth, ce_perm=dec_perm,
                        fixed_window_sha=fixed_window_sha,
                        fresh_window_sha=fresh_window_sha)
                    fresh_dec_probe = _decoder_probe_dict(
                        fresh=True, variant=spec["variant"],
                        ce_truth=dec_truth, ce_perm=dec_perm,
                        fixed_window_sha=fixed_window_sha,
                        fresh_window_sha=fresh_window_sha)
                    dec_summary = {
                        "decoder_ce_truthful": dec_truth,
                        "decoder_ce_permuted": dec_perm,
                        "decoder_uniform_ce": dec_probe[
                            "decoder_uniform_ce"],
                        "decoder_ce_gain_vs_uniform": dec_probe[
                            "decoder_ce_gain_vs_uniform"],
                        "decoder_top1_accuracy": dec_probe[
                            "decoder_top1_accuracy"],
                        "decoder_top5_accuracy": dec_probe[
                            "decoder_top5_accuracy"],
                        "target_token_entropy": dec_probe[
                            "target_token_entropy"],
                        "valid_pairs": dec_probe["valid_pairs"],
                    }
                    fresh_dec_summary = dict(dec_summary)
                    fresh_dec_summary["valid_pairs"] = fresh_dec_probe[
                        "valid_pairs"]
                else:
                    dec_status = "skipped_no_decoder"
            dev_loss = loss
            dev_obj = {
                "name": schema.EXPECTED_SLICE_NAME,
                "role": "stage0_local_pilot_only", "domain": "fineweb_edu",
                "token_start": schema.EXPECTED_SLICE_TOKEN_START,
                "token_end_exclusive": schema.EXPECTED_SLICE_TOKEN_END,
                "byte_start": schema.EXPECTED_SLICE_BYTE_START,
                "byte_end_inclusive": schema.EXPECTED_SLICE_BYTE_END,
                "bytes": schema.EXPECTED_SLICE_BYTES,
                "sha256": schema.EXPECTED_SLICE_SHA256,
                "verified_sha256": schema.EXPECTED_SLICE_SHA256,
                "verified": True, "loss": dev_loss,
                "ppl": math.exp(min(dev_loss, 20.0)),
                "bpb": dev_loss / math.log(2.0),
                "tokens": 32_768, "decoded_bytes": 65_536,
                "windows": 64, "seq": 512,
                "windows_sha256": fresh_window_sha,
                "per_window_nll": _per_window_nll(dev_loss),
            }
            e0 = {
                "loss": e0_loss, "ppl": math.exp(min(e0_loss, 20.0)),
                "bpb": e0_loss / math.log(2.0), "tokens": 32_768,
                "decoded_bytes": 65_536, "windows": 64, "seq": 512,
                "windows_sha256": e0_sha, "params": 13_791_401,
                "per_window_nll": _per_window_nll(e0_loss),
            }
            eval_obj = {
                "schema": schema.EVAL_SCHEMA, "harness": "jepa_round21",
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
                "decoder_params": spec["expected_decoder_params"],
                "ema_projector_params":
                    spec["expected_ema_projector_params"],
                "extra_params_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "total_trainable_params":
                    spec["expected_total_trainable_params"],
                "jepa_head_present": arm != "base",
                "head_kind": ("none" if arm == "base" else
                              "blj" if arm == "blj_only" else "lc"),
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
                    "schema": schema.EXPECTED_SLICE_MANIFEST_SCHEMA,
                    "status": "frozen"},
                "manifest_sha256": manifest_sha,
                "slices_requested": [schema.EXPECTED_SLICE_NAME],
                "slice_results": {schema.EXPECTED_SLICE_NAME: dev_obj},
                "slices": {schema.EXPECTED_SLICE_NAME: dev_obj},
                "dev_r21": dev_obj,
                "per_window_nll": {
                    "e0": e0["per_window_nll"],
                    schema.EXPECTED_SLICE_NAME:
                        dev_obj["per_window_nll"],
                },
                "fresh_domains": {}, "fresh_macro": None,
                "fresh_macro_status": "not_applicable",
                "reserved_r19_slices_scored": [],
                "e0": e0,
                "block_probe_status": probe_status,
                "probe_status": probe_status,
                "probes": probes,
                "block_probe_fresh_slice": fresh_probe,
                "decoder_probe_status": dec_status,
                "decoder_probe": dec_probe,
                "decoder_probe_fresh_slice": fresh_dec_probe,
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
                "decoder": spec["expected_decoder_params"],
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
            if is_lc:
                row.update({
                    "decoder_loss": round(0.1 * dec_truth, 6),
                    "decoder_ce": round(dec_truth, 6),
                    "decoder_perm_ce": round(dec_perm, 6),
                    "decoder_top1": 0.2,
                    "decoder_target_entropy": 4.0,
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
                "expected_decoder_params": spec["expected_decoder_params"],
                "expected_ema_projector_params":
                    spec["expected_ema_projector_params"],
                "expected_extra_params_incl_frozen":
                    spec["expected_extra_params_incl_frozen"],
                "expected_total_trainable_params":
                    spec["expected_total_trainable_params"],
                "trunk_params": 13_791_401,
                "head_params": spec["expected_head_params"],
                "decoder_params": spec["expected_decoder_params"],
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
                "decoder_probe_summary": dec_summary,
                "decoder_probe_fresh_slice_summary": fresh_dec_summary,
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
    # Exact boundary helper semantics (+1e-12 pass direction; strict others).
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
    assert agg.pass_decoder_ce_le_threshold(8.0 + 1e-12) is True
    assert agg.pass_decoder_ce_le_threshold(8.0 + 2e-12) is False
    assert agg.pass_decoder_lt_permuted(7.0, 7.0 + 2e-12) is True
    assert agg.pass_decoder_lt_permuted(7.0, 7.0 + 1e-12) is False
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
    ab = summary["aggregate"]
    assert ab["n_runs_valid"] == 12
    assert ab["n_negative_seed_deltas_fresh"] == 3
    assert ab["mean_delta_fresh"] == pytest.approx(-0.01)
    assert ab["mean_delta_fresh_vs_blj_only"] == pytest.approx(-0.007)
    assert ab["mean_delta_fresh_vs_perm"] == pytest.approx(-0.004)
    assert ab["n_negative_paired_deltas_vs_blj_only"] == 3
    assert len(ab["decoder_health"]) == 3
    assert len(ab["per_window_diagnostics"]) == 3
    assert ab["per_window_diagnostics"][0]["vs_base"]["ok"] is True
    assert "ci95_delta_fresh_t" in ab
    # NO-GO: directional delta non-negative (valid integrity).
    art_nogo = _make_aggregate_fixture(
        tmp_path / "nogo",
        overrides={"lc_dyn_20270451_loss": 3.502,
                   "lc_dyn_20270452_loss": 3.502,
                   "lc_dyn_20270453_loss": 3.502})
    summary_nogo, problems_nogo = agg.aggregate(
        art_nogo, CFG_PATH, MANIFEST_PATH)
    assert problems_nogo == []
    assert summary_nogo["integrity_ok"] is True
    assert summary_nogo["overall"]["verdict"] == "NO-GO"
    assert summary_nogo["gates"]["S0_G0"]["pass"] is True
    assert summary_nogo["gates"]["S0_G2"]["pass"] is False
    # G1 hidden-rank failure -> NO-GO.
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
    # G1 decoder health failures: CE > 8 and truthful >= permuted.
    art_dec_hi = _make_aggregate_fixture(
        tmp_path / "dechigh",
        overrides={"decoder_ce_truthful": 8.5,
                   "decoder_ce_permuted": 9.0})
    summary_dec_hi, p_dec_hi = agg.aggregate(
        art_dec_hi, CFG_PATH, MANIFEST_PATH)
    assert p_dec_hi == [] and summary_dec_hi["integrity_ok"] is True
    assert summary_dec_hi["overall"]["verdict"] == "NO-GO"
    assert summary_dec_hi["gates"]["S0_G1"]["conditions"][
        "decoder_ce_truthful_le_8.0"] is False
    art_dec_eq = _make_aggregate_fixture(
        tmp_path / "deceq",
        overrides={"decoder_ce_truthful": 7.0,
                   "decoder_ce_permuted": 7.0})
    summary_dec_eq, p_dec_eq = agg.aggregate(
        art_dec_eq, CFG_PATH, MANIFEST_PATH)
    assert p_dec_eq == [] and summary_dec_eq["integrity_ok"] is True
    assert summary_dec_eq["overall"]["verdict"] == "NO-GO"
    assert summary_dec_eq["gates"]["S0_G1"]["conditions"][
        "decoder_ce_truthful_lt_permuted"] is False
    # Tamper: modify eval.json without updating run hash -> NO-DATA.
    art_tamper = _make_aggregate_fixture(tmp_path / "tamper")
    ev_path = art_tamper / "lc_dyn_s20270451" / "eval.json"
    ev = json.loads(ev_path.read_text())
    ev["slice_results"]["dev_fineweb_r21"]["loss"] -= 1.0
    ev_path.write_text(json.dumps(ev, sort_keys=True, indent=2) + "\n",
                       encoding="ascii")
    summary_t, problems_t = agg.aggregate(art_tamper, CFG_PATH, MANIFEST_PATH)
    assert summary_t["integrity_ok"] is False
    assert summary_t["overall"]["verdict"] == "NO-DATA"
    assert problems_t
    # Tamper: per_window_nll modified -> NO-DATA.
    art_pw = _make_aggregate_fixture(tmp_path / "tamper_pw")
    ev_path = art_pw / "base_s20270451" / "eval.json"
    ev = json.loads(ev_path.read_text())
    ev["slice_results"]["dev_fineweb_r21"]["per_window_nll"][0] = 0.0
    ev_path.write_text(json.dumps(ev, sort_keys=True, indent=2) + "\n",
                       encoding="ascii")
    summary_pw, problems_pw = agg.aggregate(
        art_pw, CFG_PATH, MANIFEST_PATH)
    assert summary_pw["integrity_ok"] is False
    assert summary_pw["overall"]["verdict"] == "NO-DATA"
    # Tamper: checkpoint bytes changed -> NO-DATA.
    art_ckpt = _make_aggregate_fixture(tmp_path / "tamper_ckpt")
    (art_ckpt / "base_s20270451" / "ckpt" / "model.pt").write_bytes(b"t")
    summary_c, problems_c = agg.aggregate(art_ckpt, CFG_PATH, MANIFEST_PATH)
    assert summary_c["integrity_ok"] is False
    assert summary_c["overall"]["verdict"] == "NO-DATA"
    # Tamper: seed scan forbidden hit -> NO-DATA.
    art_scan = _make_aggregate_fixture(tmp_path / "tamper_scan")
    scan = json.loads((art_scan / "seed_scan.json").read_text())
    scan["forbidden_hits"] = [{"seed": 20270451, "path": "x", "line": 1,
                               "source": "worktree", "root": "r",
                               "allowlisted": False}]
    _write_json(art_scan / "seed_scan.json", scan)
    summary_s, problems_s = agg.aggregate(art_scan, CFG_PATH, MANIFEST_PATH)
    assert summary_s["integrity_ok"] is False
    assert summary_s["overall"]["verdict"] == "NO-DATA"
    # Tamper: extra artifact entry -> NO-DATA.
    art_extra = _make_aggregate_fixture(tmp_path / "tamper_extra")
    (art_extra / "unexpected.txt").write_text("x", encoding="ascii")
    summary_e, problems_e = agg.aggregate(
        art_extra, CFG_PATH, MANIFEST_PATH)
    assert summary_e["integrity_ok"] is False
    assert summary_e["overall"]["verdict"] == "NO-DATA"
    # Missing run -> NO-DATA.
    art_missing = _make_aggregate_fixture(tmp_path / "tamper_missing")
    import shutil
    shutil.rmtree(art_missing / "lc_perm_s20270453")
    summary_m, problems_m = agg.aggregate(
        art_missing, CFG_PATH, MANIFEST_PATH)
    assert summary_m["integrity_ok"] is False
    assert summary_m["overall"]["verdict"] == "NO-DATA"
    # Tamper: run.json seed_scan_sha256 linkage mismatch -> NO-DATA.
    art_link = _make_aggregate_fixture(tmp_path / "tamper_link")
    rj = art_link / "lc_dyn_s20270451" / "run.json"
    ro = json.loads(rj.read_text())
    ro["seed_scan_sha256"] = "0" * 64
    _write_json(rj, ro)
    summary_l, problems_l = agg.aggregate(
        art_link, CFG_PATH, MANIFEST_PATH)
    assert summary_l["integrity_ok"] is False
    assert summary_l["overall"]["verdict"] == "NO-DATA"
    assert problems_l
    # Tamper: config -> NO-DATA.
    bad_cfg = tmp_path / "bad_config.json"
    cfg = load_cfg()
    cfg["seeds"] = [20270451, 20270452, 20270454]
    bad_cfg.write_text(json.dumps(cfg, sort_keys=True, indent=2) + "\n",
                       encoding="utf-8")
    summary_badcfg, problems_badcfg = agg.aggregate(
        art_pass, bad_cfg, MANIFEST_PATH)
    assert summary_badcfg["integrity_ok"] is False
    assert summary_badcfg["overall"]["verdict"] == "NO-DATA"
    assert problems_badcfg
