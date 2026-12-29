"""Unit tests for atomzero.jepa_lm (Round19 LM-Latent-JEPA) and the additive
TransformerLM.forward_with_hidden hook."""
from __future__ import annotations

import math

import pytest
import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.jepa import collapse_metrics, random_directions, sigreg
from atomzero.jepa_lm import (
    DEFAULT_BETA,
    END_ID,
    JEPA_HEAD_SEED_OFFSET,
    M63_HEAD_PARAMS,
    M63_TOTAL_PARAMS,
    M63_TRUNK_PARAMS,
    P15_HEAD_PARAMS,
    P15_TOTAL_PARAMS,
    P15_TRUNK_PARAMS,
    SIGREG_DIRECTIONS,
    SIGREG_DIRECTION_SEED,
    SIGREG_KNOTS,
    SIGREG_T_MAX,
    LatentDynamicsHead,
    build_latent_head,
    count_head_params,
    count_trunk_params,
    hash_state_dict,
    head_param_count,
    init_latent_head_,
    latent_mechanism_probe,
    latent_rollout_acceptance,
    latent_valid_mask,
    lm_latent_loss,
)
from atomzero.transformer import TransformerLM


def _tiny_model(**kwargs) -> TransformerLM:
    torch.manual_seed(0)
    return TransformerLM(64, 32, 2, 4, 48, max_seq=16, **kwargs)


def _ids(batch=2, length=6, vocab=64, seed=1):
    gen = torch.Generator().manual_seed(seed)
    # avoid EOS=2 by default so masks are predictable; tests insert EOS.
    return torch.randint(3, vocab, (batch, length), generator=gen)


def test_head_param_counts_exact_both_models():
    assert head_param_count(384, 96) == P15_HEAD_PARAMS == 121920
    assert head_param_count(768, 192) == M63_HEAD_PARAMS == 483456
    assert head_param_count(384) == 121920  # default hidden = d/4
    assert head_param_count(768) == 483456
    # Instantiate actual modules (no embedding ownership).
    h15 = LatentDynamicsHead(384, 96)
    h63 = LatentDynamicsHead(768, 192)
    assert count_head_params(h15) == 121920
    assert count_head_params(h63) == 483456
    assert set(h15.state_dict()) == {
        "norm.weight", "norm.bias",
        "fc1.weight", "fc1.bias",
        "fc2.weight", "fc2.bias",
        "fc3.weight", "fc3.bias",
    }
    assert h15.norm.normalized_shape == (768,)
    assert h15.fc1.in_features == 768 and h15.fc1.out_features == 96
    assert h15.fc2.in_features == 96 and h15.fc2.out_features == 96
    assert h15.fc3.in_features == 96 and h15.fc3.out_features == 384
    with pytest.raises(ValueError):
        head_param_count(31)
    with pytest.raises(ValueError):
        LatentDynamicsHead(31)


def test_head_tied_embedding_reference_not_owned_and_id_lookup_matches():
    torch.manual_seed(3)
    model = _tiny_model(modern_block=True)
    emb = model.tok
    head = LatentDynamicsHead(32, 8, token_embedding=emb)
    assert head.token_embedding is emb
    assert all(p is not emb.weight for p in head.parameters())
    assert not any("tok" in k for k in head.state_dict())
    # LayerNorm affine + 3 Linears with biases -> exact param count
    assert count_head_params(head) == head_param_count(32, 8)
    gen = torch.Generator().manual_seed(11)
    h = torch.randn(2, 4, 32, generator=gen)
    ids = torch.randint(3, 64, (2, 4), generator=gen)
    out_ids = head(h, ids)
    out_emb = head(h, emb(ids))
    assert out_ids.shape == h.shape
    assert torch.allclose(out_ids, out_emb, atol=1e-6, rtol=1e-5)
    # Tensor-weight reference also works.
    head_t = LatentDynamicsHead(32, 8, token_embedding=emb.weight.detach())
    head_t.load_state_dict(head.state_dict())
    assert torch.allclose(head_t(h, ids), out_ids, atol=1e-6, rtol=1e-5)
    # Residual form h + MLP(...): zeroing fc3 weights/biases returns h.
    with torch.no_grad():
        head.fc3.weight.zero_()
        head.fc3.bias.zero_()
    assert torch.equal(head(h, ids), h)
    # Validation errors.
    with pytest.raises(ValueError):
        head(h.transpose(0, 1), ids)
    with pytest.raises(ValueError):
        head(h, ids[:, :-1])
    with pytest.raises(ValueError):
        head(h, torch.randn(2, 4, 31))
    with pytest.raises(ValueError):
        LatentDynamicsHead(32, 8).forward(h, ids)
    with pytest.raises(ValueError):
        LatentDynamicsHead(32, 0)
    with pytest.raises(ValueError):
        latent_valid_mask(torch.zeros(2, 3, dtype=torch.float32), torch.zeros(2, 3))


