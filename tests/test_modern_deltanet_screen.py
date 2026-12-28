"""Tests for the pre-registered Modern block + Gated DeltaNet stack single-seed
screen package (frozen config, schema, runner, aggregate, watcher, bundle)."""
from __future__ import annotations

import copy
import gc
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

from research import modern_deltanet_screen_aggregate as agg
from research import modern_deltanet_screen_runner as runner
from research import modern_deltanet_screen_schema as schema
from research import modern_deltanet_screen_watch as watch
from research import build_modern_deltanet_screen_bundle as bundle

REPO = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO / "research" / "modern_deltanet_screen_config.json"
PREREG_DOC = REPO / "docs" / "MODERN_DELTANET_SCREEN_PREREG.md"
SEED = 20270101
ARMS = ["dense", "modern", "deltanet", "modern_deltanet"]
EXPECTED_PARAMS = {
    "dense": 63389184,
    "modern": 63027047,
    "deltanet": 63388840,
    "modern_deltanet": 63390761,
}
DEFAULT_LOSSES = {
    "dense": 3.36,
    "modern": 3.20,
    "deltanet": 3.15,
    "modern_deltanet": 3.14,
}
DEFAULT_WALLS = {
    "dense": 1800.0,
    "modern": 3600.0,
    "deltanet": 4800.0,
    "modern_deltanet": 9000.0,
}
DEFAULT_PEAK = {
    "dense": 6000.0,
    "modern": 8000.0,
    "deltanet": 8500.0,
    "modern_deltanet": 9500.0,
}
FROZEN_OLD_SEEDS = {20261226, 20261227, 20261228, 20261229,
                    20261230, 20261231, 20261232, 20241230, 20241231,
                    20241232}


def load_cfg() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def eval_config_for(cfg: dict, arm: str) -> dict:
    return copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])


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


def set_flag(cmd: list[str], flag: str, value: str) -> list[str]:
    out = list(cmd)
    idx = out.index(flag)
    out[idx + 1] = value
    return out


def write_run(
    artifacts: Path,
    arm: str,
    loss: float,
    *,
    seed: int = SEED,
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
        bpb = 1.10 if arm != "dense" else 1.25
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = DEFAULT_PEAK[arm]
    tok_s = 400031744.0 / wall
    cfg_subset = eval_config_for(cfg, arm)
    run = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg["round"],
        "name": cfg["name"],
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "run_index": ARMS.index(arm) + 1,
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
        "baseline_params": 63389184,
        "eval_loss": loss,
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
    if extra_eval_entries:
        eval_obj.extend(extra_eval_entries)
    if not remove_run:
        if corrupt_run:
            (run_dir / "run.json").write_text("{broken", encoding="utf-8")
        else:
            (run_dir / "run.json").write_text(json.dumps(run),
                                              encoding="utf-8")
    else:
        p = run_dir / "run.json"
        if p.exists():
            p.unlink()
    if not remove_eval:
        if corrupt_eval:
            (run_dir / "eval.json").write_text("not json", encoding="utf-8")
        else:
            (run_dir / "eval.json").write_text(json.dumps(eval_obj),
                                               encoding="utf-8")
    else:
        p = run_dir / "eval.json"
        if p.exists():
            p.unlink()


def write_all_valid(artifacts: Path,
                    losses: dict[str, float] | None = None) -> None:
    losses = dict(DEFAULT_LOSSES if losses is None else losses)
    for arm in ARMS:
        write_run(artifacts, arm, losses[arm])


def valid_eval_entry(cfg: dict, arm: str = "modern_deltanet") -> dict:
    run_id = schema.run_id_for(arm, SEED)
    arm_cfg = cfg["arms"][arm]
    return {
        "checkpoint": f"{cfg['runner']['workspace']}/artifacts/{run_id}/ckpt",
        "params": arm_cfg["expected_params"],
        "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
        "loss": 3.14,
        "ppl": 23.1,
        "bpb": 1.10,
        "tokens": 32768,
        "bytes": 126114,
        "windows": 64,
        "seq": 512,
        "step": 3052,
        "seen": 400031744,
    }


# ---------------------------------------------------------------------------
# Config pre-registration and validation
# ---------------------------------------------------------------------------

def test_config_pre_registration() -> None:
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    assert schema.capacity_match_problems(cfg) == []
    assert cfg["schema_version"] == 1
    assert cfg["harness"] == "modern_deltanet_screen"
    assert cfg["round"] == "modern_deltanet_screen_v1"
    assert cfg["name"] == "modern_deltanet_screen_63m_20261228"
    assert cfg["base_commit"] == (
        "bd1fd001b71ac0be56b8614447ad6c9c1ae4e473")
    assert cfg["seed"] == SEED
    assert cfg["seeds"] == [SEED]
    assert SEED not in FROZEN_OLD_SEEDS
    assert list(cfg["arms"]) == ARMS
    order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
    assert order == [(arm, SEED) for arm in ARMS]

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

    expected_models = {
        "dense": (3072, []),
        "modern": (2048, []),
        "deltanet": (2771, ["src/atomzero/gated_deltanet.py"]),
        "modern_deltanet": (1870, [
            "src/atomzero/gated_deltanet.py",
            "src/atomzero/muon.py",
            "src/atomzero/ttt_memory.py",
        ]),
    }
    expected_cli = {
        "dense": [],
        "modern": ["--modern-block"],
        "deltanet": [
            "--linear-attn-ratio", "0.75",
            "--linear-attn-impl", "chunk",
            "--linear-attn-chunk-size", "64",
        ],
        "modern_deltanet": ["--modern-deltanet"],
    }
    expected_sources = {
        "dense": ("research/looped-transformer-ablation",
                  "723e5af4cdcab28731adfeeba4f5e431ee8291bd"),
        "modern": ("research/modern-block-upgrades",
                   "f6c68778dc62d5f5c85cb633975633116ea7c7f1"),
        "deltanet": ("research/gated-deltanet-hybrid",
                     "069c0ed0db4148f36f3338cd03ffc7eb91388b71"),
        "modern_deltanet": ("research/modern-deltanet-stack",
                            "bd1fd001b71ac0be56b8614447ad6c9c1ae4e473"),
    }
    for arm in ARMS:
        arm_cfg = cfg["arms"][arm]
        ff, extra = expected_models[arm]
        assert arm_cfg["model"] == {
            "dim": 768, "layers": 8, "heads": 12, "ff": ff}
        assert arm_cfg["expected_params"] == EXPECTED_PARAMS[arm]
        assert arm_cfg["param_matched"] is True
        assert arm_cfg["cli_args"] == expected_cli[arm]
        assert arm_cfg["extra_files"] == extra
        assert arm_cfg["source"]["branch"] == expected_sources[arm][0]
        assert arm_cfg["source"]["commit"] == expected_sources[arm][1]
        assert arm_cfg["expected_config_subset"]["ff"] == ff
        assert abs(arm_cfg["param_delta_vs_baseline_pct"]) < 1.0
    assert cfg["arms"]["modern"]["expected_config_subset"]["modern_block"] is True
    assert cfg["arms"]["deltanet"]["expected_config_subset"]["layer_types"] == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full",
    ]
    md_subset = cfg["arms"]["modern_deltanet"]["expected_config_subset"]
    assert md_subset["modern_deltanet"] is True
    assert md_subset["modern_block"] is True
    assert all(md_subset[name] for name in (
        "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
        "gated_attn"))
    assert md_subset["linear_attn_ratio"] == 0.75
    assert md_subset["ttt"] == {"enabled": False}

    decision = cfg["decision"]
    assert decision["all_runs_required"] == 4
    assert decision["baseline_arm"] == "dense"
    assert decision["primary_candidate_arm"] == "modern_deltanet"
    assert decision["reference_arms"] == ["modern", "deltanet"]
    assert decision["primary_threshold_nats"] == pytest.approx(-0.01)
    assert decision["noninferiority_tolerance_nats"] == pytest.approx(0.01)
    assert "<= dense eval loss - 0.01" in decision["pass_rule"]
    assert "non-inferiority" in decision["pass_rule"]
    assert "NO-DATA" in decision["no_data_rule"]
    no_claim = decision["no_claim"].lower()
    assert "single-seed screen" in no_claim
    assert "not a release" in no_claim
    assert "asi" in no_claim
    assert "terminal-bench" in no_claim

    assert cfg["budget"]["pod_gpu"] == "1x RTX 4090"
    assert cfg["budget"]["pod_count"] == 1
    assert cfg["budget"]["sequential_runs"] == 4
    assert cfg["budget"]["ttl_hours"] == 10.0
    assert cfg["budget"]["spend_cap_usd"] == 3.0
    assert cfg["budget"]["estimated_cost_usd"] <= 3.0
    assert cfg["runner"]["workspace"] == "/workspace/moderndeltanet_screen"


