"""Build a ready-to-upload, deterministic pod bundle for the pre-registered
depth-mix residual screen + paired confirmation package.

Assembles the frozen umbrella + three phase configs, schema/runner/aggregate/
watch, shared generic validation helper (``arch2_confirmation_schema.py``),
shared tokenizer, and the pinned arm source closure (three arm dirs with
identical source commit 297f6cd4) from this package worktree; the package
branch is based on agent/dev commit 56425114. Writes frozen file pins
(``pins.json``), pod-side ``check_env.py`` / ``status_depth_mix.py`` /
``start_depth_mix.sh`` plus per-phase launcher wrapper scripts, and a
deterministic tar archive whose extraction into the pod workspace
(``/workspace/depthmix``) matches the runner layout:

  arms/<arm>/src/atomzero/...
  arms/<arm>/research/{__init__.py,train_dense_lm.py,eval_pretrain.py,
                      adapter_runtime.py}
  arms/<arm>/{src/atomzero/{gated_deltanet.py,muon.py,ttt_memory.py}}
  data/chat_en_bpe8k.json
  research/depth_mix_config.json (umbrella index)
  research/depth_mix_screen_config.json
  research/depth_mix_confirm_static_vec_config.json
  research/depth_mix_confirm_dynamic_scalar_config.json
  research/depth_mix_{schema,runner,aggregate,watch}.py
  research/arch2_confirmation_schema.py
  check_env.py, status_depth_mix*.py, start_depth_mix*.sh, pins.json

Every pinned file in the bundle is LF-only. Source pins are explicit and
fail-closed: every needed arm source file is copied from the exact LF git
blob at source commit 297f6cd4 and must match both its frozen git blob SHA-1
and LF-normalized SHA-256 from the config's ``source_manifest``; worktree
branch must match, the source commit must be an ancestor of worktree HEAD,
and needed files must be clean. Tar output is deterministic (sorted entries,
normalized metadata, gzip mtime 0; pins.json has no build timestamp), so
rebuilds are byte-identical until any bundled byte changes.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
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
    from research.depth_mix_schema import (
        ALL_ARMS,
        CONFIRM_DYNAMIC_KEY,
        CONFIRM_STATIC_KEY,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SOURCE_COMMIT,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_UMBRELLA_CANONICAL_SHA256,
        EXPECTED_UMBRELLA_LF_SHA256,
        PHASE_KEYS,
        SCREEN_KEY,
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
    from depth_mix_schema import (  # type: ignore
        ALL_ARMS,
        CONFIRM_DYNAMIC_KEY,
        CONFIRM_STATIC_KEY,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_FILE,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SOURCE_COMMIT,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_UMBRELLA_CANONICAL_SHA256,
        EXPECTED_UMBRELLA_LF_SHA256,
        PHASE_KEYS,
        SCREEN_KEY,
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
    "depth_mix_schema.py",
    "depth_mix_runner.py",
    "depth_mix_aggregate.py",
    "depth_mix_watch.py",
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
WORKSPACE = "/workspace/depthmix"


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


CHECK_ENV_TEMPLATE = '''"""Pod-side environment and frozen-pin check for the depth-mix residual package."""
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
WRAPPER_FILES = __WRAPPER_FILES__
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
        bundle / "start_depth_mix.sh",
        bundle / "status_depth_mix.py",
        bundle / "check_env.py",
        bundle / "pins.json",
        bundle / "research" / UMBRELLA_NAME,
    ] + [bundle / name for name in WRAPPER_FILES] \
        + [bundle / "research" / name for name in CONFIG_FILES.values()]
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
        if (cfg.get("source_manifest") or {}).get("commit") != \
                EXPECTED_SOURCE_COMMIT:
            report["errors"].append(f"{cfg_name} source_commit mismatch")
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

STATUS_TEMPLATE = '''"""Print depth-mix residual pod status, inventory and runner tail."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_WORKSPACE = "/workspace/depthmix"
DEFAULT_PHASE = __DEFAULT_PHASE__
DEFAULT_CANDIDATE = __DEFAULT_CANDIDATE__


