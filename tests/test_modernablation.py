"""Tests for the pre-registered modern block component ablation screen."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
import torch

from research import build_modernablation_bundle as bundle_builder
from research import modernablation_aggregate as agg
from research import modernablation_runner as runner
from research import modernablation_schema as schema
from research import modernablation_watch as watch
from atomzero.transformer import TransformerLM

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "research" / "modernablation_config.json"
SCREEN1_CONFIG = REPO / "research" / "architecture_screen1_config.json"
SCREEN2_CONFIG = REPO / "research" / "architecture_screen2_config.json"
PREREG_DOC = REPO / "docs" / "MODERN_BLOCK_ABLATION_PREREG.md"
BASELINE = 3.3584678508341312
EXPECTED_PARAMS = {
    "modern_full": 63027047,
    "loo_rope": 63420263,
    "loo_rmsnorm": 63040103,
    "loo_swiglu": 63389759,
    "loo_qk_norm": 63026023,
    "loo_value_residual": 63027040,
    "loo_gated_attn": 62953223,
}
EXPECTED_CLI = {
    "modern_full": ["--modern-block"],
    "loo_rope": ["--rmsnorm", "--swiglu", "--qk-norm", "--value-residual",
                 "--gated-attn"],
    "loo_rmsnorm": ["--rope", "--swiglu", "--qk-norm", "--value-residual",
                    "--gated-attn"],
    "loo_swiglu": ["--rope", "--rmsnorm", "--qk-norm", "--value-residual",
                   "--gated-attn"],
    "loo_qk_norm": ["--rope", "--rmsnorm", "--swiglu", "--value-residual",
                    "--gated-attn"],
    "loo_value_residual": ["--rope", "--rmsnorm", "--swiglu", "--qk-norm",
                           "--gated-attn"],
    "loo_gated_attn": ["--rope", "--rmsnorm", "--swiglu", "--qk-norm",
                       "--value-residual"],
}
EXPECTED_FF = {
    "modern_full": 2048,
    "loo_rope": 2048,
    "loo_rmsnorm": 2048,
    "loo_swiglu": 3099,
    "loo_qk_norm": 2048,
    "loo_value_residual": 2048,
    "loo_gated_attn": 2048,
}
TRACKED = [
    "research/modernablation_schema.py",
    "research/modernablation_runner.py",
    "research/modernablation_aggregate.py",
    "research/modernablation_watch.py",
    "research/build_modernablation_bundle.py",
    "research/modernablation_config.json",
    "tests/test_modernablation.py",
]


def load_cfg() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def arm_kwargs(subset: dict) -> dict:
    """Flags exactly as the trainer maps them (preset forces all six)."""
    if subset.get("modern_block"):
        return {"modern_block": True}
    return {key: bool(subset.get(key, False)) for key in schema.FEATURES}


def _make_artifacts(artifacts: Path, losses: dict[str, float] | None = None,
                    walls: dict[str, float] | None = None) -> dict:
    cfg = load_cfg()
    losses = losses or {name: 3.15 for name in cfg["arms"]}
    walls = walls or {name: 3600.0 for name in cfg["arms"]}
    base = Path("/workspace/modernablation")
    for arm_name, arm in cfg["arms"].items():
        arm_art = artifacts / arm_name
        arm_art.mkdir(parents=True, exist_ok=True)
        arm_dir = base / "arms" / arm_name
        ckpt_dir = base / "artifacts" / arm_name / "ckpt"
        corpus = base / "data" / "corpus_v6_shard_1gb.bin"
        tokenizer = base / "data" / "chat_en_bpe8k.json"
        cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt_dir, corpus)
        eval_cmd = runner.build_eval_cmd(
            cfg, arm_dir, ckpt_dir, corpus, tokenizer,
            base / "artifacts" / arm_name / "eval.json.tmp")
        loss = float(losses[arm_name])
        wall = float(walls[arm_name])
        eval_entry = {
            "checkpoint": str(ckpt_dir),
            "params": arm["expected_params"],
            "config": dict(arm["expected_config_subset"]),
            "step": cfg["recipe"]["steps"],
            "seen": cfg["recipe"]["tokens"],
            "windows": cfg["eval"]["windows"],
            "seq": cfg["eval"]["seq"],
            "loss": loss,
            "bpb": 1.2,
            "ppl": 23.0,
        }
        (arm_art / "eval.json").write_text(
            json.dumps([eval_entry], indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        run_obj = {
            "schema_version": 1,
            "harness": "modern_block_ablation",
            "round": cfg["round"],
            "arm": arm_name,
            "name": cfg["name"],
            "source": arm["source"],
            "source_commit": arm["source"]["commit"],
            "family": arm["family"],
            "role": arm["role"],
            "dropped_component": arm["dropped_component"],
            "model": arm["model"],
            "cli_args": arm["cli_args"],
            "expected_config_subset": arm["expected_config_subset"],
            "architecture_config": dict(arm["expected_config_subset"]),
            "config_matches_expected": True,
            "cmd": cmd,
            "eval_cmd": eval_cmd,
            "seed": cfg["seed"],
            "tokens": cfg["recipe"]["tokens"],
            "steps": cfg["recipe"]["steps"],
            "train_wall_seconds": wall,
            "final_row": {"step": cfg["recipe"]["steps"],
                          "tokens": cfg["recipe"]["tokens"]},
            "final_train_val_loss": 3.3,
            "params": arm["expected_params"],
            "params_expected": arm["expected_params"],
            "expected_params": arm["expected_params"],
            "eval_loss": loss,
            "baseline_eval_loss": BASELINE,
            "corpus": {
                "path": str(corpus),
                "bytes": cfg["corpus"]["shard_bytes"],
                "sha256": cfg["corpus"]["shard_sha256"],
                "tokens": cfg["corpus"]["shard_tokens"],
            },
            "finished_utc": "2026-12-28T00:00:00Z",
        }
        (arm_art / "run.json").write_text(
            json.dumps(run_obj, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
    return cfg


# ---------------------------------------------------------------------------
# Frozen config and schema validation
# ---------------------------------------------------------------------------

def test_config_pre_registration():
    cfg = load_cfg()
    assert schema.validate_config(cfg) == []
    assert schema.capacity_match_problems(cfg) == []
    screen1 = json.loads(SCREEN1_CONFIG.read_text(encoding="utf-8"))
    screen2 = json.loads(SCREEN2_CONFIG.read_text(encoding="utf-8"))
    assert cfg["schema_version"] == 1
    assert cfg["round"] == "modern_block_ablation_v1"
    assert cfg["phase"] == "modern_block_ablation"
    assert cfg["name"] == "modern_block_ablation_63m_20261226"
    assert cfg["base_commit"] == "f5d8a8cd9d013ae3a6ebe3d1116a4d71ed3c1a98"
    assert cfg["seed"] == 20261226 == screen1["seed"] == screen2["seed"]

    # Frozen baseline/corpus/recipe/eval/threshold are inherited from Screen 1/2.
    for key in ("eval_loss", "params", "eval_windows", "eval_seq", "model"):
        assert cfg["baseline"][key] == screen1["baseline"][key]
        assert cfg["baseline"][key] == screen2["baseline"][key]
    assert cfg["baseline"]["eval_loss"] == BASELINE
    for key in ("shard_bytes", "shard_tokens", "vocab",
                "full_file_sha256", "source", "local_shard_path"):
        assert cfg["corpus"][key] == screen2["corpus"][key]
    assert cfg["corpus"]["shard_sha256"] == (
        "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e")
    for key in ("seq", "batch", "grad_accum", "steps", "tokens", "lr",
                "warmup", "log_every", "val_every", "save_every",
                "causal_sdpa", "gradient_checkpointing"):
        assert cfg["recipe"][key] == screen2["recipe"][key]
    assert cfg["recipe"]["steps"] == 3052
    assert cfg["recipe"]["tokens"] == 400031744
    assert cfg["eval"]["windows"] == 64
    assert cfg["eval"]["seq"] == 512
    assert cfg["decision"]["threshold_nats"] == 0.01
    assert cfg["decision"]["retention_margin_nats"] == 0.01
    assert cfg["capacity_match"] == {
        "baseline_params": 63389184, "tolerance_pct": 1.0,
        "criterion": cfg["capacity_match"]["criterion"]}

    assert list(cfg["arms"]) == list(schema.EXPECTED_ARMS)
    assert cfg["run_order"] == list(schema.EXPECTED_ARMS)
    assert cfg["arms"]["modern_full"]["role"] == "control"
    assert cfg["arms"]["modern_full"]["dropped_component"] is None
    assert cfg["arms"]["modern_full"]["cli_args"] == ["--modern-block"]
    assert cfg["arms"]["modern_full"]["expected_params"] == 63027047
    for name, arm in cfg["arms"].items():
        assert arm["expected_params"] == EXPECTED_PARAMS[name]
        assert arm["cli_args"] == EXPECTED_CLI[name]
        assert arm["model"] == {
            "dim": 768, "layers": 8, "heads": 12, "ff": EXPECTED_FF[name]}
        assert arm["param_matched"] is True
        assert arm["family"] == "architecture_ablation"
        assert arm["extra_files"] == list(schema.ARM_EXTRA_FILES)
        assert "src/atomzero/muon.py" in arm["extra_files"]
        assert "src/atomzero/ttt_memory.py" in arm["extra_files"]
        assert "src/atomzero/gated_deltanet.py" in arm["extra_files"]
        assert arm["source"]["branch"] == "research/modern-block-ablation"
        assert arm["source"]["commit"] == cfg["base_commit"]
        assert arm["expected_config_subset"]["logit_softcap"] == 0.0
        assert arm["expected_config_subset"]["causal_sdpa"] is True
        delta_pct = ((arm["expected_params"] - 63389184) / 63389184 * 100.0)
        assert abs(delta_pct) <= 1.0
        assert arm["param_delta_vs_baseline_pct"] == round(delta_pct, 4)
        if name != "modern_full":
            assert arm["role"] == "leave_one_out"
            assert arm["dropped_component"] in schema.FEATURES
            assert "--modern-block" not in arm["cli_args"]
            assert arm["expected_config_subset"]["modern_block"] is False
            dropped = arm["dropped_component"]
            assert arm["expected_config_subset"][dropped] is False
            for key in schema.FEATURES:
                if key != dropped:
                    assert arm["expected_config_subset"][key] is True
    assert cfg["arms"]["modern_full"]["expected_config_subset"][
        "modern_block"] is True
    for key in schema.FEATURES:
        assert cfg["arms"]["modern_full"]["expected_config_subset"][key] is True
    assert set(cfg["deferred_arms"]["arms"]) == set(schema.DEFERRED_ARMS)
    assert "logit" in cfg["deferred_arms"]["logit_softcap_note"].lower()
    assert cfg["budget"]["sequential_arms"] == 7
    assert cfg["budget"]["pod_count"] == 1
    assert cfg["budget"]["estimated_cost_usd"] <= cfg["budget"]["spend_cap_usd"]
    assert cfg["runner"]["workspace"] == "/workspace/modernablation"
    no_claim = cfg["decision"]["no_claim"].lower()
    for needle in ("screening", "not a release", "asi", "terminal-bench"):
        assert needle in no_claim
    assert "multiplicity" in cfg["decision"]["multiple_comparison_note"].lower()


def _config_mutations(cfg: dict):
    muts = []

    def add(desc, fn):
        m = copy.deepcopy(cfg)
        fn(m)
        muts.append((desc, m))

    add("schema_version", lambda m: m.update(schema_version=2))
    add("round", lambda m: m.update(round="wrong"))
    add("phase", lambda m: m.update(phase="wrong"))
    add("name", lambda m: m.update(name="wrong"))
    add("base_commit", lambda m: m.update(base_commit="0" * 40))
    add("seed", lambda m: m.update(seed=20261227))
    add("purpose", lambda m: m.update(purpose=""))
    add("harness_note", lambda m: m.update(harness_note=""))
    add("capacity_params", lambda m: m["capacity_match"].update(
        baseline_params=63027047))
    add("capacity_tol", lambda m: m["capacity_match"].update(
        tolerance_pct=1.5))
    add("capacity_criterion", lambda m: m["capacity_match"].update(
        criterion=""))
    add("baseline_loss", lambda m: m["baseline"].update(
        eval_loss=3.35))
    add("baseline_params", lambda m: m["baseline"].update(
        params=63027047))
    add("baseline_model", lambda m: m["baseline"]["model"].update(ff=2048))
    add("baseline_caveat", lambda m: m["baseline"].update(
        reconstruction_caveat=""))
    add("corpus_sha", lambda m: m["corpus"].update(shard_sha256="0" * 64))
    add("corpus_source", lambda m: m["corpus"].update(source="x"))
    add("recipe_steps", lambda m: m["recipe"].update(steps=3051))
    add("recipe_tokens", lambda m: m["recipe"].update(tokens=1))
    add("recipe_lr", lambda m: m["recipe"].update(lr=1e-3))
    add("recipe_causal", lambda m: m["recipe"].update(causal_sdpa=False))
    add("recipe_note", lambda m: m["recipe"].update(note=""))
    add("eval_windows", lambda m: m["eval"].update(windows=32))
    add("eval_device", lambda m: m["eval"].update(device="cpu"))
    add("arms_order", lambda m: m.update(arms={
        k: m["arms"][k] for k in reversed(list(m["arms"]))}))
    add("arm_family", lambda m: m["arms"]["modern_full"].update(
        family="x"))
    add("arm_role", lambda m: m["arms"]["modern_full"].update(role="x"))
    add("arm_dropped", lambda m: m["arms"]["loo_rope"].update(
        dropped_component="rmsnorm"))
    add("arm_params", lambda m: m["arms"]["modern_full"].update(
        expected_params=63389184))
    add("arm_ff", lambda m: m["arms"]["modern_full"]["model"].update(
        ff=3072))
    add("arm_cli", lambda m: m["arms"]["modern_full"].update(
        cli_args=["--rope", "--rmsnorm", "--swiglu", "--qk-norm",
                  "--value-residual", "--gated-attn"]))
    add("arm_loo_uses_preset", lambda m: m["arms"]["loo_rope"].update(
        cli_args=m["arms"]["loo_rope"]["cli_args"] + ["--modern-block"]))
    add("arm_loo_missing_flag", lambda m: m["arms"]["loo_rope"].update(
        cli_args=m["arms"]["loo_rope"]["cli_args"][:-1]))
    add("arm_loo_extra_flag", lambda m: m["arms"]["loo_rope"].update(
        cli_args=m["arms"]["loo_rope"]["cli_args"] + ["--logit-softcap",
                                                      "30"]))
    add("arm_source_commit", lambda m: m["arms"]["loo_rope"]["source"].update(
        commit="0" * 40))
    add("arm_source_branch", lambda m: m["arms"]["loo_rope"]["source"].update(
        branch="wrong"))
    add("arm_source_doc", lambda m: m["arms"]["loo_rope"]["source"].update(
        doc="wrong"))
    add("arm_extra_files", lambda m: m["arms"]["loo_rope"].update(
        extra_files=["src/atomzero/ttt_memory.py"]))
    add("arm_subset_flag", lambda m: m["arms"]["loo_rope"][
        "expected_config_subset"].update(rope=True))
    add("arm_subset_logit", lambda m: m["arms"]["loo_swiglu"][
        "expected_config_subset"].update(logit_softcap=30.0))
    add("arm_defaults", lambda m: m["arms"]["modern_full"][
        "documented_defaults"].update(lr=1e-3))
    add("arm_caveats", lambda m: m["arms"]["modern_full"].update(caveats=[]))
    add("arm_param_matched", lambda m: m["arms"]["modern_full"].update(
        param_matched=False))
    add("run_order", lambda m: m["run_order"].pop())
    add("threshold", lambda m: m["decision"].update(threshold_nats=0.02))
    add("retention_margin", lambda m: m["decision"].update(
        retention_margin_nats=0.02))
    add("control_arm", lambda m: m["decision"].update(
        modern_control_arm="loo_rope"))
    add("decision_rule", lambda m: m["decision"].update(rule=""))
    add("decision_screening_rule", lambda m: m["decision"].update(
        screening_rule=""))
    add("decision_caveats", lambda m: m["decision"].update(caveats=[]))
    add("decision_no_claim", lambda m: m["decision"].update(
        no_claim="A pass means better loss."))
    add("decision_multiple_comparison", lambda m: m["decision"].update(
        multiple_comparison_note=""))
    add("resume", lambda m: m["resume"].update(skip_arm_if=""))
    add("runner_workspace", lambda m: m["runner"].update(
        workspace="/workspace/x"))
    add("runner_attempts", lambda m: m["runner"].update(max_arm_attempts=5))
    add("runner_help", lambda m: m["runner"].update(
        preflight_check_cli_help=False))
    add("budget_sequential", lambda m: m["budget"].update(sequential_arms=6))
    add("budget_cost", lambda m: m["budget"].update(estimated_cost_usd=99.0))
    add("budget_ttl", lambda m: m["budget"].update(ttl_hours=1.0))
    add("deferred_status", lambda m: m["deferred_arms"].update(
        status="active"))
    add("deferred_param", lambda m: m["deferred_arms"]["arms"][
        "add_swiglu"].update(expected_params=1))
    add("deferred_missing", lambda m: m["deferred_arms"]["arms"].pop(
        "add_rope"))
    return muts


def test_config_validation_rejects_mutations():
    cfg = load_cfg()
    muts = _config_mutations(cfg)
    assert len(muts) >= 40
    for desc, mutated in muts:
        problems = schema.validate_config(mutated)
        assert problems, f"mutation {desc} was not rejected"
    for bad in (None, [], "x", 1):
        assert schema.validate_config(bad)


# ---------------------------------------------------------------------------
# CPU model construction, params, forward/backward, CLI preflight
# ---------------------------------------------------------------------------

def test_expected_params_match_cpu_instantiation_and_config_subsets():
    cfg = load_cfg()
    for arm_name, arm in cfg["arms"].items():
        subset = arm["expected_config_subset"]
        model = TransformerLM(
            subset["vocab"], dim=subset["dim"], layers=subset["layers"],
            heads=subset["heads"], ff=subset["ff"],
            max_seq=subset["max_seq"], causal_sdpa=subset["causal_sdpa"],
            **arm_kwargs(subset))
        count = sum(p.numel() for p in model.parameters())
        assert count == arm["expected_params"] == EXPECTED_PARAMS[arm_name]
        assert schema.config_subset_mismatches(
            model.config_dict(), subset) == []
        delta_pct = (count - schema.BASELINE_PARAMS) / schema.BASELINE_PARAMS * 100
        assert abs(delta_pct) <= schema.CAPACITY_TOLERANCE_PCT
        del model
    for name, spec in cfg["deferred_arms"]["arms"].items():
        subset = spec["expected_config_subset"]
        model = TransformerLM(
            subset["vocab"], dim=subset["dim"], layers=subset["layers"],
            heads=subset["heads"], ff=subset["ff"],
            max_seq=subset["max_seq"], causal_sdpa=subset["causal_sdpa"],
            **arm_kwargs(subset))
        count = sum(p.numel() for p in model.parameters())
        assert count == spec["expected_params"], name
        assert schema.config_subset_mismatches(
            model.config_dict(), subset) == []
        del model


def test_active_arms_tiny_forward_backward_causality_and_roundtrip():
    cfg = load_cfg()
    for arm_name, arm in cfg["arms"].items():
        subset = arm["expected_config_subset"]
        kwargs = arm_kwargs(subset)
        torch.manual_seed(11)
        tiny = TransformerLM(
            64, dim=32, layers=2, heads=4, ff=48, max_seq=16,
            causal_sdpa=True, **kwargs)
        x = torch.randint(0, 64, (2, 16))
        logits = tiny(x)
        assert logits.shape == (2, 16, 64)
        assert torch.isfinite(logits).all()
        loss = logits.float().pow(2).mean()
        loss.backward()
        grads = [p.grad for p in tiny.parameters() if p.grad is not None]
        assert grads and all(torch.isfinite(g).all() for g in grads)
        assert any(float(g.abs().sum()) > 0 for g in grads)
        tiny.eval()
        changed = x.clone()
        changed[:, 10:] = (changed[:, 10:] + 3) % 64
        with torch.no_grad():
            y1 = tiny(x)
            y2 = tiny(changed)
        torch.testing.assert_close(y1[:, :10], y2[:, :10],
                                   atol=1e-5, rtol=1e-5)
        rebuilt = TransformerLM.from_config(tiny.config_dict()).eval()
        rebuilt.load_state_dict(tiny.state_dict())
        with torch.no_grad():
            torch.testing.assert_close(tiny(x), rebuilt(x),
                                       atol=1e-6, rtol=1e-5)
        del tiny, rebuilt


def test_source_commit_and_files_exist_in_git():
    cfg = load_cfg()
    commit = cfg["base_commit"]
    res = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "-e", f"{commit}^{{commit}}"],
        capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    res = subprocess.run(
        ["git", "-C", str(REPO), "merge-base", "--is-ancestor", commit, "HEAD"],
        capture_output=True, text=True)
    assert res.returncode == 0, f"{commit} is not an ancestor of HEAD"
    for arm_name, arm in cfg["arms"].items():
        assert arm["source"]["commit"] == commit
        for rel in runner.arm_needed_files(arm):
            chk = subprocess.run(
                ["git", "-C", str(REPO), "cat-file", "-e",
                 f"{commit}:{rel}"], capture_output=True, text=True)
            assert chk.returncode == 0, f"{arm_name} missing {rel} at {commit}"


def _local_import_closure(entry_rel: str) -> set[str]:
    import ast
    queue = [entry_rel]
    seen: set[str] = set()
    while queue:
        rel = queue.pop()
        if rel in seen:
            continue
        path = REPO / rel
        if not path.is_file():
            continue
        seen.add(rel)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            mods: list[str] = []
            if isinstance(node, ast.Import):
                mods = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    mods = [node.module]
            for mod in mods:
                if mod.startswith("atomzero"):
                    base = "src/" + mod.replace(".", "/")
                    pkg_init = "src/atomzero/__init__.py"
                elif mod.startswith("research"):
                    base = mod.replace(".", "/")
                    pkg_init = "research/__init__.py"
                else:
                    continue
                candidates = [pkg_init]
                if (REPO / (base + ".py")).is_file():
                    candidates.append(base + ".py")
                if (REPO / base / "__init__.py").is_file():
                    candidates.append(base + "/__init__.py")
                for cand in candidates:
                    if cand not in seen:
                        queue.append(cand)
    return seen


def test_import_closure_declared_in_config_and_arm_needed_files():
    cfg = load_cfg()
    train_closure = _local_import_closure("research/train_dense_lm.py")
    assert train_closure == {
        "research/train_dense_lm.py",
        "src/atomzero/__init__.py",
        "src/atomzero/muon.py",
        "src/atomzero/transformer.py",
        "src/atomzero/gated_deltanet.py",
        "src/atomzero/ttt_memory.py",
    }
    eval_closure = _local_import_closure("research/eval_pretrain.py")
    eval_required = {
        "research/eval_pretrain.py",
        "research/adapter_runtime.py",
        "src/atomzero/__init__.py",
        "src/atomzero/transformer.py",
        "src/atomzero/lora.py",
        "src/atomzero/gated_deltanet.py",
        "src/atomzero/ttt_memory.py",
    }
    assert eval_required <= eval_closure
    for arm in cfg["arms"].values():
        needed = set(runner.arm_needed_files(arm))
        assert set(schema.SRC_IMPORT_CLOSURE) <= needed
        assert (train_closure - {"research/train_dense_lm.py"}) <= needed
        assert (eval_required - {"research/eval_pretrain.py"}) <= needed
        assert set(arm["extra_files"]) <= needed


def test_trainer_cli_help_accepts_all_arm_and_deferred_flags():
    cfg = load_cfg()
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO), str(REPO / "src"), env.get("PYTHONPATH", "")])
    res = subprocess.run(
        [sys.executable, str(REPO / "research" / "train_dense_lm.py"),
         "--help"], cwd=str(REPO), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    assert res.returncode == 0, res.stderr
    help_text = (res.stdout or "") + "\n" + (res.stderr or "")
    flags = set()
    for arm in cfg["arms"].values():
        flags.update(tok for tok in arm["cli_args"] if tok.startswith("--"))
    for spec in cfg["deferred_arms"]["arms"].values():
        flags.update(tok for tok in spec["cli_args"] if tok.startswith("--"))
    for flag in sorted(flags):
        assert flag in help_text, flag


# ---------------------------------------------------------------------------
# Schema eval report, command validation
# ---------------------------------------------------------------------------

def test_validate_eval_report_accepts_valid_and_rejects_mutations():
    cfg = load_cfg()
    arm_name = "loo_rope"
    arm = cfg["arms"][arm_name]
    entry = {
        "params": arm["expected_params"],
        "config": dict(arm["expected_config_subset"]),
        "step": cfg["recipe"]["steps"],
        "seen": cfg["recipe"]["tokens"],
        "windows": cfg["eval"]["windows"],
        "seq": cfg["eval"]["seq"],
        "loss": 3.2,
        "ppl": 24.0,
        "bpb": 1.2,
    }
    _, loss, problems = schema.validate_eval_report(cfg, arm_name, [entry])
    assert problems == [] and loss == pytest.approx(3.2)

    muts = []

    def mutate(desc, fn):
        obj = copy.deepcopy([entry])
        fn(obj[0])
        muts.append((desc, obj))

    mutate("params", lambda e: e.update(params=63389184))
    mutate("step", lambda e: e.update(step=3051))
    mutate("seen", lambda e: e.update(seen=1))
    mutate("windows", lambda e: e.update(windows=32))
    mutate("seq", lambda e: e.update(seq=256))
    mutate("loss_missing", lambda e: e.pop("loss"))
    mutate("loss_negative", lambda e: e.update(loss=-1.0))
    mutate("loss_bool", lambda e: e.update(loss=True))
    mutate("ppl_bad", lambda e: e.update(ppl=0.0))
    mutate("config_missing", lambda e: e.pop("config"))
    mutate("config_rope_true", lambda e: e["config"].update(rope=True))
    mutate("config_modern_true", lambda e: e["config"].update(
        modern_block=True))
    mutate("config_ff", lambda e: e["config"].update(ff=3072))
    mutate("config_softcap", lambda e: e["config"].update(logit_softcap=30.0))
    mutate("config_ttt", lambda e: e["config"].update(
        ttt={"enabled": True}))
    mutate("config_linear", lambda e: e["config"].update(
        linear_attn_ratio=0.5))
    mutate("config_speedrun", lambda e: e["config"].update(
        speedrun_tricks=True))
    mutate("config_causal", lambda e: e["config"].update(causal_sdpa=False))
    for desc, obj in muts:
        _, _, probs = schema.validate_eval_report(cfg, arm_name, obj)
        assert probs, f"eval mutation {desc} not rejected"
    assert schema.validate_eval_report(cfg, "unknown", [entry])[2]
    assert schema.validate_eval_report(cfg, arm_name, [])[2]
    assert schema.validate_eval_report(cfg, arm_name, [entry, entry])[2]


def test_runner_build_cmds_match_frozen_recipe_and_fail_closed():
    cfg = load_cfg()
    for arm_name, arm in cfg["arms"].items():
        arm_dir = Path("/workspace/modernablation/arms") / arm_name
        ckpt = Path("/workspace/modernablation/artifacts") / arm_name / "ckpt"
        corpus = Path("/workspace/modernablation/data/corpus_v6_shard_1gb.bin")
        tok = Path("/workspace/modernablation/data/chat_en_bpe8k.json")
        out = (Path("/workspace/modernablation/artifacts") / arm_name /
               "eval.json.tmp")
        cmd = runner.build_train_cmd(cfg, arm, arm_dir, ckpt, corpus)
        eval_cmd = runner.build_eval_cmd(cfg, arm_dir, ckpt, corpus, tok, out)
        probs: list[str] = []
        schema._validate_train_cmd(cmd, cfg, arm_name, probs)
        schema._validate_eval_cmd(eval_cmd, cfg, arm_name, probs)
        assert probs == [], (arm_name, probs)
        if arm["cli_args"]:
            assert cmd[-len(arm["cli_args"]):] == arm["cli_args"]

        bad = list(cmd) + ["--max-tokens", "10"]
        bp: list[str] = []
        schema._validate_train_cmd(bad, cfg, arm_name, bp)
        assert bp
        dup = list(cmd) + ["--seed", "20261226"]
        dp: list[str] = []
        schema._validate_train_cmd(dup, cfg, arm_name, dp)
        assert dp
        missing = list(cmd)
        if arm["cli_args"]:
            idx = missing.index(arm["cli_args"][0])
            missing = missing[:idx] + missing[idx + 1:]
            mp: list[str] = []
            schema._validate_train_cmd(missing, cfg, arm_name, mp)
            assert mp


# ---------------------------------------------------------------------------
# Aggregate gate, contrasts and fail-closed behaviour
# ---------------------------------------------------------------------------

def test_aggregate_valid_gate_and_modern_contrasts(tmp_path: Path):
    losses = {
        "modern_full": 3.10,
        "loo_rope": 3.105,            # drop +0.005 -> retains candidate
        "loo_rmsnorm": 3.095,         # drop -0.005 -> retains candidate
        "loo_swiglu": 3.20,           # drop +0.10 -> hurts beyond margin
        "loo_qk_norm": 3.101,         # drop +0.001 -> retains candidate
        "loo_value_residual": 3.12,   # drop +0.02 -> hurts beyond margin
        "loo_gated_attn": 3.50,       # FAIL vs dense gate
    }
    _make_artifacts(tmp_path, losses=losses)
    summary, problems = agg.aggregate(tmp_path, config_path=CONFIG)
    assert problems == []
    assert summary["integrity_ok"] is True
    assert summary["harness"] == "modern_block_ablation"
    assert summary["config_valid"] is True
    assert summary["config_sha256"] == hashlib.sha256(
        CONFIG.read_bytes()).hexdigest()
    for name, loss in losses.items():
        rec = summary["arms"][name]
        assert rec["status"] == ("FAIL" if name == "loo_gated_attn" else "PASS")
        assert rec["final_eval_loss"] == pytest.approx(loss)
        assert rec["delta_vs_baseline_nats"] == pytest.approx(loss - BASELINE)
        assert rec["params"] == EXPECTED_PARAMS[name]
        assert rec["params_match"] is True
        assert rec["capacity_matched"] is True
        assert rec["config_matches_expected"] is True
        assert rec["problems"] == []
        assert rec["tok_s"] == pytest.approx(400031744 / 3600.0)
    assert summary["overall"]["verdict"] == "ARMS_WIN"
    assert summary["overall"]["wins"] == [
        n for n in schema.EXPECTED_ARMS if n != "loo_gated_attn"]
    assert summary["overall"]["fails"] == ["loo_gated_attn"]
    assert summary["overall"]["no_data"] == []
    assert summary["overall"]["modern_control_pass"] is True
    assert set(summary["overall"]["retention_candidate_arms"]) == {
        "loo_rope", "loo_rmsnorm", "loo_qk_norm"}
    contrasts = summary["modern_contrasts"]
    assert contrasts["modern_control_arm"] == "modern_full"
    assert contrasts["modern_full_valid"] is True
    assert contrasts["modern_full_eval_loss"] == pytest.approx(3.10)
    c = contrasts["comparisons"]
    assert c["loo_rope"]["drop_cost_nats"] == pytest.approx(0.005)
    assert c["loo_rope"]["retains_modern_gain_within_margin"] is True
    assert c["loo_rmsnorm"]["drop_cost_nats"] == pytest.approx(-0.005)
    assert c["loo_rmsnorm"]["retains_modern_gain_within_margin"] is True
    assert c["loo_swiglu"]["drop_cost_nats"] == pytest.approx(0.10)
    assert c["loo_swiglu"]["retains_modern_gain_within_margin"] is False
    assert c["loo_swiglu"]["component_hurts_beyond_margin"] is True
    assert c["loo_qk_norm"]["retains_modern_gain_within_margin"] is True
    assert c["loo_value_residual"]["retains_modern_gain_within_margin"] is False
    assert c["loo_gated_attn"]["beats_dense_gate"] is False
    assert c["loo_gated_attn"]["retains_modern_gain_within_margin"] is False


def test_gate_and_retention_boundary_exact(tmp_path: Path):
    boundary = BASELINE - 0.01
    losses = {name: 3.10 for name in schema.EXPECTED_ARMS}
    losses["modern_full"] = 3.10
    losses["loo_rope"] = 3.10 + 0.01           # exact retention boundary
    losses["loo_rmsnorm"] = 3.10 + 0.01000001  # just outside margin
    losses["loo_swiglu"] = boundary            # exact dense gate boundary
    losses["loo_qk_norm"] = boundary + 1e-11   # just outside gate
    _make_artifacts(tmp_path, losses=losses)
    summary, problems = agg.aggregate(tmp_path, config_path=CONFIG)
    assert problems == []
    assert summary["arms"]["loo_swiglu"]["status"] == "PASS"
    assert summary["arms"]["loo_qk_norm"]["status"] == "FAIL"
    c = summary["modern_contrasts"]["comparisons"]
    assert c["loo_rope"]["retains_modern_gain_within_margin"] is True
    assert c["loo_rmsnorm"]["retains_modern_gain_within_margin"] is False
    assert summary["overall"]["verdict"] == "ARMS_WIN"


def test_missing_corrupt_and_schema_mismatch_fail_closed(tmp_path: Path):
    _make_artifacts(tmp_path)
    # Missing eval.json -> NO-DATA / INCOMPLETE / integrity false.
    (tmp_path / "loo_rope" / "eval.json").unlink()
    summary, problems = agg.aggregate(tmp_path, config_path=CONFIG)
    assert summary["arms"]["loo_rope"]["status"] == "NO-DATA"
    assert summary["overall"]["verdict"] == "INCOMPLETE"
    assert summary["integrity_ok"] is False
    assert any("loo_rope" in p for p in problems)

    # Corrupt eval.json fail-closed.
    case = tmp_path / "corrupt"
    _make_artifacts(case)
    (case / "loo_rope" / "eval.json").write_text("{not json", encoding="utf-8")
    summary, problems = agg.aggregate(case, config_path=CONFIG)
    assert summary["arms"]["loo_rope"]["status"] == "NO-DATA"
    assert summary["integrity_ok"] is False

    # Fail-closed JSON mutations each make the tampered arm NO-DATA.
    mutations = [
        ("params", "eval", lambda o: o[0].update(params=63389184)),
        ("eval_config_rope", "eval",
         lambda o: o[0]["config"].update(rope=True)),
        ("eval_config_ff", "eval",
         lambda o: o[0]["config"].update(ff=3072)),
        ("eval_step", "eval", lambda o: o[0].update(step=3051)),
        ("eval_windows", "eval", lambda o: o[0].update(windows=32)),
        ("eval_corpus_loss_missing", "eval", lambda o: o[0].pop("loss")),
        ("run_cli_args", "run", lambda o: o.update(cli_args=[])),
        ("run_extra_flag", "run",
         lambda o: o["cmd"].extend(["--max-tokens", "1"])),
        ("run_missing_flag", "run",
         lambda o: o["cmd"].remove("--causal-sdpa")),
        ("run_eval_extra_flag", "run",
         lambda o: o["eval_cmd"].extend(["--foo", "1"])),
        ("run_source_commit", "run",
         lambda o: o.update(source_commit="0" * 40)),
        ("run_tokens", "run", lambda o: o.update(tokens=1)),
        ("run_seed", "run", lambda o: o.update(seed=20261227)),
        ("run_params", "run", lambda o: o.update(params=63389184)),
        ("run_eval_loss_mismatch", "run", lambda o: o.update(eval_loss=3.0)),
        ("run_eval_loss_missing", "run", lambda o: o.pop("eval_loss")),
        ("run_baseline_eval_loss_missing", "run",
         lambda o: o.pop("baseline_eval_loss")),
        ("run_baseline_eval_loss_wrong", "run",
         lambda o: o.update(baseline_eval_loss=3.30)),
        ("run_corpus_sha", "run",
         lambda o: o["corpus"].update(sha256="0" * 64)),
        ("run_corpus_bytes", "run",
         lambda o: o["corpus"].update(bytes=1)),
        ("run_arch_config", "run",
         lambda o: o["architecture_config"].update(rope=True)),
        ("run_config_matches", "run",
         lambda o: o.update(config_matches_expected=False)),
        ("run_harness", "run", lambda o: o.update(harness="wrong")),
        ("run_round", "run", lambda o: o.update(round="wrong")),
        ("run_wall", "run", lambda o: o.update(train_wall_seconds=-1.0)),
    ]
    for idx, (desc, which, fn) in enumerate(mutations):
        case = tmp_path / f"mut_{idx}"
        _make_artifacts(case)
        arm_dir = case / "loo_rope"
        target = arm_dir / ("eval.json" if which == "eval" else "run.json")
        obj = json.loads(target.read_text(encoding="utf-8"))
        fn(obj)
        target.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
        summary, problems = agg.aggregate(case, config_path=CONFIG)
        assert summary["arms"]["loo_rope"]["status"] == "NO-DATA", desc
        assert summary["integrity_ok"] is False, desc
        assert summary["arms"]["loo_rope"]["problems"], desc


def test_modern_control_missing_makes_contrasts_no_data(tmp_path: Path):
    _make_artifacts(tmp_path)
    (tmp_path / "modern_full" / "run.json").unlink()
    summary, problems = agg.aggregate(tmp_path, config_path=CONFIG)
    assert summary["arms"]["modern_full"]["status"] == "NO-DATA"
    assert summary["overall"]["modern_control_pass"] is False
    assert summary["modern_contrasts"]["modern_full_valid"] is False
    for comp in summary["modern_contrasts"]["comparisons"].values():
        assert comp["drop_cost_nats"] is None
        assert comp["retains_modern_gain_within_margin"] is None
    assert summary["overall"]["verdict"] == "INCOMPLETE"


def test_invalid_config_and_baseline_override_fail_closed(tmp_path: Path):
    _make_artifacts(tmp_path)
    bad_cfg = tmp_path / "bad_config.json"
    cfg = load_cfg()
    cfg["decision"]["threshold_nats"] = 0.02
    bad_cfg.write_text(json.dumps(cfg), encoding="utf-8")
    summary, problems = agg.aggregate(tmp_path, config_path=bad_cfg)
    assert summary["integrity_ok"] is False
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert problems

    summary, problems = agg.aggregate(tmp_path, config_path=tmp_path /
                                      "missing_config.json")
    assert summary["overall"]["verdict"] == "NO-DATA"
    assert problems

    summary, problems = agg.aggregate(
        tmp_path, baseline_loss=BASELINE - 0.001, config_path=CONFIG)
    assert summary["integrity_ok"] is False
    assert summary["baseline"]["mismatch_with_config"] is True
    assert any("baseline mismatch" in p for p in problems)


def test_aggregate_main_cli_and_atomic_write(tmp_path: Path, capsys):
    _make_artifacts(tmp_path / "art")
    out = tmp_path / "summary.json"
    argv = ["modernablation_aggregate.py", "--artifacts",
            str(tmp_path / "art"), "--out", str(out), "--config", str(CONFIG)]
    old = sys.argv
    try:
        sys.argv = argv
        rc = agg.main()
    finally:
        sys.argv = old
    assert rc == 0
    assert out.is_file()
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert parsed["integrity_ok"] is True
    captured = capsys.readouterr().out
    assert "modern_contrasts" in captured and "ARMS_WIN" in captured

    # Missing artifacts -> nonzero exit and summary written fail-closed.
    out2 = tmp_path / "summary2.json"
    try:
        sys.argv = ["modernablation_aggregate.py", "--artifacts",
                    str(tmp_path / "missing"), "--out", str(out2),
                    "--config", str(CONFIG)]
        rc2 = agg.main()
    finally:
        sys.argv = old
    assert rc2 == 1
    assert json.loads(out2.read_text(encoding="utf-8"))["integrity_ok"] is False


# ---------------------------------------------------------------------------
# Watcher, bundle pins, prereg hashes
# ---------------------------------------------------------------------------

def test_watcher_defaults_and_paths():
    args = watch.parse_args([])
    assert args.remote_root == "/workspace/modernablation"
    assert args.remote_tar == "/workspace/modernablation_results.tar.gz"
    assert args.timeout_hours == 12.0
    assert Path(args.config).name == "modernablation_config.json"
    assert Path(args.pod_info).name == "lium_modernablation.json"
    assert args.prefix == "modernablation"
    paths = watch.watcher_paths(Path("out"))
    assert paths["summary"].name == "modernablation_summary.json"
    assert paths["done"].name == "modernablation_watch_done.json"
    assert paths["failed"].name == "modernablation_watch_failed.json"
    assert paths["tar"].name == "modernablation_results.tar.gz"
    tar_cmd = watch.build_remote_tar_command(
        "/workspace/modernablation", "/workspace/x.tar.gz",
        "modernablation_config.json")
    for needle in (
            "research/modernablation_config.json",
            "research/modernablation_runner.py",
            "research/modernablation_schema.py",
            "pins.json",
            "--exclude='artifacts/*/ckpt/model*.pt'"):
        assert needle in tar_cmd


def test_checkpoint_metadata_deduplicates_tied_weights_full_and_loo(
        tmp_path: Path):
    cfg = load_cfg()
    log = tmp_path / "runner.log"
    for arm_name in ("modern_full", "loo_swiglu"):
        arm = cfg["arms"][arm_name]
        subset = arm["expected_config_subset"]
        model = TransformerLM(
            subset["vocab"], dim=subset["dim"], layers=subset["layers"],
            heads=subset["heads"], ff=subset["ff"],
            max_seq=subset["max_seq"], causal_sdpa=subset["causal_sdpa"],
            **arm_kwargs(subset))
        expected = arm["expected_params"]
        state = model.state_dict()
        raw_sum = sum(int(v.numel()) for v in state.values())
        # Tied tok.weight/head.weight are both serialized in state_dict.
        assert raw_sum == expected + subset["vocab"] * subset["dim"]
        ck = {
            "config": model.config_dict(),
            "state": state,
            "step": cfg["recipe"]["steps"],
            "seen": cfg["recipe"]["tokens"],
            "warmup": cfg["recipe"]["warmup"],
            "base_lr": cfg["recipe"]["lr"],
            "optimizer_name": "adamw",
        }
        ckpt_path = tmp_path / f"{arm_name}_model.pt"
        torch.save(ck, ckpt_path)
        del model
        meta = runner._checkpoint_metadata(ckpt_path, log)
        assert meta is not None
        assert meta["params"] == expected == arm["expected_params"]
        assert runner.validate_checkpoint_metadata(cfg, arm_name, meta) == []
        # Wrong checkpoint param count stays fail-closed.
        ck["state"].pop("blocks.0.attn.in_proj_weight")
        tampered = tmp_path / f"{arm_name}_tampered.pt"
        torch.save(ck, tampered)
        meta_bad = runner._checkpoint_metadata(tampered, log)
        assert meta_bad is not None
        assert meta_bad["params"] != expected
        problems = runner.validate_checkpoint_metadata(cfg, arm_name,
                                                       meta_bad)
        assert any("checkpoint params" in p for p in problems)
        del ck, state
        ckpt_path.unlink()
        tampered.unlink()


def _make_tar(path: Path, entries: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "w:gz") as tf:
        for name, content in entries.items():
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))


def _prep_watch_dir(tmp_path: Path, *, stale: bool = True):
    pod_info = tmp_path / "lium_modernablation.json"
    pod_info.write_text(json.dumps({
        "id": "pod-audit-1", "ip": "10.0.0.1", "name": "audit-pod",
        "ports": {"22": "2222"}}), encoding="utf-8")
    out_dir = tmp_path / "watch_out"
    out_dir.mkdir()
    paths = watch.watcher_paths(out_dir)
    if stale:
        paths["summary"].write_text('{"stale": "summary"}', encoding="utf-8")
        paths["done"].write_text('{"stale": "done"}', encoding="utf-8")
        paths["failed"].write_text('{"stale": "failed"}', encoding="utf-8")
    return pod_info, out_dir, paths


def _install_fake_watch(monkeypatch, *, state: str = "done",
                        tar_timeout: bool = False,
                        scp_timeout: bool = False,
                        aggregate_mode: str = "ok",
                        tar_escape: bool = False,
                        captured: list | None = None) -> None:
    def fake_run(cmd, timeout=120):
        if captured is not None:
            captured.append((list(cmd), timeout))
        if cmd and cmd[0] == "ssh":
            remote = cmd[-1]
            if "status.json" in remote and "cat" in remote:
                st = {"state": state, "step": 1, "tokens": 131072,
                      "completed_arms": [], "failed": {}}
                return subprocess.CompletedProcess(cmd, 0, json.dumps(st), "")
            if "tar -czf" in remote:
                if tar_timeout:
                    raise subprocess.TimeoutExpired(cmd, timeout)
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd and cmd[0] == "scp":
            if scp_timeout:
                raise subprocess.TimeoutExpired(cmd, timeout)
            local = Path(cmd[-1])
            entries = ({"../escape.txt": "bad", "artifacts/x.txt": "ok"}
                       if tar_escape else
                       {"artifacts/modern_full/run.json": "{}"})
            _make_tar(local, entries)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd and cmd[0] == "lium":
            if "ps" in cmd:
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd and any(str(x).endswith("modernablation_aggregate.py")
                       for x in cmd):
            if aggregate_mode == "timeout":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if aggregate_mode in ("fail_rc", "invalid_summary"):
                return subprocess.CompletedProcess(cmd, 1, "", "agg fail")
            out = Path(cmd[cmd.index("--out") + 1])
            out.parent.mkdir(parents=True, exist_ok=True)
            obj = {
                "harness": "modern_block_ablation",
                "integrity_ok": True,
                "overall": {"verdict": "ARMS_WIN"},
            }
            out.write_text(json.dumps(obj) + "\n", encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(watch, "run", fake_run)
    monkeypatch.setattr(watch, "pod_status", lambda _bin: "pod-audit-1 running")


def _run_fake_watch(monkeypatch, pod_info: Path, out_dir: Path,
                    timeout_hours: float = 0.0001) -> int:
    return watch.main([
        "--pod-info", str(pod_info),
        "--out-dir", str(out_dir),
        "--timeout-hours", str(timeout_hours),
        "--poll-seconds", "0.001",
        "--config", str(CONFIG),
    ])


def test_watcher_success_clears_stale_outputs_and_pins_tar(
        monkeypatch, tmp_path: Path):
    captured: list = []
    _install_fake_watch(monkeypatch, state="done", captured=captured)
    pod_info, out_dir, paths = _prep_watch_dir(tmp_path, stale=True)
    rc = _run_fake_watch(monkeypatch, pod_info, out_dir)
    assert rc == 0
    assert paths["done"].is_file()
    assert paths["summary"].is_file()
    assert not paths["failed"].exists(), "stale failed JSON survived success"
    done = json.loads(paths["done"].read_text(encoding="utf-8"))
    assert done["summary_overall"]["verdict"] == "ARMS_WIN"
    assert done["aggregate_rc"] == 0
    tar_cmds = [" ".join(cmd) for cmd, _ in captured
                if any("tar -czf" in str(x) for x in cmd)]
    assert tar_cmds
    for needle in ("research/modernablation_config.json",
                   "research/modernablation_runner.py",
                   "research/modernablation_schema.py", "pins.json"):
        assert needle in tar_cmds[0]


@pytest.mark.parametrize("state,timeout_hours,expected_reason", [
    ("failed", 0.0001, "runner_failed"),
    ("training", 0.00005, "watch_timeout"),
])
def test_watcher_failure_paths_clear_stale_done_and_summary(
        monkeypatch, tmp_path: Path, state: str, timeout_hours: float,
        expected_reason: str):
    _install_fake_watch(monkeypatch, state=state)
    pod_info, out_dir, paths = _prep_watch_dir(tmp_path, stale=True)
    rc = _run_fake_watch(monkeypatch, pod_info, out_dir,
                         timeout_hours=timeout_hours)
    assert rc == 1
    assert paths["failed"].is_file()
    assert not paths["done"].exists()
    assert not paths["summary"].exists()
    msg = json.loads(paths["failed"].read_text(encoding="utf-8"))
    assert msg["reason"] == expected_reason
    assert msg != {"stale": "failed"}


@pytest.mark.parametrize("kwargs,expected_reason", [
    ({"tar_timeout": True}, "remote_tar_timeout"),
    ({"scp_timeout": True}, "scp_timeout"),
])
def test_watcher_download_timeouts_write_fail_and_clear_stale(
        monkeypatch, tmp_path: Path, kwargs: dict, expected_reason: str):
    _install_fake_watch(monkeypatch, state="done", **kwargs)
    pod_info, out_dir, paths = _prep_watch_dir(tmp_path, stale=True)
    rc = _run_fake_watch(monkeypatch, pod_info, out_dir)
    assert rc == 1
    assert paths["failed"].is_file()
    assert not paths["done"].exists()
    assert not paths["summary"].exists()
    msg = json.loads(paths["failed"].read_text(encoding="utf-8"))
    assert msg["reason"] == expected_reason


@pytest.mark.parametrize("kwargs,expected_reason", [
    ({"aggregate_mode": "fail_rc"}, "aggregate_failed"),
    ({"aggregate_mode": "timeout"}, "aggregate_timeout"),
    ({"tar_escape": True}, "extract_failed"),
])
def test_watcher_aggregate_and_extract_failures_fail_closed(
        monkeypatch, tmp_path: Path, kwargs: dict, expected_reason: str):
    _install_fake_watch(monkeypatch, state="done", **kwargs)
    pod_info, out_dir, paths = _prep_watch_dir(tmp_path, stale=True)
    rc = _run_fake_watch(monkeypatch, pod_info, out_dir)
    assert rc == 1
    assert paths["failed"].is_file()
    assert not paths["done"].exists()
    assert not paths["summary"].exists()
    msg = json.loads(paths["failed"].read_text(encoding="utf-8"))
    assert msg["reason"] == expected_reason


def test_watcher_safe_extract_rejects_traversal(tmp_path: Path):
    tar_path = tmp_path / "evil.tar.gz"
    _make_tar(tar_path, {"../escape.txt": "bad", "artifacts/ok.txt": "ok"})
    dest = tmp_path / "extract"
    with pytest.raises(ValueError):
        watch.safe_extract_tar(tar_path, dest)
    assert not (tmp_path / "escape.txt").exists()
    good = tmp_path / "good.tar.gz"
    _make_tar(good, {"artifacts/ok.txt": "ok"})
    files = watch.safe_extract_tar(good, tmp_path / "extract_good")
    assert [p.name for p in files] == ["ok.txt"]


def test_bundle_builder_produces_frozen_pins(tmp_path: Path):
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle_builder.build_bundle(
        CONFIG, tmp_path / "bundle", tmp_path / "bundle.tar", None, REPO, None)
    assert result["phase"] == "modern_block_ablation"
    assert result["name"] == cfg["name"]
    assert result["tar_bytes"] > 0
    pins = json.loads(Path(result["pins_path"]).read_text(encoding="utf-8"))
    assert pins["harness"] == "modern_block_ablation"
    assert pins["round"] == cfg["round"]
    assert pins["phase"] == cfg["phase"]
    assert pins["name"] == cfg["name"]
    assert pins["arms"] == list(cfg["arms"])
    assert pins["config_sha256"] == result["config_sha256"]
    assert pins["config_sha256"] == hashlib.sha256(
        (tmp_path / "bundle" / "research" /
         "modernablation_config.json").read_bytes()).hexdigest()
    bundle_dir = tmp_path / "bundle"
    for name in ("modernablation_config.json",
                 "modernablation_runner.py",
                 "modernablation_schema.py"):
        assert (bundle_dir / "research" / name).is_file()
    assert (bundle_dir / "data" / "chat_en_bpe8k.json").is_file()
    assert (bundle_dir / "pins.json").is_file()
    for arm in cfg["arms"]:
        for rel in ("research/train_dense_lm.py",
                    "research/eval_pretrain.py",
                    "research/adapter_runtime.py",
                    "src/atomzero/__init__.py",
                    "src/atomzero/transformer.py",
                    "src/atomzero/lora.py",
                    "src/atomzero/gated_deltanet.py",
                    "src/atomzero/muon.py",
                    "src/atomzero/ttt_memory.py"):
            assert (bundle_dir / "arms" / arm / rel).is_file()
    for pin in pins["files"]:
        path = bundle_dir / pin["path"]
        assert path.is_file(), pin["path"]
        assert path.stat().st_size == pin["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    log = tmp_path / "pins.log"
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" / "modernablation_config.json", log)
    assert problems == []
    # Tampered bundled file fails closed.
    target = (bundle_dir / "arms" / "loo_rope" / "src" / "atomzero" /
              "transformer.py")
    target.write_text(target.read_text(encoding="utf-8") + "\n# tamper\n",
                      encoding="utf-8")
    problems = runner.verify_bundle_pins(
        bundle_dir, cfg,
        bundle_dir / "research" / "modernablation_config.json", log)
    assert any("sha256 mismatch" in p for p in problems)
    start = (bundle_dir / "start_modernablation.sh").read_text(
        encoding="utf-8")
    assert "/workspace/modernablation" in start
    assert "modernablation_config.json" in start
    assert "modernablation_runner.py" in start
    assert "check_env.py" in start


def test_extracted_tar_isolated_import_closure_and_params(tmp_path: Path):
    cfg = load_cfg()
    for arm in cfg["arms"].values():
        src = Path(arm["source"]["worktree"])
        if not src.is_dir():
            pytest.skip(f"source worktree missing: {src}")
    result = bundle_builder.build_bundle(
        CONFIG, tmp_path / "bundle", tmp_path / "bundle.tar", None, REPO, None)
    tar_path = Path(result["tar_path"])
    with tarfile.open(tar_path, "r:gz") as tf:
        names = set(tf.getnames())
    extract_dir = tmp_path / "extracted"
    watch.safe_extract_tar(tar_path, extract_dir)
    closure = (
        "src/atomzero/__init__.py",
        "src/atomzero/transformer.py",
        "src/atomzero/lora.py",
        "src/atomzero/gated_deltanet.py",
        "src/atomzero/muon.py",
        "src/atomzero/ttt_memory.py",
        "research/__init__.py",
        "research/train_dense_lm.py",
        "research/eval_pretrain.py",
        "research/adapter_runtime.py",
    )
    check_script = r'''
import json, sys
from pathlib import Path
import torch
arm_dir = Path(sys.argv[1]).resolve()
subset = json.loads(sys.argv[2])
expected = int(sys.argv[3])
import atomzero
import research
import atomzero.transformer
import atomzero.muon
import atomzero.ttt_memory
import atomzero.gated_deltanet
import atomzero.lora
import research.train_dense_lm
import research.eval_pretrain
for mod in (atomzero, atomzero.transformer, atomzero.muon,
            atomzero.ttt_memory, atomzero.gated_deltanet, atomzero.lora):
    f = str(Path(mod.__file__).resolve()).lower()
    assert f.startswith(str((arm_dir / "src").resolve()).lower()), (mod.__name__, f)
rf = str(Path(research.__file__).resolve()).lower()
assert rf.startswith(str(arm_dir).lower()), rf
from atomzero.transformer import TransformerLM
features = ("rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
            "gated_attn")
kw = ({"modern_block": True} if subset.get("modern_block") else
      {k: bool(subset.get(k, False)) for k in features})
tiny = TransformerLM(64, dim=32, layers=2, heads=4, ff=48, max_seq=16,
                     causal_sdpa=True, **kw)
x = torch.randint(0, 64, (2, 16))
with torch.no_grad():
    y = tiny(x)
assert tuple(y.shape) == (2, 16, 64) and torch.isfinite(y).all()
full = TransformerLM(subset["vocab"], dim=subset["dim"],
                     layers=subset["layers"], heads=subset["heads"],
                     ff=subset["ff"], max_seq=subset["max_seq"],
                     causal_sdpa=subset["causal_sdpa"], **kw)
n = sum(p.numel() for p in full.parameters())
assert n == expected, (n, expected)
cfg = full.config_dict()
for key, want in subset.items():
    assert cfg.get(key) == want, (key, cfg.get(key), want)
print(json.dumps({"params": n,
                  "atomzero": str(Path(atomzero.__file__).resolve()),
                  "research": str(Path(research.__file__).resolve())}))
'''
    for arm_name, arm in cfg["arms"].items():
        arm_dir = extract_dir / "arms" / arm_name
        for rel in closure:
            assert (arm_dir / rel).is_file(), (arm_name, rel)
            assert f"arms/{arm_name}/{rel}" in names, (arm_name, rel)
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(
            [str(arm_dir), str(arm_dir / "src")])
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONNOUSERSITE"] = "1"
        help_res = subprocess.run(
            [sys.executable, "research/train_dense_lm.py", "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120)
        assert help_res.returncode == 0, (arm_name, help_res.stderr)
        assert "ModuleNotFoundError" not in (help_res.stderr or "")
        help_text = (help_res.stdout or "") + (help_res.stderr or "")
        for flag in arm["cli_args"]:
            if flag.startswith("--"):
                assert flag in help_text, (arm_name, flag)
        check_res = subprocess.run(
            [sys.executable, "-c", check_script, str(arm_dir),
             json.dumps(arm["expected_config_subset"]),
             str(arm["expected_params"])],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        assert check_res.returncode == 0, (arm_name, check_res.stderr)
        out = json.loads(check_res.stdout.strip().splitlines()[-1])
        assert out["params"] == arm["expected_params"]
        assert Path(out["atomzero"]).is_relative_to(arm_dir / "src")
        assert Path(out["research"]).is_relative_to(arm_dir)


def test_prereg_doc_records_current_hashes():
    assert PREREG_DOC.is_file(), "PREREG doc missing"
    text = PREREG_DOC.read_text(encoding="utf-8")
    for rel in TRACKED:
        lf_bytes = (REPO / rel).read_bytes().replace(b"\r\n", b"\n")
        digest = hashlib.sha256(lf_bytes).hexdigest()
        assert digest in text, f"PREREG missing current sha256 for {rel}"
    cfg = load_cfg()
    canonical = json.dumps(cfg, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    assert digest in text, "PREREG missing canonical JSON sha256"
    assert cfg["base_commit"] in text
    assert "20261226" in text
