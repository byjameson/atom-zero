"""Tests for the pre-registered Gated DeltaNet structural redesign package
(two-phase screen + paired confirmation, frozen configs/schema/runner/aggregate/
watcher/bundle, CPU architecture + mainline-vs-confirmed parity)."""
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

from research import build_gdn_structural_bundle as bundle
from research import gdn_structural_aggregate as agg
from research import gdn_structural_runner as runner
from research import gdn_structural_schema as schema
from research import gdn_structural_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
PREREG_DOC = REPO / "docs" / "GDN_STRUCTURAL_SCREEN_PREREG.md"
SCREEN_KEY = schema.SCREEN_KEY
C50_KEY = schema.CONFIRM_DELTANET50_KEY
CEF_KEY = schema.CONFIRM_EARLYFULL_KEY
SCREEN_SEED = 20270123
CONFIRM_SEEDS = [20270124, 20270125, 20270126]
CONTROL = schema.CONTROL_ARM
D50 = schema.DELTANET50_ARM
EARLY = schema.EARLYFULL_ARM
EXPECTED_PARAMS = {
    CONTROL: 63388840,
    D50: 63384856,
    EARLY: 63388840,
}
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
        wall = 5000.0 if arm != D50 else 4200.0
    if bpb is None:
        bpb = loss / math.log(2.0) * 0.77
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = 15000.0 if arm != D50 else 13200.0
    tok_s = 400031744.0 / wall
    cfg_subset = eval_config_for(cfg, arm)
    order = schema.expected_run_order_from_cfg(cfg)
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
        },
        "config_sha256": config_raw_sha(key),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[key],
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key],
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "eval_loss": loss,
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


def default_screen_losses(control=3.20, d50=3.17, early=3.195) -> dict:
    return {(CONTROL, SCREEN_SEED): control,
            (D50, SCREEN_SEED): d50,
            (EARLY, SCREEN_SEED): early}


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


def raw_summary_for(key: str, losses: dict, tmp_path: Path) -> dict:
    out = tmp_path / f"summary_{key}.json"
    if key == SCREEN_KEY:
        art = make_screen_artifacts(tmp_path / f"art_{key}", losses)
    else:
        art = make_confirm_artifacts(tmp_path / f"art_{key}", key, losses)
    rc, summary, _ = run_agg(art, key, out)
    assert rc == 0
    return summary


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
        assert cfg["runner"]["workspace"] == "/workspace/gdnstructural"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
    up_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    umbrella = json.loads(up_path.read_text(encoding="utf-8"))
    assert schema.validate_umbrella_config(umbrella, up_path.read_bytes()) == []
    assert umbrella["requested_seeds"] == {
        "screen": 20270119,
        "confirmation": [20270120, 20270121, 20270122],
    }
    assert umbrella["selected_seeds"] == {
        "screen": SCREEN_SEED, "confirmation": CONFIRM_SEEDS}
    assert umbrella["seed_scan"]["collisions_found"] == [20270119]
    assert "depth_width_wt" in umbrella["seed_scan"]["collision_detail"]
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == {CONTROL, D50, EARLY}
    # Reserved/requested old seeds must not be config seeds.
    for cfg in (load_cfg(k) for k in schema.PHASE_KEYS):
        for bad in (20270115, 20270118, 20270119, 20270120, 20270121,
                    20270122, 20261226):
            assert bad not in cfg["seeds"]


def test_config_validation_rejects_tampering():
    cfg = load_cfg(SCREEN_KEY)
    assert schema.validate_config(cfg) == []
    cases = []
    c = copy.deepcopy(cfg); c["seeds"] = [20270119]; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["screen_threshold_nats"] = -0.02; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_threshold_nats"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_choice"] = "earlyfull"; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_go_if_neither_passes"] = False; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_claim"] = "a release claim"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][D50]["expected_params"] = 63389184; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][D50]["model"]["ff"] = 2872; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][D50]["cli_args"].append("--modern-block"); cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["expected_config_subset"]["modern_block"] = True; cases.append(c)
    c = copy.deepcopy(cfg); c["recipe"]["steps"] = 3051; cases.append(c)
    c = copy.deepcopy(cfg); c["capacity_match"]["tolerance_pct"] = 1.0; cases.append(c)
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
    for key in (C50_KEY, CEF_KEY):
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


def test_umbrella_validation_rejects_tampering():
    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    cfg = json.loads(raw)
    assert schema.validate_umbrella_config(cfg, raw) == []
    bad = copy.deepcopy(cfg); bad["phases"][SCREEN_KEY]["seeds"] = [20270119]
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][D50]["expected_params"] = 63388840
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][EARLY]["hybrid_layers"] = None
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["selected_seeds"]["screen"] = 20270119
    assert schema.validate_umbrella_config(bad)
    assert schema.validate_umbrella_config(cfg, raw + b" ")


# ---------------------------------------------------------------------------
# CPU architecture, schedules, params, trainer args, parity
# ---------------------------------------------------------------------------

def _mainline_model(arm: str):
    from atomzero.transformer import TransformerLM
    cfg = load_cfg(SCREEN_KEY)
    spec = cfg["arms"][arm]
    model_cfg = spec["model"]
    sub = spec["expected_config_subset"]
    return TransformerLM(
        8192, model_cfg["dim"], model_cfg["layers"], model_cfg["heads"],
        model_cfg["ff"], max_seq=512, causal_sdpa=True,
        linear_attn_ratio=sub["linear_attn_ratio"],
        hybrid_layers=sub["hybrid_layers"],
        linear_attn_impl="chunk", linear_attn_chunk_size=64,
        linear_attn_conv_kernel=4,
    )


def test_cpu_exact_params_schedules_and_capacity():
    from atomzero.transformer import TransformerLM, resolve_layer_schedule
    from atomzero.transformer import parse_hybrid_layers
    assert resolve_layer_schedule(8, 0.75) == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full"]
    assert resolve_layer_schedule(8, 0.50) == [
        "linear", "full", "linear", "full",
        "linear", "full", "linear", "full"]
    assert parse_hybrid_layers("F,L,L,L,F,L,L,L", 8) == [
        "full", "linear", "linear", "linear",
        "full", "linear", "linear", "linear"]
    assert resolve_layer_schedule(
        8, hybrid_layers="F,L,L,L,F,L,L,L") == [
        "full", "linear", "linear", "linear",
        "full", "linear", "linear", "linear"]
    schedules = {
        CONTROL: "LLLFLLLF",
        D50: "LFLFLFLF",
        EARLY: "FLLLFLLL",
    }
    for arm, want_sched in schedules.items():
        torch.manual_seed(0)
        model = _mainline_model(arm)
        params = sum(p.numel() for p in model.parameters())
        assert params == EXPECTED_PARAMS[arm]
        assert "".join("L" if t == "linear" else "F"
                       for t in model.layer_types) == want_sched
        spec = load_cfg(SCREEN_KEY)["arms"][arm]
        assert model.ff == spec["model"]["ff"]
        assert 768 % 12 == 0 and 768 // 12 == 64
        assert spec["expected_params"] == params
        assert abs((params - DENSE_PARAMS) / DENSE_PARAMS * 100.0) <= 0.5
        assert schema.artifact_set_problems  # schema imported
    dense = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512,
                          causal_sdpa=True)
    assert sum(p.numel() for p in dense.parameters()) == DENSE_PARAMS
    # RoPE requires even head_dim; 64 is even and works with a tiny rope model.
    rope_model = TransformerLM(64, 32, 2, 4, 64, max_seq=32, rope=True)
    x = torch.randint(0, 64, (1, 8))
    with torch.no_grad():
        y = rope_model(x)
    assert y.shape == (1, 8, 64) and torch.isfinite(y).all()
    # Exact parameter math documented in the prereg.
    assert EXPECTED_PARAMS[CONTROL] - DENSE_PARAMS == -344
    assert EXPECTED_PARAMS[D50] - DENSE_PARAMS == -4328
    assert EXPECTED_PARAMS[EARLY] - DENSE_PARAMS == -344


