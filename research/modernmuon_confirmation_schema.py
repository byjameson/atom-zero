"""Shared fail-closed config and artifact validation for the pre-registered
Modern block + Muon confirmation package.

Primary mode (``baseline_mode == "reuse_modern_frozen"``): run ONLY the three
candidate seeds (20261227-20261229) with the confirmed modern-block preset +
Muon optimizer, and aggregate paired per-seed deltas against the frozen
confirmed modern-block AdamW runs from ``research/modern-block-confirmation``
(``modern_s<seed>``, same seeds/config) plus its dense63m baseline runs
(``baseline_s<seed>``, reported delta vs dense). Frozen modern config SHA-256
pins and per-artifact SHA-256 pins make reused baselines tamper-evident.

Fallback mode (``baseline_mode == "paired"``): run the paired modern-block
AdamW baseline and modern-block+Muon candidate for each seed on one pod
(6 runs), using the same schema/aggregate gate.

Dependencies: Python standard library only. The module is copied into the pod
bundle and imported by the runner, bundle builder and local aggregate.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_ROUND = "modern_muon_confirmation_v1"
EXPECTED_SEEDS = (20261227, 20261228, 20261229)
EXPECTED_BASE_COMMIT = "4bcefb6eda2dd199e84ed44fa12e27aec237c307"
CANDIDATE_ARM = "modern_muon"
BASELINE_ARM = "modern"
DENSE_ARM = "baseline"
EXPECTED_ARMS = (BASELINE_ARM, CANDIDATE_ARM)
EXPECTED_GATE_RUNS = 6
EXPECTED_THRESHOLD_NATS = -0.01
EXPECTED_DENSE_RUNS = 3
EXPECTED_MODERN_CONFIG_SHA256 = (
    "9e58671e80ebae2d6a7fe55fc4704a0c615242a63995d3f9ecae6fc0948225d2"
)
EXPECTED_MODERN_CANONICAL_CONFIG_SHA256 = (
    "a8abee1e0b75ad160b53e6b68b1afee0040df33e30748763e741bf15e4e695b4"
)
EXPECTED_MODERN_NAME = "modern_block_confirmation_63m_20261227"
EXPECTED_MODERN_PREREG_COMMIT = "fccc70cc011c9ef1a18b234cc8523adb7b6c1392"
EXPECTED_MODERN_RESULTS_COMMIT = "1d093774c8dabf1a9bb2d7a36148aa359f804ae5"

BASELINE_PARAMS = 63389184
MODERN_EXPECTED_PARAMS = 63027047
CAPACITY_TOLERANCE_PCT = 1.0

MODERN_REFERENCE_PER_SEED = {
    "20261227": {
        "baseline_eval_loss": 3.3694148994982243,
        "modern_eval_loss": 3.107110343873501,
        "delta_nats": -0.26230455562472343,
    },
    "20261228": {
        "baseline_eval_loss": 3.348595641553402,
        "modern_eval_loss": 3.1028023548424244,
        "delta_nats": -0.24579328671097755,
    },
    "20261229": {
        "baseline_eval_loss": 3.364942468702793,
        "modern_eval_loss": 3.0975624099373817,
        "delta_nats": -0.2673800587654114,
    },
}

EXPECTED_MODERN_ARTIFACT_SHA256 = {
    "modern_s20261227": {
        "run_json_sha256":
            "5b80d1268818fbb7bc613475445358fdb0a0b95dbf6a301bb775cf294c1f31a7",
        "eval_json_sha256":
            "19e73cd905eed45306c1a9f4bb8fddd424c2ad0a0356370fbcd66f5bc55af570",
    },
    "modern_s20261228": {
        "run_json_sha256":
            "c6b4a841a60a04bda8c305d30ce5f011a2ed35a28340adf6f0141c490767631e",
        "eval_json_sha256":
            "121972c141bbf6251689b45d0e843491dc614ee8ec1a911caf2fb666c77a178e",
    },
    "modern_s20261229": {
        "run_json_sha256":
            "0b62fe393afe1e7c1b5509bcad3ad4b9e52c34c939fb7e2ce7594c8294dc25f1",
        "eval_json_sha256":
            "d454559877c6f85382a9ec2ee028bb6c6c3459f56a6f7eab4a9564c7b649376d",
    },
    "baseline_s20261227": {
        "run_json_sha256":
            "c66533946ccd6ed8c6c4e34989620679274249b2558733c318d4a954dda487a9",
        "eval_json_sha256":
            "d09e1386737cec85ed41c155120072e1c9229d9c6d617b70bcc01f114b432327",
    },
    "baseline_s20261228": {
        "run_json_sha256":
            "f6e0e3405774342636f49ee826aab5519840b8e8ef2ef27ea4a8b4a0b32f34c0",
        "eval_json_sha256":
            "427f5b480cf05e8709b40c053d7c1afd54060cf0650f7f8f708fb7f67c2d3a29",
    },
    "baseline_s20261229": {
        "run_json_sha256":
            "1223a1890c6804cf51e6a14487f672fc20f9e6e5600bfc4ad378780979b88484",
        "eval_json_sha256":
            "ed09262a99d5a2baf58542842acd936a1db629e08107c6301e9977ebe9ab2f14",
    },
}

DENSE_EXPECTED_CONFIG_SUBSET = {
    "vocab": 8192,
    "dim": 768,
    "layers": 8,
    "heads": 12,
    "ff": 3072,
    "max_seq": 512,
}
MODERN_EXPECTED_CONFIG_SUBSET = {
    "vocab": 8192,
    "dim": 768,
    "layers": 8,
    "heads": 12,
    "ff": 2048,
    "max_seq": 512,
    "causal_sdpa": True,
    "modern_block": True,
    "rope": True,
    "rmsnorm": True,
    "swiglu": True,
    "qk_norm": True,
    "value_residual": True,
    "gated_attn": True,
    "logit_softcap": 0.0,
}
EXPECTED_MUON_OPTIMIZER_CONFIG = {
    "muon_lr": 0.02,
    "muon_momentum": 0.95,
    "muon_ns_steps": 5,
    "muon_nesterov": True,
    "muon_wd": 0.1,
    "muon_scale": "standard",
}

MODERN_SOURCE = {
    "branch": "research/modern-block-upgrades",
    "worktree_name": "modern_block_wt",
    "worktree": "C:/Users/biris/AppData/Local/Temp/opencode/modern_block_wt",
    "commit": "f6c68778dc62d5f5c85cb633975633116ea7c7f1",
    "doc": "docs/MODERN_BLOCK_UPGRADES.md",
}
CANDIDATE_SOURCE = {
    "branch": "research/modern-muon-confirmation",
    "worktree_name": "modern_muon_conf_wt",
    "worktree": (
        "C:/Users/biris/AppData/Local/Temp/opencode/modern_muon_conf_wt"
    ),
    "commit": "4bcefb6eda2dd199e84ed44fa12e27aec237c307",
    "doc": "docs/MODERN_MUON_COMBO.md",
}
DENSE_SOURCE = {
    "branch": "research/looped-transformer-ablation",
    "worktree_name": "looped_transformer_wt",
    "worktree": (
        "C:/Users/biris/AppData/Local/Temp/opencode/looped_transformer_wt"
    ),
    "commit": "723e5af4cdcab28731adfeeba4f5e431ee8291bd",
    "doc": "docs/LOOPED_TRANSFORMER_ABLATION.md",
}

MODERN_CLI_ARGS = ["--modern-block"]
MUON_CLI_ARGS = [
    "--optimizer", "muon",
    "--muon-lr", "0.02",
    "--muon-momentum", "0.95",
    "--muon-ns-steps", "5",
    "--muon-wd", "0.1",
    "--muon-scale", "standard",
]
MUON_ONLY_FLAGS = (
    "--optimizer", "--muon-lr", "--muon-momentum", "--muon-ns-steps",
    "--muon-wd", "--muon-scale", "--muon-no-nesterov",
)
MODERN_ONLY_FLAGS = (
    "--modern-block", "--arch", "--rope", "--rmsnorm", "--swiglu",
    "--qk-norm", "--value-residual", "--gated-attn", "--logit-softcap",
)

ARM_SPECS = {
    BASELINE_ARM: {
        "family": "architecture",
        "source": dict(MODERN_SOURCE),
        "extra_files": [],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 2048},
        "expected_params": MODERN_EXPECTED_PARAMS,
        "param_delta_vs_baseline_pct": -0.57,
        "param_matched": True,
        "cli_args": list(MODERN_CLI_ARGS),
        "expected_config_subset": dict(MODERN_EXPECTED_CONFIG_SUBSET),
        "documented_defaults": {
            "modern_block": True,
            "rope": True,
            "rmsnorm": True,
            "swiglu": True,
            "qk_norm": True,
            "value_residual": True,
            "gated_attn": True,
            "logit_softcap": 0.0,
            "ff": 2048,
            "optimizer": "adamw",
            "adamw_lr": 0.0006,
            "warmup": 16,
        },
    },
    CANDIDATE_ARM: {
        "family": "architecture_optimizer",
        "source": dict(CANDIDATE_SOURCE),
        "extra_files": [
            "src/atomzero/muon.py",
        ],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 2048},
        "expected_params": MODERN_EXPECTED_PARAMS,
        "param_delta_vs_baseline_pct": -0.57,
        "param_matched": True,
        "cli_args": list(MODERN_CLI_ARGS) + list(MUON_CLI_ARGS),
        "expected_config_subset": dict(MODERN_EXPECTED_CONFIG_SUBSET),
        "documented_defaults": {
            "modern_block": True,
            "rope": True,
            "rmsnorm": True,
            "swiglu": True,
            "qk_norm": True,
            "value_residual": True,
            "gated_attn": True,
            "logit_softcap": 0.0,
            "ff": 2048,
            "optimizer": "muon",
            "adamw_lr": 0.0006,
            "muon_lr": 0.02,
            "muon_momentum": 0.95,
            "muon_ns_steps": 5,
            "muon_nesterov": True,
            "muon_wd": 0.1,
            "muon_scale": "standard",
            "warmup": 16,
        },
    },
}

DENSE_SPEC = {
    "family": "dense",
    "source": dict(DENSE_SOURCE),
    "extra_files": [],
    "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
    "expected_params": BASELINE_PARAMS,
    "param_delta_vs_baseline_pct": 0.0,
    "param_matched": True,
    "cli_args": [],
    "expected_config_subset": dict(DENSE_EXPECTED_CONFIG_SUBSET),
}

EXPECTED_MODERN_PIN = {
    "name": EXPECTED_MODERN_NAME,
    "config_name": "modern_confirmation_config.json",
    "config_sha256": EXPECTED_MODERN_CONFIG_SHA256,
    "canonical_config_sha256": EXPECTED_MODERN_CANONICAL_CONFIG_SHA256,
    "source_branch": "research/modern-block-confirmation",
    "prereg_commit": EXPECTED_MODERN_PREREG_COMMIT,
    "results_commit": EXPECTED_MODERN_RESULTS_COMMIT,
    "default_baseline_artifacts_dir": (
        "C:/Users/biris/AppData/Local/Temp/opencode/"
        "modconf_artifacts/artifacts"
    ),
    "baseline_run_ids": {
        "baseline": "baseline_s<seed>",
        "modern": "modern_s<seed>",
    },
    "artifact_sha256": {k: dict(v) for k, v in
                        EXPECTED_MODERN_ARTIFACT_SHA256.items()},
}

EXPECTED_CAPACITY_MATCH = {
    "baseline_params": BASELINE_PARAMS,
    "tolerance_pct": CAPACITY_TOLERANCE_PCT,
}
EXPECTED_DENSE_REFERENCE = {
    "family": "dense",
    "source": dict(DENSE_SOURCE),
    "extra_files": [],
    "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
    "expected_params": BASELINE_PARAMS,
    "param_delta_vs_baseline_pct": 0.0,
    "param_matched": True,
    "cli_args": [],
    "expected_config_subset": dict(DENSE_EXPECTED_CONFIG_SUBSET),
    "required_for_gate": False,
}
EXPECTED_RECIPE = {
    "seq": 512,
    "batch": 32,
    "grad_accum": 8,
    "tokens_per_step": 131072,
    "steps": 3052,
    "tokens": 400031744,
    "lr": 6e-4,
    "warmup": 16,
    "log_every": 20,
    "val_every": 100,
    "val_chunks": 64,
    "save_every": 500,
    "causal_sdpa": True,
    "gradient_checkpointing": False,
}
EXPECTED_OPTIMIZER = {
    "name": "muon",
    "muon_lr": 0.02,
    "muon_momentum": 0.95,
    "muon_ns_steps": 5,
    "muon_nesterov": True,
    "muon_wd": 0.1,
    "muon_scale": "standard",
    "adamw_lr": 6e-4,
    "adamw_betas": [0.9, 0.95],
    "adamw_weight_decay": 0.1,
    "optimizer_routing": (
        "Muon on all 2D hidden matrices (including modern SwiGLU gate_proj/"
        "up_proj/down_proj and 2D attn_gate.weight), AdamW on embeddings, "
        "RMSNorm/QK-norm scales, 1D norms/gates/biases and the tied head"
    ),
}
EXPECTED_CORPUS_SOURCE = (
    "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
    "resolve/main/tokens.bin"
)
EXPECTED_CORPUS = {
    "source": EXPECTED_CORPUS_SOURCE,
    "dataset": "byjameson/atom-zero-corpus-v6",
    "full_file_bytes": 12000007500,
    "full_file_sha256": (
        "76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e"
    ),
    "shard_bytes": 1000000000,
    "shard_tokens": 500000000,
    "shard_sha256": (
        "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e"
    ),
    "dtype": "uint16-le",
    "vocab": 8192,
    "local_shard_path": "data/corpus_v6_shard_1gb.bin",
}
EXPECTED_EVAL = {
    "script": "research/eval_pretrain.py",
    "windows": 64,
    "seq": 512,
    "tokenizer": "data/chat_en_bpe8k.json",
    "metric": "loss",
    "device": "cuda",
}
EXPECTED_RUNNER = {
    "max_run_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}
EXPECTED_MODERN_REFERENCE = {
    "name": EXPECTED_MODERN_NAME,
    "results_doc": "docs/ARCHITECTURE_MODERN_CONFIRMATION.md",
    "config_sha256": EXPECTED_MODERN_CONFIG_SHA256,
    "canonical_config_sha256": EXPECTED_MODERN_CANONICAL_CONFIG_SHA256,
    "prereg_commit": EXPECTED_MODERN_PREREG_COMMIT,
    "results_commit": EXPECTED_MODERN_RESULTS_COMMIT,
    "seeds": [20261227, 20261228, 20261229],
    "baseline_params": BASELINE_PARAMS,
    "modern_params": MODERN_EXPECTED_PARAMS,
    "mean_baseline_eval_loss": 3.3609843365848064,
    "mean_modern_eval_loss": 3.1024917028844357,
    "mean_delta_nats": -0.2584926337003708,
    "per_seed": {k: dict(v) for k, v in
                 MODERN_REFERENCE_PER_SEED.items()},
}

MODE_SPECS = {
    "reuse_modern_frozen": {
        "name": "modern_muon_confirmation_63m_20261227",
        "phase": "modern_muon",
        "config_role": "primary_reuse",
        "counterpart_config": (
            "research/modernmuon_confirmation_paired_config.json"
        ),
        "workspace": "/workspace/modernmuonconf",
        "expected_run_order": tuple(
            (CANDIDATE_ARM, seed) for seed in EXPECTED_SEEDS
        ),
        "expected_decision_all_runs": EXPECTED_GATE_RUNS,
        "expected_paired_runs": EXPECTED_GATE_RUNS,
        "expected_budget": {
            "pod_gpu": "1x RTX 4090",
            "pod_count": 1,
            "sequential_runs": 3,
            "price_per_hour_usd": 0.30,
            "estimated_wall_hours": 4.0,
            "estimated_cost_usd": 1.20,
            "ttl_hours": 8.0,
            "spend_cap_usd": 2.40,
        },
    },
    "paired": {
        "name": "modern_muon_confirmation_63m_20261227_paired_fallback",
        "phase": "modern_muon",
        "config_role": "paired_fallback",
        "counterpart_config": "research/modernmuon_confirmation_config.json",
        "workspace": "/workspace/modernmuonconf_paired",
        "expected_run_order": tuple(
            item for seed in EXPECTED_SEEDS
            for item in ((BASELINE_ARM, seed), (CANDIDATE_ARM, seed))
        ),
        "expected_decision_all_runs": EXPECTED_GATE_RUNS,
        "expected_paired_runs": EXPECTED_GATE_RUNS,
        "expected_budget": {
            "pod_gpu": "1x RTX 4090",
            "pod_count": 1,
            "sequential_runs": 6,
            "price_per_hour_usd": 0.30,
            "estimated_wall_hours": 7.0,
            "estimated_cost_usd": 2.10,
            "ttl_hours": 12.0,
            "spend_cap_usd": 3.60,
        },
    },
}

COMMON_TRAIN_FLAGS = (
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint",
)
TRAIN_FLAG_ONLY = ("--causal-sdpa", "--no-checkpoint")
EVAL_FLAGS_WITH_VALUE = (
    "--checkpoint", "--corpus", "--tokenizer", "--seq", "--windows",
    "--device", "--out",
)
FORBIDDEN_RECIPE_FLAGS = (
    "--max-tokens", "--total-steps", "--init", "--hf-ckpt-repo",
    "--ddp", "--grad-bucket",
)


def finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def is_strict_int(value, expected: int | None = None) -> bool:
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    return True if expected is None else value == expected


def run_id_for(arm_name: str, seed: int) -> str:
    return f"{arm_name}_s{seed}"


def expected_tokens(cfg: dict) -> int:
    recipe = cfg["recipe"]
    return (int(recipe["steps"]) * int(recipe["batch"])
            * int(recipe["grad_accum"]) * int(recipe["seq"]))


def arm_spec_for(cfg: dict, arm_name: str) -> dict:
    """Return the frozen arm spec for comparison arms and dense reference."""
    if arm_name == DENSE_ARM:
        return cfg.get("dense_reference", DENSE_SPEC)
    return cfg["arms"][arm_name]


def gate_run_order(cfg: dict) -> tuple[tuple[str, int], ...]:
    """The 6 gate runs (modern AdamW baseline + modern_muon per seed)."""
    out: list[tuple[str, int]] = []
    for seed in [int(s) for s in cfg["seeds"]]:
        out.append((BASELINE_ARM, seed))
        out.append((CANDIDATE_ARM, seed))
    return tuple(out)


def dense_run_order(cfg: dict) -> tuple[tuple[str, int], ...]:
    return tuple((DENSE_ARM, int(seed)) for seed in cfg["seeds"])


def expected_run_id(arm_name: str, seed: int) -> str:
    return run_id_for(arm_name, seed)


def find_metric(obj, names=("loss", "val_loss", "nll")):
    """Extract the first numeric metric named in ``names`` from nested JSON."""
    if isinstance(obj, dict):
        for name in names:
            value = obj.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value), name
        for key in ("metrics", "eval", "report", "results"):
            sub = obj.get(key)
            if isinstance(sub, dict):
                found, key_used = find_metric(sub, names)
                if found is not None:
                    return found, key_used
    elif isinstance(obj, list):
        for sub in obj:
            found, key_used = find_metric(sub, names)
            if found is not None:
                return found, key_used
    return None, None


def extract_loss(obj):
    found, _ = find_metric(obj)
    return found


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_config_file(path: str | Path) -> tuple[dict | None, str | None]:
    p = Path(path)
    if not p.is_file():
        return None, f"config not found: {p}"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return None, f"cannot read config {p}: {exc!r}"
    if not isinstance(cfg, dict):
        return None, f"config {p} is not a JSON object"
    return cfg, None


def config_subset_mismatches(actual, expected, path: str = "config") -> list[str]:
    """Recursively check every key/value in ``expected`` is equal in actual."""
    problems: list[str] = []
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{path} expected object, got {type(actual).__name__}"]
        for key, want in expected.items():
            if key not in actual:
                problems.append(f"{path}.{key} missing (expected {want!r})")
                continue
            problems.extend(
                config_subset_mismatches(actual[key], want, f"{path}.{key}"))
        return problems
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return [f"{path} expected list {expected!r}, got {actual!r}"]
        for idx, (got, want) in enumerate(zip(actual, expected)):
            problems.extend(
                config_subset_mismatches(got, want, f"{path}[{idx}]"))
        return problems
    if isinstance(expected, bool):
        if not isinstance(actual, bool) or actual != expected:
            problems.append(f"{path} expected {expected!r}, got {actual!r}")
        return problems
    if isinstance(expected, (int, float)):
        if (isinstance(actual, bool) or not isinstance(actual, (int, float))
                or not math.isfinite(float(actual))
                or abs(float(actual) - float(expected)) > 1e-9):
            problems.append(f"{path} expected {expected!r}, got {actual!r}")
        return problems
    if actual != expected:
        problems.append(f"{path} expected {expected!r}, got {actual!r}")
    return problems


def _check_exact_mapping(obj, expected: dict, label: str, problems: list[str],
                         allow_extra: bool = True) -> None:
    if not isinstance(obj, dict):
        problems.append(f"{label} must be an object")
        return
    for key, want in expected.items():
        if key not in obj:
            problems.append(f"{label}.{key} missing")
            continue
        got = obj[key]
        if isinstance(want, bool):
            if got is not want:
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
        elif isinstance(want, float):
            if not finite_number(got) or abs(float(got) - want) > 1e-12:
                problems.append(f"{label}.{key}={got!r} expected {want!r}")
        elif got != want:
            problems.append(f"{label}.{key}={got!r} expected {want!r}")
    if not allow_extra:
        extra = sorted(set(obj) - set(expected))
        if extra:
            problems.append(f"{label} has unexpected keys {extra}")


def _check_source(source, arm_name: str, expected: dict,
                  problems: list[str]) -> None:
    if not isinstance(source, dict):
        problems.append(f"arms.{arm_name}.source must be an object")
        return
    for key in ("branch", "worktree_name", "worktree", "commit", "doc"):
        want = expected[key]
        if source.get(key) != want:
            problems.append(
                f"arms.{arm_name}.source.{key}={source.get(key)!r} "
                f"expected {want!r}")
    wt = source.get("worktree")
    wt_name = source.get("worktree_name")
    if isinstance(wt, str) and wt.strip() and isinstance(wt_name, str) \
            and wt_name:
        if Path(wt).name != wt_name:
            problems.append(
                f"arms.{arm_name}.source.worktree basename "
                f"{Path(wt).name!r} != worktree_name {wt_name!r}")


def capacity_match_problems(cfg: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    cm = cfg.get("capacity_match")
    if not isinstance(cm, dict):
        return ["capacity_match must be an object"]
    _check_exact_mapping(cm, EXPECTED_CAPACITY_MATCH, "capacity_match",
                         problems)
    criterion = cm.get("criterion")
    if not isinstance(criterion, str) or not criterion.strip():
        problems.append("capacity_match.criterion must be a non-empty string")
    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        return problems + ["arms must be an object"]
    baseline_params = cm.get("baseline_params")
    if is_strict_int(baseline_params) and baseline_params != BASELINE_PARAMS:
        problems.append(
            f"capacity_match.baseline_params={baseline_params} expected "
            f"{BASELINE_PARAMS}")
    tol = cm.get("tolerance_pct")
    for arm_name, arm in arms.items():
        if not isinstance(arm, dict):
            continue
        params = arm.get("expected_params")
        if not is_strict_int(params) or params <= 0:
            problems.append(
                f"arms.{arm_name}.expected_params must be positive int")
            continue
        if is_strict_int(baseline_params) and baseline_params > 0:
            delta_pct = (params - baseline_params) / baseline_params * 100.0
            if finite_number(tol) and abs(delta_pct) > float(tol) + 1e-12:
                problems.append(
                    f"arms.{arm_name} params={params} is {delta_pct:.6f}% "
                    f"from baseline, exceeds tolerance {tol}%")
            got_pct = arm.get("param_delta_vs_baseline_pct")
            if finite_number(got_pct) and abs(float(got_pct) - delta_pct) > 1e-2:
                problems.append(
                    f"arms.{arm_name}.param_delta_vs_baseline_pct="
                    f"{got_pct!r} inconsistent with computed "
                    f"{delta_pct:.6f}%")
    return problems


def validate_config(cfg) -> list[str]:
    """Validate a frozen confirmation config; return a list of problems."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]

    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append(
            f"schema_version={cfg.get('schema_version')!r} expected "
            f"{EXPECTED_SCHEMA_VERSION}")
    if cfg.get("round") != EXPECTED_ROUND:
        problems.append(
            f"round={cfg.get('round')!r} expected {EXPECTED_ROUND!r}")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append(
            f"base_commit={cfg.get('base_commit')!r} expected "
            f"{EXPECTED_BASE_COMMIT!r}")
    mode = cfg.get("baseline_mode")
    if mode not in MODE_SPECS:
        problems.append(
            f"baseline_mode={mode!r} expected one of {sorted(MODE_SPECS)}")
        return problems
    spec = MODE_SPECS[mode]
    for key in ("name", "phase", "config_role", "counterpart_config"):
        if cfg.get(key) != spec[key]:
            problems.append(
                f"{key}={cfg.get(key)!r} expected {spec[key]!r}")
    for key in ("purpose", "created_utc", "harness_note"):
        value = cfg.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{key} must be a non-empty string")

    seeds = cfg.get("seeds")
    if not isinstance(seeds, list) or any(
            not isinstance(s, int) or isinstance(s, bool) for s in (seeds or [])):
        problems.append(f"seeds must be a list of ints, got {seeds!r}")
    elif tuple(seeds) != EXPECTED_SEEDS:
        problems.append(f"seeds={seeds!r} expected {list(EXPECTED_SEEDS)!r}")

    run_order = cfg.get("run_order")
    if not isinstance(run_order, list):
        problems.append("run_order must be a list")
    else:
        parsed: list[tuple] = []
        for idx, item in enumerate(run_order):
            if not isinstance(item, dict) or set(item) != {"arm", "seed"}:
                problems.append(
                    f"run_order[{idx}] must be an object with arm/seed")
                continue
            parsed.append((item.get("arm"), item.get("seed")))
        if tuple(parsed) != spec["expected_run_order"]:
            problems.append(
                f"run_order={parsed!r} expected "
                f"{[list(x) for x in spec['expected_run_order']]!r}")

    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        problems.append("arms must be an object")
        arms = {}
    elif tuple(arms.keys()) != EXPECTED_ARMS:
        problems.append(
            f"arms keys={list(arms.keys())!r} expected {list(EXPECTED_ARMS)!r}")

    for arm_name in EXPECTED_ARMS:
        arm = arms.get(arm_name)
        want = ARM_SPECS[arm_name]
        if not isinstance(arm, dict):
            problems.append(f"arms.{arm_name} missing or not an object")
            continue
        if arm.get("family") != want["family"]:
            problems.append(
                f"arms.{arm_name}.family={arm.get('family')!r} expected "
                f"{want['family']!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        _check_source(arm.get("source"), arm_name, want["source"], problems)
        for key in ("extra_files", "model", "expected_params",
                    "param_delta_vs_baseline_pct", "param_matched",
                    "cli_args", "expected_config_subset",
                    "documented_defaults"):
            if arm.get(key) != want[key]:
                problems.append(
                    f"arms.{arm_name}.{key}={arm.get(key)!r} expected "
                    f"{want[key]!r}")
        caveats = arm.get("caveats")
        if not isinstance(caveats, list) or not caveats or not all(
                isinstance(x, str) and x.strip() for x in caveats):
            problems.append(
                f"arms.{arm_name}.caveats must be a non-empty list of strings")
        if arm_name == CANDIDATE_ARM:
            if arm.get("optimizer") != EXPECTED_OPTIMIZER:
                problems.append(
                    f"arms.{arm_name}.optimizer={arm.get('optimizer')!r} "
                    f"expected {EXPECTED_OPTIMIZER!r}")
            if arm.get("optimizer_config") != EXPECTED_MUON_OPTIMIZER_CONFIG:
                problems.append(
                    f"arms.{arm_name}.optimizer_config mismatch")
        elif arm.get("optimizer_name") != "adamw":
            problems.append(
                f"arms.{arm_name}.optimizer_name must be 'adamw'")

    problems.extend(capacity_match_problems(cfg))

    cm = cfg.get("capacity_match")
    if isinstance(cm, dict):
        criterion = cm.get("criterion")
        if not isinstance(criterion, str) or not criterion.strip():
            problems.append("capacity_match.criterion must be non-empty")
    else:
        problems.append("capacity_match must be an object")

    expected_dense = dict(EXPECTED_DENSE_REFERENCE)
    _check_exact_mapping(cfg.get("dense_reference"), expected_dense,
                         "dense_reference", problems)

    for label, expected, allow_extra in (
        ("optimizer", EXPECTED_OPTIMIZER, True),
        ("corpus", EXPECTED_CORPUS, True),
        ("recipe", EXPECTED_RECIPE, True),
        ("eval", EXPECTED_EVAL, True),
        ("modern_baseline_pin", EXPECTED_MODERN_PIN, True),
        ("modern_reference", EXPECTED_MODERN_REFERENCE, True),
    ):
        _check_exact_mapping(cfg.get(label), expected, label, problems,
                             allow_extra=allow_extra)
        obj = cfg.get(label)
        if isinstance(obj, dict) and "note" in obj:
            if not isinstance(obj["note"], str) or not obj["note"].strip():
                problems.append(f"{label}.note must be non-empty string")
    for label in ("corpus", "recipe", "eval", "modern_baseline_pin"):
        obj = cfg.get(label)
        if isinstance(obj, dict):
            if not isinstance(obj.get("note"), str) or not obj["note"].strip():
                problems.append(f"{label}.note must be non-empty string")

    # Decision gate is frozen: 3 candidate + 3 paired modern AdamW runs.
    decision = cfg.get("decision")
    if not isinstance(decision, dict):
        problems.append("decision must be an object")
    else:
        expected_decision = {
            "all_runs_required": EXPECTED_GATE_RUNS,
            "candidate_arm": CANDIDATE_ARM,
            "baseline_arm": BASELINE_ARM,
            "dense_reference_arm": DENSE_ARM,
            "require_all_per_seed_deltas_negative": True,
            "mean_delta_threshold_nats": EXPECTED_THRESHOLD_NATS,
            "dense_reference_required_for_gate": False,
        }
        _check_exact_mapping(decision, expected_decision, "decision",
                             problems, allow_extra=True)
        for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                    "fairness", "fallback_rule"):
            val = decision.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"decision.{key} must be a non-empty string")
        no_claim = str(decision.get("no_claim") or "").lower()
        if ("confirmation" not in no_claim
                or "not a release" not in no_claim
                or "asi" not in no_claim
                or "terminal-bench" not in no_claim):
            problems.append(
                "decision.no_claim must state confirmation-only and "
                "not-a-release/ASI/Terminal-Bench wording")
        for key in ("report_metrics", "caveats"):
            val = decision.get(key)
            if not isinstance(val, list) or not val or not all(
                    isinstance(x, str) and x.strip() for x in val):
                problems.append(
                    f"decision.{key} must be a non-empty list of strings")

    resume = cfg.get("resume")
    if not isinstance(resume, dict) or not resume:
        problems.append("resume must be a non-empty object")
    else:
        for key in ("skip_run_if", "partial_training", "failed_run_policy",
                    "note"):
            val = resume.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"resume.{key} must be a non-empty string")

    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner must be an object")
    else:
        if runner.get("workspace") != spec["workspace"]:
            problems.append(
                f"runner.workspace={runner.get('workspace')!r} expected "
                f"{spec['workspace']!r}")
        for key, want in EXPECTED_RUNNER.items():
            val = runner.get(key)
            if isinstance(want, bool):
                if val is not want:
                    problems.append(f"runner.{key}={val!r} expected {want!r}")
            elif not is_strict_int(val, want):
                problems.append(f"runner.{key}={val!r} expected {want!r}")
        if not isinstance(runner.get("note"), str) or not runner["note"].strip():
            problems.append("runner.note must be a non-empty string")

    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
    else:
        _check_exact_mapping(budget, spec["expected_budget"], "budget",
                             problems)
        if not isinstance(budget.get("note"), str) or not budget["note"].strip():
            problems.append("budget.note must be a non-empty string")
        est = budget.get("estimated_cost_usd")
        cap = budget.get("spend_cap_usd")
        if finite_number(est) and finite_number(cap) and float(est) > float(cap):
            problems.append("budget.estimated_cost_usd exceeds spend_cap_usd")

    return problems


