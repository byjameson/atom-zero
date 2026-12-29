"""Build a ready-to-upload, deterministic pod bundle for the pre-registered
4-seed paired depth/width capacity-reallocation screen on the Modern block +
Muon backbone.

Assembles the frozen screen config, pod runner/schema/aggregate/watch, shared
tokenizer, and the pinned source closure for all three arms
(modern_muon_8l768_control, modern_muon_12l640, modern_muon_6l896) from their
pinned worktree at base commit 93e12a83. Writes frozen file pins, pod-side
``check_env.py`` / ``status_depthwidth.py`` / ``start_depthwidth.sh`` /
``start.sh``, a deterministic tar archive whose extraction into the pod
workspace (``/workspace/depthwidth``) matches the runner layout:

  arms/<arm>/src/atomzero/...       (for all three arms)
  arms/<arm>/research/{__init__.py,train_dense_lm.py,eval_pretrain.py,adapter_runtime.py}
  arms/<arm>/{src/atomzero/gated_deltanet.py,src/atomzero/muon.py,src/atomzero/ttt_memory.py}
  data/chat_en_bpe8k.json
  research/depth_width_screen_{config.json,runner.py,schema.py,aggregate.py,watch.py}
  check_env.py, status_depthwidth.py, start_depthwidth.sh, start.sh,
  pins.json

Also writes a SHA-256/size manifest (default
``$TEMP/opencode/depth_width_bundle_sha256.txt``) listing the tar hash, tar
size and every tar member's SHA-256/size. ``--verify-tar`` verifies a tar plus
manifest without consulting git or worktree HEAD (pins and manifest cover
bundled bytes only); volatile worktree metadata stays outside the tar and in
the separate build-meta JSON. No multi-GB corpora are copied; the pod runner
downloads the shared 1 GB shard once by HTTP Range and verifies its pinned
SHA-256. Source pins are explicit and fail-closed: every needed source file
must match both its frozen git blob SHA-1 and LF-normalized SHA-256 from the
config's ``source_manifest`` at the pinned base commit; worktree branch must
match, the pinned commit must be an ancestor of worktree HEAD, and needed files
must be clean. Tar output is deterministic (sorted entries, normalized
metadata, gzip mtime 0; pins.json has no build timestamp or HEAD state).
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
    from research.depth_width_screen_schema import (
        EXPECTED_BASE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        config_canonical_sha256,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        source_manifest_sha256,
        validate_config,
    )
except ImportError:  # pragma: no cover - direct script execution
    from depth_width_screen_schema import (  # type: ignore
        EXPECTED_BASE_COMMIT,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        config_canonical_sha256,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        source_manifest_sha256,
        validate_config,
    )

CONFIG_NAME = "depth_width_screen_config.json"
RUNNER_NAME = "depth_width_screen_runner.py"
SCHEMA_NAME = "depth_width_screen_schema.py"
AGGREGATE_NAME = "depth_width_screen_aggregate.py"
WATCH_NAME = "depth_width_screen_watch.py"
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


CHECK_ENV_TEMPLATE = '''"""Pod-side environment and frozen-pin check for the depth/width screen."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path

