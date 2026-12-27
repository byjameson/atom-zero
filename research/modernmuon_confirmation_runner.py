"""Pod-side sequential runner for the pre-registered modern block + Muon
confirmation package.

Expects a workspace such as ``/workspace/modernmuonconf`` (primary reuse mode,
runs ONLY the 3 candidate ``modern_muon`` seeds) or
``/workspace/modernmuonconf_paired`` (paired fallback mode, runs 3 AdamW
``modern`` baseline + 3 ``modern_muon`` candidate runs) built by
``research/build_modernmuon_confirmation_bundle.py`` containing:
  data/chat_en_bpe8k.json
  arms/<arm>/src/atomzero/...       (baseline and candidate branch code)
  arms/<arm>/research/train_dense_lm.py, eval_pretrain.py, adapter_runtime.py
  arms/<arm>/<extra_files from config, e.g. src/atomzero/muon.py>
  research/<config>.json
  research/modernmuon_confirmation_runner.py
  research/modernmuon_confirmation_schema.py
  pins.json

Runs config ``run_order`` sequentially on one pod against one verified 1 GB
shard. Writes ``artifacts/<arm>_s<seed>/{run.json,eval.json,ckpt,...}`` and a
durable ``status.json`` polled by the local watcher. Supports skip-valid
resume and fail-closed pin/config/CLI/param validation.
"""
from __future__ import annotations

import argparse
import copy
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

