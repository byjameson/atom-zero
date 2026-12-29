"""Pod-side sequential runner for the pre-registered EMA weight-averaging
package on confirmed Modern+Muon (opt-in EMA trainer/eval code pinned at
source commit 7bedf969).

Usage on the pod (workspace ``/workspace/ema``):
  python research/ema_runner.py --phase screen \
      --workspace /workspace/ema
  python research/ema_runner.py --phase confirmation \
      --candidate ema_0p995 --workspace /workspace/ema
  python research/ema_runner.py --phase confirmation \
      --candidate ema_0p999 --workspace /workspace/ema

``--config PATH`` is also accepted (phase/candidate inferred and verified).
Artifacts are phase-scoped under ``artifacts/<phase_key>/<arm>_s<seed>/``
(``screen`` or ``confirmation_<candidate>``) with phase-scoped
``status_<phase_key>.json`` so screen and confirmation artifacts never collide.
Preflight verifies every bundle file pin, frozen config hash, arm source blob
pins, trainer/eval ``--help`` flag acceptance, then downloads and SHA-verifies
the shared 1 GB shard once. Runs config ``run_order`` sequentially with safe
resume/skip, atomic run/eval/status writes, final checkpoint
optimizer/architecture metadata validation and an explicit ``state=done``
marker only when every expected run is VALID.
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
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

try:  # imported as ``research.ema_runner`` or run as script
    from research.ema_schema import (
        ALL_ARMS,
        CANDIDATES,
        CONTROL_ARM,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_PHASE,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_SOURCE_COMMIT,
        EMA_DECAY_BY_ARM,
        EMA_DECAY_CLI_STR,
        EXPECTED_EMA_CONFIG,
        EXPECTED_EMA_TENSORS,
        EXPECTED_TIED_ALIAS_KEYS,
        EXPECTED_CANDIDATE,
        GENERIC_START_SCRIPT,
        GENERIC_STATUS_SCRIPT,
        PHASE_KEYS,
        PHASE_START_SCRIPTS,
        PHASE_STATUS_SCRIPTS,
        SCREEN_KEY,
        config_canonical_sha256,
        config_subset_mismatches,
        expected_optimizer_config,
        expected_run_order_from_cfg,
        expected_tokens,
        frozen_config_problems,
        is_strict_int,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from ema_schema import (  # type: ignore
        ALL_ARMS,
        CANDIDATES,
        CONTROL_ARM,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_PHASE,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_SOURCE_COMMIT,
        EMA_DECAY_BY_ARM,
        EMA_DECAY_CLI_STR,
        EXPECTED_EMA_CONFIG,
        EXPECTED_EMA_TENSORS,
        EXPECTED_TIED_ALIAS_KEYS,
        EXPECTED_CANDIDATE,
        GENERIC_START_SCRIPT,
        GENERIC_STATUS_SCRIPT,
        PHASE_KEYS,
        PHASE_START_SCRIPTS,
        PHASE_STATUS_SCRIPTS,
        SCREEN_KEY,
        config_canonical_sha256,
        config_subset_mismatches,
        expected_optimizer_config,
        expected_run_order_from_cfg,
        expected_tokens,
        frozen_config_problems,
        is_strict_int,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        sha256_bytes,
        source_manifest_sha256,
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
UMBRELLA_NAME = "ema_config.json"
_STATUS_FIXED: dict = {}


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg: str, logfile: Path | None) -> None:
    line = f"[{now_utc()}] {msg}"
    print(line, flush=True)
    if logfile is not None:
        logfile.parent.mkdir(parents=True, exist_ok=True)
        with logfile.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def write_status(path: Path, **kw) -> None:
    merged = dict(_STATUS_FIXED)
    merged.update(kw)
    merged["updated_utc"] = now_utc()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(merged, ensure_ascii=True, indent=2) + "\n",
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


def download_shard(url: str, size: int, dest: Path, logfile: Path | None,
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
                            "User-Agent": "atomzero-ema/1",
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


def verify_corpus(path: Path, cfg: dict, logfile: Path | None) -> dict:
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
                       logfile: Path | None) -> list[str]:
    """Fail-closed check of pins.json for the selected phase config."""
    problems: list[str] = []
    pins_path = wt / "pins.json"
    if not pins_path.is_file():
        return [f"pins.json missing at {pins_path}"]
    pins, err = load_json_strict(pins_path, "pins.json")
    if err:
        return [f"cannot read pins.json: {err}"]
    if not isinstance(pins, dict):
        return ["pins.json is not an object"]
    phase_key = cfg.get("phase_key")
    if phase_key not in PHASE_KEYS:
        return [f"unknown phase_key {phase_key!r}"]
    if pins.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"pins harness {pins.get('harness')!r} != {EXPECTED_HARNESS!r}")
    if pins.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append(
            f"pins base_commit {pins.get('base_commit')!r} != "
            f"{EXPECTED_BASE_COMMIT!r}")
    if pins.get("source_commit") != EXPECTED_SOURCE_COMMIT:
        problems.append(
            f"pins source_commit {pins.get('source_commit')!r} != "
            f"{EXPECTED_SOURCE_COMMIT!r}")
    configs = pins.get("configs")
    if not isinstance(configs, dict) or set(configs) != set(PHASE_KEYS):
        problems.append("pins.json configs must contain all three phase keys")
        configs = configs if isinstance(configs, dict) else {}
    for key in PHASE_KEYS:
        entry = configs.get(key)
        if not isinstance(entry, dict):
            problems.append(f"pins configs.{key} missing or not object")
            continue
        want = {
            "config": f"research/{EXPECTED_CONFIG_FILE[key]}",
            "config_sha256_lf": EXPECTED_CONFIG_LF_SHA256[key],
            "config_canonical_sha256":
                EXPECTED_CONFIG_CANONICAL_SHA256[key],
            "source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
            "phase": EXPECTED_PHASE[key],
            "phase_key": key,
            "candidate": EXPECTED_CANDIDATE[key],
            "name": cfg.get("name") if key == phase_key else None,
            "round": cfg.get("round") if key == phase_key else None,
        }
        if entry.get("config") != want["config"]:
            problems.append(f"pins configs.{key}.config mismatch")
        if entry.get("config_sha256_lf") != want["config_sha256_lf"]:
            problems.append(f"pins configs.{key}.config_sha256_lf mismatch")
        if entry.get("config_canonical_sha256") != \
                want["config_canonical_sha256"]:
            problems.append(
                f"pins configs.{key}.config_canonical_sha256 mismatch")
        if entry.get("source_manifest_sha256") != \
                want["source_manifest_sha256"]:
            problems.append(
                f"pins configs.{key}.source_manifest_sha256 mismatch")
        if entry.get("phase") != want["phase"] \
                or entry.get("phase_key") != want["phase_key"] \
                or entry.get("candidate") != want["candidate"]:
            problems.append(f"pins configs.{key} phase/candidate mismatch")
        if key == phase_key:
            actual_sha = sha256_file(cfg_path)
            if entry.get("config_sha256") != actual_sha:
                problems.append(
                    f"pins configs.{key}.config_sha256="
                    f"{entry.get('config_sha256')!r} != actual {actual_sha}")
            if entry.get("config_sha256_lf") != \
                    EXPECTED_CONFIG_LF_SHA256[phase_key]:
                problems.append(
                    f"pins configs.{key} LF sha mismatch for selected phase")
            if entry.get("name") != cfg.get("name") \
                    or entry.get("round") != cfg.get("round") \
                    or entry.get("seeds") != list(cfg.get("seeds", [])) \
                    or entry.get("arms") != list(cfg.get("arms", {}).keys()):
                problems.append(
                    f"pins configs.{key} name/round/seeds/arms mismatch")
    config_sha = sha256_file(cfg_path)
    cfg_lf = lf_normalized_sha256(cfg_path.read_bytes())
    if cfg_lf != EXPECTED_CONFIG_LF_SHA256[phase_key]:
        problems.append(
            f"config LF sha256 {cfg_lf!r} != "
            f"{EXPECTED_CONFIG_LF_SHA256[phase_key]!r}")
    if config_canonical_sha256(cfg) != \
            EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]:
        problems.append("config canonical sha256 mismatch")
    if source_manifest_sha256(cfg.get("source_manifest")) != \
            EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("config source_manifest hash mismatch")

    if pins.get("arms") != list(ALL_ARMS):
        problems.append(
            f"pins arms {pins.get('arms')!r} != {list(ALL_ARMS)!r}")
    files = pins.get("files")
    if not isinstance(files, list) or not files:
        problems.append("pins.json has no files list")
        return problems
    pinned_paths = {str(item.get("path")) for item in files
                    if isinstance(item, dict)}
    required_entries = [
        f"research/{cfg_path.name}",
        f"research/{UMBRELLA_NAME}",
        "research/ema_runner.py",
        "research/ema_schema.py",
        "research/ema_aggregate.py",
        "research/ema_watch.py",
        "research/arch2_confirmation_schema.py",
        "data/chat_en_bpe8k.json",
        "check_env.py",
        GENERIC_STATUS_SCRIPT,
        GENERIC_START_SCRIPT,
        *PHASE_STATUS_SCRIPTS.values(),
        *PHASE_START_SCRIPTS.values(),
    ]
    for required in required_entries:
        if required not in pinned_paths:
            problems.append(f"pins.json missing required entry {required}")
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
        needed = set(arm_needed_files(arm))
        arm_pins = [item for item in files
                    if isinstance(item, dict)
                    and str(item.get("path", "")).startswith(
                        f"arms/{arm_name}/")]
        if not arm_pins:
            problems.append(f"pins.json has no files for arm {arm_name}")
        seen_rel = set()
        for item in arm_pins:
            rel = str(item.get("path", ""))
            sub_rel = rel.split(f"arms/{arm_name}/", 1)[-1]
            seen_rel.add(sub_rel)
            if item.get("source_commit") != want_commit:
                problems.append(
                    f"pin {rel} source_commit="
                    f"{item.get('source_commit')!r} != {want_commit!r}")
            manifest_pin = (EXPECTED_SOURCE_MANIFEST.get("files", {})
                            .get(sub_rel))
            if not isinstance(manifest_pin, dict):
                problems.append(
                    f"pin {rel} not covered by frozen source_manifest")
                continue
            if item.get("source_blob_sha1") != manifest_pin.get("blob_sha1"):
                problems.append(
                    f"pin {rel} source_blob_sha1="
                    f"{item.get('source_blob_sha1')!r} != "
                    f"{manifest_pin.get('blob_sha1')!r}")
            if item.get("source_sha256_lf") != manifest_pin.get("sha256_lf"):
                problems.append(
                    f"pin {rel} source_sha256_lf="
                    f"{item.get('source_sha256_lf')!r} != "
                    f"{manifest_pin.get('sha256_lf')!r}")
            if sub_rel not in (EXPECTED_SOURCE_MANIFEST.get("arm_files", {})
                               .get(arm_name, [])):
                problems.append(
                    f"pin {rel} not in frozen arm_files[{arm_name}]")
        missing_arm_pins = needed - seen_rel
        if missing_arm_pins:
            problems.append(
                f"pins.json missing arm {arm_name} files "
                f"{sorted(missing_arm_pins)}")
    if problems:
        for p in problems:
            log(f"pins check problem: {p}", logfile)
    else:
        log(f"pins check OK files={len(files)} phase_key={phase_key} "
            f"config_sha={config_sha}", logfile)
    return problems


def check_arm_python_compiles(arm_dir: Path, arm: dict) -> list[str]:
    problems: list[str] = []
    for rel in arm_needed_files(arm):
        if not rel.endswith(".py"):
            continue
        path = arm_dir / rel
        if not path.is_file():
            problems.append(f"missing python source {path}")
            continue
        try:
            source = path.read_text(encoding="utf-8")
            compile(source, str(path), "exec")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"compile failed for {path}: {exc!r}")
    return problems


def check_cli_flags_supported(arm_dir: Path, env: dict, arm_name: str,
                              cli_args: list) -> list[str]:
    flags = []
    for tok in cli_args:
        if isinstance(tok, str) and tok.startswith("--"):
            flag = tok.split("=", 1)[0]
            if flag not in flags:
                flags.append(flag)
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
    problems = [f"arm {arm_name}: CLI flag {flag} not accepted by trainer "
                f"--help" for flag in flags if flag not in help_text]
    eval_script = arm_dir / "research" / "eval_pretrain.py"
    try:
        res2 = subprocess.run(
            [sys.executable, str(eval_script), "--help"],
            cwd=str(arm_dir), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=120,
        )
    except Exception as exc:  # noqa: BLE001
        problems.append(f"arm {arm_name}: eval --help failed: {exc!r}")
        return problems
    if res2.returncode != 0:
        problems.append(
            f"arm {arm_name}: eval --help rc={res2.returncode}: "
            f"{(res2.stderr or res2.stdout).strip()[:300]}")
    else:
        eval_help = (res2.stdout or "") + "\n" + (res2.stderr or "")
        for flag in ("--checkpoint", "--corpus", "--tokenizer", "--seq",
                     "--windows", "--device", "--out", "--use-ema",
                     "--expected-ema-decay"):
            if flag not in eval_help:
                problems.append(
                    f"arm {arm_name}: eval --help missing {flag}")
    return problems


def check_ema_behavior(arm_dir: Path, env: dict, arm_name: str,
                       tokenizer_abs: Path) -> list[str]:
    """Tiny CPU-only EMA end-to-end preflight for one arm.

    Runs the arm's trainer on a tiny synthetic corpus (2 steps, --device cpu),
    validates checkpoint EMA keys/config/shadow structure, runs the arm's eval
    with the frozen EMA flags (or none for control), validates eval EMA
    metadata, and verifies the negative fail-closed eval path (EMA checkpoint
    without --use-ema; control checkpoint with --use-ema).
    """
    problems: list[str] = []
    want_decay = EMA_DECAY_BY_ARM[arm_name]
    trainer = arm_dir / "research" / "train_dense_lm.py"
    evaluator = arm_dir / "research" / "eval_pretrain.py"
    try:
        with tempfile.TemporaryDirectory(prefix="ema_preflight_") as td:
            tmp = Path(td)
            corpus = tmp / "tiny.bin"
            arr = (np.arange(4096, dtype=np.uint16) % 8192)
            arr.tofile(corpus)
            run_out = tmp / "run"
            cmd = [
                sys.executable, str(trainer),
                "--corpus", str(corpus), "--out", str(run_out),
                "--dim", "16", "--layers", "1", "--heads", "1",
                "--ff", "32", "--seq", "8", "--batch", "1",
                "--grad-accum", "1", "--steps", "2", "--lr", "0.0006",
                "--warmup", "1", "--seed", "123", "--log-every", "10",
                "--save-every", "1", "--val-every", "0", "--causal-sdpa",
                "--no-checkpoint", "--modern-block", "--optimizer", "muon",
                "--muon-lr", "0.02", "--muon-momentum", "0.95",
                "--muon-ns-steps", "5", "--muon-wd", "0.1",
                "--muon-scale", "standard", "--device", "cpu",
            ]
            if want_decay is not None:
                cmd += ["--ema-decay", EMA_DECAY_CLI_STR[arm_name]]
            res = subprocess.run(cmd, cwd=str(arm_dir), env=env,
                                 capture_output=True, text=True,
                                 encoding="utf-8", errors="replace",
                                 timeout=180)
            if res.returncode != 0:
                return [
                    f"arm {arm_name}: EMA preflight trainer rc="
                    f"{res.returncode}: "
                    f"{(res.stderr or res.stdout).strip()[-300:]}"
                ]
            ckpt = run_out / "model.pt"
            if not ckpt.is_file():
                return [f"arm {arm_name}: EMA preflight missing {ckpt}"]
            import torch
            ck = torch.load(ckpt, map_location="cpu", weights_only=False)
            ema_keys = [k for k in ("ema_decay", "ema_state", "ema_config")
                        if k in ck]
            if want_decay is None:
                if ema_keys:
                    problems.append(
                        f"arm {arm_name}: control preflight checkpoint has "
                        f"EMA keys {ema_keys}")
            else:
                if set(ema_keys) != {"ema_decay", "ema_state", "ema_config"}:
                    problems.append(
                        f"arm {arm_name}: EMA preflight checkpoint keys "
                        f"{ema_keys} incomplete")
                else:
                    if not _close_float(ck.get("ema_decay"),
                                        float(want_decay)):
                        problems.append(
                            f"arm {arm_name}: EMA preflight decay "
                            f"{ck.get('ema_decay')!r} != {want_decay!r}")
                    if ck.get("ema_config") != EXPECTED_EMA_CONFIG:
                        problems.append(
                            f"arm {arm_name}: EMA preflight ema_config "
                            "mismatch")
                    state = ck.get("state")
                    ema_state = ck.get("ema_state")
                    if not isinstance(state, dict) or not isinstance(
                            ema_state, dict):
                        problems.append(
                            f"arm {arm_name}: EMA preflight state malformed")
                    else:
                        required = set(state.keys()) - set(
                            EXPECTED_TIED_ALIAS_KEYS)
                        if set(ema_state.keys()) != required:
                            problems.append(
                                f"arm {arm_name}: EMA preflight shadow keys "
                                "mismatch")
                        for name, t in ema_state.items():
                            raw = state.get(name)
                            if not isinstance(t, torch.Tensor) \
                                    or not hasattr(raw, "shape") \
                                    or tuple(t.shape) != tuple(raw.shape) \
                                    or t.dtype != torch.float32 \
                                    or not bool(torch.isfinite(t).all()):
                                problems.append(
                                    f"arm {arm_name}: EMA preflight shadow "
                                    f"tensor invalid for {name}")
                                break
            # Positive eval path.
            eval_out = tmp / "eval.json"
            ecmd = [
                sys.executable, str(evaluator),
                "--checkpoint", str(run_out), "--corpus", str(corpus),
                "--tokenizer", str(tokenizer_abs), "--seq", "8",
                "--windows", "4", "--device", "cpu", "--out", str(eval_out),
            ]
            if want_decay is not None:
                ecmd += ["--use-ema", "--expected-ema-decay",
                         EMA_DECAY_CLI_STR[arm_name]]
            eres = subprocess.run(ecmd, cwd=str(arm_dir), env=env,
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=180)
            if eres.returncode != 0 or not eval_out.is_file():
                problems.append(
                    f"arm {arm_name}: EMA preflight eval rc="
                    f"{eres.returncode}: "
                    f"{(eres.stderr or eres.stdout).strip()[-300:]}")
            else:
                try:
                    rows = json.loads(eval_out.read_text(encoding="utf-8"))
                    row = rows[0] if isinstance(rows, list) and rows else rows
                    if not isinstance(row, dict):
                        raise ValueError("eval row not object")
                    if row.get("ema_used_for_eval") is not (
                            want_decay is not None):
                        problems.append(
                            f"arm {arm_name}: EMA preflight eval "
                            "ema_used_for_eval mismatch")
                    if want_decay is None:
                        if row.get("ema_decay") is not None:
                            problems.append(
                                f"arm {arm_name}: control preflight eval "
                                "ema_decay must be null")
                    else:
                        if not _close_float(row.get("ema_decay"),
                                            float(want_decay)):
                            problems.append(
                                f"arm {arm_name}: EMA preflight eval "
                                "ema_decay mismatch")
                        if row.get("ema_config") != EXPECTED_EMA_CONFIG:
                            problems.append(
                                f"arm {arm_name}: EMA preflight eval "
                                "ema_config mismatch")
                        if int(row.get("ema_params_applied", -1)) != int(
                                row.get("params", -2)):
                            problems.append(
                                f"arm {arm_name}: EMA preflight eval "
                                "ema_params_applied != params")
                except Exception as exc:  # noqa: BLE001
                    problems.append(
                        f"arm {arm_name}: EMA preflight eval output invalid: "
                        f"{exc!r}")
            # Negative fail-closed path.
            bad_out = tmp / "bad_eval.json"
            bcmd = [
                sys.executable, str(evaluator),
                "--checkpoint", str(run_out), "--corpus", str(corpus),
                "--tokenizer", str(tokenizer_abs), "--seq", "8",
                "--windows", "4", "--device", "cpu", "--out", str(bad_out),
            ]
            if want_decay is None:
                bcmd += ["--use-ema"]
            bres = subprocess.run(bcmd, cwd=str(arm_dir), env=env,
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=180)
            if bres.returncode == 0 or bad_out.exists():
                problems.append(
                    f"arm {arm_name}: EMA preflight negative eval path did "
                    "not fail closed")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"arm {arm_name}: EMA preflight failed: {exc!r}")
    return problems


def preflight_arms(wt: Path, cfg: dict, logfile: Path | None
                   ) -> tuple[list[str], dict]:
    problems: list[str] = []
    report: dict = {}
    for arm_name, arm in cfg["arms"].items():
        arm_dir = wt / "arms" / arm_name
        needed = [arm_dir / rel for rel in arm_needed_files(arm)]
        missing = [str(p) for p in needed if not p.is_file()]
        if missing:
            problems.append(f"arm {arm_name} missing code: {missing}")
            report[arm_name] = {"files_ok": False, "compile_ok": False,
                                "cli_help_ok": False}
            continue
        compile_problems = check_arm_python_compiles(arm_dir, arm)
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([
            str(arm_dir), str(arm_dir / "src"), env.get("PYTHONPATH", "")])
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        cli_problems: list[str] = []
        ema_problems: list[str] = []
        if cfg.get("runner", {}).get("preflight_check_cli_help", True):
            cli_problems = check_cli_flags_supported(
                arm_dir, env, arm_name, arm.get("cli_args", []))
            tok_abs = wt / cfg["eval"]["tokenizer"]
            ema_problems = check_ema_behavior(
                arm_dir, env, arm_name, tok_abs)
        problems.extend(compile_problems)
        problems.extend(cli_problems)
        problems.extend(ema_problems)
        report[arm_name] = {
            "files_ok": True,
            "compile_ok": not compile_problems,
            "cli_help_ok": not cli_problems,
            "ema_behavior_ok": not ema_problems,
            "cli_args": list(arm.get("cli_args", [])),
        }
        log(f"preflight arm {arm_name} compile_ok={not compile_problems} "
            f"cli_help_ok={not cli_problems} "
            f"ema_behavior_ok={not ema_problems}", logfile)
    return problems, report


def _sample_gpu_memory_mib() -> float | None:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=5,
        )
        if res.returncode != 0:
            return None
        vals = [float(line.strip()) for line in res.stdout.splitlines()
                if line.strip()]
        return max(vals) if vals else None
    except Exception:  # noqa: BLE001
        return None


def _sample_proc_rss_mb(pid: int) -> float | None:
    try:
        text = Path(f"/proc/{pid}/status").read_text(
            encoding="utf-8", errors="replace")
        hwm = None
        rss = None
        for line in text.splitlines():
            if line.startswith("VmHWM:"):
                hwm = float(line.split()[1]) / 1024.0
            elif line.startswith("VmRSS:"):
                rss = float(line.split()[1]) / 1024.0
        if hwm is not None:
            return hwm
        return rss
    except Exception:  # noqa: BLE001
        return None


class _PeakSampler:
    def __init__(self, pid: int, interval: float = 2.0):
        self.pid = int(pid)
        self.interval = float(interval)
        self._stop = threading.Event()
        self.peak_gpu: float | None = None
        self.peak_rss: float | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._sample_once()
        self._thread.start()

    def _sample_once(self) -> None:
        gpu = _sample_gpu_memory_mib()
        if gpu is not None and gpu >= 0:
            self.peak_gpu = gpu if self.peak_gpu is None else max(
                self.peak_gpu, gpu)
        rss = _sample_proc_rss_mb(self.pid)
        if rss is not None and rss >= 0:
            self.peak_rss = rss if self.peak_rss is None else max(
                self.peak_rss, rss)

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            self._sample_once()

    def stop(self) -> dict:
        self._sample_once()
        self._stop.set()
        self._thread.join(timeout=5)
        gpu = (round(self.peak_gpu, 3)
               if self.peak_gpu is not None else None)
        rss = (round(self.peak_rss, 3)
               if self.peak_rss is not None else None)
        vals = [v for v in (gpu, rss) if v is not None and v > 0]
        combined = max(vals) if vals else None
        return {
            "peak_gpu_memory_mib": gpu,
            "peak_rss_mb": rss,
            "peak_memory_mib": combined,
        }


def run_logged(cmd: list[str], env: dict, cwd: Path, console_log: Path,
               on_row=None, append: bool = True,
               sample_interval: float = 2.0
               ) -> tuple[int, list[dict], dict]:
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
        sampler = _PeakSampler(proc.pid, interval=sample_interval)
        sampler.start()
        try:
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
        finally:
            peak = sampler.stop()
    return rc, rows, peak


def _count_unique_state_params(state) -> int:
    if not isinstance(state, dict):
        return -1
    seen: set = set()
    total = 0
    for value in state.values():
        if not hasattr(value, "numel"):
            continue
        try:
            key = (value.untyped_storage().data_ptr(),
                   int(value.storage_offset()), tuple(value.shape))
        except Exception:  # noqa: BLE001
            key = id(value)
        if key in seen:
            continue
        seen.add(key)
        total += int(value.numel())
    return total


def _checkpoint_info(path: Path, logfile: Path | None) -> dict | None:
    try:
        import torch
        ck = torch.load(path, map_location="cpu", weights_only=False)
        if not isinstance(ck, dict):
            log(f"checkpoint not a dict: {path}", logfile)
            return None
        step = int(ck.get("step", -1))
        seen = int(ck.get("seen", -1))
        state = ck.get("state")
        params = _count_unique_state_params(state)
        config = ck.get("config")
        optimizer_name = ck.get("optimizer_name")
        optimizer_config = ck.get("optimizer_config")
        if isinstance(optimizer_config, dict):
            optimizer_config = dict(optimizer_config)
        base_lr = ck.get("base_lr")
        warmup = ck.get("warmup")
        ema_present_keys = [key for key in ("ema_decay", "ema_state",
                                            "ema_config") if key in ck]
        ema_state_present = bool(ema_present_keys)
        ema_decay = None
        ema_config = None
        ema_tensors = 0
        ema_params = 0
        ema_state_ok = True
        ema_problems: list[str] = []
        if ema_state_present:
            if set(ema_present_keys) != {"ema_decay", "ema_state",
                                         "ema_config"}:
                ema_state_ok = False
                ema_problems.append(
                    f"incomplete EMA metadata keys {ema_present_keys}")
            else:
                decay_raw = ck.get("ema_decay")
                if (isinstance(decay_raw, bool)
                        or not isinstance(decay_raw, (int, float))
                        or not math.isfinite(float(decay_raw))
                        or not (0.0 < float(decay_raw) < 1.0)):
                    ema_state_ok = False
                    ema_problems.append(f"invalid ema_decay {decay_raw!r}")
                else:
                    ema_decay = float(decay_raw)
                ema_config = ck.get("ema_config")
                if ema_config != EXPECTED_EMA_CONFIG:
                    ema_state_ok = False
                    ema_problems.append("ema_config mismatch")
                ema_state = ck.get("ema_state")
                if not isinstance(ema_state, dict):
                    ema_state_ok = False
                    ema_problems.append("ema_state is not a dict")
                else:
                    ema_tensors = len(ema_state)
                    ema_params = _count_unique_state_params(ema_state)
                    if not isinstance(state, dict):
                        ema_state_ok = False
                        ema_problems.append("raw state missing for EMA check")
                    else:
                        required = set(state.keys()) - set(
                            EXPECTED_TIED_ALIAS_KEYS)
                        got_keys = set(ema_state.keys())
                        if got_keys != required:
                            ema_state_ok = False
                            ema_problems.append(
                                "ema_state keys mismatch missing="
                                f"{sorted(required - got_keys)[:3]} extra="
                                f"{sorted(got_keys - required)[:3]}")
                        for name in sorted(got_keys & set(state.keys())):
                            t = ema_state[name]
                            raw = state[name]
                            if not isinstance(t, torch.Tensor) \
                                    or not hasattr(raw, "shape"):
                                ema_state_ok = False
                                ema_problems.append(
                                    f"ema_state[{name}] not a tensor")
                                continue
                            if tuple(t.shape) != tuple(raw.shape):
                                ema_state_ok = False
                                ema_problems.append(
                                    f"ema_state[{name}] shape mismatch")
                                continue
                            if t.dtype != torch.float32:
                                ema_state_ok = False
                                ema_problems.append(
                                    f"ema_state[{name}] dtype {t.dtype}")
                                continue
                            if not bool(torch.isfinite(t).all()):
                                ema_state_ok = False
                                ema_problems.append(
                                    f"ema_state[{name}] non-finite")
        if ema_problems:
            log(f"checkpoint EMA problems for {path}: "
                f"{ema_problems[:5]}", logfile)
        del ck, state
        gc.collect()
        return {
            "step": step,
            "seen": seen,
            "params": params,
            "config": config,
            "optimizer_name": optimizer_name,
            "optimizer_config": optimizer_config,
            "base_lr": base_lr,
            "warmup": warmup,
            "ema_decay": ema_decay,
            "ema_state_present": ema_state_present,
            "ema_state_ok": ema_state_ok,
            "ema_config": ema_config,
            "ema_tensors": ema_tensors,
            "ema_params": ema_params,
            "ema_problems": ema_problems,
            "config_matches_expected": None,
        }
    except Exception as exc:  # noqa: BLE001
        log(f"checkpoint metadata read failed for {path}: {exc!r}", logfile)
        return None


def _close_float(got, want: float) -> bool:
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    try:
        value = float(got)
    except Exception:  # noqa: BLE001
        return False
    if not (value == value and abs(value) != float("inf")):
        return False
    return abs(value - float(want)) <= 1e-12 * max(1.0, abs(float(want)))


def checkpoint_optimizer_problems(cfg: dict, arm_name: str,
                                  info: dict | None) -> list[str]:
    """Fail-closed runtime checkpoint optimizer/schedule metadata checks."""
    problems: list[str] = []
    if not isinstance(info, dict):
        return [f"{arm_name}: checkpoint metadata unavailable"]
    if info.get("optimizer_name") != "muon":
        problems.append(
            f"{arm_name}: checkpoint optimizer_name="
            f"{info.get('optimizer_name')!r} expected 'muon'")
    oc = info.get("optimizer_config")
    if not isinstance(oc, dict):
        problems.append(
            f"{arm_name}: checkpoint optimizer_config missing or not object")
    else:
        want_arm = expected_optimizer_config(arm_name)
        for key, want in want_arm.items():
            if key not in oc:
                problems.append(
                    f"{arm_name}: checkpoint optimizer_config.{key} missing")
                continue
            got = oc[key]
            if isinstance(want, bool):
                if got is not want:
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.{key}="
                        f"{got!r} expected {want!r}")
            elif isinstance(want, int):
                if not is_strict_int(got, want):
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.{key}="
                        f"{got!r} expected {want!r}")
            elif isinstance(want, float):
                if not _close_float(got, want):
                    problems.append(
                        f"{arm_name}: checkpoint optimizer_config.{key}="
                        f"{got!r} expected {want!r}")
            elif got != want:
                problems.append(
                    f"{arm_name}: checkpoint optimizer_config.{key}="
                    f"{got!r} expected {want!r}")
        betas = oc.get("betas")
        want_betas = list(cfg.get("optimizer", {}).get(
            "adamw_betas", [0.9, 0.95]))
        if not isinstance(betas, (list, tuple)) or len(betas) != len(
                want_betas) or not all(
                _close_float(a, b) for a, b in zip(betas, want_betas)):
            problems.append(
                f"{arm_name}: checkpoint optimizer_config.betas={betas!r} "
                f"expected {want_betas!r}")
        if not _close_float(oc.get("weight_decay"),
                            cfg.get("optimizer", {}).get(
                                "adamw_weight_decay", 0.1)):
            problems.append(
                f"{arm_name}: checkpoint optimizer_config.weight_decay="
                f"{oc.get('weight_decay')!r} expected 0.1")
        if not _close_float(oc.get("eps"), 1e-8):
            problems.append(
                f"{arm_name}: checkpoint optimizer_config.eps="
                f"{oc.get('eps')!r} expected 1e-08")
    if not _close_float(info.get("base_lr"), float(cfg["recipe"]["lr"])):
        problems.append(
            f"{arm_name}: checkpoint base_lr={info.get('base_lr')!r} "
            f"expected {cfg['recipe']['lr']}")
    if not is_strict_int(info.get("warmup"), int(cfg["recipe"]["warmup"])):
        problems.append(
            f"{arm_name}: checkpoint warmup={info.get('warmup')!r} "
            f"expected {cfg['recipe']['warmup']}")
    return problems


def verified_optimizer_config(arm_name: str, info: dict) -> dict:
    oc = info.get("optimizer_config") or {}
    return {key: oc[key] for key in expected_optimizer_config(arm_name)}


def checkpoint_ema_problems(cfg: dict, arm_name: str,
                            info: dict | None) -> list[str]:
    """Fail-closed runtime checkpoint EMA metadata/state checks."""
    problems: list[str] = []
    if not isinstance(info, dict):
        return [f"{arm_name}: checkpoint metadata unavailable"]
    want_decay = EMA_DECAY_BY_ARM[arm_name]
    if want_decay is None:
        if info.get("ema_decay") is not None:
            problems.append(
                f"{arm_name}: control checkpoint ema_decay="
                f"{info.get('ema_decay')!r} expected None")
        if info.get("ema_state_present") is not False:
            problems.append(
                f"{arm_name}: control checkpoint ema_state_present="
                f"{info.get('ema_state_present')!r} expected False")
        if info.get("ema_state_ok") is not True:
            problems.append(
                f"{arm_name}: control checkpoint ema_state_ok must be True")
        if info.get("ema_config") is not None:
            problems.append(
                f"{arm_name}: control checkpoint ema_config must be None")
        if info.get("ema_tensors") != 0:
            problems.append(
                f"{arm_name}: control checkpoint ema_tensors="
                f"{info.get('ema_tensors')!r} expected 0")
        if info.get("ema_params") != 0:
            problems.append(
                f"{arm_name}: control checkpoint ema_params="
                f"{info.get('ema_params')!r} expected 0")
    else:
        if not _close_float(info.get("ema_decay"), float(want_decay)):
            problems.append(
                f"{arm_name}: checkpoint ema_decay={info.get('ema_decay')!r} "
                f"expected {want_decay!r}")
        if info.get("ema_state_present") is not True:
            problems.append(
                f"{arm_name}: EMA checkpoint ema_state_present must be True")
        if info.get("ema_state_ok") is not True:
            problems.append(
                f"{arm_name}: EMA checkpoint ema_state_ok must be True "
                f"(problems={info.get('ema_problems')!r})")
        if info.get("ema_config") != EXPECTED_EMA_CONFIG:
            problems.append(f"{arm_name}: checkpoint ema_config mismatch")
        if info.get("ema_tensors") != EXPECTED_EMA_TENSORS:
            problems.append(
                f"{arm_name}: checkpoint ema_tensors="
                f"{info.get('ema_tensors')!r} expected "
                f"{EXPECTED_EMA_TENSORS}")
        if info.get("ema_params") != int(cfg["arms"][arm_name]["expected_params"]):
            problems.append(
                f"{arm_name}: checkpoint ema_params="
                f"{info.get('ema_params')!r} expected "
                f"{cfg['arms'][arm_name]['expected_params']}")
    return problems


def checkpoint_matches_expected(cfg: dict, arm_name: str, info: dict | None,
                                ) -> bool:
    if not isinstance(info, dict):
        return False
    arm = cfg["arms"][arm_name]
    steps = int(cfg["recipe"]["steps"])
    tokens = expected_tokens(cfg)
    expected_params = int(arm["expected_params"])
    if info.get("step") != steps or info.get("seen") != tokens \
            or info.get("params") != expected_params:
        return False
    config = info.get("config")
    if not isinstance(config, dict):
        return False
    if config_subset_mismatches(
            config, arm["expected_config_subset"], "expected"):
        return False
    if config.get("ff") != arm["model"]["ff"]:
        return False
    if checkpoint_optimizer_problems(cfg, arm_name, info):
        return False
    if checkpoint_ema_problems(cfg, arm_name, info):
        return False
    return True


def validate_final_artifacts(cfg: dict, runs: list[tuple[str, int]],
                             artifacts: Path
                             ) -> tuple[list[str], dict[str, list[str]]]:
    problems: list[str] = []
    per_run: dict[str, list[str]] = {}
    for arm_name, seed in runs:
        run_id = run_id_for(arm_name, seed)
        rec = validate_run_artifacts(cfg, arm_name, seed,
                                     artifacts / run_id)
        if not rec.get("valid"):
            run_problems = list(rec.get("problems") or
                                [f"{run_id}: invalid artifacts"])
            per_run[run_id] = run_problems
            problems.extend(run_problems)
    return problems, per_run


def _atomic_write_json(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=True, indent=2,
                              sort_keys=True) + "\n", encoding="utf-8")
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


def build_eval_cmd(cfg: dict, arm_name: str, arm_dir: Path,
                   ckpt_dir: Path, corpus_abs: Path, tokenizer_abs: Path,
                   out_path: Path) -> list[str]:
    ev = cfg["eval"]
    cmd = [
        sys.executable, str(arm_dir / "research" / "eval_pretrain.py"),
        "--checkpoint", str(ckpt_dir),
        "--corpus", str(corpus_abs),
        "--tokenizer", str(tokenizer_abs),
        "--seq", str(ev["seq"]),
        "--windows", str(ev["windows"]),
        "--device", str(ev.get("device", "cuda")),
        "--out", str(out_path),
    ]
    if EMA_DECAY_BY_ARM[arm_name] is not None:
        cmd += ["--use-ema", "--expected-ema-decay",
                EMA_DECAY_CLI_STR[arm_name]]
    return cmd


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


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=("screen", "confirmation"),
                    default=None)
    ap.add_argument("--candidate", choices=CANDIDATES, default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--workspace", default="")
    ap.add_argument("--preflight-only", action="store_true",
                    help="run pins/config/arm compile/CLI --help/tokenizer "
                         "preflight on CPU and exit without training")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    here = Path(__file__).resolve().parent
    if args.config is None and args.phase is None:
        print("config resolution failed: specify --phase screen or "
              "--phase confirmation --candidate " + "|".join(CANDIDATES),
              flush=True)
        return 2
    try:
        cfg_path, _ = resolve_config_path(
            args.phase, args.candidate, args.config, here)
    except Exception as exc:  # noqa: BLE001
        print(f"config resolution failed: {exc}", flush=True)
        return 2
    if not cfg_path.is_absolute() and not cfg_path.is_file() \
            and args.workspace:
        cfg_path = (Path(args.workspace) / cfg_path).resolve()
    cfg, cfg_err = load_config_file(cfg_path)
    raw_bytes = None
    if cfg_path.is_file():
        try:
            raw_bytes = cfg_path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            cfg_err = cfg_err or f"cannot read config bytes: {exc!r}"
    if cfg_err or cfg is None:
        print(f"[{now_utc()}] config failed: {cfg_err}", flush=True)
        return 1
    phase_key = cfg.get("phase_key")
    if args.phase is not None and args.phase != EXPECTED_PHASE.get(phase_key):
        print(f"phase mismatch: --phase {args.phase!r} vs config "
              f"{EXPECTED_PHASE.get(phase_key)!r}", flush=True)
        return 2
    if args.candidate is not None and args.candidate != \
            EXPECTED_CANDIDATE.get(phase_key):
        print(f"candidate mismatch: --candidate {args.candidate!r} vs config "
              f"{EXPECTED_CANDIDATE.get(phase_key)!r}", flush=True)
        return 2
    wt = (Path(args.workspace) if args.workspace
          else Path(cfg.get("runner", {}).get("workspace", ""))).resolve()
    artifacts_root = wt / "artifacts" / str(phase_key)
    status_path = wt / f"status_{phase_key}.json"
    runner_log = artifacts_root / "runner.log"

    if args.preflight_only:
        problems: list[str] = []
        cfg_problems = validate_config(cfg)
        cfg_problems.extend(
            p for p in frozen_config_problems(cfg, raw_bytes)
            if p not in cfg_problems)
        problems.extend(cfg_problems)
        pin_problems = (verify_bundle_pins(wt, cfg, cfg_path, None)
                        if not cfg_problems else [])
        problems.extend(pin_problems)
        arm_problems, arm_report = ([], {})
        if not cfg_problems:
            arm_problems, arm_report = preflight_arms(wt, cfg, None)
            problems.extend(arm_problems)
        ev_cfg = cfg.get("eval") if isinstance(cfg.get("eval"), dict) else {}
        tokenizer_rel = ev_cfg.get("tokenizer")
        tokenizer = wt / str(tokenizer_rel) if tokenizer_rel else None
        tok_ok = bool(tokenizer and tokenizer.is_file())
        if tok_ok:
            try:
                json.loads(tokenizer.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                tok_ok = False
                problems.append(f"tokenizer invalid JSON: {exc!r}")
        else:
            problems.append(f"tokenizer missing: {tokenizer}")
        report = {
            "harness": EXPECTED_HARNESS,
            "phase": cfg.get("phase"),
            "phase_key": phase_key,
            "candidate": cfg.get("candidate"),
            "name": cfg.get("name"),
            "config": str(cfg_path),
            "config_valid": not cfg_problems,
            "pins_ok": not pin_problems,
            "arms": arm_report,
            "tokenizer_ok": tok_ok,
            "problems": problems,
            "ok": not problems,
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if not problems else 1

    artifacts_root.mkdir(parents=True, exist_ok=True)
    _STATUS_FIXED.clear()

    def fail(stage: str, msg: str) -> int:
        log(f"{stage} failed: {msg}", runner_log)
        write_status(
            status_path, state="failed", stage=stage, error=msg,
            errors=[msg], harness=EXPECTED_HARNESS,
            name=cfg.get("name") if isinstance(cfg, dict) else None,
            round=cfg.get("round") if isinstance(cfg, dict) else None,
            phase=cfg.get("phase") if isinstance(cfg, dict) else None,
            phase_key=phase_key if isinstance(cfg, dict) else None,
            candidate=cfg.get("candidate") if isinstance(cfg, dict) else None,
            run_id=None, arm=None, seed=None, run_index=0,
            total_runs=0, step=0, tokens=0, val_loss=None, val=None,
            tok_s=None, elapsed_s=0, elapsed=0, completed_runs=[],
            failed={})
        return 1

    cfg_problems = validate_config(cfg)
    cfg_problems.extend(
        p for p in frozen_config_problems(cfg, raw_bytes)
        if p not in cfg_problems)
    if cfg_problems:
        log(f"config validation problems: {cfg_problems}", runner_log)
        return fail("config", "; ".join(cfg_problems))

    recipe = cfg["recipe"]
    steps = int(recipe["steps"])
    tokens = expected_tokens(cfg)
    if tokens != int(recipe["tokens"]):
        return fail("config",
                    f"recipe tokens {recipe['tokens']} != computed {tokens}")
    runs = expected_run_order_from_cfg(cfg)
    total_runs = len(runs)
    if total_runs != int(cfg["decision"]["all_runs_required"]):
        return fail("config", "run_order length != decision.all_runs_required")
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
            "optimizer_config": arm.get("optimizer_config"),
            "expected_config_subset": arm.get("expected_config_subset"),
            "extra_files": arm.get("extra_files", []),
        }
        for name, arm in cfg["arms"].items()
    }
    config_sha_raw = sha256_file(cfg_path)
    config_sha_lf = lf_normalized_sha256(raw_bytes)
    config_sha_canon = config_canonical_sha256(cfg)
    manifest_sha = source_manifest_sha256(cfg["source_manifest"])
    _STATUS_FIXED.update({
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name"),
        "round": cfg.get("round"),
        "phase": cfg.get("phase"),
        "phase_key": phase_key,
        "candidate": cfg.get("candidate"),
        "seeds": list(cfg.get("seeds", [])),
        "config_sha256": config_sha_raw,
        "config_sha256_lf": config_sha_lf,
        "config_canonical_sha256": config_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "runs_meta": runs_meta,
        "capacity_match": cfg.get("capacity_match"),
        "frozen_recipe": recipe,
        "frozen_eval": cfg["eval"],
        "control_arm": CONTROL_ARM,
        "candidate_arm": (cfg.get("decision") or {}).get("candidate_arm"),
    })
    log(f"runner start wt={wt} config={cfg_path} phase_key={phase_key} "
        f"name={cfg.get('name')} seeds={cfg.get('seeds')} "
        f"harness={EXPECTED_HARNESS} runs={runs}", runner_log)
    write_status(status_path, state="starting", name=cfg.get("name"),
                 run_id=None, arm=None, seed=None, run_index=0,
                 total_runs=total_runs, step=0, tokens=0, val_loss=None,
                 val=None, tok_s=None, elapsed_s=0, elapsed=0,
                 completed_runs=completed_runs, failed=failed, error=None)

    pin_problems = verify_bundle_pins(wt, cfg, cfg_path, runner_log)
    if pin_problems:
        return fail("pins", "; ".join(pin_problems))

    preflight_problems, _arm_report = preflight_arms(wt, cfg, runner_log)
    if preflight_problems:
        return fail("preflight", "; ".join(preflight_problems))

    corpus_abs = wt / cfg["corpus"].get(
        "local_shard_path", "data/corpus_v6_shard_1gb.bin")
    tokenizer_abs = wt / cfg["eval"]["tokenizer"]
    try:
        if tokenizer_abs.is_file():
            json.loads(tokenizer_abs.read_text(encoding="utf-8"))
        else:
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
        _atomic_write_json(artifacts_root / "corpus_meta.json", corpus_meta)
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
        run_art = artifacts_root / run_id
        run_art.mkdir(parents=True, exist_ok=True)
        ckpt_dir = run_art / "ckpt"
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        model_pt = ckpt_dir / "model.pt"

        rec = validate_run_artifacts(cfg, arm_name, seed, run_art)
        skip_info = (_checkpoint_info(model_pt, runner_log)
                     if model_pt.is_file() else None)
        if rec["valid"] and checkpoint_matches_expected(
                cfg, arm_name, skip_info):
            log(f"run {run_id} SKIP complete valid artifacts and matching "
                f"checkpoint ({run_index}/{total_runs})", runner_log)
            completed_runs.append(run_id)
            wall = rec.get("train_wall_seconds")
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         step=steps, tokens=tokens,
                         val_loss=rec.get("eval_loss"),
                         val=rec.get("eval_loss"),
                         tok_s=rec.get("tok_s"), elapsed_s=wall, elapsed=wall,
                         peak_memory_mib=rec.get("peak_memory_mib"),
                         peak_gpu_memory_mib=rec.get("peak_gpu_memory_mib"),
                         peak_rss_mb=rec.get("peak_rss_mb"),
                         completed_runs=completed_runs, failed=failed,
                         skipped_complete=True, error=None,
                         cli_args=arm.get("cli_args"),
                         params=rec.get("params"),
                         params_expected=arm.get("expected_params"),
                         architecture_config=(rec.get("eval_entry") or {}).get(
                             "config"),
                         config_matches_expected=True)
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
        model_meta = (_checkpoint_info(model_pt, runner_log)
                      if model_pt.is_file() else None)
        reused_train = False
        train_wall = 0.0
        final_row = None
        peak_memory_mib = None
        peak_gpu_memory_mib = None
        peak_rss_mb = None
        ckpt_info = None
        if checkpoint_matches_expected(cfg, arm_name, model_meta):
            reused_train = True
            ckpt_info = model_meta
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
            peak_memory_mib = resume_meta.get("peak_memory_mib")
            peak_gpu_memory_mib = resume_meta.get("peak_gpu_memory_mib")
            peak_rss_mb = resume_meta.get("peak_rss_mb")
            log(f"run {run_id} REUSE trained checkpoint "
                f"step={model_meta['step']} tokens={model_meta['seen']} "
                f"wall={train_wall}s", runner_log)

        if not reused_train:
            log(f"run {run_id} start cmd={' '.join(train_cmd)}", runner_log)
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         step=0, tokens=0, val_loss=None, val=None,
                         tok_s=None, elapsed_s=0, elapsed=0,
                         peak_memory_mib=None,
                         peak_gpu_memory_mib=None, peak_rss_mb=None,
                         completed_runs=completed_runs, failed=failed,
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
                    meta = _checkpoint_info(model_pt, runner_log)
                    if meta and 0 <= meta["step"] < steps:
                        need_resume = True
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
                             peak_memory_mib=peak_memory_mib,
                             peak_gpu_memory_mib=peak_gpu_memory_mib,
                             peak_rss_mb=peak_rss_mb,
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

                last_rc, last_rows, peak = run_logged(
                    cmd, env, arm_dir, console, on_row=on_row, append=True)
                for key in ("peak_memory_mib", "peak_gpu_memory_mib",
                            "peak_rss_mb"):
                    val = peak.get(key)
                    if val is not None:
                        prev = {
                            "peak_memory_mib": peak_memory_mib,
                            "peak_gpu_memory_mib": peak_gpu_memory_mib,
                            "peak_rss_mb": peak_rss_mb,
                        }[key]
                        nxt = float(val) if prev is None else max(
                            float(prev), float(val))
                        if key == "peak_memory_mib":
                            peak_memory_mib = nxt
                        elif key == "peak_gpu_memory_mib":
                            peak_gpu_memory_mib = nxt
                        else:
                            peak_rss_mb = nxt
                attempt_wall = time.time() - train_t0
                spent += attempt_wall
                spent_path.write_text(json.dumps(
                    {"seconds": round(spent, 1), "updated_utc": now_utc()},
                    indent=2) + "\n", encoding="utf-8")
                if last_rc == 0 and model_pt.is_file():
                    meta = _checkpoint_info(model_pt, runner_log)
                    if checkpoint_matches_expected(cfg, arm_name, meta):
                        train_ok = True
                        ckpt_info = meta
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
                        elapsed_logged = final_row.get("elapsed_s")
                        if isinstance(elapsed_logged, (int, float)):
                            train_wall = round(max(
                                spent, float(elapsed_logged)), 1)
                            final_row["elapsed_s"] = train_wall
                        log(f"run {run_id} train OK wall={train_wall}s "
                            f"tokens={tokens} peak_mem_mib={peak_memory_mib} "
                            f"peak_gpu_mib={peak_gpu_memory_mib} "
                            f"peak_rss_mb={peak_rss_mb}", runner_log)
                        break
                    log(f"run {run_id} attempt {attempt} final checkpoint "
                        f"mismatch meta={meta} want step={steps} "
                        f"tokens={tokens} params="
                        f"{arm.get('expected_params')}", runner_log)
                else:
                    log(f"run {run_id} attempt {attempt} FAILED "
                        f"rc={last_rc} wall={attempt_wall:.1f}s", runner_log)
                if attempt < max_train_attempts:
                    time.sleep(min(10 * attempt, 30))
            if not train_ok:
                err = (f"train failed after {max_train_attempts} attempt(s), "
                       f"rc={last_rc}")
                log(f"run {run_id} {err}", runner_log)
                failed[run_id] = {
                    "stage": "train", "error": err,
                    "returncode": last_rc,
                    "attempts": max_train_attempts,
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
                "peak_memory_mib": peak_memory_mib,
                "peak_gpu_memory_mib": peak_gpu_memory_mib,
                "peak_rss_mb": peak_rss_mb,
                "finished_utc": now_utc(),
            })
        log(f"run {run_id} train done wall={train_wall}s "
            f"tokens={(final_row or {}).get('tokens')}", runner_log)

        write_status(status_path, state="evaluating", name=cfg.get("name"),
                     run_id=run_id, arm=arm_name, seed=seed,
                     run_index=run_index, total_runs=total_runs, step=steps,
                     tokens=tokens,
                     val_loss=(final_row or {}).get("val_loss"),
                     val=(final_row or {}).get("val_loss"),
                     tok_s=(final_row or {}).get("tok_s"),
                     elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     peak_memory_mib=peak_memory_mib,
                     peak_gpu_memory_mib=peak_gpu_memory_mib,
                     peak_rss_mb=peak_rss_mb,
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
        eval_cmd = None
        last_eval_rc = None
        eval_peak_memory_mib = None
        for attempt in range(1, eval_attempts + 1):
            if eval_tmp.exists():
                eval_tmp.unlink()
            eval_cmd = build_eval_cmd(
                cfg, arm_name, arm_dir, ckpt_dir, corpus_abs, tokenizer_abs,
                eval_tmp)
            log(f"run {run_id} eval attempt {attempt}/{eval_attempts} "
                f"cmd={' '.join(eval_cmd)}", runner_log)
            eval_console = run_art / "eval_console.log"
            last_eval_rc, _eval_rows, eval_peak = run_logged(
                eval_cmd, env, arm_dir, eval_console, append=True)
            if last_eval_rc != 0 or not eval_tmp.is_file():
                log(f"run {run_id} eval attempt {attempt} FAILED "
                    f"rc={last_eval_rc}", runner_log)
                if attempt < eval_attempts:
                    time.sleep(min(10 * attempt, 30))
                continue
            try:
                eval_report, jerr = load_json_strict(
                    eval_tmp, f"{run_id}/eval.json.tmp")
                if jerr:
                    raise ValueError(jerr)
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
                if eval_peak.get("peak_memory_mib") is not None:
                    eval_peak_memory_mib = float(
                        eval_peak["peak_memory_mib"])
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

        if not checkpoint_matches_expected(cfg, arm_name, ckpt_info):
            err = "final checkpoint metadata/config mismatch before eval write"
            log(f"run {run_id} {err}", runner_log)
            failed[run_id] = {"stage": "checkpoint", "error": err}
            write_status(status_path, state="training", name=cfg.get("name"),
                         run_id=run_id, arm=arm_name, seed=seed,
                         run_index=run_index, total_runs=total_runs,
                         failed=failed, completed_runs=completed_runs,
                         error=err)
            continue
        assert eval_entry is not None and eval_cmd is not None
        tok_s = (float(tokens) / train_wall if train_wall > 0 else None)
        run_payload = {
            "schema_version": 1,
            "harness": EXPECTED_HARNESS,
            "round": cfg.get("round"),
            "phase": cfg.get("phase"),
            "phase_key": phase_key,
            "candidate": cfg.get("candidate"),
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
            "architecture_config": eval_entry.get("config"),
            "config_matches_expected": True,
            "optimizer_name": ckpt_info.get("optimizer_name"),
            "optimizer_config": verified_optimizer_config(
                arm_name, ckpt_info),
            "ema_decay": EMA_DECAY_BY_ARM[arm_name],
            "ema_enabled": EMA_DECAY_BY_ARM[arm_name] is not None,
            "eval_ema_used": eval_entry.get("ema_used_for_eval"),
            "cmd": train_cmd,
            "eval_cmd": eval_cmd,
            "tokens": tokens,
            "steps": steps,
            "train_wall_seconds": train_wall,
            "tok_s": tok_s,
            "peak_memory_mib": peak_memory_mib,
            "peak_gpu_memory_mib": peak_gpu_memory_mib,
            "peak_rss_mb": peak_rss_mb,
            "eval_peak_memory_mib": eval_peak_memory_mib,
            "final_row": final_row,
            "final_train_val_loss": (final_row or {}).get("val_loss"),
            "params": int(eval_entry["params"]),
            "params_expected": arm.get("expected_params"),
            "param_delta_vs_baseline_pct": arm.get(
                "param_delta_vs_baseline_pct"),
            "baseline_params": cfg["capacity_match"]["baseline_params"],
            "checkpoint": {
                "step": ckpt_info["step"],
                "seen": ckpt_info["seen"],
                "params": ckpt_info["params"],
                "config_matches_expected": True,
                "optimizer_name": ckpt_info.get("optimizer_name"),
                "optimizer_config": verified_optimizer_config(
                    arm_name, ckpt_info),
                "ema_decay": ckpt_info.get("ema_decay"),
                "ema_state_present": ckpt_info.get("ema_state_present"),
                "ema_state_ok": ckpt_info.get("ema_state_ok"),
                "ema_config": ckpt_info.get("ema_config"),
                "ema_tensors": ckpt_info.get("ema_tensors"),
                "ema_params": ckpt_info.get("ema_params"),
            },
            "eval_loss": eval_loss,
            "ppl": eval_entry.get("ppl"),
            "bpb": eval_entry.get("bpb"),
            "corpus": {
                "path": str(corpus_abs),
                "bytes": corpus_meta["bytes"],
                "sha256": corpus_meta["sha256"],
                "tokens": corpus_meta["tokens"],
            },
            "config_sha256": config_sha_raw,
            "config_sha256_lf": config_sha_lf,
            "config_canonical_sha256": config_sha_canon,
            "source_manifest_sha256": manifest_sha,
            "finished_utc": now_utc(),
        }
        _atomic_write_json(run_art / "run.json", run_payload)
        log(f"run {run_id} eval done loss={eval_loss} params="
            f"{eval_entry.get('params')} bpb={eval_entry.get('bpb')} "
            f"tok_s={tok_s} peak_mem_mib={peak_memory_mib}", runner_log)
        completed_runs.append(run_id)
        write_status(status_path, state="training", name=cfg.get("name"),
                     run_id=run_id, arm=arm_name, seed=seed,
                     run_index=run_index, total_runs=total_runs, step=steps,
                     tokens=tokens, val_loss=eval_loss, val=eval_loss,
                     tok_s=tok_s, elapsed_s=train_wall, elapsed=train_wall,
                     train_wall_seconds=train_wall,
                     peak_memory_mib=peak_memory_mib,
                     peak_gpu_memory_mib=peak_gpu_memory_mib,
                     peak_rss_mb=peak_rss_mb,
                     completed_runs=completed_runs, failed=failed,
                     error=None, cli_args=arm.get("cli_args"),
                     params=int(eval_entry["params"]),
                     params_expected=arm.get("expected_params"),
                     architecture_config=eval_entry.get("config"),
                     config_matches_expected=True)

    expected_run_ids = [run_id_for(arm_name, seed) for arm_name, seed in runs]
    final_validation_problems, invalid_final = validate_final_artifacts(
        cfg, runs, artifacts_root)
    if completed_runs != expected_run_ids and not final_validation_problems:
        final_validation_problems.append(
            f"completed_runs does not equal the expected {total_runs} run ids "
            "in order")
    for rid, run_problems in invalid_final.items():
        if rid not in failed:
            failed[rid] = {
                "stage": "final_validation",
                "error": "; ".join(run_problems)[:1000],
                "problems": run_problems,
            }
    all_ok = (not failed and len(completed_runs) == total_runs
              and not final_validation_problems)
    pod_summary = {
        "harness": EXPECTED_HARNESS,
        "phase": cfg.get("phase"),
        "phase_key": phase_key,
        "candidate": cfg.get("candidate"),
        "name": cfg.get("name"),
        "round": cfg.get("round"),
        "seeds": list(cfg.get("seeds", [])),
        "finished_utc": now_utc(),
        "config_sha256": config_sha_raw,
        "config_sha256_lf": config_sha_lf,
        "config_canonical_sha256": config_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "corpus_meta": corpus_meta,
        "completed_runs": completed_runs,
        "failed": failed,
        "final_validation_problems": final_validation_problems,
        "runs_meta": runs_meta,
        "runs": {
            run_id_for(arm_name, seed): {
                "run": str(artifacts_root / run_id_for(arm_name, seed)
                           / "run.json"),
                "eval": str(artifacts_root / run_id_for(arm_name, seed)
                            / "eval.json"),
                "checkpoint": str(artifacts_root / run_id_for(arm_name, seed)
                                  / "ckpt" / "model.pt"),
            }
            for arm_name, seed in runs
        },
    }
    _atomic_write_json(artifacts_root / "pod_summary.json", pod_summary)
    write_status(
        status_path,
        state="done" if all_ok else "failed",
        name=cfg.get("name"),
        run_id=None, arm=None, seed=None, run_index=total_runs,
        total_runs=total_runs, step=steps, tokens=tokens,
        completed_runs=completed_runs, failed=failed,
        error=None if all_ok else "one or more runs failed",
        final_validation_problems=final_validation_problems,
        summary=str(artifacts_root / "pod_summary.json"),
    )
    log("ALL RUNS COMPLETE" if all_ok
        else f"FINISHED WITH FAILURES {list(failed)}", runner_log)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
