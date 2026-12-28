"""Pod-side sequential runner for the pre-registered modern block component
ablation screen.

Expects a workspace such as ``/workspace/modernablation`` built by
``research/build_modernablation_bundle.py`` containing:
  data/chat_en_bpe8k.json
  arms/<arm>/src/atomzero/{__init__,transformer,lora,gated_deltanet,muon,ttt_memory}.py
  arms/<arm>/research/train_dense_lm.py, eval_pretrain.py, adapter_runtime.py
  (full pinned import closure for every arm; config extra_files lists the
  non-common architecture modules gated_deltanet/muon/ttt_memory)
  research/modernablation_config.json
  research/modernablation_runner.py
  research/modernablation_schema.py
  pins.json

Runs the seven configured arms sequentially on one pod against one verified
1 GB shard. Writes ``artifacts/<arm>/{run.json,eval.json,ckpt,...}`` and a
durable ``status.json`` polled by the local watcher. Supports skip-valid
resume and fail-closed pin/config/CLI/param/config validation.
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

try:  # imported as research.modernablation_runner or run as script
    from research.modernablation_schema import (
        ARM_SPECS,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_ROUND,
        EXPECTED_SEED,
        config_subset_mismatches,
        expected_tokens,
        load_config_file,
        sha256_file,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from modernablation_schema import (  # type: ignore
        ARM_SPECS,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_ROUND,
        EXPECTED_SEED,
        config_subset_mismatches,
        expected_tokens,
        load_config_file,
        sha256_file,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )

ROOT = Path(__file__).resolve().parents[1]
COMMON_SRC_FILES = [
    "src/atomzero/__init__.py",
    "src/atomzero/transformer.py",
    "src/atomzero/lora.py",
    "src/atomzero/gated_deltanet.py",
    "src/atomzero/muon.py",
    "src/atomzero/ttt_memory.py",
]
COMMON_RESEARCH_FILES = [
    "research/__init__.py",
    "research/train_dense_lm.py",
    "research/eval_pretrain.py",
    "research/adapter_runtime.py",
]
HARNESS_NAME = "modern_block_ablation"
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


def atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def arm_needed_files(arm: dict) -> list[str]:
    files = list(COMMON_SRC_FILES) + list(COMMON_RESEARCH_FILES)
    for rel in arm.get("extra_files", []):
        if isinstance(rel, str) and rel and rel not in files:
            files.append(rel)
    return files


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
                            "User-Agent": "atomzero-modernablation/1",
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


def verify_corpus(path: Path, cfg: dict, logfile: Path) -> dict:
    corpus_cfg = cfg["corpus"]
    vocab = int(corpus_cfg["vocab"])
    size = path.stat().st_size
    if size % 2 != 0:
        raise RuntimeError(f"shard bytes {size} not divisible by 2")
    if size != int(corpus_cfg["shard_bytes"]):
        raise RuntimeError(
            f"shard bytes {size} != expected {corpus_cfg['shard_bytes']}")
    arr = np.memmap(path, dtype=np.uint16, mode="r")
    n = int(len(arr))
    if n != int(corpus_cfg["shard_tokens"]):
        raise RuntimeError(
            f"shard tokens {n} != expected {corpus_cfg['shard_tokens']}")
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
    expected_sha = str(corpus_cfg.get("shard_sha256") or "").lower()
    if not expected_sha:
        raise RuntimeError("corpus shard_sha256 pin missing from config")
    if sha.lower() != expected_sha:
        raise RuntimeError(
            f"corpus sha256 {sha} != pinned expected {expected_sha}")
    return meta


def verify_bundle_pins(wt: Path, cfg: dict, cfg_path: Path,
                       logfile: Path) -> list[str]:
    """Fail-closed check of pins.json against every bundled file."""
    problems: list[str] = []
    pins_path = wt / "pins.json"
    if not pins_path.is_file():
        return [f"pins.json missing at {pins_path}"]
    try:
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"cannot read pins.json: {exc!r}"]
    if not isinstance(pins, dict):
        return ["pins.json is not an object"]
    if pins.get("harness") != HARNESS_NAME:
        problems.append(
            f"pins harness {pins.get('harness')!r} != {HARNESS_NAME!r}")
    if pins.get("round") != cfg.get("round"):
        problems.append(
            f"pins round {pins.get('round')!r} != config round "
            f"{cfg.get('round')!r}")
    if pins.get("phase") != cfg.get("phase"):
        problems.append(
            f"pins phase {pins.get('phase')!r} != config phase "
            f"{cfg.get('phase')!r}")
    if pins.get("name") != cfg.get("name"):
        problems.append(
            f"pins name {pins.get('name')!r} != config {cfg.get('name')!r}")
    if pins.get("arms") != list(cfg.get("arms", {}).keys()):
        problems.append(
            f"pins arms {pins.get('arms')!r} != config arms "
            f"{list(cfg.get('arms', {}).keys())!r}")
    config_sha = sha256_file(cfg_path)
    if pins.get("config_sha256") != config_sha:
        problems.append(
            f"pins config_sha256 {pins.get('config_sha256')!r} != "
            f"actual config sha256 {config_sha}")
    files = pins.get("files")
    if not isinstance(files, list) or not files:
        problems.append("pins.json has no files list")
        return problems
    checked = 0
    for item in files:
        if not isinstance(item, dict):
            problems.append("pins.json malformed file entry")
            continue
        rel = item.get("path")
        if not isinstance(rel, str) or not rel:
            problems.append("pins.json file entry missing path")
            continue
        path = wt / rel
        if not path.is_file():
            problems.append(f"pinned file missing: {rel}")
            continue
        if path.stat().st_size != int(item.get("bytes", -1)):
            problems.append(f"pinned file bytes mismatch: {rel}")
        if sha256_file(path) != item.get("sha256"):
            problems.append(f"pinned file sha256 mismatch: {rel}")
        checked += 1
    if checked != len(files):
        problems.append(f"pins checked {checked}/{len(files)} files")
    for arm_name, arm in cfg.get("arms", {}).items():
        want_commit = arm.get("source", {}).get("commit")
        arm_pins = [item for item in files
                    if isinstance(item, dict)
                    and str(item.get("path", "")).startswith(
                        f"arms/{arm_name}/")]
        if not arm_pins:
            problems.append(f"pins.json has no files for arm {arm_name}")
        for item in arm_pins:
            if item.get("source_commit") != want_commit:
                problems.append(
                    f"pin {item.get('path')} source_commit="
                    f"{item.get('source_commit')!r} != {want_commit!r}")
    if problems:
        for p in problems:
            log(f"pins check problem: {p}", logfile)
    else:
        log(f"pins check OK files={len(files)} config_sha={config_sha}",
            logfile)
    return problems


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


def _count_state_params(state) -> int:
    """Count unique state_dict parameters, deduplicating tied weights.

    ``TransformerLM`` ties ``self.head.weight = self.tok.weight`` so the saved
    state_dict contains both ``tok.weight`` and ``head.weight`` aliasing the
    same storage while ``model.parameters()`` counts that tensor once. Count
    each parameter storage/shape/offset identity once so the result matches
    ``sum(p.numel() for p in model.parameters())``.
    """
    if not isinstance(state, dict):
        return -1
    seen: set[tuple] = set()
    total = 0
    for value in state.values():
        if not hasattr(value, "numel"):
            return -1
        try:
            storage = value.untyped_storage()
            identity = (
                int(storage.data_ptr()),
                int(value.storage_offset()),
                tuple(value.shape),
                tuple(value.stride()),
            )
        except Exception:  # noqa: BLE001
            identity = None
        if identity is not None:
            if identity in seen:
                continue
            seen.add(identity)
        total += int(value.numel())
    return total


def _checkpoint_metadata(path: Path, logfile: Path) -> dict | None:
    try:
        import torch
        ck = torch.load(path, map_location="cpu", weights_only=False)
        if not isinstance(ck, dict):
            raise ValueError("checkpoint is not a dict")
        step = int(ck.get("step", -1))
        seen = int(ck.get("seen", -1))
        state = ck.get("state")
        params = _count_state_params(state)
        config = ck.get("config")
        meta = {
            "step": step,
            "seen": seen,
            "params": params,
            "config": config if isinstance(config, dict) else None,
            "base_lr": ck.get("base_lr"),
            "warmup": ck.get("warmup"),
            "optimizer_name": ck.get("optimizer_name"),
        }
        del ck, state
        gc.collect()
        return meta
    except Exception as exc:  # noqa: BLE001
        log(f"checkpoint metadata read failed for {path}: {exc!r}", logfile)
        return None


def validate_checkpoint_metadata(cfg: dict, arm_name: str,
                                 meta: dict | None) -> list[str]:
    if not isinstance(meta, dict):
        return [f"{arm_name}: checkpoint metadata unavailable"]
    arm = cfg["arms"][arm_name]
    problems: list[str] = []
    recipe = cfg["recipe"]
    if meta.get("params") != int(arm["expected_params"]):
        problems.append(
            f"{arm_name}: checkpoint params={meta.get('params')!r} expected "
            f"{arm['expected_params']}")
    config = meta.get("config")
    if not isinstance(config, dict):
        problems.append(f"{arm_name}: checkpoint config missing/not object")
    else:
        problems.extend(
            f"{arm_name}: checkpoint.config {p}"
            for p in config_subset_mismatches(
                config, arm["expected_config_subset"], "expected"))
    base_lr = meta.get("base_lr")
    if isinstance(base_lr, bool) or not isinstance(base_lr, (int, float)) \
            or abs(float(base_lr) - float(recipe["lr"])) > 1e-12:
        problems.append(
            f"{arm_name}: checkpoint base_lr={base_lr!r} expected "
            f"{recipe['lr']!r}")
    warmup = meta.get("warmup")
    if not isinstance(warmup, int) or isinstance(warmup, bool) \
            or warmup != int(recipe["warmup"]):
        problems.append(
            f"{arm_name}: checkpoint warmup={warmup!r} expected "
            f"{recipe['warmup']!r}")
    opt = meta.get("optimizer_name")
    if opt not in (None, "adamw"):
        problems.append(
            f"{arm_name}: checkpoint optimizer_name={opt!r} expected 'adamw'")
    return problems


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
                   corpus_abs: Path, tokenizer_abs: Path,
                   out_path: Path) -> list[str]:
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


def _eval_entry(eval_obj):
    if isinstance(eval_obj, list):
        return eval_obj[0] if eval_obj else None
    return eval_obj


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="research/modernablation_config.json")
    ap.add_argument("--workspace", default="/workspace/modernablation")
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
        cfg, cfg_err = load_config_file(cfg_path)
        if cfg_err or cfg is None:
            raise RuntimeError(cfg_err or "config load failed")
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
    pin_problems = verify_bundle_pins(wt, cfg, cfg_path, runner_log)
    if pin_problems:
        msg = "pins invalid: " + "; ".join(pin_problems)
        log(msg, runner_log)
        write_status(status_path, state="failed", stage="pins",
                     errors=pin_problems, error=msg,
                     completed_arms=[], failed={})
        return 1

    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    tokens = expected_tokens(cfg)
    arms_meta = {
        name: {
            "family": arm.get("family"),
            "role": arm.get("role"),
            "dropped_component": arm.get("dropped_component"),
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
        "harness": HARNESS_NAME,
        "name": cfg.get("name"),
        "round": cfg.get("round"),
        "seed": int(cfg["seed"]),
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
        corpus_meta = verify_corpus(corpus_abs, cfg, runner_log)
        atomic_write_json(artifacts / "corpus_meta.json", corpus_meta)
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

    for arm_name in cfg["arms"]:
        arm = cfg["arms"][arm_name]
        arm_dir = wt / "arms" / arm_name
        arm_art = artifacts / arm_name
        arm_art.mkdir(parents=True, exist_ok=True)
        ckpt_dir = arm_art / "ckpt"
        ckpt_dir.mkdir(parents=True, exist_ok=True)

        existing = validate_run_artifacts(cfg, arm_name, arm_art)
        if existing["valid"]:
            log(f"arm {arm_name} SKIP complete valid artifacts", runner_log)
            completed_arms.append(arm_name)
            loss = existing.get("eval_loss")
            wall = existing.get("train_wall_seconds")
            arm_params = existing.get("params")
            arm_config = (existing.get("eval_entry") or {}).get("config")
            write_status(status_path, state="training", arm=arm_name,
                         step=steps, tokens=tokens, val_loss=loss,
                         val=loss,
                         tok_s=existing.get("tok_s"),
                         elapsed_s=wall, elapsed=wall,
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
        model_meta = _checkpoint_metadata(model_pt, runner_log) \
            if model_pt.is_file() else None
        ckpt_meta_problems = (
            validate_checkpoint_metadata(cfg, arm_name, model_meta)
            if model_meta is not None else [])
        final_ckpt_valid = bool(
            model_meta is not None and not ckpt_meta_problems
            and model_meta.get("step") == steps
            and model_meta.get("seen") == tokens)
        reused_train = False
        train_wall = 0.0
        final_row = None
        if final_ckpt_valid:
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
            final_row = {"step": model_meta["step"],
                         "tokens": model_meta["seen"],
                         "elapsed_s": train_wall}
            if isinstance(resume_meta.get("final_row"), dict):
                final_row.update(resume_meta["final_row"])
            log(f"arm {arm_name} REUSE trained checkpoint "
                f"step={model_meta['step']} tokens={model_meta['seen']} "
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
                    meta = _checkpoint_metadata(model_pt, runner_log)
                    if meta and 0 <= meta.get("step", -1) < steps:
                        meta_problems = validate_checkpoint_metadata(
                            cfg, arm_name, meta)
                        if not meta_problems:
                            need_resume = True
                        else:
                            log(f"arm {arm_name} partial checkpoint metadata "
                                f"mismatch: {meta_problems[:4]}", runner_log)
                    else:
                        # Final-step stale checkpoint with metadata mismatch:
                        # overwrite fresh rather than silently reuse.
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

                def on_row(obj: dict, _name=arm_name,
                           _attempt=attempt) -> None:
                    if "step" in obj:
                        elapsed = obj.get(
                            "elapsed_s",
                            round(time.time() - train_t0 + spent, 1))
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
                    meta = _checkpoint_metadata(model_pt, runner_log)
                    meta_problems = validate_checkpoint_metadata(
                        cfg, arm_name, meta)
                    if (not meta_problems and meta
                            and meta.get("step") == steps
                            and meta.get("seen") == tokens):
                        train_ok = True
                        train_wall = round(spent, 1)
                        final_row = {"step": meta["step"],
                                     "tokens": meta["seen"],
                                     "elapsed_s": train_wall}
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
                            if isinstance(last_log, dict) \
                                    and "val_loss" in last_log:
                                final_row["val_loss"] = last_log["val_loss"]
                        log(f"arm {arm_name} train OK wall={train_wall}s "
                            f"tokens={tokens}", runner_log)
                        break
                    log(f"arm {arm_name} attempt {attempt} final checkpoint "
                        f"mismatch meta={meta} problems={meta_problems[:4]} "
                        f"want step={steps} tokens={tokens}", runner_log)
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
            atomic_write_json(resume_meta_path, {
                "train_wall_seconds": train_wall,
                "final_row": final_row,
                "finished_utc": now_utc(),
            })
        log(f"arm {arm_name} train done wall={train_wall}s "
            f"tokens={(final_row or {}).get('tokens')}", runner_log)

        # Evaluation with retries; write to a temp file then atomically promote.
        write_status(status_path, state="evaluating", arm=arm_name,
                     step=steps, tokens=tokens,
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
                eval_entry, eval_loss, entry_problems = validate_eval_report(
                    cfg, arm_name, eval_report)
                if entry_problems:
                    raise ValueError("; ".join(entry_problems[:6]))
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
            "harness": HARNESS_NAME,
            "round": cfg.get("round"),
            "arm": arm_name,
            "name": cfg.get("name"),
            "source": arm.get("source"),
            "source_commit": (arm.get("source") or {}).get("commit"),
            "family": arm.get("family"),
            "role": arm.get("role"),
            "dropped_component": arm.get("dropped_component"),
            "model": arm.get("model"),
            "cli_args": list(arm.get("cli_args", [])),
            "expected_config_subset": arm.get("expected_config_subset"),
            "architecture_config": eval_entry.get("config"),
            "config_matches_expected": True,
            "cmd": train_cmd,
            "eval_cmd": eval_cmd,
            "seed": int(cfg["seed"]),
            "tokens": tokens,
            "steps": steps,
            "train_wall_seconds": train_wall,
            "final_row": final_row,
            "final_train_val_loss": (final_row or {}).get("val_loss"),
            "params": int(eval_entry["params"]),
            "params_expected": arm.get("expected_params"),
            "eval_loss": eval_loss,
            "baseline_eval_loss": float(cfg["baseline"]["eval_loss"]),
            "corpus": {
                "path": str(corpus_abs),
                "bytes": corpus_meta["bytes"],
                "sha256": corpus_meta["sha256"],
                "tokens": corpus_meta["tokens"],
            },
            "finished_utc": now_utc(),
        }
        atomic_write_json(arm_art / "run.json", run_payload)
        log(f"arm {arm_name} eval done loss={eval_loss} params="
            f"{eval_entry.get('params')}", runner_log)
        completed_arms.append(arm_name)
        write_status(status_path, state="training", arm=arm_name,
                     step=steps, tokens=tokens,
                     val_loss=eval_loss, val=eval_loss,
                     tok_s=(float(tokens) / train_wall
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
        "harness": HARNESS_NAME,
        "round": cfg.get("round"),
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
    atomic_write_json(artifacts / "pod_summary.json", pod_summary)
    write_status(
        status_path,
        state="done" if all_ok else "failed",
        name=cfg.get("name"),
        arm=None,
        step=steps,
        tokens=tokens,
        completed_arms=completed_arms,
        failed=failed,
        error=None if all_ok else "one or more arms failed",
        summary=str(artifacts / "pod_summary.json"),
    )
    log("ALL ARMS COMPLETE" if all_ok else
        f"FINISHED WITH FAILURES {list(failed)}", runner_log)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