try:  # imported as ``research.modernmuon_confirmation_runner`` or run as script
    from research.modernmuon_confirmation_schema import (
        CANDIDATE_ARM,
        EXPECTED_MUON_OPTIMIZER_CONFIG,
        config_subset_mismatches,
        expected_tokens,
        load_config_file,
        run_id_for,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from modernmuon_confirmation_schema import (  # type: ignore
        CANDIDATE_ARM,
        EXPECTED_MUON_OPTIMIZER_CONFIG,
        config_subset_mismatches,
        expected_tokens,
        load_config_file,
        run_id_for,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )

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
                            "User-Agent": "atomzero-modernmuon-confirmation/1",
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
    if pins.get("harness") != "modernmuon_confirmation":
        problems.append(
            f"pins harness {pins.get('harness')!r} != "
            f"'modernmuon_confirmation'")
    if pins.get("round") != cfg.get("round"):
        problems.append(
            f"pins round {pins.get('round')!r} != config round "
            f"{cfg.get('round')!r}")
    if pins.get("baseline_mode") != cfg.get("baseline_mode"):
        problems.append(
            f"pins baseline_mode {pins.get('baseline_mode')!r} != config "
            f"{cfg.get('baseline_mode')!r}")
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


def _checkpoint_metadata(path: Path, logfile: Path) -> dict | None:
    """Read step/seen/params plus runtime optimizer/schedule/architecture."""
    try:
        import torch
        ck = torch.load(path, map_location="cpu", weights_only=False)
        if not isinstance(ck, dict):
            raise ValueError("checkpoint is not a dict")
        step = int(ck.get("step", -1))
        seen = int(ck.get("seen", -1))
        state = ck.get("state")
        params = (sum(int(v.numel()) for v in state.values())
                  if isinstance(state, dict) else -1)
        config = ck.get("config")
        meta = {
            "step": step,
            "seen": seen,
            "params": params,
            "config": copy.deepcopy(config) if isinstance(config, dict)
            else None,
            "optimizer_name": ck.get("optimizer_name"),
            "optimizer_config": copy.deepcopy(ck.get("optimizer_config")),
            "warmup": ck.get("warmup"),
            "base_lr": ck.get("base_lr"),
        }
        del ck, state
        gc.collect()
        return meta
    except Exception as exc:  # noqa: BLE001
        log(f"checkpoint metadata read failed for {path}: {exc!r}", logfile)
        return None


def _close_number(got, want: float) -> bool:
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    if not math.isfinite(float(got)):
        return False
    return math.isclose(float(got), float(want), rel_tol=1e-12, abs_tol=0.0)


def validate_checkpoint_metadata(cfg: dict, arm_name: str,
                                 meta: dict | None) -> list[str]:
    """Fail-closed validation of checkpoint runtime metadata for one arm.

    Candidate ``modern_muon`` checkpoints must carry explicit
    ``optimizer_name="muon"`` and matching Muon ``optimizer_config``.
    Paired baseline ``modern`` checkpoints come from the pinned legacy AdamW
    trainer that did not write ``optimizer_name``/``optimizer_config``; an
    absent/None optimizer_name is therefore accepted for the baseline arm only
    and normalized to ``adamw``/None, while any non-AdamW claim fails.
    Architecture config and base_lr/warmup schedule are validated for both.
    """
    if not isinstance(meta, dict):
        return [f"{arm_name}: checkpoint metadata unavailable"]
    arm = (cfg.get("arms") or {}).get(arm_name)
    if not isinstance(arm, dict):
        return [f"{arm_name}: unknown arm for checkpoint metadata"]
    problems: list[str] = []
    expected_config = arm.get("expected_config_subset")
    config = meta.get("config")
    if not isinstance(config, dict):
        problems.append(f"{arm_name}: checkpoint config missing or not object")
    else:
        problems.extend(
            f"{arm_name}: checkpoint.config {p}"
            for p in config_subset_mismatches(
                config, expected_config, "expected"))
    recipe = cfg["recipe"]
    expected_lr = float(recipe["lr"])
    base_lr = meta.get("base_lr")
    if not _close_number(base_lr, expected_lr):
        problems.append(
            f"{arm_name}: checkpoint base_lr={base_lr!r} expected "
            f"{expected_lr!r}")
    warmup = meta.get("warmup")
    if not isinstance(warmup, int) or isinstance(warmup, bool) \
            or warmup != int(recipe["warmup"]):
        problems.append(
            f"{arm_name}: checkpoint warmup={warmup!r} expected "
            f"{recipe['warmup']!r}")
    opt_name = meta.get("optimizer_name")
    opt_cfg = meta.get("optimizer_config")
    if arm_name == CANDIDATE_ARM:
        expected_opt = (arm.get("optimizer_config")
                        if isinstance(arm.get("optimizer_config"), dict)
                        else EXPECTED_MUON_OPTIMIZER_CONFIG)
        if opt_name != "muon":
            problems.append(
                f"{arm_name}: checkpoint optimizer_name={opt_name!r} "
                f"expected 'muon'")
        if not isinstance(opt_cfg, dict):
            problems.append(
                f"{arm_name}: checkpoint optimizer_config missing or not "
                f"object")
        else:
            for key, want in expected_opt.items():
                if key not in opt_cfg:
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.{key} "
                        f"missing")
                    continue
                got = opt_cfg[key]
                if isinstance(want, bool):
                    if not isinstance(got, bool) or got is not want:
                        problems.append(
                            f"{arm_name}: checkpoint "
                            f"optimizer_config.{key}={got!r} expected "
                            f"{want!r}")
                elif isinstance(want, float):
                    if not _close_number(got, want):
                        problems.append(
                            f"{arm_name}: checkpoint "
                            f"optimizer_config.{key}={got!r} expected "
                            f"{want!r}")
                elif got != want:
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.{key}="
                        f"{got!r} expected {want!r}")
            # Trainer-written AdamW fallback fields, when present, must also
            # match the frozen recipe.
            opt_cfg_global = cfg.get("optimizer") or {}
            if "betas" in opt_cfg:
                want_betas = [float(x) for x in opt_cfg_global.get(
                    "adamw_betas", [0.9, 0.95])]
                got_betas = opt_cfg.get("betas")
                if not isinstance(got_betas, (list, tuple)) \
                        or len(got_betas) != len(want_betas) \
                        or not all(_close_number(a, b) for a, b
                                   in zip(got_betas, want_betas)):
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.betas="
                        f"{got_betas!r} expected {want_betas!r}")
            if "weight_decay" in opt_cfg:
                want_wd = opt_cfg_global.get("adamw_weight_decay", 0.1)
                if not _close_number(opt_cfg.get("weight_decay"), want_wd):
                    problems.append(
                        f"{arm_name}: checkpoint "
                        f"optimizer_config.weight_decay="
                        f"{opt_cfg.get('weight_decay')!r} expected "
                        f"{want_wd!r}")
            if "eps" in opt_cfg and not _close_number(
                    opt_cfg.get("eps"), 1e-8):
                problems.append(
                    f"{arm_name}: checkpoint optimizer_config.eps="
                    f"{opt_cfg.get('eps')!r} expected 1e-08")
    else:
        expected_name = arm.get("optimizer_name") or "adamw"
        if opt_name not in (None, expected_name):
            problems.append(
                f"{arm_name}: checkpoint optimizer_name={opt_name!r} "
                f"expected None/{expected_name!r}")
        if opt_cfg is not None:
            problems.append(
                f"{arm_name}: checkpoint optimizer_config={opt_cfg!r} "
                f"expected None")
    return problems