def test_head_init_separate_seeded_generator_preserves_global_rng():
    model = _tiny_model(modern_block=True)
    torch.manual_seed(999)
    before = torch.random.get_rng_state()
    h1 = build_latent_head(32, 8, model.tok, seed=42)
    after = torch.random.get_rng_state()
    assert torch.equal(before, after), "head init consumed global RNG"
    h2 = build_latent_head(32, 8, model.tok, seed=42)
    h3 = build_latent_head(32, 8, model.tok, seed=43)
    for k in h1.state_dict():
        assert torch.equal(h1.state_dict()[k], h2.state_dict()[k])
    assert any(not torch.equal(h1.state_dict()[k], h3.state_dict()[k])
               for k in h1.state_dict())
    # LayerNorm affine init and zero biases, normal std ~0.02 weights.
    assert torch.equal(h1.norm.weight, torch.ones(64))
    assert torch.equal(h1.norm.bias, torch.zeros(64))
    for name, p in h1.named_parameters():
        if name.endswith(".bias"):
            assert torch.equal(p, torch.zeros_like(p))
    assert 0.0 < float(h1.fc1.weight.detach().std()) < 0.05
    # Direct init_latent_head_ also deterministic.
    h4 = LatentDynamicsHead(32, 8, token_embedding=model.tok)
    init_latent_head_(h4, 42)
    for k in h1.state_dict():
        assert torch.equal(h1.state_dict()[k], h4.state_dict()[k])


def test_latent_valid_mask_excludes_last_position_and_eos():
    current = torch.tensor([
        [3, 4, END_ID, 5, 6],
        [7, 8, 9, 10, END_ID],
    ])
    nxt = torch.tensor([
        [4, END_ID, 5, 6, 7],
        [8, 9, 10, END_ID, 7],
    ])
    mask = latent_valid_mask(current, nxt, eos_id=END_ID)
    assert mask.shape == current.shape
    assert mask.dtype == torch.bool
    # Last column always excluded.
    assert not mask[:, -1].any()
    expected = torch.tensor([
        # t0 current3 next4 ok; t1 next EOS -> no; t2 current EOS -> no;
        # t3 ok -> yes; t4 final no
        [True, False, False, True, False],
        # t0 ok; t1 ok; t2 ok; t3 next EOS -> no; t4 final no
        [True, True, True, False, False],
    ])
    assert torch.equal(mask, expected)
    with pytest.raises(ValueError):
        latent_valid_mask(current[:, :1], nxt[:, :1])


