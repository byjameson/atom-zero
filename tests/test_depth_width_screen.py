"""Tests for the pre-registered depth/width capacity-reallocation screen
(Modern block + Muon backbone, 3 arms x 4 paired seeds)."""
from __future__ import annotations

import contextlib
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
import types
from pathlib import Path

import pytest

from research import build_depth_width_screen_bundle as bundle
from research import depth_width_screen_aggregate as agg
from research import depth_width_screen_runner as runner
from research import depth_width_screen_schema as schema
from research import depth_width_screen_watch as watch

REPO = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO / "research" / "depth_width_screen_config.json"
SEEDS = list(schema.EXPECTED_SEEDS)
ARMS = list(schema.EXPECTED_ARMS)
CONTROL = schema.CONTROL_ARM
ARM12 = schema.DEPTH_ARM_12L
ARM6 = schema.DEPTH_ARM_6L
WORKSPACE = schema.EXPECTED_WORKSPACE
PINNED_SHARD = (
    "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e"
)


def load_cfg() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def raw_config_sha() -> str:
    return hashlib.sha256(CONFIG_PATH.read_bytes()).hexdigest()


def lf_sha(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def canonical_sha(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode(
        "utf-8")
    return hashlib.sha256(raw).hexdigest()


def train_cmd_for(cfg: dict, arm: str, seed: int) -> list[str]:
    ws = Path(cfg["runner"]["workspace"])
    rid = schema.run_id_for(arm, seed)
    return runner.build_train_cmd(
        cfg, arm, ws / "arms" / arm,
        ws / "artifacts" / rid / "ckpt",
        ws / "data" / "corpus_v6_shard_1gb.bin", seed)


def eval_cmd_for(cfg: dict, arm: str, seed: int) -> list[str]:
    ws = Path(cfg["runner"]["workspace"])
    rid = schema.run_id_for(arm, seed)
    return runner.build_eval_cmd(
        cfg, ws / "arms" / arm, ws / "artifacts" / rid / "ckpt",
        ws / "data" / "corpus_v6_shard_1gb.bin",
        ws / "data" / "chat_en_bpe8k.json",
        ws / "artifacts" / rid / "eval.json.tmp")


def make_eval_entry(cfg: dict, arm: str, seed: int, loss: float) -> dict:
    arm_cfg = cfg["arms"][arm]
    rid = schema.run_id_for(arm, seed)
    ppl = math.exp(min(loss, 20.0))
    bpb = loss / math.log(2.0) / 3.6
    return {
        "checkpoint": f"{WORKSPACE}/artifacts/{rid}/ckpt",
        "params": arm_cfg["expected_params"],
        "config": copy.deepcopy(arm_cfg["expected_config_subset"]),
        "loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "tokens": 32768,
        "bytes": 126114,
        "step": cfg["recipe"]["steps"],
        "seen": cfg["recipe"]["tokens"],
        "windows": cfg["eval"]["windows"],
        "seq": cfg["eval"]["seq"],
    }


def make_run_payload(cfg: dict, arm: str, seed: int, loss: float,
                     wall: float = 3600.0, peak: float = 9000.0) -> dict:
    arm_cfg = cfg["arms"][arm]
    rid = schema.run_id_for(arm, seed)
    tokens = cfg["recipe"]["tokens"]
    entry = make_eval_entry(cfg, arm, seed, loss)
    gpu = max(0.0, peak - 100.0)
    rss = max(0.0, peak - 500.0)
    return {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg["round"],
        "name": cfg["name"],
        "run_id": rid,
        "arm": arm,
        "seed": seed,
        "run_index": list(schema.EXPECTED_RUN_ORDER).index(
            (arm, seed)) + 1,
        "source": copy.deepcopy(arm_cfg["source"]),
        "source_commit": schema.EXPECTED_BASE_COMMIT,
        "family": arm_cfg["family"],
        "config_arm": copy.deepcopy(arm_cfg),
        "model": copy.deepcopy(arm_cfg["model"]),
        "cli_args": list(arm_cfg["cli_args"]),
        "expected_config_subset": copy.deepcopy(
            arm_cfg["expected_config_subset"]),
        "architecture_config": copy.deepcopy(entry["config"]),
        "config_matches_expected": True,
        "optimizer_name": "muon",
        "optimizer_config": dict(schema.EXPECTED_MUON_OPTIMIZER_CONFIG),
        "cmd": train_cmd_for(cfg, arm, seed),
        "eval_cmd": eval_cmd_for(cfg, arm, seed),
        "tokens": tokens,
        "steps": cfg["recipe"]["steps"],
        "train_wall_seconds": wall,
        "tok_s": tokens / wall,
        "peak_memory_mib": peak,
        "peak_gpu_memory_mib": gpu,
        "peak_rss_mb": rss,
        "eval_peak_memory_mib": peak,
        "final_row": {"step": cfg["recipe"]["steps"], "tokens": tokens,
                      "elapsed_s": wall},
        "final_train_val_loss": 3.0,
        "params": arm_cfg["expected_params"],
        "params_expected": arm_cfg["expected_params"],
        "param_delta_vs_baseline_pct":
            arm_cfg["param_delta_vs_baseline_pct"],
        "baseline_params": cfg["capacity_match"]["baseline_params"],
        "checkpoint": {
            "step": cfg["recipe"]["steps"],
            "seen": tokens,
            "params": arm_cfg["expected_params"],
            "config_matches_expected": True,
        },
        "eval_loss": loss,
        "ppl": entry["ppl"],
        "bpb": entry["bpb"],
        "corpus": {
            "path": f"{WORKSPACE}/data/corpus_v6_shard_1gb.bin",
            "bytes": cfg["corpus"]["shard_bytes"],
            "tokens": cfg["corpus"]["shard_tokens"],
            "sha256": PINNED_SHARD,
        },
        "config_sha256": raw_config_sha(),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256,
        "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "finished_utc": "2026-12-29T00:00:00Z",
    }


def write_artifact_pair(cfg: dict, root: Path, arm: str, seed: int,
                        loss: float, wall: float = 3600.0,
                        peak: float = 9000.0) -> Path:
    rid = schema.run_id_for(arm, seed)
    d = root / rid
    d.mkdir(parents=True, exist_ok=True)
    run = make_run_payload(cfg, arm, seed, loss, wall, peak)
    entry = make_eval_entry(cfg, arm, seed, loss)
    (d / "run.json").write_text(
        json.dumps(run, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (d / "eval.json").write_text(
        json.dumps([entry], indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    return d


def make_artifacts(
    root: Path,
    losses: dict | None = None,
    walls: dict | None = None,
    peaks: dict | None = None,
) -> Path:
    """Create 12 valid synthetic run/eval artifact pairs.

    ``losses`` maps (arm, seed) -> eval loss; defaults make both depth arms
    PROMOTED with 12l640 clearly best. ``walls``/``peaks`` map arm -> value.
    """
    cfg = load_cfg()
    root.mkdir(parents=True, exist_ok=True)
    base_walls = {CONTROL: 3600.0, ARM12: 3700.0, ARM6: 3500.0}
    base_peaks = {CONTROL: 9000.0, ARM12: 8800.0, ARM6: 9200.0}
    base_walls.update(walls or {})
    base_peaks.update(peaks or {})
    for arm in ARMS:
        for seed in SEEDS:
            if losses is not None and (arm, seed) in losses:
                loss = float(losses[(arm, seed)])
            else:
                if arm == CONTROL:
                    loss = 3.0
                elif arm == ARM12:
                    loss = 2.95
                else:
                    loss = 2.98
            write_artifact_pair(
                cfg, root, arm, seed, loss,
                wall=base_walls[arm], peak=base_peaks[arm])
    return root


def uniform_losses(control: float, arm12_delta: float,
                   arm6_delta: float) -> dict:
    out = {}
    for seed in SEEDS:
        out[(CONTROL, seed)] = control
        out[(ARM12, seed)] = control + arm12_delta
        out[(ARM6, seed)] = control + arm6_delta
    return out


def aggregate_valid(tmp_path: Path, losses=None, walls=None, peaks=None
                    ) -> tuple[dict, list[str], Path]:
    art = make_artifacts(tmp_path / "artifacts", losses=losses,
                         walls=walls, peaks=peaks)
    summary, problems = agg.aggregate(art, CONFIG_PATH)
    return summary, problems, art


def is_no_data(summary: dict) -> bool:
    overall = summary.get("overall") or {}
    return (summary.get("integrity_ok") is False
            and overall.get("verdict") == "NO-DATA"
            and overall.get("gate_pass") is False
            and overall.get("overall_winner") is None
            and overall.get("control_retained") is False)


# ---------------------------------------------------------------------------
# Config / seed freshness / CPU geometry
# ---------------------------------------------------------------------------

def test_config_pre_registration():
    cfg = load_cfg()
    raw = CONFIG_PATH.read_bytes()
    assert schema.validate_config(cfg) == []
    assert schema.frozen_config_problems(cfg, raw) == []
    assert cfg["harness"] == "depth_width_screen"
    assert cfg["round"] == "depth_width_screen_v1"
    assert cfg["name"] == "depth_width_screen_63m_20261229"
    assert cfg["base_commit"] == schema.EXPECTED_BASE_COMMIT
    assert cfg["seeds"] == [20270115, 20270116, 20270117, 20270118]
    assert list(cfg["arms"].keys()) == [CONTROL, ARM12, ARM6]
    assert cfg["decision"]["all_runs_required"] == 12
    assert cfg["decision"]["seeds_required"] == 4
    assert cfg["decision"]["mean_delta_threshold_nats"] == -0.01
    assert cfg["decision"]["negative_delta_float_tolerance_nats"] == 1e-12
    assert cfg["decision"]["threshold_float_tolerance_nats"] == 1e-12
    assert cfg["decision"]["tie_break_max_mean_loss_diff_nats"] == 0.005
    assert cfg["runner"]["workspace"] == "/workspace/depthwidth"
    assert cfg["budget"]["ttl_hours"] == 14.0
    assert cfg["budget"]["spend_cap_usd"] == 4.5
    assert cfg["budget"]["sequential_runs"] == 12
    assert cfg["capacity_match"]["baseline_params"] == 63027047
    assert cfg["capacity_match"]["tolerance_pct"] == 0.55
    assert cfg["source_manifest"] == schema.EXPECTED_SOURCE_MANIFEST
    assert cfg["seed_scan"]["fresh_seeds"] == cfg["seeds"]
    assert cfg["seed_scan"]["collisions_found"] == []
    assert cfg["seed_scan"]["tracked_hits"] == 0
    assert cfg["seed_scan"]["untracked_hits"] == 0
    # Fresh seeds must not overlap previously claimed blocks 20270101-14.
    claimed = set(range(20270101, 20270115))
    assert not (set(cfg["seeds"]) & claimed)


def test_config_validation_rejects_mutations():
    cfg = load_cfg()
    cases = [
        ("seeds", lambda c: c["seeds"].__setitem__(0, 20270114), "seed"),
        ("run_order", lambda c: c["run_order"].reverse(), "run_order"),
        ("arm_dim", lambda c: c["arms"][ARM12]["model"].__setitem__(
            "dim", 768), "model"),
        ("arm_layers", lambda c: c["arms"][ARM6]["model"].__setitem__(
            "layers", 8), "model"),
        ("arm_ff", lambda c: c["arms"][ARM12]["model"].__setitem__(
            "ff", 1600), "model"),
        ("arm_heads", lambda c: c["arms"][ARM12]["model"].__setitem__(
            "heads", 8), "model"),
        ("arm_params", lambda c: c["arms"][ARM12].__setitem__(
            "expected_params", 63027047), "expected_params"),
        ("arm_cli_muon_lr", lambda c: c["arms"][ARM12]["cli_args"].__setitem__(
            c["arms"][ARM12]["cli_args"].index("0.02"), "0.01"), "cli_args"),
        ("arm_cli_extra_flag", lambda c: c["arms"][CONTROL]["cli_args"].append(
            "--rope"), "cli_args"),
        ("arm_extra_files", lambda c: c["arms"][CONTROL]["extra_files"].remove(
            "src/atomzero/muon.py"), "extra_files"),
        ("arm_config_subset", lambda c: c["arms"][ARM6][
            "expected_config_subset"].__setitem__("ff", 2304),
         "expected_config_subset"),
        ("capacity_tol", lambda c: c["capacity_match"].__setitem__(
            "tolerance_pct", 0.5), "tolerance"),
        ("capacity_delta", lambda c: c["capacity_match"][
            "delta_params_vs_control"].__setitem__(ARM12, 1), "delta"),
        ("capacity_ff", lambda c: c["capacity_match"]["ff_search"][
            "results"][ARM12].__setitem__("ff", 1600), "ff"),
        ("threshold", lambda c: c["decision"].__setitem__(
            "mean_delta_threshold_nats", -0.02), "threshold"),
        ("tie_break", lambda c: c["decision"].__setitem__(
            "tie_break_max_mean_loss_diff_nats", 0.01), "tie_break"),
        ("no_claim", lambda c: c["decision"].__setitem__(
            "no_claim", "A release claim."), "no_claim"),
        ("workspace", lambda c: c["runner"].__setitem__(
            "workspace", "/workspace/other"), "workspace"),
        ("ttl", lambda c: c["budget"].__setitem__("ttl_hours", 12.0), "ttl"),
        ("spend_cap", lambda c: c["budget"].__setitem__(
            "spend_cap_usd", 9.0), "spend_cap"),
        ("seed_scan_collision", lambda c: c["seed_scan"].__setitem__(
            "collisions_found", [20270115]), "seed_scan"),
        ("top_level_extra", lambda c: c.__setitem__("baseline_mode", "x"),
         "top-level"),
    ]
    for label, mutate, needle in cases:
        mutated = copy.deepcopy(cfg)
        mutate(mutated)
        problems = schema.validate_config(mutated)
        assert problems, f"{label} mutation not rejected"
        assert any(needle in p.lower() or "canonical" in p.lower()
                   for p in problems), (label, problems)
        assert schema.frozen_config_problems(mutated) != []
    # Frozen config hash itself must reject an otherwise structurally identical
    # config with an altered string that no structural rule inspects.
    mutated = copy.deepcopy(cfg)
    mutated["purpose"] += " altered"
    assert schema.validate_config(mutated) != []
    assert schema.frozen_config_problems(mutated) != []


def test_exact_cpu_params_forward_and_trainer_args():
    sys.path.insert(0, str(REPO / "src"))
    import torch
    from atomzero.transformer import TransformerLM
    from research import train_dense_lm

    cfg = load_cfg()
    parsed_cmds = []
    for arm in ARMS:
        arm_cfg = cfg["arms"][arm]
        model_cfg = arm_cfg["model"]
        assert model_cfg["dim"] % model_cfg["heads"] == 0
        assert model_cfg["dim"] // model_cfg["heads"] == 64
        assert model_cfg["ff"] % 64 == 0
        assert 1024 <= model_cfg["ff"] <= 4096
        torch.manual_seed(1234)
        model = TransformerLM(
            vocab=8192, dim=model_cfg["dim"], layers=model_cfg["layers"],
            heads=model_cfg["heads"], ff=model_cfg["ff"], max_seq=512,
            causal_sdpa=True, modern_block=True)
        params = sum(p.numel() for p in model.parameters())
        assert params == arm_cfg["expected_params"]
        assert schema.config_subset_mismatches(
            model.config_dict(), arm_cfg["expected_config_subset"]) == []
        assert model.dim // model.heads == 64
        assert all(block.head_dim == 64 for block in model.blocks)
        model.eval()
        x = torch.randint(0, 8192, (2, 8))
        with torch.no_grad():
            logits = model(x)
        assert logits.shape == (2, 8, 8192)
        assert torch.isfinite(logits).all()
        # trainer parser accepts all four geometry values plus frozen flags.
        cmd = train_cmd_for(cfg, arm, SEEDS[0])
        cli = cmd[1:]
        # Drop the script path at index 0 of cli (cmd[0] is python).
        ns = train_dense_lm.build_parser().parse_args(cli[1:])
        assert ns.dim == model_cfg["dim"]
        assert ns.layers == model_cfg["layers"]
        assert ns.heads == model_cfg["heads"]
        assert ns.ff == model_cfg["ff"]
        assert ns.optimizer == "muon"
        assert ns.modern_block is True
        assert ns.muon_lr == 0.02 and ns.muon_momentum == 0.95
        assert ns.muon_ns_steps == 5 and ns.muon_wd == 0.1
        assert ns.muon_scale == "standard"
        parsed_cmds.append(ns)
        del model, logits, x
    # Capacity match facts frozen on CPU.
    assert schema.EXPECTED_PARAMS == {
        CONTROL: 63027047, ARM12: 63367427, ARM6: 62843609,
    }
    assert schema.PAIRED_DELTA_PARAMS == {ARM12: 340380, ARM6: -183438}
    # 12L/640 nearest multiple-of-64 ff=1664 exceeds 0.5% but is within 0.55%.
    pct12 = (63367427 - 63027047) / 63027047 * 100.0
    pct6 = (62843609 - 63027047) / 63027047 * 100.0
    assert 0.5 < pct12 <= 0.55
    assert abs(pct6) <= 0.5


def test_arm_flag_parity_and_commands_match_frozen_recipe():
    cfg = load_cfg()
    arm12 = cfg["arms"][ARM12]
    assert arm12["cli_args"] == cfg["arms"][CONTROL]["cli_args"]
    assert arm12["cli_args"] == cfg["arms"][ARM6]["cli_args"]
    assert arm12["cli_args"] == schema.MODERN_MUON_CLI_ARGS
    assert "--modern-block" in arm12["cli_args"]
    assert arm12["cli_args"][arm12["cli_args"].index("--optimizer") + 1] \
        == "muon"
    assert cfg["arms"][CONTROL]["model"] == {
        "dim": 768, "layers": 8, "heads": 12, "ff": 2048}
    assert cfg["arms"][ARM12]["model"] == {
        "dim": 640, "layers": 12, "heads": 10, "ff": 1664}
    assert cfg["arms"][ARM6]["model"] == {
        "dim": 896, "layers": 6, "heads": 14, "ff": 2240}
    for arm in ARMS:
        for seed in SEEDS:
            p: list[str] = []
            schema._validate_train_cmd(
                train_cmd_for(cfg, arm, seed), cfg, arm, seed, p)
            assert p == [], (arm, seed, p)
            p2: list[str] = []
            schema._validate_eval_cmd(
                eval_cmd_for(cfg, arm, seed), cfg, arm, seed, p2)
            assert p2 == [], (arm, seed, p2)
            # Explicit model geometry appears in built train command.
            cmd = train_cmd_for(cfg, arm, seed)
            m = cfg["arms"][arm]["model"]
            for flag, key in (("--dim", "dim"), ("--layers", "layers"),
                              ("--heads", "heads"), ("--ff", "ff")):
                assert cmd[cmd.index(flag) + 1] == str(m[key])
            assert "--causal-sdpa" in cmd and "--no-checkpoint" in cmd
            assert cmd[cmd.index("--steps") + 1] == "3052"
            assert cmd[cmd.index("--batch") + 1] == "32"
            assert cmd[cmd.index("--grad-accum") + 1] == "8"
            assert cmd[cmd.index("--seq") + 1] == "512"
            assert float(cmd[cmd.index("--lr") + 1]) == 6e-4
            assert cmd[cmd.index("--warmup") + 1] == "16"
            assert cmd[cmd.index("--log-every") + 1] == "20"
            assert cmd[cmd.index("--val-every") + 1] == "100"
            assert cmd[cmd.index("--save-every") + 1] == "500"
    # Tampered commands fail closed.
    bad = train_cmd_for(cfg, ARM12, SEEDS[0])
    bad[bad.index("--dim") + 1] = "768"
    pr: list[str] = []
    schema._validate_train_cmd(bad, cfg, ARM12, SEEDS[0], pr)
    assert pr
    bad = train_cmd_for(cfg, ARM12, SEEDS[0])
    bad[bad.index("--muon-lr") + 1] = "0.01"
    pr = []
    schema._validate_train_cmd(bad, cfg, ARM12, SEEDS[0], pr)
    assert pr
    bad = train_cmd_for(cfg, ARM12, SEEDS[0])
    bad += ["--max-tokens", "1000"]
    pr = []
    schema._validate_train_cmd(bad, cfg, ARM12, SEEDS[0], pr)
    assert pr
    bad = train_cmd_for(cfg, ARM12, SEEDS[0])
    bad = [x for x in bad if x != "--modern-block"]
    pr = []
    schema._validate_train_cmd(bad, cfg, ARM12, SEEDS[0], pr)
    assert pr


# ---------------------------------------------------------------------------
# Aggregate gate / tie-break / fail-closed
# ---------------------------------------------------------------------------

def test_aggregate_both_promoted_lower_mean_loss(tmp_path: Path):
    losses = uniform_losses(3.0, -0.05, -0.02)
    summary, problems, art = aggregate_valid(tmp_path, losses=losses)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["integrity_status"] == "VALID"
    assert summary["overall"]["verdict"] == "PROMOTED"
    assert summary["overall"]["gate_pass"] is True
    assert summary["overall"]["overall_winner"] == ARM12
    assert summary["overall"]["control_retained"] is False
    assert summary["overall"]["promoted_arms"] == [ARM12, ARM6]
    assert summary["overall"]["no_go_arms"] == []
    tb = summary["overall"]["tie_break"]
    assert tb["stage"] == "lower_mean_eval_loss"
    assert tb["winner"] == ARM12
    assert tb["threshold_tie_break_used"] is False
    assert tb["mean_loss_diff_nats"] == pytest.approx(0.03, abs=1e-12)
    assert summary["contrasts"][ARM12]["verdict"] == "PROMOTED"
    assert summary["contrasts"][ARM6]["verdict"] == "PROMOTED"
    assert summary["contrasts"][ARM12]["per_seed_deltas_nats"] == [
        pytest.approx(-0.05, abs=1e-12)] * 4
    assert summary["contrasts"][ARM12]["sd_delta_nats"] == pytest.approx(
        0.0, abs=1e-12)
    assert summary["contrasts"][ARM12]["paired_effect_size_dz"] is None
    assert summary["contrasts"][ARM12]["mean_delta_nats"] == pytest.approx(
        -0.05, abs=1e-12)
    assert summary["contrasts"][ARM12]["conditions"] == {
        "integrity_ok": True,
        "all_runs_valid": True,
        "all_four_seeds_valid": True,
        "all_per_seed_deltas_strictly_negative": True,
        "mean_delta_lte_threshold": True,
    }
    assert summary["contrasts"][ARM12]["mean_candidate_eval_loss"] \
        == pytest.approx(2.95, abs=1e-12)
    assert summary["contrasts"][ARM12]["mean_control_eval_loss"] \
        == pytest.approx(3.0, abs=1e-12)
    assert summary["contrasts"][ARM12]["mean_candidate_wall_seconds"] \
        == pytest.approx(3700.0)
    assert summary["contrasts"][ARM12]["mean_candidate_tok_s"] > 0
    assert summary["contrasts"][ARM12]["mean_candidate_peak_memory_mib"] \
        == pytest.approx(8800.0)
    assert summary["aggregate"]["n_runs_total"] == 12
    assert summary["aggregate"]["n_runs_valid"] == 12
    assert summary["aggregate"]["n_seeds_valid"] == 4
    assert len(summary["runs"]) == 12
    assert all(r["status"] == "VALID" for r in summary["runs"].values())
    assert set(summary["per_seed"]) == {str(s) for s in SEEDS}
    assert summary["per_seed"][str(SEEDS[0])]["all_three_arms_valid"] is True
    assert summary["config_validation"]["ok"] is True
    # Summary passes the watcher's fail-closed consistency checker.
    assert watch.summary_problems(summary, CONFIG_PATH) == []
    assert watch.completion_marker_problems(
        watch_marker({rid: {} for rid in summary["runs"]})) == []


def watch_marker(runs: dict, **overrides) -> dict:
    marker_runs = {}
    for rid, rec in runs.items():
        if not isinstance(rec, dict) or not rec:
            rec = {
                "run_json_sha256": "a" * 64,
                "eval_json_sha256": "b" * 64,
                "checkpoint": f"/workspace/depthwidth/artifacts/{rid}/ckpt/model.pt",
                "checkpoint_exists": True,
            }
        marker_runs[rid] = rec
    marker = {
        "schema_version": 1,
        "harness": schema.EXPECTED_HARNESS,
        "round": schema.EXPECTED_ROUND,
        "name": schema.EXPECTED_NAME,
        "seeds": SEEDS,
        "config_sha256": raw_config_sha(),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256,
        "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "completed_runs": [schema.run_id_for(a, s) for a, s in
                           schema.EXPECTED_RUN_ORDER],
        "failed": {},
        "all_runs_valid": True,
        "n_runs": 12,
        "runs": marker_runs,
    }
    marker.update(overrides)
    return marker


def test_aggregate_tie_break_within_005_loss_then_wall_then_params(tmp_path: Path):
    # Mean loss difference 0.002 <= 0.005; ARM6 has lower mean wall -> ARM6.
    losses = uniform_losses(3.0, -0.02, -0.018)
    summary, problems, _ = aggregate_valid(
        tmp_path / "a", losses=losses,
        walls={CONTROL: 3600.0, ARM12: 3700.0, ARM6: 3400.0})
    assert problems == []
    assert summary["overall"]["verdict"] == "PROMOTED"
    assert summary["overall"]["promoted_arms"] == [ARM12, ARM6]
    tb = summary["overall"]["tie_break"]
    assert tb["threshold_tie_break_used"] is True
    assert tb["stage"] == "lower_mean_wall_seconds"
    assert tb["winner"] == ARM6
    assert summary["overall"]["overall_winner"] == ARM6
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    # Same loss diff; ARM12 now has lower wall -> ARM12 wins.
    summary, problems, _ = aggregate_valid(
        tmp_path / "b", losses=losses,
        walls={CONTROL: 3600.0, ARM12: 3300.0, ARM6: 3400.0})
    assert problems == []
    assert summary["overall"]["tie_break"]["stage"] == \
        "lower_mean_wall_seconds"
    assert summary["overall"]["overall_winner"] == ARM12
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    # Same loss diff; equal mean wall -> lower expected params (ARM6).
    summary, problems, _ = aggregate_valid(
        tmp_path / "c", losses=losses,
        walls={CONTROL: 3600.0, ARM12: 3500.0, ARM6: 3500.0})
    assert problems == []
    assert summary["overall"]["tie_break"]["stage"] == \
        "lower_expected_params"
    assert summary["overall"]["tie_break"]["winner"] == ARM6
    assert summary["overall"]["overall_winner"] == ARM6
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    # Exactly at the 0.005 boundary counts as within the tie-break band.
    boundary = uniform_losses(3.0, -0.02, -0.015)
    summary, problems, _ = aggregate_valid(
        tmp_path / "d", losses=boundary,
        walls={CONTROL: 3600.0, ARM12: 3700.0, ARM6: 3400.0})
    assert problems == []
    assert summary["overall"]["tie_break"]["mean_loss_diff_nats"] == \
        pytest.approx(0.005, abs=1e-12)
    assert summary["overall"]["tie_break"]["threshold_tie_break_used"] is True
    assert summary["overall"]["overall_winner"] == ARM6
    assert watch.summary_problems(summary, CONFIG_PATH) == []


def test_aggregate_single_and_none_promoted_and_boundaries(tmp_path: Path):
    # Only ARM12 promotes (ARM6 has one positive per-seed delta).
    losses = uniform_losses(3.0, -0.05, -0.02)
    losses[(ARM6, SEEDS[2])] = 3.01
    summary, problems, _ = aggregate_valid(tmp_path / "a", losses=losses)
    assert problems == []
    assert summary["overall"]["verdict"] == "PROMOTED"
    assert summary["overall"]["overall_winner"] == ARM12
    assert summary["overall"]["tie_break"] is None
    assert summary["contrasts"][ARM12]["verdict"] == "PROMOTED"
    assert summary["contrasts"][ARM6]["verdict"] == "NO-GO"
    assert summary["overall"]["control_retained"] is False
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    # All deltas negative but mean not <= -0.01 -> NO-GO; control retained.
    summary, problems, _ = aggregate_valid(
        tmp_path / "b", losses=uniform_losses(3.0, -0.005, -0.004))
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["overall"]["verdict"] == "CONTROL_RETAINED"
    assert summary["overall"]["gate_pass"] is False
    assert summary["overall"]["control_retained"] is True
    assert summary["overall"]["overall_winner"] == CONTROL
    assert summary["overall"]["promoted_arms"] == []
    assert summary["overall"]["no_go_arms"] == [ARM12, ARM6]
    assert summary["overall"]["tie_break"] is None
    for arm in (ARM12, ARM6):
        c = summary["contrasts"][arm]
        assert c["verdict"] == "NO-GO"
        assert c["conditions"]["all_per_seed_deltas_strictly_negative"] is True
        assert c["conditions"]["mean_delta_lte_threshold"] is False
    assert watch.summary_problems(summary, CONFIG_PATH) == []

    # Threshold boundary: delta exactly ~-0.01 (2.99 - 3.0) passes; -0.0099
    # fails; -1e-13 is not strictly negative under the 1e-12 tolerance while
    # -1e-11 is negative but fails the mean threshold.
    summary, problems, _ = aggregate_valid(
        tmp_path / "c", losses=uniform_losses(3.0, -0.01, -0.01))
    assert problems == []
    assert summary["contrasts"][ARM12]["verdict"] == "PROMOTED"
    assert summary["contrasts"][ARM12]["conditions"][
        "mean_delta_lte_threshold"] is True
    summary, problems, _ = aggregate_valid(
        tmp_path / "d", losses=uniform_losses(3.0, -0.0099, -0.0099))
    assert problems == []
    assert summary["contrasts"][ARM12]["verdict"] == "NO-GO"
    assert summary["contrasts"][ARM12]["conditions"][
        "mean_delta_lte_threshold"] is False
    losses_zero = uniform_losses(3.0, -1e-13, -1e-13)
    summary, problems, _ = aggregate_valid(tmp_path / "e", losses=losses_zero)
    assert problems == []
    c = summary["contrasts"][ARM12]
    assert c["conditions"]["all_per_seed_deltas_strictly_negative"] is False
    assert c["verdict"] == "NO-GO"
    losses_tiny = uniform_losses(3.0, -1e-11, -1e-11)
    summary, problems, _ = aggregate_valid(tmp_path / "f", losses=losses_tiny)
    assert problems == []
    c = summary["contrasts"][ARM12]
    assert c["conditions"]["all_per_seed_deltas_strictly_negative"] is True
    assert c["conditions"]["mean_delta_lte_threshold"] is False
    assert c["verdict"] == "NO-GO"


def _mutate_json(path: Path, fn) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    obj = fn(obj)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def test_aggregate_fail_closed_tamper_missing_extra_duplicate(tmp_path: Path):
    cfg = load_cfg()
    base = make_artifacts(tmp_path / "base")
    cases = []

    # Missing expected run directory.
    def missing(art: Path):
        shutil.rmtree(art / schema.run_id_for(ARM6, SEEDS[1]))
    cases.append(("missing_run", missing))

    # Extra wrong-seed / wrong-arm artifact directories.
    def extra_seed(art: Path):
        (art / f"{CONTROL}_s20270119").mkdir()
    cases.append(("extra_seed", extra_seed))

    def extra_arm(art: Path):
        (art / f"modern_muon_16l512_s{SEEDS[0]}").mkdir()
    cases.append(("extra_arm", extra_arm))

    # Corrupt JSON.
    def corrupt_run(art: Path):
        p = art / schema.run_id_for(ARM12, SEEDS[0]) / "run.json"
        p.write_text("{not json", encoding="utf-8")
    cases.append(("corrupt_run", corrupt_run))

    # Duplicate JSON keys.
    def duplicate_key(art: Path):
        p = art / schema.run_id_for(CONTROL, SEEDS[0]) / "run.json"
        txt = p.read_text(encoding="utf-8")
        txt = txt.replace('"schema_version": 1,',
                          '"schema_version": 1,\n  "schema_version": 1,', 1)
        p.write_text(txt, encoding="utf-8")
    cases.append(("duplicate_key", duplicate_key))

    # eval.json with two list entries.
    def duplicate_eval_entry(art: Path):
        p = art / schema.run_id_for(ARM6, SEEDS[0]) / "eval.json"
        obj = json.loads(p.read_text(encoding="utf-8"))
        p.write_text(json.dumps([obj[0], obj[0]]), encoding="utf-8")
    cases.append(("duplicate_eval_entry", duplicate_eval_entry))

    # Missing eval.json.
    def missing_eval(art: Path):
        (art / schema.run_id_for(ARM12, SEEDS[2]) / "eval.json").unlink()
    cases.append(("missing_eval", missing_eval))

    # Tampered run/eval loss mismatch.
    def loss_mismatch(art: Path):
        _mutate_json(art / schema.run_id_for(ARM12, SEEDS[1]) / "eval.json",
                     lambda o: [dict(o[0], loss=o[0]["loss"] - 0.001)])
    cases.append(("eval_loss_mismatch", loss_mismatch))

    # Tampered params in eval.json.
    def params_mismatch(art: Path):
        _mutate_json(art / schema.run_id_for(ARM6, SEEDS[1]) / "eval.json",
                     lambda o: [dict(o[0], params=o[0]["params"] + 1)])
    cases.append(("params_mismatch", params_mismatch))

    # Tampered eval config geometry.
    def eval_config_geometry(art: Path):
        def f(o):
            e = dict(o[0])
            e["config"] = dict(e["config"], dim=768)
            return [e]
        _mutate_json(art / schema.run_id_for(ARM12, SEEDS[3]) / "eval.json", f)
    cases.append(("eval_config_geometry", eval_config_geometry))

    # Tampered optimizer metadata.
    def opt_mismatch(art: Path):
        _mutate_json(art / schema.run_id_for(ARM12, SEEDS[0]) / "run.json",
                     lambda r: dict(r, optimizer_name="adamw"))
    cases.append(("optimizer_name", opt_mismatch))

    def opt_lr(art: Path):
        def f(r):
            oc = dict(r["optimizer_config"])
            oc["muon_lr"] = 0.01
            return dict(r, optimizer_config=oc)
        _mutate_json(art / schema.run_id_for(ARM6, SEEDS[0]) / "run.json", f)
    cases.append(("optimizer_lr", opt_lr))

    # Tampered checkpoint metadata.
    def ckpt_params(art: Path):
        def f(r):
            ck = dict(r["checkpoint"], params=r["checkpoint"]["params"] + 5)
            return dict(r, checkpoint=ck)
        _mutate_json(art / schema.run_id_for(CONTROL, SEEDS[1]) / "run.json", f)
    cases.append(("checkpoint_params", ckpt_params))

    # Tampered config hash in run.json.
    def config_hash(art: Path):
        _mutate_json(art / schema.run_id_for(CONTROL, SEEDS[2]) / "run.json",
                     lambda r: dict(r, config_sha256_lf="0" * 64))
    cases.append(("config_hash", config_hash))

    # Tampered seed / arm / run index.
    def wrong_seed(art: Path):
        _mutate_json(art / schema.run_id_for(ARM6, SEEDS[2]) / "run.json",
                     lambda r: dict(r, seed=SEEDS[1]))
    cases.append(("wrong_seed", wrong_seed))

    def wrong_arm(art: Path):
        _mutate_json(art / schema.run_id_for(ARM12, SEEDS[1]) / "run.json",
                     lambda r: dict(r, arm=ARM6))
    cases.append(("wrong_arm", wrong_arm))

    # Tampered command flag.
    def cmd_muon_lr(art: Path):
        def f(r):
            cmd = list(r["cmd"])
            cmd[cmd.index("--muon-lr") + 1] = "0.01"
            return dict(r, cmd=cmd)
        _mutate_json(art / schema.run_id_for(ARM12, SEEDS[0]) / "run.json", f)
    cases.append(("cmd_muon_lr", cmd_muon_lr))

    # Missing peak memory.
    def missing_peak(art: Path):
        _mutate_json(art / schema.run_id_for(ARM6, SEEDS[3]) / "run.json",
                     lambda r: dict(r, peak_memory_mib=None))
    cases.append(("missing_peak", missing_peak))

    # Missing required run field.
    def missing_field(art: Path):
        def f(r):
            r = dict(r)
            r.pop("optimizer_config", None)
            return r
        _mutate_json(art / schema.run_id_for(CONTROL, SEEDS[0]) / "run.json", f)
    cases.append(("missing_optimizer_config", missing_field))

    for label, fn in cases:
        work = tmp_path / f"case_{label}"
        shutil.copytree(base, work)
        fn(work)
        summary, problems = agg.aggregate(work, CONFIG_PATH)
        assert problems, f"{label} not rejected"
        assert is_no_data(summary), (label, summary["overall"])
        assert summary["integrity_status"] == "FAILED"
        for arm in (ARM12, ARM6):
            assert summary["contrasts"][arm]["verdict"] == "NO-DATA", label
        # Aggregate CLI must exit nonzero on integrity failure.
        out = tmp_path / f"summary_{label}.json"
        rc = agg.main(["--artifacts", str(work), "--config",
                       str(CONFIG_PATH), "--out", str(out)])
        assert rc == 1, label
        assert out.is_file()
        bad = json.loads(out.read_text(encoding="utf-8"))
        assert is_no_data(bad), label


def test_aggregate_invalid_config_and_cli_atomicity(tmp_path: Path):
    art = make_artifacts(tmp_path / "artifacts")
    bad_cfg = load_cfg()
    bad_cfg["seeds"][0] = 20270114
    bad_cfg_path = tmp_path / "bad_config.json"
    bad_cfg_path.write_text(json.dumps(bad_cfg, indent=2) + "\n",
                            encoding="utf-8")
    summary, problems = agg.aggregate(art, bad_cfg_path)
    assert problems
    assert is_no_data(summary)
    assert summary["config_validation"]["ok"] is False
    assert summary["overall"]["no_data_runs"] == []
    # Missing config file.
    summary, problems = agg.aggregate(art, tmp_path / "nope.json")
    assert problems and is_no_data(summary)

    # Valid data -> aggregate rc 0 even for CONTROL_RETAINED (NO-GO) verdict.
    art_nogo = make_artifacts(
        tmp_path / "artifacts_nogo",
        losses=uniform_losses(3.0, -0.005, -0.006))
    out = tmp_path / "nogo_summary.json"
    rc = agg.main(["--artifacts", str(art_nogo), "--config",
                   str(CONFIG_PATH), "--out", str(out)])
    assert rc == 0
    nog = json.loads(out.read_text(encoding="utf-8"))
    assert nog["integrity_ok"] is True
    assert nog["overall"]["verdict"] == "CONTROL_RETAINED"
    assert not out.with_name(out.name + ".tmp").exists()

    # Stale summary at --out is removed/replaced even when integrity fails.
    stale = tmp_path / "stale_summary.json"
    stale.write_text('{"stale": true}', encoding="utf-8")
    corrupt = tmp_path / "corrupt_art"
    shutil.copytree(art, corrupt)
    (corrupt / schema.run_id_for(ARM12, SEEDS[0]) / "run.json").write_text(
        "{broken", encoding="utf-8")
    rc = agg.main(["--artifacts", str(corrupt), "--config",
                   str(CONFIG_PATH), "--out", str(stale)])
    assert rc == 1
    obj = json.loads(stale.read_text(encoding="utf-8"))
    assert obj.get("stale") is None
    assert is_no_data(obj)
    assert not stale.with_name(stale.name + ".tmp").exists()


# ---------------------------------------------------------------------------
# Runner checkpoint metadata / skip-valid resume / atomic writes
# ---------------------------------------------------------------------------

def checkpoint_info_for(cfg: dict, arm: str) -> dict:
    return {
        "step": cfg["recipe"]["steps"],
        "seen": cfg["recipe"]["tokens"],
        "params": cfg["arms"][arm]["expected_params"],
        "config": copy.deepcopy(cfg["arms"][arm]["expected_config_subset"]),
        "optimizer_name": "muon",
        "optimizer_config": {
            **schema.EXPECTED_MUON_OPTIMIZER_CONFIG,
            "betas": [0.9, 0.95],
            "eps": 1e-8,
            "weight_decay": 0.1,
        },
        "base_lr": cfg["recipe"]["lr"],
        "warmup": cfg["recipe"]["warmup"],
    }


def test_runner_checkpoint_metadata_validation():
    cfg = load_cfg()
    for arm in ARMS:
        info = checkpoint_info_for(cfg, arm)
        assert runner.checkpoint_optimizer_problems(cfg, arm, info) == []
        assert runner.checkpoint_matches_expected(cfg, arm, info) is True
        assert runner.verified_optimizer_config(info) == \
            schema.EXPECTED_MUON_OPTIMIZER_CONFIG

    arm = ARM12
    good = checkpoint_info_for(cfg, arm)
    mutations = [
        lambda i: i.__setitem__("optimizer_name", "adamw"),
        lambda i: i.__setitem__("optimizer_name", None),
        lambda i: i["optimizer_config"].__setitem__("muon_lr", 0.01),
        lambda i: i["optimizer_config"].__setitem__("muon_momentum", 0.9),
        lambda i: i["optimizer_config"].__setitem__("muon_ns_steps", 4),
        lambda i: i["optimizer_config"].__setitem__("muon_nesterov", False),
        lambda i: i["optimizer_config"].__setitem__("muon_wd", 0.0),
        lambda i: i["optimizer_config"].__setitem__("muon_scale", "rms"),
        lambda i: i["optimizer_config"].__setitem__("betas", [0.9, 0.99]),
        lambda i: i["optimizer_config"].__setitem__("weight_decay", 0.0),
        lambda i: i["optimizer_config"].__setitem__("eps", 1e-6),
        lambda i: i["optimizer_config"].pop("muon_wd"),
        lambda i: i.__setitem__("optimizer_config", None),
        lambda i: i.__setitem__("base_lr", 3e-4),
        lambda i: i.__setitem__("warmup", 20),
        lambda i: i.__setitem__("params", 63027047),
        lambda i: i.__setitem__("step", 3051),
        lambda i: i.__setitem__("seen", 400031743),
        lambda i: i.__setitem__("config", dict(i["config"], dim=768)),
        lambda i: i.__setitem__("config", dict(i["config"], ff=2048)),
        lambda i: i.__setitem__("config", None),
    ]
    for idx, mutate in enumerate(mutations):
        bad = copy.deepcopy(good)
        mutate(bad)
        assert runner.checkpoint_matches_expected(cfg, arm, bad) is False, idx
        if idx <= 14:
            assert runner.checkpoint_optimizer_problems(cfg, arm, bad), idx
        else:
            assert runner.checkpoint_optimizer_problems(cfg, arm, bad) == [], idx
    assert runner.checkpoint_matches_expected(cfg, arm, None) is False
    assert runner.checkpoint_optimizer_problems(cfg, arm, None)


def test_runner_skip_valid_resume_writes_marker_and_status(
    tmp_path: Path, monkeypatch):
    cfg = load_cfg()
    ws = tmp_path / "workspace"
    art = make_artifacts(ws / "artifacts")
    before_hashes = {
        p.relative_to(ws).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in art.rglob("*.json")
    }
    # Dummy final checkpoints for skip-check metadata lookup; _checkpoint_info
    # is patched to return matching checkpoint metadata per run.
    for arm in ARMS:
        for seed in SEEDS:
            ck = ws / "artifacts" / schema.run_id_for(arm, seed) / "ckpt" / \
                "model.pt"
            ck.parent.mkdir(parents=True, exist_ok=True)
            ck.write_bytes(b"dummy")

    def fake_checkpoint_info(path: Path, logfile):
        rid = path.parent.parent.name
        for arm in sorted(ARMS, key=len, reverse=True):
            if rid.startswith(arm + "_s"):
                return checkpoint_info_for(cfg, arm)
        return None

    monkeypatch.setattr(runner, "verify_bundle_pins",
                        lambda *a, **k: [])
    monkeypatch.setattr(runner, "preflight_arms",
                        lambda *a, **k: ([], {}))
    monkeypatch.setattr(runner, "download_shard",
                        lambda *a, **k: None)
    monkeypatch.setattr(runner, "verify_corpus",
                        lambda path, cfg_, log: {
                            "bytes": cfg_["corpus"]["shard_bytes"],
                            "tokens": cfg_["corpus"]["shard_tokens"],
                            "min_id": 0, "max_id": 8191,
                            "out_of_vocab": 0,
                            "sha256": PINNED_SHARD,
                            "verified_utc": runner.now_utc(),
                        })
    monkeypatch.setattr(runner, "_checkpoint_info", fake_checkpoint_info)
    # Tokenizer JSON needed before corpus verification in runner main.
    tok = ws / "data" / "chat_en_bpe8k.json"
    tok.parent.mkdir(parents=True, exist_ok=True)
    tok.write_text('{"version": "1.0"}', encoding="utf-8")

    rc = runner.main(["--config", str(CONFIG_PATH), "--workspace", str(ws)])
    assert rc == 0
    status = json.loads((ws / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "done"
    assert status["completed_runs"] == [
        schema.run_id_for(a, s) for a, s in schema.EXPECTED_RUN_ORDER]
    assert status["failed"] == {}
    assert status["harness"] == schema.EXPECTED_HARNESS
    assert status["control_arm"] == CONTROL
    assert status["depth_arms"] == [ARM12, ARM6]
    marker = json.loads(
        (ws / "artifacts" / "validated_complete.json").read_text(
            encoding="utf-8"))
    assert watch.completion_marker_problems(marker, raw_config_sha()) == []
    pod_summary = json.loads(
        (ws / "artifacts" / "pod_summary.json").read_text(encoding="utf-8"))
    assert pod_summary["completed_runs"] == status["completed_runs"]
    # No run.json/eval.json was rewritten (skip-valid preserved exact bytes).
    after_hashes = {
        p.relative_to(ws).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in art.rglob("*.json")
        if p.name in ("run.json", "eval.json")
    }
    for rel, digest in before_hashes.items():
        if rel.endswith(("run.json", "eval.json")):
            assert after_hashes[rel] == digest
    # Atomic writes leave no .tmp files.
    assert not list(ws.rglob("*.tmp"))
    # Running again is idempotent and still skips everything.
    rc2 = runner.main(["--config", str(CONFIG_PATH), "--workspace", str(ws)])
    assert rc2 == 0
    assert not list(ws.rglob("*.tmp"))


# ---------------------------------------------------------------------------
# Watcher behavior (fake remote transport)
# ---------------------------------------------------------------------------

def make_fake_extract_tar(cfg: dict, path: Path, *,
                          losses: dict | None = None) -> dict:
    """Build a tar containing the expected remote-root layout."""
    stage = path.parent / (path.stem + "_stage")
    art = make_artifacts(stage / "artifacts", losses=losses)
    status = {
        "harness": schema.EXPECTED_HARNESS,
        "round": schema.EXPECTED_ROUND,
        "name": schema.EXPECTED_NAME,
        "seeds": SEEDS,
        "config_sha256": raw_config_sha(),
        "config_sha256_lf": schema.EXPECTED_CONFIG_LF_SHA256,
        "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "source_manifest_sha256": schema.EXPECTED_SOURCE_MANIFEST_SHA256,
        "state": "done",
        "failed": {},
        "completed_runs": [schema.run_id_for(a, s) for a, s in
                           schema.EXPECTED_RUN_ORDER],
        "total_runs": 12,
        "control_arm": CONTROL,
        "depth_arms": [ARM12, ARM6],
        "summary": "/workspace/depthwidth/artifacts/pod_summary.json",
    }
    (stage / "status.json").write_text(
        json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (stage / "artifacts" / "pod_summary.json").write_text(
        json.dumps({"completed_runs": status["completed_runs"],
                    "failed": {}}, indent=2) + "\n", encoding="utf-8")
    (stage / "artifacts" / "corpus_meta.json").write_text(
        json.dumps({"bytes": 1000000000, "tokens": 500000000,
                    "sha256": PINNED_SHARD}, indent=2) + "\n",
        encoding="utf-8")
    (stage / "pins.json").write_text(
        json.dumps({"harness": schema.EXPECTED_HARNESS}, indent=2) + "\n",
        encoding="utf-8")
    (stage / "research").mkdir(exist_ok=True)
    for rel in (
            "research/depth_width_screen_config.json",
            "research/depth_width_screen_runner.py",
            "research/depth_width_screen_schema.py",
            "research/depth_width_screen_aggregate.py",
            "research/depth_width_screen_watch.py"):
        shutil.copy2(REPO / rel, stage / rel)
    for seed in SEEDS:
        for arm in ARMS:
            rid = schema.run_id_for(arm, seed)
            rdir = stage / "artifacts" / rid
            (rdir / "train_console.log").write_text("{}", encoding="utf-8")
            (rdir / "eval_console.log").write_text("{}", encoding="utf-8")
    runs = {}
    for arm in ARMS:
        for seed in SEEDS:
            rid = schema.run_id_for(arm, seed)
            rdir = stage / "artifacts" / rid
            runs[rid] = {
                "run_json_sha256": hashlib.sha256(
                    (rdir / "run.json").read_bytes()).hexdigest(),
                "eval_json_sha256": hashlib.sha256(
                    (rdir / "eval.json").read_bytes()).hexdigest(),
                "checkpoint": f"/workspace/depthwidth/artifacts/{rid}/ckpt/model.pt",
                "checkpoint_exists": True,
            }
    marker = watch_marker(runs)
    (stage / "artifacts" / "validated_complete.json").write_text(
        json.dumps(marker, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    with tarfile.open(path, "w:gz") as tf:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                tf.add(p, arcname=p.relative_to(stage).as_posix())
    return {"status": status, "marker": marker, "stage": stage, "runs": runs}


def write_pod_info(path: Path) -> None:
    path.write_text(json.dumps({
        "id": "pod-123", "huid": "huid-abc", "name": "atomzero-depthwidth",
        "ip": "203.0.113.7", "ports": {"22": 40222},
    }), encoding="utf-8")


@contextlib.contextmanager
def redirect_watch_stdout():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        yield buf


def test_watcher_defaults_helpers_and_safe_extract(tmp_path: Path):
    args = watch.parse_args([])
    assert Path(args.config).name == "depth_width_screen_config.json"
    assert args.remote_root == "/workspace/depthwidth"
    assert args.remote_tar == "/workspace/depthwidth_results.tar.gz"
    assert args.timeout_hours == 14.0
    cmd = watch.build_remote_tar_command(
        args.remote_root, args.remote_tar)
    assert "--exclude='artifacts/*/ckpt/model*.pt'" in cmd
    assert cmd.index("--exclude='artifacts/*/ckpt/model*.pt'") < cmd.index(
        "-C")
    for token in ("artifacts", "status.json", "pins.json",
                  "research/depth_width_screen_config.json",
                  "research/depth_width_screen_runner.py",
                  "research/depth_width_screen_schema.py",
                  "research/depth_width_screen_aggregate.py",
                  "research/depth_width_screen_watch.py"):
        assert token in cmd
    req = watch.build_remote_required_files_command(args.remote_root)
    assert "artifacts/validated_complete.json" in req
    for rid in [schema.run_id_for(a, s) for a, s in
                schema.EXPECTED_RUN_ORDER]:
        assert f"artifacts/{rid}/run.json" in req
        assert f"artifacts/{rid}/eval.json" in req
        assert f"artifacts/{rid}/ckpt/model.pt" in req

    # Marker validation.
    marker = watch_marker({schema.run_id_for(a, s): {}
                           for a, s in schema.EXPECTED_RUN_ORDER})
    assert watch.completion_marker_problems(marker, raw_config_sha()) == []
    bad = copy.deepcopy(marker)
    bad["completed_runs"] = bad["completed_runs"][:-1]
    assert watch.completion_marker_problems(bad)
    bad = copy.deepcopy(marker)
    bad["runs"].pop(next(iter(bad["runs"])))
    assert watch.completion_marker_problems(bad)
    bad = copy.deepcopy(marker)
    bad["all_runs_valid"] = False
    assert watch.completion_marker_problems(bad)
    bad = copy.deepcopy(marker)
    bad["config_sha256_lf"] = "0" * 64
    assert watch.completion_marker_problems(bad)

    # Pod identity helpers fail closed.
    assert watch.parse_pods_json(
        '[{"id":"a","huid":"b","name":"c"}]') == [
        {"id": "a", "huid": "b", "name": "c"}]
    for bad_raw in ("", "not json", "{}", '[1]', '[{"id":"a"}]'):
        with pytest.raises(Exception):
            watch.parse_pods_json(bad_raw)
    pods = [{"id": "other", "huid": "other", "name": "atomzero-depthwidth-2"}]
    assert watch.pod_absent_from_ps(
        pods, "atomzero-depthwidth", "pod-123", "huid-abc") is True
    assert watch.pod_absent_from_ps(
        [{"id": "pod-123", "huid": "x", "name": "y"}],
        "atomzero-depthwidth", "pod-123", "huid-abc") is False
    assert watch.pod_absent_from_ps(
        [{"id": "x", "huid": "huid-abc", "name": "y"}],
        "atomzero-depthwidth", "pod-123", "huid-abc") is False
    assert watch.pod_absent_from_ps(None, "a", "b", "c") is False

    # Safe tar extraction rejects traversal and links.
    good_tar = tmp_path / "good.tar.gz"
    with tarfile.open(good_tar, "w:gz") as tf:
        data = b"ok"
        ti = tarfile.TarInfo("a/b.txt")
        ti.size = len(data)
        tf.addfile(ti, io.BytesIO(data))
    out = tmp_path / "extract_good"
    files = watch.safe_extract_tar(good_tar, out)
    assert [p.name for p in files] == ["b.txt"]
    for bad_name, kind in (("../evil", "reg"), ("/abs", "reg"),
                           ("a/b", "sym")):
        bad_tar = tmp_path / f"bad_{kind}_{bad_name.replace('/', '_')}.tar.gz"
        with tarfile.open(bad_tar, "w:gz") as tf:
            ti = tarfile.TarInfo(bad_name)
            if kind == "sym":
                ti.type = tarfile.SYMTYPE
                ti.linkname = "target"
                tf.addfile(ti)
            else:
                ti.size = 1
                tf.addfile(ti, io.BytesIO(b"x"))
        with pytest.raises(ValueError):
            watch.safe_extract_tar(bad_tar, tmp_path / "extract_bad")


def test_watcher_done_downloads_validates_destroys_and_writes_done(
    tmp_path: Path, monkeypatch):
    bucket: dict = {}

    def fake_run(cmd, timeout=120):
        if cmd[0] == "ssh":
            remote = cmd[-1]
            if "status.json 2>/dev/null" in remote:
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps(bucket["status"]) +
                    "\n__DRIVER_ALIVE__=1\n", "")
            if remote.startswith("cat ") and \
                    "validated_complete.json" in remote:
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps(bucket["marker"]), "")
            if remote.startswith("tar -czf"):
                return subprocess.CompletedProcess(cmd, 0, "", "")
            if "MISSING:" in remote:
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return subprocess.CompletedProcess(cmd, 1, "", "unexpected ssh")
        if cmd[0] == "scp":
            shutil.copy2(bucket["template_tar"], cmd[-1])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd[0] == "lium":
            if "rm" in cmd:
                return subprocess.CompletedProcess(cmd, 0, "removed", "")
            if "ps" in cmd:
                return subprocess.CompletedProcess(cmd, 0, "[]", "")
            return subprocess.CompletedProcess(cmd, 1, "", "")
        # Aggregate invocation: run the real local aggregate in-process.
        if any(str(x).endswith("depth_width_screen_aggregate.py")
               for x in cmd):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = agg.main(cmd[2:])
            return subprocess.CompletedProcess(cmd, rc, buf.getvalue(), "")
        return subprocess.CompletedProcess(cmd, 1, "", "unexpected cmd")

    monkeypatch.setattr(watch, "run", fake_run)
    template = tmp_path / "remote.tar.gz"
    info = make_fake_extract_tar(load_cfg(), template)
    bucket.update(status=info["status"], marker=info["marker"],
                  template_tar=template)
    pod_info = tmp_path / "pod_info.json"
    write_pod_info(pod_info)
    out_dir = tmp_path / "out"
    with redirect_watch_stdout() as buf:
        rc = watch.main([
            "--pod-info", str(pod_info), "--out-dir", str(out_dir),
            "--config", str(CONFIG_PATH), "--poll-seconds", "0.01",
            "--timeout-hours", "0.1",
        ])
    assert rc == 0
    done = json.loads(
        (out_dir / "depthwidth_watch_done.json").read_text(encoding="utf-8"))
    assert done["summary_overall"]["verdict"] == "PROMOTED"
    assert done["summary_overall"]["overall_winner"] == ARM12
    assert done["overall_verdict"] == "PROMOTED"
    assert done["overall_winner"] == ARM12
    assert done["pod_removed_verified"] is True
    assert done["aggregate_rc"] == 0
    assert done["artifact_files"] > 0
    summary = json.loads(
        (out_dir / "depthwidth_summary.json").read_text(encoding="utf-8"))
    assert summary["integrity_ok"] is True
    assert watch.summary_problems(summary, CONFIG_PATH) == []
    assert (out_dir / "depthwidth_artifacts" / "artifacts" /
            "validated_complete.json").is_file()
    assert not (out_dir / "depthwidth_watch_failed.json").exists()
    assert "WATCH_DONE" in buf.getvalue()


def test_watcher_timeout_and_aggregate_failure_never_done(
    tmp_path: Path, monkeypatch):
    def make_fake(template_tar, mode: str):
        state = {"probes": 0}

        def fake_run(cmd, timeout=120):
            if cmd[0] == "ssh":
                remote = cmd[-1]
                if "status.json 2>/dev/null" in remote:
                    state["probes"] += 1
                    if mode == "aggregate_fail":
                        st = {
                            "harness": schema.EXPECTED_HARNESS,
                            "round": schema.EXPECTED_ROUND,
                            "name": schema.EXPECTED_NAME,
                            "seeds": SEEDS,
                            "config_sha256": raw_config_sha(),
                            "config_sha256_lf":
                                schema.EXPECTED_CONFIG_LF_SHA256,
                            "config_canonical_sha256":
                                schema.EXPECTED_CONFIG_CANONICAL_SHA256,
                            "source_manifest_sha256":
                                schema.EXPECTED_SOURCE_MANIFEST_SHA256,
                            "state": "done",
                            "failed": {},
                            "completed_runs": [
                                schema.run_id_for(a, s)
                                for a, s in schema.EXPECTED_RUN_ORDER],
                            "total_runs": 12,
                            "control_arm": CONTROL,
                            "depth_arms": [ARM12, ARM6],
                        }
                    else:
                        st = {
                            "harness": schema.EXPECTED_HARNESS,
                            "state": "training", "step": 10, "tokens": 1024,
                            "completed_runs": [], "failed": {},
                        }
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps(st) +
                        "\n__DRIVER_ALIVE__=1\n", "")
                if remote.startswith("cat ") and \
                        "validated_complete.json" in remote:
                    return subprocess.CompletedProcess(
                        cmd, 0, json.dumps(bucket_marker), "")
                if "--ignore-failed-read" in remote:
                    return subprocess.CompletedProcess(cmd, 1, "", "diag skip")
                if remote.startswith("tar -czf"):
                    return subprocess.CompletedProcess(cmd, 0, "", "")
                if "MISSING:" in remote:
                    return subprocess.CompletedProcess(cmd, 0, "", "")
                return subprocess.CompletedProcess(cmd, 1, "", "")
            if cmd[0] == "scp":
                shutil.copy2(template_tar, cmd[-1])
                return subprocess.CompletedProcess(cmd, 0, "", "")
            if cmd[0] == "lium":
                if "rm" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, "removed", "")
                if "ps" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, "[]", "")
            if any(str(x).endswith("depth_width_screen_aggregate.py")
                   for x in cmd):
                if mode == "aggregate_fail":
                    return subprocess.CompletedProcess(cmd, 1, "boom", "")
                return subprocess.CompletedProcess(cmd, 0, "{}", "")
            return subprocess.CompletedProcess(cmd, 1, "", "")
        return fake_run

    cfg = load_cfg()
    pod_info = tmp_path / "pod.json"
    write_pod_info(pod_info)
    template = tmp_path / "remote.tar.gz"
    info = make_fake_extract_tar(cfg, template)
    bucket_marker = info["marker"]
    template_done = types.SimpleNamespace(
        status=info["status"], marker=info["marker"])
    del template_done

    # Timeout: stale done file must be cleared and never rewritten as done.
    out_timeout = tmp_path / "timeout_out"
    out_timeout.mkdir()
    (out_timeout / "depthwidth_watch_done.json").write_text(
        '{"stale":"done"}', encoding="utf-8")
    monkeypatch.setattr(watch, "run", make_fake(template, "timeout"))
    with redirect_watch_stdout():
        rc = watch.main([
            "--pod-info", str(pod_info), "--out-dir", str(out_timeout),
            "--config", str(CONFIG_PATH), "--poll-seconds", "0.02",
            "--timeout-hours", "0.0001",
        ])
    assert rc == 1
    assert not (out_timeout / "depthwidth_watch_done.json").exists()
    fail = json.loads(
        (out_timeout / "depthwidth_watch_failed.json").read_text(
            encoding="utf-8"))
    assert fail["reason"] == "watch_timeout"
    assert fail["pod_removed_verified"] is True

    # Aggregate failure after successful download -> failed JSON, no done.
    out_agg = tmp_path / "agg_out"
    monkeypatch.setattr(watch, "run", make_fake(template, "aggregate_fail"))
    with redirect_watch_stdout():
        rc = watch.main([
            "--pod-info", str(pod_info), "--out-dir", str(out_agg),
            "--config", str(CONFIG_PATH), "--poll-seconds", "0.01",
            "--timeout-hours", "0.1",
        ])
    assert rc == 1
    assert not (out_agg / "depthwidth_watch_done.json").exists()
    fail = json.loads(
        (out_agg / "depthwidth_watch_failed.json").read_text(
            encoding="utf-8"))
    assert fail["reason"] == "aggregate_failed"
    assert fail["aggregate_rc"] == 1
    assert fail["pod_removed_verified"] is True


def test_watcher_summary_problems_rejects_inconsistent_summary(tmp_path: Path):
    summary, problems, _ = aggregate_valid(tmp_path)
    assert problems == []
    assert watch.summary_problems(summary, CONFIG_PATH) == []
    mutations = [
        lambda s: s["overall"].__setitem__("overall_winner", ARM6),
        lambda s: s["overall"].__setitem__("verdict", "CONTROL_RETAINED"),
        lambda s: s["overall"].__setitem__("control_retained", True),
        lambda s: s["contrasts"][ARM12].__setitem__("verdict", "NO-GO"),
        lambda s: s["contrasts"][ARM12]["per_seed_deltas_nats"].__setitem__(
            0, 0.1),
        lambda s: s["overall"].__setitem__("tie_break", None),
        lambda s: s["overall"]["tie_break"].__setitem__("winner", ARM6),
        lambda s: s["runs"][schema.run_id_for(CONTROL, SEEDS[0])].__setitem__(
            "valid", False),
        lambda s: s["per_seed"].pop(str(SEEDS[3])),
        lambda s: s["aggregate"].__setitem__("n_runs_valid", 11),
        lambda s: s.__setitem__("integrity_ok", False),
        lambda s: s["config_validation"].__setitem__("ok", False),
    ]
    for idx, mutate in enumerate(mutations):
        bad = copy.deepcopy(summary)
        mutate(bad)
        assert watch.summary_problems(bad, CONFIG_PATH), idx


# ---------------------------------------------------------------------------
# Bundle builder / pins / manifest / prereg doc
# ---------------------------------------------------------------------------

def test_bundle_builder_pins_manifest_and_preflight(tmp_path: Path):
    cfg = load_cfg()
    out_dir = tmp_path / "bundle"
    tar_path = tmp_path / "depth_width_bundle.tar"
    manifest = tmp_path / "depth_width_bundle_sha256.txt"
    result = bundle.build_bundle(
        CONFIG_PATH, out_dir, tar_path, None, REPO, None,
        manifest_path=manifest)
    assert result["harness"] == schema.EXPECTED_HARNESS
    assert result["round"] == cfg["round"]
    assert result["name"] == cfg["name"]
    assert result["seeds"] == SEEDS
    assert result["tar_bytes"] == tar_path.stat().st_size
    assert result["tar_sha256"] == hashlib.sha256(
        tar_path.read_bytes()).hexdigest()
    assert result["config_sha256"] == raw_config_sha()
    assert result["config_sha256_lf"] == schema.EXPECTED_CONFIG_LF_SHA256
    assert result["config_canonical_sha256"] == \
        schema.EXPECTED_CONFIG_CANONICAL_SHA256
    assert result["source_manifest_sha256"] == \
        schema.EXPECTED_SOURCE_MANIFEST_SHA256
    pins = json.loads((out_dir / "pins.json").read_text(encoding="utf-8"))
    assert pins["harness"] == schema.EXPECTED_HARNESS
    assert pins["arms"] == [CONTROL, ARM12, ARM6]
    assert pins["seeds"] == SEEDS
    assert pins["config_sha256"] == raw_config_sha()
    assert pins["config_sha256_lf"] == schema.EXPECTED_CONFIG_LF_SHA256
    assert pins["config_canonical_sha256"] == \
        schema.EXPECTED_CONFIG_CANONICAL_SHA256
    assert pins["source_manifest_sha256"] == \
        schema.EXPECTED_SOURCE_MANIFEST_SHA256
    assert pins["capacity_match"]["tolerance_pct"] == 0.55
    for item in pins["files"]:
        p = out_dir / item["path"]
        assert p.is_file(), item["path"]
        assert p.stat().st_size == item["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    for arm in ARMS:
        for rel in schema.ARM_SOURCE_FILES:
            assert (out_dir / "arms" / arm / rel).is_file(), (arm, rel)
    for name in ("check_env.py", "status_depthwidth.py",
                 "start_depthwidth.sh", "start.sh", "pins.json"):
        assert (out_dir / name).is_file(), name
    start = (out_dir / "start_depthwidth.sh").read_text(encoding="utf-8")
    assert "/workspace/depthwidth" in start
    assert "depth_width_screen_config.json" in start
    assert "depth_width_screen_runner.py" in start
    status_src = (out_dir / "status_depthwidth.py").read_text(
        encoding="utf-8")
    assert "/workspace/depthwidth" in status_src
    assert "validated_complete" in status_src
    assert "pod_summary" in status_src
    log = tmp_path / "pins.log"
    assert runner.verify_bundle_pins(
        out_dir, cfg, out_dir / "research" /
        "depth_width_screen_config.json", log) == []
    # Manifest verification is independent of git/worktree HEAD.
    assert manifest.is_file()
    assert bundle.verify_tar_manifest(tar_path, manifest) == []
    manifest_text = manifest.read_text(encoding="utf-8")
    assert f"tar_sha256={result['tar_sha256']}" in manifest_text
    assert f"tar_bytes={result['tar_bytes']}" in manifest_text
    # Tampered tar/manifest detected.
    tampered_manifest = tmp_path / "tampered_manifest.txt"
    tampered_manifest.write_text(
        manifest_text.replace(result["tar_sha256"], "0" * 64),
        encoding="utf-8")
    assert bundle.verify_tar_manifest(tar_path, tampered_manifest)
    # Extract tar and run the pod-side check_env + runner preflight-only in an
    # isolated directory (no repo imports).
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    with tarfile.open(tar_path, "r:gz") as tf:
        tf.extractall(extracted)
    assert (extracted / "research" /
            "depth_width_screen_config.json").is_file()
    chk = subprocess.run(
        [sys.executable, "check_env.py", "--bundle", str(extracted),
         "--pins", str(extracted / "pins.json"), "--skip-cuda",
         "--skip-torch"],
        cwd=str(extracted), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    assert chk.returncode == 0, chk.stdout + chk.stderr
    pre = subprocess.run(
        [sys.executable, str(extracted / "research" /
                             "depth_width_screen_runner.py"),
         "--config", str(extracted / "research" /
                         "depth_width_screen_config.json"),
         "--workspace", str(extracted), "--preflight-only"],
        cwd=str(extracted), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300)
    assert pre.returncode == 0, pre.stdout[-4000:] + pre.stderr[-2000:]
    report = json.loads(pre.stdout[pre.stdout.index("{"):])
    assert report["ok"] is True and report["pins_ok"] is True
    assert report["config_valid"] is True
    assert set(report["arms"]) == set(ARMS)


def test_prereg_doc_records_current_hashes_and_freeze_state():
    doc = REPO / "docs" / "DEPTH_WIDTH_SCREEN_PREREG.md"
    assert doc.is_file(), "PREREG doc missing"
    text = doc.read_text(encoding="utf-8")
    tracked = [
        "research/depth_width_screen_schema.py",
        "research/depth_width_screen_runner.py",
        "research/depth_width_screen_aggregate.py",
        "research/depth_width_screen_watch.py",
        "research/build_depth_width_screen_bundle.py",
        "research/depth_width_screen_config.json",
        "tests/test_depth_width_screen.py",
    ]
    for rel in tracked:
        digest = lf_sha(REPO / rel)
        assert digest in text, f"PREREG missing current LF sha256 for {rel}"
    cfg = load_cfg()
    digest = canonical_sha(cfg)
    assert digest in text, "PREREG missing canonical config sha256"
    assert schema.EXPECTED_CONFIG_LF_SHA256 in text
    assert schema.EXPECTED_CONFIG_CANONICAL_SHA256 in text
    assert schema.EXPECTED_SOURCE_MANIFEST_SHA256 in text
    for needle in (
            "20270115", "20270116", "20270117", "20270118",
            "63,027,047", "63,367,427", "62,843,609",
            "modern_muon_8l768_control", "modern_muon_12l640",
            "modern_muon_6l896", "PROMOTED", "NO-GO", "CONTROL_RETAINED",
            "NO-DATA", "0.55%", "0.005", "no GPU training",
            "no pod launch", "/workspace/depthwidth", "14 h", "$4.50"):
        assert needle in text, f"PREREG missing {needle!r}"


# ---------------------------------------------------------------------------
# Aggregate main smoke / report fields
# ---------------------------------------------------------------------------

def test_summary_reports_all_arms_metrics_and_no_claim(tmp_path: Path):
    losses = uniform_losses(3.0, -0.02, -0.015)
    summary, problems, _ = aggregate_valid(tmp_path, losses=losses)
    assert problems == []
    for arm in ARMS:
        a = summary["aggregate"]["arms"][arm]
        assert a["mean_eval_loss_nats"] is not None
        assert a["mean_wall_seconds"] is not None
        assert a["mean_tok_s"] is not None
        assert a["mean_peak_memory_mib"] is not None
        assert a["mean_peak_gpu_memory_mib"] is not None
        assert a["mean_peak_rss_mb"] is not None
    for arm in (ARM12, ARM6):
        c = summary["contrasts"][arm]
        for key in ("per_seed_deltas_nats", "mean_delta_nats",
                    "sd_delta_nats", "paired_effect_size_dz",
                    "mean_candidate_eval_loss", "mean_candidate_wall_seconds",
                    "mean_candidate_tok_s", "mean_candidate_peak_memory_mib",
                    "mean_delta_bpb", "conditions"):
            assert key in c
        for seed in SEEDS:
            row = c["per_seed"][str(seed)]
            assert row["seed"] == seed
            assert row["delta_nats"] == pytest.approx(-(
                {ARM12: 0.02, ARM6: 0.015}[arm]), abs=1e-12)
    assert "not a significance" in summary["no_claim"]
    assert "not a release" in summary["no_claim"]
    assert "ASI" in summary["no_claim"]
    assert "Terminal-Bench" in summary["no_claim"]
    assert summary["gate_rule"]["throughput_is_gate_input"] is False
    assert summary["gate_rule"]["no_multiplicity_adjustment"] is True
    assert summary["gate_rule"]["tie_break_max_mean_loss_diff_nats"] == 0.005
    assert summary["capacity_match"]["tolerance_pct"] == 0.55
    assert summary["workspace"] == "/workspace/depthwidth"
    assert summary["ttl_hours"] == 14.0
    assert summary["expected_tokens"] == 400031744
