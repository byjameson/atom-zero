"""Shared fail-closed config and artifact validation for the pre-registered
Muon update-geometry calibration package on the confirmed Modern+Muon backbone
(two stages, config-only, frozen 63M/400M-token recipe).

Phase A (screen, config ``muon_geometry_screen_config.json``):
  4 arms x screen seed 20270131 = 4 runs on one pod:
    * ``modern_muon_control``  exact confirmed Modern+Muon (lr 0.02, wd 0.1)
    * ``modern_muon_lr001``    single flag change: --muon-lr 0.01
    * ``modern_muon_lr004``    single flag change: --muon-lr 0.04
    * ``modern_muon_wd0``      single flag change: --muon-wd 0.0

Phase B (confirmation, three pre-frozen candidate configs):
  * ``muon_geometry_confirm_lr001_config.json``: control vs
    ``modern_muon_lr001`` on paired seeds 20270201-20270203 (6 runs)
  * ``muon_geometry_confirm_lr004_config.json``: control vs
    ``modern_muon_lr004`` on paired seeds 20270201-20270203 (6 runs)
  * ``muon_geometry_confirm_wd0_config.json``: control vs
    ``modern_muon_wd0`` on paired seeds 20270201-20270203 (6 runs)

Seeds were shifted from the requested 20270127-20270130 block after a
strict bounded-reference scan found one descriptive range-string hit on
20270129 in the GDN structural package; the next contiguous zero-hit block
>= 20270131 (20270131-20270203) is frozen here.

All arms have identical architecture/config (Modern block preset, ff=2048,
63,027,047 params) and identical source commit 93e12a83; only one Muon
hyperparameter differs per candidate. Dependencies: Python standard library
plus generic helpers reused from ``arch2_confirmation_schema`` (copied into
the pod bundle alongside this module). All local JSON loads reject duplicate
keys.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

try:  # imported as ``research.muon_geometry_schema`` or script on the pod
    from research.arch2_confirmation_schema import (
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        finite_number,
        is_strict_int,
        run_id_for,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from arch2_confirmation_schema import (  # type: ignore
        _arg_value,
        _check_exact_mapping,
        _contains_sequence,
        _flag_counts,
        config_subset_mismatches,
        finite_number,
        is_strict_int,
        run_id_for,
    )

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_HARNESS = "muon_geometry"
EXPECTED_BASE_COMMIT = "93e12a83796cc7fbd0a6e9234607b4d1792193e4"
EXPECTED_CREATED_UTC = "2026-12-29T00:00:00Z"
EXPECTED_WORKSPACE = "/workspace/muongeometry"

# Requested seeds and the documented collision shift.
REQUESTED_SCREEN_SEED = 20270127
REQUESTED_CONFIRM_SEEDS = (20270128, 20270129, 20270130)
SHIFTED_SCREEN_SEED = 20270131
SHIFTED_CONFIRM_SEEDS = (20270201, 20270202, 20270203)

CONTROL_ARM = "modern_muon_control"
LR001_ARM = "modern_muon_lr001"
LR004_ARM = "modern_muon_lr004"
WD0_ARM = "modern_muon_wd0"
ALL_ARMS = (CONTROL_ARM, LR001_ARM, LR004_ARM, WD0_ARM)
EXPECTED_PARAMS_BY_ARM = {arm: 63027047 for arm in ALL_ARMS}
CANDIDATE_TO_ARM = {
    "lr001": LR001_ARM,
    "lr004": LR004_ARM,
    "wd0": WD0_ARM,
}
ARM_TO_CANDIDATE = {v: k for k, v in CANDIDATE_TO_ARM.items()}
TIE_BREAK_PRIORITY = ("lr001", "lr004", "wd0")

SCREEN_KEY = "screen"
CONFIRM_LR001_KEY = "confirmation_lr001"
CONFIRM_LR004_KEY = "confirmation_lr004"
CONFIRM_WD0_KEY = "confirmation_wd0"
PHASE_KEYS = (
    SCREEN_KEY, CONFIRM_LR001_KEY, CONFIRM_LR004_KEY, CONFIRM_WD0_KEY)
CONFIRM_PHASE_KEYS = (
    CONFIRM_LR001_KEY, CONFIRM_LR004_KEY, CONFIRM_WD0_KEY)

EXPECTED_CONFIG_FILE = {
    SCREEN_KEY: "muon_geometry_screen_config.json",
    CONFIRM_LR001_KEY: "muon_geometry_confirm_lr001_config.json",
    CONFIRM_LR004_KEY: "muon_geometry_confirm_lr004_config.json",
    CONFIRM_WD0_KEY: "muon_geometry_confirm_wd0_config.json",
}
EXPECTED_ROUND = {
    SCREEN_KEY: "muon_geometry_screen_v1",
    CONFIRM_LR001_KEY: "muon_geometry_confirmation_v1",
    CONFIRM_LR004_KEY: "muon_geometry_confirmation_v1",
    CONFIRM_WD0_KEY: "muon_geometry_confirmation_v1",
}
EXPECTED_NAME = {
    SCREEN_KEY: "muon_geometry_screen_63m_20261229",
    CONFIRM_LR001_KEY: "muon_geometry_confirm_lr001_63m_20261229",
    CONFIRM_LR004_KEY: "muon_geometry_confirm_lr004_63m_20261229",
    CONFIRM_WD0_KEY: "muon_geometry_confirm_wd0_63m_20261229",
}
EXPECTED_PHASE = {
    SCREEN_KEY: "screen",
    CONFIRM_LR001_KEY: "confirmation",
    CONFIRM_LR004_KEY: "confirmation",
    CONFIRM_WD0_KEY: "confirmation",
}
EXPECTED_CANDIDATE = {
    SCREEN_KEY: None,
    CONFIRM_LR001_KEY: "lr001",
    CONFIRM_LR004_KEY: "lr004",
    CONFIRM_WD0_KEY: "wd0",
}
EXPECTED_SEEDS = {
    SCREEN_KEY: (SHIFTED_SCREEN_SEED,),
    CONFIRM_LR001_KEY: SHIFTED_CONFIRM_SEEDS,
    CONFIRM_LR004_KEY: SHIFTED_CONFIRM_SEEDS,
    CONFIRM_WD0_KEY: SHIFTED_CONFIRM_SEEDS,
}
EXPECTED_ARMS = {
    SCREEN_KEY: (CONTROL_ARM, LR001_ARM, LR004_ARM, WD0_ARM),
    CONFIRM_LR001_KEY: (CONTROL_ARM, LR001_ARM),
    CONFIRM_LR004_KEY: (CONTROL_ARM, LR004_ARM),
    CONFIRM_WD0_KEY: (CONTROL_ARM, WD0_ARM),
}
GENERIC_START_SCRIPT = "start_muon_geometry.sh"
GENERIC_STATUS_SCRIPT = "status_muon_geometry.py"


def start_script_name(phase_key: str) -> str:
    return f"start_muon_geometry_{phase_key}.sh"


def status_script_name(phase_key: str) -> str:
    return f"status_muon_geometry_{phase_key}.py"


PHASE_START_SCRIPTS = {key: start_script_name(key) for key in PHASE_KEYS}
PHASE_STATUS_SCRIPTS = {key: status_script_name(key) for key in PHASE_KEYS}
EXPECTED_ALL_RUNS_REQUIRED = {
    SCREEN_KEY: 4,
    CONFIRM_LR001_KEY: 6,
    CONFIRM_LR004_KEY: 6,
    CONFIRM_WD0_KEY: 6,
}
EXPECTED_TTL_HOURS = {
    SCREEN_KEY: 10.0,
    CONFIRM_LR001_KEY: 16.0,
    CONFIRM_LR004_KEY: 16.0,
    CONFIRM_WD0_KEY: 16.0,
}
EXPECTED_SPEND_CAP_USD = {
    SCREEN_KEY: 3.5,
    CONFIRM_LR001_KEY: 5.5,
    CONFIRM_LR004_KEY: 5.5,
    CONFIRM_WD0_KEY: 5.5,
}
EXPECTED_ESTIMATED_WALL_HOURS = {
    SCREEN_KEY: 2.56,
    CONFIRM_LR001_KEY: 3.84,
    CONFIRM_LR004_KEY: 3.84,
    CONFIRM_WD0_KEY: 3.84,
}
EXPECTED_ESTIMATED_COST_USD = {
    SCREEN_KEY: 0.77,
    CONFIRM_LR001_KEY: 1.15,
    CONFIRM_LR004_KEY: 1.15,
    CONFIRM_WD0_KEY: 1.15,
}

BASELINE_PARAMS = 63389184
CAPACITY_TOLERANCE_PCT = 1.0
SCREEN_THRESHOLD_NATS = -0.01
CONFIRM_THRESHOLD_NATS = -0.01
THRESHOLD_FLOAT_TOL = 1e-12
PRACTICAL_TIE_THRESHOLD_NATS = 0.005

EXPECTED_PARAMS = 63027047
PARAM_DELTA_VS_BASELINE_PCT = -0.571291
CAPACITY_DELTA_PARAMS = -362137

# Frozen config file hashes (LF-normalized bytes and canonical JSON).
EXPECTED_CONFIG_LF_SHA256 = {
    SCREEN_KEY: "8379fb2be57506d21fa723e9b45df2d58e057c4f04267a5a42af38c0ff6cf81e",
    CONFIRM_LR001_KEY: "49bf54a8122ab071da67686e4824163c87f969351432b6d89789a856b5f4f9cc",
    CONFIRM_LR004_KEY: "a64b02fdd9b3b5bbb423fc6fa76de490d8a77d1fd8cce9c939745b51d8f0bdfa",
    CONFIRM_WD0_KEY: "56d60bfb794021226574d4ed779ec247609577db7ee248a064d3578a09baa795",
}
EXPECTED_CONFIG_CANONICAL_SHA256 = {
    SCREEN_KEY: "79ad4e0faea1f65d7db503e14d01613b7653263fcdfd532a16917d451a082f5a",
    CONFIRM_LR001_KEY: "5f1b87cbfddc78523a42e436006073f56eebe946cd21c1f25e603f0c11c6161a",
    CONFIRM_LR004_KEY: "f1286bb06a034899cc83386c3b7d2c7fffe3b2042ffe2d1ff099ecbf635d1f95",
    CONFIRM_WD0_KEY: "7e3f8c3b3d73ece2cb27dc58f9f5c34849fea79bee34ee828179ba8ffdd45728",
}
UMBRELLA_CONFIG_FILE = "muon_geometry_config.json"
EXPECTED_UMBRELLA_LF_SHA256 = (
    "723d8b3ef01a9d177d3effa2300c842ff53993e17ccd3ab0166a7502720127f8"
)
EXPECTED_UMBRELLA_CANONICAL_SHA256 = (
    "192350c9620dd9910d835abbb8ecec464abbc4088cea88c92dfc0c755af1f103"
)

SOURCE_BASE = {
    "branch": "research/muon-geometry-screen",
    "worktree_name": "muon_geometry_wt",
    "worktree": (
        "C:/Users/biris/AppData/Local/Temp/opencode/muon_geometry_wt"),
    "commit": EXPECTED_BASE_COMMIT,
    "doc": "docs/MUON_GEOMETRY_SCREEN_PREREG.md",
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
    "commit": EXPECTED_BASE_COMMIT,
    "files": {
        "src/atomzero/__init__.py": {
            "blob_sha1": "2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba",
            "sha256_lf": (
                "592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45"),
        },
        "src/atomzero/transformer.py": {
            "blob_sha1": "defb8ac915e4fdfd499a0cb9d46770d7f18dc60f",
            "sha256_lf": (
                "fff77c7fccb057d898127cb57bc2ff5fb092c906d014cefbf972505ed92961af"),
        },
        "src/atomzero/lora.py": {
            "blob_sha1": "45fe47633eccea16db811af6c9b773815fb02a9f",
            "sha256_lf": (
                "3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3"),
        },
        "src/atomzero/gated_deltanet.py": {
            "blob_sha1": "eed6180fc58d38fc6accf867f5e6ea2e53f8a232",
            "sha256_lf": (
                "d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c"),
        },
        "src/atomzero/muon.py": {
            "blob_sha1": "19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf",
            "sha256_lf": (
                "7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4"),
        },
        "src/atomzero/ttt_memory.py": {
            "blob_sha1": "46a795824a6af36cd2a5f8c16c93a3680bdeec46",
            "sha256_lf": (
                "8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771"),
        },
        "research/__init__.py": {
            "blob_sha1": "5000358f9858ff2937a91ff6d7ab2655245b8ed0",
            "sha256_lf": (
                "56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab"),
        },
        "research/train_dense_lm.py": {
            "blob_sha1": "c2650545678f0b4d8e931e2e36fc633a36a94fb9",
            "sha256_lf": (
                "c4162a9fc604863b3105a62aeca16833ed3790ae6fd2e7a181f8726f0938df86"),
        },
        "research/eval_pretrain.py": {
            "blob_sha1": "5f62f2c4bd126f62db57bec0965ca0cd39345c6f",
            "sha256_lf": (
                "a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3"),
        },
        "research/adapter_runtime.py": {
            "blob_sha1": "211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a",
            "sha256_lf": (
                "0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91"),
        },
    },
    "arm_files": {arm: list(ARM_SOURCE_FILES) for arm in ALL_ARMS},
}


def _manifest_sha() -> str:
    raw = json.dumps(EXPECTED_SOURCE_MANIFEST, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


EXPECTED_SOURCE_MANIFEST_SHA256 = _manifest_sha()
if EXPECTED_SOURCE_MANIFEST_SHA256 != (
        "a4412d5711e065cf573aa33738be7c755fb9c1bd57c8148eaae934db3d7ab3bb"):
    raise RuntimeError("frozen source manifest hash mismatch")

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
MUON_OPTIMIZER_ROUTING = (
    "Muon on all 2D hidden matrices (including modern SwiGLU gate_proj/"
    "up_proj/down_proj and 2D attn_gate.weight), AdamW on embeddings, "
    "RMSNorm/QK-norm scales, 1D norms/gates/biases and the tied head"
)
EXPECTED_OPTIMIZER = {
    "name": "muon",
    "muon_lr": 0.02,
    "muon_momentum": 0.95,
    "muon_ns_steps": 5,
    "muon_nesterov": True,
    "muon_wd": 0.1,
    "muon_scale": "standard",
    "adamw_lr": 0.0006,
    "adamw_betas": [0.9, 0.95],
    "adamw_weight_decay": 0.1,
    "optimizer_routing": MUON_OPTIMIZER_ROUTING,
}
EXPECTED_RUNNER = {
    "max_run_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}
EXPECTED_TOP_LEVEL_KEYS = {
    "schema_version", "harness", "round", "phase", "phase_key", "candidate",
    "name", "created_utc", "purpose", "base_commit", "seed_scan", "seeds",
    "run_order", "capacity_match", "optimizer", "source_manifest", "corpus",
    "recipe", "eval", "arms", "decision", "resume", "runner", "budget",
}

MODEL_SPEC = {"dim": 768, "layers": 8, "heads": 12, "ff": 2048}
FULL_LAYER_TYPES = ["full"] * 8


def expected_config_subset() -> dict:
    return {
        "vocab": 8192,
        "dim": 768,
        "layers": 8,
        "heads": 12,
        "ff": 2048,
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
        "layer_types": list(FULL_LAYER_TYPES),
        "ttt": {"enabled": False},
        "speedrun_tricks": False,
        "smear_gate": False,
        "unet_skips": False,
        "bigram_hash": False,
        "bigram_buckets": 2048,
    }


def expected_optimizer_config(arm: str) -> dict:
    oc = {
        "muon_lr": 0.02,
        "muon_momentum": 0.95,
        "muon_ns_steps": 5,
        "muon_nesterov": True,
        "muon_wd": 0.1,
        "muon_scale": "standard",
    }
    if arm == LR001_ARM:
        oc["muon_lr"] = 0.01
    elif arm == LR004_ARM:
        oc["muon_lr"] = 0.04
    elif arm == WD0_ARM:
        oc["muon_wd"] = 0.0
    elif arm != CONTROL_ARM:
        raise KeyError(f"unknown arm {arm!r}")
    return oc


def expected_cli_args(arm: str) -> list[str]:
    oc = expected_optimizer_config(arm)
    return [
        "--modern-block",
        "--optimizer", "muon",
        "--muon-lr", str(oc["muon_lr"]),
        "--muon-momentum", str(oc["muon_momentum"]),
        "--muon-ns-steps", str(oc["muon_ns_steps"]),
        "--muon-wd", str(oc["muon_wd"]),
        "--muon-scale", oc["muon_scale"],
    ]


SEED_SCAN = {
    "requested_screen_seed": REQUESTED_SCREEN_SEED,
    "requested_confirmation_seeds": list(REQUESTED_CONFIRM_SEEDS),
    "collisions_found": [20270129],
    "collision_detail": (
        "2026-12-29 strict bounded-reference scan across the main repo, "
        "52 other local %TEMP%/opencode/*_wt worktrees, top-level "
        "%TEMP%/opencode config/log/doc files, and git history across all "
        "refs (3684 commits): requested seeds 20270127, 20270128 and "
        "20270130 had zero bounded hits; 20270129 had exactly one bounded "
        "textual hit in the GDN structural package's descriptive scan-range "
        "string 'fallback block 20270123-20270129' (gdn_structural_wt "
        "research/gdn_structural_schema.py and configs, commit deb8c1eb), "
        "not assigned to any run. Per the strict zero-hit rule the whole "
        "requested block was shifted to the next contiguous zero-hit block "
        ">= 20270131: screen 20270131 and confirmation 20270201, 20270202, "
        "20270203."
    ),
    "fallback_rule": (
        "If any requested seed has any bounded reference (including a "
        "descriptive scan-range string) in the main repo, any other "
        "%TEMP%/opencode/*_wt worktree, top-level temp config/log/doc files, "
        "or git history across all refs, select the next contiguous unused "
        "4-seed block >= 20270127 with zero bounded hits and document the "
        "shift before freezing. No bounded hit was found for "
        "20270131-20270203."
    ),
    "selected_screen_seed": SHIFTED_SCREEN_SEED,
    "selected_confirmation_seeds": list(SHIFTED_CONFIRM_SEEDS),
    "reserved_seeds_avoided": [
        "20261226-20261232", "20270101-20270104", "20270105-20270107",
        "20270108-20270110", "20270111", "20270115-20270118", "20270119",
        "20270123-20270126",
    ],
    "method": (
        "2026-12-29 scan of 53 roots (main repo + 52 other "
        "%TEMP%/opencode/*_wt worktrees; excludes the new muon_geometry_wt), "
        "tracked and untracked text files (json/md/py/txt/sh/ps1/log/tsv/"
        "yaml/yml/toml), top-level %TEMP%/opencode files, and git history "
        "across all refs (3684 commits) with bounded regex "
        "(^|[^0-9])seed([^0-9]|$) for 20270127-20270203. Bounded hits: "
        "20270129 only (GDN structural package descriptive scan-range string, "
        "commit deb8c1eb); 20270127, 20270128, 20270130, 20270131, 20270201, "
        "20270202, 20270203 zero hits. Selected block 20270131-20270203 had "
        "zero bounded hits across all scanned roots and git history; no "
        "downstream fixture reference to 20270131-20270203 was found."
    ),
}


def _defaults(arm: str) -> dict:
    oc = expected_optimizer_config(arm)
    return {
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
        "muon_lr": oc["muon_lr"],
        "muon_momentum": 0.95,
        "muon_ns_steps": 5,
        "muon_nesterov": True,
        "muon_wd": oc["muon_wd"],
        "muon_scale": "standard",
        "warmup": 16,
        "params": EXPECTED_PARAMS,
        "capacity_delta_params": CAPACITY_DELTA_PARAMS,
    }


ARM_FAMILY = {
    CONTROL_ARM: "optimizer_geometry_control",
    LR001_ARM: "optimizer_geometry_learning_rate",
    LR004_ARM: "optimizer_geometry_learning_rate",
    WD0_ARM: "optimizer_geometry_weight_decay",
}
ARM_DESCRIPTION = {
    CONTROL_ARM: (
        "Confirmed Modern+Muon control: exact confirmed modern block preset "
        "(--modern-block: RoPE, RMSNorm, SwiGLU, QK-norm, value residual, "
        "gated attention), 8L/dim 768/12H/ff=2048 (63,027,047 params, "
        "-362,137 / -0.571291% vs dense 63,389,184), exact confirmed Muon "
        "flags --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 "
        "--muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard. Frozen at "
        "base commit 93e12a83; config-only package, no model code changes."
    ),
    LR001_ARM: (
        "Muon update-geometry candidate lr001: identical confirmed modern "
        "block preset (ff=2048, 63,027,047 params) and recipe, with exactly "
        "one optimizer flag changed from control: --muon-lr 0.01 (half of "
        "confirmed 0.02); --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd "
        "0.1 --muon-scale standard unchanged."
    ),
    LR004_ARM: (
        "Muon update-geometry candidate lr004: identical confirmed modern "
        "block preset (ff=2048, 63,027,047 params) and recipe, with exactly "
        "one optimizer flag changed from control: --muon-lr 0.04 (double "
        "confirmed 0.02); --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd "
        "0.1 --muon-scale standard unchanged."
    ),
    WD0_ARM: (
        "Muon update-geometry candidate wd0: identical confirmed modern block "
        "preset (ff=2048, 63,027,047 params) and recipe, with exactly one "
        "optimizer flag changed from control: --muon-wd 0.0 (Muon decoupled "
        "weight decay removed); --muon-lr 0.02 --muon-momentum 0.95 "
        "--muon-ns-steps 5 --muon-scale standard unchanged."
    ),
}
ARM_CAVEATS = {
    CONTROL_ARM: [
        "Confirmed Modern+Muon architecture/optimizer control (exact confirmed flags, params 63,027,047, ff=2048); no model code changes.",
        "Same frozen recipe and seed as the three screen candidates; no per-arm tuning.",
        "AdamW fallback group remains lr 6e-4, betas (0.9, 0.95), weight_decay 0.1 in every arm.",
    ],
    LR001_ARM: [
        "Single-variable arm: only --muon-lr differs from control (0.02 -> 0.01); AdamW fallback group lr 6e-4 unchanged; wd stays 0.1.",
        "Lower Muon base lr may slow progress but reduce update-geometry overshoot; hypothesis frozen before launch, no per-arm tuning.",
    ],
    LR004_ARM: [
        "Single-variable arm: only --muon-lr differs from control (0.02 -> 0.04); AdamW fallback group lr 6e-4 unchanged; wd stays 0.1.",
        "Higher Muon base lr may improve equal-token progress but risk instability; hypothesis frozen before launch, no per-arm tuning.",
    ],
    WD0_ARM: [
        "Single-variable arm: only --muon-wd differs from control (0.1 -> 0.0), matching modded-nanogpt zero-decay recipes; --muon-lr stays 0.02; AdamW fallback group weight_decay stays 0.1.",
        "Removes decoupled weight decay on Muon-routed 2D hidden matrices only; hypothesis frozen before launch, no per-arm tuning.",
    ],
}


def _arm_spec(arm: str, description: str, family: str,
              caveats: list) -> dict:
    return {
        "family": family,
        "description": description,
        "source": dict(SOURCE_BASE),
        "extra_files": list(EXTRA_SOURCE_FILES),
        "model": dict(MODEL_SPEC),
        "expected_params": EXPECTED_PARAMS,
        "param_delta_vs_baseline_pct": PARAM_DELTA_VS_BASELINE_PCT,
        "param_matched": True,
        "cli_args": expected_cli_args(arm),
        "optimizer_config": expected_optimizer_config(arm),
        "documented_defaults": _defaults(arm),
        "expected_config_subset": expected_config_subset(),
        "caveats": list(caveats),
    }


ARM_SPECS = {
    arm: _arm_spec(arm, ARM_DESCRIPTION[arm], ARM_FAMILY[arm],
                   ARM_CAVEATS[arm])
    for arm in ALL_ARMS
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
    "schema_version", "harness", "round", "phase", "phase_key", "candidate",
    "name", "run_id", "arm", "seed", "run_index", "tokens", "steps",
    "train_wall_seconds", "tok_s", "peak_memory_mib",
    "peak_gpu_memory_mib", "peak_rss_mb", "cmd", "eval_cmd", "source",
    "source_commit", "family", "params", "params_expected",
    "baseline_params", "eval_loss", "ppl", "bpb", "corpus", "model",
    "cli_args", "expected_config_subset", "architecture_config",
    "config_matches_expected", "param_delta_vs_baseline_pct",
    "optimizer_name", "optimizer_config",
    "config_sha256", "config_sha256_lf", "config_canonical_sha256",
    "source_manifest_sha256", "checkpoint",
)
ALLOWED_ARTIFACT_METADATA = {"runner.log", "corpus_meta.json",
                             "pod_summary.json"}


def screen_selection(control_loss: float, candidate_losses: dict) -> dict:
    """Apply the frozen screen threshold + practical tie-break rule."""
    losses = {cand: float(candidate_losses[cand])
              for cand in TIE_BREAK_PRIORITY}
    deltas = {cand: losses[cand] - float(control_loss)
              for cand in TIE_BREAK_PRIORITY}
    passed = {
        cand: deltas[cand] <= SCREEN_THRESHOLD_NATS + THRESHOLD_FLOAT_TOL
        for cand in TIE_BREAK_PRIORITY
    }
    passing = [cand for cand in TIE_BREAK_PRIORITY if passed[cand]]
    result = {
        "deltas": deltas,
        "passed": passed,
        "passing_candidates": passing,
        "min_passing_loss": None,
        "tied_candidates": [],
        "selected_candidate": None,
        "selected_arm": None,
        "tie_break_applied": False,
        "selection_reason": None,
        "verdict": "NO-GO",
        "gate_pass": False,
    }
    if not passing:
        result["selection_reason"] = (
            "no candidate reached the -0.01 nats screen threshold versus "
            "control (lr001, lr004, wd0 all failed)"
        )
        return result
    min_loss = min(losses[c] for c in passing)
    result["min_passing_loss"] = min_loss
    tied = [c for c in TIE_BREAK_PRIORITY
            if passed[c] and losses[c] <= (
                min_loss + PRACTICAL_TIE_THRESHOLD_NATS
                + THRESHOLD_FLOAT_TOL)]
    result["tied_candidates"] = tied
    if len(passing) == 1:
        selected = passing[0]
        result["selection_reason"] = (
            f"only {selected} passed the -0.01 nats screen threshold"
        )
        result["tie_break_applied"] = False
    elif len(tied) == 1:
        selected = tied[0]
        result["selection_reason"] = (
            "multiple candidates passed; "
            f"{selected} has the lowest screen eval loss with a clear "
            "margin > 0.005 nats over other passing candidates"
        )
        result["tie_break_applied"] = False
    else:
        selected = tied[0]
        result["tie_break_applied"] = True
        result["selection_reason"] = (
            "multiple candidates passed; passing candidates "
            f"{tied} are within 0.005 nats of the lowest passing loss -> "
            "pre-registered conservative tie-break priority "
            "lr001 > lr004 > wd0 selects " + selected
        )
    result["selected_candidate"] = selected
    result["selected_arm"] = CANDIDATE_TO_ARM[selected]
    result["verdict"] = "CANDIDATE_SELECTED"
    result["gate_pass"] = True
    return result


class DuplicateKeyError(ValueError):
    """Raised when a JSON object contains duplicate keys."""


def _reject_duplicate_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise DuplicateKeyError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def load_json_strict(path: str | Path, label: str | None = None
                     ) -> tuple[object | None, str | None]:
    p = Path(path)
    name = label or str(p)
    if not p.is_file():
        return None, f"missing {name}"
    try:
        text = p.read_text(encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        return None, f"cannot read {name}: {exc!r}"
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicate_pairs), None
    except DuplicateKeyError as exc:
        return None, f"corrupt {name}: {exc}"
    except Exception as exc:  # noqa: BLE001
        return None, f"corrupt {name}: {exc!r}"


def load_config_file(path: str | Path) -> tuple[dict | None, str | None]:
    obj, err = load_json_strict(path, f"config {path}")
    if err:
        return None, err
    if not isinstance(obj, dict):
        return None, f"config {path} is not a JSON object"
    return obj, None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def config_canonical_sha256(cfg) -> str:
    raw = json.dumps(cfg, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def source_manifest_sha256(manifest) -> str:
    raw = json.dumps(manifest, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def lf_normalized_sha256(raw: bytes) -> str:
    return sha256_bytes(raw.replace(b"\r\n", b"\n"))


def expected_tokens(cfg: dict) -> int:
    recipe = cfg["recipe"]
    return (int(recipe["steps"]) * int(recipe["batch"])
            * int(recipe["grad_accum"]) * int(recipe["seq"]))


def expected_run_order_from_cfg(cfg: dict) -> list[tuple[str, int]]:
    return [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]


def expected_run_order_for(phase_key: str) -> tuple[tuple[str, int], ...]:
    seeds = EXPECTED_SEEDS[phase_key]
    arms = EXPECTED_ARMS[phase_key]
    if phase_key == SCREEN_KEY:
        return tuple((arm, seeds[0]) for arm in arms)
    return tuple((arm, seed) for seed in seeds for arm in arms)


def expected_run_ids(cfg: dict) -> list[str]:
    return [run_id_for(arm, seed)
            for arm, seed in expected_run_order_from_cfg(cfg)]


def arm_spec_for(cfg: dict, arm_name: str) -> dict:
    return cfg["arms"][arm_name]


def resolve_config_path(phase: str | None, candidate: str | None,
                        config_path: str | Path | None = None,
                        base_dir: str | Path | None = None
                        ) -> tuple[Path, str | None]:
    """Resolve (config path, phase_key) from CLI args, fail-closed."""
    base = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
    if config_path is not None and str(config_path).strip():
        path = Path(config_path)
        cfg, err = load_config_file(path)
        if err or cfg is None:
            return path, None
        key = cfg.get("phase_key")
        if key not in PHASE_KEYS:
            return path, None
        if phase is not None and phase != EXPECTED_PHASE[key]:
            raise ValueError(
                f"--phase {phase!r} does not match config phase "
                f"{EXPECTED_PHASE[key]!r}")
        if candidate is not None:
            want = EXPECTED_CANDIDATE[key]
            if want is None or candidate != want:
                raise ValueError(
                    f"--candidate {candidate!r} does not match config "
                    f"candidate {want!r}")
        return path, key
    if phase == "screen":
        if candidate not in (None, ""):
            raise ValueError("--candidate is only valid with --phase confirmation")
        return base / EXPECTED_CONFIG_FILE[SCREEN_KEY], SCREEN_KEY
    if phase == "confirmation":
        if candidate not in CANDIDATE_TO_ARM:
            raise ValueError(
                "--phase confirmation requires --candidate "
                "lr001|lr004|wd0")
        key = f"confirmation_{candidate}"
        return base / EXPECTED_CONFIG_FILE[key], key
    raise ValueError(
        "specify --phase screen or --phase confirmation --candidate "
        "lr001|lr004|wd0")


def frozen_config_problems(cfg, raw_bytes: bytes | None = None,
                           phase_key: str | None = None) -> list[str]:
    """Validate frozen config hashes/manifest fail-closed."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    key = phase_key if phase_key in PHASE_KEYS else cfg.get("phase_key")
    if key not in PHASE_KEYS:
        return [f"unknown config phase_key {key!r}"]
    got_canon = config_canonical_sha256(cfg)
    want_canon = EXPECTED_CONFIG_CANONICAL_SHA256[key]
    if got_canon != want_canon:
        problems.append(
            f"config canonical sha256={got_canon!r} expected {want_canon!r}")
    if raw_bytes is not None:
        got_lf = lf_normalized_sha256(raw_bytes)
        want_lf = EXPECTED_CONFIG_LF_SHA256[key]
        if got_lf != want_lf:
            problems.append(
                f"config LF sha256={got_lf!r} expected {want_lf!r}")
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


