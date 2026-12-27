"""Tests for architecture screen 2 config, gate, arms and bundle pinning."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

from research import architecture_screen2_aggregate as agg
from research import architecture_screen2_runner as runner
from research import build_architecture_screen2_bundle as bundle_builder
from research import train_dense_lm as trainer
from atomzero.transformer import TransformerLM

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "research" / "architecture_screen2_config.json"
SCREEN1_CONFIG = REPO / "research" / "architecture_screen1_config.json"
BASELINE = 3.3584678508341312
EXPECTED_PARAMS = {
    "speedrun": 64965888,
    "deltanet75": 67089936,
    "ttt_rep_all": 49688160,
    "ttt_res_e2": 75434544,
}
EXPECTED_CLI = {
    "speedrun": ["--speedrun-tricks", "--bigram-buckets", "2048"],
    "deltanet75": [
        "--linear-attn-ratio", "0.75",
        "--linear-attn-impl", "chunk",
        "--linear-attn-chunk-size", "64",
    ],
    "ttt_rep_all": [
        "--memory-module", "ttt", "--ttt-layers", "all",
        "--ttt-mode", "replace_ffn", "--ttt-chunk", "32",
    ],
    "ttt_res_e2": [
        "--memory-module", "ttt", "--ttt-every", "2",
        "--ttt-mode", "residual", "--ttt-chunk", "32",
    ],
}
EXPECTED_SOURCES = {
    "speedrun": ("research/speedrun-tricks", "speedrun_tricks_wt",
                 "c0810fc84fe582268bb4557cf026a4f0a434b5d8"),
    "deltanet75": ("research/gated-deltanet-hybrid", "gated_deltanet_wt",
                   "069c0ed0db4148f36f3338cd03ffc7eb91388b71"),
    "ttt_rep_all": ("research/ttt-fast-weight-memory", "ttt_memory_wt",
                    "fb5b501f203f34494324d308eb8904c168bda7cc"),
    "ttt_res_e2": ("research/ttt-fast-weight-memory", "ttt_memory_wt",
                   "fb5b501f203f34494324d308eb8904c168bda7cc"),
}


def load_cfg() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def arm_model_kwargs(arm: dict, heads: int) -> dict:
    """Translate frozen arm cli_args through the merged trainer helpers."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory-module", choices=["none", "ttt"], default="none")
    parser.add_argument("--ttt-layers", default="")
    parser.add_argument("--ttt-every", type=int, default=0)
    parser.add_argument("--ttt-mode", default="residual")
    parser.add_argument("--ttt-chunk", type=int, default=32)
    parser.add_argument("--ttt-heads", type=int, default=0)
    parser.add_argument("--ttt-eps", type=float, default=1e-6)
    parser.add_argument("--ttt-no-learnable-init", action="store_true")
    parser.add_argument("--linear-attn-ratio", type=float, default=0.0)
    parser.add_argument("--hybrid-layers", default="")
    parser.add_argument("--linear-attn-impl", default="chunk")
    parser.add_argument("--linear-attn-chunk-size", type=int, default=64)
    parser.add_argument("--linear-attn-conv-kernel", type=int, default=4)
    parser.add_argument("--speedrun-tricks", action="store_true")
    parser.add_argument("--smear-gate", action="store_true")
    parser.add_argument("--unet-skips", action="store_true")
    parser.add_argument("--bigram-hash", action="store_true")
    parser.add_argument("--bigram-buckets", type=int, default=2048)
    ns = parser.parse_args(arm["cli_args"])
    ns.heads = heads
    kwargs = {}
    kwargs.update(trainer._ttt_kwargs(ns))
    kwargs.update(trainer._hybrid_kwargs(ns))
    kwargs.update(
        speedrun_tricks=ns.speedrun_tricks,
        smear_gate=ns.smear_gate,
        unet_skips=ns.unet_skips,
        bigram_hash=ns.bigram_hash,
        bigram_buckets=ns.bigram_buckets,
    )
    return kwargs


