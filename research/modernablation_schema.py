"""Shared fail-closed config and artifact validation for the pre-registered
modern block component ablation screen.

This is a single-seed, config-only screening package for the merged modern
block components (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
attention). Active arms are the ``modern_full`` control (the confirmed modern
preset) plus six leave-one-out arms that remove exactly one component each at
(where needed) a pre-registered capacity-matched ``ff``. All arms share the
frozen dense63m baseline (seed 20261226, eval loss 3.3584678508341312) reused
from Architecture Screen 1/2.

Dependencies: Python standard library only. Copied into the pod bundle and
imported by the runner, bundle builder and local aggregate.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_ROUND = "modern_block_ablation_v1"
EXPECTED_PHASE = "modern_block_ablation"
EXPECTED_NAME = "modern_block_ablation_63m_20261226"
EXPECTED_BASE_COMMIT = "f5d8a8cd9d013ae3a6ebe3d1116a4d71ed3c1a98"
EXPECTED_SEED = 20261226
EXPECTED_THRESHOLD_NATS = 0.01
EXPECTED_RETENTION_MARGIN_NATS = 0.01
THRESHOLD_FLOAT_TOLERANCE_NATS = 1e-12

BASELINE_LOSS = 3.3584678508341312
BASELINE_PARAMS = 63389184
MODERN_FULL_PARAMS = 63027047
CAPACITY_TOLERANCE_PCT = 1.0

HAVE_ARM = "modern_full"
LEAVE_ONE_OUT_ARMS = (
    "loo_rope",
    "loo_rmsnorm",
    "loo_swiglu",
    "loo_qk_norm",
    "loo_value_residual",
    "loo_gated_attn",
)
EXPECTED_ARMS = (HAVE_ARM,) + LEAVE_ONE_OUT_ARMS
FEATURES = ("rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
            "gated_attn")
# Complete local import closure copied and pinned for every arm:
# train_dense_lm -> atomzero.muon, atomzero.transformer ->
# atomzero.gated_deltanet (top-level) and atomzero.ttt_memory (constructor);
# eval_pretrain -> research.adapter_runtime -> atomzero.lora.
ARM_EXTRA_FILES = (
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/muon.py",
    "src/atomzero/ttt_memory.py",
)
SRC_IMPORT_CLOSURE = (
    "src/atomzero/__init__.py",
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/lora.py",
    "src/atomzero/muon.py",
    "src/atomzero/transformer.py",
    "src/atomzero/ttt_memory.py",
)

EXPECTED_SOURCE = {
    "branch": "research/modern-block-ablation",
    "worktree_name": "modern_ablation_wt",
    "worktree": (
        "C:/Users/biris/AppData/Local/Temp/opencode/modern_ablation_wt"
    ),
    "commit": EXPECTED_BASE_COMMIT,
    "doc": "docs/MODERN_BLOCK_UPGRADES.md",
}

EXPECTED_BASELINE = {
    "name": "dense63m",
    "family": "dense",
    "params": BASELINE_PARAMS,
    "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
    "eval_loss": BASELINE_LOSS,
    "eval_metric": "loss",
    "eval_windows": 64,
    "eval_seq": 512,
}

EXPECTED_CAPACITY_MATCH = {
    "baseline_params": BASELINE_PARAMS,
    "tolerance_pct": CAPACITY_TOLERANCE_PCT,
}

EXPECTED_CORPUS = {
    "source": (
        "https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/"
        "resolve/main/tokens.bin"
    ),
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
EXPECTED_EVAL = {
    "script": "research/eval_pretrain.py",
    "windows": 64,
    "seq": 512,
    "tokenizer": "data/chat_en_bpe8k.json",
    "metric": "loss",
    "device": "cuda",
}
EXPECTED_RUNNER = {
    "max_arm_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}
EXPECTED_RUNNER_WORKSPACE = "/workspace/modernablation"
EXPECTED_BUDGET = {
    "pod_gpu": "1x RTX 4090",
    "pod_count": 1,
    "sequential_arms": 7,
    "price_per_hour_usd": 0.30,
    "estimated_wall_hours": 7.5,
    "estimated_cost_usd": 2.25,
    "ttl_hours": 12.0,
    "spend_cap_usd": 3.60,
}

COMMON_TRAIN_FLAGS = {
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint",
}
FORBIDDEN_RECIPE_FLAGS = (
    "--max-tokens", "--total-steps", "--init", "--hf-ckpt-repo",
    "--ddp", "--grad-bucket", "--resume", "--optimizer", "--muon-lr",
    "--muon-momentum", "--muon-ns-steps", "--muon-wd", "--muon-scale",
    "--muon-no-nesterov", "--memory-module", "--ttt-layers", "--ttt-every",
    "--ttt-mode", "--ttt-chunk", "--ttt-heads", "--ttt-eps",
    "--ttt-no-learnable-init", "--linear-attn-ratio", "--hybrid-ratio",
    "--hybrid-layers", "--linear-attn-impl", "--linear-attn-chunk-size",
    "--linear-attn-conv-kernel", "--speedrun-tricks", "--smear-gate",
    "--unet-skips", "--bigram-hash", "--bigram-buckets", "--arch",
)
EVAL_FLAGS_WITH_VALUE = {
    "--checkpoint", "--corpus", "--tokenizer", "--seq", "--windows",
    "--device", "--out",
}


def _make_arm(arm_name: str, *, role: str, dropped: str | None, ff: int,
              expected_params: int, cli_args: list[str],
              flags: dict, description: str,
              caveats: list[str]) -> dict:
    subset = {
        "vocab": 8192,
        "dim": 768,
        "layers": 8,
        "heads": 12,
        "ff": ff,
        "max_seq": 512,
        "causal_sdpa": True,
        "modern_block": bool(arm_name == HAVE_ARM),
        "logit_softcap": 0.0,
    }
    for key in FEATURES:
        subset[key] = bool(flags[key])
    delta_pct = round(
        (expected_params - BASELINE_PARAMS) / BASELINE_PARAMS * 100.0, 4)
    return {
        "family": "architecture_ablation",
        "role": role,
        "dropped_component": dropped,
        "description": description,
        "source": dict(EXPECTED_SOURCE),
        "extra_files": list(ARM_EXTRA_FILES),
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": ff},
        "expected_params": expected_params,
        "param_delta_vs_baseline_pct": delta_pct,
        "param_matched": True,
        "cli_args": list(cli_args),
        "documented_defaults": {
            "modern_block": bool(arm_name == HAVE_ARM),
            **{key: bool(flags[key]) for key in FEATURES},
            "logit_softcap": 0.0,
            "ff": ff,
            "optimizer": "adamw",
            "lr": 6e-4,
            "warmup": 16,
        },
        "expected_config_subset": subset,
        "caveats": list(caveats),
    }


ALL_FEATURES_ON = {key: True for key in FEATURES}
ALL_FEATURES_OFF = {key: False for key in FEATURES}

ARM_SPECS: dict[str, dict] = {}
ARM_SPECS[HAVE_ARM] = _make_arm(
    HAVE_ARM, role="control", dropped=None, ff=2048,
    expected_params=MODERN_FULL_PARAMS,
    cli_args=["--modern-block"],
    flags=ALL_FEATURES_ON,
    description=(
        "Modern-full control: dense 63M width/depth/heads with the confirmed "
        "modern block preset (--modern-block: RoPE, RMSNorm, SwiGLU, QK-norm, "
        "value residual, gated attention), ff=2048, 63,027,047 params "
        "(-0.5713% vs dense 63,389,184). Same architecture as the confirmed "
        "modern-block package."
    ),
    caveats=[
        "Control arm for component attribution; exact confirmed modern-block "
        "architecture/flags (64-bit config) at frozen 400,031,744-token "
        "recipe. Not a new confirmation: single seed screening only.",
        "Modern block is ~2x slower than the dense baseline; wall time and "
        "tok/s are reported for context and final eval loss is the gate "
        "metric.",
    ],
)
for _component in FEATURES:
    _name = f"loo_{_component}"
    _flags = {key: (key != _component) for key in FEATURES}
    _cli = [
        {
            "rope": "--rope",
            "rmsnorm": "--rmsnorm",
            "swiglu": "--swiglu",
            "qk_norm": "--qk-norm",
            "value_residual": "--value-residual",
            "gated_attn": "--gated-attn",
        }[key]
        for key in FEATURES if key != _component
    ]
    _ff = 3099 if _component == "swiglu" else 2048
    if _component == "swiglu":
        _params = 63389759
        _extra_caveat = (
            "Removing SwiGLU reverts to the dense GELU MLP; ff=3099 is the "
            "pre-registered capacity-matched integer width (63,389,759 "
            "params, +575 / +0.0009% vs dense baseline). This isolates a "
            "width-matched SwiGLU-vs-GELU-MLP comparison, not the same ff."
        )
    elif _component == "rope":
        _params = 63420263
        _extra_caveat = (
            "Removing RoPE restores the learned 512x768 positional table "
            "(+393,216 params; 63,420,263, +0.0490% vs baseline, within the "
            "1.0% capacity tolerance)."
        )
    elif _component == "rmsnorm":
        _params = 63040103
        _extra_caveat = (
            "Removing RMSNorm restores LayerNorm weight+bias on all 17 norms "
            "(+13,056 params; 63,040,103, -0.5507% vs baseline)."
        )
    elif _component == "qk_norm":
        _params = 63026023
        _extra_caveat = (
            "Removing QK-norm drops per-head q_norm/k_norm (2*64 params per "
            "layer = 1,024 total; 63,026,023 params, -0.5729% vs baseline)."
        )
    elif _component == "value_residual":
        _params = 63027040
        _extra_caveat = (
            "Removing value residual drops seven scalar value_gate params; "
            "63,027,040 params (-0.5713% vs baseline)."
        )
    else:  # gated_attn
        _params = 62953223
        _extra_caveat = (
            "Removing gated attention drops the Linear(dim, heads) "
            "attn_gate per layer (73,824 params; 62,953,223, -0.6878% vs "
            "baseline)."
        )
    ARM_SPECS[_name] = _make_arm(
        _name, role="leave_one_out", dropped=_component, ff=_ff,
        expected_params=_params, cli_args=_cli, flags=_flags,
        description=(
            f"Leave-one-out modern block without {_component}: the other five "
            f"modern components enabled via individual flags (no "
            f"--modern-block preset) at ff={_ff}, {_params:,d} params, "
            "capacity-matched to dense63m within the frozen 1.0% tolerance."
        ),
        caveats=[
            _extra_caveat,
            "Single-seed screening contrast vs modern_full; never drop this "
            "component from a product candidate without multi-seed paired "
            "confirmation if the contrast exceeds the +/-0.01 nats screening "
            "margin.",
        ],
    )

DEFERRED_ARMS = {
    "add_rope": {
        "cli_args": ["--rope"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
        "expected_params": 62995968,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 3072,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": True, "rmsnorm": False, "swiglu": False,
            "qk_norm": False, "value_residual": False, "gated_attn": False,
            "logit_softcap": 0.0,
        },
    },
    "add_rmsnorm": {
        "cli_args": ["--rmsnorm"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
        "expected_params": 63376128,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 3072,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": False, "rmsnorm": True, "swiglu": False,
            "qk_norm": False, "value_residual": False, "gated_attn": False,
            "logit_softcap": 0.0,
        },
    },
    "add_swiglu": {
        "cli_args": ["--swiglu"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 2048},
        "expected_params": 63358464,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 2048,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": False, "rmsnorm": False, "swiglu": True,
            "qk_norm": False, "value_residual": False, "gated_attn": False,
            "logit_softcap": 0.0,
        },
    },
    "add_qk_norm": {
        "cli_args": ["--qk-norm"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
        "expected_params": 63390208,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 3072,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": False, "rmsnorm": False, "swiglu": False,
            "qk_norm": True, "value_residual": False, "gated_attn": False,
            "logit_softcap": 0.0,
        },
    },
    "add_value_residual": {
        "cli_args": ["--value-residual"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
        "expected_params": 63389191,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 3072,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": False, "rmsnorm": False, "swiglu": False,
            "qk_norm": False, "value_residual": True, "gated_attn": False,
            "logit_softcap": 0.0,
        },
    },
    "add_gated_attn": {
        "cli_args": ["--gated-attn"],
        "model": {"dim": 768, "layers": 8, "heads": 12, "ff": 3072},
        "expected_params": 63463008,
        "expected_config_subset": {
            "vocab": 8192, "dim": 768, "layers": 8, "heads": 12, "ff": 3072,
            "max_seq": 512, "causal_sdpa": True, "modern_block": False,
            "rope": False, "rmsnorm": False, "swiglu": False,
            "qk_norm": False, "value_residual": False, "gated_attn": True,
            "logit_softcap": 0.0,
        },
    },
}

EXPECTED_RUN_ORDER = list(EXPECTED_ARMS)


def finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def is_strict_int(value, expected: int | None = None) -> bool:
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    return True if expected is None else value == expected


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def canonical_config_sha256(cfg: dict) -> str:
    data = json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode(
        "utf-8")
    return hashlib.sha256(data).hexdigest()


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


def expected_tokens(cfg: dict) -> int:
    recipe = cfg["recipe"]
    return (int(recipe["steps"]) * int(recipe["batch"])
            * int(recipe["grad_accum"]) * int(recipe["seq"]))


def arm_spec_for(cfg: dict, arm_name: str) -> dict:
    return cfg["arms"][arm_name]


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
        elif isinstance(want, dict):
            _check_exact_mapping(got, want, f"{label}.{key}", problems,
                                 allow_extra=allow_extra)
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
            and wt_name and Path(wt).name != wt_name:
        problems.append(
            f"arms.{arm_name}.source.worktree basename {Path(wt).name!r} "
            f"!= worktree_name {wt_name!r}")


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
                problems.append(
                    f"arms.{arm_name}.param_matched must be true within "
                    f"tolerance")
            got_pct = arm.get("param_delta_vs_baseline_pct")
            if not finite_number(got_pct) or (
                    abs(float(got_pct) - delta_pct) > 1e-4):
                problems.append(
                    f"arms.{arm_name}.param_delta_vs_baseline_pct="
                    f"{got_pct!r} inconsistent with computed "
                    f"{delta_pct:.6f}%")
    return problems


def _validate_deferred_arms(cfg: dict, problems: list[str]) -> None:
    deferred = cfg.get("deferred_arms")
    if not isinstance(deferred, dict):
        problems.append("deferred_arms must be an object")
        return
    if deferred.get("status") != "deferred":
        problems.append("deferred_arms.status must be 'deferred'")
    for key in ("why", "logit_softcap_note"):
        val = deferred.get(key)
        if not isinstance(val, str) or not val.strip():
            problems.append(f"deferred_arms.{key} must be non-empty string")
    arms = deferred.get("arms")
    if not isinstance(arms, dict):
        problems.append("deferred_arms.arms must be an object")
        return
    if set(arms) != set(DEFERRED_ARMS):
        problems.append(
            f"deferred_arms.arms keys={sorted(arms)!r} expected "
            f"{sorted(DEFERRED_ARMS)!r}")
        return
    for name, want in DEFERRED_ARMS.items():
        got = arms.get(name)
        if not isinstance(got, dict):
            problems.append(f"deferred_arms.arms.{name} must be an object")
            continue
        for key in ("cli_args", "model", "expected_params",
                    "expected_config_subset"):
            if got.get(key) != want[key]:
                problems.append(
                    f"deferred_arms.arms.{name}.{key}={got.get(key)!r} "
                    f"expected {want[key]!r}")


def validate_config(cfg) -> list[str]:
    """Validate a frozen ablation config; return a list of problems."""
    problems: list[str] = []
    if not isinstance(cfg, dict):
        return ["config is not an object"]

    if cfg.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        problems.append(
            f"schema_version={cfg.get('schema_version')!r} expected "
            f"{EXPECTED_SCHEMA_VERSION}")
    for key, want in (("round", EXPECTED_ROUND), ("phase", EXPECTED_PHASE),
                      ("name", EXPECTED_NAME),
                      ("base_commit", EXPECTED_BASE_COMMIT),
                      ("seed", EXPECTED_SEED)):
        if cfg.get(key) != want:
            problems.append(f"{key}={cfg.get(key)!r} expected {want!r}")
    for key in ("purpose", "created_utc", "harness_note"):
        val = cfg.get(key)
        if not isinstance(val, str) or not val.strip():
            problems.append(f"{key} must be a non-empty string")

    _check_exact_mapping(cfg.get("capacity_match"), EXPECTED_CAPACITY_MATCH,
                         "capacity_match", problems)
    cm = cfg.get("capacity_match")
    if isinstance(cm, dict):
        if not isinstance(cm.get("criterion"), str) or not cm["criterion"].strip():
            problems.append("capacity_match.criterion must be non-empty")

    _check_exact_mapping(cfg.get("baseline"), EXPECTED_BASELINE, "baseline",
                         problems)
    baseline = cfg.get("baseline")
    if isinstance(baseline, dict):
        for key in ("source", "protocol", "reconstruction_caveat", "note"):
            if not isinstance(baseline.get(key), str) or not baseline[key].strip():
                problems.append(f"baseline.{key} must be a non-empty string")

    for label, expected in (
        ("corpus", EXPECTED_CORPUS),
        ("recipe", EXPECTED_RECIPE),
        ("eval", EXPECTED_EVAL),
    ):
        _check_exact_mapping(cfg.get(label), expected, label, problems)
        obj = cfg.get(label)
        if isinstance(obj, dict):
            if not isinstance(obj.get("note"), str) or not obj["note"].strip():
                problems.append(f"{label}.note must be a non-empty string")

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
        for key in ("family", "role", "dropped_component"):
            if arm.get(key) != want[key]:
                problems.append(
                    f"arms.{arm_name}.{key}={arm.get(key)!r} expected "
                    f"{want[key]!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        _check_source(arm.get("source"), arm_name, want["source"], problems)
        for key in ("extra_files", "model", "expected_params",
                    "param_delta_vs_baseline_pct", "param_matched",
                    "cli_args", "documented_defaults",
                    "expected_config_subset"):
            if arm.get(key) != want[key]:
                problems.append(
                    f"arms.{arm_name}.{key}={arm.get(key)!r} expected "
                    f"{want[key]!r}")
        caveats = arm.get("caveats")
        if not isinstance(caveats, list) or not caveats or not all(
                isinstance(x, str) and x.strip() for x in caveats):
            problems.append(
                f"arms.{arm_name}.caveats must be a non-empty list of strings")

    # Flag combinations: LOO arms must not use the preset and must set exactly
    # the five remaining modern flags; modern_full must use only --modern-block.
    for arm_name in EXPECTED_ARMS:
        arm = arms.get(arm_name)
        if not isinstance(arm, dict):
            continue
        cli = arm.get("cli_args")
        if isinstance(cli, list):
            flags = [x for x in cli if isinstance(x, str)
                     and x.startswith("--")]
            if arm_name == HAVE_ARM:
                if cli != ["--modern-block"]:
                    problems.append(
                        "arms.modern_full.cli_args must be ['--modern-block']")
            else:
                dropped = ARM_SPECS[arm_name]["dropped_component"]
                want_flags = {
                    {
                        "rope": "--rope", "rmsnorm": "--rmsnorm",
                        "swiglu": "--swiglu", "qk_norm": "--qk-norm",
                        "value_residual": "--value-residual",
                        "gated_attn": "--gated-attn",
                    }[key]
                    for key in FEATURES if key != dropped
                }
                if "--modern-block" in flags or "--arch" in flags:
                    problems.append(
                        f"arms.{arm_name}.cli_args must not use the preset")
                if set(flags) != want_flags:
                    problems.append(
                        f"arms.{arm_name}.cli_args flags {sorted(flags)!r} "
                        f"expected {sorted(want_flags)!r}")

    problems.extend(capacity_match_problems(cfg))

    run_order = cfg.get("run_order")
    if not isinstance(run_order, list) or tuple(run_order) != tuple(
            EXPECTED_RUN_ORDER):
        problems.append(
            f"run_order={run_order!r} expected {EXPECTED_RUN_ORDER!r}")

    decision = cfg.get("decision")
    expected_decision = {
        "threshold_nats": EXPECTED_THRESHOLD_NATS,
        "retention_margin_nats": EXPECTED_RETENTION_MARGIN_NATS,
        "modern_control_arm": HAVE_ARM,
        "require_all_arms": True,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
    }
    if not isinstance(decision, dict):
        problems.append("decision must be an object")
    else:
        _check_exact_mapping(decision, expected_decision, "decision",
                             problems)
        for key in ("rule", "screening_rule", "no_claim", "fairness",
                    "promotion", "multiple_comparison_note"):
            val = decision.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"decision.{key} must be a non-empty string")
        no_claim = str(decision.get("no_claim") or "").lower()
        for needle in ("screening", "not a release", "asi", "terminal-bench"):
            if needle not in no_claim:
                problems.append(
                    "decision.no_claim must state screening-only and "
                    "not-a-release/ASI/Terminal-Bench wording")
                break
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
        for key in ("skip_arm_if", "partial_training", "failed_policy", "note"):
            val = resume.get(key)
            if not isinstance(val, str) or not val.strip():
                problems.append(f"resume.{key} must be a non-empty string")

    runner = cfg.get("runner")
    if not isinstance(runner, dict):
        problems.append("runner must be an object")
    else:
        if runner.get("workspace") != EXPECTED_RUNNER_WORKSPACE:
            problems.append(
                f"runner.workspace={runner.get('workspace')!r} expected "
                f"{EXPECTED_RUNNER_WORKSPACE!r}")
        _check_exact_mapping(runner, EXPECTED_RUNNER, "runner", problems)
        if not isinstance(runner.get("note"), str) or not runner["note"].strip():
            problems.append("runner.note must be a non-empty string")

    budget = cfg.get("budget")
    if not isinstance(budget, dict):
        problems.append("budget must be an object")
    else:
        _check_exact_mapping(budget, EXPECTED_BUDGET, "budget", problems)
        if not isinstance(budget.get("note"), str) or not budget["note"].strip():
            problems.append("budget.note must be a non-empty string")
        est = budget.get("estimated_cost_usd")
        cap = budget.get("spend_cap_usd")
        if finite_number(est) and finite_number(cap) and float(est) > float(cap):
            problems.append("budget.estimated_cost_usd exceeds spend_cap_usd")
        wall = budget.get("estimated_wall_hours")
        ttl = budget.get("ttl_hours")
        if finite_number(wall) and finite_number(ttl) and float(ttl) < float(wall):
            problems.append("budget.ttl_hours must be >= estimated_wall_hours")
        if is_strict_int(budget.get("sequential_arms"), len(EXPECTED_ARMS)) is False:
            problems.append(
                f"budget.sequential_arms={budget.get('sequential_arms')!r} "
                f"expected {len(EXPECTED_ARMS)}")
        if is_strict_int(budget.get("pod_count"), 1) is False:
            problems.append("budget.pod_count must be 1")

    _validate_deferred_arms(cfg, problems)
    return problems


def _arg_value(cmd: list, flag: str):
    for idx, token in enumerate(cmd[:-1]):
        if token == flag:
            return cmd[idx + 1]
    return None


def _flag_counts(cmd: list) -> dict[str, int]:
    counts: dict[str, int] = {}
    for tok in cmd:
        if isinstance(tok, str) and tok.startswith("--"):
            key = tok.split("=", 1)[0]
            counts[key] = counts.get(key, 0) + 1
    return counts


def _contains_sequence(cmd: list, seq: list) -> bool:
    if not seq:
        return True
    n = len(seq)
    for i in range(0, max(0, len(cmd) - n) + 1):
        if cmd[i:i + n] == seq:
            return True
    return False


def _validate_train_cmd(cmd, cfg: dict, arm_name: str,
                        problems: list[str]) -> None:
    arm = arm_spec_for(cfg, arm_name)
    recipe = cfg["recipe"]
    model = arm["model"]
    prefix = f"{arm_name}: run.cmd"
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
        "--seed": str(cfg["seed"]),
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


def _validate_eval_cmd(cmd, cfg: dict, arm_name: str,
                       problems: list[str]) -> None:
    ev = cfg["eval"]
    prefix = f"{arm_name}: run.eval_cmd"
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
        if arm_name not in Path(ckpt).parts:
            problems.append(
                f"{prefix} --checkpoint path does not belong to {arm_name}")
    out_path = _arg_value(cmd, "--out") or ""
    if out_path:
        if Path(out_path).name not in ("eval.json", "eval.json.tmp"):
            problems.append(f"{prefix} --out unexpected basename")
        if arm_name not in Path(out_path).parts:
            problems.append(
                f"{prefix} --out path does not belong to {arm_name}")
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
    if entry_config.get("causal_sdpa") is not True:
        problems.append(f"{prefix}.causal_sdpa must be true")
    if entry_config.get("modern_block") is not subset["modern_block"]:
        problems.append(
            f"{prefix}.modern_block={entry_config.get('modern_block')!r} "
            f"expected {subset['modern_block']!r}")
    cap = entry_config.get("logit_softcap", 0.0)
    if not finite_number(cap) or abs(float(cap)) > 1e-12:
        problems.append(f"{prefix}.logit_softcap={cap!r} expected 0.0")
    # Other merged opt-in families must stay off/absent on every arm.
    ratio = entry_config.get("linear_attn_ratio", 0.0)
    if finite_number(ratio) and abs(float(ratio)) > 1e-12:
        problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
    ttt = entry_config.get("ttt")
    if isinstance(ttt, dict) and ttt.get("enabled") is True:
        problems.append(f"{prefix}.ttt must be disabled/absent")
    for key in ("speedrun_tricks", "smear_gate", "unet_skips",
                "bigram_hash"):
        if entry_config.get(key) is True:
            problems.append(f"{prefix}.{key} must be false/absent")


def validate_eval_report(cfg: dict, arm_name: str,
                         eval_obj) -> tuple[dict | None, float | None,
                                            list[str]]:
    """Validate an eval.json object; used by runner before promotion."""
    problems: list[str] = []
    if arm_name not in cfg.get("arms", {}):
        return None, None, [f"{arm_name}: unknown arm {arm_name!r}"]
    arm = arm_spec_for(cfg, arm_name)
    expected_params = int(arm.get("expected_params"))
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    ev = cfg["eval"]
    if not isinstance(eval_obj, (dict, list)):
        return None, None, [f"{arm_name}: eval.json must be object or list"]
    if isinstance(eval_obj, list):
        if len(eval_obj) != 1:
            problems.append(
                f"{arm_name}: eval.json list must contain exactly 1 entry, "
                f"got {len(eval_obj)}")
            return None, None, problems
        entry = eval_obj[0]
    else:
        entry = eval_obj
    if not isinstance(entry, dict):
        problems.append(f"{arm_name}: eval entry must be a JSON object")
        return None, None, problems
    loss, _ = find_metric(entry)
    if loss is None:
        problems.append(f"{arm_name}: eval.json has no scalar loss")
    elif not math.isfinite(loss):
        problems.append(f"{arm_name}: non-finite eval loss {loss!r}")
        loss = None
    elif loss <= 0:
        problems.append(f"{arm_name}: eval loss must be > 0, got {loss!r}")
        loss = None
    for key in ("windows", "seq", "params", "step", "seen"):
        if key not in entry:
            problems.append(f"{arm_name}: eval.json missing {key}")
    if entry.get("windows") != int(ev["windows"]):
        problems.append(
            f"{arm_name}: eval windows={entry.get('windows')!r} "
            f"expected {ev['windows']}")
    if entry.get("seq") != int(ev["seq"]):
        problems.append(
            f"{arm_name}: eval seq={entry.get('seq')!r} expected {ev['seq']}")
    if not is_strict_int(entry.get("step"), steps):
        problems.append(
            f"{arm_name}: eval step={entry.get('step')!r} expected {steps}")
    if not is_strict_int(entry.get("seen"), tokens):
        problems.append(
            f"{arm_name}: eval seen={entry.get('seen')!r} expected {tokens}")
    if not is_strict_int(entry.get("params"), expected_params):
        problems.append(
            f"{arm_name}: eval params={entry.get('params')!r} "
            f"expected {expected_params}")
    for key, check in (("ppl", lambda v: finite_number(v) and float(v) > 0),
                       ("bpb", lambda v: finite_number(v) and float(v) >= 0)):
        if key in entry and not check(entry.get(key)):
            problems.append(f"{arm_name}: invalid eval {key} {entry.get(key)!r}")
    _validate_eval_config(entry.get("config"), arm_name, cfg, problems)
    return entry, loss, problems


def validate_run_artifacts(cfg: dict, arm_name: str,
                           run_dir: str | Path) -> dict:
    """Fail-closed validation of one arm's ``run.json`` + ``eval.json``."""
    run_dir = Path(run_dir)
    problems: list[str] = []
    record = {
        "arm": arm_name,
        "run_dir": str(run_dir),
        "valid": False,
        "status": "NO-DATA",
        "eval_loss": None,
        "ppl": None,
        "bpb": None,
        "params": None,
        "params_expected": None,
        "params_match": None,
        "capacity_matched": False,
        "train_wall_seconds": None,
        "tok_s": None,
        "corpus_sha256": None,
        "cli_args": None,
        "architecture_config": None,
        "config_matches_expected": None,
        "source_commit": None,
        "eval_entry": None,
        "run": None,
        "eval_json_sha256": None,
        "run_json_sha256": None,
        "problems": problems,
    }
    if arm_name not in cfg.get("arms", {}):
        problems.append(f"{arm_name}: unknown arm")
        return record
    arm = arm_spec_for(cfg, arm_name)
    record["params_expected"] = arm.get("expected_params")
    run_path = run_dir / "run.json"
    eval_path = run_dir / "eval.json"
    if not run_path.is_file():
        problems.append(f"{arm_name}: missing run.json")
    else:
        record["run_json_sha256"] = sha256_file(run_path)
    if not eval_path.is_file():
        problems.append(f"{arm_name}: missing eval.json")
    else:
        record["eval_json_sha256"] = sha256_file(eval_path)
    if problems:
        return record
    try:
        run = json.loads(run_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{arm_name}: corrupt run.json: {exc!r}")
        return record
    try:
        eval_obj = json.loads(eval_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{arm_name}: corrupt eval.json: {exc!r}")
        return record
    if not isinstance(run, dict):
        problems.append(f"{arm_name}: run.json must be an object")
        return record
    record["run"] = run
    tokens = expected_tokens(cfg)
    steps = int(cfg["recipe"]["steps"])
    expected_params = int(arm["expected_params"])
    expected_commit = (arm.get("source") or {}).get("commit")
    if run.get("schema_version") != 1:
        problems.append(
            f"{arm_name}: run.json schema_version={run.get('schema_version')!r}")
    if run.get("harness") != "modern_block_ablation":
        problems.append(
            f"{arm_name}: run.json harness={run.get('harness')!r}")
    for key, want in (("round", cfg.get("round")), ("name", cfg.get("name")),
                      ("arm", arm_name), ("seed", int(cfg["seed"])),
                      ("tokens", tokens), ("steps", steps)):
        if run.get(key) != want:
            problems.append(
                f"{arm_name}: run.json {key}={run.get(key)!r} expected {want!r}")
    wall = run.get("train_wall_seconds")
    if not finite_number(wall) or float(wall) < 0:
        problems.append(
            f"{arm_name}: invalid train_wall_seconds {wall!r}")
    else:
        record["train_wall_seconds"] = float(wall)
    if run.get("cli_args") != list(arm.get("cli_args", [])):
        problems.append(
            f"{arm_name}: run.json cli_args={run.get('cli_args')!r} "
            f"expected {arm.get('cli_args')!r}")
    record["cli_args"] = run.get("cli_args")
    if run.get("source_commit") != expected_commit:
        problems.append(
            f"{arm_name}: run.json source_commit={run.get('source_commit')!r} "
            f"expected {expected_commit!r}")
    record["source_commit"] = run.get("source_commit")
    if run.get("source") != arm.get("source"):
        problems.append(f"{arm_name}: run.json source mismatch")
    if run.get("model") != arm.get("model"):
        problems.append(f"{arm_name}: run.json model mismatch")
    if run.get("params_expected") != expected_params:
        problems.append(
            f"{arm_name}: run.json params_expected="
            f"{run.get('params_expected')!r} expected {expected_params}")
    if run.get("params") != expected_params or not is_strict_int(
            run.get("params")):
        problems.append(
            f"{arm_name}: run.json params={run.get('params')!r} "
            f"expected {expected_params}")
    if run.get("config_matches_expected") is not True:
        problems.append(
            f"{arm_name}: run.json config_matches_expected is not true")
    record["config_matches_expected"] = run.get("config_matches_expected")
    if run.get("expected_config_subset") != arm.get("expected_config_subset"):
        problems.append(
            f"{arm_name}: run.json expected_config_subset mismatch")
    arch_cfg = run.get("architecture_config")
    if not isinstance(arch_cfg, dict):
        problems.append(f"{arm_name}: run.json architecture_config missing")
    else:
        problems.extend(
            f"{arm_name}: run.architecture_config {p}"
            for p in config_subset_mismatches(
                arch_cfg, arm.get("expected_config_subset", {}),
                "run.architecture_config"))
        record["architecture_config"] = arch_cfg
    _validate_train_cmd(run.get("cmd"), cfg, arm_name, problems)
    _validate_eval_cmd(run.get("eval_cmd"), cfg, arm_name, problems)
    # Corpus provenance is pinned and fail-closed.
    corpus = run.get("corpus")
    if not isinstance(corpus, dict):
        problems.append(f"{arm_name}: run.json corpus metadata missing")
    else:
        for key, want in (("bytes", int(cfg["corpus"]["shard_bytes"])),
                          ("tokens", int(cfg["corpus"]["shard_tokens"])),
                          ("sha256", cfg["corpus"]["shard_sha256"])):
            if corpus.get(key) != want:
                problems.append(
                    f"{arm_name}: run.json corpus.{key}={corpus.get(key)!r} "
                    f"expected {want!r}")
        if not isinstance(corpus.get("path"), str) or not corpus["path"]:
            problems.append(f"{arm_name}: run.json corpus.path missing")
        record["corpus_sha256"] = corpus.get("sha256")
    # Validate eval report before comparing cross-file values.
    entry, eval_loss, eval_problems = validate_eval_report(
        cfg, arm_name, eval_obj)
    problems.extend(eval_problems)
    record["eval_entry"] = entry
    if isinstance(entry, dict):
        params = entry.get("params")
        record["params"] = params if is_strict_int(params) else None
        record["params_match"] = (
            is_strict_int(params) and int(params) == expected_params)
        if is_strict_int(params):
            delta_pct = ((int(params) - BASELINE_PARAMS) / BASELINE_PARAMS
                         * 100.0)
            record["capacity_matched"] = abs(delta_pct) <= (
                CAPACITY_TOLERANCE_PCT + 1e-12)
        for key in ("ppl", "bpb"):
            if finite_number(entry.get(key)):
                record[key] = float(entry[key])
        entry_loss = find_metric(entry)[0]
        if eval_loss is not None and entry_loss is not None:
            record["eval_loss"] = float(entry_loss)
    if "eval_loss" not in run or not finite_number(run.get("eval_loss")):
        problems.append(
            f"{arm_name}: run.json eval_loss missing or non-finite "
            f"({run.get('eval_loss')!r})")
    elif eval_loss is not None and abs(
            float(run["eval_loss"]) - float(eval_loss)) > 1e-9:
        problems.append(
            f"{arm_name}: run.json eval_loss={run.get('eval_loss')!r} "
            f"!= eval.json loss {eval_loss!r}")
    if "baseline_eval_loss" not in run or not finite_number(
            run.get("baseline_eval_loss")):
        problems.append(
            f"{arm_name}: run.json baseline_eval_loss missing or non-finite "
            f"({run.get('baseline_eval_loss')!r})")
    elif abs(float(run["baseline_eval_loss"]) - BASELINE_LOSS) > 1e-9:
        problems.append(
            f"{arm_name}: run.json baseline_eval_loss="
            f"{run.get('baseline_eval_loss')!r} != {BASELINE_LOSS!r}")
    if record["train_wall_seconds"] is not None and record[
            "train_wall_seconds"] > 0:
        record["tok_s"] = tokens / record["train_wall_seconds"]
    if not problems:
        record["valid"] = True
        record["status"] = "VALID"
    return record
