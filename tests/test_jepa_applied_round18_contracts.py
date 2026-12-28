"""CPU contract tests for Applied Round18 FSV-JEPA (frozen solution-view JEPA).

Covers frozen protocol (6 arms, seeds 60-69, E14 seed 20261237, dense-CE
teacher decoder-query outcome target, no EMA, frozen target 1,725,952 params,
trainable 1,791,872 / controls 1,725,952), teacher checkpoint loading/no RNG,
gold-view isolation, z_0 causality, manual loss equivalence, padding
invariance, frozen target weights/optimizer exclusion, checkpoint round-trip,
2-step CPU smoke, evaluator schemas, E14 manifest/pins/regen/zero overlap with
E1-E13, aggregate gates including G1/Tier1/Tier2 and teacher provenance,
synthetic 60-run end-to-end bundle, driver/bundle pins and prereg pins.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import re
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round18_skill_fallback as r18  # noqa: E402
import jepa_applied_round18_eval as r18eval  # noqa: E402
import jepa_applied_round18_aggregate as r18agg  # noqa: E402
import jepa_applied_round18_driver as r18driver  # noqa: E402
import jepa_applied_round18_bundle as r18bundle  # noqa: E402
import jepa_applied_round1_skill_fallback as fb  # noqa: E402
import jepa_applied_round14_skill_fallback as r14  # noqa: E402

DATA = ROOT / "data"
E14_MANIFEST = ROOT / "research" / "jepa_applied_round18_eval_manifest.json"
E14_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round18_e14_prompt_hashes.json")
E13_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round17_e13_prompt_hashes.json")
PREREG = ROOT / "docs" / "JEPA_APPLIED_ROUND18_PREREG.md"
PREFLIGHT = ROOT / "research" / "results" / (
    "jepa_applied_round18_preflight.json")


def _lf_sha(path):
    return hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _args(arm="sol_teacher", seed=60, extra=None):
    argv = ["--arm", arm, "--seed", str(seed)]
    if extra:
        argv += list(extra)
    return r18.build_parser().parse_args(argv)


def _cfg(arm="sol_teacher", seed=60, extra=None):
    return r18.config_from_args(_args(arm, seed, extra))


def _shared_param_items(model):
    items = {}
    for name, p in model.named_parameters():
        if name.startswith("target_trunk.") or name.startswith("jepa_"):
            continue
        items[name] = p.detach().clone()
    return items


@pytest.fixture(scope="module")
def dense_ckpt(tmp_path_factory):
    """Differentiated same-seed ce_dense checkpoint fixture."""
    root = tmp_path_factory.mktemp("r18_dense")
    seed = 60
    torch.manual_seed(seed)
    cfg = _cfg("ce_dense", seed)
    model = r18.round18_build_model("ce_dense", cfg, seed=seed)
    with torch.no_grad():
        model.encoder.tok.weight.add_(0.0005)
        model.cell[0].bias.add_(0.002)
    model.online_trunk_sha256 = r18.module_trunk_sha256(model)
    path = root / f"model_ce_dense_s{seed}.pt"
    r18.save_round18_checkpoint(model, "ce_dense", seed, cfg, str(path))
    trunk_sd = r18._trunk_subset(model.state_dict())
    return {
        "path": path,
        "seed": seed,
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "trunk_sha256": r18.trunk_state_dict_sha256(trunk_sd),
        "model": model,
    }


@pytest.fixture(scope="module")
def data_bundle():
    tokenizer = fb.load_tokenizer(DATA)
    raw_splits, _ = fb.load_split_data(
        DATA, tokenizer, expected_source_shas=fb.SOURCE_SHAS_EXPECTED)
    rows = (raw_splits["train"]["arith"][:12]
            + raw_splits["train"]["date"][:12])
    examples = fb.prepare_rows(rows, tokenizer)
    return {"tokenizer": tokenizer, "examples": examples,
            "raw_splits": raw_splits}


def _model(arm, seed, dense_ckpt):
    torch.manual_seed(int(seed))
    path = str(dense_ckpt["path"]) if arm in r18.ROUND18_TARGET_ARMS else None
    return r18.round18_build_model(
        arm, _cfg(arm, seed), dense_teacher_checkpoint=path, seed=seed)


def _small_batch(examples, n_arith=4, n_date=4):
    arith = [ex for ex in examples if ex["skill"] == "arith"][:n_arith]
    date = [ex for ex in examples if ex["skill"] == "date"][:n_date]
    return r18.round18_collate_executor(arith + date,
                                        device=torch.device("cpu"))


def test_round18_constants_and_frozen_protocol():
    assert r18.ROUND18_ROUND == 18
    assert r18.ROUND18_SCHEME == "jepa_applied_round18_fsv_teacher"
    assert r18.ROUND18_STEPS == 32000
    assert r18.ROUND18_DIM == 128
    assert r18.ROUND18_JEPA_TARGET == "solution_teacher"
    assert r18.ROUND18_TARGET_STATE == "decoder_query_outcome"
    assert r18.ROUND18_JEPA_WEIGHT == 2.0
    assert r18.ROUND18_SIGREG_WEIGHT == 0.1
    assert r18.ROUND18_MARGIN_AUX_WEIGHT == 0.2
    assert r18.ROUND18_JEPA_PREDICTOR_LAYERS == 2
    assert r18.ROUND18_JEPA_PREDICTOR_RESIDUAL is False
    assert r18.ROUND18_SHARED_PARAMS == 1725952
    assert r18.ROUND18_PREDICTOR_PARAMS == 65920
    assert r18.ROUND18_TRUNK_PARAMS == 1725952
    assert r18.ROUND18_PARAMS == 1791872
    assert r18.ROUND18_CONTROL_PARAMS == 1725952
    assert r18.ROUND18_TARGET_STATE_PARAMS == 3517824
    assert r18.ROUND18_SEEDS == (60, 61, 62, 63, 64, 65, 66, 67, 68, 69)
    assert r18.ROUND18_ARMS == (
        "ce_final", "ce_dense", "sigreg_only", "margin_aux",
        "sol_teacher", "masked_teacher")
    assert r18.ROUND18_PRIMARY_ARM == "sol_teacher"
    assert r18.ROUND18_TARGET_ARMS == ("sol_teacher", "masked_teacher")
    assert not hasattr(r18, "ROUND18_EMA_ARMS")
    assert not hasattr(r18, "ema_update_target_trunk")
    assert r18.ROUND18_E14_SPLIT_VERSION == (
        "skills_v24_applied_round18_eval_v1")
    assert r18.ROUND18_E14_SPLIT_SEED == 20261237
    assert r18.PROBE_FOLDS == 5
    assert r18.PROBE_RIDGE_LAMBDA == 1.0
    assert r18.PROBE_INFORMATIVE_THRESHOLD == 0.50
    assert r18agg.ROUND == 18
    assert r18agg.SEEDS == r18.ROUND18_SEEDS
    assert r18agg.ARMS == r18.ROUND18_ARMS
    assert r18agg.PRIMARY_ARM == "sol_teacher"
    assert r18agg.TARGET_ARMS == r18.ROUND18_TARGET_ARMS
    assert r18agg.TIER2_COMPARATORS == (
        "sigreg_only", "margin_aux", "masked_teacher")
    assert r18agg.T_CRIT_975_DF9 == 2.262
    assert r18agg.N_SEEDS == 10
    assert r18agg.EXPECTED_EVAL_SHA == (
        "bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a")
    assert r18agg.EXPECTED_MANIFEST_SHA == (
        "2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d")
    assert r18agg.EXPECTED_CONFIG["jepa_target"] == "solution_teacher"
    assert "target_ema_decay" not in r18agg.EXPECTED_CONFIG
    assert r18agg.LOSS_PART_KEYS["sol_teacher"] == (
        "ce", "align", "sigreg_h", "sigreg_p", "sigreg")
    assert set(r18agg.LOSS_PART_KEYS) == set(r18.ROUND18_ARMS)


def test_round18_config_guards_and_r14_control_recipe():
    for arm in r18.ROUND18_ARMS:
        cfg = _cfg(arm, 60)
        assert cfg["arm"] == arm
        assert cfg["jepa_target"] == "solution_teacher"
        assert cfg["jepa_weight"] == 2.0
        assert cfg["sigreg_weight"] == 0.1
        assert cfg["margin_aux_weight"] == 0.2
        assert cfg["margin_aux_target"] == 1.0
        assert cfg["ema_decay"] == 0.99
        assert "target_ema_decay" not in cfg
        assert cfg["steps"] == 32000 and cfg["batch"] == 64
        assert cfg["dim"] == 128
        assert not cfg.get("jepa_predictor_residual", False)
        for key, want in r18agg.EXPECTED_CONFIG.items():
            assert cfg[key] == want, f"config {key} mismatch"
    for bad_seed in (0, 30, 50, 59, 70):
        with pytest.raises(SystemExit):
            r18.config_from_args(_args("sol_teacher", bad_seed))
    for extra in (["--jepa-weight", "3.0"], ["--sigreg-weight", "0.2"],
                  ["--margin-aux-weight", "0.1"],
                  ["--jepa-predictor-residual"],
                  ["--jepa-target", "teacher"]):
        with pytest.raises(SystemExit):
            r18.config_from_args(_args("sol_teacher", 60, extra))
    with pytest.raises(SystemExit):
        r18.config_from_args(_args("unknown_arm", 60))
    parser = r18.build_parser()
    args = parser.parse_args([])
    assert args.arm == "sol_teacher"
    assert Path(args.eval_manifest) == r18eval.E14_MANIFEST_PATH
    assert args.dense_teacher_checkpoint == ""
    assert not hasattr(args, "target_ema_decay")
    r14_args = r14.build_parser().parse_args(
        ["--model", "rolece_final", "--seed", "30"])
    base = r14.config_from_args(r14_args)
    cfg = _cfg("ce_final", 60)
    added = {"arm", "margin_aux_weight", "margin_aux_target"}
    for key in set(base) & set(cfg):
        if key == "jepa_target":
            continue
        assert cfg[key] == base[key], f"control config drift at {key}"
    assert base["jepa_target"] == "teacher"
    assert base["jepa_aux_nonfinal_weight"] == 0.0
    assert set(cfg) - set(base) == added


def test_round18_model_params_structure_init_parity_and_teacher_load(
        dense_ckpt):
    shared_ref = None
    dense_state = dense_ckpt["model"].state_dict()
    for arm in r18.ROUND18_ARMS:
        model = _model(arm, 60, dense_ckpt)
        trainable = sum(p.numel() for p in model.parameters()
                        if p.requires_grad)
        frozen = sum(p.numel() for p in model.parameters()
                     if not p.requires_grad)
        assert trainable == r18.ROUND18_ARM_TRAINABLE_PARAMS[arm]
        assert frozen == r18.ROUND18_ARM_FROZEN_TARGET_PARAMS[arm]
        assert model.arm == arm
        assert model.model_name == r18.ROUND18_ARM_MODEL[arm]
        assert not hasattr(model, "jepa_rollout")
        assert not hasattr(model, "jepa_role_embed")
        assert not hasattr(model, "target_encoder")
        breakdown = r18.round18_param_breakdown(model)
        assert sum(breakdown["trainable"].values()) == trainable
        assert sum(breakdown["frozen"].values()) == frozen
        if arm in r18.ROUND18_TARGET_ARMS:
            assert trainable == 1791872 and frozen == 1725952
            assert trainable + frozen == 3517824
            assert breakdown["trainable"]["jepa_predictor"] == 65920
            assert breakdown["frozen"] == {"target_trunk": 1725952}
            trunk = model.target_trunk
            assert isinstance(trunk, r18.FrozenTeacherTrunk)
            assert set(trunk._modules) == {
                "encoder", "cell", "ln", "dec_cell", "dec_ln"}
            assert sum(p.numel() for p in trunk.parameters()) == 1725952
            assert all(not p.requires_grad for p in trunk.parameters())
            assert trunk.training is False
            # Loaded target weights equal dense checkpoint, not just online.
            tsd = trunk.state_dict()
            for key in tsd:
                assert torch.equal(tsd[key], dense_state[key]), (arm, key)
            assert not torch.equal(
                trunk.encoder.tok.weight, model.encoder.tok.weight)
            assert model.dense_teacher_checkpoint_sha256 == (
                dense_ckpt["file_sha256"])
            assert model.target_trunk_sha256 == dense_ckpt["trunk_sha256"]
            assert model.dense_teacher_trunk_sha256 == (
                dense_ckpt["trunk_sha256"])
        else:
            assert trainable == 1725952 and frozen == 0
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
    cfg = _cfg("sol_teacher", 60)
    for kwargs in (
        {"jepa_predictor_residual": True},
        {"jepa_target": "teacher"},
    ):
        with pytest.raises((ValueError, AssertionError)):
            r18.round18_build_model(
                "sol_teacher", dict(cfg, **kwargs),
                dense_teacher_checkpoint=str(dense_ckpt["path"]), seed=60)
    with pytest.raises((ValueError, AssertionError)):
        r18.round18_build_model("bogus", cfg)
    with pytest.raises((ValueError, AssertionError)):
        r18.round18_build_model("sol_teacher", cfg,
                                dense_teacher_checkpoint=None, seed=60)
    with pytest.raises((ValueError, AssertionError)):
        r18.round18_build_model("sol_teacher", cfg,
                                dense_teacher_checkpoint=str(
                                    dense_ckpt["path"]), seed=61)
    # Wrong teaching checkpoint is rejected fail-closed.
    bad_model = copy.deepcopy(dense_ckpt["model"])
    bad_model.arm = "ce_final"
    bad_path = dense_ckpt["path"].parent / "bad_teacher.pt"
    r18.save_round18_checkpoint(
        bad_model, "ce_dense", 60, _cfg("ce_dense", 60), str(bad_path))
    data = torch.load(str(bad_path), map_location="cpu", weights_only=False)
    data["arm"] = "ce_final"
    torch.save(data, str(bad_path))
    with pytest.raises((ValueError, AssertionError)):
        r18.load_dense_teacher_checkpoint(bad_path, require_round18=True,
                                          expected_seed=60)


def test_round18_target_views_formula_causality_and_guards(
        data_bundle, dense_ckpt):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    model = _model("sol_teacher", 60, dense_ckpt)
    with torch.no_grad():
        z = r18.target_view_states(model, batch, device)
    trunk = model.target_trunk
    # Manual hidden recurrence + decoder-query outcome formula.
    with torch.no_grad():
        p_ids = batch["prompt_ids"].to(device)
        p_mask = batch["prompt_mask"].to(device)
        g_ids = batch["gold_ids"].to(device)
        g_mask = batch["gold_mask"].to(device)
        B, S = g_ids.shape[:2]
        h = trunk.encoder.encode_tokens(p_ids, p_mask)
        u = trunk.encoder.encode_tokens(
            g_ids.reshape(B * S, -1),
            g_mask.reshape(B * S, -1)).reshape(B, S, -1)
        outs, queries = [], []
        for t in range(S):
            h = trunk.ln(h + trunk.cell(torch.cat([h, u[:, t]], dim=-1)))
            outs.append(h)
            emb = trunk.encoder.tok(torch.full(
                (B,), fb.BOS_ID, dtype=torch.long, device=device))
            queries.append(trunk.dec_ln(
                h + trunk.dec_cell(torch.cat([h, emb], dim=-1))))
        manual_h = torch.stack(outs, dim=1)
        manual_q = torch.stack(queries, dim=1)
    assert torch.allclose(z, manual_q, atol=1e-6, rtol=0)
    assert torch.allclose(
        trunk.forward_hidden(p_ids, p_mask, g_ids, g_mask),
        manual_h, atol=1e-6, rtol=0)
    # First-token tied readout from query equals trunk decoder state.
    with torch.no_grad():
        logits_first = trunk.outcome_query(manual_h)[:, 0] @ (
            trunk.encoder.tok.weight.T)
        assert logits_first.shape == (B, 8193)
    # Future gold step does not affect z_0 (step causality).
    altered = {k: v.clone() if torch.is_tensor(v) else v
               for k, v in batch.items()}
    altered["gold_ids"][:, 1, :] = torch.randint(
        3, 8000, altered["gold_ids"][:, 1, :].shape,
        generator=torch.Generator().manual_seed(11))
    with torch.no_grad():
        z2 = r18.target_view_states(model, altered, device)
    assert torch.equal(z[:, 0, :], z2[:, 0, :])
    assert not torch.equal(z[:4, 1, :], z2[:4, 1, :])
    # Gold step 0 affects sol_teacher z_0.
    altered0 = {k: v.clone() if torch.is_tensor(v) else v
                for k, v in batch.items()}
    altered0["gold_ids"][:, 0, :] = torch.randint(
        3, 8000, altered0["gold_ids"][:, 0, :].shape,
        generator=torch.Generator().manual_seed(12))
    with torch.no_grad():
        z3 = r18.target_view_states(model, altered0, device)
    assert not torch.equal(z[:, 0, :], z3[:, 0, :])
    # masked_teacher ignores gold entirely and equals its masked-view trunk.
    m_masked = _model("masked_teacher", 60, dense_ckpt)
    with torch.no_grad():
        zm = r18.target_view_states(m_masked, batch, device)
        zm2 = r18.target_view_states(m_masked, altered0, device)
    assert torch.equal(zm, zm2)
    assert not torch.equal(zm, z)
    # sol_teacher missing gold fails closed.
    no_gold = {k: v for k, v in batch.items()
               if k not in ("gold_ids", "gold_mask")}
    with pytest.raises(RuntimeError):
        r18.target_view_states(model, no_gold, device)


def test_round18_gold_isolation_loss_equivalence_padding_and_controls(
        data_bundle, dense_ckpt):
    examples = data_bundle["examples"]
    batch = _small_batch(examples, 4, 4)
    device = torch.device("cpu")
    altered = {k: v.clone() if torch.is_tensor(v) else v
               for k, v in batch.items()}
    altered["gold_ids"] = torch.randint(
        3, 8000, altered["gold_ids"].shape,
        generator=torch.Generator().manual_seed(7))
    # Controls unchanged vs frozen R14 loss; gold invariant.
    m_final = _model("ce_final", 60, dense_ckpt)
    lf, pf = r18.round18_compute_loss(m_final, batch, device)
    l14, p14 = r14.round14_compute_loss(
        m_final, batch, device, use_latent=False, dense_ce=False,
        sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(lf.detach(), l14.detach()) and pf == p14
    assert set(pf) == {"ce"}
    lf2, pf2 = r18.round18_compute_loss(m_final, altered, device)
    assert torch.equal(lf.detach(), lf2.detach()) and pf == pf2
    no_gold = {k: v for k, v in batch.items()
               if k not in ("gold_ids", "gold_mask")}
    lf3, _ = r18.round18_compute_loss(m_final, no_gold, device)
    assert torch.equal(lf.detach(), lf3.detach())
    m_dense = _model("ce_dense", 60, dense_ckpt)
    ld, pd = r18.round18_compute_loss(m_dense, batch, device)
    l14d, p14d = r14.round14_compute_loss(
        m_dense, batch, device, use_latent=False, dense_ce=True,
        sigreg_weight=0.1, jepa_weight=2.0)
    assert torch.equal(ld.detach(), l14d.detach()) and pd == p14d
    # sigreg_only / margin_aux unchanged definitions.
    m_sig = _model("sigreg_only", 60, dense_ckpt)
    ls, ps = r18.round18_compute_loss(m_sig, batch, device)
    assert set(ps) == {"ce", "sigreg"} and ps["sigreg"] >= 0.0
    m_mar = _model("margin_aux", 60, dense_ckpt)
    lm, pm = r18.round18_compute_loss(m_mar, batch, device)
    assert set(pm) == {"ce", "margin_aux"} and pm["margin_aux"] >= 0.0
    # masked_teacher: gold unused, including missing gold keys.
    m_masked = _model("masked_teacher", 60, dense_ckpt)
    lmk0, pmk0 = r18.round18_compute_loss(m_masked, batch, device)
    lmk1, pmk1 = r18.round18_compute_loss(m_masked, altered, device)
    lmk2, pmk2 = r18.round18_compute_loss(m_masked, no_gold, device)
    assert torch.equal(lmk0.detach(), lmk1.detach()) and pmk0 == pmk1
    assert torch.equal(lmk0.detach(), lmk2.detach()) and pmk0 == pmk2
    assert set(pmk0) == {"ce", "align", "sigreg_h", "sigreg_p", "sigreg"}
    # sol_teacher: online terms invariant to gold; align changes; manual loss.
    m_sol = _model("sol_teacher", 60, dense_ckpt)
    l0, p0 = r18.round18_compute_loss(m_sol, batch, device)
    l1, p1 = r18.round18_compute_loss(m_sol, altered, device)
    assert p0["ce"] == p1["ce"]
    assert p0["sigreg_h"] == p1["sigreg_h"]
    assert p0["sigreg_p"] == p1["sigreg_p"]
    assert p0["align"] != p1["align"]
    assert not torch.equal(l0.detach(), l1.detach())
    with pytest.raises(RuntimeError):
        r18.round18_compute_loss(m_sol, no_gold, device)
    with torch.no_grad():
        prompt_ids = batch["prompt_ids"].to(device)
        prompt_mask = batch["prompt_mask"].to(device)
        step_ids = batch["step_ids"].to(device)
        step_mask = batch["step_mask"].to(device)
        result_ids = batch["result_ids"].to(device)
        result_mask = batch["result_mask"].to(device)
        lengths = batch["lengths"].to(device)
        h_seq = m_sol.rollout(prompt_ids, prompt_mask, step_ids, step_mask)
        B, S = step_ids.shape[:2]
        valid = (torch.arange(S, device=device).unsqueeze(0)
                 < lengths.unsqueeze(1))
        h_valid = h_seq[valid]
        z_valid = r18.target_view_states(m_sol, batch, device)[valid]
        p_valid = m_sol.jepa_predictor(h_valid)
        manual_align = ((p_valid - z_valid) ** 2).mean(dim=-1).mean()
        manual_sig_h = fb.sigreg(h_valid)
        manual_sig_p = fb.sigreg(p_valid)
        rows = torch.arange(B, device=device)
        last = lengths - 1
        logits = m_sol.decode_logits(h_seq[rows, last],
                                     result_ids[rows, last])
        mask = result_mask[rows, last] > 0.5
        manual_ce = F.cross_entropy(logits[mask],
                                    result_ids[rows, last][mask])
        manual_total = (manual_ce + 2.0 * manual_align
                        + 0.1 * (manual_sig_h + manual_sig_p))
    assert abs(p0["align"] - float(manual_align)) < 1e-6
    assert abs(p0["sigreg_h"] - float(manual_sig_h)) < 1e-6
    assert abs(p0["sigreg_p"] - float(manual_sig_p)) < 1e-6
    assert torch.allclose(l0, manual_total, atol=1e-5, rtol=0)
    l0.backward()
    assert all(p.grad is None for p in m_sol.target_trunk.parameters())
    assert m_sol.jepa_predictor[0].weight.grad is not None
    # Padding invariance for all arms (mutate padded date step 1 fields).
    padded = {k: v.clone() if torch.is_tensor(v) else v
              for k, v in batch.items()}
    date_rows = [i for i, L in enumerate(batch["lengths"].tolist()) if L == 1]
    assert date_rows
    for row in date_rows:
        padded["step_ids"][row, 1, :] = torch.randint(
            3, 8000, padded["step_ids"][row, 1, :].shape,
            generator=torch.Generator().manual_seed(20 + row))
        padded["gold_ids"][row, 1, :] = torch.randint(
            3, 8000, padded["gold_ids"][row, 1, :].shape,
            generator=torch.Generator().manual_seed(40 + row))
        padded["result_ids"][row, 1, :] = 0
        padded["result_mask"][row, 1, :] = 0.0
    for arm in r18.ROUND18_ARMS:
        model = _model(arm, 60, dense_ckpt)
        la, pa = r18.round18_compute_loss(model, batch, device)
        lb, pb = r18.round18_compute_loss(model, padded, device)
        assert abs(float(la.detach()) - float(lb.detach())) < 1e-5, arm
        assert set(pa) == set(pb)


def test_round18_training_frozen_target_and_checkpoint_roundtrip(
        tmp_path, data_bundle, dense_ckpt):
    examples = data_bundle["examples"][:2] + data_bundle["examples"][12:14]
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    cfg = _cfg("sol_teacher", 60, ["--steps", "1", "--batch", "4",
                                   "--log-every", "1"])
    torch.manual_seed(60)
    init_model = r18.round18_build_model(
        "sol_teacher", _cfg("sol_teacher", 60),
        dense_teacher_checkpoint=str(dense_ckpt["path"]), seed=60)
    init_target = {k: v.detach().clone()
                   for k, v in init_model.target_trunk.state_dict().items()}
    init_online_sha = r18.module_trunk_sha256(init_model)
    grad_enabled_seen = []
    orig_forward = r18.FrozenTeacherTrunk.forward

    def _hooked(self, *args, **kwargs):
        grad_enabled_seen.append(torch.is_grad_enabled())
        assert self.training is False
        return orig_forward(self, *args, **kwargs)
    r18.FrozenTeacherTrunk.forward = _hooked
    try:
        model, params, trainable, elapsed, parts, log = (
            r18.train_round18_model(
                "sol_teacher", 60, cfg, examples, tokenizer, device,
                log_every=1,
                dense_teacher_checkpoint=str(dense_ckpt["path"])))
    finally:
        r18.FrozenTeacherTrunk.forward = orig_forward
    assert grad_enabled_seen and not any(grad_enabled_seen)
    assert model.target_trunk.training is False
    for k, v in model.target_trunk.state_dict().items():
        assert torch.equal(v, init_target[k]), f"target changed {k}"
    info = model.round18_info
    assert params == trainable == 1791872
    assert info["optimizer_numel"] == 1791872
    assert info["frozen_target_params"] == 1725952
    assert info["total_state_params"] == 3517824
    assert info["target_tensors_in_optimizer"] == 0
    assert info["target_grad_none_after_train"] is True
    assert info["ema_updates"] == 0 and info["ema_expected_updates"] == 0
    assert info["target_updates"] == 0 and info["target_expected_updates"] == 0
    assert info["dense_teacher_checkpoint_sha256"] == dense_ckpt["file_sha256"]
    assert info["target_trunk_sha256"] == dense_ckpt["trunk_sha256"]
    # Provenance must hash the post-training online trunk, not the init state.
    assert info["online_trunk_sha256"] == r18.module_trunk_sha256(model)
    assert info["online_trunk_sha256"] != init_online_sha
    trained_ckpt = tmp_path / "model_sol_trained.pt"
    r18.save_round18_checkpoint(model, "sol_teacher", 60, cfg,
                                str(trained_ckpt))
    _loaded_trained, trained_meta = r18.load_round18_checkpoint(
        trained_ckpt, device)
    assert trained_meta["online_trunk_sha256"] == info["online_trunk_sha256"]
    assert all(p.grad is None for p in model.target_trunk.parameters())
    assert log and log[-1]["step"] == 1
    assert set(parts) == {"ce", "align", "sigreg_h", "sigreg_p", "sigreg"}
    # Non-target trainer info.
    cfg_ce = _cfg("ce_final", 60, ["--steps", "1", "--batch", "4"])
    m_ce, p_ce, t_ce, _, parts_ce, _ = r18.train_round18_model(
        "ce_final", 60, cfg_ce, examples, tokenizer, device, log_every=0)
    assert p_ce == t_ce == 1725952
    assert m_ce.round18_info["frozen_target_params"] == 0
    assert m_ce.round18_info["ema_updates"] == 0
    assert m_ce.round18_info["target_updates"] == 0
    assert set(parts_ce) == {"ce"}
    # Checkpoint round-trip all arms.
    for arm in r18.ROUND18_ARMS:
        m = _model(arm, 60, dense_ckpt)
        if arm in r18.ROUND18_TARGET_ARMS:
            with torch.no_grad():
                m.target_trunk.cell[0].bias.add_(0.01)
                m.jepa_predictor[0].bias.add_(0.02)
            m.target_trunk_sha256 = r18.module_trunk_sha256(m.target_trunk)
            m.dense_teacher_trunk_sha256 = m.target_trunk_sha256
        path = tmp_path / f"model_{arm}.pt"
        r18.save_round18_checkpoint(m, arm, 60, _cfg(arm, 60), str(path))
        loaded, data = r18.load_round18_checkpoint(path, device)
        assert data["round"] == 18 and data["scheme"] == r18.ROUND18_SCHEME
        assert data["arm"] == arm and data["seed"] == 60
        assert data["target_state"] == r18.ROUND18_TARGET_STATE
        assert loaded.arm == arm
        sd0, sd1 = m.state_dict(), loaded.state_dict()
        assert set(sd0) == set(sd1)
        for key in sd0:
            assert torch.equal(sd0[key], sd1[key]), (arm, key)
        assert loaded.training is False
        if arm in r18.ROUND18_TARGET_ARMS:
            assert loaded.target_trunk.training is False
            assert all(not p.requires_grad
                       for p in loaded.target_trunk.parameters())
            loaded2, _ = r18.load_round18_checkpoint(
                path, device,
                dense_teacher_checkpoint=str(dense_ckpt["path"]))
            assert torch.equal(loaded2.target_trunk.cell[0].bias,
                               m.target_trunk.cell[0].bias)
        bad = torch.load(str(path), map_location="cpu", weights_only=False)
        bad["round"] = 17
        bad_path = tmp_path / f"bad_round_{arm}.pt"
        torch.save(bad, str(bad_path))
        with pytest.raises(SystemExit):
            r18.load_round18_checkpoint(bad_path, device)
        if arm in r18.ROUND18_TARGET_ARMS:
            bad = torch.load(str(path), map_location="cpu",
                             weights_only=False)
            bad["target_trunk_sha256"] = "0" * 64
            bad_path = tmp_path / f"bad_sha_{arm}.pt"
            torch.save(bad, str(bad_path))
            with pytest.raises(SystemExit):
                r18.load_round18_checkpoint(bad_path, device)


def test_round18_hooks_and_two_step_cpu_smoke_all_arms(data_bundle,
                                                        dense_ckpt):
    old = (fb.build_model, fb.compute_loss, fb.collate_executor)
    ckpt = str(dense_ckpt["path"])
    with r18.round18_r1_hooks(dense_teacher_checkpoint=ckpt, seed=60):
        assert fb.compute_loss is r18.round18_compute_loss
        assert fb.collate_executor is r18.round18_collate_executor
        assert fb.build_model is not old[0]
    assert (fb.build_model, fb.compute_loss, fb.collate_executor) == old
    examples = data_bundle["examples"][:2] + data_bundle["examples"][12:14]
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    lrs = []
    for arm in r18.ROUND18_ARMS:
        cfg = _cfg(arm, 60, ["--steps", "2", "--batch", "4",
                             "--log-every", "1"])
        path = ckpt if arm in r18.ROUND18_TARGET_ARMS else None
        model, params, trainable, elapsed, parts, log = (
            r18.train_round18_model(
                arm, 60, cfg, examples, tokenizer, device, log_every=1,
                dense_teacher_checkpoint=path))
        assert params == trainable == r18.ROUND18_ARM_TRAINABLE_PARAMS[arm]
        assert len(log) == 2 and [e["step"] for e in log] == [1, 2]
        assert set(parts) == set(r18agg.LOSS_PART_KEYS[arm])
        assert all(float(v) >= 0.0 and torch.isfinite(torch.tensor(float(v)))
                   for v in parts.values())
        info = model.round18_info
        is_target = arm in r18.ROUND18_TARGET_ARMS
        assert info["optimizer_numel"] == (
            r18.ROUND18_ARM_TRAINABLE_PARAMS[arm])
        assert info["frozen_target_params"] == (
            1725952 if is_target else 0)
        assert info["total_state_params"] == (
            3517824 if is_target else 1725952)
        assert info["target_tensors_in_optimizer"] == 0
        assert info["target_grad_none_after_train"] is True
        assert info["ema_updates"] == 0 and info["target_updates"] == 0
        if is_target:
            assert model.target_trunk_sha256 == dense_ckpt["trunk_sha256"]
            # Target frozen, online online updated => weights differ.
            assert not torch.equal(
                model.target_trunk.encoder.tok.weight,
                model.encoder.tok.weight)
        lrs.append([entry["lr"] for entry in log])
    assert all(seq == lrs[0] for seq in lrs)
    captured = {}
    orig_loss = r18.round18_compute_loss
    for arm in ("ce_final", "sol_teacher", "masked_teacher"):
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
        r18.round18_compute_loss = wrapper
        try:
            cfg = _cfg(arm, 60, ["--steps", "1", "--batch", "4"])
            r18.train_round18_model(
                arm, 60, cfg, examples, tokenizer, device, log_every=0,
                dense_teacher_checkpoint=(
                    ckpt if arm in r18.ROUND18_TARGET_ARMS else None))
        finally:
            r18.round18_compute_loss = orig_loss
        captured[arm] = seen[0]
    for arm in ("sol_teacher", "masked_teacher"):
        for key in captured["ce_final"]:
            assert torch.equal(captured[arm][key],
                               captured["ce_final"][key]), (arm, key)


def test_round18_evaluator_metrics_schema_probes_and_probability_guards(
        data_bundle, dense_ckpt):
    examples = data_bundle["examples"][:12] + data_bundle["examples"][12:24]
    tokenizer = data_bundle["tokenizer"]
    device = torch.device("cpu")
    expected_top = {
        "families", "collapse", "latent_metrics", "latent_health",
        "calibration", "probes", "arithmetic_error_decomposition",
    }
    for arm, view in (("ce_final", None), ("sol_teacher", "gold_solution"),
                      ("masked_teacher", "masked_context")):
        model = _model(arm, 60, dense_ckpt)
        rep = r18.evaluate_round18_examples(
            model, arm, examples, tokenizer, device, batch_size=8,
            max_new_tokens=2, collect_collapse=True)
        assert set(rep) == expected_top
        assert set(rep["families"]) == {"arith", "date"}
        for family in ("arith", "date"):
            bucket = rep["families"][family]
            assert bucket["total"] == 12 and len(bucket["rows"]) == 12
            for key in ("exact", "exact_rate", "extracted",
                        "extraction_rate", "verifier_pass_rate",
                        "by_template", "rows"):
                assert key in bucket
        assert set(rep["latent_metrics"]) == {"h_V", "z_V", "p_V"}
        assert rep["latent_metrics"]["h_V"] is not None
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
            assert cal["n_sequences"] == n_seq
            assert len(cal["ece_sequence_bins"]) == 10
            assert sum(b["count"] for b in cal["ece_sequence_bins"]) == n_seq
            assert 0.0 <= cal["ece_sequence"] <= 1.0
            assert 0.0 <= cal["brier_token"] <= 1.0
        p = rep["probes"]["arith_step0"]
        assert p["n"] == 12 and p["online_h0"] is not None
        if arm == "ce_final":
            assert p["target_z0"] is None
            assert p["target_probe_label"] == "not_applicable"
            assert p["target_view"] is None
        else:
            assert p["target_z0"] is not None
            assert p["target_view"] == view
            assert p["target_probe_label"] in (
                "informative", "weakly informative",
                "target view uninformative")
            assert p["target_probe_informative"] is (
                p["target_probe_label"] == "informative")
        ed = rep["arithmetic_error_decomposition"]
        assert ed["total_rows"] == 12
        assert sum(ed["counts"].values()) == ed["total_errors"]
        assert ed["total_errors"] == 12 - rep["families"]["arith"]["exact"]
    # Ridge probe determinism / ECE / error decomposition function checks.
    feats = torch.randn(20, 4, generator=torch.Generator().manual_seed(3))
    y = torch.arange(20, dtype=torch.float64) % 3
    ids = [f"id-{i}" for i in range(20)]
    p1 = r18.ridge_probe_cv(feats, y, ids)
    p2 = r18.ridge_probe_cv(feats.clone(), y.clone(), list(ids))
    assert p1 == p2 and p1["n_folds"] == 5
    ece = r18.ece_equal_mass(
        [{"id": str(i), "confidence": 0.9, "correct": 1.0}
         for i in range(20)], 10)
    assert len(ece["bins"]) == 10 and 0.0 <= ece["ece"] <= 1.0
    assert r18._classify_arith_error("11", 12, "2 x 6", 12) == "plus_minus_1"
    assert r18._classify_arith_error("bad", 12, "2 x 6", 12) == (
        "non_integer_or_missing")
    # Shape / finite guards on target outcome query.
    trunk = _model("sol_teacher", 60, dense_ckpt).target_trunk
    with pytest.raises(ValueError):
        trunk.forward_hidden(torch.zeros(2, 3, dtype=torch.long),
                             torch.ones(2, 3), torch.zeros(2, dtype=torch.long),
                             torch.ones(2, 3))
    hidden = torch.zeros(2, 1, 128)
    q = trunk.outcome_query(hidden)
    assert q.shape == hidden.shape and bool(torch.isfinite(q).all())


def test_round18_main_diagnostic_run_fields(tmp_path, monkeypatch,
                                            dense_ckpt):
    model_path = tmp_path / "model_sol_teacher_s60.pt"
    out_path = tmp_path / "run_sol_teacher_s60.json"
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

    monkeypatch.setattr(r18.fb, "load_tokenizer", lambda data_dir: _StubTok())
    monkeypatch.setattr(
        r18.fb, "load_split_data",
        lambda data_dir, tokenizer, expected_source_shas=None: (
            {}, dict(r18.fb.SOURCE_SHAS_EXPECTED)))
    monkeypatch.setattr(
        r18.r14, "load_aug_manifest",
        lambda path: (
            {"canonical_sha256": "c" * 64, "rows_sha256": "d" * 64},
            r18.EXPECTED_AUG_MANIFEST_SHA))
    monkeypatch.setattr(
        r18.r14, "generate_raw_augmentation",
        lambda raw_splits, n_arith, n_date: {})
    monkeypatch.setattr(r18.r14, "verify_augmentation", lambda *a, **k: None)
    monkeypatch.setattr(
        r18.r14, "build_train_examples",
        lambda raw_splits, tokenizer, raw_aug: (
            [dict(ex) for ex in examples], 2, 0))
    monkeypatch.setattr(r18.fb, "resolve_device",
                        lambda name: torch.device("cpu"))
    captured = {}

    def fake_train(arm, seed, config, exs, tokenizer, device, log_every=0,
                   dense_teacher_checkpoint=None):
        captured["steps"] = int(config["steps"])
        captured["arm"] = arm
        captured["ckpt"] = dense_teacher_checkpoint
        m = r18.round18_build_model(
            arm, config, dense_teacher_checkpoint=dense_teacher_checkpoint,
            seed=seed)
        is_target = arm in r18.ROUND18_TARGET_ARMS
        params = r18.ROUND18_ARM_TRAINABLE_PARAMS[arm]
        frozen = r18.ROUND18_ARM_FROZEN_TARGET_PARAMS[arm]
        m.round18_info = {
            "optimizer_numel": params,
            "optimizer_tensors": 10,
            "trainable_params": params,
            "frozen_target_params": frozen,
            "total_state_params": params + frozen,
            "target_tensors_in_optimizer": 0,
            "target_grad_none_after_train": True,
            "ema_updates": 0, "ema_expected_updates": 0,
            "target_updates": 0, "target_expected_updates": 0,
            "dense_teacher_checkpoint_sha256": str(getattr(
                m, "dense_teacher_checkpoint_sha256", "")),
            "dense_teacher_trunk_sha256": str(getattr(
                m, "dense_teacher_trunk_sha256", "")),
            "target_trunk_sha256": str(getattr(
                m, "target_trunk_sha256", "")),
            "online_trunk_sha256": str(getattr(
                m, "online_trunk_sha256", "")),
        }
        parts = {key: 0.1 for key in r18agg.LOSS_PART_KEYS[arm]}
        return m, params, params, 0.1, parts, [
            {"step": int(config["steps"]), "parts": parts}]

    monkeypatch.setattr(r18, "train_round18_model", fake_train)
    rc = r18.main([
        "--arm", "sol_teacher", "--seed", "60", "--steps", "32000",
        "--device", "cpu", "--log-every", "250", "--eval-manifest", "",
        "--dense-teacher-checkpoint", str(dense_ckpt["path"]),
        "--save-model", str(model_path), "--out", str(out_path)])
    assert rc == 0
    assert captured == {
        "steps": 32000, "arm": "sol_teacher",
        "ckpt": str(dense_ckpt["path"])}
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["round"] == 18 and data["scheme"] == r18.ROUND18_SCHEME
    assert data["arm"] == "sol_teacher"
    assert data["model"] == "rolejepa_final"
    assert data["target_state"] == "decoder_query_outcome"
    assert data["jepa_target"] == "solution_teacher"
    assert data["params"] == 1791872 and data["trainable"] == 1791872
    assert data["frozen_target_params"] == 1725952
    assert data["total_state_params"] == 3517824
    assert data["param_breakdown"]["frozen"] == {"target_trunk": 1725952}
    assert data["dense_teacher_checkpoint_sha256"] == (
        dense_ckpt["file_sha256"])
    assert data["target_trunk_sha256"] == dense_ckpt["trunk_sha256"]
    assert data["target_updates"] == 0
    assert data["optimizer_audit"]["ema_updates"] == 0
    assert data["diagnostic"] is True and data["frozen_eval"] is False
    loaded, ckpt = r18.load_round18_checkpoint(model_path,
                                               torch.device("cpu"))
    assert ckpt["arm"] == "sol_teacher"
    # Control arm rejects dense-teacher flag; target arm requires it.
    with pytest.raises(SystemExit):
        r18.main(["--arm", "ce_final", "--seed", "60", "--steps", "2",
                  "--device", "cpu", "--eval-manifest", "",
                  "--dense-teacher-checkpoint", str(dense_ckpt["path"])])
    with pytest.raises(SystemExit):
        r18.main(["--arm", "sol_teacher", "--seed", "60", "--steps", "2",
                  "--device", "cpu", "--eval-manifest", ""])


@pytest.fixture(scope="module")
def e14_setup():
    manifest = json.loads(E14_MANIFEST.read_text(encoding="utf-8"))
    prompt_hashes = json.loads(
        E14_PROMPT_HASHES.read_text(encoding="utf-8"))
    verified = r18eval.verify_e14_manifest(manifest, DATA)
    return {"manifest": manifest, "prompt_hashes": prompt_hashes,
            "verified": verified}


def test_e14_manifest_pins_counts_audit_zero_overlap_and_regeneration(
        e14_setup):
    m = e14_setup["manifest"]
    ph = e14_setup["prompt_hashes"]
    assert _lf_sha(E14_MANIFEST) == r18eval.EXPECTED_E14_MANIFEST_SHA
    assert hashlib.sha256(E14_MANIFEST.read_bytes()).hexdigest() == (
        r18eval.EXPECTED_E14_MANIFEST_SHA)
    assert r18agg.EXPECTED_MANIFEST_SHA == r18eval.EXPECTED_E14_MANIFEST_SHA
    assert r18agg.EXPECTED_EVAL_SHA == r18eval.EXPECTED_E14_CANONICAL_SHA
    assert m["round"] == 18 and m["name"] == "jepa_applied_round18_eval"
    assert m["split_version"] == "skills_v24_applied_round18_eval_v1"
    assert m["split_seed"] == 20261237 and m["seed"] == 20261237
    assert m["prereg"] == "docs/JEPA_APPLIED_ROUND18_PREREG.md"
    assert m["counts"]["arith_eval"] == 360
    assert m["counts"]["date_eval"] == 360
    assert m["counts"]["total"] == 720
    assert m["templates"]["arith_eval"] == {
        "a1": 46, "a2": 48, "a3": 46, "a4": 43,
        "a5": 44, "a6": 44, "a7": 45, "a8": 44}
    assert m["templates"]["date_eval"] == {
        "d1": 150, "d2": 152, "d3": 29, "d4": 29}
    for i in range(1, 14):
        assert m["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
        if i <= 13:
            assert m["split_audit"][f"product_e{i}_eval_rows"] == 720
    assert m["split_audit"]["overlap_with_source_train_dev_eval"] == 0
    assert m["split_audit"]["overlap_with_round5_aug"] == 0
    assert m["split_audit"]["overlap_with_legacy_round5_eval"] == 0
    assert m["split_audit"]["internal_prompt_overlap"] == 0
    assert m["split_audit"]["internal_id_overlap"] == 0
    assert m["split_audit"]["unique_prompt_total"] == 720
    assert m["split_audit"]["deterministic"] == {
        "checked": 720, "deterministic_handled": 0,
        "route_mismatches": 0, "ok": True}
    ref = m["provenance"]["e13_prompt_hashes_reference"]
    assert ref["path"] == "research/jepa_applied_round17_e13_prompt_hashes.json"
    assert ref["sha256"] == r18eval.E13_PROMPT_HASHES_SHA
    assert ref["source_manifest"] == (
        "research/jepa_applied_round17_eval_manifest.json")
    assert ref["source_manifest_sha256"] == r18eval.E13_SOURCE_MANIFEST_SHA
    assert ref["e13_canonical_sha256"] == r18eval.E13_CANONICAL_SHA
    helpers = m["provenance"]["helper_file_shas"]
    assert helpers["research/jepa_applied_round17_e13_prompt_hashes.json"] \
        == r18eval.E13_PROMPT_HASHES_SHA
    assert helpers["research/jepa_applied_round17_eval_manifest.json"] \
        == r18eval.E13_SOURCE_MANIFEST_SHA
    verified = e14_setup["verified"]
    assert verified["overlap"]["product_e13"] == 0
    assert verified["e14_manifest_verified"] is True
    assert verified["deterministic"] == m["split_audit"]["deterministic"]
    assert _lf_sha(E14_PROMPT_HASHES) == r18eval.E14_PROMPT_HASHES_SHA
    assert len(ph["families"]["arith"]) == 360
    assert len(ph["families"]["date"]) == 360
    assert set(ph) == {
        "e14_canonical_sha256", "families", "source_manifest",
        "source_manifest_sha256"}
    assert ph["source_manifest"] == r18eval.E14_MANIFEST_REL
    assert ph["source_manifest_sha256"] == (
        r18eval.EXPECTED_E14_MANIFEST_SHA)
    assert ph["e14_canonical_sha256"] == (
        r18eval.EXPECTED_E14_CANONICAL_SHA)
    e13 = json.loads(E13_PROMPT_HASHES.read_text(encoding="utf-8"))
    e14_hashes = set(ph["families"]["arith"]) | set(ph["families"]["date"])
    e13_hashes = set(e13["families"]["arith"]) | set(e13["families"]["date"])
    assert len(e14_hashes & e13_hashes) == 0
    assert len(e14_hashes) == len(e13_hashes) == 720
    # Deterministic byte-identical regeneration.
    regen, meta = r18eval.build_e14_manifest(DATA)
    assert r18eval.serialize_manifest(regen) == E14_MANIFEST.read_bytes()
    assert all(v == 0 for v in meta["overlap"].values())
    assert meta["deterministic"]["ok"] is True
    payload = r18eval.build_e14_prompt_hashes(
        regen, r18eval.EXPECTED_E14_MANIFEST_SHA)
    assert r18eval.serialize_prompt_hashes(payload) == (
        E14_PROMPT_HASHES.read_bytes())
    # Manifest tamper rejection.
    for mut in (
        lambda b: b["rows"]["arith"][0].__setitem__(
            "prompt", b["rows"]["arith"][1]["prompt"]),
        lambda b: b.__setitem__("canonical_eval_sha256", "0" * 64),
        lambda b: b["split_audit"].__setitem__(
            "overlap_with_product_e13_eval", 1),
        lambda b: b["provenance"]["e13_prompt_hashes_reference"].__setitem__(
            "sha256", "0" * 64),
        lambda b: b.__setitem__("round", 17),
        lambda b: b.__setitem__("prereg", "docs/JEPA_APPLIED_ROUND17_PREREG.md"),
    ):
        bad = copy.deepcopy(m)
        mut(bad)
        with pytest.raises(ValueError):
            r18eval.verify_e14_manifest(bad, DATA)


def test_trainer_e14_loader_and_manifest_rejection(data_bundle, tmp_path):
    tokenizer = data_bundle["tokenizer"]
    parser = r18.build_parser()
    args = parser.parse_args(["--arm", "sol_teacher", "--seed", "60"])
    assert Path(args.eval_manifest) == r18eval.E14_MANIFEST_PATH
    (manifest, manifest_sha, split_version, split_seed, eval_sha,
     eval_examples) = r18._load_optional_eval_examples(args, tokenizer)
    assert manifest_sha == r18eval.EXPECTED_E14_MANIFEST_SHA
    assert eval_sha == r18eval.EXPECTED_E14_CANONICAL_SHA
    assert split_version == "skills_v24_applied_round18_eval_v1"
    assert split_seed == 20261237
    assert manifest["name"] == "jepa_applied_round18_eval"
    assert len(eval_examples) == 720
    bad_path = tmp_path / "tampered_e14_manifest.json"
    bad = json.loads(E14_MANIFEST.read_text(encoding="utf-8"))
    bad["name"] = "tampered"
    bad_path.write_text(json.dumps(bad, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    bad_args = parser.parse_args([
        "--arm", "sol_teacher", "--seed", "60",
        "--eval-manifest", str(bad_path)])
    with pytest.raises(SystemExit):
        r18._load_optional_eval_examples(bad_args, tokenizer)


def test_aggregate_manifest_self_test_paired_stats_and_gates():
    manifest, problems = r18agg.verify_manifest(E14_MANIFEST)
    assert problems == []
    assert manifest is not None and manifest["round"] == 18
    assert manifest["name"] == "jepa_applied_round18_eval"
    bad = copy.deepcopy(manifest)
    bad["round"] = 17
    bad_path = E14_MANIFEST.parent.parent / "tmp_bad_r18_manifest.json"
    try:
        bad_path.write_text(json.dumps(bad), encoding="utf-8")
        _, problems = r18agg.verify_manifest(bad_path)
        assert problems
    finally:
        bad_path.unlink(missing_ok=True)
    report = r18agg.run_self_test()
    assert report["self_test"] == "ok"
    assert report["cases"]["pass"]["outcome"] == "PASS"
    assert report["cases"]["pass"]["gates"]["G1"] is True
    assert report["cases"]["tier1_only"]["outcome"] == "TIER1_ONLY"
    assert report["cases"]["tier2_only"]["outcome"] == "TIER2_ONLY"
    assert report["cases"]["no_go_margin"]["outcome"] == "NO-GO"
    assert report["cases"]["target_uninformative"]["outcome"] == "NO-GO"
    assert report["cases"]["g1_anchor_fail"]["gates"]["G1"] is False
    assert report["cases"]["g1_ceiling_fail"]["gates"]["G1"] is False
    st = r18agg.paired_diff_stats([0.6] * 10, [0.5] * 10)
    assert st["mean"] == 0.1 and st["sd"] == 0.0
    assert st["ci_lower"] == 0.1 and st["t_crit"] == 2.262
    with pytest.raises(ValueError):
        r18agg.paired_diff_stats([0.5], [0.4])
    runs = r18agg._synthetic_runs(
        0.60, 0.60, 0.45, 0.55, 0.55, 0.55, 0.45, 0.55)
    summary = r18agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, details = r18agg.compute_gates(summary)
    assert outcome == "PASS" and all(gates.values())
    assert details["T1a"]["comparison"] == "sol_teacher - ce_final (arith)"
    assert details["T1e"]["target_probe_label"] == "informative"
    cont = summary["matched_pair_contingency"][
        "sol_teacher_vs_ce_final"]["arith"]["counts"]
    assert cont["total"] == 3600
    # Strict > +.02 boundary fails at exactly .02.
    runs = r18agg._synthetic_runs(
        0.52, 0.60, 0.50, 0.55, 0.50, 0.55, 0.52, 0.55)
    summary = r18agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, _ = r18agg.compute_gates(summary)
    assert gates["T1a"] is False and outcome == "NO-GO"
    # Target probe near chance propagates label and fails Tier1(e).
    runs = r18agg._synthetic_runs(
        0.60, 0.60, 0.45, 0.55, 0.55, 0.55, 0.45, 0.55, target_acc=0.15)
    summary = r18agg.summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    gates, outcome, details = r18agg.compute_gates(summary)
    assert gates["T1e"] is False and gates["Tier1"] is False
    assert outcome == "TIER2_ONLY"
    assert details["T1e"]["target_probe_label"] == (
        "target view uninformative")


def _full_synthetic_run(arm, seed, arith_correct, date_correct, manifest):
    run = r18agg._synthetic_run(
        arm, round(arith_correct / 360, 4),
        round(date_correct / 360, 4), rows=False, seed=seed)
    for key, value in r18agg.EXPECTED_CONFIG.items():
        run[key] = value
    run["arm"] = arm
    run["model"] = r18.ROUND18_ARM_MODEL[arm]
    run["diagnostic"] = False
    run["frozen_eval"] = True
    run["eval_split"] = "eval"
    run["target_state"] = r18.ROUND18_TARGET_STATE
    run["split_version"] = r18agg.EXPECTED_SPLIT_VERSION
    run["split_seed"] = r18agg.EXPECTED_SPLIT_SEED
    run["eval_sha256"] = r18agg.EXPECTED_EVAL_SHA
    run["eval_canonical_sha256"] = r18agg.EXPECTED_EVAL_SHA
    run["eval_manifest"] = r18agg.EXPECTED_MANIFEST_REL
    run["eval_manifest_sha256"] = r18agg.EXPECTED_MANIFEST_SHA
    run["input_shas"] = dict(r18agg.EXPECTED_INPUT_SHAS)
    run["tokenizer_sha256"] = r18agg.EXPECTED_INPUT_SHAS["tokenizer"]
    run["params"] = r18agg.EXPECTED_TRAINABLE_PARAMS[arm]
    run["trainable"] = r18agg.EXPECTED_TRAINABLE_PARAMS[arm]
    run["frozen_target_params"] = r18agg.EXPECTED_FROZEN_TARGET_PARAMS[arm]
    run["total_state_params"] = r18agg.EXPECTED_TOTAL_STATE_PARAMS[arm]
    is_target = arm in r18agg.TARGET_ARMS
    run["dense_teacher_checkpoint_sha256"] = "a" * 64 if is_target else ""
    run["dense_teacher_trunk_sha256"] = "d" * 64 if is_target else ""
    run["target_trunk_sha256"] = "d" * 64 if is_target else ""
    run["trunk_sha256"] = "d" * 64
    run["target_updates"] = 0
    run["target_expected_updates"] = 0
    run["optimizer_audit"] = {
        "optimizer_numel": r18agg.EXPECTED_TRAINABLE_PARAMS[arm],
        "optimizer_tensors": 10,
        "target_tensors_in_optimizer": 0,
        "target_grad_none_after_train": True,
        "ema_updates": 0, "ema_expected_updates": 0,
        "target_updates": 0, "target_expected_updates": 0,
    }
    pb_trainable = {"shared": 1725952}
    if is_target:
        pb_trainable["jepa_predictor"] = 65920
    run["param_breakdown"] = {
        "trainable": pb_trainable,
        "frozen": {"target_trunk": 1725952} if is_target else {},
    }
    run["device"] = "cpu"
    run["load_seconds"] = 0.1
    run["steps_configured"] = 32000
    run["steps_completed"] = 32000
    run["saved_model_sha256"] = "a" * 64
    run["train_log"] = []
    run["last_loss_parts"] = {
        key: 0.0 for key in r18agg.LOSS_PART_KEYS[arm]}
    run["augmentation"] = {
        "version": r18agg.AUG_VERSION,
        "manifest_sha256": r18agg.EXPECTED_AUG_MANIFEST_SHA,
        "canonical_sha256": r18agg.EXPECTED_AUG_CANONICAL_SHA,
        "rows_sha256": dict(r18agg.EXPECTED_AUG_ROWS_SHA),
        **r18agg.EXPECTED_AUG_COUNTS,
        "date_template_rows": dict(r18agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
    }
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
        remaining = n_correct
        for tpl, count in sorted(tpl_counts.items()):
            take = min(remaining, count)
            by_template[tpl] = {
                "exact": take, "total": count, "extracted": count,
                "verifier_pass": count,
                "exact_rate": round(take / count, 4),
                "extraction_rate": 1.0, "verifier_pass_rate": 1.0,
            }
            remaining -= take
        run["families"][family] = {
            "exact": n_correct, "total": 360, "extracted": 360,
            "verifier_pass": 360, "by_template": by_template, "rows": rows,
            "exact_rate": round(n_correct / 360, 4),
            "extraction_rate": 1.0, "verifier_pass_rate": 1.0,
        }
    errors = 360 - arith_correct
    run["arithmetic_error_decomposition"] = {
        "total_rows": 360, "total_correct": arith_correct,
        "total_errors": errors,
        "error_rate": round(errors / 360, 6),
        "counts": {key: (errors if key == "other_integer" else 0)
                   for key in r18.ARITH_ERROR_CATEGORIES},
        "fractions_of_errors": {
            key: (1.0 if key == "other_integer" and errors else 0.0)
            for key in r18.ARITH_ERROR_CATEGORIES},
        "errors_by_template": {"other": errors},
        "priority": list(r18.ARITH_ERROR_CATEGORIES),
    }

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
    run["probes"]["arith_step0"]["target_view"] = {
        "masked_teacher": "masked_context",
        "sol_teacher": "gold_solution"}.get(arm)
    return run


def test_aggregate_end_to_end_synthetic_bundle_and_provenance(tmp_path):
    manifest = json.loads(E14_MANIFEST.read_text(encoding="utf-8"))
    art = tmp_path / "artifacts"
    art.mkdir()
    rates = {"sol_teacher": (216, 216), "ce_final": (180, 216),
             "ce_dense": (180, 216)}
    for arm in r18agg.ARMS:
        a_c, d_c = rates.get(arm, (180, 216))
        for seed in r18agg.SEEDS:
            run = _full_synthetic_run(arm, seed, a_c, d_c, manifest)
            (art / f"run_{arm}_s{seed}.json").write_text(
                json.dumps(run, indent=1), encoding="utf-8")
    out = tmp_path / "summary.json"
    rc = r18agg.main([
        "--artifacts", str(art), "--out", str(out),
        "--manifest", str(E14_MANIFEST), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["round"] == 18 and summary["integrity_ok"] is True
    assert summary["problems"] == [] and summary["outcome"] == "PASS"
    assert summary["gates"] == {
        "G0": True, "G1": True, "T1a": True, "T1b": True, "T1c": True,
        "T1d": True, "T1e": True, "Tier1": True, "Tier2": True}
    assert summary["consumed_eval"] == "E14"
    assert len(summary["models"]) == 6
    assert summary["models"]["sol_teacher"]["params"][0] == 1791872
    assert summary["models"]["sol_teacher"]["frozen_target_params"][0] == (
        1725952)
    assert summary["models"]["ce_final"]["params"][0] == 1725952
    cont = summary["matched_pair_contingency"][
        "sol_teacher_vs_ce_final"]["arith"]["counts"]
    assert cont == {"both_correct": 1800, "primary_only_correct": 360,
                    "comparator_only_correct": 0, "both_wrong": 1440,
                    "total": 3600}
    # Tamper rejection: target state, teacher provenance, optimizer, health.
    good_path = art / "run_sol_teacher_s60.json"
    good = json.loads(good_path.read_text(encoding="utf-8"))
    tamper_cases = [
        ("bad_state", lambda b: b.__setitem__("target_state", "hidden")),
        ("bad_teacher_ckpt",
         lambda b: b.__setitem__("dense_teacher_checkpoint_sha256", "f" * 64)),
        ("bad_target_sha",
         lambda b: b.__setitem__("target_trunk_sha256", "e" * 64)),
        ("bad_optimizer",
         lambda b: b["optimizer_audit"].__setitem__(
             "target_tensors_in_optimizer", 1)),
        ("bad_updates",
         lambda b: b["optimizer_audit"].__setitem__("ema_updates", 32000)),
        ("bad_frozen",
         lambda b: b["param_breakdown"].__setitem__("frozen", {})),
        ("bad_probe_label",
         lambda b: b["probes"]["arith_step0"].__setitem__(
             "target_probe_label", "weakly informative")),
        ("bad_latent",
         lambda b: b["latent_health"].__setitem__("collapse_ok", False)),
    ]
    for name, mut in tamper_cases:
        bad = copy.deepcopy(good)
        mut(bad)
        good_path.write_text(json.dumps(bad), encoding="utf-8")
        _, problems = r18agg.load_runs(art)
        assert problems, name
    good_path.write_text(json.dumps(good), encoding="utf-8")
    _, problems = r18agg.load_runs(art)
    assert problems == []
    extra = art / "run_unknown_s60.json"
    extra.write_text(json.dumps(good), encoding="utf-8")
    _, problems = r18agg.load_runs(art)
    assert any("extra run file" in p for p in problems)
    extra.unlink()
    good_path.write_text(json.dumps(good), encoding="utf-8")
    _, problems = r18agg.load_runs(art)
    assert problems == []


def test_round18_driver_bundle_preflight_and_source_contracts():
    # Driver commands include dense teacher checkpoint for target arms only.
    wt = Path("/workspace/jepar18")
    cmd_sol = r18driver.build_cmd("sol_teacher", 60, wt)
    assert "--dense-teacher-checkpoint" in cmd_sol
    assert str(wt / "artifacts" / "model_ce_dense_s60.pt") in cmd_sol
    assert "--jepa-target" in cmd_sol and "solution_teacher" in cmd_sol
    cmd_ce = r18driver.build_cmd("ce_final", 60, wt)
    assert "--dense-teacher-checkpoint" not in cmd_ce
    cmd_dense = r18driver.build_cmd("ce_dense", 60, wt)
    assert "--dense-teacher-checkpoint" not in cmd_dense
    assert r18driver.ORDER[0] == "ce_dense"
    assert r18driver.parse_seeds(["60", "61"]) == (60, 61)
    with pytest.raises(ValueError):
        r18driver.parse_seeds([50])
    # Bundle pins cover frozen R18 files + all evaluator helpers.
    pins = r18bundle.frozen_pins(ROOT)
    for name in (
        "jepa_applied_round18_skill_fallback.py",
        "jepa_applied_round18_eval.py",
        "jepa_applied_round18_aggregate.py",
        "jepa_applied_round18_driver.py",
        "jepa_applied_round18_preflight.py",
        "jepa_applied_round18_eval_manifest.json",
        "jepa_applied_round18_e14_prompt_hashes.json",
        "jepa_applied_round17_e13_prompt_hashes.json",
        "jepa_applied_round17_eval_manifest.json",
    ):
        assert name in pins
    for rel, sha in r18eval.HELPER_FILE_SHAS.items():
        assert pins[Path(rel).name] == sha
    # Preflight evidence exists and agrees with frozen decision/reporting.
    pre = json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    assert pre["e14_manifest_read"] is False
    assert pre["n_train_rows"] == 1680
    assert pre["hidden_gold_ge_050"] is False
    assert pre["query_gold_ge_050"] is False
    assert pre["decision"] == (
        "fallback_decoder_query_outcome_applied_and_both_below_050_"
        "issue_reported")
    assert pre["accuracy_means"]["hidden_gold"] < 0.50
    assert pre["accuracy_means"]["query_gold"] < 0.50
    assert "issue_reported" in pre
    # No stale eval attribute references in trainer/aggregate.
    missing = []
    for path in (
        ROOT / "research" / "jepa_applied_round18_skill_fallback.py",
        ROOT / "research" / "jepa_applied_round18_aggregate.py",
    ):
        src = path.read_text(encoding="utf-8")
        assert "verify_e13_manifest" not in src
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "r18eval"
                    and not hasattr(r18eval, node.attr)):
                missing.append(f"{path.name}:{node.lineno}: {node.attr}")
    assert not missing, missing
    assert callable(r18eval.verify_e14_manifest)


def test_prereg_pins_and_frozen_protocol_terms():
    assert PREREG.is_file(), "missing frozen Round18 prereg"
    text = PREREG.read_text(encoding="utf-8")
    pins = dict(re.findall(
        r"- `([^`]+)`:\s*`([0-9a-f]{64})`", text))
    required = (
        "research/jepa_applied_round18_eval.py",
        "research/jepa_applied_round18_skill_fallback.py",
        "research/jepa_applied_round18_aggregate.py",
        "research/jepa_applied_round18_driver.py",
        "research/jepa_applied_round18_preflight.py",
        "research/jepa_applied_round18_eval_manifest.json",
        "research/jepa_applied_round18_e14_prompt_hashes.json",
        "tests/test_jepa_applied_round18_contracts.py",
    )
    for rel in required:
        assert rel in pins, f"prereg missing pin for {rel}"
        assert _lf_sha(ROOT / rel) == pins[rel], (
            f"prereg pin mismatch for {rel}")
    assert pins["research/jepa_applied_round18_eval_manifest.json"] == (
        r18eval.EXPECTED_E14_MANIFEST_SHA)
    assert pins["research/jepa_applied_round18_e14_prompt_hashes.json"] == (
        r18eval.E14_PROMPT_HASHES_SHA)
    # Frozen R17 artifacts remain byte-identical.
    frozen_r17 = {
        "research/jepa_applied_round17_eval.py":
            "468b81716eee70397ca6ff885e1c88e27a7dfa6740b2f9f1d7fa9b49abd71c87",
        "research/jepa_applied_round17_skill_fallback.py":
            "c82420ee7f4a4780f44e48e8b14d128683c8167ed47661640b20ed081278f3aa",
        "research/jepa_applied_round17_aggregate.py":
            "20ee3f08411e1778b32a85b6ef6de494265092b3c099a3b3c236fae15072adeb",
        "research/jepa_applied_round17_eval_manifest.json":
            "51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3",
        "research/jepa_applied_round17_e13_prompt_hashes.json":
            "40cd675fc8494da6136f293402a125edf6dc2871f7da443587d7cd6024c8fc74",
    }
    for rel, want in frozen_r17.items():
        assert _lf_sha(ROOT / rel) == want, f"frozen R17 file changed: {rel}"
    for term in (
            "20261237", "skills_v24_applied_round18_eval_v1",
            "60, 61, 62, 63, 64, 65, 66, 67, 68, 69",
            "sol_teacher", "masked_teacher",
            "sigreg_only", "margin_aux",
            "decoder_query_outcome", "1,791,872", "1,725,952", "65,920",
            "60 runs", "2.262", "t_{0.975,9}", "+0.02", "-0.02",
            "target view uninformative", "TIER1_ONLY", "TIER2_ONLY",
            "G1", "ceiling", "preflight", "E13", "E14",
            "consumed", "no claim", "No product"):
        assert term in text, f"prereg missing term {term!r}"