def test_fresh_seed_unused_by_existing_configs() -> None:
    assert SEED not in FROZEN_OLD_SEEDS
    for path in (REPO / "research").glob("*.json"):
        if path.resolve() == CONFIG_PATH.resolve():
            continue
        if "config" not in path.name and "screen" not in path.name:
            continue
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(obj, dict):
            continue
        assert obj.get("seed") != SEED, path.name
        assert SEED not in (obj.get("seeds") or []), path.name


def _config_mutations():
    def m(desc, fn):
        return (desc, fn)
    return [
        m("schema version", lambda c: c.__setitem__("schema_version", 2)),
        m("harness", lambda c: c.__setitem__("harness", "other")),
        m("round", lambda c: c.__setitem__("round", "other_round")),
        m("name", lambda c: c.__setitem__("name", "other")),
        m("base commit", lambda c: c.__setitem__("base_commit", "deadbeef")),
        m("purpose empty", lambda c: c.__setitem__("purpose", "")),
        m("seed changed", lambda c: c.__setitem__("seed", 20261226)),
        m("seeds mismatch", lambda c: c.__setitem__("seeds", [20261226])),
        m("seeds duplicate", lambda c: c.__setitem__("seeds", [SEED, SEED])),
        m("arm order", lambda c: c.__setitem__("arms", {
            k: c["arms"][k] for k in reversed(ARMS)})),
        m("extra arm", lambda c: c["arms"].__setitem__(
            "muon", copy.deepcopy(c["arms"]["modern"]))),
        m("arm missing", lambda c: c["arms"].pop("modern")),
        m("run_order swap", lambda c: c["run_order"].__setitem__(
            slice(0, 2), [{"arm": "modern", "seed": SEED},
                          {"arm": "dense", "seed": SEED}])),
        m("run_order missing", lambda c: c["run_order"].pop()),
        m("run_order extra", lambda c: c["run_order"].append(
            {"arm": "modern_deltanet", "seed": SEED})),
        m("dense params", lambda c: c["arms"]["dense"].__setitem__(
            "expected_params", 63000000)),
        m("modern params", lambda c: c["arms"]["modern"].__setitem__(
            "expected_params", 63027048)),
        m("deltanet params", lambda c: c["arms"]["deltanet"].__setitem__(
            "expected_params", 63388841)),
        m("modern_deltanet params", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("expected_params", 63390762)),
        m("modern ff", lambda c: c["arms"]["modern"]["model"].__setitem__(
            "ff", 2049)),
        m("deltanet ff", lambda c: c["arms"]["deltanet"]["model"].__setitem__(
            "ff", 2770)),
        m("modern_deltanet ff", lambda c: c["arms"][
            "modern_deltanet"]["model"].__setitem__("ff", 1869)),
        m("dense cli", lambda c: c["arms"]["dense"].__setitem__(
            "cli_args", ["--modern-block"])),
        m("modern cli", lambda c: c["arms"]["modern"].__setitem__(
            "cli_args", ["--modern-block", "--rope"])),
        m("deltanet cli", lambda c: c["arms"]["deltanet"].__setitem__(
            "cli_args", c["arms"]["deltanet"]["cli_args"][:-2])),
        m("modern_deltanet cli", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("cli_args", ["--modern-block"])),
        m("cli override recipe", lambda c: c["arms"][
            "modern_deltanet"]["cli_args"].append("--ff")),
        m("dense extra files", lambda c: c["arms"]["dense"].__setitem__(
            "extra_files", ["src/atomzero/gated_deltanet.py"])),
        m("deltanet extra files", lambda c: c["arms"]["deltanet"].__setitem__(
            "extra_files", [])),
        m("modern_deltanet extra files", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("extra_files", [])),
        m("modern_deltanet extra files missing muon", lambda c: c["arms"][
            "modern_deltanet"].__setitem__(
                "extra_files", ["src/atomzero/gated_deltanet.py",
                                "src/atomzero/ttt_memory.py"])),
        m("modern_deltanet extra files missing ttt", lambda c: c["arms"][
            "modern_deltanet"].__setitem__(
                "extra_files", ["src/atomzero/gated_deltanet.py",
                                "src/atomzero/muon.py"])),
        m("modern source commit", lambda c: c["arms"]["modern"][
            "source"].__setitem__("commit", "0" * 40)),
        m("deltanet source branch", lambda c: c["arms"]["deltanet"][
            "source"].__setitem__("branch", "main")),
        m("modern_deltanet source worktree", lambda c: c["arms"][
            "modern_deltanet"]["source"].__setitem__(
                "worktree_name", "other_wt")),
        m("expected subset ff", lambda c: c["arms"][
            "modern_deltanet"]["expected_config_subset"].__setitem__(
                "ff", 1871)),
        m("expected subset missing key", lambda c: c["arms"][
            "modern_deltanet"]["expected_config_subset"].pop(
                "causal_sdpa", None)),
        m("expected subset flag", lambda c: c["arms"]["modern"][
            "expected_config_subset"].__setitem__("gated_attn", False)),
        m("documented defaults", lambda c: c["arms"][
            "modern_deltanet"]["documented_defaults"].__setitem__(
                "ff", 1871)),
        m("caveats empty", lambda c: c["arms"]["modern"].__setitem__(
            "caveats", [])),
        m("capacity baseline params", lambda c: c["capacity_match"].__setitem__(
            "baseline_params", 63000000)),
        m("capacity tolerance", lambda c: c["capacity_match"].__setitem__(
            "tolerance_pct", 2.0)),
        m("capacity criterion empty", lambda c: c["capacity_match"].__setitem__(
            "criterion", "")),
        m("recipe steps", lambda c: c["recipe"].__setitem__("steps", 3051)),
        m("recipe tokens", lambda c: c["recipe"].__setitem__(
            "tokens", 400031745)),
        m("recipe lr", lambda c: c["recipe"].__setitem__("lr", 3e-4)),
        m("recipe warmup", lambda c: c["recipe"].__setitem__("warmup", 20)),
        m("recipe causal", lambda c: c["recipe"].__setitem__(
            "causal_sdpa", False)),
        m("recipe checkpointing", lambda c: c["recipe"].__setitem__(
            "gradient_checkpointing", True)),
        m("recipe batch", lambda c: c["recipe"].__setitem__("batch", 16)),
        m("corpus shard bytes", lambda c: c["corpus"].__setitem__(
            "shard_bytes", 999999999)),
        m("corpus shard sha", lambda c: c["corpus"].__setitem__(
            "shard_sha256", "0" * 64)),
        m("corpus shard tokens", lambda c: c["corpus"].__setitem__(
            "shard_tokens", 499999999)),
        m("eval windows", lambda c: c["eval"].__setitem__("windows", 16)),
        m("eval seq", lambda c: c["eval"].__setitem__("seq", 256)),
        m("eval device", lambda c: c["eval"].__setitem__("device", "cpu")),
        m("eval metric", lambda c: c["eval"].__setitem__("metric", "ppl")),
        m("eval tokenizer", lambda c: c["eval"].__setitem__(
            "tokenizer", "other.json")),
        m("primary threshold", lambda c: c["decision"].__setitem__(
            "primary_threshold_nats", -0.005)),
        m("noninferiority tolerance", lambda c: c["decision"].__setitem__(
            "noninferiority_tolerance_nats", 0.02)),
        m("all runs required", lambda c: c["decision"].__setitem__(
            "all_runs_required", 3)),
        m("baseline arm", lambda c: c["decision"].__setitem__(
            "baseline_arm", "modern")),
        m("primary arm", lambda c: c["decision"].__setitem__(
            "primary_candidate_arm", "modern")),
        m("reference arms", lambda c: c["decision"].__setitem__(
            "reference_arms", ["modern"])),
        m("no claim wording", lambda c: c["decision"].__setitem__(
            "no_claim", "we win")),
        m("report metrics empty", lambda c: c["decision"].__setitem__(
            "report_metrics", [])),
        m("decision caveats empty", lambda c: c["decision"].__setitem__(
            "caveats", [])),
        m("fairness empty", lambda c: c["decision"].__setitem__(
            "fairness", "")),
        m("ttl", lambda c: c["budget"].__setitem__("ttl_hours", 6)),
        m("spend cap", lambda c: c["budget"].__setitem__(
            "spend_cap_usd", 5.0)),
        m("gpu", lambda c: c["budget"].__setitem__("pod_gpu", "A100")),
        m("pod count", lambda c: c["budget"].__setitem__("pod_count", 2)),
        m("sequential runs", lambda c: c["budget"].__setitem__(
            "sequential_runs", 3)),
        m("estimated cost above cap", lambda c: c["budget"].__setitem__(
            "estimated_cost_usd", 4.0)),
        m("workspace", lambda c: c["runner"].__setitem__(
            "workspace", "/workspace/other")),
        m("max run attempts", lambda c: c["runner"].__setitem__(
            "max_run_attempts", 3)),
        m("eval attempts", lambda c: c["runner"].__setitem__(
            "eval_attempts", 4)),
        m("preflight flag", lambda c: c["runner"].__setitem__(
            "preflight_check_cli_help", False)),
        m("download chunk", lambda c: c["runner"].__setitem__(
            "download_chunk_bytes", 0)),
        m("resume missing", lambda c: c.__setitem__("resume", {})),
    ]