def _load_json_file(path: Path, label: str, problems: list[str]):
    if not path.is_file():
        problems.append(f"missing {label}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"corrupt {label}: {exc!r}")
        return None


def _arg_value(cmd: list, flag: str):
    for idx, token in enumerate(cmd[:-1]):
        if token == flag:
            return cmd[idx + 1]
    return None


def _flag_counts(cmd: list) -> dict[str, int]:
    counts: dict[str, int] = {}
    for tok in cmd:
        if isinstance(tok, str) and tok.startswith("--"):
            counts[tok] = counts.get(tok, 0) + 1
    return counts


def _contains_sequence(cmd: list, seq: list) -> bool:
    if not seq:
        return True
    n = len(seq)
    for i in range(0, max(0, len(cmd) - n) + 1):
        if cmd[i:i + n] == seq:
            return True
    return False


def _validate_train_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                        problems: list[str]) -> None:
    arm = arm_spec_for(cfg, arm_name)
    recipe = cfg["recipe"]
    model = arm["model"]
    prefix = f"{run_id_for(arm_name, seed)}: cmd"
    if not isinstance(cmd, list) or not cmd \
            or not all(isinstance(x, str) for x in cmd):
        problems.append(f"{prefix} must be non-empty list[str]")
        return
    if not any(x.endswith("research/train_dense_lm.py")
               or x.endswith("train_dense_lm.py") for x in cmd):
        problems.append(f"{prefix} does not invoke research/train_dense_lm.py")
    expected_values = {
        "--dim": str(model["dim"]),
        "--layers": str(model["layers"]),
        "--heads": str(model["heads"]),
        "--ff": str(model["ff"]),
        "--seq": str(recipe["seq"]),
        "--batch": str(recipe["batch"]),
        "--grad-accum": str(recipe["grad_accum"]),
        "--steps": str(recipe["steps"]),
        "--warmup": str(recipe["warmup"]),
        "--seed": str(seed),
        "--log-every": str(recipe["log_every"]),
        "--save-every": str(recipe["save_every"]),
        "--val-every": str(recipe["val_every"]),
    }
    for flag, want in expected_values.items():
        got = _arg_value(cmd, flag)
        if got != want:
            problems.append(f"{prefix} {flag}={got!r} expected {want!r}")
    lr = _arg_value(cmd, "--lr")
    try:
        lr_val = float(lr)
    except (TypeError, ValueError):
        lr_val = None
    if lr_val is None or abs(lr_val - float(recipe["lr"])) > 1e-12:
        problems.append(f"{prefix} --lr={lr!r} expected {recipe['lr']}")
    for flag in ("--corpus", "--out"):
        if not _arg_value(cmd, flag):
            problems.append(f"{prefix} missing {flag} value")
    if recipe.get("causal_sdpa") and "--causal-sdpa" not in cmd:
        problems.append(f"{prefix} missing --causal-sdpa")
    if not recipe.get("causal_sdpa") and "--causal-sdpa" in cmd:
        problems.append(f"{prefix} unexpected --causal-sdpa")
    if recipe.get("gradient_checkpointing") is False \
            and "--no-checkpoint" not in cmd:
        problems.append(f"{prefix} missing --no-checkpoint")
    if recipe.get("gradient_checkpointing") is True \
            and "--no-checkpoint" in cmd:
        problems.append(f"{prefix} unexpected --no-checkpoint")
    expected_cli = [str(x) for x in arm.get("cli_args", [])]
    if not _contains_sequence(cmd, expected_cli):
        problems.append(
            f"{prefix} missing configured cli_args {arm.get('cli_args')}")
    expected_flags = set(COMMON_TRAIN_FLAGS)
    expected_cli_flags = {tok.split("=", 1)[0] for tok in expected_cli
                          if tok.startswith("--")}
    expected_flags |= expected_cli_flags
    counts = _flag_counts(cmd)
    for flag, count in counts.items():
        if flag not in expected_flags:
            problems.append(f"{prefix} unexpected flag {flag}")
        elif flag in TRAIN_FLAG_ONLY:
            if count != 1:
                problems.append(
                    f"{prefix} flag {flag} occurs {count} times expected 1")
        elif flag in expected_cli_flags:
            want_count = sum(1 for tok in expected_cli if tok == flag
                             or tok.startswith(flag + "="))
            if count != want_count:
                problems.append(
                    f"{prefix} arm flag {flag} occurs {count} times expected "
                    f"{want_count}")
        elif count != 1:
            problems.append(
                f"{prefix} flag {flag} occurs {count} times expected 1")
    for flag in expected_cli_flags:
        if flag not in counts:
            problems.append(f"{prefix} missing configured arm flag {flag}")
    for flag in FORBIDDEN_RECIPE_FLAGS:
        if flag in cmd:
            problems.append(f"{prefix} has forbidden recipe flag {flag}")
    # Baseline arms must carry no candidate-only flags (no Muon flags in the
    # modern AdamW baseline; no modern or Muon flags in dense reference).
    forbidden_on_baseline: set[str] = set()
    if arm_name == BASELINE_ARM:
        forbidden_on_baseline |= set(MUON_ONLY_FLAGS)
    if arm_name == DENSE_ARM:
        forbidden_on_baseline |= set(MODERN_ONLY_FLAGS)
        forbidden_on_baseline |= set(MUON_ONLY_FLAGS)
    for flag in sorted(forbidden_on_baseline & set(counts)):
        problems.append(
            f"{prefix} baseline has unexpected candidate flag {flag}")


