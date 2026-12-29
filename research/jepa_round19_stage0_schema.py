"""Shared fail-closed config/artifact validation for the Round19 LM-Latent-JEPA
Stage 0 local pilot (P15, RTX 3050, 3 arms x 3 fresh seeds).

Dependencies: Python standard library only.  The module is imported by the
local runner, the aggregate, the slice contract tests and any bundle/audit
tooling; it never imports torch/numpy so the aggregate can run in an isolated
CPU environment.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_HARNESS = "jepa_round19_stage0"
EXPECTED_ROUND = "jepa_round19_stage0_v1"
EXPECTED_STAGE = "stage0_local_pilot"
EXPECTED_NAME = "jepa_round19_stage0_p15_local_20261229"
EXPECTED_CONFIG_PATH = "research/jepa_round19_stage0_config.json"
EXPECTED_CONFIG_SHA256 = (
    "a418e3562fcd92595b3f6cf29fcee9f76f25cefa7345f5e93347a765b608c1a1"
)
EXPECTED_CONFIG_SHA256_LF = (
    "a418e3562fcd92595b3f6cf29fcee9f76f25cefa7345f5e93347a765b608c1a1"
)
EXPECTED_CONFIG_CANONICAL_SHA256 = (
    "9e0ede2c8213df6d45970966e7e6bbc891dc2caea97c6b9026baebb60d5fad8b"
)
EXPECTED_SLICE_MANIFEST_PATH = (
    "research/jepa_newdirection_slices_manifest.json"
)
EXPECTED_SLICE_MANIFEST_SHA256 = (
    "54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963"
)

EXPECTED_SEEDS = (20261251, 20261252, 20261253)
RESERVED_STAGE1_SEEDS = (20261261, 20261262, 20261263)
EXPECTED_ARMS = ("base", "latent_dyn", "latent_perm")
EXPECTED_RUNS = 9
EXPECTED_STEPS = 1526
EXPECTED_TOKENS = 50_003_968
EXPECTED_TOKENS_PER_STEP = 32_768
EXPECTED_SEQ = 512
EXPECTED_BATCH = 16
EXPECTED_GRAD_ACCUM = 4
EXPECTED_WARMUP = 16
EXPECTED_LR = 0.0006
EXPECTED_MUON_LR = 0.02
EXPECTED_MUON_MOMENTUM = 0.95
EXPECTED_MUON_NS_STEPS = 5
EXPECTED_MUON_WD = 0.1
EXPECTED_HEAD_LR = 0.0006
EXPECTED_JEPA_WEIGHT = 1.0
EXPECTED_JEPA_SIGREG_WEIGHT = 0.1

P15_TRUNK_PARAMS = 13_791_401
P15_HEAD_PARAMS = 121_920
P15_LATENT_TOTAL_PARAMS = 13_913_321
P15_BASE_TOTAL_PARAMS = 13_791_401
HEAD_OVERHEAD_PCT = 0.884

EXPECTED_FULL_BYTES = 12_000_007_500
EXPECTED_FULL_TOKENS = 6_000_003_750
EXPECTED_FULL_SHA256 = (
    "76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e"
)
EXPECTED_SHARD_BYTES = 1_000_000_000
EXPECTED_SHARD_TOKENS = 500_000_000
EXPECTED_SHARD_SHA256 = (
    "ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e"
)
EXPECTED_TOKENIZER_SHA256 = (
    "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339"
)
EXPECTED_TOKENIZER_BYTES = 551_291
EXPECTED_D0_NAME = "dev_fineweb"
EXPECTED_D0_SHA256 = (
    "5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18"
)
EXPECTED_D0_TOKEN_START = 1_000_000_000
EXPECTED_D0_TOKEN_END = 1_000_032_832
EXPECTED_D0_BYTE_START = 2_000_000_000
EXPECTED_D0_BYTE_END = 2_000_065_663
EXPECTED_D0_BYTES = 65_664
EXPECTED_SLICE_TOKENS = 32_768
EXPECTED_STAGE1_FRESH_SLICES = (
    "fresh_fineweb_far", "fresh_wikitext", "fresh_code", "fresh_math",
    "fresh_smoltalk", "fresh_ultrachat",
)
EXPECTED_STAGE1_FRESH_SHAS = {
    "fresh_fineweb_far": (
        "5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5"
    ),
    "fresh_wikitext": (
        "56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941"
    ),
    "fresh_code": (
        "8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd"
    ),
    "fresh_math": (
        "43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d"
    ),
    "fresh_smoltalk": (
        "49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398"
    ),
    "fresh_ultrachat": (
        "b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a"
    ),
}

EXPECTED_BASE_COMMIT = (
    "93e12a83796cc7fbd0a6e9234607b4d1792193e4"  # main agent/dev base
)
EXPECTED_DESIGN_COMMIT_SHORT = "f7faaf29"
EXPECTED_DESIGN_DOC = "docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md"

THRESHOLDS = {
    "min_effective_rank": 3.0,
    "min_energy_fraction": 0.05,
    "min_prediction_gain": 0.10,
    "base_max_final_d0_nll": 6.0,
    "mean_delta_d0_nats": -0.005,
    "min_negative_seed_deltas": 2,
    "min_paired_deltas_primary_vs_perm_negative": 2,
    "threshold_float_tolerance_nats": 1e-12,
}
THRESHOLD_FLOAT_TOL = 1e-12

P15_MODEL = {
    "vocab": 8192,
    "dim": 384,
    "layers": 6,
    "heads": 6,
    "ff": 1024,
    "max_seq": 512,
    "causal_sdpa": True,
    "modern_block": True,
    "modern_deltanet": False,
    "rope": True,
    "rmsnorm": True,
    "swiglu": True,
    "qk_norm": True,
    "value_residual": True,
    "gated_attn": True,
    "logit_softcap": 0.0,
    "linear_attn_ratio": 0.0,
    "hybrid_layers": None,
    "linear_attn_impl": "chunk",
    "linear_attn_chunk_size": 64,
    "linear_attn_conv_kernel": 4,
    "layer_types": ["full"] * 6,
    "ttt": {"enabled": False},
    "speedrun_tricks": False,
    "smear_gate": False,
    "unet_skips": False,
    "bigram_hash": False,
    "bigram_buckets": 2048,
}

P15_RECIPE = {
    "seq": 512,
    "batch": 16,
    "grad_accum": 4,
    "tokens_per_step": 32768,
    "steps": 1526,
    "tokens": 50003968,
    "lr": 0.0006,
    "warmup": 16,
    "log_every": 20,
    "val_every": 0,
    "save_every": 1526,
    "causal_sdpa": True,
    "gradient_checkpointing": False,
    "optimizer": "muon",
    "muon_lr": 0.02,
    "muon_momentum": 0.95,
    "muon_ns_steps": 5,
    "muon_nesterov": True,
    "muon_wd": 0.1,
    "muon_scale": "standard",
    "adamw_betas": [0.9, 0.95],
    "adamw_eps": 1e-8,
    "adamw_weight_decay": 0.1,
    "jepa_head_lr": 0.0006,
    "jepa_head_betas": [0.9, 0.95],
    "jepa_head_eps": 1e-8,
    "jepa_head_wd": 0.1,
    "jepa_head_schedule": "same warmup+cosine shape as trunk",
    "valid_mask": (
        "exclude t == T-1 and transitions where current or next token == "
        "END_ID(2)"),
    "head_init": (
        "normal(0,0.02) Linear weights, zero bias, LayerNorm affine "
        "weight=1/bias=0; separate torch.Generator; global RNG preserved"),
    "jepa_sigreg_directions": 256,
    "jepa_sigreg_direction_seed": 0,
    "jepa_sigreg_knots": 17,
    "jepa_sigreg_t_max": 3.0,
}

EVAL_SPEC = {
    "script": "research/eval_lm_jepa.py",
    "e0_windows": 64,
    "e0_seq": 512,
    "corpus": "data/corpus_v6_shard_1gb.bin",
    "tokenizer": "data/chat_en_bpe8k.json",
    "device": "cuda",
    "stage0_slices": ["dev_fineweb"],
    "probe_windows": 8,
    "probe_source": "fixed_first_8_e0_windows",
    "probe_include_rollout": True,
    "rollout_max_len": 8,
    "rollout_max_starts": 128,
    "fresh_slices_used_in_stage0": False,
}

CORPUS_SPEC = {
    "url": (
        "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
        "resolve/main/tokens.bin"),
    "dataset": "byjameson/atom-zero-corpus-v6",
    "full_bytes": EXPECTED_FULL_BYTES,
    "full_tokens": EXPECTED_FULL_TOKENS,
    "full_sha256": EXPECTED_FULL_SHA256,
    "shard_bytes": EXPECTED_SHARD_BYTES,
    "shard_tokens": EXPECTED_SHARD_TOKENS,
    "shard_sha256": EXPECTED_SHARD_SHA256,
    "local_shard_path": "data/corpus_v6_shard_1gb.bin",
    "tokenizer_path": "data/chat_en_bpe8k.json",
    "tokenizer_sha256": EXPECTED_TOKENIZER_SHA256,
    "slices_manifest": EXPECTED_SLICE_MANIFEST_PATH,
    "slices_manifest_sha256": EXPECTED_SLICE_MANIFEST_SHA256,
    "dev_slice": EXPECTED_D0_NAME,
    "dev_slice_sha256": EXPECTED_D0_SHA256,
    "dev_slice_token_start": EXPECTED_D0_TOKEN_START,
    "dev_slice_token_end_exclusive": EXPECTED_D0_TOKEN_END,
    "dev_slice_byte_start": EXPECTED_D0_BYTE_START,
    "dev_slice_byte_end_inclusive": EXPECTED_D0_BYTE_END,
    "dev_slice_bytes": EXPECTED_D0_BYTES,
    "dev_slice_role": "stage0_local_pilot_only",
    "dev_slice_domain": "fineweb_edu",
    "training_token_range": [0, EXPECTED_SHARD_TOKENS],
    "fresh_domains_not_used_in_stage0": True,
}

# Exact frozen CLI flags owned by the runner (in this order for provenance).
COMMON_TRAINER_FLAGS = (
    "--dim", "--layers", "--heads", "--ff", "--seq", "--batch",
    "--grad-accum", "--steps", "--lr", "--warmup", "--seed", "--log-every",
    "--save-every", "--val-every", "--causal-sdpa", "--no-checkpoint",
    "--modern-block", "--optimizer", "--muon-lr", "--muon-momentum",
    "--muon-ns-steps", "--muon-wd", "--muon-scale",
)
JEPA_FLAGS = (
    "--jepa-mode", "--jepa-weight", "--jepa-hidden",
    "--jepa-sigreg-weight",
)

ARM_SPECS = {
    "base": {
        "family": "lm",
        "description": "CE-only P15 Modern+Muon paired control (default-off)",
        "trainer_jepa_mode": "none",
        "variant": "base",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "hidden_arg": 0,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": 0,
        "expected_total_trainable_params": P15_BASE_TOTAL_PARAMS,
        "head_overhead_pct": 0.0,
        "jepa_cli_args": [],
    },
    "latent_dyn": {
        "family": "lm_jepa",
        "description": (
            "Primary LM-Latent-JEPA next-latent SmoothL1 objective "
            "(variant latent_dyn)"),
        "trainer_jepa_mode": "nextlat",
        "variant": "latent_dyn",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "hidden_arg": 0,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": P15_HEAD_PARAMS,
        "expected_total_trainable_params": P15_LATENT_TOTAL_PARAMS,
        "head_overhead_pct": HEAD_OVERHEAD_PCT,
        "jepa_cli_args": [
            "--jepa-mode", "nextlat", "--jepa-weight", "1.0",
            "--jepa-hidden", "0", "--jepa-sigreg-weight", "0.1",
        ],
    },
    "latent_perm": {
        "family": "lm_jepa_control",
        "description": (
            "Permuted-target control: same head/params/loss profile with "
            "target row shifted to (b+1)%B"),
        "trainer_jepa_mode": "perm",
        "variant": "latent_perm",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "hidden_arg": 0,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": P15_HEAD_PARAMS,
        "expected_total_trainable_params": P15_LATENT_TOTAL_PARAMS,
        "head_overhead_pct": HEAD_OVERHEAD_PCT,
        "jepa_cli_args": [
            "--jepa-mode", "perm", "--jepa-weight", "1.0",
            "--jepa-hidden", "0", "--jepa-sigreg-weight", "0.1",
        ],
    },
}

CONSUMED_EVIDENCE = {
    "jepa_skill_harness_splits": {
        "items": ["E1-E14", "legacy Round5 eval"],
        "split_seeds": "20261225-20261237 and legacy split seed 17",
        "status": "consumed; never rerun as new evidence",
    },
    "jepa_skill_model_seeds": {
        "range": [0, 69],
        "status": "consumed across pre-applied R12-R16 and applied R1-R18",
    },
    "lm_architecture_seeds": {
        "ranges": [[20261221, 20261237]],
        "note": (
            "20261226 modern screen; 20261227-29 modern+muon confirmation; "
            "architecture screen seeds in 20261221-20261237 range"),
        "status": "consumed for those comparisons; do not reuse",
    },
    "retired_mechanisms": [
        "same-step dense-teacher hidden MSE",
        "R15 OLR",
        "R16 soft-outcome top-k",
        "R17 EMA multi-target/shuffled",
        "R18 FSV gold/masked teacher",
        "looped transformer",
        "TTT residual as primary",
        "dense retrieval JEPA reranker",
    ],
    "frozen_eval_e0": {
        "description": "standard eval_pretrain.py --windows 64 on shard 1",
        "shard_sha256": EXPECTED_SHARD_SHA256,
        "status": (
            "not a consumed JEPA split; standard held-out validation, used as "
            "paired co-metric with fresh seeds; not tuned post hoc"),
    },
    "reserved_stage1_seeds": list(RESERVED_STAGE1_SEEDS),
}

SEED_FRESHNESS_SPEC = {
    "required_seeds": list(EXPECTED_SEEDS),
    "reserved_stage1_seeds": list(RESERVED_STAGE1_SEEDS),
    "forbidden_consumed_seed_ranges": [[0, 69], [20261221, 20261237]],
    "scan_roots": [
        "main_repo_tracked_and_untracked",
        "all_git_worktrees_tracked_and_untracked",
        "scan_roots_and_temp_text_files",
        "git_history_all_refs",
    ],
    "allowlist_paths": [
        "docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md",
        "docs/JEPA_ROUND19_STAGE0_PREREG.md",
        "research/jepa_round19_stage0_config.json",
        "research/jepa_round19_stage0_schema.py",
        "research/jepa_round19_stage0_runner.py",
        "research/jepa_round19_stage0_aggregate.py",
        "research/build_jepa_lm_slices.py",
        "research/jepa_newdirection_slices_manifest.json",
        "tests/test_jepa_lm.py",
        "tests/test_jepa_newdirection_contracts.py",
    ],
    "note": (
        "The design proposal/prereg/config/tests of this very Round19 branch "
        "declare the seeds by design and are allowlisted; any occurrence "
        "outside the allowlist in main, any worktree/untracked text file or "
        "git history fails closed."),
}

SOURCE_PIN_FILES = (
    "src/atomzero/__init__.py",
    "src/atomzero/transformer.py",
    "src/atomzero/jepa.py",
    "src/atomzero/jepa_lm.py",
    "src/atomzero/muon.py",
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/ttt_memory.py",
    "research/__init__.py",
    "research/train_dense_lm.py",
    "research/eval_pretrain.py",
    "research/eval_lm_jepa.py",
    "research/adapter_runtime.py",
    "research/build_jepa_lm_slices.py",
    "research/jepa_round19_stage0_runner.py",
    "research/jepa_round19_stage0_aggregate.py",
    "research/jepa_newdirection_slices_preview.json",
    "research/jepa_newdirection_slices_manifest.json",
)

ALLOWED_DECISION_KEYS = {
    "thresholds", "all_runs_required", "run_order", "verdicts",
    "no_claim",
}

EXPECTED_TOP_KEYS = {
    "schema_version", "harness", "round", "stage", "name", "created_utc",
    "status", "base_commit", "design_proposal", "design_proposal_sha256",
    "purpose", "no_claim", "seeds", "arms", "model", "recipe", "eval",
    "corpus", "decision", "gate_rule", "runner", "budget",
    "consumed_evidence", "seed_freshness", "source_pins",
}

EXPECTED_ARM_KEYS = {
    "family", "description", "trainer_jepa_mode", "variant", "jepa_weight",
    "sigreg_weight", "hidden_arg", "expected_trunk_params",
    "expected_head_params", "expected_total_trainable_params",
    "head_overhead_pct", "jepa_cli_args",
}

EXPECTED_RUNNER_KEYS = {
    "workspace", "artifacts_root", "download_chunk_bytes",
    "download_attempts_per_chunk", "eval_attempts", "require_cuda",
    "ascii_logs", "seed_scan_roots", "train_retries_after_failure",
}
EXPECTED_BUDGET_KEYS = {
    "gpu", "model", "tokens_per_run", "runs", "est_wall_hours",
    "cost_usd", "ttl",
}


# ---------------------------------------------------------------------------
# Strict JSON / hashing helpers
# ---------------------------------------------------------------------------
def _reject_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _reject_constant(token):
    raise ValueError(f"non-finite JSON constant: {token}")


def strict_json_loads(data, label: str = "json"):
    if isinstance(data, (bytes, bytearray)):
        try:
            text = bytes(data).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"{label}: invalid UTF-8: {exc}") from exc
    elif isinstance(data, str):
        text = data
    else:
        raise ValueError(f"{label}: expected str or bytes")
    try:
        return json.loads(
            text, object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant)
    except ValueError as exc:
        raise ValueError(f"{label}: invalid JSON: {exc}") from exc


def load_json_strict(path: Path, label: str | None = None):
    path = Path(path)
    label = label or str(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"{label}: cannot read file: {exc}") from exc
    return strict_json_loads(raw, label)


def load_config_file(path: Path) -> tuple[dict | None, str | None]:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        return None, f"config unreadable: {exc}"
    try:
        obj = strict_json_loads(raw, "config")
    except ValueError as exc:
        return None, str(exc)
    if not isinstance(obj, dict):
        return None, "config is not an object"
    return obj, None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lf_normalized_sha256(data: bytes) -> str:
    return hashlib.sha256(
        bytes(data).replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()


def canonical_json_sha256(obj) -> str:
    data = json.dumps(
        obj, ensure_ascii=True, sort_keys=True,
        separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def strict_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_hex64(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def is_forbidden_consumed_seed(seed: int) -> bool:
    if not strict_int(seed):
        return True
    return (0 <= seed <= 69) or (20261221 <= seed <= 20261237)


# ---------------------------------------------------------------------------
# JEPA config mirror (must match research/train_dense_lm.resolve_jepa_config)
# ---------------------------------------------------------------------------
def _head_param_count(dim: int, hidden: int) -> int:
    return (4 * dim) + (2 * dim * hidden + hidden) + (
        hidden * hidden + hidden) + (hidden * dim + dim)


def build_expected_jepa_config(mode: str, dim: int, hidden_arg: int,
                               weight: float, beta: float, seed: int,
                               warmup: int) -> dict | None:
    """Expected ``jepa_config`` payload for a non-none mode (schema mirror)."""
    if mode == "none":
        return None
    mode_map = {
        "nextlat": "latent_dyn",
        "nextlat_sigreg": "latent_dyn_sigreg",
        "perm": "latent_perm",
        "sigreg_only": "sigreg_only",
    }
    if mode not in mode_map:
        return None
    variant = mode_map[mode]
    head_enabled = mode != "sigreg_only"
    if head_enabled:
        resolved_hidden = (dim // 4) if hidden_arg == 0 else hidden_arg
        head = {"dim": int(dim), "hidden": int(resolved_hidden),
                "params": int(_head_param_count(dim, resolved_hidden))}
        head_init_seed = int(seed) + 1_000_003
        head_optimizer = {
            "name": "AdamW",
            "lr": 0.0006,
            "betas": [0.9, 0.95],
            "eps": 1e-8,
            "weight_decay": 0.1,
            "schedule": (
                "lr_at(step,total_steps,6e-4,warmup): same warmup+cosine "
                "shape as trunk"),
            "warmup": int(warmup),
            "param_count": int(head["params"]),
            "group_count": 1,
            "excluded_from_muon": True,
            "grad_clip_norm": 1.0,
            "head_params_excluded_from_trunk_optimizer": True,
        }
    else:
        head = None
        head_init_seed = None
        head_optimizer = None
    sigreg_applies = mode in ("nextlat_sigreg", "sigreg_only")
    sigreg = None
    if sigreg_applies:
        sigreg = {
            "function": "atomzero.jepa.sigreg",
            "directions": 256,
            "direction_seed": 0,
            "knots": 17,
            "t_max": 3.0,
            "input": ("pred_valid" if mode == "nextlat_sigreg"
                      else "h_valid"),
        }
    latent_applies = mode in ("nextlat", "nextlat_sigreg", "perm")
    if mode == "nextlat_sigreg":
        objective = (
            "CE + lambda_latent * L_latent + beta * SIGReg(pred_valid)")
    elif mode == "perm":
        objective = (
            "CE + lambda_latent * L_latent (permuted batch-row target)")
    elif mode == "nextlat":
        objective = "CE + lambda_latent * L_latent"
    else:
        objective = "CE + beta * SIGReg(h_valid)"
    return {
        "schema": "atomzero.jepa_lm.config.v1",
        "mode": mode,
        "variant": variant,
        "jepa_weight": float(weight),
        "jepa_weight_applies": bool(latent_applies),
        "sigreg_weight": float(beta),
        "sigreg_applies": bool(sigreg_applies),
        "head_enabled": bool(head_enabled),
        "head": head,
        "head_init_seed": head_init_seed,
        "head_init": (
            "normal(0,0.02) Linear weights, zero bias, LayerNorm affine "
            "weight=1/bias=0; separate torch.Generator; global RNG "
            "preserved"),
        "head_optimizer": head_optimizer,
        "sigreg": sigreg,
        "eos_id": 2,
        "valid_mask": (
            "exclude t == T-1 and transitions where current or next token "
            "== END_ID(2)"),
        "sigreg_only_valid_mask": (
            "h_t at valid transition positions (t<T-1, current!=EOS, "
            "next!=EOS) flattened (N_valid, d)"
            if mode == "sigreg_only" else None),
        "perm_target": (
            "h_{t+1} of batch row (b+1)%B; valid mask from row b"
            if mode == "perm" else None),
        "stop_gradient": True,
        "objective": objective,
    }


def arm_spec(arm: str) -> dict:
    if arm not in ARM_SPECS:
        raise ValueError(f"unknown arm {arm!r}")
    spec = ARM_SPECS[arm]
    return {k: (list(v) if isinstance(v, list) else v)
            for k, v in spec.items()}


def arm_jepa_config(arm: str, seed: int, cards=None) -> dict | None:
    spec = arm_spec(arm)
    return build_expected_jepa_config(
        spec["trainer_jepa_mode"], P15_MODEL["dim"], spec["hidden_arg"],
        spec["jepa_weight"], spec["sigreg_weight"], seed,
        P15_RECIPE["warmup"])


def run_id_for(arm: str, seed: int) -> str:
    return f"{arm}_s{int(seed)}"


def expected_run_order() -> list[str]:
    return [run_id_for(arm, seed) for seed in EXPECTED_SEEDS
            for arm in EXPECTED_ARMS]


def expected_trainer_flags(arm: str, seed: int) -> list[str]:
    """Exact non-path CLI flag list for one run (provenance/audit)."""
    spec = arm_spec(arm)
    r = P15_RECIPE
    flags = [
        "--dim", str(P15_MODEL["dim"]),
        "--layers", str(P15_MODEL["layers"]),
        "--heads", str(P15_MODEL["heads"]),
        "--ff", str(P15_MODEL["ff"]),
        "--seq", str(r["seq"]),
        "--batch", str(r["batch"]),
        "--grad-accum", str(r["grad_accum"]),
        "--steps", str(r["steps"]),
        "--lr", str(r["lr"]),
        "--warmup", str(r["warmup"]),
        "--seed", str(int(seed)),
        "--log-every", str(r["log_every"]),
        "--save-every", str(r["save_every"]),
        "--val-every", str(r["val_every"]),
        "--causal-sdpa",
    ]
    if not r["gradient_checkpointing"]:
        flags.append("--no-checkpoint")
    flags += [
        "--modern-block",
        "--optimizer", r["optimizer"],
        "--muon-lr", str(r["muon_lr"]),
        "--muon-momentum", str(r["muon_momentum"]),
        "--muon-ns-steps", str(r["muon_ns_steps"]),
        "--muon-wd", str(r["muon_wd"]),
        "--muon-scale", r["muon_scale"],
    ]
    flags += list(spec["jepa_cli_args"])
    return flags


def expected_eval_flags() -> list[str]:
    ev = EVAL_SPEC
    return [
        "--seq", str(ev["e0_seq"]),
        "--windows", str(ev["e0_windows"]),
        "--slices", ",".join(ev["stage0_slices"]),
        "--probe-windows", str(ev["probe_windows"]),
        "--rollout-max-len", str(ev["rollout_max_len"]),
        "--rollout-max-starts", str(ev["rollout_max_starts"]),
    ]


# ---------------------------------------------------------------------------
# Config validation
# ---------------------------------------------------------------------------
def validate_config(cfg: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    if set(cfg) != EXPECTED_TOP_KEYS:
        missing = sorted(EXPECTED_TOP_KEYS - set(cfg))
        extra = sorted(set(cfg) - EXPECTED_TOP_KEYS)
        problems.append(f"config top-level keys mismatch missing={missing} "
                        f"extra={extra}")
    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append("schema_version mismatch")
    for key, want in (
            ("harness", EXPECTED_HARNESS), ("round", EXPECTED_ROUND),
            ("stage", EXPECTED_STAGE), ("name", EXPECTED_NAME),
            ("base_commit", EXPECTED_BASE_COMMIT),
            ("design_proposal", EXPECTED_DESIGN_DOC)):
        if cfg.get(key) != want:
            problems.append(f"{key} {cfg.get(key)!r} != {want!r}")
    if cfg.get("status") != "PREREG_FROZEN_PENDING_AUDIT_LAUNCH":
        problems.append("status must be PREREG_FROZEN_PENDING_AUDIT_LAUNCH")
    for key in ("created_utc", "purpose", "no_claim", "design_proposal_sha256"):
        if not isinstance(cfg.get(key), str) or not cfg.get(key):
            problems.append(f"{key} missing/empty")
    if not is_hex64(cfg.get("design_proposal_sha256")):
        problems.append("design_proposal_sha256 must be 64 hex")
    if "not a" not in str(cfg.get("no_claim", "")).lower() and \
            "not a capability" not in str(cfg.get("no_claim", "")).lower():
        problems.append("no_claim must disclaim capability/release claims")

    if cfg.get("seeds") != list(EXPECTED_SEEDS):
        problems.append("seeds must equal [20261251, 20261252, 20261253]")
    seeds = cfg.get("seeds")
    if isinstance(seeds, list):
        for seed in seeds:
            if not strict_int(seed) or is_forbidden_consumed_seed(seed):
                problems.append(f"forbidden seed in config: {seed!r}")
            if seed in RESERVED_STAGE1_SEEDS:
                problems.append(f"reserved Stage1 seed in Stage0 config: {seed}")

    # Arms.
    arms = cfg.get("arms")
    if not isinstance(arms, dict) or set(arms) != set(EXPECTED_ARMS):
        problems.append(f"arms must be exactly {list(EXPECTED_ARMS)}")
    else:
        for arm in EXPECTED_ARMS:
            entry = arms.get(arm)
            spec = ARM_SPECS[arm]
            if not isinstance(entry, dict):
                problems.append(f"arm {arm} not object")
                continue
            if set(entry) != EXPECTED_ARM_KEYS:
                problems.append(
                    f"arm {arm} keys mismatch: {sorted(entry)}")
                continue
            for key, want in spec.items():
                if entry.get(key) != want:
                    problems.append(
                        f"arm {arm}.{key} {entry.get(key)!r} != {want!r}")
    if cfg.get("model") != P15_MODEL:
        problems.append("model must equal frozen P15 Modern+Muon config")
    if cfg.get("recipe") != P15_RECIPE:
        problems.append("recipe must equal frozen P15 Stage0 recipe")
    calc_tokens = (int(P15_RECIPE["steps"]) * int(P15_RECIPE["batch"])
                   * int(P15_RECIPE["grad_accum"]) * int(P15_RECIPE["seq"]))
    if calc_tokens != EXPECTED_TOKENS:
        # Internal schema sanity (should never trigger).
        problems.append("schema token arithmetic broken")
    tps = (int(P15_RECIPE["batch"]) * int(P15_RECIPE["grad_accum"])
           * int(P15_RECIPE["seq"]))
    if tps != EXPECTED_TOKENS_PER_STEP:
        problems.append("schema tokens_per_step arithmetic broken")

    if cfg.get("eval") != EVAL_SPEC:
        problems.append("eval must equal frozen Stage0 eval config")
    corpus = cfg.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("corpus missing")
    else:
        for key, want in CORPUS_SPEC.items():
            if corpus.get(key) != want:
                problems.append(
                    f"corpus.{key} {corpus.get(key)!r} != {want!r}")
    decision = cfg.get("decision")
    if not isinstance(decision, dict):
        problems.append("decision missing")
    else:
        if set(decision) != ALLOWED_DECISION_KEYS:
            problems.append(
                f"decision keys mismatch: {sorted(decision)}")
        if decision.get("thresholds") != THRESHOLDS:
            problems.append("decision.thresholds mismatch")
        if decision.get("all_runs_required") != EXPECTED_RUNS:
            problems.append("decision.all_runs_required mismatch")
        if decision.get("run_order") != expected_run_order():
            problems.append("decision.run_order mismatch")
        if decision.get("verdicts") != ["PASS", "NO-GO", "NO-DATA"]:
            problems.append("decision.verdicts mismatch")
        if not isinstance(decision.get("no_claim"), str) or \
                len(decision.get("no_claim", "")) < 20:
            problems.append("decision.no_claim missing")
    if cfg.get("gate_rule") != expected_gate_rule(cfg):
        problems.append("gate_rule must equal frozen Stage0 gate rule")
    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner missing")
    else:
        if set(runner) != EXPECTED_RUNNER_KEYS:
            problems.append(f"runner keys mismatch: {sorted(runner)}")
        if not isinstance(runner.get("workspace"), str) or \
                not runner.get("workspace"):
            problems.append("runner.workspace missing")
        if runner.get("artifacts_root") != "artifacts/jepa_round19_stage0":
            problems.append("runner.artifacts_root mismatch")
        for key, want in (
                ("download_chunk_bytes", 67108864),
                ("download_attempts_per_chunk", 8),
                ("eval_attempts", 1),
                ("require_cuda", True),
                ("ascii_logs", True),
                ("train_retries_after_failure", 0)):
            if runner.get(key) != want:
                problems.append(f"runner.{key} mismatch")
        if runner.get("seed_scan_roots") != SEED_FRESHNESS_SPEC["scan_roots"]:
            problems.append("runner.seed_scan_roots mismatch")
    budget = cfg.get("budget")
    if not isinstance(budget, dict) or set(budget) != EXPECTED_BUDGET_KEYS:
        problems.append("budget missing or keys mismatch")
    if cfg.get("consumed_evidence") != CONSUMED_EVIDENCE:
        problems.append("consumed_evidence must match frozen registry")
    if cfg.get("seed_freshness") != SEED_FRESHNESS_SPEC:
        problems.append("seed_freshness must match frozen specification")

    pins = cfg.get("source_pins")
    if not isinstance(pins, dict):
        problems.append("source_pins missing")
    else:
        if set(pins) != set(SOURCE_PIN_FILES):
            problems.append(
                f"source_pins paths mismatch: {sorted(pins)}")
        for rel, sha in pins.items():
            if not is_hex64(sha):
                problems.append(f"source_pins[{rel}] not 64-hex")
    return problems


def expected_gate_rule(cfg) -> dict:
    """Frozen Stage 0 decision rule (kept explicit and auditable)."""
    t = THRESHOLDS
    return {
        "all_runs_required": EXPECTED_RUNS,
        "arms": list(EXPECTED_ARMS),
        "seeds": list(EXPECTED_SEEDS),
        "thresholds": dict(t),
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
        "S0_G0_integrity": (
            "9/9 runs complete 1526 steps / 50,003,968 tokens; finite "
            "losses; exact configs/params/trunk-hash/per-seed-init "
            "equality/data-order equality; D0 slice SHA match; no "
            "D0/confirmation overlap; no forbidden seeds; seed scan ok"),
        "S0_G1_mechanics_health": (
            "primary latent_dyn all 3 seeds: head params == 121920; "
            "trunk == 13791401; T4 probe on the fixed first 8 E0 "
            "windows: predicted and target latents "
            "effective_rank >= 3.0 and energy_fraction >= 0.05; "
            "prediction gain over copy baseline >= 0.10; CE finite; "
            "base final D0 NLL < 6.0 nats"),
        "S0_G2_directional_signal": (
            "paired mean over 3 seeds delta_D0 = NLL_latent_dyn(D0) - "
            "NLL_base(D0) <= -0.005 nats; >= 2/3 per-seed deltas < 0; "
            "mean latent_dyn D0 NLL < mean latent_perm D0 NLL with "
            ">= 2/3 paired deltas (latent_dyn - latent_perm) < 0"),
        "boundary_semantics": (
            "threshold comparisons apply +1e-12 tolerance in the pass "
            "direction for <= / >= bounds (delta <= -0.005 + 1e-12; "
            "effective_rank >= 3.0 - 1e-12; energy_fraction >= 0.05 - "
            "1e-12; prediction_gain >= 0.10 - 1e-12); per-seed deltas < 0 "
            "and base D0 NLL < 6.0 remain strict"),
        "verdict_rule": (
            "NO-DATA on any config/artifact/G0 integrity failure; else "
            "PASS iff S0-G1 and S0-G2 all true; else NO-GO"),
    }


def frozen_config_problems(cfg: dict, raw_bytes: bytes) -> list[str]:
    problems: list[str] = []
    raw_sha = sha256_bytes(raw_bytes)
    lf_sha = lf_normalized_sha256(raw_bytes)
    canon_sha = canonical_json_sha256(cfg) if isinstance(cfg, dict) else None
    if EXPECTED_CONFIG_SHA256.startswith("PLACEHOLDER"):
        problems.append("schema EXPECTED_CONFIG_SHA256 not frozen")
    elif raw_sha != EXPECTED_CONFIG_SHA256:
        problems.append(
            f"config raw sha256 {raw_sha} != pinned "
            f"{EXPECTED_CONFIG_SHA256}")
    if EXPECTED_CONFIG_SHA256_LF.startswith("PLACEHOLDER"):
        problems.append("schema EXPECTED_CONFIG_SHA256_LF not frozen")
    elif lf_sha != EXPECTED_CONFIG_SHA256_LF:
        problems.append(
            f"config lf sha256 {lf_sha} != pinned "
            f"{EXPECTED_CONFIG_SHA256_LF}")
    if EXPECTED_CONFIG_CANONICAL_SHA256.startswith("PLACEHOLDER"):
        problems.append("schema EXPECTED_CONFIG_CANONICAL_SHA256 not frozen")
    elif canon_sha != EXPECTED_CONFIG_CANONICAL_SHA256:
        problems.append(
            f"config canonical sha256 {canon_sha} != pinned "
            f"{EXPECTED_CONFIG_CANONICAL_SHA256}")
    return problems


def verify_source_pins(cfg: dict, root: Path) -> list[str]:
    problems: list[str] = []
    pins = cfg.get("source_pins") if isinstance(cfg, dict) else None
    if not isinstance(pins, dict):
        return ["source_pins missing"]
    for rel in SOURCE_PIN_FILES:
        want = pins.get(rel)
        path = Path(root) / rel
        if not is_hex64(want):
            problems.append(f"source_pin missing/invalid for {rel}")
            continue
        if not path.is_file():
            problems.append(f"pinned source missing: {rel}")
            continue
        actual = sha256_file(path)
        if actual != want:
            problems.append(
                f"pinned source sha256 mismatch for {rel}: {actual} != "
                f"{want}")
    return problems


# ---------------------------------------------------------------------------
# Seed scan / eval / artifact validation
# ---------------------------------------------------------------------------
SEED_SCAN_SCHEMA = "atomzero.jepa_round19.seed_scan.v1"
EVAL_SCHEMA = "atomzero.jepa_lm.eval.v1"
PROBE_SCHEMA = "atomzero.jepa_lm.probe.v1"
ROLLOUT_SCHEMA = "atomzero.jepa_lm.rollout.v1"
RUN_SCHEMA = "atomzero.jepa_round19.run.v1"


def validate_seed_scan(scan: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(scan, dict):
        return ["seed scan is not an object"]
    if scan.get("schema") != SEED_SCAN_SCHEMA:
        problems.append("seed scan schema mismatch")
    if scan.get("harness") != EXPECTED_HARNESS:
        problems.append("seed scan harness mismatch")
    if not isinstance(scan.get("created_utc"), str) or \
            not scan.get("created_utc"):
        problems.append("seed scan created_utc missing")
    if scan.get("ok") is not True:
        problems.append("seed scan ok is not true")
    if scan.get("required_seeds") != list(EXPECTED_SEEDS):
        problems.append("seed scan required_seeds mismatch")
    if scan.get("reserved_stage1_seeds") != list(RESERVED_STAGE1_SEEDS):
        problems.append("seed scan reserved_stage1_seeds mismatch")
    expected_tokens = [
        str(s) for s in list(EXPECTED_SEEDS) + list(RESERVED_STAGE1_SEEDS)]
    if scan.get("scanned_tokens") != expected_tokens:
        problems.append("seed scan scanned_tokens mismatch")
    if scan.get("errors") != []:
        problems.append("seed scan errors not empty")
    forbidden_hits = scan.get("forbidden_hits")
    if not isinstance(forbidden_hits, list):
        problems.append("seed scan forbidden_hits missing")
    elif forbidden_hits:
        problems.append(
            f"seed scan has {len(forbidden_hits)} forbidden hits")
    allow_hits = scan.get("allowlisted_hits")
    if not isinstance(allow_hits, list):
        problems.append("seed scan allowlisted_hits missing")
    allow_count = scan.get("allowlisted_hit_count")
    if not strict_int(allow_count) or allow_count < 0:
        problems.append("seed scan allowlisted_hit_count invalid")
    elif isinstance(allow_hits, list) and allow_count < len(allow_hits):
        problems.append("seed scan allowlisted_hit_count below hits list")
    coverage = scan.get("coverage")
    if not isinstance(coverage, dict):
        problems.append("seed scan coverage missing")
    else:
        if coverage.get("main_repo_scanned") is not True:
            problems.append("seed scan did not scan main repo")
        if coverage.get("all_worktrees_scanned") is not True:
            problems.append("seed scan did not scan all worktrees")
        if coverage.get("git_history_checked") is not True:
            problems.append("seed scan did not check git history")
        if coverage.get("temp_top_level_scanned") is not True:
            problems.append("seed scan did not scan temp top level")
        wt = coverage.get("worktrees_scanned")
        if not strict_int(wt) or wt < 1:
            problems.append("seed scan worktrees_scanned invalid")
    allow = scan.get("allowlist_paths")
    if allow != SEED_FRESHNESS_SPEC["allowlist_paths"]:
        problems.append("seed scan allowlist mismatch")
    roots = scan.get("scanned_roots")
    roots_hash = scan.get("scanned_roots_sha256")
    if not isinstance(roots, list) or not roots or \
            not all(isinstance(r, str) and r for r in roots):
        problems.append("seed scan scanned_roots invalid")
    elif not is_hex64(roots_hash) or \
            roots_hash != canonical_json_sha256(roots):
        problems.append("seed scan scanned_roots_sha256 mismatch")
    return problems


def _validate_collapse(obj, label: str, expected_samples: int,
                       expected_dim: int) -> list[str]:
    problems: list[str] = []
    if not isinstance(obj, dict):
        return [f"{label} missing"]
    if obj.get("samples") != expected_samples:
        problems.append(
            f"{label}.samples {obj.get('samples')!r} != {expected_samples}")
    if obj.get("dim") != expected_dim:
        problems.append(f"{label}.dim {obj.get('dim')!r} != {expected_dim}")
    for key in ("effective_rank", "energy_fraction", "mean_cosine"):
        if not finite_number(obj.get(key)):
            problems.append(f"{label}.{key} not finite")
    er = obj.get("effective_rank")
    if finite_number(er) and float(er) < 0:
        problems.append(f"{label}.effective_rank negative")
    ef = obj.get("energy_fraction")
    if finite_number(ef) and not (0.0 <= float(ef) <= 1.0 + 1e-9):
        problems.append(f"{label}.energy_fraction out of [0,1]")
    return problems


def _all_finite_tree(obj) -> bool:
    if isinstance(obj, dict):
        return all(_all_finite_tree(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_all_finite_tree(v) for v in obj)
    if isinstance(obj, float):
        return math.isfinite(obj)
    return True


def validate_probe(probe: dict, arm: str, seed: int,
                   expected_head_params: int) -> list[str]:
    problems: list[str] = []
    if not isinstance(probe, dict):
        return ["probes missing for latent arm"]
    if probe.get("schema") != PROBE_SCHEMA:
        problems.append("probe schema mismatch")
    if probe.get("probe_name") != "fixed_first_8_e0_windows":
        problems.append("probe_name mismatch")
    if probe.get("probe_windows") != EVAL_SPEC["probe_windows"]:
        problems.append("probe_windows mismatch")
    if probe.get("windows") != EVAL_SPEC["probe_windows"]:
        problems.append("probe windows mismatch")
    if probe.get("n_windows") != EVAL_SPEC["probe_windows"]:
        problems.append("probe n_windows mismatch")
    if probe.get("seq") != EXPECTED_SEQ:
        problems.append("probe seq mismatch")
    if probe.get("eos_id") != 2:
        problems.append("probe eos_id mismatch")
    if probe.get("head_params") != expected_head_params:
        problems.append("probe head_params mismatch")
    expected_variant = arm_spec(arm)["variant"]
    if probe.get("jepa_variant") != expected_variant:
        problems.append("probe jepa_variant mismatch")
    valid = probe.get("valid_transitions")
    if not strict_int(valid) or valid <= 0:
        problems.append("probe valid_transitions invalid")
    if not finite_number(probe.get("latent_loss")) or \
            float(probe["latent_loss"]) < 0:
        problems.append("probe latent_loss invalid")
    if not finite_number(probe.get("copy_loss")) or \
            float(probe["copy_loss"]) <= 0:
        problems.append("probe copy_loss invalid")
    if not finite_number(probe.get("prediction_gain")):
        problems.append("probe prediction_gain not finite")
    if (finite_number(probe.get("latent_loss"))
            and finite_number(probe.get("copy_loss"))
            and finite_number(probe.get("prediction_gain"))
            and float(probe["copy_loss"]) > 0):
        gain = 1.0 - float(probe["latent_loss"]) / float(probe["copy_loss"])
        if abs(float(probe["prediction_gain"]) - gain) > 1e-9:
            problems.append("probe prediction_gain inconsistent")
    if not is_hex64(probe.get("window_token_sha256")):
        problems.append("probe window_token_sha256 invalid")
    dim = P15_MODEL["dim"]
    if strict_int(valid) and valid > 0:
        problems.extend(_validate_collapse(
            probe.get("pred"), "probe.pred", int(valid), dim))
        problems.extend(_validate_collapse(
            probe.get("target"), "probe.target", int(valid), dim))
        for name, obj in (("pred", probe.get("pred")),
                          ("target", probe.get("target"))):
            if isinstance(obj, dict):
                for src, dst in (("effective_rank", "effective_rank"),
                                 ("energy_fraction", "energy_fraction"),
                                 ("mean_cosine", "mean_cosine"),
                                 ("samples", "samples"), ("dim", "dim")):
                    flat_key = f"{name}_{dst}"
                    if probe.get(flat_key) != obj.get(src):
                        problems.append(
                            f"probe.{flat_key} != probe.{name}.{src}")
        for key in ("per_dim_mse", "per_dim_cosine"):
            vals = probe.get(key)
            if not isinstance(vals, list) or len(vals) != dim or \
                    not all(finite_number(v) for v in vals):
                problems.append(f"probe.{key} invalid")
        for key in ("per_position_latent_error",
                    "per_position_copy_error"):
            vals = probe.get(key)
            if not isinstance(vals, list) or len(vals) != EXPECTED_SEQ - 1 \
                    or not all(finite_number(v) for v in vals):
                problems.append(f"probe.{key} invalid")
        counts = probe.get("per_position_valid_count")
        if not isinstance(counts, list) or \
                len(counts) != EXPECTED_SEQ - 1 or \
                not all(strict_int(v) and v >= 0 for v in counts):
            problems.append("probe.per_position_valid_count invalid")
        elif 0 <= valid and sum(counts) != valid:
            problems.append("probe per-position valid count sum mismatch")
    rollout = probe.get("rollout")
    if rollout is not None:
        if not isinstance(rollout, dict) or \
                rollout.get("schema") != ROLLOUT_SCHEMA:
            problems.append("probe rollout schema mismatch")
        else:
            if rollout.get("max_len") != EVAL_SPEC["rollout_max_len"]:
                problems.append("probe rollout max_len mismatch")
            ns = rollout.get("n_starts")
            if not strict_int(ns) or ns < 0:
                problems.append("probe rollout n_starts invalid")
            for key in ("actual_token", "self_sampled"):
                entry = rollout.get(key)
                if not isinstance(entry, dict):
                    problems.append(f"probe rollout {key} missing")
                    continue
                if "mean_accepted_by_max_len" not in entry:
                    problems.append(
                        f"probe rollout {key} mean_accepted_by_max_len "
                        "missing")
                else:
                    vals = entry["mean_accepted_by_max_len"]
                    if ns == 0:
                        if vals is not None:
                            problems.append(
                                f"probe rollout {key} expected null")
                    elif not isinstance(vals, list) or \
                            len(vals) != EVAL_SPEC["rollout_max_len"] or \
                            not all(finite_number(v) for v in vals):
                        problems.append(
                            f"probe rollout {key} values invalid")
                if ns and not finite_number(entry.get("mean_accepted")):
                    problems.append(
                        f"probe rollout {key} mean_accepted invalid")
                if ns and not finite_number(entry.get("acceptance_rate")):
                    problems.append(
                        f"probe rollout {key} acceptance_rate invalid")
    if not _all_finite_tree(probe):
        problems.append("probe contains non-finite values")
    return problems


def validate_eval_report(report: dict, arm: str, seed: int, cfg: dict,
                         *, checkpoint_sha256: str | None = None
                         ) -> list[str]:
    problems: list[str] = []
    if not isinstance(report, dict):
        return ["eval report is not an object"]
    if report.get("schema") != EVAL_SCHEMA:
        problems.append("eval schema mismatch")
    if report.get("harness") != "jepa_round19":
        problems.append("eval harness mismatch")
    if report.get("ok") is not True:
        problems.append("eval ok is not true")
    if report.get("problems") != []:
        problems.append("eval problems not empty")
    spec = arm_spec(arm)
    expected_ckpt_sha = report.get("checkpoint_model_pt_sha256")
    if not is_hex64(expected_ckpt_sha):
        problems.append("eval checkpoint_model_pt_sha256 invalid")
    if checkpoint_sha256 is not None and expected_ckpt_sha != checkpoint_sha256:
        problems.append("eval checkpoint sha256 != actual checkpoint file")
    if report.get("checkpoint_sha256") != expected_ckpt_sha:
        problems.append("eval checkpoint_sha256 alias mismatch")
    config = report.get("checkpoint_config")
    if config != P15_MODEL:
        problems.append("eval checkpoint_config != frozen P15 model")
    if report.get("config") != P15_MODEL:
        problems.append("eval config != frozen P15 model")
    config_sha = canonical_json_sha256(P15_MODEL)
    if report.get("checkpoint_config_sha256") != config_sha or \
            report.get("config_sha256") != config_sha:
        problems.append("eval config_sha256 mismatch")
    if report.get("checkpoint_step") != EXPECTED_STEPS or \
            report.get("step") != EXPECTED_STEPS:
        problems.append("eval checkpoint step != 1526")
    if report.get("checkpoint_seen") != EXPECTED_TOKENS or \
            report.get("seen") != EXPECTED_TOKENS:
        problems.append("eval checkpoint seen != 50003968")
    if report.get("trunk_params") != spec["expected_trunk_params"] or \
            report.get("params") != spec["expected_trunk_params"]:
        problems.append("eval trunk params mismatch")
    if report.get("head_params") != spec["expected_head_params"]:
        problems.append("eval head params mismatch")
    if report.get("total_trainable_params") != \
            spec["expected_total_trainable_params"]:
        problems.append("eval total_trainable_params mismatch")
    if not is_hex64(report.get("trunk_state_sha256")):
        problems.append("eval trunk_state_sha256 invalid")
    expected_jepa = arm_jepa_config(arm, seed)
    if arm == "base":
        if report.get("jepa_config") is not None:
            problems.append("base eval jepa_config must be None")
        if report.get("jepa_head_present") is not False:
            problems.append("base eval jepa_head_present must be False")
    else:
        if report.get("jepa_config") != expected_jepa:
            problems.append("eval jepa_config != expected arm config")
        if report.get("jepa_head_present") is not True:
            problems.append("latent eval jepa_head_present must be True")
    # Corpus/tokenizer/manifest.
    corpus = report.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("eval corpus missing")
    else:
        for key, want in (
                ("bytes", EXPECTED_SHARD_BYTES),
                ("tokens", EXPECTED_SHARD_TOKENS),
                ("sha256", EXPECTED_SHARD_SHA256),
                ("windows", EVAL_SPEC["e0_windows"]),
                ("seq", EVAL_SPEC["e0_seq"])):
            if corpus.get(key) != want:
                problems.append(f"eval corpus.{key} mismatch")
        if not is_hex64(corpus.get("e0_windows_sha256")):
            problems.append("eval corpus.e0_windows_sha256 invalid")
    tokenizer = report.get("tokenizer")
    if not isinstance(tokenizer, dict):
        problems.append("eval tokenizer missing")
    else:
        if tokenizer.get("sha256") != EXPECTED_TOKENIZER_SHA256:
            problems.append("eval tokenizer sha256 mismatch")
        if tokenizer.get("bytes") != EXPECTED_TOKENIZER_BYTES:
            problems.append("eval tokenizer bytes mismatch")
    manifest = report.get("manifest")
    if not isinstance(manifest, dict):
        problems.append("eval manifest missing")
    else:
        if manifest.get("sha256") != EXPECTED_SLICE_MANIFEST_SHA256:
            problems.append("eval manifest sha256 != pinned manifest")
        if manifest.get("status") != "frozen":
            problems.append("eval manifest status != frozen")
        if manifest.get("schema") != (
                "atomzero.jepa_newdirection.slices.manifest.v1"):
            problems.append("eval manifest schema mismatch")
    if report.get("manifest_sha256") != EXPECTED_SLICE_MANIFEST_SHA256:
        problems.append("eval manifest_sha256 != pinned manifest")
    # Stage 0 uses D0 only; fresh slices must not be scored.
    if report.get("slices_requested") != list(EVAL_SPEC["stage0_slices"]):
        problems.append("eval slices_requested must be [dev_fineweb]")
    slice_results = report.get("slice_results")
    if not isinstance(slice_results, dict) or \
            set(slice_results) != {EXPECTED_D0_NAME}:
        problems.append("eval slice_results must contain only dev_fineweb")
        slice_results = slice_results if isinstance(slice_results, dict) else {}
    d0 = slice_results.get(EXPECTED_D0_NAME)
    if not isinstance(d0, dict):
        problems.append("eval dev_d0 missing")
    else:
        for key, want in (
                ("name", EXPECTED_D0_NAME),
                ("role", "stage0_local_pilot_only"),
                ("domain", "fineweb_edu"),
                ("token_start", EXPECTED_D0_TOKEN_START),
                ("token_end_exclusive", EXPECTED_D0_TOKEN_END),
                ("byte_start", EXPECTED_D0_BYTE_START),
                ("byte_end_inclusive", EXPECTED_D0_BYTE_END),
                ("bytes", EXPECTED_D0_BYTES),
                ("sha256", EXPECTED_D0_SHA256),
                ("verified_sha256", EXPECTED_D0_SHA256),
                ("verified", True),
                ("tokens", EXPECTED_SLICE_TOKENS),
                ("windows", EVAL_SPEC["e0_windows"]),
                ("seq", EVAL_SPEC["e0_seq"])):
            if d0.get(key) != want:
                problems.append(f"eval dev_d0.{key} mismatch")
        for key in ("loss", "ppl", "bpb"):
            if not finite_number(d0.get(key)):
                problems.append(f"eval dev_d0.{key} not finite")
        if not is_hex64(d0.get("windows_sha256")):
            problems.append("eval dev_d0.windows_sha256 invalid")
    if report.get("dev_d0") != d0:
        problems.append("eval dev_d0 alias mismatch")
    if report.get("slices") != slice_results:
        problems.append("eval slices alias mismatch")
    if report.get("fresh_domains") != {}:
        problems.append("eval fresh_domains must be empty in Stage0")
    if report.get("fresh_macro") is not None:
        problems.append("eval fresh_macro must be null in Stage0")
    e0 = report.get("e0")
    if not isinstance(e0, dict):
        problems.append("eval e0 missing")
    else:
        for key in ("loss", "ppl", "bpb"):
            if not finite_number(e0.get(key)):
                problems.append(f"eval e0.{key} not finite")
        if e0.get("tokens") != EXPECTED_SLICE_TOKENS:
            problems.append("eval e0.tokens mismatch")
        if e0.get("windows") != EVAL_SPEC["e0_windows"] or \
                e0.get("seq") != EVAL_SPEC["e0_seq"]:
            problems.append("eval e0 windows/seq mismatch")
        if e0.get("params") != spec["expected_trunk_params"]:
            problems.append("eval e0.params mismatch")
        if not is_hex64(e0.get("windows_sha256")):
            problems.append("eval e0.windows_sha256 invalid")
        if not strict_int(e0.get("decoded_bytes")) or \
                e0.get("decoded_bytes") <= 0:
            problems.append("eval e0.decoded_bytes invalid")
    # Probe policy.
    if arm == "base":
        if report.get("probes") is not None or \
                report.get("probe_status") != "skipped_no_jepa_head":
            problems.append("base eval must skip probes with no head")
    else:
        if report.get("probe_status") != "ok":
            problems.append("latent eval probe_status != ok")
        problems.extend(validate_probe(
            report.get("probes"), arm, seed,
            spec["expected_head_params"]))
        probe = report.get("probes")
        if isinstance(probe, dict) and isinstance(e0, dict):
            # Probe uses fixed first 8 E0 windows; both window hashes are
            # recorded so aggregate can check cross-arm identity.
            if not is_hex64(probe.get("window_token_sha256")):
                problems.append("probe window hash invalid")
    if not _all_finite_tree(report):
        problems.append("eval report contains non-finite values")
    return problems


def expected_run_record_schema_fields() -> set[str]:
    return {
        "schema", "harness", "round", "stage", "name", "run_id", "arm",
        "seed", "order_index", "config_sha256", "config_sha256_lf",
        "config_canonical_sha256", "slice_manifest_sha256",
        "corpus_sha256", "tokenizer_sha256", "model_config", "trainer_flags",
        "trainer_jepa_mode", "variant", "expected_trunk_params",
        "expected_head_params", "expected_total_trainable_params",
        "trunk_params", "head_params", "total_trainable_params",
        "expected_params", "actual_params", "step", "tokens",
        "train_log_final_row", "train_log_sha256", "final_train_loss",
        "train_wall_seconds", "tok_s", "peak_memory_mib", "peak_rss_mb",
        "eval_loss", "e0_loss", "eval_dev_slice_sha256",
        "probe_summary", "checkpoint_file", "checkpoint_sha256",
        "checkpoint_size_bytes", "eval_json_sha256",
        "initial_trunk_hash", "final_trunk_hash", "trunk_state_sha256",
        "initial_trunk_hash_source", "payload_initial_trunk_hash",
        "payload_final_trunk_hash", "data_order_hash",
        "sampler_state_sha256", "data_order_replay", "isolated_load_ok",
        "jepa_head_loaded_ok", "jepa_payload_verified",
        "seed_scan_ok", "seed_scan_sha256", "status",
    }


RUN_REQUIRED_FIELDS = expected_run_record_schema_fields()


def validate_run_record(run: dict, arm: str, seed: int, cfg: dict,
                        eval_report: dict | None = None,
                        eval_json_sha256: str | None = None) -> list[str]:
    problems: list[str] = []
    if not isinstance(run, dict):
        return ["run.json is not an object"]
    if set(run) != RUN_REQUIRED_FIELDS:
        missing = sorted(RUN_REQUIRED_FIELDS - set(run))
        extra = sorted(set(run) - RUN_REQUIRED_FIELDS)
        problems.append(f"run.json keys mismatch missing={missing} "
                        f"extra={extra}")
    if run.get("schema") != RUN_SCHEMA:
        problems.append("run schema mismatch")
    for key, want in (
            ("harness", EXPECTED_HARNESS), ("round", EXPECTED_ROUND),
            ("stage", EXPECTED_STAGE), ("name", EXPECTED_NAME),
            ("arm", arm), ("seed", int(seed)),
            ("run_id", run_id_for(arm, seed))):
        if run.get(key) != want:
            problems.append(f"run.{key} {run.get(key)!r} != {want!r}")
    if run.get("order_index") != expected_run_order().index(
            run_id_for(arm, seed)):
        problems.append("run.order_index mismatch")
    for key, want in (
            ("config_sha256", EXPECTED_CONFIG_SHA256),
            ("config_sha256_lf", EXPECTED_CONFIG_SHA256_LF),
            ("config_canonical_sha256", EXPECTED_CONFIG_CANONICAL_SHA256),
            ("slice_manifest_sha256", EXPECTED_SLICE_MANIFEST_SHA256),
            ("corpus_sha256", EXPECTED_SHARD_SHA256),
            ("tokenizer_sha256", EXPECTED_TOKENIZER_SHA256)):
        if run.get(key) != want:
            problems.append(f"run.{key} mismatch")
    if run.get("model_config") != P15_MODEL:
        problems.append("run.model_config != frozen P15 model")
    if run.get("trainer_flags") != expected_trainer_flags(arm, seed):
        problems.append("run.trainer_flags != frozen exact flags")
    spec = arm_spec(arm)
    for key in ("trainer_jepa_mode", "variant"):
        if run.get(key) != spec[key]:
            problems.append(f"run.{key} mismatch")
    for key, want in (
            ("expected_trunk_params", spec["expected_trunk_params"]),
            ("expected_head_params", spec["expected_head_params"]),
            ("expected_total_trainable_params",
             spec["expected_total_trainable_params"]),
            ("trunk_params", spec["expected_trunk_params"]),
            ("head_params", spec["expected_head_params"]),
            ("total_trainable_params",
             spec["expected_total_trainable_params"])):
        if run.get(key) != want:
            problems.append(f"run.{key} {run.get(key)!r} != {want!r}")
    exp_params = {
        "trunk": spec["expected_trunk_params"],
        "head": spec["expected_head_params"],
        "total": spec["expected_total_trainable_params"],
    }
    if run.get("expected_params") != exp_params:
        problems.append("run.expected_params mismatch")
    if run.get("actual_params") != exp_params:
        problems.append("run.actual_params mismatch")
    if run.get("step") != EXPECTED_STEPS or run.get("tokens") != EXPECTED_TOKENS:
        problems.append("run step/tokens mismatch")
    row = run.get("train_log_final_row")
    if not isinstance(row, dict):
        problems.append("run.train_log_final_row missing")
    else:
        if row.get("step") != EXPECTED_STEPS or \
                row.get("tokens") != EXPECTED_TOKENS:
            problems.append("train_log_final_row step/tokens mismatch")
        for key in ("loss", "lr", "tok_s", "elapsed_s"):
            if not finite_number(row.get(key)):
                problems.append(
                    f"train_log_final_row.{key} not finite")
        if arm == "base":
            if set(row) != {"step", "loss", "lr", "tokens", "tok_s",
                            "elapsed_s"}:
                problems.append(
                    "base train_log row must be baseline key-exact")
        else:
            for key in ("ce_loss", "jepa_aux_loss", "latent_loss",
                        "jepa_valid_transitions", "head_lr"):
                if key not in row:
                    problems.append(f"JEPA train_log missing {key}")
            for key in ("loss", "ce_loss", "jepa_aux_loss", "latent_loss",
                        "head_lr"):
                if not finite_number(row.get(key)):
                    problems.append(f"JEPA train_log {key} not finite")
            if row.get("jepa_mode") != spec["trainer_jepa_mode"]:
                problems.append("train_log jepa_mode mismatch")
    for key in ("final_train_loss", "train_wall_seconds", "tok_s"):
        if not finite_number(run.get(key)):
            problems.append(f"run.{key} not finite")
    if finite_number(run.get("train_wall_seconds")) and \
            float(run["train_wall_seconds"]) <= 0:
        problems.append("run.train_wall_seconds must be > 0")
    if finite_number(run.get("tok_s")) and float(run["tok_s"]) <= 0:
        problems.append("run.tok_s must be > 0")
    for key in ("peak_memory_mib", "peak_rss_mb"):
        if run.get(key) is not None and not finite_number(run.get(key)):
            problems.append(f"run.{key} not finite")
    if not is_hex64(run.get("train_log_sha256")):
        problems.append("run.train_log_sha256 invalid")
    for key in ("eval_loss", "e0_loss"):
        if not finite_number(run.get(key)):
            problems.append(f"run.{key} not finite")
    if run.get("eval_dev_slice_sha256") != EXPECTED_D0_SHA256:
        problems.append("run.eval_dev_slice_sha256 mismatch")
    if run.get("checkpoint_file") != "ckpt/model.pt":
        problems.append("run.checkpoint_file must be ckpt/model.pt")
    if not is_hex64(run.get("checkpoint_sha256")):
        problems.append("run.checkpoint_sha256 invalid")
    csize = run.get("checkpoint_size_bytes")
    if not strict_int(csize) or csize <= 0:
        problems.append("run.checkpoint_size_bytes invalid")
    if not is_hex64(run.get("eval_json_sha256")):
        problems.append("run.eval_json_sha256 invalid")
    if eval_json_sha256 is not None and \
            run.get("eval_json_sha256") != eval_json_sha256:
        problems.append("run.eval_json_sha256 != eval.json file")
    for key in ("initial_trunk_hash", "final_trunk_hash",
                "trunk_state_sha256", "data_order_hash",
                "sampler_state_sha256", "seed_scan_sha256"):
        if not is_hex64(run.get(key)):
            problems.append(f"run.{key} invalid")
    if run.get("final_trunk_hash") != run.get("trunk_state_sha256"):
        problems.append("run final_trunk_hash != trunk_state_sha256")
    if run.get("initial_trunk_hash_source") not in (
            "cpu_instantiation", "checkpoint_payload"):
        problems.append("run.initial_trunk_hash_source invalid")
    if arm == "base":
        if run.get("payload_initial_trunk_hash") is not None or \
                run.get("payload_final_trunk_hash") is not None:
            problems.append(
                "base run payload trunk hashes must be None (default-off)")
        if run.get("jepa_head_loaded_ok") is not False:
            problems.append("base jepa_head_loaded_ok must be False")
    else:
        if not is_hex64(run.get("payload_initial_trunk_hash")):
            problems.append("latent payload_initial_trunk_hash invalid")
        if run.get("payload_final_trunk_hash") != run.get("final_trunk_hash"):
            problems.append("payload_final_trunk_hash != final_trunk_hash")
        if run.get("jepa_head_loaded_ok") is not True:
            problems.append("latent jepa_head_loaded_ok must be True")
    replay = run.get("data_order_replay")
    if not isinstance(replay, dict):
        problems.append("run.data_order_replay missing")
    else:
        if replay.get("draws") != EXPECTED_STEPS * EXPECTED_GRAD_ACCUM * \
                EXPECTED_BATCH:
            problems.append("data_order_replay.draws mismatch")
        if replay.get("seq") != EXPECTED_SEQ:
            problems.append("data_order_replay.seq mismatch")
        if replay.get("seed") != int(seed):
            problems.append("data_order_replay.seed mismatch")
        if replay.get("sampler_state_sha256") != \
                run.get("sampler_state_sha256"):
            problems.append("data_order_replay sampler hash mismatch")
        if replay.get("data_order_hash") != run.get("data_order_hash"):
            problems.append("data_order_replay order hash mismatch")
    for key in ("isolated_load_ok", "jepa_payload_verified", "seed_scan_ok"):
        if run.get(key) is not True:
            problems.append(f"run.{key} must be True")
    if run.get("status") != "complete":
        problems.append("run.status must be complete")
    probe_summary = run.get("probe_summary")
    if arm == "base":
        if probe_summary is not None:
            problems.append("base run probe_summary must be None")
    elif not isinstance(probe_summary, dict):
        problems.append("latent run probe_summary missing")
    else:
        for key in ("pred_effective_rank", "pred_energy_fraction",
                    "target_effective_rank", "target_energy_fraction",
                    "prediction_gain", "valid_transitions"):
            if key not in probe_summary:
                problems.append(f"run.probe_summary missing {key}")
            elif key == "valid_transitions":
                if not strict_int(probe_summary[key]) or \
                        probe_summary[key] <= 0:
                    problems.append("run.probe_summary valid_transitions "
                                    "invalid")
            elif not finite_number(probe_summary[key]):
                problems.append(f"run.probe_summary.{key} not finite")
    if eval_report is not None:
        d0 = ((eval_report.get("slice_results") or {})
              .get(EXPECTED_D0_NAME) if isinstance(eval_report, dict)
              else None)
        if isinstance(d0, dict):
            for run_key, val in (("eval_loss", d0.get("loss")),):
                if finite_number(run.get(run_key)) and \
                        finite_number(val) and \
                        abs(float(run[run_key]) - float(val)) > 1e-12:
                    problems.append(f"run.{run_key} != eval dev_d0.loss")
            if run.get("eval_dev_slice_sha256") != d0.get("sha256"):
                problems.append("run eval slice sha != eval dev_d0.sha256")
        e0 = eval_report.get("e0") if isinstance(eval_report, dict) else None
        if isinstance(e0, dict) and finite_number(e0.get("loss")):
            if finite_number(run.get("e0_loss")) and \
                    abs(float(run["e0_loss"]) - float(e0["loss"])) > 1e-12:
                problems.append("run.e0_loss != eval e0.loss")
        probe = eval_report.get("probes") if isinstance(eval_report, dict) \
            else None
        if arm == "base":
            if probe is not None:
                problems.append("base eval has probes but run expects none")
        elif isinstance(probe, dict) and isinstance(probe_summary, dict):
            pairs = (
                ("pred_effective_rank", probe.get("pred_effective_rank")),
                ("pred_energy_fraction", probe.get("pred_energy_fraction")),
                ("target_effective_rank", probe.get("target_effective_rank")),
                ("target_energy_fraction",
                 probe.get("target_energy_fraction")),
                ("prediction_gain", probe.get("prediction_gain")),
                ("valid_transitions", probe.get("valid_transitions")),
            )
            for key, val in pairs:
                rv = probe_summary.get(key)
                if key == "valid_transitions":
                    if rv != val:
                        problems.append(
                            "run.probe_summary valid_transitions != eval")
                elif finite_number(rv) and finite_number(val) and \
                        abs(float(rv) - float(val)) > 1e-12:
                    problems.append(
                        f"run.probe_summary.{key} != eval probe")
        rsha = eval_report.get("checkpoint_model_pt_sha256") \
            if isinstance(eval_report, dict) else None
        if rsha is not None and run.get("checkpoint_sha256") != rsha:
            problems.append("run checkpoint_sha256 != eval checkpoint sha")
        if isinstance(eval_report, dict) and isinstance(probe, dict) and \
                arm != "base":
            if probe.get("head_params") != run.get("head_params"):
                problems.append("eval probe head_params != run head_params")
        if isinstance(eval_report, dict):
            if eval_report.get("trunk_state_sha256") != \
                    run.get("trunk_state_sha256"):
                problems.append("eval trunk_state_sha256 != run final hash")
            if eval_report.get("trunk_params") != run.get("trunk_params"):
                problems.append("eval trunk_params != run trunk_params")
            if eval_report.get("head_params") != run.get("head_params"):
                problems.append("eval head_params != run head_params")
            if eval_report.get("total_trainable_params") != \
                    run.get("total_trainable_params"):
                problems.append("eval total params != run total params")
    return problems


def validate_run_artifacts(run_dir: Path, arm: str, seed: int, cfg: dict
                           ) -> tuple[bool, list[str], dict | None]:
    """Validate ``<run_dir>/{run.json,eval.json,ckpt/model.pt}`` fail-closed."""
    run_dir = Path(run_dir)
    problems: list[str] = []
    if not run_dir.is_dir():
        return False, [f"run directory missing: {run_dir}"], None
    allowed_top = {"run.json", "eval.json", "train.log", "eval.log", "ckpt"}
    actual_top = {p.name for p in run_dir.iterdir()}
    extra = sorted(actual_top - allowed_top)
    missing_top = sorted({"run.json", "eval.json", "ckpt"} - actual_top)
    if extra:
        problems.append(f"unexpected files in run dir: {extra}")
    if missing_top:
        problems.append(f"missing required run files: {missing_top}")
    run_path = run_dir / "run.json"
    eval_path = run_dir / "eval.json"
    ckpt_dir = run_dir / "ckpt"
    model_pt = ckpt_dir / "model.pt"
    if ckpt_dir.is_dir():
        allowed_ckpt = {"model.pt", "model.prev.pt", "train_log.jsonl"}
        extra_ckpt = sorted(
            {p.name for p in ckpt_dir.iterdir()} - allowed_ckpt)
        if extra_ckpt:
            problems.append(f"unexpected files in ckpt dir: {extra_ckpt}")
    if not run_path.is_file() or not eval_path.is_file() or \
            not model_pt.is_file():
        problems.append("run.json/eval.json/ckpt/model.pt missing")
        return False, problems, None
    try:
        eval_raw = eval_path.read_bytes()
        eval_obj = strict_json_loads(eval_raw, "eval.json")
    except ValueError as exc:
        return False, problems + [str(exc)], None
    try:
        run_obj = load_json_strict(run_path, "run.json")
    except ValueError as exc:
        return False, problems + [str(exc)], None
    eval_sha = sha256_bytes(eval_raw)
    ckpt_sha = sha256_file(model_pt)
    ckpt_size = model_pt.stat().st_size
    problems.extend(validate_eval_report(
        eval_obj, arm, seed, cfg, checkpoint_sha256=ckpt_sha))
    problems.extend(validate_run_record(
        run_obj, arm, seed, cfg, eval_report=eval_obj,
        eval_json_sha256=eval_sha))
    if isinstance(run_obj, dict):
        if run_obj.get("checkpoint_sha256") != ckpt_sha:
            problems.append("run checkpoint_sha256 != model.pt file")
        if run_obj.get("checkpoint_size_bytes") != ckpt_size:
            problems.append("run checkpoint_size_bytes != model.pt size")
    if problems:
        return False, list(dict.fromkeys(problems)), None
    record = {
        "run": run_obj,
        "eval": eval_obj,
        "eval_json_sha256": eval_sha,
        "checkpoint_sha256": ckpt_sha,
        "checkpoint_size_bytes": ckpt_size,
    }
    return True, [], record