CONFIG_NAME = "__CONFIG_NAME__"
EXPECTED_HARNESS = "__HARNESS__"
EXPECTED_NAME = "__NAME__"
EXPECTED_SEEDS = __SEEDS__
EXPECTED_CONFIG_LF_SHA256 = "__CONFIG_LF_SHA256__"
EXPECTED_CONFIG_CANONICAL_SHA256 = "__CONFIG_CANONICAL_SHA256__"
EXPECTED_SOURCE_MANIFEST_SHA256 = "__SOURCE_MANIFEST_SHA256__"
EXPECTED_COMMIT = "__BASE_COMMIT__"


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
    ap.add_argument("--skip-torch", action="store_true",
                    help="local CPU bundle-manifest preflight only; skips "
                         "the slow torch import; pod start never passes it")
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

    required = [
        bundle / "research" / CONFIG_NAME,
        bundle / "research" / "__RUNNER_NAME__",
        bundle / "research" / "__SCHEMA_NAME__",
        bundle / "research" / "__AGGREGATE_NAME__",
        bundle / "research" / "__WATCH_NAME__",
        bundle / "data" / "chat_en_bpe8k.json",
        bundle / "start_depthwidth.sh",
        bundle / "start.sh",
        bundle / "status_depthwidth.py",
        bundle / "check_env.py",
    ]
    for path in required:
        if not path.is_file():
            report["errors"].append(f"missing required file: {path}")
    try:
        cfg = json.loads((bundle / "research" / CONFIG_NAME)
                         .read_text(encoding="utf-8"))
        cfg_arms = list((cfg.get("arms") or {}).keys())
    except Exception as exc:  # noqa: BLE001
        cfg_arms = []
        cfg = {}
        report["errors"].append(f"cannot parse config: {exc!r}")
    if pins.get("arms") != cfg_arms:
        report["errors"].append(
            f"pins arms {pins.get('arms')!r} != config arms {cfg_arms!r}")
    if pins.get("harness") != cfg.get("harness") \\
            or cfg.get("harness") != EXPECTED_HARNESS:
        report["errors"].append(
            f"harness mismatch pins={pins.get('harness')!r} "
            f"cfg={cfg.get('harness')!r} expected={EXPECTED_HARNESS!r}")
    if pins.get("name") != cfg.get("name") or cfg.get("name") != EXPECTED_NAME:
        report["errors"].append(
            f"name mismatch pins={pins.get('name')!r} cfg={cfg.get('name')!r}")
    if pins.get("seeds") != cfg.get("seeds") \\
            or cfg.get("seeds") != EXPECTED_SEEDS:
        report["errors"].append(
            f"seeds mismatch pins={pins.get('seeds')!r} "
            f"cfg={cfg.get('seeds')!r}")
    cfg_path = bundle / "research" / CONFIG_NAME
    cfg_sha = None
    if cfg_path.is_file():
        cfg_sha = sha256_file(cfg_path)
        if pins.get("config_sha256") != cfg_sha:
            report["errors"].append(
                f"config sha256 {cfg_sha} != pinned {pins.get('config_sha256')}")
        lf_sha = lf_sha256(cfg_path)
        canon_sha = canonical_sha256(cfg) if cfg else None
        manifest_sha = (canonical_sha256(cfg.get("source_manifest"))
                        if cfg else None)
        if lf_sha != EXPECTED_CONFIG_LF_SHA256 \\
                or pins.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
            report["errors"].append(
                f"config LF sha256 {lf_sha} != {EXPECTED_CONFIG_LF_SHA256}")
        if canon_sha != EXPECTED_CONFIG_CANONICAL_SHA256 \\
                or pins.get("config_canonical_sha256") != \\
                EXPECTED_CONFIG_CANONICAL_SHA256:
            report["errors"].append(
                f"config canonical sha256 {canon_sha} != "
                f"{EXPECTED_CONFIG_CANONICAL_SHA256}")
        if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256 \\
                or pins.get("source_manifest_sha256") != \\
                EXPECTED_SOURCE_MANIFEST_SHA256:
            report["errors"].append(
                f"source manifest sha256 {manifest_sha} != "
                f"{EXPECTED_SOURCE_MANIFEST_SHA256}")
        if cfg.get("base_commit") != EXPECTED_COMMIT:
            report["errors"].append(
                f"config base_commit {cfg.get('base_commit')!r} != "
                f"{EXPECTED_COMMIT!r}")
    report["config_sha256"] = cfg_sha
    report["config_sha256_lf"] = (lf_sha256(cfg_path)
                                  if cfg_path.is_file() else None)
    report["config_canonical_sha256"] = (canonical_sha256(cfg)
                                         if cfg else None)
    report["source_manifest_sha256"] = (
        canonical_sha256(cfg.get("source_manifest")) if cfg else None)
    report["harness"] = cfg.get("harness")
    report["name"] = cfg.get("name")
    report["seeds"] = cfg.get("seeds")
    report["arms"] = cfg_arms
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
    if args.skip_torch:
        report["torch"] = None
        report["torch_skipped"] = True
    else:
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

