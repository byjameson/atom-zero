"""Pod-side sequential runner for the pre-registered depth/width
capacity-reallocation screen on the Modern block + Muon backbone.

Expects a workspace such as ``/workspace/depthwidth`` built by
``research/build_depth_width_screen_bundle.py`` containing:
  data/chat_en_bpe8k.json
  arms/<arm>/src/atomzero/...       (pinned source closure)
  arms/<arm>/research/train_dense_lm.py, eval_pretrain.py, adapter_runtime.py
  arms/<arm>/<extra_files from config: gated_deltanet.py, muon.py, ttt_memory.py>
  research/depth_width_screen_config.json
  research/depth_width_screen_runner.py
  research/depth_width_screen_schema.py
  research/depth_width_screen_aggregate.py
  research/depth_width_screen_watch.py
  pins.json, check_env.py, status_depthwidth.py, start_depthwidth.sh, start.sh

Runs all 12 pre-registered paired runs (three arms per seed: control
``modern_muon_8l768_control`` then depth arms ``modern_muon_12l640`` and
``modern_muon_6l896``; seeds 20270115-20270118) sequentially on one pod against
one verified 1 GB shard. All three arms use identical Modern block + Muon
flags, recipe, shard and eval; only layers/dim/heads/ff geometry differs.
Writes ``artifacts/<arm>_s<seed>/{run.json,eval.json,ckpt,...}`` and a durable
``status.json`` polled by the local watcher. Supports skip-valid resume only
when run.json + eval.json validate AND the final checkpoint step/seen/params/
config/optimizer metadata match, --resume on intermediate checkpoints on
identical frozen flags, fail-closed pin/config/CLI/param checks, and records
training wall time, tok/s and peak memory (external nvidia-smi GPU sampling +
/proc child RSS sampling) in every run.json. Every run/eval artifact is
re-validated fail-closed before ``artifacts/validated_complete.json`` and
``state=done`` are written; any final validation problem records
``state=failed`` with the problems and exits 2. ``--preflight-only`` is
side-effect-free (no artifacts dir/log/status/bytecode writes).
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

if __name__ == "__main__":  # keep preflight-only side-effect-free (no .pyc)
    sys.dont_write_bytecode = True

try:  # imported as ``research.depth_width_screen_runner`` or script
    from research.depth_width_screen_schema import (
        CONTROL_ARM,
        DEPTH_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_MUON_OPTIMIZER_CONFIG,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        config_canonical_sha256,
        config_subset_mismatches,
        expected_tokens,
        frozen_config_problems,
        is_strict_int,
        lf_normalized_sha256,
        load_config_file,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_eval_report,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution on the pod
    from depth_width_screen_schema import (  # type: ignore
        CONTROL_ARM,
        DEPTH_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_MUON_OPTIMIZER_CONFIG,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        config_canonical_sha256,
        config_subset_mismatches,
        expected_tokens,
        frozen_config_problems,
        is_strict_int,
        lf_normalized_sha256,
        load_config_file,
        run_id_for,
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
_STATUS_FIXED: dict = {}


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg: str, logfile: Path | None) -> None:
    line = f"[{now_utc()}] {msg}"
    print(line, flush=True)
    if logfile is None:
        return
    logfile.parent.mkdir(parents=True, exist_ok=True)
    with logfile.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def write_status(path: Path, **kw) -> None:
    merged = dict(_STATUS_FIXED)
    merged.update(kw)
    merged["updated_utc"] = now_utc()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(merged, ensure_ascii=True, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_lf_file(path: Path) -> str:
    raw = Path(path).read_bytes()
    return lf_normalized_sha256(raw)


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
                            "User-Agent":
                                "atomzero-depth-width-screen/1",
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
                       logfile: Path | None) -> list[str]:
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
    if pins.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"pins harness {pins.get('harness')!r} != {EXPECTED_HARNESS!r}")
    if pins.get("round") != cfg.get("round"):
        problems.append(
            f"pins round {pins.get('round')!r} != config round "
            f"{cfg.get('round')!r}")
    if pins.get("name") != cfg.get("name"):
        problems.append(
            f"pins name {pins.get('name')!r} != config {cfg.get('name')!r}")
    if pins.get("seeds") != list(cfg.get("seeds", [])):
        problems.append(
            f"pins seeds {pins.get('seeds')!r} != config seeds "
            f"{list(cfg.get('seeds', []))!r}")
    if pins.get("arms") != list(cfg.get("arms", {}).keys()):
        problems.append(
            f"pins arms {pins.get('arms')!r} != config arms "
            f"{list(cfg.get('arms', {}).keys())!r}")
    config_sha = sha256_file(cfg_path)
    if pins.get("config_sha256") != config_sha:
        problems.append(
            f"pins config_sha256 {pins.get('config_sha256')!r} != "
            f"actual config sha256 {config_sha}")
    if pins.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
        problems.append(
            f"pins config_sha256_lf {pins.get('config_sha256_lf')!r} != "
            f"{EXPECTED_CONFIG_LF_SHA256!r}")
    if pins.get("config_canonical_sha256") != (
            EXPECTED_CONFIG_CANONICAL_SHA256):
        problems.append(
            "pins config_canonical_sha256 "
            f"{pins.get('config_canonical_sha256')!r} != "
            f"{EXPECTED_CONFIG_CANONICAL_SHA256!r}")
    manifest_sha = source_manifest_sha256(cfg.get("source_manifest"))
    if pins.get("source_manifest_sha256") != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append(
            "pins source_manifest_sha256 "
            f"{pins.get('source_manifest_sha256')!r} != "
            f"{EXPECTED_SOURCE_MANIFEST_SHA256!r}")
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        problems.append("config source_manifest hash mismatch")
    files = pins.get("files")
    if not isinstance(files, list) or not files:
        problems.append("pins.json has no files list")
        return problems
    pinned_paths = {str(item.get("path")) for item in files
                    if isinstance(item, dict)}
    for required in (
            "research/depth_width_screen_config.json",
            "research/depth_width_screen_runner.py",
            "research/depth_width_screen_schema.py",
            "research/depth_width_screen_aggregate.py",
            "research/depth_width_screen_watch.py",
            "data/chat_en_bpe8k.json",
            "check_env.py",
            "status_depthwidth.py",
            "start_depthwidth.sh",
            "start.sh"):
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
        if rel.startswith(("/", "\\")) or ".." in Path(rel).parts \
                or ":" in rel:
            problems.append(f"pins.json unsafe relative path: {rel!r}")
            continue
        path = wt / rel
        try:
            path.resolve().relative_to(wt.resolve())
        except Exception:  # noqa: BLE001
            problems.append(f"pins.json path escapes workspace: {rel!r}")
            continue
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
            rel = str(item.get("path", ""))
            sub_rel = rel.split(f"arms/{arm_name}/", 1)[-1]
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
    if problems:
        for p in problems:
            log(f"pins check problem: {p}", logfile)
    else:
        log(f"pins check OK files={len(files)} config_sha={config_sha}",
            logfile)
    return problems


def check_arm_python_compiles(arm_dir: Path, arm: dict) -> list[str]:
    """Compile-check every needed Python source file for an arm (no pyc)."""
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
    """Run the arm trainer --help and verify every --flag in cli_args exists."""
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
                     "--windows", "--device", "--out"):
            if flag not in eval_help:
                problems.append(
                    f"arm {arm_name}: eval --help missing {flag}")
    return problems


def _run_help_capture(script: Path, cwd: Path, env: dict,
                      timeout: int = 120) -> dict:
    try:
        res = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=str(cwd), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        return {"rc": res.returncode,
                "text": (res.stdout or "") + "\n" + (res.stderr or ""),
                "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"rc": None, "text": "", "error": repr(exc)}


def _arm_closure_fingerprint(arm_dir: Path, arm: dict) -> str:
    h = hashlib.sha256()
    for rel in arm_needed_files(arm):
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update((arm_dir / rel).read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def preflight_arms(wt: Path, cfg: dict, logfile: Path | None
                   ) -> tuple[list[str], dict]:
    """Fail-closed arm preflight: files, compile, CLI --help acceptance.

    Arms sharing identical pinned source closures reuse one cached pair of
    trainer/eval ``--help`` subprocess runs (executed concurrently); any arm
    whose closure bytes differ gets its own fail-closed check. Flag acceptance
    is still checked per arm against the cached help text.
    """
    problems: list[str] = []
    report: dict = {}
    prepared: dict[str, dict] = {}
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
        prepared[arm_name] = {
            "arm": arm, "arm_dir": arm_dir, "env": env,
            "compile_problems": compile_problems,
            "fingerprint": _arm_closure_fingerprint(arm_dir, arm),
        }

    help_cache: dict[str, tuple[dict, dict]] = {}
    check_help = bool(cfg.get("runner", {}).get(
        "preflight_check_cli_help", True))
    if check_help and prepared:
        representatives: dict[str, dict] = {}
        for arm_name in cfg["arms"]:
            info = prepared.get(arm_name)
            if info is not None and info["fingerprint"] not in representatives:
                representatives[info["fingerprint"]] = info
        for fingerprint, info in representatives.items():
            arm_dir = info["arm_dir"]
            env = info["env"]
            trainer = arm_dir / "research" / "train_dense_lm.py"
            eval_script = arm_dir / "research" / "eval_pretrain.py"
            with ThreadPoolExecutor(max_workers=2) as pool:
                f_train = pool.submit(
                    _run_help_capture, trainer, arm_dir, env)
                f_eval = pool.submit(
                    _run_help_capture, eval_script, arm_dir, env)
                help_cache[fingerprint] = (f_train.result(), f_eval.result())

    for arm_name, arm in cfg["arms"].items():
        info = prepared.get(arm_name)
        if info is None:
            continue
        compile_problems = info["compile_problems"]
        cli_problems: list[str] = []
        if check_help:
            train_res, eval_res = help_cache[info["fingerprint"]]
            if train_res["error"] is not None:
                cli_problems.append(
                    f"arm {arm_name}: trainer --help failed: "
                    f"{train_res['error']}")
            elif train_res["rc"] != 0:
                cli_problems.append(
                    f"arm {arm_name}: trainer --help rc={train_res['rc']}: "
                    f"{train_res['text'].strip()[:300]}")
            else:
                flags = []
                for tok in arm.get("cli_args", []):
                    if isinstance(tok, str) and tok.startswith("--"):
                        flag = tok.split("=", 1)[0]
                        if flag not in flags:
                            flags.append(flag)
                for flag in flags:
                    if flag not in train_res["text"]:
                        cli_problems.append(
                            f"arm {arm_name}: CLI flag {flag} not accepted "
                            "by trainer --help")
            if eval_res["error"] is not None:
                cli_problems.append(
                    f"arm {arm_name}: eval --help failed: "
                    f"{eval_res['error']}")
            elif eval_res["rc"] != 0:
                cli_problems.append(
                    f"arm {arm_name}: eval --help rc={eval_res['rc']}: "
                    f"{eval_res['text'].strip()[:300]}")
            else:
                for flag in ("--checkpoint", "--corpus", "--tokenizer",
                             "--seq", "--windows", "--device", "--out"):
                    if flag not in eval_res["text"]:
                        cli_problems.append(
                            f"arm {arm_name}: eval --help missing {flag}")
        problems.extend(compile_problems)
        problems.extend(cli_problems)
        report[arm_name] = {
            "files_ok": True,
            "compile_ok": not compile_problems,
            "cli_help_ok": not cli_problems,
            "cli_args": list(arm.get("cli_args", [])),
        }
        log(f"preflight arm {arm_name} compile_ok={not compile_problems} "
            f"cli_help_ok={not cli_problems}", logfile)
    return problems, report


def _sample_gpu_memory_mib() -> float | None:
    """External nvidia-smi sample of max used GPU memory across devices."""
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
    """Sample Linux /proc/<pid> VmHWM/VmRSS in MiB; None if unavailable."""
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
    """Background sampler for child GPU memory and process RSS peak."""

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
    """Count parameter elements in a state dict without double-counting tied
    parameters (e.g. tied ``head.weight``/``tok.weight`` sharing storage)."""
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


def _checkpoint_info(path: Path, logfile: Path) -> dict | None:
    """Load checkpoint metadata (step/seen/params/config), None on error."""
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
            "config_matches_expected": None,
        }
    except Exception as exc:  # noqa: BLE001
        log(f"checkpoint metadata read failed for {path}: {exc!r}", logfile)
        return None


def _checkpoint_meta(path: Path, logfile: Path) -> tuple[int, int, int] | None:
    info = _checkpoint_info(path, logfile)
    if info is None:
        return None
    return info["step"], info["seen"], info["params"]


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
        for key, want in EXPECTED_MUON_OPTIMIZER_CONFIG.items():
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


def verified_optimizer_config(info: dict) -> dict:
    oc = info.get("optimizer_config") or {}
    return {key: oc[key] for key in EXPECTED_MUON_OPTIMIZER_CONFIG}


def checkpoint_matches_expected(cfg: dict, arm_name: str, info: dict | None,
                                ) -> bool:
    """True iff checkpoint step/seen/params/config/optimizer match the arm."""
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
    return True


def validate_final_artifacts(cfg: dict, runs: list[tuple[str, int]],
                             artifacts: Path
                             ) -> tuple[list[str], dict[str, list[str]]]:
    """Re-validate all final run/eval artifacts fail-closed before state=done."""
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
    ap.add_argument("--preflight-only", action="store_true",
                    help="run pins/config/arm compile/CLI --help/tokenizer "
                         "preflight on CPU and exit without training")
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
    raw_bytes = None
    if cfg_path.is_file():
        try:
            raw_bytes = cfg_path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            cfg_err = cfg_err or f"cannot read config bytes: {exc!r}"
    if cfg_err or cfg is None:
        print(f"[{now_utc()}] config failed: {cfg_err}", flush=True)
        return 1
    wt = (Path(args.workspace) if args.workspace
          else Path(cfg.get("runner", {}).get("workspace", ""))).resolve()
    artifacts = wt / "artifacts"
    status_path = wt / "status.json"
    runner_log = artifacts / "runner.log"

    if args.preflight_only:
        problems: list[str] = []
        cfg_problems = validate_config(cfg)
        cfg_problems.extend(
            p for p in frozen_config_problems(cfg, raw_bytes)
            if p not in cfg_problems)
        problems.extend(cfg_problems)
        pin_problems = verify_bundle_pins(wt, cfg, cfg_path, None) \
            if not cfg_problems else []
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

    artifacts.mkdir(parents=True, exist_ok=True)
    _STATUS_FIXED.clear()

    def fail(stage: str, msg: str) -> int:
        log(f"{stage} failed: {msg}", runner_log)
        write_status(status_path, state="failed", stage=stage, error=msg,
                     errors=[msg], name=cfg.get("name") if isinstance(
                         cfg, dict) else None,
                     harness=cfg.get("harness") if isinstance(
                         cfg, dict) else None,
                     round=cfg.get("round") if isinstance(cfg, dict) else None,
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
    config_sha_raw = sha256_file(cfg_path)
    config_sha_lf = sha256_lf_file(cfg_path)
    config_sha_canon = config_canonical_sha256(cfg)
    manifest_sha = source_manifest_sha256(cfg["source_manifest"])
    _STATUS_FIXED.update({
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name"),
        "round": cfg.get("round"),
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
        "depth_arms": list(DEPTH_ARMS),
    })
    log(f"runner start wt={wt} config={cfg_path} name={cfg.get('name')} "
        f"seeds={cfg.get('seeds')} harness={EXPECTED_HARNESS} runs={runs}",
        runner_log)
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
                # Keep the max peak across retries.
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
                cfg, arm_dir, ckpt_dir, corpus_abs, tokenizer_abs, eval_tmp)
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
            "optimizer_config": verified_optimizer_config(ckpt_info),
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
                "optimizer_config": verified_optimizer_config(ckpt_info),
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

    expected_run_ids = [run_id_for(arm_name, seed)
                        for arm_name, seed in runs]
    final_validation_problems, invalid_final = validate_final_artifacts(
        cfg, runs, artifacts)
    for arm_name, seed in runs:
        rid = run_id_for(arm_name, seed)
        model_path = artifacts / rid / "ckpt" / "model.pt"
        if not model_path.is_file():
            final_validation_problems.append(
                f"{rid}: final checkpoint missing at {model_path}")
    if completed_runs != expected_run_ids and not final_validation_problems:
        final_validation_problems.append(
            "completed_runs does not equal the expected 12 run ids in order")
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
                "run": str(artifacts / run_id_for(arm_name, seed)
                           / "run.json"),
                "eval": str(artifacts / run_id_for(arm_name, seed)
                            / "eval.json"),
                "checkpoint": str(artifacts / run_id_for(arm_name, seed)
                                  / "ckpt" / "model.pt"),
            }
            for arm_name, seed in runs
        },
    }
    _atomic_write_json(artifacts / "pod_summary.json", pod_summary)
    marker_path = artifacts / "validated_complete.json"
    if all_ok:
        marker_runs = {}
        for arm_name, seed in runs:
            rid = run_id_for(arm_name, seed)
            rdir = artifacts / rid
            marker_runs[rid] = {
                "run_json_sha256": sha256_file(rdir / "run.json"),
                "eval_json_sha256": sha256_file(rdir / "eval.json"),
                "checkpoint": str(rdir / "ckpt" / "model.pt"),
                "checkpoint_exists": (rdir / "ckpt" / "model.pt").is_file(),
            }
        marker = {
            "schema_version": 1,
            "harness": EXPECTED_HARNESS,
            "round": cfg.get("round"),
            "name": cfg.get("name"),
            "seeds": list(cfg.get("seeds", [])),
            "config_sha256": config_sha_raw,
            "config_sha256_lf": config_sha_lf,
            "config_canonical_sha256": config_sha_canon,
            "source_manifest_sha256": manifest_sha,
            "completed_runs": completed_runs,
            "failed": failed,
            "all_runs_valid": True,
            "n_runs": len(completed_runs),
            "runs": marker_runs,
            "finished_utc": now_utc(),
        }
        _atomic_write_json(marker_path, marker)
    else:
        try:
            if marker_path.exists():
                marker_path.unlink()
        except Exception:  # noqa: BLE001
            pass
    write_status(
        status_path,
        state="done" if all_ok else "failed",
        name=cfg.get("name"),
        run_id=None, arm=None, seed=None, run_index=total_runs,
        total_runs=total_runs, step=steps, tokens=tokens,
        completed_runs=completed_runs, failed=failed,
        error=None if all_ok else "one or more runs failed",
        final_validation_problems=final_validation_problems,
        summary=str(artifacts / "pod_summary.json"),
    )
    log("ALL RUNS COMPLETE" if all_ok
        else f"FINISHED WITH FAILURES {list(failed)}", runner_log)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