def _validate_eval_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                       problems: list[str]) -> None:
    ev = cfg["eval"]
    run_id = run_id_for(arm_name, seed)
    prefix = f"{run_id}: eval_cmd"
    if not isinstance(cmd, list) or not cmd \
            or not all(isinstance(x, str) for x in cmd):
        problems.append(f"{prefix} must be non-empty list[str]")
        return
    if not any(x.endswith("research/eval_pretrain.py")
               or x.endswith("eval_pretrain.py") for x in cmd):
        problems.append(f"{prefix} does not invoke research/eval_pretrain.py")
    for flag, want in (("--seq", str(ev["seq"])),
                       ("--windows", str(ev["windows"])),
                       ("--device", str(ev["device"]))):
        got = _arg_value(cmd, flag)
        if got != want:
            problems.append(f"{prefix} {flag}={got!r} expected {want!r}")
    for flag in ("--checkpoint", "--corpus", "--tokenizer", "--out"):
        if not _arg_value(cmd, flag):
            problems.append(f"{prefix} missing {flag} value")
    ckpt = _arg_value(cmd, "--checkpoint") or ""
    if ckpt:
        if Path(ckpt).name != "ckpt":
            problems.append(f"{prefix} --checkpoint should point at ckpt dir")
        if run_id not in Path(ckpt).parts:
            problems.append(
                f"{prefix} --checkpoint path does not belong to {run_id}")
    out_path = _arg_value(cmd, "--out") or ""
    if out_path:
        if Path(out_path).name not in ("eval.json", "eval.json.tmp"):
            problems.append(f"{prefix} --out unexpected basename")
        if run_id not in Path(out_path).parts:
            problems.append(f"{prefix} --out path does not belong to {run_id}")
    tok = _arg_value(cmd, "--tokenizer") or ""
    if tok and Path(tok).name != Path(ev["tokenizer"]).name:
        problems.append(f"{prefix} --tokenizer basename mismatch")
    counts = _flag_counts(cmd)
    for flag, count in counts.items():
        if flag not in EVAL_FLAGS_WITH_VALUE:
            problems.append(f"{prefix} unexpected flag {flag}")
        elif count != 1:
            problems.append(
                f"{prefix} flag {flag} occurs {count} times expected 1")


