"""Tests for the pre-registered 3-seed paired confirmation package of the
Modern block + Gated DeltaNet stack (frozen config, schema, runner, aggregate,
watcher, deterministic bundle and isolated preflight/import closure)."""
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

from research import modern_deltanet_confirmation_aggregate as agg
from research import modern_deltanet_confirmation_runner as runner
from research import modern_deltanet_confirmation_schema as schema
from research import modern_deltanet_confirmation_watch as watch
from research import build_modern_deltanet_confirmation_bundle as bundle

REPO = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO / "research" / "modern_deltanet_confirmation_config.json"
PREREG_DOC = REPO / "docs" / "MODERN_DELTANET_CONFIRMATION_PREREG.md"
SEEDS = [20270102, 20270103, 20270104]
ARMS = ["modern", "modern_deltanet"]
COMPARATOR = "modern"
CANDIDATE = "modern_deltanet"
EXPECTED_PARAMS = {
    "modern": 63027047,
    "modern_deltanet": 63390761,
}
# PASS default: deltas -0.10, -0.11, -0.12 -> mean -0.11, sd 0.01, dz -11.
DEFAULT_LOSSES = {
    (COMPARATOR, 20270102): 3.20,
    (CANDIDATE, 20270102): 3.10,
    (COMPARATOR, 20270103): 3.22,
    (CANDIDATE, 20270103): 3.11,
    (COMPARATOR, 20270104): 3.24,
    (CANDIDATE, 20270104): 3.12,
}
DEFAULT_WALLS = {COMPARATOR: 3600.0, CANDIDATE: 5500.0}
DEFAULT_PEAK = {COMPARATOR: 11000.0, CANDIDATE: 16300.0}
FROZEN_OLD_SEEDS = {
    20261226, 20261227, 20261228, 20261229, 20261230, 20261231, 20261232,
    20270101, 20241230, 20241231, 20241232,
}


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
        bpb = 1.10 if arm == CANDIDATE else 1.20
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    if peak is None:
        peak = DEFAULT_PEAK[arm]
    tok_s = 400031744.0 / wall
    cfg_subset = eval_config_for(cfg, arm)
    order = [(a, s) for s in SEEDS for a in ARMS]
    run = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg["round"],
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
                    losses: dict | None = None) -> None:
    losses = dict(DEFAULT_LOSSES if losses is None else losses)
    for seed in SEEDS:
        for arm in ARMS:
            write_run(artifacts, arm, seed, losses[(arm, seed)])