def test_config_schema_pre_registration():
    cfg = load_cfg()
    screen1 = json.loads(SCREEN1_CONFIG.read_text(encoding="utf-8"))
    assert cfg["schema_version"] == 2
    assert cfg["name"] == "architecture_screen2_63m_20261227"
    assert cfg["seed"] == 20261226
    assert cfg["base_commit"].startswith("bf02653e")
    assert cfg["port_commit"].startswith("4757f9c3")
    assert runner.validate_config(cfg) == []

    # Screen-1 baseline, corpus, recipe, eval and PASS threshold are reused.
    for key in ("eval_loss", "params", "eval_windows", "eval_seq", "model"):
        assert cfg["baseline"][key] == screen1["baseline"][key]
    for key in ("shard_bytes", "shard_tokens", "vocab", "full_file_sha256",
                "source", "local_shard_path"):
        assert cfg["corpus"][key] == screen1["corpus"][key]
    for key in ("seq", "batch", "grad_accum", "steps", "tokens", "lr",
                "warmup", "log_every", "val_every", "save_every",
                "causal_sdpa", "gradient_checkpointing"):
        assert cfg["recipe"][key] == screen1["recipe"][key]
    assert cfg["eval"]["windows"] == screen1["eval"]["windows"] == 64
    assert cfg["eval"]["seq"] == screen1["eval"]["seq"] == 512
    assert cfg["decision"]["threshold_nats"] == pytest.approx(0.01)
    assert cfg["decision"]["threshold_nats"] == screen1["decision"]["threshold_nats"]
    assert "baseline.eval_loss - 0.01" in cfg["decision"]["rule"]
    assert cfg["baseline"]["eval_loss"] == pytest.approx(BASELINE, abs=0.0)

    # Screen-1 arms/config are preserved unchanged and not rerun here.
    assert set(screen1["arms"]) == {"muon", "modern", "mtp2"}
    assert set(cfg["arms"]) == set(EXPECTED_PARAMS)
    assert cfg["screen1_reference"]["arms"] == ["muon", "modern", "mtp2"]
    assert "not rerun" in cfg["screen1_reference"]["note"].lower()

    assert cfg["arms"]["speedrun"]["extra_files"] == []
    assert cfg["arms"]["deltanet75"]["extra_files"] == [
        "src/atomzero/gated_deltanet.py"]
    assert cfg["arms"]["ttt_rep_all"]["extra_files"] == [
        "src/atomzero/ttt_memory.py"]
    assert cfg["arms"]["ttt_res_e2"]["extra_files"] == [
        "src/atomzero/ttt_memory.py"]
    for name, arm in cfg["arms"].items():
        assert arm["expected_params"] == EXPECTED_PARAMS[name]
        assert arm["cli_args"] == EXPECTED_CLI[name]
        assert arm["source"]["branch"] == EXPECTED_SOURCES[name][0]
        assert arm["source"]["worktree_name"] == EXPECTED_SOURCES[name][1]
        assert arm["source"]["commit"] == EXPECTED_SOURCES[name][2]
        assert arm["model"] == {
            "dim": 768, "layers": 8, "heads": 12, "ff": 3072}
        assert arm["expected_config_subset"]["causal_sdpa"] is True
        assert arm["expected_config_subset"]["dim"] == 768
        assert arm["param_matched"] is False
    assert cfg["arms"]["ttt_rep_all"]["param_delta_vs_baseline_pct"] == pytest.approx(-21.62)
    assert cfg["arms"]["ttt_res_e2"]["param_delta_vs_baseline_pct"] == pytest.approx(19.0)
    assert cfg["arms"]["deltanet75"]["param_delta_vs_baseline_pct"] == pytest.approx(5.84)
    assert cfg["arms"]["speedrun"]["param_delta_vs_baseline_pct"] == pytest.approx(2.49)
    assert cfg["arms"]["ttt_res_e2"]["expected_config_subset"]["ttt"]["layers"] == [0, 2, 4, 6]
    assert cfg["arms"]["ttt_rep_all"]["expected_config_subset"]["ttt"]["mode"] == "replace_ffn"
    assert cfg["arms"]["deltanet75"]["expected_config_subset"]["layer_types"] == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full",
    ]
    assert cfg["arms"]["speedrun"]["expected_config_subset"]["bigram_buckets"] == 2048
    assert "speedrun_ff3200_control" in cfg["deferred_arms"]
    assert cfg["deferred_arms"]["speedrun_ff3200_control"]["expected_params"] == 64962048
    caveats = " ".join(cfg["decision"]["caveats"]).lower()
    for needle in ("21.62", "19.00", "5.84", "2.49", "reused unchanged"):
        assert needle in caveats