def _validate_eval_config(entry_config, arm_name: str, cfg: dict,
                          problems: list[str]) -> None:
    arm = arm_spec_for(cfg, arm_name)
    model = arm["model"]
    prefix = f"{arm_name}: eval.config"
    if not isinstance(entry_config, dict):
        problems.append(f"{prefix} missing or not an object")
        return
    for key, want in (("vocab", 8192), ("dim", model["dim"]),
                      ("layers", model["layers"]), ("heads", model["heads"]),
                      ("ff", model["ff"]), ("max_seq", cfg["eval"]["seq"])):
        if entry_config.get(key) != want:
            problems.append(
                f"{prefix}.{key}={entry_config.get(key)!r} expected {want!r}")
    subset = arm["expected_config_subset"]
    problems.extend(
        f"{prefix} {p}"
        for p in config_subset_mismatches(entry_config, subset, "expected"))
    features = ("rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
                "gated_attn")
    if arm_name in (BASELINE_ARM, CANDIDATE_ARM):
        if entry_config.get("modern_block") is not True:
            problems.append(f"{prefix}.modern_block must be true")
        for key in features:
            if entry_config.get(key) is not True:
                problems.append(f"{prefix}.{key} must be true")
        cap = entry_config.get("logit_softcap", 0.0)
        if not finite_number(cap) or abs(float(cap)) > 1e-12:
            problems.append(f"{prefix}.logit_softcap={cap!r} expected 0.0")
        if entry_config.get("causal_sdpa") is not True:
            problems.append(f"{prefix}.causal_sdpa must be true")
    else:
        if entry_config.get("modern_block", False) is not False:
            problems.append(f"{prefix}.modern_block must be false/absent")
        for key in features:
            if entry_config.get(key, False) is not False:
                problems.append(f"{prefix}.{key} must be false/absent")
        cap = entry_config.get("logit_softcap", 0.0)
        if not finite_number(cap) or abs(float(cap)) > 1e-12:
            problems.append(f"{prefix}.logit_softcap={cap!r} expected 0.0")
        ratio = entry_config.get("linear_attn_ratio", 0.0)
        if finite_number(ratio) and abs(float(ratio)) > 1e-12:
            problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
        ttt = entry_config.get("ttt")
        if isinstance(ttt, dict) and ttt.get("enabled") is True:
            problems.append(f"{prefix}.ttt must be disabled/absent")