def test_masked_smoothl1_loss_diagnostics_and_stop_gradient():
    torch.manual_seed(5)
    model = _tiny_model(modern_block=True)
    head = LatentDynamicsHead(32, 8, token_embedding=model.tok)
    gen = torch.Generator().manual_seed(7)
    hidden = torch.randn(2, 6, 32, generator=gen, requires_grad=True)
    current = torch.tensor([
        [3, 4, END_ID, 5, 6, 7],
        [8, 9, 10, END_ID, 11, 12],
    ])
    nxt = torch.tensor([
        [4, END_ID, 5, 6, 7, 8],
        [9, 10, END_ID, 11, 12, 13],
    ])
    mask = latent_valid_mask(current, nxt)[:, :-1]
    terms = lm_latent_loss(hidden, current, nxt, variant="latent_dyn",
                           head=head, eos_id=END_ID)
    assert terms["variant"] == "latent_dyn"
    assert terms["target_requires_grad"] is False
    assert terms["target"] is not None and not terms["target"].requires_grad
    assert terms["valid_transitions"] == int(mask.sum())
    assert terms["candidate_transitions"] == 2 * 5
    pred_manual = head(hidden[:, :-1], nxt[:, :-1])
    target_manual = hidden[:, 1:].detach()
    pred_valid = pred_manual.reshape(-1, 32)[mask.reshape(-1)]
    target_valid = target_manual.reshape(-1, 32)[mask.reshape(-1)]
    expected_latent = F.smooth_l1_loss(
        pred_valid.float(), target_valid.float(), beta=1.0, reduction="mean")
    expected_copy = F.smooth_l1_loss(
        hidden[:, :-1].detach().float().reshape(-1, 32)[mask.reshape(-1)],
        target_valid.float(), beta=1.0, reduction="mean")
    assert torch.allclose(terms["latent_loss"], expected_latent, atol=1e-6)
    assert math.isclose(terms["copy_loss"], float(expected_copy), rel_tol=1e-5)
    expected_gain = 1.0 - float(expected_latent.detach()) / float(
        expected_copy.detach())
    assert math.isclose(terms["prediction_gain"], expected_gain,
                        rel_tol=1e-5, abs_tol=1e-6)
    assert terms["sigreg_loss"] is None
    # Backward reaches source hidden and head params; target is detached.
    terms["latent_loss"].backward()
    assert hidden.grad is not None and torch.isfinite(hidden.grad).all()
    assert terms["target"].grad is None
    assert any(p.grad is not None and p.grad.abs().sum() > 0
               for p in head.parameters())
    # Masked-out EOS positions do not affect loss: changing them leaves loss.
    with torch.no_grad():
        hidden2 = hidden.detach().clone()
        # hidden[0,2] is only target/source of invalid row0 t=1/t=2;
        # hidden[1,3] is only target/source of invalid row1 t=2/t=3.
        hidden2[0, 2] += 100.0
        hidden2[1, 3] += 100.0
    terms2 = lm_latent_loss(hidden2, current, nxt, variant="latent_dyn",
                            head=head, eos_id=END_ID)
    assert torch.allclose(terms2["latent_loss"].detach(),
                          expected_latent.detach(), atol=1e-4)
    # Unknown variant / missing head / bad sigreg weight.
    with pytest.raises(ValueError):
        lm_latent_loss(hidden, current, nxt, variant="bogus", head=head)
    with pytest.raises(ValueError):
        lm_latent_loss(hidden, current, nxt, variant="latent_dyn", head=None)
    with pytest.raises(ValueError):
        lm_latent_loss(hidden, current, nxt, variant="sigreg_only",
                       head=head)
    with pytest.raises(ValueError):
        lm_latent_loss(hidden, current, nxt, variant="latent_dyn",
                       head=head, sigreg_weight=-1.0)
    # Default-off placeholder variants none/base return zero loss, no head.
    for variant in ("none", "base"):
        off = lm_latent_loss(hidden, current, nxt, variant=variant,
                             head=None, eos_id=END_ID)
        assert off["latent_loss"] is None and off["sigreg_loss"] is None
        assert float(off["loss"].detach()) == 0.0
        assert off["valid_transitions"] == terms["valid_transitions"]
        with pytest.raises(ValueError):
            lm_latent_loss(hidden, current, nxt, variant=variant, head=head)
    # Design-name alias for the mechanism probe.
    from atomzero.jepa_lm import latent_health_and_gain
    assert callable(latent_health_and_gain)