@pytest.mark.parametrize("desc,idx", [
    (desc, idx) for idx, (desc, _) in enumerate(_config_mutations())],
    ids=[d for d, _ in _config_mutations()])
def test_config_validation_rejects_mutations(desc: str, idx: int) -> None:
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    mutations = _config_mutations()
    assert mutations[idx][0] == desc
    mutations[idx][1](cfg)
    problems = schema.validate_config(cfg)
    assert problems, f"mutation {desc!r} was not rejected"
    assert all(isinstance(p, str) for p in problems)


def test_config_validation_rejects_non_object() -> None:
    assert schema.validate_config(None)
    assert schema.validate_config([])
    assert schema.validate_config({"schema_version": 1})
    assert schema.validate_config({**load_cfg(), "name": "other"})


# ---------------------------------------------------------------------------
# Exact CPU parameter counts and capacity matching
# ---------------------------------------------------------------------------

def test_expected_params_match_cpu_instantiation_and_capacity() -> None:
    src = str(REPO / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from atomzero.transformer import TransformerLM

    cfg = load_cfg()
    flags = {
        "dense": {},
        "modern": dict(modern_block=True),
        "deltanet": dict(linear_attn_ratio=0.75, linear_attn_impl="chunk",
                         linear_attn_chunk_size=64,
                         linear_attn_conv_kernel=4),
        "modern_deltanet": dict(modern_deltanet=True),
    }

    def count(arm: str, ff: int) -> int:
        model = TransformerLM(
            8192, 768, 8, 12, ff, max_seq=512, causal_sdpa=True,
            **flags[arm])
        total = sum(p.numel() for p in model.parameters())
        del model
        gc.collect()
        return total

    for arm in ARMS:
        ff = cfg["arms"][arm]["model"]["ff"]
        params = count(arm, ff)
        assert params == EXPECTED_PARAMS[arm]
        assert params == cfg["arms"][arm]["expected_params"]
        delta = params - 63389184
        delta_pct = 100.0 * delta / 63389184
        assert abs(delta_pct) <= cfg["capacity_match"]["tolerance_pct"]
        assert abs(cfg["arms"][arm]["param_delta_vs_baseline_pct"]
                   - delta_pct) <= 5e-4
        doc_delta = cfg["arms"][arm]["documented_defaults"].get(
            "capacity_delta_params")
        if doc_delta is not None:
            assert delta == doc_delta

    # Nearest integer ff arithmetic for the matched hybrid arms.
    delta_deltanet = count("deltanet", 2771) - 63389184
    slope_deltanet = 8 * (2 * 768 + 1)
    assert delta_deltanet == -344
    assert abs(delta_deltanet) * 2 < slope_deltanet
    delta_md = count("modern_deltanet", 1870) - 63389184
    slope_md = 3 * 768 * 8
    assert delta_md == 1577
    assert slope_md == 18432
    assert abs(delta_md) * 2 < slope_md
    assert abs((delta_md - slope_md)) > abs(delta_md)
    assert abs((delta_md + slope_md)) > abs(delta_md)
    # Modern ff=2048 is the fixed confirmed modern-block arm, not retuned.
    assert EXPECTED_PARAMS["modern"] == 63027047
    assert 100.0 * (63027047 - 63389184) / 63389184 == pytest.approx(
        -0.571291, abs=5e-4)


# ---------------------------------------------------------------------------
# Eval report / parser helpers
# ---------------------------------------------------------------------------

def test_parser_helpers() -> None:
    assert schema.find_metric({"loss": 1.5}) == (1.5, "loss")
    assert schema.find_metric({"metrics": {"val_loss": 2.0}}) == (
        2.0, "val_loss")
    assert schema.find_metric([{"loss": 3.0}]) == (3.0, "loss")
    assert schema.find_metric({"loss": True}) == (None, None)
    assert schema.extract_loss({"eval": {"loss": 4.5}}) == 4.5
    assert schema.finite_number(1.0)
    assert not schema.finite_number(float("nan"))
    assert not schema.finite_number(True)
    assert schema.is_strict_int(3052, 3052)
    assert not schema.is_strict_int(True, 1)
    assert schema.run_id_for("modern_deltanet", SEED) == (
        "modern_deltanet_s20270101")
    cfg = load_cfg()
    assert schema.expected_tokens(cfg) == 400031744
    assert schema.arm_spec_for(cfg, "modern_deltanet")["expected_params"] == (
        63390761)
    assert schema.expected_run_order() == tuple((a, SEED) for a in ARMS)


def test_validate_eval_report_fail_closed() -> None:
    cfg = load_cfg()
    entry = valid_eval_entry(cfg, "modern_deltanet")
    ok_entry, loss, problems = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, [entry])
    assert problems == []
    assert ok_entry is entry
    assert loss == pytest.approx(3.14)
    _e, loss2, problems2 = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, entry)
    assert problems2 == []
    assert loss2 == pytest.approx(3.14)

    bad = dict(entry, params=entry["params"] + 1)
    _e, _l, p = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, [bad])
    assert any("eval params" in x for x in p)
    bad2 = {k: v for k, v in entry.items()
            if k not in ("windows", "params", "seen")}
    _e, _l, p2 = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, [bad2])
    assert any("missing windows" in x for x in p2)
    assert any("missing params" in x for x in p2)
    assert any("missing seen" in x for x in p2)
    bad_cfg = copy.deepcopy(entry["config"])
    bad_cfg["ff"] = 2048
    _e, _l, p3 = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, [dict(entry, config=bad_cfg)])
    assert any("ff" in x for x in p3)
    bad_cfg2 = copy.deepcopy(entry["config"])
    bad_cfg2["ttt"] = {"enabled": True}
    _e, _l, p4 = schema.validate_eval_report(
        cfg, "modern_deltanet", SEED, [dict(entry, config=bad_cfg2)])
    assert p4

    # Baseline with candidate features enabled is rejected.
    base_entry = valid_eval_entry(cfg, "dense")
    base_cfg = copy.deepcopy(base_entry["config"])
    base_cfg["rope"] = True
    _e, _l, p5 = schema.validate_eval_report(
        cfg, "dense", SEED, [dict(base_entry, config=base_cfg)])
    assert p5
    base_cfg2 = copy.deepcopy(base_entry["config"])
    base_cfg2["linear_attn_ratio"] = 0.75
    _e, _l, p6 = schema.validate_eval_report(
        cfg, "dense", SEED, [dict(base_entry, config=base_cfg2)])
    assert p6

    # Modern arm with hybrid or combined flags is rejected; deltanet arm with
    # modern features is rejected.
    modern_entry = valid_eval_entry(cfg, "modern")
    modern_bad = copy.deepcopy(modern_entry["config"])
    modern_bad["linear_attn_ratio"] = 0.75
    _e, _l, p7 = schema.validate_eval_report(
        cfg, "modern", SEED, [dict(modern_entry, config=modern_bad)])
    assert p7
    modern_bad2 = copy.deepcopy(modern_entry["config"])
    modern_bad2["modern_deltanet"] = True
    _e, _l, p8 = schema.validate_eval_report(
        cfg, "modern", SEED, [dict(modern_entry, config=modern_bad2)])
    assert p8
    deltanet_entry = valid_eval_entry(cfg, "deltanet")
    deltanet_bad = copy.deepcopy(deltanet_entry["config"])
    deltanet_bad["modern_block"] = True
    _e, _l, p9 = schema.validate_eval_report(
        cfg, "deltanet", SEED, [dict(deltanet_entry, config=deltanet_bad)])
    assert p9


# ---------------------------------------------------------------------------
# Artifact schema fail-closed cases
# ---------------------------------------------------------------------------