def validate_eval_report(cfg: dict, arm_name: str, seed: int,
                         eval_obj) -> tuple[dict | None, float | None,
                                            list[str]]:
    """Validate an eval.json object; used by runner before promotion."""
    problems: list[str] = []
    run_id = run_id_for(arm_name, seed)
    if arm_name != DENSE_ARM and arm_name not in cfg.get("arms", {}):
        return None, None, [f"{run_id}: unknown arm {arm_name!r}"]
    arm = arm_spec_for(cfg, arm_name)
    expected_params = int(arm.get("expected_params"))
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]
    if not isinstance(eval_obj, (dict, list)):
        return None, None, [f"{run_id}: eval.json must be object or list"]
    if isinstance(eval_obj, list):
        if len(eval_obj) != 1:
            problems.append(
                f"{run_id}: eval.json list must contain exactly 1 entry, "
                f"got {len(eval_obj)}")
            return None, None, problems
        entry = eval_obj[0]
    else:
        entry = eval_obj
    if not isinstance(entry, dict):
        problems.append(f"{run_id}: eval entry must be a JSON object")
        return None, None, problems
    loss, _ = find_metric(entry)
    if loss is None:
        problems.append(f"{run_id}: eval.json has no scalar loss")
        loss = None
    elif not math.isfinite(loss):
        problems.append(f"{run_id}: non-finite eval loss {loss!r}")
        loss = None
    elif loss <= 0:
        problems.append(f"{run_id}: eval loss must be > 0, got {loss!r}")
        loss = None
    for key in ("windows", "seq", "params", "step", "seen"):
        if key not in entry:
            problems.append(f"{run_id}: eval.json missing {key}")
    if entry.get("windows") != int(ev["windows"]):
        problems.append(
            f"{run_id}: eval windows={entry.get('windows')!r} "
            f"expected {ev['windows']}")
    if entry.get("seq") != int(ev["seq"]):
        problems.append(
            f"{run_id}: eval seq={entry.get('seq')!r} expected {ev['seq']}")
    if not is_strict_int(entry.get("step"), steps):
        problems.append(
            f"{run_id}: eval step={entry.get('step')!r} expected {steps}")
    if not is_strict_int(entry.get("seen"), tokens):
        problems.append(
            f"{run_id}: eval seen={entry.get('seen')!r} expected {tokens}")
    if not is_strict_int(entry.get("params"), expected_params):
        problems.append(
            f"{run_id}: eval params={entry.get('params')!r} "
            f"expected {expected_params}")
    for key, check in (("ppl", lambda v: finite_number(v) and float(v) > 0),
                       ("bpb", lambda v: finite_number(v) and float(v) >= 0)):
        if key in entry and not check(entry.get(key)):
            problems.append(f"{run_id}: invalid eval {key} {entry.get(key)!r}")
    _validate_eval_config(entry.get("config"), arm_name, cfg, problems)
    return entry, loss, problems