def test_latent_perm_pairs_shifted_batch_row_deterministically():
    torch.manual_seed(9)
    hidden = torch.randn(3, 5, 6, requires_grad=True)
    ids = _ids(batch=3, length=5, vocab=16, seed=2)
    nxt = torch.roll(ids, shifts=-1, dims=1)
    nxt[:, -1] = 3
    # Insert an EOS to audit row-b mask semantics.
    ids[1, 2] = END_ID
    emb = nn.Embedding(16, 6)
    head = LatentDynamicsHead(6, 2, token_embedding=emb)
    base = lm_latent_loss(hidden, ids, nxt, variant="latent_dyn",
                          head=head, eos_id=END_ID)
    perm = lm_latent_loss(hidden, ids, nxt, variant="latent_perm",
                          head=head, eos_id=END_ID)
    mask = latent_valid_mask(ids, nxt)[:, :-1].reshape(-1)
    pred = head(hidden[:, :-1], nxt[:, :-1]).reshape(-1, 6)[mask]
    # Target row b uses hidden[(b+1)%3, t+1], detached.
    shifted = torch.roll(hidden[:, 1:], shifts=-1, dims=0).detach()
    target = shifted.reshape(-1, 6)[mask]
    expected = F.smooth_l1_loss(pred.float(), target.float(), beta=1.0,
                                reduction="mean")
    assert torch.allclose(perm["latent_loss"], expected, atol=1e-6)
    assert torch.equal(perm["target"], target)
    assert not perm["target"].requires_grad
    # Base vs perm differ, and perm is deterministic across calls.
    assert not torch.allclose(perm["latent_loss"], base["latent_loss"])
    perm2 = lm_latent_loss(hidden, ids, nxt, variant="latent_perm",
                           head=head, eos_id=END_ID)
    assert torch.equal(perm2["latent_loss"], perm["latent_loss"])
    assert torch.equal(perm2["target"], perm["target"])
    # B=1 shift wraps to itself -> identical to base.
    tiny_h = hidden[:1].detach().requires_grad_(True)
    tiny_ids = ids[:1]
    tiny_nxt = nxt[:1]
    b1 = lm_latent_loss(tiny_h, tiny_ids, tiny_nxt, variant="latent_dyn",
                        head=head, eos_id=END_ID)
    p1 = lm_latent_loss(tiny_h, tiny_ids, tiny_nxt, variant="latent_perm",
                        head=head, eos_id=END_ID)
    assert torch.allclose(b1["latent_loss"], p1["latent_loss"], atol=1e-6)
    # Verify gradient from perm loss flows only via predictions, not target.
    perm["latent_loss"].backward()
    assert perm["target"].grad is None