def _check_source(source, label: str, expected: dict,
                  problems: list[str]) -> None:
    if not isinstance(source, dict):
        problems.append(f"{label} must be an object")
        return
    if set(source) != set(expected):
        problems.append(
            f"{label} keys={sorted(source)!r} expected {sorted(expected)!r}")
    for key in ("branch", "worktree_name", "worktree", "commit", "doc"):
        want = expected[key]
        if source.get(key) != want:
            problems.append(
                f"{label}.{key}={source.get(key)!r} expected {want!r}")
    wt = source.get("worktree")
    wt_name = source.get("worktree_name")
    if isinstance(wt, str) and wt.strip() and isinstance(wt_name, str) \
            and wt_name and Path(wt).name != wt_name:
        problems.append(
            f"{label}.worktree basename {Path(wt).name!r} != "
            f"worktree_name {wt_name!r}")


def _expected_capacity_match(phase_key: str) -> dict:
    if phase_key == SCREEN_KEY:
        return {
            "baseline_params": BASELINE_PARAMS,
            "tolerance_pct": CAPACITY_TOLERANCE_PCT,
            "control_arm": CONTROL_ARM,
            "candidate_arms": [CANDIDATE_TO_ARM[c]
                               for c in TIE_BREAK_PRIORITY],
            "expected_params": {arm: EXPECTED_PARAMS_BY_ARM[arm]
                                for arm in ALL_ARMS},
        }
    cand = CANDIDATE_TO_ARM[EXPECTED_CANDIDATE[phase_key]]
    return {
        "baseline_params": BASELINE_PARAMS,
        "tolerance_pct": CAPACITY_TOLERANCE_PCT,
        "control_arm": CONTROL_ARM,
        "candidate_arm": cand,
        "expected_params": {
            CONTROL_ARM: EXPECTED_PARAMS_BY_ARM[CONTROL_ARM],
            cand: EXPECTED_PARAMS_BY_ARM[cand],
        },
        "paired_delta_params_candidate_minus_control": (
            EXPECTED_PARAMS_BY_ARM[cand]
            - EXPECTED_PARAMS_BY_ARM[CONTROL_ARM]),
        "paired_delta_pct_vs_control": round(
            100.0 * (EXPECTED_PARAMS_BY_ARM[cand]
                     - EXPECTED_PARAMS_BY_ARM[CONTROL_ARM])
            / EXPECTED_PARAMS_BY_ARM[CONTROL_ARM], 6),
    }