def test_trainer_flags_and_config_semantics():
    from research.train_dense_lm import build_parser, _hybrid_kwargs
    from atomzero.transformer import TransformerLM
    base_flags = [
        "--dim", "768", "--layers", "8", "--heads", "12",
        "--seq", "512", "--batch", "32", "--grad-accum", "8",
        "--steps", "3052", "--lr", "0.0006", "--warmup", "16",
        "--seed", str(SCREEN_SEED), "--log-every", "20",
        "--save-every", "500", "--val-every", "100",
        "--causal-sdpa", "--no-checkpoint",
    ]
    muon_flags = [
        "--optimizer", "muon", "--muon-lr", "0.02",
        "--muon-momentum", "0.95", "--muon-ns-steps", "5",
        "--muon-wd", "0.1", "--muon-scale", "standard",
    ]
    cfg = load_cfg(SCREEN_KEY)
    expected_cli = {
        CONTROL: ["--linear-attn-ratio", "0.75",
                  "--linear-attn-impl", "chunk",
                  "--linear-attn-chunk-size", "64"] + muon_flags,
        D50: ["--linear-attn-ratio", "0.50",
              "--linear-attn-impl", "chunk",
              "--linear-attn-chunk-size", "64"] + muon_flags,
        EARLY: ["--hybrid-layers", "F,L,L,L,F,L,L,L",
                "--linear-attn-impl", "chunk",
                "--linear-attn-chunk-size", "64"] + muon_flags,
    }
    assert schema.EXPECTED_OPTIMIZER["muon_lr"] == 0.02
    for arm, cli in expected_cli.items():
        arm_cfg = cfg["arms"][arm]
        assert arm_cfg["cli_args"] == cli
        args = build_parser().parse_args(
            base_flags + ["--ff", str(arm_cfg["model"]["ff"])] + cli)
        assert args.optimizer == "muon"
        assert args.muon_lr == 0.02 and args.muon_momentum == 0.95
        assert args.muon_ns_steps == 5 and args.muon_wd == 0.1
        assert args.muon_scale == "standard"
        assert not args.muon_no_nesterov
        assert args.linear_attn_impl == "chunk"
        assert args.linear_attn_chunk_size == 64
        assert args.linear_attn_conv_kernel == 4
        torch.manual_seed(0)
        model = TransformerLM(
            8192, 768, 8, 12, args.ff, max_seq=args.seq,
            causal_sdpa=args.causal_sdpa, **_hybrid_kwargs(args))
        arch = model.config_dict()
        for key, want in arm_cfg["expected_config_subset"].items():
            assert arch[key] == want, (arm, key, arch[key], want)
        assert sum(p.numel() for p in model.parameters()) == \
            EXPECTED_PARAMS[arm]
    # Identical frozen recipe across all three phase configs.
    for key in (SCREEN_KEY, C50_KEY, CEF_KEY):
        c = load_cfg(key)
        assert c["recipe"]["steps"] == 3052
        assert c["eval"]["windows"] == 64
        assert c["corpus"]["shard_sha256"] == (
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")
        assert c["optimizer"] == {**schema.EXPECTED_OPTIMIZER,
                                  "note": c["optimizer"]["note"]}
        for arm in c["arms"]:
            assert c["arms"][arm]["cli_args"][-len(muon_flags):] == muon_flags
            assert "--modern-block" not in c["arms"][arm]["cli_args"]
            assert "--linear-attn-ratio" not in c["arms"][arm]["cli_args"] \
                or arm != EARLY
            assert "--hybrid-layers" not in c["arms"][arm]["cli_args"] \
                or arm == EARLY
    # Invalid schedule is rejected by mainline parse/resolve.
    from atomzero.transformer import resolve_layer_schedule
    with pytest.raises(ValueError):
        resolve_layer_schedule(8, hybrid_layers="L,F")


def test_tiny_cpu_forward_backward_finite_all_arms():
    from atomzero.transformer import TransformerLM
    specs = {
        CONTROL: dict(linear_attn_ratio=0.75, hybrid_layers=None),
        D50: dict(linear_attn_ratio=0.50, hybrid_layers=None),
        EARLY: dict(linear_attn_ratio=0.0, hybrid_layers="F,L,L,L,F,L,L,L"),
    }
    for arm, kw in specs.items():
        torch.manual_seed(7)
        model = TransformerLM(
            96, 32, 8, 4, 64, max_seq=32, causal_sdpa=True,
            linear_attn_impl="chunk", linear_attn_chunk_size=8,
            **kw)
        x = torch.randint(0, 96, (2, 17))
        logits = model(x)
        assert logits.shape == (2, 17, 96)
        assert torch.isfinite(logits).all()
        loss = logits.float().pow(2).mean()
        loss.backward()
        grads = [p.grad for p in model.parameters() if p.grad is not None]
        assert grads and all(torch.isfinite(g).all() for g in grads)
        assert any(float(g.abs().sum()) > 0 for g in grads)
        # Layer types match the frozen schedule on tiny shape too.
        want = load_cfg(SCREEN_KEY)["arms"][arm][
            "expected_config_subset"]["layer_types"]
        assert model.layer_types == want


def test_full_63m_tiny_batch_cpu_forward_all_arms():
    for arm in (CONTROL, D50, EARLY):
        torch.manual_seed(0)
        model = _mainline_model(arm).eval()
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


def test_mainline_vs_confirmed_gdn_muon_parity(tmp_path: Path):
    pin = "64b7c946284e44152864e8d2bf68c55d6386f70f"
    try:
        _git_out(["cat-file", "-e", f"{pin}^{{commit}}"])
    except Exception:  # noqa: BLE001
        pytest.skip("confirmed deltanet+Muon commit not available")
    # Static: GDN kernel and Muon optimizer are bit-identical between base
    # mainline and the confirmed deltanet+Muon source pin.
    for rel in ("src/atomzero/gated_deltanet.py", "src/atomzero/muon.py"):
        base_blob = _git_out(["rev-parse",
                              f"{schema.EXPECTED_BASE_COMMIT}:{rel}"])
        pin_blob = _git_out(["rev-parse", f"{pin}:{rel}"])
        assert base_blob == pin_blob
        assert base_blob == \
            schema.EXPECTED_SOURCE_MANIFEST["files"][rel]["blob_sha1"]
    # Dynamic: extract confirmed transformer/GDN/muon tree and compare tiny
    # hybrid forward outputs + full 63M param counts against mainline.
    conf_src = tmp_path / "confirmed_src"
    for rel in ("src/atomzero/__init__.py", "src/atomzero/transformer.py",
                "src/atomzero/gated_deltanet.py", "src/atomzero/muon.py",
                "src/atomzero/lora.py"):
        data = subprocess.run(
            ["git", "-C", str(REPO), "show", f"{pin}:{rel}"],
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert data.returncode == 0, rel
        dest = conf_src / rel[len("src/"):]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(data.stdout, encoding="utf-8")
    script = r'''
import json, sys, torch
from atomzero.transformer import TransformerLM
out = {}
torch.manual_seed(123)
model = TransformerLM(96, 32, 8, 4, 64, max_seq=32, causal_sdpa=True,
                      linear_attn_ratio=0.75, linear_attn_impl="chunk",
                      linear_attn_chunk_size=8).eval()
gen = torch.Generator().manual_seed(5)
x = torch.randint(0, 96, (2, 11), generator=gen)
with torch.no_grad():
    y = model(x).double()
out["tiny_sum"] = float(y.sum())
out["tiny_abs_sum"] = float(y.abs().sum())
out["tiny_head"] = [float(v) for v in y[0, 0, :5]]
out["tiny_state_keys"] = len(model.state_dict())
# Build full hybrid model shapes for param counts (no forward).
torch.manual_seed(0)
m75 = TransformerLM(8192, 768, 8, 12, 2771, max_seq=512, causal_sdpa=True,
                    linear_attn_ratio=0.75, linear_attn_impl="chunk",
                    linear_attn_chunk_size=64)
torch.manual_seed(0)
m50 = TransformerLM(8192, 768, 8, 12, 2871, max_seq=512, causal_sdpa=True,
                    linear_attn_ratio=0.5, linear_attn_impl="chunk",
                    linear_attn_chunk_size=64)
out["params"] = {
    "control": sum(p.numel() for p in m75.parameters()),
    "d50": sum(p.numel() for p in m50.parameters()),
}
print(json.dumps(out))
'''
    env_main = dict(os.environ)
    env_main["PYTHONPATH"] = str(REPO / "src")
    env_conf = dict(os.environ)
    env_conf["PYTHONPATH"] = str(conf_src)
    r_main = subprocess.run([sys.executable, "-c", script],
                            capture_output=True, text=True,
                            env=env_main, timeout=180)
    r_conf = subprocess.run([sys.executable, "-c", script],
                            capture_output=True, text=True,
                            env=env_conf, timeout=180)
    assert r_main.returncode == 0, r_main.stderr
    assert r_conf.returncode == 0, r_conf.stderr
    out_main = json.loads(r_main.stdout.strip().splitlines()[-1])
    out_conf = json.loads(r_conf.stdout.strip().splitlines()[-1])
    assert out_main["params"] == {
        "control": EXPECTED_PARAMS[CONTROL], "d50": EXPECTED_PARAMS[D50]}
    assert out_conf["params"] == out_main["params"]
    assert out_conf["tiny_state_keys"] == out_main["tiny_state_keys"]
    for k in ("tiny_sum", "tiny_abs_sum"):
        assert abs(out_main[k] - out_conf[k]) <= 1e-6 * max(1.0, abs(out_conf[k]))
    for a, b in zip(out_main["tiny_head"], out_conf["tiny_head"]):
        assert abs(a - b) <= 1e-6
    # Muon module is byte-identical; build_optimizer routing must match on an
    # identical tiny model state.
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.muon import build_optimizer, route_parameters
    from atomzero.transformer import TransformerLM
    torch.manual_seed(0)
    m = TransformerLM(64, 32, 2, 4, 64, max_seq=16,
                      linear_attn_ratio=0.5, linear_attn_chunk_size=8)
    muon_p, adamw_p = route_parameters(m)
    assert muon_p and adamw_p
    opt = build_optimizer(m, "muon", lr=6e-4, betas=(0.9, 0.95),
                          eps=1e-8, weight_decay=0.1, muon_lr=0.02,
                          muon_momentum=0.95, muon_ns_steps=5,
                          muon_nesterov=True, muon_weight_decay=0.1,
                          muon_scale="standard")
    assert len(opt.param_groups) == 2
    assert len([p for p in opt.param_groups[0]["params"]]
               if opt.param_groups[0].get("use_muon")
               else opt.param_groups[1]["params"]) == len(muon_p)


# ---------------------------------------------------------------------------
# Screen aggregate gate tests
# ---------------------------------------------------------------------------

def test_screen_no_go_and_one_pass_and_both_pass(tmp_path: Path):
    # NO-GO: neither reaches -0.01.
    art = make_screen_artifacts(
        tmp_path / "nogo", default_screen_losses(3.20, 3.195, 3.19 + 0.002))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "nogo.json")
    assert rc == 0 and probs == [] and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "NO-GO"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["selected_candidate"] is None
    assert s["overall"]["conditions"]["deltanet50_passed"] is False
    assert s["overall"]["conditions"]["earlyfull_passed"] is False
    assert s["aggregate"]["candidates"]["deltanet50"]["delta_vs_control_nats"] == \
        pytest.approx(3.195 - 3.20)
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True

    # One pass: deltanet50 passes, earlyfull fails.
    art = make_screen_artifacts(
        tmp_path / "one50", default_screen_losses(3.20, 3.18, 3.195))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "one50.json")
    assert rc == 0 and s["integrity_ok"]
    assert s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["gate_pass"] is True
    assert s["overall"]["selected_candidate"] == "deltanet50"
    assert s["overall"]["selected_arm"] == D50
    assert s["overall"]["tie_break_applied"] is False

    # One pass: earlyfull passes, deltanet50 fails.
    art = make_screen_artifacts(
        tmp_path / "oneef", default_screen_losses(3.20, 3.195, 3.18))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "oneef.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "earlyfull"
    assert s["overall"]["selected_arm"] == EARLY
    assert s["overall"]["tie_break_applied"] is False

    # Both pass: clear lower loss (diff 0.02 > 0.005) -> earlyfull.
    art = make_screen_artifacts(
        tmp_path / "both_low", default_screen_losses(3.20, 3.15, 3.13))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_low.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "earlyfull"
    assert s["overall"]["tie_break_applied"] is False
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.02)

    # Both pass: |diff| == 0.005 exactly -> tie-break chooses deltanet50.
    art = make_screen_artifacts(
        tmp_path / "both_tie", default_screen_losses(3.20, 3.15, 3.145))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "deltanet50"
    assert s["overall"]["tie_break_applied"] is True
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.005)
    assert "tie-break" in s["overall"]["selection_reason"]

    # Both pass: 0.0049 diff (<= 0.005) -> deltanet50 even though earlyfull lower.
    art = make_screen_artifacts(
        tmp_path / "both_tie2", default_screen_losses(3.20, 3.15, 3.1451))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie2.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "deltanet50"
    assert s["overall"]["tie_break_applied"] is True

    # Both pass: diff just above 0.005 -> lower loss earlyfull.
    art = make_screen_artifacts(
        tmp_path / "both_above", default_screen_losses(3.20, 3.15, 3.1449))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_above.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "earlyfull"
    assert s["overall"]["tie_break_applied"] is False


