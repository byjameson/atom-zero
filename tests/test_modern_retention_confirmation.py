"""Tests for the pre-registered 3-seed paired modern-block retention /
non-inferiority confirmation package (frozen config, schema, runner, aggregate,
watcher, deterministic bundle + manifest, isolated preflight/import closure)."""
from __future__ import annotations

import copy
import gc
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from research import build_modern_retention_confirmation_bundle as bundle
from research import modern_retention_confirmation_aggregate as agg
from research import modern_retention_confirmation_runner as runner
from research import modern_retention_confirmation_schema as schema
from research import modern_retention_confirmation_watch as watch

REPO = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO / "research" / "modern_retention_confirmation_config.json"
PREREG_DOC = REPO / "docs" / "MODERN_RETENTION_CONFIRMATION_PREREG.md"
SEEDS = [20270108, 20270109, 20270110]
ARMS = ["modern_full", "loo_rmsnorm", "loo_value_residual", "loo_both"]
COMPARATOR = "modern_full"
CANDIDATES = ["loo_rmsnorm", "loo_value_residual", "loo_both"]
PRIMARY = ["loo_rmsnorm", "loo_value_residual"]
EXPLORATORY = "loo_both"
EXPECTED_PARAMS = {
    "modern_full": 63027047,
    "loo_rmsnorm": 63040103,
    "loo_value_residual": 63027040,
    "loo_both": 63040096,
}
COMPARATOR_LOSSES = {20270108: 3.20, 20270109: 3.22, 20270110: 3.24}
DEFAULT_DELTAS = {
    "loo_rmsnorm": {20270108: 0.004, 20270109: 0.006, 20270110: 0.008},
    "loo_value_residual": {20270108: 0.002, 20270109: 0.003,
                           20270110: 0.004},
    "loo_both": {20270108: 0.020, 20270109: 0.025, 20270110: 0.030},
}
DEFAULT_LOSSES = {}
for _seed in SEEDS:
    DEFAULT_LOSSES[(COMPARATOR, _seed)] = COMPARATOR_LOSSES[_seed]
    for _arm in CANDIDATES:
        DEFAULT_LOSSES[(_arm, _seed)] = (
            COMPARATOR_LOSSES[_seed] + DEFAULT_DELTAS[_arm][_seed])
DEFAULT_WALLS = {
    "modern_full": 3600.0, "loo_rmsnorm": 3300.0,
    "loo_value_residual": 3500.0, "loo_both": 3400.0,
}
DEFAULT_PEAK = {
    "modern_full": 11000.0, "loo_rmsnorm": 10500.0,
    "loo_value_residual": 10800.0, "loo_both": 10600.0,
}
FROZEN_OLD_SEEDS = {
    20261226, 20261227, 20261228, 20261229, 20261230, 20261231, 20261232,
    20270101, 20270102, 20270103, 20270104, 20241230, 20241231, 20241232,
}


def load_cfg() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def eval_config_for(cfg: dict, arm: str) -> dict:
    subset = copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])
    subset["layer_types"] = ["full"] * cfg["arms"][arm]["model"]["layers"]
    return subset


