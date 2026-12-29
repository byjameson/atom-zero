"""Tests for the pre-registered depth-mix residual package (two-phase screen +
paired confirmation, frozen configs/schema/runner/aggregate/watcher/bundle,
CPU architecture/params, gates, fail-closed tamper, watcher and bundle)."""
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

from research import build_depth_mix_bundle as bundle
from research import depth_mix_aggregate as agg
from research import depth_mix_runner as runner
from research import depth_mix_schema as schema
from research import depth_mix_watch as watch

REPO = Path(__file__).resolve().parents[1]
RESEARCH = REPO / "research"
CONFIG_PATHS = {
    key: RESEARCH / schema.EXPECTED_CONFIG_FILE[key]
    for key in schema.PHASE_KEYS
}
PREREG_DOC = REPO / "docs" / "DEPTH_MIX_SCREEN_PREREG.md"
SCREEN_KEY = schema.SCREEN_KEY
CS_KEY = schema.CONFIRM_STATIC_KEY
CD_KEY = schema.CONFIRM_DYNAMIC_KEY
SCREEN_SEED = 20270204
CONFIRM_SEEDS = [20270205, 20270206, 20270207]
CONTROL = schema.CONTROL_ARM
STATIC = schema.STATIC_ARM
DYNAMIC = schema.DYNAMIC_ARM
EXPECTED_PARAMS = {
    CONTROL: 63027047,
    STATIC: 63048551,
    DYNAMIC: 63048579,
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
        wall = 2800.0 if arm != STATIC else 2700.0
    if bpb is None:
        bpb = loss / math.log(2.0) * 0.77
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = 12000.0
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
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG),
        "param_delta_vs_baseline_pct": arm_cfg[
            "param_delta_vs_baseline_pct"],
        "baseline_params": schema.BASELINE_PARAMS,
        "checkpoint": {
            "step": 3052, "seen": 400031744, "params": expected_params,
            "config_matches_expected": True,
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(
                schema.EXPECTED_MUON_OPTIMIZER_CONFIG),
            "base_lr": 0.0006, "warmup": 16,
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


def default_screen_losses(control=3.20, static=3.17, dynamic=3.195) -> dict:
    return {(CONTROL, SCREEN_SEED): control,
            (STATIC, SCREEN_SEED): static,
            (DYNAMIC, SCREEN_SEED): dynamic}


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
        assert b"\r\n" not in raw
        assert schema.validate_config(cfg) == []
        assert schema.frozen_config_problems(cfg, raw) == []
        assert cfg["seeds"] == list(schema.EXPECTED_SEEDS[key])
        assert cfg["base_commit"] == schema.EXPECTED_BASE_COMMIT
        assert cfg["source_manifest"]["commit"] == schema.EXPECTED_SOURCE_COMMIT
        assert cfg["runner"]["workspace"] == "/workspace/depthmix"
        assert schema.lf_normalized_sha256(raw) == \
            schema.EXPECTED_CONFIG_LF_SHA256[key]
        assert schema.config_canonical_sha256(cfg) == \
            schema.EXPECTED_CONFIG_CANONICAL_SHA256[key]
        assert cfg["budget"]["spend_cap_usd"] == (
            3.5 if key == SCREEN_KEY else 5.5)
        assert cfg["budget"]["ttl_hours"] == (
            10.0 if key == SCREEN_KEY else 14.0)
    up_path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    umbrella = json.loads(up_path.read_text(encoding="utf-8"))
    assert b"\r\n" not in up_path.read_bytes()
    assert schema.validate_umbrella_config(umbrella, up_path.read_bytes()) == []
    assert umbrella["requested_seeds"] == {
        "screen": SCREEN_SEED, "confirmation": CONFIRM_SEEDS}
    assert umbrella["selected_seeds"] == {
        "screen": SCREEN_SEED, "confirmation": CONFIRM_SEEDS}
    assert umbrella["seed_scan"]["collisions_found"] == []
    assert umbrella["seed_scan"]["prior_unexpected_hits"] == []
    assert umbrella["seed_scan"]["tracked_hits"] == 0
    assert umbrella["seed_scan"]["filesystem_hits"] == 0
    assert umbrella["seed_scan"]["git_history_hits"] == 0
    assert umbrella["seed_scan"]["top_level_tmp_hits"] == 1
    assert any("next_arch_report_recovered.txt" in x
               for x in umbrella["seed_scan"]["expected_planning_hits"])
    assert set(umbrella["phases"]) == set(schema.PHASE_KEYS)
    assert set(umbrella["arms"]) == {CONTROL, STATIC, DYNAMIC}
    # Reserved/used seed blocks are avoided.
    for cfg in (load_cfg(k) for k in schema.PHASE_KEYS):
        for bad in (20261226, 20270101, 20270115, 20270119, 20270123,
                    20270131, 20270201, 20270203):
            assert bad not in cfg["seeds"]
    # Source manifest matches actual git blobs at source commit.
    try:
        res = subprocess.run(
            ["git", "-C", str(REPO), "cat-file", "-e",
             f"{schema.EXPECTED_SOURCE_COMMIT}^{{commit}}"],
            capture_output=True, text=True, timeout=60)
        have_git = res.returncode == 0
    except Exception:  # noqa: BLE001
        have_git = False
    if have_git and REPO.joinpath(".git").exists():
        for rel, pin in schema.EXPECTED_SOURCE_MANIFEST["files"].items():
            blob = subprocess.run(
                ["git", "-C", str(REPO), "cat-file", "blob",
                 f"{schema.EXPECTED_SOURCE_COMMIT}:{rel}"],
                capture_output=True, timeout=60)
            assert blob.returncode == 0, rel
            assert hashlib.sha1(
                f"blob {len(blob.stdout)}\0".encode() + blob.stdout
            ).hexdigest() == pin["blob_sha1"], rel
            assert hashlib.sha256(
                blob.stdout.replace(b"\r\n", b"\n")).hexdigest() == \
                pin["sha256_lf"], rel


def test_confirm_configs_identical_except_candidate_fields():
    cs = load_cfg(CS_KEY)
    cd = load_cfg(CD_KEY)

    def norm_strings(obj, cand):
        arm = schema.CANDIDATE_TO_ARM[cand]
        if isinstance(obj, dict):
            return {k: norm_strings(v, cand) for k, v in obj.items()}
        if isinstance(obj, list):
            return [norm_strings(v, cand) for v in obj]
        if isinstance(obj, str):
            s = obj
            s = s.replace(arm, "<CAND_ARM>")
            s = s.replace(f"confirmation_{cand}", "<CONFIRM_KEY>")
            s = s.replace(f"depth_mix_confirm_{cand}_63m_20261229",
                          "<CONFIRM_NAME>")
            s = s.replace(cand, "<CAND>")
            params = "63048551" if cand == "static_vec" else "63048579"
            s = s.replace(params, "<CAND_PARAMS>")
            s = s.replace(f"{EXPECTED_PARAMS[arm]:,}", "<CAND_PARAMS_COMMA>")
            delta = "21504" if cand == "static_vec" else "21532"
            s = s.replace(delta, "<DELTA>")
            s = s.replace(f"{int(delta):,}", "<DELTA_COMMA>")
            pct = "0.034119" if cand == "static_vec" else "0.034163"
            s = s.replace(pct, "<PCT>")
            return s
        return obj

    def normalize(cfg, cand):
        out = copy.deepcopy(cfg)
        arm = schema.CANDIDATE_TO_ARM[cand]
        out["candidate"] = "<CAND>"
        out["phase_key"] = "<CONFIRM_KEY>"
        out["name"] = "<CONFIRM_NAME>"
        out["purpose"] = "<PURPOSE>"
        out["run_order"] = [
            {"arm": (CONTROL if item["arm"] == CONTROL else "<CAND_ARM>"),
             "seed": item["seed"]}
            for item in out["run_order"]]
        cm = out["capacity_match"]
        cm["candidate_arm"] = "<CAND_ARM>"
        cm["expected_params"] = {
            (CONTROL if k == CONTROL else "<CAND_ARM>"): (
                v if k == CONTROL else "<CAND_PARAMS>")
            for k, v in cm["expected_params"].items()}
        cm["paired_delta_params_candidate_minus_control"] = "<DELTA>"
        cm["paired_delta_pct_vs_control"] = "<PCT>"
        # Candidate arm spec: normalize candidate-specific fields only.
        arm_spec = out["arms"].pop(arm)
        out["arms"]["<CAND_ARM>"] = {
            "family": arm_spec["family"],
            "description": "<DESC>",
            "source": arm_spec["source"],
            "extra_files": arm_spec["extra_files"],
            "model": arm_spec["model"],
            "expected_params": "<CAND_PARAMS>",
            "param_delta_vs_baseline_pct": "<PCT>",
            "param_matched": arm_spec["param_matched"],
            "cli_args": [
                "<DM>" if i > 0 and arm_spec["cli_args"][i - 1] ==
                "--depth-mix" else ("--depth-mix" if tok == "--depth-mix"
                                    else tok)
                for i, tok in enumerate(arm_spec["cli_args"])],
            "documented_defaults": {
                **{k: v for k, v in arm_spec["documented_defaults"].items()
                   if k not in ("depth_mix", "params",
                                "capacity_delta_params_vs_control",
                                "depth_mix_params")},
                "depth_mix": "<DM>", "params": "<CAND_PARAMS>",
                "capacity_delta_params_vs_control": "<DELTA>",
                "depth_mix_params": "<DELTA>"},
            "expected_config_subset": {
                **{k: v for k, v in
                   arm_spec["expected_config_subset"].items()
                   if k != "depth_mix"},
                "depth_mix": "<DM>"},
            "caveats": ["<CAVEAT>"] * len(arm_spec["caveats"]),
        }
        # Decision: candidate-specific fields; only candidate-specific
        # prose fields are normalized (shared criterion/rule text stays as-is).
        out["decision"]["candidate"] = "<CAND>"
        out["decision"]["candidate_arm"] = "<CAND_ARM>"
        for field in ("pass_rule", "fairness", "no_claim"):
            out["decision"][field] = norm_strings(
                out["decision"][field], cand)
        return out

    ns = normalize(cs, "static_vec")
    nd = normalize(cd, "dynamic_scalar")
    assert json.dumps(ns, sort_keys=True) == json.dumps(nd, sort_keys=True)
    # Shared sections are literally identical.
    for key in ("recipe", "corpus", "eval", "runner", "resume", "budget",
                "seed_scan", "source_manifest", "optimizer"):
        assert cs[key] == cd[key], key
    assert cs["arms"][CONTROL] == cd["arms"][CONTROL]
    assert cs["capacity_match"]["criterion"] == \
        cd["capacity_match"]["criterion"]
    assert cs["capacity_match"]["baseline_params"] == \
        cd["capacity_match"]["baseline_params"] == schema.BASELINE_PARAMS
    assert cs["capacity_match"]["tolerance_pct"] == \
        cd["capacity_match"]["tolerance_pct"] == 0.10


def test_config_validation_rejects_tampering():
    cfg = load_cfg(SCREEN_KEY)
    assert schema.validate_config(cfg) == []
    cases = []
    c = copy.deepcopy(cfg); c["seeds"] = [20270203]; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["screen_threshold_nats"] = -0.02; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_threshold_nats"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["tie_break"]["practical_tie_choice"] = "dynamic_scalar"; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_go_if_neither_passes"] = False; cases.append(c)
    c = copy.deepcopy(cfg); c["decision"]["no_claim"] = "a release claim"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][STATIC]["expected_params"] = 63027047; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][STATIC]["cli_args"].remove("--depth-mix"); cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][STATIC]["cli_args"].append("--modern-block"); cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][STATIC]["expected_config_subset"]["depth_mix"] = "none"; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][CONTROL]["cli_args"].extend(["--depth-mix", "static_vec"]); cases.append(c)
    c = copy.deepcopy(cfg); c["recipe"]["steps"] = 3051; cases.append(c)
    c = copy.deepcopy(cfg); c["capacity_match"]["tolerance_pct"] = 1.0; cases.append(c)
    c = copy.deepcopy(cfg); c["budget"]["ttl_hours"] = 99.0; cases.append(c)
    c = copy.deepcopy(cfg); c["budget"]["spend_cap_usd"] = 99.0; cases.append(c)
    c = copy.deepcopy(cfg); c["budget"]["estimated_wall_hours"] = 9.0; cases.append(c)
    c = copy.deepcopy(cfg); c["runner"]["workspace"] = "/workspace/other"; cases.append(c)
    c = copy.deepcopy(cfg); c["run_order"] = list(reversed(c["run_order"])); cases.append(c)
    c = copy.deepcopy(cfg); c["optimizer"]["muon_lr"] = 0.01; cases.append(c)
    c = copy.deepcopy(cfg); c["optimizer"]["optimizer_routing"] = "all Muon"; cases.append(c)
    c = copy.deepcopy(cfg); c["corpus"]["shard_sha256"] = "0" * 64; cases.append(c)
    c = copy.deepcopy(cfg); c["eval"]["windows"] = 32; cases.append(c)
    c = copy.deepcopy(cfg); c["seed_scan"]["method"] = "short"; cases.append(c)
    c = copy.deepcopy(cfg); c["source_manifest"]["files"]["src/atomzero/muon.py"]["blob_sha1"] = "0" * 40; cases.append(c)
    c = copy.deepcopy(cfg); c["arms"][STATIC]["source"]["commit"] = "0" * 40; cases.append(c)
    for bad in cases:
        assert schema.validate_config(bad), "expected validation failure"
    for key in (CS_KEY, CD_KEY):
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
        bad["decision"]["candidate"] = "static_vec" if key == CD_KEY \
            else "dynamic_scalar"
        assert schema.validate_config(bad)
        bad = copy.deepcopy(cfgc)
        bad["arms"][schema.CANDIDATE_TO_ARM[cfgc["candidate"]]][
            "expected_config_subset"]["depth_mix"] = "none"
        assert schema.validate_config(bad)


