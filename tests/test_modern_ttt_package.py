"""Tests for the pre-registered Modern+Muon + TTT residual stack
package on the confirmed Modern+Muon 63M backbone (two-phase screen + paired
confirmation, frozen configs/schema/runner/aggregate/watcher/bundle, CPU
architecture/params/trainer flags)."""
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

from research import build_modern_ttt_bundle as bundle
from research import modern_ttt_aggregate as agg
from research import modern_ttt_runner as runner
from research import modern_ttt_schema as schema
from research import modern_ttt_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
PREREG_DOC = REPO / "docs" / "MODERN_TTT_SCREEN_PREREG.md"
SCREEN_KEY = schema.SCREEN_KEY
C192_KEY = schema.CONFIRM_TTT_2L_KEY
C256_KEY = schema.CONFIRM_TTT_4L_KEY
SCREEN_SEED = 20270401
CONFIRM_SEEDS = [20270402, 20270403, 20270404]
CONTROL = schema.CONTROL_ARM
TTT_2L = schema.TTT_2L_ARM
TTT_4L = schema.TTT_4L_ARM
EXPECTED_PARAMS = {
    CONTROL: 63027047,
    TTT_2L: 63022463,
    TTT_4L: 63017879,
}
BASELINE_PARAMS = 63389184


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


def write_train_log(path: Path, cfg: dict, loss: float,
                    tok_s: float = 80000.0, wall: float = 5000.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        {"step": 20, "loss": round(loss + 0.4, 4), "lr": 0.0006,
         "tokens": 20 * 131072, "tok_s": tok_s, "elapsed_s": 30.0},
        {"step": int(cfg["recipe"]["steps"]),
         "loss": round(loss, 4), "lr": 0.0006,
         "tokens": schema.expected_tokens(cfg), "tok_s": tok_s,
         "elapsed_s": wall, "val_loss": round(loss, 4)},
    ]
    path.write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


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
        wall = 5000.0 if arm != TTT_2L else 4200.0
    if bpb is None:
        bpb = loss / math.log(2.0) * 0.77
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = 15000.0 if arm != TTT_2L else 13200.0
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
        "baseline_params": BASELINE_PARAMS,
        "checkpoint": {
            "step": 3052, "seen": 400031744, "params": expected_params,
            "config_matches_expected": True,
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(
                schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
            "base_lr": 0.0006,
            "warmup": 16,
            "total_steps": 3052,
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
    write_train_log(run_dir / "ckpt" / "train_log.jsonl", cfg, loss,
                    tok_s=tok_s, wall=wall)


def make_screen_artifacts(base: Path, losses: dict, **kw) -> Path:
    cfg = load_cfg(SCREEN_KEY)
    artifacts = base / "artifacts"
    if artifacts.exists():
        shutil.rmtree(artifacts)
    for (arm, seed), loss in losses.items():
        overrides = kw.get(arm, {})
        write_run_pair(cfg, artifacts, arm, seed, loss, **overrides)
    return artifacts


def default_screen_losses(control=3.20, ttt_2l=3.17, ttt_4l=3.195) -> dict:
    return {(CONTROL, SCREEN_SEED): control,
            (TTT_2L, SCREEN_SEED): ttt_2l,
            (TTT_4L, SCREEN_SEED): ttt_4l}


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
        assert cfg["source_manifest"]["commit"] == schema.EXPECTED_SOURCE_COMMIT
        assert cfg["runner"]["workspace"] == "/workspace/modernttt"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
        assert cfg["capacity_match"]["baseline_params"] == 63389184
        assert cfg["capacity_match"]["tolerance_pct"] == 1.0
    up_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    umbrella = json.loads(up_path.read_text(encoding="utf-8"))
    assert schema.validate_umbrella_config(umbrella, up_path.read_bytes()) == []
    assert umbrella["requested_seeds"] == {
        "screen": 20270320,
        "confirmation": [20270321, 20270322, 20270323],
    }
    assert umbrella["selected_seeds"] == {
        "screen": 20270401,
        "confirmation": [20270402, 20270403, 20270404],
    }
    assert umbrella["seed_scan"]["collisions_found"]
    assert "20270320" in " ".join(umbrella["seed_scan"]["collisions_found"])
    assert umbrella["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == {CONTROL, TTT_2L, TTT_4L}
    assert umbrella["arms"][CONTROL]["ttt_enabled"] is False
    assert umbrella["arms"][TTT_2L]["ttt_enabled"] is True
    assert umbrella["arms"][TTT_2L]["ttt_layers"] == [0, 4]
    assert umbrella["arms"][TTT_4L]["ttt_enabled"] is True
    assert umbrella["arms"][TTT_4L]["ttt_layers"] == [0, 2, 4, 6]
    # Old/reserved/requested-rejected seeds must not appear as config seeds.
    for cfg in (load_cfg(k) for k in schema.PHASE_KEYS):
        for bad in (20270115, 20270118, 20270119, 20270123, 20270126,
                    20261226, 20270320, 20270321, 20270322, 20270323,
                    20270324, 20270328):
            assert bad not in cfg["seeds"]
    # Confirmation configs are independent identical except candidate fields.
    c2 = load_cfg(C192_KEY); c2b = load_cfg(C192_KEY); c4 = load_cfg(C256_KEY)
    assert c2 == c2b
    assert c2["candidate"] == "ttt_2l" and c4["candidate"] == "ttt_4l"
    assert c2["phase_key"] == "confirmation_ttt_2l"
    assert c4["phase_key"] == "confirmation_ttt_4l"
    assert c2["arms"][TTT_2L]["model"]["ff"] == 1721
    assert c4["arms"][TTT_4L]["model"]["ff"] == 1394
    assert c2["arms"][CONTROL] == c4["arms"][CONTROL]


def test_confirmation_configs_identical_except_candidate_specific_fields():
    c2 = load_cfg(C192_KEY)
    c4 = load_cfg(C256_KEY)
    # Phase-wide frozen fields are identical.
    for key in ("schema_version", "harness", "round", "phase",
                "created_utc", "base_commit", "seed_scan", "seeds",
                "optimizer", "source_manifest", "corpus", "recipe",
                "eval", "resume", "runner", "budget"):
        assert c2[key] == c4[key], key
    # Both confirmation configs pair control then candidate per seed in
    # identical seed-major order and share the exact control arm spec.
    assert c2["arms"][CONTROL] == c4["arms"][CONTROL]
    assert c2["run_order"] == [
        {"arm": arm, "seed": seed} for seed in CONFIRM_SEEDS
        for arm in (CONTROL, TTT_2L)]
    assert c4["run_order"] == [
        {"arm": arm, "seed": seed} for seed in CONFIRM_SEEDS
        for arm in (CONTROL, TTT_4L)]
    # Candidate-specific fields differ only as expected.
    assert c2["candidate"] == "ttt_2l" and c4["candidate"] == "ttt_4l"
    assert c2["phase_key"] == "confirmation_ttt_2l"
    assert c4["phase_key"] == "confirmation_ttt_4l"
    assert c2["name"] != c4["name"] and c2["purpose"] != c4["purpose"]
    assert c2["capacity_match"]["candidate_arm"] == TTT_2L
    assert c4["capacity_match"]["candidate_arm"] == TTT_4L
    assert c2["capacity_match"]["expected_params"] == {
        CONTROL: 63027047, TTT_2L: 63022463}
    assert c4["capacity_match"]["expected_params"] == {
        CONTROL: 63027047, TTT_4L: 63017879}
    assert c2["arms"][TTT_2L]["model"]["ff"] == 1721
    assert c4["arms"][TTT_4L]["model"]["ff"] == 1394
    assert c2["arms"][TTT_2L]["expected_config_subset"]["ttt"]["layers"] == \
        [0, 4]
    assert c4["arms"][TTT_4L]["expected_config_subset"]["ttt"]["layers"] == \
        [0, 2, 4, 6]
    assert "--ttt-layers" in c2["arms"][TTT_2L]["cli_args"]
    assert "--ttt-every" in c4["arms"][TTT_4L]["cli_args"]
    assert c2["decision"]["candidate_arm"] == TTT_2L
    assert c4["decision"]["candidate_arm"] == TTT_4L
    # Hashing / schema identity is independently pinned for both configs.
    assert schema.EXPECTED_CONFIG_LF_SHA256[C192_KEY] != \
        schema.EXPECTED_CONFIG_LF_SHA256[C256_KEY]
    for key in (C192_KEY, C256_KEY):
        assert schema.validate_config(load_cfg(key)) == []


def test_runner_preflight_model_check_catches_param_tamper():
    cfg = load_cfg(SCREEN_KEY)
    arm = copy.deepcopy(cfg["arms"][CONTROL])
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(REPO), str(REPO / "src")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    probs, info = runner.check_model_construction(REPO, env, CONTROL, arm)
    assert probs == [] and info["params"] == 63027047
    assert info["config_match"] is True
    bad = copy.deepcopy(arm)
    bad["expected_params"] = 63027047 - 1
    probs, info = runner.check_model_construction(REPO, env, CONTROL, bad)
    assert probs and any("constructed params" in p for p in probs)
    bad_cfg = copy.deepcopy(arm)
    bad_cfg["expected_config_subset"]["ttt"] = {"enabled": True}
    probs, info = runner.check_model_construction(REPO, env, CONTROL, bad_cfg)
    assert probs and info["config_match"] is False


def test_config_validation_rejects_tampering():
    cfg = load_cfg(SCREEN_KEY)
    assert schema.validate_config(cfg) == []
    cases = []
    c = copy.deepcopy(cfg); c["seeds"] = [20270320]; cases.append(c)
    c = copy.deepcopy(cfg); c["seeds"] = [20270119]; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["screen_threshold_nats"] = -0.02; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_threshold_nats"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_choice"] = "ttt_4l"; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_go_if_neither_passes"] = False; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_claim"] = "a release claim"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][TTT_2L]["expected_params"] = 63027047; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][TTT_2L]["model"]["ff"] = 1722; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][TTT_2L]["cli_args"].remove("--memory-module"); cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][TTT_2L]["expected_config_subset"]["ttt"]["layers"] = [0, 2]; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["expected_config_subset"]["ttt"] = {"enabled": True}; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["expected_config_subset"]["modern_block"] = False; cases.append(c)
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
    c = copy.deepcopy(cfg); c["seed_scan"]["selected_screen_seed"] = 20270320; cases.append(c)
    c = copy.deepcopy(cfg); c["source_manifest"]["commit"] = "0" * 40; cases.append(c)
    for bad in cases:
        assert schema.validate_config(bad), "expected validation failure"
    for key in (C192_KEY, C256_KEY):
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
        bad["decision"]["candidate"] = "ttt_2l" if cfgc["candidate"] == "ttt_4l" else "ttt_4l"
        assert schema.validate_config(bad)