def phase_key(phase: str, candidate: str) -> str:
    if phase == "screen":
        if candidate:
            raise ValueError("--candidate is only valid with "
                             "--phase confirmation")
        return "screen"
    if phase == "confirmation":
        if candidate not in ("static_vec", "dynamic_scalar"):
            raise ValueError("--phase confirmation requires --candidate "
                             "static_vec|dynamic_scalar")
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=("screen", "confirmation"),
                    default=DEFAULT_PHASE)
    ap.add_argument("--candidate", choices=("static_vec", "dynamic_scalar"),
                    default=DEFAULT_CANDIDATE)
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    args = ap.parse_args()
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
cd /workspace/depthmix
python check_env.py --bundle /workspace/depthmix --pins /workspace/depthmix/pins.json
PHASE="${1:-screen}"
CAND="${2:-}"
if [ "$PHASE" = "screen" ]; then
  if [ -n "$CAND" ]; then
    echo "usage: bash start_depth_mix.sh screen | confirmation <static_vec|dynamic_scalar>"
    exit 2
  fi
  KEY="screen"
  ARGS="--phase screen"
elif [ "$PHASE" = "confirmation" ] && { [ "$CAND" = "static_vec" ] || [ "$CAND" = "dynamic_scalar" ]; }; then
  KEY="confirmation_${CAND}"
  ARGS="--phase confirmation --candidate ${CAND}"
else
  echo "usage: bash start_depth_mix.sh screen | confirmation <static_vec|dynamic_scalar>"
  exit 2
fi
rm -f "runner_${KEY}.out" "driver_${KEY}.pid" "runner_${KEY}.pid"
nohup python research/depth_mix_runner.py ${ARGS} --workspace /workspace/depthmix > "runner_${KEY}.out" 2>&1 &
PID=$!
echo "$PID" > "driver_${KEY}.pid"
echo "$PID" > "runner_${KEY}.pid"
sleep 2
echo "STARTED_PID ${PID} PHASE_KEY ${KEY}"
"""

PHASE_START_SCRIPTS = {
    SCREEN_KEY: "start_depth_mix_screen.sh",
    CONFIRM_STATIC_KEY: "start_depth_mix_confirmation_static_vec.sh",
    CONFIRM_DYNAMIC_KEY: "start_depth_mix_confirmation_dynamic_scalar.sh",
}
PHASE_STATUS_SCRIPTS = {
    SCREEN_KEY: "status_depth_mix_screen.py",
    CONFIRM_STATIC_KEY: "status_depth_mix_confirmation_static_vec.py",
    CONFIRM_DYNAMIC_KEY: "status_depth_mix_confirmation_dynamic_scalar.py",
}
WRAPPER_FILES = [PHASE_START_SCRIPTS[k] for k in PHASE_KEYS] \
    + [PHASE_STATUS_SCRIPTS[k] for k in PHASE_KEYS]


def render_start_phase_script(key: str) -> str:
    if key == SCREEN_KEY:
        key_value, phase_args = "screen", "--phase screen"
    else:
        cand = EXPECTED_CANDIDATE[key]
        key_value = f"confirmation_{cand}"
        phase_args = f"--phase confirmation --candidate {cand}"
    return f"""#!/bin/bash
