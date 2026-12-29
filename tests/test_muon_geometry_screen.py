"""Tests for the pre-registered Muon update-geometry calibration package
(two-stage screen + paired confirmation, frozen configs/schema/runner/aggregate/
watcher/bundle, config-only Modern+Muon architecture and optimizer metadata)."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import torch

from research import build_muon_geometry_bundle as bundle
from research import muon_geometry_aggregate as agg
from research import muon_geometry_runner as runner
from research import muon_geometry_schema as schema
from research import muon_geometry_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
PREREG_DOC = REPO / "docs" / "MUON_GEOMETRY_SCREEN_PREREG.md"
SCREEN_KEY = schema.SCREEN_KEY
C1_KEY = schema.CONFIRM_LR001_KEY
C4_KEY = schema.CONFIRM_LR004_KEY
CW_KEY = schema.CONFIRM_WD0_KEY
CONFIRM_KEYS = [C1_KEY, C4_KEY, CW_KEY]
SCREEN_SEED = 20270131
CONFIRM_SEEDS = [20270201, 20270202, 20270203]
CONTROL = schema.CONTROL_ARM
LR1 = schema.LR001_ARM
LR4 = schema.LR004_ARM
WD0 = schema.WD0_ARM
EXPECTED_PARAMS = 63027047
DENSE_PARAMS = 63389184


def load_cfg(key: str) -> dict:
    return json.loads(CONFIG_PATHS[key].read_text(encoding="utf-8"))


def config_raw_sha(key: str) -> str:
    return hashlib.sha256(CONFIG_PATHS[key].read_bytes()).hexdigest()


def eval_config_for(cfg: dict, arm: str) -> dict:
    return copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])


def train_cmd_for(cfg: dict, arm: str, seed: int) -> list[str]:
    model = cfg["arms"][arm]["model"]
    r = cfg["recipe"]
    key = cfg["phase_key"]
    ws = cfg["runner"]["workspace"]
    rid = schema.run_id_for(arm, seed)
    cmd = [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/train_dense_lm.py",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--out", f"{ws}/artifacts/{key}/{rid}/ckpt",
        "--dim", str(model["dim"]), "--layers", str(model["layers"]),
        "--heads", str(model["heads"]), "--ff", str(model["ff"]),
        "--seq", str(r["seq"]), "--batch", str(r["batch"]),
        "--grad-accum", str(r["grad_accum"]), "--steps", str(r["steps"]),
        "--lr", str(r["lr"]), "--warmup", str(r["warmup"]),
        "--seed", str(seed), "--log-every", str(r["log_every"]),
        "--save-every", str(r["save_every"]), "--val-every",
        str(r["val_every"]), "--causal-sdpa", "--no-checkpoint",
    ]
    cmd += list(cfg["arms"][arm]["cli_args"])
    return cmd


def eval_cmd_for(cfg: dict, arm: str, seed: int) -> list[str]:
    ws = cfg["runner"]["workspace"]
    key = cfg["phase_key"]
    rid = schema.run_id_for(arm, seed)
    return [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/eval_pretrain.py",
        "--checkpoint", f"{ws}/artifacts/{key}/{rid}/ckpt",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--tokenizer", f"{ws}/data/chat_en_bpe8k.json",
        "--seq", "512", "--windows", "64", "--device", "cuda",
        "--out", f"{ws}/artifacts/{key}/{rid}/eval.json.tmp",
    ]


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def write_run_pair(
    cfg: dict,
    artifacts: Path,
    arm: str,
    seed: int,
    loss: float,
    *,
    wall: float | None = None,
    bpb: float | None = None,
    ppl: float | None = None,
    params: int | None = None,
    peak: float | None = None,
    run_overrides: dict | None = None,
    eval_overrides: dict | None = None,
    eval_config: dict | None = None,
    remove_run: bool = False,
    remove_eval: bool = False,
    corrupt_run: bool = False,
    corrupt_eval: bool = False,
    duplicate_run_key: str | None = None,
    duplicate_eval_key: str | None = None,
) -> None:
    key = cfg["phase_key"]
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    arm_cfg = cfg["arms"][arm]
    expected_params = params if params is not None else arm_cfg["expected_params"]
    if wall is None:
        wall = 2300.0
    if bpb is None:
        bpb = loss / math.log(2.0) * 0.77
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = 15000.0
    tok_s = 400031744.0 / wall
    cfg_subset = eval_config_for(cfg, arm)
    order = schema.expected_run_order_from_cfg(cfg)
    arm_oc = copy.deepcopy(arm_cfg["optimizer_config"])
    run = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg["round"],
        "phase": cfg["phase"],
        "phase_key": key,
        "candidate": cfg["candidate"],
        "name": cfg["name"],
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "run_index": order.index((arm, seed)) + 1,
        "source": copy.deepcopy(arm_cfg["source"]),
        "source_commit": arm_cfg["source"]["commit"],
        "family": arm_cfg["family"],
        "model": copy.deepcopy(arm_cfg["model"]),
        "cli_args": list(arm_cfg["cli_args"]),
        "optimizer_name": "muon",
        "optimizer_config": arm_oc,
        "expected_config_subset": copy.deepcopy(
            arm_cfg["expected_config_subset"]),
        "architecture_config": copy.deepcopy(cfg_subset),
        "config_matches_expected": True,
        "cmd": train_cmd_for(cfg, arm, seed),
        "eval_cmd": eval_cmd_for(cfg, arm, seed),
        "tokens": 400031744,
        "steps": 3052,
        "train_wall_seconds": wall,
        "tok_s": tok_s,
        "peak_memory_mib": peak,
        "peak_gpu_memory_mib": peak - 500.0,
        "peak_rss_mb": 3000.0,
        "params": expected_params,
        "params_expected": expected_params,
        "param_delta_vs_baseline_pct": arm_cfg[
            "param_delta_vs_baseline_pct"],
        "baseline_params": DENSE_PARAMS,
        "checkpoint": {
            "step": 3052, "seen": 400031744, "params": expected_params,
            "config_matches_expected": True,
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(arm_oc),
        },
        "config_sha256": config_raw_sha(key),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[key],
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key],
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "eval_loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "corpus": {
            "path": f"{cfg['runner']['workspace']}/data/"
                    "corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000,
        },
    }
    if run_overrides:
        run.update(run_overrides)
    entry = {
        "checkpoint": f"{cfg['runner']['workspace']}/artifacts/{key}/"
                      f"{run_id}/ckpt",
        "params": expected_params,
        "config": (copy.deepcopy(eval_config) if eval_config is not None
                   else copy.deepcopy(cfg_subset)),
        "loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "tokens": 32768,
        "bytes": 126114,
        "windows": 64,
        "seq": 512,
        "step": 3052,
        "seen": 400031744,
    }
    if eval_overrides:
        entry.update(eval_overrides)
    eval_obj = [entry]
    if not remove_run:
        text = json.dumps(run, indent=2, sort_keys=True) + "\n"
        if duplicate_run_key:
            text = text.replace('"schema_version": 1,',
                                f'"schema_version": 1, "{duplicate_run_key}": 1,',
                                1)
        if corrupt_run:
            text = "{broken"
        (run_dir / "run.json").write_text(text, encoding="utf-8")
    if not remove_eval:
        text = json.dumps(eval_obj, indent=2, sort_keys=True) + "\n"
        if duplicate_eval_key:
            text = text.replace('"loss":', f'"{duplicate_eval_key}": 1, "loss":',
                                1)
        if corrupt_eval:
            text = "[broken"
        (run_dir / "eval.json").write_text(text, encoding="utf-8")


def make_screen_artifacts(base: Path, losses: dict, **kw) -> Path:
    cfg = load_cfg(SCREEN_KEY)
    artifacts = base / "artifacts"
    if artifacts.exists():
        shutil.rmtree(artifacts)
    for (arm, seed), loss in losses.items():
        overrides = kw.get(arm, {})
        write_run_pair(cfg, artifacts, arm, seed, loss, **overrides)
    return artifacts


def default_screen_losses(control=3.20, lr001=3.15, lr004=3.19,
                          wd0=3.192) -> dict:
    return {(CONTROL, SCREEN_SEED): control,
            (LR1, SCREEN_SEED): lr001,
            (LR4, SCREEN_SEED): lr004,
            (WD0, SCREEN_SEED): wd0}


def make_confirm_artifacts(base: Path, key: str, losses: dict, **kw) -> Path:
    cfg = load_cfg(key)
    artifacts = base / "artifacts"
    if artifacts.exists():
        shutil.rmtree(artifacts)
    for (arm, seed), loss in losses.items():
        overrides = kw.get(arm, {})
        write_run_pair(cfg, artifacts, arm, seed, loss, **overrides)
    return artifacts


def default_confirm_losses(key: str, deltas=(-0.10, -0.11, -0.12)) -> dict:
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    bases = (3.20, 3.22, 3.24)
    out = {}
    for seed, base, delta in zip(CONFIRM_SEEDS, bases, deltas):
        out[(CONTROL, seed)] = base
        out[(cand, seed)] = base + delta
    return out


def run_agg(artifacts: Path, key: str, out: Path) -> tuple[int, dict, list[str]]:
    rc = agg.main(["--artifacts", str(artifacts), "--config",
                   str(CONFIG_PATHS[key]), "--out", str(out)])
    summary = json.loads(out.read_text(encoding="utf-8"))
    return rc, summary, summary.get("problems", [])


# ---------------------------------------------------------------------------
# Configs, seeds, schema
# ---------------------------------------------------------------------------

def test_frozen_configs_validate_and_hashes_and_umbrella():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        raw = CONFIG_PATHS[key].read_bytes()
        assert schema.validate_config(cfg) == []
        assert schema.frozen_config_problems(cfg, raw) == []
        assert cfg["seeds"] == list(schema.EXPECTED_SEEDS[key])
        assert cfg["base_commit"] == schema.EXPECTED_BASE_COMMIT
        assert cfg["runner"]["workspace"] == "/workspace/muongeometry"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
        assert cfg["source_manifest"] == schema.EXPECTED_SOURCE_MANIFEST
        assert cfg["optimizer"]["muon_lr"] == 0.02
        assert cfg["optimizer"]["muon_wd"] == 0.1
        for arm in cfg["arms"]:
            assert cfg["arms"][arm]["expected_params"] == EXPECTED_PARAMS
            assert cfg["arms"][arm]["model"]["ff"] == 2048
            assert cfg["arms"][arm]["optimizer_config"] == \
                schema.expected_optimizer_config(arm)
            assert cfg["arms"][arm]["cli_args"] == \
                schema.expected_cli_args(arm)
            assert "--modern-block" in cfg["arms"][arm]["cli_args"]
    # One frozen change per candidate relative to control; identical else.
    screen = load_cfg(SCREEN_KEY)
    base_cli = screen["arms"][CONTROL]["cli_args"]
    for arm, flag, value in (
            (LR1, "--muon-lr", "0.01"),
            (LR4, "--muon-lr", "0.04"),
            (WD0, "--muon-wd", "0.0")):
        cli = screen["arms"][arm]["cli_args"]
        assert len(cli) == len(base_cli)
        diffs = [(a, b) for a, b in zip(base_cli, cli) if a != b]
        idx = base_cli.index(flag)
        assert diffs == [(base_cli[idx + 1], value)]
        assert screen["arms"][arm]["expected_config_subset"] == \
            screen["arms"][CONTROL]["expected_config_subset"]
        assert screen["arms"][arm]["model"] == \
            screen["arms"][CONTROL]["model"]
    # Confirmation configs: control + one candidate, 3 paired seeds x 6 runs.
    for key, cand_arm in ((C1_KEY, LR1), (C4_KEY, LR4), (CW_KEY, WD0)):
        cfg = load_cfg(key)
        assert list(cfg["arms"].keys()) == [CONTROL, cand_arm]
        order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
        assert order == [(arm, seed)
                         for seed in CONFIRM_SEEDS
                         for arm in (CONTROL, cand_arm)]
    # Umbrella.
    up_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    umbrella = json.loads(up_path.read_text(encoding="utf-8"))
    assert schema.validate_umbrella_config(umbrella, up_path.read_bytes()) == []
    assert umbrella["requested_seeds"] == {
        "screen": 20270127,
        "confirmation": [20270128, 20270129, 20270130],
    }
    assert umbrella["selected_seeds"] == {
        "screen": SCREEN_SEED, "confirmation": CONFIRM_SEEDS}
    assert umbrella["seed_scan"]["collisions_found"] == [20270129]
    assert "GDN structural package" in umbrella["seed_scan"]["collision_detail"]
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == {CONTROL, LR1, LR4, WD0}
    # Reserved/requested old seeds must not be config seeds.
    for cfg in (load_cfg(k) for k in schema.PHASE_KEYS):
        for bad in (20270115, 20270119, 20270123, 20270126, 20270127,
                    20270128, 20270129, 20270130, 20261226):
            assert bad not in cfg["seeds"]


def test_config_validation_rejects_tampering():
    cfg = load_cfg(SCREEN_KEY)
    assert schema.validate_config(cfg) == []
    cases = []
    c = copy.deepcopy(cfg); c["seeds"] = [20270130]; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["screen_threshold_nats"] = -0.02; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_threshold_nats"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_priority"] = ["wd0", "lr001", "lr004"]; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_go_if_neither_passes"] = False; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_claim"] = "a release claim"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][LR1]["expected_params"] = 63389184; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][LR1]["model"]["ff"] = 2048; c["arms"][LR1]["model"]["dim"] = 700; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][LR1]["cli_args"][5] = "0.02"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][LR1]["optimizer_config"]["muon_lr"] = 0.02; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][LR1]["cli_args"].append("--speedrun-tricks"); cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["expected_config_subset"]["modern_block"] = False; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["expected_config_subset"]["modern_deltanet"] = True; cases.append(c)
    c = copy.deepcopy(cfg); c["recipe"]["steps"] = 3051; cases.append(c)
    c = copy.deepcopy(cfg); c["capacity_match"]["tolerance_pct"] = 0.5; cases.append(c)
    c = copy.deepcopy(cfg); c["budget"]["ttl_hours"] = 99.0; cases.append(c)
    c = copy.deepcopy(cfg); c["budget"]["spend_cap_usd"] = 99.0; cases.append(c)
    c = copy.deepcopy(cfg); c["runner"]["workspace"] = "/workspace/other"; cases.append(c)
    c = copy.deepcopy(cfg); c["run_order"] = list(reversed(c["run_order"])); cases.append(c)
    c = copy.deepcopy(cfg); c["optimizer"]["muon_lr"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["corpus"]["shard_sha256"] = "0" * 64; cases.append(c)
    c = copy.deepcopy(cfg); c["eval"]["windows"] = 32; cases.append(c)
    c = copy.deepcopy(cfg); c["seed_scan"]["method"] = "short"; cases.append(c)
    for bad in cases:
        assert schema.validate_config(bad), "expected validation failure"
    for key in CONFIRM_KEYS:
        cfgc = load_cfg(key)
        assert schema.validate_config(cfgc) == []
        bad = copy.deepcopy(cfgc)
        bad["decision"]["mean_delta_threshold_nats"] = -0.005
        assert schema.validate_config(bad)
        bad = copy.deepcopy(cfgc)
        bad["decision"]["caveats"] = ["no long context caveat"]
        assert schema.validate_config(bad)
        bad = copy.deepcopy(cfgc)
        bad["decision"]["candidate_arm"] = CONTROL
        assert schema.validate_config(bad)
        bad = copy.deepcopy(cfgc)
        bad["arms"][schema.CANDIDATE_TO_ARM[cfgc["candidate"]]][
            "optimizer_config"]["muon_lr"] = 0.02
        if bad["arms"][schema.CANDIDATE_TO_ARM[cfgc["candidate"]]][
                "optimizer_config"] == cfgc["arms"][schema.CANDIDATE_TO_ARM[
                    cfgc["candidate"]]]["optimizer_config"]:
            pass
        else:
            assert schema.validate_config(bad)


def test_umbrella_validation_rejects_tampering():
    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    cfg = json.loads(raw)
    assert schema.validate_umbrella_config(cfg, raw) == []
    bad = copy.deepcopy(cfg); bad["phases"][SCREEN_KEY]["seeds"] = [20270131]
    bad["phases"][SCREEN_KEY]["seeds"] = [20270130]
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][LR1]["expected_params"] = 63027048
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][WD0]["muon_wd"] = 0.1
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["selected_seeds"]["screen"] = 20270130
    assert schema.validate_umbrella_config(bad)
    assert schema.validate_umbrella_config(cfg, raw + b" ")


# ---------------------------------------------------------------------------
# CPU Modern+Muon architecture, params, trainer flags, config-only proof
# ---------------------------------------------------------------------------

def _mainline_model():
    from atomzero.transformer import TransformerLM
    return TransformerLM(
        8192, 768, 8, 12, 2048, max_seq=512, causal_sdpa=True,
        modern_block=True)


def test_cpu_exact_params_config_subset_and_config_only():
    from atomzero.muon import route_parameters
    from atomzero.transformer import TransformerLM
    torch.manual_seed(0)
    model = _mainline_model()
    params = sum(p.numel() for p in model.parameters())
    assert params == EXPECTED_PARAMS == 63027047
    assert model.config_dict() == schema.expected_config_subset()
    assert model.config_dict() == load_cfg(SCREEN_KEY)["arms"][CONTROL][
        "expected_config_subset"]
    # Muon routing on the full 63M Modern model: 48 tensors / 56,696,832
    # params on Muon; 65 tensors / 6,330,215 on AdamW (matches confirmed).
    muon_p, adamw_p = route_parameters(model)
    assert (len(muon_p), sum(p.numel() for _, p in muon_p)) == (
        48, 56696832)
    assert (len(adamw_p), sum(p.numel() for _, p in adamw_p)) == (
        65, 6330215)
    assert sum(p.numel() for _, p in muon_p) + sum(
        p.numel() for _, p in adamw_p) == params
    dense = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512,
                          causal_sdpa=True)
    assert sum(p.numel() for p in dense.parameters()) == DENSE_PARAMS
    assert EXPECTED_PARAMS - DENSE_PARAMS == -362137
    pct = (EXPECTED_PARAMS - DENSE_PARAMS) / DENSE_PARAMS * 100.0
    assert abs(pct - (-0.571291)) < 1e-5
    # Config-only proof: all 10 bundled source files match frozen git blobs at
    # base commit 93e12a83 and the current worktree files match the pins; no
    # model/trainer/eval code change is part of this package.
    for rel, pin in schema.EXPECTED_SOURCE_MANIFEST["files"].items():
        blob = _git_out(["rev-parse", f"{schema.EXPECTED_BASE_COMMIT}:{rel}"])
        assert blob == pin["blob_sha1"]
        actual = _git_out(["hash-object", str(REPO / rel)])
        assert actual == pin["blob_sha1"]
        assert schema.lf_normalized_sha256(
            (REPO / rel).read_bytes()) == pin["sha256_lf"]
    # All arms declare identical architecture/config subset and model.
    screen = load_cfg(SCREEN_KEY)
    subset0 = screen["arms"][CONTROL]["expected_config_subset"]
    for arm in (LR1, LR4, WD0):
        assert screen["arms"][arm]["expected_config_subset"] == subset0
        assert screen["arms"][arm]["model"] == \
            screen["arms"][CONTROL]["model"]
        assert screen["arms"][arm]["extra_files"] == \
            screen["arms"][CONTROL]["extra_files"]


def test_trainer_flags_and_optimizer_semantics():
    from atomzero.transformer import TransformerLM
    from atomzero.muon import build_optimizer
    from research.train_dense_lm import (
        build_parser, checkpoint_optimizer_config, effective_optimizer_config,
        optimizer_config_mismatch, optimizer_metadata)
    base_flags = [
        "--dim", "768", "--layers", "8", "--heads", "12",
        "--seq", "512", "--batch", "32", "--grad-accum", "8",
        "--steps", "3052", "--lr", "0.0006", "--warmup", "16",
        "--seed", str(SCREEN_SEED), "--log-every", "20",
        "--save-every", "500", "--val-every", "100",
        "--causal-sdpa", "--no-checkpoint",
    ]
    cfg = load_cfg(SCREEN_KEY)
    for arm in (CONTROL, LR1, LR4, WD0):
        cli = schema.expected_cli_args(arm)
        args = build_parser().parse_args(
            base_flags + ["--ff", "2048"] + cli)
        oc = schema.expected_optimizer_config(arm)
        assert args.optimizer == "muon"
        assert args.muon_lr == oc["muon_lr"]
        assert args.muon_momentum == 0.95
        assert args.muon_ns_steps == 5
        assert args.muon_wd == oc["muon_wd"]
        assert args.muon_scale == "standard"
        assert not args.muon_no_nesterov
        eff = effective_optimizer_config(args)
        for key, want in oc.items():
            assert (abs(eff[key] - want) < 1e-12 if isinstance(want, float)
                    else eff[key] == want), (arm, key, eff[key], want)
        meta = optimizer_metadata(args)
        assert meta["optimizer_name"] == "muon"
        assert meta["optimizer_config"] == {
            "muon_lr": oc["muon_lr"],
            "muon_momentum": 0.95,
            "muon_ns_steps": 5,
            "muon_nesterov": True,
            "muon_wd": oc["muon_wd"],
            "muon_scale": "standard",
        }
        # Live optimizer metadata from param groups matches expected arm.
        torch.manual_seed(0)
        model = TransformerLM(64, 32, 2, 4, 48, max_seq=16,
                              causal_sdpa=True, modern_block=True)
        opt = build_optimizer(
            model, "muon", lr=args.lr, betas=(0.9, 0.95), eps=1e-8,
            weight_decay=0.1, muon_lr=args.muon_lr,
            muon_momentum=args.muon_momentum,
            muon_ns_steps=args.muon_ns_steps,
            muon_nesterov=True, muon_weight_decay=args.muon_wd,
            muon_scale=args.muon_scale)
        live = checkpoint_optimizer_config(args, opt)
        for key, want in oc.items():
            assert (abs(live[key] - want) < 1e-12 if isinstance(want, float)
                    else live[key] == want), (arm, key)
        assert live["betas"] == [0.9, 0.95]
        assert live["eps"] == 1e-8
        assert live["weight_decay"] == 0.1
        ckpt = {
            "optimizer_name": "muon",
            "optimizer_config": live,
            "optimizer": opt.state_dict(),
            "base_lr": 0.0006,
            "warmup": 16,
        }
        assert optimizer_config_mismatch(ckpt, args) == []
        # Wrong muon lr or wd is detected by the trainer's resume check.
        other = build_parser().parse_args(
            base_flags + ["--ff", "2048"]
            + (schema.expected_cli_args(LR4 if arm != LR4 else LR1)))
        assert optimizer_config_mismatch(ckpt, other), arm
    # Identical frozen recipe/config across all 4 phase configs; Modern block
    # flags in every arm; no forbidden architecture flags.
    for key in schema.PHASE_KEYS:
        c = load_cfg(key)
        assert c["recipe"]["steps"] == 3052
        assert c["eval"]["windows"] == 64
        assert c["corpus"]["shard_sha256"] == (
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")
        for arm, arm_cfg in c["arms"].items():
            assert "--modern-block" in arm_cfg["cli_args"]
            assert "--linear-attn-ratio" not in arm_cfg["cli_args"]
            assert "--hybrid-layers" not in arm_cfg["cli_args"]
            assert "--speedrun-tricks" not in arm_cfg["cli_args"]
            assert arm_cfg["optimizer_config"] == \
                schema.expected_optimizer_config(arm)


def test_tiny_cpu_forward_backward_finite_modern():
    from atomzero.transformer import TransformerLM
    torch.manual_seed(7)
    model = TransformerLM(
        96, 32, 8, 4, 64, max_seq=32, causal_sdpa=True, modern_block=True)
    x = torch.randint(0, 96, (2, 17))
    logits = model(x)
    assert logits.shape == (2, 17, 96)
    assert torch.isfinite(logits).all()
    loss = logits.float().pow(2).mean()
    loss.backward()
    grads = [p.grad for p in model.parameters() if p.grad is not None]
    assert grads and all(torch.isfinite(g).all() for g in grads)
    assert any(float(g.abs().sum()) > 0 for g in grads)


def test_full_63m_tiny_batch_cpu_forward():
    torch.manual_seed(0)
    model = _mainline_model().eval()
    gen = torch.Generator().manual_seed(11)
    x = torch.randint(0, 8192, (1, 16), generator=gen)
    with torch.no_grad():
        logits = model(x)
    assert logits.shape == (1, 16, 8192)
    assert torch.isfinite(logits).all()
    assert float(logits.abs().sum()) > 0.0
    del model, logits


def _git_out(args: list[str]) -> str:
    res = subprocess.run(["git", "-C", str(REPO), *args],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace", timeout=60)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)
    return res.stdout.strip()


# ---------------------------------------------------------------------------
# Screen aggregate gate tests
# ---------------------------------------------------------------------------

def test_screen_no_go_one_pass_multiple_pass_and_tie_break(tmp_path: Path):
    # NO-GO: no candidate reaches -0.01.
    art = make_screen_artifacts(
        tmp_path / "nogo", default_screen_losses(3.20, 3.195, 3.198, 3.192))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "nogo.json")
    assert rc == 0 and probs == [] and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "NO-GO"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["selected_candidate"] is None
    assert s["overall"]["conditions"]["all_4_runs_valid"] is True
    assert s["overall"]["conditions"]["lr001_passed"] is False
    assert s["overall"]["conditions"]["lr004_passed"] is False
    assert s["overall"]["conditions"]["wd0_passed"] is False
    assert s["overall"]["conditions"]["candidate_selected"] is False
    assert s["aggregate"]["candidates"]["lr001"]["delta_vs_control_nats"] == \
        pytest.approx(3.195 - 3.20)
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True

    # Exactly one passes: each of the three candidates.
    for tag, idx in (("lr001", 1), ("lr004", 2), ("wd0", 3)):
        vals = [3.20, 3.198, 3.197, 3.196]
        vals[idx] = 3.18
        losses = default_screen_losses(*vals)
        art = make_screen_artifacts(tmp_path / f"one_{tag}", losses)
        rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / f"one_{tag}.json")
        assert rc == 0 and s["integrity_ok"]
        assert s["overall"]["verdict"] == "CANDIDATE_SELECTED"
        assert s["overall"]["gate_pass"] is True
        assert s["overall"]["selected_candidate"] == tag
        assert s["overall"]["selected_arm"] == schema.CANDIDATE_TO_ARM[tag]
        assert s["overall"]["tie_break_applied"] is False
        assert s["overall"]["passing_candidates"] == [tag]
        assert s["overall"]["conditions"][f"{tag}_passed"] is True

    # All three pass: clear lowest loss (wd0) wins, no tie-break.
    art = make_screen_artifacts(
        tmp_path / "all_clear",
        default_screen_losses(3.20, 3.15, 3.14, 3.13))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "all_clear.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "wd0"
    assert s["overall"]["tie_break_applied"] is False
    assert s["overall"]["passing_candidates"] == ["lr001", "lr004", "wd0"]
    assert s["overall"]["tied_candidates"] == ["wd0"]

    # All three pass, lr001 vs lr004 exact 0.005 tie -> lr001 priority.
    art = make_screen_artifacts(
        tmp_path / "tie_lr",
        default_screen_losses(3.20, 3.15, 3.145, 3.19))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "tie_lr.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr001"
    assert s["overall"]["tie_break_applied"] is True
    assert s["overall"]["tied_candidates"] == ["lr001", "lr004"]
    assert "tie-break" in s["overall"]["selection_reason"]

    # lr004 vs wd0 within 0.005 -> priority prefers lr004 even though wd0 lower.
    art = make_screen_artifacts(
        tmp_path / "tie_lr4_wd0",
        default_screen_losses(3.20, 3.19, 3.151, 3.15))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "tie_lr4_wd0.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr004"
    assert s["overall"]["tie_break_applied"] is True
    assert s["overall"]["tied_candidates"] == ["lr004", "wd0"]

    # lr001 vs wd0 tie (lr004 fails) -> lr001 priority over wd0.
    art = make_screen_artifacts(
        tmp_path / "tie_lr1_wd0",
        default_screen_losses(3.20, 3.151, 3.195, 3.15))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "tie_lr1_wd0.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr001"
    assert s["overall"]["tie_break_applied"] is True

    # Three-way tie -> lr001.
    art = make_screen_artifacts(
        tmp_path / "three_tie",
        default_screen_losses(3.20, 3.15, 3.149, 3.148))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "three_tie.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr001"
    assert s["overall"]["tie_break_applied"] is True
    assert s["overall"]["tied_candidates"] == ["lr001", "lr004", "wd0"]

    # Diff just above 0.005 (0.0051) -> lower loss lr004 wins without tie.
    art = make_screen_artifacts(
        tmp_path / "above_tie",
        default_screen_losses(3.20, 3.1551, 3.15, 3.19))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "above_tie.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr004"
    assert s["overall"]["tie_break_applied"] is False
    assert s["overall"]["tied_candidates"] == ["lr004"]


def test_screen_threshold_boundary_1e12(tmp_path: Path):
    control = 3.20
    exact = control - 0.01
    art = make_screen_artifacts(
        tmp_path / "exact", default_screen_losses(control, exact, 3.30, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "exact.json")
    assert rc == 0 and s["overall"]["conditions"]["lr001_passed"] is True
    assert s["overall"]["selected_candidate"] == "lr001"

    inside = control - 0.01 + 0.5e-12
    art = make_screen_artifacts(
        tmp_path / "inside", default_screen_losses(control, inside, 3.30, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "inside.json")
    assert rc == 0 and s["overall"]["conditions"]["lr001_passed"] is True

    outside = control - 0.01 + 2e-12
    art = make_screen_artifacts(
        tmp_path / "outside",
        default_screen_losses(control, outside, 3.30, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "outside.json")
    assert rc == 0 and s["overall"]["conditions"]["lr001_passed"] is False
    assert s["overall"]["verdict"] == "NO-GO"

    # Tie threshold exact 0.005 boundary counts as tie; 0.005+2e-12 is not.
    art = make_screen_artifacts(
        tmp_path / "tie_exact",
        default_screen_losses(control, 3.15, 3.15 + 0.005, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "tie_exact.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr001"
    assert s["overall"]["tie_break_applied"] is True
    art = make_screen_artifacts(
        tmp_path / "tie_outside",
        default_screen_losses(control, 3.15 + 0.005 + 2e-12, 3.15, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "tie_outside.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "lr004"
    assert s["overall"]["tie_break_applied"] is False


def test_screen_fail_closed_missing_extra_duplicate_tamper(tmp_path: Path):
    base = tmp_path / "base"
    art = make_screen_artifacts(base, default_screen_losses())
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "ok.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"

    def expect_no_data(name: str, mutator):
        d = base / name
        shutil.copytree(art, d)
        mutator(d)
        out = tmp_path / f"{name}.json"
        rc2, s2, probs = run_agg(d, SCREEN_KEY, out)
        assert rc2 == 1, name
        assert s2["integrity_ok"] is False, name
        assert s2["overall"]["verdict"] == "NO-DATA", name
        assert s2["overall"]["gate_pass"] is False, name
        assert s2["overall"]["selected_candidate"] is None, name
        assert probs, name
        return s2, probs

    ctrl_id = schema.run_id_for(CONTROL, SCREEN_SEED)
    lr1_id = schema.run_id_for(LR1, SCREEN_SEED)
    lr4_id = schema.run_id_for(LR4, SCREEN_SEED)
    wd0_id = schema.run_id_for(WD0, SCREEN_SEED)

    expect_no_data("missing_run", lambda d: shutil.rmtree(d / wd0_id))
    expect_no_data("missing_eval", lambda d: (d / lr4_id / "eval.json").unlink())
    expect_no_data("extra_wrong_seed_dir",
                   lambda d: (d / f"{CONTROL}_s20270130").mkdir())
    expect_no_data("extra_arm_dir",
                   lambda d: (d / f"muon_lr002_s{SCREEN_SEED}").mkdir())
    expect_no_data("extra_file", lambda d: (d / "notes.txt").write_text("extra"))
    expect_no_data("corrupt_run",
                   lambda d: (d / lr1_id / "run.json").write_text("{bad"))
    expect_no_data("corrupt_eval",
                   lambda d: (d / lr1_id / "eval.json").write_text("{bad"))
    expect_no_data("run_not_object",
                   lambda d: (d / lr1_id / "run.json").write_text("[]"))
    expect_no_data("eval_two_entries",
                   lambda d: (d / lr1_id / "eval.json").write_text(
                       json.dumps(json.loads((d / lr1_id / "eval.json")
                                             .read_text()) * 2)))
    expect_no_data("duplicate_run_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, LR1, SCREEN_SEED, 3.15,
                       duplicate_run_key="seed"))
    expect_no_data("duplicate_eval_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, LR1, SCREEN_SEED, 3.15,
                       duplicate_eval_key="ppl"))
    expect_no_data("run_json_duplicate_manual", lambda d: (d / lr4_id / "run.json").write_text(
        (d / lr4_id / "run.json").read_text().replace(
            '"schema_version": 1,', '"schema_version": 1, "arm": "x",', 1)))

    def mutate_run(field, value, rid=lr1_id):
        def fn(d):
            p = d / rid / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("harness", "other"), ("phase", "confirmation"),
            ("phase_key", C1_KEY), ("candidate", "lr001"),
            ("round", "bad"), ("name", "bad"), ("run_id", "bad"),
            ("arm", CONTROL), ("seed", SCREEN_SEED + 1), ("run_index", 1),
            ("tokens", 1), ("steps", 3051), ("params", 63389184),
            ("params_expected", 63389184), ("baseline_params", 1),
            ("config_sha256_lf", "0" * 64),
            ("config_canonical_sha256", "0" * 64),
            ("source_manifest_sha256", "0" * 64),
            ("config_matches_expected", False),
            ("optimizer_name", "adamw"),
            ("source_commit", "0" * 40), ("family", "bad"),
            ("train_wall_seconds", 0), ("tok_s", -1),
            ("peak_memory_mib", 0), ("peak_gpu_memory_mib", -1),
            ("peak_rss_mb", -1), ("ppl", 0), ("bpb", -1)]:
        expect_no_data(f"tamper_run_{field}", mutate_run(field, value))

    # Optimizer config per-arm tampering (wrong lr or wd).
    def mutate_run_oc(mut, name):
        def fn(d):
            p = d / lr1_id / "run.json"
            obj = json.loads(p.read_text())
            mut(obj["optimizer_config"])
            _write_json(p, obj)
        return fn
    expect_no_data("tamper_run_opt_lr",
                   mutate_run_oc(lambda oc: oc.__setitem__("muon_lr", 0.02), "x"))
    expect_no_data("tamper_run_opt_wd",
                   mutate_run_oc(lambda oc: oc.__setitem__("muon_wd", 0.0), "x"))
    expect_no_data("tamper_run_opt_missing",
                   mutate_run_oc(lambda oc: oc.pop("muon_ns_steps"), "x"))

    def mutate_ckpt(mut, name):
        def fn(d):
            p = d / lr1_id / "run.json"
            obj = json.loads(p.read_text())
            mut(obj["checkpoint"])
            _write_json(p, obj)
        return fn
    expect_no_data("tamper_ckpt_step",
                   mutate_ckpt(lambda c: c.__setitem__("step", 3000), "x"))
    expect_no_data("tamper_ckpt_opt_lr",
                   mutate_ckpt(lambda c: c["optimizer_config"].__setitem__(
                       "muon_lr", 0.04), "x"))
    expect_no_data("tamper_ckpt_opt_name",
                   mutate_ckpt(lambda c: c.__setitem__(
                       "optimizer_name", "adamw"), "x"))

    def mutate_eval(mut, name, rid=lr1_id):
        def fn(d):
            p = d / rid / "eval.json"
            obj = json.loads(p.read_text())
            mut(obj[0])
            _write_json(p, obj)
        return fn

    for name, mut in [
            ("eval_loss_missing", lambda e: e.pop("loss")),
            ("eval_loss_nll_alias", lambda e: (
                e.pop("loss"), e.__setitem__("nll", 3.1))),
            ("eval_loss_negative", lambda e: e.__setitem__("loss", -1.0)),
            ("eval_loss_nan_string", lambda e: e.__setitem__("loss", "3.1")),
            ("eval_windows", lambda e: e.__setitem__("windows", 32)),
            ("eval_seq", lambda e: e.__setitem__("seq", 256)),
            ("eval_step", lambda e: e.__setitem__("step", 3051)),
            ("eval_seen", lambda e: e.__setitem__("seen", 1)),
            ("eval_params", lambda e: e.__setitem__("params", 63389184)),
            ("eval_ppl", lambda e: e.__setitem__("ppl", 0)),
            ("eval_bpb", lambda e: e.__setitem__("bpb", -1.0)),
            ("eval_config_modern_block",
             lambda e: e["config"].__setitem__("modern_block", False)),
            ("eval_config_rope",
             lambda e: e["config"].__setitem__("rope", False)),
            ("eval_config_rmsnorm",
             lambda e: e["config"].__setitem__("rmsnorm", False)),
            ("eval_config_swiglu",
             lambda e: e["config"].__setitem__("swiglu", False)),
            ("eval_config_qk_norm",
             lambda e: e["config"].__setitem__("qk_norm", False)),
            ("eval_config_value_residual",
             lambda e: e["config"].__setitem__("value_residual", False)),
            ("eval_config_gated_attn",
             lambda e: e["config"].__setitem__("gated_attn", False)),
            ("eval_config_modern_deltanet",
             lambda e: e["config"].__setitem__("modern_deltanet", True)),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_speedrun", lambda e: e["config"].__setitem__(
                "speedrun_tricks", True)),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.75)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff", 1024)),
            ("eval_config_extra", lambda e: e["config"].__setitem__(
                "unexpected_key", 1)),
    ]:
        expect_no_data(f"tamper_{name}", mutate_eval(mut, name))

    def mismatch_loss(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 3.0
        _write_json(p, obj)
    expect_no_data("tamper_run_eval_loss_mismatch", mismatch_loss)

    def mismatch_ppl(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["ppl"] = 123.0
        _write_json(p, obj)
    expect_no_data("tamper_run_ppl_mismatch", mismatch_ppl)

    def cmd_replace(flag, value, rid=lr1_id):
        def fn(d):
            p = d / rid / "run.json"
            obj = json.loads(p.read_text())
            idx = obj["cmd"].index(flag)
            obj["cmd"][idx + 1] = value
            _write_json(p, obj)
        return fn
    expect_no_data("tamper_cmd_step", cmd_replace("--steps", "3051"))
    expect_no_data("tamper_cmd_ff", cmd_replace("--ff", "1024"))
    expect_no_data("tamper_cmd_lr", cmd_replace("--lr", "0.001"))
    expect_no_data("tamper_cmd_muon_lr", cmd_replace("--muon-lr", "0.02"))
    expect_no_data("tamper_cmd_muon_wd", cmd_replace("--muon-wd", "0.0"))

    def add_bad_flag(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"].append("--max-tokens")
        obj["cmd"].append("1")
        _write_json(p, obj)
    expect_no_data("tamper_cmd_forbidden_flag", add_bad_flag)

    def del_flag(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        del obj["cmd"][obj["cmd"].index("--no-checkpoint")]
        _write_json(p, obj)
    expect_no_data("tamper_cmd_no_checkpoint", del_flag)

    def cmd_drop_muon(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--optimizer")
        del obj["cmd"][i:i + 2]
        _write_json(p, obj)
    expect_no_data("tamper_cmd_drop_muon", cmd_drop_muon)

    def cmd_dup_flag(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"] += ["--steps", "3052"]
        _write_json(p, obj)
    expect_no_data("tamper_cmd_duplicate_flag", cmd_dup_flag)

    def eval_cmd_windows(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["eval_cmd"].index("--windows")
        obj["eval_cmd"][i + 1] = "32"
        _write_json(p, obj)
    expect_no_data("tamper_eval_cmd_windows", eval_cmd_windows)

    def eval_cmd_device(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["eval_cmd"].index("--device")
        obj["eval_cmd"][i + 1] = "cpu"
        _write_json(p, obj)
    expect_no_data("tamper_eval_cmd_device", eval_cmd_device)

    def tamper_corpus(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["corpus"]["sha256"] = "0" * 64
        _write_json(p, obj)
    expect_no_data("tamper_corpus_sha", tamper_corpus)

    def tamper_arch(d):
        p = d / lr1_id / "run.json"
        obj = json.loads(p.read_text())
        obj["architecture_config"]["modern_block"] = False
        _write_json(p, obj)
    expect_no_data("tamper_arch_config", tamper_arch)

    def swap_control_eval(d):
        p = d / ctrl_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 1.0
        _write_json(p, obj)
    expect_no_data("tamper_control_loss_mismatch", swap_control_eval)


# ---------------------------------------------------------------------------
# Confirmation aggregate gate tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", CONFIRM_KEYS)
def test_confirmation_pass_fail_gate(tmp_path: Path, key: str):
    art = make_confirm_artifacts(
        tmp_path / f"{key}_pass", key,
        default_confirm_losses(key, (-0.10, -0.11, -0.12)))
    rc, s, probs = run_agg(art, key, tmp_path / f"{key}_pass.json")
    assert rc == 0 and probs == [] and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "PASS"
    assert s["overall"]["gate_pass"] is True
    assert s["phase_key"] == key
    assert s["candidate"] == load_cfg(key)["candidate"]
    assert s["aggregate"]["per_seed_deltas_nats"] == pytest.approx(
        [-0.10, -0.11, -0.12])
    assert s["aggregate"]["mean_delta_nats"] == pytest.approx(-0.11)
    assert s["aggregate"]["sd_delta_nats"] == pytest.approx(0.01)
    assert s["aggregate"]["paired_effect_size_dz"] == pytest.approx(-11.0)
    assert s["overall"]["conditions"] == {
        "config_valid": True,
        "all_6_runs_valid": True,
        "all_3_per_seed_deltas_negative": True,
        "mean_delta_lte_minus_0_01": True,
    }
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True
    assert s["aggregate"]["params"] == {
        CONTROL: EXPECTED_PARAMS,
        load_cfg(key)["decision"]["candidate_arm"]: EXPECTED_PARAMS,
    }
    for field in ("mean_comparator_eval_loss", "mean_candidate_eval_loss",
                  "mean_comparator_wall_seconds", "mean_candidate_tok_s",
                  "mean_comparator_peak_memory_mib"):
        assert s["aggregate"][field] is not None
    # FAIL: one positive seed cannot be rescued by a strong mean.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_pos", key,
        default_confirm_losses(key, (-0.20, 0.01, -0.20)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_fail_pos.json")
    assert rc == 0 and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is False
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is True
    # FAIL: all negative but mean above -0.01.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_mean", key,
        default_confirm_losses(key, (-0.005, -0.006, -0.007)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_fail_mean.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is True
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is False
    # FAIL: zero delta is not strictly negative.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_zero", key,
        default_confirm_losses(key, (-0.10, 0.0, -0.10)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_fail_zero.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is False


@pytest.mark.parametrize("key", CONFIRM_KEYS)
def test_confirmation_threshold_boundary_1e12(tmp_path: Path, key: str):
    art = make_confirm_artifacts(
        tmp_path / f"{key}_exact", key,
        default_confirm_losses(key, (-0.01, -0.01, -0.01)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_exact.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"
    d_bad = -0.01 + 2e-12
    art = make_confirm_artifacts(
        tmp_path / f"{key}_outside", key,
        default_confirm_losses(key, (d_bad, d_bad, d_bad)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_outside.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is False
    d_ok = -0.01 + 0.5e-13
    art = make_confirm_artifacts(
        tmp_path / f"{key}_inside", key,
        default_confirm_losses(key, (d_ok, d_ok, d_ok)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_inside.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"


@pytest.mark.parametrize("key", CONFIRM_KEYS)
def test_confirmation_fail_closed_cases(tmp_path: Path, key: str):
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    base = tmp_path / f"{key}_base"
    art = make_confirm_artifacts(base, key, default_confirm_losses(key))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_ok.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"
    r50 = schema.run_id_for(cand, CONFIRM_SEEDS[0])
    r51 = schema.run_id_for(cand, CONFIRM_SEEDS[1])
    r_ctrl = schema.run_id_for(CONTROL, CONFIRM_SEEDS[0])

    def expect_no_data(name: str, mutator):
        d = base / name
        shutil.copytree(art, d)
        mutator(d)
        out = tmp_path / f"{key}_{name}.json"
        rc2, s2, probs = run_agg(d, key, out)
        assert rc2 == 1, (key, name)
        assert s2["integrity_ok"] is False, (key, name)
        assert s2["overall"]["verdict"] == "NO-DATA", (key, name)
        assert s2["overall"]["gate_pass"] is False
        assert probs
        return s2, probs

    expect_no_data("missing_run", lambda d: shutil.rmtree(d / r51))
    expect_no_data("missing_eval",
                   lambda d: (d / r50 / "eval.json").unlink())
    expect_no_data("extra_dir",
                   lambda d: (d / f"{CONTROL}_s{SCREEN_SEED}").mkdir())
    other_cand = "lr004" if cfg["candidate"] != "lr004" else "lr001"
    expect_no_data("extra_wrong_candidate",
                   lambda d: (d / f"modern_muon_{other_cand}_s20270201").mkdir())
    expect_no_data("extra_file", lambda d: (d / "extra.json").write_text("{}"))
    expect_no_data("corrupt_run",
                   lambda d: (d / r50 / "run.json").write_text("{bad"))
    expect_no_data("duplicate_seed_key",
                   lambda d: (d / r_ctrl / "run.json").write_text(
                       (d / r_ctrl / "run.json").read_text().replace(
                           '"schema_version": 1,',
                           '"schema_version": 1, "seed": 20270201,', 1)))

    def mutate_run(rid, field, value):
        def fn(d):
            p = d / rid / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("params", 63389184),
            ("params_expected", EXPECTED_PARAMS + 123),
            ("seed", CONFIRM_SEEDS[1]), ("run_id", "bad"),
            ("arm", CONTROL), ("round", "bad"), ("phase", "screen"),
            ("phase_key", SCREEN_KEY),
            ("candidate", other_cand),
            ("optimizer_name", "adamw"),
            ("config_sha256_lf", "1" * 64),
            ("config_canonical_sha256", "1" * 64),
            ("source_manifest_sha256", "1" * 64),
            ("config_matches_expected", False),
            ("tokens", 1), ("steps", 3051), ("run_index", 99)]:
        expect_no_data(f"tamper_{field}", mutate_run(r50, field, value))

    # Candidate optimizer config tampered to control values.
    def mutate_cand_oc(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["optimizer_config"] = copy.deepcopy(
            load_cfg(SCREEN_KEY)["arms"][CONTROL]["optimizer_config"])
        _write_json(p, obj)
    expect_no_data("tamper_candidate_optimizer_config", mutate_cand_oc)

    expect_no_data("seed_pair_mismatch",
                   mutate_run(r_ctrl, "seed", CONFIRM_SEEDS[1]))

    def swap_run_indices(d):
        p0 = d / r_ctrl / "run.json"
        p1 = d / r50 / "run.json"
        a = json.loads(p0.read_text()); b = json.loads(p1.read_text())
        a["run_index"], b["run_index"] = b["run_index"], a["run_index"]
        _write_json(p0, a); _write_json(p1, b)
    expect_no_data("run_index_swapped", swap_run_indices)

    def tamper_eval(rid, mut):
        def fn(d):
            p = d / rid / "eval.json"
            obj = json.loads(p.read_text())
            mut(obj[0])
            _write_json(p, obj)
        return fn

    for name, mut in [
            ("eval_loss_missing", lambda e: e.pop("loss")),
            ("eval_nll_alias", lambda e: (e.pop("loss"),
                                          e.__setitem__("nll", 3.0))),
            ("eval_val_loss_alias", lambda e: (e.pop("loss"),
                                               e.__setitem__("val_loss", 3.0))),
            ("eval_windows", lambda e: e.__setitem__("windows", 32)),
            ("eval_seq", lambda e: e.__setitem__("seq", 256)),
            ("eval_step", lambda e: e.__setitem__("step", 1)),
            ("eval_seen", lambda e: e.__setitem__("seen", 1)),
            ("eval_params", lambda e: e.__setitem__("params", 63389184)),
            ("eval_ppl_missing", lambda e: e.pop("ppl")),
            ("eval_bpb_negative", lambda e: e.__setitem__("bpb", -0.1)),
            ("eval_config_params", lambda e: e["config"].__setitem__(
                "params", 1)),
            ("eval_config_modern_off", lambda e: e["config"].__setitem__(
                "modern_block", False)),
            ("eval_config_rope_off", lambda e: e["config"].__setitem__(
                "rope", False)),
            ("eval_config_speedrun", lambda e: e["config"].__setitem__(
                "speedrun_tricks", True)),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.25)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff", 1024)),
    ]:
        expect_no_data(f"tamper_{name}", tamper_eval(r50, mut))

    def eval_loss_mismatch(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 2.0
        _write_json(p, obj)
    expect_no_data("run_eval_loss_mismatch", eval_loss_mismatch)

    def cmd_tamper(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--muon-lr")
        obj["cmd"][i + 1] = "0.01" if cfg["candidate"] == "wd0" else "0.02"
        _write_json(p, obj)
    expect_no_data("cmd_wrong_muon_lr", cmd_tamper)

    def cmd_forbidden(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"] += ["--total-steps", "10"]
        _write_json(p, obj)
    expect_no_data("cmd_forbidden_flag", cmd_forbidden)

    def eval_cmd_device(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        i = obj["eval_cmd"].index("--device")
        obj["eval_cmd"][i + 1] = "cpu"
        _write_json(p, obj)
    expect_no_data("eval_cmd_device", eval_cmd_device)

    def corpus_tamper(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["corpus"]["sha256"] = "f" * 64
        _write_json(p, obj)
    expect_no_data("corpus_tamper", corpus_tamper)

    def checkpoint_tamper(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["checkpoint"]["seen"] = 1
        _write_json(p, obj)
    expect_no_data("checkpoint_tamper", checkpoint_tamper)

    def checkpoint_opt_tamper(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["checkpoint"]["optimizer_config"]["muon_lr"] = 0.03
        _write_json(p, obj)
    expect_no_data("checkpoint_opt_tamper", checkpoint_opt_tamper)


def test_confirmation_config_mismatch_and_tampered_config_file(tmp_path: Path):
    cfg = load_cfg(C1_KEY)
    art = make_confirm_artifacts(
        tmp_path / "art", C1_KEY, default_confirm_losses(C1_KEY))
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["decision"]["mean_delta_threshold_nats"] = -0.5
    bad_path = tmp_path / "bad_config.json"
    _write_json(bad_path, bad_cfg)
    rc = agg.main(["--artifacts", str(art), "--config", str(bad_path),
                   "--out", str(tmp_path / "bad.json")])
    s = json.loads((tmp_path / "bad.json").read_text())
    assert rc == 1 and s["integrity_ok"] is False
    assert s["overall"]["verdict"] == "NO-DATA"
    rc = agg.main(["--artifacts", str(art), "--config",
                   str(tmp_path / "missing.json"), "--out",
                   str(tmp_path / "missing.json.out")])
    assert rc == 1
    rc, s2, _ = run_agg(art, SCREEN_KEY, tmp_path / "wrong_phase.json")
    assert rc == 1 and s2["overall"]["verdict"] == "NO-DATA"
    rc = agg.main(["--artifacts", str(tmp_path / "no_dir"), "--config",
                   str(CONFIG_PATHS[C1_KEY]), "--out",
                   str(tmp_path / "nodir.json")])
    s3 = json.loads((tmp_path / "nodir.json").read_text())
    assert rc == 1 and s3["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Runner tests
# ---------------------------------------------------------------------------

def _full_optimizer_config(cfg: dict, arm: str) -> dict:
    oc = dict(cfg["arms"][arm]["optimizer_config"])
    oc.update({"betas": list(cfg["optimizer"]["adamw_betas"]),
               "weight_decay": cfg["optimizer"]["adamw_weight_decay"],
               "eps": 1e-8})
    return oc


def _make_fake_runner_env(monkeypatch, cfg: dict, losses_by_arm_seed: dict):
    key = cfg["phase_key"]
    calls = {"train": [], "eval": []}

    def fake_run_logged(cmd, env, cwd, console_log, on_row=None, append=True,
                        sample_interval=2.0):
        console_log.parent.mkdir(parents=True, exist_ok=True)
        console_log.write_text("fake console\n", encoding="utf-8")
        if any(x.endswith("train_dense_lm.py") for x in cmd):
            arm = None
            for a in cfg["arms"]:
                if f"/arms/{a}/" in cmd[1] or f"\\arms\\{a}\\" in cmd[1]:
                    arm = a
                    break
            assert arm is not None
            seed = int(cmd[cmd.index("--seed") + 1])
            calls["train"].append((arm, seed, list(cmd)))
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            (out / "model.pt").write_text("FINAL", encoding="utf-8")
            if on_row:
                on_row({"step": 3052, "tokens": 400031744,
                        "loss": 3.0, "elapsed_s": 2300.0, "tok_s": 173927.0,
                        "val_loss": 3.1})
            return 0, [{"step": 3052, "tokens": 400031744, "loss": 3.0,
                        "elapsed_s": 2300.0, "tok_s": 173927.0,
                        "val_loss": 3.1}], {
                "peak_memory_mib": 12345.0,
                "peak_gpu_memory_mib": 11000.0, "peak_rss_mb": 2500.0}
        if any(x.endswith("eval_pretrain.py") for x in cmd):
            arm = None
            for a in cfg["arms"]:
                if f"/arms/{a}/" in cmd[1] or f"\\arms\\{a}\\" in cmd[1]:
                    arm = a
                    break
            assert arm is not None
            ckpt = Path(cmd[cmd.index("--checkpoint") + 1])
            rid = ckpt.parent.name
            seed = int(rid.rsplit("_s", 1)[1])
            calls["eval"].append((arm, seed, list(cmd)))
            loss = losses_by_arm_seed[(arm, seed)]
            out = Path(cmd[cmd.index("--out") + 1])
            cfg_subset = copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"])
            params = cfg["arms"][arm]["expected_params"]
            entry = {
                "checkpoint": str(ckpt),
                "params": params, "config": cfg_subset, "loss": loss,
                "ppl": math.exp(loss), "bpb": loss / math.log(2.0) * 0.77,
                "tokens": 32768, "bytes": 126114, "windows": 64, "seq": 512,
                "step": 3052, "seen": 400031744,
            }
            _write_json(out, [entry])
            return 0, [], {"peak_memory_mib": 9000.0}
        raise AssertionError(f"unexpected cmd {cmd}")

    def fake_checkpoint_info(path, logfile):
        txt = path.read_text(encoding="utf-8") if path.is_file() else ""
        rid = path.parent.parent.name
        arm = None
        for a in cfg["arms"]:
            if rid.startswith(a + "_s"):
                arm = a
                break
        assert arm is not None, rid
        step = 100 if txt == "INTERMEDIATE" else 3052
        seen = step * 131072
        return {
            "step": step, "seen": seen,
            "params": cfg["arms"][arm]["expected_params"],
            "config": copy.deepcopy(cfg["arms"][arm]["expected_config_subset"]),
            "optimizer_name": "muon",
            "optimizer_config": _full_optimizer_config(cfg, arm),
            "base_lr": cfg["recipe"]["lr"],
            "warmup": cfg["recipe"]["warmup"],
            "config_matches_expected": True,
        }

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms", lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(
        runner, "verify_corpus", lambda path, cfg_, log: {
            "bytes": 1000000000, "tokens": 500000000, "min_id": 0,
            "max_id": 8191, "out_of_vocab": 0,
            "sha256": cfg["corpus"]["shard_sha256"],
            "verified_utc": "2026-12-29T00:00:00Z"})
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", fake_checkpoint_info)
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)
    return calls


def _prepare_runner_ws(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    data_dir = path / "data"
    data_dir.mkdir(exist_ok=True)
    tok_src = bundle.resolve_tokenizer(REPO, None)
    shutil.copy2(tok_src, data_dir / "chat_en_bpe8k.json")
    return path


def test_runner_smoke_all_phases_and_skip_and_resume(tmp_path: Path,
                                                    monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws")
    cfg_s = load_cfg(SCREEN_KEY)
    losses_s = default_screen_losses(3.20, 3.15, 3.195, 3.196)
    calls = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "done" and st["phase_key"] == "screen"
    assert len(st["completed_runs"]) == 4
    art_s = ws / "artifacts" / "screen"
    rc_a, sum_s, probs_s = run_agg(art_s, SCREEN_KEY, tmp_path / "sum_s.json")
    assert rc_a == 0 and probs_s == [] and sum_s["integrity_ok"]
    assert sum_s["overall"]["selected_candidate"] == "lr001"
    assert len(calls["train"]) == 4 and len(calls["eval"]) == 4

    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done" and st2["completed_runs"] == st["completed_runs"]

    # All three confirmation phases in the same workspace: phase-scoped
    # artifacts/status do not collide with screen or each other.
    for key, cand in ((C1_KEY, "lr001"), (C4_KEY, "lr004"), (CW_KEY, "wd0")):
        cfg_c = load_cfg(key)
        losses_c = default_confirm_losses(key)
        calls_c = _make_fake_runner_env(monkeypatch, cfg_c, losses_c)
        rc = runner.main(["--phase", "confirmation", "--candidate", cand,
                          "--config", str(CONFIG_PATHS[key]),
                          "--workspace", str(ws)])
        assert rc == 0, key
        assert (ws / f"status_{cfg_c['phase_key']}.json").is_file()
        assert (ws / "artifacts" / cfg_c["phase_key"]).is_dir()
        assert (ws / "status_screen.json").is_file()
        assert len(calls_c["train"]) == 6
        rc_b, sum_c, probs_c = run_agg(
            ws / "artifacts" / cfg_c["phase_key"], key,
            tmp_path / f"sum_{cand}.json")
        assert rc_b == 0 and probs_c == []
        assert sum_c["overall"]["verdict"] == "PASS"

    # Partial checkpoint resume: intermediate checkpoint gets --resume.
    ws2 = _prepare_runner_ws(tmp_path / "ws_resume")
    rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
    run0 = ws2 / "artifacts" / "screen" / rid0
    (run0 / "ckpt").mkdir(parents=True)
    (run0 / "ckpt" / "model.pt").write_text("INTERMEDIATE", encoding="utf-8")
    calls5 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws2)])
    assert rc == 0
    assert "--resume" in calls5["train"][0][2]
    assert "--resume" not in calls5["train"][1][2]
    st5 = json.loads((ws2 / "status_screen.json").read_text())
    assert st5["state"] == "done" and len(st5["completed_runs"]) == 4


def test_runner_eval_validation_failure_marks_failed(tmp_path: Path,
                                                     monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws_fail")
    cfg = load_cfg(SCREEN_KEY)
    losses = default_screen_losses()

    def bad_eval_run_logged(cmd, env, cwd, console_log, on_row=None,
                            append=True, sample_interval=2.0):
        if any(x.endswith("train_dense_lm.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            (out / "model.pt").write_text("FINAL")
            return 0, [], {"peak_memory_mib": 100.0,
                           "peak_gpu_memory_mib": 90.0,
                           "peak_rss_mb": 50.0}
        out = Path(cmd[cmd.index("--out") + 1])
        _write_json(out, [{"loss": 3.1}])
        return 0, [], {"peak_memory_mib": 10.0}

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms", lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(
        runner, "verify_corpus", lambda path, cfg_, log: {
            "bytes": 1000000000, "tokens": 500000000, "min_id": 0,
            "max_id": 8191, "out_of_vocab": 0,
            "sha256": cfg["corpus"]["shard_sha256"],
            "verified_utc": "2026-12-29T00:00:00Z"})
    monkeypatch.setattr(runner, "run_logged", bad_eval_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", lambda path, logfile: {
        "step": 3052, "seen": 400031744,
        "params": cfg["arms"][CONTROL]["expected_params"],
        "config": copy.deepcopy(
            cfg["arms"][CONTROL]["expected_config_subset"]),
        "optimizer_name": "muon",
        "optimizer_config": _full_optimizer_config(cfg, CONTROL),
        "base_lr": cfg["recipe"]["lr"], "warmup": cfg["recipe"]["warmup"],
        "config_matches_expected": True})
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc == 2
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "failed"
    assert st["failed"] and any(v.get("stage") == "eval"
                                for v in st["failed"].values())
    assert not (ws / "artifacts" / "screen" / schema.run_id_for(
        CONTROL, SCREEN_SEED) / "run.json").exists()


def test_checkpoint_matches_expected_optimizer_and_architecture():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        for arm in cfg["arms"]:
            info = {
                "step": 3052, "seen": 400031744,
                "params": EXPECTED_PARAMS,
                "config": copy.deepcopy(
                    cfg["arms"][arm]["expected_config_subset"]),
                "optimizer_name": "muon",
                "optimizer_config": _full_optimizer_config(cfg, arm),
                "base_lr": 0.0006, "warmup": 16,
            }
            assert runner.checkpoint_matches_expected(cfg, arm, info)
            bad = copy.deepcopy(info)
            bad["optimizer_config"]["muon_lr"] = (
                0.04 if cfg["arms"][arm]["optimizer_config"]["muon_lr"]
                != 0.04 else 0.02)
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)
            bad = copy.deepcopy(info)
            bad["optimizer_config"]["muon_wd"] = (
                0.0 if cfg["arms"][arm]["optimizer_config"]["muon_wd"]
                != 0.0 else 0.1)
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)
            bad = copy.deepcopy(info)
            bad["optimizer_name"] = "adamw"
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)
            bad = copy.deepcopy(info)
            bad["config"]["modern_block"] = False
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)
            bad = copy.deepcopy(info)
            bad["warmup"] = 8
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)
            bad = copy.deepcopy(info)
            bad["base_lr"] = 0.001
            assert not runner.checkpoint_matches_expected(cfg, arm, bad)


def test_runner_rejects_bad_phase_candidate_and_preflight(tmp_path: Path):
    assert runner.main(["--phase", "screen", "--candidate", "lr001"]) == 2
    assert runner.main(["--phase", "confirmation"]) == 2
    assert runner.main(["--phase", "confirmation", "--candidate", "lr001",
                        "--config", str(CONFIG_PATHS[C4_KEY])]) == 2
    p, key = schema.resolve_config_path("screen", None, None, RESEARCH)
    assert key == SCREEN_KEY and p.name == schema.EXPECTED_CONFIG_FILE[SCREEN_KEY]
    for cand, key in (("lr001", C1_KEY), ("lr004", C4_KEY), ("wd0", CW_KEY)):
        p, k = schema.resolve_config_path("confirmation", cand, None, RESEARCH)
        assert k == key and p.name == schema.EXPECTED_CONFIG_FILE[key]
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", "lr001", None, RESEARCH)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None, None, RESEARCH)


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-muontest", pod_id="pod-id-1",
                  huid="huid-1", ip="10.0.0.5", port=22022):
    return {"id": pod_id, "huid": huid, "name": name, "ip": ip,
            "ports": {"22": port}}


def _status_doc(cfg: dict, state="done", completed=None, failed=None):
    key = cfg["phase_key"]
    raw_sha = config_raw_sha(key)
    ids = completed if completed is not None else schema.expected_run_ids(cfg)
    return {
        "harness": schema.EXPECTED_HARNESS,
        "phase": cfg["phase"],
        "phase_key": key,
        "candidate": cfg["candidate"],
        "name": cfg["name"],
        "round": cfg["round"],
        "seeds": list(cfg["seeds"]),
        "config_sha256": raw_sha,
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[key],
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key],
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "state": state,
        "failed": failed if failed is not None else {},
        "completed_runs": ids,
        "total_runs": len(schema.expected_run_ids(cfg)),
    }


def _make_tar_from_tree(src_root: Path, tar_path: Path) -> None:
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "w:gz") as tf:
        for p in sorted(src_root.rglob("*")):
            if p.is_file():
                tf.add(p, arcname=p.relative_to(src_root).as_posix())


def _make_staging_tree(staging: Path, cfg: dict, losses: dict,
                       *, status: dict | None = None) -> dict:
    key = cfg["phase_key"]
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    art = staging / "artifacts" / key
    for (arm, seed), loss in losses.items():
        write_run_pair(cfg, art, arm, seed, loss)
        rdir = art / schema.run_id_for(arm, seed)
        (rdir / "train_console.log").write_text("train console\n",
                                                encoding="utf-8")
        (rdir / "eval_console.log").write_text("eval console\n",
                                               encoding="utf-8")
    _write_json(art / "pod_summary.json", {
        "harness": schema.EXPECTED_HARNESS, "phase": cfg["phase"],
        "phase_key": key, "candidate": cfg["candidate"],
        "name": cfg["name"], "round": cfg["round"],
        "seeds": list(cfg["seeds"]),
        "completed_runs": schema.expected_run_ids(cfg),
        "failed": {}, "final_validation_problems": [],
    })
    _write_json(art / "corpus_meta.json", {
        "bytes": 1000000000, "tokens": 500000000,
        "sha256": cfg["corpus"]["shard_sha256"]})
    (art / "runner.log").write_text("runner log\n", encoding="utf-8")
    status_obj = status if status is not None else _status_doc(cfg)
    _write_json(staging / f"status_{key}.json", status_obj)
    (staging / "research").mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG_PATHS[key],
                 staging / "research" / CONFIG_PATHS[key].name)
    shutil.copy2(RESEARCH / schema.UMBRELLA_CONFIG_FILE,
                 staging / "research" / schema.UMBRELLA_CONFIG_FILE)
    _write_json(staging / "pins.json", {"schema_version": 1})
    return {"staging": staging, "artifacts": art, "status": status_obj}


def _make_manifest(out_dir: Path, cfg: dict, staging: Path,
                   pod: dict) -> Path:
    key = cfg["phase_key"]
    prefix = f"muon_geometry_{key}"
    art_dir = out_dir / f"{prefix}_artifacts"
    if art_dir.exists():
        shutil.rmtree(art_dir)
    shutil.copytree(staging, art_dir)
    files = sorted(p for p in art_dir.rglob("*") if p.is_file())
    recs = [{
        "path": p.relative_to(art_dir).as_posix(),
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    } for p in files]
    manifest = {
        "harness": schema.EXPECTED_HARNESS, "phase": cfg["phase"],
        "phase_key": key, "candidate": cfg["candidate"],
        "round": cfg["round"], "name": cfg["name"],
        "seeds": list(cfg["seeds"]),
        "generated_utc": "2026-12-29T00:00:00Z",
        "config_sha256": config_raw_sha(key),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[key],
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key],
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "pod": {"name": pod["name"], "id": pod["id"],
                "huid": pod["huid"], "ip": pod["ip"],
                "port": pod["ports"]["22"]},
        "tar_path": str(out_dir / f"{prefix}_results.tar.gz"),
        "tar_bytes": 1, "tar_sha256": "0" * 64,
        "excluded_patterns": list(watch.EXCLUDED_PATTERNS),
        "count": len(recs), "bytes": sum(x["bytes"] for x in recs),
        "files": recs,
    }
    mpath = out_dir / f"{prefix}_artifacts_manifest.json"
    _write_json(mpath, manifest)
    return mpath


def _watch_args(phase: str, candidate: str | None, pod_info: Path,
                out_dir: Path, config_path: Path, tmp_path: Path,
                *extra) -> list[str]:
    args = [
        "--pod-info", str(pod_info), "--out-dir", str(out_dir),
        "--poll-seconds", "0", "--timeout-hours", "1",
        "--ssh-key", str(tmp_path / "id_dummy"),
        "--known-hosts-dir", str(tmp_path / "kh"),
        "--lium-bin", "lium", "--python", sys.executable,
        "--aggregate-script", str(RESEARCH / "muon_geometry_aggregate.py"),
        "--config", str(config_path), "--phase", phase,
    ]
    if candidate:
        args += ["--candidate", candidate]
    args += list(extra)
    return args


def _run_watcher_scenario(tmp_path: Path, monkeypatch, key: str, scenario: str,
                          losses: dict | None = None,
                          stale: bool = False):
    cfg = load_cfg(key)
    phase = cfg["phase"]
    candidate = cfg["candidate"]
    prefix = f"muon_geometry_{key}"
    out_dir = tmp_path / "watch_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_info = tmp_path / "pod.json"
    pod = _pod_info_doc()
    _write_json(pod_info, pod)
    if losses is None:
        losses = (default_screen_losses(3.20, 3.15, 3.195, 3.196)
                  if key == SCREEN_KEY else default_confirm_losses(key))
    staging = tmp_path / "staging"
    status = _status_doc(cfg)
    if scenario == "runner_failed":
        status = _status_doc(cfg, state="failed", completed=[],
                             failed={schema.expected_run_ids(cfg)[0]:
                                     {"stage": "train", "error": "boom"}})
    _make_staging_tree(staging, cfg, losses, status=status)
    if scenario == "artifacts_invalid":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "run.json"
        p.write_text("{broken", encoding="utf-8")
    if scenario == "artifacts_tampered_loss":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 1.0
        _write_json(p, obj)
    if stale:
        for name in (f"{prefix}_watch_done.json",
                     f"{prefix}_watch_failed.json",
                     f"{prefix}_summary.json",
                     f"{prefix}_aggregate.log"):
            (out_dir / name).write_text("STALE", encoding="utf-8")
    calls = {"ssh": [], "scp": [], "lium": [], "agg": [], "timeouts": []}
    state = {"removed": False, "status_polls": 0}

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "ssh":
            remote = cmd[-1]
            calls["ssh"].append(remote)
            if "status_" in remote and "__DRIVER_ALIVE__" in remote:
                state["status_polls"] += 1
                if scenario in ("watch_timeout", "status_incomplete"):
                    st = dict(status); st["state"] = "training"
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps(st) + "\n__DRIVER_ALIVE__=1\n", "")
                if scenario == "driver_dead":
                    return subprocess.CompletedProcess(
                        cmd, 0, "{bad status\n__DRIVER_ALIVE__=0\n", "")
                if scenario == "status_bad_completed":
                    st = dict(status)
                    st["completed_runs"] = schema.expected_run_ids(cfg)[:1]
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps(st) + "\n__DRIVER_ALIVE__=1\n", "")
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps(status) + "\n__DRIVER_ALIVE__=1\n", "")
            if "diagnostics_" in remote:
                return subprocess.CompletedProcess(cmd, 1, "", "diag fail")
            if remote.strip().startswith("tar -czf"):
                if scenario == "remote_tar_timeout":
                    raise subprocess.TimeoutExpired(cmd, timeout)
                if scenario == "remote_tar_fail":
                    return subprocess.CompletedProcess(cmd, 1, "", "tar err")
                return subprocess.CompletedProcess(cmd, 0, "", "")
            if "MISSING:" in remote:
                if scenario == "remote_missing":
                    return subprocess.CompletedProcess(
                        cmd, 0, "MISSING:artifacts/x/ckpt/model.pt\n", "")
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd[0] == "scp":
            calls["scp"].append(cmd[-1])
            if "diagnostics" in " ".join(cmd):
                return subprocess.CompletedProcess(cmd, 1, "", "no diag")
            if scenario == "scp_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "scp_fail":
                return subprocess.CompletedProcess(cmd, 1, "", "scp err")
            _make_tar_from_tree(staging, Path(cmd[-1]))
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd[0] == "lium":
            calls["lium"].append(cmd)
            if cmd[1] == "rm":
                if scenario != "removal_unverified":
                    state["removed"] = True
                return subprocess.CompletedProcess(
                    cmd, 0, "Removed pod\n", "")
            if cmd[1] == "ps":
                if scenario in ("removal_unverified", "recover_pod_still"):
                    if scenario == "recover_pod_still" and state["removed"]:
                        return subprocess.CompletedProcess(cmd, 0, "[]", "")
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps([pod]), "")
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "muon_geometry_aggregate.py" in " ".join(cmd):
            calls["agg"].append(cmd)
            if scenario == "aggregate_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "aggregate_error":
                raise RuntimeError("agg boom")
            if scenario == "aggregate_rc1":
                return subprocess.CompletedProcess(cmd, 1, "no data", "")
            if scenario == "summary_no_write":
                return subprocess.CompletedProcess(cmd, 0, "rc0", "")
            art = cmd[cmd.index("--artifacts") + 1]
            out = cmd[cmd.index("--out") + 1]
            cfg_p = cmd[cmd.index("--config") + 1]
            summary, problems = agg.aggregate(art, cfg_p)
            if scenario == "summary_tamper_verdict" and key == SCREEN_KEY:
                summary["overall"]["verdict"] = "CANDIDATE_SELECTED"
                summary["overall"]["selected_candidate"] = "lr004"
                summary["overall"]["selected_arm"] = LR4
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["selected_candidate"] = "lr004"
                summary["aggregate"]["selected_arm"] = LR4
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["conditions"]["lr004_passed"] = True
                summary["overall"]["tie_break_applied"] = True
            elif scenario == "summary_tamper_verdict":
                summary["overall"]["verdict"] = "FAIL"
                summary["overall"]["gate_pass"] = False
                summary["overall"]["conditions"][
                    "mean_delta_lte_minus_0_01"] = False
                summary["aggregate"]["gate_pass"] = False
            elif scenario == "summary_tamper_config":
                summary["config_sha256"] = "0" * 64
            elif scenario == "summary_tamper_integrity":
                summary["integrity_ok"] = False
            elif scenario == "summary_tamper_problems":
                summary["problems"] = ["fake"]
            elif scenario == "summary_tamper_selected":
                summary["overall"]["selected_candidate"] = "lr004"
                summary["overall"]["selected_arm"] = LR4
            elif scenario == "summary_tamper_tiebreak":
                summary["overall"]["tie_break_applied"] = True
                summary["overall"]["selected_candidate"] = "lr001"
                summary["overall"]["selected_arm"] = LR1
                summary["aggregate"]["selected_candidate"] = "lr001"
                summary["aggregate"]["selected_arm"] = LR1
                summary["aggregate"]["tie_break_applied"] = True
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["lr001_passed"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["verdict"] = "CANDIDATE_SELECTED"
            elif scenario == "summary_tamper_passing":
                summary["overall"]["passing_candidates"] = ["lr004"]
                summary["aggregate"]["passing_candidates"] = ["lr004"]
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"overall": summary["overall"]}), "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    orig_time = watch.time.time
    if scenario in ("watch_timeout", "status_incomplete"):
        ticks = iter([0.0, 0.0, 1e12, 1e12])
        monkeypatch.setattr(watch.time, "time",
                            lambda: next(ticks, 1e12))
    try:
        rc = watch.main(_watch_args(
            phase, candidate, pod_info, out_dir,
            CONFIG_PATHS[key], tmp_path))
    finally:
        monkeypatch.setattr(watch.time, "time", orig_time)
    paths = {
        "out_dir": out_dir,
        "prefix": prefix,
        "done": out_dir / f"{prefix}_watch_done.json",
        "fail": out_dir / f"{prefix}_watch_failed.json",
        "summary": out_dir / f"{prefix}_summary.json",
        "manifest": out_dir / f"{prefix}_artifacts_manifest.json",
        "agg_log": out_dir / f"{prefix}_aggregate.log",
        "staging": staging,
        "artifacts_dir": out_dir / f"{prefix}_artifacts",
        "pod_info": pod_info, "pod": pod,
    }
    return rc, paths, calls


@pytest.mark.parametrize("key,expect_verdict,expect_sel", [
    (SCREEN_KEY, "CANDIDATE_SELECTED", "lr001"),
    (C1_KEY, "PASS", None),
    (C4_KEY, "PASS", None),
    (CW_KEY, "PASS", None),
], ids=["screen", "confirm_lr001", "confirm_lr004", "confirm_wd0"])
def test_watcher_success_phases_clears_stale_destroys_pod(
        tmp_path: Path, monkeypatch, key, expect_verdict, expect_sel):
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, key, "success", stale=True)
    assert rc == 0, (key, p["fail"].read_text() if p["fail"].exists() else "")
    assert p["done"].is_file() and not p["fail"].exists()
    done = json.loads(p["done"].read_text())
    assert done["phase_key"] == key
    assert done["summary_overall"]["verdict"] == expect_verdict
    if expect_sel:
        assert done["summary_overall"]["selected_candidate"] == expect_sel
    assert done["aggregate_rc"] == 0
    assert done["pod_removed_attempted"] is True
    assert done["pod_removed_verified"] is True
    assert done["recovered_local"] is False
    assert done["summary_config_sha256"] == config_raw_sha(key)
    assert p["summary"].is_file()
    manifest = json.loads(p["manifest"].read_text())
    assert manifest["phase_key"] == key
    assert manifest["pod"]["id"] == p["pod"]["id"]
    assert manifest["count"] == len(manifest["files"]) > 0
    assert "STALE" not in p["done"].read_text()
    assert "STALE" not in p["summary"].read_text()
    assert calls["agg"] and calls["lium"]
    assert any("MISSING:" in s for s in calls["ssh"])
    assert any("tar -czf" in s for s in calls["ssh"])


def test_watcher_screen_no_go_still_writes_done(tmp_path: Path, monkeypatch):
    losses = default_screen_losses(3.20, 3.195, 3.198, 3.192)
    rc, p, _ = _run_watcher_scenario(
        tmp_path, monkeypatch, SCREEN_KEY, "success", losses=losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "NO-GO"
    assert done["summary_overall"]["selected_candidate"] is None
    assert done["pod_removed_verified"] is True


@pytest.mark.parametrize("key", CONFIRM_KEYS)
def test_watcher_confirmation_fail_still_writes_done(tmp_path: Path,
                                                     monkeypatch, key):
    losses = default_confirm_losses(key, (-0.10, 0.02, -0.10))
    rc, p, _ = _run_watcher_scenario(
        tmp_path, monkeypatch, key, "success", losses=losses, stale=True)
    assert rc == 0
    assert p["done"].is_file() and not p["fail"].exists()
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "FAIL"
    assert done["summary_overall"]["gate_pass"] is False
    assert done["aggregate_rc"] == 0
    assert done["pod_removed_verified"] is True


def test_watcher_failure_scenarios_fail_closed_and_remove_pod(
        tmp_path: Path, monkeypatch):
    for scenario, reason in [
            ("runner_failed", "runner_failed"),
            ("driver_dead", "driver_stopped_incomplete"),
            ("watch_timeout", "watch_timeout"),
            ("remote_missing", "remote_required_files_missing"),
            ("remote_tar_fail", "remote_tar_failed"),
            ("remote_tar_timeout", "remote_tar_timeout"),
            ("scp_fail", "scp_failed"),
            ("scp_timeout", "scp_timeout"),
            ("artifacts_invalid", "artifacts_invalid"),
            ("artifacts_tampered_loss", "artifacts_invalid"),
            ("aggregate_timeout", "aggregate_timeout"),
            ("aggregate_error", "aggregate_error"),
            ("aggregate_rc1", "aggregate_failed"),
            ("summary_no_write", "summary_missing"),
            ("summary_tamper_config", "summary_invalid"),
            ("summary_tamper_integrity", "summary_invalid"),
            ("summary_tamper_problems", "summary_invalid"),
            ("status_bad_completed", "status_completion_invalid"),
            ("status_incomplete", "watch_timeout"),
    ]:
        sub = tmp_path / scenario
        sub.mkdir()
        rc, p, _calls = _run_watcher_scenario(
            sub, monkeypatch, SCREEN_KEY, scenario, stale=True)
        assert rc == 1, (scenario, rc)
        assert not p["done"].exists(), scenario
        assert not p["summary"].exists(), scenario
        assert p["fail"].is_file(), scenario
        fail = json.loads(p["fail"].read_text())
        assert fail["reason"] == reason, (scenario, fail["reason"])
        assert fail["pod_removed_attempted"] is True, scenario
        assert fail["pod_removed_verified"] is True, scenario
        assert "STALE" not in p["fail"].read_text()


def test_watcher_summary_tamper_verdict_selection_and_tiebreak(
        tmp_path: Path, monkeypatch):
    for scenario in ("summary_tamper_verdict", "summary_tamper_selected",
                     "summary_tamper_passing"):
        sub = tmp_path / scenario
        sub.mkdir()
        rc, p, _ = _run_watcher_scenario(
            sub, monkeypatch, SCREEN_KEY, scenario, stale=True)
        assert rc == 1, scenario
        assert not p["done"].exists()
        fail = json.loads(p["fail"].read_text())
        assert fail["reason"] == "summary_invalid", (scenario, fail)
        assert fail["pod_removed_verified"] is True
    # Clear lowest loss wd0 (diff > 0.005) -> wd0, tie false; tampering to
    # lr001 with tie=true must be rejected.
    sub = tmp_path / "summary_tamper_tiebreak"
    sub.mkdir()
    losses = default_screen_losses(3.20, 3.15, 3.19, 3.13)
    rc, p, _ = _run_watcher_scenario(
        sub, monkeypatch, SCREEN_KEY, "summary_tamper_tiebreak",
        losses=losses, stale=True)
    assert rc == 1
    assert json.loads(p["fail"].read_text())["reason"] == "summary_invalid"
    sub = tmp_path / "conf_tamper"
    sub.mkdir()
    rc, p, _ = _run_watcher_scenario(
        sub, monkeypatch, C1_KEY, "summary_tamper_verdict", stale=True)
    assert rc == 1 and not p["done"].exists()
    assert json.loads(p["fail"].read_text())["reason"] == "summary_invalid"


def test_watcher_removal_unverified_fails_closed(tmp_path: Path, monkeypatch):
    rc, p, _calls = _run_watcher_scenario(
        tmp_path, monkeypatch, SCREEN_KEY, "removal_unverified", stale=True)
    assert rc == 1
    assert not p["done"].exists()
    assert not p["summary"].exists()
    fail = json.loads(p["fail"].read_text())
    assert fail["reason"] == "pod_removal_unverified"
    assert fail["pod_removed_attempted"] is True
    assert fail["pod_removed_verified"] is False
    assert fail["rm_attempts"]


def test_watcher_missing_and_invalid_pod_info_exit2(tmp_path: Path,
                                                    monkeypatch):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    rc = watch.main(_watch_args(
        "screen", None, tmp_path / "missing_pod.json", out_dir,
        CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "muon_geometry_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_missing"
    assert not (out_dir / "muon_geometry_screen_watch_done.json").exists()
    bad_pod = tmp_path / "multi_pod.json"
    _write_json(bad_pod, [_pod_info_doc(), _pod_info_doc(pod_id="pod-id-2",
                                                          huid="huid-2")])
    rc = watch.main(_watch_args(
        "screen", None, bad_pod, out_dir, CONFIG_PATHS[SCREEN_KEY],
        tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "muon_geometry_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_invalid"
    bad2 = tmp_path / "bad_pod.json"
    _write_json(bad2, {"name": "x", "id": "y"})
    rc = watch.main(_watch_args(
        "screen", None, bad2, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    assert json.loads(
        (out_dir / "muon_geometry_screen_watch_failed.json").read_text()
    )["reason"] == "pod_info_invalid"


def test_watcher_ascii_safe_cp1254_output():
    code = (
        "import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
        "from research.muon_geometry_watch import safe_print;"
        "safe_print('ok \\u2713 \\u011f \\u015f \\u20ac');"
        "print('DONE')" % (REPO, REPO / "src")
    )
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1254"
    res = subprocess.run([sys.executable, "-c", code], env=env,
                         capture_output=True, timeout=60)
    assert res.returncode == 0, res.stderr
    assert b"DONE" in res.stdout


def test_watcher_defaults_and_phase_paths(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MUON_GEOMETRY_POLL_SECONDS", "7")
    monkeypatch.setenv("MUON_GEOMETRY_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("MUON_GEOMETRY_REMOTE_ROOT", "/workspace/custom")
    a = watch.parse_args(["--phase", "screen",
                          "--pod-info", str(tmp_path / "p.json")])
    assert a._phase_key == "screen"
    assert a._prefix == "muon_geometry_screen"
    assert a.poll_seconds == 7.0 and a.timeout_hours == 3.5
    assert a.remote_tar == "/workspace/custom/muon_geometry_screen_results.tar.gz"
    assert a._config_path == CONFIG_PATHS[SCREEN_KEY]
    monkeypatch.delenv("MUON_GEOMETRY_POLL_SECONDS")
    monkeypatch.delenv("MUON_GEOMETRY_TIMEOUT_HOURS")
    monkeypatch.delenv("MUON_GEOMETRY_REMOTE_ROOT")
    for cand, key in (("lr001", C1_KEY), ("lr004", C4_KEY), ("wd0", CW_KEY)):
        b = watch.parse_args(["--phase", "confirmation", "--candidate", cand,
                              "--pod-info", str(tmp_path / f"p_{cand}.json")])
        assert b._phase_key == key
        assert b._prefix == f"muon_geometry_confirmation_{cand}"
        assert b.timeout_hours == 16.0
        assert b._config_path == CONFIG_PATHS[key]
        assert b.remote_tar == (
            "/workspace/muongeometry/"
            f"muon_geometry_confirmation_{cand}_results.tar.gz")
    c = watch.parse_args(["--phase", "confirmation", "--candidate", "lr004",
                          "--config", str(CONFIG_PATHS[C4_KEY]),
                          "--pod-info", str(tmp_path / "p3.json")])
    assert c._phase_key == C4_KEY and c.timeout_hours == 16.0
    with pytest.raises(SystemExit):
        watch.parse_args(["--phase", "confirmation"])


def test_watcher_pod_status_json_fail_closed_and_exact_identity():
    pods = watch.parse_pods_json(json.dumps([
        {"id": "id1", "huid": "h1", "name": "pod-1"}]))
    assert watch.pod_absent_from_ps(pods, "pod-1", "id1", "h1") is False
    assert watch.pod_absent_from_ps(pods, "pod-10", "id10", "h10") is True
    assert watch.pod_absent_from_ps(pods, "pod-1", "other", "h1") is False
    assert watch.pod_absent_from_ps(None, "pod-1", "id1", "h1") is False
    assert watch.pod_absent_from_ps([], "pod-1", "id1", "h1") is True
    for bad in ("", "not json", "{}", "[] + []",
                json.dumps([{"id": "x", "name": "n"}]),
                json.dumps([{"id": 1, "huid": "h", "name": "n"}]),
                json.dumps({"id": "x", "huid": "h", "name": "n"})):
        with pytest.raises(Exception):
            watch.parse_pods_json(bad)
    assert watch.pod_absent_from_ps([{"id": "x"}], "n", "x", "h") is False


def test_watcher_recover_local_after_pod_removal(tmp_path: Path,
                                                 monkeypatch):
    cfg = load_cfg(SCREEN_KEY)
    key = SCREEN_KEY
    prefix = f"muon_geometry_{key}"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses())
    _make_manifest(out_dir, cfg, staging, pod)
    calls = {"ssh": 0, "scp": 0, "lium": []}

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "ssh":
            calls["ssh"] += 1
        if cmd[0] == "scp":
            calls["scp"] += 1
        if cmd[0] == "lium":
            calls["lium"].append(cmd)
            if cmd[1] == "ps":
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
            return subprocess.CompletedProcess(cmd, 0, "Removed", "")
        if "muon_geometry_aggregate.py" in " ".join(cmd):
            art = cmd[cmd.index("--artifacts") + 1]
            out = cmd[cmd.index("--out") + 1]
            cfg_p = cmd[cmd.index("--config") + 1]
            summary, _ = agg.aggregate(art, cfg_p)
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    rc = watch.main([
        "--phase", "screen", "--config", str(CONFIG_PATHS[key]),
        "--recover-local", "--out-dir", str(out_dir),
        "--pod-info", str(tmp_path / "nonexistent.json"),
        "--poll-seconds", "0", "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"),
        "--lium-bin", "lium", "--python", sys.executable,
        "--aggregate-script", str(RESEARCH / "muon_geometry_aggregate.py"),
    ])
    assert rc == 0, (out_dir / f"{prefix}_watch_failed.json").read_text() \
        if (out_dir / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out_dir / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert done["summary_overall"]["selected_candidate"] == "lr001"
    assert calls["ssh"] == 0 and calls["scp"] == 0


def test_watcher_recover_local_tamper_and_pod_still_present(tmp_path: Path,
                                                            monkeypatch):
    cfg = load_cfg(C1_KEY)
    key = C1_KEY
    prefix = f"muon_geometry_{key}"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_confirm_losses(key))
    _make_manifest(out_dir, cfg, staging, pod)
    art_file = out_dir / f"{prefix}_artifacts" / "artifacts" / key / \
        schema.expected_run_ids(cfg)[0] / "run.json"
    art_file.write_text("{tampered", encoding="utf-8")

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "lium":
            if cmd[1] == "ps":
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
            return subprocess.CompletedProcess(cmd, 0, "Removed", "")
        if "muon_geometry_aggregate.py" in " ".join(cmd):
            raise AssertionError("aggregate must not run on invalid recovery")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    args = [
        "--phase", "confirmation", "--candidate", "lr001",
        "--config", str(CONFIG_PATHS[key]), "--recover-local",
        "--out-dir", str(out_dir), "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"), "--lium-bin", "lium",
        "--python", sys.executable, "--aggregate-script",
        str(RESEARCH / "muon_geometry_aggregate.py"),
    ]
    rc = watch.main(args)
    assert rc == 1
    assert not (out_dir / f"{prefix}_watch_done.json").exists()
    fail = json.loads((out_dir / f"{prefix}_watch_failed.json").read_text())
    assert fail["reason"] == "recover_manifest_invalid"

    out2 = tmp_path / "out2"
    out2.mkdir()
    _make_manifest(out2, cfg, staging, pod)
    state = {"removed": False}

    def fake_run2(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "lium":
            if cmd[1] == "rm":
                state["removed"] = True
                return subprocess.CompletedProcess(cmd, 0, "Removed", "")
            if cmd[1] == "ps":
                pods = [] if state["removed"] else [pod]
                return subprocess.CompletedProcess(cmd, 0, json.dumps(pods), "")
        if "muon_geometry_aggregate.py" in " ".join(cmd):
            art = cmd[cmd.index("--artifacts") + 1]
            out = cmd[cmd.index("--out") + 1]
            summary, _ = agg.aggregate(art, cmd[cmd.index("--config") + 1])
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run2)
    rc = watch.main([a if a != str(out_dir) else str(out2) for a in args])
    assert rc == 0, (out2 / f"{prefix}_watch_failed.json").read_text() \
        if (out2 / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out2 / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert state["removed"] is True


def test_watcher_pod_already_gone_paths(tmp_path: Path, monkeypatch):
    cfg = load_cfg(SCREEN_KEY)
    key = SCREEN_KEY
    prefix = f"muon_geometry_{key}"
    out_dir = tmp_path / "out_gone"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses())
    _make_manifest(out_dir, cfg, staging, pod)
    pod_info = tmp_path / "pod_gone.json"
    _write_json(pod_info, pod)

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "ssh":
            return subprocess.CompletedProcess(cmd, 255, "", "unreachable")
        if cmd[0] == "lium":
            if cmd[1] == "ps":
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
            return subprocess.CompletedProcess(cmd, 0, "Removed", "")
        if "muon_geometry_aggregate.py" in " ".join(cmd):
            art = cmd[cmd.index("--artifacts") + 1]
            out = cmd[cmd.index("--out") + 1]
            summary, _ = agg.aggregate(art, cmd[cmd.index("--config") + 1])
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    rc = watch.main(_watch_args(
        "screen", None, pod_info, out_dir, CONFIG_PATHS[key], tmp_path))
    assert rc == 0, (out_dir / f"{prefix}_watch_failed.json").read_text() \
        if (out_dir / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out_dir / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True

    out2 = tmp_path / "out_gone_empty"
    out2.mkdir()
    rc = watch.main(_watch_args(
        "screen", None, pod_info, out2, CONFIG_PATHS[key], tmp_path))
    assert rc == 1
    assert not (out2 / f"{prefix}_watch_done.json").exists()
    fail = json.loads((out2 / f"{prefix}_watch_failed.json").read_text())
    assert fail["reason"] == "pod_already_gone"
    assert fail["pod_removed_verified"] is True


# ---------------------------------------------------------------------------
# Bundle tests
# ---------------------------------------------------------------------------

def test_bundle_deterministic_verification_and_pins(tmp_path: Path,
                                                    monkeypatch):
    out1 = tmp_path / "bundle1"
    tar1 = tmp_path / "bundle1.tar"
    out2 = tmp_path / "bundle2"
    tar2 = tmp_path / "bundle2.tar"
    res1 = bundle.build_bundle(out1, tar1, REPO.parent, REPO, None)
    res2 = bundle.build_bundle(out2, tar2, REPO.parent, REPO, None)
    assert tar1.read_bytes() == tar2.read_bytes()
    assert res1["tar_sha256"] == res2["tar_sha256"]
    assert (out1 / "pins.json").read_bytes() == (out2 / "pins.json").read_bytes()
    assert res1["files"] == res2["files"]
    pins = json.loads((out1 / "pins.json").read_text())
    assert set(pins["configs"]) == set(schema.PHASE_KEYS)
    assert pins["arms"] == list(schema.ALL_ARMS)
    assert len(pins["files"]) == res1["pins_count"] == 62
    assert len(res1["files"]) == res1["pins_count"] + 1  # + pins.json itself
    assert pins["base_commit"] == schema.EXPECTED_BASE_COMMIT
    for item in pins["files"]:
        p = out1 / item["path"]
        assert p.is_file()
        assert p.stat().st_size == item["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    for key in schema.PHASE_KEYS:
        assert (out1 / "research" / schema.EXPECTED_CONFIG_FILE[key]).is_file()
        assert pins["configs"][key]["config_sha256"] == config_raw_sha(key)
    assert (out1 / "research" / schema.UMBRELLA_CONFIG_FILE).is_file()
    assert (out1 / "check_env.py").is_file()
    for name in (schema.GENERIC_START_SCRIPT, schema.GENERIC_STATUS_SCRIPT,
                 *schema.PHASE_START_SCRIPTS.values(),
                 *schema.PHASE_STATUS_SCRIPTS.values()):
        assert (out1 / name).is_file(), name
    # Generated start scripts embed phase/candidate args (launcher helper runs
    # `bash STARTSCRIPT` with no args).
    assert 'ARGS="--phase screen"' in (
        out1 / "start_muon_geometry_screen.sh").read_text()
    assert 'ARGS="--phase screen"' in (
        out1 / "start_muon_geometry.sh").read_text()
    for cand in ("lr001", "lr004", "wd0"):
        txt = (out1 / f"start_muon_geometry_confirmation_{cand}.sh").read_text()
        assert f'KEY="confirmation_{cand}"' in txt
        assert f'ARGS="--phase confirmation --candidate {cand}"' in txt
        stxt = (out1 / f"status_muon_geometry_confirmation_{cand}.py").read_text()
        assert 'DEFAULT_PHASE = "confirmation"' in stxt
        assert f'DEFAULT_CANDIDATE = "{cand}"' in stxt
    for arm in schema.ALL_ARMS:
        for rel in bundle.arm_needed_files(arm, load_cfg(SCREEN_KEY)["arms"][arm]):
            assert (out1 / "arms" / arm / rel).is_file()
    names = tarfile.open(tar1, "r:gz").getnames()
    assert names == sorted(names)
    assert all(not n.endswith(".pyc") and "__pycache__" not in n
               for n in names)
    # verify_tar independent verification.
    rep_v = bundle.verify_tar(tar1)
    assert rep_v["ok"] is True and rep_v["pins_count"] == 62
    # Extract tar independently into a fresh dir and verify every pin + config
    # hash without relying on the worktree.
    ext = tmp_path / "extracted"
    ext.mkdir()
    with tarfile.open(tar1, "r:gz") as tf:
        tf.extractall(ext)
    assert (ext / "pins.json").read_bytes() == (out1 / "pins.json").read_bytes()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run(
        [sys.executable, str(ext / "check_env.py"), "--bundle", str(ext),
         "--pins", str(ext / "pins.json"), "--skip-cuda"],
        capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr + r.stdout
    report = json.loads(r.stdout)
    assert report["ok"] is True and report["errors"] == []
    assert report["pins"]["checked"] == report["pins"]["expected"] == 62
    assert set(report["phases"]) == set(schema.PHASE_KEYS)
    assert report["arms"] == list(schema.ALL_ARMS)
    # Extract check_env detects pinned-file tampering.
    tampered_ext = tmp_path / "extracted_tampered"
    shutil.copytree(ext, tampered_ext)
    (tampered_ext / "research" / schema.EXPECTED_CONFIG_FILE[SCREEN_KEY]) \
        .write_text("{}\n", encoding="utf-8")
    r2 = subprocess.run(
        [sys.executable, str(tampered_ext / "check_env.py"), "--bundle",
         str(tampered_ext), "--pins", str(tampered_ext / "pins.json"),
         "--skip-cuda"], capture_output=True, text=True, env=env, timeout=120)
    assert r2.returncode == 1
    rep2 = json.loads(r2.stdout)
    assert rep2["ok"] is False and rep2["errors"]
    # Generated status scripts work with ONLY --workspace (launcher helper).
    for name, want_key in (
            ("status_muon_geometry.py", "screen"),
            ("status_muon_geometry_screen.py", "screen"),
            ("status_muon_geometry_confirmation_lr001.py",
             "confirmation_lr001"),
            ("status_muon_geometry_confirmation_lr004.py",
             "confirmation_lr004"),
            ("status_muon_geometry_confirmation_wd0.py",
             "confirmation_wd0")):
        r3 = subprocess.run(
            [sys.executable, str(ext / name), "--workspace",
             str(tmp_path / "empty_ws")],
            capture_output=True, text=True, env=env, timeout=60)
        assert r3.returncode == 0, (name, r3.stderr)
        st = json.loads(r3.stdout)
        assert st["phase_key"] == want_key, (name, st)
        assert st["status"]["_error"]
    r4 = subprocess.run(
        [sys.executable, str(ext / "status_muon_geometry.py"), "--phase",
         "confirmation", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60)
    assert r4.returncode == 2
    # Extracted bundle runner preflight (CPU, all arms compile + --help) for
    # screen and all three confirmation configs.
    env2 = dict(os.environ)
    env2["PYTHONPATH"] = os.pathsep.join(
        [str(ext), str(ext / "src"), env.get("PYTHONPATH", "")])
    for phase, cand, want_key, want_arms in (
            ("screen", None, SCREEN_KEY, set(schema.ALL_ARMS)),
            ("confirmation", "lr001", C1_KEY, {CONTROL, LR1}),
            ("confirmation", "lr004", C4_KEY, {CONTROL, LR4}),
            ("confirmation", "wd0", CW_KEY, {CONTROL, WD0})):
        args = [sys.executable, str(ext / "research" / "muon_geometry_runner.py"),
                "--phase", phase]
        if cand:
            args += ["--candidate", cand]
        args += ["--workspace", str(ext), "--preflight-only"]
        r5 = subprocess.run(args, capture_output=True, text=True, env=env2,
                            timeout=240)
        assert r5.returncode == 0, (phase, cand, r5.stderr + r5.stdout[-2000:])
        pre = json.loads(r5.stdout[r5.stdout.find("{"):])
        assert pre["ok"] is True and pre["pins_ok"] is True
        assert pre["phase_key"] == want_key
        assert set(pre["arms"]) == want_arms
        assert all(v["cli_help_ok"] for v in pre["arms"].values())
    # verify_tar rejects tampered tar / sha record / meta record.
    bad_tar = tmp_path / "bad.tar"
    shutil.copy2(tar1, bad_tar)
    with bad_tar.open("rb") as fh:
        data = fh.read()
    bad_tar.write_bytes(data[:len(data) // 2])
    assert bundle.verify_tar(bad_tar)["ok"] is False
    assert bundle.verify_tar(tar1, sha256_out=tmp_path / "missing.txt")["ok"] is False


def test_bundle_verify_tar_cli(tmp_path: Path):
    out = tmp_path / "b"
    tar = tmp_path / "b.tar"
    meta = tmp_path / "meta.json"
    sha = tmp_path / "sha.txt"
    res = bundle.build_bundle(out, tar, REPO.parent, REPO, None)
    meta.write_text(json.dumps({"build_result": {
        "tar_sha256": res["tar_sha256"]}}), encoding="utf-8")
    sha.write_text(f"bytes={res['tar_bytes']}\nsha256={res['tar_sha256']}\n",
                   encoding="utf-8")
    rc = bundle.main([
        "--verify-tar", str(tar), "--meta-out", str(meta),
        "--sha256-out", str(sha)])
    assert rc == 0
    rc2 = bundle.main(["--verify-tar", str(tar), "--meta-out", str(meta)])
    assert rc2 == 0


def test_schema_strict_json_duplicate_and_safe_tar(tmp_path: Path):
    p = tmp_path / "dup.json"
    p.write_text('{"a": 1, "a": 2}', encoding="utf-8")
    obj, err = schema.load_json_strict(p)
    assert obj is None and "duplicate" in err.lower()
    p2 = tmp_path / "ok.json"
    p2.write_text('{"a": 1, "b": {"c": [1, 2]}}', encoding="utf-8")
    obj, err = schema.load_json_strict(p2)
    assert err is None and obj["b"]["c"] == [1, 2]

    bad_tar = tmp_path / "bad.tar.gz"
    with tarfile.open(bad_tar, "w:gz") as tf:
        info = tarfile.TarInfo("../evil.txt")
        info.size = 1
        tf.addfile(info, io.BytesIO(b"x"))
    with pytest.raises(ValueError):
        watch.safe_extract_tar(bad_tar, tmp_path / "dest")
    link_tar = tmp_path / "link.tar.gz"
    with tarfile.open(link_tar, "w:gz") as tf:
        info = tarfile.TarInfo("link")
        info.type = tarfile.SYMTYPE
        info.linkname = "target"
        tf.addfile(info)
    with pytest.raises(ValueError):
        watch.safe_extract_tar(link_tar, tmp_path / "dest2")


def test_seed_scan_evidence_and_fresh_block():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        ss = cfg["seed_scan"]
        assert ss["requested_screen_seed"] == 20270127
        assert ss["requested_confirmation_seeds"] == [
            20270128, 20270129, 20270130]
        assert ss["collisions_found"] == [20270129]
        assert ss["selected_screen_seed"] == SCREEN_SEED == 20270131
        assert ss["selected_confirmation_seeds"] == CONFIRM_SEEDS == [
            20270201, 20270202, 20270203]
        assert "53 roots" in ss["method"] and "3684 commits" in ss["method"]
        assert "zero bounded hits" in ss["method"]
        assert "GDN structural package" in ss["collision_detail"]
        assert "20270123-20270126" in ss["reserved_seeds_avoided"]


def test_prereg_doc_present_and_has_required_sections():
    assert PREREG_DOC.is_file()
    text = PREREG_DOC.read_text(encoding="utf-8")
    for needle in (
            "20270131", "20270201", "20270202", "20270203",
            "63,027,047", "0.01", "0.04", "0.0", "0.005",
            "lr001", "lr004", "wd0", "NO-GO", "NO-DATA",
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e",
            "3.50", "10", "5.50", "16", "no GPU training", "local-only",
            "long-context", "seq 512", "muon_geometry_bundle.tar",
            "/workspace/muongeometry", "lr001 > lr004 > wd0"):
        assert needle.lower() in text.lower(), needle