def verified_checkpoint_metadata(arm_name: str, meta: dict) -> dict:
    """Return normalized runtime metadata after validation for run.json."""
    if arm_name == CANDIDATE_ARM:
        got_cfg = meta.get("optimizer_config") or {}
        opt_config = {
            key: got_cfg[key] for key in EXPECTED_MUON_OPTIMIZER_CONFIG
            if key in got_cfg
        }
        return {
            "optimizer_name": meta.get("optimizer_name"),
            "optimizer_config": opt_config,
            "architecture_config": copy.deepcopy(meta.get("config")),
        }
    return {
        "optimizer_name": "adamw",
        "optimizer_config": None,
        "architecture_config": copy.deepcopy(meta.get("config")),
    }


def _atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def build_train_cmd(cfg: dict, arm_name: str, arm_dir: Path, ckpt_dir: Path,
                    corpus_abs: Path, seed: int) -> list[str]:
    recipe = cfg["recipe"]
    arm = cfg["arms"][arm_name]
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
        "--seed", str(seed),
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
    for line in log_path.read_text(encoding="utf-8",
                                    errors="replace").splitlines():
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--workspace", default="")
    args = ap.parse_args(argv)

    cfg_arg = Path(args.config)
    if cfg_arg.is_absolute():
        cfg_path = cfg_arg
    elif cfg_arg.is_file():
        cfg_path = cfg_arg.resolve()
    elif args.workspace:
        cfg_path = (Path(args.workspace) / cfg_arg).resolve()
    else:
        cfg_path = cfg_arg

    cfg, cfg_err = load_config_file(cfg_path)
    if cfg_err or cfg is None:
        print(f"[{now_utc()}] config failed: {cfg_err}", flush=True)
        return 1
    wt = (Path(args.workspace) if args.workspace
          else Path(cfg.get("runner", {}).get("workspace", ""))).resolve()
    artifacts = wt / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    status_path = wt / "status.json"
    runner_log = artifacts / "runner.log"
    _STATUS_FIXED.clear()

    def fail(stage: str, msg: str) -> int:
        log(f"{stage} failed: {msg}", runner_log)
        write_status(status_path, state="failed", stage=stage, error=msg,
                     errors=[msg], name=cfg.get("name") if isinstance(
                         cfg, dict) else None,
                     phase=cfg.get("phase") if isinstance(cfg, dict) else None,
                     round=cfg.get("round") if isinstance(cfg, dict) else None,
                     run_id=None, arm=None, seed=None, run_index=0,
                     total_runs=0, step=0, tokens=0, val_loss=None, val=None,
                     tok_s=None, elapsed_s=0, elapsed=0, completed_runs=[],
                     failed={})
        return 1

    cfg_problems = validate_config(cfg)
    if cfg_problems:
        log(f"config validation problems: {cfg_problems}", runner_log)
        return fail("config", "; ".join(cfg_problems))

    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    tokens = expected_tokens(cfg)
    if tokens != int(recipe["tokens"]):
        return fail("config",
                    f"recipe tokens {recipe['tokens']} != computed {tokens}")
    runs = [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]
    total_runs = len(runs)
    completed_runs: list[str] = []
    failed: dict[str, dict] = {}
    runs_meta = {
        name: {
            "family": arm.get("family"),
            "source": arm.get("source"),
            "model": arm.get("model"),
            "expected_params": arm.get("expected_params"),
            "param_delta_vs_baseline_pct": arm.get(
                "param_delta_vs_baseline_pct"),
            "cli_args": arm.get("cli_args"),
            "expected_config_subset": arm.get("expected_config_subset"),
            "extra_files": arm.get("extra_files", []),
        }
        for name, arm in cfg["arms"].items()
    }
    config_sha = sha256_file(cfg_path)
    _STATUS_FIXED.update({
        "harness": "modernmuon_confirmation",
        "name": cfg.get("name"),
        "phase": cfg.get("phase"),
        "baseline_mode": cfg.get("baseline_mode"),
        "round": cfg.get("round"),
        "config_sha256": config_sha,
        "runs_meta": runs_meta,
        "capacity_match": cfg.get("capacity_match"),
        "frozen_recipe": recipe,
        "frozen_eval": cfg["eval"],
    })
    log(f"runner start wt={wt} config={cfg_path} name={cfg.get('name')} "
        f"phase={cfg.get('phase')} runs={runs}", runner_log)
    write_status(status_path, state="starting", name=cfg.get("name"),
                 run_id=None, arm=None, seed=None, run_index=0,
                 total_runs=total_runs, step=0, tokens=0, val_loss=None,
                 val=None, tok_s=None, elapsed_s=0, elapsed=0,
                 completed_runs=completed_runs, failed=failed, error=None)

    pin_problems = verify_bundle_pins(wt, cfg, cfg_path, runner_log)
    if pin_problems:
        return fail("pins", "; ".join(pin_problems))

    # Preflight: all arm code and arm CLI mapping must be valid before any
    # GPU/corpus work starts.
    for arm_name, arm in cfg["arms"].items():
        arm_dir = wt / "arms" / arm_name
        needed = [arm_dir / rel for rel in arm_needed_files(arm)]
        missing = [str(p) for p in needed if not p.is_file()]
        if missing:
            return fail("preflight", f"arm {arm_name} missing code: {missing}")
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([
            str(arm_dir), str(arm_dir / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"
        if cfg.get("runner", {}).get("preflight_check_cli_help", True):
            cli_problems = check_cli_flags_supported(
                arm_dir, env, arm_name, arm.get("cli_args", []))
            if cli_problems:
                return fail("preflight", "; ".join(cli_problems))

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
        _atomic_write_json(artifacts / "corpus_meta.json", corpus_meta)
    except Exception as exc:  # noqa: BLE001
        return fail("corpus", repr(exc))

    max_train_attempts = max(1, int(cfg.get("runner", {}).get(
        "max_run_attempts", 2)))
    eval_attempts = max(1, int(cfg.get("runner", {}).get(
        "eval_attempts", 3)))

    for run_index, (arm_name, seed) in enumerate(runs, start=1):
        arm = cfg["arms"][arm_name]
        arm_dir = wt / "arms" / arm_name
        run_id = run_id_for(arm_name, seed)
        run_art = artifacts / run_id
        run_art.mkdir(parents=True, exist_ok=True)
        ckpt_dir = run_art / "ckpt"
        ckpt_dir.mkdir(parents=True, exist_ok=True)

        rec = validate_run_artifacts(
            cfg, arm_name, seed, run_art, source="modernmuon",
            config_sha256=config_sha)
        if rec["valid"]:
            log(f"run {run_id} SKIP complete valid artifacts "
                f"({run_index}/{total_runs})", runner_log)
            completed_runs.append(run_id)
            wall = rec.get("train_wall_seconds")
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         step=steps, tokens=tokens,
                         val_loss=rec.get("eval_loss"),
                         val=rec.get("eval_loss"),
                         tok_s=rec.get("tok_s"), elapsed_s=wall, elapsed=wall,
                         completed_runs=completed_runs, failed=failed,
                         skipped_complete=True, error=None,
                         cli_args=arm.get("cli_args"),
                         params=rec.get("params"),
                         params_expected=arm.get("expected_params"),
                         architecture_config=(rec.get("eval_entry") or {}).get(
                             "config"),
                         config_matches_expected=bool(
                             (rec.get("run") or {}).get(
                                 "config_matches_expected") is True
                             and rec.get("valid")))
            continue

        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([
            str(arm_dir), str(arm_dir / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"

        train_cmd = build_train_cmd(cfg, arm_name, arm_dir, ckpt_dir,
                                    corpus_abs, seed)
        spent_path = run_art / "train_spent_seconds.json"
        spent = 0.0
        if spent_path.is_file():
            try:
                spent = float(json.loads(
                    spent_path.read_text(encoding="utf-8")).get(
                        "seconds", 0.0))
            except Exception:  # noqa: BLE001
                spent = 0.0
        resume_meta_path = run_art / "resume_meta.json"
        model_pt = ckpt_dir / "model.pt"
        model_meta = (_checkpoint_metadata(model_pt, runner_log)
                      if model_pt.is_file() else None)
        reused_train = False
        train_wall = 0.0
        final_row = None
        verified_meta = None
        if model_meta and model_meta.get("step") == steps \
                and model_meta.get("seen") == tokens:
            meta_problems = validate_checkpoint_metadata(
                cfg, arm_name, model_meta)
            if meta_problems:
                err = ("reused final checkpoint metadata mismatch: "
                       + "; ".join(meta_problems))
                log(f"run {run_id} {err}", runner_log)
                failed[run_id] = {
                    "stage": "checkpoint_metadata", "error": err,
                    "problems": meta_problems,
                }
                write_status(status_path, state="training",
                             name=cfg.get("name"), run_id=run_id,
                             arm=arm_name, seed=seed, run_index=run_index,
                             total_runs=total_runs, failed=failed,
                             completed_runs=completed_runs, error=err)
                continue
            reused_train = True
            verified_meta = verified_checkpoint_metadata(arm_name, model_meta)
            resume_meta = {}
            if resume_meta_path.is_file():
                try:
                    resume_meta = json.loads(
                        resume_meta_path.read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    resume_meta = {}
            train_wall = round(float(
                resume_meta.get("train_wall_seconds") or spent or 0.0), 1)
            final_row = {"step": model_meta.get("step"),
                         "tokens": model_meta.get("seen"),
                         "elapsed_s": train_wall}
            if isinstance(resume_meta.get("final_row"), dict):
                final_row.update(resume_meta["final_row"])
            log(f"run {run_id} REUSE trained checkpoint "
                f"step={model_meta.get('step')} "
                f"tokens={model_meta.get('seen')} "
                f"wall={train_wall}s opt="
                f"{verified_meta['optimizer_name']}", runner_log)

        if not reused_train:
            log(f"run {run_id} start cmd={' '.join(train_cmd)}", runner_log)
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         step=0, tokens=0, val_loss=None, val=None,
                         tok_s=None, elapsed_s=0, elapsed=0,
                         completed_runs=completed_runs, failed=failed,
                         error=None, cli_args=arm.get("cli_args"),
                         params=None,
                         params_expected=arm.get("expected_params"),
                         architecture_config=None,
                         config_matches_expected=None)
            train_ok = False
            last_rc = None
            last_rows: list[dict] = []
            last_meta_problems: list[str] = []
            resume_meta_problems: list[str] = []
            for attempt in range(1, max_train_attempts + 1):
                cmd = list(train_cmd)
                need_resume = False
                if model_pt.is_file():
                    meta = _checkpoint_metadata(model_pt, runner_log)
                    if meta and 0 <= meta.get("step", -1) < steps:
                        resume_problems = validate_checkpoint_metadata(
                            cfg, arm_name, meta)
                        if resume_problems:
                            resume_meta_problems = resume_problems
                            break
                        need_resume = True
                    elif meta is None:
                        need_resume = False
                if need_resume:
                    cmd.append("--resume")
                log(f"run {run_id} train attempt "
                    f"{attempt}/{max_train_attempts} resume={need_resume} "
                    f"cmd={' '.join(cmd)}", runner_log)
                write_status(status_path, state="training",
                             name=cfg.get("name"), run_id=run_id,
                             arm=arm_name, seed=seed, run_index=run_index,
                             total_runs=total_runs, step=0, tokens=0,
                             val_loss=None, val=None, tok_s=None,
                             elapsed_s=round(spent, 1),
                             elapsed=round(spent, 1),
                             completed_runs=completed_runs, failed=failed,
                             attempt=attempt, error=None)
                console = run_art / "train_console.log"
                log_path = ckpt_dir / "train_log.jsonl"
                train_t0 = time.time()

                def on_row(obj: dict, _rid=run_id, _arm=arm_name, _seed=seed,
                           _ri=run_index, _attempt=attempt) -> None:
                    if "step" in obj:
                        elapsed = obj.get(
                            "elapsed_s",
                            round(time.time() - train_t0 + spent, 1))
                        write_status(
                            status_path, state="training",
                            name=cfg.get("name"), run_id=_rid, arm=_arm,
                            seed=_seed, run_index=_ri,
                            total_runs=total_runs, step=obj.get("step"),
                            tokens=obj.get("tokens"),
                            val_loss=obj.get("val_loss"),
                            val=obj.get("val_loss"),
                            tok_s=obj.get("tok_s"),
                            elapsed_s=elapsed, elapsed=elapsed,
                            completed_runs=completed_runs, failed=failed,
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
                    if meta and meta.get("step") == steps \
                            and meta.get("seen") == tokens:
                        meta_problems = validate_checkpoint_metadata(
                            cfg, arm_name, meta)
                        if meta_problems:
                            last_meta_problems = meta_problems
                            log(f"run {run_id} attempt {attempt} final "
                                f"checkpoint metadata mismatch: "
                                f"{'; '.join(meta_problems)}", runner_log)
                        else:
                            train_ok = True
                            verified_meta = verified_checkpoint_metadata(
                                arm_name, meta)
                            train_wall = round(spent, 1)
                            final_row = {"step": meta.get("step"),
                                         "tokens": meta.get("seen"),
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
                                    final_row["val_loss"] = \
                                        last_log["val_loss"]
                            log(f"run {run_id} train OK wall={train_wall}s "
                                f"tokens={tokens} opt="
                                f"{verified_meta['optimizer_name']}",
                                runner_log)
                            break
                    else:
                        log(f"run {run_id} attempt {attempt} final checkpoint "
                            f"mismatch meta={meta} want step={steps} "
                            f"tokens={tokens}", runner_log)
                else:
                    log(f"run {run_id} attempt {attempt} FAILED "
                        f"rc={last_rc} wall={attempt_wall:.1f}s", runner_log)
                if attempt < max_train_attempts:
                    time.sleep(min(10 * attempt, 30))
            if not train_ok:
                if resume_meta_problems:
                    err = ("resume checkpoint metadata mismatch: "
                           + "; ".join(resume_meta_problems))
                    log(f"run {run_id} {err}", runner_log)
                    failed[run_id] = {
                        "stage": "resume_metadata", "error": err,
                        "problems": resume_meta_problems,
                    }
                else:
                    err = (f"train failed after {max_train_attempts} "
                           f"attempt(s), rc={last_rc}")
                    if last_meta_problems:
                        err += ("; final checkpoint metadata mismatch: "
                                + "; ".join(last_meta_problems))
                    log(f"run {run_id} {err}", runner_log)
                    failed[run_id] = {
                        "stage": "train", "error": err,
                        "returncode": last_rc,
                        "attempts": max_train_attempts,
                        "problems": last_meta_problems,
                        "log_tail": last_rows[-3:],
                    }
                write_status(status_path, state="training",
                             name=cfg.get("name"), run_id=run_id,
                             arm=arm_name, seed=seed, run_index=run_index,
                             total_runs=total_runs, failed=failed,
                             completed_runs=completed_runs, error=err)
                continue
            _atomic_write_json(resume_meta_path, {
                "train_wall_seconds": train_wall,
                "final_row": final_row,
                "finished_utc": now_utc(),
            })
        log(f"run {run_id} train done wall={train_wall}s "
            f"tokens={(final_row or {}).get('tokens')}", runner_log)

        # Evaluation with retries; write to a temp file then atomically promote.
        write_status(status_path, state="evaluating", name=cfg.get("name"),
                     run_id=run_id, arm=arm_name, seed=seed,
                     run_index=run_index, total_runs=total_runs, step=steps,
                     tokens=tokens,
                     val_loss=(final_row or {}).get("val_loss"),
                     val=(final_row or {}).get("val_loss"),
                     tok_s=(final_row or {}).get("tok_s"),
                     elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     completed_runs=completed_runs, failed=failed,
                     error=None, cli_args=arm.get("cli_args"),
                     params=None,
                     params_expected=arm.get("expected_params"),
                     architecture_config=None,
                     config_matches_expected=None)
        eval_tmp = run_art / "eval.json.tmp"
        eval_final = run_art / "eval.json"
        eval_ok = False
        eval_entry = None
        eval_loss = None
        last_eval_rc = None
        for attempt in range(1, eval_attempts + 1):
            if eval_tmp.exists():
                eval_tmp.unlink()
            eval_cmd = build_eval_cmd(
                cfg, arm_dir, ckpt_dir, corpus_abs, tokenizer_abs, eval_tmp)
            log(f"run {run_id} eval attempt {attempt}/{eval_attempts} "
                f"cmd={' '.join(eval_cmd)}", runner_log)
            eval_console = run_art / "eval_console.log"
            last_eval_rc, _ = run_logged(
                eval_cmd, env, arm_dir, eval_console, append=True)
            if last_eval_rc != 0 or not eval_tmp.is_file():
                log(f"run {run_id} eval attempt {attempt} FAILED "
                    f"rc={last_eval_rc}", runner_log)
                if attempt < eval_attempts:
                    time.sleep(min(10 * attempt, 30))
                continue
            try:
                eval_report = json.loads(
                    eval_tmp.read_text(encoding="utf-8"))
                entry, loss, problems = validate_eval_report(
                    cfg, arm_name, seed, eval_report)
                if problems or entry is None or loss is None:
                    raise ValueError(
                        "eval validation failed: " + "; ".join(problems))
                config_ok = (isinstance(entry.get("config"), dict)
                             and not config_subset_mismatches(
                                 entry["config"],
                                 arm["expected_config_subset"], "expected")
                             and entry["config"].get("ff") ==
                             arm["model"]["ff"])
                if not config_ok:
                    raise ValueError(
                        "eval config_matches_expected failed validation")
                os.replace(eval_tmp, eval_final)
                eval_entry = entry
                eval_loss = loss
                eval_ok = True
                break
            except Exception as exc:  # noqa: BLE001
                log(f"run {run_id} eval attempt {attempt} validation "
                    f"failed: {exc!r}", runner_log)
                if attempt < eval_attempts:
                    time.sleep(min(10 * attempt, 30))
        if not eval_ok:
            err = (f"eval failed after {eval_attempts} attempt(s), "
                   f"rc={last_eval_rc}")
            log(f"run {run_id} {err}", runner_log)
            failed[run_id] = {
                "stage": "eval", "error": err,
                "returncode": last_eval_rc,
                "attempts": eval_attempts,
            }
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         failed=failed, completed_runs=completed_runs,
                         error=err)
            continue

        if not isinstance(verified_meta, dict):
            err = "checkpoint runtime metadata was not verified"
            log(f"run {run_id} {err}", runner_log)
            failed[run_id] = {"stage": "checkpoint_metadata", "error": err}
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         failed=failed, completed_runs=completed_runs,
                         error=err)
            continue
        arch_config = verified_meta["architecture_config"]
        eval_config_obj = eval_entry.get("config")
        config_matches_expected = bool(
            isinstance(arch_config, dict)
            and not config_subset_mismatches(
                arch_config, arm["expected_config_subset"], "expected")
            and isinstance(eval_config_obj, dict)
            and not config_subset_mismatches(
                eval_config_obj, arm["expected_config_subset"], "expected")
            and eval_config_obj.get("ff") == arm["model"]["ff"]
        )
        if not config_matches_expected:
            err = "config_matches_expected comparison failed"
            log(f"run {run_id} {err}", runner_log)
            failed[run_id] = {"stage": "config", "error": err}
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         failed=failed, completed_runs=completed_runs,
                         error=err)
            continue
        opt_name = verified_meta["optimizer_name"]
        opt_config = verified_meta["optimizer_config"]
        run_payload = {
            "schema_version": 1,
            "harness": "modernmuon_confirmation",
            "round": cfg.get("round"),
            "phase": cfg.get("phase"),
            "baseline_mode": cfg.get("baseline_mode"),
            "name": cfg.get("name"),
            "run_id": run_id,
            "arm": arm_name,
            "seed": seed,
            "run_index": run_index,
            "source": arm.get("source"),
            "source_commit": (arm.get("source") or {}).get("commit"),
            "family": arm.get("family"),
            "config_arm": arm,
            "model": arm.get("model"),
            "cli_args": list(arm.get("cli_args", [])),
            "expected_config_subset": arm.get("expected_config_subset"),
            "architecture_config": arch_config,
            "config_matches_expected": config_matches_expected,
            "optimizer_name": opt_name,
            "optimizer_config": opt_config,
            "cmd": train_cmd,
            "eval_cmd": eval_cmd,
            "tokens": tokens,
            "steps": steps,
            "train_wall_seconds": train_wall,
            "final_row": final_row,
            "final_train_val_loss": (final_row or {}).get("val_loss"),
            "params": int(eval_entry["params"]),
            "params_expected": arm.get("expected_params"),
            "param_delta_vs_baseline_pct": arm.get(
                "param_delta_vs_baseline_pct"),
            "baseline_params": cfg["capacity_match"]["baseline_params"],
            "eval_loss": eval_loss,
            "ppl": eval_entry.get("ppl"),
            "bpb": eval_entry.get("bpb"),
            "corpus": {
                "path": str(corpus_abs),
                "bytes": corpus_meta["bytes"],
                "sha256": corpus_meta["sha256"],
                "tokens": corpus_meta["tokens"],
            },
            "config_sha256": config_sha,
            "finished_utc": now_utc(),
        }
        _atomic_write_json(run_art / "run.json", run_payload)
        log(f"run {run_id} eval done loss={eval_loss} params="
            f"{eval_entry.get('params')} bpb={eval_entry.get('bpb')}",
            runner_log)
        completed_runs.append(run_id)
        write_status(status_path, state="training", name=cfg.get("name"),
                     run_id=run_id, arm=arm_name, seed=seed,
                     run_index=run_index, total_runs=total_runs, step=steps,
                     tokens=tokens, val_loss=eval_loss, val=eval_loss,
                     tok_s=(float(tokens) / train_wall
                            if train_wall > 0 else None),
                     elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     completed_runs=completed_runs, failed=failed,
                     error=None, cli_args=arm.get("cli_args"),
                     params=int(eval_entry["params"]),
                     params_expected=arm.get("expected_params"),
                     architecture_config=arch_config,
                     config_matches_expected=config_matches_expected)

    all_ok = (not failed) and len(completed_runs) == total_runs
    pod_summary = {
        "name": cfg.get("name"),
        "phase": cfg.get("phase"),
        "baseline_mode": cfg.get("baseline_mode"),
        "round": cfg.get("round"),
        "finished_utc": now_utc(),
        "config_sha256": config_sha,
        "corpus_meta": corpus_meta,
        "completed_runs": completed_runs,
        "failed": failed,
        "runs_meta": runs_meta,
        "runs": {
            run_id_for(arm_name, seed): {
                "run": str(artifacts / run_id_for(arm_name, seed)
                           / "run.json"),
                "eval": str(artifacts / run_id_for(arm_name, seed)
                            / "eval.json"),
            }
            for arm_name, seed in runs
        },
    }
    _atomic_write_json(artifacts / "pod_summary.json", pod_summary)
    write_status(
        status_path,
        state="done" if all_ok else "failed",
        name=cfg.get("name"),
        run_id=None, arm=None, seed=None, run_index=total_runs,
        total_runs=total_runs, step=steps, tokens=tokens,
        completed_runs=completed_runs, failed=failed,
        error=None if all_ok else "one or more runs failed",
        summary=str(artifacts / "pod_summary.json"),
    )
    log("ALL RUNS COMPLETE" if all_ok
        else f"FINISHED WITH FAILURES {list(failed)}", runner_log)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