def test_umbrella_validation_rejects_tampering():
    path = RESEARCH / schema.UMBRELLA_CONFIG_FILE
    raw = path.read_bytes()
    cfg = json.loads(raw)
    assert schema.validate_umbrella_config(cfg, raw) == []
    bad = copy.deepcopy(cfg); bad["phases"][SCREEN_KEY]["seeds"] = [20270203]
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][STATIC]["expected_params"] = 63027047
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["arms"][DYNAMIC]["depth_mix"] = "static_vec"
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["selected_seeds"]["screen"] = 20270203
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg); bad["source_commit"] = schema.EXPECTED_BASE_COMMIT
    assert schema.validate_umbrella_config(bad)
    bad = copy.deepcopy(cfg)
    bad["decision_summary"]["candidate_launch_rule"] = "launch both"
    assert schema.validate_umbrella_config(bad)
    assert schema.validate_umbrella_config(cfg, raw + b" ")


# ---------------------------------------------------------------------------
# CPU architecture, params, trainer args
# ---------------------------------------------------------------------------

def _model_for(arm: str):
    from atomzero.transformer import TransformerLM
    cfg = load_cfg(SCREEN_KEY)
    spec = cfg["arms"][arm]
    model_cfg = spec["model"]
    sub = spec["expected_config_subset"]
    return TransformerLM(
        8192, model_cfg["dim"], model_cfg["layers"], model_cfg["heads"],
        model_cfg["ff"], max_seq=512, causal_sdpa=True,
        modern_block=True, depth_mix=sub["depth_mix"])