def test_nextlat_sigreg_and_sigreg_only_exact_semantics():
    torch.manual_seed(21)
    hidden = torch.randn(2, 7, 8, requires_grad=True)
    current = torch.tensor([
        [3, 4, 5, 6, END_ID, 7, 8],
        [9, 10, 11, 12, 13, END_ID, 14],
    ])
    nxt = torch.tensor([
        [4, 5, 6, END_ID, 7, 8, 9],
        [10, 11, 12, 13, END_ID, 14, 15],
    ])
    emb = nn.Embedding(32, 8)
    head = LatentDynamicsHead(8, 2, token_embedding=emb)
    base = lm_latent_loss(hidden, current, nxt, variant="latent_dyn",
                          head=head, eos_id=END_ID)
    terms = lm_latent_loss(hidden, current, nxt,
                           variant="latent_dyn_sigreg", head=head,
                           eos_id=END_ID)
    pred_flat = terms["prediction"].detach().float()
    directions = random_directions(8, count=SIGREG_DIRECTIONS,
                                   seed=SIGREG_DIRECTION_SEED)
    expected_sig = sigreg(pred_flat, directions, knots=SIGREG_KNOTS,
                          t_max=SIGREG_T_MAX)
    assert torch.allclose(terms["sigreg_loss"], expected_sig, atol=1e-6)
    assert torch.allclose(terms["latent_loss"], base["latent_loss"],
                          atol=1e-7)
    assert (SIGREG_DIRECTIONS, SIGREG_KNOTS, SIGREG_T_MAX) == (256, 17, 3.0)
    assert DEFAULT_BETA == 0.1
    terms2 = lm_latent_loss(hidden, current, nxt,
                            variant="latent_dyn_sigreg", head=head,
                            eos_id=END_ID)
    assert torch.equal(terms2["sigreg_loss"], terms["sigreg_loss"])
    # sigreg_only: no head, SIGReg on flattened hidden h_t at valid positions.
    only = lm_latent_loss(hidden, current, nxt, variant="sigreg_only",
                          head=None, eos_id=END_ID)
    mask = latent_valid_mask(current, nxt)[:, :-1].reshape(-1)
    src = hidden[:, :-1].detach().reshape(-1, 8)[mask].float()
    expected_only = sigreg(src, directions, knots=SIGREG_KNOTS,
                           t_max=SIGREG_T_MAX)
    assert only["latent_loss"] is None
    assert only["target"] is None and only["prediction"] is None
    assert only["copy_loss"] is None and only["prediction_gain"] is None
    assert only["valid_transitions"] == base["valid_transitions"]
    assert torch.allclose(only["sigreg_loss"], expected_only, atol=1e-6)
    only2 = lm_latent_loss(hidden, current, nxt, variant="sigreg_only",
                           head=None, eos_id=END_ID)
    assert torch.equal(only2["sigreg_loss"], only["sigreg_loss"])
    # Helper loss combines with optional sigreg_weight.
    weighted = lm_latent_loss(hidden, current, nxt,
                              variant="latent_dyn_sigreg", head=head,
                              eos_id=END_ID, sigreg_weight=0.1)
    assert torch.allclose(
        weighted["loss"], base["latent_loss"] + 0.1 * expected_sig,
        atol=1e-6)


def test_zero_valid_transitions_is_finite_and_safe():
    torch.manual_seed(1)
    hidden = torch.randn(2, 4, 4, requires_grad=True)
    current = torch.full((2, 4), END_ID)
    nxt = torch.full((2, 4), END_ID)
    emb = nn.Embedding(8, 4)
    head = LatentDynamicsHead(4, 1, token_embedding=emb)
    terms = lm_latent_loss(hidden, current, nxt, variant="latent_dyn",
                           head=head, eos_id=END_ID)
    assert terms["valid_transitions"] == 0
    assert float(terms["latent_loss"].detach()) == 0.0
    assert terms["copy_loss"] is None and terms["prediction_gain"] is None
    terms["latent_loss"].backward()
    assert torch.isfinite(hidden.grad).all()
    only = lm_latent_loss(hidden.detach(), current, nxt,
                          variant="sigreg_only", head=None, eos_id=END_ID)
    assert only["valid_transitions"] == 0
    assert float(only["sigreg_loss"].detach()) == 0.0


