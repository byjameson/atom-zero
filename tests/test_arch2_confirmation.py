"""Tests for the pre-registered Architecture Screen 2 capacity-matched
multi-seed confirmation package (two independent phases: deltanet, ttt)."""
from __future__ import annotations

import copy
import gc
import hashlib
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

from research import arch2_confirmation_aggregate as agg
from research import arch2_confirmation_runner as runner
from research import arch2_confirmation_schema as schema
from research import arch2_confirmation_watch as watch
from research import build_arch2_confirmation_bundle as bundle

REPO = Path(__file__).resolve().parents[1]
PHASES = ["deltanet", "ttt"]
CONFIG_PATHS = {
    phase: REPO / "research" / f"arch2_{phase}_confirmation_config.json"
    for phase in PHASES
}
SEEDS = [20261230, 20261231, 20261232]
BASELINE_LOSS = 3.3584678508341312
FROZEN_SEEDS = {20261226, 20261227, 20261228, 20261229}
EXPECTED_ARMS = {
    "deltanet": ["baseline", "deltanet"],
    "ttt": ["baseline", "ttt_res"],
}
EXPECTED_FF = {"deltanet": 2771, "ttt": 2092}
EXPECTED_PARAMS = {
    "deltanet": {"baseline": 63389184, "deltanet": 63388840},
    "ttt": {"baseline": 63389184, "ttt_res": 63384464},
}


def load_cfg(phase: str) -> dict:
    return json.loads(CONFIG_PATHS[phase].read_text(encoding="utf-8"))


def candidate_arm(cfg: dict) -> str:
    return [a for a in cfg["arms"] if a != "baseline"][0]