STATUS_TEMPLATE = '''"""Print depth/width screen pod status, runner tail, inventory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_WORKSPACE = "__WORKSPACE__"


def tail(path: Path, n: int = 30) -> list[str]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-n:]


def pid_alive(pid_file: Path) -> bool:
    import os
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
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    args = ap.parse_args()
    ws = Path(args.workspace)
    status = None
    try:
        status = json.loads((ws / "status.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        status = {"_error": repr(exc)}
    artifacts = {}
    art = ws / "artifacts"
    if art.is_dir():
        for child in sorted(art.iterdir()):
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
    summary_path = art / "pod_summary.json"
    if summary_path.is_file():
        try:
            pod_summary = json.loads(
                summary_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            pod_summary = {"_error": repr(exc)}
    marker_path = art / "validated_complete.json"
    marker = {"present": marker_path.is_file(), "content": None}
    if marker_path.is_file():
        try:
            marker["content"] = json.loads(
                marker_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            marker["error"] = repr(exc)
    out = {
        "workspace": str(ws),
        "driver_alive": pid_alive(ws / "driver.pid"),
        "status": status,
        "completed_runs": (
            status.get("completed_runs") if isinstance(status, dict) else None),
        "failed": status.get("failed") if isinstance(status, dict) else None,
        "runs": artifacts,
        "artifacts": artifacts,
        "pod_summary": pod_summary,
        "validated_complete": marker,
        "runner_out_tail": tail(ws / "runner.out"),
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
cd __WORKSPACE__
python check_env.py --bundle __WORKSPACE__ --pins __WORKSPACE__/pins.json
rm -f runner.out driver.pid runner.pid
nohup python research/depth_width_screen_runner.py --config research/__CONFIG_NAME__ --workspace __WORKSPACE__ > runner.out 2>&1 &
echo $! > driver.pid
echo $! > runner.pid
sleep 2
echo "STARTED_PID $(cat driver.pid)"
"""
START_WRAPPER_TEMPLATE = """#!/bin/bash
set -e
exec bash "$(dirname "$0")/start_depthwidth.sh" "$@"
"""


def _tar_deterministic(tar_path: Path, root: Path) -> None:
    """Write a deterministic gzip tar of all files under root (sorted)."""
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


def build_bundle(config_path: Path, out_dir: Path, tar_path: Path,
                 worktree_root: Path | None, repo_root: Path,
                 tokenizer_path: Path | None,
                 manifest_path: Path | None = None) -> dict:
    raw_cfg_bytes = config_path.read_bytes() if config_path.is_file() else b""
    cfg, cfg_err = load_config_file(config_path)
    if cfg_err or cfg is None:
        raise RuntimeError(cfg_err or f"cannot load config {config_path}")
    cfg_problems = validate_config(cfg)
    cfg_problems.extend(
        p for p in frozen_config_problems(cfg, raw_cfg_bytes)
        if p not in cfg_problems)
    if cfg_problems:
        raise RuntimeError(
            "config failed pre-registered validation: " + "; ".join(cfg_problems))
    if config_path.name != CONFIG_NAME:
        raise RuntimeError(
            f"config filename {config_path.name!r} != expected {CONFIG_NAME!r}")
    workspace = cfg["runner"]["workspace"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    pins: list[dict] = []
    arms_info: dict[str, dict] = {}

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

    # Shared harness files from this confirmation branch.
    copy_file(config_path, f"research/{CONFIG_NAME}",
              f"confirmation config {config_path.as_posix()}")
    harness_sources = [
        (RUNNER_NAME, "confirmation runner"),
        (SCHEMA_NAME, "confirmation schema"),
        (AGGREGATE_NAME, "confirmation aggregate"),
        (WATCH_NAME, "confirmation watcher"),
    ]
    for name, desc in harness_sources:
        src = repo_root / "research" / name
        copy_file(src, f"research/{name}", f"{desc} {src.as_posix()}")
    tok_src = resolve_tokenizer(repo_root, tokenizer_path)
    copy_file(tok_src, "data/chat_en_bpe8k.json", "shared tokenizer")

    source_manifest = cfg.get("source_manifest")
    if not isinstance(source_manifest, dict):
        raise RuntimeError("config source_manifest missing")
    manifest_commit = str(source_manifest.get("commit", ""))
    if manifest_commit != EXPECTED_BASE_COMMIT:
        raise RuntimeError(
            f"source_manifest commit {manifest_commit!r} != "
            f"{EXPECTED_BASE_COMMIT!r}")
    manifest_files = source_manifest.get("files", {})
    manifest_arm_files = source_manifest.get("arm_files", {})

    # Arm trees from read-only worktrees with explicit commit/blob pins.
    # Git checks are cached per unique (worktree, commit, branch, needed files)
    # because all four arms share identical pinned source files; file bytes/
    # blob/LF hashes are still verified per arm fail-closed.
    source_check_cache: dict[tuple, dict] = {}
    git_blob_sha1 = (lambda data: hashlib.sha1(
        f"blob {len(data)}\0".encode("ascii") + data).hexdigest())
    for arm_name, arm in cfg["arms"].items():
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
        needed = arm_needed_files(arm_name, arm)
        expected_arm_files = manifest_arm_files.get(arm_name)
        if needed != expected_arm_files:
            raise RuntimeError(
                f"arm {arm_name} needed files {needed!r} != frozen "
                f"source_manifest arm_files {expected_arm_files!r}")
        cache_key = (str(wt_path.resolve()), commit, branch, tuple(needed))
        cached = source_check_cache.get(cache_key)
        if cached is None:
            try:
                git_out(wt_path, ["cat-file", "-e", f"{commit}^{{commit}}"])
            except RuntimeError as exc:
                raise RuntimeError(
                    f"arm {arm_name} pinned commit {commit} not found in "
                    f"{wt_path}: {exc}") from exc
            head = git_out(wt_path, ["rev-parse", "HEAD"])
            current_branch = git_out(
                wt_path, ["rev-parse", "--abbrev-ref", "HEAD"])
            if branch and current_branch != branch:
                raise RuntimeError(
                    f"arm {arm_name} branch {current_branch!r} != config "
                    f"{branch!r}")
            try:
                git_out(wt_path, ["merge-base", "--is-ancestor", commit,
                                  head])
            except RuntimeError as exc:
                raise RuntimeError(
                    f"arm {arm_name} pinned commit {commit} is not an "
                    f"ancestor of worktree HEAD {head}") from exc
            needed_dirty = git_out(
                wt_path, ["status", "--porcelain", "--", *needed])
            if needed_dirty:
                raise RuntimeError(
                    f"arm {arm_name} needed files dirty in {wt_path}: "
                    f"{needed_dirty!r}")
            worktree_dirty = bool(git_out(
                wt_path, ["status", "--porcelain"]))
            ls_tree = git_out(
                wt_path, ["ls-tree", "-r", commit, "--", *needed])
            commit_blobs: dict[str, str] = {}
            for line in ls_tree.splitlines():
                meta, sep, rel = line.partition("\t")
                parts = meta.split()
                if not sep or len(parts) != 3 or parts[1] != "blob":
                    raise RuntimeError(
                        f"arm {arm_name} unexpected ls-tree line {line!r}")
                commit_blobs[rel] = parts[2]
            cached = {
                "head": head, "current_branch": current_branch,
                "worktree_dirty": worktree_dirty,
                "commit_blobs": commit_blobs,
            }
            source_check_cache[cache_key] = cached
        head = cached["head"]
        current_branch = cached["current_branch"]
        worktree_dirty = cached["worktree_dirty"]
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
            expected_blob = cached["commit_blobs"].get(rel)
            if not isinstance(expected_blob, str) or not expected_blob:
                raise RuntimeError(
                    f"arm {arm_name} file {rel} missing from commit "
                    f"{commit}")
            raw_data = src.read_bytes()
            lf_data = raw_data.replace(b"\r\n", b"\n")
            actual_blob = git_blob_sha1(lf_data)
            if actual_blob != expected_blob:
                raise RuntimeError(
                    f"arm {arm_name} file {rel} blob {actual_blob} != "
                    f"{commit}:{rel} blob {expected_blob}")
            if expected_blob != manifest_pin.get("blob_sha1"):
                raise RuntimeError(
                    f"arm {arm_name} file {rel} git blob {expected_blob} != "
                    f"frozen source_manifest blob "
                    f"{manifest_pin.get('blob_sha1')!r}")
            lf_sha = lf_normalized_sha256(raw_data)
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

    # Generated pod-side helpers.
    start_content = (START_SH_TEMPLATE
                     .replace("__CONFIG_NAME__", CONFIG_NAME)
                     .replace("__WORKSPACE__", workspace))
    templates = {
        "check_env.py": CHECK_ENV_TEMPLATE
        .replace("__CONFIG_NAME__", CONFIG_NAME)
        .replace("__RUNNER_NAME__", RUNNER_NAME)
        .replace("__SCHEMA_NAME__", SCHEMA_NAME)
        .replace("__AGGREGATE_NAME__", AGGREGATE_NAME)
        .replace("__WATCH_NAME__", WATCH_NAME)
        .replace("__HARNESS__", EXPECTED_HARNESS)
        .replace("__NAME__", EXPECTED_NAME)
        .replace("__SEEDS__", json.dumps(list(EXPECTED_SEEDS)))
        .replace("__CONFIG_LF_SHA256__", EXPECTED_CONFIG_LF_SHA256)
        .replace("__CONFIG_CANONICAL_SHA256__",
                 EXPECTED_CONFIG_CANONICAL_SHA256)
        .replace("__SOURCE_MANIFEST_SHA256__",
                 EXPECTED_SOURCE_MANIFEST_SHA256)
        .replace("__BASE_COMMIT__", EXPECTED_BASE_COMMIT),
        "status_depthwidth.py": STATUS_TEMPLATE.replace(
            "__WORKSPACE__", workspace),
        "start_depthwidth.sh": start_content,
        "start.sh": START_WRAPPER_TEMPLATE,
    }
    for name, content in templates.items():
        dest = out_dir / name
        dest.write_text(content, encoding="utf-8", newline="\n")
        pins.append({
            "path": name,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": "generated by build_depth_width_screen_bundle.py",
            "source_commit": None,
        })

    config_sha = sha256_file(out_dir / "research" / CONFIG_NAME)
    config_sha_lf = lf_normalized_sha256(
        (out_dir / "research" / CONFIG_NAME).read_bytes())
    if config_sha_lf != EXPECTED_CONFIG_LF_SHA256:
        raise RuntimeError("copied config LF sha256 mismatch")
    config_sha_canon = config_canonical_sha256(cfg)
    if config_sha_canon != EXPECTED_CONFIG_CANONICAL_SHA256:
        raise RuntimeError("config canonical sha256 mismatch")
    manifest_sha = source_manifest_sha256(cfg["source_manifest"])
    if manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise RuntimeError("source manifest sha256 mismatch")
    # Keep pins.json deterministic and independent of worktree HEAD/dirty
    # state (worktree_head/head_equals_pinned_commit/worktree_dirty stay in
    # build metadata only, outside the tar).
    volatile_keys = ("worktree_head", "head_equals_pinned_commit",
                     "worktree_dirty")
    pins_arm_info = {
        arm_name: {k: v for k, v in info.items() if k not in volatile_keys}
        for arm_name, info in arms_info.items()
    }
    pins_doc = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": cfg.get("round"),
        "name": cfg.get("name"),
        "seeds": list(cfg.get("seeds", [])),
        "created_utc": cfg.get("created_utc"),
        "base_commit": EXPECTED_BASE_COMMIT,
        "config_sha256": config_sha,
        "config_sha256_lf": config_sha_lf,
        "config_canonical_sha256": config_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "arms": list(cfg["arms"].keys()),
        "arm_metadata": pins_arm_info,
        "capacity_match": cfg.get("capacity_match"),
        "files": sorted(pins, key=lambda x: x["path"]),
    }
    pins_path = out_dir / "pins.json"
    pins_path.write_text(json.dumps(pins_doc, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")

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
    tar_bytes = tar_path.stat().st_size
    tar_sha = sha256_file(tar_path)
    if manifest_path is None:
        manifest_path = tar_path.with_name(tar_path.stem + "_sha256.txt")
    manifest_lines = [
        "# depth_width_screen bundle sha256/size manifest",
        f"harness={EXPECTED_HARNESS}",
        f"round={cfg.get('round')}",
        f"name={cfg.get('name')}",
        f"base_commit={EXPECTED_BASE_COMMIT}",
        f"config_sha256={config_sha}",
        f"config_sha256_lf={config_sha_lf}",
        f"config_canonical_sha256={config_sha_canon}",
        f"source_manifest_sha256={manifest_sha}",
        f"pins_sha256={sha256_file(pins_path)}",
        f"pins_count={len(pins_doc['files'])}",
        f"tar_path={tar_path.as_posix()}",
        f"tar_bytes={tar_bytes}",
        f"tar_sha256={tar_sha}",
        f"file_count={len(file_manifest)}",
        "# sha256  bytes  path (tar members, sorted; verification is independent of git worktree HEAD)",
    ]
    for entry in file_manifest:
        manifest_lines.append(
            f"{entry['sha256']}  {entry['bytes']}  {entry['path']}")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text("\n".join(manifest_lines) + "\n",
                             encoding="utf-8", newline="\n")
    result = {
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name"),
        "seeds": list(cfg.get("seeds", [])),
        "round": cfg.get("round"),
        "base_commit": EXPECTED_BASE_COMMIT,
        "bundle_dir": str(out_dir),
        "tar_path": str(tar_path),
        "tar_bytes": tar_bytes,
        "tar_sha256": tar_sha,
        "sha256_manifest_path": str(manifest_path),
        "sha256_manifest_sha256": sha256_file(manifest_path),
        "pins_path": str(pins_path),
        "pins_sha256": sha256_file(pins_path),
        "pins_count": len(pins_doc["files"]),
        "files": file_manifest,
        "config_sha256": config_sha,
        "config_sha256_lf": config_sha_lf,
        "config_canonical_sha256": config_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "arms": arms_info,
        "generated_utc": now_utc(),
    }
    return result


def verify_tar_manifest(tar_path: str | Path,
                        manifest_path: str | Path) -> list[str]:
    """Verify a bundle tar + SHA-256/size manifest without git/worktree HEAD.

    Reads only the manifest text and the tar file: checks tar size/SHA-256 and
    every regular tar member's path/bytes/SHA-256 against the manifest.
    """
    import re as _re
    problems: list[str] = []
    tar_path = Path(tar_path)
    manifest_path = Path(manifest_path)
    if not manifest_path.is_file():
        return [f"manifest missing: {manifest_path}"]
    if not tar_path.is_file():
        return [f"tar missing: {tar_path}"]
    meta: dict[str, str] = {}
    entries: dict[str, tuple[str, int]] = {}
    file_re = _re.compile(r"^([0-9a-f]{64})\s+(\d+)\s+(.+)$")
    try:
        lines = manifest_path.read_text(encoding="utf-8").splitlines()
    except Exception as exc:  # noqa: BLE001
        return [f"cannot read manifest: {exc!r}"]
    for line in lines:
        if not line.strip() or line.startswith("#"):
            continue
        if "=" in line and not file_re.match(line):
            key, value = line.split("=", 1)
            meta[key.strip()] = value.strip()
            continue
        m = file_re.match(line)
        if not m:
            problems.append(f"malformed manifest line: {line[:120]!r}")
            continue
        sha, size_s, rel = m.groups()
        entries[rel] = (sha, int(size_s))
    for key in ("harness", "round", "name", "base_commit", "config_sha256",
                "config_sha256_lf", "config_canonical_sha256",
                "source_manifest_sha256", "pins_sha256", "pins_count",
                "tar_bytes", "tar_sha256", "file_count"):
        if key not in meta:
            problems.append(f"manifest missing header key {key}")
    if meta.get("harness") != EXPECTED_HARNESS:
        problems.append(
            f"manifest harness={meta.get('harness')!r} expected "
            f"{EXPECTED_HARNESS!r}")
    if meta.get("name") != EXPECTED_NAME:
        problems.append(f"manifest name={meta.get('name')!r} mismatch")
    if meta.get("config_sha256_lf") != EXPECTED_CONFIG_LF_SHA256:
        problems.append("manifest config_sha256_lf mismatch")
    if meta.get("config_canonical_sha256") != (
            EXPECTED_CONFIG_CANONICAL_SHA256):
        problems.append("manifest config_canonical_sha256 mismatch")
    if meta.get("source_manifest_sha256") != (
            EXPECTED_SOURCE_MANIFEST_SHA256):
        problems.append("manifest source_manifest_sha256 mismatch")
    actual_size = tar_path.stat().st_size
    actual_sha = sha256_file(tar_path)
    if meta.get("tar_bytes") and str(actual_size) != meta.get("tar_bytes"):
        problems.append(
            f"tar bytes {actual_size} != manifest {meta.get('tar_bytes')}")
    if meta.get("tar_sha256") and actual_sha != meta.get("tar_sha256"):
        problems.append(
            f"tar sha256 {actual_sha} != manifest {meta.get('tar_sha256')}")
    if meta.get("file_count") and str(len(entries)) != meta.get("file_count"):
        problems.append(
            f"manifest file_count={meta.get('file_count')} != entries "
            f"{len(entries)}")
    if meta.get("pins_count") and str(len(entries) - 1) != meta.get(
            "pins_count"):
        problems.append("manifest pins_count inconsistent with file entries")
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            members = tf.getmembers()
            seen: dict[str, tuple[int, str]] = {}
            for member in members:
                name = member.name
                if member.issym() or member.islnk() or member.isdev() \
                        or not member.isreg():
                    problems.append(
                        f"tar member {name!r} is not a regular file")
                    continue
                if name.startswith(("/", "\\")) or ".." in Path(name).parts:
                    problems.append(f"unsafe tar member path {name!r}")
                    continue
                data = tf.extractfile(member).read()
                seen[name] = (len(data), hashlib.sha256(data).hexdigest())
    except Exception as exc:  # noqa: BLE001
        problems.append(f"cannot read tar: {exc!r}")
        return problems
    if set(seen) != set(entries):
        extra = sorted(set(seen) - set(entries))
        missing = sorted(set(entries) - set(seen))
        if extra:
            problems.append(f"tar has unmanifested members {extra[:20]}")
        if missing:
            problems.append(f"manifest lists missing members {missing[:20]}")
    for rel in sorted(set(seen) & set(entries)):
        size, sha = seen[rel]
        want_sha, want_size = entries[rel]
        if size != want_size or sha != want_sha:
            problems.append(
                f"member mismatch {rel}: bytes={size} sha={sha} expected "
                f"bytes={want_size} sha={want_sha}")
    return problems


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    default_tmp = Path(os.environ.get(
        "TEMP", os.environ.get("TMP", "C:/Users/biris/AppData/Local/Temp")))
    default_worktree_root = default_tmp / "opencode"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(here / CONFIG_NAME))
    ap.add_argument("--out", "--bundle-dir", dest="out", default="")
    ap.add_argument("--tar", default="")
    ap.add_argument("--sha256-out", "--manifest", dest="sha256_out",
                    default="")
    ap.add_argument("--meta-out", default="")
    ap.add_argument("--worktree-root", default=None,
                    help="optional root containing <worktree_name> dirs; "
                         "defaults to each arm's configured worktree path")
    ap.add_argument("--tokenizer", default=None)
    ap.add_argument("--verify-tar", default="",
                    help="verify TAR against --manifest/--sha256-out without "
                         "consulting git or worktree HEAD, then exit")
    args = ap.parse_args(argv)
    if args.verify_tar:
        manifest = Path(args.sha256_out) if args.sha256_out else (
            Path(args.verify_tar).with_name(
                Path(args.verify_tar).stem + "_sha256.txt"))
        problems = verify_tar_manifest(Path(args.verify_tar), manifest)
        print(json.dumps({
            "ok": not problems,
            "tar_path": str(Path(args.verify_tar)),
            "manifest": str(manifest),
            "problems": problems,
        }, indent=2, sort_keys=True))
        return 0 if not problems else 1
    config_path = Path(args.config)
    out_dir = Path(args.out) if args.out else (
        default_worktree_root / "depth_width_bundle")
    tar_path = Path(args.tar) if args.tar else (
        default_worktree_root / "depth_width_bundle.tar")
    manifest_out = Path(args.sha256_out) if args.sha256_out else (
        default_worktree_root / "depth_width_bundle_sha256.txt")
    meta_out = Path(args.meta_out) if args.meta_out else (
        default_worktree_root / "depth_width_bundle_build_meta.json")
    result = build_bundle(
        config_path,
        out_dir,
        tar_path,
        Path(args.worktree_root) if args.worktree_root else None,
        repo_root,
        Path(args.tokenizer) if args.tokenizer else None,
        manifest_path=manifest_out,
    )
    # Self-check the freshly built tar+manifest independently of git.
    v_problems = verify_tar_manifest(tar_path, manifest_out)
    if v_problems:
        raise RuntimeError(
            "freshly built bundle failed manifest verification: "
            + "; ".join(v_problems))
    meta = {
        "generated_utc": result["generated_utc"],
        "build_result": result,
        "pins_manifest": {
            "path": result["pins_path"],
            "bytes": Path(result["pins_path"]).stat().st_size,
            "sha256": result["pins_sha256"],
            "files": result["files"],
        },
        "sha256_manifest": {
            "path": result["sha256_manifest_path"],
            "sha256": result["sha256_manifest_sha256"],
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