def validate_run_artifacts(cfg: dict, arm_name: str, seed: int,
                           run_dir: str | Path, *, source: str = "modernmuon",
                           config_sha256: str | None = None,
                           check_pins: bool = True) -> dict:
    """Fail-closed validation of one run's ``run.json`` + ``eval.json``.

    ``source`` is ``"modernmuon"`` for runs produced by
    ``modernmuon_confirmation_runner.py`` or ``"modern"`` for frozen reused
    ``research/modern-block-confirmation`` modern/dense artifacts. For
    ``source == "modern"`` the file SHA-256 pins in
    ``cfg["modern_baseline_pin"]["artifact_sha256"]`` are verified when
    ``check_pins`` is true (the aggregate always verifies them).
    """
    run_dir = Path(run_dir)
    run_id = run_id_for(arm_name, seed)
    problems: list[str] = []
    if arm_name != DENSE_ARM and arm_name not in cfg.get("arms", {}):
        return {
            "run_id": run_id, "arm": arm_name, "seed": int(seed),
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown arm {arm_name!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "corpus_sha256": None, "eval_metric_key": None,
            "optimizer_name": None, "optimizer_config": None,
            "eval_entry": None, "run": None, "source": source,
            "run_json_sha256": None, "eval_json_sha256": None,
        }
    arm = arm_spec_for(cfg, arm_name)
    expected_params = int(arm.get("expected_params"))
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]

    if source not in ("modernmuon", "modern"):
        problems.append(f"{run_id}: unknown artifact source {source!r}")

    run_path = run_dir / "run.json"
    eval_path = run_dir / "eval.json"
    actual_run_sha = sha256_file(run_path) if run_path.is_file() else None
    actual_eval_sha = sha256_file(eval_path) if eval_path.is_file() else None
    expected_run_sha = None
    expected_eval_sha = None
    if source == "modern":
        pins = (cfg.get("modern_baseline_pin", {}) or {}).get(
            "artifact_sha256", {})
        pin = pins.get(run_id)
        if not isinstance(pin, dict):
            problems.append(
                f"{run_id}: no pinned SHA-256 entry for frozen modern "
                f"artifact")
        else:
            expected_run_sha = pin.get("run_json_sha256")
            expected_eval_sha = pin.get("eval_json_sha256")
            if check_pins:
                if actual_run_sha is not None and (
                        actual_run_sha != expected_run_sha):
                    problems.append(
                        f"{run_id}: frozen run.json SHA-256 {actual_run_sha} "
                        f"!= pinned {expected_run_sha}")
                if actual_eval_sha is not None and (
                        actual_eval_sha != expected_eval_sha):
                    problems.append(
                        f"{run_id}: frozen eval.json SHA-256 {actual_eval_sha}"
                        f" != pinned {expected_eval_sha}")

    run = _load_json_file(run_path, f"{run_id}/run.json", problems)
    eval_obj = _load_json_file(eval_path, f"{run_id}/eval.json", problems)

    if run is not None and not isinstance(run, dict):
        problems.append(f"{run_id}: run.json must be a JSON object")
        run = None
    if eval_obj is not None and not isinstance(eval_obj, (dict, list)):
        problems.append(f"{run_id}: eval.json must be object or list")
        eval_obj = None
    if isinstance(eval_obj, list):
        if len(eval_obj) != 1:
            problems.append(
                f"{run_id}: eval.json list must contain exactly 1 entry, "
                f"got {len(eval_obj)}")
        eval_entry = eval_obj[0] if len(eval_obj) == 1 else None
    elif isinstance(eval_obj, dict):
        eval_entry = eval_obj
    else:
        eval_entry = None
    if eval_entry is not None and not isinstance(eval_entry, dict):
        problems.append(f"{run_id}: eval entry must be a JSON object")
        eval_entry = None

    loss = None
    eval_key = None
    ppl = None
    bpb = None
    params = None
    wall = None
    tok_s = None
    corpus_sha = None
    run_loss = None
    run_params = None

    if isinstance(eval_entry, dict):
        loss, eval_key = find_metric(eval_entry)
        if loss is None:
            problems.append(f"{run_id}: eval.json has no scalar loss")
        elif not math.isfinite(loss):
            problems.append(f"{run_id}: non-finite eval loss {loss!r}")
            loss = None
        elif loss <= 0:
            problems.append(f"{run_id}: eval loss must be > 0, got {loss!r}")
            loss = None
        for key in ("windows", "seq", "params", "step", "seen"):
            if key not in eval_entry:
                problems.append(f"{run_id}: eval.json missing {key}")
        if eval_entry.get("windows") != int(ev["windows"]):
            problems.append(
                f"{run_id}: eval windows={eval_entry.get('windows')!r} "
                f"expected {ev['windows']}")
        if eval_entry.get("seq") != int(ev["seq"]):
            problems.append(
                f"{run_id}: eval seq={eval_entry.get('seq')!r} "
                f"expected {ev['seq']}")
        if not is_strict_int(eval_entry.get("step"), steps):
            problems.append(
                f"{run_id}: eval step={eval_entry.get('step')!r} "
                f"expected {steps}")
        if not is_strict_int(eval_entry.get("seen"), tokens):
            problems.append(
                f"{run_id}: eval seen={eval_entry.get('seen')!r} "
                f"expected {tokens}")
        if not is_strict_int(eval_entry.get("params"), expected_params):
            problems.append(
                f"{run_id}: eval params={eval_entry.get('params')!r} "
                f"expected {expected_params}")
        else:
            params = int(eval_entry["params"])
        if "ppl" in eval_entry:
            ppl_val = eval_entry.get("ppl")
            if not finite_number(ppl_val) or float(ppl_val) <= 0:
                problems.append(f"{run_id}: invalid eval ppl {ppl_val!r}")
            else:
                ppl = float(ppl_val)
        if "bpb" in eval_entry:
            bpb_val = eval_entry.get("bpb")
            if not finite_number(bpb_val) or float(bpb_val) < 0:
                problems.append(f"{run_id}: invalid eval bpb {bpb_val!r}")
            else:
                bpb = float(bpb_val)
        _validate_eval_config(eval_entry.get("config"), arm_name, cfg,
                              problems)

    if isinstance(run, dict):
        if source == "modernmuon":
            required = (
                "schema_version", "harness", "round", "phase", "name",
                "run_id", "arm", "seed", "tokens", "steps",
                "train_wall_seconds", "cmd", "eval_cmd", "source", "params",
                "params_expected", "eval_loss", "corpus", "model", "cli_args",
                "expected_config_subset", "architecture_config",
                "config_matches_expected", "param_delta_vs_baseline_pct",
                "config_sha256",
            )
        else:
            required = (
                "schema_version", "name", "run_id", "arm", "seed", "tokens",
                "steps", "train_wall_seconds", "cmd", "eval_cmd", "source",
                "params", "eval_loss", "corpus",
            )
        missing = [k for k in required if k not in run]
        if missing:
            problems.append(f"{run_id}: run.json missing fields {missing}")
        if run.get("schema_version") != 1:
            problems.append(
                f"{run_id}: run schema_version="
                f"{run.get('schema_version')!r} expected 1")
        if source == "modernmuon":
            expected_harness = "modernmuon_confirmation"
            expected_round = cfg.get("round")
            expected_phase = cfg.get("phase")
            expected_name = cfg.get("name")
        else:
            expected_harness = None
            expected_round = None
            expected_phase = None
            expected_name = EXPECTED_MODERN_NAME
        if source == "modernmuon" and run.get("harness") != expected_harness:
            problems.append(
                f"{run_id}: run harness={run.get('harness')!r} expected "
                f"{expected_harness!r}")
        if source == "modernmuon" and run.get("round") != expected_round:
            problems.append(
                f"{run_id}: run round={run.get('round')!r} "
                f"expected {expected_round!r}")
        if source == "modernmuon" and run.get("phase") != expected_phase:
            problems.append(
                f"{run_id}: run phase={run.get('phase')!r} "
                f"expected {expected_phase!r}")
        if run.get("name") != expected_name:
            problems.append(
                f"{run_id}: run name={run.get('name')!r} "
                f"expected {expected_name!r}")
        if source == "modernmuon" and \
                run.get("baseline_mode") != cfg.get("baseline_mode"):
            problems.append(
                f"{run_id}: run baseline_mode={run.get('baseline_mode')!r} "
                f"expected {cfg.get('baseline_mode')!r}")
        if run.get("run_id") != run_id:
            problems.append(
                f"{run_id}: run_id={run.get('run_id')!r} expected {run_id!r}")
        if run.get("arm") != arm_name:
            problems.append(
                f"{run_id}: run arm={run.get('arm')!r} expected {arm_name!r}")
        if not is_strict_int(run.get("seed"), int(seed)):
            problems.append(
                f"{run_id}: run seed={run.get('seed')!r} expected {seed}")
        if not is_strict_int(run.get("tokens"), tokens):
            problems.append(
                f"{run_id}: run tokens={run.get('tokens')!r} "
                f"expected {tokens}")
        if not is_strict_int(run.get("steps"), steps):
            problems.append(
                f"{run_id}: run steps={run.get('steps')!r} expected {steps}")
        wall_val = run.get("train_wall_seconds")
        if not finite_number(wall_val) or float(wall_val) < 0:
            problems.append(
                f"{run_id}: invalid train_wall_seconds {wall_val!r}")
        else:
            wall = float(wall_val)
            if wall > 0 and tokens > 0:
                tok_s = tokens / wall
        _validate_train_cmd(run.get("cmd"), cfg, arm_name, seed, problems)
        _validate_eval_cmd(run.get("eval_cmd"), cfg, arm_name, seed, problems)
        if source == "modernmuon":
            if run.get("model") != arm.get("model"):
                problems.append(
                    f"{run_id}: run model={run.get('model')!r} expected "
                    f"{arm.get('model')!r}")
            if run.get("cli_args") != arm.get("cli_args"):
                problems.append(
                    f"{run_id}: run cli_args={run.get('cli_args')!r} expected "
                    f"{arm.get('cli_args')!r}")
            run_expected_subset = arm.get("expected_config_subset")
            if run.get("expected_config_subset") != run_expected_subset:
                problems.append(
                    f"{run_id}: run expected_config_subset mismatch")
            if run.get("config_matches_expected") is not True:
                problems.append(
                    f"{run_id}: run config_matches_expected is not true")
            arch_cfg = run.get("architecture_config")
            if not isinstance(arch_cfg, dict):
                problems.append(f"{run_id}: run architecture_config missing")
            else:
                problems.extend(
                    f"{run_id}: run.architecture_config {p}"
                    for p in config_subset_mismatches(
                        arch_cfg, run_expected_subset, "expected"))
        source_obj = run.get("source")
        if not isinstance(source_obj, dict):
            problems.append(f"{run_id}: run source must be object")
        else:
            want_source = arm.get("source", {})
            for key in ("branch", "worktree_name", "worktree", "commit",
                        "doc"):
                if source_obj.get(key) != want_source.get(key):
                    problems.append(
                        f"{run_id}: run source.{key}="
                        f"{source_obj.get(key)!r} expected "
                        f"{want_source.get(key)!r}")
        if source == "modernmuon":
            want_sha = config_sha256
            got_sha = run.get("config_sha256")
            if want_sha is not None and got_sha != want_sha:
                problems.append(
                    f"{run_id}: run config_sha256={got_sha!r} expected "
                    f"{want_sha!r}")
            if not isinstance(got_sha, str) or not got_sha:
                problems.append(f"{run_id}: run config_sha256 missing")
        else:
            if "config_sha256" in run and not isinstance(
                    run.get("config_sha256"), str):
                problems.append(
                    f"{run_id}: frozen run config_sha256 must be string/absent")
            if run.get("config_sha256") not in (
                    None, EXPECTED_MODERN_CONFIG_SHA256):
                problems.append(
                    f"{run_id}: frozen run config_sha256="
                    f"{run.get('config_sha256')!r} expected "
                    f"{EXPECTED_MODERN_CONFIG_SHA256!r}")
        if run.get("family") is not None \
                and run.get("family") != arm.get("family"):
            problems.append(
                f"{run_id}: run family={run.get('family')!r} expected "
                f"{arm.get('family')!r}")
        run_params = run.get("params")
        if not is_strict_int(run_params, expected_params):
            problems.append(
                f"{run_id}: run params={run_params!r} expected "
                f"{expected_params}")
        if source == "modernmuon":
            if not is_strict_int(run.get("params_expected"), expected_params):
                problems.append(
                    f"{run_id}: run params_expected="
                    f"{run.get('params_expected')!r} expected "
                    f"{expected_params}")
            got_run_pct = run.get("param_delta_vs_baseline_pct")
            want_run_pct = arm.get("param_delta_vs_baseline_pct")
            if not finite_number(got_run_pct) \
                    or not finite_number(want_run_pct) \
                    or abs(float(got_run_pct) - float(want_run_pct)) > 1e-9:
                problems.append(
                    f"{run_id}: run param_delta_vs_baseline_pct="
                    f"{got_run_pct!r} expected {want_run_pct!r}")
        else:
            if run.get("params_expected") not in (None, expected_params):
                problems.append(
                    f"{run_id}: frozen run params_expected="
                    f"{run.get('params_expected')!r} expected "
                    f"{expected_params}")
        run_loss = run.get("eval_loss")
        if not finite_number(run_loss):
            problems.append(f"{run_id}: run eval_loss invalid {run_loss!r}")
        elif loss is not None and abs(float(run_loss) - loss) > 1e-9:
            problems.append(
                f"{run_id}: run eval_loss={run_loss!r} != "
                f"eval.json loss={loss!r}")
        corpus = run.get("corpus")
        if not isinstance(corpus, dict):
            problems.append(f"{run_id}: run corpus must be object")
        else:
            if corpus.get("bytes") != int(cfg["corpus"]["shard_bytes"]):
                problems.append(
                    f"{run_id}: corpus bytes={corpus.get('bytes')!r} "
                    f"expected {cfg['corpus']['shard_bytes']}")
            if corpus.get("tokens") != int(cfg["corpus"]["shard_tokens"]):
                problems.append(
                    f"{run_id}: corpus tokens={corpus.get('tokens')!r} "
                    f"expected {cfg['corpus']['shard_tokens']}")
            sha = corpus.get("sha256")
            if not isinstance(sha, str) or not sha:
                problems.append(f"{run_id}: corpus sha256 missing")
            else:
                corpus_sha = sha.lower()
                want_sha = str(cfg["corpus"].get("shard_sha256") or "").lower()
                if want_sha and corpus_sha != want_sha:
                    problems.append(
                        f"{run_id}: corpus sha256={sha!r} "
                        f"expected {want_sha!r}")
            if not isinstance(corpus.get("path"), str) or not corpus["path"]:
                problems.append(f"{run_id}: corpus path missing")
        # Optimizer metadata: Muon required on candidate, AdamW on paired
        # modern baseline; frozen modern artifacts have no optimizer metadata
        # and must not claim Muon.
        opt_name = run.get("optimizer_name")
        opt_cfg = run.get("optimizer_config")
        if arm_name == CANDIDATE_ARM:
            if opt_name != "muon":
                problems.append(
                    f"{run_id}: optimizer_name={opt_name!r} expected 'muon'")
            if opt_cfg != EXPECTED_MUON_OPTIMIZER_CONFIG:
                problems.append(
                    f"{run_id}: optimizer_config={opt_cfg!r} expected "
                    f"{EXPECTED_MUON_OPTIMIZER_CONFIG!r}")
        else:
            if opt_name not in (None, "adamw"):
                problems.append(
                    f"{run_id}: baseline optimizer_name={opt_name!r} "
                    f"must be None/'adamw'")
            if opt_cfg is not None:
                problems.append(
                    f"{run_id}: baseline optimizer_config must be null")

    actual_params = params if params is not None else run_params
    capacity_matched = False
    if isinstance(actual_params, int) and not isinstance(actual_params, bool) \
            and baseline_params > 0:
        pct = (actual_params - baseline_params) / baseline_params * 100.0
        capacity_matched = abs(pct) <= tolerance_pct + 1e-12
        if not capacity_matched:
            problems.append(
                f"{run_id}: params={actual_params} outside capacity tolerance "
                f"{tolerance_pct}% of baseline {baseline_params}")

    valid = not problems
    return {
        "run_id": run_id,
        "arm": arm_name,
        "seed": int(seed),
        "source": source,
        "valid": valid,
        "status": "VALID" if valid else "NO-DATA",
        "problems": problems,
        "eval_loss": loss,
        "ppl": ppl,
        "bpb": bpb,
        "params": actual_params,
        "params_expected": expected_params,
        "params_match": (params == expected_params
                         if params is not None else None),
        "capacity_matched": capacity_matched,
        "train_wall_seconds": wall,
        "tok_s": tok_s,
        "corpus_sha256": corpus_sha,
        "eval_metric_key": eval_key,
        "optimizer_name": (run or {}).get("optimizer_name")
        if isinstance(run, dict) else None,
        "optimizer_config": (run or {}).get("optimizer_config")
        if isinstance(run, dict) else None,
        "eval_entry": eval_entry,
        "run": run,
        "run_json_sha256": actual_run_sha,
        "eval_json_sha256": actual_eval_sha,
        "expected_run_json_sha256": expected_run_sha,
        "expected_eval_json_sha256": expected_eval_sha,
    }