def test_umbrella_validation_rejects_tampering():
    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    cfg = json.loads(raw)
    assert schema.validate_umbrella_config(cfg, raw) == []
    bad = copy.deepcopy(cfg); bad["phases"][SCREEN_KEY]["seeds"] = [20270119]
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][TTT_2L]["expected_params"] = 63027047
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][TTT_4L]["ttt_layers"] = [0, 4]
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["selected_seeds"]["screen"] = 20270320
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["requested_seeds"]["screen"] = 20270401
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["source_commit"] = "0" * 40
    assert schema.validate_umbrella_config(bad)
    assert schema.validate_umbrella_config(cfg, raw + b" ")


# ---------------------------------------------------------------------------
# CPU architecture, params, trainer args, integration
# ---------------------------------------------------------------------------

def _mainline_model(arm: str):
    from atomzero.transformer import TransformerLM
    cfg = load_cfg(SCREEN_KEY)
    spec = cfg["arms"][arm]
    model_cfg = spec["model"]
    sub = spec["expected_config_subset"]
    kw = {}
    ttt = sub["ttt"]
    if ttt.get("enabled"):
        kw.update(
            memory_module="ttt", ttt_layers=list(ttt["layers"]),
            ttt_mode=ttt["mode"], ttt_chunk=ttt["chunk"],
            ttt_heads=ttt["heads"], ttt_eps=ttt["eps"],
            ttt_learnable_init=ttt["learnable_init"])
    return TransformerLM(
        8192, model_cfg["dim"], model_cfg["layers"], model_cfg["heads"],
        model_cfg["ff"], max_seq=512, causal_sdpa=True,
        modern_block=True, **kw)


def test_cpu_exact_params_schedules_and_capacity():
    from atomzero.ttt_memory import TTTLinearMemory
    assert EXPECTED_PARAMS == {
        CONTROL: 63027047, TTT_2L: 63022463, TTT_4L: 63017879}
    assert BASELINE_PARAMS == 63389184
    for arm in (CONTROL, TTT_2L, TTT_4L):
        torch.manual_seed(0)
        model = _mainline_model(arm)
        params = sum(p.numel() for p in model.parameters())
        assert params == EXPECTED_PARAMS[arm]
        spec = load_cfg(SCREEN_KEY)["arms"][arm]
        assert model.ff == spec["model"]["ff"]
        assert model.config_dict() == spec["expected_config_subset"]
        assert spec["expected_params"] == params
        assert abs((params - BASELINE_PARAMS) / BASELINE_PARAMS * 100.0) <= 1.0
        if arm == CONTROL:
            assert model.config_dict()["ttt"] == {"enabled": False}
            assert not any(".ttt." in k for k in model.state_dict())
            assert all(b.ttt is None for b in model.blocks)
        else:
            layers = [0, 4] if arm == TTT_2L else [0, 2, 4, 6]
            assert model.config_dict()["ttt"]["enabled"] is True
            assert model.config_dict()["ttt"]["layers"] == layers
            assert model.config_dict()["ttt"]["mode"] == "residual"
            assert model.config_dict()["ttt"]["chunk"] == 32
            assert model.config_dict()["ttt"]["heads"] == 12
            assert model.config_dict()["ttt"]["eps"] == 1e-6
            assert model.config_dict()["ttt"]["learnable_init"] is True
            branch_params = 0
            active = []
            for idx, block in enumerate(model.blocks):
                if idx in layers:
                    branch = block.ttt
                    assert isinstance(branch, TTTLinearMemory)
                    assert branch.heads == 12 and branch.head_dim == 64
                    assert branch.chunk_size == 32
                    assert branch.init_state.shape == (12, 64, 64)
                    branch_params += sum(p.numel()
                                         for p in branch.parameters())
                    active.append(idx)
                else:
                    assert block.ttt is None
            assert active == layers
            assert branch_params == len(layers) * 3011340
            assert spec["documented_defaults"]["params_added_by_ttt"] == \
                len(layers) * 3011340
        del model
    per_layer = (5 * 768 * 768 + 768 * 12 + 12 + 768 + 4 * 768
                 + 12 * 64 * 64)
    assert per_layer == 3011340
    assert EXPECTED_PARAMS[CONTROL] - BASELINE_PARAMS == -362137
    assert EXPECTED_PARAMS[TTT_2L] - EXPECTED_PARAMS[CONTROL] == -4584
    assert EXPECTED_PARAMS[TTT_4L] - EXPECTED_PARAMS[CONTROL] == -9168
    assert EXPECTED_PARAMS[TTT_2L] - BASELINE_PARAMS == -366721
    assert EXPECTED_PARAMS[TTT_4L] - BASELINE_PARAMS == -371305
    for n_layers, ff, delta in ((2, 1721, -4584), (4, 1394, -9168)):
        assert 2048 - ff in (327, 654)
        assert n_layers * per_layer + 24 * 768 * (ff - 2048) == delta


def test_trunk_init_rng_parity_same_geometry_tiny():
    from atomzero.transformer import TransformerLM
    kwargs = dict(vocab=64, dim=64, layers=3, heads=4, ff=128,
                  max_seq=16, causal_sdpa=True, modern_block=True)
    torch.manual_seed(99)
    control = TransformerLM(**kwargs)
    rng_c = torch.get_rng_state().clone()
    torch.manual_seed(99)
    ttt = TransformerLM(
        memory_module="ttt", ttt_layers=[0, 2], ttt_mode="residual",
        ttt_chunk=4, ttt_heads=4, **kwargs)
    rng_t = torch.get_rng_state().clone()
    assert torch.equal(rng_c, rng_t)
    cs = control.state_dict(); ts = ttt.state_dict()
    for key, val in cs.items():
        assert key in ts and torch.equal(ts[key], val), key
    extra = set(ts) - set(cs)
    assert extra and all(".ttt." in k for k in extra)
    x = torch.randint(0, 64, (2, 12), generator=torch.Generator().manual_seed(5))
    control.eval(); ttt.eval()
    with torch.no_grad():
        assert not torch.equal(control(x), ttt(x))  # TTT branch is active at init
    del control, ttt


def test_trainer_flags_and_config_semantics():
    from research.train_dense_lm import build_parser, _ttt_kwargs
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
    ttt_2l_flags = [
        "--memory-module", "ttt", "--ttt-layers", "0,4",
        "--ttt-mode", "residual", "--ttt-chunk", "32",
        "--ttt-heads", "12",
    ]
    ttt_4l_flags = [
        "--memory-module", "ttt", "--ttt-every", "2",
        "--ttt-mode", "residual", "--ttt-chunk", "32",
        "--ttt-heads", "12",
    ]
    expected_cli = {
        CONTROL: ["--modern-block"] + muon_flags,
        TTT_2L: ["--modern-block"] + ttt_2l_flags + muon_flags,
        TTT_4L: ["--modern-block"] + ttt_4l_flags + muon_flags,
    }
    assert schema.EXPECTED_OPTIMIZER["muon_lr"] == 0.02
    cfg = load_cfg(SCREEN_KEY)
    for arm, cli in expected_cli.items():
        arm_cfg = cfg["arms"][arm]
        assert arm_cfg["cli_args"] == cli
        args = build_parser().parse_args(
            base_flags + ["--ff", str(arm_cfg["model"]["ff"])] + cli)
        assert args.optimizer == "muon"
        assert args.modern_block is True
        assert args.muon_lr == 0.02 and args.muon_momentum == 0.95
        assert args.muon_ns_steps == 5 and args.muon_wd == 0.1
        assert args.muon_scale == "standard"
        assert not args.muon_no_nesterov
        if arm == CONTROL:
            assert args.memory_module == "none"
            assert args.ttt_layers == "" and args.ttt_every == 0
        elif arm == TTT_2L:
            assert args.memory_module == "ttt"
            assert args.ttt_layers == "0,4" and args.ttt_every == 0
            assert args.ttt_mode == "residual"
            assert args.ttt_chunk == 32 and args.ttt_heads == 12
        else:
            assert args.memory_module == "ttt"
            assert args.ttt_layers == "" and args.ttt_every == 2
            assert args.ttt_mode == "residual"
            assert args.ttt_chunk == 32 and args.ttt_heads == 12
        torch.manual_seed(0)
        model = TransformerLM(
            8192, 768, 8, 12, args.ff, max_seq=args.seq,
            causal_sdpa=args.causal_sdpa, modern_block=args.modern_block,
            **_ttt_kwargs(args))
        arch = model.config_dict()
        assert arch == arm_cfg["expected_config_subset"]
        assert sum(p.numel() for p in model.parameters()) == \
            EXPECTED_PARAMS[arm]
        del model
    for key in (SCREEN_KEY, C192_KEY, C256_KEY):
        c = load_cfg(key)
        assert c["recipe"]["steps"] == 3052
        assert c["eval"]["windows"] == 64
        assert c["corpus"]["shard_sha256"] == (
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")
        assert c["optimizer"] == {**schema.EXPECTED_OPTIMIZER,
                                  "note": c["optimizer"]["note"]}
        assert c["budget"]["ttl_hours"] == (
            12.0 if key == SCREEN_KEY else 18.0)
        assert c["budget"]["spend_cap_usd"] == (
            4.5 if key == SCREEN_KEY else 8.0)
        assert c["source_manifest"]["commit"] == schema.EXPECTED_SOURCE_COMMIT
        for arm in c["arms"]:
            assert c["arms"][arm]["cli_args"][-len(muon_flags):] == muon_flags
            assert "--modern-block" in c["arms"][arm]["cli_args"]
            if arm == CONTROL:
                assert "--memory-module" not in c["arms"][arm]["cli_args"]
                assert "--ttt-layers" not in c["arms"][arm]["cli_args"]
                assert "--ttt-every" not in c["arms"][arm]["cli_args"]
            elif arm == TTT_2L:
                assert "--memory-module" in c["arms"][arm]["cli_args"]
                assert "--ttt-layers" in c["arms"][arm]["cli_args"]
                assert "0,4" in c["arms"][arm]["cli_args"]
                assert "--ttt-every" not in c["arms"][arm]["cli_args"]
            else:
                assert "--memory-module" in c["arms"][arm]["cli_args"]
                assert "--ttt-every" in c["arms"][arm]["cli_args"]
                assert "2" in c["arms"][arm]["cli_args"]
                assert "--ttt-layers" not in c["arms"][arm]["cli_args"]


def test_tiny_cpu_forward_backward_finite_all_arms():
    from atomzero.transformer import TransformerLM
    from research.train_dense_lm import forward_checkpointed
    specs = {
        CONTROL: dict(),
        TTT_2L: dict(memory_module="ttt", ttt_layers=[0],
                     ttt_mode="residual", ttt_chunk=4, ttt_heads=4),
        TTT_4L: dict(memory_module="ttt", ttt_layers=[0, 1],
                     ttt_mode="residual", ttt_chunk=4, ttt_heads=4),
    }
    for arm, kw in specs.items():
        torch.manual_seed(7)
        model = TransformerLM(
            96, 64, 2, 4, 128, max_seq=32, causal_sdpa=True,
            modern_block=True, **kw)
        x = torch.randint(0, 96, (2, 17))
        logits = model(x)
        assert logits.shape == (2, 17, 96)
        assert torch.isfinite(logits).all()
        loss = logits.float().pow(2).mean()
        loss.backward()
        grads = [p.grad for p in model.parameters() if p.grad is not None]
        assert grads and all(torch.isfinite(g).all() for g in grads)
        assert any(float(g.abs().sum()) > 0 for g in grads)
        model.eval()
        with torch.no_grad():
            assert torch.equal(logits, forward_checkpointed(model, x))
        del model


def test_full_63m_tiny_batch_cpu_forward_all_arms():
    for arm in (CONTROL, TTT_2L, TTT_4L):
        torch.manual_seed(0)
        model = _mainline_model(arm).eval()
        gen = torch.Generator().manual_seed(11)
        x = torch.randint(0, 8192, (1, 8), generator=gen)
        with torch.no_grad():
            logits = model(x)
        assert logits.shape == (1, 8, 8192)
        assert torch.isfinite(logits).all()
        assert float(logits.abs().sum()) > 0.0
        del model, logits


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
    assert s["overall"]["conditions"]["ttt_2l_passed"] is False
    assert s["overall"]["conditions"]["ttt_4l_passed"] is False
    assert s["aggregate"]["candidates"]["ttt_2l"]["delta_vs_control_nats"] == \
        pytest.approx(3.195 - 3.20)
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True

    # One pass: ttt_2l passes, ttt_4l fails.
    art = make_screen_artifacts(
        tmp_path / "one50", default_screen_losses(3.20, 3.18, 3.195))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "one50.json")
    assert rc == 0 and s["integrity_ok"]
    assert s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["gate_pass"] is True
    assert s["overall"]["selected_candidate"] == "ttt_2l"
    assert s["overall"]["selected_arm"] == TTT_2L
    assert s["overall"]["tie_break_applied"] is False

    # One pass: ttt_4l passes, ttt_2l fails.
    art = make_screen_artifacts(
        tmp_path / "oneef", default_screen_losses(3.20, 3.195, 3.18))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "oneef.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "ttt_4l"
    assert s["overall"]["selected_arm"] == TTT_4L
    assert s["overall"]["tie_break_applied"] is False

    # Both pass: clear lower loss (diff 0.02 > 0.005) -> ttt_4l.
    art = make_screen_artifacts(
        tmp_path / "both_low", default_screen_losses(3.20, 3.15, 3.13))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_low.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "ttt_4l"
    assert s["overall"]["tie_break_applied"] is False
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.02)

    # Both pass: |diff| == 0.005 exactly -> tie-break chooses ttt_2l.
    art = make_screen_artifacts(
        tmp_path / "both_tie", default_screen_losses(3.20, 3.15, 3.145))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "ttt_2l"
    assert s["overall"]["tie_break_applied"] is True
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.005)
    assert "tie-break" in s["overall"]["selection_reason"]

    # Both pass: 0.0049 diff (<= 0.005) -> ttt_2l even though ttt_4l lower.
    art = make_screen_artifacts(
        tmp_path / "both_tie2", default_screen_losses(3.20, 3.15, 3.1451))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie2.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "ttt_2l"
    assert s["overall"]["tie_break_applied"] is True

    # Both pass: diff just above 0.005 -> lower loss ttt_4l.
    art = make_screen_artifacts(
        tmp_path / "both_above", default_screen_losses(3.20, 3.15, 3.1449))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_above.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "ttt_4l"
    assert s["overall"]["tie_break_applied"] is False


