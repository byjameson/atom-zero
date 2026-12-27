"""Shared fail-closed config and artifact validation for the Architecture
Screen 2 capacity-matched multi-seed confirmation phases.

Two independent pre-registered confirmation phases (separate configs, separate
pods) confirm the Screen 2 winners against a fresh paired dense63m baseline:

* ``deltanet``: baseline (dense 63M, ff=3072) vs capacity-matched Gated
  DeltaNet 3:1 hybrid (L,L,L,F,L,L,L,F, chunk 64, conv kernel 4, ff=2771).
* ``ttt``: baseline (dense 63M, ff=3072) vs capacity-matched residual causal
  TTT memory (layers 0,2,4,6, residual, chunk 32, heads 12, learnable init,
  ff=2092).

Both phases use three fresh pre-registered seeds (20261230, 20261231,
20261232), six paired runs each (baseline then candidate per seed), the frozen
Screen 2 63M recipe, the same pinned 1 GB corpus-v6 shard, and the same
64-window held-out eval protocol.

The module is copied into each pod bundle and imported by the runner, the
aggregate and the bundle builder. It depends only on the Python standard
library.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

EXPECTED_SCHEMA_VERSION = 1
EXPECTED_ROUND = "architecture_screen2_confirmation_v1"
EXPECTED_BASE_COMMIT = "ae8559e5560c294812d2e93f59d73dcc2e472ae8"
EXPECTED_SEEDS = (20261230, 20261231, 20261232)
BASELINE_PARAMS = 63389184
CAPACITY_TOLERANCE_PCT = 0.5
EXPECTED_ALL_RUNS_REQUIRED = 6
EXPECTED_THRESHOLD_NATS = -0.01
EXPECTED_SCREEN2_CONFIG_SHA256 = (
    "3c14304725771c007aeb716953de6484698901bf29fdadff381a11e9a7fd0229"
)

SCREEN2_BASELINE_LOSS = 3.3584678508341312
BASELINE_SOURCE = {
    "branch": "research/looped-transformer-ablation",
    "worktree_name": "looped_transformer_wt",
    "worktree": "C:/Users/biris/AppData/Local/Temp/opencode/looped_transformer_wt",
    "commit": "723e5af4cdcab28731adfeeba4f5e431ee8291bd",
    "doc": "docs/LOOPED_TRANSFORMER_ABLATION.md",
}
BASELINE_MODEL = {"dim": 768, "layers": 8, "heads": 12, "ff": 3072}
BASELINE_EXPECTED_CONFIG_SUBSET = {
    "vocab": 8192,
    "dim": 768,
    "layers": 8,
    "heads": 12,
    "ff": 3072,
    "max_seq": 512,
}
BASELINE_DOCUMENTED_DEFAULTS = {
    "n_loop": 1,
    "dim": 768,
    "layers": 8,
    "heads": 12,
    "ff": 3072,
    "adamw_lr": 6e-4,
    "warmup": 16,
}

PHASE_SPECS = {
    "deltanet": {
        "name": "arch2_deltanet_confirmation_63m_20261227",
        "candidate_arm": "deltanet",
        "arms": ("baseline", "deltanet"),
        "expected_params": {"baseline": 63389184, "deltanet": 63388840},
        "param_delta_pct": {"baseline": 0.0, "deltanet": -0.000543},
        "family": {"baseline": "dense", "deltanet": "architecture"},
        "models": {
            "baseline": dict(BASELINE_MODEL),
            "deltanet": {"dim": 768, "layers": 8, "heads": 12, "ff": 2771},
        },
        "sources": {
            "baseline": dict(BASELINE_SOURCE),
            "deltanet": {
                "branch": "research/gated-deltanet-hybrid",
                "worktree_name": "gated_deltanet_wt",
                "worktree": (
                    "C:/Users/biris/AppData/Local/Temp/opencode/"
                    "gated_deltanet_wt"
                ),
                "commit": "069c0ed0db4148f36f3338cd03ffc7eb91388b71",
                "doc": "docs/GATED_DELTANET_HYBRID.md",
            },
        },
        "extra_files": {"baseline": [], "deltanet": ["src/atomzero/gated_deltanet.py"]},
        "cli_args": {
            "baseline": [],
            "deltanet": [
                "--linear-attn-ratio", "0.75",
                "--linear-attn-impl", "chunk",
                "--linear-attn-chunk-size", "64",
            ],
        },
        "expected_config_subset": {
            "baseline": dict(BASELINE_EXPECTED_CONFIG_SUBSET),
            "deltanet": {
                "vocab": 8192,
                "dim": 768,
                "layers": 8,
                "heads": 12,
                "ff": 2771,
                "max_seq": 512,
                "causal_sdpa": True,
                "linear_attn_ratio": 0.75,
                "hybrid_layers": None,
                "linear_attn_impl": "chunk",
                "linear_attn_chunk_size": 64,
                "linear_attn_conv_kernel": 4,
                "layer_types": [
                    "linear", "linear", "linear", "full",
                    "linear", "linear", "linear", "full",
                ],
            },
        },
        "documented_defaults": {
            "baseline": dict(BASELINE_DOCUMENTED_DEFAULTS),
            "deltanet": {
                "linear_attn_ratio": 0.75,
                "hybrid_layers": None,
                "layer_types": [
                    "linear", "linear", "linear", "full",
                    "linear", "linear", "linear", "full",
                ],
                "linear_attn_impl": "chunk",
                "linear_attn_chunk_size": 64,
                "linear_attn_conv_kernel": 4,
                "ff": 2771,
                "params_main": 63389184,
                "params_added": 3700752,
                "capacity_delta_params": -344,
            },
        },
        "workspace": "/workspace/arch2conf_deltanet",
        "ttl_hours": 10.0,
        "spend_cap_usd": 3.0,
        "screen2_reference": {
            "source_branch": "research/architecture-screen-2",
            "source_commit": EXPECTED_BASE_COMMIT,
            "config": "research/architecture_screen2_config.json",
            "config_sha256": EXPECTED_SCREEN2_CONFIG_SHA256,
            "results_doc": "docs/ARCHITECTURE_SCREEN_2_RESULTS.md",
            "seed": 20261226,
            "baseline_eval_loss": SCREEN2_BASELINE_LOSS,
            "arm_name": "deltanet75",
            "arm_eval_loss": 3.1544077657163143,
            "arm_delta_nats": -0.20406008511781693,
            "baseline_params": 63389184,
            "arm_params": 67089936,
        },
    },
    "ttt": {
        "name": "arch2_ttt_confirmation_63m_20261227",
        "candidate_arm": "ttt_res",
        "arms": ("baseline", "ttt_res"),
        "expected_params": {"baseline": 63389184, "ttt_res": 63384464},
        "param_delta_pct": {"baseline": 0.0, "ttt_res": -0.007446},
        "family": {"baseline": "dense", "ttt_res": "architecture"},
        "models": {
            "baseline": dict(BASELINE_MODEL),
            "ttt_res": {"dim": 768, "layers": 8, "heads": 12, "ff": 2092},
        },
        "sources": {
            "baseline": dict(BASELINE_SOURCE),
            "ttt_res": {
                "branch": "research/ttt-fast-weight-memory",
                "worktree_name": "ttt_memory_wt",
                "worktree": (
                    "C:/Users/biris/AppData/Local/Temp/opencode/"
                    "ttt_memory_wt"
                ),
                "commit": "fb5b501f203f34494324d308eb8904c168bda7cc",
                "doc": "docs/TTT_FAST_WEIGHT_MEMORY.md",
            },
        },
        "extra_files": {"baseline": [], "ttt_res": ["src/atomzero/ttt_memory.py"]},
        "cli_args": {
            "baseline": [],
            "ttt_res": [
                "--memory-module", "ttt",
                "--ttt-every", "2",
                "--ttt-mode", "residual",
                "--ttt-chunk", "32",
            ],
        },
        "expected_config_subset": {
            "baseline": dict(BASELINE_EXPECTED_CONFIG_SUBSET),
            "ttt_res": {
                "vocab": 8192,
                "dim": 768,
                "layers": 8,
                "heads": 12,
                "ff": 2092,
                "max_seq": 512,
                "causal_sdpa": True,
                "ttt": {
                    "enabled": True,
                    "layers": [0, 2, 4, 6],
                    "mode": "residual",
                    "chunk": 32,
                    "heads": 12,
                    "eps": 1e-06,
                    "learnable_init": True,
                },
            },
        },
        "documented_defaults": {
            "baseline": dict(BASELINE_DOCUMENTED_DEFAULTS),
            "ttt_res": {
                "memory_module": "ttt",
                "ttt_every": 2,
                "ttt_layers": [0, 2, 4, 6],
                "ttt_mode": "residual",
                "ttt_chunk": 32,
                "ttt_heads": 12,
                "ttt_eps": 1e-06,
                "ttt_learnable_init": True,
                "ff": 2092,
                "params_main": 63389184,
                "params_added": 12045360,
                "capacity_delta_params": -4720,
            },
        },
        "workspace": "/workspace/arch2conf_ttt",
        "ttl_hours": 9.0,
        "spend_cap_usd": 2.8,
        "screen2_reference": {
            "source_branch": "research/architecture-screen-2",
            "source_commit": EXPECTED_BASE_COMMIT,
            "config": "research/architecture_screen2_config.json",
            "config_sha256": EXPECTED_SCREEN2_CONFIG_SHA256,
            "results_doc": "docs/ARCHITECTURE_SCREEN_2_RESULTS.md",
            "seed": 20261226,
            "baseline_eval_loss": SCREEN2_BASELINE_LOSS,
            "arm_name": "ttt_res_e2",
            "arm_eval_loss": 3.28389685600996,
            "arm_delta_nats": -0.07457099482417107,
            "baseline_params": 63389184,
            "arm_params": 75434544,
        },
    },
}

EXPECTED_PHASES = tuple(PHASE_SPECS)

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
}
EXPECTED_RUNNER = {
    "max_run_attempts": 2,
    "eval_attempts": 3,
    "download_chunk_bytes": 67108864,
    "download_attempts_per_chunk": 8,
    "preflight_check_cli_help": True,
}

# CLI flags that may legitimately appear in a recorded training command from
# the runner-built recipe. Anything else (except the arm's frozen cli_args) is
# rejected fail-closed.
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


def spec_for_phase(phase: str) -> dict:
    if phase not in PHASE_SPECS:
        raise ValueError(f"unknown confirmation phase {phase!r}")
    return PHASE_SPECS[phase]


def expected_run_order(phase: str) -> tuple[tuple[str, int], ...]:
    spec = spec_for_phase(phase)
    out: list[tuple[str, int]] = []
    for seed in EXPECTED_SEEDS:
        for arm_name in spec["arms"]:
            out.append((arm_name, seed))
    return tuple(out)


def now_utc_fallback() -> str:
    return ""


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
    """Return the first scalar loss-like metric, or None."""
    found, _ = find_metric(obj)
    return found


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
    """Recursively check that every key/value in ``expected`` is present and
    equal in ``actual`` (extra keys in actual are allowed)."""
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


def capacity_match_problems(cfg: dict) -> list[str]:
    """Validate explicit expected params and the tight capacity tolerance."""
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
            if arm_name == "baseline" and params != baseline_params:
                problems.append(
                    f"arms.baseline.expected_params={params} != "
                    f"capacity_match.baseline_params={baseline_params}")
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
    return problems


def _check_source(source, arm_name: str, expected: dict, problems: list[str]) -> None:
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


def validate_config(cfg) -> list[str]:
    """Validate a frozen phase config; return a list of problems."""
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
    phase = cfg.get("phase")
    if phase not in PHASE_SPECS:
        problems.append(f"phase={phase!r} expected one of {list(PHASE_SPECS)}")
        return problems
    spec = PHASE_SPECS[phase]
    if cfg.get("name") != spec["name"]:
        problems.append(
            f"name={cfg.get('name')!r} expected {spec['name']!r}")
    if not isinstance(cfg.get("purpose"), str) or not cfg["purpose"].strip():
        problems.append("purpose must be a non-empty string")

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
        want_order = expected_run_order(phase)
        if tuple(parsed) != want_order:
            problems.append(
                f"run_order={parsed!r} expected "
                f"{[list(x) for x in want_order]!r}")

    arms = cfg.get("arms")
    if not isinstance(arms, dict):
        problems.append("arms must be an object")
        arms = {}
    elif tuple(arms.keys()) != spec["arms"]:
        problems.append(
            f"arms keys={list(arms.keys())!r} expected {list(spec['arms'])!r}")

    for arm_name in spec["arms"]:
        arm = arms.get(arm_name)
        if not isinstance(arm, dict):
            problems.append(f"arms.{arm_name} missing or not an object")
            continue
        if arm.get("family") != spec["family"][arm_name]:
            problems.append(
                f"arms.{arm_name}.family={arm.get('family')!r} expected "
                f"{spec['family'][arm_name]!r}")
        if not isinstance(arm.get("description"), str) \
                or not arm["description"].strip():
            problems.append(f"arms.{arm_name}.description must be non-empty")
        if arm.get("model") != spec["models"][arm_name]:
            problems.append(
                f"arms.{arm_name}.model={arm.get('model')!r} expected "
                f"{spec['models'][arm_name]!r}")
        if not is_strict_int(arm.get("expected_params"),
                             spec["expected_params"][arm_name]):
            problems.append(
                f"arms.{arm_name}.expected_params="
                f"{arm.get('expected_params')!r} expected "
                f"{spec['expected_params'][arm_name]}")
        got_delta = arm.get("param_delta_vs_baseline_pct")
        if (not finite_number(got_delta)
                or abs(float(got_delta)
                       - spec["param_delta_pct"][arm_name]) > 1e-9):
            problems.append(
                f"arms.{arm_name}.param_delta_vs_baseline_pct={got_delta!r} "
                f"expected {spec['param_delta_pct'][arm_name]!r}")
        if arm.get("param_matched") is not True:
            problems.append(f"arms.{arm_name}.param_matched must be true")
        if arm.get("extra_files") != spec["extra_files"][arm_name]:
            problems.append(
                f"arms.{arm_name}.extra_files={arm.get('extra_files')!r} "
                f"expected {spec['extra_files'][arm_name]!r}")
        cli_args = arm.get("cli_args")
        if cli_args != spec["cli_args"][arm_name]:
            problems.append(
                f"arms.{arm_name}.cli_args={cli_args!r} expected "
                f"{spec['cli_args'][arm_name]!r}")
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
        _check_source(arm.get("source"), arm_name,
                      spec["sources"][arm_name], problems)
        cfg_subset = arm.get("expected_config_subset")
        if not isinstance(cfg_subset, dict) or not cfg_subset:
            problems.append(
                f"arms.{arm_name}.expected_config_subset must be a non-empty "
                f"object")
        elif cfg_subset != spec["expected_config_subset"][arm_name]:
            problems.append(
                f"arms.{arm_name}.expected_config_subset mismatch: "
                f"{cfg_subset!r} expected "
                f"{spec['expected_config_subset'][arm_name]!r}")
        if arm.get("documented_defaults") != \
                spec["documented_defaults"][arm_name]:
            problems.append(
                f"arms.{arm_name}.documented_defaults mismatch: "
                f"{arm.get('documented_defaults')!r} expected "
                f"{spec['documented_defaults'][arm_name]!r}")
        if not isinstance(arm.get("caveats"), list) or not arm["caveats"] \
                or not all(isinstance(x, str) and x.strip()
                           for x in arm["caveats"]):
            problems.append(f"arms.{arm_name}.caveats must be non-empty")

    problems.extend(capacity_match_problems(cfg))

    ref = cfg.get("screen2_reference")
    if not isinstance(ref, dict):
        problems.append("screen2_reference must be an object")
    else:
        _check_exact_mapping(ref, spec["screen2_reference"],
                             "screen2_reference", problems)
        if not isinstance(ref.get("note"), str) or not ref["note"].strip():
            problems.append("screen2_reference.note must be non-empty string")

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
        if decision.get("require_all_per_seed_deltas_negative") is not True:
            problems.append(
                "decision.require_all_per_seed_deltas_negative must be true")
        thr = decision.get("mean_delta_threshold_nats")
        if (not finite_number(thr)
                or abs(float(thr) - EXPECTED_THRESHOLD_NATS) > 1e-12):
            problems.append(
                f"decision.mean_delta_threshold_nats={thr!r} expected "
                f"{EXPECTED_THRESHOLD_NATS!r}")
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
        if not finite_number(ttl) or abs(float(ttl) - spec["ttl_hours"]) > 1e-9:
            problems.append(
                f"budget.ttl_hours={ttl!r} expected {spec['ttl_hours']}")
        cap = budget.get("spend_cap_usd")
        if (not finite_number(cap)
                or abs(float(cap) - spec["spend_cap_usd"]) > 1e-9):
            problems.append(
                f"budget.spend_cap_usd={cap!r} expected "
                f"{spec['spend_cap_usd']}")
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
        if ws != spec["workspace"]:
            problems.append(
                f"runner.workspace={ws!r} expected {spec['workspace']!r}")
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
    """Return the token following ``flag`` in ``cmd`` or None."""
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


def _contains_sequence(cmd: list, seq: list, path_prefix: str = "") -> bool:
    if not seq:
        return True
    n = len(seq)
    for i in range(0, max(0, len(cmd) - n) + 1):
        if cmd[i:i + n] == seq:
            return True
    return False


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
    if arm_name == "baseline":
        candidate_flags = set()
        for other in cfg.get("arms", {}):
            if other == "baseline":
                continue
            for tok in cfg["arms"][other].get("cli_args", []):
                if isinstance(tok, str) and tok.startswith("--"):
                    candidate_flags.add(tok.split("=", 1)[0])
        for flag in sorted(candidate_flags & set(counts)):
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
    if arm_name == "baseline":
        ttt = entry_config.get("ttt")
        if isinstance(ttt, dict) and ttt.get("enabled") is True:
            problems.append(f"{prefix}.ttt must be disabled/absent")
        ratio = entry_config.get("linear_attn_ratio", 0.0)
        if finite_number(ratio) and abs(float(ratio)) > 1e-12:
            problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
        for flag in ("speedrun_tricks", "smear_gate", "unet_skips",
                     "bigram_hash"):
            if entry_config.get(flag, False) is not False:
                problems.append(f"{prefix}.{flag} must be false/absent")
    elif cfg["phase"] == "deltanet":
        ttt = entry_config.get("ttt")
        if isinstance(ttt, dict) and ttt.get("enabled") is True:
            problems.append(f"{prefix}.ttt must be disabled/absent")
    elif cfg["phase"] == "ttt":
        ratio = entry_config.get("linear_attn_ratio", 0.0)
        if finite_number(ratio) and abs(float(ratio)) > 1e-12:
            problems.append(f"{prefix}.linear_attn_ratio must be 0/absent")
        layers = entry_config.get("layer_types")
        if layers is not None and layers != ["full"] * model["layers"]:
            problems.append(f"{prefix}.layer_types must be all full")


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
            "params_expected": None,
            "params_match": None, "capacity_matched": False,
            "train_wall_seconds": None, "tok_s": None,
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
        required = (
            "schema_version", "round", "phase", "name", "run_id", "arm",
            "seed", "tokens", "steps", "train_wall_seconds", "cmd",
            "eval_cmd", "source", "params", "params_expected", "eval_loss",
            "corpus", "model", "cli_args", "expected_config_subset",
            "architecture_config", "config_matches_expected",
            "param_delta_vs_baseline_pct",
        )
        missing = [k for k in required if k not in run]
        if missing:
            problems.append(f"{run_id}: run.json missing fields {missing}")
        if run.get("schema_version") != 1:
            problems.append(
                f"{run_id}: run schema_version="
                f"{run.get('schema_version')!r} expected 1")
        if run.get("round") != cfg.get("round"):
            problems.append(
                f"{run_id}: run round={run.get('round')!r} "
                f"expected {cfg.get('round')!r}")
        if run.get("phase") != cfg.get("phase"):
            problems.append(
                f"{run_id}: run phase={run.get('phase')!r} "
                f"expected {cfg.get('phase')!r}")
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
        elif isinstance(run_expected_subset, dict):
            problems.extend(
                f"{run_id}: run.architecture_config {p}"
                for p in config_subset_mismatches(
                    arch_cfg, run_expected_subset, "expected"))
        source = run.get("source")
        if not isinstance(source, dict):
            problems.append(f"{run_id}: run source must be object")
        else:
            want_commit = arm.get("source", {}).get("commit")
            want_branch = arm.get("source", {}).get("branch")
            if source.get("commit") != want_commit:
                problems.append(
                    f"{run_id}: run source.commit={source.get('commit')!r} "
                    f"expected {want_commit!r}")
            if source.get("branch") != want_branch:
                problems.append(
                    f"{run_id}: run source.branch={source.get('branch')!r} "
                    f"expected {want_branch!r}")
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
        "run_id": run_id,
        "phase": cfg.get("phase"),
        "round": cfg.get("round"),
        "arm": arm_name,
        "seed": int(seed),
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
        "eval_entry": eval_entry,
        "run": run,
    }
