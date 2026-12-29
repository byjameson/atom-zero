"""Build a ready-to-upload, deterministic pod bundle for the pre-registered
Modern+Muon + TTT residual stack screen + paired confirmation package.

Assembles the frozen umbrella + three phase configs, schema/runner/aggregate/
watch, shared generic validation helper (``arch2_confirmation_schema.py``),
shared tokenizer, and the pinned arm source closure (three arm dirs with
identical pinned source commit 1e6f424f on top of base commit c0cb77b2) from the
source worktree. Writes frozen file pins (``pins.json``), pod-side
``check_env.py`` / ``status_modern_ttt.py`` /
``start_modern_ttt.sh``, and a deterministic tar archive whose
extraction into the pod workspace (``/workspace/modernttt``) matches
the runner layout:

  arms/<arm>/src/atomzero/...
  arms/<arm>/research/{__init__.py,train_dense_lm.py,eval_pretrain.py,
                      adapter_runtime.py}
  arms/<arm>/{src/atomzero/{gated_deltanet.py,muon.py,ttt_memory.py}}
  data/chat_en_bpe8k.json
  research/modern_ttt_config.json (umbrella index)
  research/modern_ttt_screen_config.json
  research/modern_ttt_confirm_ttt_2l_config.json
  research/modern_ttt_confirm_ttt_4l_config.json
  research/modern_ttt_{schema,runner,aggregate,watch}.py
  research/modern_ttt_seed_scan.json
  research/arch2_confirmation_schema.py
  check_env.py, status_modern_ttt.py, start_modern_ttt.sh,
  per-phase wrappers status_modern_ttt_screen.py / status_modern_ttt_confirmation_*.py
  and start_modern_ttt_screen.sh / start_modern_ttt_confirmation_*.sh, pins.json

Source pins are explicit and fail-closed: every needed arm source file must
match both its frozen git blob SHA-1 and LF-normalized SHA-256 from the
config's ``source_manifest`` at the pinned feature commit; worktree branch must
match, the pinned commit must be an ancestor of worktree HEAD, and needed files
must be clean. Tar output is deterministic (sorted entries, normalized
metadata, gzip mtime 0; pins.json has no build timestamp), so rebuilds are
byte-identical until any bundled byte changes.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.build_arch2_confirmation_bundle import (
        git_out,
        resolve_tokenizer,
        sha256_file,
    )
except ImportError:  # pragma: no cover - direct script execution
    from build_arch2_confirmation_bundle import (  # type: ignore
        git_out,
        resolve_tokenizer,
        sha256_file,
    )

try:
    from research.modern_ttt_schema import (
        ALL_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_SOURCE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_UMBRELLA_CANONICAL_SHA256,
        EXPECTED_UMBRELLA_LF_SHA256,
        PHASE_KEYS,
        UMBRELLA_CONFIG_FILE,
        config_canonical_sha256,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_umbrella_config,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modern_ttt_schema import (  # type: ignore
        ALL_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_SOURCE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_UMBRELLA_CANONICAL_SHA256,
        EXPECTED_UMBRELLA_LF_SHA256,
        PHASE_KEYS,
        UMBRELLA_CONFIG_FILE,
        config_canonical_sha256,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_umbrella_config,
    )

HARNESS_FILES = [
    "modern_ttt_schema.py",
    "modern_ttt_runner.py",
    "modern_ttt_aggregate.py",
    "modern_ttt_watch.py",
    "modern_ttt_seed_scan.json",
    "arch2_confirmation_schema.py",
]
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
WORKSPACE = "/workspace/modernttt"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def arm_needed_files(arm_name: str, arm: dict) -> list[str]:
    extra = arm.get("extra_files")
    if not isinstance(extra, list) or not all(isinstance(x, str)
                                              for x in extra):
        raise RuntimeError(
            f"arm {arm_name} must declare extra_files as a list of strings")
    files = list(COMMON_SRC_FILES) + list(COMMON_RESEARCH_FILES)
    for rel in extra:
        if rel not in files:
            files.append(rel)
    return files


CHECK_ENV_TEMPLATE = '''"""Pod-side environment and frozen-pin check for the Modern+Muon + TTT residual package."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path

EXPECTED_HARNESS = "__HARNESS__"
EXPECTED_COMMIT = "__BASE_COMMIT__"
EXPECTED_SOURCE_COMMIT = "__SOURCE_COMMIT__"
CONFIG_FILES = __CONFIG_FILES__
UMBRELLA_NAME = "__UMBRELLA_NAME__"
EXPECTED_UMBRELLA_LF_SHA256 = "__UMBRELLA_LF__"
EXPECTED_UMBRELLA_CANONICAL_SHA256 = "__UMBRELLA_CANON__"
EXPECTED_CONFIG_LF_SHA256 = __CONFIG_LF__
EXPECTED_CONFIG_CANONICAL_SHA256 = __CONFIG_CANON__
EXPECTED_SOURCE_MANIFEST_SHA256 = "__MANIFEST_SHA__"
EXPECTED_ARMS = __ARMS__


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\\r\\n", b"\\n")
    return hashlib.sha256(raw).hexdigest()


