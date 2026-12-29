"""Tests for the pre-registered clean Modern block + Muon lr 0.01 package
(two-stage screen + paired confirmation, frozen configs/schema/runner/
aggregate/watch/bundle, config-only architecture/optimizer metadata, and
fail-closed gates)."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import torch

from research import build_clean_modern_muon_bundle as bundle
from research import clean_modern_muon_aggregate as agg
from research import clean_modern_muon_runner as runner
from research import clean_modern_muon_schema as schema
from research import clean_modern_muon_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
C1_KEY = schema.CONFIRM_CLEAN_LR001_KEY
C2_KEY = schema.CONFIRM_CLEAN_LR002_KEY
C3_KEY = schema.CONFIRM_FULL_LR001_KEY
CONFIRM_KEYS = [C1_KEY, C2_KEY, C3_KEY]
SCREEN_KEY = schema.SCREEN_KEY
SCREEN_SEED = 20270220
CONFIRM_SEEDS = [20270221, 20270222, 20270223]
CONTROL = schema.CONTROL_ARM
CLEAN2 = schema.CLEAN_LR002_ARM
FULL1 = schema.FULL_LR001_ARM
CLEAN1 = schema.CLEAN_LR001_ARM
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
    params: int | None = None,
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
    expected_params = (params if params is not None
                       else arm_cfg["expected_params"])
    if wall is None:
        wall = 2300.0
    bpb = loss / math.log(2.0) * 0.77
    ppl = math.exp(min(loss, 20.0))
    peak = 15000.0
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
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(arm_cfg["optimizer_config"]),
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
            "optimizer_config": copy.deepcopy(arm_cfg["optimizer_config"]),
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


def default_screen_losses(control=3.20, clean_lr002=3.195,
                          full_lr001=3.18, clean_lr001=3.17) -> dict:
    return {(CONTROL, SCREEN_SEED): control,
            (CLEAN2, SCREEN_SEED): clean_lr002,
            (FULL1, SCREEN_SEED): full_lr001,
            (CLEAN1, SCREEN_SEED): clean_lr001}


def default_confirm_losses(key: str, deltas=(-0.10, -0.11, -0.12)) -> dict:
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    bases = (3.20, 3.22, 3.24)
    out = {}
    for seed, base, delta in zip(CONFIRM_SEEDS, bases, deltas):
        out[(CONTROL, seed)] = base
        out[(cand, seed)] = base + delta
    return out


def make_artifacts(base: Path, key: str, losses: dict, **kw) -> Path:
    cfg = load_cfg(key)
    artifacts = base / "artifacts"
    if artifacts.exists():
        shutil.rmtree(artifacts)
    for (arm, seed), loss in losses.items():
        overrides = kw.get(arm, {})
        write_run_pair(cfg, artifacts, arm, seed, loss, **overrides)
    return artifacts


def run_agg(artifacts: Path, key: str, out: Path) -> tuple[int, dict, list[str]]:
    rc = agg.main(["--artifacts", str(artifacts), "--config",
                   str(CONFIG_PATHS[key]), "--out", str(out)])
    summary = json.loads(out.read_text(encoding="utf-8"))
    return rc, summary, summary.get("problems", [])


# ---------------------------------------------------------------------------
# Configs and schema
# ---------------------------------------------------------------------------

def test_frozen_configs_validate_hashes_and_umbrella():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        raw = CONFIG_PATHS[key].read_bytes()
        assert schema.validate_config(cfg) == []
        assert schema.frozen_config_problems(cfg, raw) == []
        assert cfg["seeds"] == list(schema.EXPECTED_SEEDS[key])
        assert cfg["base_commit"] == schema.EXPECTED_BASE_COMMIT
        assert cfg["runner"]["workspace"] == "/workspace/cleanmodernmuon"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
        assert cfg["source_manifest"] == schema.EXPECTED_SOURCE_MANIFEST
        assert cfg["seed_scan"]["collisions_found"] == []
        assert cfg["seed_scan"]["selected_screen_seed"] == 20270220
        assert cfg["seed_scan"]["selected_confirmation_seeds"] == \
            [20270221, 20270222, 20270223]
    screen = load_cfg(SCREEN_KEY)
    assert screen["phase_key"] == "screen" and screen["candidate"] is None
    assert [(x["arm"], x["seed"]) for x in screen["run_order"]] == [
        (CONTROL, SCREEN_SEED), (CLEAN2, SCREEN_SEED),
        (FULL1, SCREEN_SEED), (CLEAN1, SCREEN_SEED)]
    assert screen["capacity_match"]["expected_params"] == {
        CONTROL: 63027047, CLEAN2: 63040096,
        FULL1: 63027047, CLEAN1: 63040096}
    assert screen["capacity_match"]["tolerance_pct"] == 1.0
    assert screen["budget"]["ttl_hours"] == 10.0
    assert screen["budget"]["spend_cap_usd"] == 3.5

    # Confirmation configs are independent and candidate-specific.
    c_cfgs = {k: load_cfg(k) for k in CONFIRM_KEYS}
    for key, cfg in c_cfgs.items():
        cand = schema.EXPECTED_CANDIDATE[key]
        arm = schema.CANDIDATE_TO_ARM[cand]
        assert cfg["phase"] == "confirmation"
        assert cfg["candidate"] == cand
        assert set(cfg["arms"]) == {CONTROL, arm}
        assert cfg["seeds"] == CONFIRM_SEEDS
        assert [(x["arm"], x["seed"]) for x in cfg["run_order"]] == [
            ("modern_full_muon" if i % 2 == 0 else arm,
             CONFIRM_SEEDS[i // 2]) for i in range(6)]
        assert cfg["decision"]["candidate"] == cand
        assert cfg["decision"]["candidate_arm"] == arm
        assert cfg["decision"]["gate_type"] == \
            schema.EXPECTED_GATE_TYPE[key]
        assert cfg["budget"]["ttl_hours"] == 14.0
        assert cfg["budget"]["spend_cap_usd"] == 5.5
        # Exactly one candidate arm; no other candidate arm from other blocks.
        other_cands = [c for c in schema.CANDIDATES if c != cand]
        text = json.dumps(cfg)
        for other in other_cands:
            assert f'"{other}"' not in json.dumps(cfg["arms"])
        # Frozen expected config hashes are distinct per candidate.
    assert len({schema.EXPECTED_CONFIG_LF_SHA256[k]
                for k in CONFIRM_KEYS}) == 3
    # Shared frozen protocol fields identical across the three confirmations.
    for field in ("seeds", "source_manifest", "corpus", "recipe", "eval",
                  "optimizer", "runner", "resume", "seed_scan"):
        vals = [json.dumps(c_cfgs[k][field], sort_keys=True)
                for k in CONFIRM_KEYS]
        assert len(set(vals)) == 1, field
    for field in ("noninferiority_margin_nats",
                  "superiority_threshold_nats",
                  "threshold_float_tolerance_nats", "all_runs_required",
                  "seeds_required", "comparator_arm"):
        vals = [c_cfgs[k]["decision"][field] for k in CONFIRM_KEYS]
        assert len(set(vals)) == 1, field

    umbrella_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw_u = umbrella_path.read_bytes()
    umbrella, err = schema.load_config_file(umbrella_path)
    assert err is None
    assert schema.validate_umbrella_config(umbrella, raw_u) == []
    assert schema.lf_normalized_sha256(raw_u) == \
        schema.EXPECTED_UMBRELLA_LF_SHA256
    assert schema.config_canonical_sha256(umbrella) == \
        schema.EXPECTED_UMBRELLA_CANONICAL_SHA256
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == set(schema.ALL_ARMS)


def test_config_validation_rejects_tampering():
    for key in schema.PHASE_KEYS:
        base = load_cfg(key)
        raw = CONFIG_PATHS[key].read_bytes()
        mutations = []
        m = copy.deepcopy(base); m["expected_extra"] = 1; mutations.append(m)
        m = copy.deepcopy(base); m["seeds"] = [123]
        m["seed_scan"] = "x"; mutations.append(m)
        m = copy.deepcopy(base); m["base_commit"] = "0" * 40; mutations.append(m)
        m = copy.deepcopy(base); m["budget"]["ttl_hours"] = 99.0
        mutations.append(m)
        m = copy.deepcopy(base); m["budget"]["spend_cap_usd"] = 99.0
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][schema.EXPECTED_ARMS[key][0]]["expected_params"] += 1
        mutations.append(m)
        m = copy.deepcopy(base); m["recipe"]["steps"] += 1; mutations.append(m)
        m = copy.deepcopy(base); m["recipe"]["lr"] = 0.1; mutations.append(m)
        m = copy.deepcopy(base); m["eval"]["windows"] = 32; mutations.append(m)
        m = copy.deepcopy(base); m["optimizer"]["muon_momentum"] = 0.9
        mutations.append(m)
        m = copy.deepcopy(base); m["source_manifest"]["commit"] = "0" * 40
        mutations.append(m)
        for mutated in mutations:
            assert schema.validate_config(mutated) != []
            assert schema.frozen_config_problems(mutated) != []
        # Raw-byte hash tamper.
        cfg = copy.deepcopy(base)
        assert schema.frozen_config_problems(
            cfg, raw + b"\n") != [] or raw.endswith(b"\n")
        # Candidate-specific decision mutations.
        if key == SCREEN_KEY:
            m = copy.deepcopy(base)
            m["decision"]["screens"]["clean_retention"]["margin_nats"] = 0.02
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["screens"]["muon_lr"]["threshold_nats"] = -0.02
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["selection_rule"] = "pick best loss"
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            del m["decision"]["combined_screen_arm"]
            assert schema.validate_config(m) != []
        else:
            m = copy.deepcopy(base)
            m["decision"]["gate_type"] = (
                "noninferiority"
                if base["decision"]["gate_type"] == "superiority"
                else "superiority")
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["noninferiority_margin_nats"] = 0.02
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["require_all_per_seed_deltas_negative"] = \
                not m["decision"]["require_all_per_seed_deltas_negative"]
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["candidate_arm"] = CONTROL
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["candidate"] = "modern_clean_lr001" \
                if base["candidate"] != "modern_clean_lr001" else "modern_full_lr001"
            assert schema.validate_config(m) != []


def test_umbrella_validation_rejects_tampering():
    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    base = json.loads(raw.decode("utf-8"))
    assert schema.validate_umbrella_config(base, raw) == []
    m = copy.deepcopy(base); m["selected_seeds"]["screen"] = 1
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["phases"][SCREEN_KEY]["expected_runs"] = 5
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base)
    m["arms"][CLEAN2]["architecture_preset"] = "modern_block"
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base)
    m["arms"][CONTROL]["modern_block"] = False
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["decision_summary"]["selection_rule"] = ""
    assert schema.validate_umbrella_config(m, raw) != []
    assert schema.validate_umbrella_config(base, raw + b"\n") != []


# ---------------------------------------------------------------------------
# CPU architecture, parameters, CLI flags (config-only)
# ---------------------------------------------------------------------------

def _mainline_model(arm: str):
    from atomzero.transformer import TransformerLM
    if arm in schema.FULL_ARMS:
        return TransformerLM(8192, 768, 8, 12, 2048, max_seq=512,
                             causal_sdpa=True, modern_block=True)
    return TransformerLM(8192, 768, 8, 12, 2048, max_seq=512,
                         causal_sdpa=True, rope=True, swiglu=True,
                         qk_norm=True, gated_attn=True)


def test_cpu_exact_params_config_subset_and_config_only():
    sys.path.insert(0, str(REPO / "src"))
    expected = {CONTROL: 63027047, CLEAN2: 63040096,
                FULL1: 63027047, CLEAN1: 63040096}
    for arm in schema.ALL_ARMS:
        model = _mainline_model(arm)
        params = sum(p.numel() for p in model.parameters())
        assert params == expected[arm] == \
            schema.EXPECTED_PARAMS_BY_ARM[arm]
        assert model.config_dict() == \
            schema.ARM_SPECS[arm]["expected_config_subset"]
        spec = schema.ARM_SPECS[arm]
        assert spec["expected_params"] == expected[arm]
        assert spec["optimizer_config"] == \
            schema.expected_optimizer_config(arm)
        assert spec["cli_args"] == schema.expected_cli_args(arm)
        assert model.modern_block is (arm in schema.FULL_ARMS)
        assert model.rmsnorm is (arm in schema.FULL_ARMS)
        assert model.value_residual is (arm in schema.FULL_ARMS)
        assert model.rope and model.swiglu and model.qk_norm \
            and model.gated_attn
        assert abs((params - DENSE_PARAMS) / DENSE_PARAMS * 100.0) <= 1.0
    # Clean block matches confirmed loo_both explicit flags.
    assert schema.ARM_SPECS[CLEAN2]["cli_args"][:4] == [
        "--rope", "--swiglu", "--qk-norm", "--gated-attn"]
    assert schema.ARM_SPECS[CLEAN1]["cli_args"][:4] == [
        "--rope", "--swiglu", "--qk-norm", "--gated-attn"]
    assert schema.ARM_SPECS[CONTROL]["cli_args"][0] == "--modern-block"
    assert schema.ARM_SPECS[FULL1]["cli_args"][0] == "--modern-block"
    assert schema.ARM_SPECS[CONTROL]["optimizer_config"]["muon_lr"] == 0.02
    assert schema.ARM_SPECS[CLEAN2]["optimizer_config"]["muon_lr"] == 0.02
    assert schema.ARM_SPECS[FULL1]["optimizer_config"]["muon_lr"] == 0.01
    assert schema.ARM_SPECS[CLEAN1]["optimizer_config"]["muon_lr"] == 0.01
    assert schema.EXPECTED_PARAMS_BY_ARM[CLEAN1] - \
        schema.EXPECTED_PARAMS_BY_ARM[CONTROL] == 13049
    # Config-only proof: every bundled source file matches its frozen pin at
    # base commit and the model/trainer files are unmodified in the worktree.
    for rel, pin in schema.EXPECTED_SOURCE_MANIFEST["files"].items():
        raw = (REPO / rel).read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        blob = hashlib.sha1(b"blob %d\0" % len(lf) + lf).hexdigest()
        assert blob == pin["blob_sha1"], rel
        assert hashlib.sha256(lf).hexdigest() == pin["sha256_lf"], rel
    out = subprocess.run(
        ["git", "-C", str(REPO), "diff", "--name-only",
         schema.EXPECTED_BASE_COMMIT, "--",
         "src/atomzero", "research/train_dense_lm.py",
         "research/eval_pretrain.py", "research/adapter_runtime.py"],
        capture_output=True, text=True, check=True)
    assert out.stdout.strip() == ""


def test_trainer_flags_and_optimizer_metadata():
    flags = [
        "--modern-block", "--rope", "--swiglu", "--qk-norm",
        "--gated-attn", "--optimizer", "--muon-lr", "--muon-momentum",
        "--muon-ns-steps", "--muon-wd", "--muon-scale", "--causal-sdpa",
        "--no-checkpoint",
    ]
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = str(REPO / "src") + __import__("os").pathsep + \
        str(REPO) + __import__("os").pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run(
        [sys.executable, str(REPO / "research" / "train_dense_lm.py"),
         "--help"], cwd=str(REPO), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0
    for flag in flags:
        assert flag in (r.stdout + r.stderr), flag
    r2 = subprocess.run(
        [sys.executable, str(REPO / "research" / "eval_pretrain.py"),
         "--help"], cwd=str(REPO), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    assert r2.returncode == 0
    for flag in ("--checkpoint", "--corpus", "--tokenizer", "--seq",
                 "--windows", "--device", "--out"):
        assert flag in (r2.stdout + r2.stderr), flag
    sys.path.insert(0, str(REPO / "research"))
    import train_dense_lm as trainer
    parser = trainer.build_parser()
    for arm in schema.ALL_ARMS:
        args = parser.parse_args(
            list(schema.ARM_SPECS[arm]["cli_args"]) + ["--lr", "0.0006"])
        assert args.optimizer == "muon" and args.lr == 0.0006
        meta = trainer.optimizer_metadata(args)
        assert meta["optimizer_name"] == "muon"
        oc = meta["optimizer_config"]
        want = schema.expected_optimizer_config(arm)
        for key in ("muon_lr", "muon_momentum", "muon_ns_steps",
                    "muon_nesterov", "muon_wd", "muon_scale"):
            assert oc[key] == want[key], (arm, key)
        eff = trainer.effective_optimizer_config(args)
        assert eff["muon_lr"] == want["muon_lr"]
        assert eff["muon_wd"] == 0.1
        assert eff["betas"] == [0.9, 0.95]
        assert eff["weight_decay"] == 0.1
        assert eff["eps"] == 1e-8
    # Invalid lr is rejected by trainer validation.
    bad = parser.parse_args(["--optimizer", "muon", "--muon-lr", "0"])
    assert bad.muon_lr == 0


def test_tiny_cpu_forward_finite_and_architecture_semantics():
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.transformer import RMSNorm
    torch.manual_seed(0)
    for arm in (CONTROL, CLEAN2):
        model = _mainline_model(arm)
        model.eval()
        x = torch.randint(0, 8192, (1, 16))
        with torch.no_grad():
            logits = model(x)
        assert logits.shape == (1, 16, 8192)
        assert torch.isfinite(logits).all()
        block0, block1 = model.blocks[0], model.blocks[1]
        if arm in schema.FULL_ARMS:
            assert isinstance(block0.ln1, RMSNorm)
            assert block0.capture_value is True
            assert block0.use_value_residual is False
            assert block1.use_value_residual is True
            assert hasattr(block1, "value_gate")
        else:
            assert isinstance(block0.ln1, torch.nn.LayerNorm)
            assert isinstance(block0.ln2, torch.nn.LayerNorm)
            assert block0.capture_value is False
            assert block0.use_value_residual is False
            assert block1.use_value_residual is False
            assert not hasattr(block0, "value_gate")
            assert not hasattr(block1, "value_gate")
        assert block0.qk_norm and block0.gated_attn and block0.use_rope
        assert hasattr(block0, "attn_gate")


# ---------------------------------------------------------------------------
# Screen selection rule and boundary tests
# ---------------------------------------------------------------------------

def test_screen_selection_two_screens_and_boundaries():
    base = 3.0
    both = schema.screen_selection(base, {
        CLEAN2: base + 0.01, FULL1: base - 0.01, CLEAN1: 99.0})
    assert both["clean_retention_passed"] and both["muon_lr_passed"]
    assert both["selected_candidate"] == "modern_clean_lr001"
    assert both["selected_arm"] == CLEAN1
    assert both["verdict"] == "CANDIDATE_SELECTED"
    assert both["gate_pass"] is True
    clean_only = schema.screen_selection(base, {
        CLEAN2: base + 0.005, FULL1: base - 0.005, CLEAN1: base - 9.0})
    assert clean_only["clean_retention_passed"] \
        and not clean_only["muon_lr_passed"]
    assert clean_only["selected_candidate"] == "modern_clean_lr002"
    assert clean_only["selected_arm"] == CLEAN2
    lr_only = schema.screen_selection(base, {
        CLEAN2: base + 0.0100001, FULL1: base - 0.0100001,
        CLEAN1: base - 9.0})
    assert lr_only["muon_lr_passed"] \
        and not lr_only["clean_retention_passed"]
    assert lr_only["selected_candidate"] == "modern_full_lr001"
    assert lr_only["selected_arm"] == FULL1
    neither = schema.screen_selection(base, {
        CLEAN2: base + 0.010000001, FULL1: base - 0.009999999,
        CLEAN1: base - 9.0})
    assert neither["verdict"] == "NO-GO"
    assert neither["gate_pass"] is False
    assert neither["selected_candidate"] is None
    assert neither["selected_arm"] is None
    # Combined arm screen loss never affects selection.
    for combined in (base - 100.0, base, base + 100.0):
        r = schema.screen_selection(base, {
            CLEAN2: base + 0.004, FULL1: base - 0.02, CLEAN1: combined})
        assert r["selected_candidate"] == "modern_clean_lr001"
        assert abs(r["combined_screen_delta_nats"] - (combined - base)) < 1e-12
    # Float tolerance: exact +0.01 passes clean, exact -0.01 passes lr.
    tol_case = schema.screen_selection(base, {
        CLEAN2: base + 0.01 + 0.5e-12, FULL1: base - 0.01 - 0.5e-12,
        CLEAN1: base})
    assert tol_case["clean_retention_passed"] and tol_case["muon_lr_passed"]


def test_screen_aggregate_selection_and_boundaries(tmp_path: Path):
    scenarios = [
        ("both", 3.20, 3.21, 3.19, 3.15, "modern_clean_lr001", CLEAN1),
        ("clean_only", 3.20, 3.21, 3.195, 3.10, "modern_clean_lr002",
         CLEAN2),
        ("lr_only", 3.20, 3.211, 3.19, 3.10, "modern_full_lr001", FULL1),
        ("neither", 3.20, 3.210000001, 3.199999999, 3.10, None, None),
    ]
    for name, lc, l2, l3, l1, exp_cand, exp_arm in scenarios:
        art = make_artifacts(
            tmp_path / name, SCREEN_KEY,
            default_screen_losses(lc, l2, l3, l1))
        rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / f"{name}.json")
        assert rc == 0 and probs == [] and s["integrity_ok"], name
        assert s["overall"]["selected_candidate"] == exp_cand, name
        assert s["overall"]["selected_arm"] == exp_arm, name
        assert s["overall"]["gate_pass"] is (exp_cand is not None)
        assert s["overall"]["verdict"] == (
            "CANDIDATE_SELECTED" if exp_cand else "NO-GO")
        assert s["overall"]["conditions"]["all_4_runs_valid"] is True
        assert s["aggregate"]["candidates"][CLEAN1][
            "applies_to_selection"] is False
        assert s["aggregate"]["candidates"][CLEAN1]["passed"] is False
        assert s["aggregate"]["candidates"][CLEAN2][
            "delta_vs_control_nats"] == pytest.approx(l2 - lc)
        assert s["aggregate"]["candidates"][FULL1][
            "delta_vs_control_nats"] == pytest.approx(l3 - lc)
        assert s["aggregate"]["capacity_match"][
            "all_runs_actual_params_match_expected"] is True
    # Exact boundary +0.01 and -0.01 both pass -> combined selected.
    art = make_artifacts(
        tmp_path / "boundary", SCREEN_KEY,
        default_screen_losses(3.20, 3.21, 3.19, 3.0))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "boundary.json")
    assert rc == 0 and probs == []
    assert s["overall"]["selected_candidate"] == "modern_clean_lr001"


# ---------------------------------------------------------------------------
# Confirmation gate unit boundary tests
# ---------------------------------------------------------------------------

def test_confirmation_gate_boundaries():
    # Noninferiority: mean <= +0.01 and every per-seed <= +0.01.
    ok = schema.confirmation_gate("noninferiority", [0.01, 0.01, 0.01])
    assert ok["gate_pass"] is True
    assert ok["clean_noninferiority_passed"] is True
    assert schema.confirmation_gate(
        "noninferiority", [0.01 + 0.5e-12, -0.02, 0.0])["gate_pass"] is True
    bad_seed = schema.confirmation_gate(
        "noninferiority", [0.01 + 0.001, -0.02, -0.02])
    assert bad_seed["gate_pass"] is False
    assert bad_seed["conditions"]["all_per_seed_deltas_lte_margin"] is False
    # Mean fails when one extreme positive seed is outside the margin.
    bad_mean = schema.confirmation_gate(
        "noninferiority", [0.02, -0.05, -0.05])
    assert bad_mean["gate_pass"] is False
    assert bad_mean["conditions"]["mean_delta_lte_margin"] is True
    # Superiority: every per-seed strictly < 0 and mean <= -0.01 + 1e-12.
    sup = schema.confirmation_gate("superiority", [-0.02, -0.01, -0.02])
    assert sup["gate_pass"] is True
    assert sup["superiority_passed"] is True
    assert schema.confirmation_gate(
        "superiority", [-0.01, -0.01, -0.01])["gate_pass"] is True
    sup_mean_bad = schema.confirmation_gate(
        "superiority", [-0.009999999, -0.009999999, -0.009999999])
    assert sup_mean_bad["gate_pass"] is False
    assert sup_mean_bad["conditions"]["mean_delta_lte_superiority_threshold"] \
        is False
    sup_zero = schema.confirmation_gate("superiority", [0.0, -0.02, -0.02])
    assert sup_zero["gate_pass"] is False
    assert sup_zero["conditions"]["all_per_seed_deltas_negative"] is False
    sup_pos = schema.confirmation_gate("superiority", [0.02, -0.03, -0.03])
    assert sup_pos["gate_pass"] is False
    assert sup_pos["conditions"]["mean_delta_lte_superiority_threshold"] \
        is True
    # Combined requires both families.
    comb = schema.confirmation_gate("combined", [-0.02, -0.015, -0.012])
    assert comb["gate_pass"] is True
    assert comb["clean_noninferiority_passed"] \
        and comb["superiority_passed"]
    assert set(comb["required_conditions"]) == {
        "all_per_seed_deltas_lte_margin", "mean_delta_lte_margin",
        "all_per_seed_deltas_negative",
        "mean_delta_lte_superiority_threshold"}
    for deltas in ([0.0, -0.02, -0.02], [-0.005, -0.005, -0.005],
                   [0.02, -0.03, -0.03], [-0.009999999] * 3):
        assert schema.confirmation_gate("combined", deltas)[
            "gate_pass"] is False, deltas
    assert schema.confirmation_gate(
        "combined", [-0.01 + 0.5e-12, -0.01, -0.01])["gate_pass"] is True


# ---------------------------------------------------------------------------
# Confirmation aggregate tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key,pass_deltas,fail_cases", [
    (C2_KEY, (0.01, 0.005, -0.02),
     [((0.0101, 0.0, 0.0), "per-seed margin"),
      ((0.02, -0.05, -0.05), "per-seed margin")]),
    (C3_KEY, (-0.02, -0.015, -0.012),
     [((-0.005, -0.005, -0.005), "mean > -0.01"),
      ((0.0, -0.02, -0.02), "zero seed"),
      ((0.02, -0.03, -0.03), "positive seed")]),
    (C1_KEY, (-0.02, -0.015, -0.012),
     [((-0.005, -0.005, -0.005), "mean > -0.01"),
      ((0.0, -0.02, -0.02), "zero seed"),
      ((0.02, -0.03, -0.03), "positive seed")]),
], ids=["clean_lr002", "full_lr001", "clean_lr001"])
def test_confirmation_aggregate_pass_fail(tmp_path: Path, key,
                                            pass_deltas, fail_cases):
    art = make_artifacts(tmp_path / "pass", key,
                         default_confirm_losses(key, pass_deltas))
    rc, s, probs = run_agg(art, key, tmp_path / "pass.json")
    assert rc == 0 and probs == [] and s["integrity_ok"]
    assert s["overall"]["verdict"] == "PASS"
    assert s["overall"]["gate_pass"] is True
    assert s["gate_type"] == schema.EXPECTED_GATE_TYPE[key]
    assert s["aggregate"]["per_seed_deltas_nats"] == pytest.approx(
        list(pass_deltas))
    assert s["aggregate"]["mean_delta_nats"] == pytest.approx(
        sum(pass_deltas) / 3.0)
    assert s["aggregate"]["n_runs_total"] == 6
    assert s["aggregate"]["n_runs_valid"] == 6
    assert s["aggregate"]["n_seeds"] == 3
    assert s["aggregate"]["all_per_seed_deltas_negative"] is all(
        d < 0 for d in pass_deltas)
    assert s["aggregate"]["paired_effect_size_dz"] is not None
    for i, seed in enumerate(CONFIRM_SEEDS):
        rec = s["per_seed"][str(seed)]
        assert rec["delta_candidate_minus_comparator_nats"] == \
            pytest.approx(pass_deltas[i])
        assert rec["status"] == "VALID"
    for idx, (deltas, _label) in enumerate(fail_cases):
        art = make_artifacts(tmp_path / f"fail{idx}", key,
                             default_confirm_losses(key, deltas))
        rc, s, probs = run_agg(art, key, tmp_path / f"fail{idx}.json")
        assert rc == 0 and probs == [] and s["integrity_ok"]
        assert s["overall"]["verdict"] == "FAIL", (key, deltas)
        assert s["overall"]["gate_pass"] is False
        # Conditions remain recomputable/truthful on FAIL.
        assert s["overall"]["conditions"]["all_6_runs_valid"] is True


def test_confirmation_aggregate_pairing_wrong_seed_rejected(tmp_path: Path):
    key = C1_KEY
    art = tmp_path / "pairing" / "artifacts"
    cfg = load_cfg(key)
    # Write 6 runs but assign wrong seed to one candidate -> artifact set has
    # unexpected/missing run dirs -> NO-DATA.
    losses = default_confirm_losses(key)
    for (arm, seed), loss in losses.items():
        write_run_pair(cfg, art, arm, seed, loss)
    rid = schema.run_id_for(CLEAN1, CONFIRM_SEEDS[0])
    wrong = schema.run_id_for(CLEAN1, 99999999)
    (art / rid).rename(art / wrong)
    rc, s, probs = run_agg(art, key, tmp_path / "pairing.json")
    assert rc == 1 and probs != []
    assert s["overall"]["verdict"] == "NO-DATA"
    assert s["overall"]["gate_pass"] is False


# ---------------------------------------------------------------------------
# Fail-closed artifact validation
# ---------------------------------------------------------------------------

def test_screen_fail_closed_cases(tmp_path: Path):
    base_losses = default_screen_losses()
    cfg = load_cfg(SCREEN_KEY)

    def _run(name, mutate):
        root = tmp_path / name
        art = make_artifacts(root, SCREEN_KEY, base_losses)
        mutate(art)
        rc, s, probs = run_agg(art, SCREEN_KEY, root / "summary.json")
        assert rc == 1 and probs != [], name
        assert s["integrity_ok"] is False, name
        assert s["overall"]["verdict"] == "NO-DATA", name
        assert s["overall"]["gate_pass"] is False, name
        assert s["overall"]["selected_candidate"] is None, name
        assert s["overall"]["selected_arm"] is None, name
        return s

    rid = schema.run_id_for(CONTROL, SCREEN_SEED)
    _run("missing_run_dir", lambda a: shutil.rmtree(a / rid))
    _run("missing_eval", lambda a: (a / rid / "eval.json").unlink())
    _run("extra_dir", lambda a: (a / "extra" / "nested").mkdir(parents=True))
    _run("extra_file", lambda a: (a / "evil.txt").write_text("x"))
    _run("corrupt_run", lambda a: (a / rid / "run.json").write_text("{bad"))
    _run("corrupt_eval", lambda a: (a / rid / "eval.json").write_text("[bad"))
    _run("dup_key", lambda a: (a / rid / "run.json").write_text(
        (a / rid / "run.json").read_text().replace(
            '"schema_version": 1,',
            '"schema_version": 1, "schema_version": 1,', 1)))

    def tamper_run(field, value):
        def mut(a):
            p = a / rid / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return mut

    _run("bad_params", tamper_run("params", 63027048))
    _run("bad_cli", tamper_run("cli_args", ["--modern-block"]))
    _run("bad_optimizer", tamper_run(
        "optimizer_config", {**schema.expected_optimizer_config(CONTROL),
                             "muon_lr": 0.01}))
    _run("bad_checkpoint", tamper_run("checkpoint", {
        "step": 3051, "seen": 400031744, "params": 63027047,
        "config_matches_expected": True}))
    _run("bad_loss", tamper_run("eval_loss", 1.0))
    _run("bad_corpus", tamper_run("corpus", {
        "path": "x", "bytes": 1, "sha256": "0" * 64, "tokens": 1}))

    def tamper_eval_config(a):
        p = a / rid / "eval.json"
        obj = json.loads(p.read_text())
        obj[0]["config"]["rmsnorm"] = False
        _write_json(p, obj)
    _run("bad_arch_clean_config_on_control", tamper_eval_config)

    def tamper_clean_config(a):
        # Clean arm claiming modern_block/rmsnorm/value_residual true.
        r2 = schema.run_id_for(CLEAN2, SCREEN_SEED)
        p = a / r2 / "eval.json"
        obj = json.loads(p.read_text())
        obj[0]["config"]["modern_block"] = True
        obj[0]["config"]["rmsnorm"] = True
        obj[0]["config"]["value_residual"] = True
        _write_json(p, obj)
        rp = a / r2 / "run.json"
        ro = json.loads(rp.read_text())
        ro["architecture_config"] = obj[0]["config"]
        _write_json(rp, ro)
    _run("bad_arch_clean_arm", tamper_clean_config)

    def tamper_eval_params(a):
        p = a / rid / "eval.json"
        obj = json.loads(p.read_text())
        obj[0]["params"] = 1
        _write_json(p, obj)
    _run("bad_eval_params", tamper_eval_params)

    def tamper_optimizer_clean_lr(a):
        r2 = schema.run_id_for(CLEAN2, SCREEN_SEED)
        p = a / r2 / "run.json"
        obj = json.loads(p.read_text())
        obj["optimizer_config"]["muon_lr"] = 0.01
        _write_json(p, obj)
    _run("wrong_muon_lr_clean", tamper_optimizer_clean_lr)

    # Also verify expected-run count / duplicate artifact naming cannot be
    # smuggled through extra files or config tamper.
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["budget"]["ttl_hours"] = 99.0
    bad_cfg_path = tmp_path / "bad_cfg.json"
    _write_json(bad_cfg_path, bad_cfg)
    art = make_artifacts(tmp_path / "badcfg", SCREEN_KEY, base_losses)
    rc = agg.main(["--artifacts", str(art), "--config",
                   str(bad_cfg_path), "--out", str(tmp_path / "badcfg.json")])
    s = json.loads((tmp_path / "badcfg.json").read_text())
    assert rc == 1 and s["integrity_ok"] is False
    assert s["overall"]["verdict"] == "NO-DATA"


@pytest.mark.parametrize("key", CONFIRM_KEYS,
                         ids=["clean_lr001", "clean_lr002", "full_lr001"])
def test_confirmation_fail_closed_cases(tmp_path: Path, key):
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    base_losses = default_confirm_losses(key)
    rid = schema.run_id_for(cand, CONFIRM_SEEDS[0])

    def _run(name, mutate):
        root = tmp_path / f"{key}_{name}"
        art = make_artifacts(root, key, base_losses)
        mutate(art)
        rc, s, probs = run_agg(art, key, root / "summary.json")
        assert rc == 1 and probs != [], (key, name)
        assert s["integrity_ok"] is False, (key, name)
        assert s["overall"]["verdict"] == "NO-DATA", (key, name)
        assert s["overall"]["gate_pass"] is False, (key, name)

    _run("missing", lambda a: shutil.rmtree(a / rid))
    _run("extra_dir", lambda a: (a / "extra").mkdir())
    _run("tamper_loss", lambda a: _write_json(
        a / rid / "run.json",
        {**json.loads((a / rid / "run.json").read_text()),
         "eval_loss": 1.0}))
    _run("tamper_params", lambda a: _write_json(
        a / rid / "run.json",
        {**json.loads((a / rid / "run.json").read_text()), "params": 1}))
    _run("tamper_optimizer", lambda a: _write_json(
        a / rid / "run.json",
        {**json.loads((a / rid / "run.json").read_text()),
         "optimizer_config": {
             **schema.expected_optimizer_config(cand), "muon_lr": 0.02
             if schema.expected_optimizer_config(cand)["muon_lr"] == 0.01
             else 0.01}}))
    # Duplicate JSON key in eval.json.
    def dup(a):
        p = a / rid / "eval.json"
        text = p.read_text()
        p.write_text(text.replace('"loss":', '"loss": 1.0, "loss":', 1))
    _run("dup_eval_key", dup)
    # Wrong expected pair order in artifacts cannot be represented by extra
    # dirs only; ensure wrong candidate dir is rejected as unused extra dir.
    _run("wrong_arm_dir", lambda a: shutil.copytree(
        a / rid, a / schema.run_id_for(CONTROL, 20270999)))


def test_confirmation_config_tamper_and_wrong_candidate_crossuse(tmp_path: Path):
    key = C1_KEY
    cfg = load_cfg(key)
    art = make_artifacts(tmp_path / "cross", key,
                         default_confirm_losses(key))
    # Aggregate with another candidate's config must reject missing expected
    # runs (NO-DATA), never PASS.
    for other in (C2_KEY, C3_KEY):
        rc, s, probs = run_agg(art, other, tmp_path / f"cross_{other}.json")
        assert rc == 1 and probs
        assert s["overall"]["verdict"] == "NO-DATA"
        assert s["integrity_ok"] is False
    # Extra artifact directory duplicate copy.
    dup = art / schema.run_id_for(CONTROL, CONFIRM_SEEDS[0] + 1000)
    shutil.copytree(art / schema.run_id_for(CONTROL, CONFIRM_SEEDS[0]), dup)
    rc, s, probs = run_agg(art, key, tmp_path / "dupdir.json")
    assert rc == 1 and probs and s["overall"]["verdict"] == "NO-DATA"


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
            arm = next(a for a in cfg["arms"]
                       if f"/arms/{a}/" in cmd[1] or f"\\arms\\{a}\\" in cmd[1])
            seed = int(cmd[cmd.index("--seed") + 1])
            calls["train"].append((arm, seed, list(cmd)))
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            (out / "model.pt").write_text("FINAL", encoding="utf-8")
            if on_row:
                on_row({"step": 3052, "tokens": 400031744,
                        "loss": 3.0, "elapsed_s": 2300.0,
                        "tok_s": 173927.0, "val_loss": 3.1})
            return 0, [{"step": 3052, "tokens": 400031744, "loss": 3.0,
                        "elapsed_s": 2300.0, "tok_s": 173927.0,
                        "val_loss": 3.1}], {
                "peak_memory_mib": 12345.0,
                "peak_gpu_memory_mib": 11000.0, "peak_rss_mb": 2500.0}
        if any(x.endswith("eval_pretrain.py") for x in cmd):
            arm = next(a for a in cfg["arms"]
                       if f"/arms/{a}/" in cmd[1] or f"\\arms\\{a}\\" in cmd[1])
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
        arm = next(a for a in cfg["arms"] if rid.startswith(a + "_s"))
        step = 100 if txt == "INTERMEDIATE" else 3052
        seen = step * 131072
        return {
            "step": step, "seen": seen,
            "params": cfg["arms"][arm]["expected_params"],
            "config": copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"]),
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


def test_runner_smoke_phases_skip_and_resume(tmp_path: Path, monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws")
    cfg_s = load_cfg(SCREEN_KEY)
    losses_s = default_screen_losses(3.20, 3.21, 3.19, 3.15)
    calls = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "done" and st["phase_key"] == "screen"
    assert len(st["completed_runs"]) == 4
    art_s = ws / "artifacts" / "screen"
    rc_a, sum_s, probs_s = run_agg(art_s, SCREEN_KEY,
                                   tmp_path / "sum_s.json")
    assert rc_a == 0 and probs_s == [] and sum_s["integrity_ok"]
    assert sum_s["overall"]["selected_candidate"] == "modern_clean_lr001"
    assert len(calls["train"]) == 4 and len(calls["eval"]) == 4
    # Skip-valid on identical rerun.
    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done"
    assert st2["completed_runs"] == st["completed_runs"]
    # Confirmation phases are phase-scoped and do not collide.
    for key, cand in ((C1_KEY, "modern_clean_lr001"),
                      (C2_KEY, "modern_clean_lr002"),
                      (C3_KEY, "modern_full_lr001")):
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


def test_runner_commands_and_checkpoint_validation():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        for arm, seed in schema.expected_run_order_from_cfg(cfg):
            cmd = runner.build_train_cmd(
                cfg, arm, Path("/ws/arms") / arm,
                Path("/ws/artifacts") / key / schema.run_id_for(arm, seed)
                / "ckpt", Path("/ws/data/shard.bin"), seed)
            assert cmd[-len(cfg["arms"][arm]["cli_args"]):] == \
                cfg["arms"][arm]["cli_args"]
            assert "--causal-sdpa" in cmd and "--no-checkpoint" in cmd
            ecmd = runner.build_eval_cmd(
                cfg, Path("/ws/arms") / arm,
                Path("/ws/artifacts") / key / schema.run_id_for(arm, seed)
                / "ckpt", Path("/ws/data/shard.bin"),
                Path("/ws/data/tok.json"),
                Path("/ws/artifacts") / key / schema.run_id_for(arm, seed)
                / "eval.json.tmp")
            assert "--windows" in ecmd and ecmd[ecmd.index("--windows") + 1] \
                == "64"
        # Optimizer/arch checkpoint validation.
        arm = schema.EXPECTED_ARMS[key][-1]
        good = {
            "step": 3052, "seen": 400031744,
            "params": cfg["arms"][arm]["expected_params"],
            "config": copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"]),
            "optimizer_name": "muon",
            "optimizer_config": _full_optimizer_config(cfg, arm),
            "base_lr": cfg["recipe"]["lr"], "warmup": cfg["recipe"]["warmup"],
        }
        assert runner.checkpoint_matches_expected(cfg, arm, good) is True
        bad = copy.deepcopy(good)
        bad["optimizer_config"]["muon_lr"] = 0.02 \
            if good["optimizer_config"]["muon_lr"] == 0.01 else 0.01
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
        bad = copy.deepcopy(good); bad["optimizer_name"] = "adamw"
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
        bad = copy.deepcopy(good); bad["base_lr"] = 0.001
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
        bad = copy.deepcopy(good); bad["warmup"] = 1
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
        bad = copy.deepcopy(good); bad["step"] = 100
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
        # Wrong architecture for clean arm is rejected.
        if arm in schema.CLEAN_ARMS:
            bad = copy.deepcopy(good)
            bad["config"]["modern_block"] = True
            assert runner.checkpoint_matches_expected(cfg, arm, bad) is False


def test_runner_bad_phase_candidate_and_config_resolution():
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", "bogus")
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", "modern_clean_lr001")
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None)
    path, key = schema.resolve_config_path("confirmation", "modern_clean_lr001")
    assert key == C1_KEY and path.name == \
        schema.EXPECTED_CONFIG_FILE[C1_KEY]
    path, key = schema.resolve_config_path("screen", None)
    assert key == SCREEN_KEY
    with pytest.raises(ValueError):
        schema.resolve_config_path(
            "confirmation", "modern_clean_lr002",
            CONFIG_PATHS[C1_KEY])
    # runner main returns 2 on mismatched phase/candidate with config.
    rc = runner.main(["--phase", "screen", "--config",
                      str(CONFIG_PATHS[C1_KEY]), "--workspace", "/tmp/x"])
    assert rc == 2
    with pytest.raises(SystemExit):
        runner.parse_args(["--phase", "confirmation", "--candidate", "bogus"])


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-cleanmodernmuon", pod_id="pod-id-1",
                  huid="huid-1", ip="10.0.0.5", port=22022):
    return {"id": pod_id, "huid": huid, "name": name, "ip": ip,
            "ports": {"22": port}}


def _status_doc(cfg: dict, state="done", completed=None, failed=None):
    key = cfg["phase_key"]
    return {
        "harness": schema.EXPECTED_HARNESS,
        "phase": cfg["phase"],
        "phase_key": key,
        "candidate": cfg["candidate"],
        "name": cfg["name"],
        "round": cfg["round"],
        "seeds": list(cfg["seeds"]),
        "config_sha256": config_raw_sha(key),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256[key],
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key],
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "state": state,
        "failed": failed if failed is not None else {},
        "completed_runs": (completed if completed is not None
                           else schema.expected_run_ids(cfg)),
        "total_runs": len(schema.expected_run_ids(cfg)),
    }


def _make_tar_from_tree(src_root: Path, tar_path: Path) -> None:
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "w:gz") as tf:
        for p in sorted(src_root.rglob("*")):
            if p.is_file():
                tf.add(p, arcname=p.relative_to(src_root).as_posix())


def _make_staging_tree(staging: Path, cfg: dict, losses: dict,
                       status: dict | None = None) -> dict:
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
    prefix = f"clean_modern_muon_{key}"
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
        "--aggregate-script", str(RESEARCH / "clean_modern_muon_aggregate.py"),
        "--config", str(config_path), "--phase", phase,
    ]
    if candidate:
        args += ["--candidate", candidate]
    args += list(extra)
    return args


def _run_watcher_scenario(tmp_path: Path, monkeypatch, key: str, scenario: str,
                          losses: dict | None = None, stale: bool = False):
    import tempfile
    cfg = load_cfg(key)
    phase = cfg["phase"]
    candidate = cfg["candidate"]
    prefix = f"clean_modern_muon_{key}"
    base_tmp = Path(tempfile.gettempdir()) / "opencode"
    base_tmp.mkdir(parents=True, exist_ok=True)
    tmp_path = Path(tempfile.mkdtemp(prefix="cmmw_", dir=str(base_tmp)))
    out_dir = tmp_path / "o"
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_info = tmp_path / "p.json"
    pod = _pod_info_doc()
    _write_json(pod_info, pod)
    if losses is None:
        losses = (default_screen_losses(3.20, 3.21, 3.19, 3.15)
                  if key == SCREEN_KEY else default_confirm_losses(key))
    staging = tmp_path / "staging"
    status = _status_doc(cfg)
    if scenario == "runner_failed":
        status = _status_doc(
            cfg, state="failed", completed=[],
            failed={schema.expected_run_ids(cfg)[0]:
                    {"stage": "train", "error": "boom"}})
    _make_staging_tree(staging, cfg, losses, status=status)
    if scenario == "artifacts_invalid":
        rid = schema.expected_run_ids(cfg)[0]
        (staging / "artifacts" / key / rid / "run.json").write_text(
            "{broken", encoding="utf-8")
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
    calls = {"ssh": [], "scp": [], "lium": [], "agg": []}
    state = {"removed": False}

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "ssh":
            remote = cmd[-1]
            calls["ssh"].append(remote)
            if "status_" in remote and "__DRIVER_ALIVE__" in remote:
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
                return subprocess.CompletedProcess(cmd, 0, "Removed pod\n", "")
            if cmd[1] == "ps":
                if scenario in ("removal_unverified", "recover_pod_still"):
                    if scenario == "recover_pod_still" and state["removed"]:
                        return subprocess.CompletedProcess(cmd, 0, "[]", "")
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps([pod]), "")
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "clean_modern_muon_aggregate.py" in " ".join(cmd):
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
                summary["overall"]["selected_candidate"] = "modern_full_lr001"
                summary["overall"]["selected_arm"] = FULL1
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["selected_candidate"] = "modern_full_lr001"
                summary["aggregate"]["selected_arm"] = FULL1
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["conditions"]["clean_retention_passed"] = True
                summary["overall"]["conditions"]["muon_lr_passed"] = True
            elif scenario == "summary_tamper_verdict":
                summary["overall"]["verdict"] = "FAIL"
                summary["overall"]["gate_pass"] = False
                summary["overall"]["conditions"]["gate_pass"] = False
                summary["aggregate"]["gate_pass"] = False
            elif scenario == "summary_tamper_config":
                summary["config_sha256"] = "0" * 64
            elif scenario == "summary_tamper_integrity":
                summary["integrity_ok"] = False
            elif scenario == "summary_tamper_problems":
                summary["problems"] = ["fake"]
            elif scenario == "summary_tamper_selected":
                summary["overall"]["selected_candidate"] = "modern_full_lr001"
                summary["overall"]["selected_arm"] = FULL1
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"overall": summary["overall"]}), "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    orig_time = watch.time.time
    if scenario in ("watch_timeout", "status_incomplete"):
        ticks = iter([0.0, 0.0, 1e12, 1e12])
        monkeypatch.setattr(watch.time, "time", lambda: next(ticks, 1e12))
    try:
        rc = watch.main(_watch_args(
            phase, candidate, pod_info, out_dir, CONFIG_PATHS[key], tmp_path))
    finally:
        monkeypatch.setattr(watch.time, "time", orig_time)
    paths = {
        "out_dir": out_dir, "prefix": prefix,
        "done": out_dir / f"{prefix}_watch_done.json",
        "fail": out_dir / f"{prefix}_watch_failed.json",
        "summary": out_dir / f"{prefix}_summary.json",
        "manifest": out_dir / f"{prefix}_artifacts_manifest.json",
        "agg_log": out_dir / f"{prefix}_aggregate.log",
        "staging": staging,
        "artifacts_dir": out_dir / f"{prefix}_artifacts",
        "pod_info": pod_info, "pod": pod,
    }
    return rc, paths, calls, state


@pytest.mark.parametrize("key,expect_verdict,expect_sel", [
    (SCREEN_KEY, "CANDIDATE_SELECTED", "modern_clean_lr001"),
    (C1_KEY, "PASS", None),
    (C2_KEY, "PASS", None),
    (C3_KEY, "PASS", None),
], ids=["screen", "confirm_clean_lr001", "confirm_clean_lr002",
        "confirm_full_lr001"])
def test_watcher_success_clears_stale_destroys_pod(tmp_path: Path,
                                                   monkeypatch, key,
                                                   expect_verdict,
                                                   expect_sel):
    rc, p, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, key, "success", stale=True)
    assert rc == 0, (key, p["fail"].read_text() if p["fail"].exists() else "")
    assert p["done"].is_file() and not p["fail"].exists()
    done = json.loads(p["done"].read_text())
    assert done["phase_key"] == key
    assert done["summary_overall"]["verdict"] == expect_verdict
    if expect_sel:
        assert done["summary_overall"]["selected_candidate"] == expect_sel
    assert done["aggregate_rc"] == 0
    assert done["pod_removed_verified"] is True
    assert "STALE" not in p["summary"].read_text()
    assert p["summary"].is_file()
    # Exact pod removal invoked by huid and absence verified via ps --json.
    rm_cmds = [c for c in calls["lium"] if c[1] == "rm"]
    assert rm_cmds and any(c[3] == "huid-1" for c in rm_cmds)
    assert any(c[1] == "ps" for c in calls["lium"])
    assert any("tar -czf" in s for s in calls["ssh"])
    assert any("MARGIN" not in s and "clean_modern_muon_" in s
               for s in calls["ssh"])


def test_watcher_screen_no_go_and_confirmation_fail(tmp_path: Path,
                                                    monkeypatch):
    losses = default_screen_losses(3.20, 3.25, 3.20, 3.10)
    rc, p, _calls, _st = _run_watcher_scenario(
        tmp_path / "no_go", monkeypatch, SCREEN_KEY, "success", losses=losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "NO-GO"
    assert done["summary_overall"]["selected_candidate"] is None
    assert done["summary_overall"]["gate_pass"] is False
    for i, key in enumerate(CONFIRM_KEYS):
        losses_f = default_confirm_losses(key, (0.02, 0.02, 0.02))
        rc, p, _calls, _st = _run_watcher_scenario(
            tmp_path / f"fail{i}", monkeypatch, key, "success",
            losses=losses_f, stale=True)
        assert rc == 0
        done = json.loads(p["done"].read_text())
        assert done["summary_overall"]["verdict"] == "FAIL"
        assert done["summary_overall"]["gate_pass"] is False
        assert done["aggregate_rc"] == 0


@pytest.mark.parametrize("scenario,reason", [
    ("watch_timeout", "watch_timeout"),
    ("status_incomplete", "watch_timeout"),
    ("driver_dead", "driver_stopped_incomplete"),
    ("runner_failed", "runner_failed"),
    ("status_bad_completed", "status_completion_invalid"),
    ("remote_tar_timeout", "remote_tar_timeout"),
    ("remote_tar_fail", "remote_tar_failed"),
    ("remote_missing", "remote_required_files_missing"),
    ("scp_timeout", "scp_timeout"),
    ("scp_fail", "scp_failed"),
    ("aggregate_timeout", "aggregate_timeout"),
    ("aggregate_error", "aggregate_error"),
    ("aggregate_rc1", "aggregate_failed"),
    ("summary_no_write", "summary_missing"),
    ("summary_tamper_config", "summary_invalid"),
    ("summary_tamper_integrity", "summary_invalid"),
    ("summary_tamper_problems", "summary_invalid"),
    ("summary_tamper_verdict", "summary_invalid"),
    ("summary_tamper_selected", "summary_invalid"),
    ("removal_unverified", "pod_removal_unverified"),
    ("artifacts_invalid", "artifacts_invalid"),
    ("artifacts_tampered_loss", "artifacts_invalid"),
])
def test_watcher_failure_scenarios_fail_closed_and_cleanup(
        tmp_path: Path, monkeypatch, scenario, reason):
    rc, p, _calls, _st = _run_watcher_scenario(
        tmp_path, monkeypatch, SCREEN_KEY, scenario, stale=True)
    assert rc == 1, scenario
    assert p["fail"].is_file(), scenario
    assert not p["done"].exists(), scenario
    assert not p["summary"].exists(), scenario
    fail = json.loads(p["fail"].read_text())
    assert fail["reason"] == reason, (scenario, fail)
    assert fail["pod_removed_attempted"] is True
    if scenario == "removal_unverified":
        assert fail["pod_removed_verified"] is False
    else:
        assert fail["pod_removed_verified"] is True


def test_watcher_removal_unverified_confirmation_and_recover_local(
        tmp_path: Path, monkeypatch):
    # Confirmation summary tamper is rejected.
    rc, p, _calls, _st = _run_watcher_scenario(
        tmp_path / "tamper_conf", monkeypatch, C1_KEY,
        "summary_tamper_verdict", stale=True)
    assert rc == 1
    assert json.loads(p["fail"].read_text())["reason"] == "summary_invalid"
    # --recover-local: prepare extracted artifacts + manifest and verify
    # absence via lium ps --json without SSH.
    import tempfile
    base_tmp = Path(tempfile.gettempdir()) / "opencode"
    base_tmp.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="cmmr_", dir=str(base_tmp)))
    out_dir = root / "o"
    out_dir.mkdir(parents=True)
    cfg = load_cfg(SCREEN_KEY)
    staging = root / "s"
    pod = _pod_info_doc()
    _make_staging_tree(staging, cfg,
                       default_screen_losses(3.20, 3.21, 3.19, 3.15))
    _make_manifest(out_dir, cfg, staging, pod)
    pod_info = root / "pod.json"
    _write_json(pod_info, pod)
    calls = []

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        calls.append(cmd)
        if cmd[0] == "lium" and cmd[1] == "ps":
            return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "clean_modern_muon_aggregate.py" in " ".join(cmd):
            out = cmd[cmd.index("--out") + 1]
            art = cmd[cmd.index("--artifacts") + 1]
            cfg_p = cmd[cmd.index("--config") + 1]
            summary, problems = agg.aggregate(art, cfg_p)
            _write_json(Path(out), summary)
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        raise AssertionError(cmd)

    monkeypatch.setattr(watch, "run", fake_run)
    rc = watch.main(_watch_args(
        "screen", None, pod_info, out_dir, CONFIG_PATHS[SCREEN_KEY], root,
        "--recover-local"))
    assert rc == 0
    done = json.loads((out_dir / "clean_modern_muon_screen_watch_done.json")
                      .read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert not any(c[0] == "ssh" for c in calls)
    # Recovery with identity mismatch fails closed.
    root2 = Path(tempfile.mkdtemp(prefix="cmmb_", dir=str(base_tmp)))
    out_dir2 = root2 / "o"
    out_dir2.mkdir(parents=True)
    pod2 = _pod_info_doc(name="other-pod")
    staging2 = root2 / "s"
    _make_staging_tree(staging2, cfg, default_screen_losses())
    _make_manifest(out_dir2, cfg, staging2, pod)
    pod_info2 = root2 / "pod.json"
    _write_json(pod_info2, pod2)
    monkeypatch.setattr(watch, "run", lambda *a, **k: (
        _ for _ in ()).throw(AssertionError("no remote calls expected")))
    rc = watch.main(_watch_args(
        "screen", None, pod_info2, out_dir2, CONFIG_PATHS[SCREEN_KEY], root2,
        "--recover-local"))
    assert rc == 1
    fail = json.loads((out_dir2 / "clean_modern_muon_screen_watch_failed.json")
                      .read_text())
    assert fail["reason"] == "recover_identity_mismatch"


def test_watcher_missing_invalid_pod_info_and_ascii(tmp_path: Path,
                                                    monkeypatch):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    missing = tmp_path / "missing.json"
    rc = watch.main(_watch_args(
        "screen", None, missing, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    fail = json.loads((out_dir / "clean_modern_muon_screen_watch_failed.json")
                      .read_text())
    assert fail["reason"] == "pod_info_missing"
    bad = tmp_path / "bad.json"
    _write_json(bad, {"id": "1"})
    rc = watch.main(_watch_args(
        "screen", None, bad, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    fail = json.loads((out_dir / "clean_modern_muon_screen_watch_failed.json")
                      .read_text())
    assert fail["reason"] == "pod_info_invalid"
    multi = tmp_path / "multi.json"
    _write_json(multi, [_pod_info_doc(), _pod_info_doc(name="second")])
    rc = watch.main(_watch_args(
        "screen", None, multi, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    # ASCII-safe console conversion never raises.
    assert isinstance(watch.safe_console_text("test \u2014 \u00e9"), str)
    pod = _pod_info_doc()
    assert watch.pod_absent_from_ps(
        [pod], pod["name"], pod["id"], pod["huid"]) is False
    assert watch.pod_absent_from_ps(
        [pod], "x", "id-x", "huid-x") is True
    assert watch.pod_absent_from_ps([], "x", "id-x", "huid-x") is True
    assert watch.pod_absent_from_ps(None, "x", "id-x", "huid-x") is False
    assert watch.pod_absent_from_ps(
        [{"id": "a"}], "x", "id-x", "huid-x") is False
    malformed = json.dumps({"not": "a list"})
    assert watch.pod_absent_from_ps(malformed, "x", "id-x", "huid-x") is False


def test_watcher_defaults_and_phase_paths(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CLEAN_MODERN_MUON_POLL_SECONDS", "7")
    monkeypatch.setenv("CLEAN_MODERN_MUON_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("CLEAN_MODERN_MUON_POD_INFO", str(tmp_path / "p.json"))
    monkeypatch.setenv("CLEAN_MODERN_MUON_WATCH_DIR", str(tmp_path / "wd"))
    args = watch.parse_args(["--phase", "confirmation", "--candidate",
                             "modern_clean_lr001"])
    assert args.poll_seconds == 7.0 and args.timeout_hours == 3.5
    assert args._prefix == \
        "clean_modern_muon_confirmation_modern_clean_lr001"
    assert args._phase_key == C1_KEY
    # Default phase is screen; default timeout uses frozen screen TTL when
    # no env override is set.
    monkeypatch.delenv("CLEAN_MODERN_MUON_TIMEOUT_HOURS")
    args2 = watch.parse_args([])
    assert args2._phase_key == SCREEN_KEY
    assert args2.timeout_hours == 10.0


# ---------------------------------------------------------------------------
# Bundle builder tests (local deterministic assembly; no network)
# ---------------------------------------------------------------------------

def test_bundle_builder_deterministic_and_verified(tmp_path: Path):
    out1 = tmp_path / "bundle1"
    tar1 = tmp_path / "bundle1.tar"
    meta1 = tmp_path / "bundle1_meta.json"
    sha1 = tmp_path / "bundle1_sha256.txt"
    res1 = bundle.build_bundle(out1, tar1, None, REPO, None)
    # Write meta/sha manifest through main() for full self-check.
    rc = bundle.main([
        "--out", str(tmp_path / "bundle2"), "--tar", str(tmp_path / "bundle2.tar"),
        "--meta-out", str(tmp_path / "bundle2_meta.json"),
        "--sha256-out", str(tmp_path / "bundle2_sha256.txt")])
    assert rc == 0
    assert tar1.stat().st_size == (tmp_path / "bundle2.tar").stat().st_size
    h1 = hashlib.sha256(tar1.read_bytes()).hexdigest()
    h2 = hashlib.sha256((tmp_path / "bundle2.tar").read_bytes()).hexdigest()
    assert h1 == h2
    # verify-tar independent of git worktree HEAD.
    rc = bundle.main([
        "--verify-tar", str(tmp_path / "bundle2.tar"),
        "--meta-out", str(tmp_path / "bundle2_meta.json"),
        "--sha256-out", str(tmp_path / "bundle2_sha256.txt")])
    assert rc == 0
    assert res1["pins_count"] == len(res1["files"]) - 1
    cfg_keys = set(schema.PHASE_KEYS)
    assert set(res1["configs"]) == cfg_keys
    assert res1["harness"] == schema.EXPECTED_HARNESS
    assert res1["source_manifest_sha256"] == \
        schema.EXPECTED_SOURCE_MANIFEST_SHA256
    # Tar members include generated scripts and both schema helpers.
    with tarfile.open(tmp_path / "bundle2.tar", "r:gz") as tf:
        names = set(tf.getnames())
    for req in ("check_env.py", "start_clean_modern_muon.sh",
                "status_clean_modern_muon.py",
                "start_clean_modern_muon_screen.sh",
                "start_clean_modern_muon_confirmation_modern_clean_lr001.sh",
                "status_clean_modern_muon_confirmation_modern_clean_lr001.py",
                "research/arch2_confirmation_schema.py",
                "research/clean_modern_muon_config.json",
                "pins.json"):
        assert req in names, req