def valid_eval_entry(cfg: dict, arm: str = CANDIDATE,
                     seed: int = 20270102) -> dict:
    run_id = schema.run_id_for(arm, seed)
    arm_cfg = cfg["arms"][arm]
    return {
        "checkpoint": f"{cfg['runner']['workspace']}/artifacts/{run_id}/ckpt",
        "params": arm_cfg["expected_params"],
        "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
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
# Config pre-registration and validation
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
    assert cfg["harness"] == "modern_deltanet_confirmation"
    assert cfg["round"] == "modern_deltanet_confirmation_v1"
    assert cfg["name"] == "modern_deltanet_confirmation_63m_20261228"
    assert cfg["created_utc"] == "2026-12-28T00:00:00Z"
    assert cfg["base_commit"] == (
        "37339bec96cce382a8e98e21e942ab934c03568a")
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

    assert cfg["arms"]["modern"]["model"] == {
        "dim": 768, "layers": 8, "heads": 12, "ff": 2048}
    assert cfg["arms"]["modern"]["expected_params"] == 63027047
    assert cfg["arms"]["modern"]["cli_args"] == ["--modern-block"]
    assert cfg["arms"]["modern"]["source"]["commit"] == cfg["base_commit"]
    assert cfg["arms"]["modern"]["extra_files"] == [
        "src/atomzero/gated_deltanet.py",
        "src/atomzero/muon.py",
        "src/atomzero/ttt_memory.py",
    ]
    assert cfg["arms"]["modern_deltanet"]["model"] == {
        "dim": 768, "layers": 8, "heads": 12, "ff": 1870}
    assert cfg["arms"]["modern_deltanet"]["expected_params"] == 63390761
    assert cfg["arms"]["modern_deltanet"]["cli_args"] == [
        "--modern-deltanet"]
    assert cfg["arms"]["modern_deltanet"]["source"]["commit"] == (
        cfg["base_commit"])
    md_subset = cfg["arms"]["modern_deltanet"]["expected_config_subset"]
    assert md_subset["modern_deltanet"] is True
    assert md_subset["modern_block"] is True
    assert md_subset["layer_types"] == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full"]
    assert md_subset["ttt"] == {"enabled": False}
    mod_subset = cfg["arms"]["modern"]["expected_config_subset"]
    assert mod_subset["modern_block"] is True
    assert "modern_deltanet" not in mod_subset

    cm = cfg["capacity_match"]
    assert cm["baseline_params"] == 63389184
    assert cm["tolerance_pct"] == 1.0
    assert cm["comparator_arm"] == COMPARATOR
    assert cm["candidate_arm"] == CANDIDATE
    assert cm["paired_delta_params_candidate_minus_comparator"] == 363714
    assert cm["paired_delta_pct_vs_comparator"] == pytest.approx(
        363714 / 63027047 * 100.0, abs=1e-6)

    decision = cfg["decision"]
    assert decision["all_runs_required"] == 6
    assert decision["seeds_required"] == 3
    assert decision["comparator_arm"] == COMPARATOR
    assert decision["primary_candidate_arm"] == CANDIDATE
    assert decision["require_all_per_seed_deltas_negative"] is True
    assert decision["mean_delta_threshold_nats"] == pytest.approx(-0.01)
    assert "strictly < 0" in decision["pass_rule"]
    assert "NO-DATA" in decision["no_data_rule"]
    no_claim = decision["no_claim"].lower()
    assert "confirmation" in no_claim
    assert "not a release" in no_claim
    assert "asi" in no_claim
    assert "terminal-bench" in no_claim

    assert cfg["budget"]["pod_gpu"] == "1x RTX 4090"
    assert cfg["budget"]["pod_count"] == 1
    assert cfg["budget"]["sequential_runs"] == 6
    assert cfg["budget"]["ttl_hours"] == 11.0
    assert cfg["budget"]["spend_cap_usd"] == 3.0
    assert cfg["budget"]["estimated_cost_usd"] <= 3.0
    assert cfg["runner"]["workspace"] == "/workspace/moderndeltanet_conf"

    manifest = cfg["source_manifest"]
    assert manifest["commit"] == cfg["base_commit"]
    for arm in ARMS:
        assert manifest["arm_files"][arm] == runner.arm_needed_files(
            cfg["arms"][arm])
    for rel, pin in manifest["files"].items():
        assert (REPO / rel).is_file()
        lf_sha = schema.lf_normalized_sha256((REPO / rel).read_bytes())
        assert lf_sha == pin["sha256_lf"], rel


def test_fresh_seeds_unused_by_existing_configs() -> None:
    for seed in SEEDS:
        assert seed not in FROZEN_OLD_SEEDS
        assert seed != 20270101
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
        assert obj.get("seed") not in SEEDS, path.name
        assert not (set(obj.get("seeds") or []) & set(SEEDS)), path.name
    # Configuration/run order is paired comparator first then candidate.
    cfg = load_cfg()
    order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
    for seed in SEEDS:
        pair = [x for x in order if x[1] == seed]
        assert pair == [(COMPARATOR, seed), (CANDIDATE, seed)]


def _config_mutations():
    def m(desc, fn):
        return (desc, fn)
    return [
        m("schema version", lambda c: c.__setitem__("schema_version", 2)),
        m("harness", lambda c: c.__setitem__("harness", "other")),
        m("round", lambda c: c.__setitem__("round", "other_round")),
        m("name", lambda c: c.__setitem__("name", "other")),
        m("created utc", lambda c: c.__setitem__(
            "created_utc", "2026-12-27T00:00:00Z")),
        m("base commit", lambda c: c.__setitem__("base_commit", "deadbeef")),
        m("purpose empty", lambda c: c.__setitem__("purpose", "")),
        m("seeds mismatch", lambda c: c.__setitem__(
            "seeds", [20270102, 20270103])),
        m("seeds wrong", lambda c: c.__setitem__(
            "seeds", [20270102, 20270103, 20270105])),
        m("seeds duplicate", lambda c: c.__setitem__(
            "seeds", [20270102, 20270102, 20270103])),
        m("arm order", lambda c: c.__setitem__("arms", {
            k: c["arms"][k] for k in reversed(ARMS)})),
        m("extra arm", lambda c: c["arms"].__setitem__(
            "dense", copy.deepcopy(c["arms"]["modern"]))),
        m("arm missing", lambda c: c["arms"].pop("modern")),
        m("run_order swap comparator/candidate", lambda c: c["run_order"]
          .__setitem__(slice(0, 2), [
              {"arm": CANDIDATE, "seed": 20270102},
              {"arm": COMPARATOR, "seed": 20270102}])),
        m("run_order missing", lambda c: c["run_order"].pop()),
        m("run_order extra", lambda c: c["run_order"].append(
            {"arm": COMPARATOR, "seed": 20270102})),
        m("run_order wrong seed", lambda c: c["run_order"][0].__setitem__(
            "seed", 20270101)),
        m("modern params", lambda c: c["arms"]["modern"].__setitem__(
            "expected_params", 63027048)),
        m("modern_deltanet params", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("expected_params", 63390762)),
        m("modern ff", lambda c: c["arms"]["modern"]["model"].__setitem__(
            "ff", 2049)),
        m("modern_deltanet ff", lambda c: c["arms"][
            "modern_deltanet"]["model"].__setitem__("ff", 1869)),
        m("modern cli", lambda c: c["arms"]["modern"].__setitem__(
            "cli_args", ["--modern-block", "--rope"])),
        m("modern cli candidate flag", lambda c: c["arms"]["modern"].__setitem__(
            "cli_args", ["--modern-deltanet"])),
        m("modern_deltanet cli", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("cli_args", ["--modern-block"])),
        m("cli override recipe", lambda c: c["arms"][
            "modern_deltanet"]["cli_args"].append("--ff")),
        m("modern extra files", lambda c: c["arms"]["modern"].__setitem__(
            "extra_files", [])),
        m("modern_deltanet extra files", lambda c: c["arms"][
            "modern_deltanet"].__setitem__("extra_files", [])),
        m("modern_deltanet extra missing muon", lambda c: c["arms"][
            "modern_deltanet"].__setitem__(
                "extra_files", ["src/atomzero/gated_deltanet.py",
                                "src/atomzero/ttt_memory.py"])),
        m("modern source commit", lambda c: c["arms"]["modern"][
            "source"].__setitem__("commit", "0" * 40)),
        m("modern source branch", lambda c: c["arms"]["modern"][
            "source"].__setitem__("branch", "main")),
        m("modern source worktree", lambda c: c["arms"]["modern"][
            "source"].__setitem__("worktree_name", "other_wt")),
        m("modern_deltanet source doc", lambda c: c["arms"][
            "modern_deltanet"]["source"].__setitem__("doc", "other.md")),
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
        m("capacity paired delta", lambda c: c["capacity_match"].__setitem__(
            "paired_delta_params_candidate_minus_comparator", 1)),
        m("capacity paired pct", lambda c: c["capacity_match"].__setitem__(
            "paired_delta_pct_vs_comparator", 1.0)),
        m("capacity criterion empty", lambda c: c["capacity_match"].__setitem__(
            "criterion", "")),
        m("source manifest blob", lambda c: c["source_manifest"]["files"][
            "src/atomzero/transformer.py"].__setitem__(
                "blob_sha1", "0" * 40)),
        m("source manifest arm files", lambda c: c["source_manifest"][
            "arm_files"]["modern"].pop()),
        m("source manifest commit", lambda c: c["source_manifest"].__setitem__(
            "commit", "0" * 40)),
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
        m("mean threshold", lambda c: c["decision"].__setitem__(
            "mean_delta_threshold_nats", -0.005)),
        m("all runs required", lambda c: c["decision"].__setitem__(
            "all_runs_required", 4)),
        m("seeds required", lambda c: c["decision"].__setitem__(
            "seeds_required", 2)),
        m("comparator arm", lambda c: c["decision"].__setitem__(
            "comparator_arm", CANDIDATE)),
        m("candidate arm", lambda c: c["decision"].__setitem__(
            "primary_candidate_arm", COMPARATOR)),
        m("require negative", lambda c: c["decision"].__setitem__(
            "require_all_per_seed_deltas_negative", False)),
        m("no claim wording", lambda c: c["decision"].__setitem__(
            "no_claim", "we win")),
        m("report metrics empty", lambda c: c["decision"].__setitem__(
            "report_metrics", [])),
        m("decision caveats empty", lambda c: c["decision"].__setitem__(
            "caveats", [])),
        m("fairness empty", lambda c: c["decision"].__setitem__(
            "fairness", "")),
        m("ttl", lambda c: c["budget"].__setitem__("ttl_hours", 10.0)),
        m("spend cap", lambda c: c["budget"].__setitem__(
            "spend_cap_usd", 5.0)),
        m("gpu", lambda c: c["budget"].__setitem__("pod_gpu", "A100")),
        m("pod count", lambda c: c["budget"].__setitem__("pod_count", 2)),
        m("sequential runs", lambda c: c["budget"].__setitem__(
            "sequential_runs", 4)),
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
        m("unexpected top key", lambda c: c.__setitem__("extra", 1)),
    ]


MUTATIONS = _config_mutations()


@pytest.mark.parametrize("desc,idx", [
    (desc, idx) for idx, (desc, _) in enumerate(MUTATIONS)],
    ids=[d for d, _ in MUTATIONS])
def test_config_validation_rejects_mutations(desc: str, idx: int) -> None:
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    MUTATIONS[idx][1](cfg)
    problems = schema.validate_config(cfg)
    assert problems, f"mutation {desc!r} was not rejected"
    assert all(isinstance(p, str) for p in problems)


def test_config_validation_rejects_non_object() -> None:
    assert schema.validate_config(None)
    assert schema.validate_config([])
    assert schema.validate_config({"schema_version": 1})
    assert schema.validate_config({**load_cfg(), "name": "other"})


# ---------------------------------------------------------------------------
# Exact CPU parameter counts, capacity and flag routing
# ---------------------------------------------------------------------------

def test_expected_params_match_cpu_instantiation_and_capacity() -> None:
    src = str(REPO / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from atomzero.transformer import TransformerLM

    cfg = load_cfg()
    flags = {
        "modern": dict(modern_block=True),
        "modern_deltanet": dict(modern_deltanet=True),
    }

    def build(arm: str):
        model = TransformerLM(
            8192, 768, 8, 12, cfg["arms"][arm]["model"]["ff"],
            max_seq=512, causal_sdpa=True, **flags[arm])
        return model

    models = {}
    for arm in ARMS:
        model = build(arm)
        total = sum(p.numel() for p in model.parameters())
        models[arm] = (total, copy.deepcopy(model.config_dict()))
        del model
        gc.collect()
        assert total == EXPECTED_PARAMS[arm]
        assert total == cfg["arms"][arm]["expected_params"]
        delta = total - 63389184
        delta_pct = 100.0 * delta / 63389184
        assert abs(delta_pct) <= cfg["capacity_match"]["tolerance_pct"]
        assert abs(cfg["arms"][arm]["param_delta_vs_baseline_pct"]
                   - delta_pct) <= 5e-4
        assert (cfg["arms"][arm].get("documented_defaults", {})
                .get("capacity_delta_params")) == delta
        assert schema.config_subset_mismatches(
            models[arm][1], cfg["arms"][arm]["expected_config_subset"],
            "config") == []

    # Flag routing: comparator has no deltanet fields; candidate enables them.
    mod_cfg, md_cfg = models["modern"][1], models["modern_deltanet"][1]
    assert mod_cfg.get("modern_block") is True
    assert mod_cfg.get("modern_deltanet", False) is False
    assert mod_cfg.get("linear_attn_ratio", 0.0) in (0.0, None)
    assert mod_cfg.get("layer_types") == ["full"] * 8
    assert md_cfg.get("modern_deltanet") is True
    assert md_cfg.get("linear_attn_ratio") == 0.75
    assert md_cfg.get("layer_types") == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full"]
    assert md_cfg.get("ff") == 1870 and mod_cfg.get("ff") == 2048

    # Capacity arithmetic and paired delta.
    delta_md = EXPECTED_PARAMS["modern_deltanet"] - 63389184
    slope_md = 3 * 768 * 8
    assert delta_md == 1577
    assert slope_md == 18432
    assert abs(delta_md) * 2 < slope_md
    assert EXPECTED_PARAMS["modern"] - 63389184 == -362137
    assert (EXPECTED_PARAMS["modern_deltanet"]
            - EXPECTED_PARAMS["modern"]) == 363714
    assert 100.0 * 363714 / EXPECTED_PARAMS["modern"] == pytest.approx(
        0.577076, abs=1e-6)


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
    assert schema.run_id_for("modern_deltanet", 20270102) == (
        "modern_deltanet_s20270102")
    cfg = load_cfg()
    assert schema.expected_tokens(cfg) == 400031744
    assert schema.arm_spec_for(cfg, "modern_deltanet")["expected_params"] == (
        63390761)
    assert schema.expected_run_order() == tuple(
        (arm, seed) for seed in SEEDS for arm in ARMS)


def test_validate_eval_report_fail_closed() -> None:
    cfg = load_cfg()
    entry = valid_eval_entry(cfg, CANDIDATE)
    ok_entry, loss, problems = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [entry])
    assert problems == []
    assert ok_entry is entry
    assert loss == pytest.approx(3.10)
    _e, loss2, problems2 = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, entry)
    assert problems2 == []
    assert loss2 == pytest.approx(3.10)

    bad = dict(entry, params=entry["params"] + 1)
    _e, _l, p = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [bad])
    assert any("eval params" in x for x in p)
    bad2 = {k: v for k, v in entry.items()
            if k not in ("windows", "params", "seen")}
    _e, _l, p2 = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [bad2])
    assert any("missing windows" in x for x in p2)
    assert any("missing params" in x for x in p2)
    assert any("missing seen" in x for x in p2)
    bad_cfg = copy.deepcopy(entry["config"])
    bad_cfg["ff"] = 2048
    _e, _l, p3 = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [dict(entry, config=bad_cfg)])
    assert any("ff" in x for x in p3)
    bad_cfg2 = copy.deepcopy(entry["config"])
    bad_cfg2["ttt"] = {"enabled": True}
    _e, _l, p4 = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [dict(entry, config=bad_cfg2)])
    assert p4

    mod_entry = valid_eval_entry(cfg, COMPARATOR)
    mod_bad = copy.deepcopy(mod_entry["config"])
    mod_bad["rope"] = False
    _e, _l, p5 = schema.validate_eval_report(
        cfg, COMPARATOR, 20270102, [dict(mod_entry, config=mod_bad)])
    assert p5
    mod_bad2 = copy.deepcopy(mod_entry["config"])
    mod_bad2["linear_attn_ratio"] = 0.75
    _e, _l, p6 = schema.validate_eval_report(
        cfg, COMPARATOR, 20270102, [dict(mod_entry, config=mod_bad2)])
    assert p6
    mod_bad3 = copy.deepcopy(mod_entry["config"])
    mod_bad3["modern_deltanet"] = True
    _e, _l, p7 = schema.validate_eval_report(
        cfg, COMPARATOR, 20270102, [dict(mod_entry, config=mod_bad3)])
    assert p7
    mod_bad4 = copy.deepcopy(mod_entry["config"])
    mod_bad4["layer_types"] = ["linear"] * 8
    _e, _l, p8 = schema.validate_eval_report(
        cfg, COMPARATOR, 20270102, [dict(mod_entry, config=mod_bad4)])
    assert p8
    md_bad = copy.deepcopy(entry["config"])
    md_bad["modern_deltanet"] = False
    _e, _l, p9 = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [dict(entry, config=md_bad)])
    assert p9

    # Strict eval metrics: literal "loss" only; finite ppl/bpb required.
    alias_val = {k: v for k, v in entry.items() if k != "loss"}
    alias_val["val_loss"] = 3.10
    _e, loss_alias, p_val = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [alias_val])
    assert loss_alias is None
    assert any("literal 'loss'" in x for x in p_val)
    alias_nll = {k: v for k, v in entry.items() if k != "loss"}
    alias_nll["nll"] = 3.10
    _e, loss_nll, p_nll = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [alias_nll])
    assert loss_nll is None
    assert any("literal 'loss'" in x for x in p_nll)
    no_loss = {k: v for k, v in entry.items() if k != "loss"}
    _e, loss_missing, p_missing_loss = schema.validate_eval_report(
        cfg, CANDIDATE, 20270102, [no_loss])
    assert loss_missing is None
    assert any("literal 'loss'" in x for x in p_missing_loss)
    for key in ("ppl", "bpb"):
        missing_entry = {k: v for k, v in entry.items() if k != key}
        _e, _l, p_missing = schema.validate_eval_report(
            cfg, CANDIDATE, 20270102, [missing_entry])
        assert any(f"missing {key}" in x for x in p_missing), (key, p_missing)
        null_entry = dict(entry, **{key: None})
        _e, _l, p_null = schema.validate_eval_report(
            cfg, CANDIDATE, 20270102, [null_entry])
        assert any(f"invalid eval {key}" in x for x in p_null), (key, p_null)
        nan_entry = dict(entry, **{key: float("nan")})
        _e, _l, p_nan = schema.validate_eval_report(
            cfg, CANDIDATE, 20270102, [nan_entry])
        assert any(f"invalid eval {key}" in x for x in p_nan), (key, p_nan)


# ---------------------------------------------------------------------------
# Artifact schema fail-closed cases
# ---------------------------------------------------------------------------

