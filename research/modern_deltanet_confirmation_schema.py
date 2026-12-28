"""Shared fail-closed config and artifact validation for the pre-registered
3-seed paired confirmation of the Modern block + Gated DeltaNet stack.

Two arms are run paired per seed (comparator first, candidate second), 6
sequential runs on one RTX 4090 pod with three fresh pre-registered seeds
(20270102, 20270103, 20270104), the frozen 63M/400M-token recipe, the pinned
1 GB corpus-v6 shard and the same 64-window held-out eval:

* ``modern``            comparator / paired baseline: confirmed modern block
                        preset, ff=2048 (63,027,047 params)
* ``modern_deltanet``   candidate: combined modern block + Gated DeltaNet
                        stack, ff=1870 (63,390,761 params)

Frozen gate: PASS iff all 6 runs are VALID AND all 3 per-seed paired deltas
(``modern_deltanet - modern``) are strictly < 0 AND mean(delta) <= -0.01 nats.
Any missing/corrupt/schema-invalid run is fail-closed NO-DATA and can never
PASS.

Dependencies: Python standard library plus the generic helper functions reused
from ``arch2_confirmation_schema`` (copied into the pod bundle alongside this
module). The runner, aggregate, watcher and bundle builder import this module.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

try:  # imported as ``research.modern_deltanet_confirmation_schema`` or script
    from research.arch2_confirmation_schema import (
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        extract_loss,
        finite_number,
        find_metric,
        is_strict_int,
        load_config_file,
        run_id_for,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from arch2_confirmation_schema import (  # type: ignore
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        extract_loss,
        finite_number,
        find_metric,
        is_strict_int,
        load_config_file,
        run_id_for,
    )

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_HARNESS = "modern_deltanet_confirmation"
EXPECTED_ROUND = "modern_deltanet_confirmation_v1"
EXPECTED_NAME = "modern_deltanet_confirmation_63m_20261228"
EXPECTED_CREATED_UTC = "2026-12-28T00:00:00Z"
EXPECTED_BASE_COMMIT = "37339bec96cce382a8e98e21e942ab934c03568a"
EXPECTED_SEEDS = (20270102, 20270103, 20270104)

COMPARATOR_ARM = "modern"
PRIMARY_CANDIDATE_ARM = "modern_deltanet"
EXPECTED_ARMS = (COMPARATOR_ARM, PRIMARY_CANDIDATE_ARM)
EXPECTED_SEEDS_REQUIRED = 3
EXPECTED_ALL_RUNS_REQUIRED = 6
EXPECTED_MEAN_DELTA_THRESHOLD_NATS = -0.01
BASELINE_PARAMS = 63389184
CAPACITY_TOLERANCE_PCT = 1.0
MODERN_EXPECTED_PARAMS = 63027047
MODERN_DELTANET_EXPECTED_PARAMS = 63390761
PAIRED_DELTA_PARAMS = 363714
PAIRED_DELTA_PCT = 0.577076
EXPECTED_WORKSPACE = "/workspace/moderndeltanet_conf"
EXPECTED_TTL_HOURS = 11.0
EXPECTED_SPEND_CAP_USD = 3.0

# Frozen config file hashes (filled at freeze time; LF-normalized bytes and
# canonical JSON of the parsed object are platform independent).
EXPECTED_CONFIG_LF_SHA256 = (
    "12ba10b383ae0baa6a65e5243619e7b3b3e031bb5d06a43809a1aa727bc6d1e0"
)
EXPECTED_CONFIG_CANONICAL_SHA256 = (
    "88732fd0ab32904d07f485e79a637ffa137490198a30ae26671d39ffa0aa6a05"
)

SOURCE_COMMIT = EXPECTED_BASE_COMMIT
SOURCE_BRANCH = "research/modern-deltanet-confirmation"
SOURCE_WORKTREE_NAME = "modern_deltanet_confirmation_wt"
SOURCE_WORKTREE = (
    "C:/Users/biris/AppData/Local/Temp/opencode/"
    "modern_deltanet_confirmation_wt")
SOURCE_BASE = {
    "branch": SOURCE_BRANCH,
    "worktree_name": SOURCE_WORKTREE_NAME,
    "worktree": SOURCE_WORKTREE,
    "commit": SOURCE_COMMIT,
}
MODERN_SOURCE = dict(SOURCE_BASE, doc="docs/MODERN_BLOCK_UPGRADES.md")
MODERN_DELTANET_SOURCE = dict(SOURCE_BASE, doc="docs/MODERN_DELTANET_STACK.md")

HYBRID_LAYER_TYPES = [
    "linear", "linear", "linear", "full",
    "linear", "linear", "linear", "full",
]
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
MODERN_DELTANET_EXPECTED_CONFIG_SUBSET = {
    "vocab": 8192,
    "dim": 768,
    "layers": 8,
    "heads": 12,
    "ff": 1870,
    "max_seq": 512,
    "causal_sdpa": True,
    "modern_block": True,
    "modern_deltanet": True,
    "rope": True,
    "rmsnorm": True,
    "swiglu": True,
    "qk_norm": True,
    "value_residual": True,
    "gated_attn": True,
    "logit_softcap": 0.0,
    "linear_attn_ratio": 0.75,
    "hybrid_layers": None,
    "linear_attn_impl": "chunk",
    "linear_attn_chunk_size": 64,
    "linear_attn_conv_kernel": 4,
    "layer_types": list(HYBRID_LAYER_TYPES),
    "ttt": {"enabled": False},
    "speedrun_tricks": False,
    "smear_gate": False,
    "unet_skips": False,
    "bigram_hash": False,
}

COMMON_SOURCE_FILES = [
    "src/atomzero/__init__.py",
    "src/atomzero/transformer.py",
    "src/atomzero/lora.py",
    "research/__init__.py",
    "research/train_dense_lm.py",
    "research/eval_pretrain.py",
    "research/adapter_runtime.py",
]
EXTRA_SOURCE_FILES = [
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/muon.py",
    "src/atomzero/ttt_memory.py",
]
ARM_SOURCE_FILES = COMMON_SOURCE_FILES + EXTRA_SOURCE_FILES
EXPECTED_SOURCE_MANIFEST = {
    "commit": SOURCE_COMMIT,
    "files": {
        "src/atomzero/__init__.py": {
            "blob_sha1":
                "2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba",
            "sha256_lf":
                "592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45",
        },
        "src/atomzero/transformer.py": {
            "blob_sha1":
                "defb8ac915e4fdfd499a0cb9d46770d7f18dc60f",
            "sha256_lf":
                "fff77c7fccb057d898127cb57bc2ff5fb092c906d014cefbf972505ed92961af",
        },
        "src/atomzero/lora.py": {
            "blob_sha1":
                "45fe47633eccea16db811af6c9b773815fb02a9f",
            "sha256_lf":
                "3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3",
        },
        "research/__init__.py": {
            "blob_sha1":
                "5000358f9858ff2937a91ff6d7ab2655245b8ed0",
            "sha256_lf":
                "56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab",
        },
        "research/train_dense_lm.py": {
            "blob_sha1":
                "c2650545678f0b4d8e931e2e36fc633a36a94fb9",
            "sha256_lf":
                "c4162a9fc604863b3105a62aeca16833ed3790ae6fd2e7a181f8726f0938df86",
        },
        "research/eval_pretrain.py": {
            "blob_sha1":
                "5f62f2c4bd126f62db57bec0965ca0cd39345c6f",
            "sha256_lf":
                "a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3",
        },
        "research/adapter_runtime.py": {
            "blob_sha1":
                "211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a",
            "sha256_lf":
                "0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91",
        },
        "src/atomzero/gated_deltanet.py": {
            "blob_sha1":
                "eed6180fc58d38fc6accf867f5e6ea2e53f8a232",
            "sha256_lf":
                "d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c",
        },
        "src/atomzero/muon.py": {
            "blob_sha1":
                "19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf",
            "sha256_lf":
                "7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4",
        },
        "src/atomzero/ttt_memory.py": {
            "blob_sha1":
                "46a795824a6af36cd2a5f8c16c93a3680bdeec46",
            "sha256_lf":
                "8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771",
        },
    },
    "arm_files": {
        COMPARATOR_ARM: list(ARM_SOURCE_FILES),
        PRIMARY_CANDIDATE_ARM: list(ARM_SOURCE_FILES),
    },
}
EXPECTED_SOURCE_MANIFEST_SHA256 = (
    "ce62080a459a6c87a8794cb7e0c63b4b660e980b7d057517a1e5e3117e10ecec"
)

ARM_SPECS = {
    COMPARATOR_ARM: {
        "family": "architecture",
        "source": dict(MODERN_SOURCE),
        "extra_files": list(EXTRA_SOURCE_FILES),
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 2048},
        "expected_params": MODERN_EXPECTED_PARAMS,
        "param_delta_vs_baseline_pct": -0.571291,
        "param_matched": True,
        "cli_args": ["--modern-block"],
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
            "adamw_lr": 6e-4,
            "warmup": 16,
            "params": 63027047,
            "capacity_delta_params": -362137,
        },
    },
    PRIMARY_CANDIDATE_ARM: {
        "family": "architecture",
        "source": dict(MODERN_DELTANET_SOURCE),
        "extra_files": list(EXTRA_SOURCE_FILES),
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 1870},
        "expected_params": MODERN_DELTANET_EXPECTED_PARAMS,
        "param_delta_vs_baseline_pct": 0.002488,
        "param_matched": True,
        "cli_args": ["--modern-deltanet"],
        "expected_config_subset": dict(MODERN_DELTANET_EXPECTED_CONFIG_SUBSET),
        "documented_defaults": {
            "modern_block": True,
            "modern_deltanet": True,
            "rope": True,
            "rmsnorm": True,
            "swiglu": True,
            "qk_norm": True,
            "value_residual": True,
            "gated_attn": True,
            "logit_softcap": 0.0,
            "linear_attn_ratio": 0.75,
            "hybrid_layers": None,
            "layer_types": list(HYBRID_LAYER_TYPES),
            "linear_attn_impl": "chunk",
            "linear_attn_chunk_size": 64,
            "linear_attn_conv_kernel": 4,
            "ff": 1870,
            "params_main": 63389184,
            "params_added": 3282473,
            "capacity_delta_params": 1577,
            "param_slope_per_ff": 18432,
        },
    },
}

EXPECTED_RUN_ORDER = tuple(
    (arm, seed) for seed in EXPECTED_SEEDS for arm in EXPECTED_ARMS)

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
EXPECTED_CAPACITY_MATCH = {
    "baseline_params": BASELINE_PARAMS,
    "tolerance_pct": CAPACITY_TOLERANCE_PCT,
    "comparator_arm": COMPARATOR_ARM,
    "candidate_arm": PRIMARY_CANDIDATE_ARM,
    "paired_delta_params_candidate_minus_comparator": PAIRED_DELTA_PARAMS,
    "paired_delta_pct_vs_comparator": PAIRED_DELTA_PCT,
}
EXPECTED_RUNNER = {
    "max_run_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}
EXPECTED_TOP_LEVEL_KEYS = {
    "schema_version", "harness", "round", "name", "created_utc", "purpose",
    "base_commit", "seeds", "run_order", "capacity_match", "source_manifest",
    "corpus", "recipe", "eval", "arms", "decision", "resume", "runner",
    "budget",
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
FROZEN_RECIPE_FLAGS = {
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint", "--resume", "--total-steps", "--max-tokens", "--init",
    "--hf-ckpt-repo", "--ddp", "--grad-bucket",
}
FORBIDDEN_RECIPE_FLAGS = (
    "--max-tokens", "--total-steps", "--init", "--hf-ckpt-repo",
    "--ddp", "--grad-bucket",
)
REQUIRED_RUN_FIELDS = (
    "schema_version", "harness", "round", "name", "run_id", "arm", "seed",
    "run_index", "tokens", "steps", "train_wall_seconds", "tok_s",
    "peak_memory_mib", "peak_gpu_memory_mib", "peak_rss_mb", "cmd",
    "eval_cmd", "source", "source_commit", "family", "params",
    "params_expected", "baseline_params", "eval_loss", "corpus", "model",
    "cli_args", "expected_config_subset", "architecture_config",
    "config_matches_expected", "param_delta_vs_baseline_pct",
    "config_sha256", "config_sha256_lf", "config_canonical_sha256",
    "source_manifest_sha256", "checkpoint",
)


def now_utc_fallback() -> str:
    return ""


def expected_tokens(cfg: dict) -> int:
    recipe = cfg["recipe"]
    return (int(recipe["steps"]) * int(recipe["batch"])
            * int(recipe["grad_accum"]) * int(recipe["seq"]))


def expected_run_order() -> tuple[tuple[str, int], ...]:
    return EXPECTED_RUN_ORDER


def arm_spec_for(cfg: dict, arm_name: str) -> dict:
    return cfg["arms"][arm_name]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def config_canonical_sha256(cfg) -> str:
    canonical = json.dumps(
        cfg, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(canonical)


def source_manifest_sha256(manifest) -> str:
    canonical = json.dumps(
        manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(canonical)


def lf_normalized_sha256(raw: bytes) -> str:
    return _sha256_bytes(raw.replace(b"\r\n", b"\n"))


def frozen_config_problems(cfg, raw_bytes: bytes | None = None) -> list[str]:
    """Validate frozen config/manifest hashes fail-closed."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    got_canon = config_canonical_sha256(cfg)
    if got_canon != EXPECTED_CONFIG_CANONICAL_SHA256:
        problems.append(
            f"config canonical sha256={got_canon!r} expected "
            f"{EXPECTED_CONFIG_CANONICAL_SHA256!r}")
    if raw_bytes is not None:
        got_lf = lf_normalized_sha256(raw_bytes)
        if got_lf != EXPECTED_CONFIG_LF_SHA256:
            problems.append(
                f"config LF sha256={got_lf!r} expected "
                f"{EXPECTED_CONFIG_LF_SHA256!r}")
    manifest = cfg.get("source_manifest")
    if manifest != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest does not match frozen manifest")
    got_manifest = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    if got_manifest != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            f"source_manifest sha256={got_manifest!r} expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
    return problems