def test_config_source_commits_and_files_exist_in_git():
    cfg = load_cfg()
    for name, arm in cfg["arms"].items():
        branch, _, commit = EXPECTED_SOURCES[name]
        res = subprocess.run(
            ["git", "-C", str(REPO), "rev-parse", "--verify",
             f"{branch}^{{commit}}"],
            capture_output=True, text=True, encoding="utf-8")
        assert res.returncode == 0, res.stderr
        assert res.stdout.strip() == commit
        for rel in runner.arm_needed_files(arm):
            chk = subprocess.run(
                ["git", "-C", str(REPO), "cat-file", "-e", f"{commit}:{rel}"],
                capture_output=True, text=True)
            assert chk.returncode == 0, f"{name} missing {rel} at {commit}"


@pytest.mark.parametrize("arm_name", sorted(EXPECTED_PARAMS))
def test_each_integrated_arm_constructs_forwards_and_matches_params(arm_name: str):
    cfg = load_cfg()
    arm = cfg["arms"][arm_name]
    full_kwargs = arm_model_kwargs(arm, heads=12)
    model = TransformerLM(
        8192, 768, 8, 12, 3072, max_seq=512, causal_sdpa=True, **full_kwargs)
    assert sum(p.numel() for p in model.parameters()) == arm["expected_params"]
    assert runner.config_subset_mismatches(
        model.config_dict(), arm["expected_config_subset"],
        "model.config") == []
    del model

    tiny_kwargs = arm_model_kwargs(arm, heads=4)
    torch.manual_seed(7)
    tiny = TransformerLM(
        64, 32, 8, 4, 64, max_seq=16, causal_sdpa=True, **tiny_kwargs)
    x = torch.randint(0, 64, (2, 16))
    logits = tiny(x)
    assert logits.shape == (2, 16, 64)
    assert torch.isfinite(logits).all()
    loss = logits.float().pow(2).mean()
    loss.backward()
    grads = [p.grad for p in tiny.parameters() if p.grad is not None]
    assert grads and all(torch.isfinite(g).all() for g in grads)
    assert any(float(g.abs().sum()) > 0 for g in grads)
    # Causality the arm branch guarantees is preserved when merged.
    tiny.eval()
    changed = x.clone()
    changed[:, 10:] = (changed[:, 10:] + 3) % 64
    with torch.no_grad():
        y1 = tiny(x)
        y2 = tiny(changed)
    torch.testing.assert_close(y1[:, :10], y2[:, :10], atol=1e-5, rtol=1e-5)


def test_merged_config_roundtrip_all_arms():
    cfg = load_cfg()
    for arm_name in EXPECTED_PARAMS:
        arm = cfg["arms"][arm_name]
        kwargs = arm_model_kwargs(arm, heads=4)
        tiny = TransformerLM(
            64, 32, 8, 4, 64, max_seq=16, causal_sdpa=True, **kwargs).eval()
        rebuilt = TransformerLM.from_config(tiny.config_dict()).eval()
        rebuilt.load_state_dict(tiny.state_dict())
        x = torch.randint(0, 64, (2, 16))
        with torch.no_grad():
            torch.testing.assert_close(tiny(x), rebuilt(x), atol=1e-6, rtol=1e-5)