def test_mechanism_probe_health_gain_per_dim_position_and_rollout():
    torch.manual_seed(31)
    model = _tiny_model(modern_block=True, causal_sdpa=True).eval()
    head = LatentDynamicsHead(32, 8, token_embedding=model.tok)
    gen = torch.Generator().manual_seed(13)
    windows = torch.randint(3, 64, (2, 8), generator=gen)  # seq=7
    result = latent_mechanism_probe(
        model, head, windows, include_per_dim=True,
        include_per_position=True, include_rollout=True,
        rollout_max_len=2, rollout_max_starts=16)
    assert result["schema"] == "atomzero.jepa_lm.probe.v1"
    assert result["n_windows"] == 2
    assert result["seq"] == 7
    assert result["valid_transitions"] == 2 * 6
    assert result["candidate_transitions"] == 2 * 6
    for key in ("latent_loss", "copy_loss", "prediction_gain"):
        assert math.isfinite(result[key])
    assert math.isclose(
        result["prediction_gain"],
        1.0 - result["latent_loss"] / result["copy_loss"], rel_tol=1e-9)
    for prefix in ("pred", "target"):
        assert result[prefix]["samples"] == 12
        assert result[prefix]["dim"] == 32
        assert result[f"{prefix}_effective_rank"] == \
            result[prefix]["effective_rank"]
        assert result[f"{prefix}_energy_fraction"] == \
            result[prefix]["energy_fraction"]
        assert result[f"{prefix}_mean_cosine"] == \
            result[prefix]["mean_cosine"]
        assert math.isfinite(result[f"{prefix}_effective_rank"])
        assert math.isfinite(result[f"{prefix}_energy_fraction"])
    assert len(result["per_dim_mse"]) == 32
    assert len(result["per_dim_cosine"]) == 32
    assert len(result["per_position_latent_error"]) == 6
    assert len(result["per_position_copy_error"]) == 6
    assert len(result["per_position_valid_count"]) == 6
    assert sum(result["per_position_valid_count"]) == 12
    assert all(math.isfinite(v) for v in result["per_dim_mse"])
    rollout = result["rollout"]
    assert rollout["schema"] == "atomzero.jepa_lm.rollout.v1"
    assert rollout["max_len"] == 2
    assert rollout["n_starts"] > 0
    for key in ("actual_token", "self_sampled"):
        assert len(rollout[key]["mean_accepted_by_max_len"]) == 2
        assert all(math.isfinite(v)
                   for v in rollout[key]["mean_accepted_by_max_len"])
        assert 0.0 <= rollout[key]["acceptance_rate"] <= 1.0
        assert rollout[key]["mean_accepted"] >= 0.0
    # Identity/copy head: zero delta -> latent_loss == copy_loss, gain == 0.
    with torch.no_grad():
        head.fc3.weight.zero_()
        head.fc3.bias.zero_()
    copy = latent_mechanism_probe(
        model, head, windows, include_per_dim=True,
        include_per_position=True, include_rollout=False)
    assert math.isclose(copy["latent_loss"], copy["copy_loss"],
                        rel_tol=1e-5, abs_tol=1e-6)
    assert abs(copy["prediction_gain"]) < 1e-5
    # Probe doesn't require head/model training-mode restore issues.
    assert not model.training
    with pytest.raises(ValueError):
        latent_mechanism_probe(model, None, windows)
    # Rollout with no valid horizon (max_len >= seq) returns nulls.
    short = latent_rollout_acceptance(
        model, head, windows, max_len=8, max_starts=4)
    assert short["n_starts"] == 0
    assert short["actual_token"]["mean_accepted_by_max_len"] is None