INVALID_CASES = [
    "missing_run_dir", "missing_run", "missing_eval", "corrupt_run",
    "corrupt_eval", "bad_harness", "bad_round", "bad_name", "bad_run_id",
    "bad_arm", "bad_seed", "bad_run_index", "bad_tokens", "bad_steps",
    "bad_wall_zero", "bad_wall_neg", "bad_tok_s", "bad_tok_s_mismatch",
    "bad_peak_memory", "bad_peak_gpu_neg", "bad_peak_rss_neg",
    "bad_peak_gpu_null", "bad_peak_rss_null",
    "bad_missing_peak_gpu_key", "bad_missing_peak_rss_key",
    "bad_missing_peak_memory_key", "bad_params_run", "bad_params_eval",
    "bad_params_expected_field", "bad_param_delta", "bad_baseline_params",
    "bad_windows", "bad_seq", "bad_seen", "bad_step", "bad_eval_loss_nan",
    "bad_eval_loss_nonpositive", "bad_eval_list_len",
    "bad_eval_metric_alias_val_loss", "bad_eval_metric_alias_nll",
    "bad_eval_metric_missing_loss", "bad_ppl", "bad_bpb",
    "bad_ppl_null", "bad_bpb_null", "bad_missing_ppl", "bad_missing_bpb",
    "bad_config_ff", "bad_config_hybrid_layers",
    "bad_config_comparator_flag", "bad_config_candidate_ttt",
    "bad_config_speedrun", "bad_corpus_sha", "bad_corpus_bytes",
    "bad_corpus_tokens", "bad_corpus_path_missing", "bad_train_cmd_ff",
    "bad_train_cmd_seed", "bad_train_cmd_steps", "bad_train_cmd_lr",
    "bad_train_cmd_extra_flag", "bad_train_cmd_missing_cli",
    "bad_train_cmd_wrong_cli", "bad_train_cmd_duplicate_flag",
    "bad_train_cmd_comparator_candidate_flag",
    "bad_train_cmd_missing_no_checkpoint", "bad_train_cmd_missing_sdpa",
    "bad_eval_cmd_windows", "bad_eval_cmd_device",
    "bad_eval_cmd_checkpoint_other_run", "bad_eval_cmd_out_other",
    "bad_eval_cmd_extra_flag", "bad_eval_cmd_tokenizer",
    "bad_source_commit", "bad_source_branch", "bad_source_worktree",
    "bad_source_commit_field", "bad_family", "bad_eval_loss_mismatch",
    "bad_model_field", "bad_cli_args_field", "bad_expected_subset_field",
    "bad_arch_config_run", "bad_config_matches_flag", "bad_config_sha256",
    "bad_config_sha256_lf", "bad_config_canonical_sha",
    "bad_source_manifest_sha", "bad_checkpoint_missing",
    "bad_checkpoint_step", "bad_checkpoint_seen", "bad_checkpoint_params",
    "bad_checkpoint_config_flag",
]


@pytest.mark.parametrize("case", INVALID_CASES)
def test_invalid_or_missing_data_fail_closed(case: str,
                                             tmp_path: Path) -> None:
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    arm = CANDIDATE
    seed = 20270102
    rid = schema.run_id_for(arm, seed)
    loss = DEFAULT_LOSSES[(arm, seed)]
    cli = list(cfg["arms"][CANDIDATE]["cli_args"])

    def wr(**kw):
        write_run(artifacts, arm, seed, loss, **kw)

    if case == "missing_run_dir":
        shutil.rmtree(artifacts / rid)
    elif case == "missing_run":
        wr(remove_run=True)
    elif case == "missing_eval":
        wr(remove_eval=True)
    elif case == "corrupt_run":
        wr(corrupt_run=True)
    elif case == "corrupt_eval":
        wr(corrupt_eval=True)
    elif case == "bad_harness":
        wr(run_overrides={"harness": "other"})
    elif case == "bad_round":
        wr(run_overrides={"round": "wrong_round"})
    elif case == "bad_name":
        wr(run_overrides={"name": "other"})
    elif case == "bad_run_id":
        wr(run_overrides={"run_id": f"wrong_s{seed}"})
    elif case == "bad_arm":
        wr(run_overrides={"arm": COMPARATOR})
    elif case == "bad_seed":
        wr(run_overrides={"seed": 20270103})
    elif case == "bad_run_index":
        wr(run_overrides={"run_index": 1})
    elif case == "bad_tokens":
        wr(run_overrides={"tokens": 12345})
    elif case == "bad_steps":
        wr(run_overrides={"steps": 3051})
    elif case == "bad_wall_zero":
        wr(run_overrides={"train_wall_seconds": 0.0, "tok_s": 1.0})
    elif case == "bad_wall_neg":
        wr(run_overrides={"train_wall_seconds": -1.0})
    elif case == "bad_tok_s":
        wr(run_overrides={"tok_s": 0.0})
    elif case == "bad_tok_s_mismatch":
        wr(run_overrides={"tok_s": 1.0})
    elif case == "bad_peak_memory":
        wr(run_overrides={"peak_memory_mib": 0.0})
    elif case == "bad_peak_gpu_neg":
        wr(run_overrides={"peak_gpu_memory_mib": -1.0})
    elif case == "bad_peak_rss_neg":
        wr(run_overrides={"peak_rss_mb": -1.0})
    elif case == "bad_peak_gpu_null":
        wr(run_overrides={"peak_gpu_memory_mib": None})
    elif case == "bad_peak_rss_null":
        wr(run_overrides={"peak_rss_mb": None})
    elif case == "bad_missing_peak_gpu_key":
        wr()
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj.pop("peak_gpu_memory_mib")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_missing_peak_rss_key":
        wr()
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj.pop("peak_rss_mb")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_missing_peak_memory_key":
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj.pop("peak_memory_mib")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_params_run":
        wr(run_overrides={"params": EXPECTED_PARAMS[arm] + 1})
    elif case == "bad_params_eval":
        wr(params=EXPECTED_PARAMS[arm] + 1)
    elif case == "bad_params_expected_field":
        wr(run_overrides={"params_expected": EXPECTED_PARAMS[arm] + 1})
    elif case == "bad_param_delta":
        wr(run_overrides={"param_delta_vs_baseline_pct": 0.25})
    elif case == "bad_baseline_params":
        wr(run_overrides={"baseline_params": 63000000})
    elif case == "bad_windows":
        wr(eval_overrides={"windows": 16})
    elif case == "bad_seq":
        wr(eval_overrides={"seq": 256})
    elif case == "bad_seen":
        wr(eval_overrides={"seen": 123})
    elif case == "bad_step":
        wr(eval_overrides={"step": 3051})
    elif case == "bad_eval_loss_nan":
        wr(eval_overrides={"loss": float("nan")},
           run_overrides={"eval_loss": float("nan")})
    elif case == "bad_eval_loss_nonpositive":
        wr(eval_overrides={"loss": 0.0}, run_overrides={"eval_loss": 0.0})
    elif case == "bad_eval_list_len":
        wr(extra_eval_entries=[{"loss": 1.0}])
    elif case == "bad_eval_metric_alias_val_loss":
        wr()
        p = artifacts / rid / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        entry = obj[0]
        entry["val_loss"] = entry.pop("loss")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_eval_metric_alias_nll":
        wr()
        p = artifacts / rid / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        entry = obj[0]
        entry["nll"] = entry.pop("loss")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_eval_metric_missing_loss":
        wr()
        p = artifacts / rid / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj[0].pop("loss")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_ppl":
        wr(eval_overrides={"ppl": -1.0})
    elif case == "bad_bpb":
        wr(eval_overrides={"bpb": -0.1})
    elif case == "bad_ppl_null":
        wr(eval_overrides={"ppl": None})
    elif case == "bad_bpb_null":
        wr(eval_overrides={"bpb": None})
    elif case == "bad_missing_ppl":
        wr()
        p = artifacts / rid / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj[0].pop("ppl")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_missing_bpb":
        wr()
        p = artifacts / rid / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj[0].pop("bpb")
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_config_ff":
        ec = eval_config_for(cfg, arm)
        ec["ff"] = 1871
        wr(eval_config=ec)
    elif case == "bad_config_hybrid_layers":
        ec = eval_config_for(cfg, arm)
        ec["layer_types"] = ["full"] * 8
        wr(eval_config=ec)
    elif case == "bad_config_comparator_flag":
        arm, seed = COMPARATOR, 20270102
        rid = schema.run_id_for(arm, seed)
        loss = DEFAULT_LOSSES[(arm, seed)]
        ec = eval_config_for(cfg, arm)
        ec["modern_deltanet"] = True
        write_run(artifacts, arm, seed, loss, eval_config=ec)
    elif case == "bad_config_candidate_ttt":
        ec = eval_config_for(cfg, arm)
        ec["ttt"] = {"enabled": True}
        wr(eval_config=ec)
    elif case == "bad_config_speedrun":
        ec = eval_config_for(cfg, arm)
        ec["speedrun_tricks"] = True
        wr(eval_config=ec)
    elif case == "bad_corpus_sha":
        wr(run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000, "sha256": "0" * 64,
            "tokens": 500000000}})
    elif case == "bad_corpus_bytes":
        wr(run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 999999999,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000}})
    elif case == "bad_corpus_tokens":
        wr(run_overrides={"corpus": {
            "path": "/workspace/data/corpus_v6_shard_1gb.bin",
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 499999999}})
    elif case == "bad_corpus_path_missing":
        wr(run_overrides={"corpus": {
            "bytes": 1000000000,
            "sha256": cfg["corpus"]["shard_sha256"],
            "tokens": 500000000}})
    elif case == "bad_train_cmd_ff":
        cmd = train_cmd_for(cfg, arm, seed)
        wr(run_overrides={"cmd": set_flag(cmd, "--ff", "2048")})
    elif case == "bad_train_cmd_seed":
        cmd = train_cmd_for(cfg, arm, seed)
        wr(run_overrides={"cmd": set_flag(cmd, "--seed", "20270101")})
    elif case == "bad_train_cmd_steps":
        cmd = train_cmd_for(cfg, arm, seed)
        wr(run_overrides={"cmd": set_flag(cmd, "--steps", "3051")})
    elif case == "bad_train_cmd_lr":
        cmd = train_cmd_for(cfg, arm, seed)
        wr(run_overrides={"cmd": set_flag(cmd, "--lr", "0.0003")})
    elif case == "bad_train_cmd_extra_flag":
        cmd = train_cmd_for(cfg, arm, seed) + ["--max-tokens", "100"]
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_missing_cli":
        cmd = train_cmd_for(cfg, arm, seed)[:-len(cli)]
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_wrong_cli":
        cmd = train_cmd_for(cfg, arm, seed)[:-1] + ["--modern-block"]
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_duplicate_flag":
        cmd = train_cmd_for(cfg, arm, seed) + cli[:1]
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_comparator_candidate_flag":
        arm, seed = COMPARATOR, 20270102
        rid = schema.run_id_for(arm, seed)
        loss = DEFAULT_LOSSES[(arm, seed)]
        cmd = train_cmd_for(cfg, arm, seed) + ["--modern-deltanet"]
        write_run(artifacts, arm, seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_missing_no_checkpoint":
        cmd = train_cmd_for(cfg, arm, seed)
        cmd.remove("--no-checkpoint")
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_missing_sdpa":
        cmd = train_cmd_for(cfg, arm, seed)
        cmd.remove("--causal-sdpa")
        wr(run_overrides={"cmd": cmd})
    elif case == "bad_eval_cmd_windows":
        cmd = eval_cmd_for(cfg, arm, seed)
        wr(run_overrides={"eval_cmd": set_flag(cmd, "--windows", "16")})
    elif case == "bad_eval_cmd_device":
        cmd = eval_cmd_for(cfg, arm, seed)
        wr(run_overrides={"eval_cmd": set_flag(cmd, "--device", "cpu")})
    elif case == "bad_eval_cmd_checkpoint_other_run":
        cmd = eval_cmd_for(cfg, arm, seed)
        other = schema.run_id_for(COMPARATOR, seed)
        ws = cfg["runner"]["workspace"]
        wr(run_overrides={"eval_cmd": set_flag(
            cmd, "--checkpoint", f"{ws}/artifacts/{other}/ckpt")})
    elif case == "bad_eval_cmd_out_other":
        cmd = eval_cmd_for(cfg, arm, seed)
        other = schema.run_id_for(COMPARATOR, seed)
        ws = cfg["runner"]["workspace"]
        wr(run_overrides={"eval_cmd": set_flag(
            cmd, "--out", f"{ws}/artifacts/{other}/eval.json.tmp")})
    elif case == "bad_eval_cmd_extra_flag":
        cmd = eval_cmd_for(cfg, arm, seed) + ["--foo", "bar"]
        wr(run_overrides={"eval_cmd": cmd})
    elif case == "bad_eval_cmd_tokenizer":
        cmd = eval_cmd_for(cfg, arm, seed)
        wr(run_overrides={"eval_cmd": set_flag(
            cmd, "--tokenizer", "/workspace/data/other.json")})
    elif case == "bad_source_commit":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["commit"] = "0" * 40
        wr(run_overrides={"source": src_dict})
    elif case == "bad_source_branch":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["branch"] = "main"
        wr(run_overrides={"source": src_dict})
    elif case == "bad_source_worktree":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["worktree_name"] = "other_wt"
        wr(run_overrides={"source": src_dict})
    elif case == "bad_source_commit_field":
        wr(run_overrides={"source_commit": "0" * 40})
    elif case == "bad_family":
        wr(run_overrides={"family": "dense"})
    elif case == "bad_eval_loss_mismatch":
        wr(run_overrides={"eval_loss": loss + 0.001})
    elif case == "bad_model_field":
        model = copy.deepcopy(cfg["arms"][arm]["model"])
        model["ff"] = 1871
        wr(run_overrides={"model": model})
    elif case == "bad_cli_args_field":
        wr(run_overrides={"cli_args": []})
    elif case == "bad_expected_subset_field":
        subset = copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])
        subset["ff"] = 1871
        wr(run_overrides={"expected_config_subset": subset})
    elif case == "bad_arch_config_run":
        arch = eval_config_for(cfg, arm)
        arch["ff"] = 1871
        wr(run_overrides={"architecture_config": arch})
    elif case == "bad_config_matches_flag":
        wr(run_overrides={"config_matches_expected": False})
    elif case == "bad_config_sha256":
        wr(run_overrides={"config_sha256": "zz" * 32})
    elif case == "bad_config_sha256_lf":
        wr(run_overrides={"config_sha256_lf": "0" * 64})
    elif case == "bad_config_canonical_sha":
        wr(run_overrides={"config_canonical_sha256": "0" * 64})
    elif case == "bad_source_manifest_sha":
        wr(run_overrides={"source_manifest_sha256": "0" * 64})
    elif case == "bad_checkpoint_missing":
        wr(run_overrides={"checkpoint": None})
    elif case == "bad_checkpoint_step":
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["checkpoint"]["step"] = 3051
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_checkpoint_seen":
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["checkpoint"]["seen"] = 123
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_checkpoint_params":
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["checkpoint"]["params"] = EXPECTED_PARAMS[arm] + 1
        p.write_text(json.dumps(obj), encoding="utf-8")
    elif case == "bad_checkpoint_config_flag":
        p = artifacts / rid / "run.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        obj["checkpoint"]["config_matches_expected"] = False
        p.write_text(json.dumps(obj), encoding="utf-8")
    else:
        raise AssertionError(case)

    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems, f"case {case} should record problems"
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["conditions"]["all_6_runs_valid"] is False
    assert summary["aggregate"]["gate_pass"] is False
    assert summary["overall"]["no_data_runs"]
    assert summary["aggregate"]["n_runs_valid"] < 6