def capacity_match_problems(cfg: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    key = cfg.get("phase_key")
    if key not in PHASE_KEYS:
        return [f"unknown phase_key {key!r}"]
    cm = cfg.get("capacity_match")
    if not isinstance(cm, dict):
        return ["capacity_match must be an object"]
    want_cm = _expected_capacity_match(key)
    for k, v in want_cm.items():
        if k == "expected_params":
            if cm.get(k) != v:
                problems.append(
                    f"capacity_match.expected_params={cm.get(k)!r} expected "
                    f"{v!r}")
        else:
            got = cm.get(k)
            if isinstance(v, float):
                if not finite_number(got) or abs(float(got) - v) > 1e-12:
                    problems.append(
                        f"capacity_match.{k}={got!r} expected {v!r}")
            elif got != v:
                problems.append(
                    f"capacity_match.{k}={got!r} expected {v!r}")
    criterion = cm.get("criterion")
    if not isinstance(criterion, str) or not criterion.strip():
        problems.append("capacity_match.criterion must be non-empty string")
    extra = sorted(set(cm) - set(want_cm) - {"criterion"})
    if extra:
        problems.append(f"capacity_match unexpected keys {extra}")
    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        return problems + ["arms must be an object"]
    tol = cm.get("tolerance_pct")
    for arm_name, arm in arms.items():
        if not isinstance(arm, dict):
            continue
        params = arm.get("expected_params")
        if not is_strict_int(params) or params <= 0:
            problems.append(
                f"arms.{arm_name}.expected_params must be positive int")
            continue
        if params != EXPECTED_PARAMS_BY_ARM.get(arm_name):
            problems.append(
                f"arms.{arm_name}.expected_params={params} expected "
                f"{EXPECTED_PARAMS_BY_ARM.get(arm_name)}")
        if finite_number(tol):
            delta_pct = (params - BASELINE_PARAMS) / BASELINE_PARAMS * 100.0
            if abs(delta_pct) > float(tol) + 1e-12:
                problems.append(
                    f"arms.{arm_name} params={params} is {delta_pct:.6f}% "
                    f"from dense baseline, exceeds tolerance {tol}%")
            got_pct = arm.get("param_delta_vs_baseline_pct")
            if finite_number(got_pct) and abs(float(got_pct) - delta_pct) > 5e-4:
                problems.append(
                    f"arms.{arm_name}.param_delta_vs_baseline_pct="
                    f"{got_pct!r} inconsistent with computed {delta_pct:.6f}%")
    if not isinstance(tol, (int, float)) or isinstance(tol, bool) \
            or abs(float(tol) - CAPACITY_TOLERANCE_PCT) > 1e-12:
        problems.append(
            f"capacity_match.tolerance_pct={tol!r} expected "
            f"{CAPACITY_TOLERANCE_PCT}")
    return problems


def _validate_seed_scan(cfg: dict, phase_key: str, problems: list[str]) -> None:
    ss = cfg.get("seed_scan")
    if not isinstance(ss, dict):
        problems.append("seed_scan must be an object")
        return
    want_keys = set(SEED_SCAN)
    if set(ss) != want_keys:
        problems.append(
            f"seed_scan keys={sorted(ss)!r} expected {sorted(want_keys)!r}")
    for key in ("requested_screen_seed", "requested_confirmation_seeds",
                "collisions_found", "collision_detail", "fallback_rule",
                "selected_screen_seed", "selected_confirmation_seeds",
                "reserved_seeds_avoided", "method"):
        if ss.get(key) != SEED_SCAN[key]:
            problems.append(f"seed_scan.{key} mismatch")
    selected = ([SHIFTED_SCREEN_SEED] if phase_key == SCREEN_KEY
                else list(SHIFTED_CONFIRM_SEEDS))
    if cfg.get("seeds") != selected:
        problems.append(f"seeds={cfg.get('seeds')!r} expected {selected!r}")


def _validate_arms(cfg: dict, phase_key: str, problems: list[str]) -> None:
    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        problems.append("arms must be an object")
        return
    expected_arms = EXPECTED_ARMS[phase_key]
    if tuple(arms.keys()) != expected_arms:
        problems.append(
            f"arms keys={list(arms.keys())!r} expected {list(expected_arms)!r}")
    want_arm_keys = {
        "family", "description", "source", "extra_files", "model",
        "expected_params", "param_delta_vs_baseline_pct", "param_matched",
        "cli_args", "optimizer_config", "documented_defaults",
        "expected_config_subset", "caveats",
    }
    for arm_name in expected_arms:
        arm = arms.get(arm_name)
        spec = ARM_SPECS[arm_name]
        if not isinstance(arm, dict):
            problems.append(f"arms.{arm_name} missing or not an object")
            continue
        if set(arm) != want_arm_keys:
            problems.append(
                f"arms.{arm_name} keys={sorted(arm)!r} unexpected")
        for key in ("family", "model", "expected_params",
                    "param_delta_vs_baseline_pct", "param_matched",
                    "extra_files", "cli_args", "optimizer_config",
                    "documented_defaults", "expected_config_subset"):
            want = spec[key]
            got = arm.get(key)
            if key == "param_delta_vs_baseline_pct":
                if not finite_number(got) or abs(float(got) - float(want)) > 1e-9:
                    problems.append(
                        f"arms.{arm_name}.{key}={got!r} expected {want!r}")
            elif key == "param_matched":
                if got is not True:
                    problems.append(f"arms.{arm_name}.param_matched must be true")
            elif got != want:
                problems.append(
                    f"arms.{arm_name}.{key}={got!r} expected {want!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        cli_args = arm.get("cli_args")
        if isinstance(cli_args, list):
            seen_flags = set()
            for tok in cli_args:
                if not isinstance(tok, str) or not tok.startswith("--"):
                    continue
                flag = tok.split("=", 1)[0]
                if flag in FROZEN_RECIPE_FLAGS:
                    problems.append(
                        f"arms.{arm_name}.cli_args overrides frozen "
                        f"recipe flag {flag}")
                if flag in seen_flags:
                    problems.append(
                        f"arms.{arm_name}.cli_args repeats flag {flag}")
                seen_flags.add(flag)
        _check_source(arm.get("source"), f"arms.{arm_name}.source",
                      spec["source"], problems)
        if not isinstance(arm.get("caveats"), list) or not arm["caveats"] \
                or not all(isinstance(x, str) and x.strip()
                           for x in arm["caveats"]):
            problems.append(f"arms.{arm_name}.caveats must be non-empty")


def _validate_decision(cfg: dict, phase_key: str, problems: list[str]) -> None:
    decision = cfg.get("decision")
    if not isinstance(decision, dict):
        problems.append("decision must be an object")
        return
    if phase_key == SCREEN_KEY:
        want_keys = {
            "all_runs_required", "control_arm", "candidates",
            "screen_threshold_nats", "threshold_float_tolerance_nats",
            "tie_break", "no_go_if_neither_passes", "candidate_selection",
            "pass_rule", "fail_rule", "no_data_rule", "no_go_rule",
            "report_metrics", "fairness", "caveats", "no_claim",
        }
        if set(decision) != want_keys:
            problems.append(
                f"decision keys={sorted(decision)!r} expected "
                f"{sorted(want_keys)!r}")
        if decision.get("all_runs_required") != 4:
            problems.append("decision.all_runs_required must be 4")
        if decision.get("control_arm") != CONTROL_ARM:
            problems.append(
                f"decision.control_arm={decision.get('control_arm')!r} "
                f"expected {CONTROL_ARM!r}")
        cands = decision.get("candidates")
        if not isinstance(cands, dict) \
                or set(cands) != set(CANDIDATE_TO_ARM):
            problems.append(
                "decision.candidates must map lr001/lr004/wd0")
        else:
            for cand, arm in CANDIDATE_TO_ARM.items():
                rec = cands.get(cand)
                if not isinstance(rec, dict) \
                        or set(rec) != {"arm", "screen_threshold_nats",
                                        "pass_rule"}:
                    problems.append(
                        f"decision.candidates.{cand} keys invalid")
                    continue
                if rec.get("arm") != arm:
                    problems.append(
                        f"decision.candidates.{cand}.arm must be {arm!r}")
                if rec.get("screen_threshold_nats") != SCREEN_THRESHOLD_NATS:
                    problems.append(
                        f"decision.candidates.{cand}.screen_threshold_nats "
                        f"must be {SCREEN_THRESHOLD_NATS}")
                if not isinstance(rec.get("pass_rule"), str) \
                        or not rec["pass_rule"].strip():
                    problems.append(
                        f"decision.candidates.{cand}.pass_rule must be "
                        "non-empty")
        if decision.get("screen_threshold_nats") != SCREEN_THRESHOLD_NATS:
            problems.append(
                f"decision.screen_threshold_nats="
                f"{decision.get('screen_threshold_nats')!r} expected "
                f"{SCREEN_THRESHOLD_NATS!r}")
        if decision.get("threshold_float_tolerance_nats") != \
                THRESHOLD_FLOAT_TOL:
            problems.append("decision.threshold_float_tolerance_nats mismatch")
        tb = decision.get("tie_break")
        if not isinstance(tb, dict):
            problems.append("decision.tie_break must be an object")
        else:
            want_tb = {
                "multi_pass_rule", "practical_tie_threshold_nats",
                "practical_tie_priority", "tie_float_tolerance_nats", "note",
            }
            if set(tb) != want_tb:
                problems.append("decision.tie_break keys invalid")
            if tb.get("practical_tie_threshold_nats") != \
                    PRACTICAL_TIE_THRESHOLD_NATS:
                problems.append(
                    "decision.tie_break.practical_tie_threshold_nats must be "
                    f"{PRACTICAL_TIE_THRESHOLD_NATS}")
            if tb.get("practical_tie_priority") != list(TIE_BREAK_PRIORITY):
                problems.append(
                    "decision.tie_break.practical_tie_priority must be "
                    f"{list(TIE_BREAK_PRIORITY)!r}")
            if tb.get("tie_float_tolerance_nats") != THRESHOLD_FLOAT_TOL:
                problems.append(
                    "decision.tie_break.tie_float_tolerance_nats mismatch")
            for k in ("multi_pass_rule", "note"):
                if not isinstance(tb.get(k), str) or not tb[k].strip():
                    problems.append(
                        f"decision.tie_break.{k} must be non-empty string")
        for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                    "fairness", "no_go_rule"):
            val = decision.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"decision.{key} must be non-empty string")
        no_claim = str(decision.get("no_claim") or "").lower()
        for token in ("not a release", "asi", "terminal-bench"):
            if token not in no_claim:
                problems.append(
                    f"decision.no_claim must contain {token!r} wording")
        if decision.get("no_go_if_neither_passes") is not True:
            problems.append("decision.no_go_if_neither_passes must be true")
        if decision.get("candidate_selection") != (
                "multiple pass -> lowest screen eval loss; if tied within "
                "0.005 nats (1e-12 tolerance, inclusive) choose first in "
                "priority lr001 > lr004 > wd0; one passes -> that candidate; "
                "neither -> NO-GO"):
            problems.append("decision.candidate_selection must match frozen rule")
        if not isinstance(decision.get("report_metrics"), list) \
                or not decision["report_metrics"]:
            problems.append("decision.report_metrics must be non-empty list")
        if not isinstance(decision.get("caveats"), list) \
                or not decision["caveats"]:
            problems.append("decision.caveats must be non-empty list")
        return

    # Confirmation decision.
    cand = EXPECTED_CANDIDATE[phase_key]
    arm = CANDIDATE_TO_ARM[cand]
    want_keys = {
        "all_runs_required", "seeds_required", "comparator_arm",
        "candidate_arm", "candidate", "require_all_per_seed_deltas_negative",
        "mean_delta_threshold_nats", "threshold_float_tolerance_nats",
        "pass_rule", "fail_rule", "no_data_rule", "report_metrics",
        "fairness", "caveats", "no_claim",
    }
    if set(decision) != want_keys:
        problems.append(
            f"decision keys={sorted(decision)!r} expected "
            f"{sorted(want_keys)!r}")
    if decision.get("all_runs_required") != 6:
        problems.append("decision.all_runs_required must be 6")
    if decision.get("seeds_required") != 3:
        problems.append("decision.seeds_required must be 3")
    if decision.get("comparator_arm") != CONTROL_ARM:
        problems.append(
            f"decision.comparator_arm={decision.get('comparator_arm')!r} "
            f"expected {CONTROL_ARM!r}")
    if decision.get("candidate_arm") != arm:
        problems.append(
            f"decision.candidate_arm={decision.get('candidate_arm')!r} "
            f"expected {arm!r}")
    if decision.get("candidate") != cand:
        problems.append(
            f"decision.candidate={decision.get('candidate')!r} expected {cand!r}")
    if decision.get("require_all_per_seed_deltas_negative") is not True:
        problems.append(
            "decision.require_all_per_seed_deltas_negative must be true")
    thr = decision.get("mean_delta_threshold_nats")
    if not finite_number(thr) or abs(float(thr) - CONFIRM_THRESHOLD_NATS) > 1e-12:
        problems.append(
            f"decision.mean_delta_threshold_nats={thr!r} expected "
            f"{CONFIRM_THRESHOLD_NATS!r}")
    if decision.get("threshold_float_tolerance_nats") != THRESHOLD_FLOAT_TOL:
        problems.append("decision.threshold_float_tolerance_nats mismatch")
    for key in ("pass_rule", "fail_rule", "no_data_rule", "no_claim",
                "fairness"):
        val = decision.get(key)
        if not isinstance(val, str) or not val.strip():
            problems.append(f"decision.{key} must be non-empty string")
    no_claim = str(decision.get("no_claim") or "").lower()
    for token in ("confirmation", "not a release", "asi", "terminal-bench"):
        if token not in no_claim:
            problems.append(
                f"decision.no_claim must contain {token!r} wording")
    if not isinstance(decision.get("report_metrics"), list) \
            or not decision["report_metrics"]:
        problems.append("decision.report_metrics must be non-empty list")
    caveats = decision.get("caveats")
    if not isinstance(caveats, list) or not caveats:
        problems.append("decision.caveats must be non-empty list")
    else:
        joined = " ".join(str(x).lower() for x in caveats)
        if "seq 512" not in joined or "long-context" not in joined:
            problems.append(
                "decision.caveats must state long-context claims are not "
                "supported by seq 512")
        if "only the screen winner" not in joined:
            problems.append(
                "decision.caveats must state only the screen winner's "
                "confirmation may be launched")