INVALID_CASES = [
    "missing_run_dir", "missing_run", "missing_eval", "corrupt_run",
    "corrupt_eval", "bad_harness", "bad_round", "bad_seed", "bad_arm",
    "bad_run_id", "bad_name", "bad_tokens", "bad_steps", "bad_wall_zero",
    "bad_wall_neg", "bad_tok_s", "bad_tok_s_mismatch", "bad_peak_memory",
    "bad_peak_gpu_neg", "bad_peak_rss_neg", "bad_missing_peak_memory_key",
    "bad_params_run", "bad_params_eval", "bad_params_expected_field",
    "bad_param_delta", "bad_windows", "bad_seq", "bad_seen", "bad_step",
    "bad_eval_loss_nan", "bad_eval_loss_nonpositive", "bad_eval_list_len",
    "bad_ppl", "bad_bpb", "bad_config_ff", "bad_config_arm_specific",
    "bad_config_deltanet_modern", "bad_corpus_sha", "bad_corpus_bytes",
    "bad_corpus_tokens", "bad_corpus_path_missing", "bad_train_cmd_ff",
    "bad_train_cmd_seed", "bad_train_cmd_steps", "bad_train_cmd_lr",
    "bad_train_cmd_extra_flag", "bad_train_cmd_missing_cli",
    "bad_train_cmd_wrong_cli_value", "bad_train_cmd_duplicate_flag",
    "bad_eval_cmd_windows", "bad_eval_cmd_device",
    "bad_eval_cmd_checkpoint_other_run", "bad_eval_cmd_extra_flag",
    "bad_source_commit", "bad_source_branch", "bad_eval_loss_mismatch",
    "bad_model_field", "bad_cli_args_field", "bad_expected_subset_field",
    "bad_arch_config_run", "bad_config_matches_flag",
    "dense_candidate_flag_in_cmd", "dense_bad_eval_config",
    "dense_bad_eval_cmd_runid",
]