# ---------------------------------------------------------------------------
# Aggregate gate semantics
# ---------------------------------------------------------------------------

def test_aggregate_pass(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["harness"] == "modern_deltanet_confirmation"
    assert summary["round"] == "modern_deltanet_confirmation_v1"
    assert summary["name"] == "modern_deltanet_confirmation_63m_20261228"
    assert summary["seeds"] == SEEDS
    assert summary["comparator_arm"] == COMPARATOR
    assert summary["candidate_arm"] == CANDIDATE
    assert summary["config_validation"]["ok"] is True
    assert summary["config_validation"]["config_sha256_lf_match"] is True
    assert summary["config_validation"]["config_canonical_sha256_match"] is True
    assert summary["config_validation"]["source_manifest_sha256_match"] is True
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["overall"]["gate_pass"] is True
    assert summary["overall"]["conditions"] == {
        "config_valid": True,
        "all_6_runs_valid": True,
        "all_3_per_seed_deltas_negative": True,
        "mean_delta_lte_minus_0_01": True,
    }
    assert summary["overall"]["no_data_runs"] == []
    assert len(summary["runs"]) == 6
    assert all(r["valid"] and r["status"] == "VALID"
               for r in summary["runs"].values())
    assert set(summary["per_seed"]) == {str(s) for s in SEEDS}
    agg_out = summary["aggregate"]
    assert agg_out["n_runs_total"] == 6
    assert agg_out["n_runs_valid"] == 6
    assert agg_out["n_seeds"] == 3
    assert agg_out["n_seeds_valid"] == 3
    assert agg_out["per_seed_deltas_nats"] == pytest.approx(
        [-0.10, -0.11, -0.12])
    assert agg_out["mean_delta_nats"] == pytest.approx(-0.11)
    assert agg_out["min_delta_nats"] == pytest.approx(-0.12)
    assert agg_out["max_delta_nats"] == pytest.approx(-0.10)
    assert agg_out["sd_delta_nats"] == pytest.approx(0.01)
    assert agg_out["paired_effect_size_dz"] == pytest.approx(-11.0)
    assert agg_out["all_deltas_negative"] is True
    assert agg_out["mean_delta_lte_threshold"] is True
    assert agg_out["threshold_nats"] == pytest.approx(-0.01)
    assert agg_out["gate_pass"] is True
    assert agg_out["mean_comparator_eval_loss"] == pytest.approx(3.22)
    assert agg_out["mean_candidate_eval_loss"] == pytest.approx(3.11)
    assert agg_out["mean_wall_ratio_candidate_over_comparator"] == (
        pytest.approx(5500.0 / 3600.0))
    assert agg_out["mean_tok_s_ratio_candidate_over_comparator"] == (
        pytest.approx(3600.0 / 5500.0))
    assert agg_out["mean_peak_memory_ratio_candidate_over_comparator"] == (
        pytest.approx(16300.0 / 11000.0))
    cap = agg_out["capacity_match"]
    assert cap["all_runs_actual_params_match_expected"] is True
    assert cap["baseline_params"] == 63389184
    assert cap["comparator_params"] == 63027047
    assert cap["candidate_params"] == 63390761
    assert cap["comparator_delta_vs_dense_params"] == -362137
    assert cap["candidate_delta_vs_dense_params"] == 1577
    assert cap["paired_delta_params_candidate_minus_comparator"] == 363714
    assert cap["paired_delta_pct_vs_comparator"] == pytest.approx(
        363714 / 63027047 * 100.0)
    assert cap["comparator_within_tolerance"] is True
    assert cap["candidate_within_tolerance"] is True
    for seed in SEEDS:
        rec = summary["per_seed"][str(seed)]
        assert rec["status"] == "VALID"
        assert rec["both_runs_valid"] is True
        assert rec["delta_negative"] is True
        assert rec["delta_candidate_minus_comparator_nats"] == pytest.approx(
            -0.10 if seed == 20270102 else
            -0.11 if seed == 20270103 else -0.12)
        assert rec["params"][COMPARATOR] == 63027047
        assert rec["params"][CANDIDATE] == 63390761
    assert "not a release" in summary["no_claim"].lower()
    assert summary["caveats"]


def test_gate_fails_all_negative_but_mean_above_threshold(
        tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = {}
    deltas = [-0.004, -0.005, -0.006]
    for idx, seed in enumerate(SEEDS):
        losses[(COMPARATOR, seed)] = 3.20
        losses[(CANDIDATE, seed)] = 3.20 + deltas[idx]
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    cond = summary["overall"]["conditions"]
    assert cond["all_6_runs_valid"] is True
    assert cond["all_3_per_seed_deltas_negative"] is True
    assert cond["mean_delta_lte_minus_0_01"] is False
    assert summary["aggregate"]["all_deltas_negative"] is True
    assert summary["aggregate"]["mean_delta_lte_threshold"] is False
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(-0.005)


def test_gate_fails_one_nonnegative_delta(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = {}
    deltas = [-0.10, -0.10, 0.0]
    for idx, seed in enumerate(SEEDS):
        losses[(COMPARATOR, seed)] = 3.20
        losses[(CANDIDATE, seed)] = 3.20 + deltas[idx]
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    cond = summary["overall"]["conditions"]
    assert cond["all_6_runs_valid"] is True
    assert cond["all_3_per_seed_deltas_negative"] is False
    assert cond["mean_delta_lte_minus_0_01"] is True
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(-0.20 / 3)
    assert summary["per_seed"]["20270104"]["delta_negative"] is False


def test_gate_fails_positive_deltas(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = {}
    for idx, seed in enumerate(SEEDS):
        losses[(COMPARATOR, seed)] = 3.20
        losses[(CANDIDATE, seed)] = 3.20 + [0.01, 0.02, 0.03][idx]
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(0.02)
    assert summary["aggregate"]["all_deltas_negative"] is False
    assert summary["aggregate"]["mean_delta_lte_threshold"] is False


def test_gate_threshold_boundaries_exact(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    losses = {}
    # mean exactly -0.01, all strictly negative -> PASS.
    for idx, seed in enumerate(SEEDS):
        losses[(COMPARATOR, seed)] = 3.20
        losses[(CANDIDATE, seed)] = 3.20 + [-0.02, -0.005, -0.005][idx]
    write_all_valid(artifacts, losses)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(
        -0.01, abs=1e-12)
    assert summary["aggregate"]["mean_delta_lte_threshold"] is True
    assert summary["overall"]["verdict"] == "PASS"
    # Just above -0.01 -> FAIL.
    artifacts2 = tmp_path / "artifacts2"
    losses2 = dict(losses)
    losses2[(CANDIDATE, 20270104)] = 3.20 - 0.005 + 1e-6
    write_all_valid(artifacts2, losses2)
    summary2, problems2 = agg.aggregate(artifacts2, config_path=CONFIG_PATH)
    assert problems2 == []
    assert summary2["overall"]["verdict"] == "FAIL"
    # One delta exactly zero -> FAIL even if mean <= -0.01.
    artifacts3 = tmp_path / "artifacts3"
    losses3 = {}
    for idx, seed in enumerate(SEEDS):
        losses3[(COMPARATOR, seed)] = 3.20
        losses3[(CANDIDATE, seed)] = 3.20 + [-0.03, -0.02, 0.0][idx]
    write_all_valid(artifacts3, losses3)
    summary3, problems3 = agg.aggregate(artifacts3, config_path=CONFIG_PATH)
    assert problems3 == []
    assert summary3["overall"]["verdict"] == "FAIL"
    assert summary3["overall"]["conditions"][
        "all_3_per_seed_deltas_negative"] is False


def test_all_missing_runs_fail_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert len(problems) >= 12
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["integrity_ok"] is False
    assert summary["aggregate"]["mean_delta_nats"] is None
    assert summary["aggregate"]["n_runs_valid"] == 0


def test_invalid_config_fails_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    # Mutating an unvalidated field still changes the frozen canonical hash.
    bad_cfg = load_cfg()
    bad_cfg["purpose"] = bad_cfg["purpose"] + " tampered"
    cfg_path = tmp_path / "bad_config.json"
    cfg_path.write_text(json.dumps(bad_cfg, indent=2) + "\n",
                        encoding="utf-8")
    summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
    assert problems
    assert summary["config_validation"]["ok"] is False
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["gate_pass"] is False
    # Same parsed dict with different whitespace changes frozen LF hash.
    ws_cfg = tmp_path / "ws_config.json"
    ws_cfg.write_text(json.dumps(load_cfg()), encoding="utf-8")
    summary_ws, problems_ws = agg.aggregate(
        artifacts, config_path=ws_cfg)
    assert problems_ws
    assert summary_ws["overall"]["verdict"] == "NO-DATA"
    assert summary_ws["config_validation"][
        "config_canonical_sha256_match"] is True
    assert summary_ws["config_validation"][
        "config_sha256_lf_match"] is False
    # Changed decision threshold is rejected.
    thr_cfg = load_cfg()
    thr_cfg["decision"]["mean_delta_threshold_nats"] = -0.005
    thr_path = tmp_path / "thr_config.json"
    thr_path.write_text(json.dumps(thr_cfg), encoding="utf-8")
    summary2, problems2 = agg.aggregate(artifacts, config_path=thr_path)
    assert problems2
    assert summary2["overall"]["verdict"] == "NO-DATA"
    summary3, problems3 = agg.aggregate(
        artifacts, config_path=tmp_path / "nope.json")
    assert problems3
    assert summary3["overall"]["verdict"] == "NO-DATA"
    assert summary3["overall"]["gate_pass"] is False


def test_unequal_corpus_sha_fails_closed(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    write_run(artifacts, COMPARATOR, 20270102,
              DEFAULT_LOSSES[(COMPARATOR, 20270102)],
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
    losses = {}
    for seed in SEEDS:
        losses[(COMPARATOR, seed)] = 3.20
        losses[(CANDIDATE, seed)] = 3.00
    write_all_valid(artifacts, losses)
    shutil.rmtree(artifacts / schema.run_id_for(COMPARATOR, 20270103))
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["conditions"]["all_6_runs_valid"] is False


# ---------------------------------------------------------------------------
# CLI, runner commands, runner smoke/resume
# ---------------------------------------------------------------------------

def test_aggregate_cli_atomic_and_decision_reproduction(tmp_path: Path) -> None:
    script = REPO / "research" / "modern_deltanet_confirmation_aggregate.py"
    fail_losses = {}
    for idx, seed in enumerate(SEEDS):
        fail_losses[(COMPARATOR, seed)] = 3.20
        fail_losses[(CANDIDATE, seed)] = 3.20 + [-0.10, -0.10, 0.0][idx]
    for idx, (losses, expected, rc_expected) in enumerate([
        (DEFAULT_LOSSES, "PASS", 0),
        (fail_losses, "FAIL", 0),
    ]):
        artifacts = tmp_path / f"artifacts_{idx}"
        write_all_valid(artifacts, losses)
        out = tmp_path / f"summary_{idx}.json"
        out.write_text('{"stale": true}\n', encoding="utf-8")
        tmp_leftover = out.with_name(out.name + ".tmp")
        tmp_leftover.write_text("stale tmp", encoding="utf-8")
        res = subprocess.run(
            [sys.executable, str(script), "--artifacts", str(artifacts),
             "--out", str(out), "--config", str(CONFIG_PATH)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )
        assert res.returncode == rc_expected, res.stderr
        assert not tmp_leftover.exists()
        parsed = json.loads(out.read_text(encoding="utf-8"))
        assert parsed.get("stale") is None
        assert parsed["overall"]["verdict"] == expected
        assert parsed["integrity_ok"] is True
        cli_out = json.loads(res.stdout)
        assert cli_out["overall"]["verdict"] == expected
        assert cli_out["candidate_arm"] == CANDIDATE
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
    out_missing.write_text('{"stale": true}\n', encoding="utf-8")
    res_missing = subprocess.run(
        [sys.executable, str(script), "--artifacts", str(missing),
         "--out", str(out_missing), "--config", str(CONFIG_PATH)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert res_missing.returncode == 1
    parsed_missing = json.loads(out_missing.read_text(encoding="utf-8"))
    assert parsed_missing.get("stale") is None
    assert parsed_missing["overall"]["verdict"] == "NO-DATA"


def test_runner_commands_match_frozen_recipe(tmp_path: Path) -> None:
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
            assert cmd[cmd.index("--ff") + 1] == str(
                cfg["arms"][arm]["model"]["ff"])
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

    mod_cmd = runner.build_train_cmd(
        cfg, COMPARATOR, ws / "arms" / COMPARATOR,
        ws / "artifacts" / f"modern_s{SEEDS[0]}" / "ckpt", corpus, SEEDS[0])
    p3: list[str] = []
    schema._validate_train_cmd(
        mod_cmd + ["--modern-deltanet"], cfg, COMPARATOR, SEEDS[0], p3)
    assert p3
    md_cmd = runner.build_train_cmd(
        cfg, CANDIDATE, ws / "arms" / CANDIDATE,
        ws / "artifacts" / f"modern_deltanet_s{SEEDS[0]}" / "ckpt",
        corpus, SEEDS[0])
    p4: list[str] = []
    schema._validate_train_cmd(
        md_cmd[:-1], cfg, CANDIDATE, SEEDS[0], p4)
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
    assert raw_state_sum > unique_params  # tied tok/head double-counted raw
    assert meta == (3052, 400031744, unique_params)
    info = runner._checkpoint_info(path, log)
    assert info["step"] == 3052 and info["seen"] == 400031744
    assert info["params"] == unique_params


def _setup_fake_workspace(tmp_path: Path):
    cfg = load_cfg()
    cfg_path = tmp_path / "modern_deltanet_confirmation_config.json"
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
            arm = rid.rsplit("_s", 1)[0]
            seed = int(rid.rsplit("_s", 1)[1])
            arm_cfg = cfg["arms"][arm]
            entry = {
                "checkpoint": cmd[cmd.index("--checkpoint") + 1],
                "params": arm_cfg["expected_params"],
                "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
                "loss": DEFAULT_LOSSES[(arm, seed)],
                "ppl": math.exp(min(DEFAULT_LOSSES[(arm, seed)], 20.0)),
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

    def fake_checkpoint_info(path, logfile):
        rid = path.parent.parent.name
        arm = rid.rsplit("_s", 1)[0]
        if not path.is_file():
            return None
        return {
            "step": 3052, "seen": 400031744,
            "params": cfg["arms"][arm]["expected_params"],
            "config": copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"]),
            "config_matches_expected": True,
        }

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms",
                        lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-28T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", fake_checkpoint_info)

    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 0
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert status["completed_runs"] == [
        schema.run_id_for(arm, seed) for seed in SEEDS for arm in ARMS]
    assert not status["failed"]
    assert len(commands) == 12  # 6 train + 6 eval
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
                [s for s in SEEDS].index(seed) * 2 + ARMS.index(arm) + 1)
    summary, problems = agg.aggregate(artifacts, config_path=cfg_path)
    assert problems == []
    assert summary["overall"]["verdict"] == "PASS"


def test_runner_skip_valid_requires_matching_checkpoint(tmp_path: Path,
                                                       monkeypatch) -> None:
    cfg, cfg_path, wt = _setup_fake_workspace(tmp_path)
    artifacts = wt / "artifacts"
    write_all_valid(artifacts)
    # Create dummy checkpoint files for all runs.
    for seed in SEEDS:
        for arm in ARMS:
            ck = artifacts / schema.run_id_for(arm, seed) / "ckpt"
            ck.mkdir(parents=True, exist_ok=True)
            (ck / "model.pt").write_bytes(b"dummy")

    def good_info(path, logfile):
        if not path.is_file():
            return None
        rid = path.parent.parent.name
        arm = rid.rsplit("_s", 1)[0]
        return {
            "step": 3052, "seen": 400031744,
            "params": cfg["arms"][arm]["expected_params"],
            "config": copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"]),
            "config_matches_expected": True,
        }

    called = []

    def fake_run_logged(*a, **k):
        called.append(1)
        return 1, [], {}

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms", lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-28T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", good_info)
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)
    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 0
    assert called == []
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert len(status["completed_runs"]) == 6

    # If a checkpoint is missing, that run is NOT skipped and is retried.
    called.clear()
    (artifacts / schema.run_id_for(COMPARATOR, SEEDS[1]) / "ckpt" /
     "model.pt").unlink()
    rc2 = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc2 == 2  # fake train fails for the one non-skipped run
    # max_run_attempts=2 technical retries with identical flags.
    assert len(called) == 2
    status2 = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status2["state"] == "failed"
    assert schema.run_id_for(COMPARATOR, SEEDS[1]) in status2["failed"]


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
                "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
                "loss": DEFAULT_LOSSES[(arm, seed)],
                "ppl": math.exp(min(DEFAULT_LOSSES[(arm, seed)], 20.0)),
                "bpb": 1.10 if arm == CANDIDATE else 1.20,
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
            "config": copy.deepcopy(
                cfg["arms"][arm]["expected_config_subset"]),
            "config_matches_expected": True,
        }

    monkeypatch.setattr(runner, "verify_bundle_pins", lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms", lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard", lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus", lambda path, cfg_, log: {
        "bytes": 1000000000, "tokens": 500000000,
        "min_id": 0, "max_id": 8191, "out_of_vocab": 0,
        "sha256": cfg["corpus"]["shard_sha256"],
        "verified_utc": "2026-12-28T00:00:00Z",
    })
    monkeypatch.setattr(runner, "run_logged", fake_run_logged)
    monkeypatch.setattr(runner, "_checkpoint_info", fake_checkpoint_info)
    monkeypatch.setattr(runner.time, "sleep", lambda *_: None)

    rc = runner.main(["--config", str(cfg_path), "--workspace", str(wt)])
    assert rc == 2
    status = json.loads((wt / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "failed"
    assert invalid_rid in status["failed"]
    assert status["final_validation_problems"]
    problems_text = " ".join(status["final_validation_problems"])
    if case == "peak_gpu_null":
        assert status["failed"][invalid_rid]["stage"] == "final_validation"
        assert "peak_gpu_memory_mib" in problems_text
    else:
        assert status["failed"][invalid_rid]["stage"] == "eval"
        assert not (wt / "artifacts" / invalid_rid / "eval.json").exists()
        assert not (wt / "artifacts" / invalid_rid / "run.json").exists()
    pod_summary = json.loads(
        (wt / "artifacts" / "pod_summary.json").read_text(encoding="utf-8"))
    assert pod_summary["final_validation_problems"]
    assert invalid_rid in pod_summary["failed"]


# ---------------------------------------------------------------------------
# Watcher tests
# ---------------------------------------------------------------------------

def test_watcher_defaults_args_and_tar_command(tmp_path: Path,
                                               monkeypatch) -> None:
    args = watch.parse_args([])
    assert Path(args.pod_info).name == "lium_moderndeltanet_conf.json"
    assert args.out_dir == ""
    assert args.remote_root == "/workspace/moderndeltanet_conf"
    assert args.remote_tar == (
        "/workspace/moderndeltanet_conf_results.tar.gz")
    assert args.poll_seconds == 60.0
    assert args.timeout_hours == 11.0
    assert Path(args.config).name == (
        "modern_deltanet_confirmation_config.json")
    assert Path(args.aggregate_script).name == (
        "modern_deltanet_confirmation_aggregate.py")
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

    monkeypatch.setenv("MODERNDELTANET_CONF_POLL_SECONDS", "7")
    monkeypatch.setenv("MODERNDELTANET_CONF_TIMEOUT_HOURS", "3.5")
    monkeypatch.setenv("MODERNDELTANET_CONF_REMOTE_ROOT",
                       "/workspace/envroot")
    env_args = watch.parse_args([])
    assert env_args.poll_seconds == 7.0
    assert env_args.timeout_hours == 3.5
    assert env_args.remote_root == "/workspace/envroot"

    cmd = watch.build_remote_tar_command(args.remote_root, args.remote_tar)
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
    assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < \
        cmd.index("-C")
    assert "artifacts status.json runner.out driver.pid" in cmd
    assert "research/modern_deltanet_confirmation_config.json" in cmd
    assert "research/modern_deltanet_confirmation_runner.py" in cmd
    assert "research/modern_deltanet_confirmation_schema.py" in cmd
    assert "research/modern_deltanet_confirmation_aggregate.py" in cmd
    assert "research/modern_deltanet_confirmation_watch.py" in cmd
    assert "research/arch2_confirmation_schema.py" in cmd
    assert "pins.json" in cmd
    diag_cmd = watch.build_diagnostics_tar_command(
        args.remote_root, "/workspace/diag.tar.gz")
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in diag_cmd
    assert diag_cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < \
        diag_cmd.index("-C")
    assert "--ignore-failed-read" in diag_cmd
    assert "artifacts status.json runner.out driver.pid" in diag_cmd
    assert "pins.json" in diag_cmd
    req = watch.build_remote_required_files_command(args.remote_root)
    for rid in watch.EXPECTED_RUN_IDS:
        for fname in ("run.json", "eval.json", "ckpt/model.pt",
                      "train_console.log", "eval_console.log"):
            assert f"artifacts/{rid}/{fname}" in req
    assert "artifacts/pod_summary.json" in req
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
    # Subprocess with cp1254 stdout must not crash printing non-cp1254 chars.
    code = (
        "import sys; sys.path.insert(0, r'%s'); "
        "from research import modern_deltanet_confirmation_watch as w; "
        "w.safe_print('state=done \\u2713 \\u2022')"
    ) % str(REPO)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1254"
    env["PYTHONPATH"] = str(REPO)
    res = subprocess.run([sys.executable, "-c", code], env=env,
                         capture_output=True, timeout=60)
    assert res.returncode == 0, res.stderr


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
                (d / "train_console.log").write_text("train log\n",
                                                     encoding="utf-8")
                (d / "eval_console.log").write_text("eval log\n",
                                                    encoding="utf-8")
        (root / "status.json").write_text(json.dumps({
            "state": "done", "completed_runs": [
                schema.run_id_for(arm, seed)
                for seed in SEEDS for arm in ARMS],
        }), encoding="utf-8")
        (artifacts / "pod_summary.json").write_text(json.dumps({
            "harness": schema.EXPECTED_HARNESS,
            "completed_runs": [
                schema.run_id_for(arm, seed)
                for seed in SEEDS for arm in ARMS],
            "failed": {},
        }), encoding="utf-8")
        (root / "pins.json").write_text("{}", encoding="utf-8")
        for rel in (
                f"research/{watch.CONFIG_FILENAME}",
                f"research/{watch.RUNNER_FILENAME}",
                f"research/{watch.SCHEMA_FILENAME}",
                f"research/{watch.AGGREGATE_FILENAME}",
                f"research/{watch.WATCH_FILENAME}",
                f"research/{watch.SHARED_SCHEMA_FILENAME}"):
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


def _fake_watcher_run_factory(tmp_path: Path, scenario: str):
    global VALID_ARTIFACT_TAR
    if VALID_ARTIFACT_TAR is None:
        VALID_ARTIFACT_TAR = _valid_artifact_tar_bytes()
    calls: list[list[str]] = []
    state = {"pod_remove_calls": 0, "aggregate_calls": 0,
             "diag_calls": 0, "required_checks": 0, "rm_rc": 1,
             "rm_commands": []}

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
                        "total_runs": 6,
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
                        "MISSING:artifacts/modern_s20270102/ckpt/model.pt\n")
                return completed(cmd, 0, "")
            if "tar -czf" in remote:
                if scenario == "tar_timeout":
                    raise subprocess.TimeoutExpired(cmd, timeout)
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
                # remove one eval file so local validation fails
                (artifacts / schema.run_id_for(CANDIDATE, SEEDS[1]) /
                 "eval.json").unlink()
                for seed in SEEDS:
                    for arm in ARMS:
                        d = artifacts / schema.run_id_for(arm, seed)
                        (d / "train_console.log").write_text(
                            "log\n", encoding="utf-8")
                        (d / "eval_console.log").write_text(
                            "log\n", encoding="utf-8")
                (root / "status.json").write_text("{}", encoding="utf-8")
                (artifacts / "pod_summary.json").write_text(
                    "{}", encoding="utf-8")
                (root / "pins.json").write_text("{}", encoding="utf-8")
                with tarfile.open(local, "w:gz") as tf:
                    for p in sorted(root.rglob("*")):
                        if p.is_file():
                            tf.add(p, arcname=p.relative_to(root).as_posix())
                return completed(cmd, 0, "")
            local.write_bytes(VALID_ARTIFACT_TAR)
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
                        "Pods (1 active)\natomzero-watch-\ntest  running "
                        "1.2.3.4\n", "")
                if scenario == "ps_dict_not_list":
                    return completed(cmd, 0, json.dumps({"pods": []}), "")
                if scenario == "ps_timeout":
                    raise subprocess.TimeoutExpired(cmd, timeout)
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
                if scenario == "removal_unverified":
                    return completed(cmd, 1, "", "failed to remove")
                return completed(
                    cmd, 1, "Removed 1 pod(s): huid-watch-test", "")
            return completed(cmd, 0, "")
        if any(str(x).endswith(
                "modern_deltanet_confirmation_aggregate.py") for x in cmd):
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
                summary["problems"] = problems or ["missing run"]
                summary["overall"] = {"verdict": "NO-DATA",
                                      "gate_pass": False}
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 1, json.dumps(summary), "no-data")
            if scenario == "summary_bad_identity":
                summary["name"] = "other_name"
                summary["config_sha256"] = "0" * 64
                summary["seeds"] = [1, 2, 3]
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 0, "{}")
            if scenario == "summary_integrity_false":
                summary["integrity_ok"] = False
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 0, "{}")
            if scenario == "summary_inconsistent_pass":
                summary["overall"]["gate_pass"] = False
                out_path.write_text(json.dumps(summary), encoding="utf-8")
                return completed(cmd, 0, "{}")
            if scenario == "summary_fail_verdict":
                summary["overall"]["verdict"] = "FAIL"
                summary["overall"]["gate_pass"] = False
                summary["overall"]["conditions"][
                    "mean_delta_lte_minus_0_01"] = False
                summary["aggregate"]["gate_pass"] = False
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
        (out_dir / "moderndeltanet_conf_watch_done.json").write_text(
            json.dumps({"stale": "done"}), encoding="utf-8")
        (out_dir / "moderndeltanet_conf_watch_failed.json").write_text(
            json.dumps({"stale": "failed"}), encoding="utf-8")
        (out_dir / "moderndeltanet_conf_summary.json").write_text(
            json.dumps({"stale": "summary"}), encoding="utf-8")
        (out_dir / "moderndeltanet_conf_aggregate.log").write_text(
            "stale log", encoding="utf-8")
        (out_dir / "moderndeltanet_conf_artifacts_manifest.json").write_text(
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
            "modern_deltanet_confirmation_aggregate.py"),
        "--poll-seconds", "0.01",
        "--timeout-hours", "1",
    ]
    if extra_args:
        argv += extra_args
    rc = watch.main(argv)
    return rc, out_dir, calls, state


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
        (out_dir / "moderndeltanet_conf_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done["pod_id"] == "pod1"
    assert done["pod_huid"] == "huid-watch-test"
    assert done["harness"] == "modern_deltanet_confirmation"
    assert done["seeds"] == SEEDS
    assert done["summary_overall"]["verdict"] == "PASS"
    assert done["summary_config_sha256"] == hashlib.sha256(
        CONFIG_PATH.read_bytes()).hexdigest()
    assert done["summary_config_sha256_lf"] == (
        schema.EXPECTED_CONFIG_LF_SHA256)
    assert done["summary_source_manifest_sha256"] == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    assert done["aggregate_rc"] == 0
    assert done["pod_removed_attempted"] is True
    assert done["pod_removed_verified"] is True
    assert done["excluded_patterns"] == ["artifacts/*/ckpt/model*.pt"]
    assert not (out_dir / "moderndeltanet_conf_watch_failed.json").exists()
    summary = json.loads(
        (out_dir / "moderndeltanet_conf_summary.json")
        .read_text(encoding="utf-8"))
    assert summary["overall"]["verdict"] == "PASS"
    assert summary.get("stale") is None
    manifest = json.loads(
        (out_dir / "moderndeltanet_conf_artifacts_manifest.json")
        .read_text(encoding="utf-8"))
    assert manifest["count"] == len(manifest["files"]) > 0
    assert manifest["excluded_patterns"] == ["artifacts/*/ckpt/model*.pt"]
    paths = {f["path"] for f in manifest["files"]}
    assert not any(p.endswith("model.pt") for p in paths)
    assert any(p.endswith("run.json") for p in paths)
    assert any(p.endswith("eval.json") for p in paths)
    assert all(f["bytes"] >= 0 and len(f["sha256"]) == 64
               for f in manifest["files"])
    assert (out_dir / "moderndeltanet_conf_aggregate.log").is_file()
    assert (out_dir / "moderndeltanet_conf_watch.log").is_file()

    # Valid aggregate FAIL is still a successful watcher completion (rc 0).
    rc2, out_dir2, _c2, state2 = _run_watcher_scenario(
        tmp_path / "fail_verdict", monkeypatch, "summary_fail_verdict",
        stale=True)
    assert rc2 == 0
    assert state2["pod_remove_calls"] >= 1
    done2 = json.loads(
        (out_dir2 / "moderndeltanet_conf_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done2["summary_overall"]["verdict"] == "FAIL"


def test_watcher_runner_failed_collects_and_destroys(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "runner_failed", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert state["diag_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "runner_failed"
    assert failed["pod_removed_verified"] is True
    assert "stale" not in failed


def test_watcher_driver_stopped_incomplete_collects_destroys(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "driver_stopped_incomplete", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert state["diag_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "driver_stopped_incomplete"
    assert failed["pod_removed_verified"] is True


def test_watcher_watch_timeout_removes_pod(tmp_path: Path,
                                           monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "watch_timeout", stale=True,
        extra_args=["--timeout-hours", "0.00001"])
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "watch_timeout"


def test_watcher_remote_missing_required_files_fails_closed(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "remote_missing", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert state["aggregate_calls"] == 0
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "remote_required_files_missing"
    assert "artifacts/modern_s20270102/ckpt/model.pt" in failed["detail"]


def test_watcher_artifacts_invalid_fails_closed(tmp_path: Path,
                                                monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "artifacts_invalid", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert state["aggregate_calls"] == 0
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "artifacts_invalid"
    assert failed["pod_removed_verified"] is True


@pytest.mark.parametrize("scenario,reason", [
    ("tar_timeout", "remote_tar_timeout"),
    ("scp_timeout", "scp_timeout"),
    ("scp_failed", "scp_failed"),
])
def test_watcher_tar_scp_failures_write_failed_and_remove_pod(
        tmp_path: Path, monkeypatch, scenario: str, reason: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario, stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == reason


def test_watcher_aggregate_timeout_and_error_no_done(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "aggregate_timeout", stale=True)
    assert rc == 1
    assert state["aggregate_calls"] == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "aggregate_timeout"
    assert failed["aggregate_rc"] is None

    rc2, out_dir2, _c2, state2 = _run_watcher_scenario(
        tmp_path / "agg_error", monkeypatch, "aggregate_error", stale=True)
    assert rc2 == 1
    assert state2["pod_remove_calls"] >= 1
    assert not (out_dir2 / "moderndeltanet_conf_watch_done.json").exists()
    failed2 = json.loads(
        (out_dir2 / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed2["reason"] == "aggregate_error"


def test_watcher_aggregate_rc1_and_stale_summary_fail_closed(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "aggregate_rc1", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "aggregate_failed"
    assert failed["aggregate_rc"] == 1

    rc2, out_dir2, _c2, _s2 = _run_watcher_scenario(
        tmp_path / "stale", monkeypatch, "stale_no_write", stale=True)
    assert rc2 == 1
    assert not (out_dir2 / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir2 / "moderndeltanet_conf_summary.json").exists()
    failed2 = json.loads(
        (out_dir2 / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed2["reason"] == "summary_missing"


@pytest.mark.parametrize("scenario", [
    "summary_bad_identity", "summary_integrity_false",
    "summary_inconsistent_pass"])
def test_watcher_rejects_invalid_summary_identity_integrity_verdict(
        tmp_path: Path, monkeypatch, scenario: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario, stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "summary_invalid"
    assert failed["problems"]


def test_watcher_removal_unverified_fails_closed(tmp_path: Path,
                                                 monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "removal_unverified", stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "pod_removal_unverified"
    assert failed["pod_removed_verified"] is False


def test_watcher_load_info_single_pod_shapes_and_validation(
        tmp_path: Path) -> None:
    pod = {
        "id": "pod1", "huid": "huid-1",
        "name": "atomzero-moderndeltanetconf",
        "ip": "1.2.3.4", "ports": {"22": 2222},
    }
    expected = ("1.2.3.4", 2222, "pod1",
                "atomzero-moderndeltanetconf", "huid-1")
    for idx, obj in enumerate([
            pod, {"pod": pod}, [pod], {"pod": dict(pod, ports={"22": {}})},
            [dict(pod, ports={"22": {"host": 2200}})] ]):
        p = tmp_path / f"info_{idx}.json"
        p.write_text(json.dumps(obj), encoding="utf-8")
        if idx == 3:
            with pytest.raises(ValueError):
                watch.load_info(p)
        else:
            got = watch.load_info(p)
            if idx == 4:
                assert got[:4] == ("1.2.3.4", 2200, "pod1",
                                   "atomzero-moderndeltanetconf")
                assert got[4] == "huid-1"
            else:
                assert got == expected

    bad_shapes = [
        [pod, dict(pod, id="pod2", huid="huid-2")],
        [],
        {},
        {"pod": "not-an-object"},
        {"pod": {k: v for k, v in pod.items() if k != "huid"}},
        {k: v for k, v in pod.items() if k != "id"},
        {k: v for k, v in pod.items() if k != "name"},
        {k: v for k, v in pod.items() if k != "ip"},
        {k: v for k, v in pod.items() if k != "ports"},
        dict(pod, ports={"80": 2222}),
        dict(pod, ports={"22": True}),
        dict(pod, ports={"22": 0}),
    ]
    for idx, obj in enumerate(bad_shapes):
        p = tmp_path / f"bad_{idx}.json"
        p.write_text(json.dumps(obj), encoding="utf-8")
        with pytest.raises(ValueError):
            watch.load_info(p)
    multi = tmp_path / "multi.json"
    multi.write_text(json.dumps([pod, dict(pod, id="pod2")]),
                     encoding="utf-8")
    with pytest.raises(ValueError, match="exactly 1"):
        watch.load_info(multi)


def test_watcher_pod_status_json_fail_closed_and_exact_identity(
        monkeypatch) -> None:
    assert watch.parse_pods_json("[]") == []
    rec = {"id": "pod1", "huid": "huid-1", "name": "atomzero-watch-test"}
    assert watch.parse_pods_json(json.dumps([rec])) == [rec]
    for bad in ["", "  ", "No active pods\n",
                "atomzero-moderndeltanetconf\nrest  running\n",
                json.dumps({"pods": []}), json.dumps([{"id": "pod1"}]),
                json.dumps(["not-an-object"])]:
        with pytest.raises(Exception):
            watch.parse_pods_json(bad)

    assert watch.pod_absent_from_ps(
        [], "atomzero-watch-test", "pod1", "huid-watch-test") is True
    # Exact identity matching only; a longer similar name is a different pod.
    assert watch.pod_absent_from_ps(
        [{"id": "other-id", "huid": "other-huid",
          "name": "atomzero-watch-test-other"}],
        "atomzero-watch-test", "pod1", "huid-watch-test") is True
    for field, value in (("id", "pod1"), ("huid", "huid-watch-test"),
                         ("name", "atomzero-watch-test")):
        other = {"id": "other-id", "huid": "other-huid",
                 "name": "other-name"}
        other[field] = value
        assert watch.pod_absent_from_ps(
            [other], "atomzero-watch-test", "pod1",
            "huid-watch-test") is False
    assert watch.pod_absent_from_ps(
        None, "atomzero-watch-test", "pod1", "huid-watch-test") is False
    assert watch.pod_absent_from_ps(
        [{"id": "pod1"}], "atomzero-watch-test", "pod1",
        "huid-watch-test") is False
    assert watch.pod_absent_from_ps(
        [rec], "", "pod1", "huid-watch-test") is False

    def completed(cmd, rc=0, out="", err=""):
        return subprocess.CompletedProcess(cmd, rc, out, err)

    cases = [
        completed(["lium", "ps", "--json"], 1, "[]", "error"),
        completed(["lium", "ps", "--json"], 0, "", ""),
        completed(["lium", "ps", "--json"], 0, "Error: ...\n", ""),
        completed(["lium", "ps", "--json"], 0,
                  "atomzero-moderndeltanetconf\nrest\n", ""),
        completed(["lium", "ps", "--json"], 0, json.dumps({"pods": []}), ""),
        completed(["lium", "ps", "--json"], 0, json.dumps([{"id": "x"}]), ""),
    ]
    for result in cases:
        monkeypatch.setattr(
            watch, "run", lambda *a, _r=result, **k: _r)
        pods, diag = watch.pod_status("lium")
        assert pods is None
        assert diag
    monkeypatch.setattr(
        watch, "run",
        lambda *a, **k: completed(["lium", "ps", "--json"], 0, "[]", ""))
    pods, _diag = watch.pod_status("lium")
    assert pods == []
    monkeypatch.setattr(
        watch, "run",
        lambda *a, **k: (_ for _ in ()).throw(
            subprocess.TimeoutExpired(cmd=["lium", "ps", "--json"],
                                      timeout=30)))
    pods, diag = watch.pod_status("lium")
    assert pods is None and "timeout" in diag


def test_watcher_corrupt_or_multi_pod_info_returns_2(tmp_path: Path) -> None:
    pod = {"id": "pod1", "huid": "huid-watch-test", "ip": "1.2.3.4",
           "ports": {"22": 2222}, "name": "atomzero-watch-test"}
    contents = [
        "{broken",
        json.dumps([pod, dict(pod, id="pod2", huid="huid-2")]),
        "[]",
        json.dumps({k: v for k, v in pod.items() if k != "huid"}),
    ]
    for idx, content in enumerate(contents):
        case_dir = tmp_path / f"case_{idx}"
        out_dir = case_dir / "out"
        out_dir.mkdir(parents=True)
        pod_info = case_dir / "pod.json"
        pod_info.write_text(content, encoding="utf-8")
        (out_dir / "moderndeltanet_conf_watch_done.json").write_text(
            "{}", encoding="utf-8")
        rc = watch.main([
            "--pod-info", str(pod_info),
            "--out-dir", str(out_dir),
            "--config", str(CONFIG_PATH),
        ])
        assert rc == 2
        assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
        failed = json.loads(
            (out_dir / "moderndeltanet_conf_watch_failed.json")
            .read_text(encoding="utf-8"))
        assert failed["reason"] == "pod_info_invalid"
        assert failed["detail"]


@pytest.mark.parametrize("scenario", [
    "removal_unverified", "ps_rc_nonzero", "ps_empty", "ps_malformed",
    "ps_folded_text", "ps_dict_not_list", "ps_timeout", "ps_bad_record",
    "ps_still_id", "ps_still_huid", "ps_still_name",
])
def test_watcher_removal_verification_fails_closed_matrix(
        tmp_path: Path, monkeypatch, scenario: str) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, scenario, stale=True)
    assert rc == 1
    assert state["pod_remove_calls"] >= 1
    assert state["rm_commands"]
    for rm_cmd in state["rm_commands"]:
        assert "--name-only" in rm_cmd and "-y" in rm_cmd
        assert "huid-watch-test" in rm_cmd
    assert state["aggregate_calls"] == 0
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    assert not (out_dir / "moderndeltanet_conf_summary.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "pod_removal_unverified"
    assert failed["pod_removed_attempted"] is True
    assert failed["pod_removed_verified"] is False
    ps_cmds = [c for c in calls if c[:2] == ["lium", "ps"]]
    assert ps_cmds and all("--json" in c for c in ps_cmds)


def test_watcher_removal_verified_with_other_pods_exact_identity(
        tmp_path: Path, monkeypatch) -> None:
    rc, out_dir, calls, state = _run_watcher_scenario(
        tmp_path, monkeypatch, "ps_other_pods_only", stale=True)
    assert rc == 0
    assert state["pod_remove_calls"] >= 1
    assert state["aggregate_calls"] == 1
    done = json.loads(
        (out_dir / "moderndeltanet_conf_watch_done.json")
        .read_text(encoding="utf-8"))
    assert done["pod_removed_verified"] is True
    assert done["pod_huid"] == "huid-watch-test"
    assert not (out_dir / "moderndeltanet_conf_watch_failed.json").exists()


def test_watcher_safe_extract_tar_rejects_unsafe_members(
        tmp_path: Path) -> None:
    def make_tar(name: str, members: list[tuple[tarfile.TarInfo, bytes | None]]
                 ) -> Path:
        path = tmp_path / f"{name}.tar.gz"
        with tarfile.open(path, "w:gz") as tf:
            for info, data in members:
                if info.isreg():
                    info.size = len(data or b"")
                    tf.addfile(info, io.BytesIO(data or b""))
                else:
                    tf.addfile(info)
        return path

    def reg(name: str, data: bytes = b"ok\n") -> tarfile.TarInfo:
        info = tarfile.TarInfo(name)
        info.size = len(data)
        return info

    dir_info = tarfile.TarInfo("dir")
    dir_info.type = tarfile.DIRTYPE
    good_tar = make_tar("good", [
        (dir_info, None),
        (reg("dir/file.txt"), b"hello\n"),
    ])
    dest = tmp_path / "good_dest"
    files = watch.safe_extract_tar(good_tar, dest)
    assert [p.relative_to(dest).as_posix() for p in files] == [
        "dir/file.txt"]
    assert (dest / "dir" / "file.txt").read_bytes() == b"hello\n"

    sym = tarfile.TarInfo("link")
    sym.type = tarfile.SYMTYPE
    sym.linkname = "../escape.txt"
    hard = tarfile.TarInfo("hard")
    hard.type = tarfile.LNKTYPE
    hard.linkname = "ok.txt"
    dev = tarfile.TarInfo("dev")
    dev.type = tarfile.CHRTYPE
    dev.devmajor = 1
    dev.devminor = 3
    unsafe_tars = [
        ("traversal", [(reg("../escape.txt"), b"bad")]),
        ("backslash_traversal", [(reg("..\\escape.txt"), b"bad")]),
        ("absolute", [(reg("/abs.txt"), b"bad")]),
        ("drive", [(reg("C:/abs.txt"), b"bad")]),
        ("symlink", [(reg("ok.txt"), b"ok"), (sym, None)]),
        ("hardlink", [(reg("ok.txt"), b"ok"), (hard, None)]),
        ("device", [(dev, None)]),
    ]
    for name, members in unsafe_tars:
        bad_tar = make_tar(name, members)
        bad_dest = tmp_path / f"dest_{name}"
        with pytest.raises(ValueError):
            watch.safe_extract_tar(bad_tar, bad_dest)
        assert not (tmp_path / "escape.txt").exists()
        assert not (tmp_path / "abs.txt").exists()
        assert not any(p.is_symlink() for p in bad_dest.rglob("*")) \
            if bad_dest.exists() else True


def test_watcher_missing_pod_info_returns_2(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    (out_dir / "moderndeltanet_conf_watch_done.json").write_text(
        "{}", encoding="utf-8")
    rc = watch.main([
        "--pod-info", str(tmp_path / "nope.json"),
        "--out-dir", str(out_dir),
        "--config", str(CONFIG_PATH),
    ])
    assert rc == 2
    assert not (out_dir / "moderndeltanet_conf_watch_done.json").exists()
    failed = json.loads(
        (out_dir / "moderndeltanet_conf_watch_failed.json")
        .read_text(encoding="utf-8"))
    assert failed["reason"] == "pod_info_missing"


def test_summary_problems_rejects_tampering(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATH)
    assert problems == []
    assert watch.summary_problems(summary, CONFIG_PATH) == []
    for mutate in [
        lambda s: s.__setitem__("harness", "other"),
        lambda s: s.__setitem__("round", "other"),
        lambda s: s.__setitem__("name", "other"),
        lambda s: s.__setitem__("seeds", [1, 2, 3]),
        lambda s: s.__setitem__("comparator_arm", "dense"),
        lambda s: s.__setitem__("candidate_arm", "dense"),
        lambda s: s.__setitem__("config_sha256", "0" * 64),
        lambda s: s.__setitem__("config_sha256_lf", "0" * 64),
        lambda s: s.__setitem__("config_canonical_sha256", "0" * 64),
        lambda s: s.__setitem__("source_manifest_sha256", "0" * 64),
        lambda s: s.__setitem__("integrity_ok", False),
        lambda s: s.__setitem__("problems", ["x"]),
        lambda s: s["overall"].__setitem__("verdict", "NO-DATA"),
        lambda s: s["overall"].__setitem__("gate_pass", False),
        lambda s: s["aggregate"].__setitem__("gate_pass", False),
        lambda s: s["overall"]["conditions"].__setitem__(
            "all_6_runs_valid", False),
        lambda s: s["runs"].pop(next(iter(s["runs"]))),
        lambda s: s["per_seed"].pop("20270102"),
    ]:
        mutated = copy.deepcopy(summary)
        mutate(mutated)
        assert watch.summary_problems(mutated, CONFIG_PATH), mutated.get("name")


# ---------------------------------------------------------------------------
# Bundle builder and isolated preflight/import closure
# ---------------------------------------------------------------------------

def test_bundle_builder_produces_frozen_deterministic_pins(
        tmp_path: Path) -> None:
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle.build_bundle(
        CONFIG_PATH, tmp_path / "bundle", tmp_path / "bundle.tar",
        None, REPO, None)
    result2 = bundle.build_bundle(
        CONFIG_PATH, tmp_path / "bundle2", tmp_path / "bundle2.tar",
        None, REPO, None)
    assert result["harness"] == "modern_deltanet_confirmation"
    assert result["name"] == cfg["name"]
    assert result["seeds"] == SEEDS
    assert result["round"] == cfg["round"]
    assert result["base_commit"] == cfg["base_commit"]
    assert result["tar_bytes"] > 0
    assert result["tar_bytes"] == result2["tar_bytes"]
    assert result["tar_sha256"] == result2["tar_sha256"]
    pins = json.loads(Path(result["pins_path"]).read_text(encoding="utf-8"))
    assert pins["harness"] == "modern_deltanet_confirmation"
    assert pins["name"] == cfg["name"]
    assert pins["seeds"] == SEEDS
    assert pins["round"] == cfg["round"]
    assert pins["arms"] == ARMS
    assert pins["config_sha256"] == result["config_sha256"]
    assert pins["config_sha256_lf"] == schema.EXPECTED_CONFIG_LF_SHA256
    assert pins["config_canonical_sha256"] == (
        schema.EXPECTED_CONFIG_CANONICAL_SHA256)
    assert pins["source_manifest_sha256"] == (
        schema.EXPECTED_SOURCE_MANIFEST_SHA256)
    bundle_dir = tmp_path / "bundle"
    assert pins["config_sha256"] == hashlib.sha256(
        (bundle_dir / "research" /
         "modern_deltanet_confirmation_config.json").read_bytes()).hexdigest()
    for rel in (
            "research/modern_deltanet_confirmation_config.json",
            "research/modern_deltanet_confirmation_runner.py",
            "research/modern_deltanet_confirmation_schema.py",
            "research/modern_deltanet_confirmation_aggregate.py",
            "research/modern_deltanet_confirmation_watch.py",
            "research/arch2_confirmation_schema.py",
            "data/chat_en_bpe8k.json",
            "start_moderndeltanetconf.sh",
            "status_moderndeltanetconf.py",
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
    # Pins cover every bundle file except pins.json itself and match the
    # frozen source manifest blob/SHA pins.
    pinned_paths = {pin["path"] for pin in pins["files"]}
    actual_paths = {p.relative_to(bundle_dir).as_posix()
                    for p in bundle_dir.rglob("*") if p.is_file()}
    assert pinned_paths == actual_paths - {"pins.json"}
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
        "modern_deltanet_confirmation_config.json",
        log)
    assert problems == []
    start = (bundle_dir / "start_moderndeltanetconf.sh").read_text(
        encoding="utf-8")
    assert cfg["runner"]["workspace"] in start
    assert "modern_deltanet_confirmation_config.json" in start
    assert "modern_deltanet_confirmation_runner.py" in start
    with tarfile.open(result["tar_path"], "r:gz") as tf:
        names = set(tf.getnames())
    assert "research/modern_deltanet_confirmation_runner.py" in names
    assert "research/modern_deltanet_confirmation_aggregate.py" in names
    assert "research/modern_deltanet_confirmation_watch.py" in names
    assert "research/arch2_confirmation_schema.py" in names
    assert "start_moderndeltanetconf.sh" in names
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
        bundle.build_bundle(bad_path, tmp_path / "b1", tmp_path / "b1.tar",
                            None, REPO, None)
    bad_manifest = copy.deepcopy(cfg)
    bad_manifest["source_manifest"]["files"]["src/atomzero/transformer.py"][
        "blob_sha1"] = "0" * 40
    bad_path2 = tmp_path / "modern_deltanet_confirmation_config.json"
    bad_path2.write_text(json.dumps(bad_manifest, indent=2) + "\n",
                         encoding="utf-8")
    with pytest.raises(RuntimeError):
        bundle.build_bundle(bad_path2, tmp_path / "b2",
                            tmp_path / "b2.tar", None, REPO, None)


def test_bundle_isolated_preflight_and_import_closure(tmp_path: Path) -> None:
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
    pristine_files = sorted(
        p.relative_to(extracted).as_posix()
        for p in extracted.rglob("*") if p.is_file())
    assert len(pristine_files) == 31
    base_env = dict(os.environ)
    for key in ("PYTHONPATH", "PYTHONHOME"):
        base_env.pop(key, None)
    base_env["PYTHONIOENCODING"] = "utf-8"

    # Bundled check_env preflight (CPU mode) with no repo import path.
    res = subprocess.run(
        [sys.executable, "check_env.py", "--bundle", str(extracted),
         "--pins", str(extracted / "pins.json"), "--skip-cuda",
         "--min-free-gb", "0.01"],
        cwd=str(extracted), env=base_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-2000:]
    env_report = json.loads(res.stdout)
    assert env_report["ok"] is True
    assert env_report["errors"] == []
    assert env_report["pins"]["checked"] == env_report["pins"]["expected"] == 30
    assert env_report["seeds"] == SEEDS

    # Bundled runner --preflight-only: pins, frozen config hashes, compile,
    # trainer+eval --help flag acceptance and tokenizer path, no repo imports.
    res = subprocess.run(
        [sys.executable,
         str(extracted / "research" /
             "modern_deltanet_confirmation_runner.py"),
         "--config",
         str(extracted / "research" /
             "modern_deltanet_confirmation_config.json"),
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
    # --preflight-only is side-effect-free: no artifacts dir/log/status and
    # no bytecode caches; the extracted bundle remains pristine (31 files).
    assert not (extracted / "artifacts").exists()
    assert not (extracted / "artifacts" / "runner.log").exists()
    assert not (extracted / "status.json").exists()
    after_preflight_files = sorted(
        p.relative_to(extracted).as_posix()
        for p in extracted.rglob("*") if p.is_file())
    assert after_preflight_files == pristine_files

    # Import closure / real CPU model construction per arm with only that
    # arm bundle directory on PYTHONPATH (no repo fallback).
    base_env["PYTHONDONTWRITEBYTECODE"] = "1"
    snippets = {
        "modern": "modern_block=True,",
        "modern_deltanet": (
            "modern_deltanet=True, linear_attn_chunk_size=8,"),
    }
    for arm in ARMS:
        arm_dir = extracted / "arms" / arm
        env = dict(base_env)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(arm_dir), str(arm_dir / "src")])
        res = subprocess.run(
            [sys.executable, "research/train_dense_lm.py", "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        assert res.returncode == 0, (arm, res.stderr[-1000:])
        res_ev = subprocess.run(
            [sys.executable, "research/eval_pretrain.py", "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        assert res_ev.returncode == 0, (arm, res_ev.stderr[-1000:])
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
    # The bundled aggregate and watcher scripts import standalone.
    for script in ("modern_deltanet_confirmation_aggregate.py",
                   "modern_deltanet_confirmation_watch.py"):
        res = subprocess.run(
            [sys.executable, str(extracted / "research" / script), "--help"],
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
        "research/modern_deltanet_confirmation_schema.py",
        "research/modern_deltanet_confirmation_runner.py",
        "research/modern_deltanet_confirmation_aggregate.py",
        "research/modern_deltanet_confirmation_watch.py",
        "research/build_modern_deltanet_confirmation_bundle.py",
        "research/modern_deltanet_confirmation_config.json",
        "tests/test_modern_deltanet_confirmation.py",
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
    for seed in SEEDS:
        assert str(seed) in text