def validate_config(cfg) -> list[str]:
    """Validate a frozen phase config; return a list of problems."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]
    extra_keys = sorted(set(cfg) - EXPECTED_TOP_LEVEL_KEYS)
    if extra_keys:
        problems.append(f"config has unexpected top-level keys {extra_keys}")
    missing_keys = sorted(EXPECTED_TOP_LEVEL_KEYS - set(cfg))
    if missing_keys:
        problems.append(f"config missing top-level keys {missing_keys}")
    phase_key = cfg.get("phase_key")
    if phase_key not in PHASE_KEYS:
        problems.append(
            f"phase_key={phase_key!r} expected one of {list(PHASE_KEYS)}")
        return problems

    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append(
            f"schema_version={cfg.get('schema_version')!r} expected "
            f"{EXPECTED_SCHEMA_VERSION}")
    if cfg.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"harness={cfg.get('harness')!r} expected {EXPECTED_HARNESS!r}")
    if cfg.get("round") != EXPECTED_ROUND[phase_key]:
        problems.append(
            f"round={cfg.get('round')!r} expected {EXPECTED_ROUND[phase_key]!r}")
    if cfg.get("phase") != EXPECTED_PHASE[phase_key]:
        problems.append(
            f"phase={cfg.get('phase')!r} expected {EXPECTED_PHASE[phase_key]!r}")
    if cfg.get("candidate") != EXPECTED_CANDIDATE[phase_key]:
        problems.append(
            f"candidate={cfg.get('candidate')!r} expected "
            f"{EXPECTED_CANDIDATE[phase_key]!r}")
    if cfg.get("name") != EXPECTED_NAME[phase_key]:
        problems.append(
            f"name={cfg.get('name')!r} expected {EXPECTED_NAME[phase_key]!r}")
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

    _validate_seed_scan(cfg, phase_key, problems)

    expected_order = expected_run_order_for(phase_key)
    run_order = cfg.get("run_order")
    if not isinstance(run_order, list):
        problems.append("run_order must be a list")
    elif len(run_order) != EXPECTED_ALL_RUNS_REQUIRED[phase_key]:
        problems.append(
            f"run_order length {len(run_order)} expected "
            f"{EXPECTED_ALL_RUNS_REQUIRED[phase_key]}")
    else:
        parsed = []
        for idx, item in enumerate(run_order):
            if not isinstance(item, dict) or set(item) != {"arm", "seed"}:
                problems.append(
                    f"run_order[{idx}] must be an object with arm/seed")
                continue
            parsed.append((item.get("arm"), item.get("seed")))
        if tuple(parsed) != expected_order:
            problems.append(
                f"run_order={parsed!r} expected "
                f"{[list(x) for x in expected_order]!r}")
    # Duplicate seed/arm pairs rejected by the exact expected order check too;
    # check explicit duplicates for clearer diagnostics.
    if isinstance(run_order, list):
        seen = set()
        for item in run_order:
            if isinstance(item, dict):
                key = (item.get("arm"), item.get("seed"))
                if key in seen:
                    problems.append(f"run_order duplicate entry {key!r}")
                seen.add(key)

    manifest = cfg.get("source_manifest")
    if manifest != EXPECTED_SOURCE_MANIFEST:
        problems.append("source_manifest mismatch")
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            "source_manifest sha256 mismatch expected "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")

    _validate_arms(cfg, phase_key, problems)
    problems.extend(capacity_match_problems(cfg))

    opt = cfg.get("optimizer")
    if not isinstance(opt, dict):
        problems.append("optimizer must be an object")
    else:
        for key, want in EXPECTED_OPTIMIZER.items():
            got = opt.get(key)
            if key == "adamw_lr":
                if not finite_number(got) or abs(float(got) - want) > 1e-12:
                    problems.append(f"optimizer.{key}={got!r} expected {want!r}")
            elif got != want:
                problems.append(f"optimizer.{key}={got!r} expected {want!r}")
        extra = sorted(set(opt) - set(EXPECTED_OPTIMIZER) - {"note"})
        if extra:
            problems.append(f"optimizer unexpected keys {extra}")
        if not isinstance(opt.get("note"), str) or not opt["note"].strip():
            problems.append("optimizer.note must be non-empty string")

    recipe = cfg.get("recipe")
    if not isinstance(recipe, dict):
        problems.append("recipe must be an object")
    else:
        for key, want in EXPECTED_RECIPE.items():
            got = recipe.get(key)
            if isinstance(want, bool):
                if got is not want:
                    problems.append(f"recipe.{key}={got!r} expected {want!r}")
            elif isinstance(want, float):
                if not finite_number(got) or abs(float(got) - want) > 1e-12:
                    problems.append(f"recipe.{key}={got!r} expected {want!r}")
            elif got != want:
                problems.append(f"recipe.{key}={got!r} expected {want!r}")
        extra = sorted(set(recipe) - set(EXPECTED_RECIPE) - {"note"})
        if extra:
            problems.append(f"recipe unexpected keys {extra}")
        if not isinstance(recipe.get("note"), str) or not recipe["note"].strip():
            problems.append("recipe.note must be non-empty string")
        try:
            computed = (int(recipe["steps"]) * int(recipe["batch"])
                        * int(recipe["grad_accum"]) * int(recipe["seq"]))
            if computed != int(recipe["tokens"]) \
                    or computed != EXPECTED_RECIPE["tokens"]:
                problems.append("recipe tokens mismatch")
            if computed != int(recipe["tokens_per_step"]) * int(recipe["steps"]):
                problems.append("recipe tokens != tokens_per_step * steps")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"recipe numeric fields invalid: {exc!r}")

    corpus = cfg.get("corpus")
    if not isinstance(corpus, dict):
        problems.append("corpus must be an object")
    else:
        for key, want in EXPECTED_CORPUS.items():
            if corpus.get(key) != want:
                problems.append(f"corpus.{key}={corpus.get(key)!r} expected {want!r}")
        extra = sorted(set(corpus) - set(EXPECTED_CORPUS) - {"note"})
        if extra:
            problems.append(f"corpus unexpected keys {extra}")
        if not isinstance(corpus.get("note"), str) or not corpus["note"].strip():
            problems.append("corpus.note must be non-empty string")

    ev = cfg.get("eval")
    if not isinstance(ev, dict):
        problems.append("eval must be an object")
    else:
        for key, want in EXPECTED_EVAL.items():
            if ev.get(key) != want:
                problems.append(f"eval.{key}={ev.get(key)!r} expected {want!r}")
        extra = sorted(set(ev) - set(EXPECTED_EVAL) - {"note"})
        if extra:
            problems.append(f"eval unexpected keys {extra}")
        if not isinstance(ev.get("note"), str) or not ev["note"].strip():
            problems.append("eval.note must be non-empty string")

    _validate_decision(cfg, phase_key, problems)

    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
    else:
        if "RTX 4090" not in str(budget.get("pod_gpu", "")):
            problems.append("budget.pod_gpu must mention RTX 4090")
        if budget.get("pod_count") != 1:
            problems.append("budget.pod_count must be 1")
        if budget.get("sequential_runs") != EXPECTED_ALL_RUNS_REQUIRED[phase_key]:
            problems.append(
                f"budget.sequential_runs must be "
                f"{EXPECTED_ALL_RUNS_REQUIRED[phase_key]}")
        ttl = budget.get("ttl_hours")
        if not finite_number(ttl) or abs(float(ttl) - EXPECTED_TTL_HOURS[phase_key]) > 1e-9:
            problems.append(
                f"budget.ttl_hours={ttl!r} expected "
                f"{EXPECTED_TTL_HOURS[phase_key]}")
        cap = budget.get("spend_cap_usd")
        if not finite_number(cap) or abs(float(cap) - EXPECTED_SPEND_CAP_USD[phase_key]) > 1e-9:
            problems.append(
                f"budget.spend_cap_usd={cap!r} expected "
                f"{EXPECTED_SPEND_CAP_USD[phase_key]}")
        price = budget.get("price_per_hour_usd")
        if not finite_number(price) or float(price) <= 0:
            problems.append("budget.price_per_hour_usd must be > 0")
        est_h = budget.get("estimated_wall_hours")
        est_cost = budget.get("estimated_cost_usd")
        want_h = EXPECTED_ESTIMATED_WALL_HOURS[phase_key]
        want_cost = EXPECTED_ESTIMATED_COST_USD[phase_key]
        if not finite_number(est_h) or abs(float(est_h) - want_h) > 1e-9:
            problems.append(
                f"budget.estimated_wall_hours={est_h!r} expected {want_h}")
        if not finite_number(est_cost) or abs(float(est_cost) - want_cost) > 1e-9:
            problems.append(
                f"budget.estimated_cost_usd={est_cost!r} expected {want_cost}")
        if finite_number(est_cost) and finite_number(cap) \
                and float(est_cost) > float(cap):
            problems.append("budget.estimated_cost_usd exceeds spend_cap_usd")
        if not isinstance(budget.get("note"), str) or not budget["note"].strip():
            problems.append("budget.note must be non-empty string")
        extra = sorted(set(budget) - {
            "pod_gpu", "pod_count", "sequential_runs", "price_per_hour_usd",
            "estimated_wall_hours", "estimated_cost_usd", "ttl_hours",
            "spend_cap_usd", "note"})
        if extra:
            problems.append(f"budget unexpected keys {extra}")

    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner must be an object")
    else:
        if runner.get("workspace") != EXPECTED_WORKSPACE:
            problems.append(
                f"runner.workspace={runner.get('workspace')!r} expected "
                f"{EXPECTED_WORKSPACE!r}")
        for key, want in EXPECTED_RUNNER.items():
            val = runner.get(key)
            if isinstance(want, bool):
                if val is not want:
                    problems.append(f"runner.{key}={val!r} expected {want!r}")
            elif not is_strict_int(val, want):
                problems.append(f"runner.{key}={val!r} expected {want!r}")
        extra = sorted(set(runner) - set(EXPECTED_RUNNER) - {"workspace", "note"})
        if extra:
            problems.append(f"runner unexpected keys {extra}")
        if not isinstance(runner.get("note"), str) or not runner["note"].strip():
            problems.append("runner.note must be non-empty string")

    resume = cfg.get("resume")
    if not isinstance(resume, dict) or not resume:
        problems.append("resume must be a non-empty object")
    else:
        for key in ("skip_run_if", "partial_training", "failed_run_policy",
                    "note"):
            if not isinstance(resume.get(key), str) or not resume[key].strip():
                problems.append(f"resume.{key} must be non-empty string")

    got_canon = config_canonical_sha256(cfg)
    want_canon = EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]
    if got_canon != want_canon:
        problems.append(
            f"config canonical sha256={got_canon!r} expected {want_canon!r}")
    return problems


def validate_umbrella_config(cfg, raw_bytes: bytes | None = None) -> list[str]:
    """Validate the umbrella index config containing all phases and arms."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["umbrella config is not an object"]
    want_keys = {
        "schema_version", "harness", "kind", "created_utc", "base_commit",
        "requested_seeds", "selected_seeds", "seed_scan", "phases", "arms",
        "decision_summary",
    }
    if set(cfg) != want_keys:
        problems.append(
            f"umbrella keys={sorted(cfg)!r} expected {sorted(want_keys)!r}")
    if cfg.get("schema_version") != 1:
        problems.append("umbrella schema_version must be 1")
    if cfg.get("harness") != EXPECTED_HARNESS:
        problems.append("umbrella harness mismatch")
    if cfg.get("kind") != "umbrella_index":
        problems.append("umbrella kind must be umbrella_index")
    if cfg.get("created_utc") != EXPECTED_CREATED_UTC:
        problems.append("umbrella created_utc mismatch")
    if cfg.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append("umbrella base_commit mismatch")
    if cfg.get("requested_seeds") != {
            "screen": REQUESTED_SCREEN_SEED,
            "confirmation": list(REQUESTED_CONFIRM_SEEDS)}:
        problems.append("umbrella requested_seeds mismatch")
    if cfg.get("selected_seeds") != {
            "screen": SHIFTED_SCREEN_SEED,
            "confirmation": list(SHIFTED_CONFIRM_SEEDS)}:
        problems.append("umbrella selected_seeds mismatch")
    if cfg.get("seed_scan") != SEED_SCAN:
        problems.append("umbrella seed_scan mismatch")
    phases = cfg.get("phases")
    if not isinstance(phases, dict) or set(phases) != set(PHASE_KEYS):
        problems.append(
            "umbrella phases must contain screen + 3 confirmations")
    else:
        for key in PHASE_KEYS:
            rec = phases.get(key)
            if not isinstance(rec, dict):
                problems.append(f"umbrella phases.{key} must be object")
                continue
            want = {
                "phase": EXPECTED_PHASE[key],
                "phase_key": key,
                "candidate": EXPECTED_CANDIDATE[key],
                "config": f"research/{EXPECTED_CONFIG_FILE[key]}",
                "config_sha256_lf": EXPECTED_CONFIG_LF_SHA256[key],
                "config_canonical_sha256":
                    EXPECTED_CONFIG_CANONICAL_SHA256[key],
                "round": EXPECTED_ROUND[key],
                "name": EXPECTED_NAME[key],
                "seeds": list(EXPECTED_SEEDS[key]),
                "arms": list(EXPECTED_ARMS[key]),
                "expected_params": {
                    arm: EXPECTED_PARAMS_BY_ARM[arm]
                    for arm in EXPECTED_ARMS[key]},
                "expected_runs": EXPECTED_ALL_RUNS_REQUIRED[key],
                "budget": {
                    "ttl_hours": EXPECTED_TTL_HOURS[key],
                    "spend_cap_usd": EXPECTED_SPEND_CAP_USD[key],
                },
            }
            for k, v in want.items():
                if rec.get(k) != v:
                    problems.append(
                        f"umbrella phases.{key}.{k}={rec.get(k)!r} expected {v!r}")
            extra = sorted(set(rec) - set(want))
            if extra:
                problems.append(f"umbrella phases.{key} unexpected keys {extra}")
    arms = cfg.get("arms")
    if not isinstance(arms, dict) or set(arms) != set(ALL_ARMS):
        problems.append("umbrella arms must contain the four arms")
    else:
        for arm in ALL_ARMS:
            rec = arms.get(arm)
            if not isinstance(rec, dict):
                problems.append(f"umbrella arms.{arm} must be object")
                continue
            spec = ARM_SPECS[arm]
            want = {
                "model": spec["model"],
                "expected_params": spec["expected_params"],
                "param_delta_vs_baseline_pct":
                    spec["param_delta_vs_baseline_pct"],
                "cli_args": spec["cli_args"],
                "optimizer_config": spec["optimizer_config"],
                "muon_lr": spec["optimizer_config"]["muon_lr"],
                "muon_wd": spec["optimizer_config"]["muon_wd"],
                "ff": spec["model"]["ff"],
                "architecture_preset": "modern_block",
                "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
            }
            for k, v in want.items():
                if rec.get(k) != v:
                    problems.append(
                        f"umbrella arms.{arm}.{k}={rec.get(k)!r} expected {v!r}")
            extra = sorted(set(rec) - set(want))
            if extra:
                problems.append(f"umbrella arms.{arm} unexpected keys {extra}")
    ds = cfg.get("decision_summary")
    if not isinstance(ds, dict):
        problems.append("umbrella decision_summary must be object")
    else:
        for key in ("screen_gate", "confirmation_gate", "tie_break",
                    "candidate_launch_rule", "no_claim"):
            if not isinstance(ds.get(key), str) or not ds[key].strip():
                problems.append(f"umbrella decision_summary.{key} missing")
    if raw_bytes is not None:
        got_lf = lf_normalized_sha256(raw_bytes)
        if got_lf != EXPECTED_UMBRELLA_LF_SHA256:
            problems.append(
                f"umbrella LF sha256={got_lf!r} expected "
                f"{EXPECTED_UMBRELLA_LF_SHA256!r}")
    got_canon = config_canonical_sha256(cfg)
    if got_canon != EXPECTED_UMBRELLA_CANONICAL_SHA256:
        problems.append(
            f"umbrella canonical sha256={got_canon!r} expected "
            f"{EXPECTED_UMBRELLA_CANONICAL_SHA256!r}")
    return problems