def eval_config_for(cfg: dict, arm: str) -> dict:
    if arm == "baseline":
        return {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12,
            "ff": 3072, "max_seq": 512,
        }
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
    phase: str,
    arm: str,
    seed: int,
    loss: float,
    *,
    wall: float = 2000.0,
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
) -> None:
    cfg = load_cfg(phase)
    run_id = schema.run_id_for(arm, seed)
    run_dir = artifacts / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    arm_cfg = cfg["arms"][arm]
    expected_params = (params if params is not None
                       else arm_cfg["expected_params"])
    if bpb is None:
        bpb = 1.15 if arm != "baseline" else 1.25
    if ppl is None:
        ppl = math.exp(min(loss, 20.0))
    cfg_subset = eval_config_for(cfg, arm)
    run = {
        "schema_version": 1,
        "harness": "arch2_confirmation",
        "round": cfg["round"],
        "phase": cfg["phase"],
        "name": cfg["name"],
        "run_id": run_id,
        "arm": arm,
        "seed": seed,
        "source": copy.deepcopy(arm_cfg["source"]),
        "source_commit": arm_cfg["source"]["commit"],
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
        "params": expected_params,
        "params_expected": expected_params,
        "param_delta_vs_baseline_pct": arm_cfg[
            "param_delta_vs_baseline_pct"],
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


def write_all_valid(
    artifacts: Path,
    phase: str,
    deltas: list[float],
    *,
    baseline_loss: float = BASELINE_LOSS,
    walls: dict | None = None,
) -> None:
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    for idx, (seed, delta) in enumerate(zip(SEEDS, deltas)):
        bwall = 1800.0 + 100.0 * idx
        cwall = 3600.0 + 100.0 * idx
        if walls:
            bwall = walls.get("baseline", [bwall, bwall, bwall])[idx]
            cwall = walls.get(cand, [cwall, cwall, cwall])[idx]
        write_run(artifacts, phase, "baseline", seed,
                  baseline_loss + 0.01 * idx, wall=bwall, bpb=1.25, ppl=28.7)
        write_run(artifacts, phase, cand, seed,
                  baseline_loss + 0.01 * idx + delta,
                  wall=cwall, bpb=1.15, ppl=22.0)


# ---------------------------------------------------------------------------
# Config pre-registration and validation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("phase", PHASES)
def test_config_pre_registration(phase: str):
    cfg = load_cfg(phase)
    assert schema.validate_config(cfg) == []
    assert schema.capacity_match_problems(cfg) == []
    assert cfg["schema_version"] == 1
    assert cfg["round"] == "architecture_screen2_confirmation_v1"
    assert cfg["phase"] == phase
    assert cfg["name"] == f"arch2_{phase}_confirmation_63m_20261227"
    assert cfg["base_commit"] == (
        "ae8559e5560c294812d2e93f59d73dcc2e472ae8")
    assert cfg["seeds"] == SEEDS
    assert len(set(cfg["seeds"])) == 3
    assert all(s not in FROZEN_SEEDS for s in cfg["seeds"])
    cand = candidate_arm(cfg)
    assert list(cfg["arms"]) == EXPECTED_ARMS[phase]
    order = [(x["arm"], x["seed"]) for x in cfg["run_order"]]
    assert order == [
        ("baseline", 20261230), (cand, 20261230),
        ("baseline", 20261231), (cand, 20261231),
        ("baseline", 20261232), (cand, 20261232),
    ]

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

    base = cfg["arms"]["baseline"]
    assert base["expected_params"] == 63389184
    assert base["model"] == {"dim": 768, "layers": 8, "heads": 12, "ff": 3072}
    assert base["cli_args"] == []
    assert base["extra_files"] == []
    assert base["source"]["commit"] == (
        "723e5af4cdcab28731adfeeba4f5e431ee8291bd")
    assert base["source"]["branch"] == "research/looped-transformer-ablation"
    assert base["source"]["worktree_name"] == "looped_transformer_wt"

    arm = cfg["arms"][cand]
    assert arm["expected_params"] == EXPECTED_PARAMS[phase][cand]
    assert arm["model"]["ff"] == EXPECTED_FF[phase]
    assert arm["model"]["dim"] == 768
    assert arm["model"]["layers"] == 8
    assert arm["model"]["heads"] == 12
    assert arm["param_matched"] is True
    assert abs(arm["param_delta_vs_baseline_pct"]) < 0.5
    assert cfg["capacity_match"]["baseline_params"] == 63389184
    assert cfg["capacity_match"]["tolerance_pct"] == 0.5
    if phase == "deltanet":
        assert cand == "deltanet"
        assert arm["source"]["commit"] == (
            "069c0ed0db4148f36f3338cd03ffc7eb91388b71")
        assert arm["extra_files"] == ["src/atomzero/gated_deltanet.py"]
        assert arm["cli_args"] == [
            "--linear-attn-ratio", "0.75",
            "--linear-attn-impl", "chunk",
            "--linear-attn-chunk-size", "64",
        ]
        assert arm["expected_config_subset"]["layer_types"] == [
            "linear", "linear", "linear", "full",
            "linear", "linear", "linear", "full",
        ]
    else:
        assert cand == "ttt_res"
        assert arm["source"]["commit"] == (
            "fb5b501f203f34494324d308eb8904c168bda7cc")
        assert arm["extra_files"] == ["src/atomzero/ttt_memory.py"]
        assert arm["cli_args"] == [
            "--memory-module", "ttt", "--ttt-every", "2",
            "--ttt-mode", "residual", "--ttt-chunk", "32",
        ]
        assert arm["expected_config_subset"]["ttt"] == {
            "enabled": True, "layers": [0, 2, 4, 6], "mode": "residual",
            "chunk": 32, "heads": 12, "eps": 1e-06, "learnable_init": True,
        }

    decision = cfg["decision"]
    assert decision["all_runs_required"] == 6
    assert decision["require_all_per_seed_deltas_negative"] is True
    assert decision["mean_delta_threshold_nats"] == pytest.approx(-0.01)
    assert "strictly < 0" in decision["pass_rule"]
    assert "<= -0.01" in decision["pass_rule"]
    assert "NO-DATA" in decision["no_data_rule"]
    no_claim = decision["no_claim"].lower()
    assert "confirmation only" in no_claim
    assert "not a release" in no_claim
    assert "asi" in no_claim
    assert "terminal-bench" in no_claim

    assert cfg["budget"]["pod_gpu"] == "1x RTX 4090"
    assert cfg["budget"]["pod_count"] == 1
    assert cfg["budget"]["sequential_runs"] == 6
    assert cfg["budget"]["ttl_hours"] == (
        10.0 if phase == "deltanet" else 9.0)
    assert cfg["budget"]["spend_cap_usd"] == (
        3.0 if phase == "deltanet" else 2.8)
    assert cfg["runner"]["workspace"] == (
        "/workspace/arch2conf_deltanet" if phase == "deltanet"
        else "/workspace/arch2conf_ttt")

    ref = cfg["screen2_reference"]
    assert ref["seed"] == 20261226
    assert ref["baseline_eval_loss"] == pytest.approx(BASELINE_LOSS, abs=0.0)
    assert ref["config_sha256"] == (
        "3c14304725771c007aeb716953de6484698901bf29fdadff381a11e9a7fd0229")
    if phase == "deltanet":
        assert ref["arm_name"] == "deltanet75"
        assert ref["arm_eval_loss"] == pytest.approx(
            3.1544077657163143, abs=0.0)
        assert ref["arm_params"] == 67089936
    else:
        assert ref["arm_name"] == "ttt_res_e2"
        assert ref["arm_eval_loss"] == pytest.approx(
            3.28389685600996, abs=0.0)
        assert ref["arm_params"] == 75434544


def _config_mutations(phase: str):
    cand = "deltanet" if phase == "deltanet" else "ttt_res"
    other = "ttt_res" if phase == "deltanet" else "deltanet"

    def m(desc, fn):
        return (desc, fn)

    return [
        m("seed changed", lambda c: c.__setitem__("seeds", [20261226, 20261231, 20261232])),
        m("seed modern", lambda c: c.__setitem__("seeds", [20261227, 20261231, 20261232])),
        m("seed duplicate", lambda c: c.__setitem__("seeds", [20261230, 20261230, 20261232])),
        m("seed bool", lambda c: c.__setitem__("seeds", [20261230, True, 20261232])),
        m("missing seed", lambda c: c.__setitem__("seeds", [20261230, 20261231])),
        m("schema version", lambda c: c.__setitem__("schema_version", 2)),
        m("round", lambda c: c.__setitem__("round", "other_round")),
        m("phase", lambda c: c.__setitem__("phase", "other")),
        m("phase swap", lambda c: c.__setitem__("phase", "ttt" if phase == "deltanet" else "deltanet")),
        m("name", lambda c: c.__setitem__("name", "other")),
        m("base commit", lambda c: c.__setitem__("base_commit", "deadbeef")),
        m("purpose empty", lambda c: c.__setitem__("purpose", "")),
        m("arms order", lambda c: c.__setitem__("arms", {cand: c["arms"][cand], "baseline": c["arms"]["baseline"]})),
        m("extra arm", lambda c: c["arms"].__setitem__("muon", copy.deepcopy(c["arms"][cand]))),
        m("baseline params", lambda c: c["arms"]["baseline"].__setitem__("expected_params", 63000000)),
        m("candidate params", lambda c: c["arms"][cand].__setitem__("expected_params", c["arms"][cand]["expected_params"] + 1)),
        m("baseline param pct", lambda c: c["arms"]["baseline"].__setitem__("param_delta_vs_baseline_pct", 0.1)),
        m("candidate param pct", lambda c: c["arms"][cand].__setitem__("param_delta_vs_baseline_pct", 0.5)),
        m("param_matched false", lambda c: c["arms"][cand].__setitem__("param_matched", False)),
        m("candidate ff", lambda c: c["arms"][cand]["model"].__setitem__("ff", 3072)),
        m("baseline ff", lambda c: c["arms"]["baseline"]["model"].__setitem__("ff", 2771)),
        m("candidate layers", lambda c: c["arms"][cand]["model"].__setitem__("layers", 12)),
        m("candidate extra files empty", lambda c: c["arms"][cand].__setitem__("extra_files", [])),
        m("baseline extra files", lambda c: c["arms"]["baseline"].__setitem__("extra_files", ["src/atomzero/ttt_memory.py"])),
        m("candidate cli args changed", lambda c: c["arms"][cand].__setitem__("cli_args", c["arms"][cand]["cli_args"][:-2])),
        m("candidate cli value changed", lambda c: c["arms"][cand]["cli_args"].__setitem__(1, "0.5" if phase == "deltanet" else "3")),
        m("candidate cli override recipe", lambda c: c["arms"][cand].__setitem__("cli_args", c["arms"][cand]["cli_args"] + ["--ff", "3072"])),
        m("baseline cli args", lambda c: c["arms"]["baseline"].__setitem__("cli_args", ["--n-loop", "1"])),
        m("candidate commit", lambda c: c["arms"][cand]["source"].__setitem__("commit", "0" * 40)),
        m("baseline branch", lambda c: c["arms"]["baseline"]["source"].__setitem__("branch", "main")),
        m("candidate worktree name", lambda c: c["arms"][cand]["source"].__setitem__("worktree_name", "other_wt")),
        m("candidate doc", lambda c: c["arms"][cand]["source"].__setitem__("doc", "docs/OTHER.md")),
        m("expected config subset changed", lambda c: c["arms"][cand]["expected_config_subset"].__setitem__("ff", 3072)),
        m("expected config subset missing key", lambda c: c["arms"][cand]["expected_config_subset"].pop("causal_sdpa", None)),
        m("documented defaults changed", lambda c: c["arms"][cand]["documented_defaults"].__setitem__("ff", 3073)),
        m("baseline caveats empty", lambda c: c["arms"]["baseline"].__setitem__("caveats", [])),
        m("capacity baseline params", lambda c: c["capacity_match"].__setitem__("baseline_params", 63000000)),
        m("capacity tolerance", lambda c: c["capacity_match"].__setitem__("tolerance_pct", 1.0)),
        m("capacity criterion empty", lambda c: c["capacity_match"].__setitem__("criterion", "")),
        m("screen2 ref arm loss", lambda c: c["screen2_reference"].__setitem__("arm_eval_loss", 3.0)),
        m("screen2 ref arm params", lambda c: c["screen2_reference"].__setitem__("arm_params", 123)),
        m("screen2 ref config sha", lambda c: c["screen2_reference"].__setitem__("config_sha256", "0" * 64)),
        m("screen2 ref note empty", lambda c: c["screen2_reference"].__setitem__("note", "")),
        m("recipe steps", lambda c: c["recipe"].__setitem__("steps", 3051)),
        m("recipe tokens", lambda c: c["recipe"].__setitem__("tokens", 400031745)),
        m("recipe lr", lambda c: c["recipe"].__setitem__("lr", 3e-4)),
        m("recipe warmup", lambda c: c["recipe"].__setitem__("warmup", 20)),
        m("recipe causal", lambda c: c["recipe"].__setitem__("causal_sdpa", False)),
        m("recipe checkpointing", lambda c: c["recipe"].__setitem__("gradient_checkpointing", True)),
        m("recipe batch", lambda c: c["recipe"].__setitem__("batch", 16)),
        m("corpus shard bytes", lambda c: c["corpus"].__setitem__("shard_bytes", 999999999)),
        m("corpus shard sha", lambda c: c["corpus"].__setitem__("shard_sha256", "0" * 64)),
        m("corpus shard tokens", lambda c: c["corpus"].__setitem__("shard_tokens", 499999999)),
        m("eval windows", lambda c: c["eval"].__setitem__("windows", 16)),
        m("eval seq", lambda c: c["eval"].__setitem__("seq", 256)),
        m("eval device", lambda c: c["eval"].__setitem__("device", "cpu")),
        m("eval metric", lambda c: c["eval"].__setitem__("metric", "ppl")),
        m("eval tokenizer", lambda c: c["eval"].__setitem__("tokenizer", "other.json")),
        m("threshold", lambda c: c["decision"].__setitem__("mean_delta_threshold_nats", -0.005)),
        m("per-seed flag", lambda c: c["decision"].__setitem__("require_all_per_seed_deltas_negative", False)),
        m("all runs required", lambda c: c["decision"].__setitem__("all_runs_required", 5)),
        m("no claim wording", lambda c: c["decision"].__setitem__("no_claim", "we win")),
        m("report metrics empty", lambda c: c["decision"].__setitem__("report_metrics", [])),
        m("caveats empty", lambda c: c["decision"].__setitem__("caveats", [])),
        m("fairness empty", lambda c: c["decision"].__setitem__("fairness", "")),
        m("ttl", lambda c: c["budget"].__setitem__("ttl_hours", 6)),
        m("spend cap", lambda c: c["budget"].__setitem__("spend_cap_usd", 5.0)),
        m("gpu", lambda c: c["budget"].__setitem__("pod_gpu", "A100")),
        m("pod count", lambda c: c["budget"].__setitem__("pod_count", 2)),
        m("sequential runs", lambda c: c["budget"].__setitem__("sequential_runs", 5)),
        m("estimated cost above cap", lambda c: c["budget"].__setitem__("estimated_cost_usd", 4.0)),
        m("workspace", lambda c: c["runner"].__setitem__("workspace", "/workspace/other")),
        m("max run attempts", lambda c: c["runner"].__setitem__("max_run_attempts", 3)),
        m("eval attempts", lambda c: c["runner"].__setitem__("eval_attempts", 4)),
        m("preflight flag", lambda c: c["runner"].__setitem__("preflight_check_cli_help", False)),
        m("download chunk", lambda c: c["runner"].__setitem__("download_chunk_bytes", 0)),
        m("run_order swap", lambda c: c["run_order"].__setitem__(slice(0, 2), [{"arm": cand, "seed": 20261230}, {"arm": "baseline", "seed": 20261230}])),
        m("run_order missing", lambda c: c["run_order"].pop()),
        m("run_order extra", lambda c: c["run_order"].append({"arm": cand, "seed": 20261230})),
        m("resume missing", lambda c: c.__setitem__("resume", {})),
        m("wrong candidate arm key", lambda c: c["arms"].__setitem__(other, c["arms"].pop(cand)) if other not in c["arms"] else c["arms"][cand].__setitem__("family", "dense")),
    ]


MUTATION_CASES = [
    (phase, idx, desc)
    for phase in PHASES
    for idx, (desc, _) in enumerate(_config_mutations(phase))
]


@pytest.mark.parametrize("phase,idx,desc", MUTATION_CASES,
                         ids=[f"{p}-{d}" for p, _, d in MUTATION_CASES])
def test_config_validation_rejects_mutations(phase: str, idx: int, desc: str):
    cfg = load_cfg(phase)
    assert schema.validate_config(cfg) == []
    mutations = _config_mutations(phase)
    assert mutations[idx][0] == desc
    mutations[idx][1](cfg)
    problems = schema.validate_config(cfg)
    assert problems, f"mutation {desc!r} was not rejected"
    assert isinstance(problems, list)
    assert all(isinstance(p, str) for p in problems)


@pytest.mark.parametrize("phase", PHASES)
def test_config_validation_rejects_non_object(phase: str):
    assert schema.validate_config(None)
    assert schema.validate_config([])
    assert schema.validate_config({"schema_version": 1})
    assert schema.validate_config({**load_cfg(phase), "phase": "unknown"})


def test_fresh_seeds_unused_by_existing_63m_configs():
    cfg_d = load_cfg("deltanet")
    cfg_t = load_cfg("ttt")
    assert sorted(cfg_d["seeds"]) == SEEDS == sorted(cfg_t["seeds"])
    assert len(set(SEEDS)) == 3
    assert set(SEEDS).isdisjoint(FROZEN_SEEDS)
    # Screen 1 and Screen 2 configs are in this branch and use seed 20261226.
    for name in ("architecture_screen1_config.json",
                 "architecture_screen2_config.json"):
        path = REPO / "research" / name
        if not path.is_file():
            continue
        old = json.loads(path.read_text(encoding="utf-8"))
        assert old.get("seed") not in SEEDS
        assert not (set(old.get("seeds") or []) & set(SEEDS))
    # No other 63M confirmation config in research/ uses the new seeds.
    for path in (REPO / "research").glob("*confirmation_config.json"):
        if path.resolve() in {p.resolve() for p in CONFIG_PATHS.values()}:
            continue
        other = json.loads(path.read_text(encoding="utf-8"))
        assert not (set(other.get("seeds") or []) & set(SEEDS)), path.name
        assert other.get("seed") not in SEEDS, path.name


# ---------------------------------------------------------------------------
# Exact CPU parameter counts and capacity matching
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("phase", PHASES)
def test_expected_params_match_cpu_instantiation_and_capacity(phase: str):
    src = str(REPO / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from atomzero.transformer import TransformerLM

    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    base_model = cfg["arms"]["baseline"]["model"]
    cand_model = cfg["arms"][cand]["model"]
    flags = {
        "deltanet": dict(linear_attn_ratio=0.75,
                         linear_attn_impl="chunk",
                         linear_attn_chunk_size=64,
                         linear_attn_conv_kernel=4),
        "ttt": dict(memory_module="ttt", ttt_every=2,
                    ttt_mode="residual", ttt_chunk=32,
                    ttt_heads=None, ttt_eps=1e-6,
                    ttt_learnable_init=True),
    }[phase]

    def count(ff: int, kwargs: dict) -> int:
        model = TransformerLM(8192, 768, 8, 12, ff, max_seq=512,
                              causal_sdpa=True, **kwargs)
        total = sum(p.numel() for p in model.parameters())
        del model
        gc.collect()
        return total

    base_params = count(base_model["ff"], {})
    cand_params = count(cand_model["ff"], flags)
    assert base_params == cfg["arms"]["baseline"]["expected_params"]
    assert base_params == 63389184
    assert cand_params == cfg["arms"][cand]["expected_params"]
    assert cand_params == EXPECTED_PARAMS[phase][cand]
    baseline_params = cfg["capacity_match"]["baseline_params"]
    tol = cfg["capacity_match"]["tolerance_pct"]
    delta = cand_params - baseline_params
    delta_pct = 100.0 * delta / baseline_params
    assert abs(delta_pct) <= tol
    assert delta == cfg["arms"][cand]["documented_defaults"][
        "capacity_delta_params"]
    assert abs(cfg["arms"][cand]["param_delta_vs_baseline_pct"]
               - delta_pct) <= 5e-4

    # Nearest positive integer ff minimizes absolute parameter difference.
    lower = count(cand_model["ff"] - 1, flags)
    upper = count(cand_model["ff"] + 1, flags)
    assert abs(cand_params - baseline_params) < abs(lower - baseline_params)
    assert abs(cand_params - baseline_params) < abs(upper - baseline_params)
    # Per-ff-unit slope: 8 layers * (2*dim + 1) = 12,296 params.
    assert (upper - lower) == 2 * 12296
    assert base_params - cand_params == {
        "deltanet": 344,
        "ttt": 4720,
    }[phase]


# ---------------------------------------------------------------------------
# Eval report / parser helpers
# ---------------------------------------------------------------------------

def test_parser_helpers():
    assert schema.find_metric({"loss": 1.5}) == (1.5, "loss")
    assert schema.find_metric({"val_loss": 2}) == (2.0, "val_loss")
    assert schema.find_metric({"metrics": {"loss": 4.5}}) == (4.5, "loss")
    assert schema.find_metric([{"loss": 5.5}]) == (5.5, "loss")
    assert schema.find_metric({"loss": True}) == (None, None)
    assert schema.find_metric({}) == (None, None)
    assert schema.extract_loss({"eval": {"loss": 6.5}}) == 6.5
    assert schema.finite_number(1.0)
    assert not schema.finite_number(float("nan"))
    assert not schema.finite_number(True)
    assert schema.is_strict_int(3052, 3052)
    assert not schema.is_strict_int(True, 1)
    assert schema.run_id_for("ttt_res", 20261230) == "ttt_res_s20261230"
    assert schema.expected_run_order("deltanet") == (
        ("baseline", 20261230), ("deltanet", 20261230),
        ("baseline", 20261231), ("deltanet", 20261231),
        ("baseline", 20261232), ("deltanet", 20261232),
    )


@pytest.mark.parametrize("phase", PHASES)
def test_validate_eval_report_fail_closed(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.02, -0.02, -0.02])
    run_dir = artifacts / schema.run_id_for(cand, 20261230)
    eval_obj = json.loads((run_dir / "eval.json").read_text(encoding="utf-8"))
    entry = eval_obj[0]
    ok_entry, loss, problems = schema.validate_eval_report(
        cfg, cand, 20261230, eval_obj)
    assert problems == []
    assert ok_entry is entry
    assert loss == pytest.approx(entry["loss"])
    # Direct object accepted too.
    _e, loss2, problems2 = schema.validate_eval_report(
        cfg, cand, 20261230, entry)
    assert problems2 == []
    assert loss2 == pytest.approx(entry["loss"])
    # Wrong params / missing fields / wrong config subset rejected.
    bad = dict(entry, params=entry["params"] + 1)
    _e, _l, p = schema.validate_eval_report(cfg, cand, 20261230, [bad])
    assert any("eval params" in x for x in p)
    bad2 = {k: v for k, v in entry.items()
            if k not in ("windows", "params", "seen")}
    _e, _l, p2 = schema.validate_eval_report(cfg, cand, 20261230, [bad2])
    assert any("missing windows" in x for x in p2)
    assert any("missing params" in x for x in p2)
    assert any("missing seen" in x for x in p2)
    bad_cfg = copy.deepcopy(entry["config"])
    bad_cfg["ff"] = 3072
    _e, _l, p3 = schema.validate_eval_report(
        cfg, cand, 20261230, [dict(entry, config=bad_cfg)])
    assert any("ff" in x for x in p3)
    # Baseline with candidate features enabled is rejected.
    base_cfg = eval_config_for(cfg, "baseline")
    if phase == "deltanet":
        base_cfg["linear_attn_ratio"] = 0.75
    else:
        base_cfg["ttt"] = {"enabled": True}
    _e, _l, p4 = schema.validate_eval_report(
        cfg, "baseline", 20261230,
        [dict(entry, params=63389184, config=base_cfg)])
    assert p4


# ---------------------------------------------------------------------------
# Artifact schema fail-closed cases
# ---------------------------------------------------------------------------

INVALID_CASES = [
    "missing_run_dir", "missing_run", "missing_eval", "corrupt_run",
    "corrupt_eval", "bad_round", "bad_phase", "bad_seed", "bad_arm",
    "bad_run_id", "bad_name", "bad_tokens", "bad_steps", "bad_wall_neg",
    "bad_params_run", "bad_params_eval", "bad_params_expected_field",
    "bad_param_delta", "bad_windows", "bad_seq", "bad_seen", "bad_step",
    "bad_eval_loss_nan", "bad_eval_loss_nonpositive", "bad_eval_list_len",
    "bad_ppl", "bad_bpb", "bad_config_ff", "bad_config_arm_specific",
    "bad_corpus_sha", "bad_corpus_bytes", "bad_corpus_tokens",
    "bad_corpus_path_missing", "bad_train_cmd_ff", "bad_train_cmd_seed",
    "bad_train_cmd_steps", "bad_train_cmd_lr", "bad_train_cmd_extra_flag",
    "bad_train_cmd_missing_cli", "bad_train_cmd_wrong_cli_value",
    "bad_train_cmd_duplicate_flag", "bad_eval_cmd_windows",
    "bad_eval_cmd_device", "bad_eval_cmd_checkpoint_other_run",
    "bad_eval_cmd_extra_flag", "bad_source_commit", "bad_source_branch",
    "bad_eval_loss_mismatch", "bad_model_field", "bad_cli_args_field",
    "bad_expected_subset_field", "bad_arch_config_run",
    "bad_config_matches_flag", "baseline_candidate_flag_in_cmd",
    "baseline_bad_eval_config", "baseline_bad_eval_cmd_runid",
]


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("case", INVALID_CASES)
def test_invalid_or_missing_data_fail_closed(phase: str, case: str,
                                             tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    artifacts = tmp_path / "artifacts"
    # Strong PASS-like deltas; any invalid/missing run must still fail closed.
    write_all_valid(artifacts, phase, [-0.05, -0.05, -0.05])
    seed = 20261231
    idx = 1
    base_loss = BASELINE_LOSS + 0.01 * idx
    cand_loss = base_loss - 0.05
    arm = "baseline" if case.startswith("baseline_") else cand
    rid = schema.run_id_for(arm, seed)
    loss = base_loss if arm == "baseline" else cand_loss
    cli = list(cfg["arms"][cand]["cli_args"])

    if case == "missing_run_dir":
        import shutil as _shutil
        _shutil.rmtree(artifacts / rid)
    elif case == "missing_run":
        write_run(artifacts, phase, arm, seed, loss, remove_run=True)
    elif case == "missing_eval":
        write_run(artifacts, phase, arm, seed, loss, remove_eval=True)
    elif case == "corrupt_run":
        write_run(artifacts, phase, arm, seed, loss, corrupt_run=True)
    elif case == "corrupt_eval":
        write_run(artifacts, phase, arm, seed, loss, corrupt_eval=True)
    elif case == "bad_round":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"round": "wrong_round"})
    elif case == "bad_phase":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"phase": "other_phase"})
    elif case == "bad_seed":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"seed": 20261226})
    elif case == "bad_arm":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"arm": "other_arm"})
    elif case == "bad_run_id":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"run_id": "wrong_s20261231"})
    elif case == "bad_name":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"name": "other"})
    elif case == "bad_tokens":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"tokens": 12345})
    elif case == "bad_steps":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"steps": 3051})
    elif case == "bad_wall_neg":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"train_wall_seconds": -1.0})
    elif case == "bad_params_run":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"params": cfg["arms"][arm][
                      "expected_params"] + 1})
    elif case == "bad_params_eval":
        write_run(artifacts, phase, arm, seed, loss,
                  params=cfg["arms"][arm]["expected_params"] + 1)
    elif case == "bad_params_expected_field":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"params_expected": cfg["arms"][arm][
                      "expected_params"] + 1})
    elif case == "bad_param_delta":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"param_delta_vs_baseline_pct": 0.25})
    elif case == "bad_windows":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"windows": 16})
    elif case == "bad_seq":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"seq": 256})
    elif case == "bad_seen":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"seen": 123})
    elif case == "bad_step":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"step": 3051})
    elif case == "bad_eval_loss_nan":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"loss": float("nan")},
                  run_overrides={"eval_loss": float("nan")})
    elif case == "bad_eval_loss_nonpositive":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"loss": 0.0},
                  run_overrides={"eval_loss": 0.0})
    elif case == "bad_eval_list_len":
        write_run(artifacts, phase, arm, seed, loss,
                  extra_eval_entries=[{"loss": 1.0}])
    elif case == "bad_ppl":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"ppl": -1.0})
    elif case == "bad_bpb":
        write_run(artifacts, phase, arm, seed, loss,
                  eval_overrides={"bpb": -0.1})
    elif case == "bad_config_ff":
        ec = eval_config_for(cfg, arm)
        ec["ff"] = 3072 if arm == cand else 2771
        write_run(artifacts, phase, arm, seed, loss, eval_config=ec)
    elif case == "bad_config_arm_specific":
        ec = eval_config_for(cfg, cand)
        if phase == "deltanet":
            ec["layer_types"] = ["full"] * 8
        else:
            ec["ttt"]["layers"] = [0, 1, 2, 3, 4, 5, 6, 7]
        write_run(artifacts, phase, cand, seed, loss, eval_config=ec)
    elif case == "bad_corpus_sha":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"corpus": {
                      "path": "/workspace/data/corpus_v6_shard_1gb.bin",
                      "bytes": 1000000000, "sha256": "0" * 64,
                      "tokens": 500000000}})
    elif case == "bad_corpus_bytes":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"corpus": {
                      "path": "/workspace/data/corpus_v6_shard_1gb.bin",
                      "bytes": 999999999,
                      "sha256": cfg["corpus"]["shard_sha256"],
                      "tokens": 500000000}})
    elif case == "bad_corpus_tokens":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"corpus": {
                      "path": "/workspace/data/corpus_v6_shard_1gb.bin",
                      "bytes": 1000000000,
                      "sha256": cfg["corpus"]["shard_sha256"],
                      "tokens": 499999999}})
    elif case == "bad_corpus_path_missing":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"corpus": {
                      "bytes": 1000000000,
                      "sha256": cfg["corpus"]["shard_sha256"],
                      "tokens": 500000000}})
    elif case == "bad_train_cmd_ff":
        cmd = train_cmd_for(cfg, arm, seed)
        new_ff = "2048" if arm == "baseline" else "3072"
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cmd": set_flag(cmd, "--ff", new_ff)})
    elif case == "bad_train_cmd_seed":
        cmd = train_cmd_for(cfg, arm, seed)
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cmd": set_flag(cmd, "--seed", "20261226")})
    elif case == "bad_train_cmd_steps":
        cmd = train_cmd_for(cfg, arm, seed)
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cmd": set_flag(cmd, "--steps", "3051")})
    elif case == "bad_train_cmd_lr":
        cmd = train_cmd_for(cfg, arm, seed)
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cmd": set_flag(cmd, "--lr", "0.0003")})
    elif case == "bad_train_cmd_extra_flag":
        cmd = train_cmd_for(cfg, arm, seed) + ["--max-tokens", "100"]
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_missing_cli":
        cmd = train_cmd_for(cfg, cand, seed)[:-len(cli)]
        write_run(artifacts, phase, cand, seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_wrong_cli_value":
        cmd = train_cmd_for(cfg, cand, seed)
        if phase == "deltanet":
            cmd = set_flag(cmd, "--linear-attn-chunk-size", "32")
        else:
            cmd = set_flag(cmd, "--ttt-chunk", "16")
        write_run(artifacts, phase, cand, seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_train_cmd_duplicate_flag":
        cmd = train_cmd_for(cfg, cand, seed) + cli[:2]
        write_run(artifacts, phase, cand, seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "bad_eval_cmd_windows":
        cmd = eval_cmd_for(cfg, arm, seed)
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"eval_cmd": set_flag(cmd, "--windows", "16")})
    elif case == "bad_eval_cmd_device":
        cmd = eval_cmd_for(cfg, arm, seed)
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"eval_cmd": set_flag(cmd, "--device", "cpu")})
    elif case == "bad_eval_cmd_checkpoint_other_run":
        cmd = eval_cmd_for(cfg, cand, seed)
        other = schema.run_id_for("baseline", seed)
        ws = cfg["runner"]["workspace"]
        write_run(artifacts, phase, cand, seed, loss,
                  run_overrides={"eval_cmd": set_flag(
                      cmd, "--checkpoint", f"{ws}/artifacts/{other}/ckpt")})
    elif case == "bad_eval_cmd_extra_flag":
        cmd = eval_cmd_for(cfg, arm, seed) + ["--foo", "bar"]
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"eval_cmd": cmd})
    elif case == "bad_source_commit":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["commit"] = "0" * 40
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"source": src_dict})
    elif case == "bad_source_branch":
        src_dict = copy.deepcopy(cfg["arms"][arm]["source"])
        src_dict["branch"] = "main"
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"source": src_dict})
    elif case == "bad_eval_loss_mismatch":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"eval_loss": loss + 0.001})
    elif case == "bad_model_field":
        model = copy.deepcopy(cfg["arms"][arm]["model"])
        model["ff"] = 3072 if arm == cand else 2771
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"model": model})
    elif case == "bad_cli_args_field":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"cli_args": cli if arm == "baseline" else []})
    elif case == "bad_expected_subset_field":
        subset = copy.deepcopy(cfg["arms"][arm]["expected_config_subset"])
        subset["ff"] = 3072 if arm == cand else 2771
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"expected_config_subset": subset})
    elif case == "bad_arch_config_run":
        arch = eval_config_for(cfg, arm)
        arch["ff"] = 3072 if arm == cand else 2771
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"architecture_config": arch})
    elif case == "bad_config_matches_flag":
        write_run(artifacts, phase, arm, seed, loss,
                  run_overrides={"config_matches_expected": False})
    elif case == "baseline_candidate_flag_in_cmd":
        cmd = train_cmd_for(cfg, "baseline", seed) + cli
        write_run(artifacts, phase, "baseline", seed, loss,
                  run_overrides={"cmd": cmd})
    elif case == "baseline_bad_eval_config":
        ec = eval_config_for(cfg, "baseline")
        if phase == "deltanet":
            ec["linear_attn_ratio"] = 0.75
        else:
            ec["ttt"] = {"enabled": True}
        write_run(artifacts, phase, "baseline", seed, loss, eval_config=ec)
    elif case == "baseline_bad_eval_cmd_runid":
        cmd = eval_cmd_for(cfg, "baseline", seed)
        other = schema.run_id_for(cand, seed)
        ws = cfg["runner"]["workspace"]
        write_run(artifacts, phase, "baseline", seed, loss,
                  run_overrides={"eval_cmd": set_flag(
                      cmd, "--checkpoint", f"{ws}/artifacts/{other}/ckpt")})
    else:
        raise AssertionError(case)

    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems, f"case {case} should record problems"
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["conditions"]["all_6_runs_valid"] is False
    assert summary["aggregate"]["gate_pass"] is False
    assert summary["overall"]["no_data_runs"]
    assert summary["seeds"][str(seed)]["status"] == "NO-DATA"
    assert summary["seeds"][str(seed)][
        "delta_candidate_minus_baseline_nats"] is None
    assert summary["aggregate"]["n_runs_valid"] < 6