def test_trainer_cli_help_accepts_all_arm_flags():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO), str(REPO / "src"), env.get("PYTHONPATH", "")])
    cfg = load_cfg()
    for arm_name, arm in cfg["arms"].items():
        problems = runner.check_cli_flags_supported(
            REPO, env, arm_name, arm["cli_args"])
        assert problems == []
    # Missing flag is reported (fail-closed preflight helper).
    bad = runner.check_cli_flags_supported(
        REPO, env, "bad", ["--not-a-real-flag"])
    assert bad and "--not-a-real-flag" in bad[0]


def test_runner_build_cmds_and_fail_closed_config_validation(tmp_path: Path):
    cfg = load_cfg()
    assert runner.validate_config(cfg) == []
    for arm_name, arm in cfg["arms"].items():
        arm_dir = tmp_path / arm_name
        cmd = runner.build_train_cmd(
            cfg, arm, arm_dir, arm_dir / "ckpt", tmp_path / "corpus.bin")
        for flag, value in (
            ("--dim", "768"), ("--layers", "8"), ("--heads", "12"),
            ("--ff", "3072"), ("--seq", "512"), ("--batch", "32"),
            ("--grad-accum", "8"), ("--steps", "3052"),
            ("--seed", "20261226"), ("--lr", "0.0006"),
            ("--val-every", "100"),
        ):
            assert cmd[cmd.index(flag) + 1] == value
        assert "--causal-sdpa" in cmd and "--no-checkpoint" in cmd
        assert cmd[-len(arm["cli_args"]):] == arm["cli_args"]
        eval_cmd = runner.build_eval_cmd(
            cfg, arm_dir, arm_dir / "ckpt", tmp_path / "corpus.bin",
            tmp_path / "tok.json", tmp_path / "eval.json")
        assert "--windows" in eval_cmd and eval_cmd[eval_cmd.index("--windows") + 1] == "64"
        assert eval_cmd[eval_cmd.index("--seq") + 1] == "512"

    def bad_cfg(mutate):
        obj = json.loads(CONFIG.read_text(encoding="utf-8"))
        mutate(obj)
        return runner.validate_config(obj)

    assert bad_cfg(lambda c: c["arms"]["speedrun"].pop("cli_args"))
    assert bad_cfg(lambda c: c["arms"]["speedrun"].update(
        cli_args=["--speedrun-tricks", "--dim", "512"]))
    assert bad_cfg(lambda c: c["arms"]["speedrun"].update(
        cli_args=["--speedrun-tricks", "--speedrun-tricks"]))
    assert bad_cfg(lambda c: c["arms"]["speedrun"].update(expected_params=0))
    assert bad_cfg(lambda c: c["arms"]["speedrun"]["source"].update(
        commit="abc123"))
    assert bad_cfg(lambda c: c["arms"]["speedrun"].update(
        expected_config_subset={}))
    assert bad_cfg(lambda c: c["arms"]["speedrun"].update(
        extra_files=["../escape.py"]))
    assert bad_cfg(lambda c: c["recipe"].update(tokens=123))
    assert bad_cfg(lambda c: c["arms"]["ttt_rep_all"].update(
        cli_args=["--mtp-k", 2]))