def test_cpu_exact_params_and_capacity():
    for arm, params in EXPECTED_PARAMS.items():
        torch.manual_seed(0)
        model = _model_for(arm)
        assert sum(p.numel() for p in model.parameters()) == params
        assert model.config_dict() == \
            load_cfg(SCREEN_KEY)["arms"][arm]["expected_config_subset"]
        assert model.depth_mix == (load_cfg(SCREEN_KEY)["arms"][arm][
            "expected_config_subset"]["depth_mix"])
        pct = (params - schema.BASELINE_PARAMS) / schema.BASELINE_PARAMS * 100
        assert abs(pct) <= schema.CAPACITY_TOLERANCE_PCT
        assert params <= schema.BASELINE_PARAMS * 1.001
    assert EXPECTED_PARAMS[STATIC] - EXPECTED_PARAMS[CONTROL] == 21504
    assert EXPECTED_PARAMS[DYNAMIC] - EXPECTED_PARAMS[CONTROL] == 21532
    dense = schema.DENSE_BASELINE_PARAMS
    from atomzero.transformer import TransformerLM
    dense_model = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512,
                                causal_sdpa=True)
    assert sum(p.numel() for p in dense_model.parameters()) == dense
    assert schema.CAPACITY_TOLERANCE_PCT == 0.10
    assert schema.EXPECTED_PARAMS[STATIC] == 63048551
    assert schema.EXPECTED_PARAMS[DYNAMIC] == 63048579
    # Layer parameter counts.
    torch.manual_seed(0)
    static = _model_for(STATIC)
    assert tuple(static.depth_mix_static.shape) == (28, 768)
    torch.manual_seed(0)
    dynamic = _model_for(DYNAMIC)
    assert len(dynamic.depth_mix_dynamic) == 7
    assert sum(p.numel() for n, p in dynamic.named_parameters()
               if "depth_mix" in n) == 21532
    assert sum(layer.out_features for layer in dynamic.depth_mix_dynamic) == 28
    assert sum(layer.weight.numel() for layer in dynamic.depth_mix_dynamic) == \
        21504