def test_screen_threshold_boundary_1e12(tmp_path: Path):
    # Exact -0.01 boundary passes (float tolerance only lets exact boundary).
    control = 3.20
    exact = control - 0.01
    art = make_screen_artifacts(
        tmp_path / "exact", default_screen_losses(control, exact, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "exact.json")
    assert rc == 0 and s["overall"]["conditions"]["deltanet50_passed"] is True
    assert s["overall"]["selected_candidate"] == "deltanet50"

    # Inside tolerance (delta slightly above -0.01 by < 1e-12) passes.
    inside = control - 0.01 + 0.5e-12
    art = make_screen_artifacts(
        tmp_path / "inside", default_screen_losses(control, inside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "inside.json")
    assert rc == 0 and s["overall"]["conditions"]["deltanet50_passed"] is True

    # Outside tolerance (delta above -0.01 by 2e-12) fails threshold.
    outside = control - 0.01 + 2e-12
    art = make_screen_artifacts(
        tmp_path / "outside", default_screen_losses(control, outside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "outside.json")
    assert rc == 0 and s["overall"]["conditions"]["deltanet50_passed"] is False
    assert s["overall"]["verdict"] == "NO-GO"

    # Both candidates exact boundary pass -> tie selected deltanet50.
    art = make_screen_artifacts(
        tmp_path / "both_exact", default_screen_losses(control, exact, exact))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "both_exact.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "deltanet50"
    assert s["overall"]["tie_break_applied"] is True


def test_screen_fail_closed_missing_extra_duplicate_tamper(tmp_path: Path):
    base = tmp_path / "base"
    art = make_screen_artifacts(base, default_screen_losses())
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "ok.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"

    def expect_no_data(path: Path, name: str, mutator):
        d = path / name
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
    d50_id = schema.run_id_for(D50, SCREEN_SEED)
    early_id = schema.run_id_for(EARLY, SCREEN_SEED)

    expect_no_data(base, "missing_run",
                   lambda d: shutil.rmtree(d / early_id))
    expect_no_data(base, "missing_eval",
                   lambda d: (d / d50_id / "eval.json").unlink())
    expect_no_data(base, "extra_wrong_seed_dir",
                   lambda d: (d / f"{CONTROL}_s20270119").mkdir())
    expect_no_data(base, "extra_arm_dir",
                   lambda d: (d / f"deltanet100_muon_s{SCREEN_SEED}").mkdir())
    expect_no_data(base, "extra_file",
                   lambda d: (d / "notes.txt").write_text("extra"))
    expect_no_data(base, "corrupt_run",
                   lambda d: (d / d50_id / "run.json").write_text("{bad"))
    expect_no_data(base, "corrupt_eval",
                   lambda d: (d / d50_id / "eval.json").write_text("{bad"))
    expect_no_data(base, "run_not_object",
                   lambda d: (d / d50_id / "run.json").write_text("[]"))
    expect_no_data(base, "eval_two_entries",
                   lambda d: (d / d50_id / "eval.json").write_text(
                       json.dumps(json.loads((d / d50_id / "eval.json")
                                             .read_text()) * 2)))
    expect_no_data(base, "duplicate_run_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, D50, SCREEN_SEED, 3.17,
                       duplicate_run_key="seed"))
    expect_no_data(base, "duplicate_eval_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, D50, SCREEN_SEED, 3.17,
                       duplicate_eval_key="ppl"))

    def mutate_run(field, value):
        def fn(d):
            p = d / d50_id / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("harness", "other"), ("phase", "confirmation"),
            ("phase_key", C50_KEY), ("candidate", "earlyfull"),
            ("round", "bad"), ("name", "bad"), ("run_id", "bad"),
            ("arm", CONTROL), ("seed", SCREEN_SEED + 1), ("run_index", 1),
            ("tokens", 1), ("steps", 3051), ("params", 63389184),
            ("params_expected", 63389184), ("baseline_params", 1),
            ("config_sha256_lf", "0" * 64),
            ("config_canonical_sha256", "0" * 64),
            ("source_manifest_sha256", "0" * 64),
            ("config_matches_expected", False),
            ("source_commit", "0" * 40), ("family", "bad"),
            ("train_wall_seconds", 0), ("tok_s", -1),
            ("peak_memory_mib", 0), ("peak_gpu_memory_mib", -1),
            ("peak_rss_mb", -1)]:
        expect_no_data(base, f"tamper_run_{field}", mutate_run(field, value))

    def mutate_eval(mut, name):
        def fn(d):
            p = d / d50_id / "eval.json"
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
            ("eval_config_modern", lambda e: e["config"].__setitem__(
                "modern_block", True)),
            ("eval_config_rope", lambda e: e["config"].__setitem__(
                "rope", True)),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff", 2771)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.75)),
    ]:
        expect_no_data(base, f"tamper_{name}", mutate_eval(mut, name))

    # Run eval_loss must match eval.json loss.
    def mismatch_loss(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 3.0
        _write_json(p, obj)
    expect_no_data(base, "tamper_run_eval_loss_mismatch", mismatch_loss)

    # Forbidden/extra/missing train flags.
    def cmd_replace(flag, value):
        def fn(d):
            p = d / d50_id / "run.json"
            obj = json.loads(p.read_text())
            idx = obj["cmd"].index(flag)
            obj["cmd"][idx + 1] = value
            _write_json(p, obj)
        return fn
    expect_no_data(base, "tamper_cmd_step", cmd_replace("--steps", "3051"))
    expect_no_data(base, "tamper_cmd_ff", cmd_replace("--ff", "2771"))
    expect_no_data(base, "tamper_cmd_lr", cmd_replace("--lr", "0.001"))

    def add_bad_flag(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"].append("--max-tokens")
        obj["cmd"].append("1")
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_forbidden_flag", add_bad_flag)

    def del_flag(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        del obj["cmd"][obj["cmd"].index("--no-checkpoint")]
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_no_checkpoint", del_flag)

    def cmd_drop_muon(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--optimizer")
        del obj["cmd"][i:i + 2]
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_drop_muon", cmd_drop_muon)

    def eval_cmd_windows(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["eval_cmd"].index("--windows")
        obj["eval_cmd"][i + 1] = "32"
        _write_json(p, obj)
    expect_no_data(base, "tamper_eval_cmd_windows", eval_cmd_windows)

    def tamper_corpus(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        obj["corpus"]["sha256"] = "0" * 64
        _write_json(p, obj)
    expect_no_data(base, "tamper_corpus_sha", tamper_corpus)

    def tamper_ckpt(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        obj["checkpoint"]["step"] = 3000
        _write_json(p, obj)
    expect_no_data(base, "tamper_ckpt_step", tamper_ckpt)

    def tamper_arch(d):
        p = d / d50_id / "run.json"
        obj = json.loads(p.read_text())
        obj["architecture_config"]["linear_attn_ratio"] = 0.75
        _write_json(p, obj)
    expect_no_data(base, "tamper_arch_config", tamper_arch)

    def swap_control_eval(d):
        # Make control eval match candidate's lower loss -> config valid but
        # ensure extra checks would catch run/eval mismatches elsewhere.
        p = d / ctrl_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 1.0
        _write_json(p, obj)
    expect_no_data(base, "tamper_control_loss_mismatch", swap_control_eval)


# ---------------------------------------------------------------------------
# Confirmation aggregate gate tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", [C50_KEY, CEF_KEY])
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
    for field in ("mean_comparator_eval_loss", "mean_candidate_eval_loss",
                  "mean_comparator_wall_seconds", "mean_candidate_tok_s",
                  "mean_comparator_peak_memory_mib"):
        assert s["aggregate"][field] is not None
    # FAIL: one positive seed cannot be rescued by a strong mean.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_pos", key,
        default_confirm_losses(key, (-0.20, 0.01, -0.20)))
    rc, s, probs = run_agg(art, key, tmp_path / f"{key}_fail_pos.json")
    assert rc == 0 and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is False
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is True
    # FAIL: all negative but mean above -0.01.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_mean", key,
        default_confirm_losses(key, (-0.005, -0.006, -0.007)))
    rc, s, probs = run_agg(art, key, tmp_path / f"{key}_fail_mean.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is True
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is False
    # FAIL: zero delta is not strictly negative.
    art = make_confirm_artifacts(
        tmp_path / f"{key}_fail_zero", key,
        default_confirm_losses(key, (-0.10, 0.0, -0.10)))
    rc, s, probs = run_agg(art, key, tmp_path / f"{key}_fail_zero.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["all_3_per_seed_deltas_negative"] is False


@pytest.mark.parametrize("key", [C50_KEY, CEF_KEY])
def test_confirmation_threshold_boundary_1e12(tmp_path: Path, key: str):
    # All deltas exactly -0.01 -> mean exact boundary passes.
    deltas = (-0.01, -0.01, -0.01)
    art = make_confirm_artifacts(
        tmp_path / f"{key}_exact", key,
        default_confirm_losses(key, deltas))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_exact.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"
    # Slightly worse than -0.01 (by 2e-12 each) -> mean fails threshold.
    d_bad = -0.01 + 2e-12
    art = make_confirm_artifacts(
        tmp_path / f"{key}_outside", key,
        default_confirm_losses(key, (d_bad, d_bad, d_bad)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_outside.json")
    assert rc == 0 and s["overall"]["verdict"] == "FAIL"
    assert s["overall"]["conditions"]["mean_delta_lte_minus_0_01"] is False
    # Slightly inside tolerance (0.5e-12 above -0.01 each) passes.
    d_ok = -0.01 + 0.5e-13
    art = make_confirm_artifacts(
        tmp_path / f"{key}_inside", key,
        default_confirm_losses(key, (d_ok, d_ok, d_ok)))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_inside.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"


@pytest.mark.parametrize("key", [C50_KEY, CEF_KEY])
def test_confirmation_fail_closed_cases(tmp_path: Path, key: str):
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    ctrl = CONTROL
    base = tmp_path / f"{key}_base"
    art = make_confirm_artifacts(base, key, default_confirm_losses(key))
    rc, s, _ = run_agg(art, key, tmp_path / f"{key}_ok.json")
    assert rc == 0 and s["overall"]["verdict"] == "PASS"
    r50 = schema.run_id_for(cand, CONFIRM_SEEDS[0])
    r51 = schema.run_id_for(cand, CONFIRM_SEEDS[1])
    r_ctrl = schema.run_id_for(ctrl, CONFIRM_SEEDS[0])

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
    expect_no_data("extra_dir", lambda d: (d / f"{ctrl}_s20270123").mkdir())
    expect_no_data("extra_wrong_candidate",
                   lambda d: (d / f"deltanet75_earlyfull_muon_s20270124")
                   .mkdir() if cand != EARLY else
                   (d / f"deltanet50_muon_s20270124").mkdir())
    expect_no_data("extra_file", lambda d: (d / "extra.json").write_text("{}"))
    expect_no_data("corrupt_run",
                   lambda d: (d / r50 / "run.json").write_text("{bad"))
    expect_no_data("duplicate_seed_key",
                   lambda d: (d / r_ctrl / "run.json").write_text(
                       (d / r_ctrl / "run.json").read_text().replace(
                           '"seed": 20270124,',
                           '"seed": 20270124, "seed": 20270124,', 1)))

    def mutate_run(rid, field, value):
        def fn(d):
            p = d / rid / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("params", 63389184),
            ("params_expected", EXPECTED_PARAMS[cand] + 123),
            ("seed", CONFIRM_SEEDS[1]), ("run_id", "bad"),
            ("arm", ctrl if cand != ctrl else EARLY),
            ("round", "bad"), ("phase", "screen"), ("phase_key", SCREEN_KEY),
            ("candidate", "earlyfull" if cfg["candidate"] == "deltanet50"
             else "deltanet50"),
            ("config_sha256_lf", "1" * 64),
            ("config_canonical_sha256", "1" * 64),
            ("source_manifest_sha256", "1" * 64),
            ("config_matches_expected", False),
            ("tokens", 1), ("steps", 3051), ("run_index", 99)]:
        expect_no_data(f"tamper_{field}", mutate_run(r50, field, value))

    # Seed-pair mismatch: control run.json claims candidate seed 20270125.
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

    wrong_ff = 2871 if cfg["arms"][cand]["model"]["ff"] == 2771 else 2771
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
            ("eval_config_modern", lambda e: e["config"].__setitem__(
                "modern_block", True)),
            ("eval_config_rope", lambda e: e["config"].__setitem__(
                "rope", True)),
            ("eval_config_speedrun", lambda e: e["config"].__setitem__(
                "speedrun_tricks", True)),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.25)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff",
                                                                 wrong_ff)),
    ]:
        expect_no_data(f"tamper_{name}",
                       tamper_eval(r50, mut))

    def eval_loss_mismatch(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 2.0
        _write_json(p, obj)
    expect_no_data("run_eval_loss_mismatch", eval_loss_mismatch)

    def cmd_tamper(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"].remove("--linear-attn-chunk-size")
        obj["cmd"].remove("64")
        _write_json(p, obj)
    expect_no_data("cmd_missing_hybrid_flag", cmd_tamper)

    def cmd_wrong_ratio(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        if "--linear-attn-ratio" in obj["cmd"]:
            i = obj["cmd"].index("--linear-attn-ratio")
            obj["cmd"][i + 1] = "0.75" if cfg["candidate"] == "deltanet50" \
                else "0.50"
        else:
            i = obj["cmd"].index("--hybrid-layers")
            obj["cmd"][i + 1] = "L,L,L,F,L,L,L,F"
        _write_json(p, obj)
    expect_no_data("cmd_wrong_geometry", cmd_wrong_ratio)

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

    def dup_run_json(d):
        p = d / r50 / "run.json"
        p.write_text(p.read_text().replace(
            '"schema_version": 1,', '"schema_version": 1, "arm": "x",', 1))
    expect_no_data("duplicate_key", dup_run_json)


def test_confirmation_config_mismatch_and_tampered_config_file(tmp_path: Path):
    cfg = load_cfg(C50_KEY)
    art = make_confirm_artifacts(
        tmp_path / "art", C50_KEY, default_confirm_losses(C50_KEY))
    # Config file edited (canonical hash breaks): NO-DATA.
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["decision"]["mean_delta_threshold_nats"] = -0.5
    bad_path = tmp_path / "bad_config.json"
    _write_json(bad_path, bad_cfg)
    rc = agg.main(["--artifacts", str(art), "--config", str(bad_path),
                   "--out", str(tmp_path / "bad.json")])
    s = json.loads((tmp_path / "bad.json").read_text())
    assert rc == 1 and s["integrity_ok"] is False
    assert s["overall"]["verdict"] == "NO-DATA"
    # Missing config / wrong artifacts from another phase.
    rc = agg.main(["--artifacts", str(art), "--config",
                   str(tmp_path / "missing.json"), "--out",
                   str(tmp_path / "missing.json.out")])
    assert rc == 1
    rc, s2, _ = run_agg(art, SCREEN_KEY, tmp_path / "wrong_phase.json")
    assert rc == 1 and s2["overall"]["verdict"] == "NO-DATA"
    # Artifacts directory missing entirely.
    rc = agg.main(["--artifacts", str(tmp_path / "no_dir"), "--config",
                   str(CONFIG_PATHS[C50_KEY]), "--out",
                   str(tmp_path / "nodir.json")])
    s3 = json.loads((tmp_path / "nodir.json").read_text())
    assert rc == 1 and s3["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Runner tests
# ---------------------------------------------------------------------------

def _make_fake_runner_env(monkeypatch, cfg: dict, losses_by_arm_seed: dict,
                          *, resume_setup: dict | None = None):
    """Monkeypatch runner I/O for in-process CPU smoke tests."""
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
                        "loss": 3.0, "elapsed_s": 123.4, "tok_s": 80000.0,
                        "val_loss": 3.1})
            return 0, [{"step": 3052, "tokens": 400031744, "loss": 3.0,
                        "elapsed_s": 123.4, "tok_s": 80000.0,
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
    # Phase A screen: one candidate passes.
    cfg_s = load_cfg(SCREEN_KEY)
    losses_s = {
        (CONTROL, SCREEN_SEED): 3.20,
        (D50, SCREEN_SEED): 3.18,
        (EARLY, SCREEN_SEED): 3.195,
    }
    calls = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert list((ws / "status_screen.json").is_file() for _ in [0]) == [True]
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "done" and st["phase_key"] == "screen"
    assert len(st["completed_runs"]) == 3
    art_s = ws / "artifacts" / "screen"
    rc_a, sum_s, probs_s = run_agg(art_s, SCREEN_KEY, tmp_path / "sum_s.json")
    assert rc_a == 0 and probs_s == [] and sum_s["integrity_ok"]
    assert sum_s["overall"]["selected_candidate"] == "deltanet50"
    assert len(calls["train"]) == 3 and len(calls["eval"]) == 3

    # Skip-valid resume: rerun with same workspace -> no train/eval calls.
    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done" and st2["completed_runs"] == st["completed_runs"]

    # Phase B deltanet50 in same workspace: phase-scoped artifacts/status
    # do not collide with screen.
    cfg_50 = load_cfg(C50_KEY)
    losses_50 = default_confirm_losses(C50_KEY)
    calls3 = _make_fake_runner_env(monkeypatch, cfg_50, losses_50)
    rc = runner.main(["--phase", "confirmation", "--candidate", "deltanet50",
                      "--config", str(CONFIG_PATHS[C50_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_deltanet50.json").is_file()
    assert (ws / "artifacts" / "confirmation_deltanet50").is_dir()
    assert (ws / "status_screen.json").is_file()
    assert len(calls3["train"]) == 6
    rc_b, sum_c, probs_c = run_agg(
        ws / "artifacts" / "confirmation_deltanet50", C50_KEY,
        tmp_path / "sum_c.json")
    assert rc_b == 0 and probs_c == [] and sum_c["overall"]["verdict"] == "PASS"

    # Phase B earlyfull in same workspace; existing screen/confirm artifacts
    # remain untouched.
    cfg_ef = load_cfg(CEF_KEY)
    losses_ef = default_confirm_losses(CEF_KEY)
    calls4 = _make_fake_runner_env(monkeypatch, cfg_ef, losses_ef)
    rc = runner.main(["--phase", "confirmation", "--candidate", "earlyfull",
                      "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_earlyfull.json").is_file()
    assert (ws / "artifacts" / "confirmation_earlyfull").is_dir()
    assert len(calls4["train"]) == 6
    rc_s2, sum_s2, _ = run_agg(art_s, SCREEN_KEY,
                               tmp_path / "sum_s_again.json")
    assert rc_s2 == 0 and sum_s2["overall"]["selected_candidate"] == "deltanet50"

    # Partial checkpoint resume: create an intermediate checkpoint for one run
    # in a fresh workspace; runner must append --resume and finish.
    ws2 = _prepare_runner_ws(tmp_path / "ws_resume")
    rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
    run0 = ws2 / "artifacts" / "screen" / rid0
    (run0 / "ckpt").mkdir(parents=True)
    (run0 / "ckpt" / "model.pt").write_text("INTERMEDIATE", encoding="utf-8")
    calls5 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws2)])
    assert rc == 0
    train_cmd0 = calls5["train"][0][2]
    assert "--resume" in train_cmd0
    # Other runs start fresh without --resume.
    assert "--resume" not in calls5["train"][1][2]
    st5 = json.loads((ws2 / "status_screen.json").read_text())
    assert st5["state"] == "done" and len(st5["completed_runs"]) == 3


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
        _write_json(out, [{"loss": 3.1}])  # invalid: missing fields/config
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


def test_runner_rejects_bad_phase_candidate_and_preflight(tmp_path: Path):
    # CLI mismatch fails without touching workspace.
    assert runner.main(["--phase", "screen", "--candidate", "deltanet50"]) == 2
    assert runner.main(["--phase", "confirmation"]) == 2
    assert runner.main(["--phase", "confirmation", "--candidate", "deltanet50",
                        "--config", str(CONFIG_PATHS[CEF_KEY])]) == 2
    # Resolution helper mappings.
    p, key = schema.resolve_config_path("screen", None, None, RESEARCH)
    assert key == SCREEN_KEY and p.name == schema.EXPECTED_CONFIG_FILE[SCREEN_KEY]
    p, key = schema.resolve_config_path("confirmation", "deltanet50", None,
                                        RESEARCH)
    assert key == C50_KEY
    p, key = schema.resolve_config_path("confirmation", "earlyfull", None,
                                        RESEARCH)
    assert key == CEF_KEY
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", "deltanet50", None, RESEARCH)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None, None, RESEARCH)


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-gdntest", pod_id="pod-id-1",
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


def _extract_tar_safe(tar_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r:gz") as tf:
        tf.extractall(dest)


def _make_staging_tree(staging: Path, cfg: dict, losses: dict,
                       *, status: dict | None = None) -> dict:
    """Create a valid extracted-artifact staging tree for watcher tests."""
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
    prefix = f"gdn_structural_{key}"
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
        "--aggregate-script", str(RESEARCH / "gdn_structural_aggregate.py"),
        "--config", str(config_path), "--phase", phase,
    ]
    if candidate:
        args += ["--candidate", candidate]
    args += list(extra)
    return args


def _run_watcher_scenario(tmp_path: Path, monkeypatch, key: str, scenario: str,
                          losses: dict | None = None,
                          stale: bool = False):
    """Run watcher.main against a scripted fake ssh/scp/lium/aggregate."""
    cfg = load_cfg(key)
    phase = cfg["phase"]
    candidate = cfg["candidate"]
    prefix = f"gdn_structural_{key}"
    out_dir = tmp_path / "watch_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_info = tmp_path / "pod.json"
    pod = _pod_info_doc()
    _write_json(pod_info, pod)
    if losses is None:
        losses = (default_screen_losses() if key == SCREEN_KEY
                  else default_confirm_losses(key))
    staging = tmp_path / "staging"
    status = _status_doc(cfg)
    if scenario == "runner_failed":
        status = _status_doc(cfg, state="failed", completed=[],
                             failed={schema.expected_run_ids(cfg)[0]:
                                     {"stage": "train", "error": "boom"}})
    staging_info = _make_staging_tree(staging, cfg, losses, status=status)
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
                if scenario == "watch_timeout":
                    st = dict(status); st["state"] = "training"
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps(st) + "\n__DRIVER_ALIVE__=1\n", "")
                if scenario == "status_incomplete":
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
        if "gdn_structural_aggregate.py" in " ".join(cmd):
            calls["agg"].append(cmd)
            if scenario == "aggregate_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "aggregate_error":
                raise RuntimeError("agg boom")
            if scenario == "aggregate_rc1":
                return subprocess.CompletedProcess(cmd, 1, "no data", "")
            if scenario == "summary_no_write":
                return subprocess.CompletedProcess(cmd, 0, "rc0", "")
            # Run the real aggregate function in-process.
            art = cmd[cmd.index("--artifacts") + 1]
            out = cmd[cmd.index("--out") + 1]
            cfg_p = cmd[cmd.index("--config") + 1]
            summary, problems = agg.aggregate(art, cfg_p)
            if scenario == "summary_tamper_verdict" and key == SCREEN_KEY:
                summary["overall"]["verdict"] = "CANDIDATE_SELECTED"
                summary["overall"]["selected_candidate"] = "earlyfull"
                summary["overall"]["selected_arm"] = EARLY
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["selected_candidate"] = "earlyfull"
                summary["aggregate"]["selected_arm"] = EARLY
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["conditions"]["earlyfull_passed"] = True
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
                summary["overall"]["selected_candidate"] = "earlyfull"
                summary["overall"]["selected_arm"] = EARLY
            elif scenario == "summary_tamper_tiebreak":
                summary["overall"]["tie_break_applied"] = True
                summary["overall"]["selected_candidate"] = "deltanet50"
                summary["overall"]["selected_arm"] = D50
                summary["aggregate"]["selected_candidate"] = "deltanet50"
                summary["aggregate"]["selected_arm"] = D50
                summary["aggregate"]["tie_break_applied"] = True
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["deltanet50_passed"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["verdict"] = "CANDIDATE_SELECTED"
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


@pytest.mark.parametrize("key,scenario,expect_verdict,expect_sel", [
    (SCREEN_KEY, "success", "CANDIDATE_SELECTED", "deltanet50"),
    (C50_KEY, "success", "PASS", None),
    (CEF_KEY, "success", "PASS", None),
], ids=["screen", "confirm_deltanet50", "confirm_earlyfull"])
def test_watcher_success_phases_clears_stale_destroys_pod(
        tmp_path: Path, monkeypatch, key, scenario, expect_verdict,
        expect_sel):
    if key == SCREEN_KEY:
        losses = default_screen_losses(3.20, 3.18, 3.195)  # deltanet50 only
    else:
        losses = default_confirm_losses(key)
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, key, scenario, losses=losses, stale=True)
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
    # Stale failed JSON removed; stale done/summary replaced with fresh.
    assert "STALE" not in p["done"].read_text()
    assert "STALE" not in p["summary"].read_text()
    assert calls["agg"] and calls["lium"]
    # Final checkpoints and logs were checked remotely before download.
    assert any("MISSING:" in s for s in calls["ssh"])
    assert any("tar -czf" in s for s in calls["ssh"])


def test_watcher_screen_no_go_still_writes_done(tmp_path: Path, monkeypatch):
    losses = default_screen_losses(3.20, 3.195, 3.19 + 0.002)
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, SCREEN_KEY, "success", losses=losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "NO-GO"
    assert done["summary_overall"]["selected_candidate"] is None
    assert done["pod_removed_verified"] is True


def test_watcher_confirmation_fail_still_writes_done(tmp_path: Path,
                                                     monkeypatch):
    # Valid data, gate not met (one positive paired seed) -> FAIL; the watch
    # completed with valid data, so done JSON is still written with FAIL.
    losses = default_confirm_losses(C50_KEY, (-0.10, 0.02, -0.10))
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, C50_KEY, "success", losses=losses, stale=True)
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
        rc, p, calls = _run_watcher_scenario(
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


def test_watcher_summary_tamper_verdict_and_selection(tmp_path: Path,
                                                     monkeypatch):
    for scenario in ("summary_tamper_verdict", "summary_tamper_selected",
                     "summary_tamper_tiebreak"):
        sub = tmp_path / scenario
        sub.mkdir()
        if scenario == "summary_tamper_tiebreak":
            # Both pass with diff 0.02 > 0.005 -> earlyfull wins, tie=false;
            # tampering to deltanet50 + tie=true must be rejected.
            losses = default_screen_losses(3.20, 3.15, 3.13)
        else:
            losses = default_screen_losses(3.20, 3.15, 3.145)
        rc, p, _ = _run_watcher_scenario(
            sub, monkeypatch, SCREEN_KEY, scenario, losses=losses, stale=True)
        assert rc == 1, scenario
        assert not p["done"].exists()
        fail = json.loads(p["fail"].read_text())
        assert fail["reason"] == "summary_invalid", (scenario, fail)
        assert fail["pod_removed_verified"] is True
    # Confirm summary failure tamper caught as invalid for confirmation.
    sub = tmp_path / "conf_tamper"
    sub.mkdir()
    rc, p, _ = _run_watcher_scenario(
        sub, monkeypatch, C50_KEY, "summary_tamper_verdict", stale=True)
    assert rc == 1 and not p["done"].exists()
    assert json.loads(p["fail"].read_text())["reason"] == "summary_invalid"


def test_watcher_removal_unverified_fails_closed(tmp_path: Path, monkeypatch):
    rc, p, calls = _run_watcher_scenario(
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
    cfg = load_cfg(SCREEN_KEY)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    # Missing pod info.
    rc = watch.main(_watch_args(
        "screen", None, tmp_path / "missing_pod.json", out_dir,
        CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "gdn_structural_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_missing"
    assert not (out_dir / "gdn_structural_screen_watch_done.json").exists()
    # Multi-pod list is rejected (no arbitrary selection).
    bad_pod = tmp_path / "multi_pod.json"
    _write_json(bad_pod, [_pod_info_doc(), _pod_info_doc(pod_id="pod-id-2",
                                                          huid="huid-2")])
    rc = watch.main(_watch_args(
        "screen", None, bad_pod, out_dir, CONFIG_PATHS[SCREEN_KEY],
        tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "gdn_structural_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_invalid"
    # Missing single pod object fields.
    bad2 = tmp_path / "bad_pod.json"
    _write_json(bad2, {"name": "x", "id": "y"})
    rc = watch.main(_watch_args(
        "screen", None, bad2, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    assert json.loads(
        (out_dir / "gdn_structural_screen_watch_failed.json").read_text()
    )["reason"] == "pod_info_invalid"


def test_watcher_ascii_safe_cp1254_output():
    code = (
        "import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
        "from research.gdn_structural_watch import safe_print;"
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
    monkeypatch.setenv("GDNS_POLL_SECONDS", "7")
    monkeypatch.setenv("GDNS_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("GDNS_REMOTE_ROOT", "/workspace/custom")
    a = watch.parse_args(["--phase", "screen",
                          "--pod-info", str(tmp_path / "p.json")])
    assert a._phase_key == "screen"
    assert a._prefix == "gdn_structural_screen"
    assert a.poll_seconds == 7.0 and a.timeout_hours == 3.5
    assert a.remote_tar == "/workspace/custom/gdn_structural_screen_results.tar.gz"
    assert a._config_path == CONFIG_PATHS[SCREEN_KEY]
    monkeypatch.delenv("GDNS_POLL_SECONDS")
    monkeypatch.delenv("GDNS_TIMEOUT_HOURS")
    monkeypatch.delenv("GDNS_REMOTE_ROOT")
    b = watch.parse_args(["--phase", "confirmation", "--candidate", "earlyfull",
                          "--pod-info", str(tmp_path / "p2.json")])
    assert b._phase_key == CEF_KEY
    assert b._prefix == "gdn_structural_confirmation_earlyfull"
    assert b.timeout_hours == 16.0
    assert b._config_path == CONFIG_PATHS[CEF_KEY]
    assert b.remote_tar == (
        "/workspace/gdnstructural/"
        "gdn_structural_confirmation_earlyfull_results.tar.gz")
    c = watch.parse_args(["--phase", "confirmation", "--candidate",
                          "deltanet50", "--config",
                          str(CONFIG_PATHS[C50_KEY]),
                          "--pod-info", str(tmp_path / "p3.json")])
    assert c._phase_key == C50_KEY and c.timeout_hours == 16.0
    with pytest.raises(SystemExit):
        watch.parse_args(["--phase", "confirmation"])


def test_watcher_pod_status_json_fail_closed_and_exact_identity():
    pods = watch.parse_pods_json(json.dumps([
        {"id": "id1", "huid": "h1", "name": "pod-1"}]))
    assert watch.pod_absent_from_ps(pods, "pod-1", "id1", "h1") is False
    # Substring / different identity must not count as present.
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
    prefix = f"gdn_structural_{key}"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses(3.20, 3.18, 3.195))
    _make_manifest(out_dir, cfg, staging, pod)
    # No pod info needed: manifest carries pod identity. Fake lium ps => [].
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
        if "gdn_structural_aggregate.py" in " ".join(cmd):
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
        "--aggregate-script", str(RESEARCH / "gdn_structural_aggregate.py"),
    ])
    assert rc == 0, (out_dir / f"{prefix}_watch_failed.json").read_text() \
        if (out_dir / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out_dir / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert done["summary_overall"]["selected_candidate"] == "deltanet50"
    assert calls["ssh"] == 0 and calls["scp"] == 0


def test_watcher_recover_local_tamper_and_pod_still_present(tmp_path: Path,
                                                            monkeypatch):
    cfg = load_cfg(C50_KEY)
    key = C50_KEY
    prefix = f"gdn_structural_{key}"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_confirm_losses(key))
    manifest_path = _make_manifest(out_dir, cfg, staging, pod)
    # Tamper an artifact file -> manifest hash mismatch -> fail, no done.
    art_file = out_dir / f"{prefix}_artifacts" / "artifacts" / key / \
        schema.expected_run_ids(cfg)[0] / "run.json"
    art_file.write_text("{tampered", encoding="utf-8")

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "lium":
            if cmd[1] == "ps":
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
            return subprocess.CompletedProcess(cmd, 0, "Removed", "")
        if "gdn_structural_aggregate.py" in " ".join(cmd):
            raise AssertionError("aggregate must not run on invalid recovery")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    args = [
        "--phase", "confirmation", "--candidate", "deltanet50",
        "--config", str(CONFIG_PATHS[key]), "--recover-local",
        "--out-dir", str(out_dir), "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"), "--lium-bin", "lium",
        "--python", sys.executable, "--aggregate-script",
        str(RESEARCH / "gdn_structural_aggregate.py"),
    ]
    rc = watch.main(args)
    assert rc == 1
    assert not (out_dir / f"{prefix}_watch_done.json").exists()
    fail = json.loads((out_dir / f"{prefix}_watch_failed.json").read_text())
    assert fail["reason"] == "recover_manifest_invalid"

    # Fresh valid recovery where pod still present -> watcher removes it via
    # lium rm and verifies absence, then completes.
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
        if "gdn_structural_aggregate.py" in " ".join(cmd):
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
    prefix = f"gdn_structural_{key}"
    # 1) Pod gone and local artifacts+manifest exist (prior crash after
    # download but before removal): recover without pod.
    out_dir = tmp_path / "out_gone"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses(3.20, 3.18, 3.195))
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
        if "gdn_structural_aggregate.py" in " ".join(cmd):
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

    # 2) Pod gone with no local artifacts -> failed JSON, no done.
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
    res1 = bundle.build_bundle(
        out1, tar1, REPO.parent, REPO, None)
    res2 = bundle.build_bundle(
        out2, tar2, REPO.parent, REPO, None)
    assert tar1.read_bytes() == tar2.read_bytes()
    assert res1["tar_sha256"] == res2["tar_sha256"]
    assert (out1 / "pins.json").read_bytes() == (out2 / "pins.json").read_bytes()
    assert res1["files"] == res2["files"]
    assert (out1 / "pins.json").is_file()
    pins = json.loads((out1 / "pins.json").read_text())
    assert set(pins["configs"]) == set(schema.PHASE_KEYS)
    assert pins["arms"] == list(schema.ALL_ARMS)
    assert len(pins["files"]) == res1["pins_count"]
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
    assert (out1 / "start_gdn_structural.sh").is_file()
    assert (out1 / "status_gdn_structural.py").is_file()
    assert (out1 / "check_env.py").is_file()
    for arm in schema.ALL_ARMS:
        for rel in bundle.arm_needed_files(arm, load_cfg(SCREEN_KEY)["arms"][arm]):
            assert (out1 / "arms" / arm / rel).is_file()
    # Bundle tar entry list sorted and deterministic, no pycache/checkpoints.
    names = tarfile.open(tar1, "r:gz").getnames()
    assert names == sorted(names)
    assert all(not n.endswith(".pyc") and "__pycache__" not in n
               for n in names)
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
    assert report["pins"]["checked"] == report["pins"]["expected"]
    assert set(report["phases"]) == set(schema.PHASE_KEYS)
    assert report["arms"] == list(schema.ALL_ARMS)
    # Extracted check_env detects pinned-file tampering.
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
    # status helper works on empty workspace and validates phase args.
    r3 = subprocess.run(
        [sys.executable, str(ext / "status_gdn_structural.py"), "--phase",
         "screen", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60)
    assert r3.returncode == 0
    st = json.loads(r3.stdout)
    assert st["phase_key"] == "screen" and st["status"]["_error"]
    r4 = subprocess.run(
        [sys.executable, str(ext / "status_gdn_structural.py"), "--phase",
         "confirmation", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60)
    assert r4.returncode == 2
    # Extracted bundle runner preflight (CPU, all 3 arms compile + --help).
    env2 = dict(os.environ)
    env2["PYTHONPATH"] = os.pathsep.join(
        [str(ext), str(ext / "src"), env.get("PYTHONPATH", "")])
    r5 = subprocess.run(
        [sys.executable, str(ext / "research" / "gdn_structural_runner.py"),
         "--phase", "screen", "--workspace", str(ext), "--preflight-only"],
        capture_output=True, text=True, env=env2, timeout=240)
    assert r5.returncode == 0, r5.stderr + r5.stdout[-2000:]
    pre = json.loads(r5.stdout[r5.stdout.find("{"):])
    assert pre["ok"] is True and pre["pins_ok"] is True
    assert pre["phase_key"] == SCREEN_KEY
    assert set(pre["arms"]) == set(schema.ALL_ARMS)
    assert all(v["cli_help_ok"] for v in pre["arms"].values())


def test_schema_strict_json_duplicate_and_safe_tar(tmp_path: Path):
    p = tmp_path / "dup.json"
    p.write_text('{"a": 1, "a": 2}', encoding="utf-8")
    obj, err = schema.load_json_strict(p)
    assert obj is None and "duplicate" in err.lower()
    p2 = tmp_path / "ok.json"
    p2.write_text('{"a": 1, "b": {"c": [1, 2]}}', encoding="utf-8")
    obj, err = schema.load_json_strict(p2)
    assert err is None and obj["b"]["c"] == [1, 2]

    # safe tar extraction rejects traversal/link members.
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


def test_prereg_doc_present_and_has_required_sections():
    assert PREREG_DOC.is_file()
    text = PREREG_DOC.read_text(encoding="utf-8")
    for needle in (
            "20270123", "20270124", "20270125", "20270126",
            "63,388,840", "63,384,856", "LLLFLLLF", "LFLFLFLF", "FLLLFLLL",
            "0.005", "deltanet50", "earlyfull", "NO-GO", "NO-DATA",
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e",
            "3.50", "10", "5.50", "16", "no GPU training", "local-only",
            "long-context", "seq 512"):
        assert needle.lower() in text.lower(), needle
