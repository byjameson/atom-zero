"""Tests for architecture screen 1 config, aggregate gates, and schemas."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from research import architecture_screen1_aggregate as agg

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "research" / "architecture_screen1_config.json"
BASELINE = 3.3584678508341312
EXPECTED_PARAMS = {
    "muon": 63389184,
    "modern": 63027047,
    "mtp2": 75972096,
}


def write_arm(artifacts: Path, arm: str, loss: float, *,
              wall: float = 100.0, params: int | None = None,
              run_overrides: dict | None = None,
              eval_overrides: dict | None = None,
              eval_list: bool = True) -> None:
    arm_dir = artifacts / arm
    arm_dir.mkdir(parents=True, exist_ok=True)
    run = {
        "schema_version": 1,
        "arm": arm,
        "name": "architecture_screen1_63m_20261227",
        "tokens": 400031744,
        "steps": 3052,
        "train_wall_seconds": wall,
        "seed": 20261226,
        "cmd": ["python", "research/train_dense_lm.py"],
        "baseline_eval_loss": BASELINE,
        "params": params if params is not None else EXPECTED_PARAMS[arm],
    }
    if run_overrides:
        run.update(run_overrides)
    entry = {
        "loss": loss,
        "windows": 64,
        "seq": 512,
        "params": params if params is not None else EXPECTED_PARAMS[arm],
        "step": 3052,
        "seen": 400031744,
    }
    if eval_overrides:
        entry.update(eval_overrides)
    eval_obj = [entry] if eval_list else entry
    (arm_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
    (arm_dir / "eval.json").write_text(json.dumps(eval_obj), encoding="utf-8")


def test_config_schema_pre_registration():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert cfg["schema_version"] == 1
    assert cfg["name"] == "architecture_screen1_63m_20261227"
    assert cfg["seed"] == 20261226
    assert cfg["base_commit"].startswith("f2f6c3a2")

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

    baseline = cfg["baseline"]
    assert baseline["eval_loss"] == pytest.approx(BASELINE, abs=0.0)
    assert baseline["params"] == 63389184
    assert baseline["eval_windows"] == 64
    assert baseline["eval_seq"] == 512
    assert "reconstructed" in baseline["reconstruction_caveat"].lower()
    assert "looped_transformer_wt" in baseline["source"]

    corpus = cfg["corpus"]
    assert corpus["dataset"] == "byjameson/atom-zero-corpus-v6"
    assert corpus["shard_bytes"] == 1000000000
    assert corpus["shard_tokens"] == 500000000
    assert corpus["vocab"] == 8192
    assert corpus["full_file_sha256"].startswith("76503c41")

    ev = cfg["eval"]
    assert ev["script"] == "research/eval_pretrain.py"
    assert ev["windows"] == 64
    assert ev["seq"] == 512
    assert ev["tokenizer"] == "data/chat_en_bpe8k.json"
    assert ev["metric"] == "loss"

    # First screen arms are exact; speedrun is deferred but format-extensible.
    assert set(cfg["arms"]) == {"muon", "modern", "mtp2"}
    assert "speedrun_tricks" in cfg["deferred_arms"]
    assert "speedrun_tricks" not in cfg["arms"]

    muon = cfg["arms"]["muon"]
    assert muon["source"]["branch"] == "research/muon-optimizer"
    assert muon["source"]["commit"] == "5ae28263a808308b7d408f93a0aed2d47b27206c"
    assert muon["source"]["worktree_name"] == "muon_optimizer_wt"
    assert muon["expected_params"] == EXPECTED_PARAMS["muon"]
    assert muon["model"] == {"dim": 768, "layers": 8, "heads": 12, "ff": 3072}
    assert muon["cli_args"] == [
        "--optimizer", "muon", "--muon-lr", "0.02",
        "--muon-momentum", "0.95", "--muon-ns-steps", "5",
        "--muon-wd", "0.1", "--muon-scale", "standard",
    ]

    modern = cfg["arms"]["modern"]
    assert modern["source"]["branch"] == "research/modern-block-upgrades"
    assert modern["source"]["commit"] == "f6c68778dc62d5f5c85cb633975633116ea7c7f1"
    assert modern["source"]["worktree_name"] == "modern_block_wt"
    assert modern["expected_params"] == EXPECTED_PARAMS["modern"]
    assert modern["model"]["ff"] == 2048
    assert modern["cli_args"] == ["--modern-block"]
    assert modern["param_matched"] is True

    mtp2 = cfg["arms"]["mtp2"]
    assert mtp2["source"]["branch"] == "research/mtp-heads"
    assert mtp2["source"]["commit"] == "54d2c89c6aaab7bafe936268495fa7da4e1fb22f"
    assert mtp2["source"]["worktree_name"] == "mtp_heads_wt"
    assert mtp2["expected_params"] == EXPECTED_PARAMS["mtp2"]
    assert mtp2["model"]["mtp_k"] == 2
    assert mtp2["cli_args"] == ["--mtp-k", "2", "--mtp-weight", "0.3"]
    assert mtp2["param_delta_vs_baseline_pct"] == pytest.approx(19.85)
    assert mtp2["param_matched"] is False

    decision = cfg["decision"]
    assert decision["threshold_nats"] == 0.01
    assert "baseline.eval_loss - 0.01" in decision["rule"]
    joined = " ".join(decision["caveats"]).lower()
    assert "19.85%" in joined or "19.85" in joined
    assert "parameter-matched" in joined

    resume = cfg["resume"]
    assert "run.json" in resume["skip_arm_if"]
    assert "eval.json" in resume["skip_arm_if"]


def test_aggregate_statuses_and_metrics(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "muon", BASELINE - 0.02, wall=200.0)
    write_arm(artifacts, "modern", BASELINE - 0.005, wall=150.0)
    write_arm(artifacts, "mtp2", BASELINE - 0.015, wall=250.0)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["baseline"]["eval_loss"] == pytest.approx(BASELINE)
    assert summary["baseline"]["source"] == "config"

    arms = summary["arms"]
    assert set(arms) == {"muon", "modern", "mtp2"}
    assert arms["muon"]["status"] == "PASS"
    assert arms["muon"]["win"] is True
    assert arms["muon"]["delta_vs_baseline_nats"] == pytest.approx(-0.02)
    assert arms["muon"]["tok_s"] == pytest.approx(400031744 / 200.0)
    assert arms["muon"]["params_match"] is True

    assert arms["modern"]["status"] == "FAIL"
    assert arms["modern"]["win"] is False
    assert arms["modern"]["delta_vs_baseline_nats"] == pytest.approx(-0.005)

    assert arms["mtp2"]["status"] == "PASS"
    assert arms["mtp2"]["params"] == EXPECTED_PARAMS["mtp2"]

    overall = summary["overall"]
    assert overall["verdict"] == "ARMS_WIN"
    assert overall["wins"] == ["muon", "mtp2"]
    assert overall["fails"] == ["modern"]
    assert overall["no_data"] == []
    assert summary["caveats"]
    assert any("19.85" in c for c in summary["caveats"])

    # CLI wrapper writes summary and returns 0 when integrity is clean.
    out = tmp_path / "summary.json"
    res = subprocess.run(
        [sys.executable, str(REPO / "research" / "architecture_screen1_aggregate.py"),
         "--artifacts", str(artifacts), "--out", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert res.returncode == 0, res.stderr
    assert out.is_file()
    cli_summary = json.loads(out.read_text(encoding="utf-8"))
    assert cli_summary["overall"]["verdict"] == "ARMS_WIN"


def test_win_threshold_boundary_exact(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    # Exactly at boundary: loss == baseline - 0.01 -> PASS (<=).
    write_arm(artifacts, "muon", BASELINE - 0.01)
    # Just above threshold -> FAIL.
    write_arm(artifacts, "modern", BASELINE - 0.01 + 1e-6)
    # Just below threshold -> PASS.
    write_arm(artifacts, "mtp2", BASELINE - 0.01 - 1e-6)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert problems == []
    assert summary["arms"]["muon"]["delta_vs_baseline_nats"] == pytest.approx(-0.01)
    assert summary["arms"]["muon"]["status"] == "PASS"
    assert summary["arms"]["modern"]["delta_vs_baseline_nats"] == pytest.approx(-0.01 + 1e-6)
    assert summary["arms"]["modern"]["status"] == "FAIL"
    assert summary["arms"]["mtp2"]["status"] == "PASS"


def test_missing_and_corrupt_arm_handling(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "muon", BASELINE - 0.02)

    modern_dir = artifacts / "modern"
    modern_dir.mkdir(parents=True)
    (modern_dir / "run.json").write_text("{not valid json", encoding="utf-8")
    (modern_dir / "eval.json").write_text("{}", encoding="utf-8")

    mtp_dir = artifacts / "mtp2"
    write_arm(artifacts, "mtp2", BASELINE - 0.02)
    (mtp_dir / "eval.json").unlink()

    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert summary["arms"]["muon"]["status"] == "PASS"
    assert summary["arms"]["modern"]["status"] == "NO-DATA"
    assert summary["arms"]["mtp2"]["status"] == "NO-DATA"
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "INCOMPLETE"
    assert summary["overall"]["no_data"] == ["modern", "mtp2"]
    assert any("corrupt" in p and "modern/run.json" in p for p in problems)
    assert any("missing" in p and "mtp2/eval.json" in p for p in problems)
    # A missing arm entirely is NO-DATA as well, not a crash.
    assert summary["arms"]["modern"]["final_eval_loss"] is None


def test_schema_mismatch_marks_no_data(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "muon", BASELINE - 0.02,
              run_overrides={"tokens": 12345})
    write_arm(artifacts, "modern", BASELINE - 0.02,
              eval_overrides={"windows": 16})
    write_arm(artifacts, "mtp2", BASELINE - 0.02,
              params=70000000)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert all(summary["arms"][a]["status"] == "NO-DATA"
               for a in ("muon", "modern", "mtp2"))
    assert any("tokens" in p for p in problems)
    assert any("eval windows" in p for p in problems)
    assert any("eval params" in p for p in problems)
    assert summary["overall"]["verdict"] == "INCOMPLETE"


def test_baseline_mismatch_is_flagged(tmp_path: Path):
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "muon", BASELINE - 0.02)
    write_arm(artifacts, "modern", BASELINE - 0.02)
    write_arm(artifacts, "mtp2", BASELINE - 0.02)

    # CLI override disagreeing with the config baseline is recorded as a problem.
    override = BASELINE + 0.1
    summary, problems = agg.aggregate(
        artifacts, baseline_loss=override, config_path=CONFIG)
    assert summary["baseline"]["mismatch_with_config"] is True
    assert summary["baseline"]["source"] == "cli"
    assert summary["baseline"]["eval_loss"] == pytest.approx(override)
    assert any("baseline mismatch" in p for p in problems)
    assert summary["integrity_ok"] is False
    # Deltas use the requested baseline.
    assert summary["arms"]["muon"]["delta_vs_baseline_nats"] == pytest.approx(
        (BASELINE - 0.02) - override)
    assert summary["arms"]["muon"]["status"] == "PASS"

    # Artifact run.json metadata claiming another baseline is also flagged.
    artifacts2 = tmp_path / "artifacts2"
    write_arm(artifacts2, "muon", BASELINE - 0.02,
              run_overrides={"baseline_eval_loss": BASELINE + 0.05})
    write_arm(artifacts2, "modern", BASELINE - 0.02)
    write_arm(artifacts2, "mtp2", BASELINE - 0.02)
    summary2, problems2 = agg.aggregate(artifacts2, config_path=CONFIG)
    assert any("baseline mismatch" in p and "muon/run.json" in p
               for p in problems2)
    assert summary2["integrity_ok"] is False