def canonical_sha256(obj) -> str:
    raw = json.dumps(obj, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--pins", default="")
    ap.add_argument("--min-free-gb", type=float, default=12.0)
    ap.add_argument("--skip-cuda", action="store_true",
                    help="local CPU preflight only; pod start never passes it")
    args = ap.parse_args()

    bundle = Path(args.bundle).resolve()
    pins_path = Path(args.pins) if args.pins else bundle / "pins.json"
    report = {"ok": True, "bundle": str(bundle), "pins_path": str(pins_path),
              "errors": [], "warnings": [], "pins": {}}
    try:
        pins = json.loads(pins_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        report["ok"] = False
        report["errors"].append(f"cannot read pins: {exc!r}")
        pins = {}
    checked = 0
    for item in pins.get("files", []):
        rel = item["path"]
        path = bundle / rel
        if not path.is_file():
            report["errors"].append(f"missing pinned file: {rel}")
            continue
        size = path.stat().st_size
        digest = sha256_file(path)
        if size != int(item["bytes"]) or digest != item["sha256"]:
            report["errors"].append(
                f"pin mismatch: {rel} bytes={size} sha256={digest} "
                f"expected bytes={item['bytes']} sha256={item['sha256']}")
        checked += 1
    report["pins"] = {"checked": checked,
                      "expected": len(pins.get("files", []))}
    if report["pins"]["checked"] != report["pins"]["expected"]:
        report["ok"] = False
    if pins.get("harness") != EXPECTED_HARNESS:
        report["errors"].append("pins harness mismatch")
    if pins.get("base_commit") != EXPECTED_COMMIT:
        report["errors"].append("pins base_commit mismatch")
    if pins.get("source_commit") != EXPECTED_SOURCE_COMMIT:
        report["errors"].append("pins source_commit mismatch")
    if pins.get("arms") != EXPECTED_ARMS:
        report["errors"].append("pins arms mismatch")
    configs_meta = pins.get("configs")
    if not isinstance(configs_meta, dict) \
            or set(configs_meta) != set(CONFIG_FILES):
        report["errors"].append("pins configs must contain all 3 phases")
        configs_meta = {}

    required = [
        bundle / "data" / "chat_en_bpe8k.json",
        bundle / "start_modern_ttt.sh",
        bundle / "start_modern_ttt_screen.sh",
        bundle / "start_modern_ttt_confirmation_ttt_2l.sh",
        bundle / "start_modern_ttt_confirmation_ttt_4l.sh",
        bundle / "status_modern_ttt.py",
        bundle / "status_modern_ttt_screen.py",
        bundle / "status_modern_ttt_confirmation_ttt_2l.py",
        bundle / "status_modern_ttt_confirmation_ttt_4l.py",
        bundle / "check_env.py",
        bundle / "research" / UMBRELLA_NAME,
        bundle / "research" / "modern_ttt_seed_scan.json",
    ] + [bundle / "research" / name for name in CONFIG_FILES.values()]
    for path in required:
        if not path.is_file():
            report["errors"].append(f"missing required file: {path}")
    try:
        umbrella = json.loads((bundle / "research" / UMBRELLA_NAME)
                              .read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        umbrella = {}
        report["errors"].append(f"cannot parse umbrella config: {exc!r}")
    umbrella_path = bundle / "research" / UMBRELLA_NAME
    if umbrella_path.is_file():
        u_lf = lf_sha256(umbrella_path)
        u_canon = canonical_sha256(umbrella) if umbrella else None
        if u_lf != EXPECTED_UMBRELLA_LF_SHA256:
            report["errors"].append(
                f"umbrella LF sha256 {u_lf} != {EXPECTED_UMBRELLA_LF_SHA256}")
        if u_canon != EXPECTED_UMBRELLA_CANONICAL_SHA256:
            report["errors"].append(
                f"umbrella canonical sha256 {u_canon} != "
                f"{EXPECTED_UMBRELLA_CANONICAL_SHA256}")
        if umbrella.get("base_commit") != EXPECTED_COMMIT:
            report["errors"].append("umbrella base_commit mismatch")
        if umbrella.get("source_commit") != EXPECTED_SOURCE_COMMIT:
            report["errors"].append("umbrella source_commit mismatch")
    phase_reports = {}
    for key, cfg_name in CONFIG_FILES.items():
        cfg_path = bundle / "research" / cfg_name
        entry = configs_meta.get(key) if isinstance(configs_meta, dict) else None
        if not cfg_path.is_file():
            continue
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            report["errors"].append(f"cannot parse {cfg_name}: {exc!r}")
            continue
        raw_sha = sha256_file(cfg_path)
        lf_sha = lf_sha256(cfg_path)
        canon = canonical_sha256(cfg)
        manifest_sha = canonical_sha256(cfg.get("source_manifest"))
        if lf_sha != EXPECTED_CONFIG_LF_SHA256.get(key) \\
                or canon != EXPECTED_CONFIG_CANONICAL_SHA256.get(key):
            report["errors"].append(
                f"{cfg_name} frozen hash mismatch lf={lf_sha} canon={canon}")
        if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
            report["errors"].append(
                f"{cfg_name} source manifest sha256 mismatch {manifest_sha}")
        if not isinstance(entry, dict):
            report["errors"].append(f"pins configs.{key} missing")
        else:
            if entry.get("config_sha256") != raw_sha:
                report["errors"].append(
                    f"pins configs.{key}.config_sha256 mismatch")
            if entry.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256.get(key):
                report["errors"].append(f"pins configs.{key} LF sha mismatch")
            if entry.get("config_canonical_sha256") != \\
                    EXPECTED_CONFIG_CANONICAL_SHA256.get(key):
                report["errors"].append(
                    f"pins configs.{key} canonical sha mismatch")
            if entry.get("source_manifest_sha256") != \\
                    EXPECTED_SOURCE_MANIFEST_SHA256:
                report["errors"].append(
                    f"pins configs.{key} manifest sha mismatch")
        if cfg.get("base_commit") != EXPECTED_COMMIT:
            report["errors"].append(f"{cfg_name} base_commit mismatch")
        if (cfg.get("source_manifest") or {}).get("commit") != EXPECTED_SOURCE_COMMIT:
            report["errors"].append(f"{cfg_name} source_manifest.commit mismatch")
        phase_reports[key] = {
            "name": cfg.get("name"), "phase": cfg.get("phase"),
            "phase_key": cfg.get("phase_key"),
            "candidate": cfg.get("candidate"),
            "seeds": cfg.get("seeds"), "arms": list((cfg.get("arms") or {}).keys()),
            "config_sha256": raw_sha, "config_sha256_lf": lf_sha,
            "config_canonical_sha256": canon,
            "source_manifest_sha256": manifest_sha,
        }
    report["phases"] = phase_reports
    report["umbrella_sha256_lf"] = (
        lf_sha256(umbrella_path) if umbrella_path.is_file() else None)
    report["umbrella_canonical_sha256"] = (
        canonical_sha256(umbrella) if umbrella else None)
    report["arms"] = pins.get("arms")
    for arm in pins.get("arms", []):
        meta = (pins.get("arm_metadata") or {}).get(arm, {})
        files = list(meta.get("files") or [])
        for rel in ("research/train_dense_lm.py", "research/eval_pretrain.py",
                    "src/atomzero/transformer.py"):
            if not (bundle / "arms" / arm / rel).is_file():
                report["errors"].append(f"missing arm file: arms/{arm}/{rel}")
        for entry in files:
            rel = entry.get("path") if isinstance(entry, dict) else entry
            if not (bundle / "arms" / arm / rel).is_file():
                report["errors"].append(f"missing arm file: arms/{arm}/{rel}")
    tok_path = bundle / "data" / "chat_en_bpe8k.json"
    if tok_path.is_file():
        try:
            json.loads(tok_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            report["errors"].append(f"tokenizer invalid JSON: {exc!r}")
    report["python"] = sys.version.split()[0]
    report["platform"] = platform.platform()
    if sys.version_info < (3, 10):
        report["errors"].append("python >= 3.10 required")
    try:
        import numpy
        report["numpy"] = numpy.__version__
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"numpy import failed: {exc!r}")
    try:
        import torch
        report["torch"] = torch.__version__
        report["cuda_available"] = bool(torch.cuda.is_available())
        report["cuda_device_count"] = int(torch.cuda.device_count())
        if torch.cuda.is_available():
            report["cuda_device"] = torch.cuda.get_device_name(0)
        elif not args.skip_cuda:
            report["errors"].append("CUDA is not available")
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"torch import failed: {exc!r}")
    try:
        import tokenizers
        report["tokenizers"] = tokenizers.__version__
    except Exception as exc:  # noqa: BLE001
        report["errors"].append(f"tokenizers import failed: {exc!r}")
    try:
        free = shutil.disk_usage(str(bundle)).free / (1024 ** 3)
        report["free_disk_gb"] = round(free, 2)
        if free < args.min_free_gb:
            report["errors"].append(
                f"free disk {free:.2f} GB < {args.min_free_gb} GB")
    except Exception as exc:  # noqa: BLE001
        report["warnings"].append(f"disk check failed: {exc!r}")
    if report["errors"]:
        report["ok"] = False
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

STATUS_TEMPLATE = '''"""Print Modern+Muon + TTT residual pod status, inventory and runner tail."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_WORKSPACE = "/workspace/modernttt"


def phase_key(phase: str, candidate: str) -> str:
    if phase == "screen":
        if candidate:
            raise ValueError("--candidate is only valid with "
                             "--phase confirmation")
        return "screen"
    if phase == "confirmation":
        if candidate not in ("ttt_2l", "ttt_4l"):
            raise ValueError("--phase confirmation requires --candidate "
                             "ttt_2l|ttt_4l")
        return f"confirmation_{candidate}"
    raise ValueError("--phase must be screen or confirmation")


def tail(path: Path, n: int = 30) -> list[str]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-n:]


def pid_alive(pid_file: Path) -> bool:
    if not pid_file.is_file():
        return False
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
        return True
    except Exception:  # noqa: BLE001
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=("screen", "confirmation"),
                    required=True)
    ap.add_argument("--candidate", choices=("ttt_2l", "ttt_4l"),
                    default=None)
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    args = ap.parse_args(argv)
    try:
        key = phase_key(args.phase, args.candidate)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc)}))
        return 2
    ws = Path(args.workspace)
    status = None
    status_path = ws / f"status_{key}.json"
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        status = {"_error": repr(exc)}
    artifacts = {}
    art_root = ws / "artifacts" / key
    if art_root.is_dir():
        for child in sorted(art_root.iterdir()):
            if not child.is_dir():
                continue
            artifacts[child.name] = {
                "run_json": (child / "run.json").is_file(),
                "eval_json": (child / "eval.json").is_file(),
                "ckpt": (child / "ckpt" / "model.pt").is_file(),
                "train_console_log": (child / "train_console.log").is_file(),
                "eval_console_log": (child / "eval_console.log").is_file(),
            }
    pod_summary = None
    summary_path = art_root / "pod_summary.json"
    if summary_path.is_file():
        try:
            pod_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            pod_summary = {"_error": repr(exc)}
    out = {
        "workspace": str(ws),
        "phase_key": key,
        "driver_alive": pid_alive(ws / f"driver_{key}.pid"),
        "status": status,
        "completed_runs": (
            status.get("completed_runs") if isinstance(status, dict) else None),
        "failed": status.get("failed") if isinstance(status, dict) else None,
        "runs": artifacts,
        "artifacts": artifacts,
        "pod_summary": pod_summary,
        "runner_out_tail": tail(ws / f"runner_{key}.out"),
        "gpu": None,
    }
    try:
        import torch
        if torch.cuda.is_available():
            used = torch.cuda.memory_allocated(0) / (1024 ** 3)
            out["gpu"] = {
                "name": torch.cuda.get_device_name(0),
                "allocated_gb_in_process": round(used, 3),
            }
    except Exception:  # noqa: BLE001
        pass
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

START_SH_TEMPLATE = """#!/bin/bash
set -e
cd "$(dirname "$0")"
WS="$(pwd)"
python check_env.py --bundle "$WS" --pins "$WS/pins.json"
PHASE="${1:-}"
CAND="${2:-}"
if [ "$PHASE" = "screen" ]; then
  if [ -n "$CAND" ]; then
    echo "usage: bash start_modern_ttt.sh screen | confirmation <ttt_2l|ttt_4l>"
    exit 2
  fi
  KEY="screen"
  ARGS="--phase screen"
elif [ "$PHASE" = "confirmation" ] && { [ "$CAND" = "ttt_2l" ] || [ "$CAND" = "ttt_4l" ]; }; then
  KEY="confirmation_${CAND}"
  ARGS="--phase confirmation --candidate ${CAND}"
else
  echo "usage: bash start_modern_ttt.sh screen | confirmation <ttt_2l|ttt_4l>"
  exit 2
fi
rm -f "runner_${KEY}.out" "driver_${KEY}.pid" "runner_${KEY}.pid"
nohup python research/modern_ttt_runner.py ${ARGS} --workspace "$WS" > "runner_${KEY}.out" 2>&1 &
PID=$!
echo "$PID" > "driver_${KEY}.pid"
echo "$PID" > "runner_${KEY}.pid"
sleep 2
echo "STARTED_PID ${PID} PHASE_KEY ${KEY}"
"""

PER_PHASE_START_TEMPLATE = """#!/bin/bash
set -e
cd "$(dirname "$0")"
exec bash ./start_modern_ttt.sh __PHASE_ARGS__
"""

PER_PHASE_STATUS_TEMPLATE = '''#!/usr/bin/env python3
"""Per-phase status wrapper embedding phase/candidate args for the helper."""
import sys
from status_modern_ttt import main

if __name__ == "__main__":
    raise SystemExit(main([__PHASE_ARGS__] + sys.argv[1:]))
'''


def _tar_deterministic(tar_path: Path, root: Path) -> None:
    files = sorted(p for p in root.rglob("*") if p.is_file())
    tar_path.parent.mkdir(parents=True, exist_ok=True)
    if tar_path.exists():
        tar_path.unlink()
    with tar_path.open("wb") as raw_fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_fh,
                           mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w",
                              format=tarfile.GNU_FORMAT) as tf:
                for path in files:
                    rel = path.relative_to(root).as_posix()
                    data = path.read_bytes()
                    info = tarfile.TarInfo(name=rel)
                    info.size = len(data)
                    info.mtime = 0
                    info.mode = 0o755 if rel.endswith(".sh") else 0o644
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    tf.addfile(info, io.BytesIO(data))


def load_all_configs(repo_root: Path) -> tuple[dict, dict, dict]:
    configs: dict[str, dict] = {}
    raw_bytes: dict[str, bytes] = {}
    for key in PHASE_KEYS:
        path = repo_root / "research" / EXPECTED_CONFIG_FILE[key]
        if not path.is_file():
            raise RuntimeError(f"frozen config missing: {path}")
        raw = path.read_bytes()
        cfg, err = load_config_file(path)
        if err or cfg is None:
            raise RuntimeError(err or f"cannot load config {path}")
        probs = validate_config(cfg)
        probs.extend(p for p in frozen_config_problems(cfg, raw)
                     if p not in probs)
        if probs:
            raise RuntimeError(
                f"config {path.name} failed validation: " + "; ".join(probs))
        configs[key] = cfg
        raw_bytes[key] = raw
    umbrella_path = repo_root / "research" / UMBRELLA_CONFIG_FILE
    if not umbrella_path.is_file():
        raise RuntimeError(f"umbrella config missing: {umbrella_path}")
    raw_u = umbrella_path.read_bytes()
    umbrella, uerr = load_config_file(umbrella_path)
    if uerr or umbrella is None:
        raise RuntimeError(uerr or f"cannot load umbrella {umbrella_path}")
    uprobs = validate_umbrella_config(umbrella, raw_u)
    if uprobs:
        raise RuntimeError(
            "umbrella config failed validation: " + "; ".join(uprobs))
    return configs, raw_bytes, umbrella


def build_bundle(out_dir: Path, tar_path: Path,
                 worktree_root: Path | None, repo_root: Path,
                 tokenizer_path: Path | None) -> dict:
    configs, raw_bytes, _umbrella = load_all_configs(repo_root)
    umbrella_sys_path = repo_root / "research" / UMBRELLA_CONFIG_FILE
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    pins: list[dict] = []
    arms_info: dict[str, dict] = {}
    configs_meta: dict[str, dict] = {}

    def copy_file(src: Path, rel_dest: str, source_desc: str,
                  expected_commit: str | None = None,
                  extra: dict | None = None) -> None:
        if not src.is_file():
            raise RuntimeError(f"required source file missing: {src}")
        dest = out_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        rec = {
            "path": rel_dest,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": source_desc,
            "source_commit": expected_commit,
        }
        if extra:
            rec.update(extra)
        pins.append(rec)

    # Harness/config files from this screening branch.
    for key in PHASE_KEYS:
        fname = EXPECTED_CONFIG_FILE[key]
        src = repo_root / "research" / fname
        copy_file(src, f"research/{fname}", f"frozen config {src.as_posix()}")
        raw = raw_bytes[key]
        cfg = configs[key]
        configs_meta[key] = {
            "config": f"research/{fname}",
            "config_sha256": sha256_bytes(raw),
            "config_sha256_lf": lf_normalized_sha256(raw),
            "config_canonical_sha256": config_canonical_sha256(cfg),
            "source_manifest_sha256": source_manifest_sha256(
                cfg["source_manifest"]),
            "phase": cfg["phase"],
            "phase_key": key,
            "candidate": cfg["candidate"],
            "round": cfg["round"],
            "name": cfg["name"],
            "seeds": list(cfg["seeds"]),
            "arms": list(cfg["arms"].keys()),
        }
    copy_file(umbrella_sys_path, f"research/{UMBRELLA_CONFIG_FILE}",
              f"umbrella config {umbrella_sys_path.as_posix()}")
    for name in HARNESS_FILES:
        src = repo_root / "research" / name
        copy_file(src, f"research/{name}",
                  f"harness {src.as_posix()}")
    tok_src = resolve_tokenizer(repo_root, tokenizer_path)
    copy_file(tok_src, "data/chat_en_bpe8k.json", "shared tokenizer")

    source_manifest = configs[PHASE_KEYS[0]]["source_manifest"]
    manifest_commit = str(source_manifest.get("commit", ""))
    if manifest_commit != EXPECTED_SOURCE_COMMIT:
        raise RuntimeError(
            f"source_manifest commit {manifest_commit!r} != "
            f"{EXPECTED_SOURCE_COMMIT!r}")
    manifest_files = source_manifest.get("files", {})
    manifest_arm_files = source_manifest.get("arm_files", {})

    # Union of arms across all configs; all must share the pinned source.
    arm_specs: dict[str, dict] = {}
    for key in PHASE_KEYS:
        for arm_name, arm in configs[key]["arms"].items():
            if arm_name in arm_specs and arm_specs[arm_name] != arm:
                raise RuntimeError(f"arm {arm_name} spec differs across configs")
            arm_specs[arm_name] = arm
    if tuple(arm_specs.keys()) != tuple(ALL_ARMS):
        # preserve ALL_ARMS order for deterministic copy/pins
        if set(arm_specs) != set(ALL_ARMS):
            raise RuntimeError(
                f"bundle arms {sorted(arm_specs)} != {sorted(ALL_ARMS)}")
    for arm_name in ALL_ARMS:
        arm = arm_specs[arm_name]
        source = arm.get("source", {})
        if not isinstance(source, dict):
            raise RuntimeError(f"arm {arm_name} source must be an object")
        commit = str(source.get("commit", ""))
        branch = str(source.get("branch", ""))
        wt_name = str(source.get("worktree_name") or "")
        wt_path = Path(str(source.get("worktree", "")))
        if worktree_root is not None:
            if not wt_name:
                wt_name = wt_path.name
            wt_path = worktree_root / wt_name
        if not wt_path.is_dir():
            raise RuntimeError(
                f"worktree for arm {arm_name} not found: {wt_path}")
        if commit != manifest_commit:
            raise RuntimeError(
                f"arm {arm_name} source commit {commit!r} != manifest commit "
                f"{manifest_commit!r}")
        try:
            git_out(wt_path, ["cat-file", "-e", f"{commit}^{{commit}}"])
        except RuntimeError as exc:
            raise RuntimeError(
                f"arm {arm_name} pinned commit {commit} not found in "
                f"{wt_path}: {exc}") from exc
        head = git_out(wt_path, ["rev-parse", "HEAD"])
        current_branch = git_out(wt_path, ["rev-parse", "--abbrev-ref", "HEAD"])
        if branch and current_branch != branch:
            raise RuntimeError(
                f"arm {arm_name} branch {current_branch!r} != config {branch!r}")
        try:
            git_out(wt_path, ["merge-base", "--is-ancestor", commit, head])
        except RuntimeError as exc:
            raise RuntimeError(
                f"arm {arm_name} pinned commit {commit} is not an ancestor of "
                f"worktree HEAD {head}") from exc
        needed = arm_needed_files(arm_name, arm)
        expected_arm_files = manifest_arm_files.get(arm_name)
        if needed != expected_arm_files:
            raise RuntimeError(
                f"arm {arm_name} needed files {needed!r} != frozen "
                f"source_manifest arm_files {expected_arm_files!r}")
        needed_dirty = git_out(wt_path, ["status", "--porcelain", "--",
                                         *needed])
        if needed_dirty:
            raise RuntimeError(
                f"arm {arm_name} needed files dirty in {wt_path}: "
                f"{needed_dirty!r}")
        worktree_dirty = bool(git_out(wt_path, ["status", "--porcelain"]))
        copied = []
        for rel in needed:
            src = wt_path / rel
            if not src.is_file():
                raise RuntimeError(
                    f"arm {arm_name} missing required file {src}")
            manifest_pin = manifest_files.get(rel)
            if not isinstance(manifest_pin, dict):
                raise RuntimeError(
                    f"source file {rel} missing from frozen source_manifest")
            expected_blob = git_out(
                wt_path, ["rev-parse", f"{commit}:{rel}"])
            actual_blob = git_out(wt_path, ["hash-object", str(src)])
            if actual_blob != expected_blob:
                raise RuntimeError(
                    f"arm {arm_name} file {rel} blob {actual_blob} != "
                    f"{commit}:{rel} blob {expected_blob}")
            if expected_blob != manifest_pin.get("blob_sha1"):
                raise RuntimeError(
                    f"arm {arm_name} file {rel} git blob {expected_blob} != "
                    f"frozen source_manifest blob "
                    f"{manifest_pin.get('blob_sha1')!r}")
            lf_sha = lf_normalized_sha256(src.read_bytes())
            if lf_sha != manifest_pin.get("sha256_lf"):
                raise RuntimeError(
                    f"arm {arm_name} file {rel} LF sha256 {lf_sha} != "
                    f"frozen source_manifest sha256_lf "
                    f"{manifest_pin.get('sha256_lf')!r}")
            copy_file(
                src, f"arms/{arm_name}/{rel}",
                f"{branch}@{commit}:{rel}", commit,
                extra={"source_blob_sha1": expected_blob,
                       "source_sha256_lf": lf_sha})
            copied.append({
                "path": rel,
                "source_blob_sha1": expected_blob,
                "source_sha256_lf": lf_sha,
            })
        arms_info[arm_name] = {
            "worktree": str(wt_path),
            "worktree_name": wt_name or wt_path.name,
            "branch": current_branch,
            "pinned_commit": commit,
            "worktree_head": head,
            "head_equals_pinned_commit": head == commit,
            "files_match_pinned_commit": True,
            "worktree_dirty": worktree_dirty,
            "files": copied,
            "extra_files": list(arm.get("extra_files", [])),
            "cli_args": list(arm.get("cli_args", [])),
            "model": arm.get("model"),
            "expected_params": arm.get("expected_params"),
            "expected_config_subset": arm.get("expected_config_subset"),
        }
        if worktree_dirty:
            print(f"WARNING: worktree {wt_path} has uncommitted changes; "
                  f"frozen pins cover copied content only", file=sys.stderr)

    config_names = {
        key: EXPECTED_CONFIG_FILE[key] for key in PHASE_KEYS
    }
    templates = {
        "check_env.py": CHECK_ENV_TEMPLATE
        .replace("__HARNESS__", EXPECTED_HARNESS)
        .replace("__BASE_COMMIT__", EXPECTED_BASE_COMMIT)
        .replace("__SOURCE_COMMIT__", EXPECTED_SOURCE_COMMIT)
        .replace("__CONFIG_FILES__", json.dumps(config_names))
        .replace("__UMBRELLA_NAME__", UMBRELLA_CONFIG_FILE)
        .replace("__UMBRELLA_LF__", EXPECTED_UMBRELLA_LF_SHA256)
        .replace("__UMBRELLA_CANON__", EXPECTED_UMBRELLA_CANONICAL_SHA256)
        .replace("__CONFIG_LF__",
                 json.dumps(EXPECTED_CONFIG_LF_SHA256))
        .replace("__CONFIG_CANON__",
                 json.dumps(EXPECTED_CONFIG_CANONICAL_SHA256))
        .replace("__MANIFEST_SHA__", EXPECTED_SOURCE_MANIFEST_SHA256)
        .replace("__ARMS__", json.dumps(list(ALL_ARMS))),
        "status_modern_ttt.py": STATUS_TEMPLATE,
        "start_modern_ttt.sh": START_SH_TEMPLATE,
        "status_modern_ttt_screen.py": PER_PHASE_STATUS_TEMPLATE.replace(
            "__PHASE_ARGS__", '"--phase", "screen"'),
        "status_modern_ttt_confirmation_ttt_2l.py": PER_PHASE_STATUS_TEMPLATE.replace(
            "__PHASE_ARGS__", '"--phase", "confirmation", "--candidate", "ttt_2l"'),
        "status_modern_ttt_confirmation_ttt_4l.py": PER_PHASE_STATUS_TEMPLATE.replace(
            "__PHASE_ARGS__", '"--phase", "confirmation", "--candidate", "ttt_4l"'),
        "start_modern_ttt_screen.sh": PER_PHASE_START_TEMPLATE.replace(
            "__PHASE_ARGS__", "screen"),
        "start_modern_ttt_confirmation_ttt_2l.sh": PER_PHASE_START_TEMPLATE.replace(
            "__PHASE_ARGS__", "confirmation ttt_2l"),
        "start_modern_ttt_confirmation_ttt_4l.sh": PER_PHASE_START_TEMPLATE.replace(
            "__PHASE_ARGS__", "confirmation ttt_4l"),
    }
    for name, content in templates.items():
        dest = out_dir / name
        dest.write_text(content, encoding="utf-8", newline="\n")
        pins.append({
            "path": name,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": "generated by build_modern_ttt_bundle.py",
            "source_commit": None,
        })

    config_sha_lf_u = lf_normalized_sha256(
        (out_dir / "research" / UMBRELLA_CONFIG_FILE).read_bytes())
    if config_sha_lf_u != EXPECTED_UMBRELLA_LF_SHA256:
        raise RuntimeError("copied umbrella LF sha256 mismatch")
    copied_umbrella = json.loads(
        (out_dir / "research" / UMBRELLA_CONFIG_FILE).read_text(
            encoding="utf-8"))
    if config_canonical_sha256(copied_umbrella) != \
            EXPECTED_UMBRELLA_CANONICAL_SHA256:
        raise RuntimeError("umbrella canonical sha256 mismatch")
    for key in PHASE_KEYS:
        copied_raw = (out_dir / "research" /
                      EXPECTED_CONFIG_FILE[key]).read_bytes()
        if lf_normalized_sha256(copied_raw) != EXPECTED_CONFIG_LF_SHA256[key]:
            raise RuntimeError(f"copied {key} config LF sha256 mismatch")
    manifest_sha = source_manifest_sha256(
        configs[PHASE_KEYS[0]]["source_manifest"])
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise RuntimeError("source manifest sha256 mismatch")
    volatile_keys = ("worktree_head", "head_equals_pinned_commit",
                     "worktree_dirty")
    pins_arm_info = {
        arm_name: {k: v for k, v in info.items() if k not in volatile_keys}
        for arm_name, info in arms_info.items()
    }
    pins_doc = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "base_commit": EXPECTED_BASE_COMMIT,
        "source_commit": EXPECTED_SOURCE_COMMIT,
        "created_utc": configs[PHASE_KEYS[0]].get("created_utc"),
        "arms": list(ALL_ARMS),
        "configs": configs_meta,
        "arm_metadata": pins_arm_info,
        "files": sorted(pins, key=lambda x: x["path"]),
    }
    pins_path = out_dir / "pins.json"
    pins_path.write_text(json.dumps(pins_doc, ensure_ascii=True, indent=2,
                                    sort_keys=True) + "\n", encoding="utf-8")

    _tar_deterministic(tar_path, out_dir)
    all_files = sorted(p for p in out_dir.rglob("*") if p.is_file())
    file_manifest = [
        {
            "path": p.relative_to(out_dir).as_posix(),
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        }
        for p in all_files
    ]
    result = {
        "harness": EXPECTED_HARNESS,
        "name": EXPECTED_NAME[PHASE_KEYS[0]] + "_package",
        "base_commit": EXPECTED_BASE_COMMIT,
        "source_commit": EXPECTED_SOURCE_COMMIT,
        "phase_names": {key: configs[key]["name"] for key in PHASE_KEYS},
        "bundle_dir": str(out_dir),
        "tar_path": str(tar_path),
        "tar_bytes": tar_path.stat().st_size,
        "tar_sha256": sha256_file(tar_path),
        "pins_path": str(pins_path),
        "pins_sha256": sha256_file(pins_path),
        "pins_count": len(pins_doc["files"]),
        "files": file_manifest,
        "configs": configs_meta,
        "umbrella_sha256_lf": EXPECTED_UMBRELLA_LF_SHA256,
        "umbrella_canonical_sha256": EXPECTED_UMBRELLA_CANONICAL_SHA256,
        "source_manifest_sha256": manifest_sha,
        "arms": arms_info,
        "generated_utc": now_utc(),
    }
    return result


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    default_tmp = Path(os.environ.get(
        "TEMP", os.environ.get("TMP", "C:/Users/biris/AppData/Local/Temp")))
    default_root = default_tmp / "opencode"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", "--bundle-dir", dest="out", default="")
    ap.add_argument("--tar", default="")
    ap.add_argument("--meta-out", default="")
    ap.add_argument("--worktree-root", default=None)
    ap.add_argument("--tokenizer", default=None)
    args = ap.parse_args(argv)
    out_dir = Path(args.out) if args.out else (
        default_root / "modern_ttt_bundle")
    tar_path = Path(args.tar) if args.tar else (
        default_root / "modern_ttt_bundle.tar")
    meta_out = Path(args.meta_out) if args.meta_out else (
        default_root / "modern_ttt_build_meta.json")
    result = build_bundle(
        out_dir, tar_path,
        Path(args.worktree_root) if args.worktree_root else None,
        repo_root,
        Path(args.tokenizer) if args.tokenizer else None,
    )
    meta = {
        "generated_utc": result["generated_utc"],
        "build_result": result,
        "pins_manifest": {
            "path": result["pins_path"],
            "bytes": Path(result["pins_path"]).stat().st_size,
            "sha256": result["pins_sha256"],
            "files": result["files"],
        },
    }
    meta_out.parent.mkdir(parents=True, exist_ok=True)
    meta_out.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "arms"},
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