def _check_source(source, arm_name: str, expected: dict,
                  problems: list[str]) -> None:
    if not isinstance(source, dict):
        problems.append(f"arms.{arm_name}.source must be an object")
        return
    if set(source) != set(expected):
        problems.append(
            f"arms.{arm_name}.source keys={sorted(source)!r} expected "
            f"{sorted(expected)!r}")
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
    """Validate explicit expected params and the frozen capacity tolerance."""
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
            if finite_number(got_pct) and abs(float(got_pct) - delta_pct) > 5e-4:
                problems.append(
                    f"arms.{arm_name}.param_delta_vs_baseline_pct="
                    f"{got_pct!r} inconsistent with computed "
                    f"{delta_pct:.6f}%")
    comparator = arms.get(COMPARATOR_ARM)
    candidate = arms.get(PRIMARY_CANDIDATE_ARM)
    if isinstance(comparator, dict) and isinstance(candidate, dict):
        c_params = comparator.get("expected_params")
        d_params = candidate.get("expected_params")
        if is_strict_int(c_params) and is_strict_int(d_params):
            paired = d_params - c_params
            if paired != PAIRED_DELTA_PARAMS:
                problems.append(
                    f"paired capacity delta={paired} expected "
                    f"{PAIRED_DELTA_PARAMS}")
            if c_params > 0:
                paired_pct = 100.0 * paired / c_params
                got_paired_pct = cm.get("paired_delta_pct_vs_comparator")
                if finite_number(got_paired_pct) and abs(
                        float(got_paired_pct) - paired_pct) > 5e-4:
                    problems.append(
                        "capacity_match.paired_delta_pct_vs_comparator="
                        f"{got_paired_pct!r} inconsistent with computed "
                        f"{paired_pct:.6f}")
    return problems