# ---------------------------------------------------------------------------
# Aggregate gate semantics
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("phase", PHASES)
def test_aggregate_all_pass(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    artifacts = tmp_path / "artifacts"
    deltas = [-0.020, -0.015, -0.010]
    write_all_valid(artifacts, phase, deltas)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["phase"] == phase
    assert summary["candidate_arm"] == cand
    assert summary["config_validation"]["ok"] is True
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
    assert len(summary["runs"]) == 6
    assert all(r["valid"] for r in summary["runs"].values())
    assert all(r["status"] == "VALID" for r in summary["runs"].values())
    assert set(summary["seeds"]) == {str(s) for s in SEEDS}
    for seed, want in zip(SEEDS, deltas):
        rec = summary["seeds"][str(seed)]
        assert rec["status"] == "VALID"
        assert rec["delta_candidate_minus_baseline_nats"] == pytest.approx(
            want)
        assert rec["delta_negative"] is True
        assert rec["params"] == EXPECTED_PARAMS[phase]
        assert rec["baseline_bpb"] == pytest.approx(1.25)
        assert rec["candidate_bpb"] == pytest.approx(1.15)
        assert rec["delta_bpb_candidate_minus_baseline"] == pytest.approx(
            -0.10)
        assert rec["wall_ratio_candidate_over_baseline"] > 1.5
        assert rec["tok_s_ratio_candidate_over_baseline"] < 1.0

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
    assert a["mean_delta_bpb"] == pytest.approx(-0.10)
    assert a["mean_baseline_bpb"] == pytest.approx(1.25)
    assert a["mean_candidate_bpb"] == pytest.approx(1.15)
    assert a["mean_baseline_wall_seconds"] == pytest.approx(1900.0)
    assert a["mean_candidate_wall_seconds"] == pytest.approx(3700.0)
    assert a["mean_baseline_tok_s"] == pytest.approx(
        sum(400031744 / w for w in (1800.0, 1900.0, 2000.0)) / 3.0,
        rel=1e-9)
    assert a["mean_candidate_tok_s"] == pytest.approx(
        sum(400031744 / w for w in (3600.0, 3700.0, 3800.0)) / 3.0,
        rel=1e-9)
    assert a["params"] == EXPECTED_PARAMS[phase]
    cap = a["capacity_match"]
    assert cap["within_tolerance"] is True
    assert cap["all_runs_actual_params_match_expected"] is True
    assert cap["baseline_params"] == 63389184
    assert cap["candidate_params"] == EXPECTED_PARAMS[phase][cand]
    assert abs(cap["delta_pct_vs_baseline"]) <= 0.5
    assert "not a release" in summary["no_claim"].lower()
    assert "asi" in summary["no_claim"].lower()
    assert "terminal-bench" in summary["no_claim"].lower()
    assert summary["caveats"]


@pytest.mark.parametrize("phase", PHASES)
def test_gate_fails_when_one_delta_nonnegative(phase: str, tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.020, 0.0, -0.020])
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    cond = summary["overall"]["conditions"]
    assert cond["all_6_runs_valid"] is True
    assert cond["all_3_per_seed_deltas_negative"] is False
    assert cond["mean_delta_lte_minus_0_01"] is True
    assert summary["seeds"]["20261231"][
        "delta_candidate_minus_baseline_nats"] == pytest.approx(0.0)
    assert summary["seeds"]["20261231"]["delta_negative"] is False
    assert summary["aggregate"]["gate_pass"] is False

    artifacts2 = tmp_path / "artifacts2"
    write_all_valid(artifacts2, phase, [-0.05, 0.001, -0.05])
    summary2, problems2 = agg.aggregate(
        artifacts2, config_path=CONFIG_PATHS[phase])
    assert problems2 == []
    assert summary2["overall"]["verdict"] == "FAIL"
    assert summary2["seeds"]["20261231"]["delta_negative"] is False
    assert summary2["aggregate"]["mean_delta_nats"] == pytest.approx(
        -0.033, abs=1e-12)
    assert summary2["aggregate"]["mean_delta_lte_threshold"] is True


