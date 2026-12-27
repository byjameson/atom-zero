"""CPU contract tests for Applied Round17 EMA solution-view JEPA.

Covers the frozen protocol (7 arms, seeds 50-59, E13 split seed 20261236,
weights 2.0/0.1/0.2, target EMA decay 0.996, params 1,791,872/1,725,952,
frozen target trunk 1,561,216), gold-view isolation from online CE, target
grad/optimizer exclusion, EMA init/exactness/post-step timing, step causality
of z_0, manual loss equivalence, R14 control math equivalence, padding
invariance, derangement shuffling, shape/collapse guards, CPU 2-step smoke,
evaluator calibration/latent/probe/error-decomposition schemas, E13 manifest/
prompt-hash pins and deterministic regeneration, zero overlap with E1-E12,
aggregate paired-t gates/outcomes/contingency and end-to-end synthetic bundle,
main run-field guard, and frozen prereg pins.  No GPU run, no capability claim.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import random
import re
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round17_skill_fallback as r17  # noqa: E402
import jepa_applied_round17_eval as r17eval  # noqa: E402
import jepa_applied_round17_aggregate as r17agg  # noqa: E402
import jepa_applied_round1_skill_fallback as fb  # noqa: E402
import jepa_applied_round14_skill_fallback as r14  # noqa: E402

DATA = ROOT / "data"
E13_MANIFEST = ROOT / "research" / "jepa_applied_round17_eval_manifest.json"
E13_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round17_e13_prompt_hashes.json")
E12_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round16_e12_prompt_hashes.json")
PREREG = ROOT / "docs" / "JEPA_APPLIED_ROUND17_PREREG.md"


def _lf_sha(path):
    return hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _args(arm="ema_multi", seed=50, extra=None):
    argv = ["--arm", arm, "--seed", str(seed)]
    if extra:
        argv += list(extra)
    return r17.build_parser().parse_args(argv)


def _cfg(arm="ema_multi", seed=50, extra=None):
    return r17.config_from_args(_args(arm, seed, extra))


def _model(arm="ema_multi", seed=50):
    torch.manual_seed(int(seed))
    return r17.round17_build_model(arm, _cfg(arm, seed))


def _shared_param_items(model):
    items = {}
    for name, p in model.named_parameters():
        if name.startswith("target_trunk.") or name.startswith("jepa_"):
            continue
        items[name] = p.detach().clone()
    return items


def _trainable_params(model):
    return [p for p in model.parameters() if p.requires_grad]


@pytest.fixture(scope="module")
def data_bundle():
    tokenizer = fb.load_tokenizer(DATA)
    raw_splits, _ = fb.load_split_data(
        DATA, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    rows = (raw_splits["train"]["arith"][:12]
            + raw_splits["train"]["date"][:12])
    examples = fb.prepare_rows(rows, tokenizer)
    # Keep E13-like ordering arith first then date.
    return {"tokenizer": tokenizer, "examples": examples,
            "raw_splits": raw_splits}


@pytest.fixture(scope="module")
def e13_setup():
    manifest = json.loads(E13_MANIFEST.read_text(encoding="utf-8"))
    prompt_hashes = json.loads(
        E13_PROMPT_HASHES.read_text(encoding="utf-8"))
    verified = r17eval.verify_e13_manifest(manifest, DATA)
    return {"manifest": manifest, "prompt_hashes": prompt_hashes,
            "verified": verified}


def _small_batch(examples, n_arith=4, n_date=4):
    arith = [ex for ex in examples if ex["skill"] == "arith"][:n_arith]
    date = [ex for ex in examples if ex["skill"] == "date"][:n_date]
    return r17.round17_collate_executor(arith + date,
                                        device=torch.device("cpu"))


# ---------------------------------------------------------------------------
# Core protocol, config, params, RNG parity
# ---------------------------------------------------------------------------

def test_round17_constants_and_frozen_protocol():
    assert r17.ROUND17_ROUND == 17
    assert r17.ROUND17_SCHEME == "jepa_applied_round17_ema_solution"
    assert r17.ROUND17_STEPS == 32000
    assert r17.ROUND17_DIM == 128
    assert r17.ROUND17_JEPA_TARGET == "ema_solution"
    assert r17.ROUND17_JEPA_WEIGHT == 2.0
    assert r17.ROUND17_SIGREG_WEIGHT == 0.1
    assert r17.ROUND17_MARGIN_AUX_WEIGHT == 0.2
    assert r17.ROUND17_MARGIN_AUX_TARGET == 1.0
    assert r17.ROUND17_TARGET_EMA_DECAY == 0.996
    assert r17.ROUND17_JEPA_PREDICTOR_LAYERS == 2
    assert r17.ROUND17_JEPA_PREDICTOR_RESIDUAL is False
    assert r17.ROUND17_SHARED_PARAMS == 1725952
    assert r17.ROUND17_PREDICTOR_PARAMS == 65920
    assert r17.ROUND17_TRUNK_PARAMS == 1561216
    assert r17.ROUND17_PARAMS == 1791872
    assert r17.ROUND17_CONTROL_PARAMS == 1725952
    assert r17.ROUND17_EMA_STATE_PARAMS == 3353088
    assert r17.ROUND17_SEEDS == (50, 51, 52, 53, 54, 55, 56, 57, 58, 59)
    assert r17.ROUND17_ARMS == (
        "ce_final", "ce_dense", "sigreg_only", "margin_aux",
        "ema_single", "ema_multi", "ema_multi_shuffled")
    assert r17.ROUND17_PRIMARY_ARM == "ema_multi"
    assert r17.ROUND17_EMA_ARMS == (
        "ema_single", "ema_multi", "ema_multi_shuffled")
    assert r17.ROUND17_E13_SPLIT_VERSION == (
        "skills_v24_applied_round17_eval_v1")
    assert r17.ROUND17_E13_SPLIT_SEED == 20261236
    assert r17.PROBE_FOLDS == 5
    assert r17.PROBE_RIDGE_LAMBDA == 1.0
    assert r17.PROBE_INFORMATIVE_THRESHOLD == 0.50
    assert r17.ECE_BINS == 10
    assert r17.MARGIN_NEAR_TIE_NATS == 0.5
    # Frozen aggregate constants match.
    assert r17agg.SEEDS == r17.ROUND17_SEEDS
    assert r17agg.ARMS == r17.ROUND17_ARMS
    assert r17agg.PRIMARY_ARM == "ema_multi"
    assert r17agg.T_CRIT_975_DF9 == 2.262
    assert r17agg.N_SEEDS == 10
    assert r17agg.EXPECTED_EVAL_SHA == (
        "5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56")
    assert r17agg.EXPECTED_MANIFEST_SHA == (
        "51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3")


def test_round17_config_guards_and_r14_control_recipe():
    for arm in r17.ROUND17_ARMS:
        cfg = _cfg(arm, 50)
        assert cfg["arm"] == arm
        assert cfg["jepa_target"] == "ema_solution"
        assert cfg["jepa_weight"] == 2.0
        assert cfg["sigreg_weight"] == 0.1
        assert cfg["margin_aux_weight"] == 0.2
        assert cfg["margin_aux_target"] == 1.0
        assert cfg["target_ema_decay"] == 0.996
        assert cfg["ema_decay"] == 0.99
        assert cfg["steps"] == 32000
        assert cfg["batch"] == 64
        assert cfg["dim"] == 128
        assert not cfg.get("jepa_predictor_residual", False)
        assert "jepa_aux_nonfinal_weight" not in cfg
        for key, want in r17agg.EXPECTED_CONFIG.items():
            assert cfg[key] == want, f"config {key} mismatch"
    for seed in (51, 52, 53, 54, 55, 56, 57, 58, 59):
        assert _cfg("ema_multi", seed)["steps"] == 32000
    for bad_seed in (0, 30, 40, 49, 60):
        with pytest.raises(SystemExit):
            r17.config_from_args(_args("ema_multi", bad_seed))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--jepa-weight", "3.0"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--sigreg-weight", "0.2"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--margin-aux-weight", "0.1"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--target-ema-decay", "0.99"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--jepa-predictor-residual"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("ema_multi", 50,
                                   ["--jepa-target", "teacher"]))
    with pytest.raises(SystemExit):
        r17.config_from_args(_args("unknown_arm", 50))
    parser = r17.build_parser()
    args = parser.parse_args([])
    assert args.arm == "ema_multi"
    assert Path(args.eval_manifest) == r17eval.E13_MANIFEST_PATH
    assert args.out == ""
    assert not hasattr(args, "product")
    # R14 control recipe keys remain identical except the frozen R17
    # jepa_target string and the explicit R17-only keys.
    r14_args = r14.build_parser().parse_args(
        ["--model", "rolece_final", "--seed", "30"])
    base = r14.config_from_args(r14_args)
    cfg = _cfg("ce_final", 50)
    added = {"arm", "margin_aux_weight", "margin_aux_target",
             "target_ema_decay"}
    for key in set(base) & set(cfg):
        if key == "jepa_target":
            continue
        assert cfg[key] == base[key], f"control config drift at {key}"
    assert base["jepa_target"] == "teacher"
    assert base["jepa_aux_nonfinal_weight"] == 0.0
    assert set(cfg) - set(base) == added
    assert base["ema_decay"] == 0.99
    for control in ("ce_final", "ce_dense", "sigreg_only", "margin_aux",
                    "ema_single", "ema_multi", "ema_multi_shuffled"):
        assert _cfg(control, 50)["steps"] == 32000


def test_round17_model_params_structure_and_initial_parity():
    shared_ref = None
    for arm in r17.ROUND17_ARMS:
        model = _model(arm, 50)
        trainable = sum(p.numel() for p in model.parameters()
                        if p.requires_grad)
        frozen = sum(p.numel() for p in model.parameters()
                     if not p.requires_grad)
        assert trainable == r17.ROUND17_ARM_TRAINABLE_PARAMS[arm]
        assert frozen == r17.ROUND17_ARM_FROZEN_TARGET_PARAMS[arm]
        assert model.arm == arm
        assert model.model_name == r17.ROUND17_ARM_MODEL[arm]
        assert not hasattr(model, "jepa_rollout")
        assert not hasattr(model, "jepa_role_embed")
        assert not hasattr(model, "target_encoder")
        breakdown = r17.round17_param_breakdown(model)
        assert sum(breakdown["trainable"].values()) == trainable
        assert sum(breakdown["frozen"].values()) == frozen
        if arm in r17.ROUND17_EMA_ARMS:
            assert trainable == 1791872
            assert frozen == 1561216
            assert trainable + frozen == 3353088
            assert breakdown["trainable"]["jepa_predictor"] == 65920
            assert breakdown["frozen"] == {"target_trunk": 1561216}
            assert set(k for k in breakdown["trainable"]
                       if k.startswith("jepa_")) == {"jepa_predictor"}
            pred = model.jepa_predictor
            assert isinstance(pred, torch.nn.Sequential)
            assert len(pred) == 3
            assert isinstance(pred[0], torch.nn.Linear)
            assert isinstance(pred[1], torch.nn.GELU)
            assert isinstance(pred[2], torch.nn.Linear)
            assert pred[0].in_features == 128 and pred[0].out_features == 256
            assert pred[2].in_features == 256 and pred[2].out_features == 128
            assert sum(p.numel() for p in pred.parameters()) == 65920
            trunk = model.target_trunk
            assert isinstance(trunk, r17.EmaTargetTrunk)
            assert set(trunk._modules) == {"encoder", "cell", "ln"}
            assert sum(p.numel() for p in trunk.parameters()) == 1561216
            assert all(not p.requires_grad for p in trunk.parameters())
            assert trunk.training is False
            # Target trunk equals online trunk at initialization (bitwise).
            pairs = [("encoder", "encoder"), ("cell", "cell"), ("ln", "ln")]
            for t_name, o_name in pairs:
                tp = dict(getattr(trunk, t_name).named_parameters())
                op = dict(getattr(model, o_name).named_parameters())
                assert list(tp) == list(op)
                for k in tp:
                    assert torch.equal(tp[k], op[k]), (arm, t_name, k)
        else:
            assert trainable == 1725952
            assert frozen == 0
            assert not hasattr(model, "target_trunk")
            assert not hasattr(model, "jepa_predictor")
            assert breakdown["frozen"] == {}
            assert not any(k.startswith("jepa_")
                           for k in breakdown["trainable"])
        shared = _shared_param_items(model)
        if shared_ref is None:
            shared_ref = shared
        else:
            assert set(shared) == set(shared_ref)
            for name in shared:
                assert torch.equal(shared[name], shared_ref[name]), (
                    f"same-seed init parity mismatch {arm}:{name}")
    cfg = _cfg("ema_multi", 50)
    with pytest.raises((ValueError, AssertionError)):
        r17.round17_build_model(
            "ema_multi", dict(cfg, jepa_predictor_residual=True))
    with pytest.raises((ValueError, AssertionError)):
        r17.round17_build_model("ema_multi", dict(cfg, jepa_target="teacher"))
    with pytest.raises((ValueError, AssertionError)):
        r17.round17_build_model("bogus", cfg)


# ---------------------------------------------------------------------------
# EMA exactness / optimizer exclusion / gold isolation / causality
# ---------------------------------------------------------------------------

def test_round17_ema_update_exactness_post_step_and_optimizer_exclusion(
        data_bundle):
    examples = data_bundle["examples"][:4] + data_bundle["examples"][12:16]
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    # Direct update exactness vs the frozen definition.
    model = _model("ema_multi", 50)
    targets_before = [p.detach().clone()
                      for p in model.target_trunk.parameters()]
    online_before = [
        p.detach().clone() for p in list(model.encoder.parameters())
        + list(model.cell.parameters()) + list(model.ln.parameters())]
    r17.ema_update_target_trunk(model.target_trunk, model, decay=0.996)
    targets_after = [p.detach().clone()
                     for p in model.target_trunk.parameters()]
    online_after = list(model.encoder.parameters()) + list(
        model.cell.parameters()) + list(model.ln.parameters())
    for tb, ta, oa in zip(targets_before, targets_after, online_after):
        expected = tb * 0.996 + oa.detach() * 0.004
        assert torch.allclose(ta, expected, atol=1e-6, rtol=0)
    # Trainer: target must equal 0.996*init + 0.004*online_post after 1 step
    # (proves update happens after optimizer.step, not before).
    torch.manual_seed(50)
    init_model = r17.round17_build_model("ema_multi", _cfg("ema_multi", 50))
    init_online = [p.detach().clone() for p in list(
        init_model.encoder.parameters()) + list(
        init_model.cell.parameters()) + list(init_model.ln.parameters())]
    cfg = _cfg("ema_multi", 50, ["--steps", "1", "--batch", "8",
                                 "--log-every", "1"])
    grad_enabled_seen = []
    orig_target_forward = r17.EmaTargetTrunk.forward

    def _hooked_forward(self, *args, **kwargs):
        grad_enabled_seen.append(torch.is_grad_enabled())
        assert self.training is False
        return orig_target_forward(self, *args, **kwargs)
    r17.EmaTargetTrunk.forward = _hooked_forward
    try:
        model2, params, trainable, elapsed, parts, log = (
            r17.train_round17_model("ema_multi", 50, cfg, examples,
                                    tokenizer, device, log_every=1))
    finally:
        r17.EmaTargetTrunk.forward = orig_target_forward
    assert grad_enabled_seen and not any(grad_enabled_seen)
    assert model2.target_trunk.training is False
    online_post = list(model2.encoder.parameters()) + list(
        model2.cell.parameters()) + list(model2.ln.parameters())
    for init_p, post_p, tp in zip(init_online, online_post,
                                  model2.target_trunk.parameters()):
        expected = init_p * 0.996 + post_p.detach() * 0.004
        assert torch.allclose(tp.detach(), expected, atol=1e-6, rtol=0)
        assert not torch.equal(tp.detach(), init_p)
    info = model2.round17_info
    assert params == trainable == 1791872
    assert info["optimizer_numel"] == 1791872
    assert info["optimizer_tensors"] > 0
    assert info["frozen_target_params"] == 1561216
    assert info["total_state_params"] == 3353088
    assert info["target_tensors_in_optimizer"] == 0
    assert info["target_grad_none_after_train"] is True
    assert info["ema_updates"] == 1 and info["ema_expected_updates"] == 1
    assert all(p.grad is None for p in model2.target_trunk.parameters())
    # Optimizer built only over trainable params; target params disjoint.
    target_ids = {id(p) for p in model2.target_trunk.parameters()}
    assert target_ids.isdisjoint({id(p) for p in _trainable_params(model2)})
    assert log and log[-1]["step"] == 1
    # Non-EMA trainer: zero EMA updates and empty frozen params.
    cfg_ce = _cfg("ce_final", 50, ["--steps", "1", "--batch", "8"])
    m_ce, p_ce, t_ce, _, parts_ce, _ = r17.train_round17_model(
        "ce_final", 50, cfg_ce, examples, tokenizer, device, log_every=0)
    assert p_ce == t_ce == 1725952
    assert m_ce.round17_info["ema_updates"] == 0
    assert m_ce.round17_info["ema_expected_updates"] == 0
    assert m_ce.round17_info["frozen_target_params"] == 0
    assert m_ce.round17_info["target_tensors_in_optimizer"] == 0
    assert m_ce.round17_info["target_grad_none_after_train"] is True
    assert set(parts_ce) == {"ce"}


def test_round17_gold_target_not_visible_to_online_ce(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    # Perturb every gold step token/mask (same shapes and masks).
    altered = {k: v.clone() if torch.is_tensor(v) else v
               for k, v in batch.items()}
    changed = torch.randint(3, 8000, altered["gold_ids"].shape,
                            generator=torch.Generator().manual_seed(7))
    altered["gold_ids"] = changed
    for arm in ("ce_final", "ce_dense"):
        model = _model(arm, 50)
        loss0, parts0 = r17.round17_compute_loss(
            model, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
        loss1, parts1 = r17.round17_compute_loss(
            model, altered, device, sigreg_weight=0.1, jepa_weight=2.0)
        assert torch.equal(loss0.detach(), loss1.detach())
        assert parts0 == parts1
        # CE path does not even read gold keys.
        no_gold = {k: v for k, v in batch.items()
                   if k not in ("gold_ids", "gold_mask")}
        loss_ng, parts_ng = r17.round17_compute_loss(
            model, no_gold, device, sigreg_weight=0.1, jepa_weight=2.0)
        assert torch.equal(loss0.detach(), loss_ng.detach())
    # ema_single target view is the masked context view -> gold unused.
    m_single = _model("ema_single", 50)
    l0, p0 = r17.round17_compute_loss(
        m_single, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    l1, p1 = r17.round17_compute_loss(
        m_single, altered, device, sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(l0.detach(), l1.detach()) and p0 == p1
    no_gold = {k: v for k, v in batch.items()
               if k not in ("gold_ids", "gold_mask")}
    lng, png = r17.round17_compute_loss(
        m_single, no_gold, device, sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(l0.detach(), lng.detach()) and p0 == png
    # ema_multi: online h_seq and CE/sigreg_h/sigreg_p unchanged; only align
    # (and therefore target-view terms) changes; missing gold fails closed.
    m_multi = _model("ema_multi", 50)
    lm0, pm0 = r17.round17_compute_loss(
        m_multi, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    lm1, pm1 = r17.round17_compute_loss(
        m_multi, altered, device, sigreg_weight=0.1, jepa_weight=2.0)
    assert pm0["ce"] == pm1["ce"]
    assert pm0["sigreg_h"] == pm1["sigreg_h"]
    assert pm0["sigreg_p"] == pm1["sigreg_p"]
    assert pm0["align"] != pm1["align"]
    assert not torch.equal(lm0.detach(), lm1.detach())
    with pytest.raises(RuntimeError):
        r17.round17_compute_loss(
            m_multi, no_gold, device, sigreg_weight=0.1, jepa_weight=2.0)
    # Online rollout only receives masked step inputs, never gold token ids.
    step_ids = batch["step_ids"].to(device)
    step_mask = batch["step_mask"].to(device)
    with torch.no_grad():
        h_a = m_multi.rollout(batch["prompt_ids"], batch["prompt_mask"],
                              step_ids, step_mask)
        h_b = m_multi.rollout(batch["prompt_ids"], batch["prompt_mask"],
                              step_ids, step_mask)
    assert torch.equal(h_a, h_b)
    gold_step0 = batch["gold_ids"][:, :, :].clone()
    assert gold_step0.shape[0] == batch["step_ids"].shape[0]


def test_round17_step_causality_z0_unaffected_by_future_gold(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    model = _model("ema_multi", 50)
    with torch.no_grad():
        z = r17.target_view_states(model, batch, device)
    altered = {k: v.clone() if torch.is_tensor(v) else v
               for k, v in batch.items()}
    # Change only arithmetic step-1 gold tokens (future gold step).
    arith_rows = [
        i for i, ex in enumerate(
            [ex for ex in examples if ex["skill"] == "arith"][:4]
            + [ex for ex in examples if ex["skill"] == "date"][:4])
        if ex["skill"] == "arith"]
    assert arith_rows == [0, 1, 2, 3]
    new_step1 = torch.randint(
        3, 8000, (len(arith_rows), altered["gold_ids"].shape[2]),
        generator=torch.Generator().manual_seed(11))
    altered["gold_ids"][arith_rows, 1, :] = new_step1
    with torch.no_grad():
        z2 = r17.target_view_states(model, altered, device)
    assert torch.equal(z[:, 0, :], z2[:, 0, :])  # z_0 bitwise identical
    assert not torch.equal(z[arith_rows, 1, :], z2[arith_rows, 1, :])
    # Date rows' unchanged gold/prompt keep their padded step-1 state equal.
    assert torch.equal(z[4:, 1, :], z2[4:, 1, :])
    # z_0 does depend on prompt and on gold step 0 (sanity).
    altered0 = {k: v.clone() if torch.is_tensor(v) else v
                for k, v in batch.items()}
    altered0["gold_ids"][:, 0, :] = torch.randint(
        3, 8000, altered0["gold_ids"][:, 0, :].shape,
        generator=torch.Generator().manual_seed(12))
    with torch.no_grad():
        z3 = r17.target_view_states(model, altered0, device)
    assert not torch.equal(z[:, 0, :], z3[:, 0, :])
    # Manual target forward matches target_view_states on the gold view.
    with torch.no_grad():
        trunk = model.target_trunk
        p_ids = batch["prompt_ids"].to(device)
        p_mask = batch["prompt_mask"].to(device)
        g_ids = batch["gold_ids"].to(device)
        g_mask = batch["gold_mask"].to(device)
        h = trunk.encoder.encode_tokens(p_ids, p_mask)
        B, S = g_ids.shape[:2]
        u = trunk.encoder.encode_tokens(
            g_ids.reshape(B * S, -1),
            g_mask.reshape(B * S, -1)).reshape(B, S, -1)
        outs = []
        for t in range(S):
            h = trunk.ln(h + trunk.cell(torch.cat([h, u[:, t]], dim=-1)))
            outs.append(h)
        manual = torch.stack(outs, dim=1)
    assert torch.equal(z, manual)


# ---------------------------------------------------------------------------
# Loss equivalence / controls / padding / shuffle
# ---------------------------------------------------------------------------

def test_round17_loss_equivalence_primary_manual(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    model = _model("ema_multi", 50)
    loss, parts = r17.round17_compute_loss(
        model, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    assert set(parts) == {"ce", "align", "sigreg_h", "sigreg_p", "sigreg"}
    with torch.no_grad():
        prompt_ids = batch["prompt_ids"].to(device)
        prompt_mask = batch["prompt_mask"].to(device)
        step_ids = batch["step_ids"].to(device)
        step_mask = batch["step_mask"].to(device)
        result_ids = batch["result_ids"].to(device)
        result_mask = batch["result_mask"].to(device)
        lengths = batch["lengths"].to(device)
        h_seq = model.rollout(prompt_ids, prompt_mask, step_ids, step_mask)
        B, S = step_ids.shape[:2]
        valid = (torch.arange(S, device=device).unsqueeze(0)
                 < lengths.unsqueeze(1))
        h_valid = h_seq[valid]
        z_all = r17.target_view_states(model, batch, device)
        z_valid = z_all[valid]
        p_valid = model.jepa_predictor(h_valid)
        # Manual: mean over valid steps of (1/D) ||P(h_t) - sg(z_t)||^2.
        per_step = ((p_valid - z_valid) ** 2).mean(dim=-1)
        manual_align = per_step.mean()
        manual_sig_h = fb.sigreg(h_valid)
        manual_sig_p = fb.sigreg(p_valid)
        rows = torch.arange(B, device=device)
        last = lengths - 1
        h_final = h_seq[rows, last]
        final_ids = result_ids[rows, last]
        final_mask = result_mask[rows, last]
        logits = model.decode_logits(h_final, final_ids)
        mask = final_mask > 0.5
        manual_ce = F.cross_entropy(logits[mask], final_ids[mask])
    assert abs(parts["ce"] - float(manual_ce)) < 1e-5
    assert abs(parts["align"] - float(manual_align)) < 1e-6
    assert abs(parts["sigreg_h"] - float(manual_sig_h)) < 1e-6
    assert abs(parts["sigreg_p"] - float(manual_sig_p)) < 1e-6
    assert abs(parts["sigreg"] - (
        float(manual_sig_h) + float(manual_sig_p))) < 1e-5
    manual_total = (manual_ce + 2.0 * manual_align
                    + 0.1 * (manual_sig_h + manual_sig_p))
    assert torch.allclose(loss, manual_total, atol=1e-5, rtol=0)
    # Per-step formula is exactly the design's mean valid-step MSE:
    # (1/D) * ||P(h_t) - sg(z_t)||^2 averaged over valid steps.
    manual_align2 = sum(
        float(((p_valid[i] - z_valid[i]) ** 2).sum()) / 128.0
        for i in range(int(valid.sum()))) / float(valid.sum())
    assert abs(manual_align2 - float(manual_align)) < 1e-6
    # stop-grad: target trunk params get no grad.
    loss.backward()
    assert all(p.grad is None for p in model.target_trunk.parameters())
    assert model.jepa_predictor[0].weight.grad is not None


def test_round17_loss_equivalence_controls_sigreg_margin(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    # ce_final / ce_dense exactly equal frozen R14 loss math.
    m_final = _model("ce_final", 50)
    lf, pf = r17.round17_compute_loss(
        m_final, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    l14f, p14f = r14.round14_compute_loss(
        m_final, batch, device, use_latent=False, dense_ce=False,
        sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(lf.detach(), l14f.detach()) and pf == p14f
    assert set(pf) == {"ce"}
    m_dense = _model("ce_dense", 50)
    ld, pd = r17.round17_compute_loss(
        m_dense, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    l14d, p14d = r14.round14_compute_loss(
        m_dense, batch, device, use_latent=False, dense_ce=True,
        sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(ld.detach(), l14d.detach()) and pd == p14d
    assert set(pd) == {"ce"}
    # sigreg_only = CE_final + 0.1 * SIGReg(h_V) (no predictor/target).
    m_sig = _model("sigreg_only", 50)
    ls, ps = r17.round17_compute_loss(
        m_sig, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    with torch.no_grad():
        ce_ref = float(r14.round14_compute_loss(
            m_sig, batch, device, use_latent=False, dense_ce=False,
            sigreg_weight=0.1, jepa_weight=2.0)[0])
        h_seq = m_sig.rollout(
            batch["prompt_ids"], batch["prompt_mask"],
            batch["step_ids"], batch["step_mask"])
        S = batch["step_ids"].shape[1]
        valid = (torch.arange(S).unsqueeze(0)
                 < batch["lengths"].unsqueeze(1))
        sig_ref = float(fb.sigreg(h_seq[valid]))
    assert set(ps) == {"ce", "sigreg"}
    assert abs(ps["ce"] - ce_ref) < 1e-5
    assert abs(ps["sigreg"] - sig_ref) < 1e-6
    assert abs(float(ls.detach()) - (ce_ref + 0.1 * sig_ref)) < 1e-4
    # margin_aux = CE_final + 0.2 * mean ReLU(1 - gold_margin).
    m_mar = _model("margin_aux", 50)
    lm, pm = r17.round17_compute_loss(
        m_mar, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    with torch.no_grad():
        h_seq = m_mar.rollout(
            batch["prompt_ids"], batch["prompt_mask"],
            batch["step_ids"], batch["step_mask"])
        rows = torch.arange(batch["lengths"].shape[0])
        last = batch["lengths"] - 1
        final_ids = batch["result_ids"][rows, last]
        final_mask = batch["result_mask"][rows, last] > 0.5
        logits = m_mar.decode_logits(h_seq[rows, last], final_ids)
        gold = logits.gather(-1, final_ids.unsqueeze(-1)).squeeze(-1)
        others = logits.clone()
        others.scatter_(-1, final_ids.unsqueeze(-1), float("-inf"))
        gold_margin = gold - others.max(dim=-1).values
        hinge = F.relu(1.0 - gold_margin)
        manual_ce = F.cross_entropy(logits[final_mask],
                                    final_ids[final_mask])
        manual_margin = hinge[final_mask].mean()
    assert set(pm) == {"ce", "margin_aux"}
    assert abs(pm["ce"] - float(manual_ce)) < 1e-5
    assert abs(pm["margin_aux"] - float(manual_margin)) < 1e-6
    assert abs(float(lm.detach()) - (
        float(manual_ce) + 0.2 * float(manual_margin))) < 1e-4


def test_round17_padding_invariance(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    altered = {k: v.clone() if torch.is_tensor(v) else v
               for k, v in batch.items()}
    date_rows = [i for i, L in enumerate(batch["lengths"].tolist()) if L == 1]
    assert date_rows
    for row in date_rows:
        altered["step_ids"][row, 1, :] = torch.randint(
            3, 8000, altered["step_ids"][row, 1, :].shape,
            generator=torch.Generator().manual_seed(20 + row))
        altered["gold_ids"][row, 1, :] = torch.randint(
            3, 8000, altered["gold_ids"][row, 1, :].shape,
            generator=torch.Generator().manual_seed(40 + row))
        altered["result_ids"][row, 1, :] = 0
        altered["result_mask"][row, 1, :] = 0.0
    for arm in ("ce_final", "ema_multi", "ema_single",
                "ema_multi_shuffled"):
        model = _model(arm, 50)
        l0, p0 = r17.round17_compute_loss(
            model, batch, device, sigreg_weight=0.1, jepa_weight=2.0,
            shuffle_seed=50, shuffle_step=0)
        l1, p1 = r17.round17_compute_loss(
            model, altered, device, sigreg_weight=0.1, jepa_weight=2.0,
            shuffle_seed=50, shuffle_step=0)
        assert torch.equal(l0.detach(), l1.detach()), arm
        assert p0 == p1, arm


def test_round17_shuffled_derangement_and_target_pairing(data_bundle):
    rng = random.Random(123)
    state_before = random.getstate()
    torch_state_before = torch.get_rng_state().clone()
    for n in range(2, 13):
        for _ in range(5):
            perm = r17._derangement(n, rng)
            assert sorted(perm) == list(range(n))
            assert all(perm[i] != i for i in range(n))
    with pytest.raises(ValueError):
        r17._derangement(1, rng)
    # Grouping by (skill, length), no fixed points, deterministic.
    lengths = [2, 1, 2, 1, 2, 1, 2, 1]
    skills = [0, 1, 0, 1, 0, 1, 0, 1]
    p1 = r17.shuffled_target_permutation(lengths, skills, 50, 3)
    p2 = r17.shuffled_target_permutation(lengths, skills, 50, 3)
    assert p1 == p2
    assert any(p1[i] != i for i in range(len(p1)))
    assert all(p1[i] != i for i in range(len(p1)))
    for i in range(len(p1)):
        assert skills[p1[i]] == skills[i]
        assert lengths[p1[i]] == lengths[i]
    # Arith group {0,2,4,6} maps onto itself and date group {1,3,5,7} too.
    assert {p1[i] for i in (0, 2, 4, 6)} == {0, 2, 4, 6}
    assert {p1[i] for i in (1, 3, 5, 7)} == {1, 3, 5, 7}
    seen_different = False
    for step in range(1, 20):
        p3 = r17.shuffled_target_permutation(lengths, skills, 50, step)
        assert all(p3[i] != i for i in range(len(p3)))
        if p3 != p1:
            seen_different = True
            break
    assert seen_different
    with pytest.raises(RuntimeError):
        r17.shuffled_target_permutation([2, 1], [0, 1], 50, 3)
    with pytest.raises(RuntimeError):
        r17.shuffled_target_permutation(lengths, skills, None, 3)
    with pytest.raises(RuntimeError):
        r17.shuffled_target_permutation(lengths, skills, 50, None)
    with pytest.raises(RuntimeError):
        r17.shuffled_target_permutation(lengths, None, 50, 3)
    # Local permutation RNG never consumes global Python/Torch RNG.
    assert random.getstate() == state_before
    assert torch.equal(torch.get_rng_state(), torch_state_before)
    # Target states equal manually permuted target view; loss align matches.
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    model = _model("ema_multi_shuffled", 50)
    perm = r17.shuffled_target_permutation(
        batch["lengths"], batch["skills"], 50, 197)
    assert all(perm[i] != i for i in range(len(perm)))
    with torch.no_grad():
        z = r17.target_view_states(model, batch, device,
                                   shuffle_seed=50, shuffle_step=197)
        idx = torch.tensor(perm, dtype=torch.long)
        z_manual = model.target_trunk(
            batch["prompt_ids"][idx], batch["prompt_mask"][idx],
            batch["gold_ids"][idx], batch["gold_mask"][idx])
    assert torch.equal(z, z_manual)
    loss, parts = r17.round17_compute_loss(
        model, batch, device, sigreg_weight=0.1, jepa_weight=2.0,
        shuffle_seed=50, shuffle_step=197)
    with torch.no_grad():
        h_seq = model.rollout(batch["prompt_ids"], batch["prompt_mask"],
                              batch["step_ids"], batch["step_mask"])
        S = batch["step_ids"].shape[1]
        valid = (torch.arange(S).unsqueeze(0)
                 < batch["lengths"].unsqueeze(1))
        z_valid = z[valid]
        p_valid = model.jepa_predictor(h_seq[valid])
        align_manual = ((p_valid - z_valid) ** 2).mean()
    assert abs(parts["align"] - float(align_manual)) < 1e-6
    # Same seed/step different from ema_multi identity target at init when
    # prompt/gold differ across rows; shuffled align differs from unshuffled.
    model_multi = _model("ema_multi", 50)
    _, parts_multi = r17.round17_compute_loss(
        model_multi, batch, device, sigreg_weight=0.1, jepa_weight=2.0,
        shuffle_seed=50, shuffle_step=197)
    assert parts["align"] != parts_multi["align"]
    with pytest.raises(RuntimeError):
        r17.target_view_states(model, batch, device)  # missing shuffle step
    with pytest.raises(RuntimeError):
        r17.shuffled_target_permutation(
            batch["lengths"], None, 50, 0)


def test_round17_ema_single_target_view_is_masked(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    model = _model("ema_single", 50)
    with torch.no_grad():
        z = r17.target_view_states(model, batch, device)
        z_manual = model.target_trunk(
            batch["prompt_ids"], batch["prompt_mask"],
            batch["step_ids"], batch["step_mask"])
    assert torch.equal(z, z_manual)
    loss, parts = r17.round17_compute_loss(
        model, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    assert set(parts) == {"ce", "align", "sigreg_h", "sigreg_p", "sigreg"}


# ---------------------------------------------------------------------------
# Shape / collapse guards
# ---------------------------------------------------------------------------

def test_round17_shape_collapse_and_finiteness_guards(data_bundle):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    # Missing gold keys for ema_multi already covered; missing gold for
    # ema_single should fail because target_view_states uses masked keys only
    # so it works; ema_multi_shuffled requires shuffle args.
    m_shuf = _model("ema_multi_shuffled", 50)
    with pytest.raises(RuntimeError):
        r17.round17_compute_loss(
            m_shuf, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    # Gold shape mismatch.
    bad_batch = {k: v.clone() if torch.is_tensor(v) else v
                 for k, v in batch.items()}
    bad_batch["gold_mask"] = bad_batch["gold_mask"][:, :, :-1]
    m_multi = _model("ema_multi", 50)
    with pytest.raises((RuntimeError, ValueError)):
        r17.target_view_states(m_multi, bad_batch, device)
    # Target trunk returning wrong shape fails closed.
    m_shape = _model("ema_multi", 50)
    orig_forward = m_shape.target_trunk.forward

    def bad_forward(*args, **kwargs):
        return torch.zeros(1, 1, 128)
    m_shape.target_trunk.forward = bad_forward
    try:
        with pytest.raises(RuntimeError):
            r17.round17_compute_loss(
                m_shape, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    finally:
        m_shape.target_trunk.forward = orig_forward
    # Non-finite online hidden state fails closed.
    m_nan = _model("ema_multi", 50)
    with torch.no_grad():
        m_nan.cell[0].weight.data[0, 0] = float("nan")
    with pytest.raises(RuntimeError):
        r17.round17_compute_loss(
            m_nan, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    # Non-finite target state fails closed.
    m_tnan = _model("ema_multi", 50)
    with torch.no_grad():
        m_tnan.target_trunk.cell[0].weight.data[0, 0] = float("nan")
    with pytest.raises(RuntimeError):
        r17.round17_compute_loss(
            m_tnan, batch, device, sigreg_weight=0.1, jepa_weight=2.0)
    # Too few valid steps (<2) for EMA arm.
    arith_only_one = [ex for ex in examples if ex["skill"] == "date"][:1]
    b1 = r17.round17_collate_executor(
        arith_only_one, device=device)
    with pytest.raises(RuntimeError):
        r17.round17_compute_loss(
            m_multi, b1, device, sigreg_weight=0.1, jepa_weight=2.0)
    # Collapse guard: identical rows -> rank ~1, energy ~0, flags false.
    collapsed = torch.ones(32, 128)
    metrics = r17._latent_metric_bucket(collapsed)
    assert metrics["finite"] is True
    assert metrics["effective_rank"] < 3.0
    assert metrics["energy_fraction"] < 0.05
    with pytest.raises(ValueError):
        r17._latent_metric_bucket(torch.zeros(1, 128))
    nan_bucket = r17._latent_metric_bucket(
        torch.full((4, 8), float("nan")))
    assert nan_bucket["finite"] is False
    # Collapse metrics on full eval path: collapsed latent sets ok false.
    collapse = fb.collapse_metrics(collapsed)
    assert collapse["effective_rank"] < 3.0
    assert collapse["energy_fraction"] < 0.05


# ---------------------------------------------------------------------------
# Probes / ECE / error decomposition
# ---------------------------------------------------------------------------

def test_round17_ridge_probe_ece_and_error_decomposition():
    g = torch.Generator().manual_seed(5)
    n, d = 80, 8
    x = torch.randn(n, d, generator=g, dtype=torch.float64)
    coef = torch.tensor([2.0, -3.0, 1.0, 0.0, 0.5, 0.0, 0.0, 0.0],
                        dtype=torch.float64)
    y = (x @ coef).round()
    ids = [f"row-{i:03d}" for i in range(n)]
    probe = r17.ridge_probe_cv(x, y, ids)
    assert probe["n"] == n and probe["n_folds"] == 5
    assert probe["ridge_accuracy"] >= 0.90
    assert probe["ridge_lambda"] == 1.0 and probe["standardized"] is True
    assert probe["target"] == "gold_arith_step0_intermediate_result"
    probe2 = r17.ridge_probe_cv(x, y, ids)
    assert probe == probe2  # deterministic folds
    assert 0.0 <= probe["majority_baseline_accuracy"] <= 1.0
    with pytest.raises(ValueError):
        r17.ridge_probe_cv(torch.randn(5, 4), torch.ones(5),
                           [str(i) for i in range(5)])
    with pytest.raises(ValueError):
        r17.ridge_probe_cv(torch.randn(20, 4), torch.ones(19),
                           [str(i) for i in range(20)])
    # ECE equal-mass bins.
    records = ([{"id": f"a{i}", "confidence": 0.9, "correct": 1.0}
                for i in range(10)]
               + [{"id": f"b{i}", "confidence": 0.2, "correct": 0.0}
                  for i in range(10)])
    ece = r17.ece_equal_mass(records, 10)
    assert ece["n"] == 20
    assert len(ece["bins"]) == 10
    assert sum(b["count"] for b in ece["bins"]) == 20
    # 5 bins at conf .2 acc 0 (gap .2) + 5 bins at conf .9 acc 1 (gap .1)
    assert abs(ece["ece"] - (0.5 * 0.2 + 0.5 * 0.1)) < 1e-9
    assert r17.ece_equal_mass([], 10)["ece"] == 0.0
    # Error decomposition exhaustive mutually exclusive categories.
    cats = {
        "non_integer_or_missing": ("abc", 10, "3 + 7", 25),
        "plus_minus_1": ("11", 10, "3 + 7", 25),
        "off_by_10": ("20", 10, "3 + 7", 25),
        "equals_step0_intermediate": ("25", 10, "3 + 7", 25),
        "copied_prompt_operand": ("3", 10, "3 + 7", 25),
        "same_length_digit": ("17", 10, "3 + 7", 25),
        "other_integer": ("100", 10, "3 + 7", 25),
    }
    ex_list, rows = [], []
    for i, (cat, (pred, gold, _p, step0)) in enumerate(cats.items()):
        rid = f"arith-{i}"
        ex_list.append({
            "id": rid, "skill": "arith", "template": "aX",
            "final": str(gold), "step_results": [str(step0), str(gold)],
        })
        rows.append({
            "id": rid, "template": "aX", "prompt": "3 + 7 ...",
            "expected": str(gold), "final": pred, "passed": False,
            "extracted": True,
        })
    # Add one passed row and one extra template to check template counts.
    ex_list.append({"id": "arith-ok", "skill": "arith", "template": "aY",
                    "final": "9", "step_results": ["9", "9"]})
    rows.append({"id": "arith-ok", "template": "aY", "prompt": "x",
                 "expected": "9", "final": "9", "passed": True,
                 "extracted": True})
    bucket = {"total": 8, "exact": 1, "rows": rows}
    ed = r17.arithmetic_error_decomposition(ex_list, bucket)
    assert ed["total_rows"] == 8 and ed["total_errors"] == 7
    assert ed["counts"] == {k: 1 for k in cats}
    assert all(abs(ed["fractions_of_errors"][k] - 1.0 / 7.0) < 1e-6
               for k in cats)
    assert sum(ed["counts"].values()) == ed["total_errors"]
    assert sum(ed["errors_by_template"].values()) == ed["total_errors"]
    # Calibration stats helper.
    stats = r17._accumulate_calibration_stats(
        [0.1, 0.5, 0.9], [0.6, 0.7, 0.8], [1.0, 0.0, 1.0],
        [0.2, 0.9, 0.1])
    assert stats["n_tokens"] == 3
    assert abs(stats["margin_frac_lt_0p5"] - 1.0 / 3.0) < 1e-5
    assert abs(stats["brier_token"] - ((0.6 - 1) ** 2 + (0.7 - 0) ** 2
                                       + (0.8 - 1) ** 2) / 3) < 1e-5
    empty = r17._accumulate_calibration_stats([], [], [], [])
    assert empty["n_tokens"] == 0


# ---------------------------------------------------------------------------
# Hooks / checkpoint round-trip / CPU smoke / evaluator / main
# ---------------------------------------------------------------------------

def test_round17_hooks_patch_restore_and_checkpoint_roundtrip(tmp_path):
    old = (fb.build_model, fb.compute_loss, fb.collate_executor)
    with r17.round17_r1_hooks():
        assert fb.build_model is r17.round17_build_model
        assert fb.compute_loss is r17.round17_compute_loss
        assert fb.collate_executor is r17.round17_collate_executor
    assert (fb.build_model, fb.compute_loss, fb.collate_executor) == old
    device = torch.device("cpu")
    for arm in r17.ROUND17_ARMS:
        model = _model(arm, 50)
        if arm in r17.ROUND17_EMA_ARMS:
            with torch.no_grad():
                model.target_trunk.cell[0].bias.add_(0.01)
                model.jepa_predictor[0].bias.add_(0.02)
        path = tmp_path / f"model_{arm}.pt"
        r17.save_round17_checkpoint(
            model, arm, 50, _cfg(arm, 50), str(path))
        loaded, data = r17.load_round17_checkpoint(path, device)
        assert data["round"] == 17
        assert data["scheme"] == r17.ROUND17_SCHEME
        assert data["arm"] == arm and data["seed"] == 50
        assert loaded.arm == arm
        assert loaded.model_name == r17.ROUND17_ARM_MODEL[arm]
        sd0, sd1 = model.state_dict(), loaded.state_dict()
        assert set(sd0) == set(sd1)
        for key in sd0:
            assert torch.equal(sd0[key], sd1[key]), (arm, key)
        assert loaded.training is False
        if arm in r17.ROUND17_EMA_ARMS:
            assert loaded.target_trunk.training is False
            assert all(not p.requires_grad
                       for p in loaded.target_trunk.parameters())
            assert torch.equal(
                loaded.target_trunk.cell[0].bias,
                model.target_trunk.cell[0].bias)
        # Wrong round/scheme/arm fails closed.
        bad = torch.load(str(path), map_location="cpu", weights_only=False)
        bad["round"] = 16
        bad_path = tmp_path / f"bad_round_{arm}.pt"
        torch.save(bad, str(bad_path))
        with pytest.raises(SystemExit):
            r17.load_round17_checkpoint(bad_path, device)
        bad = torch.load(str(path), map_location="cpu", weights_only=False)
        bad["arm"] = "ce_final" if arm != "ce_final" else "ce_dense"
        bad_path = tmp_path / f"bad_arm_{arm}.pt"
        torch.save(bad, str(bad_path))
        with pytest.raises(SystemExit):
            r17.load_round17_checkpoint(bad_path, device)


def test_round17_cpu_two_step_smoke_all_arms_and_batch_parity(data_bundle):
    examples = data_bundle["examples"][:2] + data_bundle["examples"][12:14]
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    lrs = []
    for arm in r17.ROUND17_ARMS:
        cfg = _cfg(arm, 50, ["--steps", "2", "--batch", "4",
                             "--log-every", "1"])
        model, params, trainable, elapsed, parts, log = (
            r17.train_round17_model(
                arm, 50, cfg, examples, tokenizer, device, log_every=1))
        assert params == trainable == r17.ROUND17_ARM_TRAINABLE_PARAMS[arm]
        assert elapsed >= 0.0
        assert len(log) == 2
        assert [entry["step"] for entry in log] == [1, 2]
        assert set(parts) == set(r17agg.LOSS_PART_KEYS[arm])
        assert all(float(v) >= 0.0 and torch.isfinite(torch.tensor(float(v)))
                   for v in parts.values())
        info = model.round17_info
        is_ema = arm in r17.ROUND17_EMA_ARMS
        assert info["optimizer_numel"] == r17.ROUND17_ARM_TRAINABLE_PARAMS[arm]
        assert info["frozen_target_params"] == (
            1561216 if is_ema else 0)
        assert info["total_state_params"] == (
            3353088 if is_ema else 1725952)
        assert info["target_tensors_in_optimizer"] == 0
        assert info["target_grad_none_after_train"] is True
        assert info["ema_updates"] == (2 if is_ema else 0)
        assert info["ema_expected_updates"] == (2 if is_ema else 0)
        assert info["target_ema_decay"] == 0.996
        if is_ema:
            assert not torch.equal(
                model.target_trunk.encoder.tok.weight,
                model.encoder.tok.weight)
        lrs.append([entry["lr"] for entry in log])
    assert all(seq == lrs[0] for seq in lrs)
    # Data-order parity: with identical seed, different arms receive the
    # exact same batch tensors (captured at loss time) for step 0.
    captured = {}
    orig_loss = r17.round17_compute_loss
    for arm in ("ce_final", "ema_multi", "ema_multi_shuffled"):
        seen = []

        def wrapper(model, batch, dev, _seen=seen, **kwargs):
            if not _seen:
                _seen.append({
                    "step_ids": batch["step_ids"].clone(),
                    "step_mask": batch["step_mask"].clone(),
                    "result_ids": batch["result_ids"].clone(),
                    "prompt_ids": batch["prompt_ids"].clone(),
                })
            return orig_loss(model, batch, dev, **kwargs)
        r17.round17_compute_loss = wrapper
        try:
            cfg = _cfg(arm, 50, ["--steps", "1", "--batch", "4"])
            r17.train_round17_model(
                arm, 50, cfg, examples, tokenizer, device, log_every=0)
        finally:
            r17.round17_compute_loss = orig_loss
        captured[arm] = seen[0]
    for arm in ("ema_multi", "ema_multi_shuffled"):
        for key in captured["ce_final"]:
            assert torch.equal(captured[arm][key],
                               captured["ce_final"][key]), (arm, key)


def test_round17_evaluator_metrics_schema_and_probe_label(data_bundle):
    examples = data_bundle["examples"]  # 12 arith + 12 date
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    expected_top = {
        "families", "collapse", "latent_metrics", "latent_health",
        "calibration", "probes", "arithmetic_error_decomposition",
    }
    for arm in ("ce_final", "ema_multi"):
        model = _model(arm, 50)
        rep = r17.evaluate_round17_examples(
            model, arm, examples, tokenizer, device, batch_size=8,
            max_new_tokens=2, collect_collapse=True)
        assert set(rep) == expected_top
        assert set(rep["families"]) == {"arith", "date"}
        for family in ("arith", "date"):
            bucket = rep["families"][family]
            assert bucket["total"] == 12
            assert len(bucket["rows"]) == 12
            for key in ("exact", "exact_rate", "extracted",
                        "extraction_rate", "verifier_pass_rate",
                        "by_template", "rows"):
                assert key in bucket
            assert set(bucket["by_template"]) == (
                {ex["template"] for ex in examples
                 if ex["skill"] == family} or set(bucket["by_template"]))
        assert set(rep["latent_metrics"]) == {"h_V", "z_V", "p_V"}
        assert rep["latent_metrics"]["h_V"] is not None
        for key in ("samples", "dim", "effective_rank", "energy_fraction",
                    "mean_cosine", "finite"):
            assert key in rep["latent_metrics"]["h_V"]
        assert rep["latent_health"]["collapse_ok"] is True
        if arm == "ce_final":
            assert rep["latent_metrics"]["z_V"] is None
            assert rep["latent_metrics"]["p_V"] is None
        else:
            for key in ("z_V", "p_V"):
                assert rep["latent_metrics"][key] is not None
                assert rep["latent_metrics"][key]["finite"] is True
        for fam_key, n_seq in (("arith", 12), ("date", 12),
                               ("combined", 24)):
            cal = rep["calibration"][fam_key]
            for key in ("n_tokens", "margin_mean", "margin_median",
                        "margin_frac_lt_0p5", "gold_nll_mean",
                        "top1_accuracy", "brier_token", "ece_sequence",
                        "ece_sequence_bins", "n_sequences",
                        "teacher_forced_sequence_accuracy",
                        "sequence_confidence_mean"):
                assert key in cal, key
            assert cal["n_sequences"] == n_seq
            assert len(cal["ece_sequence_bins"]) == 10
            assert sum(b["count"] for b in cal["ece_sequence_bins"]) == n_seq
            assert 0.0 <= cal["ece_sequence"] <= 1.0
            assert 0.0 <= cal["brier_token"] <= 1.0
        p = rep["probes"]["arith_step0"]
        assert p["n"] == 12
        assert p["online_h0"] is not None
        assert p["online_h0"]["n"] == 12
        assert p["online_h0"]["n_folds"] == 5
        if arm == "ce_final":
            assert p["target_z0"] is None
            assert p["target_probe_label"] == "not_applicable"
            assert p["target_view"] is None
        else:
            assert p["target_z0"] is not None
            assert p["target_view"] == "gold_solution"
            assert p["target_probe_label"] in (
                "informative", "weakly informative",
                "target view uninformative")
            assert p["target_probe_informative"] is (
                p["target_probe_label"] == "informative")
        ed = rep["arithmetic_error_decomposition"]
        assert ed["total_rows"] == 12
        assert sum(ed["counts"].values()) == ed["total_errors"]
        assert sum(ed["errors_by_template"].values()) == ed["total_errors"]
        assert ed["total_errors"] == 12 - rep["families"]["arith"]["exact"]


def test_round17_main_diagnostic_writes_run_fields(tmp_path, monkeypatch):
    model_path = tmp_path / "model_ema_multi_s50.pt"
    out_path = tmp_path / "run_ema_multi_s50.json"
    examples = [
        {"id": "a0", "skill": "arith", "template": "a1",
         "prompt_ids": [3, 4], "step_masked_ids": [[5, 6], [5, 7]],
         "step_gold_ids": [[5, 8], [5, 9]], "step_result_ids": [[9, 2], [10, 2]],
         "step_result_values": [1, 2]},
        {"id": "d0", "skill": "date", "template": "d1",
         "prompt_ids": [3, 4], "step_masked_ids": [[5, 6]],
         "step_gold_ids": [[5, 8]], "step_result_ids": [[9, 2]],
         "step_result_values": [0]},
    ]

    class _StubTok:
        pass

    monkeypatch.setattr(r17.fb, "load_tokenizer", lambda data_dir: _StubTok())
    monkeypatch.setattr(
        r17.fb, "load_split_data",
        lambda data_dir, tokenizer, expected_source_shas=None: (
            {}, dict(r17.fb.SOURCE_SHAS_EXPECTED)))
    monkeypatch.setattr(
        r17.r14, "load_aug_manifest",
        lambda path: (
            {"canonical_sha256": "c" * 64, "rows_sha256": "d" * 64},
            r17.EXPECTED_AUG_MANIFEST_SHA))
    monkeypatch.setattr(
        r17.r14, "generate_raw_augmentation",
        lambda raw_splits, n_arith, n_date: {})
    monkeypatch.setattr(
        r17.r14, "verify_augmentation", lambda *a, **k: None)
    monkeypatch.setattr(
        r17.r14, "build_train_examples",
        lambda raw_splits, tokenizer, raw_aug: (
            [dict(ex) for ex in examples], 2, 0))
    monkeypatch.setattr(r17.fb, "resolve_device",
                        lambda name: torch.device("cpu"))
    captured = {}

    def fake_train(arm, seed, config, exs, tokenizer, device, log_every=0):
        captured["steps"] = int(config["steps"])
        captured["arm"] = arm
        torch.manual_seed(seed)
        m = r17.round17_build_model(arm, config)
        is_ema = arm in r17.ROUND17_EMA_ARMS
        params = r17.ROUND17_ARM_TRAINABLE_PARAMS[arm]
        frozen = r17.ROUND17_ARM_FROZEN_TARGET_PARAMS[arm]
        m.round17_info = {
            "optimizer_numel": params,
            "optimizer_tensors": 10,
            "trainable_params": params,
            "frozen_target_params": frozen,
            "total_state_params": params + frozen,
            "target_tensors_in_optimizer": 0,
            "target_grad_none_after_train": True,
            "ema_updates": 32000 if is_ema else 0,
            "target_ema_decay": 0.996,
            "ema_expected_updates": 32000 if is_ema else 0,
        }
        parts = {key: 0.1 for key in r17agg.LOSS_PART_KEYS[arm]}
        return m, params, params, 0.1, parts, [
            {"step": int(config["steps"]), "parts": parts}]

    monkeypatch.setattr(r17, "train_round17_model", fake_train)
    rc = r17.main([
        "--arm", "ema_multi", "--seed", "50", "--steps", "32000",
        "--device", "cpu", "--log-every", "250", "--eval-manifest", "",
        "--save-model", str(model_path), "--out", str(out_path)])
    assert rc == 0 and captured == {"steps": 32000, "arm": "ema_multi"}
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["round"] == 17
    assert data["scheme"] == r17.ROUND17_SCHEME
    assert data["arm"] == "ema_multi"
    assert data["model"] == "rolejepa_final"
    assert data["seed"] == 50
    assert data["steps_configured"] == 32000
    assert data["steps_completed"] == 32000
    assert data["jepa_target"] == "ema_solution"
    assert data["jepa_weight"] == 2.0
    assert data["sigreg_weight"] == 0.1
    assert data["margin_aux_weight"] == 0.2
    assert data["target_ema_decay"] == 0.996
    assert data["params"] == 1791872
    assert data["trainable"] == 1791872
    assert data["frozen_target_params"] == 1561216
    assert data["total_state_params"] == 3353088
    assert data["param_breakdown"]["frozen"] == {"target_trunk": 1561216}
    assert data["optimizer_audit"]["target_tensors_in_optimizer"] == 0
    assert data["optimizer_audit"]["ema_updates"] == 32000
    assert len(data["saved_model_sha256"]) == 64
    assert data["diagnostic"] is True and data["frozen_eval"] is False
    assert data["device"] == "cpu"
    loaded, ckpt = r17.load_round17_checkpoint(
        model_path, torch.device("cpu"))
    assert ckpt["arm"] == "ema_multi"
    assert loaded.round17_info if hasattr(loaded, "round17_info") else True


# ---------------------------------------------------------------------------
# Frozen E13 manifest / prompt-hash contracts
# ---------------------------------------------------------------------------

def test_e13_manifest_shas_counts_audit_and_provenance(e13_setup):
    m = e13_setup["manifest"]
    assert _lf_sha(E13_MANIFEST) == r17eval.EXPECTED_E13_MANIFEST_SHA
    assert hashlib.sha256(E13_MANIFEST.read_bytes()).hexdigest() == (
        r17eval.EXPECTED_E13_MANIFEST_SHA)
    assert r17agg.EXPECTED_MANIFEST_SHA == (
        r17eval.EXPECTED_E13_MANIFEST_SHA)
    assert r17agg.EXPECTED_EVAL_SHA == r17eval.EXPECTED_E13_CANONICAL_SHA
    assert m["canonical_eval_sha256"] == r17eval.EXPECTED_E13_CANONICAL_SHA
    assert m["eval_sha256"] == r17eval.EXPECTED_E13_CANONICAL_SHA
    assert r17eval.EXPECTED_E13_CANONICAL_SHA == (
        "5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56")
    assert r17eval.EXPECTED_E13_MANIFEST_SHA == (
        "51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3")
    assert m["round"] == 17
    assert m["name"] == "jepa_applied_round17_eval"
    assert m["split_version"] == "skills_v24_applied_round17_eval_v1"
    assert m["split_seed"] == 20261236 and m["seed"] == 20261236
    assert m["prereg"] == "docs/JEPA_APPLIED_ROUND17_PREREG.md"
    assert m["counts"]["arith_eval"] == 360
    assert m["counts"]["date_eval"] == 360
    assert m["counts"]["total"] == 720
    assert m["counts"]["arith_train"] == 1680
    assert m["counts"]["date_train"] == 1680
    assert m["counts"]["arith_source"] == 2400
    assert m["counts"]["date_source"] == 2400
    assert m["templates"]["arith_eval"] == {
        "a1": 46, "a2": 48, "a3": 46, "a4": 43,
        "a5": 44, "a6": 44, "a7": 45, "a8": 44}
    assert m["templates"]["date_eval"] == {
        "d1": 150, "d2": 152, "d3": 29, "d4": 29}
    for key, expected in r17agg.EXPECTED_INPUT_SHAS.items():
        assert m["input_shas"][key] == expected
    for i in range(1, 13):
        assert m["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
        assert m["split_audit"][f"product_e{i}_eval_rows"] == 720
    assert m["split_audit"]["overlap_with_source_train_dev_eval"] == 0
    assert m["split_audit"]["overlap_with_round5_aug"] == 0
    assert m["split_audit"]["overlap_with_legacy_round5_eval"] == 0
    assert m["split_audit"]["internal_prompt_overlap"] == 0
    assert m["split_audit"]["internal_id_overlap"] == 0
    assert m["split_audit"]["unique_prompt_total"] == 720
    det = m["split_audit"]["deterministic"]
    assert det == {"checked": 720, "deterministic_handled": 0,
                   "route_mismatches": 0, "ok": True}
    verified = e13_setup["verified"]
    assert verified["overlap"]["product_e12"] == 0
    assert verified["e13_manifest_verified"] is True
    assert verified["deterministic"] == det
    ref = m["provenance"]["e12_prompt_hashes_reference"]
    assert ref["path"] == (
        "research/jepa_applied_round16_e12_prompt_hashes.json")
    assert ref["sha256"] == r17eval.E12_PROMPT_HASHES_SHA
    assert ref["source_manifest"] == (
        "research/jepa_applied_round16_eval_manifest.json")
    assert ref["source_manifest_sha256"] == (
        r17eval.E12_SOURCE_MANIFEST_SHA)
    assert ref["e12_canonical_sha256"] == r17eval.E12_CANONICAL_SHA
    helpers = m["provenance"]["helper_file_shas"]
    assert helpers["research/jepa_applied_round16_e12_prompt_hashes.json"] \
        == r17eval.E12_PROMPT_HASHES_SHA
    assert helpers["research/jepa_applied_round16_eval_manifest.json"] \
        == r17eval.E12_SOURCE_MANIFEST_SHA
    assert r17eval.E12_PROMPT_HASHES_SHA == (
        "f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb")
    assert r17eval.E12_SOURCE_MANIFEST_SHA == (
        "77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb")
    assert r17eval.E12_CANONICAL_SHA == (
        "8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041")


def test_e13_prompt_hash_references_and_uniqueness(e13_setup):
    m = e13_setup["manifest"]
    ph = e13_setup["prompt_hashes"]
    assert _lf_sha(E13_PROMPT_HASHES) == r17eval.E13_PROMPT_HASHES_SHA
    assert hashlib.sha256(E13_PROMPT_HASHES.read_bytes()).hexdigest() == (
        r17eval.E13_PROMPT_HASHES_SHA)
    assert len(ph["families"]["arith"]) == 360
    assert len(set(ph["families"]["arith"])) == 360
    assert len(ph["families"]["date"]) == 360
    assert len(set(ph["families"]["date"])) == 360
    assert not (set(ph["families"]["arith"])
                & set(ph["families"]["date"]))
    assert set(ph) == {
        "e13_canonical_sha256", "families", "source_manifest",
        "source_manifest_sha256"}
    assert ph["source_manifest"] == r17eval.E13_MANIFEST_REL
    assert ph["source_manifest_sha256"] == (
        r17eval.EXPECTED_E13_MANIFEST_SHA)
    assert ph["e13_canonical_sha256"] == (
        r17eval.EXPECTED_E13_CANONICAL_SHA)
    e12 = json.loads(E12_PROMPT_HASHES.read_text(encoding="utf-8"))
    assert e12["source_manifest"] == (
        "research/jepa_applied_round16_eval_manifest.json")
    assert e12["source_manifest_sha256"] == (
        r17eval.E12_SOURCE_MANIFEST_SHA)
    assert e12["e12_canonical_sha256"] == r17eval.E12_CANONICAL_SHA
    e13_hashes = set(ph["families"]["arith"]) | set(ph["families"]["date"])
    e12_hashes = set(e12["families"]["arith"]) | set(e12["families"]["date"])
    assert len(e13_hashes & e12_hashes) == 0
    assert len(e13_hashes) == 720 and len(e12_hashes) == 720


def test_e13_generator_deterministic_regeneration_and_zero_overlap():
    regen, meta = r17eval.build_e13_manifest(DATA)
    assert regen["canonical_eval_sha256"] == (
        r17eval.EXPECTED_E13_CANONICAL_SHA)
    assert r17eval.serialize_manifest(regen) == E13_MANIFEST.read_bytes()
    for key, want in meta["overlap"].items():
        assert want == 0, f"E13 overlap {key}={want}"
    assert meta["overlap"]["product_e12"] == 0
    assert meta["deterministic"]["ok"] is True
    assert meta["deterministic"]["checked"] == 720
    assert meta["counts"]["total"] == 720
    payload = r17eval.build_e13_prompt_hashes(
        regen, r17eval.EXPECTED_E13_MANIFEST_SHA)
    assert r17eval.serialize_prompt_hashes(payload) == (
        E13_PROMPT_HASHES.read_bytes())


def test_e13_exact_family_counts_and_uniqueness(e13_setup):
    m = e13_setup["manifest"]
    arith = m["rows"]["arith"]
    date = m["rows"]["date"]
    assert len(arith) == 360 and len(date) == 360
    ids = [r["id"] for r in arith + date]
    prompts = [r["prompt"] for r in arith + date]
    assert len(ids) == len(set(ids)) == 720
    assert len(prompts) == len(set(prompts)) == 720
    assert all(r["skill"] == "arith" for r in arith)
    assert all(r["skill"] == "date" for r in date)
    assert all(r["split"] == "applied_round17_eval"
               for r in arith + date)
    assert all(r["id"].startswith("applied-round17-eval-")
               for r in arith + date)


def test_e13_audit_rejects_duplicates_and_manifest_tamper(e13_setup):
    m = e13_setup["manifest"]
    bad = copy.deepcopy(m)
    bad["rows"]["arith"][0]["prompt"] = bad["rows"]["arith"][1]["prompt"]
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["rows"]["arith"] = bad["rows"]["arith"][:-1]
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["canonical_eval_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["rows_sha256"] = {"arith": "0" * 64, "date": "0" * 64}
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_version"] = "skills_v24_applied_round16_eval_v1"
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_seed"] = 20261235
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_audit"]["overlap_with_product_e12_eval"] = 1
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_audit"]["deterministic"]["deterministic_handled"] = 1
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["provenance"]["e12_prompt_hashes_reference"]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["input_shas"]["tokenizer"] = "0" * 64
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["round"] = 16
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["prereg"] = "docs/JEPA_APPLIED_ROUND16_PREREG.md"
    with pytest.raises(ValueError):
        r17eval.verify_e13_manifest(bad, DATA)


def test_trainer_e13_loader_matches_manifest_canonical_sha(
        tmp_path, data_bundle):
    tokenizer = data_bundle["tokenizer"]
    parser = r17.build_parser()
    args = parser.parse_args(["--arm", "ema_multi", "--seed", "50"])
    assert Path(args.eval_manifest) == r17eval.E13_MANIFEST_PATH
    (manifest, manifest_sha, split_version, split_seed, eval_sha,
     eval_examples) = r17._load_optional_eval_examples(args, tokenizer)
    assert manifest_sha == r17eval.EXPECTED_E13_MANIFEST_SHA
    assert eval_sha == r17eval.EXPECTED_E13_CANONICAL_SHA
    assert split_version == "skills_v24_applied_round17_eval_v1"
    assert split_seed == 20261236
    assert manifest["name"] == "jepa_applied_round17_eval"
    assert len(eval_examples) == 720
    expected = r17eval.prepare_e13_examples(manifest["rows"], tokenizer)
    recomputed = r17eval.canonical_eval_sha(
        expected, split_version=split_version, seed=split_seed)
    assert recomputed == eval_sha == r17eval.EXPECTED_E13_CANONICAL_SHA
    diag = parser.parse_args([
        "--arm", "ema_multi", "--seed", "50", "--eval-manifest", ""])
    assert diag.eval_manifest == ""
    bad_path = tmp_path / "tampered_e13_manifest.json"
    bad = json.loads(E13_MANIFEST.read_text(encoding="utf-8"))
    bad["name"] = "tampered"
    bad_path.write_bytes(
        (json.dumps(bad, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    bad_args = parser.parse_args([
        "--arm", "ema_multi", "--seed", "50",
        "--eval-manifest", str(bad_path)])
    with pytest.raises(SystemExit):
        r17._load_optional_eval_examples(bad_args, tokenizer)


# ---------------------------------------------------------------------------
# Aggregate units, end-to-end synthetic bundle and tamper rejection
# ---------------------------------------------------------------------------

def test_aggregate_verify_manifest_self_test_and_help(capsys, tmp_path):
    manifest, problems = r17agg.verify_manifest(E13_MANIFEST)
    assert problems == []
    assert manifest is not None and manifest["round"] == 17
    assert manifest["name"] == "jepa_applied_round17_eval"
    bad_path = tmp_path / "bad_manifest.json"
    bad = copy.deepcopy(manifest)
    bad["round"] = 16
    bad_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r17agg.verify_manifest(bad_path)
    assert problems
    assert r17agg.main(["--self-test"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["self_test"] == "ok"
    assert report["cases"]["pass"]["outcome"] == "PASS"
    assert report["cases"]["tier1_only"]["outcome"] == "TIER1_ONLY"
    assert report["cases"]["tier2_only"]["outcome"] == "TIER2_ONLY"
    assert report["cases"]["no_go_margin"]["outcome"] == "NO-GO"
    assert report["cases"]["target_uninformative"]["outcome"] == "NO-GO"
    with pytest.raises(SystemExit) as exc:
        r17agg.main(["--help"])
    assert exc.value.code == 0


def test_aggregate_paired_stats_and_gate_rules():
    st = r17agg.paired_diff_stats([0.6] * 10, [0.5] * 10)
    assert st["mean"] == 0.1 and st["sd"] == 0.0
    assert st["ci_lower"] == 0.1 and st["ci_upper"] == 0.1
    assert st["point_positive"] is True and st["positive_count"] == 10
    prim = [0.60, 0.58, 0.62, 0.55, 0.65, 0.59, 0.61, 0.57, 0.63, 0.60]
    comp = [0.50, 0.52, 0.48, 0.53, 0.51, 0.49, 0.50, 0.54, 0.52, 0.50]
    st2 = r17agg.paired_diff_stats(prim, comp)
    diffs = [p - c for p, c in zip(prim, comp)]
    import statistics as _stats
    mean = sum(diffs) / 10
    sd = _stats.stdev(diffs)
    half = 2.262 * sd / (10 ** 0.5)
    assert abs(st2["mean"] - mean) < 1e-6
    assert abs(st2["ci_lower"] - (mean - half)) < 1e-6
    assert abs(st2["ci_upper"] - (mean + half)) < 1e-6
    assert st2["t_crit"] == 2.262 and st2["n"] == 10
    with pytest.raises(ValueError):
        r17agg.paired_diff_stats([0.5], [0.4])
    # Gate rules through synthetic summaries.
    runs = r17agg._synthetic_runs(
        0.60, 0.60, 0.45, 0.55, 0.45, 0.55, 0.45, 0.55)
    summary = r17agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, details = r17agg.compute_gates(summary)
    assert outcome == "PASS" and all(gates.values())
    assert details["T1a"]["mean"] == 0.15
    assert details["T1e"]["target_probe_label"] == "informative"
    assert details["T1e"]["online_probe_mean_accuracy"] == 0.5
    cont = summary["matched_pair_contingency"]
    arith = cont["ema_multi_vs_ce_final"]["arith"]["counts"]
    assert arith["total"] == 3600
    assert arith["both_correct"] == 10 * int(round(360 * 0.45))
    assert arith["primary_only_correct"] == 10 * (
        int(round(360 * 0.60)) - int(round(360 * 0.45)))
    assert arith["both_wrong"] == 10 * (
        360 - int(round(360 * 0.60)))
    # Strict > +0.02 boundary: diff exactly +.02 fails (CI lower == .02).
    runs = r17agg._synthetic_runs(
        0.52, 0.60, 0.50, 0.55, 0.50, 0.55, 0.52, 0.55)
    summary = r17agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, details = r17agg.compute_gates(summary)
    assert gates["T1a"] is False and outcome == "NO-GO"
    # Target probe near chance label propagates to summary/Tier1(e).
    runs = r17agg._synthetic_runs(
        0.60, 0.60, 0.45, 0.55, 0.45, 0.55, 0.45, 0.55, target_acc=0.15)
    summary = r17agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, details = r17agg.compute_gates(summary)
    assert gates["T1e"] is False and gates["Tier1"] is False
    assert details["T1e"]["target_probe_label"] == (
        "target view uninformative")


def _full_synthetic_run(arm, seed, arith_correct, date_correct,
                        manifest):
    """Schema-complete synthetic run JSON for aggregate end-to-end tests."""
    run = r17agg._synthetic_run(
        arm, round(arith_correct / 360, 4),
        round(date_correct / 360, 4), rows=False)
    run["seed"] = seed
    run["seconds"] = 10.0
    run["round"] = 17
    run["scheme"] = r17.ROUND17_SCHEME
    run["arm"] = arm
    run["model"] = r17.ROUND17_ARM_MODEL[arm]
    run["seed"] = seed
    for key, value in r17agg.EXPECTED_CONFIG.items():
        run[key] = value
    run["arm"] = arm
    run["diagnostic"] = False
    run["frozen_eval"] = True
    run["eval_split"] = "eval"
    run["split_version"] = r17agg.EXPECTED_SPLIT_VERSION
    run["split_seed"] = r17agg.EXPECTED_SPLIT_SEED
    run["eval_sha256"] = r17agg.EXPECTED_EVAL_SHA
    run["eval_canonical_sha256"] = r17agg.EXPECTED_EVAL_SHA
    run["eval_manifest"] = r17agg.EXPECTED_MANIFEST_REL
    run["eval_manifest_sha256"] = r17agg.EXPECTED_MANIFEST_SHA
    run["input_shas"] = dict(r17agg.EXPECTED_INPUT_SHAS)
    run["tokenizer_sha256"] = r17agg.EXPECTED_INPUT_SHAS["tokenizer"]
    run["params"] = r17agg.EXPECTED_TRAINABLE_PARAMS[arm]
    run["trainable"] = r17agg.EXPECTED_TRAINABLE_PARAMS[arm]
    run["frozen_target_params"] = r17agg.EXPECTED_FROZEN_TARGET_PARAMS[arm]
    run["total_state_params"] = r17agg.EXPECTED_TOTAL_STATE_PARAMS[arm]
    is_ema = arm in r17agg.EMA_ARMS
    run["optimizer_audit"] = {
        "optimizer_numel": r17agg.EXPECTED_TRAINABLE_PARAMS[arm],
        "optimizer_tensors": 10,
        "target_tensors_in_optimizer": 0,
        "target_grad_none_after_train": True,
        "ema_updates": 32000 if is_ema else 0,
        "ema_expected_updates": 32000 if is_ema else 0,
    }
    pb_trainable = {"shared": 1725952}
    if is_ema:
        pb_trainable["jepa_predictor"] = 65920
    run["param_breakdown"] = {
        "trainable": pb_trainable,
        "frozen": {"target_trunk": 1561216} if is_ema else {},
    }
    run["device"] = "cpu"
    run["load_seconds"] = 0.1
    run["steps_configured"] = 32000
    run["steps_completed"] = 32000
    run["saved_model_sha256"] = "a" * 64
    run["train_log"] = []
    run["last_loss_parts"] = {
        key: 0.0 for key in r17agg.LOSS_PART_KEYS[arm]}
    run["augmentation"] = {
        "version": r17agg.AUG_VERSION,
        "manifest_sha256": r17agg.EXPECTED_AUG_MANIFEST_SHA,
        "canonical_sha256": r17agg.EXPECTED_AUG_CANONICAL_SHA,
        "rows_sha256": dict(r17agg.EXPECTED_AUG_ROWS_SHA),
        **r17agg.EXPECTED_AUG_COUNTS,
        "date_template_rows": dict(r17agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
    }
    # Families with real E13 ids/templates/expected and exact rates.
    for family, n_correct in (("arith", arith_correct),
                              ("date", date_correct)):
        rows = []
        tpl_counts = {}
        for idx, row in enumerate(manifest["rows"][family]):
            tpl = row["template"]
            tpl_counts[tpl] = tpl_counts.get(tpl, 0) + 1
            rows.append({
                "id": row["id"], "template": tpl, "prompt": row["prompt"],
                "expected": row["final"], "output": "",
                "final": row["final"] if idx < n_correct else "",
                "passed": idx < n_correct, "extracted": True,
            })
        by_template = {}
        for tpl, count in sorted(tpl_counts.items()):
            # distribute first n_correct over templates consistently enough
            # for schema validation (sums must equal family exact).
            exact = 0
            by_template[tpl] = {
                "exact": exact, "total": count, "extracted": count,
                "verifier_pass": count,
                "exact_rate": 0.0, "extraction_rate": 1.0,
                "verifier_pass_rate": 1.0,
            }
        # Set template exact counts so their sum equals n_correct.
        remaining = n_correct
        for tpl in sorted(by_template):
            take = min(remaining, by_template[tpl]["total"])
            by_template[tpl]["exact"] = take
            by_template[tpl]["exact_rate"] = round(
                take / by_template[tpl]["total"], 4)
            remaining -= take
        run["families"][family] = {
            "exact": n_correct, "total": 360, "extracted": 360,
            "verifier_pass": 360, "by_template": by_template, "rows": rows,
            "exact_rate": round(n_correct / 360, 4),
            "extraction_rate": 1.0, "verifier_pass_rate": 1.0,
        }
    # Arithmetic error decomposition consistent with arith exact count.
    errors = 360 - arith_correct
    run["arithmetic_error_decomposition"] = {
        "total_rows": 360, "total_correct": arith_correct,
        "total_errors": errors,
        "error_rate": round(errors / 360, 6),
        "counts": {key: (errors if key == "other_integer" else 0)
                   for key in r17.ARITH_ERROR_CATEGORIES},
        "fractions_of_errors": {
            key: (1.0 if key == "other_integer" and errors else 0.0)
            for key in r17.ARITH_ERROR_CATEGORIES},
        "errors_by_template": {"other": errors},
        "priority": list(r17.ARITH_ERROR_CATEGORIES),
    }
    # Calibration bins with zero gap so recomputed ECE == stored ECE (0).
    def _cal_entry(n_seq, count_per_bin):
        return {
            "n_tokens": 1000, "n_sequences": n_seq,
            "margin_mean": 1.0, "margin_median": 1.0,
            "margin_frac_lt_0p5": 0.1, "gold_nll_mean": 0.2,
            "top1_accuracy": 0.9, "brier_token": 0.05,
            "ece_sequence": 0.0,
            "ece_sequence_bins": [
                {"bin": i, "count": count_per_bin,
                 "mean_confidence": 0.9, "accuracy": 0.9, "abs_gap": 0.0}
                for i in range(10)],
            "ece_binning": "equal_mass_sorted_confidence_id",
            "teacher_forced_sequence_accuracy": 0.9,
            "sequence_confidence_mean": 0.9,
        }
    run["calibration"] = {
        "arith": _cal_entry(360, 36), "date": _cal_entry(360, 36),
        "combined": _cal_entry(720, 72),
    }
    # Probes: target_z0 label must match accuracy (0.85 informative).
    run["probes"]["arith_step0"]["target_view"] = {
        "ema_single": "masked_context", "ema_multi": "gold_solution",
        "ema_multi_shuffled": "gold_solution"}.get(arm)
    return run


def test_aggregate_end_to_end_synthetic_bundle_and_tamper(tmp_path):
    manifest = json.loads(E13_MANIFEST.read_text(encoding="utf-8"))
    art = tmp_path / "artifacts"
    art.mkdir()
    rates = {
        "ema_multi": (216, 216), "ce_final": (180, 216),
        "ce_dense": (180, 216),
    }
    for arm in r17agg.ARMS:
        a_c, d_c = rates.get(arm, (180, 216))
        for seed in r17agg.SEEDS:
            run = _full_synthetic_run(arm, seed, a_c, d_c, manifest)
            (art / f"run_{arm}_s{seed}.json").write_text(
                json.dumps(run, indent=1), encoding="utf-8")
    out = tmp_path / "summary.json"
    rc = r17agg.main([
        "--artifacts", str(art), "--out", str(out),
        "--manifest", str(E13_MANIFEST), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["round"] == 17
    assert summary["integrity_ok"] is True
    assert summary["problems"] == []
    assert summary["outcome"] == "PASS"
    assert summary["gates"] == {
        "G0": True, "T1a": True, "T1b": True, "T1c": True,
        "T1d": True, "T1e": True, "Tier1": True, "Tier2": True}
    assert summary["target_view_label"] == "informative"
    assert summary["consumed_eval"] == "E13"
    assert len(summary["models"]) == 7
    assert summary["models"]["ema_multi"]["params"][0] == 1791872
    assert summary["models"]["ema_multi"]["frozen_target_params"][0] == 1561216
    assert summary["models"]["ce_final"]["params"][0] == 1725952
    cont = summary["matched_pair_contingency"][
        "ema_multi_vs_ce_final"]["arith"]["counts"]
    assert cont == {"both_correct": 1800, "primary_only_correct": 360,
                    "comparator_only_correct": 0, "both_wrong": 1440,
                    "total": 3600}
    assert summary["baselines"]["families"]["arith"]["n"] == 360
    # Tamper cases fail closed through load_runs.
    good_path = art / "run_ema_multi_s50.json"
    good = json.loads(good_path.read_text(encoding="utf-8"))
    bad = copy.deepcopy(good)
    bad["target_ema_decay"] = 0.99
    good_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r17agg.load_runs(art)
    assert any("target_ema_decay" in p for p in problems)
    bad = copy.deepcopy(good)
    bad["optimizer_audit"]["target_tensors_in_optimizer"] = 1
    good_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r17agg.load_runs(art)
    assert any("optimizer" in p for p in problems)
    bad = copy.deepcopy(good)
    bad["param_breakdown"]["frozen"] = {}
    good_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r17agg.load_runs(art)
    assert any("frozen" in p for p in problems)
    bad = copy.deepcopy(good)
    bad["probes"]["arith_step0"]["target_probe_label"] = "weakly informative"
    good_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r17agg.load_runs(art)
    assert any("probe" in p for p in problems)
    good_path.write_text(json.dumps(good), encoding="utf-8")
    extra = art / "run_unknown_s50.json"
    extra.write_text(json.dumps(good), encoding="utf-8")
    _, problems = r17agg.load_runs(art)
    assert any("extra run file" in p for p in problems)
    extra.unlink()
    _, problems = r17agg.load_runs(art)
    assert problems == []


def test_round17_sources_only_reference_existing_eval_attributes():
    sources = (
        ROOT / "research" / "jepa_applied_round17_skill_fallback.py",
        ROOT / "research" / "jepa_applied_round17_aggregate.py",
    )
    missing = []
    for path in sources:
        src = path.read_text(encoding="utf-8")
        assert "verify_e12_manifest" not in src
        assert "verify_e11_manifest" not in src
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "r17eval"
                    and not hasattr(r17eval, node.attr)):
                missing.append(
                    f"{path.name}:{node.lineno}: r17eval.{node.attr}")
    assert not missing, f"stale r17eval attribute references: {missing}"
    assert callable(getattr(r17eval, "verify_e13_manifest", None))
    assert "verify_e13_manifest" in sources[0].read_text(encoding="utf-8")
    assert "verify_e13_manifest" in sources[1].read_text(encoding="utf-8")


def test_prereg_pins_and_frozen_protocol_terms():
    assert PREREG.is_file(), "missing frozen Round17 prereg"
    text = PREREG.read_text(encoding="utf-8")
    pins = dict(re.findall(
        r"- `([^`]+)`:\s*`([0-9a-f]{64})`", text))
    required = (
        "research/jepa_applied_round17_eval.py",
        "research/jepa_applied_round17_skill_fallback.py",
        "research/jepa_applied_round17_aggregate.py",
        "research/jepa_applied_round17_eval_manifest.json",
        "research/jepa_applied_round17_e13_prompt_hashes.json",
        "tests/test_jepa_applied_round17_contracts.py",
    )
    for rel in required:
        assert rel in pins, f"prereg missing pin for {rel}"
        assert _lf_sha(ROOT / rel) == pins[rel], (
            f"prereg pin mismatch for {rel}")
    assert pins["research/jepa_applied_round17_eval_manifest.json"] == (
        r17eval.EXPECTED_E13_MANIFEST_SHA)
    assert pins["research/jepa_applied_round17_e13_prompt_hashes.json"] == (
        r17eval.E13_PROMPT_HASHES_SHA)
    # Frozen Round14/R15/R16 artifacts remain byte-identical.
    frozen_pins = {
        "research/jepa_applied_round14_eval.py":
            "842a092624e6ba2914709dfd26324a6b384be44f8ff8fdac752e4a736fb54767",
        "research/jepa_applied_round14_skill_fallback.py":
            "a1f2944cb88106cd16b7de301f350832a54e0dcfec0fe65e370779cf25926bff",
        "research/jepa_applied_round14_aggregate.py":
            "0feada33fe3fc9a57975fdf9903d978edfabe0f1619d1cd347eb47e882236169",
        "research/jepa_applied_round14_eval_manifest.json":
            "2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5",
        "research/jepa_applied_round14_e10_prompt_hashes.json":
            "8451fb126853bc6499e28e3b8d4108dbfd5190c43b4172dfd12a362376448d7d",
        "research/jepa_applied_round15_e11_prompt_hashes.json":
            "6e55af2ffc337835d4efc33bce277688d9376410b5e6e7b0743b678e8eebedfa",
        "research/jepa_applied_round15_eval_manifest.json":
            "6433b5e445c8335ed996d9769fee8294f6d9c38914cde6e82b8c34c261840e1e",
        "research/jepa_applied_round16_eval.py":
            "b81f18b59d644d72f725fb035bb64464a2d9fc93142fe526d6f616cf71bc8447",
        "research/jepa_applied_round16_skill_fallback.py":
            "ccdb273b6c15ddf4f5f815871acfcb8dcbb721ba54ff7209e993794b6954f4ce",
        "research/jepa_applied_round16_aggregate.py":
            "3e7e47affe98eacbb2d060067b564fdcf144eff425e8f4bf61eb1bf7cb3557ba",
        "research/jepa_applied_round16_eval_manifest.json":
            "77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb",
        "research/jepa_applied_round16_e12_prompt_hashes.json":
            "f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb",
    }
    for rel, want in frozen_pins.items():
        assert _lf_sha(ROOT / rel) == want, f"frozen file changed: {rel}"
    # Protocol terms / no-claim / exact gate thresholds recorded in prereg.
    for term in (
            "20261236", "skills_v24_applied_round17_eval_v1",
            "50, 51, 52, 53, 54, 55, 56, 57, 58, 59",
            "ema_multi", "ema_multi_shuffled", "ema_single",
            "sigreg_only", "margin_aux",
            "0.996", "1,791,872", "1,561,216", "1,725,952", "65,920",
            "70 runs", "2.262", "t_{0.975,9}", "+0.02", "-0.02",
            "target view uninformative", "TIER1_ONLY", "TIER2_ONLY",
            "consumed", "no claim", "No product", "E12", "E13"):
        assert term in text, f"prereg missing term {term!r}"