def test_trainer_flags_and_config_semantics():
    from research.train_dense_lm import build_parser
    from atomzero.transformer import TransformerLM
    base_flags = [
        "--dim", "768", "--layers", "8", "--heads", "12", "--ff", "2048",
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
        CONTROL: ["--modern-block"] + muon_flags,
        STATIC: ["--modern-block", "--depth-mix", "static_vec"] + muon_flags,
        DYNAMIC: ["--modern-block", "--depth-mix", "dynamic_scalar"] + muon_flags,
    }
    for arm, cli in expected_cli.items():
        arm_cfg = cfg["arms"][arm]
        assert arm_cfg["cli_args"] == cli
        args = build_parser().parse_args(base_flags + cli)
        assert args.optimizer == "muon"
        assert args.muon_lr == 0.02 and args.muon_momentum == 0.95
        assert args.muon_ns_steps == 5 and args.muon_wd == 0.1
        assert args.muon_scale == "standard"
        assert not args.muon_no_nesterov
        assert args.depth_mix == arm_cfg["expected_config_subset"]["depth_mix"]
        torch.manual_seed(0)
        model = TransformerLM(8192, 768, 8, 12, args.ff, max_seq=args.seq,
                              causal_sdpa=args.causal_sdpa,
                              modern_block=args.modern_block,
                              depth_mix=args.depth_mix)
        assert model.config_dict() == arm_cfg["expected_config_subset"]
        assert sum(p.numel() for p in model.parameters()) == \
            EXPECTED_PARAMS[arm]
    for key in (SCREEN_KEY, CS_KEY, CD_KEY):
        c = load_cfg(key)
        assert c["recipe"]["steps"] == 3052
        assert c["recipe"]["tokens"] == 400031744
        assert c["eval"]["windows"] == 64
        assert c["corpus"]["shard_sha256"] == (
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")
        assert c["optimizer"] == {**schema.EXPECTED_OPTIMIZER,
                                  "note": c["optimizer"]["note"]}
        for arm in c["arms"]:
            assert "--modern-block" in c["arms"][arm]["cli_args"]
            assert "--depth-mix" in c["arms"][arm]["cli_args"] \
                or arm == CONTROL


def test_tiny_and_full_cpu_forward_and_causality():
    from atomzero.transformer import TransformerLM
    from research.train_dense_lm import forward_checkpointed
    x = torch.randint(0, 8192, (1, 12))
    for arm in (CONTROL, STATIC, DYNAMIC):
        torch.manual_seed(0)
        model = _model_for(arm).eval()
        with torch.no_grad():
            logits = model(x)
            ckpt = forward_checkpointed(model, x)
        assert logits.shape == (1, 12, 8192)
        assert torch.isfinite(logits).all()
        assert torch.equal(logits, ckpt)
        del model, logits, ckpt
    # Tiny causality + zero-init equality.
    tx = torch.randint(0, 64, (2, 9))
    changed = tx.clone()
    changed[:, 5:] = (changed[:, 5:] + 7) % 64
    torch.manual_seed(3)
    control = TransformerLM(64, 32, 4, 4, 64, max_seq=16,
                            causal_sdpa=True, modern_block=True).eval()
    with torch.no_grad():
        yc = control(tx)
    for arm in (STATIC, DYNAMIC):
        torch.manual_seed(3)
        cand = TransformerLM(64, 32, 4, 4, 64, max_seq=16,
                             causal_sdpa=True, modern_block=True,
                             depth_mix=load_cfg(SCREEN_KEY)["arms"][arm][
                                 "expected_config_subset"]["depth_mix"]).eval()
        with torch.no_grad():
            y0 = cand(tx)
        assert torch.equal(y0, yc)
        with torch.no_grad():
            if arm == STATIC:
                cand.depth_mix_static.normal_(std=0.03)
            else:
                for layer in cand.depth_mix_dynamic:
                    layer.weight.normal_(std=0.03)
                    layer.bias.normal_(std=0.03)
            y1 = cand(tx)
            y2 = cand(changed)
        assert torch.allclose(y1[:, :5], y2[:, :5], atol=0, rtol=0)
        assert not torch.equal(y1[:, 5:], y2[:, 5:])


# ---------------------------------------------------------------------------
# Screen aggregate gate tests
# ---------------------------------------------------------------------------

def test_screen_no_go_one_pass_both_pass_and_tie_break(tmp_path: Path):
    # NO-GO: neither reaches -0.01.
    art = make_screen_artifacts(
        tmp_path / "nogo", default_screen_losses(3.20, 3.195, 3.192))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "nogo.json")
    assert rc == 0 and probs == [] and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "NO-GO"
    assert s["overall"]["gate_pass"] is False
    assert s["overall"]["selected_candidate"] is None
    assert s["overall"]["selected_arm"] is None
    assert s["overall"]["conditions"]["static_vec_passed"] is False
    assert s["overall"]["conditions"]["dynamic_scalar_passed"] is False
    assert s["aggregate"]["candidates"]["static_vec"]["delta_vs_control_nats"] == \
        pytest.approx(3.195 - 3.20)
    assert s["aggregate"]["capacity_match"][
        "all_runs_actual_params_match_expected"] is True
    assert s["overall"]["tie_break"]["applied"] is False
    assert s["aggregate"]["tie_break"]["choice"] == "static_vec"

    # One pass: static passes, dynamic fails.
    art = make_screen_artifacts(
        tmp_path / "one_static", default_screen_losses(3.20, 3.18, 3.195))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "one_static.json")
    assert rc == 0 and s["integrity_ok"]
    assert s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["gate_pass"] is True
    assert s["overall"]["selected_candidate"] == "static_vec"
    assert s["overall"]["selected_arm"] == STATIC
    assert s["overall"]["tie_break_applied"] is False
    assert s["overall"]["selection_reason"] == \
        "only static_vec passed the screen threshold"

    # One pass: dynamic passes, static fails.
    art = make_screen_artifacts(
        tmp_path / "one_dynamic", default_screen_losses(3.20, 3.195, 3.18))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "one_dynamic.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "dynamic_scalar"
    assert s["overall"]["selected_arm"] == DYNAMIC
    assert s["overall"]["tie_break_applied"] is False

    # Both pass: clear lower loss (diff 0.02 > 0.005) -> dynamic.
    art = make_screen_artifacts(
        tmp_path / "both_low", default_screen_losses(3.20, 3.15, 3.13))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_low.json")
    assert rc == 0 and s["overall"]["verdict"] == "CANDIDATE_SELECTED"
    assert s["overall"]["selected_candidate"] == "dynamic_scalar"
    assert s["overall"]["tie_break_applied"] is False
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.02)

    # Both pass: |diff| == 0.005 exactly -> tie-break chooses static_vec.
    art = make_screen_artifacts(
        tmp_path / "both_tie", default_screen_losses(3.20, 3.15, 3.145))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "static_vec"
    assert s["overall"]["tie_break_applied"] is True
    assert s["overall"]["tie_break"]["applied"] is True
    assert s["aggregate"]["tie_break"]["applied"] is True
    assert s["aggregate"]["abs_eval_loss_diff_candidates_nats"] == \
        pytest.approx(0.005)
    assert "tie-break" in s["overall"]["selection_reason"]

    # 0.0049 diff (<= 0.005) -> static_vec even though dynamic lower.
    art = make_screen_artifacts(
        tmp_path / "both_tie2", default_screen_losses(3.20, 3.15, 3.1451))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_tie2.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "static_vec"
    assert s["overall"]["tie_break_applied"] is True

    # diff just above 0.005 -> lower loss dynamic.
    art = make_screen_artifacts(
        tmp_path / "both_above", default_screen_losses(3.20, 3.15, 3.1449))
    rc, s, probs = run_agg(art, SCREEN_KEY, tmp_path / "both_above.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "dynamic_scalar"
    assert s["overall"]["tie_break_applied"] is False


def test_screen_threshold_boundary_1e12(tmp_path: Path):
    control = 3.20
    exact = control - 0.01
    art = make_screen_artifacts(
        tmp_path / "exact", default_screen_losses(control, exact, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "exact.json")
    assert rc == 0 and s["overall"]["conditions"]["static_vec_passed"] is True
    assert s["overall"]["selected_candidate"] == "static_vec"
    inside = control - 0.01 + 0.5e-12
    art = make_screen_artifacts(
        tmp_path / "inside", default_screen_losses(control, inside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "inside.json")
    assert rc == 0 and s["overall"]["conditions"]["static_vec_passed"] is True
    outside = control - 0.01 + 2e-12
    art = make_screen_artifacts(
        tmp_path / "outside", default_screen_losses(control, outside, 3.30))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "outside.json")
    assert rc == 0 and s["overall"]["conditions"]["static_vec_passed"] is False
    assert s["overall"]["verdict"] == "NO-GO"
    art = make_screen_artifacts(
        tmp_path / "both_exact", default_screen_losses(control, exact, exact))
    rc, s, _ = run_agg(art, SCREEN_KEY, tmp_path / "both_exact.json")
    assert rc == 0 and s["overall"]["selected_candidate"] == "static_vec"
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
    static_id = schema.run_id_for(STATIC, SCREEN_SEED)
    dynamic_id = schema.run_id_for(DYNAMIC, SCREEN_SEED)

    expect_no_data(base, "missing_run",
                   lambda d: shutil.rmtree(d / dynamic_id))
    expect_no_data(base, "missing_eval",
                   lambda d: (d / static_id / "eval.json").unlink())
    expect_no_data(base, "extra_wrong_seed_dir",
                   lambda d: (d / f"{CONTROL}_s20270203").mkdir())
    expect_no_data(base, "extra_arm_dir",
                   lambda d: (d / f"depthmix_extra_s{SCREEN_SEED}").mkdir())
    expect_no_data(base, "extra_file",
                   lambda d: (d / "notes.txt").write_text("extra"))
    expect_no_data(base, "corrupt_run",
                   lambda d: (d / static_id / "run.json").write_text("{bad"))
    expect_no_data(base, "corrupt_eval",
                   lambda d: (d / static_id / "eval.json").write_text("{bad"))
    expect_no_data(base, "run_not_object",
                   lambda d: (d / static_id / "run.json").write_text("[]"))
    expect_no_data(base, "eval_two_entries",
                   lambda d: (d / static_id / "eval.json").write_text(
                       json.dumps(json.loads((d / static_id / "eval.json")
                                             .read_text()) * 2)))
    expect_no_data(base, "duplicate_run_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, STATIC, SCREEN_SEED, 3.17,
                       duplicate_run_key="seed"))
    expect_no_data(base, "duplicate_eval_key",
                   lambda d: write_run_pair(
                       load_cfg(SCREEN_KEY), d, STATIC, SCREEN_SEED, 3.17,
                       duplicate_eval_key="ppl"))

    def mutate_run(field, value):
        def fn(d):
            p = d / static_id / "run.json"
            obj = json.loads(p.read_text())
            obj[field] = value
            _write_json(p, obj)
        return fn

    for field, value in [
            ("harness", "other"), ("phase", "confirmation"),
            ("phase_key", CS_KEY), ("candidate", "dynamic_scalar"),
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
            ("peak_rss_mb", -1), ("optimizer_name", "adamw"),
            ("ppl", -1.0), ("bpb", -1.0)]:
        expect_no_data(base, f"tamper_run_{field}", mutate_run(field, value))
    expect_no_data(base, "tamper_run_optimizer_config",
                   mutate_run("optimizer_config",
                              {"muon_lr": 0.01, "muon_momentum": 0.95,
                               "muon_ns_steps": 5, "muon_nesterov": True,
                               "muon_wd": 0.1, "muon_scale": "standard"}))

    def mutate_eval(mut, name):
        def fn(d):
            p = d / static_id / "eval.json"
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
            ("eval_config_modern_false", lambda e: e["config"].__setitem__(
                "modern_block", False)),
            ("eval_config_rope_false", lambda e: e["config"].__setitem__(
                "rope", False)),
            ("eval_config_depth_mix_wrong", lambda e: e["config"].__setitem__(
                "depth_mix", "none")),
            ("eval_config_ttt", lambda e: e["config"].__setitem__(
                "ttt", {"enabled": True})),
            ("eval_config_speedrun", lambda e: e["config"].__setitem__(
                "speedrun_tricks", True)),
            ("eval_config_ff", lambda e: e["config"].__setitem__("ff", 1024)),
            ("eval_config_layers", lambda e: e["config"].__setitem__(
                "layer_types", ["linear"] * 8)),
            ("eval_config_ratio", lambda e: e["config"].__setitem__(
                "linear_attn_ratio", 0.75)),
            ("eval_config_extra", lambda e: e["config"].__setitem__(
                "extra", 1)),
    ]:
        expect_no_data(base, f"tamper_{name}", mutate_eval(mut, name))

    def mismatch_loss(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 3.0
        _write_json(p, obj)
    expect_no_data(base, "tamper_run_eval_loss_mismatch", mismatch_loss)

    def cmd_replace(flag, value):
        def fn(d):
            p = d / static_id / "run.json"
            obj = json.loads(p.read_text())
            idx = obj["cmd"].index(flag)
            obj["cmd"][idx + 1] = value
            _write_json(p, obj)
        return fn
    expect_no_data(base, "tamper_cmd_step", cmd_replace("--steps", "3051"))
    expect_no_data(base, "tamper_cmd_ff", cmd_replace("--ff", "1024"))
    expect_no_data(base, "tamper_cmd_lr", cmd_replace("--lr", "0.001"))
    expect_no_data(base, "tamper_cmd_depth_mix", cmd_replace(
        "--depth-mix", "dynamic_scalar"))

    def add_bad_flag(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        obj["cmd"].append("--max-tokens")
        obj["cmd"].append("1")
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_forbidden_flag", add_bad_flag)

    def del_flag(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        del obj["cmd"][obj["cmd"].index("--no-checkpoint")]
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_no_checkpoint", del_flag)

    def cmd_drop_muon(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--optimizer")
        del obj["cmd"][i:i + 2]
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_drop_muon", cmd_drop_muon)

    def cmd_drop_depth_mix(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--depth-mix")
        del obj["cmd"][i:i + 2]
        _write_json(p, obj)
    expect_no_data(base, "tamper_cmd_drop_depth_mix", cmd_drop_depth_mix)

    def eval_cmd_windows(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        i = obj["eval_cmd"].index("--windows")
        obj["eval_cmd"][i + 1] = "32"
        _write_json(p, obj)
    expect_no_data(base, "tamper_eval_cmd_windows", eval_cmd_windows)

    def tamper_corpus(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        obj["corpus"]["sha256"] = "0" * 64
        _write_json(p, obj)
    expect_no_data(base, "tamper_corpus_sha", tamper_corpus)

    def tamper_ckpt(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        obj["checkpoint"]["step"] = 3000
        _write_json(p, obj)
    expect_no_data(base, "tamper_ckpt_step", tamper_ckpt)

    def tamper_arch(d):
        p = d / static_id / "run.json"
        obj = json.loads(p.read_text())
        obj["architecture_config"]["depth_mix"] = "dynamic_scalar"
        _write_json(p, obj)
    expect_no_data(base, "tamper_arch_config", tamper_arch)

    def swap_control_eval(d):
        p = d / ctrl_id / "run.json"
        obj = json.loads(p.read_text())
        obj["eval_loss"] = 1.0
        _write_json(p, obj)
    expect_no_data(base, "tamper_control_loss_mismatch", swap_control_eval)


# ---------------------------------------------------------------------------
# Confirmation aggregate gate tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", [CS_KEY, CD_KEY])
def test_confirmation_pass_fail_gate(tmp_path: Path, key: str):
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    losses = default_confirm_losses(key, (-0.10, -0.11, -0.12))
    art = make_confirm_artifacts(tmp_path / f"{key}_pass", key, losses)
    rc, s, probs = run_agg(art, key, tmp_path / f"{key}_pass.json")
    assert rc == 0 and probs == [] and s["integrity_ok"] is True
    assert s["overall"]["verdict"] == "PASS"
    assert s["overall"]["gate_pass"] is True
    assert s["phase_key"] == key
    assert s["candidate"] == cfg["candidate"]
    assert s["aggregate"]["n_runs_total"] == 6
    assert s["aggregate"]["n_runs_valid"] == 6
    assert s["aggregate"]["n_seeds"] == 3
    assert s["aggregate"]["n_seeds_valid"] == 3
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
    # PASS order is control then candidate per seed.
    order = schema.expected_run_order_from_cfg(cfg)
    assert order == [
        (CONTROL, CONFIRM_SEEDS[0]), (cand, CONFIRM_SEEDS[0]),
        (CONTROL, CONFIRM_SEEDS[1]), (cand, CONFIRM_SEEDS[1]),
        (CONTROL, CONFIRM_SEEDS[2]), (cand, CONFIRM_SEEDS[2]),
    ]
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
    # NO-DATA with only 5 runs (missing a run cannot be rescued).
    bad_art = make_confirm_artifacts(
        tmp_path / f"{key}_five", key, losses)
    shutil.rmtree(bad_art / schema.run_id_for(cand, CONFIRM_SEEDS[2]))
    rc, s, probs = run_agg(bad_art, key, tmp_path / f"{key}_five.json")
    assert rc == 1 and s["overall"]["verdict"] == "NO-DATA"
    assert probs


@pytest.mark.parametrize("key", [CS_KEY, CD_KEY])
def test_confirmation_threshold_boundary_1e12(tmp_path: Path, key: str):
    deltas = (-0.01, -0.01, -0.01)
    art = make_confirm_artifacts(
        tmp_path / f"{key}_exact", key,
        default_confirm_losses(key, deltas))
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


@pytest.mark.parametrize("key", [CS_KEY, CD_KEY])
def test_confirmation_fail_closed_cases(tmp_path: Path, key: str):
    cfg = load_cfg(key)
    cand = cfg["decision"]["candidate_arm"]
    other = STATIC if cand == DYNAMIC else DYNAMIC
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
    expect_no_data("extra_dir", lambda d: (d / f"{ctrl}_s20270203").mkdir())
    expect_no_data("extra_wrong_candidate",
                   lambda d: (d / f"{other}_s20270205").mkdir())
    expect_no_data("extra_file", lambda d: (d / "extra.json").write_text("{}"))
    expect_no_data("corrupt_run",
                   lambda d: (d / r50 / "run.json").write_text("{bad"))
    expect_no_data("duplicate_seed_key",
                   lambda d: (d / r_ctrl / "run.json").write_text(
                       (d / r_ctrl / "run.json").read_text().replace(
                           '"seed": 20270205,',
                           '"seed": 20270205, "seed": 20270205,', 1)))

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
            ("arm", ctrl if cand != ctrl else other),
            ("round", "bad"), ("phase", "screen"), ("phase_key", SCREEN_KEY),
            ("candidate", "static_vec" if cfg["candidate"] == "dynamic_scalar"
             else "dynamic_scalar"),
            ("config_sha256_lf", "1" * 64),
            ("config_canonical_sha256", "1" * 64),
            ("source_manifest_sha256", "1" * 64),
            ("config_matches_expected", False),
            ("tokens", 1), ("steps", 3051), ("run_index", 99),
            ("optimizer_name", "adamw")]:
        expect_no_data(f"tamper_{field}", mutate_run(r50, field, value))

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
            ("eval_params", lambda e: e.__setitem__("params", 63027047)),
            ("eval_ppl_missing", lambda e: e.pop("ppl")),
            ("eval_bpb_negative", lambda e: e.__setitem__("bpb", -0.1)),
            ("eval_config_params", lambda e: e["config"].__setitem__(
                "params", 1)),
            ("eval_config_modern_false", lambda e: e["config"].__setitem__(
                "modern_block", False)),
            ("eval_config_rope_false", lambda e: e["config"].__setitem__(
                "rope", False)),
            ("eval_config_depth_mix_wrong", lambda e: e["config"].__setitem__(
                "depth_mix", "none")),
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
        obj["cmd"].remove("--muon-ns-steps")
        obj["cmd"].remove("5")
        _write_json(p, obj)
    expect_no_data("cmd_missing_muon_flag", cmd_tamper)

    def cmd_wrong_depth_mix(d):
        p = d / r50 / "run.json"
        obj = json.loads(p.read_text())
        i = obj["cmd"].index("--depth-mix")
        obj["cmd"][i + 1] = "dynamic_scalar" if cfg["candidate"] == "static_vec" \
            else "static_vec"
        _write_json(p, obj)
    expect_no_data("cmd_wrong_depth_mix", cmd_wrong_depth_mix)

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
    cfg = load_cfg(CS_KEY)
    art = make_confirm_artifacts(
        tmp_path / "art", CS_KEY, default_confirm_losses(CS_KEY))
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
                   str(CONFIG_PATHS[CS_KEY]), "--out",
                   str(tmp_path / "nodir.json")])
    s3 = json.loads((tmp_path / "nodir.json").read_text())
    assert rc == 1 and s3["overall"]["verdict"] == "NO-DATA"
    # Static config cannot aggregate dynamic artifacts.
    art_d = make_confirm_artifacts(
        tmp_path / "art_d", CD_KEY, default_confirm_losses(CD_KEY))
    rc, s4, _ = run_agg(art_d, CS_KEY, tmp_path / "mismatch.json")
    assert rc == 1 and s4["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Runner tests
# ---------------------------------------------------------------------------

def _make_fake_runner_env(monkeypatch, cfg: dict, losses_by_arm_seed: dict):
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
            "optimizer_name": "muon",
            "optimizer_config": copy.deepcopy(
                schema.EXPECTED_MUON_OPTIMIZER_CONFIG) | {
                    "betas": [0.9, 0.95], "weight_decay": 0.1, "eps": 1e-8},
            "base_lr": 0.0006, "warmup": 16,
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
    losses_s = {
        (CONTROL, SCREEN_SEED): 3.20,
        (STATIC, SCREEN_SEED): 3.18,
        (DYNAMIC, SCREEN_SEED): 3.195,
    }
    calls = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    st = json.loads((ws / "status_screen.json").read_text())
    assert st["state"] == "done" and st["phase_key"] == "screen"
    assert len(st["completed_runs"]) == 3
    art_s = ws / "artifacts" / "screen"
    rc_a, sum_s, probs_s = run_agg(art_s, SCREEN_KEY, tmp_path / "sum_s.json")
    assert rc_a == 0 and probs_s == [] and sum_s["integrity_ok"]
    assert sum_s["overall"]["selected_candidate"] == "static_vec"
    assert len(calls["train"]) == 3 and len(calls["eval"]) == 3
    # Optimizer metadata recorded and validated.
    run0 = json.loads((art_s / schema.run_id_for(CONTROL, SCREEN_SEED)
                       / "run.json").read_text())
    assert run0["optimizer_name"] == "muon"
    assert run0["optimizer_config"]["muon_lr"] == 0.02
    # Skip-valid resume: rerun with same workspace -> no train/eval calls.
    calls2 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--config", str(CONFIG_PATHS[SCREEN_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert calls2["train"] == [] and calls2["eval"] == []
    st2 = json.loads((ws / "status_screen.json").read_text())
    assert st2["state"] == "done" and st2["completed_runs"] == st["completed_runs"]
    # Confirmation static_vec in same workspace: phase isolation.
    cfg_50 = load_cfg(CS_KEY)
    losses_50 = default_confirm_losses(CS_KEY)
    calls3 = _make_fake_runner_env(monkeypatch, cfg_50, losses_50)
    rc = runner.main(["--phase", "confirmation", "--candidate", "static_vec",
                      "--config", str(CONFIG_PATHS[CS_KEY]),
                      "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_static_vec.json").is_file()
    assert (ws / "artifacts" / "confirmation_static_vec").is_dir()
    assert (ws / "status_screen.json").is_file()
    assert len(calls3["train"]) == 6
    rc_b, sum_c, probs_c = run_agg(
        ws / "artifacts" / "confirmation_static_vec", CS_KEY,
        tmp_path / "sum_c.json")
    assert rc_b == 0 and probs_c == [] and sum_c["overall"]["verdict"] == "PASS"
    # Confirmation dynamic_scalar in same workspace.
    cfg_d = load_cfg(CD_KEY)
    losses_d = default_confirm_losses(CD_KEY)
    calls4 = _make_fake_runner_env(monkeypatch, cfg_d, losses_d)
    rc = runner.main(["--phase", "confirmation", "--candidate",
                      "dynamic_scalar", "--workspace", str(ws)])
    assert rc == 0
    assert (ws / "status_confirmation_dynamic_scalar.json").is_file()
    assert (ws / "artifacts" / "confirmation_dynamic_scalar").is_dir()
    assert len(calls4["train"]) == 6
    rc_s2, sum_s2, _ = run_agg(art_s, SCREEN_KEY,
                               tmp_path / "sum_s_again.json")
    assert rc_s2 == 0 and sum_s2["overall"]["selected_candidate"] == "static_vec"
    # Partial checkpoint resume appends --resume.
    ws2 = _prepare_runner_ws(tmp_path / "ws_resume")
    rid0 = schema.run_id_for(CONTROL, SCREEN_SEED)
    run0d = ws2 / "artifacts" / "screen" / rid0
    (run0d / "ckpt").mkdir(parents=True)
    (run0d / "ckpt" / "model.pt").write_text("INTERMEDIATE", encoding="utf-8")
    calls5 = _make_fake_runner_env(monkeypatch, cfg_s, losses_s)
    rc = runner.main(["--phase", "screen", "--workspace", str(ws2)])
    assert rc == 0
    assert "--resume" in calls5["train"][0][2]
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
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG) | {
                "betas": [0.9, 0.95], "weight_decay": 0.1, "eps": 1e-8},
        "base_lr": 0.0006, "warmup": 16,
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


def test_runner_checkpoint_optimizer_validation():
    cfg = load_cfg(SCREEN_KEY)
    good = {
        "step": 3052, "seen": 400031744,
        "params": cfg["arms"][CONTROL]["expected_params"],
        "config": copy.deepcopy(
            cfg["arms"][CONTROL]["expected_config_subset"]),
        "optimizer_name": "muon",
        "optimizer_config": copy.deepcopy(
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG) | {
                "betas": [0.9, 0.95], "weight_decay": 0.1, "eps": 1e-8},
        "base_lr": 0.0006, "warmup": 16,
    }
    assert runner.checkpoint_matches_expected(cfg, CONTROL, good) is True
    for field, value in [
            ("optimizer_name", "adamw"),
            ("optimizer_config", dict(good["optimizer_config"],
                                      muon_lr=0.01)),
            ("base_lr", 0.001), ("warmup", 20)]:
        bad = copy.deepcopy(good)
        bad[field] = value
        assert runner.checkpoint_matches_expected(cfg, CONTROL, bad) is False
        assert runner.checkpoint_optimizer_problems(cfg, CONTROL, bad)
    bad = copy.deepcopy(good)
    bad["state"] = "ignored"
    assert runner.checkpoint_matches_expected(cfg, CONTROL, bad) is True


def test_runner_rejects_bad_phase_candidate_and_preflight(tmp_path: Path):
    assert runner.main(["--phase", "screen", "--candidate", "static_vec"]) == 2
    assert runner.main(["--phase", "confirmation"]) == 2
    assert runner.main(["--phase", "confirmation", "--candidate",
                        "static_vec", "--config",
                        str(CONFIG_PATHS[CD_KEY])]) == 2
    p, key = schema.resolve_config_path("screen", None, None, RESEARCH)
    assert key == SCREEN_KEY and p.name == schema.EXPECTED_CONFIG_FILE[SCREEN_KEY]
    p, key = schema.resolve_config_path("confirmation", "static_vec", None,
                                        RESEARCH)
    assert key == CS_KEY
    p, key = schema.resolve_config_path("confirmation", "dynamic_scalar", None,
                                        RESEARCH)
    assert key == CD_KEY
    with pytest.raises(ValueError):
        schema.resolve_config_path("screen", "static_vec", None, RESEARCH)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", None, None, RESEARCH)
    with pytest.raises(ValueError):
        schema.resolve_config_path("confirmation", "bogus", None, RESEARCH)


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def _pod_info_doc(name="atomzero-depthmix", pod_id="pod-id-1",
                  huid="huid-1", ip="10.0.0.5", port=22022):
    assert len(name) <= 30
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
    ul = staging / "research"
    ul.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG_PATHS[key],
                 staging / "research" / CONFIG_PATHS[key].name)
    shutil.copy2(RESEARCH / schema.UMBRELLA_CONFIG_FILE,
                 staging / "research" / schema.UMBRELLA_CONFIG_FILE)
    _write_json(staging / "pins.json", {"schema_version": 1})
    return {"staging": staging, "artifacts": art, "status": status_obj}


def _make_manifest(out_dir: Path, cfg: dict, staging: Path,
                   pod: dict) -> Path:
    key = cfg["phase_key"]
    prefix = f"depth_mix_{key}"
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
        "--aggregate-script", str(RESEARCH / "depth_mix_aggregate.py"),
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
    prefix = f"depth_mix_{key}"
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
                return subprocess.CompletedProcess(cmd, 0, "Removed pod\n", "")
            if cmd[1] == "ps":
                if scenario in ("removal_unverified", "recover_pod_still"):
                    if scenario == "recover_pod_still" and state["removed"]:
                        return subprocess.CompletedProcess(cmd, 0, "[]", "")
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps([pod]), "")
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
        if "depth_mix_aggregate.py" in " ".join(cmd):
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
                summary["overall"]["selected_candidate"] = "dynamic_scalar"
                summary["overall"]["selected_arm"] = DYNAMIC
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["selected_candidate"] = "dynamic_scalar"
                summary["aggregate"]["selected_arm"] = DYNAMIC
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["conditions"]["dynamic_scalar_passed"] = True
                summary["overall"]["tie_break"]["applied"] = False
                summary["overall"]["tie_break_applied"] = False
                summary["aggregate"]["tie_break"]["applied"] = False
                summary["aggregate"]["tie_break_applied"] = False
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
                summary["overall"]["selected_candidate"] = "dynamic_scalar"
                summary["overall"]["selected_arm"] = DYNAMIC
                summary["aggregate"]["selected_candidate"] = "dynamic_scalar"
                summary["aggregate"]["selected_arm"] = DYNAMIC
            elif scenario == "summary_tamper_tiebreak":
                # Both pass with diff 0.02 -> dynamic wins, tie=false; tamper
                # to static + tie=true must be rejected.
                summary["overall"]["tie_break_applied"] = True
                summary["overall"]["tie_break"]["applied"] = True
                summary["aggregate"]["tie_break_applied"] = True
                summary["aggregate"]["tie_break"]["applied"] = True
                summary["overall"]["selected_candidate"] = "static_vec"
                summary["overall"]["selected_arm"] = STATIC
                summary["aggregate"]["selected_candidate"] = "static_vec"
                summary["aggregate"]["selected_arm"] = STATIC
                summary["overall"]["gate_pass"] = True
                summary["aggregate"]["gate_pass"] = True
                summary["overall"]["conditions"]["static_vec_passed"] = True
                summary["overall"]["conditions"]["candidate_selected"] = True
                summary["overall"]["verdict"] = "CANDIDATE_SELECTED"
            elif scenario == "summary_tamper_tiebreak_field":
                summary["overall"]["tie_break"]["choice"] = "dynamic_scalar"
                summary["aggregate"]["tie_break"]["choice"] = "dynamic_scalar"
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
    (SCREEN_KEY, "success", "CANDIDATE_SELECTED", "static_vec"),
    (CS_KEY, "success", "PASS", None),
    (CD_KEY, "success", "PASS", None),
], ids=["screen", "confirm_static_vec", "confirm_dynamic_scalar"])
def test_watcher_success_phases_clears_stale_destroys_pod(
        tmp_path: Path, monkeypatch, key, scenario, expect_verdict,
        expect_sel):
    if key == SCREEN_KEY:
        losses = default_screen_losses(3.20, 3.18, 3.195)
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
    assert "STALE" not in p["done"].read_text()
    assert "STALE" not in p["summary"].read_text()
    assert calls["agg"] and calls["lium"]
    assert any("MISSING:" in s for s in calls["ssh"])
    assert any("tar -czf" in s for s in calls["ssh"])
    assert any("--exclude='artifacts/*/*/ckpt/model*.pt'" in s
               for s in calls["ssh"])


def test_watcher_no_go_and_fail_still_write_done(tmp_path: Path,
                                                 monkeypatch):
    losses = default_screen_losses(3.20, 3.195, 3.192)
    rc, p, _ = _run_watcher_scenario(
        tmp_path / "nogo", monkeypatch, SCREEN_KEY, "success", losses=losses)
    assert rc == 0
    done = json.loads(p["done"].read_text())
    assert done["summary_overall"]["verdict"] == "NO-GO"
    assert done["summary_overall"]["selected_candidate"] is None
    assert done["summary_overall"]["gate_pass"] is False
    assert done["pod_removed_verified"] is True
    losses = default_confirm_losses(CS_KEY, (-0.10, 0.02, -0.10))
    rc, p, _ = _run_watcher_scenario(
        tmp_path / "fail", monkeypatch, CS_KEY, "success", losses=losses,
        stale=True)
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
        sub.mkdir(parents=True, exist_ok=True)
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


def test_watcher_summary_tamper_verdict_selection_tiebreak(tmp_path: Path,
                                                           monkeypatch):
    for scenario in ("summary_tamper_verdict", "summary_tamper_selected",
                     "summary_tamper_tiebreak", "summary_tamper_tiebreak_field"):
        sub = tmp_path / scenario
        sub.mkdir(parents=True, exist_ok=True)
        if scenario == "summary_tamper_tiebreak":
            # Both pass, dynamic lower, tie false; tamper to static + tie true.
            losses = default_screen_losses(3.20, 3.15, 3.13)
        else:
            # Only static passes; tampering to dynamic selection/choice is
            # inconsistent with the per-run losses.
            losses = default_screen_losses(3.20, 3.18, 3.195)
        rc, p, _ = _run_watcher_scenario(
            sub, monkeypatch, SCREEN_KEY, scenario, losses=losses, stale=True)
        assert rc == 1, scenario
        assert not p["done"].exists()
        fail = json.loads(p["fail"].read_text())
        assert fail["reason"] == "summary_invalid", (scenario, fail)
        assert fail["pod_removed_verified"] is True
    sub = tmp_path / "conf_tamper"
    sub.mkdir(parents=True, exist_ok=True)
    rc, p, _ = _run_watcher_scenario(
        sub, monkeypatch, CS_KEY, "summary_tamper_verdict", stale=True)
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
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    rc = watch.main(_watch_args(
        "screen", None, tmp_path / "missing_pod.json", out_dir,
        CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "depth_mix_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_missing"
    assert not (out_dir / "depth_mix_screen_watch_done.json").exists()
    bad_pod = tmp_path / "multi_pod.json"
    _write_json(bad_pod, [_pod_info_doc(), _pod_info_doc(pod_id="pod-id-2",
                                                          huid="huid-2")])
    rc = watch.main(_watch_args(
        "screen", None, bad_pod, out_dir, CONFIG_PATHS[SCREEN_KEY],
        tmp_path))
    assert rc == 2
    fail = json.loads(
        (out_dir / "depth_mix_screen_watch_failed.json").read_text())
    assert fail["reason"] == "pod_info_invalid"
    bad2 = tmp_path / "bad_pod.json"
    _write_json(bad2, {"name": "x", "id": "y"})
    rc = watch.main(_watch_args(
        "screen", None, bad2, out_dir, CONFIG_PATHS[SCREEN_KEY], tmp_path))
    assert rc == 2
    assert json.loads(
        (out_dir / "depth_mix_screen_watch_failed.json").read_text()
    )["reason"] == "pod_info_invalid"


def test_watcher_ascii_safe_cp1254_output():
    code = (
        "import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
        "from research.depth_mix_watch import safe_print;"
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
    monkeypatch.setenv("DEPTHMIX_POLL_SECONDS", "7")
    monkeypatch.setenv("DEPTHMIX_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("DEPTHMIX_REMOTE_ROOT", "/workspace/custom")
    a = watch.parse_args(["--phase", "screen",
                          "--pod-info", str(tmp_path / "p.json")])
    assert a._phase_key == "screen"
    assert a._prefix == "depth_mix_screen"
    assert a.poll_seconds == 7.0 and a.timeout_hours == 3.5
    assert a.remote_tar == "/workspace/custom/depth_mix_screen_results.tar.gz"
    assert a._config_path == CONFIG_PATHS[SCREEN_KEY]
    monkeypatch.delenv("DEPTHMIX_POLL_SECONDS")
    monkeypatch.delenv("DEPTHMIX_TIMEOUT_HOURS")
    monkeypatch.delenv("DEPTHMIX_REMOTE_ROOT")
    b = watch.parse_args(["--phase", "confirmation", "--candidate",
                          "dynamic_scalar",
                          "--pod-info", str(tmp_path / "p2.json")])
    assert b._phase_key == CD_KEY
    assert b._prefix == "depth_mix_confirmation_dynamic_scalar"
    assert b.timeout_hours == 14.0
    assert b._config_path == CONFIG_PATHS[CD_KEY]
    assert b.remote_tar == (
        "/workspace/depthmix/"
        "depth_mix_confirmation_dynamic_scalar_results.tar.gz")
    c = watch.parse_args(["--phase", "confirmation", "--candidate",
                          "static_vec", "--config",
                          str(CONFIG_PATHS[CS_KEY]),
                          "--pod-info", str(tmp_path / "p3.json")])
    assert c._phase_key == CS_KEY and c.timeout_hours == 14.0
    d = watch.parse_args(["--phase", "confirmation", "--candidate",
                          "static_vec"])
    assert d.pod_info.endswith("lium_depth_mix_confirmation_static_vec.json")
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
    prefix = f"depth_mix_{key}"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    pod = _pod_info_doc()
    staging = tmp_path / "staging"
    _make_staging_tree(staging, cfg, default_screen_losses(3.20, 3.18, 3.195))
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
        if "depth_mix_aggregate.py" in " ".join(cmd):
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
        "--aggregate-script", str(RESEARCH / "depth_mix_aggregate.py"),
    ])
    assert rc == 0, (out_dir / f"{prefix}_watch_failed.json").read_text() \
        if (out_dir / f"{prefix}_watch_failed.json").exists() else "no fail"
    done = json.loads((out_dir / f"{prefix}_watch_done.json").read_text())
    assert done["recovered_local"] is True
    assert done["pod_removed_verified"] is True
    assert done["summary_overall"]["selected_candidate"] == "static_vec"
    assert calls["ssh"] == 0 and calls["scp"] == 0


def test_watcher_recover_local_tamper_and_pod_still_present(tmp_path: Path,
                                                            monkeypatch):
    cfg = load_cfg(CS_KEY)
    key = CS_KEY
    prefix = f"depth_mix_{key}"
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
        if "depth_mix_aggregate.py" in " ".join(cmd):
            raise AssertionError("aggregate must not run on invalid recovery")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    args = [
        "--phase", "confirmation", "--candidate", "static_vec",
        "--config", str(CONFIG_PATHS[key]), "--recover-local",
        "--out-dir", str(out_dir), "--ssh-key", str(tmp_path / "id"),
        "--known-hosts-dir", str(tmp_path / "kh"), "--lium-bin", "lium",
        "--python", sys.executable, "--aggregate-script",
        str(RESEARCH / "depth_mix_aggregate.py"),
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
        if "depth_mix_aggregate.py" in " ".join(cmd):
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
    prefix = f"depth_mix_{key}"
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
        if "depth_mix_aggregate.py" in " ".join(cmd):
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
    assert (out1 / "pins.json").is_file()
    pins = json.loads((out1 / "pins.json").read_text())
    assert set(pins["configs"]) == set(schema.PHASE_KEYS)
    assert pins["arms"] == list(schema.ALL_ARMS)
    assert len(pins["files"]) == res1["pins_count"]
    assert len(res1["files"]) == res1["pins_count"] + 1
    assert pins["base_commit"] == schema.EXPECTED_BASE_COMMIT
    assert pins["source_commit"] == schema.EXPECTED_SOURCE_COMMIT
    for item in pins["files"]:
        p = out1 / item["path"]
        assert p.is_file()
        assert p.stat().st_size == item["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
        assert b"\r\n" not in p.read_bytes(), item["path"]
    for key in schema.PHASE_KEYS:
        assert (out1 / "research" / schema.EXPECTED_CONFIG_FILE[key]).is_file()
        assert pins["configs"][key]["config_sha256"] == config_raw_sha(key)
    assert (out1 / "research" / schema.UMBRELLA_CONFIG_FILE).is_file()
    for name in ("start_depth_mix.sh", "status_depth_mix.py", "check_env.py",
                 "start_depth_mix_screen.sh",
                 "start_depth_mix_confirmation_static_vec.sh",
                 "start_depth_mix_confirmation_dynamic_scalar.sh",
                 "status_depth_mix_screen.py",
                 "status_depth_mix_confirmation_static_vec.py",
                 "status_depth_mix_confirmation_dynamic_scalar.py"):
        assert (out1 / name).is_file(), name
    for arm in schema.ALL_ARMS:
        for rel in bundle.arm_needed_files(arm, load_cfg(SCREEN_KEY)["arms"][arm]):
            assert (out1 / "arms" / arm / rel).is_file()
    names = tarfile.open(tar1, "r:gz").getnames()
    assert names == sorted(names)
    assert all(not n.endswith(".pyc") and "__pycache__" not in n
               for n in names)
    # Independent tar verification.
    sha_out = tmp_path / "sha.txt"
    sha_out.write_text(f"file=bundle1.tar\nbytes={res1['tar_bytes']}\n"
                       f"sha256={res1['tar_sha256']}\n", encoding="utf-8")
    rep = bundle.verify_tar(tar1, sha_out)
    assert rep["ok"] is True and rep["problems"] == []
    # Extract tar independently into a fresh dir outside the worktree.
    ext = tmp_path / "extracted"
    ext.mkdir()
    with tarfile.open(tar1, "r:gz") as tf:
        tf.extractall(ext)
    assert (ext / "pins.json").read_bytes() == (out1 / "pins.json").read_bytes()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("PYTHONPATH", None)
    r = subprocess.run(
        [sys.executable, str(ext / "check_env.py"), "--bundle", str(ext),
         "--pins", str(ext / "pins.json"), "--skip-cuda"],
        capture_output=True, text=True, env=env, timeout=120, cwd=str(tmp_path))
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
         "--skip-cuda"], capture_output=True, text=True, env=env,
        timeout=120, cwd=str(tmp_path))
    assert r2.returncode == 1
    rep2 = json.loads(r2.stdout)
    assert rep2["ok"] is False and rep2["errors"]
    # status helper generic + wrapper argument parsing on empty workspace.
    r3 = subprocess.run(
        [sys.executable, str(ext / "status_depth_mix.py"), "--phase",
         "screen", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60, cwd=str(tmp_path))
    assert r3.returncode == 0
    st = json.loads(r3.stdout)
    assert st["phase_key"] == "screen" and st["status"]["_error"]
    r4 = subprocess.run(
        [sys.executable, str(ext / "status_depth_mix.py"), "--phase",
         "confirmation", "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60, cwd=str(tmp_path))
    assert r4.returncode == 2
    for cand in ("static_vec", "dynamic_scalar"):
        r5 = subprocess.run(
            [sys.executable, str(ext / f"status_depth_mix_confirmation_{cand}.py"),
             "--workspace", str(tmp_path / "empty_ws")],
            capture_output=True, text=True, env=env, timeout=60,
            cwd=str(tmp_path))
        assert r5.returncode == 0, r5.stderr
        st5 = json.loads(r5.stdout)
        assert st5["phase_key"] == f"confirmation_{cand}"
    r6 = subprocess.run(
        [sys.executable, str(ext / "status_depth_mix_screen.py"),
         "--workspace", str(tmp_path / "empty_ws")],
        capture_output=True, text=True, env=env, timeout=60, cwd=str(tmp_path))
    assert r6.returncode == 0
    assert json.loads(r6.stdout)["phase_key"] == "screen"
    # Start wrappers embed phase/candidate args and generic accepts args.
    start_generic = (ext / "start_depth_mix.sh").read_text(encoding="utf-8")
    assert "PHASE=" in start_generic and "static_vec" in start_generic
    for cand in ("static_vec", "dynamic_scalar"):
        txt = (ext / f"start_depth_mix_confirmation_{cand}.sh").read_text(
            encoding="utf-8")
        assert f"--candidate {cand}" in txt
    assert "--phase screen" in (ext / "start_depth_mix_screen.sh").read_text(
        encoding="utf-8")
    # Extracted bundle runner preflight (CPU) for screen + both confirmations.
    env2 = dict(os.environ)
    env2["PYTHONPATH"] = os.pathsep.join([str(ext), str(ext / "src")])
    env2["PYTHONIOENCODING"] = "utf-8"
    env2["PYTHONDONTWRITEBYTECODE"] = "1"
    for phase_args, key in [
            (["--phase", "screen"], SCREEN_KEY),
            (["--phase", "confirmation", "--candidate", "static_vec"], CS_KEY),
            (["--phase", "confirmation", "--candidate", "dynamic_scalar"], CD_KEY)]:
        r7 = subprocess.run(
            [sys.executable, str(ext / "research" / "depth_mix_runner.py"),
             *phase_args, "--workspace", str(ext), "--preflight-only"],
            capture_output=True, text=True, env=env2, timeout=240,
            cwd=str(tmp_path))
        assert r7.returncode == 0, (key, r7.stderr + r7.stdout[-2000:])
        pre = json.loads(r7.stdout[r7.stdout.find("{"):])
        assert pre["ok"] is True and pre["pins_ok"] is True
        assert pre["phase_key"] == key
        assert set(pre["arms"]) == set(schema.EXPECTED_ARMS[key])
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
            "20270204", "20270205", "20270206", "20270207",
            "63,027,047", "63,048,551", "63,048,579", "21,504", "21,532",
            "static_vec", "dynamic_scalar", "0.005", "NO-GO", "NO-DATA",
            "CANDIDATE_SELECTED", "PASS", "FAIL", "seed_scan",
            "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e",
            "3.50", "5.50", "10 h", "14 h", "2.7", "5.0",
            "/workspace/depthmix", "atomzero-depthmix",
            "atomzero-depthmix-confirm", "start_depth_mix.sh",
            "status_depth_mix.py", "start_depth_mix_screen.sh",
            "status_depth_mix_confirmation_static_vec.py",
            "start_depth_mix_confirmation_dynamic_scalar.sh",
            "--recover-local", "checkpoint", "excluded",
            "no GPU training", "local-only", "long-context", "seq 512",
            "integrity_ok", "gate_pass", "selected_candidate"):
        assert needle.lower() in text.lower(), needle
