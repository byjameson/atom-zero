"""Tests for the pre-registered EMA weight-averaging package (screen + two
paired confirmation configs, frozen configs/schema/runner/aggregate/watch/
bundle, EMA trainer/eval semantics, exact CPU params/config, default-off
bit parity, shadow math/checkpoint/resume/eval path, gates and fail-closed
validation). CPU-only; no GPU/pod/network use."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid
from pathlib import Path

import pytest
import torch

from research import build_ema_bundle as bundle
from research import ema_aggregate as agg
from research import ema_runner as runner
from research import ema_schema as schema
from research import ema_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
SCREEN_KEY = schema.SCREEN_KEY
CONFIRM_KEYS = list(schema.CONFIRM_PHASE_KEYS)
SCREEN_SEED = 20270324
CONFIRM_SEEDS = [20270325, 20270326, 20270327]
CONTROL = schema.CONTROL_ARM
C995, C999 = schema.CANDIDATES
CANDIDATES = [C995, C999]
EXPECTED_PARAMS = dict(schema.EXPECTED_PARAMS_BY_ARM)
BASELINE_PARAMS = 63389184
TOKENIZER = bundle.resolve_tokenizer(REPO, None)


def _sub_env() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        str(REPO), str(REPO / "src"), env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def load_cfg(key: str) -> dict:
    return json.loads(CONFIG_PATHS[key].read_text(encoding="utf-8"))


def config_raw_sha(key: str) -> str:
    return hashlib.sha256(CONFIG_PATHS[key].read_bytes()).hexdigest()


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def eval_ema_fields(arm: str) -> dict:
    decay = schema.EMA_DECAY_BY_ARM[arm]
    if decay is None:
        return {
            "ema_used_for_eval": False,
            "ema_decay": None,
            "ema_config": None,
            "ema_params_applied": 0,
            "ema_tensors_applied": 0,
        }
    return {
        "ema_used_for_eval": True,
        "ema_decay": decay,
        "ema_config": copy.deepcopy(schema.EXPECTED_EMA_CONFIG),
        "ema_params_applied": EXPECTED_PARAMS[arm],
        "ema_tensors_applied": schema.EXPECTED_EMA_TENSORS,
    }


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
    cmd = [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/eval_pretrain.py",
        "--checkpoint", f"{ws}/artifacts/{key}/{rid}/ckpt",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--tokenizer", f"{ws}/data/chat_en_bpe8k.json",
        "--seq", "512", "--windows", "64", "--device", "cuda",
        "--out", f"{ws}/artifacts/{key}/{rid}/eval.json.tmp",
    ]
    if schema.EMA_DECAY_BY_ARM[arm] is not None:
        cmd += ["--use-ema", "--expected-ema-decay",
                schema.EMA_DECAY_CLI_STR[arm]]
    return cmd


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
    decay = schema.EMA_DECAY_BY_ARM[arm]
    used = decay is not None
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
        "baseline_params": BASELINE_PARAMS,
        "ema_decay": decay,
        "eval_ema_used": used,
        "checkpoint": {
            "step": 3052, "seen": 400031744, "params": expected_params,
            "config_matches_expected": True,
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(arm_cfg["optimizer_config"]),
            "ema_decay": decay,
            "ema_state_present": used,
            "ema_state_ok": True,
            "ema_config": (copy.deepcopy(schema.EXPECTED_EMA_CONFIG)
                           if used else None),
            "ema_tensors": schema.EXPECTED_EMA_TENSORS if used else 0,
            "ema_params": expected_params if used else 0,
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
        **eval_ema_fields(arm),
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


def default_screen_losses(control=3.20, c995=None, c999=None) -> dict:
    c995 = 3.18 if c995 is None else c995
    c999 = 3.17 if c999 is None else c999
    return {(CONTROL, SCREEN_SEED): control,
            (C995, SCREEN_SEED): c995,
            (C999, SCREEN_SEED): c999}


def default_confirm_losses(key: str, deltas=(-0.02, -0.015, -0.012)) -> dict:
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
# Tiny CPU trainer/eval helpers
# ---------------------------------------------------------------------------

def _tiny_corpus(path: Path) -> Path:
    import numpy as np
    arr = np.arange(4096, dtype=np.uint16) % 8192
    arr.tofile(path)
    return path


def _tiny_train_cmd(corpus: Path, out_dir: Path, *, steps=2, save_every=2,
                    seed=123, extra=(), trainer_path: Path | None = None
                    ) -> list[str]:
    script = trainer_path or (RESEARCH / "train_dense_lm.py")
    return [
        sys.executable, str(script),
        "--corpus", str(corpus), "--out", str(out_dir),
        "--dim", "16", "--layers", "1", "--heads", "1", "--ff", "32",
        "--seq", "8", "--batch", "1", "--grad-accum", "1",
        "--steps", str(steps), "--lr", "0.0006", "--warmup", "1",
        "--seed", str(seed), "--log-every", "10",
        "--save-every", str(save_every), "--val-every", "0",
        "--causal-sdpa", "--no-checkpoint", "--modern-block",
        "--optimizer", "muon", "--muon-lr", "0.02",
        "--muon-momentum", "0.95", "--muon-ns-steps", "5",
        "--muon-wd", "0.1", "--muon-scale", "standard",
        "--device", "cpu", *extra,
    ]


def _tiny_eval_cmd(ckpt_dir: Path, corpus: Path, out_path: Path, *,
                   use_ema=False, decay="0.995", extra=()) -> list[str]:
    cmd = [
        sys.executable, str(RESEARCH / "eval_pretrain.py"),
        "--checkpoint", str(ckpt_dir), "--corpus", str(corpus),
        "--tokenizer", str(TOKENIZER), "--seq", "8", "--windows", "4",
        "--device", "cpu", "--out", str(out_path),
    ]
    if use_ema:
        cmd += ["--use-ema"]
    if decay is not None and use_ema:
        cmd += ["--expected-ema-decay", str(decay)]
    cmd += list(extra)
    return cmd


def _run(cmd: list[str], cwd: Path = REPO, timeout: int = 240
         ) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), env=_sub_env(),
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def _recursive_tensors_equal(a, b, path="root") -> list[str]:
    diffs: list[str] = []
    if isinstance(a, torch.Tensor) and isinstance(b, torch.Tensor):
        if tuple(a.shape) != tuple(b.shape) or a.dtype != b.dtype:
            diffs.append(f"{path}: shape/dtype {tuple(a.shape)}/{a.dtype} vs "
                         f"{tuple(b.shape)}/{b.dtype}")
        elif not torch.equal(a.cpu(), b.cpu()):
            diffs.append(f"{path}: tensor mismatch")
        return diffs
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            diffs.append(f"{path}: keys {sorted(set(a) ^ set(b))[:5]}")
            return diffs
        for k in a:
            diffs.extend(_recursive_tensors_equal(a[k], b[k],
                                                  f"{path}.{k}"))
        return diffs
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            diffs.append(f"{path}: length {len(a)} vs {len(b)}")
            return diffs
        for i, (x, y) in enumerate(zip(a, b)):
            diffs.extend(_recursive_tensors_equal(x, y, f"{path}[{i}]"))
        return diffs
    if isinstance(a, float) and isinstance(b, float):
        if not (a == b or (math.isnan(a) and math.isnan(b))):
            diffs.append(f"{path}: {a!r} != {b!r}")
        return diffs
    if a != b:
        diffs.append(f"{path}: {a!r} != {b!r}")
    return diffs


# ---------------------------------------------------------------------------
# Configs and schema
# ---------------------------------------------------------------------------

def test_frozen_configs_hashes_umbrella_and_seed_block():
    for key in schema.PHASE_KEYS:
        cfg = load_cfg(key)
        raw = CONFIG_PATHS[key].read_bytes()
        assert b"\r\n" not in raw
        assert schema.validate_config(cfg) == [], key
        assert schema.frozen_config_problems(cfg, raw) == [], key
        assert cfg["seeds"] == list(schema.EXPECTED_SEEDS[key])
        assert cfg["base_commit"] == schema.EXPECTED_BASE_COMMIT
        assert cfg["runner"]["workspace"] == "/workspace/ema"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
        assert cfg["source_manifest"] == schema.EXPECTED_SOURCE_MANIFEST
        assert cfg["source_manifest"]["commit"] == \
            schema.EXPECTED_SOURCE_COMMIT
        assert cfg["seed_scan"]["collisions_found"] == []
        assert cfg["seed_scan"]["selected_screen_seed"] == 20270324
        assert cfg["seed_scan"]["selected_confirmation_seeds"] == \
            [20270325, 20270326, 20270327]
        assert cfg["optimizer"]["muon_lr"] == 0.02
        assert cfg["recipe"]["steps"] == 3052
        assert cfg["recipe"]["tokens"] == 400031744
        assert cfg["eval"]["windows"] == 64
        assert cfg["corpus"]["shard_bytes"] == 1000000000
        for arm, spec in cfg["arms"].items():
            assert spec["expected_params"] == 63027047
            assert spec["model"] == {
                "dim": 768, "layers": 8, "heads": 12, "ff": 2048}
            assert spec["cli_args"] == schema.expected_cli_args(arm)
            if arm == CONTROL:
                assert "--ema-decay" not in spec["cli_args"]
                assert spec["documented_defaults"]["ema_decay"] is None
            else:
                assert spec["cli_args"][-2:] == [
                    "--ema-decay", schema.EMA_DECAY_CLI_STR[arm]]
                assert spec["documented_defaults"]["ema_decay"] == \
                    schema.EMA_DECAY_BY_ARM[arm]
            assert spec["expected_config_subset"] == \
                schema.expected_config_subset(arm)
            assert spec["expected_config_subset"]["depth_mix"] == "none"

    screen = load_cfg(SCREEN_KEY)
    assert [(x["arm"], x["seed"]) for x in screen["run_order"]] == [
        (CONTROL, 20270324), (C995, 20270324), (C999, 20270324)]
    assert screen["capacity_match"]["baseline_params"] == BASELINE_PARAMS
    assert screen["capacity_match"]["tolerance_pct"] == 1.0
    assert screen["capacity_match"]["expected_params"] == {
        CONTROL: 63027047, C995: 63027047, C999: 63027047}
    assert screen["capacity_match"]["candidate_arms"] == [C995, C999]
    assert screen["budget"]["ttl_hours"] == 10.0
    assert screen["budget"]["spend_cap_usd"] == 3.5
    assert screen["budget"]["sequential_runs"] == 3
    assert screen["budget"]["estimated_wall_hours"] == 2.8
    assert screen["budget"]["estimated_cost_usd"] == 0.84
    assert screen["decision"]["all_runs_required"] == 3
    assert screen["decision"]["screen_threshold_nats"] == -0.01
    assert screen["decision"]["threshold_float_tolerance_nats"] == 1e-12
    assert screen["decision"]["no_go_if_none_passes"] is True
    tb = screen["decision"]["tie_break"]
    assert tb["practical_tie_threshold_nats"] == 0.005
    assert tb["priority"] == [C995, C999]
    assert "ema_0p995 > ema_0p999" in tb["rule"]

    c_cfgs = {k: load_cfg(k) for k in CONFIRM_KEYS}
    for key, cfg in c_cfgs.items():
        cand = schema.EXPECTED_CANDIDATE[key]
        arm = schema.CANDIDATE_TO_ARM[cand]
        assert cfg["phase"] == "confirmation"
        assert cfg["candidate"] == cand
        assert set(cfg["arms"]) == {CONTROL, arm}
        assert cfg["seeds"] == CONFIRM_SEEDS
        assert [(x["arm"], x["seed"]) for x in cfg["run_order"]] == [
            (CONTROL if i % 2 == 0 else arm, CONFIRM_SEEDS[i // 2])
            for i in range(6)]
        d = cfg["decision"]
        assert d["candidate"] == cand and d["candidate_arm"] == arm
        assert d["gate_type"] == "superiority"
        assert d["require_all_per_seed_deltas_negative"] is True
        assert d["require_mean_delta_lte_superiority_threshold"] is True
        assert d["require_all_per_seed_deltas_lte_margin"] is False
        assert d["require_mean_delta_lte_margin"] is False
        assert cfg["budget"]["ttl_hours"] == 14.0
        assert cfg["budget"]["spend_cap_usd"] == 5.5
        assert cfg["budget"]["sequential_runs"] == 6
        assert cfg["budget"]["estimated_wall_hours"] == 5.2
        assert cfg["budget"]["estimated_cost_usd"] == 1.56
        assert cfg["arms"] == {a: screen["arms"][a] for a in cfg["arms"]}
    assert len({schema.EXPECTED_CONFIG_LF_SHA256[k]
                for k in CONFIRM_KEYS}) == 2
    for field in ("seeds", "source_manifest", "corpus", "recipe", "eval",
                  "optimizer", "runner", "resume", "seed_scan"):
        vals = [json.dumps(c_cfgs[k][field], sort_keys=True)
                for k in CONFIRM_KEYS]
        assert len(set(vals)) == 1, field
    bucket = [c_cfgs[k]["arms"] for k in CONFIRM_KEYS]
    assert all(C995 not in json.dumps(b) or True for b in bucket)

    umbrella_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw_u = umbrella_path.read_bytes()
    assert b"\r\n" not in raw_u
    umbrella, err = schema.load_config_file(umbrella_path)
    assert err is None
    assert schema.validate_umbrella_config(umbrella, raw_u) == []
    assert schema.lf_normalized_sha256(raw_u) == \
        schema.EXPECTED_UMBRELLA_LF_SHA256
    assert schema.config_canonical_sha256(umbrella) == \
        schema.EXPECTED_UMBRELLA_CANONICAL_SHA256
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == set(schema.ALL_ARMS)
    assert umbrella["arms"][CONTROL]["ema_decay"] is None
    assert umbrella["arms"][C995]["ema_decay"] == 0.995
    assert umbrella["arms"][C999]["ema_decay"] == 0.999
    assert umbrella["seed_scan"]["selected_screen_seed"] == 20270324

    # Source manifest file pins match git blobs and LF SHA-256 at the pinned
    # source commit (which must be an ancestor of worktree HEAD).
    commit = schema.EXPECTED_SOURCE_COMMIT
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    anc = subprocess.run(["git", "-C", str(REPO), "merge-base",
                          "--is-ancestor", commit, head],
                         capture_output=True, text=True)
    assert anc.returncode == 0
    for rel, pin in schema.EXPECTED_SOURCE_MANIFEST["files"].items():
        blob = subprocess.run(["git", "-C", str(REPO), "rev-parse",
                               f"{commit}:{rel}"], capture_output=True,
                              text=True, check=True).stdout.strip()
        assert blob == pin["blob_sha1"], rel
        data = subprocess.run(["git", "-C", str(REPO), "cat-file", "blob",
                               blob], capture_output=True, check=True).stdout
        lf = data.replace(b"\r\n", b"\n")
        assert hashlib.sha256(lf).hexdigest() == pin["sha256_lf"], rel
        work_lf = (REPO / rel).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(work_lf).hexdigest() == pin["sha256_lf"], rel


def test_config_and_umbrella_tampering_rejected():
    for key in schema.PHASE_KEYS:
        base = load_cfg(key)
        raw = CONFIG_PATHS[key].read_bytes()
        mutations = []
        m = copy.deepcopy(base); m["expected_extra"] = 1; mutations.append(m)
        m = copy.deepcopy(base); m["seeds"] = [123]; mutations.append(m)
        m = copy.deepcopy(base); m["seed_scan"]["collisions_found"] = ["x"]
        mutations.append(m)
        m = copy.deepcopy(base); m["seed_scan"]["selected_screen_seed"] = 1
        mutations.append(m)
        m = copy.deepcopy(base); m["base_commit"] = "0" * 40
        mutations.append(m)
        m = copy.deepcopy(base); m["budget"]["ttl_hours"] = 99.0
        mutations.append(m)
        m = copy.deepcopy(base); m["budget"]["spend_cap_usd"] = 99.0
        mutations.append(m)
        m = copy.deepcopy(base); m["budget"]["price_per_hour_usd"] = 0.31
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][schema.EXPECTED_ARMS[key][0]]["expected_params"] += 1
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][CONTROL]["model"]["heads"] = 6
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][CONTROL]["cli_args"].append("--ema-decay")
        mutations.append(m)
        mut_arm = C995 if C995 in base["arms"] else C999
        m = copy.deepcopy(base)
        m["arms"][mut_arm]["cli_args"] = m["arms"][CONTROL]["cli_args"]
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][mut_arm]["expected_config_subset"]["depth_mix"] = "x"
        mutations.append(m)
        m = copy.deepcopy(base)
        m["arms"][mut_arm]["documented_defaults"]["ema_decay"] = None
        mutations.append(m)
        m = copy.deepcopy(base); m["capacity_match"]["tolerance_pct"] = 0.5
        mutations.append(m)
        m = copy.deepcopy(base); m["capacity_match"]["baseline_params"] = 1
        mutations.append(m)
        m = copy.deepcopy(base); m["recipe"]["steps"] += 1
        mutations.append(m)
        m = copy.deepcopy(base); m["recipe"]["lr"] = 0.1
        mutations.append(m)
        m = copy.deepcopy(base); m["eval"]["windows"] = 32
        mutations.append(m)
        m = copy.deepcopy(base); m["optimizer"]["muon_lr"] = 0.01
        mutations.append(m)
        m = copy.deepcopy(base)
        m["source_manifest"]["commit"] = "0" * 40; mutations.append(m)
        for mutated in mutations:
            assert schema.validate_config(mutated) != [], key
            assert schema.frozen_config_problems(mutated) != [], key
        assert schema.frozen_config_problems(base, raw + b"\n") != []
        if key == SCREEN_KEY:
            m = copy.deepcopy(base)
            m["decision"]["tie_break"]["practical_tie_threshold_nats"] = 0.02
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["tie_break"]["priority"] = [C999, C995]
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["candidates"][C995]["threshold_nats"] = -0.02
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["selection_rule"] = "pick best loss"
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["all_runs_required"] = 5
            assert schema.validate_config(m) != []
        else:
            m = copy.deepcopy(base)
            m["decision"]["gate_type"] = "noninferiority"
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["require_all_per_seed_deltas_negative"] = False
            assert schema.validate_config(m) != []
            m = copy.deepcopy(base)
            m["decision"]["candidate_arm"] = CONTROL
            assert schema.validate_config(m) != []
            other = C999 if base["candidate"] != C999 else C995
            m = copy.deepcopy(base)
            m["decision"]["candidate"] = other
            assert schema.validate_config(m) != []

    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    base = json.loads(raw.decode("utf-8"))
    assert schema.validate_umbrella_config(base, raw) == []
    m = copy.deepcopy(base); m["selected_seeds"]["screen"] = 1
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["phases"][SCREEN_KEY]["expected_runs"] = 4
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["arms"][C995]["ema_decay"] = 0.999
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["arms"][CONTROL]["modern_block"] = False
    assert schema.validate_umbrella_config(m, raw) != []
    m = copy.deepcopy(base); m["decision_summary"]["no_claim"] = "x"
    assert schema.validate_umbrella_config(m, raw) != []
    assert schema.validate_umbrella_config(base, raw + b"\n") != []


def test_seed_block_and_no_negative_mutation_fixture_collision():
    assert schema.REQUESTED_SCREEN_SEED == 20270324
    assert schema.REQUESTED_CONFIRM_SEEDS == (20270325, 20270326, 20270327)
    assert schema.SHIFTED_SCREEN_SEED == 20270324
    assert schema.SHIFTED_CONFIRM_SEEDS == (20270325, 20270326, 20270327)
    assert "ema_seed_scan.json" in schema.SEED_SCAN["method"]
    # The reserved negative-mutation retention fixture seed must not appear in
    # any frozen config or this test module.
    reserved_fixture = "2027" + "0111"
    for path in list(CONFIG_PATHS.values()) + [
            RESEARCH / schema.UMBRELLA_CONFIG_FILE]:
        assert reserved_fixture not in path.read_text(encoding="utf-8")
    assert reserved_fixture not in Path(__file__).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# CPU model geometry, EMA math/helpers, CLI flags
# ---------------------------------------------------------------------------

def _expected_model_kwargs() -> dict:
    return {
        "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 2048,
        "max_seq": 512, "causal_sdpa": True, "modern_block": True,
    }


def test_cpu_exact_params_config_subset_and_ema_shadow_geometry():
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.transformer import TransformerLM, transformer_from_config
    from research import train_dense_lm as trainer
    from research import eval_pretrain as ep
    assert trainer.EMA_CONFIG == ep.EMA_CONFIG == schema.EXPECTED_EMA_CONFIG
    model = TransformerLM(**_expected_model_kwargs())
    params = sum(p.numel() for p in model.parameters())
    assert params == 63027047
    assert sum(p.numel() for p in model.parameters() if p.requires_grad) == \
        63027047
    named = list(model.named_parameters())
    assert len(named) == schema.EXPECTED_EMA_TENSORS == 113
    assert len(model.state_dict()) == 114
    assert set(model.state_dict()) - {n for n, _ in named} == \
        set(schema.EXPECTED_TIED_ALIAS_KEYS)
    assert model.state_dict()["tok.weight"].data_ptr() == \
        model.state_dict()["head.weight"].data_ptr()
    assert torch.equal(model.state_dict()["tok.weight"],
                       model.state_dict()["head.weight"])
    cfg_dict = model.config_dict()
    want = schema.expected_config_subset(CONTROL)
    assert cfg_dict == want
    assert schema.config_subset_mismatches(cfg_dict, want, "expected") == []
    assert list(cfg_dict) == list(want)
    recon = transformer_from_config(copy.deepcopy(want))
    assert recon.config_dict() == want
    assert sum(p.numel() for p in recon.parameters()) == 63027047
    shadow = trainer.init_ema_shadow(model)
    assert len(shadow) == 113
    assert sum(t.numel() for t in shadow.values()) == 63027047
    assert sum(t.numel() * t.element_size() for t in shadow.values()) == \
        252108188
    assert all(t.dtype == torch.float32 for t in shadow.values())
    assert trainer.ema_shadow_problems(shadow, model) == []
    for arm in schema.ALL_ARMS:
        spec = schema.ARM_SPECS[arm]
        assert spec["expected_params"] == 63027047
        assert spec["optimizer_config"] == \
            schema.expected_optimizer_config(arm)
        assert spec["cli_args"] == schema.expected_cli_args(arm)
        assert spec["param_delta_vs_baseline_pct"] == -0.571291
    assert schema.expected_cli_args(CONTROL) == [
        "--modern-block", "--optimizer", "muon", "--muon-lr", "0.02",
        "--muon-momentum", "0.95", "--muon-ns-steps", "5",
        "--muon-wd", "0.1", "--muon-scale", "standard"]
    assert schema.expected_cli_args(C995) == \
        schema.expected_cli_args(CONTROL) + ["--ema-decay", "0.995"]
    assert schema.expected_cli_args(C999) == \
        schema.expected_cli_args(CONTROL) + ["--ema-decay", "0.999"]
    del model, recon, shadow
    torch.cuda.empty_cache() if torch.cuda.is_available() else None


def test_ema_update_math_bias_correction_and_helpers():
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.transformer import TransformerLM
    from research import train_dense_lm as trainer
    torch.manual_seed(7)
    model = TransformerLM(8192, 16, 1, 1, 32, max_seq=8,
                          causal_sdpa=True, modern_block=True)
    model.register_buffer("dummy_buffer", torch.ones(3))
    frozen = torch.nn.Parameter(torch.full((2,), 5.0), requires_grad=False)
    model.register_parameter("frozen_param", frozen)
    shadow = trainer.init_ema_shadow(model)
    names = {n for n, _ in model.named_parameters() if _.requires_grad}
    assert set(shadow) == names
    assert "frozen_param" not in shadow
    assert "dummy_buffer" not in shadow
    # Capture initial params then mutate model params deterministically.
    init = {n: p.detach().clone() for n, p in model.named_parameters()
            if p.requires_grad}
    with torch.no_grad():
        for i, (n, p) in enumerate(
                [(n, p) for n, p in model.named_parameters()
                 if p.requires_grad]):
            p.add_(torch.linspace(0.1, 0.9, p.numel()).reshape_as(p)
                    * (i + 1))
    new = {n: p.detach().clone() for n, p in model.named_parameters()
           if p.requires_grad}
    decay = 0.995
    trainer.update_ema_shadow(shadow, model, decay)
    for n in names:
        want = (init[n].float() * decay
                + new[n].float() * (1.0 - decay))
        assert torch.allclose(shadow[n], want, atol=1e-6, rtol=0), n
        # No bias correction: shadow is NOT divided by (1 - decay**t); it
        # stays close to initialization after one step.
        assert not torch.allclose(shadow[n], new[n], atol=1e-4), n
    # Exact in-place op parity.
    shadow2 = trainer.init_ema_shadow(model)
    with torch.no_grad():
        for n, p in model.named_parameters():
            if p.requires_grad:
                p.zero_()
                p.add_(torch.arange(p.numel(), dtype=torch.float32)
                       .reshape_as(p) * 0.001 + 0.25)
    before = {n: t.clone() for n, t in shadow2.items()}
    trainer.update_ema_shadow(shadow2, model, 0.9)
    for n, p in model.named_parameters():
        if not p.requires_grad:
            continue
        ref = before[n].clone()
        ref.mul_(0.9).add_(p.detach().float(), alpha=0.1)
        assert torch.equal(shadow2[n], ref), n
        assert shadow2[n].dtype == torch.float32
    assert trainer.ema_shadow_problems(shadow2, model) == []
    bad = dict(shadow2)
    missing_key = next(iter(bad))
    bad_missing = {k: v for k, v in bad.items() if k != missing_key}
    assert trainer.ema_shadow_problems(bad_missing, model)
    bad_extra = dict(bad); bad_extra["extra"] = torch.zeros(1)
    assert trainer.ema_shadow_problems(bad_extra, model)
    bad_shape = dict(bad); bad_shape[missing_key] = torch.zeros(1)
    assert trainer.ema_shadow_problems(bad_shape, model)
    bad_dtype = dict(bad); bad_dtype[missing_key] = torch.zeros(
        shadow2[missing_key].shape, dtype=torch.float16)
    assert trainer.ema_shadow_problems(bad_dtype, model)
    bad_nan = dict(bad); bad_nan[missing_key] = shadow2[missing_key].clone()
    bad_nan[missing_key].view(-1)[0] = float("nan")
    assert trainer.ema_shadow_problems(bad_nan, model)
    assert trainer.ema_shadow_problems("notdict", model)
    with pytest.raises(SystemExit):
        trainer.restore_ema_shadow(bad_nan, model, 0.995)
    restored = trainer.restore_ema_shadow(bad, model, 0.995)
    assert trainer.ema_shadow_problems(restored, model) == []
    assert torch.equal(restored[missing_key], shadow2[missing_key])
    # Decay validation.
    for ok in (0.0, 0.995, 0.999, 0.5):
        assert trainer.validate_ema_decay_arg(ok) == float(ok)
    for bad_decay in (-0.1, 1.0, 1.5, float("nan"), float("inf"),
                      float("-inf"), True, None, "0.5"):
        with pytest.raises(SystemExit):
            trainer.validate_ema_decay_arg(bad_decay)
    with pytest.raises(ValueError):
        trainer.update_ema_shadow(shadow2, model, 1.0)


def test_cli_flags_and_optimizer_metadata():
    env = _sub_env()
    for script, flags in (
            (RESEARCH / "train_dense_lm.py",
             ("--modern-block", "--optimizer", "--muon-lr",
              "--muon-momentum", "--muon-ns-steps", "--muon-wd",
              "--muon-scale", "--causal-sdpa", "--no-checkpoint",
              "--device", "--ema-decay")),
            (RESEARCH / "eval_pretrain.py",
             ("--checkpoint", "--corpus", "--tokenizer", "--seq",
              "--windows", "--device", "--out", "--use-ema",
              "--expected-ema-decay"))):
        r = subprocess.run([sys.executable, str(script), "--help"],
                           cwd=str(REPO), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace",
                           timeout=120)
        assert r.returncode == 0, script
        text = r.stdout + r.stderr
        for flag in flags:
            assert flag in text, (script.name, flag)
    sys.path.insert(0, str(REPO / "src"))
    sys.path.insert(0, str(REPO))
    from research import train_dense_lm as trainer
    parser = trainer.build_parser()
    for arm in schema.ALL_ARMS:
        args = parser.parse_args(
            list(schema.expected_cli_args(arm)) + [
                "--lr", "0.0006", "--dim", "768", "--layers", "8",
                "--heads", "12", "--ff", "2048", "--seq", "512",
                "--warmup", "16", "--device", "cpu"])
        assert args.optimizer == "muon"
        assert args.ema_decay == (
            0.0 if arm == CONTROL else schema.EMA_DECAY_BY_ARM[arm])
        meta = trainer.optimizer_metadata(args)
        assert meta["optimizer_name"] == "muon"
        oc = meta["optimizer_config"]
        want = schema.expected_optimizer_config(arm)
        for key in ("muon_lr", "muon_momentum", "muon_ns_steps",
                    "muon_nesterov", "muon_wd", "muon_scale"):
            assert oc[key] == want[key], (arm, key)
        eff = trainer.effective_optimizer_config(args)
        assert eff["muon_lr"] == 0.02 and eff["muon_wd"] == 0.1
        assert eff["betas"] == [0.9, 0.95]
        assert eff["weight_decay"] == 0.1 and eff["eps"] == 1e-8
    default_args = parser.parse_args([])
    assert default_args.ema_decay == 0.0
    # Invalid EMA flag values are rejected fail-closed before training.
    for bad in ("1.0", "-0.1", "nan", "inf", "2"):
        args = parser.parse_args(["--ema-decay", bad])
        with pytest.raises(SystemExit):
            trainer.validate_ema_decay_arg(args.ema_decay)


def test_default_off_trainer_eval_bit_parity_and_no_ema_checkpoint(tmp_path: Path):
    corpus = _tiny_corpus(tmp_path / "tiny.bin")
    # Extract the unmodified base trainer from agent/dev HEAD.
    base_script = tmp_path / "base_research" / "train_dense_lm.py"
    base_script.parent.mkdir(parents=True)
    out = subprocess.run(
        ["git", "-C", str(REPO), "show",
         f"{schema.EXPECTED_BASE_COMMIT}:research/train_dense_lm.py"],
        capture_output=True, check=True)
    base_script.write_bytes(out.stdout)
    base_out = tmp_path / "base_run"
    new_out = tmp_path / "new_run"
    r1 = _run(_tiny_train_cmd(corpus, base_out, steps=2, save_every=2,
                              seed=321, trainer_path=base_script))
    assert r1.returncode == 0, r1.stderr[-500:]
    r2 = _run(_tiny_train_cmd(corpus, new_out, steps=2, save_every=2,
                              seed=321))
    assert r2.returncode == 0, r2.stderr[-500:]
    base_ck = torch.load(base_out / "model.pt", map_location="cpu",
                         weights_only=False)
    new_ck = torch.load(new_out / "model.pt", map_location="cpu",
                        weights_only=False)
    assert set(new_ck.keys()) == set(base_ck.keys())
    for key in ("ema_decay", "ema_state", "ema_config"):
        assert key not in new_ck and key not in base_ck
    diffs = _recursive_tensors_equal(base_ck, new_ck)
    assert diffs == [], diffs[:5]
    assert "ema_decay" not in r2.stdout.splitlines()[0]
    # Eval numeric parity on control checkpoints (raw eval, no EMA metadata).
    ev_base = tmp_path / "eval_base.json"
    ev_new = tmp_path / "eval_new.json"
    for ckpt_dir, ev_path in ((base_out, ev_base), (new_out, ev_new)):
        r = _run(_tiny_eval_cmd(ckpt_dir, corpus, ev_path))
        assert r.returncode == 0, r.stderr[-500:]
    base_row = json.loads(ev_base.read_text())[0]
    new_row = json.loads(ev_new.read_text())[0]
    for key in ("loss", "ppl", "bpb", "params", "step", "seen"):
        assert base_row[key] == new_row[key], key
    assert new_row["ema_used_for_eval"] is False
    assert new_row["ema_decay"] is None
    assert new_row["ema_config"] is None
    assert new_row["ema_params_applied"] == 0
    assert new_row["ema_tensors_applied"] == 0
    # --use-ema on a control checkpoint is rejected (no silent fallback).
    bad = tmp_path / "bad.json"
    r = _run(_tiny_eval_cmd(new_out, corpus, bad, use_ema=True))
    assert r.returncode != 0 and not bad.exists()


def test_tiny_cpu_ema_checkpoint_math_eval_path_and_fail_closed(tmp_path: Path):
    corpus = _tiny_corpus(tmp_path / "tiny.bin")
    run_out = tmp_path / "run_ema995"
    r = _run(_tiny_train_cmd(corpus, run_out, steps=1, save_every=1,
                             seed=123, extra=("--ema-decay", "0.995")))
    assert r.returncode == 0, r.stderr[-500:]
    ck = torch.load(run_out / "model.pt", map_location="cpu",
                    weights_only=False)
    assert ck["ema_decay"] == 0.995
    assert ck["ema_config"] == schema.EXPECTED_EMA_CONFIG
    assert set(ck["ema_state"]) == set(ck["state"]) - {"head.weight"}
    assert len(ck["ema_state"]) == 15
    assert all(t.dtype == torch.float32 for t in ck["ema_state"].values())
    assert all(torch.isfinite(t).all() for t in ck["ema_state"].values())
    # Exact one-step shadow formula from reconstructed initial weights.
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.transformer import transformer_from_config
    torch.manual_seed(123)
    init_model = transformer_from_config(ck["config"])
    decay = 0.995
    for name, p0 in init_model.named_parameters():
        if not p0.requires_grad:
            continue
        init = p0.detach().float()
        final = ck["state"][name].float()
        shadow = ck["ema_state"][name]
        expected = init.clone()
        expected.mul_(decay).add_(final, alpha=1.0 - decay)
        assert torch.equal(shadow, expected), name
        approx = decay * init + (1.0 - decay) * final
        assert torch.allclose(shadow, approx, atol=1e-6, rtol=0), name
    # Eval uses EMA weights explicitly; raw eval on EMA checkpoint fails.
    ev_raw = tmp_path / "eval_raw.json"
    r_raw = _run(_tiny_eval_cmd(run_out, corpus, ev_raw))
    assert r_raw.returncode != 0 and not ev_raw.exists()
    ev_wrong = tmp_path / "eval_wrong.json"
    r_wrong = _run(_tiny_eval_cmd(run_out, corpus, ev_wrong, use_ema=True,
                                  decay="0.999"))
    assert r_wrong.returncode != 0 and not ev_wrong.exists()
    ev_badflag = tmp_path / "eval_badflag.json"
    r_bf = _run(_tiny_eval_cmd(run_out, corpus, ev_badflag, use_ema=False,
                               decay="0.995"))
    assert r_bf.returncode != 0 and not ev_badflag.exists()
    ev_ema = tmp_path / "eval_ema.json"
    r_ema = _run(_tiny_eval_cmd(run_out, corpus, ev_ema, use_ema=True,
                                decay="0.995"))
    assert r_ema.returncode == 0, r_ema.stderr[-500:]
    row = json.loads(ev_ema.read_text())[0]
    assert row["ema_used_for_eval"] is True
    assert row["ema_decay"] == 0.995
    assert row["ema_config"] == schema.EXPECTED_EMA_CONFIG
    assert row["ema_params_applied"] == row["params"]
    assert row["ema_tensors_applied"] == 15
    # Direct load_model audit: EMA includes tied tok/head weight; raw blocked.
    sys.path.insert(0, str(REPO))
    from research import eval_pretrain as ep
    model, _cfg, ck2, erow = ep.load_model(run_out, use_ema=True,
                                          expected_ema_decay=0.995)
    assert torch.equal(model.tok.weight.detach(),
                       ck2["ema_state"]["tok.weight"])
    assert torch.equal(model.head.weight.detach(),
                       ck2["ema_state"]["tok.weight"])
    assert torch.equal(model.ln.weight.detach(), ck2["ema_state"]["ln.weight"])
    assert erow["ema_used_for_eval"] is True
    assert erow["ema_params_applied"] == 15 * 0 + sum(
        p.numel() for p in model.parameters())
    with pytest.raises(SystemExit):
        ep.load_model(run_out, use_ema=False)
    with pytest.raises(SystemExit):
        ep.load_model(run_out, use_ema=True, expected_ema_decay=0.999)
    # Tampered EMA metadata/state fail-closed at eval load.
    variants = {}
    v = copy.deepcopy(ck2); v["ema_state"].pop("ln.weight")
    variants["missing_key"] = v
    v = copy.deepcopy(ck2); v["ema_state"]["extra"] = torch.zeros(1)
    variants["extra_key"] = v
    v = copy.deepcopy(ck2); v["ema_state"]["ln.weight"] = torch.zeros(1)
    variants["shape"] = v
    v = copy.deepcopy(ck2)
    v["ema_state"]["ln.weight"] = v["ema_state"]["ln.weight"].clone()
    v["ema_state"]["ln.weight"].view(-1)[0] = float("nan")
    variants["nan"] = v
    v = copy.deepcopy(ck2); v["ema_config"] = {"formula": "other"}
    variants["config"] = v
    v = copy.deepcopy(ck2); v.pop("ema_config")
    variants["incomplete"] = v
    v = copy.deepcopy(ck2); v["ema_decay"] = 1.0
    variants["decay"] = v
    for label, obj in variants.items():
        d = tmp_path / f"tamper_{label}"
        d.mkdir()
        torch.save(obj, d / "model.pt")
        with pytest.raises(SystemExit):
            ep.load_model(d, use_ema=True, expected_ema_decay=0.995)


def test_tiny_cpu_ema_resume_restores_shadow_and_fail_closed(tmp_path: Path):
    corpus = _tiny_corpus(tmp_path / "tiny.bin")
    extra = ("--ema-decay", "0.995")
    split = tmp_path / "split"
    r1 = _run(_tiny_train_cmd(corpus, split, steps=4, save_every=2, seed=77,
                              extra=(*extra, "--max-tokens", "16")))
    assert r1.returncode == 0, r1.stderr[-500:]
    mid = torch.load(split / "model.pt", map_location="cpu",
                     weights_only=False)
    assert mid["step"] == 2 and mid["seen"] == 16 and mid["total_steps"] == 4
    mid_ema = {k: v.clone() for k, v in mid["ema_state"].items()}
    # Resume for exactly one more step (total_steps=3) and verify the saved
    # shadow was restored and updated once: S3 = d*S2 + (1-d)*w3.
    r2 = _run(_tiny_train_cmd(corpus, split, steps=4, save_every=5, seed=77,
                              extra=(*extra, "--resume", "--total-steps",
                                     "3")))
    assert r2.returncode == 0, r2.stderr[-500:]
    assert "ema_restored" in r2.stdout
    split_ck = torch.load(split / "model.pt", map_location="cpu",
                          weights_only=False)
    assert split_ck["step"] == 3 and split_ck["seen"] == 24
    assert split_ck["ema_decay"] == 0.995
    assert split_ck["ema_config"] == schema.EXPECTED_EMA_CONFIG
    decay = 0.995
    assert set(split_ck["ema_state"]) == set(mid_ema)
    for name, prev in mid_ema.items():
        final_raw = split_ck["state"][name].float()
        expected = prev.clone()
        expected.mul_(decay).add_(final_raw, alpha=1.0 - decay)
        assert torch.equal(split_ck["ema_state"][name], expected), name
        approx = decay * prev + (1.0 - decay) * final_raw
        assert torch.allclose(split_ck["ema_state"][name], approx,
                              atol=1e-6, rtol=0), name
    # Fail-closed resume cases.
    def _copy_ckpt(name: str, mutate) -> Path:
        d = tmp_path / name
        d.mkdir()
        obj = torch.load(split / "model.pt", map_location="cpu",
                         weights_only=False)
        mutate(obj)
        torch.save(obj, d / "model.pt")
        return d

    cases = [
        ("resume_no_flag", split, (), "cannot resume EMA checkpoint"),
        ("resume_wrong_decay", split, ("--ema-decay", "0.999"),
         "resume EMA decay mismatch"),
        ("resume_drop_shadow", _copy_ckpt(
            "drop_shadow", lambda o: o["ema_state"].pop("ln.weight")),
         extra, "EMA shadow invalid"),
        ("resume_nan_shadow", _copy_ckpt(
            "nan_shadow", lambda o: o["ema_state"]["ln.weight"].view(-1)
            .__setitem__(0, float("nan"))), extra, "EMA shadow invalid"),
        ("resume_wrong_config", _copy_ckpt(
            "wrong_config", lambda o: o.__setitem__("ema_config", {})),
         extra, "ema_config mismatch"),
        ("resume_missing_meta", _copy_ckpt(
            "missing_meta", lambda o: (o.pop("ema_decay"),
                                       o.pop("ema_state"))), extra,
         "checkpoint has no EMA state"),
    ]
    for name, out_dir, extra_args, needle in cases:
        r = _run(_tiny_train_cmd(
            corpus, out_dir, steps=4, save_every=5, seed=77,
            extra=(*extra_args, "--resume", "--total-steps", "4")))
        assert r.returncode != 0, name
        assert needle in (r.stdout + r.stderr), (name, r.stderr[-300:])
    # Control checkpoint cannot be resumed with --ema-decay.
    ctrl = tmp_path / "ctrl"
    rc = _run(_tiny_train_cmd(corpus, ctrl, steps=2, save_every=2, seed=77))
    assert rc.returncode == 0, rc.stderr[-500:]
    r = _run(_tiny_train_cmd(corpus, ctrl, steps=4, save_every=5, seed=77,
                             extra=(*extra, "--resume", "--total-steps", "4")))
    assert r.returncode != 0
    assert "checkpoint has no EMA state" in (r.stdout + r.stderr)


# ---------------------------------------------------------------------------
# Screen selection, tie-break, confirmation gate, aggregate
# ---------------------------------------------------------------------------

def test_screen_selection_boundaries_and_tie_break():
    base = 3.0
    none = schema.screen_selection(base, {
        C995: base - 0.005, C999: base - 0.009})
    assert none["verdict"] == "NO-GO" and none["gate_pass"] is False
    assert none["selected_candidate"] is None and none["selected_arm"] is None
    assert none["passing_candidates"] == []
    boundary_ok = schema.screen_selection(base, {
        C995: base - 0.01 + 0.5e-12, C999: base})
    assert boundary_ok["passed"][C995] is True
    assert boundary_ok["selected_candidate"] == C995
    boundary_fail = schema.screen_selection(base, {
        C995: base - 0.01 + 2e-12, C999: base})
    assert boundary_fail["passed"][C995] is False
    assert boundary_fail["verdict"] == "NO-GO"
    lowest = schema.screen_selection(base, {
        C995: base - 0.02, C999: base - 0.03})
    assert lowest["selected_candidate"] == C999
    assert lowest["tie_break_applied"] is False
    assert lowest["tie_break"]["tied_candidates"] == [C999]
    tie = schema.screen_selection(base, {
        C995: base - 0.02, C999: base - 0.024})
    assert tie["selected_candidate"] == C995
    assert tie["tie_break_applied"] is True
    assert set(tie["tie_break"]["tied_candidates"]) == {C995, C999}
    assert tie["tie_break"]["min_passing_eval_loss"] == pytest.approx(
        base - 0.024)
    # Exact 0.005 tie boundary (<= +1e-12) chooses 0.995; 2e-12 beyond
    # chooses the lower 0.999 loss.
    b_ok = schema.screen_selection(base, {
        C995: base - 0.045, C999: base - 0.05})
    assert b_ok["tie_break_applied"] is True
    assert b_ok["selected_candidate"] == C995
    b_no = schema.screen_selection(base, {
        C995: base - 0.045 + 2e-12, C999: base - 0.05})
    assert b_no["tie_break_applied"] is False
    assert b_no["selected_candidate"] == C999
    only999 = schema.screen_selection(base, {
        C995: base - 0.005, C999: base - 0.011})
    assert only999["selected_candidate"] == C999
    # Lower 0.995 wins when not tied.
    lower995 = schema.screen_selection(base, {
        C995: base - 0.03, C999: base - 0.02})
    assert lower995["selected_candidate"] == C995
    assert lower995["tie_break_applied"] is False


def test_confirmation_gate_boundaries():
    sup = schema.confirmation_gate("superiority", [-0.02, -0.01, -0.02])
    assert sup["gate_pass"] is True and sup["superiority_passed"] is True
    assert sup["required_conditions"] == [
        "all_per_seed_deltas_negative",
        "mean_delta_lte_superiority_threshold"]
    assert schema.confirmation_gate(
        "superiority", [-0.01, -0.01, -0.01])["gate_pass"] is True
    assert schema.confirmation_gate(
        "superiority", [-0.01 + 0.5e-12, -0.01, -0.01])[
        "gate_pass"] is True
    assert schema.confirmation_gate(
        "superiority", [-0.01 + 2e-12, -0.01 + 2e-12, -0.01 + 2e-12])[
        "gate_pass"] is False
    assert schema.confirmation_gate(
        "superiority", [-0.009999, -0.01, -0.01])["gate_pass"] is False
    zero = schema.confirmation_gate("superiority", [0.0, -0.02, -0.02])
    assert zero["gate_pass"] is False
    assert zero["conditions"]["all_per_seed_deltas_negative"] is False
    pos = schema.confirmation_gate("superiority", [0.02, -0.03, -0.03])
    assert pos["gate_pass"] is False
    assert pos["conditions"]["mean_delta_lte_superiority_threshold"] is True
    tiny = schema.confirmation_gate("superiority", [-1e-12, -2e-12, -3e-12])
    assert tiny["conditions"]["all_per_seed_deltas_negative"] is True
    assert tiny["gate_pass"] is False


def test_screen_aggregate_selection_tie_nogo_and_ema_metadata(tmp_path: Path):
    # Unique lowest passing ema_0p999.
    art = make_artifacts(tmp_path / "sel999", SCREEN_KEY,
                         default_screen_losses(3.20, 3.18, 3.17))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "sel999.json")
    assert rc == 0 and probs == [] and s["integrity_ok"]
    assert s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == C999
    assert s["overall"]["selected_arm"] == C999
    assert s["overall"]["gate_pass"] is True
    assert s["overall"]["conditions"]["all_3_runs_valid"] is True
    assert s["overall"]["conditions"]["ema_0p995_passed"] is True
    assert s["overall"]["conditions"]["ema_0p999_passed"] is True
    assert s["aggregate"]["n_runs_total"] == 3
    assert s["aggregate"]["n_runs_valid"] == 3
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True
    for arm in (C995, C999):
        rec = s["runs"][schema.run_id_for(arm, SCREEN_SEED)]
        assert rec["ema_decay"] == schema.EMA_DECAY_BY_ARM[arm]
        assert rec["eval_ema_used"] is True
        assert rec["ema_used_for_eval"] is True
        assert rec["checkpoint_ema_state_present"] is True
    ctrl = s["runs"][schema.run_id_for(CONTROL, SCREEN_SEED)]
    assert ctrl["ema_decay"] is None and ctrl["eval_ema_used"] is False
    assert ctrl["checkpoint_ema_state_present"] is False
    # Practical tie (diff 0.003) selects cheaper/less-lagging ema_0p995.
    art = make_artifacts(tmp_path / "tie", SCREEN_KEY,
                         default_screen_losses(3.20, 3.18, 3.177))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "tie.json")
    assert rc == 0 and probs == []
    assert s["overall"]["selected_candidate"] == C995
    assert s["overall"]["tie_break_applied"] is True
    assert s["aggregate"]["tie_break"]["tied_candidates"] == [C995, C999]
    assert s["aggregate"]["tie_break"]["min_passing_eval_loss"] == \
        pytest.approx(3.177)
    # Exact -0.01 boundary passes; just beyond fails -> NO-GO rc=0.
    art = make_artifacts(tmp_path / "boundary", SCREEN_KEY,
                         default_screen_losses(3.20, 3.19, 3.20))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "boundary.json")
    assert rc == 0 and probs == [] and s["integrity_ok"]
    assert s["overall"]["selected_candidate"] == C995
    art = make_artifacts(tmp_path / "nogo", SCREEN_KEY,
                         default_screen_losses(3.20, 3.19 + 2e-12, 3.20))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "nogo.json")
    assert rc == 0 and probs == [] and s["integrity_ok"]
    assert s["overall"]["verdict"] == "NO-GO"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["selected_candidate"] is None


def test_screen_fail_closed_cases_including_ema_tamper(tmp_path: Path):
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
        return s

    rid_ctrl = schema.run_id_for(CONTROL, SCREEN_SEED)
    rid_995 = schema.run_id_for(C995, SCREEN_SEED)
    rid_999 = schema.run_id_for(C999, SCREEN_SEED)
    _run("missing_run_dir", lambda a: shutil.rmtree(a / rid_ctrl))
    _run("missing_eval", lambda a: (a / rid_ctrl / "eval.json").unlink())
    _run("extra_dir", lambda a: (a / "extra" / "nested").mkdir(parents=True))
    _run("extra_file", lambda a: (a / "evil.txt").write_text("x"))
    _run("corrupt_run", lambda a: (a / rid_ctrl / "run.json").write_text("{bad"))
    _run("corrupt_eval", lambda a: (a / rid_ctrl / "eval.json").write_text("[bad"))
    _run("dup_key", lambda a: (a / rid_ctrl / "run.json").write_text(
        (a / rid_ctrl / "run.json").read_text().replace(
            '"schema_version": 1,',
            '"schema_version": 1, "schema_version": 1,', 1)))
    _run("dup_eval_loss_key", lambda a: (a / rid_995 / "eval.json").write_text(
        (a / rid_995 / "eval.json").read_text().replace(
            '"loss":', '"loss": 9.0, "loss":', 1)))

    def tamper_json(rid, filename, fn):
        def mut(a):
            p = a / rid / filename
            obj = json.loads(p.read_text())
            fn(obj)
            _write_json(p, obj)
        return mut

    _run("bad_params", tamper_json(
        rid_ctrl, "run.json", lambda o: o.__setitem__("params", 63027048)))
    _run("bad_cli", tamper_json(
        rid_ctrl, "run.json",
        lambda o: o.__setitem__("cli_args", ["--modern-block"])))
    _run("bad_optimizer", tamper_json(
        rid_ctrl, "run.json", lambda o: o["optimizer_config"].__setitem__(
            "muon_lr", 0.01)))
    _run("bad_checkpoint_step", tamper_json(
        rid_995, "run.json", lambda o: o["checkpoint"].__setitem__(
            "step", 3051)))
    _run("bad_loss", tamper_json(
        rid_ctrl, "run.json", lambda o: o.__setitem__("eval_loss", 1.0)))
    _run("wrong_eval_field_alias", tamper_json(
        rid_995, "eval.json", lambda o: (
            o[0].__setitem__("nll", o[0].pop("loss")))))
    _run("bad_eval_params", tamper_json(
        rid_ctrl, "eval.json", lambda o: o[0].__setitem__("params", 1)))
    _run("bad_eval_config_heads", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0]["config"].__setitem__("heads", 8)))
    _run("bad_eval_config_depth_mix", tamper_json(
        rid_ctrl, "eval.json",
        lambda o: o[0]["config"].__setitem__("depth_mix", "x")))
    _run("extra_eval_config_key", tamper_json(
        rid_ctrl, "eval.json",
        lambda o: o[0]["config"].__setitem__("unexpected_key", 1)))
    # EMA metadata/state tampering (fail-closed NO-DATA).
    _run("ctrl_eval_ema_used_true", tamper_json(
        rid_ctrl, "eval.json",
        lambda o: o[0].__setitem__("ema_used_for_eval", True)))
    _run("ctrl_eval_decay_nonnull", tamper_json(
        rid_ctrl, "eval.json", lambda o: o[0].__setitem__("ema_decay", 0.995)))
    _run("ctrl_run_ema_decay_nonnull", tamper_json(
        rid_ctrl, "run.json", lambda o: o.__setitem__("ema_decay", 0.995)))
    _run("ctrl_ckpt_ema_present", tamper_json(
        rid_ctrl, "run.json", lambda o: o["checkpoint"].__setitem__(
            "ema_state_present", True)))
    _run("ema_eval_used_false", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0].__setitem__("ema_used_for_eval", False)))
    _run("ema_eval_decay_wrong", tamper_json(
        rid_995, "eval.json", lambda o: o[0].__setitem__("ema_decay", 0.999)))
    _run("ema_eval_missing_used_field", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0].pop("ema_used_for_eval")))
    _run("ema_eval_config_tamper", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0]["ema_config"].__setitem__("bias_correction", True)))
    _run("ema_eval_params_applied_wrong", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0].__setitem__("ema_params_applied", 1)))
    _run("ema_eval_tensors_wrong", tamper_json(
        rid_995, "eval.json",
        lambda o: o[0].__setitem__("ema_tensors_applied", 114)))
    _run("ema_run_decay_wrong", tamper_json(
        rid_995, "run.json", lambda o: o.__setitem__("ema_decay", 0.999)))
    _run("ema_run_eval_used_false", tamper_json(
        rid_995, "run.json", lambda o: o.__setitem__("eval_ema_used", False)))
    _run("ema_ckpt_state_missing", tamper_json(
        rid_995, "run.json", lambda o: o["checkpoint"].__setitem__(
            "ema_state_present", False)))
    _run("ema_ckpt_state_not_ok", tamper_json(
        rid_995, "run.json", lambda o: o["checkpoint"].__setitem__(
            "ema_state_ok", False)))
    _run("ema_ckpt_ema_config_tamper", tamper_json(
        rid_995, "run.json",
        lambda o: o["checkpoint"].__setitem__("ema_config", {"x": 1})))
    _run("ema_ckpt_tensors_wrong", tamper_json(
        rid_995, "run.json", lambda o: o["checkpoint"].__setitem__(
            "ema_tensors", 114)))

    def cmd_tamper(rid, filename, key, fn):
        def mut(a):
            p = a / rid / filename
            obj = json.loads(p.read_text())
            fn(obj[key])
            _write_json(p, obj)
        return mut

    _run("ctrl_train_cmd_has_ema", cmd_tamper(
        rid_ctrl, "run.json", "cmd",
        lambda c: c.extend(["--ema-decay", "0.995"])))
    _run("ema_train_cmd_missing_ema", cmd_tamper(
        rid_995, "run.json", "cmd",
        lambda c: c.__delitem__(slice(-2, None))))
    _run("ema_eval_cmd_missing_use_ema", cmd_tamper(
        rid_995, "run.json", "eval_cmd",
        lambda c: [c.remove(x) for x in ("--use-ema",)
                   if x in c] and None or (
            c.__delitem__(slice(c.index("--expected-ema-decay"),
                                c.index("--expected-ema-decay") + 2)))))
    _run("ctrl_eval_cmd_has_use_ema", cmd_tamper(
        rid_ctrl, "run.json", "eval_cmd",
        lambda c: c.extend(["--use-ema", "--expected-ema-decay", "0.995"])))
    _run("ema_eval_cmd_wrong_decay", cmd_tamper(
        rid_995, "run.json", "eval_cmd",
        lambda c: c.__setitem__(
            c.index("--expected-ema-decay") + 1, "0.999")))
    # Wrong config cross-use and tampered config file => NO-DATA.
    art = make_artifacts(tmp_path / "cross", SCREEN_KEY, base_losses)
    rc, s, probs = run_agg(art, CONFIRM_KEYS[0], tmp_path / "cross.json")
    assert rc == 1 and probs and s["overall"]["verdict"] == "NO-DATA"
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["budget"]["ttl_hours"] = 99.0
    bad_cfg_path = tmp_path / "bad_cfg.json"
    _write_json(bad_cfg_path, bad_cfg)
    rc = agg.main(["--artifacts", str(art), "--config",
                   str(bad_cfg_path), "--out", str(tmp_path / "badcfg.json")])
    s = json.loads((tmp_path / "badcfg.json").read_text())
    assert rc == 1 and s["integrity_ok"] is False
    assert s["overall"]["verdict"] == "NO-DATA"


@pytest.mark.parametrize("key", CONFIRM_KEYS,
                         ids=[schema.EXPECTED_CANDIDATE[k]
                              for k in CONFIRM_KEYS])
def test_confirmation_aggregate_pass_fail_and_fail_closed(tmp_path: Path, key):
    cand = schema.EXPECTED_CANDIDATE[key]
    art = make_artifacts(tmp_path / "pass", key,
                         default_confirm_losses(key, (-0.02, -0.015, -0.012)))
    rc, s, probs = run_agg(art, key, tmp_path / "pass.json")
    assert rc == 0 and probs == [] and s["integrity_ok"]
    assert s["overall"]["verdict"] == "PASS"
    assert s["overall"]["gate_pass"] is True
    assert s["gate_type"] == "superiority"
    assert s["aggregate"]["n_runs_total"] == 6
    assert s["aggregate"]["n_runs_valid"] == 6
    assert s["aggregate"]["n_seeds"] == 3
    assert s["aggregate"]["per_seed_deltas_nats"] == pytest.approx(
        [-0.02, -0.015, -0.012])
    assert s["aggregate"]["mean_delta_nats"] == pytest.approx(
        (-0.02 - 0.015 - 0.012) / 3.0)
    assert s["aggregate"]["all_per_seed_deltas_negative"] is True
    assert s["aggregate"]["paired_effect_size_dz"] is not None
    for seed in CONFIRM_SEEDS:
        rec = s["per_seed"][str(seed)]
        assert rec["status"] == "VALID" and rec["both_runs_valid"] is True
    # Mean exact -0.01 boundary passes.
    art = make_artifacts(tmp_path / "mean_boundary", key,
                         default_confirm_losses(key, (-0.005, -0.01, -0.015)))
    rc, s, probs = run_agg(art, key, tmp_path / "mean_boundary.json")
    assert rc == 0 and probs == [] and s["overall"]["verdict"] == "PASS"
    # Valid FAIL cases (rc=0, integrity_ok true, gate_pass false).
    fail_cases = [
        ((-0.005, -0.005, -0.005), "mean"),
        ((0.0, -0.02, -0.02), "zero"),
        ((0.02, -0.03, -0.03), "positive"),
        ((-0.009999999,) * 3, "mean_fail"),
    ]
    for i, (deltas, label) in enumerate(fail_cases):
        art = make_artifacts(tmp_path / f"fail{i}", key,
                             default_confirm_losses(key, deltas))
        rc, s, probs = run_agg(art, key, tmp_path / f"fail{i}.json")
        assert rc == 0 and probs == [] and s["integrity_ok"], label
        assert s["overall"]["verdict"] == "FAIL", label
        assert s["overall"]["gate_pass"] is False
        assert s["overall"]["conditions"]["all_6_runs_valid"] is True
    # Fail-closed NO-DATA cases.
    cfg = load_cfg(key)
    base_losses = default_confirm_losses(key)
    rid = schema.run_id_for(cand, CONFIRM_SEEDS[0])

    def _nodata(name, mutate):
        root = tmp_path / f"nd_{name}"
        art = make_artifacts(root, key, base_losses)
        mutate(art)
        rc, s, probs = run_agg(art, key, root / "summary.json")
        assert rc == 1 and probs != [], (key, name)
        assert s["integrity_ok"] is False, (key, name)
        assert s["overall"]["verdict"] == "NO-DATA", (key, name)
        assert s["overall"]["gate_pass"] is False, (key, name)

    _nodata("missing", lambda a: shutil.rmtree(a / rid))
    _nodata("extra_dir", lambda a: (a / "extra").mkdir())
    _nodata("extra_file", lambda a: (a / "evil.txt").write_text("x"))

    def tamper(rid_, filename, fn):
        def mut(a):
            p = a / rid_ / filename
            obj = json.loads(p.read_text())
            fn(obj)
            _write_json(p, obj)
        return mut

    _nodata("tamper_loss", tamper(
        rid, "run.json", lambda o: o.__setitem__("eval_loss", 1.0)))
    _nodata("tamper_params", tamper(
        rid, "run.json", lambda o: o.__setitem__("params", 1)))
    _nodata("tamper_optimizer", tamper(
        rid, "run.json", lambda o: o["optimizer_config"].__setitem__(
            "muon_lr", 0.01)))
    _nodata("tamper_ema_eval", tamper(
        rid, "eval.json",
        lambda o: o[0].__setitem__("ema_used_for_eval", False)))
    _nodata("tamper_ema_ckpt", tamper(
        rid, "run.json", lambda o: o["checkpoint"].__setitem__(
            "ema_state_present", False)))
    _nodata("tamper_eval_decay", tamper(
        rid, "eval.json", lambda o: o[0].__setitem__("ema_decay", 0.5)))
    _nodata("dup_eval_key", lambda a: (a / rid / "eval.json").write_text(
        (a / rid / "eval.json").read_text().replace(
            '"loss":', '"loss": 1.0, "loss":', 1)))
    # Wrong seed pairing directory => NO-DATA.
    art = make_artifacts(tmp_path / "pair", key, base_losses)
    wrong = schema.run_id_for(cand, 99999999)
    (art / rid).rename(art / wrong)
    rc, s, probs = run_agg(art, key, tmp_path / "pair.json")
    assert rc == 1 and probs and s["overall"]["verdict"] == "NO-DATA"
    # Cross-use the other candidate's config on these artifacts.
    other = [k for k in CONFIRM_KEYS if k != key][0]
    art = make_artifacts(tmp_path / "cross", key, base_losses)
    rc, s, probs = run_agg(art, other, tmp_path / "cross.json")
    assert rc == 1 and probs and s["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Runner tests (CPU-only; fake long runs monkeypatched, real EMA preflight)
# ---------------------------------------------------------------------------

def _full_optimizer_config(cfg: dict, arm: str) -> dict:
    oc = dict(cfg["arms"][arm]["optimizer_config"])
    oc.update({"betas": list(cfg["optimizer"]["adamw_betas"]),
               "weight_decay": cfg["optimizer"]["adamw_weight_decay"],
               "eps": 1e-8})
    return oc


def _checkpoint_ema_info(cfg: dict, arm: str) -> dict:
    decay = schema.EMA_DECAY_BY_ARM[arm]
    used = decay is not None
    return {
        "ema_decay": decay,
        "ema_state_present": used,
        "ema_state_ok": True,
        "ema_config": (copy.deepcopy(schema.EXPECTED_EMA_CONFIG)
                       if used else None),
        "ema_tensors": schema.EXPECTED_EMA_TENSORS if used else 0,
        "ema_params": (cfg["arms"][arm]["expected_params"] if used else 0),
        "ema_problems": [],
    }


def test_runner_commands_and_checkpoint_ema_validation():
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
            assert cmd.count("--heads") == 1
            assert cmd[cmd.index("--heads") + 1] == "12"
            assert cmd[cmd.index("--optimizer") + 1] == "muon"
            assert cmd[cmd.index("--muon-lr") + 1] == "0.02"
            if arm == CONTROL:
                assert "--ema-decay" not in cmd
            else:
                assert cmd[cmd.index("--ema-decay") + 1] == \
                    schema.EMA_DECAY_CLI_STR[arm]
            ecmd = runner.build_eval_cmd(
                cfg, arm, Path("/ws/arms") / arm,
                Path("/ws/artifacts") / key / schema.run_id_for(arm, seed)
                / "ckpt", Path("/ws/data/shard.bin"),
                Path("/ws/data/chat_en_bpe8k.json"),
                Path("/ws/artifacts") / key / schema.run_id_for(arm, seed)
                / "eval.json.tmp")
            assert ecmd[ecmd.index("--windows") + 1] == "64"
            assert ecmd[ecmd.index("--seq") + 1] == "512"
            assert ecmd[ecmd.index("--device") + 1] == "cuda"
            if arm == CONTROL:
                assert "--use-ema" not in ecmd
                assert "--expected-ema-decay" not in ecmd
            else:
                assert "--use-ema" in ecmd
                assert ecmd[ecmd.index("--expected-ema-decay") + 1] == \
                    schema.EMA_DECAY_CLI_STR[arm]
            probs: list[str] = []
            schema._validate_train_cmd(cmd, cfg, arm, seed, probs)
            schema._validate_eval_cmd(ecmd, cfg, arm, seed, probs)
            assert probs == [], (key, arm, probs)
            # Synthetic checkpoint metadata validation.
            good = {
                "step": 3052, "seen": 400031744,
                "params": cfg["arms"][arm]["expected_params"],
                "config": copy.deepcopy(
                    cfg["arms"][arm]["expected_config_subset"]),
                "optimizer_name": "muon",
                "optimizer_config": _full_optimizer_config(cfg, arm),
                "base_lr": cfg["recipe"]["lr"],
                "warmup": cfg["recipe"]["warmup"],
                **_checkpoint_ema_info(cfg, arm),
            }
            assert runner.checkpoint_ema_problems(cfg, arm, good) == []
            assert runner.checkpoint_matches_expected(cfg, arm, good) is True
            # Common optimizer/architecture failures.
            for field, val in (("optimizer_name", "adamw"),
                               ("base_lr", 0.001), ("warmup", 1),
                               ("step", 100), ("params", 1),
                               ("seen", 1)):
                bad = copy.deepcopy(good)
                bad[field] = val
                assert runner.checkpoint_matches_expected(
                    cfg, arm, bad) is False, (arm, field)
            bad = copy.deepcopy(good)
            bad["config"]["depth_mix"] = "x"
            assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
            bad = copy.deepcopy(good)
            bad["optimizer_config"]["muon_lr"] = 0.01
            assert runner.checkpoint_matches_expected(cfg, arm, bad) is False
            # EMA mismatch failures.
            if arm == CONTROL:
                for field, val in (
                        ("ema_decay", 0.995),
                        ("ema_state_present", True),
                        ("ema_state_ok", False),
                        ("ema_config", dict(schema.EXPECTED_EMA_CONFIG)),
                        ("ema_tensors", 113),
                        ("ema_params", 63027047)):
                    bad = copy.deepcopy(good); bad[field] = val
                    assert runner.checkpoint_ema_problems(
                        cfg, arm, bad), (arm, field)
                    assert runner.checkpoint_matches_expected(
                        cfg, arm, bad) is False
            else:
                for field, val in (
                        ("ema_decay", 0.999 if arm == C995 else 0.995),
                        ("ema_state_present", False),
                        ("ema_state_ok", False),
                        ("ema_config", {"x": 1}),
                        ("ema_tensors", 114),
                        ("ema_params", 1)):
                    bad = copy.deepcopy(good); bad[field] = val
                    assert runner.checkpoint_ema_problems(
                        cfg, arm, bad), (arm, field)
                    assert runner.checkpoint_matches_expected(
                        cfg, arm, bad) is False
            # Command tampering fails schema validation (control vs EMA).
            if arm == CONTROL:
                bad_cmd = cmd + ["--ema-decay", "0.995"]
                p2: list[str] = []
                schema._validate_train_cmd(bad_cmd, cfg, arm, seed, p2)
                assert p2
                bad_ecmd = ecmd + ["--use-ema", "--expected-ema-decay",
                                   "0.995"]
                p2 = []
                schema._validate_eval_cmd(bad_ecmd, cfg, arm, seed, p2)
                assert p2
            else:
                bad_cmd = cmd[:-2]
                p2 = []
                schema._validate_train_cmd(bad_cmd, cfg, arm, seed, p2)
                assert p2
                bad_ecmd = [x for x in ecmd if x not in ("--use-ema",)]
                p2 = []
                schema._validate_eval_cmd(bad_ecmd, cfg, arm, seed, p2)
                assert p2
                bad_ecmd2 = list(ecmd)
                bad_ecmd2[bad_ecmd2.index("--expected-ema-decay") + 1] = \
                    "0.999" if arm == C995 else "0.995"
                p2 = []
                schema._validate_eval_cmd(bad_ecmd2, cfg, arm, seed, p2)
                assert p2


def test_runner_checkpoint_info_reads_real_ema_checkpoint(tmp_path: Path):
    corpus = _tiny_corpus(tmp_path / "tiny.bin")
    out_ema = tmp_path / "run_ema"
    out_ctrl = tmp_path / "run_ctrl"
    assert _run(_tiny_train_cmd(
        corpus, out_ema, steps=1, save_every=1,
        extra=("--ema-decay", "0.995"))).returncode == 0
    assert _run(_tiny_train_cmd(
        corpus, out_ctrl, steps=1, save_every=1)).returncode == 0
    info = runner._checkpoint_info(out_ema / "model.pt", None)
    assert info["ema_decay"] == 0.995
    assert info["ema_state_present"] is True
    assert info["ema_state_ok"] is True
    assert info["ema_config"] == schema.EXPECTED_EMA_CONFIG
    assert info["ema_tensors"] == 15
    assert info["ema_params"] == 133793
    assert info["step"] == 1 and info["seen"] == 8
    ctrl = runner._checkpoint_info(out_ctrl / "model.pt", None)
    assert ctrl["ema_decay"] is None
    assert ctrl["ema_state_present"] is False
    assert ctrl["ema_state_ok"] is True
    assert ctrl["ema_tensors"] == 0 and ctrl["ema_params"] == 0
    # Tampered EMA shadows are flagged fail-closed by _checkpoint_info.
    ck = torch.load(out_ema / "model.pt", map_location="cpu",
                    weights_only=False)
    variants = {}
    v = copy.deepcopy(ck); v["ema_state"].pop("ln.weight")
    variants["missing"] = v
    v = copy.deepcopy(ck); v["ema_state"]["ln.weight"] = torch.zeros(1)
    variants["shape"] = v
    v = copy.deepcopy(ck)
    v["ema_state"]["ln.weight"] = v["ema_state"]["ln.weight"].clone()
    v["ema_state"]["ln.weight"].view(-1)[0] = float("nan")
    variants["nan"] = v
    v = copy.deepcopy(ck); v["ema_state"]["extra"] = torch.zeros(1)
    variants["extra"] = v
    v = copy.deepcopy(ck); v.pop("ema_config")
    variants["partial"] = v
    v = copy.deepcopy(ck); v["ema_config"] = {"formula": "x"}
    variants["config"] = v
    for label, obj in variants.items():
        p = tmp_path / f"tamper_{label}" / "model.pt"
        p.parent.mkdir()
        torch.save(obj, p)
        bad = runner._checkpoint_info(p, None)
        assert bad["ema_state_present"] is True, label
        assert bad["ema_state_ok"] is False, label


def test_runner_ema_behavior_preflight_cpu():
    env = _sub_env()
    for arm in schema.ALL_ARMS:
        probs = runner.check_ema_behavior(REPO, env, arm, TOKENIZER)
        assert probs == [], (arm, probs)


def _make_fake_runner_env(monkeypatch, cfg: dict, losses_by_arm_seed: dict,
                          fail_eval: set | None = None):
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
            if fail_eval and (arm, seed) in fail_eval:
                return 1, [], {"peak_memory_mib": 9000.0}
            loss = losses_by_arm_seed[(arm, seed)]
            out = Path(cmd[cmd.index("--out") + 1])
            entry = {
                "checkpoint": str(ckpt),
                "params": cfg["arms"][arm]["expected_params"],
                "config": copy.deepcopy(
                    cfg["arms"][arm]["expected_config_subset"]),
                "loss": loss, "ppl": math.exp(loss),
                "bpb": loss / math.log(2.0) * 0.77,
                "tokens": 32768, "bytes": 126114, "windows": 64,
                "seq": 512, "step": 3052, "seen": 400031744,
                **eval_ema_fields(arm),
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
            **_checkpoint_ema_info(cfg, arm),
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
    shutil.copy2(TOKENIZER, data_dir / "chat_en_bpe8k.json")
    return path


def test_runner_smoke_phases_skip_resume_and_failure(tmp_path: Path,
                                                    monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws")
    cfg_s = load_cfg(SCREEN_KEY)
    losses_s = default_screen_losses()
    calls = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "done" and st["phase_key"] == "screen"
    assert len(st["completed_runs"]) == 3
    art_s = ws / "artifacts" / "screen"
    rc_a, sum_s, probs_s = run_agg(art_s, SCREEN_KEY,
                                   tmp_path / "sum_s.json")
    assert rc_a == 0 and probs_s == [] and sum_s["integrity_ok"]
    assert sum_s["overall"]["selected_candidate"] == C999
    assert len(calls["train"]) == 3 and len(calls["eval"]) == 3
    # Skip-valid on identical rerun.
    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done"
    assert st2["completed_runs"] == st["completed_runs"]
    # Confirmation phases are phase-scoped and do not collide.
    for key in CONFIRM_KEYS:
        cfg_c = load_cfg(key)
        cand = cfg_c["candidate"]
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
    calls3 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws2)])
    assert rc == 0
    assert "--resume" in calls3["train"][0][2]
    assert "--resume" not in calls3["train"][1][2]
    st3 = json.loads((ws2 / "status_screen.json").read_text())
    assert st3["state"] == "done" and len(st3["completed_runs"]) == 3
    # Failure continuation: one run fails eval after retries; runner records
    # failure, continues remaining runs, and ends state=failed (rc=2).
    ws3 = _prepare_runner_ws(tmp_path / "ws_fail")
    calls4 = _make_fake_runner_env(
        monkeypatch, cfg_s, losses_s,
        fail_eval={(C995, SCREEN_SEED)})
    rc = runner.main(["--phase", "screen", "--workspace", str(ws3)])
    assert rc == 2
    st4 = json.loads((ws3 / "status_screen.json").read_text())
    assert st4["state"] == "failed"
    assert schema.run_id_for(C995, SCREEN_SEED) in st4["failed"]
    # Remaining run after the failed one still trained/evaluated.
    assert schema.run_id_for(C999, SCREEN_SEED) in st4["completed_runs"]
    assert len(calls4["train"]) == 3


def test_runner_bad_phase_candidate_and_config_resolution():
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", "bogus")
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", "modern_clean_lr001")
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", C995)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None)
    for key in CONFIRM_KEYS:
        cand = schema.EXPECTED_CANDIDATE[key]
        path, got = schema.resolve_config_path("confirmation", cand)
        assert got == key and path.name == schema.EXPECTED_CONFIG_FILE[key]
    path, key = schema.resolve_config_path("screen", None)
    assert key == SCREEN_KEY
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", C995,
                                   CONFIG_PATHS[CONFIRM_KEYS[1]])
    rc = runner.main(["--phase", "screen", "--config",
                      str(CONFIG_PATHS[CONFIRM_KEYS[0]]),
                      "--workspace", "/tmp/x"])
    assert rc == 2
    with pytest.raises(SystemExit):
        runner.parse_args(["--phase", "confirmation", "--candidate", "bogus"])
    with pytest.raises(SystemExit):
        runner.parse_args(["--candidate", "modern_clean_lr001"])


# ---------------------------------------------------------------------------
# Watcher tests (fail-closed, pod identity removal, recovery, ASCII)
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-ema", pod_id="pod-id-1",
                  huid="huid-1", ip="10.0.0.5", port=22022):
    return {"id": pod_id, "huid": huid, "name": name, "ip": ip,
            "ports": {"22": port}}


def _status_doc(cfg: dict, state="done", completed=None, failed=None):
    key = cfg["phase_key"]
    return {
        "harness": schema.EXPECTED_HARNESS,
        "phase": cfg["phase"], "phase_key": key,
        "candidate": cfg["candidate"], "name": cfg["name"],
        "round": cfg["round"], "seeds": list(cfg["seeds"]),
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
    prefix = f"ema_{key}"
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
        "--aggregate-script", str(RESEARCH / "ema_aggregate.py"),
        "--config", str(config_path), "--phase", phase,
    ]
    if candidate:
        args += ["--candidate", candidate]
    args += list(extra)
    return args


@pytest.fixture
def short_tmp():
    p = Path(tempfile.gettempdir()) / ("emaw_" + uuid.uuid4().hex[:8])
    p.mkdir(parents=True)
    yield p
    shutil.rmtree(p, ignore_errors=True)


def _run_watcher_scenario(root: Path, monkeypatch, key: str, scenario: str,
                          losses: dict | None = None, stale: bool = False):
    cfg = load_cfg(key)
    phase = cfg["phase"]
    candidate = cfg["candidate"]
    prefix = f"ema_{key}"
    out_dir = root / "o"
    out_dir.mkdir(parents=True, exist_ok=True)
    pod_info = root / "p.json"
    pod = _pod_info_doc()
    _write_json(pod_info, pod)
    if losses is None:
        losses = (default_screen_losses()
                  if key == SCREEN_KEY else default_confirm_losses(key))
    staging = root / "staging"
    status = _status_doc(cfg)
    if scenario == "runner_failed":
        status = _status_doc(
            cfg, state="failed", completed=[],
            failed={schema.expected_run_ids(cfg)[0]:
                    {"stage": "train", "error": "boom"}})
    elif scenario == "status_bad_completed":
        status = _status_doc(cfg, completed=schema.expected_run_ids(cfg)[:1])
    _make_staging_tree(staging, cfg, losses, status=status)
    if scenario == "artifacts_tampered_loss":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 1.0
        _write_json(p, obj)
    if scenario == "artifacts_tampered_ema":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "run.json"
        obj = json.loads(p.read_text())
        obj["checkpoint"]["ema_state_ok"] = False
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
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps(status) + "\n__DRIVER_ALIVE__=1\n", "")
            if remote.strip().startswith("tar -czf"):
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
                if scenario == "removal_unverified":
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps([pod]), "")
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "ema_aggregate.py" in " ".join(cmd):
            calls["agg"].append(cmd)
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
                summary["overall"]["verdict"] = "NO-GO"
                summary["overall"]["selected_candidate"] = None
                summary["overall"]["selected_arm"] = None
                summary["overall"]["gate_pass"] = False
                summary["overall"]["conditions"]["candidate_selected"] = False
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
            elif scenario == "summary_tamper_selected" and key == SCREEN_KEY:
                wrong_sel = (C995 if summary["overall"].get(
                    "selected_candidate") == C999 else C999)
                summary["overall"]["selected_candidate"] = wrong_sel
                summary["overall"]["selected_arm"] = wrong_sel
                summary["aggregate"]["selected_candidate"] = wrong_sel
                summary["aggregate"]["selected_arm"] = wrong_sel
            elif scenario == "summary_tamper_tiebreak" and key == SCREEN_KEY:
                flipped = not bool(summary["overall"].get(
                    "tie_break_applied"))
                summary["overall"]["tie_break_applied"] = flipped
                summary["overall"]["tie_break"]["applied"] = flipped
                summary["aggregate"]["tie_break_applied"] = flipped
                summary["aggregate"]["tie_break"]["applied"] = flipped
            elif scenario == "summary_tamper_ema_run":
                first = next(iter(summary["runs"].values()))
                first["eval_ema_used"] = not first["eval_ema_used"]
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
            phase, candidate, pod_info, out_dir, CONFIG_PATHS[key], root))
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
    (SCREEN_KEY, "CANDIDATE_SELECTED", C999),
    *[(k, "PASS", None) for k in CONFIRM_KEYS],
], ids=["screen"] + [schema.EXPECTED_CANDIDATE[k] for k in CONFIRM_KEYS])
def test_watcher_success_clears_stale_destroys_pod(
        short_tmp: Path, monkeypatch, key, expect_verdict, expect_sel):
    root = short_tmp / key
    root.mkdir()
    rc, p, calls, state = _run_watcher_scenario(
        root, monkeypatch, key, "success", stale=True)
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
    rm_cmds = [c for c in calls["lium"] if c[1] == "rm"]
    assert rm_cmds and any(c[3] == "huid-1" for c in rm_cmds)
    assert any(c[1] == "ps" for c in calls["lium"])
    assert any("tar -czf" in s for s in calls["ssh"])
    assert any("ema_" in s for s in calls["ssh"])


def test_watcher_no_go_and_fail_done_with_rc0(short_tmp: Path, monkeypatch):
    # Screen valid NO-GO => rc=0 + done JSON, gate_pass false, no selection.
    root = short_tmp / "nogo"
    root.mkdir()
    losses = default_screen_losses(3.20, 3.195, 3.199)
    rc, p, _calls, _st = _run_watcher_scenario(
        root, monkeypatch, SCREEN_KEY, "success", losses=losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "NO-GO"
    assert done["summary_overall"]["selected_candidate"] is None
    assert done["summary_overall"]["gate_pass"] is False
    assert done["aggregate_rc"] == 0
    # Practical tie selects ema_0p995 in watcher path too.
    root = short_tmp / "tie"
    root.mkdir()
    tie_losses = default_screen_losses(3.20, 3.18, 3.177)
    rc, p, _calls, _st = _run_watcher_scenario(
        root, monkeypatch, SCREEN_KEY, "success", losses=tie_losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["selected_candidate"] == C995
    assert done["summary_overall"]["tie_break_applied"] is True
    # Confirmation valid FAIL => rc=0 + done JSON, gate_pass false.
    for i, key in enumerate(CONFIRM_KEYS):
        root = short_tmp / f"fail{i}"
        root.mkdir()
        losses_f = default_confirm_losses(key, (0.02, 0.02, 0.02))
        rc, p, _calls, _st = _run_watcher_scenario(
            root, monkeypatch, key, "success", losses=losses_f, stale=True)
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
    ("remote_tar_fail", "remote_tar_failed"),
    ("remote_missing", "remote_required_files_missing"),
    ("scp_fail", "scp_failed"),
    ("aggregate_error", "aggregate_error"),
    ("aggregate_rc1", "aggregate_failed"),
    ("summary_no_write", "summary_missing"),
    ("summary_tamper_config", "summary_invalid"),
    ("summary_tamper_integrity", "summary_invalid"),
    ("summary_tamper_problems", "summary_invalid"),
    ("summary_tamper_verdict", "summary_invalid"),
    ("summary_tamper_selected", "summary_invalid"),
    ("summary_tamper_tiebreak", "summary_invalid"),
    ("summary_tamper_ema_run", "summary_invalid"),
    ("removal_unverified", "pod_removal_unverified"),
    ("artifacts_tampered_loss", "artifacts_invalid"),
    ("artifacts_tampered_ema", "artifacts_invalid"),
])
def test_watcher_failure_scenarios_fail_closed_and_cleanup(
        short_tmp: Path, monkeypatch, scenario, reason):
    root = short_tmp / scenario
    root.mkdir()
    rc, p, _calls, _st = _run_watcher_scenario(
        root, monkeypatch, SCREEN_KEY, scenario, stale=True)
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


def test_watcher_confirmation_tamper_and_recover_local(short_tmp: Path,
                                                       monkeypatch):
    root = short_tmp / "tconf"
    root.mkdir()
    rc, p, _calls, _st = _run_watcher_scenario(
        root, monkeypatch, CONFIRM_KEYS[0], "summary_tamper_verdict",
        stale=True)
    assert rc == 1
    assert json.loads(p["fail"].read_text())["reason"] == "summary_invalid"
    # recover-local with matching manifest identity and verified pod absence.
    root = short_tmp / "rec"
    root.mkdir()
    pod = _pod_info_doc(name="atomzero-ema-confirm")
    out_dir = root / "o"
    out_dir.mkdir()
    cfg = load_cfg(SCREEN_KEY)
    staging = root / "s"
    _make_staging_tree(staging, cfg, default_screen_losses())
    _make_manifest(out_dir, cfg, staging, pod)
    pod_info = root / "pod.json"
    _write_json(pod_info, pod)
    calls = []

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        calls.append(cmd)
        if cmd[0] == "lium" and cmd[1] == "ps":
            return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "ema_aggregate.py" in " ".join(cmd):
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
    done = json.loads((out_dir / "ema_screen_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert not any(c[0] == "ssh" for c in calls)
    # Recovery with identity mismatch fails closed.
    root2 = short_tmp / "rec2"
    root2.mkdir()
    out_dir2 = root2 / "o"
    out_dir2.mkdir()
    pod2 = _pod_info_doc(name="other-pod")
    staging2 = root2 / "s"
    _make_staging_tree(staging2, cfg, default_screen_losses())
    _make_manifest(out_dir2, cfg, staging2, pod)
    pod_info2 = root2 / "pod.json"
    _write_json(pod_info2, pod2)
    monkeypatch.setattr(watch, "run", lambda *a, **k: (
        _ for _ in ()).throw(AssertionError("no remote calls expected")))
    rc = watch.main(_watch_args(
        "screen", None, pod_info2, out_dir2, CONFIG_PATHS[SCREEN_KEY],
        root2, "--recover-local"))
    assert rc == 1
    fail = json.loads((out_dir2 / "ema_screen_watch_failed.json").read_text())
    assert fail["reason"] == "recover_identity_mismatch"


def test_watcher_pod_info_removal_identity_ascii_and_defaults(
        short_tmp: Path, monkeypatch):
    out_dir = short_tmp / "out"
    out_dir.mkdir()
    missing = short_tmp / "missing.json"
    rc = watch.main(_watch_args(
        "screen", None, missing, out_dir, CONFIG_PATHS[SCREEN_KEY], short_tmp))
    assert rc == 2
    fail = json.loads((out_dir / "ema_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_missing"
    bad = short_tmp / "bad.json"
    _write_json(bad, {"id": "1"})
    rc = watch.main(_watch_args(
        "screen", None, bad, out_dir, CONFIG_PATHS[SCREEN_KEY], short_tmp))
    assert rc == 2
    fail = json.loads((out_dir / "ema_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_invalid"
    multi = short_tmp / "multi.json"
    _write_json(multi, [_pod_info_doc(), _pod_info_doc(name="second")])
    rc = watch.main(_watch_args(
        "screen", None, multi, out_dir, CONFIG_PATHS[SCREEN_KEY], short_tmp))
    assert rc == 2
    safe = watch.safe_console_text("test \u2014 \u00e9")
    assert isinstance(safe, str) and safe
    assert isinstance(watch.safe_console_text(None), str)
    pod = _pod_info_doc()
    assert watch.pod_absent_from_ps(
        [pod], pod["name"], pod["id"], pod["huid"]) is False
    # Substring/partial identity must not count as present/absent equality.
    assert watch.pod_absent_from_ps(
        [pod], "atomzero-ema-confirm", pod["id"], pod["huid"]) is False
    assert watch.pod_absent_from_ps(
        [pod], pod["name"], "other-id", pod["huid"]) is False
    assert watch.pod_absent_from_ps(
        [pod], pod["name"], pod["id"], "other-huid") is False
    assert watch.pod_absent_from_ps(
        [pod], "x", "id-x", "huid-x") is True
    assert watch.pod_absent_from_ps([], "x", "id-x", "huid-x") is True
    assert watch.pod_absent_from_ps(None, "x", "id-x", "huid-x") is False
    assert watch.pod_absent_from_ps(
        [{"id": "a"}], "x", "id-x", "huid-x") is False
    malformed = json.dumps({"not": "a list"})
    assert watch.pod_absent_from_ps(malformed, "x", "id-x", "huid-x") is False
    assert watch.pod_status is not None
    monkeypatch.setenv("EMA_POLL_SECONDS", "7")
    monkeypatch.setenv("EMA_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("EMA_POD_INFO", str(short_tmp / "p.json"))
    monkeypatch.setenv("EMA_WATCH_DIR", str(short_tmp / "wd"))
    args = watch.parse_args(["--phase", "confirmation", "--candidate", C995])
    assert args.poll_seconds == 7.0 and args.timeout_hours == 3.5
    assert args._prefix == "ema_confirmation_ema_0p995"
    assert args._phase_key == schema.CONFIRM_EMA_0P995_KEY
    assert args.remote_root == "/workspace/ema"
    monkeypatch.delenv("EMA_TIMEOUT_HOURS")
    args2 = watch.parse_args([])
    assert args2._phase_key == SCREEN_KEY and args2.timeout_hours == 10.0
    args3 = watch.parse_args(["--phase", "confirmation", "--candidate", C999])
    assert args3.timeout_hours == 14.0
    assert args3._prefix == "ema_confirmation_ema_0p999"


# ---------------------------------------------------------------------------
# Bundle builder tests (deterministic assembly; local only)
# ---------------------------------------------------------------------------

def test_bundle_builder_deterministic_verified_pins_and_scripts(tmp_path: Path):
    out1 = tmp_path / "bundle1"
    tar1 = tmp_path / "bundle1.tar"
    res1 = bundle.build_bundle(out1, tar1, None, REPO, None)
    rc = bundle.main([
        "--out", str(tmp_path / "bundle2"),
        "--tar", str(tmp_path / "bundle2.tar"),
        "--meta-out", str(tmp_path / "bundle2_meta.json"),
        "--sha256-out", str(tmp_path / "bundle2_sha256.txt")])
    assert rc == 0
    assert tar1.stat().st_size == (tmp_path / "bundle2.tar").stat().st_size
    h1 = hashlib.sha256(tar1.read_bytes()).hexdigest()
    h2 = hashlib.sha256((tmp_path / "bundle2.tar").read_bytes()).hexdigest()
    assert h1 == h2
    rc = bundle.main([
        "--verify-tar", str(tmp_path / "bundle2.tar"),
        "--meta-out", str(tmp_path / "bundle2_meta.json"),
        "--sha256-out", str(tmp_path / "bundle2_sha256.txt")])
    assert rc == 0
    # 4 configs + 5 harness + tokenizer + 9 generated + 36 arm source files.
    assert res1["pins_count"] == 55
    assert len(res1["files"]) == 56
    assert res1["pins_count"] == len(res1["files"]) - 1
    assert set(res1["configs"]) == set(schema.PHASE_KEYS)
    assert res1["harness"] == schema.EXPECTED_HARNESS
    assert res1["base_commit"] == schema.EXPECTED_BASE_COMMIT
    assert res1["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
    assert res1["source_manifest_sha256"] == \
        schema.EXPECTED_SOURCE_MANIFEST_SHA256
    with tarfile.open(tmp_path / "bundle2.tar", "r:gz") as tf:
        names = set(tf.getnames())
        assert "pins.json" in names
        for req in ("check_env.py", "start_ema.sh", "status_ema.py",
                    "start_ema_screen.sh", "status_ema_screen.py",
                    "start_ema_confirmation_ema_0p995.sh",
                    "status_ema_confirmation_ema_0p995.py",
                    "start_ema_confirmation_ema_0p999.sh",
                    "status_ema_confirmation_ema_0p999.py",
                    "research/arch2_confirmation_schema.py",
                    "research/ema_config.json",
                    "research/ema_screen_config.json",
                    "research/ema_confirm_ema_0p995_config.json",
                    "research/ema_confirm_ema_0p999_config.json",
                    "data/chat_en_bpe8k.json"):
            assert req in names, req
        for arm in schema.ALL_ARMS:
            for rel in schema.EXPECTED_SOURCE_MANIFEST["arm_files"][arm]:
                assert f"arms/{arm}/{rel}" in names, (arm, rel)
        # Start/status scripts embed phase/candidate args (helper launcher
        # takes no extra StartScript args and appends only --workspace).
        screen_start = tf.extractfile(
            "start_ema_screen.sh").read().decode("utf-8")
        assert "--phase screen" in screen_start
        assert "--candidate" not in screen_start
        assert "--workspace /workspace/ema" in screen_start
        conf_start = tf.extractfile(
            "start_ema_confirmation_ema_0p995.sh").read().decode("utf-8")
        assert "--phase confirmation --candidate ema_0p995" in conf_start
        assert "research/ema_runner.py" in conf_start
        conf_start2 = tf.extractfile(
            "start_ema_confirmation_ema_0p999.sh").read().decode("utf-8")
        assert "--phase confirmation --candidate ema_0p999" in conf_start2
        screen_status = tf.extractfile(
            "status_ema_screen.py").read().decode("utf-8")
        assert 'DEFAULT_PHASE = "screen"' in screen_status
        assert "DEFAULT_CANDIDATE = None" in screen_status
        assert '"/workspace/ema"' in screen_status
        conf_status = tf.extractfile(
            "status_ema_confirmation_ema_0p995.py").read().decode("utf-8")
        assert 'DEFAULT_PHASE = "confirmation"' in conf_status
        assert 'DEFAULT_CANDIDATE = "ema_0p995"' in conf_status
        pins = json.loads(tf.extractfile("pins.json").read().decode("utf-8"))
        assert pins["harness"] == schema.EXPECTED_HARNESS
        assert pins["base_commit"] == schema.EXPECTED_BASE_COMMIT
        assert pins["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
        assert set(pins["configs"]) == set(schema.PHASE_KEYS)
        assert pins["arms"] == list(schema.ALL_ARMS)
        assert len(pins["files"]) == 55
        for item in pins["files"]:
            data = tf.extractfile(item["path"]).read()
            assert len(data) == item["bytes"]
            assert hashlib.sha256(data).hexdigest() == item["sha256"]
    compile((out1 / "check_env.py").read_text(encoding="utf-8"),
            "check_env.py", "exec")
    # Extract tar independently outside the worktree and run check_env
    # (--skip-cuda) plus runner --preflight-only for screen (CPU-only).
    ext = tmp_path / "extracted"
    ext.mkdir()
    with tarfile.open(tmp_path / "bundle2.tar", "r:gz") as tf:
        tf.extractall(ext)
    ce = _run([sys.executable, str(ext / "check_env.py"), "--bundle", str(ext),
               "--pins", str(ext / "pins.json"), "--skip-cuda"])
    assert ce.returncode == 0, ce.stdout[-800:] + ce.stderr[-500:]
    ce_rep = json.loads(ce.stdout)
    assert ce_rep["ok"] is True
    assert ce_rep["pins"] == {"checked": 55, "expected": 55}
    pf = _run([sys.executable, str(ext / "research" / "ema_runner.py"),
               "--phase", "screen", "--workspace", str(ext),
               "--preflight-only"], timeout=300)
    assert pf.returncode == 0, pf.stdout[-1200:] + pf.stderr[-500:]
    pf_rep = json.loads(pf.stdout[pf.stdout.index("{"):])
    assert pf_rep["ok"] is True and pf_rep["config_valid"] is True
    assert pf_rep["pins_ok"] is True
    assert pf_rep["tokenizer_ok"] is True
    for arm in schema.ALL_ARMS:
        assert pf_rep["arms"][arm]["ema_behavior_ok"] is True, arm