def validate_config(cfg) -> list[str]:
    """Validate the frozen confirmation config; return a list of problems."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]

    extra_keys = sorted(set(cfg) - EXPECTED_TOP_LEVEL_KEYS)
    if extra_keys:
        problems.append(f"config has unexpected top-level keys {extra_keys}")
    missing_keys = sorted(EXPECTED_TOP_LEVEL_KEYS - set(cfg))
    if missing_keys:
        problems.append(f"config missing top-level keys {missing_keys}")

    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append(
            f"schema_version={cfg.get('schema_version')!r} expected "
            f"{EXPECTED_SCHEMA_VERSION}")
    if cfg.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"harness={cfg.get('harness')!r} expected {EXPECTED_HARNESS!r}")
    if cfg.get("round") != EXPECTED_ROUND:
        problems.append(
            f"round={cfg.get('round')!r} expected {EXPECTED_ROUND!r}")
    if cfg.get("name") != EXPECTED_NAME:
        problems.append(
            f"name={cfg.get('name')!r} expected {EXPECTED_NAME!r}")
    if cfg.get("created_utc") != EXPECTED_CREATED_UTC:
        problems.append(
            f"created_utc={cfg.get('created_utc')!r} expected "
            f"{EXPECTED_CREATED_UTC!r}")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append(
            f"base_commit={cfg.get('base_commit')!r} expected "
            f"{EXPECTED_BASE_COMMIT!r}")
    if not isinstance(cfg.get("purpose"), str) or not cfg["purpose"].strip():
        problems.append("purpose must be a non-empty string")
    seeds = cfg.get("seeds")
    if seeds != list(EXPECTED_SEEDS):
        problems.append(
            f"seeds={seeds!r} expected {list(EXPECTED_SEEDS)!r}")

    run_order = cfg.get("run_order")
    if not isinstance(run_order, list):
        problems.append("run_order must be a list")
    else:
        parsed = []
        for idx, item in enumerate(run_order):
            if not isinstance(item, dict) or set(item) != {"arm", "seed"}:
                problems.append(
                    f"run_order[{idx}] must be an object with arm/seed")
                continue
            parsed.append((item.get("arm"), item.get("seed")))
        if tuple(parsed) != EXPECTED_RUN_ORDER:
            problems.append(
                f"run_order={parsed!r} expected "
                f"{[list(x) for x in EXPECTED_RUN_ORDER]!r}")

    manifest = cfg.get("source_manifest")
    if manifest != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest mismatch")
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            "source_manifest sha256 mismatch expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")

    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        problems.append("arms must be an object")
        arms = {}
    elif tuple(arms.keys()) != EXPECTED_ARMS:
        problems.append(
            f"arms keys={list(arms.keys())!r} expected {list(EXPECTED_ARMS)!r}")

    for arm_name in EXPECTED_ARMS:
        arm = arms.get(arm_name)
        spec = ARM_SPECS[arm_name]
        if not isinstance(arm, dict):
            problems.append(f"arms.{arm_name} missing or not an object")
            continue
        if set(arm) != {
                "family", "description", "source", "extra_files", "model",
                "expected_params", "param_delta_vs_baseline_pct",
                "param_matched", "cli_args", "documented_defaults",
                "expected_config_subset", "caveats"}:
            problems.append(
                f"arms.{arm_name} keys={sorted(arm)!r} unexpected")
        if arm.get("family") != spec["family"]:
            problems.append(
                f"arms.{arm_name}.family={arm.get('family')!r} expected "
                f"{spec['family']!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        if arm.get("model") != spec["model"]:
            problems.append(
                f"arms.{arm_name}.model={arm.get('model')!r} expected "
                f"{spec['model']!r}")
        if not is_strict_int(arm.get("expected_params"),
                             spec["expected_params"]):
            problems.append(
                f"arms.{arm_name}.expected_params="
                f"{arm.get('expected_params')!r} expected "
                f"{spec['expected_params']}")
        got_delta = arm.get("param_delta_vs_baseline_pct")
        if (not finite_number(got_delta)
                or abs(float(got_delta)
                       - spec["param_delta_vs_baseline_pct"]) > 1e-9):
            problems.append(
                f"arms.{arm_name}.param_delta_vs_baseline_pct={got_delta!r} "
                f"expected {spec['param_delta_vs_baseline_pct']!r}")
        if arm.get("param_matched") is not True:
            problems.append(f"arms.{arm_name}.param_matched must be true")
        if arm.get("extra_files") != spec["extra_files"]:
            problems.append(
                f"arms.{arm_name}.extra_files={arm.get('extra_files')!r} "
                f"expected {spec['extra_files']!r}")
        cli_args = arm.get("cli_args")
        if cli_args != spec["cli_args"]:
            problems.append(
                f"arms.{arm_name}.cli_args={cli_args!r} expected "
                f"{spec['cli_args']!r}")
        else:
            seen_flags: set[str] = set()
            for tok in cli_args:
                flag = tok.split("=", 1)[0] if tok.startswith("--") else None
                if flag is None:
                    continue
                if flag in FROZEN_RECIPE_FLAGS:
                    problems.append(
                        f"arms.{arm_name}.cli_args overrides frozen recipe "
                        f"flag {flag}")
                if flag in seen_flags:
                    problems.append(
                        f"arms.{arm_name}.cli_args repeats flag {flag}")
                seen_flags.add(flag)
        _check_source(arm.get("source"), arm_name, spec["source"], problems)
        cfg_subset = arm.get("expected_config_subset")
        if not isinstance(cfg_subset, dict) or not cfg_subset:
            problems.append(
                f"arms.{arm_name}.expected_config_subset must be a non-empty "
                f"object")
        elif cfg_subset != spec["expected_config_subset"]:
            problems.append(
                f"arms.{arm_name}.expected_config_subset mismatch: "
                f"{cfg_subset!r} expected {spec['expected_config_subset']!r}")
        if arm.get("documented_defaults") != spec["documented_defaults"]:
            problems.append(
                f"arms.{arm_name}.documented_defaults mismatch: "
                f"{arm.get('documented_defaults')!r} expected "
                f"{spec['documented_defaults']!r}")
        if not isinstance(arm.get("caveats"), list) or not arm["caveats"] \
                or not all(isinstance(x, str) and x.strip()
                           for x in arm["caveats"]):
            problems.append(f"arms.{arm_name}.caveats must be non-empty")

    problems.extend(capacity_match_problems(cfg))

    recipe = cfg.get("recipe")
    if not isinstance(recipe, dict):
        problems.append("recipe must be an object")
    else:
        _check_exact_mapping(recipe, EXPECTED_RECIPE, "recipe", problems)
        if not isinstance(recipe.get("note"), str) \
                or not recipe["note"].strip():
            problems.append("recipe.note must be non-empty string")
        try:
            computed = (int(recipe["steps"]) * int(recipe["batch"])
                        * int(recipe["grad_accum"]) * int(recipe["seq"]))
            if computed != int(recipe["tokens"]):
                problems.append(
                    f"recipe tokens {recipe['tokens']} != computed {computed}")
            if computed != int(recipe["tokens_per_step"]) * int(recipe["steps"]):
                problems.append(
                    "recipe tokens != tokens_per_step * steps")
            if int(recipe["tokens"]) != EXPECTED_RECIPE["tokens"]:
                problems.append(
                    f"recipe tokens {recipe['tokens']} != "
                    f"{EXPECTED_RECIPE['tokens']}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"recipe numeric fields invalid: {exc!r}")

    corpus = cfg.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("corpus must be an object")
    else:
        _check_exact_mapping(corpus, EXPECTED_CORPUS, "corpus", problems)
        if not isinstance(corpus.get("note"), str) or not corpus["note"].strip():
            problems.append("corpus.note must be non-empty string")

    ev = cfg.get("eval")
    if not isinstance(ev, dict):
        problems.append("eval must be an object")
    else:
        _check_exact_mapping(ev, EXPECTED_EVAL, "eval", problems)
        if not isinstance(ev.get("note"), str) or not ev["note"].strip():
            problems.append("eval.note must be non-empty string")

    decision = cfg.get("decision")
    if not isinstance(decision, dict):
        problems.append("decision must be an object")
    else:
        if not is_strict_int(decision.get("all_runs_required"),
                             EXPECTED_ALL_RUNS_REQUIRED):
            problems.append(
                f"decision.all_runs_required="
                f"{decision.get('all_runs_required')!r} expected "
                f"{EXPECTED_ALL_RUNS_REQUIRED}")
        if not is_strict_int(decision.get("seeds_required"),
                             EXPECTED_SEEDS_REQUIRED):
            problems.append(
                f"decision.seeds_required={decision.get('seeds_required')!r} "
                f"expected {EXPECTED_SEEDS_REQUIRED}")
        if decision.get("comparator_arm") != COMPARATOR_ARM:
            problems.append(
                f"decision.comparator_arm={decision.get('comparator_arm')!r} "
                f"expected {COMPARATOR_ARM!r}")
        if decision.get("primary_candidate_arm") != PRIMARY_CANDIDATE_ARM:
            problems.append(
                f"decision.primary_candidate_arm="
                f"{decision.get('primary_candidate_arm')!r} expected "
                f"{PRIMARY_CANDIDATE_ARM!r}")
        if decision.get("require_all_per_seed_deltas_negative") is not True:
            problems.append(
                "decision.require_all_per_seed_deltas_negative must be true")
        thr = decision.get("mean_delta_threshold_nats")
        if (not finite_number(thr)
                or abs(float(thr)
                       - EXPECTED_MEAN_DELTA_THRESHOLD_NATS) > 1e-12):
            problems.append(
                f"decision.mean_delta_threshold_nats={thr!r} expected "
                f"{EXPECTED_MEAN_DELTA_THRESHOLD_NATS!r}")
        for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                    "fairness"):
            val = decision.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"decision.{key} must be non-empty string")
        no_claim = str(decision.get("no_claim") or "").lower()
        if ("confirmation" not in no_claim
                or "not a release" not in no_claim
                or "asi" not in no_claim
                or "terminal-bench" not in no_claim):
            problems.append(
                "decision.no_claim must state confirmation-only and "
                "not-a-release/ASI/Terminal-Bench wording")
        if (not isinstance(decision.get("report_metrics"), list)
                or not decision["report_metrics"]):
            problems.append("decision.report_metrics must be non-empty list")
        if (not isinstance(decision.get("caveats"), list)
                or not decision["caveats"]):
            problems.append("decision.caveats must be non-empty list")

    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
    else:
        if "RTX 4090" not in str(budget.get("pod_gpu", "")):
            problems.append("budget.pod_gpu must mention RTX 4090")
        if budget.get("pod_count") != 1:
            problems.append("budget.pod_count must be 1")
        if budget.get("sequential_runs") != EXPECTED_ALL_RUNS_REQUIRED:
            problems.append("budget.sequential_runs must be 6")
        ttl = budget.get("ttl_hours")
        if not finite_number(ttl) or abs(float(ttl) - EXPECTED_TTL_HOURS) > 1e-9:
            problems.append(
                f"budget.ttl_hours={ttl!r} expected {EXPECTED_TTL_HOURS}")
        cap = budget.get("spend_cap_usd")
        if (not finite_number(cap)
                or abs(float(cap) - EXPECTED_SPEND_CAP_USD) > 1e-9):
            problems.append(
                f"budget.spend_cap_usd={cap!r} expected "
                f"{EXPECTED_SPEND_CAP_USD}")
        price = budget.get("price_per_hour_usd")
        if not finite_number(price) or float(price) <= 0:
            problems.append("budget.price_per_hour_usd must be > 0")
        est_h = budget.get("estimated_wall_hours")
        est_cost = budget.get("estimated_cost_usd")
        if not finite_number(est_h) or float(est_h) <= 0:
            problems.append("budget.estimated_wall_hours must be > 0")
        if not finite_number(est_cost) or float(est_cost) <= 0:
            problems.append("budget.estimated_cost_usd must be > 0")
        if finite_number(est_cost) and finite_number(cap) \
                and float(est_cost) > float(cap):
            problems.append("budget.estimated_cost_usd exceeds spend_cap_usd")
        if not isinstance(budget.get("note"), str) or not budget["note"].strip():
            problems.append("budget.note must be non-empty string")

    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner must be an object")
    else:
        ws = runner.get("workspace")
        if ws != EXPECTED_WORKSPACE:
            problems.append(
                f"runner.workspace={ws!r} expected {EXPECTED_WORKSPACE!r}")
        for key, want in EXPECTED_RUNNER.items():
            val = runner.get(key)
            if isinstance(want, bool):
                if val is not want:
                    problems.append(f"runner.{key}={val!r} expected {want!r}")
            elif not is_strict_int(val, want):
                problems.append(f"runner.{key}={val!r} expected {want!r}")

    resume = cfg.get("resume")
    if not isinstance(resume, dict) or not resume:
        problems.append("resume must be a non-empty object")

    # Frozen canonical config hash: catches any unanticipated mutation.
    got_canon = config_canonical_sha256(cfg)
    if got_canon != EXPECTED_CONFIG_CANONICAL_SHA256:
        problems.append(
            f"config canonical sha256={got_canon!r} expected "
            f"{EXPECTED_CONFIG_CANONICAL_SHA256!r}")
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


def _validate_train_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                        problems: list[str]) -> None:
    arm = cfg["arms"][arm_name]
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
    if arm_name == COMPARATOR_ARM:
        other_flags = set()
        for other in cfg.get("arms", {}):
            if other == COMPARATOR_ARM:
                continue
            for tok in cfg["arms"][other].get("cli_args", []):
                if isinstance(tok, str) and tok.startswith("--"):
                    other_flags.add(tok.split("=", 1)[0])
        for flag in sorted(other_flags & set(counts)):
            problems.append(
                f"{prefix} comparator has unexpected candidate flag {flag}")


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
    model = cfg["arms"][arm_name]["model"]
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
    subset = cfg["arms"][arm_name]["expected_config_subset"]
    if isinstance(subset, dict):
        problems.extend(
            f"{prefix} {p}"
            for p in config_subset_mismatches(entry_config, subset,
                                              "expected"))
    ttt = entry_config.get("ttt")
    if isinstance(ttt, dict) and ttt.get("enabled") is True:
        problems.append(f"{prefix}.ttt must be disabled/absent")
    ratio = entry_config.get("linear_attn_ratio", 0.0)
    if arm_name == COMPARATOR_ARM:
        if finite_number(ratio) and abs(float(ratio)) > 1e-12:
            problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
        layers = entry_config.get("layer_types")
        if layers is not None and layers != ["full"] * model["layers"]:
            problems.append(f"{prefix}.layer_types must be all full")
        if entry_config.get("modern_deltanet", False) is not False:
            problems.append(f"{prefix}.modern_deltanet must be false/absent")
    if arm_name in EXPECTED_ARMS:
        for flag in ("speedrun_tricks", "smear_gate", "unet_skips",
                     "bigram_hash"):
            if entry_config.get(flag, False) is not False:
                problems.append(f"{prefix}.{flag} must be false/absent")


def _validate_eval_metrics(entry: dict, run_id: str,
                           problems: list[str]
                           ) -> tuple[float | None, str | None,
                                      float | None, float | None]:
    """Validate literal eval metrics: key ``loss`` only, finite positive ppl,
    finite non-negative bpb (aliases such as val_loss/nll are rejected)."""
    loss = None
    eval_key = None
    if "loss" not in entry:
        problems.append(f"{run_id}: eval.json missing literal 'loss' metric")
    else:
        loss_val = entry.get("loss")
        if not finite_number(loss_val):
            problems.append(
                f"{run_id}: invalid eval literal 'loss' {loss_val!r}")
        elif float(loss_val) <= 0:
            problems.append(
                f"{run_id}: eval loss must be > 0, got {loss_val!r}")
        else:
            loss = float(loss_val)
            eval_key = "loss"
    ppl = None
    if "ppl" not in entry:
        problems.append(f"{run_id}: eval.json missing ppl")
    else:
        ppl_val = entry.get("ppl")
        if not finite_number(ppl_val) or float(ppl_val) <= 0:
            problems.append(f"{run_id}: invalid eval ppl {ppl_val!r}")
        else:
            ppl = float(ppl_val)
    bpb = None
    if "bpb" not in entry:
        problems.append(f"{run_id}: eval.json missing bpb")
    else:
        bpb_val = entry.get("bpb")
        if not finite_number(bpb_val) or float(bpb_val) < 0:
            problems.append(f"{run_id}: invalid eval bpb {bpb_val!r}")
        else:
            bpb = float(bpb_val)
    return loss, eval_key, ppl, bpb


def validate_eval_report(cfg: dict, arm_name: str, seed: int,
                         eval_obj) -> tuple[dict | None, float | None,
                                            list[str]]:
    """Validate an eval.json object produced by ``eval_pretrain.py``.

    Returns ``(entry, loss, problems)``; used by the runner before promoting
    a temporary eval file and by ``validate_run_artifacts``.
    """
    problems: list[str] = []
    run_id = run_id_for(arm_name, seed)
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return None, None, [f"{run_id}: unknown arm {arm_name!r}"]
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
    loss, _eval_key, _ppl, _bpb = _validate_eval_metrics(
        entry, run_id, problems)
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
    _validate_eval_config(entry.get("config"), arm_name, cfg, problems)
    return entry, loss, problems


def _is_hex_sha256(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value.lower()))


def validate_run_artifacts(cfg: dict, arm_name: str, seed: int,
                           run_dir: str | Path) -> dict:
    """Fail-closed validation of one run's ``run.json`` + ``eval.json``.

    Returns a record with ``valid`` and a ``problems`` list. Shared by the
    pod runner (skip-valid / resume) and the local aggregate (gate).
    """
    run_dir = Path(run_dir)
    run_id = run_id_for(arm_name, seed)
    problems: list[str] = []
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return {
            "run_id": run_id, "phase": cfg.get("phase"),
            "arm": arm_name, "seed": seed,
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown arm {arm_name!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "peak_memory_mib": None,
            "peak_gpu_memory_mib": None, "peak_rss_mb": None,
            "corpus_sha256": None, "eval_metric_key": None,
            "eval_entry": None, "run": None,
        }
    expected_params = int(arm.get("expected_params"))
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]

    run = _load_json_file(run_dir / "run.json", f"{run_id}/run.json",
                          problems)
    eval_obj = _load_json_file(run_dir / "eval.json",
                               f"{run_id}/eval.json", problems)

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
    peak_mem = None
    peak_gpu = None
    peak_rss = None
    corpus_sha = None
    run_params = None

    if isinstance(eval_entry, dict):
        loss, eval_key, ppl, bpb = _validate_eval_metrics(
            eval_entry, run_id, problems)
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
        _validate_eval_config(eval_entry.get("config"), arm_name, cfg,
                              problems)

    if isinstance(run, dict):
        missing = [k for k in REQUIRED_RUN_FIELDS if k not in run]
        if missing:
            problems.append(f"{run_id}: run.json missing fields {missing}")
        if run.get("schema_version") != 1:
            problems.append(
                f"{run_id}: run schema_version="
                f"{run.get('schema_version')!r} expected 1")
        if run.get("harness") != EXPECTED_HARNESS:
            problems.append(
                f"{run_id}: run harness={run.get('harness')!r} "
                f"expected {EXPECTED_HARNESS!r}")
        if run.get("round") != cfg.get("round"):
            problems.append(
                f"{run_id}: run round={run.get('round')!r} "
                f"expected {cfg.get('round')!r}")
        if run.get("name") != cfg.get("name"):
            problems.append(
                f"{run_id}: run name={run.get('name')!r} "
                f"expected {cfg.get('name')!r}")
        if run.get("run_id") != run_id:
            problems.append(
                f"{run_id}: run_id={run.get('run_id')!r} expected {run_id!r}")
        if run.get("arm") != arm_name:
            problems.append(
                f"{run_id}: run arm={run.get('arm')!r} expected {arm_name!r}")
        if not is_strict_int(run.get("seed"), int(seed)):
            problems.append(
                f"{run_id}: run seed={run.get('seed')!r} expected {seed}")
        expected_index = EXPECTED_RUN_ORDER.index((arm_name, int(seed))) + 1
        if not is_strict_int(run.get("run_index"), expected_index):
            problems.append(
                f"{run_id}: run_index={run.get('run_index')!r} expected "
                f"{expected_index}")
        if not is_strict_int(run.get("tokens"), tokens):
            problems.append(
                f"{run_id}: run tokens={run.get('tokens')!r} "
                f"expected {tokens}")
        if not is_strict_int(run.get("steps"), steps):
            problems.append(
                f"{run_id}: run steps={run.get('steps')!r} expected {steps}")
        wall_val = run.get("train_wall_seconds")
        if not finite_number(wall_val) or float(wall_val) <= 0:
            problems.append(
                f"{run_id}: invalid train_wall_seconds {wall_val!r}")
        else:
            wall = float(wall_val)
            if tokens > 0:
                tok_s = tokens / wall
        run_tok_s = run.get("tok_s")
        if not finite_number(run_tok_s) or float(run_tok_s) <= 0:
            problems.append(f"{run_id}: invalid tok_s {run_tok_s!r}")
        elif tok_s is not None and abs(float(run_tok_s) - tok_s) > max(
                1.0, 1e-4 * tok_s):
            problems.append(
                f"{run_id}: tok_s={run_tok_s!r} inconsistent with "
                f"tokens/train_wall_seconds={tok_s!r}")
        pm = run.get("peak_memory_mib")
        if not finite_number(pm) or float(pm) <= 0:
            problems.append(
                f"{run_id}: invalid peak_memory_mib {pm!r}")
        else:
            peak_mem = float(pm)
        pg = run.get("peak_gpu_memory_mib")
        if not finite_number(pg) or float(pg) < 0:
            problems.append(
                f"{run_id}: missing or invalid peak_gpu_memory_mib {pg!r}")
        else:
            peak_gpu = float(pg)
        pr = run.get("peak_rss_mb")
        if not finite_number(pr) or float(pr) < 0:
            problems.append(
                f"{run_id}: missing or invalid peak_rss_mb {pr!r}")
        else:
            peak_rss = float(pr)
        _validate_train_cmd(run.get("cmd"), cfg, arm_name, seed, problems)
        _validate_eval_cmd(run.get("eval_cmd"), cfg, arm_name, seed, problems)
        if run.get("model") != arm.get("model"):
            problems.append(
                f"{run_id}: run model={run.get('model')!r} expected "
                f"{arm.get('model')!r}")
        if run.get("cli_args") != arm.get("cli_args"):
            problems.append(
                f"{run_id}: run cli_args={run.get('cli_args')!r} expected "
                f"{arm.get('cli_args')!r}")
        if run.get("family") != arm.get("family"):
            problems.append(
                f"{run_id}: run family={run.get('family')!r} expected "
                f"{arm.get('family')!r}")
        if not is_strict_int(run.get("baseline_params"), baseline_params):
            problems.append(
                f"{run_id}: run baseline_params={run.get('baseline_params')!r} "
                f"expected {baseline_params}")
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
        elif isinstance(run_expected_subset, dict):
            problems.extend(
                f"{run_id}: run.architecture_config {p}"
                for p in config_subset_mismatches(
                    arch_cfg, run_expected_subset, "expected"))
        source = run.get("source")
        if not isinstance(source, dict):
            problems.append(f"{run_id}: run source must be object")
        else:
            want_source = arm.get("source", {})
            if set(source) != set(want_source):
                problems.append(
                    f"{run_id}: run source keys={sorted(source)!r} expected "
                    f"{sorted(want_source)!r}")
            for key in ("branch", "worktree_name", "worktree", "commit",
                        "doc"):
                if source.get(key) != want_source.get(key):
                    problems.append(
                        f"{run_id}: run source.{key}={source.get(key)!r} "
                        f"expected {want_source.get(key)!r}")
        if run.get("source_commit") != EXPECTED_BASE_COMMIT:
            problems.append(
                f"{run_id}: run source_commit={run.get('source_commit')!r} "
                f"expected {EXPECTED_BASE_COMMIT!r}")
        if not _is_hex_sha256(run.get("config_sha256")):
            problems.append(
                f"{run_id}: run config_sha256 invalid "
                f"{run.get('config_sha256')!r}")
        if run.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
            problems.append(
                f"{run_id}: run config_sha256_lf="
                f"{run.get('config_sha256_lf')!r} expected "
                f"{EXPECTED_CONFIG_LF_SHA256!r}")
        if run.get("config_canonical_sha256") != (
                EXPECTED_CONFIG_CANONICAL_SHA256):
            problems.append(
                f"{run_id}: run config_canonical_sha256="
                f"{run.get('config_canonical_sha256')!r} expected "
                f"{EXPECTED_CONFIG_CANONICAL_SHA256!r}")
        if run.get("source_manifest_sha256") != (
                EXPECTED_SOURCE_MANIFEST_SHA256):
            problems.append(
                f"{run_id}: run source_manifest_sha256="
                f"{run.get('source_manifest_sha256')!r} expected "
                f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
        ckpt = run.get("checkpoint")
        if not isinstance(ckpt, dict):
            problems.append(f"{run_id}: run checkpoint metadata missing")
        else:
            if not is_strict_int(ckpt.get("step"), steps):
                problems.append(
                    f"{run_id}: checkpoint step={ckpt.get('step')!r} "
                    f"expected {steps}")
            if not is_strict_int(ckpt.get("seen"), tokens):
                problems.append(
                    f"{run_id}: checkpoint seen={ckpt.get('seen')!r} "
                    f"expected {tokens}")
            if not is_strict_int(ckpt.get("params"), expected_params):
                problems.append(
                    f"{run_id}: checkpoint params={ckpt.get('params')!r} "
                    f"expected {expected_params}")
            if ckpt.get("config_matches_expected") is not True:
                problems.append(
                    f"{run_id}: checkpoint config_matches_expected is not "
                    f"true")
        run_params = run.get("params")
        if not is_strict_int(run_params, expected_params):
            problems.append(
                f"{run_id}: run params={run_params!r} expected "
                f"{expected_params}")
        if not is_strict_int(run.get("params_expected"), expected_params):
            problems.append(
                f"{run_id}: run params_expected={run.get('params_expected')!r} "
                f"expected {expected_params}")
        got_run_pct = run.get("param_delta_vs_baseline_pct")
        want_run_pct = arm.get("param_delta_vs_baseline_pct")
        if not finite_number(got_run_pct) or not finite_number(want_run_pct) \
                or abs(float(got_run_pct) - float(want_run_pct)) > 1e-9:
            problems.append(
                f"{run_id}: run param_delta_vs_baseline_pct={got_run_pct!r} "
                f"expected {want_run_pct!r}")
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
        "run_id": run_id, "phase": cfg.get("phase"),
        "round": cfg.get("round"), "arm": arm_name, "seed": int(seed),
        "valid": valid, "status": "VALID" if valid else "NO-DATA",
        "problems": problems, "eval_loss": loss, "ppl": ppl, "bpb": bpb,
        "params": actual_params, "params_expected": expected_params,
        "params_match": (params == expected_params
                         if params is not None else None),
        "capacity_matched": capacity_matched,
        "train_wall_seconds": wall, "tok_s": tok_s,
        "peak_memory_mib": peak_mem, "peak_gpu_memory_mib": peak_gpu,
        "peak_rss_mb": peak_rss,
        "corpus_sha256": corpus_sha, "eval_metric_key": eval_key,
        "eval_entry": eval_entry, "run": run,
    }