def test_subset_and_eval_entry_fail_closed():
    cfg = load_cfg()
    expected = {"a": True, "n": 1, "f": 1e-6, "s": "x", "l": [1, 2],
                "d": {"k": "v"}}
    actual = dict(expected, extra="ignored")
    assert runner.config_subset_mismatches(actual, expected) == []
    assert runner.config_subset_mismatches(actual, {"a": 1})
    assert runner.config_subset_mismatches(actual, {"n": True})
    assert runner.config_subset_mismatches(actual, {"l": [1]})
    assert runner.config_subset_mismatches(actual, {"missing": 1})
    assert runner.config_subset_mismatches(actual, {"s": "y"})

    for arm_name, arm in cfg["arms"].items():
        entry = {
            "loss": 3.3, "windows": 64, "seq": 512,
            "params": arm["expected_params"], "step": 3052,
            "seen": 400031744,
            "config": json.loads(json.dumps(arm["expected_config_subset"])),
        }
        assert runner.validate_eval_entry(entry, arm_name, arm, cfg) == []
        bad = dict(entry, params=arm["expected_params"] + 1)
        assert runner.validate_eval_entry(bad, arm_name, arm, cfg)
        bad = dict(entry, config=dict(entry["config"], dim=512))
        assert runner.validate_eval_entry(bad, arm_name, arm, cfg)
        bad = dict(entry, seen=123)
        assert runner.validate_eval_entry(bad, arm_name, arm, cfg)

    # Tamper a nested architecture flag: speedrun buckets and TTT mode.
    speedrun = cfg["arms"]["speedrun"]
    entry = {
        "loss": 3.3, "windows": 64, "seq": 512,
        "params": speedrun["expected_params"], "step": 3052,
        "seen": 400031744,
        "config": dict(speedrun["expected_config_subset"], bigram_buckets=1024),
    }
    assert any("bigram_buckets" in p for p in
               runner.validate_eval_entry(entry, "speedrun", speedrun, cfg))
    ttt = cfg["arms"]["ttt_rep_all"]
    bad_ttt = json.loads(json.dumps(ttt["expected_config_subset"]))
    bad_ttt["ttt"]["mode"] = "residual"
    entry = {
        "loss": 3.3, "windows": 64, "seq": 512,
        "params": ttt["expected_params"], "step": 3052,
        "seen": 400031744, "config": bad_ttt,
    }
    assert any("ttt.mode" in p for p in
               runner.validate_eval_entry(entry, "ttt_rep_all", ttt, cfg))