def artifact_set_problems(artifacts_dir: str | Path, cfg: dict) -> list[str]:
    """Fail-closed check for missing/extra/duplicate run directories."""
    artifacts = Path(artifacts_dir)
    problems: list[str] = []
    if not artifacts.is_dir():
        return [f"artifacts directory not found: {artifacts}"]
    expected = set(expected_run_ids(cfg))
    allowed_dirs = expected
    allowed_files = set(ALLOWED_ARTIFACT_METADATA)
    for child in sorted(artifacts.iterdir(), key=lambda p: p.name):
        name = child.name
        if child.is_dir():
            if name not in allowed_dirs:
                problems.append(
                    f"unexpected extra artifact directory: {name}")
        elif child.is_file():
            if name not in allowed_files:
                problems.append(f"unexpected extra artifact file: {name}")
        else:
            problems.append(f"unexpected artifact entry: {name}")
    return problems


def _validate_train_cmd(cmd: list, cfg: dict, arm_name: str, seed: int,
                        problems: list[str]) -> None:
    arm = cfg["arms"][arm_name]
    recipe = cfg["recipe"]
    model = arm["model"]
    run_id = run_id_for(arm_name, seed)
    prefix = f"{run_id}: cmd"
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
    out_path = _arg_value(cmd, "--out") or ""
    if out_path:
        parts = Path(out_path).parts
        if run_id not in parts:
            problems.append(
                f"{prefix} --out path does not belong to {run_id}")
        if Path(out_path).name != "ckpt":
            problems.append(f"{prefix} --out should point at ckpt dir")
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
            problems.append(
                f"{prefix} --out path does not belong to {run_id}")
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
        extra_keys = sorted(set(entry_config) - set(subset))
        if extra_keys:
            problems.append(f"{prefix} unexpected keys {extra_keys}")
    if entry_config.get("modern_block") is not True:
        problems.append(f"{prefix}.modern_block must be true")
    for flag in ("rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
                 "gated_attn"):
        if entry_config.get(flag) is not True:
            problems.append(f"{prefix}.{flag} must be true")
    if entry_config.get("modern_deltanet", False) is not False:
        problems.append(f"{prefix}.modern_deltanet must be false/absent")
    ttt = entry_config.get("ttt")
    if isinstance(ttt, dict) and ttt.get("enabled") is True:
        problems.append(f"{prefix}.ttt must be disabled/absent")
    ratio = entry_config.get("linear_attn_ratio", 0.0)
    if not finite_number(ratio) or abs(float(ratio)) > 1e-12:
        problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
    layers = entry_config.get("layer_types")
    if layers != ["full"] * int(model["layers"]):
        problems.append(f"{prefix}.layer_types must be all full")
    for flag in ("speedrun_tricks", "smear_gate", "unet_skips",
                 "bigram_hash"):
        if entry_config.get(flag, False) is not False:
            problems.append(f"{prefix}.{flag} must be false/absent")
    hybrid = entry_config.get("hybrid_layers")
    if hybrid not in (None, ""):
        problems.append(f"{prefix}.hybrid_layers must be null/absent")
    softcap = entry_config.get("logit_softcap", 0.0)
    if not finite_number(softcap) or abs(float(softcap)) > 1e-12:
        problems.append(f"{prefix}.logit_softcap must be 0/absent")


