"""Pod-side sequential runner for architecture screen 2 (63M multi-arm screen).

Expects a workspace such as ``/workspace/arch2`` containing:
  data/chat_en_bpe8k.json
  arms/<arm>/src/atomzero/...       (each arm's branch code)
  arms/<arm>/research/train_dense_lm.py, eval_pretrain.py, adapter_runtime.py
  research/architecture_screen2_config.json

Same protocol as screen 1: downloads one fixed 1 GB shard of
atom-zero-corpus-v6 once with HTTP Range requests, verifies it, then trains and
evaluates every configured arm sequentially using that arm's own code
(cwd=arms/<arm>, PYTHONPATH includes arms/<arm> and arms/<arm>/src). Screen 2
adds strict config validation, arm->CLI help preflight, exact parameter and
checkpoint-config capture/validation in run.json and status.json, and
fail-closed checks against the pre-registered config (missing/mismatched
params or architecture config produce NO-DATA, never a pass).
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

COMMON_SRC_FILES = [
    "src/atomzero/__init__.py",
    "src/atomzero/transformer.py",
    "src/atomzero/lora.py",
]
COMMON_RESEARCH_FILES = [
    "research/__init__.py",
    "research/train_dense_lm.py",
    "research/eval_pretrain.py",
    "research/adapter_runtime.py",
]
# Common recipe flags are owned by the runner; an arm's cli_args may not
# override them (prevents accidental per-arm recipe drift).
FROZEN_RECIPE_FLAGS = {
    "--corpus", "--out", "--dim", "--layers", "--heads", "--ff", "--seq",
    "--batch", "--grad-accum", "--steps", "--lr", "--warmup", "--seed",
    "--log-every", "--save-every", "--val-every", "--causal-sdpa",
    "--no-checkpoint", "--resume", "--total-steps", "--max-tokens", "--init",
    "--hf-ckpt-repo", "--ddp", "--grad-bucket",
}
REQUIRED_ARM_KEYS = (
    "family", "description", "source", "model", "expected_params",
    "cli_args", "expected_config_subset", "caveats",
)
_STATUS_FIXED: dict = {}


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg: str, logfile: Path) -> None:
    line = f"[{now_utc()}] {msg}"
    print(line, flush=True)
    logfile.parent.mkdir(parents=True, exist_ok=True)
    with logfile.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def write_status(path: Path, **kw) -> None:
    merged = dict(_STATUS_FIXED)
    merged.update(kw)
    merged["updated_utc"] = now_utc()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def extract_loss(obj):
    if isinstance(obj, dict):
        for name in ("loss", "val_loss", "nll"):
            value = obj.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
        for key in ("metrics", "eval", "report", "results"):
            sub = obj.get(key)
            if isinstance(sub, dict):
                found = extract_loss(sub)
                if found is not None:
                    return found
    elif isinstance(obj, list):
        for sub in obj:
            found = extract_loss(sub)
            if found is not None:
                return found
    return None


def _finite_number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def config_subset_mismatches(actual, expected, path: str = "config") -> list[str]:
    """Return human-readable mismatches between ``actual`` and expected subset.

    Every key/value in ``expected`` must exist in ``actual`` with an equal
    value (recursively for dicts). Extra keys in ``actual`` are allowed so the
    same check works on merged-branch and per-arm checkpoint configs.
    """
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


def expected_corpus_problems(cfg: dict) -> list[str]:
    problems: list[str] = []
    corpus = cfg.get("corpus") if isinstance(cfg, dict) else None
    if not isinstance(corpus, dict):
        return ["config.corpus missing or not object"]
    for key in ("source", "shard_bytes", "vocab", "local_shard_path"):
        if key not in corpus:
            problems.append(f"config.corpus.{key} missing")
    if "shard_bytes" in corpus and not _is_int(corpus["shard_bytes"]):
        problems.append("config.corpus.shard_bytes must be int")
    if "vocab" in corpus and not _is_int(corpus["vocab"]):
        problems.append("config.corpus.vocab must be int")
    return problems


def validate_config(cfg: dict) -> list[str]:
    """Strict fail-closed validation of a screen-2 config before any work."""
    if not isinstance(cfg, dict):
        return ["config must be a JSON object"]
    problems: list[str] = []
    for key in ("name", "seed", "recipe", "eval", "corpus", "baseline",
                "arms", "decision"):
        if key not in cfg:
            problems.append(f"config.{key} missing")
    if not isinstance(cfg.get("name"), str) or not cfg.get("name"):
        problems.append("config.name must be a non-empty string")
    if not _is_int(cfg.get("seed")):
        problems.append("config.seed must be int")
    recipe = cfg.get("recipe")
    if not isinstance(recipe, dict):
        problems.append("config.recipe missing or not object")
    else:
        for key in ("seq", "batch", "grad_accum", "steps", "lr", "warmup",
                    "log_every", "val_every", "save_every"):
            if key not in recipe:
                problems.append(f"config.recipe.{key} missing")
        try:
            computed = (int(recipe["steps"]) * int(recipe["batch"])
                        * int(recipe["grad_accum"]) * int(recipe["seq"]))
            if "tokens_per_step" in recipe:
                want = int(recipe["batch"]) * int(recipe["grad_accum"]) * int(recipe["seq"])
                if int(recipe["tokens_per_step"]) != want:
                    problems.append(
                        f"config.recipe.tokens_per_step {recipe['tokens_per_step']} "
                        f"!= computed {want}")
            if "tokens" in recipe and int(recipe["tokens"]) != computed:
                problems.append(
                    f"config.recipe.tokens {recipe['tokens']} != computed {computed}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"config.recipe numeric fields invalid: {exc!r}")
    ev = cfg.get("eval")
    if not isinstance(ev, dict):
        problems.append("config.eval missing or not object")
    else:
        for key in ("windows", "seq", "tokenizer"):
            if key not in ev:
                problems.append(f"config.eval.{key} missing")
    baseline = cfg.get("baseline")
    if not isinstance(baseline, dict) or not _finite_number(
            baseline.get("eval_loss")):
        problems.append("config.baseline.eval_loss missing/non-finite")
    decision = cfg.get("decision")
    if not isinstance(decision, dict) or not _finite_number(
            decision.get("threshold_nats")):
        problems.append("config.decision.threshold_nats missing/non-finite")
    problems.extend(expected_corpus_problems(cfg))
    arms = cfg.get("arms")
    if not isinstance(arms, dict) or not arms:
        problems.append("config.arms must be a non-empty object")
        return problems
    for arm_name, arm in arms.items():
        if not isinstance(arm_name, str) or not arm_name.strip():
            problems.append(f"arm name invalid: {arm_name!r}")
            continue
        if not isinstance(arm, dict):
            problems.append(f"arm {arm_name} must be object")
            continue
        for key in REQUIRED_ARM_KEYS:
            if key not in arm:
                problems.append(f"arm {arm_name}.{key} missing")
        src = arm.get("source")
        if isinstance(src, dict):
            if not isinstance(src.get("branch"), str) or not src.get("branch"):
                problems.append(f"arm {arm_name}.source.branch missing")
            commit = src.get("commit")
            if not isinstance(commit, str) or len(commit) != 40 or any(
                    c not in "0123456789abcdef" for c in commit.lower()):
                problems.append(
                    f"arm {arm_name}.source.commit must be a 40-char hex SHA")
            if not isinstance(src.get("worktree_name"), str) \
                    or not src.get("worktree_name"):
                problems.append(f"arm {arm_name}.source.worktree_name missing")
        elif "source" in arm:
            problems.append(f"arm {arm_name}.source must be object")
        model = arm.get("model")
        if isinstance(model, dict):
            for key in ("dim", "layers", "heads", "ff"):
                val = model.get(key)
                if not _is_int(val) or val <= 0:
                    problems.append(
                        f"arm {arm_name}.model.{key} must be positive int")
        elif "model" in arm:
            problems.append(f"arm {arm_name}.model must be object")
        exp_params = arm.get("expected_params")
        if not _is_int(exp_params) or exp_params <= 0:
            problems.append(
                f"arm {arm_name}.expected_params must be positive int")
        cli = arm.get("cli_args")
        if not isinstance(cli, list) or not all(isinstance(x, str) for x in cli):
            problems.append(f"arm {arm_name}.cli_args must be list of strings")
        else:
            seen_flags: set[str] = set()
            for tok in cli:
                flag = tok.split("=", 1)[0] if tok.startswith("--") else None
                if flag is None:
                    continue
                if flag in FROZEN_RECIPE_FLAGS:
                    problems.append(
                        f"arm {arm_name}.cli_args overrides frozen recipe "
                        f"flag {flag}")
                if flag in seen_flags:
                    problems.append(
                        f"arm {arm_name}.cli_args repeats flag {flag}")
                seen_flags.add(flag)
        subset = arm.get("expected_config_subset")
        if not isinstance(subset, dict) or not subset:
            problems.append(
                f"arm {arm_name}.expected_config_subset must be non-empty object")
        extras = arm.get("extra_files", [])
        if not isinstance(extras, list) or not all(
                isinstance(x, str) for x in extras):
            problems.append(f"arm {arm_name}.extra_files must be list of strings")
        else:
            for rel in extras:
                if rel.startswith("/") or rel.startswith("\\") or ".." in Path(rel).parts:
                    problems.append(
                        f"arm {arm_name}.extra_files path unsafe: {rel!r}")
    return problems


def validate_eval_entry(eval_entry, arm_name: str, arm: dict, cfg: dict) -> list[str]:
    """Return fail-closed schema/param/config problems for one eval entry."""
    problems: list[str] = []
    if not isinstance(eval_entry, dict):
        return [f"{arm_name}: eval entry is not an object"]
    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    expected_tokens = (steps * int(recipe["batch"])
                       * int(recipe["grad_accum"]) * int(recipe["seq"]))
    ev = cfg["eval"]
    loss = extract_loss(eval_entry)
    if loss is None or not math.isfinite(loss):
        problems.append(f"{arm_name}: missing or non-finite eval loss")
    if eval_entry.get("windows") != int(ev["windows"]):
        problems.append(
            f"{arm_name}: eval windows={eval_entry.get('windows')!r} "
            f"expected {ev['windows']}")
    if eval_entry.get("seq") != int(ev["seq"]):
        problems.append(
            f"{arm_name}: eval seq={eval_entry.get('seq')!r} "
            f"expected {ev['seq']}")
    expected_params = arm.get("expected_params")
    params = eval_entry.get("params")
    if expected_params is not None:
        if not _is_int(params):
            problems.append(f"{arm_name}: eval params missing or not int")
        elif int(params) != int(expected_params):
            problems.append(
                f"{arm_name}: eval params={params} expected {expected_params}")
    if eval_entry.get("seen") is not None \
            and int(eval_entry["seen"]) != expected_tokens:
        problems.append(
            f"{arm_name}: eval seen={eval_entry['seen']} expected {expected_tokens}")
    if eval_entry.get("step") is not None \
            and int(eval_entry["step"]) != steps:
        problems.append(
            f"{arm_name}: eval step={eval_entry['step']} expected {steps}")
    config = eval_entry.get("config")
    if not isinstance(config, dict):
        problems.append(f"{arm_name}: eval config missing/not object")
    else:
        model = arm.get("model") or {}
        for key in ("dim", "layers", "heads", "ff"):
            if key in model and config.get(key) != int(model[key]):
                problems.append(
                    f"{arm_name}: checkpoint config.{key}={config.get(key)!r} "
                    f"expected {model[key]}")
        if config.get("max_seq") is not None \
                and int(config["max_seq"]) != int(recipe["seq"]):
            problems.append(
                f"{arm_name}: checkpoint config.max_seq={config.get('max_seq')!r} "
                f"expected {recipe['seq']}")
        subset = arm.get("expected_config_subset")
        if isinstance(subset, dict):
            problems.extend(
                f"{arm_name}: {p}"
                for p in config_subset_mismatches(config, subset, "eval.config"))
    return problems


def check_pins(workspace: Path, config_path: Path, cfg: dict) -> list[str]:
    """If pins.json exists in the workspace, verify config/arm pins match."""
    pins_path = workspace / "pins.json"
    if not pins_path.is_file():
        return []
    problems: list[str] = []
    try:
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"pins.json unreadable: {exc!r}"]
    if not isinstance(pins, dict):
        return ["pins.json not an object"]
    want_sha = pins.get("config_sha256")
    if want_sha and config_path.is_file():
        got_sha = sha256_file(config_path)
        if got_sha != want_sha:
            problems.append(
                f"config sha256 {got_sha} != pins config_sha256 {want_sha}")
    if pins.get("name") not in (None, cfg.get("name")):
        problems.append(
            f"pins name {pins.get('name')!r} != config name {cfg.get('name')!r}")
    if "arms" in pins and list(pins.get("arms") or []) != list(cfg.get("arms", {})):
        problems.append(
            f"pins arms {pins.get('arms')!r} != config arms "
            f"{list(cfg.get('arms', {}))!r}")
    return problems


def arm_needed_files(arm: dict) -> list[str]:
    files = list(COMMON_SRC_FILES) + list(COMMON_RESEARCH_FILES)
    for rel in arm.get("extra_files", []):
        if rel not in files:
            files.append(rel)
    return files


def check_cli_flags_supported(arm_dir: Path, env: dict, arm_name: str,
                              cli_args: list) -> list[str]:
    """Run the arm trainer --help and verify every --flag in cli_args exists."""
    flags = []
    for tok in cli_args:
        if isinstance(tok, str) and tok.startswith("--"):
            flag = tok.split("=", 1)[0]
            if flag not in flags:
                flags.append(flag)
    if not flags:
        return []
    trainer = arm_dir / "research" / "train_dense_lm.py"
    try:
        res = subprocess.run(
            [sys.executable, str(trainer), "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
    except Exception as exc:  # noqa: BLE001
        return [f"arm {arm_name}: trainer --help failed: {exc!r}"]
    if res.returncode != 0:
        return [
            f"arm {arm_name}: trainer --help rc={res.returncode}: "
            f"{(res.stderr or res.stdout).strip()[:300]}"
        ]
    help_text = (res.stdout or "") + "\n" + (res.stderr or "")
    return [f"arm {arm_name}: CLI flag {flag} not accepted by trainer --help"
            for flag in flags if flag not in help_text]


def download_shard(url: str, size: int, dest: Path, logfile: Path,
                   chunk: int = 64 * 1024 * 1024,
                   attempts: int = 8) -> None:
    if dest.exists() and dest.stat().st_size == size:
        log(f"shard already present bytes={size}", logfile)
        return
    part = dest.with_suffix(dest.suffix + ".part")
    if part.exists():
        part.unlink()
    pos = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    log(f"download start url={url} bytes={size} chunk={chunk}", logfile)
    with part.open("wb") as fh:
        while pos < size:
            end = min(pos + chunk, size) - 1
            want = end - pos + 1
            last_err = None
            for attempt in range(1, attempts + 1):
                try:
                    req = urllib.request.Request(
                        url,
                        headers={
                            "User-Agent": "atomzero-arch-screen1/1",
                            "Range": f"bytes={pos}-{end}",
                        },
                    )
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        data = resp.read()
                        code = resp.getcode()
                    if len(data) != want:
                        raise IOError(
                            f"range {pos}-{end}: got {len(data)} bytes "
                            f"want {want} (http {code})")
                    break
                except Exception as exc:  # noqa: BLE001
                    last_err = exc
                    log(f"download retry pos={pos} attempt={attempt} "
                        f"err={exc!r}", logfile)
                    time.sleep(min(2 * attempt, 15))
            else:
                raise RuntimeError(
                    f"download failed at byte {pos}: {last_err}")
            fh.write(data)
            fh.flush()
            pos += len(data)
            if (pos // chunk) % 4 == 0 or pos == size:
                log(f"download {pos}/{size} ({pos / size:.1%})", logfile)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(part, dest)
    log("download complete", logfile)


def verify_corpus(path: Path, vocab: int, logfile: Path) -> dict:
    size = path.stat().st_size
    if size % 2 != 0:
        raise RuntimeError(f"shard bytes {size} not divisible by 2")
    arr = np.memmap(path, dtype=np.uint16, mode="r")
    n = int(len(arr))
    lo = 65535
    hi = 0
    bad = 0
    step = 50_000_000
    for start in range(0, n, step):
        a = np.asarray(arr[start:start + step], dtype=np.int64)
        lo = min(lo, int(a.min()))
        hi = max(hi, int(a.max()))
        bad += int(((a < 0) | (a >= vocab)).sum())
    del arr
    sha = sha256_file(path)
    meta = {
        "bytes": size,
        "tokens": n,
        "min_id": lo,
        "max_id": hi,
        "out_of_vocab": bad,
        "sha256": sha,
        "verified_utc": now_utc(),
    }
    log(f"corpus verified {json.dumps(meta)}", logfile)
    if bad or hi >= vocab:
        raise RuntimeError(f"corpus ids out of range: max={hi} bad={bad}")
    return meta


def run_logged(cmd: list[str], env: dict, cwd: Path, console_log: Path,
               on_row=None, append: bool = True) -> tuple[int, list[dict]]:
    rows: list[dict] = []
    mode = "a" if append else "w"
    with console_log.open(mode, encoding="utf-8") as fh:
        if append and console_log.exists() and console_log.stat().st_size > 0:
            fh.write(f"\n--- run started {now_utc()} ---\n")
        proc = subprocess.Popen(
            cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            raw = line.rstrip("\n")
            fh.write(line)
            fh.flush()
            print(raw, flush=True)
            s = raw.strip()
            if s.startswith("{") and s.endswith("}"):
                try:
                    obj = json.loads(s)
                except Exception:  # noqa: BLE001
                    obj = None
                if isinstance(obj, dict):
                    rows.append(obj)
                    if on_row is not None:
                        on_row(obj)
        rc = proc.wait()
    return rc, rows


def _checkpoint_meta(path: Path) -> tuple[int, int, int] | None:
    try:
        import torch
        ck = torch.load(path, map_location="cpu", weights_only=False)
        step = int(ck.get("step", -1))
        seen = int(ck.get("seen", -1))
        state = ck.get("state")
        params = (sum(int(v.numel()) for v in state.values())
                  if isinstance(state, dict) else -1)
        del ck, state
        gc.collect()
        return step, seen, params
    except Exception as exc:  # noqa: BLE001
        log(f"checkpoint metadata read failed for {path}: {exc!r}",
            path.parent.parent.parent / "runner.log")
        return None


def _eval_entry(eval_obj):
    if isinstance(eval_obj, list):
        return eval_obj[0] if eval_obj else None
    return eval_obj


def arm_is_complete(arm_name: str, arm_art: Path, cfg: dict) -> tuple[bool, str]:
    """Return (True, reason) iff valid final run.json + eval.json exist."""
    run_path = arm_art / "run.json"
    eval_path = arm_art / "eval.json"
    if not run_path.is_file() or not eval_path.is_file():
        return False, "missing run.json or eval.json"
    try:
        run = json.loads(run_path.read_text(encoding="utf-8"))
        eval_obj = json.loads(eval_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return False, f"corrupt artifact json: {exc!r}"
    if not isinstance(run, dict):
        return False, "run.json not object"
    arm = cfg["arms"][arm_name]
    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    expected_tokens = (steps * int(recipe["batch"])
                       * int(recipe["grad_accum"]) * int(recipe["seq"]))
    if run.get("schema_version") != 1 or run.get("arm") != arm_name:
        return False, "run.json schema/arm mismatch"
    if run.get("name") != cfg.get("name"):
        return False, "run.json name mismatch"
    if run.get("tokens") != expected_tokens:
        return False, "run.json tokens mismatch"
    if run.get("steps") != steps:
        return False, "run.json steps mismatch"
    if run.get("seed") != int(cfg["seed"]):
        return False, "run.json seed mismatch"
    if not _finite_number(run.get("train_wall_seconds")) \
            or float(run["train_wall_seconds"]) < 0:
        return False, "run.json wall time invalid"
    if not isinstance(run.get("cmd"), list) or not run.get("cmd"):
        return False, "run.json cmd invalid"
    if run.get("cli_args") != list(arm.get("cli_args", [])):
        return False, "run.json cli_args mismatch"
    if run.get("expected_params") != arm.get("expected_params"):
        return False, "run.json expected_params mismatch"
    if run.get("config_matches_expected") is not True:
        return False, "run.json config_matches_expected not true"
    if run.get("source_commit") != (arm.get("source") or {}).get("commit"):
        return False, "run.json source_commit mismatch"
    entry = _eval_entry(eval_obj)
    if not isinstance(entry, dict):
        return False, "eval.json entry invalid"
    problems = validate_eval_entry(entry, arm_name, arm, cfg)
    if problems:
        return False, "; ".join(problems[:4])
    if run.get("params") is not None \
            and int(run["params"]) != int(entry["params"]):
        return False, "run.json/eval.json params mismatch"
    if isinstance(run.get("architecture_config"), dict):
        run_cfg_problems = config_subset_mismatches(
            run["architecture_config"], arm.get("expected_config_subset", {}),
            "run.architecture_config")
        if run_cfg_problems:
            return False, "; ".join(run_cfg_problems[:4])
    else:
        return False, "run.json architecture_config missing"
    return True, "valid final run.json + eval.json"


def _atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def build_train_cmd(cfg: dict, arm: dict, arm_dir: Path, ckpt_dir: Path,
                    corpus_abs: Path) -> list[str]:
    recipe = cfg["recipe"]
    model = arm["model"]
    cmd = [
        sys.executable, str(arm_dir / "research" / "train_dense_lm.py"),
        "--corpus", str(corpus_abs),
        "--out", str(ckpt_dir),
        "--dim", str(model["dim"]),
        "--layers", str(model["layers"]),
        "--heads", str(model["heads"]),
        "--ff", str(model["ff"]),
        "--seq", str(recipe["seq"]),
        "--batch", str(recipe["batch"]),
        "--grad-accum", str(recipe["grad_accum"]),
        "--steps", str(recipe["steps"]),
        "--lr", str(recipe["lr"]),
        "--warmup", str(recipe["warmup"]),
        "--seed", str(cfg["seed"]),
        "--log-every", str(recipe["log_every"]),
        "--save-every", str(recipe["save_every"]),
        "--val-every", str(recipe["val_every"]),
    ]
    if recipe.get("causal_sdpa"):
        cmd.append("--causal-sdpa")
    if not recipe.get("gradient_checkpointing", True):
        cmd.append("--no-checkpoint")
    cmd += [str(x) for x in arm.get("cli_args", [])]
    return cmd


def build_eval_cmd(cfg: dict, arm_dir: Path, ckpt_dir: Path,
                   corpus_abs: Path, tokenizer_abs: Path, out_path: Path) -> list[str]:
    ev = cfg["eval"]
    return [
        sys.executable, str(arm_dir / "research" / "eval_pretrain.py"),
        "--checkpoint", str(ckpt_dir),
        "--corpus", str(corpus_abs),
        "--tokenizer", str(tokenizer_abs),
        "--seq", str(ev["seq"]),
        "--windows", str(ev["windows"]),
        "--device", str(ev.get("device", "cuda")),
        "--out", str(out_path),
    ]


def _last_saved_row(log_path: Path) -> dict | None:
    if not log_path.is_file():
        return None
    last = None
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(obj, dict) and ("step" in obj or "saved" in obj):
            last = obj
    return last


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="research/architecture_screen2_config.json")
    ap.add_argument("--workspace", default="/workspace/arch2")
    args = ap.parse_args()

    wt = Path(args.workspace).resolve()
    cfg_path = Path(args.config)
    if not cfg_path.is_absolute():
        cfg_path = wt / cfg_path
    artifacts = wt / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    status_path = wt / "status.json"
    runner_log = artifacts / "runner.log"
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        msg = f"cannot read config {cfg_path}: {exc!r}"
        log(f"config invalid: {msg}", runner_log)
        write_status(status_path, state="failed", stage="config", error=msg,
                     completed_arms=[], failed={})
        return 1
    config_problems = validate_config(cfg)
    if config_problems:
        msg = "config invalid: " + "; ".join(config_problems)
        log(msg, runner_log)
        write_status(status_path, state="failed", stage="config",
                     errors=config_problems, error=msg,
                     completed_arms=[], failed={})
        return 1
    pin_problems = check_pins(wt, cfg_path, cfg)
    if pin_problems:
        msg = "pins invalid: " + "; ".join(pin_problems)
        log(msg, runner_log)
        write_status(status_path, state="failed", stage="pins",
                     errors=pin_problems, error=msg,
                     completed_arms=[], failed={})
        return 1

    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    expected_tokens = (steps * int(recipe["batch"])
                       * int(recipe["grad_accum"]) * int(recipe["seq"]))
    arms_meta = {
        name: {
            "family": arm.get("family"),
            "source": arm.get("source"),
            "model": arm.get("model"),
            "expected_params": arm.get("expected_params"),
            "cli_args": arm.get("cli_args"),
            "expected_config_subset": arm.get("expected_config_subset"),
            "extra_files": arm.get("extra_files", []),
        }
        for name, arm in cfg["arms"].items()
    }
    _STATUS_FIXED.clear()
    _STATUS_FIXED.update({
        "harness": "architecture_screen2",
        "name": cfg.get("name"),
        "config_path": str(cfg_path),
        "config_sha256": sha256_file(cfg_path),
        "arms_meta": arms_meta,
        "frozen_recipe": recipe,
        "frozen_eval": cfg["eval"],
    })

    completed_arms: list[str] = []
    failed: dict[str, dict] = {}
    log(f"runner start wt={wt} config={cfg_path} name={cfg.get('name')}",
        runner_log)
    write_status(status_path, state="starting", name=cfg.get("name"),
                 arm=None, step=0, tokens=0, val_loss=None, val=None,
                 tok_s=None, elapsed_s=0, elapsed=0,
                 completed_arms=completed_arms, failed=failed, error=None,
                 params=None, params_expected=None, cli_args=None,
                 architecture_config=None, config_matches_expected=None)

    # Preflight: all arm code and arm CLI mapping must be valid before any
    # GPU/corpus work starts.
    for arm_name, arm in cfg["arms"].items():
        arm_dir = wt / "arms" / arm_name
        needed = [arm_dir / rel for rel in arm_needed_files(arm)]
        missing = [str(p) for p in needed if not p.is_file()]
        if missing:
            msg = f"arm {arm_name} missing code: {missing}"
            log(f"preflight failed: {msg}", runner_log)
            write_status(status_path, state="failed", stage="preflight",
                         error=msg, completed_arms=completed_arms,
                         failed=failed)
            return 1
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([
            str(arm_dir), str(arm_dir / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"
        if cfg.get("runner", {}).get("preflight_check_cli_help", True):
            cli_problems = check_cli_flags_supported(
                arm_dir, env, arm_name, arm.get("cli_args", []))
            if cli_problems:
                msg = "preflight failed: " + "; ".join(cli_problems)
                log(msg, runner_log)
                write_status(status_path, state="failed", stage="preflight",
                             errors=cli_problems, error=msg,
                             completed_arms=completed_arms, failed=failed)
                return 1

    corpus_abs = wt / cfg["corpus"].get(
        "local_shard_path", "data/corpus_v6_shard_1gb.bin")
    tokenizer_abs = wt / cfg["eval"]["tokenizer"]
    try:
        if not tokenizer_abs.is_file():
            raise RuntimeError(f"tokenizer missing: {tokenizer_abs}")
        download_shard(
            cfg["corpus"]["source"],
            int(cfg["corpus"]["shard_bytes"]),
            corpus_abs, runner_log,
            chunk=int(cfg.get("runner", {}).get(
                "download_chunk_bytes", 64 * 1024 * 1024)),
            attempts=int(cfg.get("runner", {}).get(
                "download_attempts_per_chunk", 8)),
        )
        corpus_meta = verify_corpus(
            corpus_abs, int(cfg["corpus"]["vocab"]), runner_log)
        if corpus_meta["bytes"] != int(cfg["corpus"]["shard_bytes"]):
            raise RuntimeError("shard size mismatch")
        _atomic_write_json(artifacts / "corpus_meta.json", corpus_meta)
    except Exception as exc:  # noqa: BLE001
        log(f"corpus stage failed: {exc!r}", runner_log)
        write_status(status_path, state="failed", stage="corpus",
                     error=repr(exc), completed_arms=completed_arms,
                     failed=failed)
        return 1

    max_train_attempts = max(1, int(cfg.get("runner", {}).get(
        "max_arm_attempts", 2)))
    eval_attempts = max(1, int(cfg.get("runner", {}).get(
        "eval_attempts", 3)))

    for arm_name, arm in cfg["arms"].items():
        arm_dir = wt / "arms" / arm_name
        arm_art = artifacts / arm_name
        arm_art.mkdir(parents=True, exist_ok=True)
        ckpt_dir = arm_art / "ckpt"
        ckpt_dir.mkdir(parents=True, exist_ok=True)

        ok, reason = arm_is_complete(arm_name, arm_art, cfg)
        if ok:
            log(f"arm {arm_name} SKIP complete artifacts ({reason})",
                runner_log)
            completed_arms.append(arm_name)
            try:
                entry = _eval_entry(json.loads(
                    (arm_art / "eval.json").read_text(encoding="utf-8")))
                loss = extract_loss(entry)
                run_obj = json.loads(
                    (arm_art / "run.json").read_text(encoding="utf-8"))
                wall = run_obj.get("train_wall_seconds")
                arm_params = entry.get("params")
                arm_config = entry.get("config")
            except Exception:  # noqa: BLE001
                loss, wall, arm_params, arm_config = None, None, None, None
            write_status(status_path, state="training", arm=arm_name,
                         step=steps, tokens=expected_tokens, val_loss=loss,
                         val=loss, tok_s=None, elapsed_s=wall, elapsed=wall,
                         completed_arms=completed_arms, failed=failed,
                         skipped_complete=True, error=None,
                         cli_args=arm.get("cli_args"),
                         params=arm_params,
                         params_expected=arm.get("expected_params"),
                         architecture_config=arm_config,
                         config_matches_expected=True)
            continue

        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([
            str(arm_dir), str(arm_dir / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"

        train_cmd = build_train_cmd(cfg, arm, arm_dir, ckpt_dir, corpus_abs)
        spent_path = arm_art / "train_spent_seconds.json"
        spent = 0.0
        if spent_path.is_file():
            try:
                spent = float(json.loads(
                    spent_path.read_text(encoding="utf-8")).get(
                        "seconds", 0.0))
            except Exception:  # noqa: BLE001
                spent = 0.0
        resume_meta_path = arm_art / "resume_meta.json"
        model_pt = ckpt_dir / "model.pt"
        model_meta = _checkpoint_meta(model_pt) if model_pt.is_file() else None
        reused_train = False
        train_wall = 0.0
        final_row = None
        if model_meta and model_meta[0] == steps and model_meta[1] == expected_tokens:
            reused_train = True
            resume_meta = {}
            if resume_meta_path.is_file():
                try:
                    resume_meta = json.loads(
                        resume_meta_path.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    resume_meta = {}
            train_wall = round(float(
                resume_meta.get("train_wall_seconds") or spent or 0.0), 1)
            final_row = {"step": model_meta[0], "tokens": model_meta[1],
                         "elapsed_s": train_wall}
            if isinstance(resume_meta.get("final_row"), dict):
                final_row.update(resume_meta["final_row"])
            log(f"arm {arm_name} REUSE trained checkpoint "
                f"step={model_meta[0]} tokens={model_meta[1]} "
                f"wall={train_wall}s", runner_log)

        if not reused_train:
            log(f"arm {arm_name} start cmd={' '.join(train_cmd)}", runner_log)
            write_status(status_path, state="training", arm=arm_name,
                         step=0, tokens=0, val_loss=None, val=None,
                         tok_s=None, elapsed_s=0, elapsed=0,
                         completed_arms=completed_arms, failed=failed,
                         error=None, cli_args=arm.get("cli_args"),
                         params=None,
                         params_expected=arm.get("expected_params"),
                         architecture_config=None,
                         config_matches_expected=None)
            train_ok = False
            last_rc = None
            last_rows: list[dict] = []
            for attempt in range(1, max_train_attempts + 1):
                cmd = list(train_cmd)
                need_resume = False
                if model_pt.is_file():
                    meta = _checkpoint_meta(model_pt)
                    if meta and 0 <= meta[0] < steps:
                        need_resume = True
                    elif meta is None:
                        # Unreadable checkpoint: do not pass --resume (it would
                        # fail the same way); let trainer write a fresh one.
                        need_resume = False
                if need_resume:
                    cmd.append("--resume")
                log(f"arm {arm_name} train attempt {attempt}/{max_train_attempts} "
                    f"resume={need_resume} cmd={' '.join(cmd)}", runner_log)
                write_status(status_path, state="training", arm=arm_name,
                             step=0, tokens=0, val_loss=None, val=None,
                             tok_s=None, elapsed_s=round(spent, 1),
                             elapsed=round(spent, 1),
                             completed_arms=completed_arms, failed=failed,
                             attempt=attempt, error=None)
                console = arm_art / "train_console.log"
                log_path = ckpt_dir / "train_log.jsonl"
                train_t0 = time.time()

                def on_row(obj: dict, _name=arm_name, _attempt=attempt) -> None:
                    if "step" in obj:
                        elapsed = obj.get("elapsed_s", round(time.time() - train_t0 + spent, 1))
                        write_status(
                            status_path, state="training", arm=_name,
                            step=obj.get("step"), tokens=obj.get("tokens"),
                            val_loss=obj.get("val_loss"),
                            val=obj.get("val_loss"),
                            tok_s=obj.get("tok_s"),
                            elapsed_s=elapsed, elapsed=elapsed,
                            completed_arms=completed_arms, failed=failed,
                            attempt=_attempt, error=None)

                last_rc, last_rows = run_logged(
                    cmd, env, arm_dir, console, on_row=on_row, append=True)
                attempt_wall = time.time() - train_t0
                spent += attempt_wall
                spent_path.write_text(json.dumps(
                    {"seconds": round(spent, 1), "updated_utc": now_utc()},
                    indent=2) + "\n", encoding="utf-8")
                if last_rc == 0 and model_pt.is_file():
                    meta = _checkpoint_meta(model_pt)
                    if meta and meta[0] == steps and meta[1] == expected_tokens:
                        train_ok = True
                        train_wall = round(spent, 1)
                        final_row = {"step": meta[0], "tokens": meta[1],
                                     "elapsed_s": train_wall}
                        # Preserve the trainer's final val_loss if logged.
                        saved_rows = [r for r in last_rows
                                      if isinstance(r, dict)
                                      and ("saved" in r or "step" in r)]
                        if saved_rows:
                            final_row.update({
                                k: v for k, v in saved_rows[-1].items()
                                if k in ("val_loss", "elapsed_s", "tok_s")
                            })
                        if "val_loss" not in final_row:
                            last_log = _last_saved_row(log_path)
                            if isinstance(last_log, dict) and "val_loss" in last_log:
                                final_row["val_loss"] = last_log["val_loss"]
                        log(f"arm {arm_name} train OK wall={train_wall}s "
                            f"tokens={expected_tokens}", runner_log)
                        break
                    log(f"arm {arm_name} attempt {attempt} final checkpoint "
                        f"mismatch meta={meta} want step={steps} "
                        f"tokens={expected_tokens}", runner_log)
                else:
                    log(f"arm {arm_name} attempt {attempt} FAILED "
                        f"rc={last_rc} wall={attempt_wall:.1f}s", runner_log)
                if attempt < max_train_attempts:
                    time.sleep(min(10 * attempt, 30))
            if not train_ok:
                err = (f"train failed after {max_train_attempts} attempt(s), "
                       f"rc={last_rc}")
                log(f"arm {arm_name} {err}", runner_log)
                failed[arm_name] = {
                    "stage": "train", "error": err,
                    "returncode": last_rc,
                    "attempts": max_train_attempts,
                    "log_tail": last_rows[-3:],
                }
                write_status(status_path, state="training", arm=arm_name,
                             failed=failed, completed_arms=completed_arms,
                             error=err)
                continue
            _atomic_write_json(resume_meta_path, {
                "train_wall_seconds": train_wall,
                "final_row": final_row,
                "finished_utc": now_utc(),
            })
        log(f"arm {arm_name} train done wall={train_wall}s "
            f"tokens={(final_row or {}).get('tokens')}", runner_log)

        # Evaluation with retries; write to a temp file then atomically promote.
        write_status(status_path, state="evaluating", arm=arm_name,
                     step=steps, tokens=expected_tokens,
                     val_loss=(final_row or {}).get("val_loss"),
                     val=(final_row or {}).get("val_loss"),
                     tok_s=(final_row or {}).get("tok_s"),
                     elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     completed_arms=completed_arms, failed=failed,
                     error=None, cli_args=arm.get("cli_args"),
                     params=None,
                     params_expected=arm.get("expected_params"),
                     architecture_config=None,
                     config_matches_expected=None)
        eval_tmp = arm_art / "eval.json.tmp"
        eval_final = arm_art / "eval.json"
        eval_ok = False
        eval_entry = None
        eval_loss = None
        last_eval_rc = None
        for attempt in range(1, eval_attempts + 1):
            if eval_tmp.exists():
                eval_tmp.unlink()
            eval_cmd = build_eval_cmd(
                cfg, arm_dir, ckpt_dir, corpus_abs, tokenizer_abs, eval_tmp)
            log(f"arm {arm_name} eval attempt {attempt}/{eval_attempts} "
                f"cmd={' '.join(eval_cmd)}", runner_log)
            eval_console = arm_art / "eval_console.log"
            last_eval_rc, _ = run_logged(
                eval_cmd, env, arm_dir, eval_console, append=True)
            if last_eval_rc != 0 or not eval_tmp.is_file():
                log(f"arm {arm_name} eval attempt {attempt} FAILED "
                    f"rc={last_eval_rc}", runner_log)
                if attempt < eval_attempts:
                    time.sleep(min(10 * attempt, 30))
                continue
            try:
                eval_report = json.loads(eval_tmp.read_text(encoding="utf-8"))
                eval_entry = _eval_entry(eval_report)
                entry_problems = validate_eval_entry(
                    eval_entry, arm_name, arm, cfg)
                if entry_problems:
                    raise ValueError("; ".join(entry_problems[:6]))
                eval_loss = extract_loss(eval_entry)
                os.replace(eval_tmp, eval_final)
                eval_ok = True
                break
            except Exception as exc:  # noqa: BLE001
                log(f"arm {arm_name} eval attempt {attempt} validation "
                    f"failed: {exc!r}", runner_log)
                if attempt < eval_attempts:
                    time.sleep(min(10 * attempt, 30))
        if not eval_ok:
            err = f"eval failed after {eval_attempts} attempt(s), rc={last_eval_rc}"
            log(f"arm {arm_name} {err}", runner_log)
            failed[arm_name] = {
                "stage": "eval", "error": err,
                "returncode": last_eval_rc,
                "attempts": eval_attempts,
            }
            write_status(status_path, state="training", arm=arm_name,
                         failed=failed, completed_arms=completed_arms,
                         error=err)
            continue

        run_payload = {
            "schema_version": 1,
            "harness": "architecture_screen2",
            "arm": arm_name,
            "name": cfg.get("name"),
            "source": arm.get("source"),
            "source_commit": (arm.get("source") or {}).get("commit"),
            "family": arm.get("family"),
            "config_arm": arm,
            "model": arm.get("model"),
            "cli_args": list(arm.get("cli_args", [])),
            "expected_config_subset": arm.get("expected_config_subset"),
            "architecture_config": eval_entry.get("config"),
            "config_matches_expected": True,
            "cmd": train_cmd,
            "eval_cmd": eval_cmd,
            "seed": int(cfg["seed"]),
            "tokens": expected_tokens,
            "steps": steps,
            "train_wall_seconds": train_wall,
            "final_row": final_row,
            "final_train_val_loss": (final_row or {}).get("val_loss"),
            "params": int(eval_entry["params"]),
            "params_expected": arm.get("expected_params"),
            "eval_loss": eval_loss,
            "baseline_eval_loss": float(
                cfg.get("baseline", {}).get("eval_loss", 3.3584678508341312)),
            "corpus": {
                "path": str(corpus_abs),
                "bytes": corpus_meta["bytes"],
                "sha256": corpus_meta["sha256"],
                "tokens": corpus_meta["tokens"],
            },
            "finished_utc": now_utc(),
        }
        _atomic_write_json(arm_art / "run.json", run_payload)
        log(f"arm {arm_name} eval done loss={eval_loss} params="
            f"{eval_entry.get('params')}", runner_log)
        completed_arms.append(arm_name)
        write_status(status_path, state="training", arm=arm_name,
                     step=steps, tokens=expected_tokens,
                     val_loss=eval_loss, val=eval_loss,
                     tok_s=(float(expected_tokens) / train_wall
                            if train_wall > 0 else None),
                     elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     completed_arms=completed_arms, failed=failed,
                     error=None, cli_args=arm.get("cli_args"),
                     params=int(eval_entry["params"]),
                     params_expected=arm.get("expected_params"),
                     architecture_config=eval_entry.get("config"),
                     config_matches_expected=True)

    all_ok = (not failed) and len(completed_arms) == len(cfg["arms"])
    pod_summary = {
        "name": cfg.get("name"),
        "harness": "architecture_screen2",
        "config_sha256": sha256_file(cfg_path),
        "finished_utc": now_utc(),
        "corpus_meta": corpus_meta,
        "completed_arms": completed_arms,
        "failed": failed,
        "arms_meta": arms_meta,
        "arms": {
            name: {
                "run": str(artifacts / name / "run.json"),
                "eval": str(artifacts / name / "eval.json"),
            }
            for name in cfg["arms"]
        },
    }
    _atomic_write_json(artifacts / "pod_summary.json", pod_summary)
    write_status(
        status_path,
        state="done" if all_ok else "failed",
        name=cfg.get("name"),
        arm=None,
        step=steps,
        tokens=expected_tokens,
        completed_arms=completed_arms,
        failed=failed,
        error=None if all_ok else "one or more arms failed",
        summary=str(artifacts / "pod_summary.json"),
    )
    log("ALL ARMS COMPLETE" if all_ok else f"FINISHED WITH FAILURES {list(failed)}",
        runner_log)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
