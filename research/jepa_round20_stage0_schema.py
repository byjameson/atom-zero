"""Shared fail-closed config/artifact validation for the Round20
BlockLatent-JEPA Stage 0 local pilot (P15, RTX 3050, 3 arms x 3 fresh seeds).

Dependencies: Python standard library only.  Imported by the runner,
aggregate and CPU contract tests; never imports torch/numpy so the aggregate
can run in an isolated CPU environment.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_HARNESS = "jepa_round20_stage0"
EXPECTED_ROUND = "jepa_round20_stage0_v1"
EXPECTED_STAGE = "stage0_local_pilot"
EXPECTED_NAME = "jepa_round20_stage0_p15_local_20261229"
EXPECTED_CONFIG_PATH = "research/jepa_round20_stage0_config.json"
EXPECTED_CONFIG_SHA256 = "af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34"
EXPECTED_CONFIG_SHA256_LF = "af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34"
EXPECTED_CONFIG_CANONICAL_SHA256 = "9ad5e01f3ab2826eb679e208d1b60aceefd730ea3450a666b951325a522f5411"
EXPECTED_SLICE_MANIFEST_PATH = "research/jepa_round20_slices_manifest.json"
EXPECTED_SLICE_MANIFEST_SHA256 = (
    "8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce"
)
EXPECTED_R19_MANIFEST_PATH = (
    "research/jepa_newdirection_slices_manifest.json"
)
EXPECTED_R19_MANIFEST_SHA256 = (
    "54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963"
)

EXPECTED_SEEDS = (20261301, 20261302, 20261303)
RESERVED_STAGE1_SEEDS = (20261311, 20261312, 20261313)
EXPECTED_ARMS = ("base", "block_dyn", "block_perm")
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
EXPECTED_BLOCK_SIZE = 32
EXPECTED_PROJ_DIM = 64
EXPECTED_PRED_HIDDEN = 64
EXPECTED_EMA_DECAY = 0.996
EXPECTED_BLOCKS_PER_WINDOW = 16
EXPECTED_NEXT_BLOCK_PAIRS = 15

P15_TRUNK_PARAMS = 13_791_401
P15_PROJECTOR_PARAMS = 24_768
P15_PREDICTOR_PARAMS = 29_120
P15_HEAD_PARAMS = 53_888
P15_EMA_PARAMS = 24_768
P15_EXTRA_PARAMS_INCL_FROZEN = 78_656
P15_BLOCK_TOTAL_PARAMS = 13_845_289
P15_BASE_TOTAL_PARAMS = 13_791_401
HEAD_OVERHEAD_PCT = 0.391
EXTRA_OVERHEAD_PCT = 0.570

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
EXPECTED_SLICE_NAME = "dev_fineweb_r20"
EXPECTED_SLICE_SHA256 = (
    "b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc"
)
EXPECTED_SLICE_TOKEN_START = 1_500_000_000
EXPECTED_SLICE_TOKEN_END = 1_500_032_832
EXPECTED_SLICE_BYTE_START = 3_000_000_000
EXPECTED_SLICE_BYTE_END = 3_000_065_663
EXPECTED_SLICE_BYTES = 65_664
EXPECTED_SLICE_TOKENS = 32_768
EXPECTED_D0_NAME = "dev_fineweb"
EXPECTED_D0_SHA256 = (
    "5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18"
)
EXPECTED_FRESH_FAR_SHA256 = (
    "5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5"
)
EXPECTED_RESERVED_R19_SLICES = (
    "dev_fineweb", "fresh_fineweb_far", "fresh_wikitext", "fresh_code",
    "fresh_math", "fresh_smoltalk", "fresh_ultrachat",
)
EXPECTED_RESERVED_R19_SHAS = {
    "dev_fineweb": EXPECTED_D0_SHA256,
    "fresh_fineweb_far": EXPECTED_FRESH_FAR_SHA256,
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
    "9d6b2fde6b755a630f082eeaea6748fef6977f05"
)
EXPECTED_DESIGN_DOC = "docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md"

THRESHOLDS = {
    "min_block_effective_rank": 5.0,
    "min_energy_fraction": 0.05,
    "max_mean_cosine": 0.95,
    "min_prediction_gain": 0.10,
    "min_hidden_rank_ratio": 0.75,
    "min_hidden_energy_fraction": 0.85,
    "base_max_final_fresh_nll": 6.0,
    "mean_delta_fresh_nats": -0.005,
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
    "jepa_weight": 1.0,
    "jepa_sigreg_weight": 0.1,
    "block_size": 32,
    "blocks_per_window": 16,
    "next_block_pairs": 15,
    "proj_dim": 64,
    "pred_hidden": 64,
    "ema_decay": 0.996,
    "smooth_l1_beta": 1.0,
    "valid_mask": (
        "pair (k,k+1) valid iff neither 32-token block k nor block k+1 "
        "contains END_ID(2); both blocks of a pair must be EOS-free"),
    "head_init": (
        "normal(0,0.02) Linear/GRU weights, zero bias, LayerNorm affine "
        "weight=1/bias=0; EMA projector exact copy of online projector; "
        "separate torch.Generator; global RNG preserved"),
    "jepa_sigreg_directions": 256,
    "jepa_sigreg_direction_seed": 0,
    "jepa_sigreg_knots": 17,
    "jepa_sigreg_t_max": 3.0,
}

EVAL_SPEC = {
    "script": "research/eval_lm_block_jepa.py",
    "e0_windows": 64,
    "e0_seq": 512,
    "corpus": "data/corpus_v6_shard_1gb.bin",
    "tokenizer": "data/chat_en_bpe8k.json",
    "device": "cuda",
    "stage0_slices": ["dev_fineweb_r20"],
    "probe_windows": 8,
    "probe_source": "fixed_first_8_e0_windows",
    "hidden_probe_sources": [
        "fixed_first_8_e0_windows", "fresh_slice_dev_fineweb_r20"],
    "fresh_slice_hidden_rank_windows": 64,
    "reserved_r19_slices_used_in_stage0": False,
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
    "r19_slices_manifest": EXPECTED_R19_MANIFEST_PATH,
    "r19_slices_manifest_sha256": EXPECTED_R19_MANIFEST_SHA256,
    "dev_slice": EXPECTED_SLICE_NAME,
    "dev_slice_sha256": EXPECTED_SLICE_SHA256,
    "dev_slice_token_start": EXPECTED_SLICE_TOKEN_START,
    "dev_slice_token_end_exclusive": EXPECTED_SLICE_TOKEN_END,
    "dev_slice_byte_start": EXPECTED_SLICE_BYTE_START,
    "dev_slice_byte_end_inclusive": EXPECTED_SLICE_BYTE_END,
    "dev_slice_bytes": EXPECTED_SLICE_BYTES,
    "dev_slice_role": "stage0_local_pilot_only",
    "dev_slice_domain": "fineweb_edu",
    "training_token_range": [0, EXPECTED_SHARD_TOKENS],
    "reserved_r19_slices_not_used_in_stage0": True,
}

COMMON_TRAINER_FLAGS = (
    "--dim", "--layers", "--heads", "--ff", "--seq", "--batch",
    "--grad-accum", "--steps", "--lr", "--warmup", "--seed", "--log-every",
    "--save-every", "--val-every", "--causal-sdpa", "--no-checkpoint",
    "--modern-block", "--optimizer", "--muon-lr", "--muon-momentum",
    "--muon-ns-steps", "--muon-wd", "--muon-scale",
)
BLOCK_JEPA_FLAGS = (
    "--jepa-mode", "--jepa-weight", "--jepa-sigreg-weight",
    "--block-size", "--proj-dim", "--pred-hidden", "--ema-decay",
)

ARM_SPECS = {
    "base": {
        "family": "lm",
        "description": "CE-only P15 Modern+Muon paired control (default-off)",
        "trainer_jepa_mode": "none",
        "variant": "base",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "block_size": 32,
        "proj_dim": 64,
        "pred_hidden": 64,
        "ema_decay": 0.996,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": 0,
        "expected_ema_projector_params": 0,
        "expected_extra_params_incl_frozen": 0,
        "expected_total_trainable_params": P15_BASE_TOTAL_PARAMS,
        "head_overhead_pct": 0.0,
        "extra_overhead_pct": 0.0,
        "jepa_cli_args": [],
    },
    "block_dyn": {
        "family": "lm_block_jepa",
        "description": (
            "Primary BlockLatent-JEPA: 32-token block mean-pool, GRU "
            "next-block prediction, EMA target projector, SmoothL1+SIGReg"),
        "trainer_jepa_mode": "block_next",
        "variant": "block_dyn",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "block_size": 32,
        "proj_dim": 64,
        "pred_hidden": 64,
        "ema_decay": 0.996,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": P15_HEAD_PARAMS,
        "expected_ema_projector_params": P15_EMA_PARAMS,
        "expected_extra_params_incl_frozen": P15_EXTRA_PARAMS_INCL_FROZEN,
        "expected_total_trainable_params": P15_BLOCK_TOTAL_PARAMS,
        "head_overhead_pct": HEAD_OVERHEAD_PCT,
        "extra_overhead_pct": EXTRA_OVERHEAD_PCT,
        "jepa_cli_args": [
            "--jepa-mode", "block_next", "--jepa-weight", "1.0",
            "--jepa-sigreg-weight", "0.1", "--block-size", "32",
            "--proj-dim", "64", "--pred-hidden", "64", "--ema-decay",
            "0.996",
        ],
    },
    "block_perm": {
        "family": "lm_block_jepa_control",
        "description": (
            "Permuted-block-target control: same head/params/mask/loss with "
            "target block paired with batch row (b+1)%B"),
        "trainer_jepa_mode": "block_perm",
        "variant": "block_perm",
        "jepa_weight": 1.0,
        "sigreg_weight": 0.1,
        "block_size": 32,
        "proj_dim": 64,
        "pred_hidden": 64,
        "ema_decay": 0.996,
        "expected_trunk_params": P15_TRUNK_PARAMS,
        "expected_head_params": P15_HEAD_PARAMS,
        "expected_ema_projector_params": P15_EMA_PARAMS,
        "expected_extra_params_incl_frozen": P15_EXTRA_PARAMS_INCL_FROZEN,
        "expected_total_trainable_params": P15_BLOCK_TOTAL_PARAMS,
        "head_overhead_pct": HEAD_OVERHEAD_PCT,
        "extra_overhead_pct": EXTRA_OVERHEAD_PCT,
        "jepa_cli_args": [
            "--jepa-mode", "block_perm", "--jepa-weight", "1.0",
            "--jepa-sigreg-weight", "0.1", "--block-size", "32",
            "--proj-dim", "64", "--pred-hidden", "64", "--ema-decay",
            "0.996",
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
    "round19_stage0": {
        "result": "NO-GO (integrity_ok=true; S0-G2 directional signal failed)",
        "seeds": [20261251, 20261252, 20261253],
        "mean_delta_d0_nats": 0.069744,
        "status": (
            "consumed; R19 H1 per-token next-latent SmoothL1 and perm "
            "control are peeled; frozen R19 package/artifacts not modified"),
    },
    "retired_mechanisms": [
        "same-step dense-teacher hidden MSE",
        "R15 OLR",
        "R16 soft-outcome top-k",
        "R17 EMA multi-target/shuffled",
        "R18 FSV gold/masked teacher",
        "R19 H1 per-token next-latent SmoothL1 (latent_dyn/latent_perm)",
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
    "forbidden_consumed_seed_ranges": [
        [0, 69], [20261221, 20261237], [20261251, 20261253]],
    "scan_roots": [
        "main_repo_tracked_and_untracked",
        "all_git_worktrees_tracked_and_untracked",
        "scan_roots_and_temp_text_files",
        "git_history_all_refs",
    ],
    "allowlist_paths": [
        "docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md",
        "docs/JEPA_ROUND20_STAGE0_PREREG.md",
        "research/jepa_round20_stage0_config.json",
        "research/jepa_round20_stage0_schema.py",
        "research/jepa_round20_stage0_runner.py",
        "research/jepa_round20_stage0_aggregate.py",
        "research/jepa_round20_slices_manifest.json",
        "research/build_jepa_blocklatent_slices.py",
        "research/eval_lm_block_jepa.py",
        "research/train_lm_block_jepa.py",
        "src/atomzero/jepa_block.py",
        "tests/test_jepa_block.py",
    ],
    "note": (
        "The Round20 design/prereg/config/schema/runner/aggregate/slice "
        "manifest/tests of this branch declare the seeds by design and are "
        "allowlisted; any occurrence outside the allowlist in main, any "
        "worktree/untracked text file or git history fails closed."),
}

SOURCE_PIN_FILES = (
    "src/atomzero/__init__.py",
    "src/atomzero/transformer.py",
    "src/atomzero/jepa.py",
    "src/atomzero/jepa_lm.py",
    "src/atomzero/jepa_block.py",
    "src/atomzero/muon.py",
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/ttt_memory.py",
    "research/__init__.py",
    "research/train_dense_lm.py",
    "research/train_lm_block_jepa.py",
    "research/eval_pretrain.py",
    "research/eval_lm_block_jepa.py",
    "research/adapter_runtime.py",
    "research/build_jepa_blocklatent_slices.py",
    "research/jepa_round20_stage0_runner.py",
    "research/jepa_round20_stage0_aggregate.py",
    "research/jepa_newdirection_slices_manifest.json",
    "research/jepa_round20_slices_manifest.json",
)

RUNNER_SPEC = {
    "workspace": "C:/Users/biris/AppData/Local/Temp/opencode/jepa_blocklatent_wt",
    "artifacts_root": "artifacts/jepa_round20_stage0",
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "eval_attempts": 1,
    "require_cuda": True,
    "ascii_logs": True,
    "seed_scan_roots": SEED_FRESHNESS_SPEC["scan_roots"],
    "train_retries_after_failure": 0,
}

BUDGET_SPEC = {
    "gpu": "local RTX 3050 6GB Laptop GPU",
    "model": (
        "P15 Modern+Muon 13,791,401 trunk (+53,888 trainable block head; "
        "+24,768 frozen EMA projector = 78,656 extra)"),
    "tokens_per_run": 50003968,
    "runs": 9,
    "est_wall_hours": [4.0, 5.5],
    "cost_usd": 0.0,
    "ttl": None,
}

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
    "sigreg_weight", "block_size", "proj_dim", "pred_hidden", "ema_decay",
    "expected_trunk_params", "expected_head_params",
    "expected_ema_projector_params", "expected_extra_params_incl_frozen",
    "expected_total_trainable_params", "head_overhead_pct",
    "extra_overhead_pct", "jepa_cli_args",
}

EXPECTED_RUNNER_KEYS = set(RUNNER_SPEC)
EXPECTED_BUDGET_KEYS = set(BUDGET_SPEC)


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
    return ((0 <= seed <= 69) or (20261221 <= seed <= 20261237)
            or (20261251 <= seed <= 20261253))


# ---------------------------------------------------------------------------
# BlockLatent-JEPA config mirror (must match train_lm_block_jepa)
# ---------------------------------------------------------------------------
def _block_head_counts(dim: int, proj_dim: int, pred_hidden: int) -> dict:
    projector = dim * proj_dim + proj_dim + 2 * proj_dim
    gru = 3 * (proj_dim * pred_hidden + pred_hidden * pred_hidden
               + pred_hidden + pred_hidden)
    predictor = gru + pred_hidden * proj_dim + proj_dim
    trainable = projector + predictor
    return {
        "trunk_dim": int(dim),
        "proj_dim": int(proj_dim),
        "pred_hidden": int(pred_hidden),
        "projector_params": int(projector),
        "predictor_params": int(predictor),
        "head_trainable_params": int(trainable),
        "ema_projector_params": int(projector),
        "head_total_params_incl_frozen": int(trainable + projector),
    }


def build_expected_jepa_config(mode: str, dim: int, seq: int, seed: int,
                               warmup: int, weight: float, beta: float,
                               block_size: int, proj_dim: int,
                               pred_hidden: int, ema_decay: float) -> dict | None:
    """Expected block ``jepa_config`` payload (schema mirror of trainer)."""
    if mode == "none":
        return None
    if mode not in ("block_next", "block_perm"):
        return None
    variant = "block_dyn" if mode == "block_next" else "block_perm"
    blocks_per_window = int(seq) // int(block_size)
    counts = _block_head_counts(dim, proj_dim, pred_hidden)
    if mode == "block_perm":
        objective = (
            "CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid) "
            "(permuted batch-row next-block target)")
    else:
        objective = "CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)"
    return {
        "schema": "atomzero.jepa_block.config.v1",
        "mode": mode,
        "variant": variant,
        "block_size": int(block_size),
        "blocks_per_window": int(blocks_per_window),
        "next_block_pairs": int(blocks_per_window - 1),
        "trunk_dim": int(dim),
        "proj_dim": int(proj_dim),
        "pred_hidden": int(pred_hidden),
        "smooth_l1_beta": 1.0,
        "ema_decay": float(ema_decay),
        "jepa_weight": float(weight),
        "sigreg_weight": float(beta),
        "sigreg": {
            "function": "atomzero.jepa.sigreg",
            "directions": 256,
            "direction_seed": 0,
            "knots": 17,
            "t_max": 3.0,
            "input": "pred_valid_block_latents",
        },
        "head_enabled": True,
        "head": {
            "trunk_dim": int(counts["trunk_dim"]),
            "proj_dim": int(counts["proj_dim"]),
            "pred_hidden": int(counts["pred_hidden"]),
            "projector_params": int(counts["projector_params"]),
            "predictor_params": int(counts["predictor_params"]),
            "head_trainable_params": int(counts["head_trainable_params"]),
            "ema_projector_params": int(counts["ema_projector_params"]),
            "head_total_params_incl_frozen": int(
                counts["head_total_params_incl_frozen"]),
        },
        "head_init_seed": int(seed) + 1_000_003,
        "head_init": (
            "normal(0,0.02) Linear/GRU weights, zero bias, LayerNorm affine "
            "weight=1/bias=0; EMA projector exact copy of online projector; "
            "separate torch.Generator; global RNG preserved"),
        "head_optimizer": {
            "name": "AdamW",
            "lr": 0.0006,
            "betas": [0.9, 0.95],
            "eps": 1e-8,
            "weight_decay": 0.1,
            "schedule": ("lr_at(step,total_steps,6e-4,warmup): same "
                         "warmup+cosine shape as trunk"),
            "warmup": int(warmup),
            "param_count": int(counts["head_trainable_params"]),
            "group_count": 1,
            "excluded_from_muon": True,
            "grad_clip_norm": 1.0,
            "head_params_excluded_from_trunk_optimizer": True,
            "ema_projector_excluded": True,
        },
        "ema_update": (
            "after each optimizer step: target = 0.996 * target + 0.004 * "
            "online (all projector params incl LayerNorm); frozen, "
            "stop-gradient"),
        "eos_id": 2,
        "block_valid_mask": (
            "pair (k,k+1) valid iff neither block_size-token block k nor "
            "block k+1 in x contains END_ID(2); both blocks of a pair must be "
            "EOS-free"),
        "block_pooling": (
            "m_k = mean over block_size tokens of final normalized hidden "
            "h=model.ln(trunk(x)) within block k; no parameters"),
        "target": "z*_{k+1}=stopgrad(E_ema(m_{k+1}))",
        "prediction_rule": (
            "z_k=E(m_k) for k=0..S-2; GRU(input=64,hidden=64,batch_first=True) "
            "over z_0..z_{S-2}; Linear(64->64) predicts block k+1; no future "
            "token ids/embedding input"),
        "stop_gradient": True,
        "future_token_ids_input": False,
        "objective": objective,
        "perm_target": (
            "block latent z*_{k+1} of batch row (b+1)%B; valid mask from row b"
            if mode == "block_perm" else None),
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
        spec["trainer_jepa_mode"], P15_MODEL["dim"], P15_RECIPE["seq"],
        seed, P15_RECIPE["warmup"], spec["jepa_weight"],
        spec["sigreg_weight"], spec["block_size"], spec["proj_dim"],
        spec["pred_hidden"], spec["ema_decay"])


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
        problems.append(
            "seeds must equal [20261301, 20261302, 20261303]")
    seeds = cfg.get("seeds")
    if isinstance(seeds, list):
        for seed in seeds:
            if not strict_int(seed) or is_forbidden_consumed_seed(seed):
                problems.append(f"forbidden seed in config: {seed!r}")
            if seed in RESERVED_STAGE1_SEEDS:
                problems.append(
                    f"reserved Stage1 seed in Stage0 config: {seed}")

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
                problems.append(f"arm {arm} keys mismatch: {sorted(entry)}")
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
        problems.append("schema token arithmetic broken")
    tps = (int(P15_RECIPE["batch"]) * int(P15_RECIPE["grad_accum"])
           * int(P15_RECIPE["seq"]))
    if tps != EXPECTED_TOKENS_PER_STEP:
        problems.append("schema tokens_per_step arithmetic broken")
    counts = _block_head_counts(
        P15_MODEL["dim"], P15_RECIPE["proj_dim"], P15_RECIPE["pred_hidden"])
    if counts["projector_params"] != P15_PROJECTOR_PARAMS or \
            counts["predictor_params"] != P15_PREDICTOR_PARAMS or \
            counts["head_trainable_params"] != P15_HEAD_PARAMS or \
            counts["ema_projector_params"] != P15_EMA_PARAMS or \
            counts["head_total_params_incl_frozen"] != \
            P15_EXTRA_PARAMS_INCL_FROZEN:
        problems.append("schema block param formula broken")
    if P15_TRUNK_PARAMS + P15_HEAD_PARAMS != P15_BLOCK_TOTAL_PARAMS:
        problems.append("schema total trainable arithmetic broken")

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
            problems.append(f"decision keys mismatch: {sorted(decision)}")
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
        for key in EXPECTED_RUNNER_KEYS:
            if key == "workspace":
                continue
            if key == "seed_scan_roots":
                if runner.get(key) != SEED_FRESHNESS_SPEC["scan_roots"]:
                    problems.append("runner.seed_scan_roots mismatch")
            elif runner.get(key) != RUNNER_SPEC[key]:
                problems.append(f"runner.{key} mismatch")
    budget = cfg.get("budget")
    if not isinstance(budget, dict) or set(budget) != EXPECTED_BUDGET_KEYS:
        problems.append("budget missing or keys mismatch")
    elif budget != BUDGET_SPEC:
        problems.append("budget must equal frozen Stage0 budget")
    if cfg.get("consumed_evidence") != CONSUMED_EVIDENCE:
        problems.append("consumed_evidence must match frozen registry")
    if cfg.get("seed_freshness") != SEED_FRESHNESS_SPEC:
        problems.append("seed_freshness must match frozen specification")

    pins = cfg.get("source_pins")
    if not isinstance(pins, dict):
        problems.append("source_pins missing")
    else:
        if set(pins) != set(SOURCE_PIN_FILES):
            problems.append(f"source_pins paths mismatch: {sorted(pins)}")
        for rel, sha in pins.items():
            if not is_hex64(sha):
                problems.append(f"source_pins[{rel}] not 64-hex")
    return problems


def expected_gate_rule(cfg) -> dict:
    """Frozen Stage 0 decision rule (explicit and auditable)."""
    t = THRESHOLDS
    return {
        "all_runs_required": EXPECTED_RUNS,
        "arms": list(EXPECTED_ARMS),
        "seeds": list(EXPECTED_SEEDS),
        "thresholds": dict(t),
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
        "S0_G0_integrity": (
            "9/9 runs complete 1526 steps / 50,003,968 tokens; finite "
            "losses; exact configs/params (base 13,791,401/0; block arms "
            "13,791,401 trunk + 53,888 trainable head + 24,768 frozen EMA "
            "projector, total trainable 13,845,289, extra incl frozen "
            "78,656); per-seed initial trunk hash equality across arms; "
            "data order equality; fresh-slice SHA; E0/probe window hashes; "
            "seed-scan ok/no forbidden seeds; no reserved-slice scoring; "
            "checkpoint hashes"),
        "S0_G1_mechanics_health": (
            "primary block_dyn all 3 seeds: block pred/target latents on fixed "
            "first 8 E0 probe batch effective_rank >= 5.0, energy_fraction >= "
            "0.05, mean_cosine <= 0.95; block prediction gain over copy "
            "baseline >= 0.10; trunk hidden-rank preservation on fixed "
            "first-8 E0 probe batch and fresh slice: primary final-hidden "
            "effective_rank >= 0.75 * base final-hidden effective_rank per "
            "seed and energy_fraction >= 0.85; CE finite; base final "
            "fresh-slice NLL < 6.0 nats"),
        "S0_G2_directional_signal": (
            "paired mean over 3 seeds delta_fresh = NLL_block_dyn("
            "dev_fineweb_r20) - NLL_base(dev_fineweb_r20) <= -0.005 nats; "
            ">= 2/3 per-seed deltas < 0; mean block_dyn fresh NLL < mean "
            "block_perm fresh NLL with >= 2/3 paired deltas (block_dyn - "
            "block_perm) < 0"),
        "boundary_semantics": (
            "threshold comparisons apply +1e-12 tolerance in the pass "
            "direction for <= / >= bounds (delta <= -0.005 + 1e-12; block "
            "effective_rank >= 5.0 - 1e-12; energy_fraction >= 0.05 - 1e-12; "
            "mean_cosine <= 0.95 + 1e-12; prediction_gain >= 0.10 - 1e-12; "
            "hidden rank ratio >= 0.75 - 1e-12; hidden energy_fraction >= "
            "0.85 - 1e-12); per-seed deltas < 0, mean dyn < mean perm and "
            "base fresh NLL < 6.0 remain strict"),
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
# Seed scan / probe / eval / artifact validation
# ---------------------------------------------------------------------------
SEED_SCAN_SCHEMA = "atomzero.jepa_round20.seed_scan.v1"
EVAL_SCHEMA = "atomzero.jepa_block.eval.v1"
BLOCK_PROBE_SCHEMA = "atomzero.jepa_block.probe.v1"
HIDDEN_PROBE_SCHEMA = "atomzero.jepa_block.hidden_probe.v1"
RUN_SCHEMA = "atomzero.jepa_round20.run.v1"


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


def _all_finite_tree(obj) -> bool:
    if isinstance(obj, dict):
        return all(_all_finite_tree(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_all_finite_tree(v) for v in obj)
    if isinstance(obj, float):
        return math.isfinite(obj)
    return True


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


def validate_block_probe(probe: dict, arm: str, seed: int,
                         expected_head_params: int,
                         expected_ema_params: int,
                         *,
                         fresh_slice: bool = False) -> list[str]:
    problems: list[str] = []
    if not isinstance(probe, dict):
        return ["block probe missing"]
    if probe.get("schema") != BLOCK_PROBE_SCHEMA:
        problems.append("block probe schema mismatch")
    windows = EVAL_SPEC["e0_windows"] if fresh_slice else \
        EVAL_SPEC["probe_windows"]
    probe_name = EXPECTED_SLICE_NAME if fresh_slice else \
        "fixed_first_8_e0_windows"
    if probe.get("probe_name") != probe_name:
        problems.append("block probe probe_name mismatch")
    if not fresh_slice:
        if probe.get("probe_windows") != EVAL_SPEC["probe_windows"]:
            problems.append("block probe probe_windows mismatch")
        if probe.get("windows") != EVAL_SPEC["probe_windows"]:
            problems.append("block probe windows mismatch")
    else:
        if probe.get("windows") != windows:
            problems.append("fresh block probe windows mismatch")
    if probe.get("n_windows") != windows:
        problems.append("block probe n_windows mismatch")
    if probe.get("seq") != EXPECTED_SEQ:
        problems.append("block probe seq mismatch")
    if probe.get("eos_id") != 2:
        problems.append("block probe eos_id mismatch")
    if probe.get("block_size") != EXPECTED_BLOCK_SIZE:
        problems.append("block probe block_size mismatch")
    if probe.get("num_blocks") != EXPECTED_BLOCKS_PER_WINDOW:
        problems.append("block probe num_blocks mismatch")
    if probe.get("next_block_pairs") != EXPECTED_NEXT_BLOCK_PAIRS:
        problems.append("block probe next_block_pairs mismatch")
    if probe.get("candidate_pairs") != windows * EXPECTED_NEXT_BLOCK_PAIRS:
        problems.append("block probe candidate_pairs mismatch")
    valid = probe.get("valid_pairs")
    if not strict_int(valid) or valid <= 0 or \
            valid > windows * EXPECTED_NEXT_BLOCK_PAIRS:
        problems.append("block probe valid_pairs invalid")
    if probe.get("valid_transitions") != valid:
        problems.append("block probe valid_transitions alias mismatch")
    if probe.get("latent_dim") != EXPECTED_PROJ_DIM:
        problems.append("block probe latent_dim mismatch")
    if probe.get("head_params") != expected_head_params:
        problems.append("block probe head_params mismatch")
    if probe.get("ema_projector_params") != expected_ema_params:
        problems.append("block probe ema_projector_params mismatch")
    expected_variant = arm_spec(arm)["variant"]
    if probe.get("jepa_variant") != expected_variant:
        problems.append("block probe jepa_variant mismatch")
    for key in ("block_loss", "latent_loss"):
        if not finite_number(probe.get(key)) or float(probe[key]) < 0:
            problems.append(f"block probe {key} invalid")
    if finite_number(probe.get("block_loss")) and \
            finite_number(probe.get("latent_loss")) and \
            abs(float(probe["block_loss"]) - float(probe["latent_loss"])) > 1e-12:
        problems.append("block probe latent_loss != block_loss")
    if not finite_number(probe.get("copy_loss")) or \
            float(probe["copy_loss"]) <= 0:
        problems.append("block probe copy_loss invalid")
    if not finite_number(probe.get("prediction_gain")):
        problems.append("block probe prediction_gain not finite")
    if (finite_number(probe.get("block_loss"))
            and finite_number(probe.get("copy_loss"))
            and finite_number(probe.get("prediction_gain"))
            and float(probe["copy_loss"]) > 0):
        gain = 1.0 - float(probe["block_loss"]) / float(probe["copy_loss"])
        if abs(float(probe["prediction_gain"]) - gain) > 1e-9:
            problems.append("block probe prediction_gain inconsistent")
    if not finite_number(probe.get("sigreg_loss")) or \
            float(probe["sigreg_loss"]) < 0:
        problems.append("block probe sigreg_loss invalid")
    if fresh_slice:
        if not is_hex64(probe.get("windows_sha256")):
            problems.append("fresh block probe windows_sha256 invalid")
    else:
        if not is_hex64(probe.get("window_token_sha256")):
            problems.append("block probe window_token_sha256 invalid")
    if strict_int(valid) and valid > 0:
        problems.extend(_validate_collapse(
            probe.get("pred"), "probe.pred", int(valid), EXPECTED_PROJ_DIM))
        problems.extend(_validate_collapse(
            probe.get("target"), "probe.target", int(valid),
            EXPECTED_PROJ_DIM))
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
    if not _all_finite_tree(probe):
        problems.append("block probe contains non-finite values")
    return problems


def validate_hidden_probe(hidden_probe: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(hidden_probe, dict):
        return ["hidden_probe missing"]
    if hidden_probe.get("schema") != HIDDEN_PROBE_SCHEMA:
        problems.append("hidden_probe schema mismatch")
    if hidden_probe.get("eos_id") != 2:
        problems.append("hidden_probe eos_id mismatch")
    if hidden_probe.get("sample_rule") != \
            "non-EOS token positions of x=window[:, :-1]":
        problems.append("hidden_probe sample_rule mismatch")
    fixed = hidden_probe.get("probe")
    fresh = hidden_probe.get("fresh_slice")
    if not isinstance(fixed, dict):
        problems.append("hidden_probe.probe missing")
    else:
        if fixed.get("name") != "fixed_first_8_e0_windows":
            problems.append("hidden_probe.probe name mismatch")
        if fixed.get("probe_windows") != EVAL_SPEC["probe_windows"]:
            problems.append("hidden_probe.probe probe_windows mismatch")
        if fixed.get("n_windows") != EVAL_SPEC["probe_windows"]:
            problems.append("hidden_probe.probe n_windows mismatch")
        if fixed.get("seq") != EXPECTED_SEQ:
            problems.append("hidden_probe.probe seq mismatch")
        if not is_hex64(fixed.get("window_token_sha256")):
            problems.append("hidden_probe.probe window hash invalid")
        problems.extend(_validate_hidden_stats(
            fixed, "hidden_probe.probe"))
        if hidden_probe.get("probe_window_token_sha256") != \
                fixed.get("window_token_sha256"):
            problems.append("hidden_probe probe window hash alias mismatch")
    if not isinstance(fresh, dict):
        problems.append("hidden_probe.fresh_slice missing")
    else:
        if fresh.get("name") != EXPECTED_SLICE_NAME:
            problems.append("hidden_probe.fresh_slice name mismatch")
        if fresh.get("n_windows") != EVAL_SPEC["fresh_slice_hidden_rank_windows"]:
            problems.append("hidden_probe.fresh_slice n_windows mismatch")
        if fresh.get("seq") != EXPECTED_SEQ:
            problems.append("hidden_probe.fresh_slice seq mismatch")
        if not is_hex64(fresh.get("windows_sha256")):
            problems.append("hidden_probe.fresh_slice hash invalid")
        problems.extend(_validate_hidden_stats(
            fresh, "hidden_probe.fresh_slice"))
        if hidden_probe.get("fresh_slice_windows_sha256") != \
                fresh.get("windows_sha256"):
            problems.append(
                "hidden_probe fresh slice hash alias mismatch")
    if not _all_finite_tree(hidden_probe):
        problems.append("hidden_probe contains non-finite values")
    return problems


def _validate_hidden_stats(obj: dict, label: str) -> list[str]:
    problems: list[str] = []
    if not strict_int(obj.get("samples")) or obj.get("samples") <= 0:
        problems.append(f"{label}.samples invalid")
    if obj.get("dim") != P15_MODEL["dim"]:
        problems.append(f"{label}.dim mismatch")
    for key in ("effective_rank", "energy_fraction", "mean_cosine"):
        if not finite_number(obj.get(key)):
            problems.append(f"{label}.{key} not finite")
    if finite_number(obj.get("effective_rank")) and \
            float(obj["effective_rank"]) < 0:
        problems.append(f"{label}.effective_rank negative")
    ef = obj.get("energy_fraction")
    if finite_number(ef) and not (0.0 <= float(ef) <= 1.0 + 1e-9):
        problems.append(f"{label}.energy_fraction out of [0,1]")
    return problems


def validate_eval_report(report: dict, arm: str, seed: int, cfg: dict,
                         *, checkpoint_sha256: str | None = None
                         ) -> list[str]:
    problems: list[str] = []
    if not isinstance(report, dict):
        return ["eval report is not an object"]
    if report.get("schema") != EVAL_SCHEMA:
        problems.append("eval schema mismatch")
    if report.get("harness") != "jepa_round20":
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
    if report.get("checkpoint_config") != P15_MODEL:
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
    if report.get("ema_projector_params") != \
            spec["expected_ema_projector_params"]:
        problems.append("eval ema projector params mismatch")
    if report.get("extra_params_incl_frozen") != \
            spec["expected_extra_params_incl_frozen"]:
        problems.append("eval extra params mismatch")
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
            problems.append("block eval jepa_head_present must be True")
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
        if manifest.get("schema") != \
                "atomzero.jepa_round20.slices.manifest.v1":
            problems.append("eval manifest schema mismatch")
    if report.get("manifest_sha256") != EXPECTED_SLICE_MANIFEST_SHA256:
        problems.append("eval manifest_sha256 != pinned manifest")
    if report.get("slices_requested") != list(EVAL_SPEC["stage0_slices"]):
        problems.append(
            "eval slices_requested must be [dev_fineweb_r20]")
    slice_results = report.get("slice_results")
    if not isinstance(slice_results, dict) or \
            set(slice_results) != {EXPECTED_SLICE_NAME}:
        problems.append(
            "eval slice_results must contain only dev_fineweb_r20")
        slice_results = slice_results if isinstance(slice_results, dict) else {}
    dev = slice_results.get(EXPECTED_SLICE_NAME)
    if not isinstance(dev, dict):
        problems.append("eval dev_r20 missing")
    else:
        for key, want in (
                ("name", EXPECTED_SLICE_NAME),
                ("role", "stage0_local_pilot_only"),
                ("domain", "fineweb_edu"),
                ("token_start", EXPECTED_SLICE_TOKEN_START),
                ("token_end_exclusive", EXPECTED_SLICE_TOKEN_END),
                ("byte_start", EXPECTED_SLICE_BYTE_START),
                ("byte_end_inclusive", EXPECTED_SLICE_BYTE_END),
                ("bytes", EXPECTED_SLICE_BYTES),
                ("sha256", EXPECTED_SLICE_SHA256),
                ("verified_sha256", EXPECTED_SLICE_SHA256),
                ("verified", True),
                ("tokens", EXPECTED_SLICE_TOKENS),
                ("windows", EVAL_SPEC["e0_windows"]),
                ("seq", EVAL_SPEC["e0_seq"])):
            if dev.get(key) != want:
                problems.append(f"eval dev_r20.{key} mismatch")
        for key in ("loss", "ppl", "bpb"):
            if not finite_number(dev.get(key)):
                problems.append(f"eval dev_r20.{key} not finite")
        if not is_hex64(dev.get("windows_sha256")):
            problems.append("eval dev_r20.windows_sha256 invalid")
    if report.get("dev_r20") != dev:
        problems.append("eval dev_r20 alias mismatch")
    if report.get("slices") != slice_results:
        problems.append("eval slices alias mismatch")
    if report.get("fresh_domains") != {}:
        problems.append("eval fresh_domains must be empty in Stage0")
    if report.get("fresh_macro") is not None:
        problems.append("eval fresh_macro must be null in Stage0")
    if report.get("reserved_r19_slices_scored") != []:
        problems.append("eval reserved_r19_slices_scored must be empty")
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
    hidden_probe = report.get("hidden_probe")
    if report.get("hidden_probe_status") != "ok":
        problems.append("eval hidden_probe_status != ok")
    problems.extend(validate_hidden_probe(hidden_probe))
    if arm == "base":
        if report.get("probes") is not None or \
                report.get("block_probe_status") != \
                "skipped_no_jepa_head":
            problems.append("base eval must skip block probes with no head")
        if report.get("block_probe_fresh_slice") is not None:
            problems.append("base eval block_probe_fresh_slice must be None")
    else:
        if report.get("block_probe_status") != "ok":
            problems.append("block eval block_probe_status != ok")
        problems.extend(validate_block_probe(
            report.get("probes"), arm, seed,
            spec["expected_head_params"], spec["expected_ema_projector_params"],
            fresh_slice=False))
        problems.extend(validate_block_probe(
            report.get("block_probe_fresh_slice"), arm, seed,
            spec["expected_head_params"], spec["expected_ema_projector_params"],
            fresh_slice=True))
        probe = report.get("probes")
        if isinstance(probe, dict) and isinstance(hidden_probe, dict):
            hp = hidden_probe.get("probe") or {}
            if probe.get("window_token_sha256") != \
                    hp.get("window_token_sha256"):
                problems.append(
                    "block probe window hash != hidden probe window hash")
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
        "expected_head_params", "expected_ema_projector_params",
        "expected_extra_params_incl_frozen",
        "expected_total_trainable_params", "trunk_params", "head_params",
        "ema_projector_params", "extra_params_incl_frozen",
        "total_trainable_params", "expected_params", "actual_params",
        "step", "tokens", "train_log_final_row", "train_log_sha256",
        "final_train_loss", "train_wall_seconds", "tok_s",
        "peak_memory_mib", "peak_rss_mb", "eval_loss", "e0_loss",
        "eval_dev_slice_sha256", "probe_summary",
        "block_probe_fresh_slice_summary", "hidden_rank_summary",
        "checkpoint_file", "checkpoint_sha256", "checkpoint_size_bytes",
        "eval_json_sha256", "initial_trunk_hash", "final_trunk_hash",
        "trunk_state_sha256", "initial_trunk_hash_source",
        "payload_initial_trunk_hash", "payload_final_trunk_hash",
        "data_order_hash", "sampler_state_sha256", "data_order_replay",
        "isolated_load_ok", "jepa_head_loaded_ok", "jepa_payload_verified",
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
            ("expected_ema_projector_params",
             spec["expected_ema_projector_params"]),
            ("expected_extra_params_incl_frozen",
             spec["expected_extra_params_incl_frozen"]),
            ("expected_total_trainable_params",
             spec["expected_total_trainable_params"]),
            ("trunk_params", spec["expected_trunk_params"]),
            ("head_params", spec["expected_head_params"]),
            ("ema_projector_params", spec["expected_ema_projector_params"]),
            ("extra_params_incl_frozen",
             spec["expected_extra_params_incl_frozen"]),
            ("total_trainable_params",
             spec["expected_total_trainable_params"])):
        if run.get(key) != want:
            problems.append(f"run.{key} {run.get(key)!r} != {want!r}")
    exp_params = {
        "trunk": spec["expected_trunk_params"],
        "head_trainable": spec["expected_head_params"],
        "ema_projector_frozen": spec["expected_ema_projector_params"],
        "extra_incl_frozen": spec["expected_extra_params_incl_frozen"],
        "total_trainable": spec["expected_total_trainable_params"],
    }
    if run.get("expected_params") != exp_params:
        problems.append("run.expected_params mismatch")
    if run.get("actual_params") != exp_params:
        problems.append("run.actual_params mismatch")
    if run.get("step") != EXPECTED_STEPS or \
            run.get("tokens") != EXPECTED_TOKENS:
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
            for key in ("ce_loss", "jepa_aux_loss", "block_loss",
                        "sigreg_loss", "jepa_valid_pairs", "head_lr"):
                if key not in row:
                    problems.append(f"block train_log missing {key}")
            for key in ("loss", "ce_loss", "jepa_aux_loss", "block_loss",
                        "sigreg_loss", "head_lr"):
                if not finite_number(row.get(key)):
                    problems.append(f"block train_log {key} not finite")
            if not strict_int(row.get("jepa_valid_pairs")) or \
                    row.get("jepa_valid_pairs") <= 0:
                problems.append("block train_log jepa_valid_pairs invalid")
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
    if run.get("eval_dev_slice_sha256") != EXPECTED_SLICE_SHA256:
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
            problems.append("block payload_initial_trunk_hash invalid")
        if run.get("payload_final_trunk_hash") != run.get("final_trunk_hash"):
            problems.append("payload_final_trunk_hash != final_trunk_hash")
        if run.get("jepa_head_loaded_ok") is not True:
            problems.append("block jepa_head_loaded_ok must be True")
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
    fresh_probe_summary = run.get("block_probe_fresh_slice_summary")
    hidden_summary = run.get("hidden_rank_summary")
    if arm == "base":
        if probe_summary is not None:
            problems.append("base run probe_summary must be None")
        if fresh_probe_summary is not None:
            problems.append(
                "base run block_probe_fresh_slice_summary must be None")
    else:
        if not isinstance(probe_summary, dict):
            problems.append("block run probe_summary missing")
        else:
            for key in ("pred_effective_rank", "pred_energy_fraction",
                        "pred_mean_cosine", "target_effective_rank",
                        "target_energy_fraction", "target_mean_cosine",
                        "prediction_gain", "block_loss", "copy_loss",
                        "valid_pairs"):
                if key not in probe_summary:
                    problems.append(f"run.probe_summary missing {key}")
                elif key == "valid_pairs":
                    if not strict_int(probe_summary[key]) or \
                            probe_summary[key] <= 0:
                        problems.append("run.probe_summary valid_pairs "
                                        "invalid")
                elif not finite_number(probe_summary[key]):
                    problems.append(
                        f"run.probe_summary.{key} not finite")
        if not isinstance(fresh_probe_summary, dict):
            problems.append(
                "block run block_probe_fresh_slice_summary missing")
        else:
            for key in ("pred_effective_rank", "pred_energy_fraction",
                        "pred_mean_cosine", "target_effective_rank",
                        "target_energy_fraction", "target_mean_cosine",
                        "prediction_gain", "block_loss", "copy_loss",
                        "valid_pairs"):
                if key not in fresh_probe_summary:
                    problems.append(
                        f"run.block_probe_fresh_slice_summary missing {key}")
                elif key == "valid_pairs":
                    if not strict_int(fresh_probe_summary[key]) or \
                            fresh_probe_summary[key] <= 0:
                        problems.append(
                            "run.block_probe_fresh_slice_summary valid_pairs "
                            "invalid")
                elif not finite_number(fresh_probe_summary[key]):
                    problems.append(
                        f"run.block_probe_fresh_slice_summary.{key} not "
                        "finite")
    if not isinstance(hidden_summary, dict):
        problems.append("run.hidden_rank_summary missing")
    else:
        for key in ("probe_effective_rank", "probe_energy_fraction",
                    "probe_mean_cosine", "fresh_effective_rank",
                    "fresh_energy_fraction", "fresh_mean_cosine"):
            if key not in hidden_summary:
                problems.append(f"run.hidden_rank_summary missing {key}")
            elif not finite_number(hidden_summary[key]):
                problems.append(
                    f"run.hidden_rank_summary.{key} not finite")
        for key in ("probe_samples", "fresh_samples"):
            if key not in hidden_summary or \
                    not strict_int(hidden_summary[key]) or \
                    hidden_summary[key] <= 0:
                problems.append(f"run.hidden_rank_summary.{key} invalid")
        for key in ("probe_window_token_sha256",
                    "fresh_windows_sha256"):
            if not is_hex64(hidden_summary.get(key)):
                problems.append(
                    f"run.hidden_rank_summary.{key} invalid")
    if eval_report is not None:
        dev = ((eval_report.get("slice_results") or {})
               .get(EXPECTED_SLICE_NAME) if isinstance(eval_report, dict)
               else None)
        if isinstance(dev, dict):
            if finite_number(run.get("eval_loss")) and \
                    finite_number(dev.get("loss")) and \
                    abs(float(run["eval_loss"]) - float(dev["loss"])) > 1e-12:
                problems.append("run.eval_loss != eval dev_r20.loss")
            if run.get("eval_dev_slice_sha256") != dev.get("sha256"):
                problems.append("run eval slice sha != eval dev_r20.sha256")
        e0 = eval_report.get("e0") if isinstance(eval_report, dict) else None
        if isinstance(e0, dict) and finite_number(e0.get("loss")):
            if finite_number(run.get("e0_loss")) and \
                    abs(float(run["e0_loss"]) - float(e0["loss"])) > 1e-12:
                problems.append("run.e0_loss != eval e0.loss")
        probe = eval_report.get("probes") if isinstance(eval_report, dict) \
            else None
        fresh_probe = eval_report.get("block_probe_fresh_slice") \
            if isinstance(eval_report, dict) else None
        hp = (eval_report.get("hidden_probe") or {}) \
            if isinstance(eval_report, dict) else {}
        if arm == "base":
            if probe is not None or fresh_probe is not None:
                problems.append("base eval has probes but run expects none")
        else:
            if isinstance(probe, dict) and isinstance(probe_summary, dict):
                pairs = (
                    ("pred_effective_rank", probe.get("pred_effective_rank")),
                    ("pred_energy_fraction",
                     probe.get("pred_energy_fraction")),
                    ("pred_mean_cosine", probe.get("pred_mean_cosine")),
                    ("target_effective_rank",
                     probe.get("target_effective_rank")),
                    ("target_energy_fraction",
                     probe.get("target_energy_fraction")),
                    ("target_mean_cosine", probe.get("target_mean_cosine")),
                    ("prediction_gain", probe.get("prediction_gain")),
                    ("block_loss", probe.get("block_loss")),
                    ("copy_loss", probe.get("copy_loss")),
                    ("valid_pairs", probe.get("valid_pairs")),
                )
                for key, val in pairs:
                    rv = probe_summary.get(key)
                    if key == "valid_pairs":
                        if rv != val:
                            problems.append(
                                "run.probe_summary valid_pairs != eval")
                    elif finite_number(rv) and finite_number(val) and \
                            abs(float(rv) - float(val)) > 1e-12:
                        problems.append(
                            f"run.probe_summary.{key} != eval probe")
            if isinstance(fresh_probe, dict) and \
                    isinstance(fresh_probe_summary, dict):
                pairs = (
                    ("pred_effective_rank",
                     fresh_probe.get("pred_effective_rank")),
                    ("pred_energy_fraction",
                     fresh_probe.get("pred_energy_fraction")),
                    ("pred_mean_cosine",
                     fresh_probe.get("pred_mean_cosine")),
                    ("target_effective_rank",
                     fresh_probe.get("target_effective_rank")),
                    ("target_energy_fraction",
                     fresh_probe.get("target_energy_fraction")),
                    ("target_mean_cosine",
                     fresh_probe.get("target_mean_cosine")),
                    ("prediction_gain", fresh_probe.get("prediction_gain")),
                    ("block_loss", fresh_probe.get("block_loss")),
                    ("copy_loss", fresh_probe.get("copy_loss")),
                    ("valid_pairs", fresh_probe.get("valid_pairs")),
                )
                for key, val in pairs:
                    rv = fresh_probe_summary.get(key)
                    if key == "valid_pairs":
                        if rv != val:
                            problems.append(
                                "run.block_probe_fresh_slice_summary "
                                "valid_pairs != eval")
                    elif finite_number(rv) and finite_number(val) and \
                            abs(float(rv) - float(val)) > 1e-12:
                        problems.append(
                            "run.block_probe_fresh_slice_summary."
                            f"{key} != eval")
        if isinstance(hp, dict) and isinstance(hidden_summary, dict):
            hp_fixed = hp.get("probe") or {}
            hp_fresh = hp.get("fresh_slice") or {}
            pairs = (
                ("probe_effective_rank", hp_fixed.get("effective_rank")),
                ("probe_energy_fraction", hp_fixed.get("energy_fraction")),
                ("probe_mean_cosine", hp_fixed.get("mean_cosine")),
                ("fresh_effective_rank", hp_fresh.get("effective_rank")),
                ("fresh_energy_fraction", hp_fresh.get("energy_fraction")),
                ("fresh_mean_cosine", hp_fresh.get("mean_cosine")),
            )
            for key, val in pairs:
                rv = hidden_summary.get(key)
                if finite_number(rv) and finite_number(val) and \
                        abs(float(rv) - float(val)) > 1e-12:
                    problems.append(
                        f"run.hidden_rank_summary.{key} != eval hidden probe")
            for rkey, eval_key, src in (
                    ("probe_samples", "samples", hp_fixed),
                    ("fresh_samples", "samples", hp_fresh)):
                if rkey in hidden_summary and src.get(eval_key) != \
                        hidden_summary[rkey]:
                    problems.append(
                        f"run.hidden_rank_summary.{rkey} != eval")
            if hidden_summary.get("probe_window_token_sha256") != \
                    hp.get("probe_window_token_sha256"):
                problems.append(
                    "run.hidden_rank_summary.probe window hash != eval")
            if hidden_summary.get("fresh_windows_sha256") != \
                    hp.get("fresh_slice_windows_sha256"):
                problems.append(
                    "run.hidden_rank_summary.fresh window hash != eval")
        rsha = eval_report.get("checkpoint_model_pt_sha256") \
            if isinstance(eval_report, dict) else None
        if rsha is not None and run.get("checkpoint_sha256") != rsha:
            problems.append("run checkpoint_sha256 != eval checkpoint sha")
        if isinstance(eval_report, dict) and isinstance(probe, dict) and \
                arm != "base":
            if probe.get("head_params") != run.get("head_params"):
                problems.append("eval probe head_params != run head_params")
            if probe.get("ema_projector_params") != \
                    run.get("ema_projector_params"):
                problems.append(
                    "eval probe ema_projector_params != run ema params")
        if isinstance(eval_report, dict):
            if eval_report.get("trunk_state_sha256") != \
                    run.get("trunk_state_sha256"):
                problems.append("eval trunk_state_sha256 != run final hash")
            if eval_report.get("trunk_params") != run.get("trunk_params"):
                problems.append("eval trunk_params != run trunk_params")
            if eval_report.get("head_params") != run.get("head_params"):
                problems.append("eval head_params != run head_params")
            if eval_report.get("ema_projector_params") != \
                    run.get("ema_projector_params"):
                problems.append(
                    "eval ema_projector_params != run ema project params")
            if eval_report.get("extra_params_incl_frozen") != \
                    run.get("extra_params_incl_frozen"):
                problems.append(
                    "eval extra_params_incl_frozen != run extra params")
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