def _validate_eval_metrics(entry: dict, run_id: str,
                           problems: list[str]
                           ) -> tuple[float | None, str | None,
                                      float | None, float | None]:
    loss = None
    eval_key = None
    if "loss" not in entry:
        problems.append(f"{run_id}: eval.json missing literal 'loss' metric")
    else:
        loss_val = entry.get("loss")
        if not finite_number(loss_val):
            problems.append(f"{run_id}: invalid eval literal 'loss' {loss_val!r}")
        elif float(loss_val) <= 0:
            problems.append(f"{run_id}: eval loss must be > 0, got {loss_val!r}")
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
    problems: list[str] = []
    run_id = run_id_for(arm_name, seed)
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return None, None, [f"{run_id}: unknown arm {arm_name!r}"]
    seed_is_int = isinstance(seed, int) and not isinstance(seed, bool)
    phase_key = cfg.get("phase_key")
    if (not seed_is_int or phase_key not in PHASE_KEYS
            or (arm_name, seed) not in expected_run_order_for(phase_key)):
        return None, None, [
            f"{run_id}: unknown arm/seed {arm_name!r}/{seed!r}"]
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
    loss, _eval_key, _ppl, _bpb = _validate_eval_metrics(entry, run_id,
                                                         problems)
    for key in ("windows", "seq", "params", "step", "seen"):
        if key not in entry:
            problems.append(f"{run_id}: eval.json missing {key}")
    if entry.get("windows") != int(ev["windows"]):
        problems.append(
            f"{run_id}: eval windows={entry.get('windows')!r} expected "
            f"{ev['windows']}")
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
            f"{run_id}: eval params={entry.get('params')!r} expected "
            f"{expected_params}")
    _validate_eval_config(entry.get("config"), arm_name, cfg, problems)
    return entry, loss, problems