def train_cmd_for(cfg: dict, arm: str, seed: int) -> list[str]:
    model = cfg["arms"][arm]["model"]
    r = cfg["recipe"]
    ws = cfg["runner"]["workspace"]
    cmd = [
        "/usr/bin/python",
        f"{ws}/arms/{arm}/research/train_dense_lm.py",
        "--corpus", f"{ws}/data/corpus_v6_shard_1gb.bin",
        "--out", f"{ws}/artifacts/{arm}_s{seed}/ckpt",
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


def write_run(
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
    extra_eval_entries: list | None = None,
    remove_run: bool = False,
    remove_eval: bool = False,
    corrupt_run: bool = False,
    corrupt_eval: bool = False,
) -> None:
    cfg = load_cfg()
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    arm_cfg = cfg["arms"][arm]
    expected_params = (params if params is not None
                       else arm_cfg["expected_params"])
    if wall is None:
        wall = DEFAULT_WALLS[arm]
    if bpb is None:
        bpb = 1.10 if arm != COMPARATOR else 1.20
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = DEFAULT_PEAK[arm]
    tok_s = 400031744.0 / wall
    order = [(a, s) for s in SEEDS for a in ARMS]
    run = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg["round"],
        "name": cfg["name"],
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "run_index": (order.index((arm, seed)) + 1
                      if (arm, seed) in order else 99),
        "source": copy.deepcopy(arm_cfg["source"]),
        "source_commit": arm_cfg["source"]["commit"],
        "family": arm_cfg["family"],
        "model": copy.deepcopy(arm_cfg["model"]),
        "cli_args": list(arm_cfg["cli_args"]),
        "expected_config_subset": copy.deepcopy(
            arm_cfg["expected_config_subset"]),
        "architecture_config": copy.deepcopy(
            arm_cfg["expected_config_subset"]),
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
        "baseline_params": 63389184,
        "checkpoint": {
            "step": 3052,
            "seen": 400031744,
            "params": expected_params,
            "config_matches_expected": True,
        },
        "config_sha256": hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest(),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256,
        "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "eval_loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "corpus": {
            "path": f"{cfg['runner']['workspace']}/data/"
                    f"corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000,
        },
    }
    if run_overrides:
        run.update(run_overrides)
    entry = {
        "checkpoint": f"{cfg['runner']['workspace']}/artifacts/{run_id}/ckpt",
        "params": expected_params,
        "config": (copy.deepcopy(eval_config) if eval_config is not None
                   else eval_config_for(cfg, arm)),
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
    if extra_eval_entries:
        eval_obj.extend(extra_eval_entries)
    if not remove_run:
        if corrupt_run:
            (run_dir / "run.json").write_text("{broken", encoding="utf-8")
        else:
            (run_dir / "run.json").write_text(
                json.dumps(run), encoding="utf-8")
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


def write_all_valid(artifacts: Path,
                    losses: dict | None = None) -> None:
    losses = dict(DEFAULT_LOSSES if losses is None else losses)
    for seed in SEEDS:
        for arm in ARMS:
            write_run(artifacts, arm, seed, losses[(arm, seed)])


def valid_eval_entry(cfg: dict, arm: str = "loo_both",
                     seed: int = 20270108) -> dict:
    run_id = schema.run_id_for(arm, seed)
    arm_cfg = cfg["arms"][arm]
    return {
        "checkpoint": f"{cfg['runner']['workspace']}/artifacts/{run_id}/ckpt",
        "params": arm_cfg["expected_params"],
        "config": eval_config_for(cfg, arm),
        "loss": 3.10,
        "ppl": 22.2,
        "bpb": 1.10,
        "tokens": 32768,
        "bytes": 126114,
        "windows": 64,
        "seq": 512,
        "step": 3052,
        "seen": 400031744,
    }


# ---------------------------------------------------------------------------
# Config pre-registration, seeds, CPU params
# ---------------------------------------------------------------------------

def test_config_pre_registration() -> None:
    cfg = load_cfg()
    raw = CONFIG_PATH.read_bytes()
    assert schema.validate_config(cfg) == []
    assert schema.frozen_config_problems(cfg, raw) == []
    assert schema.capacity_match_problems(cfg) == []
    assert schema.config_canonical_sha256(cfg) == (
        schema.EXPECTED_CONFIG_CANONICAL_SHA256)
    assert schema.lf_normalized_sha256(raw) == schema.EXPECTED_CONFIG_LF_SHA256
    assert schema.source_manifest_sha256(cfg["source_manifest"]) == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    assert cfg["schema_version"] == 1
    assert cfg["harness"] == "modern_retention_confirmation"
    assert cfg["round"] == "modern_retention_confirmation_v1"
    assert cfg["name"] == "modern_retention_confirmation_63m_20261229"
    assert cfg["created_utc"] == "2026-12-29T00:00:00Z"
    assert cfg["base_commit"] == (
        "93e12a83796cc7fbd0a6e9234607b4d1792193e4")
    assert cfg["seeds"] == SEEDS
    assert list(cfg["arms"]) == ARMS
    order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
    assert order == [(arm, seed) for seed in SEEDS for arm in ARMS]

    recipe = cfg["recipe"]
    assert recipe["seq"] == 512
    assert recipe["batch"] == 32
    assert recipe["grad_accum"] == 8
    assert recipe["tokens_per_step"] == 131072
    assert recipe["steps"] == 3052
    assert recipe["tokens"] == 400031744
    assert recipe["lr"] == pytest.approx(6e-4)
    assert recipe["warmup"] == 16
    assert recipe["log_every"] == 20
    assert recipe["val_every"] == 100
    assert recipe["val_chunks"] == 64
    assert recipe["save_every"] == 500
    assert recipe["causal_sdpa"] is True
    assert recipe["gradient_checkpointing"] is False

    corpus = cfg["corpus"]
    assert corpus["dataset"] == "byjameson/atom-zero-corpus-v6"
    assert corpus["shard_bytes"] == 1000000000
    assert corpus["shard_tokens"] == 500000000
    assert corpus["vocab"] == 8192
    assert corpus["full_file_sha256"].startswith("76503c41")
    assert corpus["shard_sha256"] == (
        "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")

    ev = cfg["eval"]
    assert ev["script"] == "research/eval_pretrain.py"
    assert ev["windows"] == 64
    assert ev["seq"] == 512
    assert ev["tokenizer"] == "data/chat_en_bpe8k.json"
    assert ev["metric"] == "loss"
    assert ev["device"] == "cuda"

    specs = {
        "modern_full": (
            ["--modern-block"], True,
            {"rope": True, "rmsnorm": True, "swiglu": True,
             "qk_norm": True, "value_residual": True, "gated_attn": True}),
        "loo_rmsnorm": (
            ["--rope", "--swiglu", "--qk-norm", "--value-residual",
             "--gated-attn"], False,
            {"rope": True, "rmsnorm": False, "swiglu": True,
             "qk_norm": True, "value_residual": True, "gated_attn": True}),
        "loo_value_residual": (
            ["--rope", "--rmsnorm", "--swiglu", "--qk-norm",
             "--gated-attn"], False,
            {"rope": True, "rmsnorm": True, "swiglu": True,
             "qk_norm": True, "value_residual": False, "gated_attn": True}),
        "loo_both": (
            ["--rope", "--swiglu", "--qk-norm", "--gated-attn"], False,
            {"rope": True, "rmsnorm": False, "swiglu": True,
             "qk_norm": True, "value_residual": False, "gated_attn": True}),
    }
    for arm in ARMS:
        arm_cfg = cfg["arms"][arm]
        cli, modern_block, flags = specs[arm]
        assert arm_cfg["model"] == {
            "dim": 768, "layers": 8, "heads": 12, "ff": 2048}
        assert arm_cfg["expected_params"] == EXPECTED_PARAMS[arm]
        assert arm_cfg["cli_args"] == cli
        assert arm_cfg["source"]["commit"] == cfg["base_commit"]
        assert arm_cfg["source"]["branch"] == (
            "research/modern-retention-confirmation")
        assert arm_cfg["source"]["worktree_name"] == "modern_retention_wt"
        assert arm_cfg["extra_files"] == [
            "src/atomzero/gated_deltanet.py", "src/atomzero/muon.py",
            "src/atomzero/ttt_memory.py"]
        subset = arm_cfg["expected_config_subset"]
        assert subset["modern_block"] is modern_block
        assert subset["modern_deltanet"] is False
        assert subset["ttt"] == {"enabled": False}
        for key, want in flags.items():
            assert subset[key] is want, (arm, key)
        defaults = arm_cfg["documented_defaults"]
        assert defaults["modern_block"] is modern_block
        assert defaults["params"] == EXPECTED_PARAMS[arm]
        assert defaults["capacity_delta_params"] == (
            EXPECTED_PARAMS[arm] - 63389184)
    assert cfg["arms"]["modern_full"]["role"] == "control"
    assert cfg["arms"]["loo_rmsnorm"]["role"] == "retention_candidate"
    assert cfg["arms"]["loo_rmsnorm"]["replicated_screen_candidate"] is True
    assert cfg["arms"]["loo_value_residual"][
        "replicated_screen_candidate"] is True
    assert cfg["arms"]["loo_both"]["role"] == "exploratory_combined"
    assert cfg["arms"]["loo_both"]["exploratory"] is True
    assert cfg["arms"]["loo_both"]["dropped_component"] == [
        "rmsnorm", "value_residual"]
    assert cfg["arms"]["loo_both"][
        "replicated_screen_candidate"] is False

    cm = cfg["capacity_match"]
    assert cm["baseline_params"] == 63389184
    assert cm["tolerance_pct"] == 1.0
    assert cm["comparator_arm"] == COMPARATOR
    assert cm["primary_candidate_arms"] == PRIMARY
    assert cm["exploratory_candidate_arm"] == EXPLORATORY
    assert cm["paired_delta_params_candidate_minus_comparator"] == {
        "loo_rmsnorm": 13056, "loo_value_residual": -7, "loo_both": 13049}

    decision = cfg["decision"]
    assert decision["all_runs_required"] == 12
    assert decision["seeds_required"] == 3
    assert decision["comparator_arm"] == COMPARATOR
    assert decision["candidate_arms"] == CANDIDATES
    assert decision["primary_candidate_arms"] == PRIMARY
    assert decision["exploratory_candidate_arm"] == EXPLORATORY
    assert decision["retention_margin_nats"] == pytest.approx(0.01)
    assert decision["threshold_float_tolerance_nats"] == 1e-12
    assert decision["require_all_per_seed_deltas_lte_margin"] is True
    assert decision["require_mean_delta_lte_margin"] is True
    assert decision["default_decision"] == "RETAINED"
    assert decision["noninferior_decision"] == "NONINFERIOR"
    assert "NOT a significance test" in decision["noninferior_rule"]
    assert "NOT a superiority claim" in decision["noninferior_rule"]
    assert "+0.01" in decision["noninferior_rule"]
    assert "every one of the 3 per-seed deltas" in decision["noninferior_rule"]
    assert "NO-DATA" in decision["no_data_rule"]
    no_claim = decision["no_claim"].lower()
    for needle in ("confirmation", "not a release", "asi", "terminal-bench",
                   "not a significance test", "not a superiority claim",
                   "unnecessary", "harmful", "replaced"):
        assert needle in no_claim
    assert "NOT in the single-seed ablation" in decision["exploratory_note"]
    assert "prospective evidence" in decision["exploratory_note"]
    assert "not as a replicated screen" in decision["exploratory_note"]

    budget = cfg["budget"]
    assert budget["pod_gpu"] == "1x RTX 4090"
    assert budget["pod_count"] == 1
    assert budget["sequential_runs"] == 12
    assert budget["ttl_hours"] == 14.0
    assert budget["spend_cap_usd"] == 4.5
    assert budget["estimated_cost_usd"] <= 4.5
    assert cfg["runner"]["workspace"] == "/workspace/modernretention"

    manifest = cfg["source_manifest"]
    assert manifest["commit"] == cfg["base_commit"]
    for arm in ARMS:
        assert manifest["arm_files"][arm] == runner.arm_needed_files(
            cfg["arms"][arm])
    for rel, pin in manifest["files"].items():
        assert (REPO / rel).is_file()
        lf_sha = schema.lf_normalized_sha256((REPO / rel).read_bytes())
        assert lf_sha == pin["sha256_lf"], rel


def test_seed_freshness_scan() -> None:
    cfg = load_cfg()
    assert cfg["seeds"] == SEEDS
    # Preferred triple 20270105-20270107 was scanned before freeze and
    # conservatively avoided because 20270105 appears as a rejected-mutation
    # test literal; chosen seeds are absent everywhere outside this package.
    assert not (set(SEEDS) & FROZEN_OLD_SEEDS)
    own = {
        CONFIG_PATH.resolve(), PREREG_DOC.resolve(),
        (REPO / "tests" / "test_modern_retention_confirmation.py").resolve(),
        (REPO / "research" / "modern_retention_confirmation_schema.py").resolve(),
        (REPO / "research" / "modern_retention_confirmation_runner.py").resolve(),
        (REPO / "research" / "modern_retention_confirmation_aggregate.py").resolve(),
        (REPO / "research" / "modern_retention_confirmation_watch.py").resolve(),
        (REPO / "research" / "build_modern_retention_confirmation_bundle.py").resolve(),
    }
    seed_hits: list[str] = []
    for path in (REPO / "research").glob("*.json"):
        if path.resolve() == CONFIG_PATH.resolve():
            continue
        if "config" not in path.name and "confirmation" not in path.name \
                and "screen" not in path.name:
            continue
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(obj, dict):
            continue
        if obj.get("seed") in SEEDS or (
                isinstance(obj.get("seeds"), list)
                and set(obj["seeds"]) & set(SEEDS)):
            seed_hits.append(path.name)
    assert seed_hits == []
    # No other 63M LM config/doc may use these seeds (the full main-repo +
    # 50-worktree + git-history scan is recorded in the PREREG doc).
    doc_globs = (
        "docs/*MODERN*.md", "docs/*ARCHITECTURE*.md", "docs/*LOOPED*.md",
        "docs/*RETENTION*.md", "docs/*ABLATION*.md")
    candidate_paths = set()
    for pattern in ("research/*config*.json", "research/*confirmation*.json",
                    "research/*screen*.json", "research/*ablation*.json",
                    *doc_globs):
        for p in REPO.glob(pattern):
            candidate_paths.add(p.resolve())
    for path in sorted(candidate_paths):
        if path in own or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:  # noqa: BLE001
            continue
        for seed in SEEDS:
            if str(seed) in text:
                seed_hits.append(f"{path.relative_to(REPO.resolve()).as_posix()}:"
                                 f"{seed}")
    assert seed_hits == []


def test_config_validation_rejects_mutations() -> None:
    base = load_cfg()

    def mutate(fn) -> None:
        cfg = copy.deepcopy(base)
        fn(cfg)
        assert schema.validate_config(cfg), fn

    mutations = [
        lambda c: c.__setitem__("seeds", [20270108, 20270109, 20270111]),
        lambda c: c["run_order"].pop(),
        lambda c: c["run_order"].__setitem__(
            1, {"arm": "loo_value_residual", "seed": 20270108}),
        lambda c: c["arms"].pop("loo_both"),
        lambda c: c["arms"]["loo_both"].__setitem__("expected_params", 1),
        lambda c: c["arms"]["loo_both"].__setitem__(
            "cli_args", ["--rope", "--swiglu", "--qk-norm",
                         "--value-residual", "--gated-attn"]),
        lambda c: c["arms"]["loo_rmsnorm"]["cli_args"].insert(0,
                                                             "--modern-block"),
        lambda c: c["arms"]["modern_full"]["cli_args"].append("--rope"),
        lambda c: c["arms"]["loo_rmsnorm"]["expected_config_subset"].__setitem__(
            "rmsnorm", True),
        lambda c: c["arms"]["loo_both"]["expected_config_subset"].__setitem__(
            "modern_block", True),
        lambda c: c["arms"]["loo_both"].__setitem__("role", "control"),
        lambda c: c["arms"]["loo_both"].__setitem__(
            "replicated_screen_candidate", True),
        lambda c: c["decision"].__setitem__("retention_margin_nats", 0.02),
        lambda c: c["decision"].__setitem__(
            "threshold_float_tolerance_nats", 1e-9),
        lambda c: c["decision"].__setitem__("default_decision", "PASS"),
        lambda c: c["decision"].__setitem__(
            "require_all_per_seed_deltas_lte_margin", False),
        lambda c: c["decision"].__setitem__(
            "noninferior_rule", "mean delta <= 0"),
        lambda c: c["decision"].__setitem__("no_claim", "release"),
        lambda c: c["budget"].__setitem__("ttl_hours", 12.0),
        lambda c: c["budget"].__setitem__("spend_cap_usd", 99.0),
        lambda c: c["runner"].__setitem__("workspace", "/workspace/other"),
        lambda c: c["recipe"].__setitem__("steps", 3051),
        lambda c: c["corpus"].__setitem__("shard_sha256", "0" * 64),
        lambda c: c["source_manifest"]["files"]["src/atomzero/transformer.py"].__setitem__(
            "blob_sha1", "0" * 40),
    ]
    for idx, fn in enumerate(mutations):
        cfg = copy.deepcopy(base)
        fn(cfg)
        assert schema.validate_config(cfg), idx
    # Wrong type / non-object config.
    assert schema.validate_config([])
    assert schema.validate_config(None)


def test_expected_params_match_cpu_instantiation_and_config_subsets() -> None:
    src = str(REPO / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from atomzero.transformer import TransformerLM

    cfg = load_cfg()
    kwargs = {
        "modern_full": dict(modern_block=True),
        "loo_rmsnorm": dict(
            rope=True, rmsnorm=False, swiglu=True, qk_norm=True,
            value_residual=True, gated_attn=True),
        "loo_value_residual": dict(
            rope=True, rmsnorm=True, swiglu=True, qk_norm=True,
            value_residual=False, gated_attn=True),
        "loo_both": dict(
            rope=True, rmsnorm=False, swiglu=True, qk_norm=True,
            value_residual=False, gated_attn=True),
    }
    configs = {}
    for arm in ARMS:
        model = TransformerLM(
            8192, 768, 8, 12, 2048, max_seq=512, causal_sdpa=True,
            **kwargs[arm])
        total = sum(p.numel() for p in model.parameters())
        configs[arm] = copy.deepcopy(model.config_dict())
        del model
        gc.collect()
        assert total == EXPECTED_PARAMS[arm]
        assert total == cfg["arms"][arm]["expected_params"]
        delta = total - 63389184
        delta_pct = 100.0 * delta / 63389184
        assert abs(delta_pct) <= cfg["capacity_match"]["tolerance_pct"]
        assert abs(cfg["arms"][arm]["param_delta_vs_baseline_pct"]
                   - delta_pct) <= 5e-4
        assert cfg["arms"][arm]["documented_defaults"][
            "capacity_delta_params"] == delta
        assert schema.config_subset_mismatches(
            configs[arm], cfg["arms"][arm]["expected_config_subset"],
            "config") == []
        # Individual flags differ from --modern-block serialization: preset
        # arms serialize modern_block=true, LOO arms serializes false.
        if arm == COMPARATOR:
            assert configs[arm]["modern_block"] is True
        else:
            assert configs[arm]["modern_block"] is False
        assert configs[arm]["modern_deltanet"] is False
        assert configs[arm]["ff"] == 2048

    # Exact capacity arithmetic / paired deltas.
    assert EXPECTED_PARAMS["modern_full"] - 63389184 == -362137
    assert EXPECTED_PARAMS["loo_rmsnorm"] - 63389184 == -349081
    assert EXPECTED_PARAMS["loo_value_residual"] - 63389184 == -362144
    assert EXPECTED_PARAMS["loo_both"] - 63389184 == -349088
    assert EXPECTED_PARAMS["loo_both"] == (
        EXPECTED_PARAMS["modern_full"] + 13056 - 7)
    assert (EXPECTED_PARAMS["loo_rmsnorm"]
            - EXPECTED_PARAMS["modern_full"]) == 13056
    assert (EXPECTED_PARAMS["loo_value_residual"]
            - EXPECTED_PARAMS["modern_full"]) == -7
    assert (EXPECTED_PARAMS["loo_both"]
            - EXPECTED_PARAMS["modern_full"]) == 13049


def test_parser_helpers() -> None:
    assert schema.find_metric({"loss": 1.5}) == (1.5, "loss")
    assert schema.find_metric({"metrics": {"val_loss": 2.0}}) == (
        2.0, "val_loss")
    assert schema.find_metric({"loss": True}) == (None, None)
    assert schema.extract_loss({"eval": {"loss": 4.5}}) == 4.5
    assert schema.finite_number(1.0)
    assert not schema.finite_number(float("nan"))
    assert not schema.finite_number(True)
    assert schema.is_strict_int(3052, 3052)
    assert not schema.is_strict_int(True, 1)
    assert schema.run_id_for("loo_both", 20270108) == "loo_both_s20270108"
    cfg = load_cfg()
    assert schema.expected_tokens(cfg) == 400031744
    assert schema.arm_spec_for(cfg, "loo_both")["expected_params"] == 63040096
    assert schema.expected_run_order() == tuple(
        (arm, seed) for seed in SEEDS for arm in ARMS)


# ---------------------------------------------------------------------------
# Eval / run artifact validation
# ---------------------------------------------------------------------------

def test_validate_eval_report_accepts_valid_and_rejects_mutations() -> None:
    cfg = load_cfg()
    for arm in ARMS:
        entry = valid_eval_entry(cfg, arm)
        ok_entry, loss, problems = schema.validate_eval_report(
            cfg, arm, 20270108, [entry])
        assert problems == [], (arm, problems)
        assert ok_entry is entry
        assert loss == pytest.approx(3.10)
        _e, loss2, problems2 = schema.validate_eval_report(
            cfg, arm, 20270108, entry)
        assert problems2 == [] and loss2 == pytest.approx(3.10)

    mutations = [
        lambda e: e.pop("loss"),
        lambda e: (e.pop("loss"), e.__setitem__("val_loss", 3.1)),
        lambda e: e.__setitem__("loss", float("nan")),
        lambda e: e.__setitem__("loss", 0.0),
        lambda e: e.pop("ppl"),
        lambda e: e.__setitem__("ppl", -1.0),
        lambda e: e.pop("bpb"),
        lambda e: e.__setitem__("bpb", None),
        lambda e: e.__setitem__("windows", 32),
        lambda e: e.__setitem__("seq", 1024),
        lambda e: e.__setitem__("step", 3051),
        lambda e: e.__setitem__("seen", 400031743),
        lambda e: e.__setitem__("params", 63027047),
        lambda e: e["config"].__setitem__("modern_block", True),
        lambda e: e["config"].__setitem__("rmsnorm", True),
        lambda e: e["config"].__setitem__("ttt", {"enabled": True}),
        lambda e: e["config"].__setitem__("modern_deltanet", True),
        lambda e: e["config"].__setitem__("speedrun_tricks", True),
        lambda e: e.__setitem__("loss", 3.1) or e.__setitem__("config", None),
    ]
    for idx, fn in enumerate(mutations):
        entry = valid_eval_entry(cfg, "loo_both")
        fn(entry)
        _e, _loss, problems = schema.validate_eval_report(
            cfg, "loo_both", 20270108, [entry])
        assert problems, idx
    # Wrong list length / unknown arm / unknown seed.
    entry = valid_eval_entry(cfg, "loo_both")
    assert schema.validate_eval_report(
        cfg, "loo_both", 20270108, [entry, entry])[2]
    assert schema.validate_eval_report(cfg, "nope", 20270108, entry)[2]
    assert schema.validate_eval_report(
        cfg, "loo_both", 20270111, entry)[2]


def test_validate_run_artifacts_accepts_valid_and_rejects_mutations(
        tmp_path: Path) -> None:
    cfg = load_cfg()
    write_all_valid(tmp_path)
    for seed in SEEDS:
        for arm in ARMS:
            rec = schema.validate_run_artifacts(
                cfg, arm, seed, tmp_path / schema.run_id_for(arm, seed))
            assert rec["valid"] is True, (arm, seed, rec["problems"])
            assert rec["status"] == "VALID"
            assert rec["problems"] == []
            assert rec["params"] == EXPECTED_PARAMS[arm]
            assert rec["capacity_matched"] is True

    cases = {
        "run_param_mismatch": dict(run_overrides={"params": 63027048}),
        "run_params_expected_wrong": dict(
            run_overrides={"params_expected": 63027048}),
        "checkpoint_param_wrong": dict(
            run_overrides={"checkpoint": {
                "step": 3052, "seen": 400031744,
                "params": 63027048, "config_matches_expected": True}}),
        "run_eval_loss_mismatch": dict(run_overrides={"eval_loss": 9.9}),
        "eval_loss_alias": dict(
            eval_overrides={"loss": None}, remove_eval=False),
        "eval_param_mismatch": dict(eval_overrides={"params": 63027048}),
        "eval_cfg_wrong": dict(
            eval_overrides={"config": None}),
        "corpus_sha_wrong": dict(
            run_overrides={"corpus": {
                "path": "/x", "bytes": 1000000000, "tokens": 500000000,
                "sha256": "0" * 64}}),
        "source_commit_wrong": dict(
            run_overrides={"source_commit": "0" * 40}),
        "config_canon_wrong": dict(
            run_overrides={"config_canonical_sha256": "0" * 64}),
        "peak_gpu_null": dict(run_overrides={"peak_gpu_memory_mib": None}),
        "peak_rss_null": dict(run_overrides={"peak_rss_mb": None}),
        "peak_memory_missing": dict(run_overrides={"peak_memory_mib": 0}),
        "tok_s_wrong": dict(run_overrides={"tok_s": 1.0}),
        "wall_zero": dict(run_overrides={"train_wall_seconds": 0.0}),
        "wrong_seed": dict(run_overrides={"seed": 20270111}),
        "wrong_arm": dict(run_overrides={"arm": "loo_rmsnorm"}),
        "wrong_run_index": dict(run_overrides={"run_index": 1}),
        "wrong_cli_args": dict(run_overrides={"cli_args": ["--modern-block"]}),
        "wrong_arch_config": dict(run_overrides={
            "architecture_config": {"modern_block": True}}),
        "missing_field": dict(run_overrides={"steps": None}),
        "missing_corpus": dict(run_overrides={"corpus": None}),
    }
    for name, kw in cases.items():
        d = tmp_path / name
        d.mkdir()
        arm = "loo_both"
        write_run(d, arm, 20270108, 3.1, **kw)
        sub = d / schema.run_id_for(arm, 20270108)
        rec = schema.validate_run_artifacts(cfg, arm, 20270108, sub)
        assert rec["valid"] is False, name
        assert rec["status"] == "NO-DATA", name
        assert rec["problems"], name

    # Command mutations.
    for upstream in ("cmd_extra_flag", "cmd_wrong_seed", "cmd_drop_flag",
                     "eval_cmd_wrong_windows", "eval_cmd_extra_flag"):
        d = tmp_path / upstream
        d.mkdir()
        write_run(d, "loo_both", 20270108, 3.1)
        sub = d / schema.run_id_for("loo_both", 20270108)
        run_p = sub / "run.json"
        run = json.loads(run_p.read_text(encoding="utf-8"))
        if upstream == "cmd_extra_flag":
            run["cmd"].append("--modern-block")
        elif upstream == "cmd_wrong_seed":
            run["cmd"][run["cmd"].index("--seed") + 1] = "20270111"
        elif upstream == "cmd_drop_flag":
            run["cmd"].remove("--gated-attn")
        elif upstream == "eval_cmd_wrong_windows":
            run["eval_cmd"][run["eval_cmd"].index("--windows") + 1] = "32"
        else:
            run["eval_cmd"].append("--extra")
        run_p.write_text(json.dumps(run), encoding="utf-8")
        rec = schema.validate_run_artifacts(
            cfg, "loo_both", 20270108, sub)
        assert rec["valid"] is False, upstream


# ---------------------------------------------------------------------------
# Aggregate / gate
# ---------------------------------------------------------------------------

def _contrast_decision(artifacts: Path, losses: dict | None = None) -> dict:
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    return summary


def test_aggregate_default_mixed_and_exploratory_labels(tmp_path: Path) -> None:
    summary = _contrast_decision(tmp_path / "artifacts")
    cfg = load_cfg()
    assert summary["harness"] == "modern_retention_confirmation"
    assert summary["round"] == cfg["round"]
    assert summary["name"] == cfg["name"]
    assert summary["seeds"] == SEEDS
    assert summary["comparator_arm"] == COMPARATOR
    assert summary["candidate_arms"] == CANDIDATES
    assert summary["integrity_ok"] is True
    assert summary["integrity_status"] == "VALID"
    assert summary["problems"] == []
    assert summary["extra_artifact_dirs"] == []
    assert summary["overall"]["verdict"] == "MIXED"
    assert summary["overall"]["primary_decisions"] == {
        "loo_rmsnorm": "NONINFERIOR",
        "loo_value_residual": "NONINFERIOR"}
    assert summary["overall"]["exploratory_decision"] == "RETAINED"
    assert summary["overall"]["noninferior_candidates"] == PRIMARY
    assert summary["overall"]["retained_candidates"] == [EXPLORATORY]
    assert summary["overall"]["no_data_candidates"] == []
    assert all(summary["overall"]["conditions"].values())

    c = summary["contrasts"]
    assert set(c) == set(CANDIDATES)
    for arm in PRIMARY:
        rec = c[arm]
        assert rec["decision"] == "NONINFERIOR"
        assert rec["noninferior"] is True
        assert rec["gate_pass"] is True
        assert rec["retained"] is False
        assert rec["supported_for_simplification"] is True
        assert rec["is_primary"] is True
        assert rec["is_exploratory"] is False
        assert rec["replicated_screen_candidate"] is True
        assert rec["prospective_evidence_only"] is False
        assert rec["classification"] == "primary_retention_candidate"
        assert all(rec["conditions"].values())
        assert rec["noninferiority_margin_nats"] == pytest.approx(0.01)
        assert rec["threshold_float_tolerance_nats"] == 1e-12
    r = c["loo_rmsnorm"]
    assert r["per_seed_deltas_nats"] == pytest.approx(
        [0.004, 0.006, 0.008], abs=1e-9)
    assert r["mean_delta_nats"] == pytest.approx(0.006, abs=1e-9)
    assert r["sd_delta_nats"] == pytest.approx(0.002, abs=1e-9)
    assert r["dz"] == pytest.approx(3.0, abs=1e-6)
    assert r["paired_effect_size_dz"] == pytest.approx(3.0, abs=1e-6)
    assert r["min_delta_nats"] == pytest.approx(0.004, abs=1e-9)
    assert r["max_delta_nats"] == pytest.approx(0.008, abs=1e-9)
    assert r["n_seeds_valid"] == 3
    assert r["params"] == r["params_expected"] == 63040103
    # Descriptive throughput context is present but explicitly not gated.
    ctx = r["descriptive_context"]
    assert ctx["gate_inputs"] is False
    assert ctx["mean_comparator_wall_seconds"] == pytest.approx(3600.0)
    assert ctx["mean_candidate_wall_seconds"] == pytest.approx(3300.0)
    assert ctx["mean_wall_ratio_candidate_over_comparator"] == pytest.approx(
        3300.0 / 3600.0)
    assert ctx["mean_tok_s_ratio_candidate_over_comparator"] == pytest.approx(
        (400031744.0 / 3300.0) / (400031744.0 / 3600.0))
    assert ctx["mean_peak_memory_ratio_candidate_over_comparator"] == (
        pytest.approx(10500.0 / 11000.0))
    e = c[EXPLORATORY]
    assert e["decision"] == "RETAINED"
    assert e["noninferior"] is False
    assert e["gate_pass"] is False
    assert e["retained"] is True
    assert e["supported_for_simplification"] is False
    assert e["classification"] == "exploratory_combined"
    assert e["is_exploratory"] is True
    assert e["is_primary"] is False
    assert e["replicated_screen_candidate"] is False
    assert e["prospective_evidence_only"] is True
    assert e["dropped_component"] == ["rmsnorm", "value_residual"]
    assert e["mean_delta_nats"] == pytest.approx(0.025, abs=1e-9)
    assert e["conditions"]["all_per_seed_deltas_lte_margin"] is False
    assert e["conditions"]["mean_delta_lte_margin"] is False
    assert summary["primary_contrasts"].keys() == set(PRIMARY)
    assert summary["exploratory_contrast"]["arm"] == EXPLORATORY

    # Gate rule and identity/hash pins.
    rule = summary["gate_rule"]
    assert rule["all_runs_required"] == 12
    assert rule["retention_margin_nats"] == pytest.approx(0.01)
    assert rule["threshold_float_tolerance_nats"] == 1e-12
    assert rule["not_a_significance_test"] is True
    assert rule["not_a_superiority_claim"] is True
    assert rule["no_multiplicity_adjustment"] is True
    assert rule["throughput_is_gate_input"] is False
    assert summary["config_sha256_lf"] == schema.EXPECTED_CONFIG_LF_SHA256
    assert summary["config_canonical_sha256"] == (
        schema.EXPECTED_CONFIG_CANONICAL_SHA256)
    assert summary["source_manifest_sha256"] == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    assert summary["config_validation"]["ok"] is True
    assert all(summary["config_validation"][k] is True for k in (
        "config_sha256_lf_match", "config_canonical_sha256_match",
        "source_manifest_sha256_match"))
    assert "not a release" in summary["no_claim"].lower()
    assert "asi" in summary["no_claim"].lower()
    assert "terminal-bench" in summary["no_claim"].lower()
    assert summary["aggregate"]["n_runs_total"] == 12
    assert summary["aggregate"]["n_runs_valid"] == 12
    assert summary["aggregate"]["n_seeds_valid"] == 3
    assert summary["aggregate"]["paired_delta_params_vs_comparator"] == {
        "loo_rmsnorm": 13056, "loo_value_residual": -7, "loo_both": 13049}
    for rid, rec in summary["runs"].items():
        assert rec["valid"] is True and rec["status"] == "VALID"
        assert rec["final_eval_loss"] > 0
        assert rec["eval_metric_key"] == "loss"
    for seed in SEEDS:
        ps = summary["per_seed"][str(seed)]
        assert ps["status"] == "VALID" and ps["all_four_runs_valid"] is True
        assert ps["comparator_valid"] is True
        assert set(ps["candidates"]) == set(CANDIDATES)
        assert ps["candidates"]["loo_rmsnorm"]["delta_nats"] == pytest.approx(
            DEFAULT_DELTAS["loo_rmsnorm"][seed], abs=1e-9)


def test_aggregate_all_noninferior_and_all_retained(tmp_path: Path) -> None:
    losses_ok = {}
    losses_ret = {}
    for seed in SEEDS:
        base = COMPARATOR_LOSSES[seed]
        losses_ok[(COMPARATOR, seed)] = base
        losses_ret[(COMPARATOR, seed)] = base
        for arm in CANDIDATES:
            # all noninferior: every delta <= +0.01
            losses_ok[(arm, seed)] = base + (
                0.004 if arm == "loo_rmsnorm" else
                0.002 if arm == "loo_value_residual" else 0.008)
        # all retained: per-seed boundary fail for rmsnorm (mean < 0.01),
        # mean > 0.01 for the other two.
        deltas_ret = {
            "loo_rmsnorm": [0.005, 0.005, 0.012],
            "loo_value_residual": [0.02, 0.02, 0.02],
            "loo_both": [0.011, 0.011, 0.011],
        }
        for arm in CANDIDATES:
            losses_ret[(arm, seed)] = base + deltas_ret[arm][
                SEEDS.index(seed)]
    s_ok = _contrast_decision(tmp_path / "ok", losses_ok)
    assert s_ok["overall"]["verdict"] == "ALL_NONINFERIOR"
    assert s_ok["overall"]["noninferior_candidates"] == CANDIDATES
    assert s_ok["overall"]["retained_candidates"] == []
    assert all(c["supported_for_simplification"] is True
               for c in s_ok["contrasts"].values())
    # Exploratory remains labeled even when NONINFERIOR.
    assert s_ok["contrasts"][EXPLORATORY]["classification"] == (
        "exploratory_combined")
    assert s_ok["contrasts"][EXPLORATORY]["is_exploratory"] is True
    assert s_ok["contrasts"][EXPLORATORY]["prospective_evidence_only"] is True

    s_ret = _contrast_decision(tmp_path / "ret", losses_ret)
    assert s_ret["overall"]["verdict"] == "ALL_RETAINED"
    assert s_ret["overall"]["noninferior_candidates"] == []
    assert s_ret["overall"]["retained_candidates"] == CANDIDATES
    rms = s_ret["contrasts"]["loo_rmsnorm"]
    assert rms["decision"] == "RETAINED"
    assert rms["mean_delta_nats"] == pytest.approx(0.0073333333, abs=1e-6)
    assert rms["conditions"]["mean_delta_lte_margin"] is True
    assert rms["conditions"]["all_per_seed_deltas_lte_margin"] is False


def test_gate_threshold_boundaries_1e12(tmp_path: Path) -> None:
    base = 3.0
    margin = 0.01
    tol = 1e-12

    def run_case(name: str, cand_offsets: list[float]):
        losses = {}
        for seed in SEEDS:
            losses[(COMPARATOR, seed)] = base
            for arm in CANDIDATES:
                # primary arms pass comfortably; loo_both uses test offsets
                if arm == EXPLORATORY:
                    losses[(arm, seed)] = (
                        base + margin + cand_offsets[SEEDS.index(seed)])
                else:
                    losses[(arm, seed)] = base + 0.001
        s = _contrast_decision(tmp_path / name, losses)
        e = s["contrasts"][EXPLORATORY]
        return s, e

    # Exact +0.01 boundary (float subtraction is slightly below 0.01) passes.
    s, e = run_case("exact", [0.0, 0.0, 0.0])
    assert e["per_seed_deltas_nats"] == pytest.approx(
        [0.009999999999999787] * 3, abs=1e-15)
    assert all(d <= margin + tol for d in e["per_seed_deltas_nats"])
    assert e["mean_delta_nats"] <= margin + tol
    assert e["decision"] == "NONINFERIOR"
    assert s["overall"]["verdict"] == "ALL_NONINFERIOR"

    # Within 1e-12 float tolerance passes.
    _s, e = run_case("inside_tol", [5e-13, 5e-13, 5e-13])
    assert all(d <= margin + tol for d in e["per_seed_deltas_nats"])
    assert e["mean_delta_nats"] <= margin + tol
    assert e["decision"] == "NONINFERIOR"

    # Outside 1e-12 float tolerance on one seed fails even if mean is near.
    _s, e = run_case("one_outside_tol",
                     [5e-13, 5e-13, 2e-12])
    assert e["conditions"]["mean_delta_lte_margin"] is True
    assert e["conditions"]["all_per_seed_deltas_lte_margin"] is False
    assert e["decision"] == "RETAINED"
    assert e["retained"] is True

    # All three outside tolerance fail mean and per-seed conditions.
    _s, e = run_case("all_outside_tol", [2e-12, 2e-12, 2e-12])
    assert e["conditions"]["mean_delta_lte_margin"] is False
    assert e["conditions"]["all_per_seed_deltas_lte_margin"] is False
    assert e["decision"] == "RETAINED"

    # Negative deltas (candidate better) pass non-inferiority too.
    _s, e = run_case("negative", [-0.02, -0.01, 0.0])
    assert e["decision"] == "NONINFERIOR"
    assert e["mean_delta_nats"] < 0


def _apply_artifact_mutation(artifacts: Path, kind: str) -> None:
    write_all_valid(artifacts)
    rid = schema.run_id_for(EXPLORATORY, 20270109)
    rdir = artifacts / rid
    if kind == "missing_run_json":
        (rdir / "run.json").unlink()
    elif kind == "missing_eval_json":
        (rdir / "eval.json").unlink()
    elif kind == "missing_run_dir":
        import shutil
        shutil.rmtree(rdir)
    elif kind == "corrupt_run_json":
        (rdir / "run.json").write_text("{broken", encoding="utf-8")
    elif kind == "corrupt_eval_json":
        (rdir / "eval.json").write_text("not json", encoding="utf-8")
    elif kind == "eval_loss_mismatch":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["loss"] += 1.0
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "eval_params_mismatch":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["params"] = 63027047
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "run_params_mismatch":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["params"] = 63027047
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "checkpoint_params_mismatch":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["checkpoint"]["params"] = 63027047
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "eval_config_mutation":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["config"]["rmsnorm"] = True
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "run_config_mutation":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["architecture_config"]["modern_block"] = True
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "alias_loss_only":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["val_loss"] = obj[0].pop("loss")
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "ppl_missing":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0].pop("ppl")
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "bpb_null":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["bpb"] = None
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "windows_wrong":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["windows"] = 32
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "step_wrong":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["step"] = 3051
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "seen_wrong":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj[0]["seen"] = 400031743
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "extra_eval_entries":
        obj = json.loads((rdir / "eval.json").read_text(encoding="utf-8"))
        obj.append(obj[0])
        (rdir / "eval.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "run_cmd_extra_flag":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["cmd"].append("--modern-block")
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "run_cmd_wrong_seed":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["cmd"][obj["cmd"].index("--seed") + 1] = "20270111"
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "eval_cmd_extra_flag":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["eval_cmd"].append("--tamper")
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "corpus_sha_wrong":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["corpus"]["sha256"] = "0" * 64
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "source_commit_wrong":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["source_commit"] = "0" * 40
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "config_sha_lf_wrong":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["config_sha256_lf"] = "0" * 64
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "peak_gpu_null":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["peak_gpu_memory_mib"] = None
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "peak_rss_null":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["peak_rss_mb"] = None
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "tok_s_inconsistent":
        obj = json.loads((rdir / "run.json").read_text(encoding="utf-8"))
        obj["tok_s"] = 1.0
        (rdir / "run.json").write_text(json.dumps(obj), encoding="utf-8")
    elif kind == "extra_arm_dir":
        extra = artifacts / "loo_rope_s20270108"
        write_run(extra, EXPLORATORY, 20270108, 3.1)
        # rename to wrong arm directory name
    elif kind == "extra_seed_dir":
        extra = artifacts / "modern_full_s20270111"
        write_run(extra, COMPARATOR, 20270111, 3.1)
    elif kind == "duplicate_copy_dir":
        extra = artifacts / "modern_full_s20270108_copy"
        write_run(extra, COMPARATOR, 20270108, 3.1)
    else:
        raise AssertionError(kind)


@pytest.mark.parametrize("kind", [
    "missing_run_json", "missing_eval_json", "missing_run_dir",
    "corrupt_run_json", "corrupt_eval_json", "eval_loss_mismatch",
    "eval_params_mismatch", "run_params_mismatch",
    "checkpoint_params_mismatch", "eval_config_mutation",
    "run_config_mutation", "alias_loss_only", "ppl_missing", "bpb_null",
    "windows_wrong", "step_wrong", "seen_wrong", "extra_eval_entries",
    "run_cmd_extra_flag", "run_cmd_wrong_seed", "eval_cmd_extra_flag",
    "corpus_sha_wrong", "source_commit_wrong", "config_sha_lf_wrong",
    "peak_gpu_null", "peak_rss_null", "tok_s_inconsistent",
    "extra_seed_dir", "duplicate_copy_dir",
])
def test_aggregate_invalid_artifacts_fail_closed(tmp_path: Path,
                                                 kind: str) -> None:
    artifacts = tmp_path / "artifacts"
    _apply_artifact_mutation(artifacts, kind)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems, kind
    assert summary["integrity_ok"] is False, kind
    assert summary["integrity_status"] == "FAILED"
    assert summary["overall"]["verdict"] == "NO-DATA", kind
    for arm in CANDIDATES:
        rec = summary["contrasts"][arm]
        assert rec["decision"] == "NO-DATA", (kind, arm)
        assert rec["noninferior"] is False
        assert rec["gate_pass"] is False
        assert rec["retained"] is False
        assert rec["supported_for_simplification"] is False
    if kind in ("extra_seed_dir", "duplicate_copy_dir"):
        assert summary["extra_artifact_dirs"], kind


def test_aggregate_extra_arm_dir_fails_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    (artifacts / "loo_rope_s20270108" / "ckpt").mkdir(parents=True)
    (artifacts / "loo_rope_s20270108" / "run.json").write_text(
        "{}", encoding="utf-8")
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["extra_artifact_dirs"] == ["loo_rope_s20270108"]
    assert any("unexpected extra artifact directory" in p for p in problems)


def test_aggregate_missing_all_runs_fail_closed(tmp_path: Path) -> None:
    summary, problems = agg.aggregate(tmp_path / "missing_artifacts",
                                      config_path=CONFIG_PATH)
    assert problems
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["aggregate"]["n_runs_valid"] == 0


def test_aggregate_invalid_config_fails_closed(tmp_path: Path) -> None:
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    mutations = [
        lambda c: c["decision"].__setitem__("retention_margin_nats", 0.02),
        lambda c: c["seeds"].__setitem__(0, 20270111),
        lambda c: c["arms"].pop("loo_both"),
        lambda c: c["decision"].__setitem__("default_decision", "PASS"),
    ]
    for idx, fn in enumerate(mutations):
        bad = copy.deepcopy(cfg)
        fn(bad)
        p = tmp_path / f"bad_{idx}.json"
        p.write_text(json.dumps(bad, indent=2) + "\n", encoding="utf-8")
        summary, problems = agg.aggregate(artifacts, config_path=p)
        assert problems, idx
        assert summary["integrity_ok"] is False
        assert summary["overall"]["verdict"] == "NO-DATA"
        assert all(c["decision"] == "NO-DATA"
                   for c in summary["contrasts"].values())
        assert summary["config_validation"]["ok"] is False


def test_aggregate_cli_atomic_and_exit_codes(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    out = tmp_path / "summary.json"
    out.write_text('{"stale": true}', encoding="utf-8")
    rc = agg.main(["--artifacts", str(artifacts), "--config",
                   str(CONFIG_PATH), "--out", str(out)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "MIXED"
    assert not out.with_name(out.name + ".tmp").exists()
    # Now corrupt one run; stale summary must be removed/replaced, exit 1.
    (artifacts / schema.run_id_for(EXPLORATORY, 20270108) /
     "eval.json").write_text("bad", encoding="utf-8")
    rc2 = agg.main(["--artifacts", str(artifacts), "--config",
                    str(CONFIG_PATH), "--out", str(out)])
    assert rc2 == 1
    summary2 = json.loads(out.read_text(encoding="utf-8"))
    assert summary2["integrity_ok"] is False
    assert summary2["overall"]["verdict"] == "NO-DATA"
    # Missing config -> exit 1 NO-DATA summary.
    out3 = tmp_path / "summary3.json"
    rc3 = agg.main(["--artifacts", str(artifacts), "--config",
                    str(tmp_path / "nope.json"), "--out", str(out3)])
    assert rc3 == 1
    summary3 = json.loads(out3.read_text(encoding="utf-8"))
    assert summary3["integrity_ok"] is False
    assert summary3["overall"]["verdict"] == "NO-DATA"


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def test_runner_commands_match_frozen_recipe() -> None:
    cfg = load_cfg()
    ws = Path(cfg["runner"]["workspace"])
    corpus = ws / "data" / "corpus_v6_shard_1gb.bin"
    tok = ws / "data" / "chat_en_bpe8k.json"
    for seed in SEEDS:
        for arm in ARMS:
            arm_dir = ws / "arms" / arm
            ckpt = ws / "artifacts" / f"{arm}_s{seed}" / "ckpt"
            cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt, corpus,
                                         seed)
            problems: list[str] = []
            schema._validate_train_cmd(cmd, cfg, arm, seed, problems)
            assert problems == []
            assert cmd[cmd.index("--ff") + 1] == "2048"
            assert cmd[cmd.index("--seed") + 1] == str(seed)
            assert "--causal-sdpa" in cmd
            assert "--no-checkpoint" in cmd
            assert "--resume" not in cmd
            assert cmd[-len(cfg["arms"][arm]["cli_args"]):] == (
                cfg["arms"][arm]["cli_args"])
            ev_cmd = runner.build_eval_cmd(
                cfg, arm_dir, ckpt, corpus, tok,
                ws / "artifacts" / f"{arm}_s{seed}" / "eval.json.tmp")
            p2: list[str] = []
            schema._validate_eval_cmd(ev_cmd, cfg, arm, seed, p2)
            assert p2 == []
            assert ev_cmd[ev_cmd.index("--seq") + 1] == "512"
            assert ev_cmd[ev_cmd.index("--windows") + 1] == "64"
            assert ev_cmd[ev_cmd.index("--device") + 1] == "cuda"
    # Mutation rejection: add --modern-block to LOO arm, or drop arm flag.
    cmd = runner.build_train_cmd(
        cfg, "loo_both", ws / "arms" / "loo_both",
        ws / "artifacts" / "loo_both_s20270108" / "ckpt", corpus, 20270108)
    p3: list[str] = []
    schema._validate_train_cmd(cmd + ["--modern-block"], cfg, "loo_both",
                               20270108, p3)
    assert p3
    p4: list[str] = []
    schema._validate_train_cmd(cmd[:-1], cfg, "loo_both", 20270108, p4)
    assert any("missing configured cli_args" in x for x in p4)


def test_runner_run_logged_records_peak_memory_keys(tmp_path: Path) -> None:
    log = tmp_path / "console.log"
    env = dict(os.environ)
    cmd = [sys.executable, "-c",
           "import json; print(json.dumps({'step': 1, 'loss': 2.0}))"]
    rc, rows, peak = runner.run_logged(
        cmd, env, tmp_path, log, append=False, sample_interval=0.05)
    assert rc == 0
    assert rows == [{"step": 1, "loss": 2.0}]
    assert set(peak) == {"peak_gpu_memory_mib", "peak_rss_mb",
                         "peak_memory_mib"}


def test_checkpoint_meta_deduplicates_tied_parameters(tmp_path: Path) -> None:
    import torch
    from atomzero.transformer import TransformerLM

    torch.manual_seed(0)
    model = TransformerLM(64, 32, 2, 4, 48, max_seq=16)
    path = tmp_path / "model.pt"
    torch.save({"step": 3052, "seen": 400031744,
                "state": model.state_dict(), "config": model.config_dict()},
               path)
    log = tmp_path / "ckpt.log"
    meta = runner._checkpoint_meta(path, log)
    unique_params = sum(p.numel() for p in model.parameters())
    raw_state_sum = sum(v.numel() for v in model.state_dict().values())
    assert raw_state_sum > unique_params
    assert meta == (3052, 400031744, unique_params)
    info = runner._checkpoint_info(path, log)
    assert info["step"] == 3052 and info["seen"] == 400031744
    assert info["params"] == unique_params


def _setup_fake_workspace(tmp_path: Path):
    cfg = load_cfg()
    cfg_path = tmp_path / "modern_retention_confirmation_config.json"
    cfg_path.write_bytes(CONFIG_PATH.read_bytes())
    wt = tmp_path / "workspace"
    wt.mkdir()
    (wt / "data").mkdir()
    (wt / "data" / "chat_en_bpe8k.json").write_text("{}", encoding="utf-8")
    for arm in ARMS:
        arm_dir = wt / "arms" / arm
        for rel in runner.arm_needed_files(cfg["arms"][arm]):
            p = arm_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# stub\n", encoding="utf-8")
    return cfg, cfg_path, wt


def _monkeypatch_runner(monkeypatch, cfg, fake_run_logged,
                        fake_checkpoint_info) -> None:
    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms", lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-29T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", fake_checkpoint_info)
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)


def test_runner_smoke_cpu_monkeypatched(tmp_path: Path, monkeypatch) -> None:
    import torch

    cfg, cfg_path, wt = _setup_fake_workspace(tmp_path)
    commands: list[list[str]] = []

    def fake_run_logged(cmd, env, cwd, console_log, on_row=None,
                        append=True, sample_interval=2.0):
        commands.append([str(x) for x in cmd])
        if any(str(x).endswith("train_dense_lm.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            torch.save({"step": 3052, "seen": 400031744}, out / "model.pt")
            rid = out.parent.name
            arm = rid.rsplit("_s", 1)[0]
            wall = DEFAULT_WALLS[arm]
            peak = {
                "peak_memory_mib": DEFAULT_PEAK[arm],
                "peak_gpu_memory_mib": DEFAULT_PEAK[arm] - 500.0,
                "peak_rss_mb": 3000.0,
            }
            return 0, [{"step": 3052, "tokens": 400031744,
                        "elapsed_s": wall}], peak
        if any(str(x).endswith("eval_pretrain.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            rid = out.parent.name
            arm, seed_s = rid.rsplit("_s", 1)
            seed = int(seed_s)
            arm_cfg = cfg["arms"][arm]
            entry = {
                "checkpoint": cmd[cmd.index("--checkpoint") + 1],
                "params": arm_cfg["expected_params"],
                "config": eval_config_for(cfg, arm),
                "loss": DEFAULT_LOSSES[(arm, seed)],
                "ppl": math.exp(min(DEFAULT_LOSSES[(arm, seed)], 20.0)),
                "bpb": 1.10 if arm != COMPARATOR else 1.20,
                "tokens": 32768, "bytes": 126114, "windows": 64,
                "seq": 512, "step": 3052, "seen": 400031744,
            }
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps([entry]), encoding="utf-8")
            peak = {
                "peak_memory_mib": DEFAULT_PEAK[arm],
                "peak_gpu_memory_mib": DEFAULT_PEAK[arm] - 500.0,
                "peak_rss_mb": 3000.0,
            }
            return 0, [], peak
        return 1, [], {}

    def fake_checkpoint_info(path, logfile):
        if not path.is_file():
            return None
        rid = path.parent.parent.name
        arm = rid.rsplit("_s", 1)[0]
        return {
            "step": 3052, "seen": 400031744,
            "params": cfg["arms"][arm]["expected_params"],
            "config": eval_config_for(cfg, arm),
            "config_matches_expected": True,
        }

    _monkeypatch_runner(monkeypatch, cfg, fake_run_logged,
                        fake_checkpoint_info)
    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 0
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert status["completed_runs"] == [
        schema.run_id_for(arm, seed) for seed in SEEDS for arm in ARMS]
    assert status["total_runs"] == 12
    assert not status["failed"]
    assert len(commands) == 24  # 12 train + 12 eval
    artifacts = wt / "artifacts"
    for seed in SEEDS:
        for arm in ARMS:
            rid = schema.run_id_for(arm, seed)
            rec = schema.validate_run_artifacts(cfg, arm, seed,
                                                artifacts / rid)
            assert rec["problems"] == [], (arm, seed, rec["problems"])
            assert rec["valid"] is True
            run = json.loads(
                (artifacts / rid / "run.json").read_text(encoding="utf-8"))
            assert run["peak_memory_mib"] == DEFAULT_PEAK[arm]
            assert run["tok_s"] == pytest.approx(
                400031744.0 / DEFAULT_WALLS[arm])
            assert run["checkpoint"]["step"] == 3052
            assert run["run_index"] == (
                SEEDS.index(seed) * 4 + ARMS.index(arm) + 1)
    summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "MIXED"
    # Resume/skip path: all 12 valid runs + matching checkpoints skip cleanly.
    called: list[int] = []

    def no_train(*a, **k):
        called.append(1)
        return 1, [], {}

    monkeypatch.setattr(runner, "run_logged", no_train)
    rc2 = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc2 == 0
    assert called == []
    status2 = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status2["state"] == "done"
    assert len(status2["completed_runs"]) == 12
    # Removing one final checkpoint makes that run not skippable; fake train
    # failure is retried max_run_attempts=2 with identical flags and fails.
    missing_ckpt = (artifacts / schema.run_id_for(EXPLORATORY, 20270109) /
                    "ckpt" / "model.pt")
    if missing_ckpt.exists():
        missing_ckpt.unlink()
    called.clear()
    rc3 = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc3 == 2
    assert len(called) == 2
    status3 = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status3["state"] == "failed"
    assert schema.run_id_for(EXPLORATORY, 20270109) in status3["failed"]


@pytest.mark.parametrize("case", ["peak_gpu_null", "ppl_missing", "bpb_null"])
def test_runner_final_validation_blocks_done_on_invalid_schema(
        tmp_path: Path, monkeypatch, case: str) -> None:
    import torch

    cfg, cfg_path, wt = _setup_fake_workspace(tmp_path)
    invalid_rid = schema.run_id_for(COMPARATOR, SEEDS[0])

    def fake_run_logged(cmd, env, cwd, console_log, on_row=None,
                        append=True, sample_interval=2.0):
        if any(str(x).endswith("train_dense_lm.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            torch.save({"step": 3052, "seen": 400031744}, out / "model.pt")
            rid = out.parent.name
            arm = rid.rsplit("_s", 1)[0]
            peak = {
                "peak_memory_mib": DEFAULT_PEAK[arm],
                "peak_gpu_memory_mib": DEFAULT_PEAK[arm] - 500.0,
                "peak_rss_mb": 3000.0,
            }
            if case == "peak_gpu_null" and rid == invalid_rid:
                peak["peak_gpu_memory_mib"] = None
            return 0, [{"step": 3052, "tokens": 400031744,
                        "elapsed_s": DEFAULT_WALLS[arm]}], peak
        if any(str(x).endswith("eval_pretrain.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            rid = out.parent.name
            arm, seed_s = rid.rsplit("_s", 1)
            seed = int(seed_s)
            arm_cfg = cfg["arms"][arm]
            entry = {
                "checkpoint": cmd[cmd.index("--checkpoint") + 1],
                "params": arm_cfg["expected_params"],
                "config": eval_config_for(cfg, arm),
                "loss": DEFAULT_LOSSES[(arm, seed)],
                "ppl": math.exp(min(DEFAULT_LOSSES[(arm, seed)], 20.0)),
                "bpb": 1.10 if arm != COMPARATOR else 1.20,
                "tokens": 32768, "bytes": 126114, "windows": 64,
                "seq": 512, "step": 3052, "seen": 400031744,
            }
            if rid == invalid_rid and case == "ppl_missing":
                entry.pop("ppl")
            if rid == invalid_rid and case == "bpb_null":
                entry["bpb"] = None
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps([entry]), encoding="utf-8")
            peak = {
                "peak_memory_mib": DEFAULT_PEAK[arm],
                "peak_gpu_memory_mib": DEFAULT_PEAK[arm] - 500.0,
                "peak_rss_mb": 3000.0,
            }
            return 0, [], peak
        return 1, [], {}

    def fake_checkpoint_info(path, logfile):
        if not path.is_file():
            return None
        rid = path.parent.parent.name
        arm = rid.rsplit("_s", 1)[0]
        return {
            "step": 3052, "seen": 400031744,
            "params": cfg["arms"][arm]["expected_params"],
            "config": eval_config_for(cfg, arm),
            "config_matches_expected": True,
        }

    _monkeypatch_runner(monkeypatch, cfg, fake_run_logged,
                        fake_checkpoint_info)
    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 2
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "failed"
    assert invalid_rid in status["failed"]
    assert status["final_validation_problems"]
    if case == "peak_gpu_null":
        assert status["failed"][invalid_rid]["stage"] == "final_validation"
        assert "peak_gpu_memory_mib" in " ".join(
            status["final_validation_problems"])
    else:
        assert status["failed"][invalid_rid]["stage"] == "eval"
        assert not (wt / "artifacts" / invalid_rid / "eval.json").exists()
        assert not (wt / "artifacts" / invalid_rid / "run.json").exists()


# ---------------------------------------------------------------------------
# Watcher
# ---------------------------------------------------------------------------

def _valid_artifact_tar_bytes() -> bytes:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "src"
        root.mkdir()
        artifacts = root / "artifacts"
        write_all_valid(artifacts)
        for seed in SEEDS:
            for arm in ARMS:
                rid = schema.run_id_for(arm, seed)
                d = artifacts / rid
                (d / "train_console.log").write_text(
                    "train log\n", encoding="utf-8")
                (d / "eval_console.log").write_text(
                    "eval log\n", encoding="utf-8")
        (artifacts / "pod_summary.json").write_text(json.dumps({
            "harness": schema.EXPECTED_HARNESS,
            "completed_runs": [
                schema.run_id_for(arm, seed)
                for seed in SEEDS for arm in ARMS],
            "failed": {},
        }), encoding="utf-8")
        (artifacts / "corpus_meta.json").write_text(
            json.dumps({"sha256": load_cfg()["corpus"]["shard_sha256"]}),
            encoding="utf-8")
        (root / "status.json").write_text(json.dumps({
            "state": "done", "completed_runs": [
                schema.run_id_for(arm, seed)
                for seed in SEEDS for arm in ARMS],
        }), encoding="utf-8")
        (root / "pins.json").write_text("{}", encoding="utf-8")
        for rel in (
                f"research/{watch.CONFIG_FILENAME}",
                f"research/{watch.RUNNER_FILENAME}",
                f"research/{watch.SCHEMA_FILENAME}",
                f"research/{watch.AGGREGATE_FILENAME}",
                f"research/{watch.WATCH_FILENAME}"):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("stub\n", encoding="utf-8")
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            for p in sorted(root.rglob("*")):
                if p.is_file():
                    tf.add(p, arcname=p.relative_to(root).as_posix())
        return buf.getvalue()


VALID_ARTIFACT_TAR = None


def _valid_artifact_tar() -> bytes:
    global VALID_ARTIFACT_TAR
    if VALID_ARTIFACT_TAR is None:
        VALID_ARTIFACT_TAR = _valid_artifact_tar_bytes()
    return VALID_ARTIFACT_TAR


def _fake_watcher_run_factory(tmp_path: Path, scenario: str):
    calls: list[list[str]] = []
    state = {"pod_remove_calls": 0, "aggregate_calls": 0,
             "diag_calls": 0, "required_checks": 0, "rm_commands": []}

    def completed(cmd, rc=0, out="", err=""):
        return subprocess.CompletedProcess(cmd, rc, out, err)

    def write_diag_tar(local: Path):
        with tarfile.open(local, "w:gz") as tf:
            info = tarfile.TarInfo("status.json")
            data = b"{}"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        calls.append(cmd)
        if cmd[0] == "ssh":
            remote = cmd[-1]
            if "__DRIVER_ALIVE__" in remote:
                if scenario == "runner_failed":
                    status = {"state": "failed", "error": "boom",
                              "completed_runs": []}
                    alive = 0
                elif scenario in ("watch_timeout", "driver_alive"):
                    status = {"state": "training", "step": 1}
                    alive = 1
                elif scenario == "driver_stopped_incomplete":
                    status = {"state": "training", "step": 1}
                    alive = 0
                else:
                    status = {
                        "state": "done", "step": 3052,
                        "tokens": 400031744,
                        "harness": schema.EXPECTED_HARNESS,
                        "name": schema.EXPECTED_NAME,
                        "round": schema.EXPECTED_ROUND,
                        "seeds": SEEDS,
                        "config_sha256": hashlib.sha256(
                            CONFIG_PATH.read_bytes()).hexdigest(),
                        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256,
                        "config_canonical_sha256":
                            schema.EXPECTED_CONFIG_CANONICAL_SHA256,
                        "source_manifest_sha256":
                            schema.EXPECTED_SOURCE_MANIFEST_SHA256,
                        "failed": {},
                        "completed_runs": [
                            schema.run_id_for(arm, seed)
                            for seed in SEEDS for arm in ARMS],
                        "total_runs": 12,
                    }
                    alive = 1
                return completed(
                    cmd, 0,
                    json.dumps(status) + f"\n__DRIVER_ALIVE__={alive}\n")
            if "--ignore-failed-read" in remote:
                state["diag_calls"] += 1
                return completed(cmd, 0, "")
            if "MISSING:" in remote:
                state["required_checks"] += 1
                if scenario == "remote_missing":
                    return completed(
                        cmd, 0,
                        "MISSING:artifacts/loo_both_s20270108/ckpt/"
                        "model.pt\n")
                return completed(cmd, 0, "")
            if "tar -czf" in remote:
                if scenario == "tar_timeout":
                    raise subprocess.TimeoutExpired(cmd, timeout)
                if scenario == "tar_failed":
                    return completed(cmd, 1, "", "tar failed")
                return completed(cmd, 0, "")
            return completed(cmd, 1, "", "unexpected ssh")
        if cmd[0] == "scp":
            local = Path(cmd[-1])
            if local.name.endswith("diagnostics.tar.gz"):
                write_diag_tar(local)
                return completed(cmd, 0, "")
            if scenario == "scp_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "scp_failed":
                return completed(cmd, 1, "", "scp failed")
            if scenario == "artifacts_invalid":
                root = tmp_path / "bad_src"
                root.mkdir(exist_ok=True)
                artifacts = root / "artifacts"
                write_all_valid(artifacts)
                (artifacts / schema.run_id_for(EXPLORATORY, SEEDS[1]) /
                 "eval.json").unlink()
                for seed in SEEDS:
                    for arm in ARMS:
                        d = artifacts / schema.run_id_for(arm, seed)
                        (d / "train_console.log").write_text(
                            "log\n", encoding="utf-8")
                        (d / "eval_console.log").write_text(
                            "log\n", encoding="utf-8")
                (artifacts / "pod_summary.json").write_text(
                    "{}", encoding="utf-8")
                (artifacts / "corpus_meta.json").write_text(
                    "{}", encoding="utf-8")
                (root / "status.json").write_text("{}", encoding="utf-8")
                (root / "pins.json").write_text("{}", encoding="utf-8")
                for rel in (
                        f"research/{watch.CONFIG_FILENAME}",
                        f"research/{watch.RUNNER_FILENAME}",
                        f"research/{watch.SCHEMA_FILENAME}",
                        f"research/{watch.AGGREGATE_FILENAME}",
                        f"research/{watch.WATCH_FILENAME}"):
                    p = root / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text("stub\n", encoding="utf-8")
                with tarfile.open(local, "w:gz") as tf:
                    for p in sorted(root.rglob("*")):
                        if p.is_file():
                            tf.add(p, arcname=p.relative_to(root).as_posix())
                return completed(cmd, 0, "")
            if scenario == "extract_failed":
                local.write_bytes(b"not a tar")
                return completed(cmd, 0, "")
            local.write_bytes(_valid_artifact_tar())
            return completed(cmd, 0, "")
        if cmd[0] == "lium":
            if len(cmd) >= 2 and cmd[1] == "ps":
                if "--json" not in cmd:
                    return completed(cmd, 1, "", "ps must use --json")
                if scenario == "ps_rc_nonzero":
                    return completed(cmd, 1, "[]", "api unavailable")
                if scenario == "ps_empty":
                    return completed(cmd, 0, "", "")
                if scenario == "ps_malformed":
                    return completed(cmd, 0, "Error: bad credentials\n", "")
                if scenario == "ps_folded_text":
                    return completed(
                        cmd, 0,
                        "Pods (1 active)\natomzero-watch-\ntest running\n",
                        "")
                if scenario == "ps_dict_not_list":
                    return completed(cmd, 0, json.dumps({"pods": []}), "")
                if scenario == "ps_bad_record":
                    return completed(
                        cmd, 0, json.dumps([{"id": "other"}]), "")
                if scenario == "removal_unverified":
                    return completed(cmd, 0, json.dumps([{
                        "id": "pod1", "huid": "huid-watch-test",
                        "name": "atomzero-watch-test"}]), "")
                if scenario == "ps_still_id":
                    return completed(cmd, 0, json.dumps([{
                        "id": "pod1", "huid": "other-huid",
                        "name": "other-name"}]), "")
                if scenario == "ps_still_huid":
                    return completed(cmd, 0, json.dumps([{
                        "id": "other-id", "huid": "huid-watch-test",
                        "name": "other-name"}]), "")
                if scenario == "ps_still_name":
                    return completed(cmd, 0, json.dumps([{
                        "id": "other-id", "huid": "other-huid",
                        "name": "atomzero-watch-test"}]), "")
                if scenario == "ps_other_pods_only":
                    return completed(cmd, 0, json.dumps([{
                        "id": "other-id", "huid": "other-huid",
                        "name": "atomzero-watch-test-other"}]), "")
                return completed(cmd, 0, "[]", "")
            if len(cmd) >= 2 and cmd[1] == "rm":
                state["pod_remove_calls"] += 1
                state["rm_commands"].append(list(cmd))
                return completed(
                    cmd, 1, "Removed 1 pod(s): huid-watch-test", "")
            return completed(cmd, 0, "")
        if any(str(x).endswith(
                "modern_retention_confirmation_aggregate.py") for x in cmd):
            state["aggregate_calls"] += 1
            out_path = Path(cmd[cmd.index("--out") + 1])
            artifacts = Path(cmd[cmd.index("--artifacts") + 1])
            cfg_path = Path(cmd[cmd.index("--config") + 1])
            if scenario == "aggregate_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "aggregate_error":
                raise RuntimeError("aggregate boom")
            if scenario == "stale_no_write":
                out_path.unlink(missing_ok=True)
                return completed(cmd, 0, "{}")
            summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
            if scenario == "aggregate_rc1":
                summary["integrity_ok"] = False
                summary["overall"] = {"verdict": "NO-DATA",
                                      "integrity_ok": False}
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 1, json.dumps(summary), "no-data")
            if scenario == "summary_bad_identity":
                summary["name"] = "other_name"
                summary["config_sha256"] = "0" * 64
                summary["seeds"] = [1, 2, 3]
            if scenario == "summary_integrity_false":
                summary["integrity_ok"] = False
            if scenario == "summary_inconsistent_pass":
                summary["contrasts"]["loo_rmsnorm"]["decision"] = "RETAINED"
            if scenario == "summary_inconsistent_verdict":
                summary["overall"]["verdict"] = "ALL_RETAINED"
            if scenario == "summary_missing_exploratory_label":
                summary["contrasts"][EXPLORATORY][
                    "classification"] = "primary_retention_candidate"
            out_path.write_text(json.dumps(summary), encoding="utf-8")
            return completed(cmd, 0, json.dumps({
                "overall": summary["overall"]}))
        return completed(cmd, 1, "", "unexpected command")

    return fake_run, calls, state


def _run_watcher_scenario(tmp_path: Path, monkeypatch, scenario: str,
                          stale: bool = True, extra_args=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    pod_info = tmp_path / "pod.json"
    pod_info.write_text(json.dumps({
        "pod": {"id": "pod1", "huid": "huid-watch-test",
                "ip": "1.2.3.4", "ports": {"22": 2222},
                "name": "atomzero-watch-test"}}), encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    if stale:
        (out_dir / "modernretention_watch_done.json").write_text(
            json.dumps({"stale": "done"}), encoding="utf-8")
        (out_dir / "modernretention_watch_failed.json").write_text(
            json.dumps({"stale": "failed"}), encoding="utf-8")
        (out_dir / "modernretention_summary.json").write_text(
            json.dumps({"stale": "summary"}), encoding="utf-8")
        (out_dir / "modernretention_aggregate.log").write_text(
            "stale log", encoding="utf-8")
        (out_dir / "modernretention_artifacts_manifest.json").write_text(
            "{}", encoding="utf-8")
    fake_run, calls, state = _fake_watcher_run_factory(tmp_path, scenario)
    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch.time, "sleep", lambda *_: None)
    argv = [
        "--pod-info", str(pod_info),
        "--out-dir", str(out_dir),
        "--config", str(CONFIG_PATH),
        "--aggregate-script", str(
            REPO / "research" /
            "modern_retention_confirmation_aggregate.py"),
        "--poll-seconds", "0.01",
        "--timeout-hours", "1",
    ]
    if extra_args:
        argv += extra_args
    if scenario == "watch_timeout":
        clock = {"t": 1000.0}

        def _fake_time():
            value = clock["t"]
            clock["t"] += 1000.0
            return value

        monkeypatch.setattr(watch.time, "time", _fake_time)
    rc = watch.main(argv)
    return rc, out_dir, calls, state


def test_watcher_defaults_args_and_tar_command(tmp_path: Path,
                                               monkeypatch) -> None:
    args = watch.parse_args([])
    assert Path(args.pod_info).name == "lium_modernretention.json"
    assert args.out_dir == ""
    assert args.remote_root == "/workspace/modernretention"
    assert args.remote_tar == "/workspace/modernretention_results.tar.gz"
    assert args.poll_seconds == 60.0
    assert args.timeout_hours == 14.0
    assert Path(args.config).name == (
        "modern_retention_confirmation_config.json")
    assert Path(args.aggregate_script).name == (
        "modern_retention_confirmation_aggregate.py")
    assert args.destroy_on_failed is False
    assert len(watch.EXPECTED_RUN_IDS) == 12
    assert watch.EXPECTED_RUN_IDS[0] == "modern_full_s20270108"
    assert watch.EXPECTED_RUN_IDS[-1] == "loo_both_s20270110"

    custom = watch.parse_args([
        "--pod-info", "pod.json", "--out-dir", "out",
        "--remote-root", "/workspace/custom",
        "--remote-tar", "/workspace/custom.tar.gz",
        "--poll-seconds", "5", "--timeout-hours", "2",
        "--destroy-on-failed"])
    assert custom.pod_info == "pod.json"
    assert custom.out_dir == "out"
    assert custom.remote_root == "/workspace/custom"
    assert custom.remote_tar == "/workspace/custom.tar.gz"
    assert custom.poll_seconds == 5.0
    assert custom.timeout_hours == 2.0
    assert custom.destroy_on_failed is True

    monkeypatch.setenv("MODERNRETENTION_POLL_SECONDS", "7")
    monkeypatch.setenv("MODERNRETENTION_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("MODERNRETENTION_REMOTE_ROOT", "/workspace/envroot")
    env_args = watch.parse_args([])
    assert env_args.poll_seconds == 7.0
    assert env_args.timeout_hours == 3.5
    assert env_args.remote_root == "/workspace/envroot"

    cmd = watch.build_remote_tar_command(args.remote_root, args.remote_tar)
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
    assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < \
        cmd.index("-C")
    assert "artifacts status.json runner.out driver.pid" in cmd
    for name in ("config.json", "runner.py", "schema.py", "aggregate.py",
                 "watch.py"):
        assert f"research/modern_retention_confirmation_{name}" in cmd
    assert "pins.json" in cmd
    diag_cmd = watch.build_diagnostics_tar_command(
        args.remote_root, "/workspace/diag.tar.gz")
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in diag_cmd
    assert "--ignore-failed-read" in diag_cmd
    req = watch.build_remote_required_files_command(args.remote_root)
    for rid in watch.EXPECTED_RUN_IDS:
        for fname in ("run.json", "eval.json", "ckpt/model.pt",
                      "train_console.log", "eval_console.log"):
            assert f"artifacts/{rid}/{fname}" in req
    assert "artifacts/pod_summary.json" in req
    assert "artifacts/corpus_meta.json" in req
    probe = watch.status_probe_command(args.remote_root)
    assert "__DRIVER_ALIVE__=" in probe
    st, alive = watch.parse_status_probe(
        '{"state": "done"}\n__DRIVER_ALIVE__=1\n')
    assert st == {"state": "done"} and alive == 1
    st2, alive2 = watch.parse_status_probe("garbage\n__DRIVER_ALIVE__=0\n")
    assert st2 is None and alive2 == 0


def test_watcher_safe_console_text_cp1254() -> None:
    text = watch.safe_console_text("ok \u2713 \u2022 dan\u0131\u015fma")
    assert isinstance(text, str)
    text.encode("cp1254", errors="replace")
    code = (
        "import sys; sys.path.insert(0, r'%s'); "
        "from research import modern_retention_confirmation_watch as w; "
        "w.safe_print('state=done \\u2713 \\u2022')"
    ) % str(REPO)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1254"
    env["PYTHONPATH"] = str(REPO)
    res = subprocess.run([sys.executable, "-c", code], env=env,
                         capture_output=True, timeout=60)
    assert res.returncode == 0, res.stderr


def test_watcher_success_clears_stale_verifies_and_destroys(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "success")
    assert rc == 0
    assert state["pod_remove_calls"] >= 1
    assert state["rm_commands"]
    for rm_cmd in state["rm_commands"]:
        assert rm_cmd[:2] == ["lium", "rm"]
        assert "--name-only" in rm_cmd
        assert "-y" in rm_cmd
        assert "huid-watch-test" in rm_cmd
        assert "atomzero-watch-test" not in rm_cmd
    assert state["required_checks"] >= 1
    assert state["aggregate_calls"] == 1
    done = json.loads(
        (out_dir / "modernretention_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done["pod_id"] == "pod1"
    assert done["pod_huid"] == "huid-watch-test"
    assert done["harness"] == "modern_retention_confirmation"
    assert done["seeds"] == SEEDS
    assert done["summary_overall"]["verdict"] == "MIXED"
    assert done["summary_contrasts"]["loo_both"]["decision"] == "RETAINED"
    assert done["summary_config_sha256"] == hashlib.sha256(
        CONFIG_PATH.read_bytes()).hexdigest()
    assert done["summary_config_sha256_lf"] == (
        schema.EXPECTED_CONFIG_LF_SHA256)
    assert done["summary_source_manifest_sha256"] == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    assert done["pod_removed_attempted"] is True
    assert done["pod_removed_verified"] is True
    assert done["artifact_files"] > 0
    assert (out_dir / "modernretention_summary.json").is_file()
    assert (out_dir / "modernretention_artifacts_manifest.json").is_file()
    assert not (out_dir / "modernretention_watch_failed.json").exists()
    manifest = json.loads(
        (out_dir / "modernretention_artifacts_manifest.json")
        .read_text(encoding="utf-8"))
    assert manifest["excluded_patterns"] == [
        "artifacts/*/ckpt/model*.pt"]
    assert manifest["count"] == manifest["count"] > 0


@pytest.mark.parametrize("scenario,reason", [
    ("runner_failed", "runner_failed"),
    ("driver_stopped_incomplete", "driver_stopped_incomplete"),
    ("watch_timeout", "watch_timeout"),
    ("remote_missing", "remote_required_files_missing"),
    ("tar_timeout", "remote_tar_timeout"),
    ("tar_failed", "remote_tar_failed"),
    ("scp_timeout", "scp_timeout"),
    ("scp_failed", "scp_failed"),
    ("extract_failed", "extract_failed"),
    ("artifacts_invalid", "artifacts_invalid"),
    ("aggregate_timeout", "aggregate_timeout"),
    ("aggregate_error", "aggregate_error"),
    ("aggregate_rc1", "aggregate_failed"),
    ("stale_no_write", "summary_missing"),
    ("summary_bad_identity", "summary_invalid"),
    ("summary_integrity_false", "summary_invalid"),
    ("summary_inconsistent_pass", "summary_invalid"),
    ("summary_inconsistent_verdict", "summary_invalid"),
    ("summary_missing_exploratory_label", "summary_invalid"),
    ("removal_unverified", "pod_removal_unverified"),
    ("ps_rc_nonzero", "pod_removal_unverified"),
    ("ps_empty", "pod_removal_unverified"),
    ("ps_malformed", "pod_removal_unverified"),
    ("ps_folded_text", "pod_removal_unverified"),
    ("ps_dict_not_list", "pod_removal_unverified"),
    ("ps_bad_record", "pod_removal_unverified"),
    ("ps_still_id", "pod_removal_unverified"),
    ("ps_still_huid", "pod_removal_unverified"),
    ("ps_still_name", "pod_removal_unverified"),
])
def test_watcher_failure_paths_never_done(tmp_path: Path, monkeypatch,
                                          scenario: str,
                                          reason: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario)
    assert rc == 1
    assert not (out_dir / "modernretention_watch_done.json").exists()
    assert not (out_dir / "modernretention_summary.json").exists()
    fail = json.loads(
        (out_dir / "modernretention_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert fail["reason"] == reason, fail
    assert fail["harness"] == "modern_retention_confirmation"
    assert state["pod_remove_calls"] >= 1
    if scenario in ("driver_stopped_incomplete", "runner_failed"):
        assert state["diag_calls"] >= 1
    if scenario in ("summary_bad_identity", "summary_integrity_false",
                    "summary_inconsistent_pass",
                    "summary_inconsistent_verdict",
                    "summary_missing_exploratory_label"):
        assert fail["problems"]


def test_watcher_removal_verified_with_other_pods_exact_identity(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, _calls, _state = _run_watcher_scenario(
        tmp_path, monkeypatch, "ps_other_pods_only")
    assert rc == 0
    done = json.loads(
        (out_dir / "modernretention_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done["pod_removed_verified"] is True


def test_watcher_load_info_single_pod_shapes_and_validation(
        tmp_path: Path) -> None:
    pod = {"id": "pod1", "huid": "huid1", "name": "name1", "ip": "1.2.3.4",
           "ports": {"22": 2222}}
    for idx, payload in enumerate((pod, {"pod": pod}, [pod])):
        p = tmp_path / f"p{idx}.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        assert watch.load_info(p) == (
            "1.2.3.4", 2222, "pod1", "name1", "huid1")
    bad_shapes = [
        {"pods": [pod]},
        [pod, pod],
        [],
        "text",
        {"pod": "x"},
    ]
    for idx, payload in enumerate(bad_shapes):
        p = tmp_path / f"bad{idx}.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(Exception):
            watch.load_info(p)
    for missing in ("id", "huid", "name", "ip"):
        bad = copy.deepcopy(pod)
        bad.pop(missing)
        p = tmp_path / f"missing_{missing}.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(Exception):
            watch.load_info(p)
    for bad_ports in (None, {}, {"22": None}, {"22": 0},
                      {"22": 70000}, {"23": 2222}):
        bad = copy.deepcopy(pod)
        bad["ports"] = bad_ports
        p = tmp_path / f"ports_{abs(hash(str(bad_ports)))}.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(Exception):
            watch.load_info(p)


def test_watcher_corrupt_or_multi_pod_info_returns_2(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    (out_dir / "modernretention_watch_done.json").write_text(
        "{}", encoding="utf-8")
    pod = {"id": "pod1", "huid": "huid1", "name": "name1", "ip": "1.2.3.4",
           "ports": {"22": 2222}}
    for idx, payload in enumerate((
            json.dumps([pod, pod]), "{broken", json.dumps({"pods": []}))):
        pod_info = tmp_path / f"pod_{idx}.json"
        pod_info.write_text(payload, encoding="utf-8")
        rc = watch.main(["--pod-info", str(pod_info), "--out-dir",
                         str(out_dir), "--config", str(CONFIG_PATH),
                         "--aggregate-script", str(
                             REPO / "research" /
                             "modern_retention_confirmation_aggregate.py")])
        assert rc == 2
        assert not (out_dir / "modernretention_watch_done.json").exists()
        fail = json.loads(
            (out_dir / "modernretention_watch_failed.json")
            .read_text(encoding="utf-8"))
        assert fail["reason"] == "pod_info_invalid"
    rc = watch.main(["--pod-info", str(tmp_path / "missing.json"),
                     "--out-dir", str(out_dir), "--config",
                     str(CONFIG_PATH), "--aggregate-script", str(
                         REPO / "research" /
                         "modern_retention_confirmation_aggregate.py")])
    assert rc == 2
    assert not (out_dir / "modernretention_watch_done.json").exists()
    fail = json.loads(
        (out_dir / "modernretention_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert fail["reason"] == "pod_info_missing"


def test_watcher_pod_status_json_fail_closed_and_exact_identity() -> None:
    pods = [{"id": "id1", "huid": "huid1", "name": "name1"}]
    assert watch.parse_pods_json(json.dumps(pods)) == pods
    for bad in ("", "   ", "Pods (1 active)\nname running\n", "{}",
                json.dumps({"pods": []}), json.dumps([{"id": "x"}]),
                json.dumps([1]), "not json"):
        with pytest.raises(Exception):
            watch.parse_pods_json(bad)
    assert watch.pod_absent_from_ps([], "name1", "id1", "huid1") is True
    assert watch.pod_absent_from_ps(
        [{"id": "other", "huid": "other", "name": "name1-other"}],
        "name1", "id1", "huid1") is True
    for rec in (
            {"id": "id1", "huid": "other", "name": "other"},
            {"id": "other", "huid": "huid1", "name": "other"},
            {"id": "other", "huid": "other", "name": "name1"}):
        assert watch.pod_absent_from_ps([rec], "name1", "id1", "huid1") is False
    assert watch.pod_absent_from_ps(None, "name1", "id1", "huid1") is False
    assert watch.pod_absent_from_ps(
        [{"id": "id1", "huid": "huid1"}], "name1", "id1", "huid1") is False


def test_watcher_safe_extract_tar_rejects_unsafe_members(
        tmp_path: Path) -> None:
    dest = tmp_path / "dest"

    def build_tar(path: Path, member_name: str, *,
                  link: bool = False) -> None:
        with tarfile.open(path, "w:gz") as tf:
            info = tarfile.TarInfo(member_name)
            if link:
                info.type = tarfile.SYMTYPE
                info.linkname = "/etc/passwd"
                info.size = 0
                tf.addfile(info)
            else:
                data = b"data"
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))

    for idx, name in enumerate((
            "/abs/file", "../escape", "a/../../escape", "C:/drive",
            "a/b:c", "..\\escape")):
        p = tmp_path / f"bad_{idx}.tar.gz"
        build_tar(p, name)
        with pytest.raises(ValueError):
            watch.safe_extract_tar(p, dest)
    p = tmp_path / "link.tar.gz"
    build_tar(p, "a/link", link=True)
    with pytest.raises(ValueError):
        watch.safe_extract_tar(p, dest)
    good = tmp_path / "good.tar.gz"
    build_tar(good, "a/b/ok.txt")
    extracted = watch.safe_extract_tar(good, dest)
    assert len(extracted) == 1
    assert (dest / "a" / "b" / "ok.txt").read_bytes() == b"data"


def test_summary_problems_rejects_tampering(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    def check_mutation(desc: str, mutate) -> None:
        mutated = copy.deepcopy(summary)
        mutate(mutated)
        assert watch.summary_problems(mutated, CONFIG_PATH), desc

    check_mutation("name", lambda s: s.__setitem__("name", "other"))
    check_mutation("seeds", lambda s: s.__setitem__("seeds", [1, 2, 3]))
    check_mutation("config_sha", lambda s: s.__setitem__(
        "config_sha256", "0" * 64))
    check_mutation("lf", lambda s: s.__setitem__("config_sha256_lf", "0" * 64))
    check_mutation("canon", lambda s: s.__setitem__(
        "config_canonical_sha256", "0" * 64))
    check_mutation("manifest", lambda s: s.__setitem__(
        "source_manifest_sha256", "0" * 64))
    check_mutation("integrity", lambda s: s.__setitem__(
        "integrity_ok", False))
    check_mutation("problems", lambda s: s.__setitem__("problems", ["x"]))
    check_mutation("missing_run", lambda s: s["runs"].pop(
        "loo_both_s20270110"))
    check_mutation("extra_run", lambda s: s["runs"].__setitem__(
        "extra_run", {"valid": True, "status": "VALID"}))
    check_mutation("run_invalid", lambda s: s["runs"][
        "loo_both_s20270110"].__setitem__("valid", False))
    check_mutation("per_seed", lambda s: s["per_seed"].pop("20270109"))
    check_mutation("per_seed_invalid", lambda s: s["per_seed"][
        "20270109"].__setitem__("status", "NO-DATA"))
    check_mutation("agg_counts", lambda s: s["aggregate"].__setitem__(
        "n_runs_valid", 11))
    check_mutation("contrast_missing", lambda s: s["contrasts"].pop("loo_both"))
    check_mutation("decision", lambda s: s["contrasts"]["loo_rmsnorm"].__setitem__(
        "decision", "NO-DATA"))
    check_mutation("noninferior_flag", lambda s: s["contrasts"][
        "loo_rmsnorm"].__setitem__("noninferior", False))
    check_mutation("gate_pass_flag", lambda s: s["contrasts"][
        "loo_rmsnorm"].__setitem__("gate_pass", False))
    check_mutation("retained_flag", lambda s: s["contrasts"][
        "loo_both"].__setitem__("retained", False))
    check_mutation("supported_flag", lambda s: s["contrasts"][
        "loo_rmsnorm"].__setitem__("supported_for_simplification", False))
    check_mutation("exploratory_flag", lambda s: s["contrasts"][
        "loo_both"].__setitem__("is_exploratory", False))
    check_mutation("classification", lambda s: s["contrasts"][
        "loo_both"].__setitem__("classification",
                                "primary_retention_candidate"))
    check_mutation("condition_false", lambda s: s["contrasts"][
        "loo_rmsnorm"]["conditions"].__setitem__(
            "mean_delta_lte_margin", False))
    check_mutation("deltas_len", lambda s: s["contrasts"][
        "loo_rmsnorm"].__setitem__("per_seed_deltas_nats", [0.1]))
    check_mutation("verdict", lambda s: s["overall"].__setitem__(
        "verdict", "ALL_RETAINED"))
    check_mutation("overall_integrity", lambda s: s["overall"].__setitem__(
        "integrity_ok", False))
    check_mutation("overall_conditions", lambda s: s["overall"][
        "conditions"].__setitem__("all_12_runs_valid", False))
    check_mutation("noninferior_candidates", lambda s: s["overall"].__setitem__(
        "noninferior_candidates", ["loo_rmsnorm"]))
    check_mutation("exploratory_decision", lambda s: s["overall"].__setitem__(
        "exploratory_decision", "NONINFERIOR"))


# ---------------------------------------------------------------------------
# Bundle builder, manifest and isolated preflight
# ---------------------------------------------------------------------------

def _build_bundle(tmp_path: Path, name: str = "bundle") -> dict:
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    out_dir = tmp_path / name
    tar_path = tmp_path / f"{name}.tar"
    manifest = tmp_path / f"{name}_sha256.txt"
    result = bundle.build_bundle(
        CONFIG_PATH, out_dir, tar_path, None, REPO, None,
        manifest_path=manifest)
    return result


def test_bundle_builder_produces_deterministic_pins_and_manifest(
        tmp_path: Path) -> None:
    cfg = load_cfg()
    r1 = _build_bundle(tmp_path, "b1")
    r2 = _build_bundle(tmp_path, "b2")
    assert r1["harness"] == "modern_retention_confirmation"
    assert r1["name"] == cfg["name"]
    assert r1["seeds"] == SEEDS
    assert r1["round"] == cfg["round"]
    assert r1["base_commit"] == cfg["base_commit"]
    assert r1["tar_bytes"] > 0
    assert r1["tar_bytes"] == r2["tar_bytes"]
    assert r1["tar_sha256"] == r2["tar_sha256"]
    pins = json.loads(Path(r1["pins_path"]).read_text(encoding="utf-8"))
    assert pins["harness"] == "modern_retention_confirmation"
    assert pins["name"] == cfg["name"]
    assert pins["seeds"] == SEEDS
    assert pins["round"] == cfg["round"]
    assert pins["arms"] == ARMS
    assert pins["config_sha256"] == r1["config_sha256"]
    assert pins["config_sha256_lf"] == schema.EXPECTED_CONFIG_LF_SHA256
    assert pins["config_canonical_sha256"] == (
        schema.EXPECTED_CONFIG_CANONICAL_SHA256)
    assert pins["source_manifest_sha256"] == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    assert r1["pins_count"] == 50
    assert len(pins["files"]) == 50
    # No volatile worktree HEAD/dirty state inside the deterministic pins.
    for arm, meta in pins["arm_metadata"].items():
        for key in ("worktree_head", "head_equals_pinned_commit",
                    "worktree_dirty"):
            assert key not in meta, (arm, key)
    bundle_dir = tmp_path / "b1"
    assert pins["config_sha256"] == hashlib.sha256(
        (bundle_dir / "research" /
         "modern_retention_confirmation_config.json").read_bytes()).hexdigest()
    for rel in (
            "research/modern_retention_confirmation_config.json",
            "research/modern_retention_confirmation_runner.py",
            "research/modern_retention_confirmation_schema.py",
            "research/modern_retention_confirmation_aggregate.py",
            "research/modern_retention_confirmation_watch.py",
            "data/chat_en_bpe8k.json",
            "start_modernretention.sh",
            "start.sh",
            "status_modernretention.py",
            "check_env.py",
            "pins.json"):
        assert (bundle_dir / rel).is_file(), rel
    for arm in ARMS:
        for rel in (
                "research/__init__.py", "research/train_dense_lm.py",
                "research/eval_pretrain.py", "research/adapter_runtime.py",
                "src/atomzero/__init__.py", "src/atomzero/transformer.py",
                "src/atomzero/lora.py", "src/atomzero/gated_deltanet.py",
                "src/atomzero/muon.py", "src/atomzero/ttt_memory.py"):
            assert (bundle_dir / "arms" / arm / rel).is_file(), (arm, rel)
    pinned_paths = {pin["path"] for pin in pins["files"]}
    actual_paths = {p.relative_to(bundle_dir).as_posix()
                    for p in bundle_dir.rglob("*") if p.is_file()}
    assert pinned_paths == actual_paths - {"pins.json"}
    assert len(actual_paths) == 51
    for pin in pins["files"]:
        path = bundle_dir / pin["path"]
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
        if pin["path"].startswith("arms/"):
            _, arm, rel = pin["path"].split("/", 2)
            manifest_pin = cfg["source_manifest"]["files"][rel]
            assert pin["source_commit"] == cfg["base_commit"]
            assert pin["source_blob_sha1"] == manifest_pin["blob_sha1"]
            assert pin["source_sha256_lf"] == manifest_pin["sha256_lf"]
            assert schema.lf_normalized_sha256(path.read_bytes()) == (
                manifest_pin["sha256_lf"])
    log = tmp_path / "pins.log"
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" /
        "modern_retention_confirmation_config.json",
        log)
    assert problems == []
    start = (bundle_dir / "start_modernretention.sh").read_text(
        encoding="utf-8")
    assert cfg["runner"]["workspace"] in start
    assert "modern_retention_confirmation_config.json" in start
    assert "modern_retention_confirmation_runner.py" in start
    assert "check_env.py" in start
    wrapper = (bundle_dir / "start.sh").read_text(encoding="utf-8")
    assert "start_modernretention.sh" in wrapper
    # Manifest and independent tar verification.
    manifest_path = Path(r1["sha256_manifest_path"])
    assert manifest_path.is_file()
    mtext = manifest_path.read_text(encoding="utf-8")
    assert f"tar_sha256={r1['tar_sha256']}" in mtext
    assert f"tar_bytes={r1['tar_bytes']}" in mtext
    assert f"pins_count=50" in mtext
    assert bundle.verify_tar_manifest(r1["tar_path"], manifest_path) == []
    # Verifier never calls git: monkeypatching git_out to explode still works.
    orig_git = bundle.git_out
    try:
        bundle.git_out = lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("verify must not call git"))
        assert bundle.verify_tar_manifest(r1["tar_path"], manifest_path) == []
    finally:
        bundle.git_out = orig_git
    # Tampering the manifest or tar is detected fail-closed.
    bad_manifest = tmp_path / "bad_manifest.txt"
    bad_manifest.write_text(
        mtext.replace(r1["tar_sha256"], "0" * 64), encoding="utf-8")
    assert bundle.verify_tar_manifest(r1["tar_path"], bad_manifest)
    bad_tar = tmp_path / "bad.tar"
    data = bytearray(Path(r1["tar_path"]).read_bytes())
    data[-1] ^= 0xFF
    bad_tar.write_bytes(bytes(data))
    assert bundle.verify_tar_manifest(bad_tar, manifest_path)
    with tarfile.open(r1["tar_path"], "r:gz") as tf:
        names = set(tf.getnames())
    assert "research/modern_retention_confirmation_runner.py" in names
    assert "research/modern_retention_confirmation_aggregate.py" in names
    assert "research/modern_retention_confirmation_watch.py" in names
    assert "start.sh" in names
    assert "start_modernretention.sh" in names
    assert "status_modernretention.py" in names
    assert "pins.json" in names


def test_bundle_builder_rejects_tampered_config_and_source_pin(
        tmp_path: Path) -> None:
    cfg = load_cfg()
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["purpose"] += " tampered"
    bad_path = tmp_path / "tampered.json"
    bad_path.write_text(json.dumps(bad_cfg, indent=2) + "\n",
                        encoding="utf-8")
    with pytest.raises(RuntimeError):
        bundle.build_bundle(bad_path, tmp_path / "b1",
                            tmp_path / "b1.tar", None, REPO, None,
                            manifest_path=tmp_path / "b1_sha.txt")
    bad_manifest = copy.deepcopy(cfg)
    bad_manifest["source_manifest"]["files"]["src/atomzero/transformer.py"][
        "blob_sha1"] = "0" * 40
    bad_path2 = tmp_path / "modern_retention_confirmation_config.json"
    bad_path2.write_text(json.dumps(bad_manifest, indent=2) + "\n",
                         encoding="utf-8")
    with pytest.raises(RuntimeError):
        bundle.build_bundle(bad_path2, tmp_path / "b2",
                            tmp_path / "b2.tar", None, REPO, None,
                            manifest_path=tmp_path / "b2_sha.txt")


def test_bundle_isolated_preflight_and_import_closure(tmp_path: Path) -> None:
    cfg = load_cfg()
    result = _build_bundle(tmp_path, "bundle")
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    with tarfile.open(result["tar_path"], "r:gz") as tf:
        tf.extractall(extracted)
    pristine_files = sorted(
        p.relative_to(extracted).as_posix()
        for p in extracted.rglob("*") if p.is_file())
    assert len(pristine_files) == 51
    base_env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME"):
        base_env.pop(key, None)
    base_env["PYTHONIOENCODING"] = "utf-8"
    base_env["PYTHONDONTWRITEBYTECODE"] = "1"

    res = subprocess.run(
        [sys.executable, "check_env.py", "--bundle", str(extracted),
         "--pins", str(extracted / "pins.json"), "--skip-cuda",
         "--skip-torch", "--min-free-gb", "0.01"],
        cwd=str(extracted), env=base_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    env_report = json.loads(res.stdout)
    assert env_report["ok"] is True
    assert env_report["errors"] == []
    assert env_report["torch_skipped"] is True
    assert env_report["pins"]["checked"] == env_report["pins"]["expected"] == 50
    assert env_report["seeds"] == SEEDS
    assert env_report["arms"] == ARMS

    res = subprocess.run(
        [sys.executable,
         str(extracted / "research" /
             "modern_retention_confirmation_runner.py"),
         "--config",
         str(extracted / "research" /
             "modern_retention_confirmation_config.json"),
         "--workspace", str(extracted), "--preflight-only"],
        cwd=str(extracted), env=base_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    preflight = json.loads(res.stdout[res.stdout.index("{"):])
    assert preflight["ok"] is True
    assert preflight["config_valid"] is True
    assert preflight["pins_ok"] is True
    assert preflight["tokenizer_ok"] is True
    assert preflight["problems"] == []
    for arm in ARMS:
        assert preflight["arms"][arm]["files_ok"] is True
        assert preflight["arms"][arm]["compile_ok"] is True
        assert preflight["arms"][arm]["cli_help_ok"] is True
    # --preflight-only is side-effect-free.
    assert not (extracted / "artifacts").exists()
    assert not (extracted / "status.json").exists()
    after_files = sorted(
        p.relative_to(extracted).as_posix()
        for p in extracted.rglob("*") if p.is_file())
    assert after_files == pristine_files

    # Import closure / tiny CPU model construction for all arms with only the
    # extracted arm directory + src on PYTHONPATH (no repo fallback). One
    # subprocess keeps this fast on CPU while clearing atomzero/research
    # modules between arms and verifying every imported module resolves inside
    # that arm's extracted directory.
    code = r"""
import json, sys
from pathlib import Path
root = Path.cwd().resolve()
arms = ["modern_full", "loo_rmsnorm", "loo_value_residual", "loo_both"]
kwargs = {
    "modern_full": dict(modern_block=True),
    "loo_rmsnorm": dict(rope=True, rmsnorm=False, swiglu=True, qk_norm=True,
                        value_residual=True, gated_attn=True),
    "loo_value_residual": dict(rope=True, rmsnorm=True, swiglu=True,
                               qk_norm=True, value_residual=False,
                               gated_attn=True),
    "loo_both": dict(rope=True, rmsnorm=False, swiglu=True, qk_norm=True,
                     value_residual=False, gated_attn=True),
}
base_path = [p for p in sys.path
             if p and "modern_retention_wt" not in p
             and Path(p).resolve() != root]
out = {}
for arm in arms:
    arm_dir = (root / "arms" / arm).resolve()
    for name in list(sys.modules):
        if (name == "atomzero" or name.startswith("atomzero.")
                or name == "research" or name.startswith("research.")):
            del sys.modules[name]
    sys.path[:] = [str(arm_dir), str(arm_dir / "src")] + base_path
    import research.train_dense_lm as tdl
    import research.eval_pretrain as ep
    from atomzero.transformer import TransformerLM
    for name, mod in list(sys.modules.items()):
        if (name == "atomzero" or name.startswith("atomzero.")
                or name == "research" or name.startswith("research.")):
            f = Path(mod.__file__).resolve()
            assert str(f).lower().startswith(str(arm_dir).lower()), (arm, name, f)
    m = TransformerLM(64, 32, 4, 4, 48, max_seq=16, causal_sdpa=True,
                      **kwargs[arm])
    cfg = m.config_dict()
    out[arm] = {
        "params": sum(p.numel() for p in m.parameters()),
        "modern_block": cfg["modern_block"],
        "ff": cfg["ff"],
    }
print(json.dumps(out, sort_keys=True))
"""
    res_arms = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(extracted), env=base_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300)
    assert res_arms.returncode == 0, (
        res_arms.stdout[-2000:] + res_arms.stderr[-2000:])
    arm_results = json.loads(
        res_arms.stdout[res_arms.stdout.index("{"):])
    assert set(arm_results) == set(ARMS)
    for arm in ARMS:
        assert arm_results[arm]["params"] > 0
        assert arm_results[arm]["ff"] == 48
        assert arm_results[arm]["modern_block"] is (arm == COMPARATOR)
    for script in ("modern_retention_confirmation_aggregate.py",
                   "modern_retention_confirmation_watch.py"):
        res = subprocess.run(
            [sys.executable, str(extracted / "research" / script),
             "--help"],
            cwd=str(extracted), env=base_env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120)
        assert res.returncode == 0, (script, res.stderr[-1000:])
    final_files = sorted(
        p.relative_to(extracted).as_posix()
        for p in extracted.rglob("*") if p.is_file())
    assert final_files == pristine_files


# ---------------------------------------------------------------------------
# Pre-registration doc consistency
# ---------------------------------------------------------------------------

def test_prereg_doc_records_current_hashes() -> None:
    assert PREREG_DOC.is_file(), "PREREG doc missing"
    text = PREREG_DOC.read_text(encoding="utf-8")
    tracked = [
        "research/modern_retention_confirmation_schema.py",
        "research/modern_retention_confirmation_runner.py",
        "research/modern_retention_confirmation_aggregate.py",
        "research/modern_retention_confirmation_watch.py",
        "research/build_modern_retention_confirmation_bundle.py",
        "research/modern_retention_confirmation_config.json",
        "tests/test_modern_retention_confirmation.py",
    ]
    for rel in tracked:
        lf_bytes = (REPO / rel).read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(lf_bytes).hexdigest()
        assert digest in text, f"PREREG missing current sha256 for {rel}"
    cfg = load_cfg()
    canonical = json.dumps(cfg, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    assert digest in text, "PREREG missing canonical JSON sha256"
    assert schema.EXPECTED_CONFIG_LF_SHA256 in text
    assert schema.EXPECTED_SOURCE_MANIFEST_SHA256 in text
    assert "modern_retention_bundle.tar" in text
    for seed in SEEDS:
        assert str(seed) in text
    assert "no GPU" in text.lower() or "no gpu" in text.lower()
    assert "no pod" in text.lower() or "no lium pod" in text.lower()