set -e
cd /workspace/depthmix
python check_env.py --bundle /workspace/depthmix --pins /workspace/depthmix/pins.json
KEY="{key_value}"
ARGS="{phase_args}"
rm -f "runner_${{KEY}}.out" "driver_${{KEY}}.pid" "runner_${{KEY}}.pid"
nohup python research/depth_mix_runner.py ${{ARGS}} --workspace /workspace/depthmix > "runner_${{KEY}}.out" 2>&1 &
PID=$!
echo "$PID" > "driver_${{KEY}}.pid"
echo "$PID" > "runner_${{KEY}}.pid"
sleep 2
echo "STARTED_PID ${{PID}} PHASE_KEY ${{KEY}}"
"""


def render_status_script(default_phase: str,
                         default_candidate: str | None) -> str:
    cand_literal = ("None" if default_candidate is None
                    else json.dumps(default_candidate))
    return (STATUS_TEMPLATE
            .replace("__DEFAULT_PHASE__", json.dumps(default_phase))
            .replace("__DEFAULT_CANDIDATE__", cand_literal))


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


def _lf_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _read_lf(path: Path) -> bytes:
    if not path.is_file():
        raise RuntimeError(f"required source file missing: {path}")
    return _lf_bytes(path.read_bytes())


def _git_bytes(wt: Path, args: list[str]) -> bytes:
    res = subprocess.run(["git", "-C", str(wt), *args],
                         capture_output=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed in {wt}: "
            f"{res.stderr.decode('utf-8', errors='replace').strip()}")
    return res.stdout


def build_bundle(out_dir: Path, tar_path: Path,
                 worktree_root: Path | None, repo_root: Path,
                 tokenizer_path: Path | None) -> dict:
    configs, raw_bytes, umbrella = load_all_configs(repo_root)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    pins: list[dict] = []
    arms_info: dict[str, dict] = {}
    configs_meta: dict[str, dict] = {}

    def copy_bytes(data: bytes, rel_dest: str, source_desc: str,
                   expected_commit: str | None = None,
                   extra: dict | None = None) -> None:
        if b"\r\n" in data:
            raise RuntimeError(f"refusing CRLF bytes for pinned file {rel_dest}")
        dest = out_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        rec = {
            "path": rel_dest,
            "bytes": len(data),
            "sha256": sha256_bytes(data),
            "source": source_desc,
            "source_commit": expected_commit,
        }
        if extra:
            rec.update(extra)
        pins.append(rec)

    # Frozen configs (LF-normalized, verified against schema hashes).
    for key in PHASE_KEYS:
        fname = EXPECTED_CONFIG_FILE[key]
        src = repo_root / "research" / fname
        raw = _read_lf(src)
        if lf_normalized_sha256(raw) != EXPECTED_CONFIG_LF_SHA256[key]:
            raise RuntimeError(f"config {fname} LF sha256 mismatch")
        cfg = configs[key]
        if config_canonical_sha256(cfg) != \
                EXPECTED_CONFIG_CANONICAL_SHA256[key]:
            raise RuntimeError(f"config {fname} canonical sha256 mismatch")
        copy_bytes(raw, f"research/{fname}",
                   f"frozen config {src.as_posix()}")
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
    umbrella_sys_path = repo_root / "research" / UMBRELLA_CONFIG_FILE
    raw_u = _read_lf(umbrella_sys_path)
    if lf_normalized_sha256(raw_u) != EXPECTED_UMBRELLA_LF_SHA256:
        raise RuntimeError("umbrella LF sha256 mismatch")
    if config_canonical_sha256(umbrella) != \
            EXPECTED_UMBRELLA_CANONICAL_SHA256:
        raise RuntimeError("umbrella canonical sha256 mismatch")
    copy_bytes(raw_u, f"research/{UMBRELLA_CONFIG_FILE}",
               f"umbrella config {umbrella_sys_path.as_posix()}")
    for name in HARNESS_FILES:
        src = repo_root / "research" / name
        copy_bytes(_read_lf(src), f"research/{name}",
                   f"harness {src.as_posix()}")
    tok_src = resolve_tokenizer(repo_root, tokenizer_path)
    copy_bytes(_read_lf(tok_src), "data/chat_en_bpe8k.json",
               "shared tokenizer")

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
            blob = _git_bytes(wt_path, ["cat-file", "blob",
                                        f"{commit}:{rel}"])
            if b"\r\n" in blob:
                raise RuntimeError(
                    f"arm {arm_name} file {rel} blob contains CRLF")
            lf_sha = lf_normalized_sha256(blob)
            if lf_sha != manifest_pin.get("sha256_lf"):
                raise RuntimeError(
                    f"arm {arm_name} file {rel} LF sha256 {lf_sha} != "
                    f"frozen source_manifest sha256_lf "
                    f"{manifest_pin.get('sha256_lf')!r}")
            worktree_lf_sha = lf_normalized_sha256(src.read_bytes())
            if worktree_lf_sha != manifest_pin.get("sha256_lf"):
                raise RuntimeError(
                    f"arm {arm_name} worktree file {rel} LF sha256 "
                    f"{worktree_lf_sha} != frozen sha256_lf")
            copy_bytes(
                blob, f"arms/{arm_name}/{rel}",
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
        .replace("__WRAPPER_FILES__", json.dumps(WRAPPER_FILES))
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
        "status_depth_mix.py": render_status_script("screen", None),
        "start_depth_mix.sh": START_SH_TEMPLATE,
    }
    for key in PHASE_KEYS:
        templates[PHASE_STATUS_SCRIPTS[key]] = render_status_script(
            EXPECTED_PHASE[key], EXPECTED_CANDIDATE[key])
        templates[PHASE_START_SCRIPTS[key]] = render_start_phase_script(key)
    for name, content in templates.items():
        data = content.encode("utf-8").replace(b"\r\n", b"\n")
        dest = out_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        pins.append({
            "path": name,
            "bytes": len(data),
            "sha256": sha256_bytes(data),
            "source": "generated by build_depth_mix_bundle.py",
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
    pins_path.write_bytes((json.dumps(pins_doc, ensure_ascii=True, indent=2,
                                      sort_keys=True) + "\n").encode("utf-8"))

    # Every pinned file in the bundle must be LF-only.
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and b"\r\n" in p.read_bytes():
            raise RuntimeError(f"bundle file contains CRLF: {p}")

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


def verify_tar(tar_path: Path, sha256_out: Path | None = None,
               meta_out: Path | None = None) -> dict:
    """Independently verify a built bundle tar without relying on git."""
    import re
    problems: list[str] = []
    if not tar_path.is_file():
        return {"ok": False, "problems": [f"tar not found: {tar_path}"]}
    tar_sha = sha256_file(tar_path)
    tar_bytes = tar_path.stat().st_size
    files: dict[str, bytes] = {}
    names: list[str] = []
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            for member in tf.getmembers():
                name = member.name
                if not member.isreg():
                    problems.append(f"non-regular tar entry {name!r}")
                    continue
                parts = [p for p in name.split("/") if p not in ("", ".")]
                if (not parts or name.startswith(("/", "\\"))
                        or any(p == ".." or ":" in p for p in parts)):
                    problems.append(f"unsafe tar entry {name!r}")
                    continue
                fh = tf.extractfile(member)
                if fh is None:
                    problems.append(f"cannot read tar entry {name!r}")
                    continue
                files[name] = fh.read()
                names.append(name)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "problems": [f"cannot read tar: {exc!r}"],
                "tar_sha256": tar_sha, "tar_bytes": tar_bytes}
    if names != sorted(names):
        problems.append("tar entries are not sorted deterministically")
    if len(names) != len(set(names)):
        problems.append("tar contains duplicate entry names")
    for name, data in files.items():
        if b"\r\n" in data:
            problems.append(f"CRLF bytes in tar entry: {name}")
    if "pins.json" not in files:
        problems.append("tar missing pins.json")
        return {"ok": False, "problems": problems,
                "tar_sha256": tar_sha, "tar_bytes": tar_bytes}
    try:
        pins = json.loads(files["pins.json"].decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "problems": problems + [f"bad pins.json: {exc!r}"],
                "tar_sha256": tar_sha, "tar_bytes": tar_bytes}
    if pins.get("base_commit") != EXPECTED_BASE_COMMIT:
        problems.append("pins base_commit mismatch")
    if pins.get("source_commit") != EXPECTED_SOURCE_COMMIT:
        problems.append("pins source_commit mismatch")
    if pins.get("harness") != EXPECTED_HARNESS:
        problems.append("pins harness mismatch")
    pinned = pins.get("files") if isinstance(pins, dict) else None
    if not isinstance(pinned, list) or not pinned:
        problems.append("pins.json has no files list")
        pinned = []
    pinned_paths = set()
    for item in pinned:
        if not isinstance(item, dict):
            problems.append("malformed pins entry")
            continue
        rel = item.get("path")
        if not isinstance(rel, str) or rel not in files:
            problems.append(f"pinned file missing from tar: {rel!r}")
            continue
        pinned_paths.add(rel)
        data = files[rel]
        if len(data) != int(item.get("bytes", -1)):
            problems.append(f"pinned bytes mismatch in tar: {rel}")
        if hashlib.sha256(data).hexdigest() != item.get("sha256"):
            problems.append(f"pinned sha256 mismatch in tar: {rel}")
    unpinned = sorted(set(files) - pinned_paths - {"pins.json"})
    if unpinned:
        problems.append(f"unpinned extra files in tar: {unpinned}")
    expected_cfg_paths = {
        f"research/{EXPECTED_CONFIG_FILE[key]}" for key in PHASE_KEYS}
    expected_cfg_paths.add(f"research/{UMBRELLA_CONFIG_FILE}")
    for rel in sorted(expected_cfg_paths):
        if rel not in files:
            problems.append(f"missing frozen config in tar: {rel}")
    for key in PHASE_KEYS:
        rel = f"research/{EXPECTED_CONFIG_FILE[key]}"
        if rel in files:
            if lf_normalized_sha256(files[rel]) != \
                    EXPECTED_CONFIG_LF_SHA256[key]:
                problems.append(f"config LF sha mismatch in tar: {rel}")
            try:
                cfg = json.loads(files[rel].decode("utf-8"))
                if config_canonical_sha256(cfg) != \
                        EXPECTED_CONFIG_CANONICAL_SHA256[key]:
                    problems.append(f"config canonical sha mismatch in tar: {rel}")
            except Exception as exc:  # noqa: BLE001
                problems.append(f"bad config JSON in tar {rel}: {exc!r}")
    urel = f"research/{UMBRELLA_CONFIG_FILE}"
    if urel in files:
        if lf_normalized_sha256(files[urel]) != \
                EXPECTED_UMBRELLA_LF_SHA256:
            problems.append("umbrella LF sha mismatch in tar")
        try:
            u = json.loads(files[urel].decode("utf-8"))
            if config_canonical_sha256(u) != \
                    EXPECTED_UMBRELLA_CANONICAL_SHA256:
                problems.append("umbrella canonical sha mismatch in tar")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"bad umbrella JSON in tar: {exc!r}")
    for name in WRAPPER_FILES + ["start_depth_mix.sh", "status_depth_mix.py",
                                 "check_env.py"]:
        if name not in files:
            problems.append(f"missing generated helper in tar: {name}")
    expected_tar_sha = None
    if sha256_out is not None:
        if not sha256_out.is_file():
            problems.append(f"sha256 record missing: {sha256_out}")
        else:
            txt = sha256_out.read_text(encoding="utf-8")
            m = re.search(r"sha256=([0-9a-f]{64})", txt)
            if not m:
                problems.append("sha256 record missing sha256=...")
            else:
                expected_tar_sha = m.group(1)
                if expected_tar_sha != tar_sha:
                    problems.append(
                        f"tar sha256 {tar_sha} != record {expected_tar_sha}")
    if meta_out is not None and meta_out.is_file():
        try:
            meta = json.loads(meta_out.read_text(encoding="utf-8"))
            meta_sha = (meta.get("build_result") or {}).get("tar_sha256")
            if meta_sha and meta_sha != tar_sha:
                problems.append(
                    f"tar sha256 {tar_sha} != meta {meta_sha}")
            expected_tar_sha = expected_tar_sha or meta_sha
        except Exception as exc:  # noqa: BLE001
            problems.append(f"cannot parse meta_out: {exc!r}")
    return {
        "ok": not problems,
        "problems": problems,
        "tar_path": str(tar_path),
        "tar_bytes": tar_bytes,
        "tar_sha256": tar_sha,
        "expected_tar_sha256": expected_tar_sha,
        "file_count": len(files),
        "pins_count": len(pinned),
    }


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
    ap.add_argument("--sha256-out", default="")
    ap.add_argument("--verify-tar", default="",
                    help="independently verify a built tar and exit")
    args = ap.parse_args(argv)
    if args.verify_tar:
        rep = verify_tar(
            Path(args.verify_tar),
            Path(args.sha256_out) if args.sha256_out else None,
            Path(args.meta_out) if args.meta_out else None)
        print(json.dumps(rep, indent=2, sort_keys=True))
        return 0 if rep["ok"] else 1
    out_dir = Path(args.out) if args.out else (
        default_root / "depth_mix_bundle")
    tar_path = Path(args.tar) if args.tar else (
        default_root / "depth_mix_bundle.tar")
    meta_out = Path(args.meta_out) if args.meta_out else (
        default_root / "depth_mix_build_meta.json")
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
                        encoding="utf-8", newline="\n")
    if args.sha256_out:
        sha_out = Path(args.sha256_out)
        sha_out.parent.mkdir(parents=True, exist_ok=True)
        sha_out.write_text(
            f"file={tar_path.name}\nbytes={result['tar_bytes']}\n"
            f"sha256={result['tar_sha256']}\n",
            encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k != "arms"},
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