def test_forward_with_hidden_bit_exact_and_no_new_params_or_keys():
    for modern in (False, True):
        torch.manual_seed(101)
        model = TransformerLM(64, 32, 2, 4, 48, max_seq=16,
                              modern_block=modern, causal_sdpa=True).eval()
        keys = list(model.state_dict())
        params = sum(p.numel() for p in model.parameters())
        cfg_before = dict(model.config_dict())
        cfg_before.pop("modern_block", None)
        x = torch.randint(0, 64, (2, 16))
        with torch.no_grad():
            logits = model(x)
            logits2, hidden = model.forward_with_hidden(x)
        assert torch.equal(logits, logits2)
        # Reference computation replicating the pre-refactor forward path.
        with torch.no_grad():
            b, t = x.shape
            h = model.embed(x)
            cos_sin = (model.rope_tables(t, x.device, h.dtype)
                       if model.rope else None)
            mask = model.attention_mask(t, x.device, h.dtype)
            pairs = len(model.blocks) // 2
            encoder_cache = {}
            v_first = None
            for idx, block in enumerate(model.blocks):
                if (model.use_unet_skips and model.skip_weights is not None
                        and idx >= len(model.blocks) - pairs):
                    pair = len(model.blocks) - 1 - idx
                    h = h + model.skip_weights[pair] * encoder_cache[pair]
                if model.value_residual:
                    h, v_first = block(h, mask, cos_sin=cos_sin,
                                       v_first=v_first)
                else:
                    h = block(h, mask, cos_sin=cos_sin)
                if (model.use_unet_skips and model.skip_weights is not None
                        and idx < pairs):
                    encoder_cache[idx] = h
            h_ref = model.ln(h)
            logits_ref = model.apply_logit_softcap(model.head(h_ref))
        assert torch.equal(logits, logits_ref)
        assert torch.equal(logits2, logits_ref)
        assert torch.equal(hidden, h_ref)
        assert list(model.state_dict()) == keys
        assert sum(p.numel() for p in model.parameters()) == params
        cfg_after = dict(model.config_dict())
        cfg_after.pop("modern_block", None)
        assert cfg_after == cfg_before
        assert not any("jepa" in k for k in cfg_after)
        assert not any("hidden" in k for k in keys)
    # forward_with_hidden gradients match forward gradients.
    torch.manual_seed(5)
    m = TransformerLM(64, 32, 2, 4, 48, max_seq=16,
                      modern_block=True, causal_sdpa=True)
    x = torch.randint(0, 64, (1, 12))
    y = torch.randint(0, 64, (1, 12))
    logits = m(x)
    loss = F.cross_entropy(logits.reshape(-1, 64), y.reshape(-1))
    loss.backward()
    grads_a = {n: p.grad.detach().clone() for n, p in m.named_parameters()}
    m.zero_grad(set_to_none=True)
    logits2, hidden = m.forward_with_hidden(x)
    assert hidden.requires_grad
    loss2 = F.cross_entropy(logits2.reshape(-1, 64), y.reshape(-1))
    loss2.backward()
    for n, p in m.named_parameters():
        assert torch.equal(p.grad, grads_a[n])


def test_p15_and_m63_param_counts_from_actual_class():
    torch.manual_seed(0)
    p15 = TransformerLM(8192, 384, 6, 6, 1024, max_seq=512,
                        causal_sdpa=True, modern_block=True)
    assert count_trunk_params(p15) == P15_TRUNK_PARAMS == 13_791_401
    h15 = LatentDynamicsHead(384, 96, token_embedding=p15.tok)
    assert count_head_params(h15) == P15_HEAD_PARAMS == 121_920
    assert P15_TRUNK_PARAMS + P15_HEAD_PARAMS == P15_TOTAL_PARAMS == 13_913_321
    assert 100.0 * P15_HEAD_PARAMS / P15_TRUNK_PARAMS < 1.0
    # Free before M63 to keep memory reasonable.
    del p15, h15
    m63 = TransformerLM(8192, 768, 8, 12, 2048, max_seq=512,
                        causal_sdpa=True, modern_block=True)
    assert count_trunk_params(m63) == M63_TRUNK_PARAMS == 63_027_047
    h63 = LatentDynamicsHead(768, 192, token_embedding=m63.tok)
    assert count_head_params(h63) == M63_HEAD_PARAMS == 483_456
    assert M63_TRUNK_PARAMS + M63_HEAD_PARAMS == M63_TOTAL_PARAMS == 63_510_503
    assert 100.0 * M63_HEAD_PARAMS / M63_TRUNK_PARAMS < 1.0


def test_hash_state_dict_deterministic_and_key_order_independent():
    torch.manual_seed(4)
    model = _tiny_model(modern_block=True)
    sd = model.state_dict()
    h1 = hash_state_dict(sd)
    assert len(h1) == 64
    # Reversed insertion order yields same hash.
    rev = {k: sd[k] for k in reversed(list(sd))}
    assert hash_state_dict(rev) == h1
    # Changing a tensor changes hash.
    clone = {k: v.clone() for k, v in sd.items()}
    clone["ln.weight"][0] += 1e-6
    assert hash_state_dict(clone) != h1
    with pytest.raises(ValueError):
        hash_state_dict({"a": 1})


def test_head_seed_offset_constant():
    assert JEPA_HEAD_SEED_OFFSET == 1_000_003