def test_screen_threshold_boundary_1e12(tmp_path: Path):
    # Exact -0.01 boundary passes (float tolerance only lets exact boundary).
    control = 3.20
    exact = control - 0.01
    art = make_screen_artifacts(
        tmp_path / "exact", default_screen_losses(control, exact, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "exact.json")
    assert rc == 0 and s["overall"]["conditions"]["ttt_2l_passed"] is True
    assert s["overall"]["selected_candidate"] == "ttt_2l"

    # Inside tolerance (delta slightly above -0.01 by < 1e-12) passes.
    inside = control - 0.01 + 0.5e-12
    art = make_screen_artifacts(
        tmp_path / "inside", default_screen_losses(control, inside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "inside.json")
    assert rc == 0 and s["overall"]["conditions"]["ttt_2l_passed"] is True

    # Outside tolerance (delta above -0.01 by 2e-12) fails threshold.
    outside = control - 0.01 + 2e-12
    art = make_screen_artifacts(
        tmp_path / "outside", default_screen_losses(control, outside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "outside.json")
    assert rc == 0 and s["overall"]["conditions"]["ttt_2l_passed"] is False
    assert s["overall"]["verdict"] == "NO-GO"

    # Both candidates exact boundary pass -> tie selected ttt_2l.
    art = make_screen_artifacts(
        tmp_path / "both_exact", default_screen_losses(control, exact, exact))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "both_exact.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "ttt_2l"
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
    d50_id = schema.run_id_for(TTT_2L, SCREEN_SEED)
    early_id = schema.run_id_for(TTT_4L, SCREEN_SEED)

    expect_no_data(base, "missing_run",
                   lambda d: shutil.rmtree(d / early_id))
    expect_no_data(base, "missing_eval",
                   lambda d: (d / d50_id / "eval.json").unlink())
    expect_no_data(base, "extra_wrong_seed_dir",
                   lambda d: (d / f"{CONTROL}_s20270119").mkdir())
    expect_no_data(base, "extra_arm_dir",
                   lambda d: (d / f"rogue_arm_s{SCREEN_SEED}").mkdir())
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
                       load_cfg(SCREEN_KEY), d, TTT_2L, SCREEN_SEED, 3.17,
                       duplicate_run_key="seed"))
    expect_no_data(base, "duplicate_eval_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, TTT_2L, SCREEN_SEED, 3.17,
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
            ("phase_key", C192_KEY), ("candidate", "ttt_4l"),
            ("round", "bad"), ("name", "bad"), ("run_id", "bad"),
            ("arm", CONTROL), ("seed", SCREEN_SEED + 1), ("run_index", 1),
            ("tokens", 1), ("steps", 3051), ("params", 63027047),
            ("params_expected", 63027047), ("baseline_params", 1),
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
            ("eval_params", lambda e: e.__setitem__("params", 63027047)),
            ("eval_ppl", lambda e: e.__setitem__("ppl", 0)),
            ("eval_bpb", lambda e: e.__setitem__("bpb", -1.0)),
            ("eval_config_modern_off", lambda e: e["config"].__setitem__(
                "modern_block", False)),
            ("eval_config_rope_off", lambda e: e["config"].__setitem__(
                "rope", False)),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff", 1394)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.75)),
            ("eval_config_ttt_layers", lambda e: e["config"]["ttt"].__setitem__(
                "layers", [0, 2])),
            ("eval_config_ttt_off", lambda e: e["config"]["ttt"].__setitem__(
                "enabled", False)),
            ("eval_config_ttt_missing", lambda e: e["config"]["ttt"].pop(
                "layers")),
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
    expect_no_data(base, "tamper_cmd_ff", cmd_replace("--ff", "1394"))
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
        obj["architecture_config"]["ttt"]["layers"] = [0, 2]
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


def test_checkpoint_optimizer_metadata_fail_closed_schema_and_aggregate(
        tmp_path: Path):
    base = tmp_path / "base"
    art = make_screen_artifacts(base, default_screen_losses())
    rid = schema.run_id_for(TTT_2L, SCREEN_SEED)
    cfg = load_cfg(SCREEN_KEY)
    run_path = art / rid / "run.json"
    run_obj = json.loads(run_path.read_text())
    rec = schema.validate_run_artifacts(cfg, TTT_2L, SCREEN_SEED, art / rid)
    assert rec["valid"], rec["problems"]

    def check_mutation(name: str, mutator) -> None:
        obj = copy.deepcopy(run_obj)
        mutator(obj["checkpoint"])
        _write_json(run_path, obj)
        bad = schema.validate_run_artifacts(cfg, TTT_2L, SCREEN_SEED, art / rid)
        assert not bad["valid"], name
        assert any("checkpoint" in p for p in bad["problems"]), (name, bad)
        _write_json(run_path, run_obj)

    cases = [
        ("missing_optimizer_name",
         lambda c: c.pop("optimizer_name")),
        ("wrong_optimizer_name",
         lambda c: c.__setitem__("optimizer_name", "adamw")),
        ("missing_optimizer_config",
         lambda c: c.pop("optimizer_config")),
        ("optimizer_config_not_object",
         lambda c: c.__setitem__("optimizer_config", [])),
        ("optimizer_config_extra_field",
         lambda c: c["optimizer_config"].__setitem__("extra", 1)),
        ("optimizer_config_missing_muon_lr",
         lambda c: c["optimizer_config"].pop("muon_lr")),
        ("optimizer_config_muon_lr",
         lambda c: c["optimizer_config"].__setitem__("muon_lr", 0.01)),
        ("optimizer_config_muon_momentum",
         lambda c: c["optimizer_config"].__setitem__(
             "muon_momentum", 0.9)),
        ("optimizer_config_muon_ns_steps",
         lambda c: c["optimizer_config"].__setitem__("muon_ns_steps", 4)),
        ("optimizer_config_nesterov_false",
         lambda c: c["optimizer_config"].__setitem__("muon_nesterov", False)),
        ("optimizer_config_muon_wd",
         lambda c: c["optimizer_config"].__setitem__("muon_wd", 0.0)),
        ("optimizer_config_muon_scale",
         lambda c: c["optimizer_config"].__setitem__("muon_scale", "rms")),
        ("optimizer_config_adamw_betas",
         lambda c: c["optimizer_config"].__setitem__("betas", [0.9, 0.99])),
        ("optimizer_config_adamw_eps",
         lambda c: c["optimizer_config"].__setitem__("eps", 1e-6)),
        ("optimizer_config_adamw_wd",
         lambda c: c["optimizer_config"].__setitem__("weight_decay", 0.0)),
        ("base_lr_wrong", lambda c: c.__setitem__("base_lr", 0.001)),
        ("base_lr_missing", lambda c: c.pop("base_lr")),
        ("warmup_wrong", lambda c: c.__setitem__("warmup", 20)),
        ("warmup_missing", lambda c: c.pop("warmup")),
        ("total_steps_wrong", lambda c: c.__setitem__("total_steps", 3051)),
        ("total_steps_missing", lambda c: c.pop("total_steps")),
        ("checkpoint_extra_field", lambda c: c.__setitem__("extra", True)),
        ("checkpoint_params_wrong", lambda c: c.__setitem__("params", 63027047)),
    ]
    for name, mut in cases:
        check_mutation(name, mut)

    # Aggregate must also fail closed (NO-DATA) on a bad optimizer field.
    art_bad = tmp_path / "bad_art"
    shutil.copytree(art, art_bad)
    bad_obj = copy.deepcopy(run_obj)
    bad_obj["checkpoint"]["optimizer_config"]["muon_nesterov"] = False
    _write_json(art_bad / rid / "run.json", bad_obj)
    rc, summary, probs = run_agg(art_bad, SCREEN_KEY,
                                 tmp_path / "bad_opt_summary.json")
    assert rc == 1 and summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert probs


def test_training_log_evidence_validated_across_schema_runner_aggregate(
        tmp_path: Path):
    cfg = load_cfg(SCREEN_KEY)
    base = tmp_path / "base"
    art = make_screen_artifacts(base, default_screen_losses())
    rid = schema.run_id_for(TTT_2L, SCREEN_SEED)
    run_dir = art / rid
    log = run_dir / "ckpt" / "train_log.jsonl"
    assert log.is_file() and log.stat().st_size > 0
    assert schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir) == []
    original = log.read_text(encoding="utf-8")
    expected_order = schema.expected_run_order_from_cfg(cfg)
    assert runner.validate_final_artifacts(cfg, expected_order, art) == (
        [], {})

    log.unlink()
    assert any("missing ckpt/train_log.jsonl" in p for p in
               schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir))
    probs, per_run = runner.validate_final_artifacts(cfg, expected_order, art)
    assert rid in per_run and any("missing ckpt/train_log.jsonl" in p
                                  for p in per_run[rid]), probs
    rc, summary, problems = run_agg(
        art, SCREEN_KEY, tmp_path / "missing_log_summary.json")
    assert rc == 1 and summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert any("train_log.jsonl" in p for p in problems), problems

    log.write_text("", encoding="utf-8")
    assert any("empty ckpt/train_log.jsonl" in p for p in
               schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir))

    log.write_text("not json\n", encoding="utf-8")
    assert any("invalid JSON" in p for p in
               schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir))

    log.write_text(json.dumps(
        {"step": 20, "tokens": 2621440, "loss": 3.0}) + "\n",
        encoding="utf-8")
    assert any("missing final step=3052" in p for p in
               schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir))

    log.write_text(json.dumps(
        {"step": 3052, "tokens": 400031744, "loss": None}) + "\n",
        encoding="utf-8")
    assert any("final row loss invalid" in p for p in
               schema.training_log_problems(cfg, TTT_2L, SCREEN_SEED, run_dir))

    log.write_text(original, encoding="utf-8")
    rc, summary, problems = run_agg(
        art, SCREEN_KEY, tmp_path / "ok_log_summary.json")
    assert rc == 0 and problems == [] and summary["integrity_ok"]