def validate_run_artifacts(cfg: dict, arm_name: str, seed: int,
                           run_dir: str | Path) -> dict:
    """Fail-closed validation of one run's run.json + eval.json."""
    run_dir = Path(run_dir)
    run_id = run_id_for(arm_name, seed)
    problems: list[str] = []
    phase_key = cfg.get("phase_key")
    if phase_key not in PHASE_KEYS:
        return {
            "run_id": run_id, "phase": cfg.get("phase"),
            "phase_key": phase_key, "arm": arm_name, "seed": seed,
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown config phase_key {phase_key!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "peak_memory_mib": None,
            "peak_gpu_memory_mib": None, "peak_rss_mb": None,
            "corpus_sha256": None, "eval_metric_key": None, "optimizer_name": None,
            "optimizer_config": None,
            "eval_entry": None, "run": None,
        }
    arm = cfg.get("arms", {}).get(arm_name)
    if not isinstance(arm, dict):
        return {
            "run_id": run_id, "phase": cfg.get("phase"),
            "phase_key": phase_key, "arm": arm_name, "seed": seed,
            "valid": False, "status": "NO-DATA",
            "problems": [f"{run_id}: unknown arm {arm_name!r}"],
            "eval_loss": None, "ppl": None, "bpb": None, "params": None,
            "params_expected": None, "params_match": None,
            "capacity_matched": False, "train_wall_seconds": None,
            "tok_s": None, "peak_memory_mib": None,
            "peak_gpu_memory_mib": None, "peak_rss_mb": None,
            "corpus_sha256": None, "eval_metric_key": None, "optimizer_name": None,
            "optimizer_config": None,
            "eval_entry": None, "run": None,
        }
    expected_params = int(arm.get("expected_params"))
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]

    run, err = load_json_strict(run_dir / "run.json",
                                f"{run_id}/run.json")
    if err:
        problems.append(f"{run_id}: {err}")
        run = None
    eval_obj, err = load_json_strict(run_dir / "eval.json",
                                     f"{run_id}/eval.json")
    if err:
        problems.append(f"{run_id}: {err}")
        eval_obj = None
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
                f"{run_id}: run harness={run.get('harness')!r} expected "
                f"{EXPECTED_HARNESS!r}")
        if run.get("phase") != EXPECTED_PHASE[phase_key]:
            problems.append(
                f"{run_id}: run phase={run.get('phase')!r} expected "
                f"{EXPECTED_PHASE[phase_key]!r}")
        if run.get("phase_key") != phase_key:
            problems.append(
                f"{run_id}: run phase_key={run.get('phase_key')!r} expected "
                f"{phase_key!r}")
        if run.get("candidate") != EXPECTED_CANDIDATE[phase_key]:
            problems.append(
                f"{run_id}: run candidate={run.get('candidate')!r} expected "
                f"{EXPECTED_CANDIDATE[phase_key]!r}")
        if run.get("round") != cfg.get("round"):
            problems.append(
                f"{run_id}: run round={run.get('round')!r} expected "
                f"{cfg.get('round')!r}")
        if run.get("name") != cfg.get("name"):
            problems.append(
                f"{run_id}: run name={run.get('name')!r} expected "
                f"{cfg.get('name')!r}")
        if run.get("run_id") != run_id:
            problems.append(
                f"{run_id}: run_id={run.get('run_id')!r} expected {run_id!r}")
        if run.get("arm") != arm_name:
            problems.append(
                f"{run_id}: run arm={run.get('arm')!r} expected {arm_name!r}")
        if not is_strict_int(run.get("seed"), int(seed)):
            problems.append(
                f"{run_id}: run seed={run.get('seed')!r} expected {seed}")
        order = expected_run_order_from_cfg(cfg)
        expected_index = order.index((arm_name, int(seed))) + 1
        if not is_strict_int(run.get("run_index"), expected_index):
            problems.append(
                f"{run_id}: run_index={run.get('run_index')!r} expected "
                f"{expected_index}")
        if not is_strict_int(run.get("tokens"), tokens):
            problems.append(
                f"{run_id}: run tokens={run.get('tokens')!r} expected {tokens}")
        if not is_strict_int(run.get("steps"), steps):
            problems.append(
                f"{run_id}: run steps={run.get('steps')!r} expected {steps}")
        wall_val = run.get("train_wall_seconds")
        if not finite_number(wall_val) or float(wall_val) <= 0:
            problems.append(
                f"{run_id}: invalid train_wall_seconds {wall_val!r}")
        else:
            wall = float(wall_val)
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
            extra_arch_keys = sorted(
                set(arch_cfg) - set(run_expected_subset))
            if extra_arch_keys:
                problems.append(
                    f"{run_id}: run.architecture_config unexpected keys "
                    f"{extra_arch_keys}")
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
        if run.get("source_commit") != arm.get("source", {}).get("commit"):
            problems.append(
                f"{run_id}: run source_commit={run.get('source_commit')!r} "
                f"expected {arm.get('source', {}).get('commit')!r}")
        if not (isinstance(run.get("config_sha256"), str)
                and len(run["config_sha256"]) == 64
                and all(c in "0123456789abcdef"
                        for c in run["config_sha256"].lower())):
            problems.append(
                f"{run_id}: run config_sha256 invalid "
                f"{run.get('config_sha256')!r}")
        if run.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256[phase_key]:
            problems.append(
                f"{run_id}: run config_sha256_lf="
                f"{run.get('config_sha256_lf')!r} expected "
                f"{EXPECTED_CONFIG_LF_SHA256[phase_key]!r}")
        if run.get("config_canonical_sha256") != (
                EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]):
            problems.append(
                f"{run_id}: run config_canonical_sha256="
                f"{run.get('config_canonical_sha256')!r} expected "
                f"{EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]!r}")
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
                    "true")
            if ckpt.get("optimizer_name") != "muon":
                problems.append(
                    f"{run_id}: checkpoint optimizer_name="
                    f"{ckpt.get('optimizer_name')!r} expected 'muon'")
            if ckpt.get("optimizer_config") != arm.get("optimizer_config"):
                problems.append(
                    f"{run_id}: checkpoint optimizer_config="
                    f"{ckpt.get('optimizer_config')!r} expected "
                    f"{arm.get('optimizer_config')!r}")
        if run.get("optimizer_name") != "muon":
            problems.append(
                f"{run_id}: run optimizer_name={run.get('optimizer_name')!r} "
                "expected 'muon'")
        if run.get("optimizer_config") != arm.get("optimizer_config"):
            problems.append(
                f"{run_id}: run optimizer_config={run.get('optimizer_config')!r}"
                f" expected {arm.get('optimizer_config')!r}")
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
        run_ppl = run.get("ppl")
        if not finite_number(run_ppl) or float(run_ppl) <= 0:
            problems.append(f"{run_id}: run ppl invalid {run_ppl!r}")
        elif ppl is not None and abs(float(run_ppl) - ppl) > 1e-9:
            problems.append(
                f"{run_id}: run ppl={run_ppl!r} != eval.json ppl={ppl!r}")
        run_bpb = run.get("bpb")
        if not finite_number(run_bpb) or float(run_bpb) < 0:
            problems.append(f"{run_id}: run bpb invalid {run_bpb!r}")
        elif bpb is not None and abs(float(run_bpb) - bpb) > 1e-9:
            problems.append(
                f"{run_id}: run bpb={run_bpb!r} != eval.json bpb={bpb!r}")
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
        "phase_key": phase_key, "round": cfg.get("round"),
        "arm": arm_name, "seed": int(seed),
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
        "optimizer_name": (run.get("optimizer_name")
                           if isinstance(run, dict) else None),
        "optimizer_config": (run.get("optimizer_config")
                             if isinstance(run, dict) else None),
        "eval_entry": eval_entry, "run": run,
    }