def test_check_pins_fail_closed(tmp_path: Path):
    cfg = load_cfg()
    cfg_path = tmp_path / "cfg.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    assert runner.check_pins(tmp_path, cfg_path, cfg) == []
    sha = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
    pins = {
        "name": cfg["name"], "config_sha256": sha,
        "arms": list(cfg["arms"]),
    }
    (tmp_path / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    assert runner.check_pins(tmp_path, cfg_path, cfg) == []
    pins["config_sha256"] = "0" * 64
    (tmp_path / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    assert any("config sha256" in p for p in
               runner.check_pins(tmp_path, cfg_path, cfg))
    pins["config_sha256"] = sha
    pins["arms"] = list(reversed(cfg["arms"]))
    (tmp_path / "pins.json").write_text(json.dumps(pins), encoding="utf-8")
    assert any("pins arms" in p for p in
               runner.check_pins(tmp_path, cfg_path, cfg))


def test_bundle_builder_pins_files_and_rejects_head_mismatch(tmp_path: Path):
    wt = tmp_path / "arm_wt"
    wt.mkdir()
    files = {
        "src/atomzero/__init__.py": "",
        "src/atomzero/transformer.py": "# transformer\n",
        "src/atomzero/lora.py": "# lora\n",
        "src/atomzero/extra.py": "VALUE = 1\n",
        "research/__init__.py": "",
        "research/train_dense_lm.py": "# trainer\n",
        "research/eval_pretrain.py": "# eval\n",
        "research/adapter_runtime.py": "# runtime\n",
    }
    for rel, text in files.items():
        p = wt / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    git = ["git", "-C", str(wt)]
    subprocess.run(git + ["init", "-q"], check=True)
    subprocess.run(git + ["config", "user.email", "t@example.com"], check=True)
    subprocess.run(git + ["config", "user.name", "t"], check=True)
    subprocess.run(git + ["add", "."], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "pin"], check=True)
    commit = subprocess.run(
        git + ["rev-parse", "HEAD"], capture_output=True, text=True,
        check=True).stdout.strip()
    branch = subprocess.run(
        git + ["rev-parse", "--abbrev-ref", "HEAD"], capture_output=True,
        text=True, check=True).stdout.strip()
    cfg = {
        "name": "synthetic_screen2",
        "arms": {
            "tiny": {
                "source": {
                    "branch": branch, "commit": commit,
                    "worktree_name": "arm_wt", "worktree": str(wt),
                },
                "model": {"dim": 32, "layers": 2, "heads": 4, "ff": 64},
                "expected_params": 1000,
                "cli_args": ["--extra-flag", "7"],
                "extra_files": ["src/atomzero/extra.py"],
                "expected_config_subset": {"dim": 32, "layers": 2},
            }
        },
    }
    cfg_path = tmp_path / "cfg.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    tok = tmp_path / "tok.json"
    tok.write_text("{}", encoding="utf-8")
    out = tmp_path / "bundle"
    tar = tmp_path / "bundle.tar"
    result = bundle_builder.build_bundle(
        cfg_path, out, tar, None, REPO, tok)
    assert result["arms"]["tiny"]["commit"] == commit
    assert (out / "arms/tiny/src/atomzero/extra.py").is_file()
    assert (out / "start_arch2.sh").is_file()
    assert (out / "status_arch2.py").is_file()
    pins = json.loads((out / "pins.json").read_text(encoding="utf-8"))
    assert pins["arms"] == ["tiny"]
    assert pins["arm_metadata"]["tiny"]["commit"] == commit
    assert pins["arm_metadata"]["tiny"]["cli_args"] == ["--extra-flag", "7"]
    assert pins["arm_metadata"]["tiny"]["expected_params"] == 1000
    for item in pins["files"]:
        p = out / item["path"]
        assert p.stat().st_size == item["bytes"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    assert tar.is_file() and tar.stat().st_size > 0

    # A new commit makes worktree HEAD diverge from the frozen config pin.
    (wt / "src/atomzero/extra.py").write_text("VALUE = 2\n", encoding="utf-8")
    subprocess.run(git + ["add", "."], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "drift"], check=True)
    with pytest.raises(RuntimeError, match="HEAD"):
        bundle_builder.build_bundle(
            cfg_path, tmp_path / "bundle2", tmp_path / "bundle2.tar",
            None, REPO, tok)


def write_arm(artifacts: Path, arm: str, loss: float, cfg: dict, *,
              wall: float = 100.0, params: int | None = None,
              run_overrides: dict | None = None,
              eval_overrides: dict | None = None,
              config_overrides: dict | None = None) -> None:
    arm_cfg = cfg["arms"][arm]
    arm_params = arm_cfg["expected_params"]
    params_val = params if params is not None else arm_params
    arm_dir = artifacts / arm
    arm_dir.mkdir(parents=True, exist_ok=True)
    entry_config = json.loads(json.dumps(arm_cfg["expected_config_subset"]))
    if config_overrides:
        entry_config.update(config_overrides)
    run = {
        "schema_version": 1,
        "harness": "architecture_screen2",
        "arm": arm,
        "name": cfg["name"],
        "tokens": 400031744,
        "steps": 3052,
        "train_wall_seconds": wall,
        "seed": cfg["seed"],
        "cmd": ["python", "research/train_dense_lm.py"],
        "baseline_eval_loss": BASELINE,
        "params": params_val,
        "params_expected": arm_params,
        "expected_params": arm_params,
        "cli_args": list(arm_cfg["cli_args"]),
        "source": arm_cfg["source"],
        "source_commit": arm_cfg["source"]["commit"],
        "architecture_config": entry_config,
        "config_matches_expected": True,
    }
    if run_overrides:
        run.update(run_overrides)
    entry = {
        "loss": loss,
        "windows": 64,
        "seq": 512,
        "params": params_val,
        "step": 3052,
        "seen": 400031744,
        "config": entry_config,
    }
    if eval_overrides:
        entry.update(eval_overrides)
    (arm_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")
    (arm_dir / "eval.json").write_text(
        json.dumps([entry]), encoding="utf-8")


def test_aggregate_statuses_capture_and_cli(tmp_path: Path):
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "speedrun", BASELINE - 0.02, cfg, wall=120.0)
    write_arm(artifacts, "deltanet75", BASELINE - 0.005, cfg, wall=250.0)
    write_arm(artifacts, "ttt_rep_all", BASELINE - 0.015, cfg, wall=300.0)
    write_arm(artifacts, "ttt_res_e2", BASELINE - 0.02, cfg, wall=400.0)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["name"] == cfg["name"]
    assert summary["baseline"]["eval_loss"] == pytest.approx(BASELINE)
    assert summary["baseline"]["source"] == "config"
    arms = summary["arms"]
    assert set(arms) == set(EXPECTED_PARAMS)
    assert arms["speedrun"]["status"] == "PASS"
    assert arms["speedrun"]["params"] == EXPECTED_PARAMS["speedrun"]
    assert arms["speedrun"]["params_expected"] == EXPECTED_PARAMS["speedrun"]
    assert arms["speedrun"]["params_match"] is True
    assert arms["speedrun"]["config_matches_expected"] is True
    assert arms["speedrun"]["cli_args"] == EXPECTED_CLI["speedrun"]
    assert arms["speedrun"]["tok_s"] == pytest.approx(400031744 / 120.0)
    assert arms["speedrun"]["architecture_config"]["bigram_buckets"] == 2048
    assert arms["deltanet75"]["status"] == "FAIL"
    assert arms["deltanet75"]["delta_vs_baseline_nats"] == pytest.approx(-0.005)
    assert arms["deltanet75"]["architecture_config"]["layer_types"][-1] == "full"
    assert arms["ttt_rep_all"]["status"] == "PASS"
    assert arms["ttt_rep_all"]["cli_args"] == EXPECTED_CLI["ttt_rep_all"]
    assert arms["ttt_res_e2"]["status"] == "PASS"
    assert summary["overall"]["verdict"] == "ARMS_WIN"
    assert summary["overall"]["wins"] == ["speedrun", "ttt_rep_all", "ttt_res_e2"]
    assert summary["overall"]["fails"] == ["deltanet75"]
    caveats = " ".join(summary["caveats"])
    assert "21.62" in caveats and "19.00" in caveats

    out = tmp_path / "summary.json"
    res = subprocess.run(
        [sys.executable,
         str(REPO / "research" / "architecture_screen2_aggregate.py"),
         "--artifacts", str(artifacts), "--out", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert res.returncode == 0, res.stderr
    cli_summary = json.loads(out.read_text(encoding="utf-8"))
    assert cli_summary["overall"]["verdict"] == "ARMS_WIN"


def test_win_threshold_boundary_exact(tmp_path: Path):
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "speedrun", BASELINE - 0.01, cfg)
    write_arm(artifacts, "deltanet75", BASELINE - 0.01 + 1e-6, cfg)
    write_arm(artifacts, "ttt_rep_all", BASELINE - 0.01 - 1e-6, cfg)
    write_arm(artifacts, "ttt_res_e2", BASELINE - 0.001, cfg)
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert problems == []
    assert summary["arms"]["speedrun"]["status"] == "PASS"
    assert summary["arms"]["deltanet75"]["status"] == "FAIL"
    assert summary["arms"]["ttt_rep_all"]["status"] == "PASS"
    assert summary["arms"]["ttt_res_e2"]["status"] == "FAIL"


def test_missing_corrupt_and_schema_mismatch_no_data(tmp_path: Path):
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "speedrun", BASELINE - 0.02, cfg)
    (artifacts / "deltanet75").mkdir(parents=True)
    (artifacts / "deltanet75/run.json").write_text("{bad", encoding="utf-8")
    (artifacts / "deltanet75/eval.json").write_text("{}", encoding="utf-8")
    write_arm(artifacts, "ttt_rep_all", BASELINE - 0.02, cfg,
              run_overrides={"cli_args": ["--wrong"]})
    write_arm(artifacts, "ttt_res_e2", BASELINE - 0.02, cfg,
              eval_overrides={"params": 123},
              config_overrides={"ttt": {"enabled": True}})
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert summary["arms"]["speedrun"]["status"] == "PASS"
    assert summary["arms"]["deltanet75"]["status"] == "NO-DATA"
    assert summary["arms"]["ttt_rep_all"]["status"] == "NO-DATA"
    assert summary["arms"]["ttt_res_e2"]["status"] == "NO-DATA"
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "INCOMPLETE"
    assert any("cli_args" in p for p in problems)
    assert any("eval params" in p for p in problems)
    assert any("ttt" in p for p in problems)
    assert any("corrupt" in p and "deltanet75/run.json" in p for p in problems)


def test_config_and_param_tampering_fail_closed(tmp_path: Path):
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    write_arm(artifacts, "speedrun", BASELINE - 0.02, cfg,
              config_overrides={"bigram_buckets": 1024})
    write_arm(artifacts, "deltanet75", BASELINE - 0.02, cfg,
              config_overrides={"layer_types": ["full"] * 8})
    write_arm(artifacts, "ttt_rep_all", BASELINE - 0.02, cfg,
              run_overrides={"config_matches_expected": False})
    write_arm(artifacts, "ttt_res_e2", BASELINE - 0.02, cfg,
              run_overrides={"source_commit": "0" * 40})
    summary, problems = agg.aggregate(artifacts, config_path=CONFIG)
    assert all(rec["status"] == "NO-DATA"
               for rec in summary["arms"].values())
    joined = " ".join(problems)
    assert "bigram_buckets" in joined
    assert "layer_types" in joined
    assert "config_matches_expected" in joined
    assert "source_commit" in joined
    assert summary["overall"]["verdict"] == "INCOMPLETE"


def test_baseline_mismatch_is_flagged(tmp_path: Path):
    cfg = load_cfg()
    artifacts = tmp_path / "artifacts"
    for arm in EXPECTED_PARAMS:
        write_arm(artifacts, arm, BASELINE - 0.02, cfg)
    summary, problems = agg.aggregate(
        artifacts, baseline_loss=BASELINE + 0.1, config_path=CONFIG)
    assert summary["baseline"]["mismatch_with_config"] is True
    assert any("baseline mismatch" in p for p in problems)
    assert summary["integrity_ok"] is False

    artifacts2 = tmp_path / "artifacts2"
    for arm in EXPECTED_PARAMS:
        write_arm(artifacts2, arm, BASELINE - 0.02, cfg,
                  run_overrides={"baseline_eval_loss": BASELINE + 0.05})
    summary2, problems2 = agg.aggregate(artifacts2, config_path=CONFIG)
    assert any("baseline mismatch" in p and "speedrun/run.json" in p
               for p in problems2)
    assert summary2["integrity_ok"] is False


def test_arm_is_complete_validates_cli_config_and_params(tmp_path: Path):
    cfg = load_cfg()
    arm_art = tmp_path / "speedrun"
    write_arm(tmp_path, "speedrun", BASELINE - 0.02, cfg)
    ok, reason = runner.arm_is_complete("speedrun", arm_art, cfg)
    assert ok, reason
    JSON = json.loads
    run_path = arm_art / "run.json"
    orig = run_path.read_text(encoding="utf-8")
    obj = JSON(orig)
    obj["cli_args"] = ["--speedrun-tricks"]
    run_path.write_text(json.dumps(obj), encoding="utf-8")
    ok, reason = runner.arm_is_complete("speedrun", arm_art, cfg)
    assert not ok and "cli_args" in reason
    run_path.write_text(orig, encoding="utf-8")
    eval_path = arm_art / "eval.json"
    eval_orig = eval_path.read_text(encoding="utf-8")
    ev = JSON(eval_orig)
    ev[0]["config"]["bigram_hash"] = False
    eval_path.write_text(json.dumps(ev), encoding="utf-8")
    ok, reason = runner.arm_is_complete("speedrun", arm_art, cfg)
    assert not ok and "bigram_hash" in reason
    eval_path.write_text(eval_orig, encoding="utf-8")
    ev = JSON(eval_orig)
    ev[0]["params"] = 1
    eval_path.write_text(json.dumps(ev), encoding="utf-8")
    ok, reason = runner.arm_is_complete("speedrun", arm_art, cfg)
    assert not ok and "params" in reason


def test_runner_validate_config_rejects_screen1_config_missing_subset():
    screen1 = json.loads(SCREEN1_CONFIG.read_text(encoding="utf-8"))
    problems = runner.validate_config(screen1)
    assert problems
    assert all("expected_config_subset" in p for p in problems)