def test_runner_requires_training_log_evidence_for_skip(tmp_path: Path,
                                                        monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws_skip_log")
    cfg = load_cfg(SCREEN_KEY)
    losses = default_screen_losses()
    calls = _make_fake_runner_env(monkeypatch, cfg, losses)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc == 0 and len(calls["train"]) == 3
    rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
    log = ws / "artifacts" / "screen" / rid0 / "ckpt" / "train_log.jsonl"
    assert log.is_file() and log.stat().st_size > 0
    log.unlink()
    calls2 = _make_fake_runner_env(monkeypatch, cfg, losses)
    rc2 = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc2 == 0
    # Only the run missing its training evidence is retrained; the other two
    # complete runs still skip.
    assert len(calls2["train"]) == 1 and calls2["train"][0][0] == CONTROL
    assert log.is_file() and schema.training_log_problems(
        cfg, CONTROL, SCREEN_SEED,
        ws / "artifacts" / "screen" / rid0) == []


def test_checkpoint_matches_expected_optimizer_and_schedule_matrix():
    cfg = load_cfg(SCREEN_KEY)
    arm = TTT_2L
    base_info = {
        "step": 3052,
        "seen": 400031744,
        "params": EXPECTED_PARAMS[arm],
        "config": copy.deepcopy(cfg["arms"][arm]["expected_config_subset"]),
        "config_matches_expected": True,
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
        "base_lr": 0.0006,
        "warmup": 16,
        "total_steps": 3052,
    }
    assert runner.checkpoint_matches_expected(cfg, arm, base_info)
    cases = [
        ("missing_optimizer_name", lambda i: i.pop("optimizer_name")),
        ("optimizer_name", lambda i: i.__setitem__("optimizer_name", "adamw")),
        ("missing_optimizer_config", lambda i: i.pop("optimizer_config")),
        ("optimizer_config_extra",
         lambda i: i["optimizer_config"].__setitem__("extra", 1)),
        ("optimizer_config_missing",
         lambda i: i["optimizer_config"].pop("eps")),
        ("muon_lr", lambda i: i["optimizer_config"].__setitem__(
            "muon_lr", 0.01)),
        ("muon_momentum", lambda i: i["optimizer_config"].__setitem__(
            "muon_momentum", 0.9)),
        ("muon_ns_steps", lambda i: i["optimizer_config"].__setitem__(
            "muon_ns_steps", 4)),
        ("nesterov_false", lambda i: i["optimizer_config"].__setitem__(
            "muon_nesterov", False)),
        ("muon_wd", lambda i: i["optimizer_config"].__setitem__(
            "muon_wd", 0.05)),
        ("muon_scale", lambda i: i["optimizer_config"].__setitem__(
            "muon_scale", "rms")),
        ("adamw_betas", lambda i: i["optimizer_config"].__setitem__(
            "betas", [0.9, 0.99])),
        ("adamw_eps", lambda i: i["optimizer_config"].__setitem__(
            "eps", 1e-6)),
        ("adamw_wd", lambda i: i["optimizer_config"].__setitem__(
            "weight_decay", 0.0)),
        ("base_lr", lambda i: i.__setitem__("base_lr", 0.001)),
        ("warmup", lambda i: i.__setitem__("warmup", 20)),
        ("total_steps", lambda i: i.__setitem__("total_steps", 3051)),
        ("missing_base_lr", lambda i: i.pop("base_lr")),
        ("missing_warmup", lambda i: i.pop("warmup")),
        ("missing_total_steps", lambda i: i.pop("total_steps")),
        ("param_count", lambda i: i.__setitem__("params", 63027047)),
        ("step", lambda i: i.__setitem__("step", 3051)),
        ("seen", lambda i: i.__setitem__("seen", 1)),
        ("config_extra",
         lambda i: i["config"].__setitem__("extra", True)),
        ("config_missing",
         lambda i: i["config"].pop("ttt")),
    ]
    for name, mut in cases:
        info = copy.deepcopy(base_info)
        mut(info)
        assert not runner.checkpoint_matches_expected(cfg, arm, info), name


def test_checkpoint_info_extracts_optimizer_metadata_and_tied_params(
        tmp_path: Path):
    shared = torch.arange(10, dtype=torch.float32)
    payload = {
        "step": 3052,
        "seen": 400031744,
        "config": {"tiny": True},
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
        "base_lr": 0.0006,
        "warmup": 16,
        "total_steps": 3052,
        "state": {
            "tok.weight": shared,
            "head.weight": shared,  # tied storage -> counted once
            "other": torch.zeros(5, dtype=torch.float32),
        },
    }
    path = tmp_path / "model.pt"
    torch.save(payload, path)
    info = runner._checkpoint_info(path, None)
    assert info is not None
    assert info["step"] == 3052 and info["seen"] == 400031744
    assert info["params"] == 15  # 10 shared + 5 unique
    assert info["optimizer_name"] == "muon"
    assert info["optimizer_config"] == \
        schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG
    assert info["base_lr"] == 0.0006 and info["warmup"] == 16
    assert info["total_steps"] == 3052
    # If the tied head is untied, the unique parameter count changes.
    untied = dict(payload)
    untied["state"] = {
        "tok.weight": shared,
        "head.weight": shared.clone(),
        "other": torch.zeros(5, dtype=torch.float32),
    }
    assert runner._count_unique_state_params(untied["state"]) == 25
    # Missing optimizer metadata is still loadable but fails matching.
    missing = dict(payload)
    for key in list(missing):
        if key.startswith("optimizer") or key in (
                "base_lr", "warmup", "total_steps"):
            missing.pop(key)
    missing_path = tmp_path / "missing_meta.pt"
    torch.save(missing, missing_path)
    info2 = runner._checkpoint_info(missing_path, None)
    assert info2 is not None and info2["optimizer_name"] is None
    cfg = load_cfg(SCREEN_KEY)
    assert not runner.checkpoint_matches_expected(cfg, CONTROL, info2)


# ---------------------------------------------------------------------------
# Confirmation aggregate gate tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", [C192_KEY, C256_KEY])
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


@pytest.mark.parametrize("key", [C192_KEY, C256_KEY])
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


@pytest.mark.parametrize("key", [C192_KEY, C256_KEY])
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
    expect_no_data("extra_dir", lambda d: (d / f"{ctrl}_s20270401").mkdir())
    expect_no_data("extra_wrong_candidate",
                   lambda d: (d / f"ttt_4l_s20270402")
                   .mkdir() if cand != TTT_4L else
                   (d / f"ttt_2l_s20270402").mkdir())
    expect_no_data("extra_file", lambda d: (d / "extra.json").write_text("{}"))
    expect_no_data("corrupt_run",
                   lambda d: (d / r50 / "run.json").write_text("{bad"))
    expect_no_data("duplicate_seed_key",
                   lambda d: (d / r_ctrl / "run.json").write_text(
                       (d / r_ctrl / "run.json").read_text().replace(
                           '"seed": 20270402,',
                           '"seed": 20270402, "seed": 20270402,', 1)))

    def mutate_run(rid, field, value):
        def fn(d):
            p = d / rid / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("params", 63027047),
            ("params_expected", EXPECTED_PARAMS[cand] + 123),
            ("seed", CONFIRM_SEEDS[1]), ("run_id", "bad"),
            ("arm", ctrl if cand != ctrl else TTT_4L),
            ("round", "bad"), ("phase", "screen"), ("phase_key", SCREEN_KEY),
            ("candidate", "ttt_4l" if cfg["candidate"] == "ttt_2l"
             else "ttt_2l"),
            ("config_sha256_lf", "1" * 64),
            ("config_canonical_sha256", "1" * 64),
            ("source_manifest_sha256", "1" * 64),
            ("config_matches_expected", False),
            ("tokens", 1), ("steps", 3051), ("run_index", 99)]:
        expect_no_data(f"tamper_{field}", mutate_run(r50, field, value))

    # Seed-pair mismatch: control run.json claims candidate seed 20270403.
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

    wrong_ff = 1394 if cfg["arms"][cand]["model"]["ff"] == 1721 else 1721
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
            ("eval_params", lambda e: e.__setitem__("params", 63027047)),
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
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff",
                                                                 wrong_ff)),
            ("eval_config_ttt_wrong_layers", lambda e: e["config"]["ttt"].__setitem__(
                "layers", [0, 2])),
            ("eval_config_ttt_off", lambda e: e["config"]["ttt"].__setitem__(
                "enabled", False)),
            ("eval_config_ttt_missing", lambda e: e["config"]["ttt"].pop(
                "layers")),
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
        i = obj["cmd"].index("--memory-module")
        del obj["cmd"][i:i + 2]
        _write_json(p, obj)
    expect_no_data("cmd_missing_memory_module_flag", cmd_tamper)

    def cmd_wrong_ttt_chunk(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--ttt-chunk")
        obj["cmd"][i + 1] = "16"
        _write_json(p, obj)
    expect_no_data("cmd_wrong_ttt_chunk", cmd_wrong_ttt_chunk)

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
    cfg = load_cfg(C192_KEY)
    art = make_confirm_artifacts(
        tmp_path / "art", C192_KEY, default_confirm_losses(C192_KEY))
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
                   str(CONFIG_PATHS[C192_KEY]), "--out",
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
            write_train_log(out / "train_log.jsonl", cfg, 3.0,
                            tok_s=80000.0, wall=123.4)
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
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(
                schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
            "base_lr": 0.0006,
            "warmup": 16,
            "total_steps": 3052,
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
        (TTT_2L, SCREEN_SEED): 3.18,
        (TTT_4L, SCREEN_SEED): 3.195,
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
    assert sum_s["overall"]["selected_candidate"] == "ttt_2l"
    assert len(calls["train"]) == 3 and len(calls["eval"]) == 3

    # Skip-valid resume: rerun with same workspace -> no train/eval calls.
    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done" and st2["completed_runs"] == st["completed_runs"]

    # Phase B ttt_2l in same workspace: phase-scoped artifacts/status
    # do not collide with screen.
    cfg_50 = load_cfg(C192_KEY)
    losses_50 = default_confirm_losses(C192_KEY)
    calls3 = _make_fake_runner_env(monkeypatch, cfg_50, losses_50)
    rc = runner.main(["--phase", "confirmation", "--candidate", "ttt_2l",
                      "--config", str(CONFIG_PATHS[C192_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_ttt_2l.json").is_file()
    assert (ws / "artifacts" / "confirmation_ttt_2l").is_dir()
    assert (ws / "status_screen.json").is_file()
    assert len(calls3["train"]) == 6
    rc_b, sum_c, probs_c = run_agg(
        ws / "artifacts" / "confirmation_ttt_2l", C192_KEY,
        tmp_path / "sum_c.json")
    assert rc_b == 0 and probs_c == [] and sum_c["overall"]["verdict"] == "PASS"

    # Phase B ttt_4l in same workspace; existing screen/confirm artifacts
    # remain untouched.
    cfg_ef = load_cfg(C256_KEY)
    losses_ef = default_confirm_losses(C256_KEY)
    calls4 = _make_fake_runner_env(monkeypatch, cfg_ef, losses_ef)
    rc = runner.main(["--phase", "confirmation", "--candidate", "ttt_4l",
                      "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_ttt_4l.json").is_file()
    assert (ws / "artifacts" / "confirmation_ttt_4l").is_dir()
    assert len(calls4["train"]) == 6
    rc_s2, sum_s2, _ = run_agg(art_s, SCREEN_KEY,
                               tmp_path / "sum_s_again.json")
    assert rc_s2 == 0 and sum_s2["overall"]["selected_candidate"] == "ttt_2l"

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
        "config_matches_expected": True,
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
        "base_lr": 0.0006, "warmup": 16, "total_steps": 3052})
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
    assert runner.main(["--phase", "screen", "--candidate", "ttt_2l"]) == 2
    assert runner.main(["--phase", "confirmation"]) == 2
    assert runner.main(["--phase", "confirmation", "--candidate", "ttt_2l",
                        "--config", str(CONFIG_PATHS[C256_KEY])]) == 2
    # Resolution helper mappings.
    p, key = schema.resolve_config_path("screen", None, None, RESEARCH)
    assert key == SCREEN_KEY and p.name == schema.EXPECTED_CONFIG_FILE[SCREEN_KEY]
    p, key = schema.resolve_config_path("confirmation", "ttt_2l", None,
                                        RESEARCH)
    assert key == C192_KEY
    p, key = schema.resolve_config_path("confirmation", "ttt_4l", None,
                                        RESEARCH)
    assert key == C256_KEY
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", "ttt_2l", None, RESEARCH)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None, None, RESEARCH)


def test_runner_fresh_training_rejects_bad_checkpoint_optimizer_metadata(
        tmp_path: Path, monkeypatch):
    ws = _prepare_runner_ws(tmp_path / "ws_fresh_badmeta")
    cfg = load_cfg(SCREEN_KEY)
    losses = default_screen_losses()
    _make_fake_runner_env(monkeypatch, cfg, losses)
    good_info = runner._checkpoint_info

    def bad_info(path, logfile):
        info = good_info(path, logfile)
        if info is not None:
            info = copy.deepcopy(info)
            info["optimizer_config"]["muon_nesterov"] = False
        return info

    monkeypatch.setattr(runner, "_checkpoint_info", bad_info)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
    assert rc == 2
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "failed"
    assert st["failed"]
    assert all(v.get("stage") == "train"
               for v in st["failed"].values())
    assert not (ws / "artifacts" / "screen" / schema.run_id_for(
        CONTROL, SCREEN_SEED) / "run.json").exists()


def test_runner_skip_path_revalidates_checkpoint_metadata_and_tied_params(
        tmp_path: Path, monkeypatch):
    for bad_kind in ("optimizer_name", "param_count"):
        ws = _prepare_runner_ws(tmp_path / f"ws_skip_{bad_kind}")
        cfg = load_cfg(SCREEN_KEY)
        losses = default_screen_losses()
        calls0 = _make_fake_runner_env(monkeypatch, cfg, losses)
        rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
        assert rc == 0 and len(calls0["train"]) == 3
        rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
        model_pt = ws / "artifacts" / "screen" / rid0 / "ckpt" / "model.pt"
        model_pt.write_text("OLD", encoding="utf-8")
        calls1 = _make_fake_runner_env(monkeypatch, cfg, losses)
        good_info = runner._checkpoint_info

        def bad_existing_info(path, logfile, _good=good_info,
                              _kind=bad_kind):
            info = _good(path, logfile)
            if info is not None and path.is_file() \
                    and path.read_text(encoding="utf-8") == "OLD":
                info = copy.deepcopy(info)
                if _kind == "optimizer_name":
                    info["optimizer_name"] = "adamw"
                else:
                    info["params"] = int(info["params"]) + 1
            return info

        monkeypatch.setattr(runner, "_checkpoint_info", bad_existing_info)
        rc2 = runner.main(["--phase", "screen", "--workspace", str(ws)])
        assert rc2 == 0, bad_kind
        # Invalid existing checkpoint metadata must prevent SKIP; the run is
        # retrained and final artifacts remain valid.
        assert len(calls1["train"]) == 1, bad_kind
        assert calls1["train"][0][0] == CONTROL, bad_kind
        st = json.loads((ws / "status_screen.json").read_text())
        assert st["state"] == "done" and st["phase_key"] == "screen"
        run_obj = json.loads((ws / "artifacts" / "screen" / rid0 /
                              "run.json").read_text())
        assert schema.checkpoint_record_problems(
            cfg, CONTROL, run_obj["checkpoint"]) == []


def test_runner_resume_path_rejects_invalid_intermediate_checkpoint(
        tmp_path: Path, monkeypatch):
    for bad_kind in ("optimizer_name", "optimizer_config", "param_count"):
        ws = _prepare_runner_ws(tmp_path / f"ws_resume_{bad_kind}")
        cfg = load_cfg(SCREEN_KEY)
        losses = default_screen_losses()
        rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
        ckpt_dir = ws / "artifacts" / "screen" / rid0 / "ckpt"
        ckpt_dir.mkdir(parents=True)
        model_pt = ckpt_dir / "model.pt"
        model_pt.write_text("INTERMEDIATE", encoding="utf-8")
        calls = _make_fake_runner_env(monkeypatch, cfg, losses)
        good_info = runner._checkpoint_info

        def bad_intermediate_info(path, logfile, _good=good_info,
                                  _kind=bad_kind):
            info = _good(path, logfile)
            if info is not None and path.is_file() \
                    and path.read_text(encoding="utf-8") == "INTERMEDIATE":
                info = copy.deepcopy(info)
                if _kind == "optimizer_name":
                    info["optimizer_name"] = "adamw"
                elif _kind == "optimizer_config":
                    info["optimizer_config"]["muon_lr"] = 0.01
                else:
                    info["params"] = int(info["params"]) + 1
            return info

        monkeypatch.setattr(runner, "_checkpoint_info",
                            bad_intermediate_info)
        rc = runner.main(["--phase", "screen", "--workspace", str(ws)])
        assert rc == 0, bad_kind
        assert calls["train"], bad_kind
        assert "--resume" not in calls["train"][0][2], bad_kind
        st = json.loads((ws / "status_screen.json").read_text())
        assert st["state"] == "done", bad_kind


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-tttest", pod_id="pod-id-1",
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


def _fake_checkpoint_payload(cfg: dict, arm: str, seed: int) -> dict:
    """Small valid-shape checkpoint payload for watcher flow tests.

    The heavy real tensor-count/strict model load is patched in watcher
    scenario tests via ``_install_light_checkpoint_validation``; metadata,
    config, optimizer groups/state and file bytes/SHA are still fully checked.
    """
    expected = copy.deepcopy(schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG)
    return {
        "config": copy.deepcopy(cfg["arms"][arm]["expected_config_subset"]),
        "state": {"_test_arm": arm,
                  "seed_marker": torch.tensor([int(seed)], dtype=torch.int64)},
        "step": 3052,
        "seen": 400031744,
        "total_steps": 3052,
        "warmup": 16,
        "base_lr": cfg["recipe"]["lr"],
        "optimizer_name": "muon",
        "optimizer_config": expected,
        "optimizer": {
            "state": {
                0: {"step": 3052, "momentum_buffer": torch.zeros(1)},
                1: {"step": 3052, "exp_avg": torch.zeros(1)},
            },
            "param_groups": [
                {
                    "params": [0], "use_muon": True, "lr": 0.001,
                    "weight_decay": 0.1, "muon_momentum": 0.95,
                    "muon_ns_steps": 5, "muon_nesterov": True,
                    "muon_scale": "standard", "betas": (0.9, 0.95),
                    "eps": 1e-8,
                },
                {
                    "params": [1], "use_muon": False, "lr": 0.0006,
                    "weight_decay": 0.1, "muon_momentum": 0.95,
                    "muon_ns_steps": 5, "muon_nesterov": True,
                    "muon_scale": "standard", "betas": (0.9, 0.95),
                    "eps": 1e-8,
                },
            ],
        },
        "sampler": {"epoch": 0, "index": 1, "rng": {"bit_generator": "PCG64"}},
    }


def _write_fake_checkpoint(path: Path, cfg: dict, arm: str, seed: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(_fake_checkpoint_payload(cfg, arm, seed), path)


def _install_light_checkpoint_validation(monkeypatch) -> None:
    """Patch only heavy tensor-count/model-load for watcher scenario tests."""
    def light_count(state):
        if isinstance(state, dict):
            arm = state.get("_test_arm")
            if arm in EXPECTED_PARAMS:
                return EXPECTED_PARAMS[arm]
        return -1

    monkeypatch.setattr(watch, "count_unique_state_params", light_count)
    monkeypatch.setattr(
        watch, "_validate_checkpoint_model_state", lambda *a, **k: [])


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
        _write_fake_checkpoint(rdir / "ckpt" / "model.pt", cfg, arm, seed)
        (rdir / "train_console.log").write_text("train console\n",
                                                encoding="utf-8")
        (rdir / "eval_console.log").write_text("eval console\n",
                                               encoding="utf-8")
        _write_json(rdir / "train_spent_seconds.json",
                    {"seconds": 5000.0, "updated_utc": "2026-12-29T00:00:00Z"})
        _write_json(rdir / "resume_meta.json",
                    {"train_wall_seconds": 5000.0,
                     "final_row": {"step": 3052, "tokens": 400031744,
                                   "elapsed_s": 5000.0, "val_loss": loss},
                     "finished_utc": "2026-12-29T00:00:00Z"})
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
    prefix = f"modern_ttt_{key}"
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
        "source_commit": schema.EXPECTED_SOURCE_COMMIT,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "pod": {"name": pod["name"], "id": pod["id"],
                "huid": pod["huid"], "ip": pod["ip"],
                "port": pod["ports"]["22"]},
        "tar_path": str(out_dir / f"{prefix}_results.tar.gz"),
        "tar_bytes": 1, "tar_sha256": "0" * 64,
        "excluded_patterns": list(watch.EXCLUDED_PATTERNS),
        "exclusion_note": (
            "Only non-final checkpoint backups/temps are excluded; final "
            "ckpt/model.pt files are included and validated before pod "
            "destroy."),
        "checkpoint_policy": "final model.pt downloaded/hashed/validated",
        "training_evidence_policy": (
            "ckpt/train_log.jsonl downloaded/retained/hashed/validated as "
            "training evidence"),
        "checkpoints": [
            x for x in recs if watch._is_checkpoint_like_rel(x["path"])],
        "training_evidence": [
            x for x in recs if watch._is_training_evidence_rel(x["path"])],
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
        "--aggregate-script", str(RESEARCH / "modern_ttt_aggregate.py"),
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
    prefix = f"modern_ttt_{key}"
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
    if scenario == "checkpoint_missing":
        rid = schema.expected_run_ids(cfg)[0]
        (staging / "artifacts" / key / rid / "ckpt" / "model.pt").unlink()
    if scenario == "checkpoint_tampered":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "ckpt" / "model.pt"
        payload = torch.load(p, map_location="cpu", weights_only=True)
        payload["step"] = 3000
        torch.save(payload, p)
    if scenario == "checkpoint_extra":
        rid = schema.expected_run_ids(cfg)[0]
        extra = staging / "artifacts" / key / rid / "ckpt" / "model.prev.pt"
        torch.save({"extra": torch.zeros(1)}, extra)
    if scenario == "train_log_missing":
        rid = schema.expected_run_ids(cfg)[0]
        (staging / "artifacts" / key / rid / "ckpt" /
         "train_log.jsonl").unlink()
    if scenario == "train_log_tampered":
        rid = schema.expected_run_ids(cfg)[0]
        p = staging / "artifacts" / key / rid / "ckpt" / "train_log.jsonl"
        p.write_text(json.dumps(
            {"step": 10, "tokens": 1310720, "loss": 2.5}) + "\n",
            encoding="utf-8")
    if scenario == "extra_ckpt_file":
        rid = schema.expected_run_ids(cfg)[0]
        (staging / "artifacts" / key / rid / "ckpt" / "notes.txt") \
            .write_text("unexpected\n", encoding="utf-8")
    if stale:
        for name in (f"{prefix}_watch_done.json",
                     f"{prefix}_watch_failed.json",
                     f"{prefix}_summary.json",
                     f"{prefix}_aggregate.log"):
            (out_dir / name).write_text("STALE", encoding="utf-8")
    calls = {"ssh": [], "scp": [], "lium": [], "agg": [], "timeouts": [],
             "events": []}
    state = {"removed": False, "status_polls": 0}
    _install_light_checkpoint_validation(monkeypatch)
    _orig_validate_ckpt = watch.validate_local_checkpoint

    def _tracked_validate_ckpt(*a, **k):
        calls["events"].append("validate_checkpoint")
        return _orig_validate_ckpt(*a, **k)
    monkeypatch.setattr(watch, "validate_local_checkpoint",
                        _tracked_validate_ckpt)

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
                calls["events"].append("pod_rm")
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
        if "modern_ttt_aggregate.py" in " ".join(cmd):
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
                summary["overall"]["selected_candidate"] = "ttt_4l"
                summary["overall"]["selected_arm"] = TTT_4L
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["selected_candidate"] = "ttt_4l"
                summary["aggregate"]["selected_arm"] = TTT_4L
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["conditions"]["ttt_4l_passed"] = True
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
                summary["overall"]["selected_candidate"] = "ttt_4l"
                summary["overall"]["selected_arm"] = TTT_4L
            elif scenario == "summary_tamper_tiebreak":
                summary["overall"]["tie_break_applied"] = True
                summary["overall"]["selected_candidate"] = "ttt_2l"
                summary["overall"]["selected_arm"] = TTT_2L
                summary["aggregate"]["selected_candidate"] = "ttt_2l"
                summary["aggregate"]["selected_arm"] = TTT_2L
                summary["aggregate"]["tie_break_applied"] = True
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["ttt_2l_passed"] = True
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
    (SCREEN_KEY, "success", "CANDIDATE_SELECTED", "ttt_2l"),
    (C192_KEY, "success", "PASS", None),
    (C256_KEY, "success", "PASS", None),
], ids=["screen", "confirm_ttt_2l", "confirm_ttt_4l"])
def test_watcher_success_phases_clears_stale_destroys_pod(
        tmp_path: Path, monkeypatch, key, scenario, expect_verdict,
        expect_sel):
    if key == SCREEN_KEY:
        losses = default_screen_losses(3.20, 3.18, 3.195)  # ttt_2l only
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
    assert manifest["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
    assert manifest["count"] == len(manifest["files"]) > 0
    manifest_paths = {x["path"]: x for x in manifest["files"]}
    expected_ckpt_paths = []
    expected_evidence_paths = []
    for rid in schema.expected_run_ids(load_cfg(key)):
        rel = f"artifacts/{key}/{rid}/ckpt/model.pt"
        expected_ckpt_paths.append(rel)
        assert rel in manifest_paths
        ckpt_file = p["artifacts_dir"] / rel
        assert ckpt_file.is_file()
        assert manifest_paths[rel]["bytes"] == ckpt_file.stat().st_size
        assert manifest_paths[rel]["sha256"] == hashlib.sha256(
            ckpt_file.read_bytes()).hexdigest()
        ev_rel = f"artifacts/{key}/{rid}/ckpt/train_log.jsonl"
        expected_evidence_paths.append(ev_rel)
        assert ev_rel in manifest_paths
        ev_file = p["artifacts_dir"] / ev_rel
        assert ev_file.is_file() and ev_file.stat().st_size > 0
        assert manifest_paths[ev_rel]["bytes"] == ev_file.stat().st_size
        assert manifest_paths[ev_rel]["sha256"] == hashlib.sha256(
            ev_file.read_bytes()).hexdigest()
    assert all(not x["path"].endswith(("model.prev.pt", ".pt.tmp"))
               for x in manifest["files"])
    assert {x["path"] for x in manifest["checkpoints"]} == set(
        expected_ckpt_paths)
    assert {x["path"] for x in manifest["training_evidence"]} == set(
        expected_evidence_paths)
    assert not ({x["path"] for x in manifest["checkpoints"]}
                & set(expected_evidence_paths))
    assert set(done["checkpoint_files"]) == set(expected_ckpt_paths)
    assert set(done["training_evidence_files"]) == set(
        expected_evidence_paths)
    assert done["training_evidence_validation_passed"] is True
    # Stale failed JSON removed; stale done/summary replaced with fresh.
    assert "STALE" not in p["done"].read_text()
    assert "STALE" not in p["summary"].read_text()
    assert calls["agg"] and calls["lium"]
    # Final checkpoints and logs were checked remotely before download, and
    # the main tar includes final model.pt (only prev/tmp excluded).
    assert any("MISSING:" in s for s in calls["ssh"])
    tar_cmds = [s for s in calls["ssh"] if "tar -czf" in s]
    assert tar_cmds
    assert all("model*.pt" not in s for s in tar_cmds)
    assert any("model.prev.pt" in s for s in tar_cmds)
    # Local checkpoint validation ran before pod removal.
    events = calls["events"]
    assert "validate_checkpoint" in events and "pod_rm" in events
    assert max(i for i, e in enumerate(events)
               if e == "validate_checkpoint") < events.index("pod_rm")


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
    losses = default_confirm_losses(C192_KEY, (-0.10, 0.02, -0.10))
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, C192_KEY, "success", losses=losses, stale=True)
    assert rc == 0
    assert p["done"].is_file() and not p["fail"].exists()
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "FAIL"
    assert done["summary_overall"]["gate_pass"] is False
    assert done["aggregate_rc"] == 0
    assert done["pod_removed_verified"] is True


def test_watcher_failure_scenarios_fail_closed_and_remove_pod(
        tmp_path: Path, monkeypatch):
    for scenario, reason, expect_removed in [
            ("runner_failed", "runner_failed", True),
            ("driver_dead", "driver_stopped_incomplete", True),
            ("watch_timeout", "watch_timeout", True),
            ("remote_missing", "remote_required_files_missing", True),
            ("remote_tar_fail", "remote_tar_failed", True),
            ("remote_tar_timeout", "remote_tar_timeout", True),
            ("scp_fail", "scp_failed", True),
            ("scp_timeout", "scp_timeout", True),
            # Local validation failures preserve artifacts + pod (no removal
            # before validation succeeds).
            ("artifacts_invalid", "artifacts_invalid", False),
            ("artifacts_tampered_loss", "artifacts_invalid", False),
            ("aggregate_timeout", "aggregate_timeout", True),
            ("aggregate_error", "aggregate_error", True),
            ("aggregate_rc1", "aggregate_failed", True),
            ("summary_no_write", "summary_missing", True),
            ("summary_tamper_config", "summary_invalid", True),
            ("summary_tamper_integrity", "summary_invalid", True),
            ("summary_tamper_problems", "summary_invalid", True),
            ("status_bad_completed", "status_completion_invalid", True),
            ("status_incomplete", "watch_timeout", True),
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
        assert fail["pod_removed_attempted"] is expect_removed, scenario
        assert fail["pod_removed_verified"] is expect_removed, scenario
        if not expect_removed:
            assert not any(c[1] == "rm" for c in calls["lium"])
        assert "STALE" not in p["fail"].read_text()


def test_watcher_summary_tamper_verdict_and_selection(tmp_path: Path,
                                                     monkeypatch):
    for scenario in ("summary_tamper_verdict", "summary_tamper_selected",
                     "summary_tamper_tiebreak"):
        sub = tmp_path / scenario
        sub.mkdir()
        if scenario == "summary_tamper_tiebreak":
            # Both pass with diff 0.02 > 0.005 -> ttt_4l wins, tie=false;
            # tampering to ttt_2l + tie=true must be rejected.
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
        sub, monkeypatch, C192_KEY, "summary_tamper_verdict", stale=True)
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
        (out_dir / "modern_ttt_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_missing"
    assert not (out_dir / "modern_ttt_screen_watch_done.json").exists()
    # Multi-pod list is rejected (no arbitrary selection).
    bad_pod = tmp_path / "multi_pod.json"
    _write_json(bad_pod, [_pod_info_doc(), _pod_info_doc(pod_id="pod-id-2",
                                                          huid="huid-2")])
    rc = watch.main(_watch_args(
        "screen", None, bad_pod, out_dir, CONFIG_PATHS[SCREEN_KEY],
        tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "modern_ttt_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_invalid"
    # Missing single pod object fields.
    bad2 = tmp_path / "bad_pod.json"
    _write_json(bad2, {"name": "x", "id": "y"})
    rc = watch.main(_watch_args(
        "screen", None, bad2, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    assert json.loads(
        (out_dir / "modern_ttt_screen_watch_failed.json").read_text()
    )["reason"] == "pod_info_invalid"


def test_watcher_ascii_safe_cp1254_output():
    code = (
        "import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
        "from research.modern_ttt_watch import safe_print;"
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
    monkeypatch.setenv("MODERN_TTT_POLL_SECONDS", "7")
    monkeypatch.setenv("MODERN_TTT_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("MODERN_TTT_REMOTE_ROOT", "/workspace/custom")
    a = watch.parse_args(["--phase", "screen",
                          "--pod-info", str(tmp_path / "p.json")])
    assert a._phase_key == "screen"
    assert a._prefix == "modern_ttt_screen"
    assert a.poll_seconds == 7.0 and a.timeout_hours == 3.5
    assert a.remote_tar == "/workspace/custom/modern_ttt_screen_results.tar.gz"
    assert a._config_path == CONFIG_PATHS[SCREEN_KEY]
    monkeypatch.delenv("MODERN_TTT_POLL_SECONDS")
    monkeypatch.delenv("MODERN_TTT_TIMEOUT_HOURS")
    monkeypatch.delenv("MODERN_TTT_REMOTE_ROOT")
    b = watch.parse_args(["--phase", "confirmation", "--candidate", "ttt_4l",
                          "--pod-info", str(tmp_path / "p2.json")])
    assert b._phase_key == C256_KEY
    assert b._prefix == "modern_ttt_confirmation_ttt_4l"
    assert b.timeout_hours == 18.0
    assert b._config_path == CONFIG_PATHS[C256_KEY]
    assert b.remote_tar == (
        "/workspace/modernttt/"
        "modern_ttt_confirmation_ttt_4l_results.tar.gz")
    c = watch.parse_args(["--phase", "confirmation", "--candidate",
                          "ttt_2l", "--config",
                          str(CONFIG_PATHS[C192_KEY]),
                          "--pod-info", str(tmp_path / "p3.json")])
    assert c._phase_key == C192_KEY and c.timeout_hours == 18.0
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
    _install_light_checkpoint_validation(monkeypatch)
    cfg = load_cfg(SCREEN_KEY)
    key = SCREEN_KEY
    prefix = f"modern_ttt_{key}"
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
        if "modern_ttt_aggregate.py" in " ".join(cmd):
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
        "--aggregate-script", str(RESEARCH / "modern_ttt_aggregate.py"),
    ])
    assert rc == 0, (out_dir / f"{prefix}_watch_failed.json").read_text() \
        if (out_dir / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out_dir / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert done["summary_overall"]["selected_candidate"] == "ttt_2l"
    assert calls["ssh"] == 0 and calls["scp"] == 0


def test_watcher_recover_local_tamper_and_pod_still_present(tmp_path: Path,
                                                            monkeypatch):
    _install_light_checkpoint_validation(monkeypatch)
    cfg = load_cfg(C192_KEY)
    key = C192_KEY
    prefix = f"modern_ttt_{key}"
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
        if "modern_ttt_aggregate.py" in " ".join(cmd):
            raise AssertionError("aggregate must not run on invalid recovery")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    args = [
        "--phase", "confirmation", "--candidate", "ttt_2l",
        "--config", str(CONFIG_PATHS[key]), "--recover-local",
        "--out-dir", str(out_dir), "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"), "--lium-bin", "lium",
        "--python", sys.executable, "--aggregate-script",
        str(RESEARCH / "modern_ttt_aggregate.py"),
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
        if "modern_ttt_aggregate.py" in " ".join(cmd):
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
    _install_light_checkpoint_validation(monkeypatch)
    cfg = load_cfg(SCREEN_KEY)
    key = SCREEN_KEY
    prefix = f"modern_ttt_{key}"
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
        if "modern_ttt_aggregate.py" in " ".join(cmd):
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


@pytest.mark.parametrize("scenario,needle", [
    ("checkpoint_missing", "missing checkpoint"),
    ("checkpoint_tampered", "checkpoint.step"),
    ("checkpoint_extra", "unexpected extra checkpoint file"),
    ("train_log_missing", "missing training evidence"),
    ("train_log_tampered", "missing final step=3052"),
    ("extra_ckpt_file", "unexpected extra file under ckpt"),
])
def test_watcher_checkpoint_validation_failures_keep_pod_and_artifacts(
        tmp_path: Path, monkeypatch, scenario, needle):
    rc, p, calls = _run_watcher_scenario(
        tmp_path, monkeypatch, SCREEN_KEY, scenario, stale=True)
    assert rc == 1
    assert not p["done"].exists()
    assert not p["summary"].exists()
    fail = json.loads(p["fail"].read_text())
    assert fail["reason"] == "artifacts_invalid"
    assert fail["pod_removed_attempted"] is False
    assert fail["pod_removed_verified"] is False
    assert not any(c[1] == "rm" for c in calls["lium"])
    assert not any(e == "pod_rm" for e in calls["events"])
    assert p["manifest"].is_file()
    assert p["artifacts_dir"].is_dir()
    assert any(needle in x for x in fail.get("problems", [])), fail
    # Failed extracted artifacts/manifest are preserved for diagnosis.
    assert list((p["artifacts_dir"] / "artifacts" / SCREEN_KEY).rglob(
        "run.json"))


def test_watcher_checkpoint_manifest_hash_tamper_duplicate_and_tar_paths(
        tmp_path: Path, monkeypatch):
    _install_light_checkpoint_validation(monkeypatch)
    cfg = load_cfg(SCREEN_KEY)
    key = SCREEN_KEY
    prefix = f"modern_ttt_{key}"
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses(3.20, 3.18, 3.195))
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    manifest_path = _make_manifest(out_dir, cfg, staging, pod)
    art_dir = out_dir / f"{prefix}_artifacts"
    manifest_obj = json.loads(manifest_path.read_text())
    rid = schema.expected_run_ids(cfg)[0]
    ckpt_rel = f"artifacts/{key}/{rid}/ckpt/model.pt"
    assert ckpt_rel in {x["path"] for x in manifest_obj["files"]}

    # Tampering extracted checkpoint bytes after manifest creation -> hash
    # mismatch on recover-local, no done.
    (art_dir / ckpt_rel).write_bytes((art_dir / ckpt_rel).read_bytes() + b"x")
    calls = {"agg": 0}

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        if cmd[0] == "lium" and cmd[1] == "ps":
            return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "modern_ttt_aggregate.py" in " ".join(cmd):
            calls["agg"] += 1
            raise AssertionError("aggregate must not run on invalid recovery")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    rc = watch.main([
        "--phase", "screen", "--config", str(CONFIG_PATHS[key]),
        "--recover-local", "--out-dir", str(out_dir),
        "--pod-info", str(tmp_path / "no_pod.json"),
        "--poll-seconds", "0", "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"), "--lium-bin", "lium",
        "--python", sys.executable, "--aggregate-script",
        str(RESEARCH / "modern_ttt_aggregate.py"),
    ])
    assert rc == 1 and calls["agg"] == 0
    assert not (out_dir / f"{prefix}_watch_done.json").exists()
    fail = json.loads((out_dir / f"{prefix}_watch_failed.json").read_text())
    assert fail["reason"] == "recover_manifest_invalid"
    assert any("sha256 mismatch" in p for p in fail.get("problems", []))

    # Duplicate checkpoint entry in manifest is rejected.
    dup_manifest = copy.deepcopy(manifest_obj)
    ckpt_entry = [x for x in dup_manifest["files"]
                  if x["path"] == ckpt_rel][0]
    dup_manifest["files"].append(copy.deepcopy(ckpt_entry))
    dup_manifest["count"] = len(dup_manifest["files"])
    dup_manifest["bytes"] = sum(x.get("bytes", 0)
                               for x in dup_manifest["files"])
    probs = watch.validate_manifest(dup_manifest, cfg, art_dir)
    assert any("duplicate file path" in p for p in probs), probs

    # Duplicate checkpoint tar member is rejected by safe extraction.
    dup_tar = tmp_path / "dup.tar.gz"
    with tarfile.open(dup_tar, "w:gz") as tf:
        data = b"not a checkpoint"
        for _ in range(2):
            ti = tarfile.TarInfo(ckpt_rel)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    with pytest.raises(ValueError, match="duplicate tar member"):
        watch.safe_extract_tar(dup_tar, tmp_path / "dup_dest")

    # Final checkpoint paths are never excluded; backup/temp files are.
    assert not watch._matches_excluded_pattern(ckpt_rel)
    assert watch._matches_excluded_pattern(
        f"artifacts/{key}/{rid}/ckpt/model.prev.pt")
    assert watch._matches_excluded_pattern(
        f"artifacts/{key}/{rid}/ckpt/model.pt.tmp")
    tar_cmd = watch.build_remote_tar_command(
        "/ws", "/ws/results.tar.gz", key, CONFIG_PATHS[key].name)
    assert "model*.pt" not in tar_cmd
    assert "model.prev.pt" in tar_cmd and "model.pt.tmp" in tar_cmd
    assert f"artifacts/{key}" in tar_cmd
    conf_tar = watch.build_remote_tar_command(
        "/ws", "/ws/results.tar.gz", C192_KEY,
        CONFIG_PATHS[C192_KEY].name)
    assert f"artifacts/{C192_KEY}" in conf_tar
    assert "model*.pt" not in conf_tar
    req_cmd = watch.build_remote_required_files_command(
        "/ws", key, schema.expected_run_ids(cfg), CONFIG_PATHS[key].name)
    for rid_i in schema.expected_run_ids(cfg):
        rel = f"artifacts/{key}/{rid_i}/ckpt/model.pt"
        assert f"if [ ! -s /ws/{rel} ]" in req_cmd
    # Per-run ckpt/train_log.jsonl is training evidence (never checkpoint-like)
    # and is required non-empty remotely, retained by the tar, and recorded in
    # the manifest under training_evidence rather than checkpoints.
    rid_t = schema.expected_run_ids(cfg)[0]
    ev_rel = f"artifacts/{key}/{rid_t}/ckpt/train_log.jsonl"
    assert not watch._is_checkpoint_like_rel(ev_rel)
    assert watch._is_training_evidence_rel(ev_rel)
    assert watch._is_checkpoint_like_rel(ckpt_rel)
    assert not watch._matches_excluded_pattern(ev_rel)
    assert f"if [ ! -s /ws/{ev_rel} ]" in req_cmd
    assert "train_log" not in tar_cmd
    assert {x["path"] for x in manifest_obj["training_evidence"]} == {
        f"artifacts/{key}/{rid_i}/ckpt/train_log.jsonl"
        for rid_i in schema.expected_run_ids(cfg)}
    assert ev_rel not in {x["path"] for x in manifest_obj["checkpoints"]}
    missing_ev = copy.deepcopy(manifest_obj)
    missing_ev.pop("training_evidence")
    probs = watch.validate_manifest(missing_ev, cfg, art_dir)
    assert "manifest training_evidence field mismatch" in probs, probs
    ckpt_has_ev = copy.deepcopy(manifest_obj)
    ev_entry = [x for x in ckpt_has_ev["files"]
                if x["path"] == ev_rel][0]
    ckpt_has_ev["checkpoints"].append(copy.deepcopy(ev_entry))
    probs = watch.validate_manifest(ckpt_has_ev, cfg, art_dir)
    assert "manifest checkpoints field mismatch" in probs, probs
    extra_ckpt = art_dir / f"artifacts/{key}/{rid_t}/ckpt/notes.txt"
    extra_ckpt.write_text("unexpected\n", encoding="utf-8")
    try:
        probs = watch.validate_manifest(manifest_obj, cfg, art_dir)
        assert any("unexpected extra file under ckpt directory" in p
                   for p in probs), probs
    finally:
        extra_ckpt.unlink()


def test_local_checkpoint_validator_real_tiny_and_fail_closed(tmp_path: Path):
    from atomzero.muon import build_optimizer
    from atomzero.transformer import TransformerLM

    tiny_cfg = copy.deepcopy(load_cfg(SCREEN_KEY))
    torch.manual_seed(3)
    model = TransformerLM(96, 64, 2, 4, 128, max_seq=32, causal_sdpa=True,
                          modern_block=True)
    tiny_params = sum(p.numel() for p in model.parameters())
    cfg_model = model.config_dict()
    tiny_cfg["arms"][CONTROL]["expected_config_subset"] = copy.deepcopy(
        cfg_model)
    tiny_cfg["arms"][CONTROL]["expected_params"] = tiny_params
    tiny_cfg["arms"][CONTROL]["model"] = {
        "dim": 64, "layers": 2, "heads": 4, "ff": 128}
    opt = build_optimizer(
        model, "muon", lr=0.0006, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1, muon_lr=0.02, muon_momentum=0.95,
        muon_ns_steps=5, muon_nesterov=True, muon_weight_decay=0.1,
        muon_scale="standard")
    x = torch.randint(0, 96, (1, 4))
    loss = model(x).float().pow(2).mean()
    loss.backward()
    opt.step()
    payload = {
        "config": copy.deepcopy(cfg_model),
        "state": model.state_dict(),
        "step": 3052,
        "seen": 400031744,
        "total_steps": 3052,
        "warmup": 16,
        "base_lr": 0.0006,
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_CHECKPOINT_OPTIMIZER_CONFIG),
        "optimizer": opt.state_dict(),
    }
    path = tmp_path / "tiny_model.pt"
    torch.save(payload, path)
    size = path.stat().st_size
    sha = watch.sha256_path(path)
    info, probs = watch.validate_local_checkpoint(
        tiny_cfg, CONTROL, path, run_id="tiny", expected_bytes=size,
        expected_sha256=sha)
    assert probs == [], probs
    assert info is not None and info["params"] == tiny_params

    def expect_bad(name: str, **kwargs) -> None:
        ck = kwargs.get("cfg", tiny_cfg)
        pth = kwargs.get("path", path)
        exp_bytes = kwargs.get("expected_bytes")
        exp_sha = kwargs.get("expected_sha256")
        _i, bad_probs = watch.validate_local_checkpoint(
            ck, CONTROL, pth, run_id="tiny",
            expected_bytes=exp_bytes, expected_sha256=exp_sha)
        assert bad_probs, name

    expect_bad("missing", path=tmp_path / "missing.pt")
    expect_bad("sha_mismatch", expected_sha256="0" * 64)
    expect_bad("bytes_mismatch", expected_bytes=size + 1)
    corrupt = tmp_path / "corrupt.pt"
    corrupt.write_text("not a torch checkpoint", encoding="utf-8")
    expect_bad("corrupt", path=corrupt)

    def save_bad(name: str, mutator) -> Path:
        bad_payload = copy.deepcopy(payload)
        mutator(bad_payload)
        bp = tmp_path / f"bad_{name}.pt"
        torch.save(bad_payload, bp)
        return bp

    bad_step = save_bad("step", lambda p: p.__setitem__("step", 3000))
    expect_bad("wrong_step", path=bad_step)
    bad_seen = save_bad("seen", lambda p: p.__setitem__("seen", 1))
    expect_bad("wrong_seen", path=bad_seen)
    bad_opt = save_bad(
        "opt", lambda p: p["optimizer_config"].__setitem__(
            "muon_nesterov", False))
    expect_bad("wrong_opt", path=bad_opt)
    bad_name = save_bad(
        "opt_name", lambda p: p.__setitem__("optimizer_name", "adamw"))
    expect_bad("wrong_opt_name", path=bad_name)
    bad_cfg = save_bad(
        "cfg", lambda p: p["config"].__setitem__("extra_key", 1))
    expect_bad("extra_config", path=bad_cfg)
    bad_missing_cfg = save_bad(
        "cfg_missing", lambda p: p["config"].pop("rope"))
    expect_bad("missing_config", path=bad_missing_cfg)

    def untie_head(p):
        st = dict(p["state"])
        st["head.weight"] = st["head.weight"].clone()
        p["state"] = st

    bad_params = save_bad("untied", untie_head)
    expect_bad("untied_param_count", path=bad_params)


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
    assert pins["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
    for item in pins["files"]:
        p = out1 / item["path"]
        assert p.is_file()
        assert p.stat().st_size == item["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    for key in schema.PHASE_KEYS:
        assert (out1 / "research" / schema.EXPECTED_CONFIG_FILE[key]).is_file()
        assert pins["configs"][key]["config_sha256"] == config_raw_sha(key)
    assert (out1 / "research" / schema.UMBRELLA_CONFIG_FILE).is_file()
    assert (out1 / "start_modern_ttt.sh").is_file()
    assert (out1 / "status_modern_ttt.py").is_file()
    assert (out1 / "check_env.py").is_file()
    for name in (
            "start_modern_ttt_screen.sh",
            "start_modern_ttt_confirmation_ttt_2l.sh",
            "start_modern_ttt_confirmation_ttt_4l.sh",
            "status_modern_ttt_screen.py",
            "status_modern_ttt_confirmation_ttt_2l.py",
            "status_modern_ttt_confirmation_ttt_4l.py"):
        assert (out1 / name).is_file(), name
    assert "exec bash ./start_modern_ttt.sh screen" in (
        out1 / "start_modern_ttt_screen.sh").read_text()
    assert "confirmation ttt_2l" in (
        out1 / "start_modern_ttt_confirmation_ttt_2l.sh").read_text()
    assert "confirmation ttt_4l" in (
        out1 / "start_modern_ttt_confirmation_ttt_4l.sh").read_text()
    assert (out1 / "research" / "modern_ttt_seed_scan.json").is_file()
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
        [sys.executable, str(ext / "status_modern_ttt.py"), "--phase",
         "screen", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60)
    assert r3.returncode == 0
    st = json.loads(r3.stdout)
    assert st["phase_key"] == "screen" and st["status"]["_error"]
    r4 = subprocess.run(
        [sys.executable, str(ext / "status_modern_ttt.py"), "--phase",
         "confirmation", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60)
    assert r4.returncode == 2
    # Per-phase wrappers embed phase/candidate args for the helper launcher
    # (helper appends only --workspace for StatusScript and no args for
    # StartScript).
    for wrapper, key in (
            ("status_modern_ttt_screen.py", "screen"),
            ("status_modern_ttt_confirmation_ttt_2l.py",
             "confirmation_ttt_2l"),
            ("status_modern_ttt_confirmation_ttt_4l.py",
             "confirmation_ttt_4l")):
        rw = subprocess.run(
            [sys.executable, str(ext / wrapper), "--workspace",
             str(tmp_path / "empty_ws")],
            capture_output=True, text=True, env=env, timeout=60)
        assert rw.returncode == 0, rw.stderr
        assert json.loads(rw.stdout)["phase_key"] == key
    # Start helper wrappers invoke legacy-safe bash syntax; verify the
    # generic script rejects missing args and does not silently default.
    start_txt = (out1 / "start_modern_ttt.sh").read_text()
    assert 'PHASE="${1:-}"' in start_txt
    assert "/workspace/modernttt" not in start_txt
    assert '--workspace "$WS"' in start_txt
    # Extracted bundle runner preflight (CPU, all 3 arms compile + --help).
    env2 = dict(os.environ)
    env2["PYTHONPATH"] = os.pathsep.join(
        [str(ext), str(ext / "src"), env.get("PYTHONPATH", "")])
    r5 = subprocess.run(
        [sys.executable, str(ext / "research" / "modern_ttt_runner.py"),
         "--phase", "screen", "--workspace", str(ext), "--preflight-only"],
        capture_output=True, text=True, env=env2, timeout=240)
    assert r5.returncode == 0, r5.stderr + r5.stdout[-2000:]
    pre = json.loads(r5.stdout[r5.stdout.find("{"):])
    assert pre["ok"] is True and pre["pins_ok"] is True
    assert pre["phase_key"] == SCREEN_KEY
    assert set(pre["arms"]) == set(schema.ALL_ARMS)
    assert all(v["cli_help_ok"] for v in pre["arms"].values())
    for phase, cand in (("confirmation", "ttt_2l"), ("confirmation", "ttt_4l")):
        args = [sys.executable, str(ext / "research" /
                                    "modern_ttt_runner.py"),
                "--phase", phase, "--candidate", cand,
                "--workspace", str(ext), "--preflight-only"]
        r6 = subprocess.run(args, capture_output=True, text=True, env=env2,
                            timeout=240)
        assert r6.returncode == 0, r6.stderr + r6.stdout[-2000:]
        pre6 = json.loads(r6.stdout[r6.stdout.find("{"):])
        assert pre6["ok"] is True and pre6["pins_ok"] is True
        assert pre6["phase_key"] == f"confirmation_{cand}"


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
            "20270401", "20270402", "20270403", "20270404",
            "63,027,047", "63,022,463", "63,017,879",
            "0.005", "ttt_2l", "ttt_4l", "NO-GO", "NO-DATA",
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e",
            "4.50", "12", "8.00", "18", "no GPU training", "local-only",
            "long-context", "seq 512", "--ttt-layers", "--ttt-every",
            "20270320"):
        assert needle.lower() in text.lower(), needle