@pytest.mark.parametrize("phase", PHASES)
def test_gate_fails_when_mean_above_threshold(phase: str, tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    deltas = [-0.005, -0.008, -0.012]
    write_all_valid(artifacts, phase, deltas)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "FAIL"
    assert summary["overall"]["gate_pass"] is False
    cond = summary["overall"]["conditions"]
    assert cond["all_6_runs_valid"] is True
    assert cond["all_3_per_seed_deltas_negative"] is True
    assert cond["mean_delta_lte_minus_0_01"] is False
    a = summary["aggregate"]
    assert a["all_deltas_negative"] is True
    assert a["mean_delta_lte_threshold"] is False
    assert a["mean_delta_nats"] == pytest.approx(sum(deltas) / 3)
    assert a["mean_delta_nats"] > -0.01
    assert a["gate_pass"] is False


@pytest.mark.parametrize("phase", PHASES)
def test_gate_threshold_boundary_exact(phase: str, tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.01, -0.01, -0.01])
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems == []
    assert summary["aggregate"]["mean_delta_nats"] == pytest.approx(-0.01)
    assert summary["aggregate"]["mean_delta_lte_threshold"] is True
    assert summary["overall"]["verdict"] == "PASS"
    assert summary["overall"]["gate_pass"] is True

    artifacts2 = tmp_path / "artifacts2"
    write_all_valid(artifacts2, phase, [-0.01, -0.01, -0.009999])
    summary2, problems2 = agg.aggregate(
        artifacts2, config_path=CONFIG_PATHS[phase])
    assert problems2 == []
    assert summary2["aggregate"]["mean_delta_nats"] > -0.01
    assert summary2["overall"]["verdict"] == "FAIL"