@pytest.mark.parametrize("case", INVALID_CASES)
def test_invalid_or_missing_data_fail_closed(case: str,
                                             tmp_path: Path) -> None:
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    arm = "dense" if case.startswith("dense_") else "modern_deltanet"
    rid = schema.run_id_for(arm, SEED)
    loss = DEFAULT_LOSSES[arm]
    cli = list(cfg["arms"]["modern_deltanet"]["cli_args"])

    if case == "missing_run_dir":
        shutil.rmtree(artifacts / rid)
    elif case == "missing_run":
        write_run(artifacts, arm, loss, remove_run=True)
    elif case == "missing_eval":
        write_run(artifacts, arm, loss, remove_eval=True)
    elif case == "corrupt_run":
        write_run(artifacts, arm, loss, corrupt_run=True)
    elif case == "corrupt_eval":
        write_run(artifacts, arm, loss, corrupt_eval=True)
    elif case == "bad_harness":
        write_run(artifacts, arm, loss,
                  run_overrides={"harness": "other"})
    elif case == "bad_round":
        write_run(artifacts, arm, loss,
                  run_overrides={"round": "wrong_round"})
    elif case == "bad_seed":
        write_run(artifacts, arm, loss,
                  run_overrides={"seed": 20261226})
    elif case == "bad_arm":
        write_run(artifacts, arm, loss,
                  run_overrides={"arm": "modern"})
    elif case == "bad_run_id":
        write_run(artifacts, arm, loss,
                  run_overrides={"run_id": "wrong_s20270101"})
    elif case == "bad_name":
        write_run(artifacts, arm, loss,
                  run_overrides={"name": "other"})
    elif case == "bad_tokens":
        write_run(artifacts, arm, loss,
                  run_overrides={"tokens": 12345})
    elif case == "bad_steps":
        write_run(artifacts, arm, loss,
                  run_overrides={"steps": 3051})
    elif case == "bad_wall_zero":
        write_run(artifacts, arm, loss,
                  run_overrides={"train_wall_seconds": 0.0,
                                 "tok_s": 1.0})
    elif case == "bad_wall_neg":
        write_run(artifacts, arm, loss,
                  run_overrides={"train_wall_seconds": -1.0})
    elif case == "bad_tok_s":
        write_run(artifacts, arm, loss,
                  run_overrides={"tok_s": 0.0})
    elif case == "bad_tok_s_mismatch":
        write_run(artifacts, arm, loss,
                  run_overrides={"tok_s": 1.0})
    elif case == "bad_peak_memory":
        write_run(artifacts, arm, loss,
                  run_overrides={"peak_memory_mib": 0.0})
    elif case == "bad_peak_gpu_neg":
        write_run(artifacts, arm, loss,
                  run_overrides={"peak_gpu_memory_mib": -1.0})
    elif case == "bad_peak_rss_neg":
        write_run(artifacts, arm, loss,
                  run_overrides={"peak_rss_mb": -1.0})
    elif case == "bad_missing_peak_memory_key":
        write_run(artifacts, arm, loss)
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj.pop("peak_memory_mib")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_params_run":
        write_run(artifacts, arm, loss,
                  run_overrides={"params": EXPECTED_PARAMS[arm] + 1})
    elif case == "bad_params_eval":
        write_run(artifacts, arm, loss,
                  params=EXPECTED_PARAMS[arm] + 1)
    elif case == "bad_params_expected_field":
        write_run(artifacts, arm, loss,
                  run_overrides={"params_expected":
                                 EXPECTED_PARAMS[arm] + 1})
    elif case == "bad_param_delta":
        write_run(artifacts, arm, loss,
                  run_overrides={"param_delta_vs_baseline_pct": 0.25})
    elif case == "bad_windows":
        write_run(artifacts, arm, loss,
                  eval_overrides={"windows": 16})
    elif case == "bad_seq":
        write_run(artifacts, arm, loss,
                  eval_overrides={"seq": 256})
    elif case == "bad_seen":
        write_run(artifacts, arm, loss,
                  eval_overrides={"seen": 123})
    elif case == "bad_step":
        write_run(artifacts, arm, loss,
                  eval_overrides={"step": 3051})
    elif case == "bad_eval_loss_nan":
        write_run(artifacts, arm, loss,
                  eval_overrides={"loss": float("nan")},
                  run_overrides={"eval_loss": float("nan")})
    elif case == "bad_eval_loss_nonpositive":
        write_run(artifacts, arm, loss,
                  eval_overrides={"loss": 0.0},
                  run_overrides={"eval_loss": 0.0})
    elif case == "bad_eval_list_len":
        write_run(artifacts, arm, loss,
                  extra_eval_entries=[{"loss": 1.0}])
    elif case == "bad_ppl":
        write_run(artifacts, arm, loss,
                  eval_overrides={"ppl": -1.0})
    elif case == "bad_bpb":
        write_run(artifacts, arm, loss,
                  eval_overrides={"bpb": -0.1})
    elif case == "bad_config_ff":
        ec = eval_config_for(cfg, arm)
        ec["ff"] = 2048 if arm == "dense" else 1871
        write_run(artifacts, arm, loss, eval_config=ec)
    elif case == "bad_config_arm_specific":
        ec = eval_config_for(cfg, arm)
        ec["layer_types"] = ["full"] * 8
        write_run(artifacts, arm, loss, eval_config=ec)
    elif case == "bad_config_deltanet_modern":
        ec = eval_config_for(cfg, "deltanet")
        ec["modern_block"] = True
        write_run(artifacts, "deltanet", DEFAULT_LOSSES["deltanet"],
                  eval_config=ec)
    elif case == "bad_corpus_sha":
        write_run(artifacts, arm, loss, run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000, "sha256": "0" * 64,
            "tokens": 500000000}})
    elif case == "bad_corpus_bytes":
        write_run(artifacts, arm, loss, run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 999999999,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000}})
    elif case == "bad_corpus_tokens":
        write_run(artifacts, arm, loss, run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 499999999}})
    elif case == "bad_corpus_path_missing":
        write_run(artifacts, arm, loss, run_overrides={"corpus": {
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000}})
    elif case == "bad_train_cmd_ff":
        cmd = train_cmd_for(cfg, arm, SEED)
        new_ff = "2048" if arm == "dense" else "3072"
        write_run(artifacts, arm, loss,
                  run_overrides={"cmd": set_flag(cmd, "--ff", new_ff)})
    elif case == "bad_train_cmd_seed":
        cmd = train_cmd_for(cfg, arm, SEED)
        write_run(artifacts, arm, loss,
                  run_overrides={"cmd": set_flag(cmd, "--seed", "20261226")})
    elif case == "bad_train_cmd_steps":
        cmd = train_cmd_for(cfg, arm, SEED)
        write_run(artifacts, arm, loss,
                  run_overrides={"cmd": set_flag(cmd, "--steps", "3051")})
    elif case == "bad_train_cmd_lr":
        cmd = train_cmd_for(cfg, arm, SEED)
        write_run(artifacts, arm, loss,
                  run_overrides={"cmd": set_flag(cmd, "--lr", "0.0003")})
    elif case == "bad_train_cmd_extra_flag":
        cmd = train_cmd_for(cfg, arm, SEED) + ["--max-tokens", "100"]
        write_run(artifacts, arm, loss, run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_missing_cli":
        cmd = train_cmd_for(cfg, arm, SEED)[:-len(cli)]
        write_run(artifacts, "modern_deltanet", loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_wrong_cli_value":
        cmd = train_cmd_for(cfg, "deltanet", SEED)
        cmd = set_flag(cmd, "--linear-attn-chunk-size", "32")
        write_run(artifacts, "deltanet", DEFAULT_LOSSES["deltanet"],
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_duplicate_flag":
        cmd = train_cmd_for(cfg, "modern_deltanet", SEED) + cli[:1]
        write_run(artifacts, "modern_deltanet", loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_eval_cmd_windows":
        cmd = eval_cmd_for(cfg, arm, SEED)
        write_run(artifacts, arm, loss,
                  run_overrides={"eval_cmd": set_flag(cmd, "--windows", "16")})
    elif case == "bad_eval_cmd_device":
        cmd = eval_cmd_for(cfg, arm, SEED)
        write_run(artifacts, arm, loss,
                  run_overrides={"eval_cmd": set_flag(cmd, "--device", "cpu")})
    elif case == "bad_eval_cmd_checkpoint_other_run":
        cmd = eval_cmd_for(cfg, "modern_deltanet", SEED)
        other = schema.run_id_for("dense", SEED)
        ws = cfg["runner"]["workspace"]
        write_run(artifacts, "modern_deltanet", loss,
                  run_overrides={"eval_cmd": set_flag(
                      cmd, "--checkpoint", f"{ws}/artifacts/{other}/ckpt")})
    elif case == "bad_eval_cmd_extra_flag":
        cmd = eval_cmd_for(cfg, arm, SEED) + ["--foo", "bar"]
        write_run(artifacts, arm, loss, run_overrides={"eval_cmd": cmd})
    elif case == "bad_source_commit":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["commit"] = "0" * 40
        write_run(artifacts, arm, loss,
                  run_overrides={"source": src_dict})
    elif case == "bad_source_branch":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["branch"] = "main"
        write_run(artifacts, arm, loss,
                  run_overrides={"source": src_dict})
    elif case == "bad_eval_loss_mismatch":
        write_run(artifacts, arm, loss,
                  run_overrides={"eval_loss": loss + 0.001})
    elif case == "bad_model_field":
        model = copy.deepcopy(cfg["arms"][arm]["model"])
        model["ff"] = 2048 if arm == "dense" else 1871
        write_run(artifacts, arm, loss,
                  run_overrides={"model": model})
    elif case == "bad_cli_args_field":
        write_run(artifacts, arm, loss,
                  run_overrides={"cli_args": cli if arm == "dense" else []})
    elif case == "bad_expected_subset_field":
        subset = copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])
        subset["ff"] = 2048 if arm == "dense" else 1871
        write_run(artifacts, arm, loss,
                  run_overrides={"expected_config_subset": subset})
    elif case == "bad_arch_config_run":
        arch = eval_config_for(cfg, arm)
        arch["ff"] = 2048 if arm == "dense" else 1871
        write_run(artifacts, arm, loss,
                  run_overrides={"architecture_config": arch})
    elif case == "bad_config_matches_flag":
        write_run(artifacts, arm, loss,
                  run_overrides={"config_matches_expected": False})
    elif case == "dense_candidate_flag_in_cmd":
        cmd = train_cmd_for(cfg, "dense", SEED) + cli
        write_run(artifacts, "dense", loss,
                  run_overrides={"cmd": cmd})
    elif case == "dense_bad_eval_config":
        ec = eval_config_for(cfg, "dense")
        ec["rope"] = True
        write_run(artifacts, "dense", loss, eval_config=ec)
    elif case == "dense_bad_eval_cmd_runid":
        cmd = eval_cmd_for(cfg, "dense", SEED)
        other = schema.run_id_for("modern_deltanet", SEED)
        ws = cfg["runner"]["workspace"]
        write_run(artifacts, "dense", loss,
                  run_overrides={"eval_cmd": set_flag(
                      cmd, "--checkpoint", f"{ws}/artifacts/{other}/ckpt")})
    else:
        raise AssertionError(case)

    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems, f"case {case} should record problems"
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["conditions"]["all_4_runs_valid"] is False
    assert summary["aggregate"]["gate_pass"] is False
    assert summary["overall"]["no_data_runs"]
    assert summary["aggregate"]["n_runs_valid"] < 4


# ---------------------------------------------------------------------------
# Aggregate gate semantics
# ---------------------------------------------------------------------------

def test_aggregate_pass(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["harness"] == "modern_deltanet_screen"
    assert summary["seed"] == SEED
    assert summary["primary_candidate_arm"] == "modern_deltanet"
    assert summary["baseline_arm"] == "dense"
    assert summary["config_validation"]["ok"] is True
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["overall"]["gate_pass"] is True
    assert summary["overall"]["primary_gate_pass"] is True
    assert summary["overall"]["additivity_noninferior"] is True
    cond = summary["overall"]["conditions"]
    assert cond == {
        "config_valid": True,
        "all_4_runs_valid": True,
        "primary_modern_deltanet_vs_dense_lte_minus_0_01": True,
        "modern_deltanet_noninferior_to_best_single_arm": True,
    }
    assert summary["overall"]["no_data_runs"] == []
    assert len(summary["runs"]) == 4
    assert all(r["valid"] and r["status"] == "VALID"
               for r in summary["runs"].values())
    assert summary["aggregate"]["n_runs_valid"] == 4
    assert summary["aggregate"]["primary_delta_nats"] == pytest.approx(
        3.14 - 3.36)
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(
        3.14 - 3.36)
    assert summary["aggregate"]["primary_gate_pass"] is True
    assert summary["aggregate"]["additivity_noninferior"] is True
    add = summary["aggregate"]["additivity"]
    assert add["best_single_arm"] == "deltanet"
    assert add["primary_vs_modern_nats"] == pytest.approx(3.14 - 3.20)
    assert add["primary_vs_deltanet_nats"] == pytest.approx(3.14 - 3.15)
    assert add["primary_vs_best_single_arm_nats"] == pytest.approx(
        3.14 - 3.15)
    assert add["within_noninferiority_vs_best_single_arm"] is True
    assert add["diagnostic_status"] == "NON_INFERIOR"

    per_arm = summary["aggregate"]["per_arm"]
    for arm in ARMS:
        assert per_arm[arm]["params"] == EXPECTED_PARAMS[arm]
        assert per_arm[arm]["tok_s"] == pytest.approx(
            400031744.0 / DEFAULT_WALLS[arm])
        assert per_arm[arm]["peak_memory_mib"] == DEFAULT_PEAK[arm]
        assert per_arm[arm]["train_wall_seconds"] == DEFAULT_WALLS[arm]
    cap = summary["aggregate"]["capacity_match"]
    assert cap["all_runs_actual_params_match_expected"] is True
    assert cap["arms"]["modern_deltanet"]["delta_params_vs_baseline"] == 1577
    assert cap["arms"]["modern"]["delta_params_vs_baseline"] == -362137
    assert "not a release" in summary["no_claim"].lower()
    assert "single-seed" in summary["no_claim"].lower()
    assert summary["caveats"]


def test_gate_fails_primary_only(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = dict(DEFAULT_LOSSES)
    # Primary only -0.005 vs dense (fails <= -0.01) but non-inferior to refs.
    losses["modern"] = 3.50
    losses["deltanet"] = 3.45
    losses["modern_deltanet"] = 3.355
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["primary_gate_pass"] is False
    assert summary["aggregate"]["additivity_noninferior"] is True
    cond = summary["overall"]["conditions"]
    assert cond["all_4_runs_valid"] is True
    assert cond["primary_modern_deltanet_vs_dense_lte_minus_0_01"] is False
    assert cond["modern_deltanet_noninferior_to_best_single_arm"] is True
    assert summary["aggregate"]["primary_delta_nats"] == pytest.approx(
        -0.005)


def test_gate_fails_additivity_only(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = dict(DEFAULT_LOSSES)
    losses["modern"] = 3.20
    losses["deltanet"] = 3.10
    losses["modern_deltanet"] = 3.12  # beats dense but > 3.10 + 0.01
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["primary_gate_pass"] is True
    assert summary["aggregate"]["additivity_noninferior"] is False
    cond = summary["overall"]["conditions"]
    assert cond["primary_modern_deltanet_vs_dense_lte_minus_0_01"] is True
    assert cond["modern_deltanet_noninferior_to_best_single_arm"] is False
    add = summary["aggregate"]["additivity"]
    assert add["best_single_arm"] == "deltanet"
    assert add["diagnostic_status"] == "WORSE_THAN_BEST_SINGLE_ARM"


def test_gate_boundaries_exact(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = {
        "dense": 3.36,
        "modern": 3.40,
        "deltanet": 3.39,
        "modern_deltanet": 3.35,  # exactly dense - 0.01
    }
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["aggregate"]["primary_delta_nats"] == pytest.approx(
        -0.01, abs=1e-12)
    assert summary["aggregate"]["additivity"]["within_noninferiority_vs_best_single_arm"] is True

    # Additivity exact boundary: candidate == best single arm + 0.01 passes.
    artifacts2 = tmp_path / "artifacts2"
    losses2 = {
        "dense": 3.36,
        "modern": 3.30,
        "deltanet": 3.20,
        "modern_deltanet": 3.21,
    }
    write_all_valid(artifacts2, losses2)
    summary2, problems2 = agg.aggregate(
        artifacts2, config_path=CONFIG_PATH)
    assert problems2 == []
    assert summary2["aggregate"]["additivity"]["within_noninferiority_vs_best_single_arm"] is True
    assert summary2["overall"]["verdict"] == "PASS"
    # Just past additivity tolerance -> FAIL.
    artifacts3 = tmp_path / "artifacts3"
    losses3 = dict(losses2, modern_deltanet=3.210001)
    write_all_valid(artifacts3, losses3)
    summary3, problems3 = agg.aggregate(
        artifacts3, config_path=CONFIG_PATH)
    assert problems3 == []
    assert summary3["overall"]["verdict"] == "FAIL"


def test_all_missing_runs_fail_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert len(problems) >= 8
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["integrity_ok"] is False
    assert summary["aggregate"]["primary_delta_nats"] is None
    assert summary["aggregate"]["n_runs_valid"] == 0


def test_invalid_config_fails_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    bad_cfg = load_cfg()
    bad_cfg["decision"]["primary_threshold_nats"] = -0.005
    cfg_path = tmp_path / "bad_config.json"
    cfg_path.write_text(json.dumps(bad_cfg), encoding="utf-8")
    summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
    assert problems
    assert summary["config_validation"]["ok"] is False
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["gate_pass"] is False
    summary2, problems2 = agg.aggregate(
        artifacts, config_path=tmp_path / "nope.json")
    assert problems2
    assert summary2["overall"]["verdict"] == "NO-DATA"
    assert summary2["overall"]["gate_pass"] is False


def test_unequal_corpus_sha_fails_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    write_run(artifacts, "modern", DEFAULT_LOSSES["modern"],
              run_overrides={"corpus": {
                  "path": "/workspace/data/corpus_v6_shard_1gb.bin",
                  "bytes": 1000000000, "sha256": "a" * 64,
                  "tokens": 500000000}})
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False


def test_strong_primary_but_partial_data_is_no_data(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, {
        "dense": 3.36, "modern": 3.20, "deltanet": 3.15,
        "modern_deltanet": 3.00})
    shutil.rmtree(artifacts / schema.run_id_for("modern", SEED))
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False


# ---------------------------------------------------------------------------
# CLI, runner commands, runner smoke, watcher and bundle builder
# ---------------------------------------------------------------------------

def test_aggregate_cli_and_decision_reproduction(tmp_path: Path) -> None:
    script = REPO / "research" / "modern_deltanet_screen_aggregate.py"
    for idx, (losses, expected) in enumerate([
        (DEFAULT_LOSSES, "PASS"),
        (dict(DEFAULT_LOSSES, modern_deltanet=3.12, deltanet=3.10), "FAIL"),
    ]):
        artifacts = tmp_path / f"artifacts_{idx}"
        write_all_valid(artifacts, losses)
        out = tmp_path / f"summary_{idx}.json"
        res = subprocess.run(
            [sys.executable, str(script), "--artifacts", str(artifacts),
             "--out", str(out), "--config", str(CONFIG_PATH)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )
        assert res.returncode == 0, res.stderr
        parsed = json.loads(out.read_text(encoding="utf-8"))
        assert parsed["overall"]["verdict"] == expected
        assert parsed["integrity_ok"] is True
        cli_out = json.loads(res.stdout)
        assert cli_out["overall"]["verdict"] == expected
        assert cli_out["primary_candidate_arm"] == "modern_deltanet"
        s1, p1 = agg.aggregate(artifacts, config_path=CONFIG_PATH)
        s2, p2 = agg.aggregate(artifacts, config_path=CONFIG_PATH)
        assert p1 == p2 == []
        a1 = dict(s1)
        a2 = dict(s2)
        p1_parsed = dict(parsed)
        gen = a1.pop("generated_utc")
        assert isinstance(gen, str) and gen
        a2.pop("generated_utc")
        p1_parsed.pop("generated_utc")
        assert a1 == a2 == p1_parsed

    missing = tmp_path / "artifacts_missing"
    missing.mkdir()
    out_missing = tmp_path / "summary_missing.json"
    res_missing = subprocess.run(
        [sys.executable, str(script), "--artifacts", str(missing),
         "--out", str(out_missing), "--config", str(CONFIG_PATH)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert res_missing.returncode == 1
    assert json.loads(out_missing.read_text(encoding="utf-8"))[
        "overall"]["verdict"] == "NO-DATA"


def test_runner_commands_match_frozen_recipe(tmp_path: Path) -> None:
    cfg = load_cfg()
    ws = Path(cfg["runner"]["workspace"])
    corpus = ws / "data" / "corpus_v6_shard_1gb.bin"
    tok = ws / "data" / "chat_en_bpe8k.json"
    for arm in ARMS:
        arm_dir = ws / "arms" / arm
        ckpt = ws / "artifacts" / f"{arm}_s{SEED}" / "ckpt"
        cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt, corpus, SEED)
        problems: list[str] = []
        schema._validate_train_cmd(cmd, cfg, arm, SEED, problems)
        assert problems == []
        assert cmd[cmd.index("--ff") + 1] == str(cfg["arms"][arm]["model"]["ff"])
        assert cmd[cmd.index("--seed") + 1] == str(SEED)
        assert "--causal-sdpa" in cmd
        assert "--no-checkpoint" in cmd
        assert "--resume" not in cmd
        if arm == "dense":
            assert cmd[-1] == "--no-checkpoint"
        else:
            assert cmd[-len(cfg["arms"][arm]["cli_args"]):] == \
                cfg["arms"][arm]["cli_args"]
        ev_cmd = runner.build_eval_cmd(
            cfg, arm_dir, ckpt, corpus, tok,
            ws / "artifacts" / f"{arm}_s{SEED}" / "eval.json.tmp")
        p2: list[str] = []
        schema._validate_eval_cmd(ev_cmd, cfg, arm, SEED, p2)
        assert p2 == []
        assert ev_cmd[ev_cmd.index("--seq") + 1] == "512"
        assert ev_cmd[ev_cmd.index("--windows") + 1] == "64"
        assert ev_cmd[ev_cmd.index("--device") + 1] == "cuda"

    base_cmd = runner.build_train_cmd(
        cfg, "dense", ws / "arms" / "dense",
        ws / "artifacts" / f"dense_s{SEED}" / "ckpt", corpus, SEED)
    p3: list[str] = []
    schema._validate_train_cmd(
        base_cmd + list(cfg["arms"]["modern"]["cli_args"]),
        cfg, "dense", SEED, p3)
    assert any("unexpected flag" in x or "candidate flag" in x for x in p3)
    md_cmd = runner.build_train_cmd(
        cfg, "modern_deltanet", ws / "arms" / "modern_deltanet",
        ws / "artifacts" / f"modern_deltanet_s{SEED}" / "ckpt", corpus, SEED)
    p4: list[str] = []
    schema._validate_train_cmd(
        md_cmd[:-len(cfg["arms"]["modern_deltanet"]["cli_args"])],
        cfg, "modern_deltanet", SEED, p4)
    assert any("missing configured cli_args" in x for x in p4)


def test_runner_run_logged_records_peak_memory_keys(tmp_path: Path) -> None:
    import os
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
                "state": model.state_dict()}, path)
    log = tmp_path / "ckpt.log"
    meta = runner._checkpoint_meta(path, log)
    unique_params = sum(p.numel() for p in model.parameters())
    raw_state_sum = sum(v.numel() for v in model.state_dict().values())
    assert raw_state_sum > unique_params  # tied tok/head double-counted raw
    assert meta == (3052, 400031744, unique_params)


def test_runner_smoke_cpu_monkeypatched(tmp_path: Path, monkeypatch) -> None:
    import torch

    cfg = load_cfg()
    cfg_path = tmp_path / "modern_deltanet_screen_config.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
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

    commands: list[list[str]] = []

    def fake_run_logged(cmd, env, cwd, console_log, on_row=None,
                        append=True, sample_interval=2.0):
        commands.append([str(x) for x in cmd])
        if any(str(x).endswith("train_dense_lm.py") for x in cmd):
            out = Path(cmd[cmd.index("--out") + 1])
            rid = out.parent.name
            arm = rid.rsplit("_s", 1)[0]
            out.mkdir(parents=True, exist_ok=True)
            torch.save({"step": 3052, "seen": 400031744,
                        "state": {"w": torch.zeros(1)}},
                       out / "model.pt")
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
            arm = rid.rsplit("_s", 1)[0]
            arm_cfg = cfg["arms"][arm]
            entry = {
                "checkpoint": cmd[cmd.index("--checkpoint") + 1],
                "params": arm_cfg["expected_params"],
                "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
                "loss": DEFAULT_LOSSES[arm],
                "ppl": math.exp(min(DEFAULT_LOSSES[arm], 20.0)),
                "bpb": 1.10,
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

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "check_cli_flags_supported",
                        lambda *a, **k: [])
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-28T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)

    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 0
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert len(status["completed_runs"]) == 4
    assert not status["failed"]
    assert len(commands) == 8
    artifacts = wt / "artifacts"
    for arm in ARMS:
        rid = schema.run_id_for(arm, SEED)
        rec = schema.validate_run_artifacts(cfg, arm, SEED, artifacts / rid)
        assert rec["problems"] == [], (arm, rec["problems"])
        assert rec["valid"] is True
        run = json.loads(
            (artifacts / rid / "run.json").read_text(encoding="utf-8"))
        assert run["peak_memory_mib"] == DEFAULT_PEAK[arm]
        assert run["tok_s"] == pytest.approx(
            400031744.0 / DEFAULT_WALLS[arm])
    summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
    assert problems == []
    assert summary["overall"]["verdict"] == "PASS"


def test_runner_skip_valid_artifacts_on_second_run(tmp_path: Path,
                                                   monkeypatch) -> None:
    cfg = load_cfg()
    cfg_path = tmp_path / "modern_deltanet_screen_config.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    wt = tmp_path / "workspace"
    artifacts = wt / "artifacts"
    write_all_valid(artifacts)
    (wt / "data").mkdir(parents=True)
    (wt / "data" / "chat_en_bpe8k.json").write_text("{}", encoding="utf-8")
    for arm in ARMS:
        arm_dir = wt / "arms" / arm
        for rel in runner.arm_needed_files(cfg["arms"][arm]):
            p = arm_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# stub\n", encoding="utf-8")
    called = []

    def fake_run_logged(*a, **k):
        called.append(1)
        return 1, [], {}

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "check_cli_flags_supported",
                        lambda *a, **k: [])
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-28T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 0
    assert called == []
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert len(status["completed_runs"]) == 4
    assert not status["failed"]


def test_watcher_defaults_args_and_tar_command(tmp_path: Path,
                                               monkeypatch) -> None:
    args = watch.parse_args([])
    assert Path(args.pod_info).name == "lium_moderndeltanet_screen.json"
    assert args.out_dir == ""
    assert args.remote_root == "/workspace/moderndeltanet_screen"
    assert args.remote_tar == (
        "/workspace/moderndeltanet_screen_results.tar.gz")
    assert args.poll_seconds == 60.0
    assert args.timeout_hours == 10.0
    assert Path(args.config).name == "modern_deltanet_screen_config.json"
    assert Path(args.aggregate_script).name == (
        "modern_deltanet_screen_aggregate.py")
    assert args.destroy_on_failed is False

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

    monkeypatch.setenv("MODERNDELTANET_SCREEN_POLL_SECONDS", "7")
    monkeypatch.setenv("MODERNDELTANET_SCREEN_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("MODERNDELTANET_SCREEN_REMOTE_ROOT",
                       "/workspace/envroot")
    env_args = watch.parse_args([])
    assert env_args.poll_seconds == 7.0
    assert env_args.timeout_hours == 3.5
    assert env_args.remote_root == "/workspace/envroot"

    cmd = watch.build_remote_tar_command(
        args.remote_root, args.remote_tar)
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
    assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < \
        cmd.index("-C")
    assert "artifacts status.json runner.out driver.pid" in cmd
    assert "research/modern_deltanet_screen_config.json" in cmd
    assert "research/modern_deltanet_screen_runner.py" in cmd
    assert "research/modern_deltanet_screen_schema.py" in cmd
    assert "research/arch2_confirmation_schema.py" in cmd
    assert "pins.json" in cmd


def _fake_watcher_run_factory(tmp_path: Path, scenario: str):
    """Build a fake subprocess runner for watcher unit tests."""
    calls: list[list[str]] = []
    state = {"pod_remove_calls": 0, "aggregate_calls": 0}

    def completed(cmd, rc=0, out="", err=""):
        return subprocess.CompletedProcess(cmd, rc, out, err)

    def fake_run(cmd, timeout=120):
        cmd = [str(x) for x in cmd]
        calls.append(cmd)
        if cmd[0] == "ssh":
            remote = cmd[-1]
            if "cat " in remote and "status.json" in remote:
                if scenario in ("runner_failed",):
                    status = {"state": "failed", "error": "boom",
                              "completed_runs": []}
                elif scenario in ("watch_timeout",):
                    status = {"state": "training", "step": 1}
                else:
                    status = {"state": "done", "step": 3052,
                              "tokens": 400031744}
                return completed(cmd, 0, json.dumps(status))
            if "tar -czf" in remote:
                if scenario == "tar_timeout":
                    raise subprocess.TimeoutExpired(cmd, timeout)
                return completed(cmd, 0, "")
            return completed(cmd, 1, "", "unexpected ssh")
        if cmd[0] == "scp":
            if scenario == "scp_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            local = Path(cmd[-1])
            with tarfile.open(local, "w:gz") as tf:
                info = tarfile.TarInfo("status.json")
                data = b"{}"
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            return completed(cmd, 0, "")
        if cmd[0] == "lium":
            if len(cmd) >= 2 and cmd[1] == "ps":
                return completed(cmd, 0, "no pods")
            if len(cmd) >= 2 and cmd[1] == "rm":
                state["pod_remove_calls"] += 1
                return completed(cmd, 0, "removed")
            return completed(cmd, 0, "")
        if any(str(x).endswith("modern_deltanet_screen_aggregate.py")
               for x in cmd):
            state["aggregate_calls"] += 1
            out_path = Path(cmd[cmd.index("--out") + 1])
            cfg_path = Path(cmd[cmd.index("--config") + 1])
            cfg_sha = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
            summary = {
                "schema_version": 1,
                "harness": "modern_deltanet_screen",
                "name": "modern_deltanet_screen_63m_20261228",
                "seed": SEED,
                "primary_candidate_arm": "modern_deltanet",
                "baseline_arm": "dense",
                "config_sha256": cfg_sha,
                "config_validation": {"ok": True, "problems": []},
                "integrity_ok": True,
                "problems": [],
                "overall": {"verdict": "PASS", "gate_pass": True},
                "aggregate": {"primary_delta_nats": -0.02,
                              "gate_pass": True},
            }
            if scenario == "aggregate_timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if scenario == "aggregate_error":
                raise RuntimeError("aggregate boom")
            if scenario == "aggregate_rc1":
                summary["integrity_ok"] = False
                summary["problems"] = ["missing run"]
                summary["config_validation"] = {
                    "ok": True, "problems": []}
                summary["overall"] = {"verdict": "NO-DATA",
                                      "gate_pass": False}
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 1, json.dumps(summary), "no-data")
            if scenario == "summary_bad_identity":
                summary["name"] = "other_name"
                summary["config_sha256"] = "0" * 64
                summary["overall"] = {"verdict": "NO-DATA",
                                      "gate_pass": False}
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 0, "{}")
            if scenario == "summary_integrity_false":
                summary["integrity_ok"] = False
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 0, "{}")
            if scenario == "stale_no_write":
                return completed(cmd, 0, "{}")
            if scenario == "summary_fail_verdict":
                summary["overall"] = {"verdict": "FAIL",
                                      "gate_pass": False}
            out_path.write_text(json.dumps(summary), encoding="utf-8")
            return completed(cmd, 0, json.dumps({"overall": summary["overall"]}))
        return completed(cmd, 1, "", "unexpected command")

    return fake_run, calls, state


def _run_watcher_scenario(tmp_path: Path, monkeypatch, scenario: str,
                          stale: bool = True, extra_args=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    pod_info = tmp_path / "pod.json"
    pod_info.write_text(json.dumps({
        "pod": {"id": "pod1", "ip": "1.2.3.4", "ports": {"22": 2222},
                "name": "atomzero-watch-test"}}), encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    if stale:
        (out_dir / "moderndeltanet_screen_watch_done.json").write_text(
            json.dumps({"stale": "done"}), encoding="utf-8")
        (out_dir / "moderndeltanet_screen_watch_failed.json").write_text(
            json.dumps({"stale": "failed"}), encoding="utf-8")
        (out_dir / "moderndeltanet_screen_summary.json").write_text(
            json.dumps({"stale": "summary"}), encoding="utf-8")
    fake_run, calls, state = _fake_watcher_run_factory(tmp_path, scenario)
    monkeypatch.setattr(watch, "run", fake_run)
    argv = [
        "--pod-info", str(pod_info),
        "--out-dir", str(out_dir),
        "--config", str(CONFIG_PATH),
        "--aggregate-script", str(NAME_AGG_SCRIPT),
        "--poll-seconds", "0.01",
        "--timeout-hours", "1",
    ]
    if extra_args:
        argv += extra_args
    rc = watch.main(argv)
    return rc, out_dir, calls, state


NAME_AGG_SCRIPT = "modern_deltanet_screen_aggregate.py"


def test_watcher_success_clears_stale_and_accepts_valid_summary(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "success")
    assert rc == 0
    assert state["pod_remove_calls"] >= 1
    done = json.loads(
        (out_dir / "moderndeltanet_screen_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done["harness"] == "modern_deltanet_screen"
    assert done["summary_overall"]["verdict"] == "PASS"
    assert done["aggregate_rc"] == 0
    assert not (out_dir / "moderndeltanet_screen_watch_failed.json").exists()
    summary = json.loads(
        (out_dir / "moderndeltanet_screen_summary.json")
        .read_text(encoding="utf-8"))
    assert summary["overall"]["verdict"] == "PASS"
    assert summary.get("stale") is None

    # A valid aggregate FAIL (gate not met, integrity ok) is still a successful
    # watcher completion with rc=0 and done JSON carrying the FAIL verdict.
    rc2, out_dir2, _c2, state2 = _run_watcher_scenario(
        tmp_path / "fail_verdict", monkeypatch, "summary_fail_verdict",
        stale=True)
    assert rc2 == 0
    assert state2["pod_remove_calls"] >= 1
    done2 = json.loads(
        (out_dir2 / "moderndeltanet_screen_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done2["summary_overall"]["verdict"] == "FAIL"


def test_watcher_runner_failed_clears_stale_and_removes_pod(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "runner_failed", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "runner_failed"
    assert "stale" not in failed


def test_watcher_watch_timeout_removes_pod(tmp_path: Path,
                                           monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "watch_timeout", stale=True,
        extra_args=["--timeout-hours", "0.00001"])
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "watch_timeout"


def test_watcher_aggregate_timeout_writes_failed_no_done(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "aggregate_timeout", stale=True)
    assert rc == 1
    assert state["aggregate_calls"] == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "aggregate_timeout"
    assert failed["aggregate_rc"] is None


@pytest.mark.parametrize("scenario,reason", [
    ("tar_timeout", "remote_tar_timeout"),
    ("scp_timeout", "scp_timeout"),
])
def test_watcher_tar_scp_timeout_writes_failed_and_removes_pod(
        tmp_path: Path, monkeypatch, scenario: str, reason: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario, stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == reason


def test_watcher_aggregate_rc1_and_exceptions_fail_closed(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "aggregate_rc1", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "aggregate_failed"
    assert failed["aggregate_rc"] == 1

    rc2, out_dir2, _c2, state2 = _run_watcher_scenario(
        tmp_path / "agg_error", monkeypatch, "aggregate_error", stale=True)
    assert rc2 == 1
    assert state2["pod_remove_calls"] >= 1
    assert not (out_dir2 / "moderndeltanet_screen_watch_done.json").exists()
    failed2 = json.loads(
        (out_dir2 / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed2["reason"] == "aggregate_error"


def test_watcher_stale_summary_is_not_accepted_as_success(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "stale_no_write", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "summary_missing"


@pytest.mark.parametrize("scenario", [
    "summary_bad_identity", "summary_integrity_false"])
def test_watcher_rejects_invalid_summary_identity_integrity(
        tmp_path: Path, monkeypatch, scenario: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario, stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_screen_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_screen_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_screen_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "summary_invalid"
    assert failed["problems"]


def test_bundle_builder_produces_frozen_pins(tmp_path: Path) -> None:
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle.build_bundle(
        CONFIG_PATH, tmp_path / "bundle", tmp_path / "bundle.tar",
        None, REPO, None)
    assert result["harness"] == "modern_deltanet_screen"
    assert result["name"] == cfg["name"]
    assert result["seed"] == SEED
    pins = json.loads(Path(result["pins_path"]).read_text(encoding="utf-8"))
    assert pins["harness"] == "modern_deltanet_screen"
    assert pins["name"] == cfg["name"]
    assert pins["seed"] == SEED
    assert pins["round"] == cfg["round"]
    assert pins["arms"] == ARMS
    assert pins["config_sha256"] == result["config_sha256"]
    assert pins["config_sha256"] == hashlib.sha256(
        (tmp_path / "bundle" / "research" /
         "modern_deltanet_screen_config.json").read_bytes()).hexdigest()
    assert result["tar_bytes"] > 0
    bundle_dir = tmp_path / "bundle"
    for rel in (
            "research/modern_deltanet_screen_config.json",
            "research/modern_deltanet_screen_runner.py",
            "research/modern_deltanet_screen_schema.py",
            "research/arch2_confirmation_schema.py",
            "data/chat_en_bpe8k.json",
            "start_moderndeltanet.sh",
            "status_moderndeltanet.py",
            "check_env.py"):
        assert (bundle_dir / rel).is_file(), rel
    for arm in ARMS:
        for rel in ("research/train_dense_lm.py", "research/eval_pretrain.py",
                    "research/adapter_runtime.py",
                    "src/atomzero/transformer.py"):
            assert (bundle_dir / "arms" / arm / rel).is_file()
        for rel in cfg["arms"][arm]["extra_files"]:
            assert (bundle_dir / "arms" / arm / rel).is_file()
        if arm == "modern_deltanet":
            for rel in ("src/atomzero/gated_deltanet.py",
                        "src/atomzero/muon.py",
                        "src/atomzero/ttt_memory.py"):
                assert (bundle_dir / "arms" / arm / rel).is_file(), rel
    for pin in pins["files"]:
        path = bundle_dir / pin["path"]
        assert path.is_file(), pin["path"]
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    log = tmp_path / "pins.log"
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" / "modern_deltanet_screen_config.json",
        log)
    assert problems == []
    start = (bundle_dir / "start_moderndeltanet.sh").read_text(
        encoding="utf-8")
    assert cfg["runner"]["workspace"] in start
    assert "modern_deltanet_screen_config.json" in start
    assert "modern_deltanet_screen_runner.py" in start
    with tarfile.open(result["tar_path"], "r:gz") as tf:
        names = set(tf.getnames())
    assert "research/modern_deltanet_screen_runner.py" in names
    assert "research/arch2_confirmation_schema.py" in names
    assert "start_moderndeltanet.sh" in names


def test_bundle_isolated_each_arm_imports_and_constructs_cpu(
        tmp_path: Path) -> None:
    """Run each arm's trainer --help and real model construction from its
    isolated arm directory with PYTHONPATH limited to that arm bundle (no repo
    root fallback), so missing transitive imports fail CPU-side."""
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle.build_bundle(
        CONFIG_PATH, tmp_path / "bundle", tmp_path / "bundle.tar",
        None, REPO, None)
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    with tarfile.open(result["tar_path"], "r:gz") as tf:
        tf.extractall(extracted)
    bundle_dir = extracted
    snippets = {
        "dense": "",
        "modern": "modern_block=True,",
        "deltanet": (
            "linear_attn_ratio=0.75, linear_attn_impl='chunk',"
            "linear_attn_chunk_size=8,"),
        "modern_deltanet": (
            "modern_deltanet=True, linear_attn_chunk_size=8,"),
    }
    for arm in ARMS:
        arm_dir = bundle_dir / "arms" / arm
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(arm_dir), str(arm_dir / "src")])
        env["PYTHONIOENCODING"] = "utf-8"
        res = subprocess.run(
            [sys.executable, "research/train_dense_lm.py", "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        assert res.returncode == 0, (arm, res.stderr[-1000:])
        code = (
            "import research.train_dense_lm, research.eval_pretrain;"
            "from atomzero.transformer import TransformerLM;"
            f"m=TransformerLM(64,32,4,4,48,max_seq=16,{snippets[arm]}"
            "causal_sdpa=True);"
            "print(sum(p.numel() for p in m.parameters()))"
        )
        res2 = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        assert res2.returncode == 0, (arm, res2.stderr[-1000:])
        assert res2.stdout.strip().isdigit(), (arm, res2.stdout, res2.stderr)
        assert int(res2.stdout.strip()) > 0


def test_prereg_doc_records_current_hashes() -> None:
    assert PREREG_DOC.is_file(), "PREREG doc missing"
    text = PREREG_DOC.read_text(encoding="utf-8")
    tracked = [
        "research/modern_deltanet_screen_schema.py",
        "research/modern_deltanet_screen_runner.py",
        "research/modern_deltanet_screen_aggregate.py",
        "research/modern_deltanet_screen_watch.py",
        "research/build_modern_deltanet_screen_bundle.py",
        "research/modern_deltanet_screen_config.json",
        "tests/test_modern_deltanet_screen.py",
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
