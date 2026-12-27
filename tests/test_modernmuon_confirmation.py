"""Tests for the pre-registered modern block + Muon confirmation package
(primary 3-candidate reuse config + paired fallback config)."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from research import modernmuon_confirmation_aggregate as agg
from research import modernmuon_confirmation_runner as runner
from research import modernmuon_confirmation_schema as schema
from research import modernmuon_confirmation_watch as watch
from research import build_modernmuon_confirmation_bundle as bundle

REPO = Path(__file__).resolve().parents[1]
MODES = ["reuse_modern_frozen", "paired"]
CONFIG_PATHS = {
    "reuse_modern_frozen": (
        REPO / "research" / "modernmuon_confirmation_config.json"),
    "paired": (
        REPO / "research" / "modernmuon_confirmation_paired_config.json"),
}
SEEDS = [20261227, 20261228, 20261229]
SCREEN1_SEED = 20261226
FROZEN_ARTIFACTS = Path(
    "C:/Users/biris/AppData/Local/Temp/opencode/modconf_artifacts/artifacts")
MODERN_CONFIG_PATH = Path(
    "C:/Users/biris/AppData/Local/Temp/opencode/modern_confirmation_wt/"
    "research/modern_confirmation_config.json")
FROZEN_IDS = [
    "modern_s20261227", "modern_s20261228", "modern_s20261229",
    "baseline_s20261227", "baseline_s20261228", "baseline_s20261229",
]
MODERN_PARAMS = 63027047
DENSE_PARAMS = 63389184


def load_cfg(mode: str) -> dict:
    return json.loads(CONFIG_PATHS[mode].read_text(encoding="utf-8"))


def config_sha(mode: str) -> str:
    return hashlib.sha256(CONFIG_PATHS[mode].read_bytes()).hexdigest()


def require_frozen() -> None:
    if not FROZEN_ARTIFACTS.is_dir():
        pytest.skip(f"frozen modern artifacts missing: {FROZEN_ARTIFACTS}")


def copy_frozen_artifacts(dst: Path, ids=None) -> None:
    require_frozen()
    ids = list(FROZEN_IDS if ids is None else ids)
    for rid in ids:
        out = dst / rid
        out.mkdir(parents=True, exist_ok=True)
        for name in ("run.json", "eval.json"):
            shutil.copy2(FROZEN_ARTIFACTS / rid / name, out / name)


def frozen_loss(rid: str) -> float:
    require_frozen()
    obj = json.loads(
        (FROZEN_ARTIFACTS / rid / "eval.json").read_text(encoding="utf-8"))
    entry = obj[0] if isinstance(obj, list) else obj
    return float(entry["loss"])


def train_cmd_for(cfg: dict, arm: str, seed: int,
                  workspace: str | None = None) -> list[str]:
    arm_cfg = schema.arm_spec_for(cfg, arm)
    model = arm_cfg["model"]
    r = cfg["recipe"]
    ws = workspace or cfg["runner"]["workspace"]
    rid = schema.run_id_for(arm, seed)
    cmd = [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/train_dense_lm.py",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--out", f"{ws}/artifacts/{rid}/ckpt",
        "--dim", str(model["dim"]), "--layers", str(model["layers"]),
        "--heads", str(model["heads"]), "--ff", str(model["ff"]),
        "--seq", str(r["seq"]), "--batch", str(r["batch"]),
        "--grad-accum", str(r["grad_accum"]), "--steps", str(r["steps"]),
        "--lr", str(r["lr"]), "--warmup", str(r["warmup"]),
        "--seed", str(seed), "--log-every", str(r["log_every"]),
        "--save-every", str(r["save_every"]), "--val-every",
        str(r["val_every"]), "--causal-sdpa", "--no-checkpoint",
    ]
    cmd += list(arm_cfg["cli_args"])
    return cmd


def eval_cmd_for(cfg: dict, arm: str, seed: int,
                 workspace: str | None = None) -> list[str]:
    ws = workspace or cfg["runner"]["workspace"]
    rid = schema.run_id_for(arm, seed)
    return [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/eval_pretrain.py",
        "--checkpoint", f"{ws}/artifacts/{rid}/ckpt",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--tokenizer", f"{ws}/data/chat_en_bpe8k.json",
        "--seq", "512", "--windows", "64", "--device", "cuda",
        "--out", f"{ws}/artifacts/{rid}/eval.json.tmp",
    ]


def set_flag(cmd: list[str], flag: str, value: str) -> list[str]:
    out = list(cmd)
    idx = out.index(flag)
    out[idx + 1] = value
    return out


def _eval_entry(cfg: dict, arm: str, seed: int, loss: float,
                params: int, bpb: float, ppl: float,
                workspace: str, eval_config: dict | None = None) -> dict:
    arm_cfg = schema.arm_spec_for(cfg, arm)
    rid = schema.run_id_for(arm, seed)
    return {
        "checkpoint": f"{workspace}/artifacts/{rid}/ckpt",
        "params": params,
        "config": (copy.deepcopy(eval_config)
                   if eval_config is not None
                   else copy.deepcopy(arm_cfg["expected_config_subset"])),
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


def write_our_run(
    artifacts: Path,
    cfg: dict,
    arm: str,
    seed: int,
    loss: float,
    *,
    wall: float = 3800.0,
    bpb: float | None = None,
    ppl: float | None = None,
    params: int | None = None,
    run_overrides: dict | None = None,
    eval_overrides: dict | None = None,
    eval_config: dict | None = None,
    extra_eval_entries: list | None = None,
    remove_run: bool = False,
    remove_eval: bool = False,
    corrupt_run: bool = False,
    corrupt_eval: bool = False,
    cfg_sha: str | None = None,
) -> None:
    arm_cfg = schema.arm_spec_for(cfg, arm)
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    expected_params = (params if params is not None
                       else arm_cfg["expected_params"])
    if bpb is None:
        bpb = 1.15
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    ws = cfg["runner"]["workspace"]
    subset = copy.deepcopy(arm_cfg["expected_config_subset"])
    run = {
        "schema_version": 1,
        "harness": "modernmuon_confirmation",
        "round": cfg["round"],
        "phase": cfg["phase"],
        "baseline_mode": cfg["baseline_mode"],
        "name": cfg["name"],
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "source": copy.deepcopy(arm_cfg["source"]),
        "source_commit": arm_cfg["source"]["commit"],
        "family": arm_cfg["family"],
        "model": copy.deepcopy(arm_cfg["model"]),
        "cli_args": list(arm_cfg["cli_args"]),
        "expected_config_subset": copy.deepcopy(subset),
        "architecture_config": copy.deepcopy(subset),
        "config_matches_expected": True,
        "optimizer_name": ("muon" if arm == schema.CANDIDATE_ARM
                           else "adamw"),
        "optimizer_config": (
            copy.deepcopy(schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
            if arm == schema.CANDIDATE_ARM else None),
        "cmd": train_cmd_for(cfg, arm, seed),
        "eval_cmd": eval_cmd_for(cfg, arm, seed),
        "tokens": 400031744,
        "steps": 3052,
        "train_wall_seconds": wall,
        "params": expected_params,
        "params_expected": expected_params,
        "param_delta_vs_baseline_pct": arm_cfg[
            "param_delta_vs_baseline_pct"],
        "eval_loss": loss,
        "corpus": {
            "path": f"{ws}/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000,
        },
        "config_sha256": cfg_sha if cfg_sha is not None else config_sha(
            cfg["baseline_mode"]),
    }
    if run_overrides:
        run.update(run_overrides)
    entry = _eval_entry(cfg, arm, seed, loss, expected_params, bpb, ppl, ws,
                        eval_config)
    if eval_overrides:
        entry.update(eval_overrides)
    eval_obj = [entry]
    if extra_eval_entries:
        eval_obj.extend(extra_eval_entries)
    if not remove_run:
        if corrupt_run:
            (run_dir / "run.json").write_text("{broken", encoding="utf-8")
        else:
            (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
    else:
        p = run_dir / "run.json"
        if p.exists():
            p.unlink()
    if not remove_eval:
        if corrupt_eval:
            (run_dir / "eval.json").write_text("not json", encoding="utf-8")
        else:
            (run_dir / "eval.json").write_text(
                json.dumps(eval_obj), encoding="utf-8")
    else:
        p = run_dir / "eval.json"
        if p.exists():
            p.unlink()


def write_synthetic_frozen_run(
    artifacts: Path,
    cfg: dict,
    arm: str,
    seed: int,
    loss: float,
    *,
    wall: float = 3600.0,
    bpb: float | None = None,
    ppl: float | None = None,
    params: int | None = None,
    run_overrides: dict | None = None,
    eval_overrides: dict | None = None,
    eval_config: dict | None = None,
    remove_run: bool = False,
    remove_eval: bool = False,
    corrupt_run: bool = False,
    corrupt_eval: bool = False,
) -> None:
    """Write a synthetic artifact in the prior modern-confirmation format."""
    arm_cfg = schema.arm_spec_for(cfg, arm)
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    expected_params = (params if params is not None
                       else arm_cfg["expected_params"])
    if bpb is None:
        bpb = 1.25 if arm == schema.DENSE_ARM else 1.15
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    ws = "/workspace/modconf"
    run = {
        "schema_version": 1,
        "name": schema.EXPECTED_MODERN_NAME,
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "run_index": 1 + SEEDS.index(seed) * 2,
        "source": copy.deepcopy(arm_cfg["source"]),
        "family": arm_cfg["family"],
        "config_arm": copy.deepcopy(arm_cfg),
        "cmd": train_cmd_for(cfg, arm, seed, workspace=ws),
        "eval_cmd": eval_cmd_for(cfg, arm, seed, workspace=ws),
        "tokens": 400031744,
        "steps": 3052,
        "train_wall_seconds": wall,
        "final_row": {"step": 3052, "tokens": 400031744,
                      "elapsed_s": wall},
        "final_train_val_loss": None,
        "params": expected_params,
        "params_expected": expected_params,
        "eval_loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "corpus": {
            "path": f"{ws}/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000,
        },
        "finished_utc": "2026-12-27T12:00:00Z",
    }
    if arm == "modern":
        run["config_arm"] = copy.deepcopy(arm_cfg)
    if run_overrides:
        run.update(run_overrides)
    entry = _eval_entry(cfg, arm, seed, loss, expected_params, bpb, ppl, ws,
                        eval_config)
    if eval_overrides:
        entry.update(eval_overrides)
    if not remove_run:
        if corrupt_run:
            (run_dir / "run.json").write_text("{broken", encoding="utf-8")
        else:
            (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
    else:
        p = run_dir / "run.json"
        if p.exists():
            p.unlink()
    if not remove_eval:
        if corrupt_eval:
            (run_dir / "eval.json").write_text("not json", encoding="utf-8")
        else:
            (run_dir / "eval.json").write_text(
                json.dumps([entry]), encoding="utf-8")
    else:
        p = run_dir / "eval.json"
        if p.exists():
            p.unlink()


def write_primary_valid(artifacts: Path, baseline_dir: Path,
                        deltas: list[float],
                        *, copy_dense: bool = True) -> list[float]:
    require_frozen()
    cfg = load_cfg("reuse_modern_frozen")
    ids = ["modern_s%d" % s for s in SEEDS]
    if copy_dense:
        ids += ["baseline_s%d" % s for s in SEEDS]
    copy_frozen_artifacts(baseline_dir, ids)
    base_losses = []
    for idx, (seed, delta) in enumerate(zip(SEEDS, deltas)):
        b_loss = frozen_loss(f"modern_s{seed}")
        base_losses.append(b_loss)
        write_our_run(artifacts, cfg, "modern_muon", seed,
                      b_loss + delta, wall=3750.0 + 100.0 * idx,
                      bpb=1.12, ppl=24.0)
    return base_losses


def write_paired_valid(artifacts: Path, dense_dir: Path | None,
                       deltas: list[float], *, write_dense: bool) -> None:
    cfg = load_cfg("paired")
    for idx, (seed, delta) in enumerate(zip(SEEDS, deltas)):
        b_loss = 3.10 + 0.01 * idx
        write_our_run(artifacts, cfg, "modern", seed, b_loss,
                      wall=3650.0 + 100.0 * idx, bpb=1.16, ppl=22.3)
        write_our_run(artifacts, cfg, "modern_muon", seed,
                      b_loss + delta, wall=3750.0 + 100.0 * idx,
                      bpb=1.12, ppl=22.0)
    if write_dense and dense_dir is not None:
        copy_frozen_artifacts(
            dense_dir, ["baseline_s%d" % s for s in SEEDS])


# ---------------------------------------------------------------------------
# Config pre-registration and validation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", MODES)
def test_config_pre_registration(mode: str):
    cfg = load_cfg(mode)
    assert schema.validate_config(cfg) == []
    assert schema.capacity_match_problems(cfg) == []
    assert cfg["schema_version"] == 1
    assert cfg["round"] == "modern_muon_confirmation_v1"
    assert cfg["baseline_mode"] == mode
    assert cfg["phase"] == "modern_muon"
    assert cfg["base_commit"] == "4bcefb6eda2dd199e84ed44fa12e27aec237c307"
    assert cfg["seeds"] == SEEDS
    assert all(s != SCREEN1_SEED for s in SEEDS)
    assert list(cfg["arms"]) == ["modern", "modern_muon"]
    assert cfg["arms"]["modern"]["expected_params"] == MODERN_PARAMS
    assert cfg["arms"]["modern_muon"]["expected_params"] == MODERN_PARAMS
    assert cfg["arms"]["modern"]["model"]["ff"] == 2048
    assert cfg["arms"]["modern_muon"]["model"]["ff"] == 2048
    assert cfg["arms"]["modern"]["model"] == cfg["arms"]["modern_muon"]["model"]
    assert cfg["arms"]["modern"]["cli_args"] == schema.MODERN_CLI_ARGS
    assert cfg["arms"]["modern_muon"]["cli_args"] == (
        schema.MODERN_CLI_ARGS + schema.MUON_CLI_ARGS)
    assert cfg["arms"]["modern"]["expected_config_subset"] == (
        cfg["arms"]["modern_muon"]["expected_config_subset"])
    assert cfg["dense_reference"]["expected_params"] == DENSE_PARAMS
    assert cfg["dense_reference"]["model"]["ff"] == 3072
    assert cfg["arms"]["modern_muon"]["optimizer_config"] == {
        "muon_lr": 0.02, "muon_momentum": 0.95, "muon_ns_steps": 5,
        "muon_nesterov": True, "muon_wd": 0.1, "muon_scale": "standard"}
    assert cfg["arms"]["modern_muon"]["source"]["commit"] == (
        "4bcefb6eda2dd199e84ed44fa12e27aec237c307")
    assert cfg["arms"]["modern_muon"]["source"]["branch"] == (
        "research/modern-muon-confirmation")
    assert cfg["arms"]["modern"]["source"]["commit"] == (
        "f6c68778dc62d5f5c85cb633975633116ea7c7f1")
    assert {k: v for k, v in cfg["optimizer"].items() if k != "note"} == (
        cfg["arms"]["modern_muon"]["optimizer"])
    assert cfg["recipe"]["steps"] == 3052
    assert cfg["recipe"]["tokens"] == 400031744
    assert cfg["recipe"]["seq"] == 512
    assert cfg["eval"]["windows"] == 64
    pin = cfg["modern_baseline_pin"]
    assert pin["config_sha256"] == (
        "9e58671e80ebae2d6a7fe55fc4704a0c615242a63995d3f9ecae6fc0948225d2")
    assert pin["canonical_config_sha256"] == (
        "a8abee1e0b75ad160b53e6b68b1afee0040df33e30748763e741bf15e4e695b4")
    assert pin["artifact_sha256"] == schema.EXPECTED_MODERN_ARTIFACT_SHA256
    assert set(pin["artifact_sha256"]) == set(FROZEN_IDS)
    for entry in pin["artifact_sha256"].values():
        assert len(entry["run_json_sha256"]) == 64
        assert len(entry["eval_json_sha256"]) == 64
    assert cfg["decision"]["all_runs_required"] == 6
    assert cfg["decision"]["candidate_arm"] == "modern_muon"
    assert cfg["decision"]["baseline_arm"] == "modern"
    assert cfg["decision"]["mean_delta_threshold_nats"] == -0.01
    assert cfg["decision"]["require_all_per_seed_deltas_negative"] is True
    assert cfg["decision"]["dense_reference_required_for_gate"] is False
    order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
    if mode == "reuse_modern_frozen":
        assert order == [("modern_muon", s) for s in SEEDS]
        assert cfg["budget"]["sequential_runs"] == 3
        assert cfg["runner"]["workspace"] == "/workspace/modernmuonconf"
        assert cfg["counterpart_config"].endswith(
            "modernmuon_confirmation_paired_config.json")
    else:
        assert order == [
            ("modern", 20261227), ("modern_muon", 20261227),
            ("modern", 20261228), ("modern_muon", 20261228),
            ("modern", 20261229), ("modern_muon", 20261229),
        ]
        assert cfg["budget"]["sequential_runs"] == 6
        assert cfg["runner"]["workspace"] == "/workspace/modernmuonconf_paired"
        assert cfg["counterpart_config"].endswith(
            "modernmuon_confirmation_config.json")
    assert cfg["budget"]["estimated_cost_usd"] <= cfg["budget"]["spend_cap_usd"]


def _config_mutations(cfg: dict):
    muts = []

    def add(desc, fn):
        m = copy.deepcopy(cfg)
        fn(m)
        muts.append((desc, m))

    add("schema_version", lambda m: m.update(schema_version=2))
    add("round", lambda m: m.update(round="wrong"))
    add("base_commit", lambda m: m.update(base_commit="0" * 40))
    add("name", lambda m: m.update(name="wrong"))
    add("baseline_mode", lambda m: m.update(
        baseline_mode="paired" if m["baseline_mode"] == "reuse_modern_frozen"
        else "reuse_modern_frozen"))
    add("seeds", lambda m: m.update(seeds=[20261227, 20261228, 20261230]))
    add("run_order", lambda m: m["run_order"].append(
        {"arm": "modern", "seed": 20261227}))
    add("arm_params", lambda m: m["arms"]["modern_muon"].update(
        expected_params=DENSE_PARAMS))
    add("arm_ff", lambda m: m["arms"]["modern_muon"]["model"].update(ff=3072))
    add("arm_cli_args", lambda m: m["arms"]["modern_muon"].update(
        cli_args=m["arms"]["modern_muon"]["cli_args"][:-2]))
    add("arm_missing_modern_flag", lambda m: m["arms"]["modern"].update(
        cli_args=[]))
    add("arm_source_commit", lambda m: m["arms"]["modern_muon"][
        "source"].update(commit="0" * 40))
    add("arm_muon_config", lambda m: m["arms"]["modern_muon"][
        "optimizer_config"].update(muon_lr=0.03))
    add("modern_pin_sha", lambda m: m["modern_baseline_pin"].update(
        config_sha256="0" * 64))
    add("modern_canonical_sha", lambda m: m["modern_baseline_pin"].update(
        canonical_config_sha256="0" * 64))
    add("modern_artifact_pin", lambda m: m["modern_baseline_pin"][
        "artifact_sha256"]["modern_s20261227"].update(
            run_json_sha256="0" * 64))
    add("modern_reference_loss", lambda m: m["modern_reference"].update(
        mean_delta_nats=-0.25))
    add("threshold", lambda m: m["decision"].update(
        mean_delta_threshold_nats=-0.02))
    add("all_runs", lambda m: m["decision"].update(all_runs_required=3))
    add("recipe_steps", lambda m: m["recipe"].update(steps=3051))
    add("corpus_sha", lambda m: m["corpus"].update(shard_sha256="0" * 64))
    add("eval_windows", lambda m: m["eval"].update(windows=32))
    add("dense_params", lambda m: m["dense_reference"].update(
        expected_params=MODERN_PARAMS))
    add("capacity_tol", lambda m: m["capacity_match"].update(
        tolerance_pct=1.5))
    add("workspace", lambda m: m["runner"].update(workspace="/workspace/x"))
    add("budget_cost", lambda m: m["budget"].update(estimated_cost_usd=99.0))
    add("purpose_empty", lambda m: m.update(purpose=""))
    add("caveats_empty", lambda m: m["decision"].update(caveats=[]))
    add("no_claim_wording", lambda m: m["decision"].update(
        no_claim="A pass means better loss."))
    return muts


@pytest.mark.parametrize("mode", MODES)
def test_config_validation_rejects_mutations(mode: str):
    cfg = load_cfg(mode)
    muts = _config_mutations(cfg)
    assert len(muts) >= 20
    for desc, mutated in muts:
        problems = schema.validate_config(mutated)
        assert problems, f"mutation {desc} was not rejected"
    for bad in (None, [], "x"):
        assert schema.validate_config(bad)


def test_fresh_seeds_unused_by_screen1_and_modern_config_hash():
    for mode in MODES:
        cfg = load_cfg(mode)
        assert cfg["seeds"] == SEEDS
        assert len(set(cfg["seeds"])) == 3
        assert all(s != SCREEN1_SEED for s in cfg["seeds"])
    if MODERN_CONFIG_PATH.is_file():
        raw = MODERN_CONFIG_PATH.read_bytes()
        cfg2 = json.loads(raw.decode("utf-8"))
        assert hashlib.sha256(raw).hexdigest() == (
            schema.EXPECTED_MODERN_CONFIG_SHA256)
        canonical = json.dumps(cfg2, sort_keys=True,
                               separators=(",", ":")).encode("utf-8")
        assert hashlib.sha256(canonical).hexdigest() == (
            schema.EXPECTED_MODERN_CANONICAL_CONFIG_SHA256)
        assert cfg2["seeds"] == SEEDS
        assert cfg2["arms"]["modern"]["model"]["ff"] == 2048
        assert cfg2["arms"]["modern"]["expected_params"] == MODERN_PARAMS
        assert cfg2["arms"]["baseline"]["expected_params"] == DENSE_PARAMS


def test_expected_params_match_cpu_instantiation_and_capacity():
    sys.path.insert(0, str(REPO / "src"))
    from atomzero.muon import route_parameters
    from atomzero.transformer import TransformerLM
    for mode in MODES:
        cfg = load_cfg(mode)
        for arm in ("modern", "modern_muon"):
            subset = cfg["arms"][arm]["expected_config_subset"]
            model = TransformerLM(
                subset["vocab"], dim=subset["dim"], layers=subset["layers"],
                heads=subset["heads"], ff=subset["ff"],
                max_seq=subset["max_seq"],
                causal_sdpa=subset["causal_sdpa"],
                modern_block=subset["modern_block"])
            count = sum(p.numel() for p in model.parameters())
            assert count == cfg["arms"][arm]["expected_params"] == MODERN_PARAMS
            assert schema.config_subset_mismatches(
                model.config_dict(), subset) == []
            muon, adamw = route_parameters(model)
            assert sum(p.numel() for _, p in muon) == 56696832
            assert len(muon) == 48
            assert sum(p.numel() for _, p in adamw) == 6330215
            assert len(adamw) == 65
        dense_subset = cfg["dense_reference"]["expected_config_subset"]
        dense = TransformerLM(
            dense_subset["vocab"], dim=dense_subset["dim"],
            layers=dense_subset["layers"], heads=dense_subset["heads"],
            ff=dense_subset["ff"], max_seq=dense_subset["max_seq"])
        assert sum(p.numel() for p in dense.parameters()) == (
            cfg["dense_reference"]["expected_params"]) == DENSE_PARAMS
        assert schema.config_subset_mismatches(
            dense.config_dict(), dense_subset) == []
        cap = cfg["capacity_match"]
        assert cap["baseline_params"] == DENSE_PARAMS
        assert cap["tolerance_pct"] == 1.0
    assert schema.DENSE_SPEC["expected_params"] == DENSE_PARAMS
    assert schema.ARM_SPECS["modern_muon"]["expected_params"] == MODERN_PARAMS


def test_parser_helpers():
    assert schema.finite_number(1.5)
    assert not schema.finite_number(float("nan"))
    assert not schema.finite_number(True)
    assert schema.is_strict_int(3, 3)
    assert not schema.is_strict_int(True, 1)
    assert schema.run_id_for("modern_muon", 20261227) == (
        "modern_muon_s20261227")
    assert schema.find_metric({"loss": 1.2}) == (1.2, "loss")
    assert schema.find_metric({"metrics": {"loss": 2.5}}) == (2.5, "loss")
    assert schema.find_metric({"x": 1}) == (None, None)
    cfg = load_cfg("reuse_modern_frozen")
    assert schema.expected_tokens(cfg) == 400031744
    assert schema.gate_run_order(cfg) == (
        ("modern", 20261227), ("modern_muon", 20261227),
        ("modern", 20261228), ("modern_muon", 20261228),
        ("modern", 20261229), ("modern_muon", 20261229),
    )
    assert schema.dense_run_order(cfg) == (
        ("baseline", 20261227), ("baseline", 20261228),
        ("baseline", 20261229),
    )
    assert schema.config_subset_mismatches(
        {"a": 1, "b": {"c": [1, 2]}}, {"b": {"c": [1, 2]}}) == []
    assert schema.config_subset_mismatches({"a": 1}, {"a": 2})


# ---------------------------------------------------------------------------
# Aggregate gate semantics (reuse primary + paired fallback)
# ---------------------------------------------------------------------------

def test_aggregate_all_pass_reuse_primary(tmp_path: Path):
    require_frozen()
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "modern_artifacts"
    deltas = [-0.020, -0.015, -0.010]
    base_losses = write_primary_valid(artifacts, baseline_dir, deltas)
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["phase"] == "modern_muon"
    assert summary["baseline_mode"] == "reuse_modern_frozen"
    assert summary["candidate_arm"] == "modern_muon"
    assert summary["baseline_arm"] == "modern"
    assert summary["dense_reference_arm"] == "baseline"
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["overall"]["gate_pass"] is True
    cond = summary["overall"]["conditions"]
    assert cond == {
        "config_valid": True,
        "all_6_runs_valid": True,
        "all_3_per_seed_deltas_negative": True,
        "mean_delta_lte_minus_0_01": True,
    }
    assert summary["overall"]["no_data_runs"] == []
    assert summary["overall"]["dense_reference_complete"] is True
    assert len(summary["runs"]) == 6
    assert all(r["valid"] for r in summary["runs"].values())
    assert all(r["status"] == "VALID" for r in summary["runs"].values())
    for seed in SEEDS:
        assert summary["runs"][f"modern_s{seed}"]["artifact_source"] == "modern"
        assert summary["runs"][f"modern_muon_s{seed}"][
            "artifact_source"] == "modernmuon"
    prov = summary["reused_baseline_provenance"]
    assert set(prov) == {f"modern_s{s}" for s in SEEDS}
    for rec in prov.values():
        assert rec["valid"] is True
        assert rec["sha256_pins_match"] is True
        assert rec["expected_modern_config_sha256"] == (
            schema.EXPECTED_MODERN_CONFIG_SHA256)
        assert rec["run_json_sha256"] == rec["expected_run_json_sha256"]
        assert rec["eval_json_sha256"] == rec["expected_eval_json_sha256"]
        assert len(rec["run_json_sha256"]) == 64
        assert len(rec["eval_json_sha256"]) == 64
    dense = summary["dense_reference"]
    assert dense["complete"] is True
    assert dense["n_runs_valid"] == 3
    assert set(dense["provenance"]) == {f"baseline_s{s}" for s in SEEDS}
    assert len(dense["runs"]) == 3
    for seed, want in zip(SEEDS, deltas):
        rec = summary["seeds"][str(seed)]
        assert rec["status"] == "VALID"
        assert rec["delta_muon_minus_adamw_nats"] == pytest.approx(want)
        assert rec["delta_negative"] is True
        assert rec["delta_candidate_minus_baseline_nats"] == pytest.approx(
            want)
        assert rec["params"] == {
            "modern": MODERN_PARAMS, "modern_muon": MODERN_PARAMS,
            "baseline": DENSE_PARAMS,
        }
        base_loss = base_losses[SEEDS.index(seed)]
        dense_loss = frozen_loss(f"baseline_s{seed}")
        assert rec["baseline_eval_loss"] == pytest.approx(base_loss)
        assert rec["dense_eval_loss"] == pytest.approx(dense_loss)
        assert rec["delta_baseline_minus_dense_nats"] == pytest.approx(
            base_loss - dense_loss)
        assert rec["delta_candidate_minus_dense_nats"] == pytest.approx(
            base_loss + want - dense_loss)
        assert rec["wall_ratio_candidate_over_baseline"] > 1.0
    a = summary["aggregate"]
    assert a["n_seeds"] == 3
    assert a["n_runs_total"] == 6
    assert a["n_runs_valid"] == 6
    assert a["n_seeds_valid"] == 3
    assert a["mean_delta_nats"] == pytest.approx(-0.015)
    expected_sd = (sum((d - (-0.015)) ** 2 for d in deltas) / 2) ** 0.5
    assert a["sd_delta_nats"] == pytest.approx(expected_sd, abs=1e-12)
    assert a["min_delta_nats"] == pytest.approx(-0.020)
    assert a["max_delta_nats"] == pytest.approx(-0.010)
    assert a["paired_effect_size_dz"] == pytest.approx(
        a["mean_delta_nats"] / a["sd_delta_nats"])
    assert a["all_deltas_negative"] is True
    assert a["mean_delta_lte_threshold"] is True
    assert a["gate_pass"] is True
    assert a["params"] == {
        "modern": MODERN_PARAMS, "modern_muon": MODERN_PARAMS,
        "baseline": DENSE_PARAMS,
    }
    cap = a["capacity_match"]
    assert cap["within_tolerance"] is True
    assert cap["muon_vs_adamw_params_equal"] is True
    assert cap["all_runs_actual_params_match_expected"] is True
    assert cap["baseline_params"] == DENSE_PARAMS
    assert cap["candidate_params"] == MODERN_PARAMS
    assert cap["delta_params_candidate_minus_paired_baseline"] == 0
    assert cap["delta_params_candidate_minus_dense"] == (
        MODERN_PARAMS - DENSE_PARAMS)
    assert cap["delta_pct_vs_dense"] == pytest.approx(
        (MODERN_PARAMS - DENSE_PARAMS) / DENSE_PARAMS * 100)
    assert cap["within_tolerance"] is True
    base_walls = [
        float(json.loads(
            (FROZEN_ARTIFACTS / f"modern_s{s}" / "run.json").read_text(
                encoding="utf-8"))["train_wall_seconds"])
        for s in SEEDS
    ]
    assert a["mean_baseline_wall_seconds"] == pytest.approx(
        sum(base_walls) / 3.0)
    assert a["mean_candidate_wall_seconds"] == pytest.approx(3850.0)
    assert a["mean_baseline_tok_s"] == pytest.approx(
        sum(400031744 / w for w in base_walls) / 3.0, rel=1e-9)
    assert a["mean_candidate_tok_s"] == pytest.approx(
        sum(400031744 / w for w in (3750.0, 3850.0, 3950.0)) / 3.0,
        rel=1e-9)
    dvs = a["delta_vs_dense_summary"]
    assert dvs["complete"] is True
    assert dvs["mean_delta_candidate_minus_dense_nats"] is not None
    assert dvs["mean_delta_baseline_minus_dense_nats"] is not None
    assert "not a release" in summary["no_claim"].lower()
    assert "asi" in summary["no_claim"].lower()
    assert "terminal-bench" in summary["no_claim"].lower()
    assert summary["caveats"]


@pytest.mark.parametrize("mode,write_dense", [
    ("paired", True), ("paired", False)])
def test_aggregate_paired_mode(tmp_path: Path, mode: str,
                               write_dense: bool):
    require_frozen()
    artifacts = tmp_path / "artifacts"
    dense_dir = tmp_path / "dense_artifacts"
    deltas = [-0.020, -0.015, -0.010]
    write_paired_valid(artifacts, dense_dir, deltas,
                       write_dense=write_dense)
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS[mode],
        baseline_artifacts_dir=dense_dir if write_dense else None)
    assert problems == []
    assert summary["baseline_mode"] == "paired"
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["integrity_ok"] is True
    assert summary["aggregate"]["n_runs_valid"] == 6
    assert all(r["artifact_source"] == "modernmuon"
               for r in summary["runs"].values())
    assert summary["reused_baseline_provenance"] == {}
    if write_dense:
        assert summary["dense_reference"]["complete"] is True
        assert summary["seeds"]["20261227"][
            "delta_candidate_minus_dense_nats"] is not None
    else:
        assert summary["dense_reference"]["complete"] is False
        assert summary["warnings"]
        assert summary["seeds"]["20261227"][
            "delta_candidate_minus_dense_nats"] is None
        assert summary["overall"]["verdict"] == "PASS"


@pytest.mark.parametrize("deltas", [
    [-0.020, 0.0, -0.020],
    [-0.05, 0.001, -0.05],
    [-0.005, -0.008, -0.012],
])
def test_gate_fail_cases(tmp_path: Path, deltas: list[float]):
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "modern_artifacts"
    write_primary_valid(artifacts, baseline_dir, deltas)
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["gate_pass"] is False
    cond = summary["overall"]["conditions"]
    assert cond["all_6_runs_valid"] is True
    if any(d >= 0 for d in deltas):
        assert cond["all_3_per_seed_deltas_negative"] is False
        assert cond["mean_delta_lte_minus_0_01"] is True
    else:
        assert cond["all_3_per_seed_deltas_negative"] is True
        assert cond["mean_delta_lte_minus_0_01"] is False
    if 0.0 in deltas:
        rec = summary["seeds"]["20261228"]
        assert rec["delta_muon_minus_adamw_nats"] == pytest.approx(0.0)
        assert rec["delta_negative"] is False


def test_gate_threshold_boundary_exact(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "modern_artifacts"
    deltas = [-0.02, -0.005, -0.005]
    write_primary_valid(artifacts, baseline_dir, deltas)
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir)
    assert problems == []
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(-0.01)
    assert summary["aggregate"]["mean_delta_lte_threshold"] is True
    assert summary["overall"]["verdict"] == "PASS"


def test_missing_baseline_or_candidate_fail_closed(tmp_path: Path):
    require_frozen()
    artifacts = tmp_path / "artifacts"
    cfg = load_cfg("reuse_modern_frozen")
    for idx, seed in enumerate(SEEDS):
        write_our_run(artifacts, cfg, "modern_muon", seed,
                      frozen_loss(f"modern_s{seed}") - 0.05)
    missing_dir = tmp_path / "does_not_exist"
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=missing_dir)
    assert problems
    assert any("modernmuon_confirmation_paired_config.json" in p
               for p in problems)
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["conditions"]["all_6_runs_valid"] is False
    assert summary["aggregate"]["n_runs_valid"] == 3

    artifacts2 = tmp_path / "artifacts2"
    baseline_dir2 = tmp_path / "modern_2"
    write_primary_valid(artifacts2, baseline_dir2, [-0.05, -0.05, -0.05])
    shutil.rmtree(artifacts2 / "modern_muon_s20261228")
    summary2, problems2 = agg.aggregate(
        artifacts2, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir2)
    assert problems2
    assert summary2["overall"]["verdict"] == "NO-DATA"
    assert summary2["aggregate"]["n_runs_valid"] == 5
    assert "modern_muon_s20261228" in summary2["overall"]["no_data_runs"]
    assert summary2["seeds"]["20261228"]["status"] == "NO-DATA"
    assert summary2["seeds"]["20261228"][
        "delta_candidate_minus_baseline_nats"] is None


def test_frozen_pins_and_missing_dense_behaviour(tmp_path: Path):
    require_frozen()
    # Missing dense reference runs only warn (dense is not a gate input).
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "modern_artifacts"
    base_losses = write_primary_valid(artifacts, baseline_dir,
                                      [-0.05, -0.05, -0.05],
                                      copy_dense=False)
    cfg = load_cfg("reuse_modern_frozen")
    for seed in SEEDS:
        # Above helper only copied modern_s*; baseline dense files absent.
        assert (baseline_dir / f"modern_s{seed}" / "run.json").is_file()
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir)
    assert problems == []
    assert summary["warnings"]
    assert summary["dense_reference"]["complete"] is False
    assert summary["seeds"]["20261227"][
        "delta_candidate_minus_dense_nats"] is None
    assert summary["overall"]["verdict"] == "PASS"

    # Modified frozen modern run.json -> SHA-256 pin mismatch -> NO-DATA.
    artifacts2 = tmp_path / "artifacts2"
    baseline_dir2 = tmp_path / "modern_2"
    write_primary_valid(artifacts2, baseline_dir2, [-0.05, -0.05, -0.05])
    p = baseline_dir2 / "modern_s20261228" / "run.json"
    p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
    summary2, problems2 = agg.aggregate(
        artifacts2, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir2)
    assert problems2
    assert any("SHA-256" in x and "modern_s20261228" in x
               for x in problems2)
    assert summary2["integrity_ok"] is False
    assert summary2["overall"]["verdict"] == "NO-DATA"
    assert summary2["overall"]["gate_pass"] is False
    assert summary2["reused_baseline_provenance"]["modern_s20261228"][
        "sha256_pins_match"] is False

    # Missing frozen modern eval.json -> NO-DATA.
    artifacts3 = tmp_path / "artifacts3"
    baseline_dir3 = tmp_path / "modern_3"
    write_primary_valid(artifacts3, baseline_dir3, [-0.05, -0.05, -0.05])
    (baseline_dir3 / "modern_s20261229" / "eval.json").unlink()
    summary3, problems3 = agg.aggregate(
        artifacts3, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir3)
    assert problems3
    assert summary3["overall"]["verdict"] == "NO-DATA"

    # Modified frozen dense eval.json -> NO-DATA (dense present but corrupt
    # is fail-closed even though dense is not a gate input).
    artifacts4 = tmp_path / "artifacts4"
    baseline_dir4 = tmp_path / "modern_4"
    write_primary_valid(artifacts4, baseline_dir4, [-0.05, -0.05, -0.05])
    p4 = baseline_dir4 / "baseline_s20261228" / "eval.json"
    p4.write_text(p4.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    summary4, problems4 = agg.aggregate(
        artifacts4, config_path=CONFIG_PATHS["reuse_modern_frozen"],
        baseline_artifacts_dir=baseline_dir4)
    assert problems4
    assert any("baseline_s20261228" in x and "SHA-256" in x
               for x in problems4)
    assert summary4["integrity_ok"] is False
    assert summary4["overall"]["verdict"] == "NO-DATA"
    assert summary4["overall"]["gate_pass"] is False
    assert summary4["dense_reference"]["complete"] is False


def test_frozen_schema_validation_rejects_mutations(tmp_path: Path):
    cfg = load_cfg("reuse_modern_frozen")
    artifacts = tmp_path / "artifacts"
    seed = 20261227
    write_synthetic_frozen_run(artifacts, cfg, "modern", seed, 3.107)
    rec = schema.validate_run_artifacts(
        cfg, "modern", seed, artifacts / f"modern_s{seed}",
        source="modern", check_pins=False)
    assert rec["problems"] == []
    assert rec["valid"] is True
    assert rec["optimizer_name"] is None
    # Dense synthetic format is also valid.
    write_synthetic_frozen_run(artifacts, cfg, "baseline", seed, 3.369)
    rec_d = schema.validate_run_artifacts(
        cfg, "baseline", seed, artifacts / f"baseline_s{seed}",
        source="modern", check_pins=False)
    assert rec_d["problems"] == []
    assert rec_d["valid"] is True

    run_dir = artifacts / f"modern_s{seed}"
    base_run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    base_eval = json.loads((run_dir / "eval.json").read_text(encoding="utf-8"))
    modern_cases = [
        ("name", {"run": {"name": "other"}}),
        ("seed", {"run": {"seed": 20261228}}),
        ("arm", {"run": {"arm": "modern_muon"}}),
        ("run_id", {"run": {"run_id": "wrong_s20261227"}}),
        ("tokens", {"run": {"tokens": 12345}}),
        ("steps", {"run": {"steps": 3051}}),
        ("wall_neg", {"run": {"train_wall_seconds": -1.0}}),
        ("params", {"run": {"params": DENSE_PARAMS}}),
        ("source_commit", {"run": {"source": {
            **copy.deepcopy(cfg["arms"]["modern"]["source"]),
            "commit": "0" * 40}}}),
        ("source_branch", {"run": {"source": {
            **copy.deepcopy(cfg["arms"]["modern"]["source"]),
            "branch": "main"}}}),
        ("optimizer_name_muon", {"run": {"optimizer_name": "muon"}}),
        ("optimizer_config", {"run": {"optimizer_config": {
            **schema.EXPECTED_MUON_OPTIMIZER_CONFIG}}}),
        ("muon_flag_in_cmd", {"run": {"cmd": train_cmd_for(
            cfg, "modern", seed, workspace="/workspace/modconf")
            + list(schema.MUON_CLI_ARGS)}}),
        ("missing_modern_flag", {"run": {"cmd": [
            x for x in train_cmd_for(cfg, "modern", seed,
                                     workspace="/workspace/modconf")
            if x != "--modern-block"]}}),
        ("eval_windows", {"eval": {"windows": 16}}),
        ("eval_loss_nan", {"eval": {"loss": float("nan")},
                           "run": {"eval_loss": float("nan")}}),
        ("eval_config_ff", {"eval": {"config": {
            **copy.deepcopy(
                schema.MODERN_EXPECTED_CONFIG_SUBSET), "ff": 3072}}}),
        ("eval_config_rope", {"eval": {"config": {
            **copy.deepcopy(
                schema.MODERN_EXPECTED_CONFIG_SUBSET), "rope": False}}}),
        ("eval_config_softcap", {"eval": {"config": {
            **copy.deepcopy(
                schema.MODERN_EXPECTED_CONFIG_SUBSET), "logit_softcap": 0.5}}}),
        ("corpus_sha", {"run": {"corpus": {
            "path": "/workspace/modconf/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000, "sha256": "0" * 64,
            "tokens": 500000000}}}),
        ("eval_cmd_windows", {"run": {"eval_cmd": set_flag(
            eval_cmd_for(cfg, "modern", seed, workspace="/workspace/modconf"),
            "--windows", "16")}}),
    ]
    for label, mut in modern_cases:
        run = copy.deepcopy(base_run)
        ev = copy.deepcopy(base_eval)
        run.update(mut.get("run", {}))
        ev[0].update(mut.get("eval", {}))
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
        (run_dir / "eval.json").write_text(json.dumps(ev), encoding="utf-8")
        rec = schema.validate_run_artifacts(
            cfg, "modern", seed, run_dir, source="modern", check_pins=False)
        assert not rec["valid"], f"frozen case {label} should fail"
    # Dense-specific: modern feature/flag on dense reference fails.
    dense_dir = artifacts / f"baseline_s{seed}"
    dense_run = json.loads(
        (dense_dir / "run.json").read_text(encoding="utf-8"))
    dense_eval = json.loads(
        (dense_dir / "eval.json").read_text(encoding="utf-8"))
    dense_run["cmd"] = list(dense_run["cmd"]) + ["--modern-block"]
    (dense_dir / "run.json").write_text(
        json.dumps(dense_run), encoding="utf-8")
    rec_d = schema.validate_run_artifacts(
        cfg, "baseline", seed, dense_dir, source="modern", check_pins=False)
    assert not rec_d["valid"]
    assert any("modern" in p or "candidate flag" in p
               for p in rec_d["problems"])
    dense_eval[0]["config"]["rope"] = True
    (dense_dir / "eval.json").write_text(
        json.dumps(dense_eval), encoding="utf-8")
    rec_d2 = schema.validate_run_artifacts(
        cfg, "baseline", seed, dense_dir, source="modern", check_pins=False)
    assert not rec_d2["valid"]


def test_invalid_artifact_cases_fail_closed(tmp_path: Path):
    require_frozen()
    cfg = load_cfg("reuse_modern_frozen")
    cand = "modern_muon"
    cases = [
        "missing_run", "missing_eval", "corrupt_run", "corrupt_eval",
        "bad_round", "bad_phase", "bad_name", "bad_seed", "bad_arm",
        "bad_run_id", "bad_tokens", "bad_steps", "bad_wall_neg",
        "bad_params", "bad_params_expected", "bad_param_delta",
        "bad_eval_windows", "bad_eval_seq", "bad_eval_seen", "bad_eval_step",
        "bad_eval_loss_nan", "bad_eval_loss_nonpositive",
        "bad_eval_list_len", "bad_ppl", "bad_bpb",
        "bad_eval_config_ff", "bad_eval_config_rope",
        "bad_eval_config_softcap", "bad_corpus_sha", "bad_corpus_bytes",
        "bad_corpus_tokens", "bad_corpus_path_missing", "bad_train_cmd_ff",
        "bad_train_cmd_seed", "bad_train_cmd_steps", "bad_train_cmd_lr",
        "bad_train_cmd_extra_flag", "bad_train_cmd_missing_muon_flag",
        "bad_train_cmd_missing_modern_flag",
        "bad_train_cmd_wrong_muon_value", "bad_train_cmd_duplicate_flag",
        "bad_eval_cmd_windows", "bad_eval_cmd_device",
        "bad_eval_cmd_checkpoint_other_run", "bad_eval_cmd_extra_flag",
        "bad_source_commit", "bad_source_branch", "bad_harness",
        "bad_config_sha", "bad_optimizer_name", "bad_optimizer_config",
        "bad_eval_loss_mismatch", "bad_model_field", "bad_cli_args",
        "bad_expected_subset", "bad_arch_config", "bad_config_matches",
        "bad_arch_feature",
    ]
    seed = 20261228
    for case in cases:
        artifacts = tmp_path / f"a_{case}"
        baseline_dir = tmp_path / f"b_{case}"
        require_frozen()
        copy_frozen_artifacts(baseline_dir)
        base_loss = frozen_loss(f"modern_s{seed}")
        cand_loss = base_loss - 0.05
        cfg = load_cfg("reuse_modern_frozen")
        for s in SEEDS:
            if s == seed:
                continue
            write_our_run(artifacts, cfg, cand, s,
                          frozen_loss(f"modern_s{s}") - 0.05)
        kw = {}
        if case == "missing_run":
            kw["remove_run"] = True
        elif case == "missing_eval":
            kw["remove_eval"] = True
        elif case == "corrupt_run":
            kw["corrupt_run"] = True
        elif case == "corrupt_eval":
            kw["corrupt_eval"] = True
        elif case == "bad_round":
            kw["run_overrides"] = {"round": "wrong"}
        elif case == "bad_phase":
            kw["run_overrides"] = {"phase": "other"}
        elif case == "bad_name":
            kw["run_overrides"] = {"name": "other"}
        elif case == "bad_seed":
            kw["run_overrides"] = {"seed": 20261226}
        elif case == "bad_arm":
            kw["run_overrides"] = {"arm": "modern"}
        elif case == "bad_run_id":
            kw["run_overrides"] = {"run_id": "wrong_s20261228"}
        elif case == "bad_tokens":
            kw["run_overrides"] = {"tokens": 12345}
        elif case == "bad_steps":
            kw["run_overrides"] = {"steps": 3051}
        elif case == "bad_wall_neg":
            kw["run_overrides"] = {"train_wall_seconds": -1.0}
        elif case == "bad_params":
            kw["run_overrides"] = {"params": DENSE_PARAMS}
        elif case == "bad_params_expected":
            kw["run_overrides"] = {"params_expected": DENSE_PARAMS}
        elif case == "bad_param_delta":
            kw["run_overrides"] = {"param_delta_vs_baseline_pct": 0.25}
        elif case == "bad_eval_windows":
            kw["eval_overrides"] = {"windows": 16}
        elif case == "bad_eval_seq":
            kw["eval_overrides"] = {"seq": 256}
        elif case == "bad_eval_seen":
            kw["eval_overrides"] = {"seen": 123}
        elif case == "bad_eval_step":
            kw["eval_overrides"] = {"step": 3051}
        elif case == "bad_eval_loss_nan":
            kw["eval_overrides"] = {"loss": float("nan")}
            kw["run_overrides"] = {"eval_loss": float("nan")}
        elif case == "bad_eval_loss_nonpositive":
            kw["eval_overrides"] = {"loss": 0.0}
            kw["run_overrides"] = {"eval_loss": 0.0}
        elif case == "bad_eval_list_len":
            kw["extra_eval_entries"] = [{"loss": 1.0}]
        elif case == "bad_ppl":
            kw["eval_overrides"] = {"ppl": -1.0}
        elif case == "bad_bpb":
            kw["eval_overrides"] = {"bpb": -0.1}
        elif case == "bad_eval_config_ff":
            ec = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            ec["ff"] = 3072
            kw["eval_config"] = ec
        elif case == "bad_eval_config_rope":
            ec = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            ec["rope"] = False
            kw["eval_config"] = ec
        elif case == "bad_eval_config_softcap":
            ec = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            ec["logit_softcap"] = 0.5
            kw["eval_config"] = ec
        elif case == "bad_corpus_sha":
            kw["run_overrides"] = {"corpus": {
                "path": "/workspace/x/data/corpus_v6_shard_1gb.bin",
                "bytes": 1000000000, "sha256": "0" * 64,
                "tokens": 500000000}}
        elif case == "bad_corpus_bytes":
            kw["run_overrides"] = {"corpus": {
                "path": "/workspace/x/data/corpus_v6_shard_1gb.bin",
                "bytes": 999999999,
                "sha256": cfg["corpus"]["shard_sha256"],
                "tokens": 500000000}}
        elif case == "bad_corpus_tokens":
            kw["run_overrides"] = {"corpus": {
                "path": "/workspace/x/data/corpus_v6_shard_1gb.bin",
                "bytes": 1000000000,
                "sha256": cfg["corpus"]["shard_sha256"],
                "tokens": 499999999}}
        elif case == "bad_corpus_path_missing":
            kw["run_overrides"] = {"corpus": {
                "bytes": 1000000000,
                "sha256": cfg["corpus"]["shard_sha256"],
                "tokens": 500000000}}
        elif case == "bad_train_cmd_ff":
            cmd = train_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {"cmd": set_flag(cmd, "--ff", "3072")}
        elif case == "bad_train_cmd_seed":
            cmd = train_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {"cmd": set_flag(cmd, "--seed", "20261226")}
        elif case == "bad_train_cmd_steps":
            cmd = train_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {"cmd": set_flag(cmd, "--steps", "3051")}
        elif case == "bad_train_cmd_lr":
            cmd = train_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {"cmd": set_flag(cmd, "--lr", "0.0003")}
        elif case == "bad_train_cmd_extra_flag":
            cmd = train_cmd_for(cfg, cand, seed) + ["--muon-no-nesterov"]
            kw["run_overrides"] = {"cmd": cmd}
        elif case == "bad_train_cmd_missing_muon_flag":
            cmd = train_cmd_for(cfg, cand, seed)
            idx = cmd.index("--optimizer")
            kw["run_overrides"] = {"cmd": cmd[:idx]}
        elif case == "bad_train_cmd_missing_modern_flag":
            cmd = [x for x in train_cmd_for(cfg, cand, seed)
                   if x != "--modern-block"]
            kw["run_overrides"] = {"cmd": cmd}
        elif case == "bad_train_cmd_wrong_muon_value":
            cmd = train_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {
                "cmd": set_flag(cmd, "--muon-lr", "0.03")}
        elif case == "bad_train_cmd_duplicate_flag":
            cmd = train_cmd_for(cfg, cand, seed) + ["--muon-lr", "0.02"]
            kw["run_overrides"] = {"cmd": cmd}
        elif case == "bad_eval_cmd_windows":
            cmd = eval_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {
                "eval_cmd": set_flag(cmd, "--windows", "16")}
        elif case == "bad_eval_cmd_device":
            cmd = eval_cmd_for(cfg, cand, seed)
            kw["run_overrides"] = {
                "eval_cmd": set_flag(cmd, "--device", "cpu")}
        elif case == "bad_eval_cmd_checkpoint_other_run":
            cmd = eval_cmd_for(cfg, cand, seed)
            ws = cfg["runner"]["workspace"]
            kw["run_overrides"] = {"eval_cmd": set_flag(
                cmd, "--checkpoint",
                f"{ws}/artifacts/modern_s{seed}/ckpt")}
        elif case == "bad_eval_cmd_extra_flag":
            cmd = eval_cmd_for(cfg, cand, seed) + ["--foo", "bar"]
            kw["run_overrides"] = {"eval_cmd": cmd}
        elif case == "bad_source_commit":
            src = copy.deepcopy(cfg["arms"][cand]["source"])
            src["commit"] = "0" * 40
            kw["run_overrides"] = {"source": src}
        elif case == "bad_source_branch":
            src = copy.deepcopy(cfg["arms"][cand]["source"])
            src["branch"] = "main"
            kw["run_overrides"] = {"source": src}
        elif case == "bad_harness":
            kw["run_overrides"] = {"harness": "modern_confirmation"}
        elif case == "bad_config_sha":
            kw["cfg_sha"] = "0" * 64
        elif case == "bad_optimizer_name":
            kw["run_overrides"] = {"optimizer_name": "adamw"}
        elif case == "bad_optimizer_config":
            opt = copy.deepcopy(schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
            opt["muon_momentum"] = 0.9
            kw["run_overrides"] = {"optimizer_config": opt}
        elif case == "bad_eval_loss_mismatch":
            kw["run_overrides"] = {"eval_loss": cand_loss + 0.001}
        elif case == "bad_model_field":
            model = copy.deepcopy(cfg["arms"][cand]["model"])
            model["ff"] = 3072
            kw["run_overrides"] = {"model": model}
        elif case == "bad_cli_args":
            kw["run_overrides"] = {
                "cli_args": list(cfg["arms"]["modern"]["cli_args"])}
        elif case == "bad_expected_subset":
            subset = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            subset["ff"] = 3072
            kw["run_overrides"] = {"expected_config_subset": subset}
        elif case == "bad_arch_config":
            arch = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            arch["ff"] = 3072
            kw["run_overrides"] = {"architecture_config": arch}
        elif case == "bad_config_matches":
            kw["run_overrides"] = {"config_matches_expected": False}
        elif case == "bad_arch_feature":
            arch = copy.deepcopy(
                cfg["arms"][cand]["expected_config_subset"])
            arch["modern_block"] = False
            kw["run_overrides"] = {"architecture_config": arch}
        else:
            raise AssertionError(case)
        write_our_run(artifacts, cfg, cand, seed, cand_loss, **kw)
        summary, problems = agg.aggregate(
            artifacts, config_path=CONFIG_PATHS["reuse_modern_frozen"],
            baseline_artifacts_dir=baseline_dir)
        assert problems, f"case {case} should record problems"
        assert summary["integrity_ok"] is False, case
        assert summary["overall"]["verdict"] == "NO-DATA", case
        assert summary["overall"]["gate_pass"] is False, case
        assert summary["aggregate"]["gate_pass"] is False, case
        assert summary["seeds"]["20261228"]["status"] == "NO-DATA", case
        assert summary["overall"]["no_data_runs"], case


def test_aggregate_invalid_config_fails_closed(tmp_path: Path):
    require_frozen()
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "baseline"
    write_primary_valid(artifacts, baseline_dir, [-0.05, -0.05, -0.05])
    cfg = load_cfg("reuse_modern_frozen")
    bad = copy.deepcopy(cfg)
    bad["round"] = "wrong"
    bad_path = tmp_path / "bad_config.json"
    bad_path.write_text(json.dumps(bad), encoding="utf-8")
    summary, problems = agg.aggregate(
        artifacts, config_path=bad_path, baseline_artifacts_dir=baseline_dir)
    assert problems
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["config_validation"]["ok"] is False
    summary2, problems2 = agg.aggregate(
        artifacts, config_path=tmp_path / "missing.json",
        baseline_artifacts_dir=baseline_dir)
    assert problems2
    assert summary2["overall"]["verdict"] == "NO-DATA"


def test_aggregate_cli_and_decision_reproduction(tmp_path: Path, capsys):
    artifacts = tmp_path / "artifacts"
    baseline_dir = tmp_path / "baseline"
    write_primary_valid(artifacts, baseline_dir, [-0.03, -0.02, -0.01])
    out = tmp_path / "summary.json"
    old = sys.argv
    try:
        sys.argv = [
            "modernmuon_confirmation_aggregate.py",
            "--artifacts", str(artifacts),
            "--config", str(CONFIG_PATHS["reuse_modern_frozen"]),
            "--out", str(out),
            "--baseline-artifacts", str(baseline_dir),
        ]
        rc = agg.main()
    finally:
        sys.argv = old
    captured = capsys.readouterr()
    assert rc == 0
    assert out.is_file()
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["config_sha256"] == config_sha("reuse_modern_frozen")
    printed = json.loads(captured.out)
    assert printed["overall"]["verdict"] == "PASS"
    assert printed["aggregate"]["mean_delta_nats"] == pytest.approx(-0.02)
    assert "delta_vs_dense_summary" in printed["aggregate"]


def test_validate_eval_report_fail_closed():
    cfg = load_cfg("reuse_modern_frozen")
    arm = "modern_muon"
    seed = 20261227
    entry = _eval_entry(cfg, arm, seed, 3.1, MODERN_PARAMS, 1.12, 22.0,
                        cfg["runner"]["workspace"])
    got, loss, probs = schema.validate_eval_report(
        cfg, arm, seed, [entry])
    assert probs == [] and got is entry and loss == pytest.approx(3.1)
    bad = copy.deepcopy(entry)
    bad["windows"] = 16
    _, _, probs = schema.validate_eval_report(cfg, arm, seed, [bad])
    assert probs
    bad = copy.deepcopy(entry)
    bad["config"]["ff"] = 3072
    _, _, probs = schema.validate_eval_report(cfg, arm, seed, [bad])
    assert probs
    bad = copy.deepcopy(entry)
    bad["config"]["rope"] = False
    _, _, probs = schema.validate_eval_report(cfg, arm, seed, [bad])
    assert probs
    _, _, probs = schema.validate_eval_report(
        cfg, arm, seed, [entry, copy.deepcopy(entry)])
    assert probs
    _, _, probs = schema.validate_eval_report(cfg, "unknown", seed, [entry])
    assert probs


# ---------------------------------------------------------------------------
# Runner commands, watcher defaults and bundle builder
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", MODES)
def test_runner_commands_match_frozen_recipe(mode: str):
    cfg = load_cfg(mode)
    ws = Path(cfg["runner"]["workspace"])
    corpus = ws / "data" / "corpus_v6_shard_1gb.bin"
    tok = ws / "data" / "chat_en_bpe8k.json"
    for arm in ("modern", "modern_muon"):
        arm_dir = ws / "arms" / arm
        ckpt = ws / "artifacts" / f"{arm}_s20261227" / "ckpt"
        cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt, corpus,
                                     20261227)
        problems: list[str] = []
        schema._validate_train_cmd(cmd, cfg, arm, 20261227, problems)
        assert problems == []
        assert cmd[cmd.index("--ff") + 1] == "2048"
        assert cmd[cmd.index("--seed") + 1] == "20261227"
        assert "--causal-sdpa" in cmd and "--no-checkpoint" in cmd
        assert "--val-chunks" not in cmd and "--resume" not in cmd
        if arm == "modern":
            assert cmd[-len(schema.MODERN_CLI_ARGS):] == (
                schema.MODERN_CLI_ARGS)
            assert "--optimizer" not in cmd and "--muon-lr" not in cmd
        else:
            assert cmd[-len(schema.MODERN_CLI_ARGS)
                       - len(schema.MUON_CLI_ARGS):] == (
                schema.MODERN_CLI_ARGS + schema.MUON_CLI_ARGS)
            assert cmd[cmd.index("--optimizer") + 1] == "muon"
            assert cmd[cmd.index("--muon-lr") + 1] == "0.02"
            assert cmd[cmd.index("--muon-momentum") + 1] == "0.95"
            assert cmd[cmd.index("--muon-ns-steps") + 1] == "5"
            assert cmd[cmd.index("--muon-wd") + 1] == "0.1"
            assert cmd[cmd.index("--muon-scale") + 1] == "standard"
        ev_cmd = runner.build_eval_cmd(
            cfg, arm_dir, ckpt, corpus, tok,
            ws / "artifacts" / f"{arm}_s20261227" / "eval.json.tmp")
        p2: list[str] = []
        schema._validate_eval_cmd(ev_cmd, cfg, arm, 20261227, p2)
        assert p2 == []
        assert ev_cmd[ev_cmd.index("--seq") + 1] == "512"
        assert ev_cmd[ev_cmd.index("--windows") + 1] == "64"
        assert ev_cmd[ev_cmd.index("--device") + 1] == "cuda"

    ws = Path(cfg["runner"]["workspace"])
    base_cmd = runner.build_train_cmd(
        cfg, "modern", ws / "arms" / "modern",
        ws / "artifacts" / "modern_s20261227" / "ckpt",
        ws / "data" / "corpus_v6_shard_1gb.bin", 20261227)
    p3: list[str] = []
    schema._validate_train_cmd(base_cmd + list(schema.MUON_CLI_ARGS),
                               cfg, "modern", 20261227, p3)
    assert any("unexpected flag" in x or "candidate flag" in x for x in p3)
    cand_cmd = runner.build_train_cmd(
        cfg, "modern_muon", ws / "arms" / "modern_muon",
        ws / "artifacts" / "modern_muon_s20261227" / "ckpt",
        ws / "data" / "corpus_v6_shard_1gb.bin", 20261227)
    p4: list[str] = []
    schema._validate_train_cmd(cand_cmd[:-2], cfg, "modern_muon",
                               20261227, p4)
    assert any("missing configured cli_args" in x for x in p4)


def test_runner_run_order_and_status_plan():
    primary = load_cfg("reuse_modern_frozen")
    paired = load_cfg("paired")
    runs_p = [(x["arm"], x["seed"]) for x in primary["run_order"]]
    runs_f = [(x["arm"], x["seed"]) for x in paired["run_order"]]
    assert runs_p == [("modern_muon", s) for s in SEEDS]
    assert runs_f == [
        ("modern", 20261227), ("modern_muon", 20261227),
        ("modern", 20261228), ("modern_muon", 20261228),
        ("modern", 20261229), ("modern_muon", 20261229),
    ]
    cand_files = runner.arm_needed_files(primary["arms"]["modern_muon"])
    assert "src/atomzero/muon.py" in cand_files
    base_files = runner.arm_needed_files(primary["arms"]["modern"])
    assert "src/atomzero/muon.py" not in base_files
    assert "src/atomzero/transformer.py" in base_files


def test_watcher_defaults_and_tar_command():
    args = watch.parse_args([])
    assert Path(args.config).name == "modernmuon_confirmation_config.json"
    assert args.remote_root == "/workspace/modernmuonconf"
    assert args.remote_tar == "/workspace/modernmuonconf_results.tar.gz"
    assert args.timeout_hours == 8.0
    cmd = watch.build_remote_tar_command(
        args.remote_root, args.remote_tar, Path(args.config).name)
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
    assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < cmd.index(
        "-C")
    assert "artifacts status.json runner.out driver.pid" in cmd
    assert "research/modernmuon_confirmation_config.json" in cmd
    assert "research/modernmuon_confirmation_runner.py" in cmd
    assert "research/modernmuon_confirmation_schema.py" in cmd
    assert "pins.json" in cmd


@pytest.mark.parametrize("mode", MODES)
def test_bundle_builder_produces_frozen_pins(mode: str, tmp_path: Path):
    cfg = load_cfg(mode)
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle.build_bundle(
        CONFIG_PATHS[mode], tmp_path / "bundle", tmp_path / "bundle.tar",
        None, REPO, None)
    assert result["phase"] == "modern_muon"
    assert result["baseline_mode"] == mode
    pins = json.loads(Path(result["pins_path"]).read_text(encoding="utf-8"))
    assert pins["harness"] == "modernmuon_confirmation"
    assert pins["round"] == cfg["round"]
    assert pins["baseline_mode"] == mode
    assert pins["name"] == cfg["name"]
    assert pins["arms"] == list(cfg["arms"].keys())
    assert pins["config_sha256"] == result["config_sha256"]
    assert pins["config_sha256"] == hashlib.sha256(
        (tmp_path / "bundle" / "research" /
         CONFIG_PATHS[mode].name).read_bytes()).hexdigest()
    assert result["tar_bytes"] > 0
    bundle_dir = tmp_path / "bundle"
    for arm in ("modern", "modern_muon"):
        for rel in ("research/train_dense_lm.py", "research/eval_pretrain.py",
                    "research/adapter_runtime.py",
                    "src/atomzero/transformer.py"):
            assert (bundle_dir / "arms" / arm / rel).is_file()
        for rel in cfg["arms"][arm]["extra_files"]:
            assert (bundle_dir / "arms" / arm / rel).is_file()
    assert (bundle_dir / "arms" / "modern_muon" / "src" / "atomzero" /
            "muon.py").is_file()
    assert not (bundle_dir / "arms" / "modern" / "src" / "atomzero" /
                "muon.py").exists()
    for pin in pins["files"]:
        path = bundle_dir / pin["path"]
        assert path.is_file(), pin["path"]
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    log = tmp_path / "pins.log"
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" / CONFIG_PATHS[mode].name, log)
    assert problems == []
    start = (bundle_dir / "start_modernmuonconf.sh").read_text(
        encoding="utf-8")
    assert cfg["runner"]["workspace"] in start
    assert CONFIG_PATHS[mode].name in start
    assert "modernmuon_confirmation_runner.py" in start


def test_prereg_doc_records_current_hashes():
    doc = REPO / "docs" / "MODERN_MUON_CONFIRMATION_PREREG.md"
    assert doc.is_file(), "PREREG doc missing"
    text = doc.read_text(encoding="utf-8")
    tracked = [
        "research/modernmuon_confirmation_schema.py",
        "research/modernmuon_confirmation_runner.py",
        "research/modernmuon_confirmation_aggregate.py",
        "research/modernmuon_confirmation_watch.py",
        "research/build_modernmuon_confirmation_bundle.py",
        "research/modernmuon_confirmation_config.json",
        "research/modernmuon_confirmation_paired_config.json",
        "tests/test_modernmuon_confirmation.py",
    ]
    for rel in tracked:
        lf_bytes = (REPO / rel).read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(lf_bytes).hexdigest()
        assert digest in text, f"PREREG missing current sha256 for {rel}"
    for mode in MODES:
        cfg = load_cfg(mode)
        canonical = json.dumps(cfg, sort_keys=True,
                               separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        assert digest in text, f"PREREG missing canonical JSON sha256 for {mode}"


# ---------------------------------------------------------------------------
# Audit regression tests: watcher paired isolation, fail-closed aggregate,
# and runtime checkpoint optimizer/architecture metadata validation
# ---------------------------------------------------------------------------

def test_watcher_paired_config_derives_isolated_defaults(monkeypatch):
    primary = watch.parse_args([])
    assert Path(primary.config).name == "modernmuon_confirmation_config.json"
    assert primary.remote_root == "/workspace/modernmuonconf"
    assert primary.remote_tar == "/workspace/modernmuonconf_results.tar.gz"
    assert primary.timeout_hours == 8.0
    assert primary.prefix == "modernmuonconf"
    assert Path(primary.pod_info).name == "lium_modernmuonconf.json"
    primary_paths = watch.watcher_paths(Path("out"), primary.prefix)
    assert primary_paths["summary"].name == "modernmuonconf_summary.json"
    assert primary_paths["done"].name == "modernmuonconf_watch_done.json"
    assert primary_paths["failed"].name == "modernmuonconf_watch_failed.json"
    assert primary_paths["tar"].name == "modernmuonconf_results.tar.gz"
    assert primary_paths["artifacts_dir"].name == "modernmuonconf_artifacts"
    assert primary_paths["manifest"].name == (
        "modernmuonconf_artifacts_manifest.json")
    assert primary_paths["log"].name == "modernmuonconf_watch.log"

    # Documented paired CLI uses the repo-relative config path.
    monkeypatch.chdir(REPO)
    paired = watch.parse_args([
        "--config", "research/modernmuon_confirmation_paired_config.json"])
    assert paired.remote_root == "/workspace/modernmuonconf_paired"
    assert paired.remote_tar == (
        "/workspace/modernmuonconf_paired_results.tar.gz")
    assert paired.timeout_hours == 12.0  # from paired budget.ttl_hours
    assert paired.remote_tar == (
        f"{paired.remote_root}_results.tar.gz")
    assert paired.prefix == "modernmuonconf_paired"
    assert paired.phase == "modern_muon"
    assert Path(paired.pod_info).name == "lium_modernmuonconf_paired.json"
    paired_paths = watch.watcher_paths(Path("out"), paired.prefix)
    assert set(primary_paths.values()).isdisjoint(set(paired_paths.values()))
    assert paired_paths["summary"].name == (
        "modernmuonconf_paired_summary.json")
    assert paired_paths["done"].name == (
        "modernmuonconf_paired_watch_done.json")
    assert paired_paths["failed"].name == (
        "modernmuonconf_paired_watch_failed.json")
    assert paired_paths["tar"].name == (
        "modernmuonconf_paired_results.tar.gz")
    assert paired_paths["artifacts_dir"].name == (
        "modernmuonconf_paired_artifacts")
    assert paired_paths["manifest"].name == (
        "modernmuonconf_paired_artifacts_manifest.json")
    assert paired_paths["log"].name == (
        "modernmuonconf_paired_watch.log")
    cfg = load_cfg("paired")
    assert cfg["runner"]["workspace"] == "/workspace/modernmuonconf_paired"
    assert cfg["budget"]["ttl_hours"] == 12.0


def test_aggregate_main_clears_stale_and_atomically_writes(
        tmp_path: Path, monkeypatch, capsys):
    out = tmp_path / "summary.json"
    tmp = tmp_path / "summary.json.tmp"
    stale = json.dumps({"overall": {"verdict": "STALE"}, "aggregate": {}})
    out.write_text(stale, encoding="utf-8")
    tmp.write_text("stale tmp", encoding="utf-8")

    def boom(*args, **kwargs):
        raise RuntimeError("aggregate failed before writing")

    monkeypatch.setattr(agg, "aggregate", boom)
    old = sys.argv
    try:
        sys.argv = [
            "modernmuon_confirmation_aggregate.py",
            "--artifacts", str(tmp_path / "artifacts"),
            "--config", str(CONFIG_PATHS["reuse_modern_frozen"]),
            "--out", str(out),
        ]
        with pytest.raises(RuntimeError):
            agg.main()
    finally:
        sys.argv = old
    assert not out.exists()
    assert not tmp.exists()

    # Successful run writes via tmp + atomic os.replace.
    out.write_text(stale, encoding="utf-8")
    fake_summary = {
        "phase": "modern_muon",
        "baseline_mode": "reuse_modern_frozen",
        "candidate_arm": "modern_muon",
        "integrity_ok": True,
        "problems": [],
        "warnings": [],
        "overall": {"verdict": "PASS", "gate_pass": True},
        "aggregate": {"mean_delta_nats": -0.02, "gate_pass": True},
        "seeds": {},
    }

    def fake_aggregate(*args, **kwargs):
        return copy.deepcopy(fake_summary), []

    replaced = {}

    def spy_replace(src, dst):
        replaced["src"] = Path(src)
        replaced["dst"] = Path(dst)
        assert Path(src).is_file()
        return orig_replace(src, dst)

    orig_replace = agg.os.replace
    monkeypatch.setattr(agg, "aggregate", fake_aggregate)
    monkeypatch.setattr(agg.os, "replace", spy_replace)
    try:
        sys.argv = [
            "modernmuon_confirmation_aggregate.py",
            "--artifacts", str(tmp_path / "artifacts"),
            "--config", str(CONFIG_PATHS["reuse_modern_frozen"]),
            "--out", str(out),
        ]
        rc = agg.main()
    finally:
        sys.argv = old
    assert rc == 0
    assert replaced["src"] == tmp
    assert replaced["dst"] == out
    assert not tmp.exists()
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(-0.02)


def _make_artifact_tar(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "w:gz") as tf:
        data = b"{}"
        info = tarfile.TarInfo("artifacts/runner.log")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))


def _run_watcher(tmp_path: Path, monkeypatch, config_path: Path, behavior: str,
                 *, out_dir: Path | None = None,
                 preexisting: dict[str, str] | None = None):
    root = tmp_path
    root.mkdir(parents=True, exist_ok=True)
    pod_info = root / "pod.json"
    pod_info.write_text(json.dumps({
        "pod": {
            "id": "pod-audit-1", "ip": "127.0.0.1",
            "ports": {"22": 2222}, "name": "pod-audit",
        }
    }), encoding="utf-8")
    source_tar = root / "source.tar.gz"
    _make_artifact_tar(source_tar)
    out_dir = out_dir or (root / "out")
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, content in (preexisting or {}).items():
        (out_dir / name).write_text(content, encoding="utf-8")
    calls: list[list[str]] = []

    def fake_run(cmd, timeout=120):
        calls.append([str(x) for x in cmd])
        joined = " ".join(str(x) for x in cmd)
        if "status.json" in joined and "cat " in joined:
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"state": "done", "run_id": "r1"}), "")
        if "tar -czf" in joined:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd and cmd[0] == "scp":
            shutil.copyfile(source_tar, cmd[-1])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "--artifacts" in cmd and "--out" in cmd:
            out = Path(cmd[cmd.index("--out") + 1])
            stale = json.dumps({
                "phase": "modern_muon", "candidate_arm": "modern_muon",
                "overall": {"verdict": "STALE"}, "aggregate": {},
            })
            if behavior == "success":
                out.write_text(json.dumps({
                    "phase": "modern_muon",
                    "candidate_arm": "modern_muon",
                    "overall": {"verdict": "PASS", "gate_pass": True},
                    "aggregate": {"mean_delta_nats": -0.02,
                                  "gate_pass": True},
                }), encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "ok", "")
            if behavior == "timeout":
                out.write_text(stale, encoding="utf-8")
                raise subprocess.TimeoutExpired(cmd, 1200)
            if behavior == "exception":
                raise RuntimeError("simulated aggregate crash")
            if behavior == "nonzero":
                out.write_text(stale, encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 1, "out", "err")
            if behavior == "missing_summary":
                return subprocess.CompletedProcess(cmd, 0, "ok", "")
            if behavior == "invalid_summary":
                out.write_text("{not json", encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "ok", "")
            raise AssertionError(behavior)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    rc = watch.main([
        "--pod-info", str(pod_info),
        "--out-dir", str(out_dir),
        "--config", str(config_path),
        "--poll-seconds", "0.01",
        "--timeout-hours", "1",
    ])
    return rc, out_dir, calls


@pytest.mark.parametrize("behavior,reason", [
    ("timeout", "aggregate_timeout"),
    ("exception", "aggregate_exception"),
    ("nonzero", "aggregate_failed"),
    ("missing_summary", "aggregate_summary_missing"),
    ("invalid_summary", "aggregate_summary_invalid"),
])
def test_watcher_fails_closed_on_aggregate_failure(
        tmp_path: Path, monkeypatch, behavior: str, reason: str):
    stale = json.dumps({"overall": {"verdict": "STALE"}, "aggregate": {}})
    rc, out_dir, _ = _run_watcher(
        tmp_path / behavior, monkeypatch,
        CONFIG_PATHS["reuse_modern_frozen"], behavior,
        preexisting={
            "modernmuonconf_summary.json": stale,
            "modernmuonconf_watch_done.json": stale,
            "modernmuonconf_watch_failed.json": stale,
        })
    assert rc != 0
    assert not (out_dir / "modernmuonconf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "modernmuonconf_watch_failed.json").read_text(
            encoding="utf-8"))
    assert failed["reason"] == reason
    assert failed["pod"] == "pod-audit"
    assert failed["phase"] == "modern_muon"


def test_watcher_success_and_paired_outputs_do_not_collide(
        tmp_path: Path, monkeypatch):
    rc, out_dir, calls = _run_watcher(
        tmp_path / "primary", monkeypatch,
        CONFIG_PATHS["reuse_modern_frozen"], "success")
    assert rc == 0
    done = json.loads(
        (out_dir / "modernmuonconf_watch_done.json").read_text(
            encoding="utf-8"))
    assert done["summary_overall"]["verdict"] == "PASS"
    assert done["summary_exists"] is True
    assert done["aggregate_rc"] == 0
    assert not (out_dir / "modernmuonconf_watch_failed.json").exists()
    assert (out_dir / "modernmuonconf_summary.json").is_file()
    assert (out_dir / "modernmuonconf_artifacts_manifest.json").is_file()
    assert (out_dir / "modernmuonconf_artifacts").is_dir()
    assert (out_dir / "modernmuonconf_results.tar.gz").is_file()
    assert any("/workspace/modernmuonconf/status.json" in " ".join(c)
               for c in calls)
    assert any(
        "/workspace/modernmuonconf_results.tar.gz" in " ".join(c)
        for c in calls)

    # Paired watch in the same out-dir must not touch primary outputs.
    shared = tmp_path / "shared_out"
    shared.mkdir()
    primary_art = shared / "modernmuonconf_artifacts" / "artifacts"
    primary_art.mkdir(parents=True)
    keep = primary_art / "keep.txt"
    keep.write_text("primary", encoding="utf-8")
    primary_files = {
        "modernmuonconf_summary.json": "{\"primary\": true}",
        "modernmuonconf_watch_done.json": "{\"primary_done\": true}",
        "modernmuonconf_watch_failed.json": "{\"primary_failed\": true}",
    }
    for name, content in primary_files.items():
        (shared / name).write_text(content, encoding="utf-8")
    rc2, _, calls2 = _run_watcher(
        tmp_path / "paired", monkeypatch, CONFIG_PATHS["paired"], "success",
        out_dir=shared)
    assert rc2 == 0
    done2 = json.loads(
        (shared / "modernmuonconf_paired_watch_done.json").read_text(
            encoding="utf-8"))
    assert done2["summary_overall"]["verdict"] == "PASS"
    assert not (shared / "modernmuonconf_paired_watch_failed.json").exists()
    assert (shared / "modernmuonconf_paired_summary.json").is_file()
    assert (shared / "modernmuonconf_paired_artifacts_manifest.json").is_file()
    assert (shared / "modernmuonconf_paired_artifacts").is_dir()
    assert (shared / "modernmuonconf_paired_results.tar.gz").is_file()
    assert keep.is_file() and keep.read_text(encoding="utf-8") == "primary"
    for name, content in primary_files.items():
        assert (shared / name).read_text(encoding="utf-8") == content
    assert any("/workspace/modernmuonconf_paired/status.json" in " ".join(c)
               for c in calls2)
    assert any(
        "/workspace/modernmuonconf_paired_results.tar.gz" in " ".join(c)
        for c in calls2)


_UNSET = object()


def _checkpoint_payload(
    cfg: dict, arm: str, *, step: int = 3052, seen: int = 400031744,
    include_optimizer: bool = True, optimizer_name=_UNSET,
    optimizer_config=_UNSET, config: dict | None = None,
    warmup: int = 16, base_lr: float = 0.0006,
    include_schedule: bool = True,
) -> dict:
    arm_cfg = schema.arm_spec_for(cfg, arm)
    payload = {
        "state": {},
        "step": step,
        "seen": seen,
        "config": copy.deepcopy(
            config if config is not None
            else arm_cfg["expected_config_subset"]),
    }
    if include_schedule:
        payload["warmup"] = warmup
        payload["base_lr"] = base_lr
    if include_optimizer:
        if arm == schema.CANDIDATE_ARM:
            if optimizer_name is _UNSET:
                optimizer_name = "muon"
            if optimizer_config is _UNSET:
                optimizer_config = {
                    **schema.EXPECTED_MUON_OPTIMIZER_CONFIG,
                    "betas": [0.9, 0.95], "eps": 1e-8,
                    "weight_decay": 0.1,
                }
        else:
            if optimizer_name is _UNSET:
                optimizer_name = "adamw"
            if optimizer_config is _UNSET:
                optimizer_config = None
        payload["optimizer_name"] = optimizer_name
        payload["optimizer_config"] = optimizer_config
    return payload


def _torch_save(path: Path, payload: dict) -> None:
    import torch
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, path)


def test_checkpoint_metadata_validation_rejects_bad_metadata():
    cfg = load_cfg("paired")
    good = _checkpoint_payload(cfg, "modern_muon")
    assert runner.validate_checkpoint_metadata(
        cfg, "modern_muon", good) == []
    verified = runner.verified_checkpoint_metadata("modern_muon", good)
    assert verified["optimizer_name"] == "muon"
    assert verified["optimizer_config"] == (
        schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
    assert verified["architecture_config"] == (
        cfg["arms"]["modern_muon"]["expected_config_subset"])

    # Legacy paired baseline checkpoint: no optimizer_name/config written by
    # the pinned modern_block_wt trainer; accepted as AdamW.
    legacy_base = _checkpoint_payload(
        cfg, "modern", include_optimizer=False)
    assert runner.validate_checkpoint_metadata(
        cfg, "modern", legacy_base) == []
    verified_base = runner.verified_checkpoint_metadata(
        "modern", legacy_base)
    assert verified_base["optimizer_name"] == "adamw"
    assert verified_base["optimizer_config"] is None

    # AdamW masquerading as candidate at final step.
    adamw = _checkpoint_payload(
        cfg, "modern_muon", optimizer_name="adamw",
        optimizer_config=None)
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern_muon", adamw)
    assert any("optimizer_name" in p for p in problems)
    assert any("optimizer_config" in p for p in problems)

    # Muon config mismatch.
    bad_cfg = copy.deepcopy(schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
    bad_cfg["muon_lr"] = 0.03
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern_muon",
        _checkpoint_payload(cfg, "modern_muon",
                            optimizer_config=bad_cfg))
    assert any("optimizer_config.muon_lr" in p for p in problems)

    # Missing metadata fields (empty/legacy checkpoint for candidate).
    missing = _checkpoint_payload(
        cfg, "modern_muon", include_optimizer=False,
        include_schedule=False)
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern_muon", missing)
    assert any("optimizer_name" in p for p in problems)
    assert any("optimizer_config" in p for p in problems)
    assert any("base_lr" in p for p in problems)
    assert any("warmup" in p for p in problems)
    no_config = _checkpoint_payload(cfg, "modern_muon")
    del no_config["config"]
    assert any("checkpoint config" in p for p in
               runner.validate_checkpoint_metadata(
                   cfg, "modern_muon", no_config))

    # Wrong architecture (dense ff=3072) and wrong schedule.
    bad_arch = _checkpoint_payload(cfg, "modern_muon")
    bad_arch["config"]["ff"] = 3072
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern_muon", bad_arch)
    assert any("ff" in p and "3072" in p for p in problems)
    bad_sched = _checkpoint_payload(
        cfg, "modern_muon", warmup=8, base_lr=0.001)
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern_muon", bad_sched)
    assert any("warmup" in p for p in problems)
    assert any("base_lr" in p for p in problems)

    # Baseline claiming Muon fails closed too.
    base_muon = _checkpoint_payload(
        cfg, "modern", optimizer_name="muon",
        optimizer_config=copy.deepcopy(
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG))
    problems = runner.validate_checkpoint_metadata(
        cfg, "modern", base_muon)
    assert any("optimizer_name" in p for p in problems)
    assert any("optimizer_config" in p for p in problems)


def _run_runner_metadata_scenario(tmp_path: Path, monkeypatch,
                                  scenario: str, mode: str = "reuse_modern_frozen"):
    cfg_path = CONFIG_PATHS[mode]
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    wt = tmp_path / "ws"
    (wt / "data").mkdir(parents=True)
    (wt / "data" / "chat_en_bpe8k.json").write_text(
        "{}", encoding="utf-8")
    for arm_name, arm_cfg in cfg["arms"].items():
        for rel in runner.arm_needed_files(arm_cfg):
            p = wt / "arms" / arm_name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("", encoding="utf-8")
    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "check_cli_flags_supported", lambda *a, **k: [])
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    corpus_meta = {
        "bytes": int(cfg["corpus"]["shard_bytes"]),
        "tokens": int(cfg["corpus"]["shard_tokens"]),
        "sha256": cfg["corpus"]["shard_sha256"],
    }
    monkeypatch.setattr(
        runner, "verify_corpus", lambda *a, **k: dict(corpus_meta))
    commands: list[list[str]] = []

    def fake_run_logged(cmd, env, cwd, console_log, on_row=None,
                        append=True):
        commands.append([str(x) for x in cmd])
        if any(str(x).endswith("train_dense_lm.py") for x in cmd):
            if scenario == "fresh_happy":
                out = Path(cmd[cmd.index("--out") + 1])
                rid = out.parent.name
                arm = ("modern_muon" if rid.startswith("modern_muon_")
                       else "modern")
                _torch_save(out / "model.pt",
                            _checkpoint_payload(cfg, arm))
                return 0, []
            return 0, []
        if any(str(x).endswith("eval_pretrain.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            rid = out.parent.name
            arm = ("modern_muon" if rid.startswith("modern_muon_")
                   else "modern")
            arm_cfg = schema.arm_spec_for(cfg, arm)
            entry = {
                "checkpoint": cmd[cmd.index("--checkpoint") + 1],
                "params": arm_cfg["expected_params"],
                "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
                "loss": 3.05, "ppl": 21.1, "bpb": 1.1,
                "tokens": 32768, "bytes": 126114, "windows": 64,
                "seq": 512, "step": 3052, "seen": 400031744,
            }
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps([entry]), encoding="utf-8")
            return 0, []
        return 1, []

    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    for item in cfg["run_order"]:
        arm = item["arm"]
        seed = int(item["seed"])
        rid = schema.run_id_for(arm, seed)
        ckpt_dir = wt / "artifacts" / rid / "ckpt"
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        if scenario == "fresh_happy":
            continue
        if scenario == "resume_adamw_masquerade":
            payload = _checkpoint_payload(
                cfg, arm, step=1500, seen=100000000,
                optimizer_name="adamw", optimizer_config=None)
        elif scenario == "reuse_paired_legacy_baseline" and \
                arm == schema.BASELINE_ARM:
            payload = _checkpoint_payload(
                cfg, arm, include_optimizer=False)
        elif scenario == "reuse_adamw_masquerade" and \
                arm == schema.CANDIDATE_ARM:
            payload = _checkpoint_payload(
                cfg, arm, optimizer_name="adamw", optimizer_config=None)
        elif scenario == "reuse_muon_config_mismatch" and \
                arm == schema.CANDIDATE_ARM:
            opt = {
                **schema.EXPECTED_MUON_OPTIMIZER_CONFIG,
                "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.1,
            }
            opt["muon_lr"] = 0.03
            payload = _checkpoint_payload(
                cfg, arm, optimizer_name="muon", optimizer_config=opt)
        elif scenario == "reuse_missing_metadata" and \
                arm == schema.CANDIDATE_ARM:
            payload = _checkpoint_payload(
                cfg, arm, include_optimizer=False,
                include_schedule=False)
        elif scenario == "reuse_wrong_architecture" and \
                arm == schema.CANDIDATE_ARM:
            bad_arch = copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"])
            bad_arch["ff"] = 3072
            payload = _checkpoint_payload(cfg, arm, config=bad_arch)
        else:
            payload = _checkpoint_payload(cfg, arm)
        _torch_save(ckpt_dir / "model.pt", payload)
    rc = runner.main([
        "--config", str(cfg_path), "--workspace", str(wt)])
    return rc, wt, cfg, commands


@pytest.mark.parametrize("scenario", ["reuse_happy", "fresh_happy"])
def test_runner_metadata_happy_paths_write_verified_run_json(
        tmp_path: Path, monkeypatch, scenario: str):
    rc, wt, cfg, _ = _run_runner_metadata_scenario(
        tmp_path, monkeypatch, scenario)
    assert rc == 0
    cfg_sha = hashlib.sha256(
        CONFIG_PATHS["reuse_modern_frozen"].read_bytes()).hexdigest()
    for seed in SEEDS:
        rid = schema.run_id_for("modern_muon", seed)
        run_path = wt / "artifacts" / rid / "run.json"
        assert run_path.is_file()
        run = json.loads(run_path.read_text(encoding="utf-8"))
        assert run["optimizer_name"] == "muon"
        assert run["optimizer_config"] == (
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
        assert run["architecture_config"] == (
            cfg["arms"]["modern_muon"]["expected_config_subset"])
        assert run["config_matches_expected"] is True
        rec = schema.validate_run_artifacts(
            cfg, "modern_muon", seed, wt / "artifacts" / rid,
            source="modernmuon", config_sha256=cfg_sha)
        assert rec["problems"] == []
        assert rec["valid"] is True
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"


@pytest.mark.parametrize("scenario,stage", [
    ("reuse_adamw_masquerade", "checkpoint_metadata"),
    ("reuse_muon_config_mismatch", "checkpoint_metadata"),
    ("reuse_missing_metadata", "checkpoint_metadata"),
    ("reuse_wrong_architecture", "checkpoint_metadata"),
    ("resume_adamw_masquerade", "resume_metadata"),
])
def test_runner_metadata_mismatch_fails_closed_no_run_json(
        tmp_path: Path, monkeypatch, scenario: str, stage: str):
    rc, wt, _, commands = _run_runner_metadata_scenario(
        tmp_path, monkeypatch, scenario)
    assert rc != 0
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "failed"
    for seed in SEEDS:
        rid = schema.run_id_for("modern_muon", seed)
        assert not (wt / "artifacts" / rid / "run.json").exists()
        failed_rec = status["failed"][rid]
        assert failed_rec["stage"] == stage
    if stage == "resume_metadata":
        # Failed before launching the trainer or eval.
        assert not any(
            any(str(x).endswith(("train_dense_lm.py", "eval_pretrain.py"))
                for x in cmd)
            for cmd in commands)


def test_runner_paired_mode_accepts_legacy_baseline_checkpoint_metadata(
        tmp_path: Path, monkeypatch):
    rc, wt, cfg, _ = _run_runner_metadata_scenario(
        tmp_path, monkeypatch, "reuse_paired_legacy_baseline", mode="paired")
    assert rc == 0
    cfg_sha = hashlib.sha256(
        CONFIG_PATHS["paired"].read_bytes()).hexdigest()
    for item in cfg["run_order"]:
        arm = item["arm"]
        seed = int(item["seed"])
        rid = schema.run_id_for(arm, seed)
        run_path = wt / "artifacts" / rid / "run.json"
        assert run_path.is_file(), rid
        run = json.loads(run_path.read_text(encoding="utf-8"))
        if arm == schema.BASELINE_ARM:
            assert run["optimizer_name"] == "adamw"
            assert run["optimizer_config"] is None
        else:
            assert run["optimizer_name"] == "muon"
            assert run["optimizer_config"] == (
                schema.EXPECTED_MUON_OPTIMIZER_CONFIG)
        assert run["config_matches_expected"] is True
        rec = schema.validate_run_artifacts(
            cfg, arm, seed, wt / "artifacts" / rid,
            source="modernmuon", config_sha256=cfg_sha)
        assert rec["problems"] == [], rid
        assert rec["valid"] is True