@pytest.mark.parametrize("phase", PHASES)
def test_all_missing_runs_fail_closed(phase: str, tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert len(problems) >= 12
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["integrity_ok"] is False
    assert summary["aggregate"]["mean_delta_nats"] is None
    assert summary["aggregate"]["sd_delta_nats"] is None
    assert summary["aggregate"]["min_delta_nats"] is None
    assert summary["aggregate"]["max_delta_nats"] is None


@pytest.mark.parametrize("phase", PHASES)
def test_invalid_config_fails_closed(phase: str, tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.05, -0.05, -0.05])
    bad_cfg = load_cfg(phase)
    bad_cfg["decision"]["mean_delta_threshold_nats"] = -0.005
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


@pytest.mark.parametrize("phase", PHASES)
def test_cross_phase_artifacts_rejected(phase: str, tmp_path: Path):
    other = "ttt" if phase == "deltanet" else "deltanet"
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.05, -0.05, -0.05])
    summary, problems = agg.aggregate(
        artifacts, config_path=CONFIG_PATHS[other])
    assert problems
    assert summary["phase"] == other
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False
    assert summary["aggregate"]["n_runs_valid"] == 0


@pytest.mark.parametrize("phase", PHASES)
def test_unequal_corpus_sha_across_runs_fail_closed(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    artifacts = tmp_path / "artifacts"
    write_all_valid(artifacts, phase, [-0.05, -0.05, -0.05])
    write_run(artifacts, phase, cand, 20261232,
              BASELINE_LOSS + 0.02 - 0.05,
              run_overrides={"corpus": {
                  "path": "/workspace/data/corpus_v6_shard_1gb.bin",
                  "bytes": 1000000000, "sha256": "a" * 64,
                  "tokens": 500000000}})
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
    assert problems
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert summary["overall"]["gate_pass"] is False


# ---------------------------------------------------------------------------
# CLI, decision reproduction, runner commands, watcher and bundle builder
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("phase", PHASES)
def test_aggregate_cli_and_decision_reproduction(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    script = REPO / "research" / "arch2_confirmation_aggregate.py"
    for idx, (deltas, expected_verdict) in enumerate([
        ([-0.020, -0.015, -0.010], "PASS"),
        ([-0.005, -0.008, -0.012], "FAIL"),
    ]):
        artifacts = tmp_path / f"artifacts_{idx}"
        write_all_valid(artifacts, phase, deltas)
        out = tmp_path / f"summary_{idx}.json"
        res = subprocess.run(
            [sys.executable, str(script), "--artifacts", str(artifacts),
             "--out", str(out), "--config", str(CONFIG_PATHS[phase])],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        assert res.returncode == 0, res.stderr
        assert out.is_file()
        parsed = json.loads(out.read_text(encoding="utf-8"))
        assert parsed["overall"]["verdict"] == expected_verdict
        assert parsed["integrity_ok"] is True
        cli_out = json.loads(res.stdout)
        assert cli_out["overall"]["verdict"] == expected_verdict
        assert cli_out["phase"] == phase
        assert cli_out["candidate_arm"] == cand
        assert cli_out["aggregate"]["mean_delta_nats"] == pytest.approx(
            sum(deltas) / 3)

        # Decision reproduction: repeated function/CLI runs are identical
        # apart from generated_utc; independent recomputation from raw losses
        # yields the same deltas, mean, sd, conditions and verdict.
        s1, p1 = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
        s2, p2 = agg.aggregate(artifacts, config_path=CONFIG_PATHS[phase])
        assert p1 == p2 == []
        a1 = dict(s1)
        a2 = dict(s2)
        p1_parsed = dict(parsed)
        gen = a1.pop("generated_utc")
        assert isinstance(gen, str) and gen
        a2.pop("generated_utc")
        p1_parsed.pop("generated_utc")
        assert a1 == a2 == p1_parsed

        raw_deltas = []
        for seed in SEEDS:
            b = json.loads((artifacts / schema.run_id_for(
                "baseline", seed) / "eval.json").read_text(
                    encoding="utf-8"))[0]["loss"]
            c = json.loads((artifacts / schema.run_id_for(
                cand, seed) / "eval.json").read_text(
                    encoding="utf-8"))[0]["loss"]
            raw_deltas.append(c - b)
        mean = math.fsum(raw_deltas) / len(raw_deltas)
        sd = statistics.stdev(raw_deltas)
        independently_pass = (
            all(d < 0.0 for d in raw_deltas) and mean <= -0.01 + 1e-12)
        assert s1["aggregate"]["per_seed_deltas_nats"] == pytest.approx(
            raw_deltas, abs=1e-15)
        assert s1["aggregate"]["mean_delta_nats"] == pytest.approx(
            mean, abs=1e-15)
        assert s1["aggregate"]["sd_delta_nats"] == pytest.approx(
            sd, abs=1e-15)
        assert s1["overall"]["gate_pass"] is independently_pass
        assert s1["overall"]["verdict"] == (
            "PASS" if independently_pass else "FAIL")
        assert s1["aggregate"]["capacity_match"]["candidate_params"] == (
            EXPECTED_PARAMS[phase][cand])

    # Missing data exits 1 and writes NO-DATA.
    artifacts_missing = tmp_path / "artifacts_missing"
    artifacts_missing.mkdir()
    out_missing = tmp_path / "summary_missing.json"
    res_missing = subprocess.run(
        [sys.executable, str(script), "--artifacts", str(artifacts_missing),
         "--out", str(out_missing), "--config", str(CONFIG_PATHS[phase])],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert res_missing.returncode == 1
    assert json.loads(out_missing.read_text(encoding="utf-8"))[
        "overall"]["verdict"] == "NO-DATA"


@pytest.mark.parametrize("phase", PHASES)
def test_runner_commands_match_frozen_recipe(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    cand = candidate_arm(cfg)
    ws = Path(cfg["runner"]["workspace"])
    corpus = ws / "data" / "corpus_v6_shard_1gb.bin"
    tok = ws / "data" / "chat_en_bpe8k.json"
    for arm in ("baseline", cand):
        arm_dir = ws / "arms" / arm
        ckpt = ws / "artifacts" / f"{arm}_s20261230" / "ckpt"
        cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt, corpus,
                                     20261230)
        problems: list[str] = []
        schema._validate_train_cmd(cmd, cfg, arm, 20261230, problems)
        assert problems == []
        assert cmd[cmd.index("--ff") + 1] == str(cfg["arms"][arm]["model"]["ff"])
        assert cmd[cmd.index("--seed") + 1] == "20261230"
        assert "--causal-sdpa" in cmd
        assert "--no-checkpoint" in cmd
        assert "--val-chunks" not in cmd
        assert "--resume" not in cmd
        if arm == "baseline":
            assert cmd[-1] == "--no-checkpoint"
        else:
            assert cmd[-len(cfg["arms"][arm]["cli_args"]):] == \
                cfg["arms"][arm]["cli_args"]
        ev_cmd = runner.build_eval_cmd(
            cfg, arm_dir, ckpt, corpus, tok,
            ws / "artifacts" / f"{arm}_s20261230" / "eval.json.tmp")
        p2: list[str] = []
        schema._validate_eval_cmd(ev_cmd, cfg, arm, 20261230, p2)
        assert p2 == []
        assert ev_cmd[ev_cmd.index("--seq") + 1] == "512"
        assert ev_cmd[ev_cmd.index("--windows") + 1] == "64"
        assert ev_cmd[ev_cmd.index("--device") + 1] == "cuda"
        assert ev_cmd[-2:] == ["--out", str(
            ws / "artifacts" / f"{arm}_s20261230" / "eval.json.tmp")]

    # Tampered commands fail closed.
    base_cmd = runner.build_train_cmd(
        cfg, "baseline", ws / "arms" / "baseline",
        ws / "artifacts" / "baseline_s20261230" / "ckpt", corpus, 20261230)
    p3: list[str] = []
    schema._validate_train_cmd(base_cmd + list(cfg["arms"][cand]["cli_args"]),
                               cfg, "baseline", 20261230, p3)
    assert any("unexpected flag" in x or "candidate flag" in x for x in p3)
    cand_cmd = runner.build_train_cmd(
        cfg, cand, ws / "arms" / cand,
        ws / "artifacts" / f"{cand}_s20261230" / "ckpt", corpus, 20261230)
    p4: list[str] = []
    schema._validate_train_cmd(cand_cmd[:-len(cfg["arms"][cand]["cli_args"])],
                               cfg, cand, 20261230, p4)
    assert any("missing configured cli_args" in x for x in p4)


def test_watcher_tar_excludes_checkpoint_weights_and_phase_defaults():
    for phase in PHASES:
        spec = schema.PHASE_SPECS[phase]
        args = watch.parse_args(["--phase", phase])
        assert args.phase == phase
        assert args.remote_root == spec["workspace"]
        assert args.remote_tar == f"/workspace/arch2conf_{phase}_results.tar.gz"
        assert Path(args.config).name == f"arch2_{phase}_confirmation_config.json"
        assert args.timeout_hours == spec["ttl_hours"]
        cmd = watch.build_remote_tar_command(
            args.remote_root, args.remote_tar, Path(args.config).name)
        assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
        assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < \
            cmd.index("-C")
        assert "artifacts status.json runner.out driver.pid" in cmd
        assert f"research/arch2_{phase}_confirmation_config.json" in cmd
        assert "research/arch2_confirmation_runner.py" in cmd
        assert "research/arch2_confirmation_schema.py" in cmd
        assert "pins.json" in cmd


@pytest.mark.parametrize("phase", PHASES)
def test_bundle_builder_produces_frozen_pins(phase: str, tmp_path: Path):
    cfg = load_cfg(phase)
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle.build_bundle(
        CONFIG_PATHS[phase], tmp_path / "bundle", tmp_path / "bundle.tar",
        None, REPO, None)
    assert result["phase"] == phase
    pins = json.loads(Path(result["pins_path"]).read_text(encoding="utf-8"))
    assert pins["phase"] == phase
    assert pins["name"] == cfg["name"]
    assert pins["arms"] == list(cfg["arms"].keys())
    assert pins["config_sha256"] == result["config_sha256"]
    assert pins["config_sha256"] == hashlib.sha256(
        (tmp_path / "bundle" / "research" /
         CONFIG_PATHS[phase].name).read_bytes()).hexdigest()
    assert result["tar_bytes"] > 0
    bundle_dir = tmp_path / "bundle"
    cand = candidate_arm(cfg)
    for arm in ("baseline", cand):
        for rel in ("research/train_dense_lm.py", "research/eval_pretrain.py",
                    "research/adapter_runtime.py",
                    "src/atomzero/transformer.py"):
            assert (bundle_dir / "arms" / arm / rel).is_file()
        for rel in cfg["arms"][arm]["extra_files"]:
            assert (bundle_dir / "arms" / arm / rel).is_file()
    for pin in pins["files"]:
        path = bundle_dir / pin["path"]
        assert path.is_file(), pin["path"]
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    # Runner pin verification passes on the built bundle.
    log = tmp_path / "pins.log"
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" / CONFIG_PATHS[phase].name, log)
    assert problems == []
    start = (bundle_dir / "start_arch2conf.sh").read_text(encoding="utf-8")
    assert cfg["runner"]["workspace"] in start
    assert CONFIG_PATHS[phase].name in start
    assert "arch2_confirmation_runner.py" in start


def test_prereg_doc_records_current_hashes():
    doc = REPO / "docs" / "ARCHITECTURE_SCREEN2_CONFIRMATION_PREREG.md"
    assert doc.is_file(), "PREREG doc missing"
    text = doc.read_text(encoding="utf-8")
    tracked = [
        "research/arch2_confirmation_schema.py",
        "research/arch2_confirmation_runner.py",
        "research/arch2_confirmation_aggregate.py",
        "research/arch2_confirmation_watch.py",
        "research/build_arch2_confirmation_bundle.py",
        "research/arch2_deltanet_confirmation_config.json",
        "research/arch2_ttt_confirmation_config.json",
        "tests/test_arch2_confirmation.py",
    ]
    for rel in tracked:
        lf_bytes = (REPO / rel).read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(lf_bytes).hexdigest()
        assert digest in text, f"PREREG missing current sha256 for {rel}"
    for phase in PHASES:
        cfg = load_cfg(phase)
        canonical = json.dumps(cfg, sort_keys=True,
                               separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        assert digest in text, f"PREREG missing canonical JSON sha256 for {phase}"
