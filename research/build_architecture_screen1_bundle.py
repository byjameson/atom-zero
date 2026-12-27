"""Build a ready-to-upload pod bundle for architecture screen 1.

Assembles the frozen config, pod runner, shared tokenizer, and the minimal
branch-specific ``src/`` and ``research/`` files for each configured arm from
the read-only candidate worktrees. Also writes frozen file pins, pod-side
``check_env.py`` / ``status_arch1.py`` / ``start_arch1.sh``, and a tar archive
whose extraction into ``/workspace/arch1`` matches the runner layout:

  arms/<arm>/src/atomzero/...
  arms/<arm>/research/{__init__.py,train_dense_lm.py,eval_pretrain.py,adapter_runtime.py}
  data/chat_en_bpe8k.json
  research/architecture_screen1_config.json
  research/architecture_screen1_runner.py
  check_env.py, status_arch1.py, start_arch1.sh, pins.json

No multi-GB corpora are copied; the pod runner downloads the shared 1 GB shard
once by HTTP Range. Candidate worktrees are only read, never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

CONFIG_NAME = "architecture_screen1_config.json"
RUNNER_NAME = "architecture_screen1_runner.py"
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git_out(worktree: Path, args: list[str]) -> str:
    res = subprocess.run(["git", "-C", str(worktree), *args],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace", timeout=60)
    if res.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed in {worktree}: {res.stderr.strip()}")
    return res.stdout.strip()


def arm_needed_files(worktree: Path) -> list[str]:
    files = list(COMMON_SRC_FILES) + list(COMMON_RESEARCH_FILES)
    if (worktree / "src" / "atomzero" / "muon.py").is_file():
        files.append("src/atomzero/muon.py")
    return files


def resolve_tokenizer(repo_root: Path, explicit: Path | None) -> Path:
    """Locate shared chat_en_bpe8k.json (data/ is gitignored in worktrees)."""
    candidates: list[Path] = []
    if explicit is not None:
        candidates.append(explicit)
    candidates.append(repo_root / "data" / "chat_en_bpe8k.json")
    try:
        common = Path(git_out(repo_root, ["rev-parse", "--git-common-dir"]))
        if not common.is_absolute():
            common = (repo_root / common).resolve()
        candidates.append(common.parent / "data" / "chat_en_bpe8k.json")
    except Exception:  # noqa: BLE001
        pass
    env = os.environ.get("ARCH1_TOKENIZER")
    if env:
        candidates.append(Path(env))
    for path in candidates:
        if path.is_file():
            return path
    raise RuntimeError(
        "shared tokenizer data/chat_en_bpe8k.json not found; pass "
        "--tokenizer PATH (data/ is gitignored so linked worktrees may lack it)")


CHECK_ENV_TEMPLATE = '''"""Pod-side environment and frozen-pin check for architecture screen 1."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--pins", default="")
    ap.add_argument("--min-free-gb", type=float, default=4.0)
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
        bundle / "research" / "architecture_screen1_config.json",
        bundle / "research" / "architecture_screen1_runner.py",
        bundle / "data" / "chat_en_bpe8k.json",
        bundle / "start_arch1.sh",
    ]
    for path in required:
        if not path.is_file():
            report["errors"].append(f"missing required file: {path}")
    for arm in pins.get("arms", []):
        for rel in ("research/train_dense_lm.py", "research/eval_pretrain.py",
                    "src/atomzero/transformer.py"):
            if not (bundle / "arms" / arm / rel).is_file():
                report["errors"].append(f"missing arm file: arms/{arm}/{rel}")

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
        else:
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

STATUS_TEMPLATE = '''"""Print architecture screen 1 pod status, runner tail, and artifact inventory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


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
    ap.add_argument("--workspace", default="/workspace/arch1")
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
            }
    out = {
        "workspace": str(ws),
        "driver_alive": pid_alive(ws / "driver.pid"),
        "status": status,
        "artifacts": artifacts,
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

START_SH = """#!/bin/bash
set -e
cd /workspace/arch1
python check_env.py --bundle /workspace/arch1 --pins /workspace/arch1/pins.json
rm -f runner.out driver.pid runner.pid
nohup python research/architecture_screen1_runner.py --config research/architecture_screen1_config.json --workspace /workspace/arch1 > runner.out 2>&1 &
echo $! > driver.pid
echo $! > runner.pid
sleep 2
echo "STARTED_PID $(cat driver.pid)"
"""


def build_bundle(config_path: Path, out_dir: Path, tar_path: Path,
                 worktree_root: Path | None, repo_root: Path,
                 tokenizer_path: Path | None) -> dict:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(cfg.get("arms"), dict) or not cfg["arms"]:
        raise RuntimeError("config has no arms")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    pins: list[dict] = []
    arms_info = {}

    def copy_file(src: Path, rel_dest: str, source_desc: str,
                  expected_commit: str | None = None) -> None:
        if not src.is_file():
            raise RuntimeError(f"required source file missing: {src}")
        dest = out_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        pins.append({
            "path": rel_dest,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": source_desc,
            "source_commit": expected_commit,
        })

    # Shared harness files.
    copy_file(config_path, f"research/{CONFIG_NAME}",
              f"screen config {config_path.as_posix()}")
    runner_path = repo_root / "research" / RUNNER_NAME
    copy_file(runner_path, f"research/{RUNNER_NAME}",
              f"screen runner {runner_path.as_posix()}")
    tok_src = resolve_tokenizer(repo_root, tokenizer_path)
    copy_file(tok_src, "data/chat_en_bpe8k.json", "shared tokenizer")

    # Candidate arm trees from read-only worktrees.
    for arm_name, arm in cfg["arms"].items():
        source = arm.get("source", {})
        commit = str(source.get("commit", ""))
        branch = str(source.get("branch", ""))
        wt_name = str(source.get("worktree_name") or "")
        wt_path = Path(str(source.get("worktree", "")))
        if worktree_root is not None:
            if not wt_name:
                wt_name = wt_path.name
            wt_path = worktree_root / wt_name
        if not wt_path.is_dir():
            raise RuntimeError(f"worktree for arm {arm_name} not found: {wt_path}")
        head = git_out(wt_path, ["rev-parse", "HEAD"])
        if commit and head != commit:
            raise RuntimeError(
                f"arm {arm_name} worktree HEAD {head} != config commit {commit}")
        current_branch = git_out(wt_path, ["rev-parse", "--abbrev-ref", "HEAD"])
        if branch and current_branch != branch:
            raise RuntimeError(
                f"arm {arm_name} branch {current_branch!r} != config {branch!r}")
        dirty = git_out(wt_path, ["status", "--porcelain"])
        needed = arm_needed_files(wt_path)
        for rel in needed:
            src = wt_path / rel
            copy_file(src, f"arms/{arm_name}/{rel}",
                      f"{branch}@{commit}:{rel}", commit)
        arms_info[arm_name] = {
            "worktree": str(wt_path),
            "worktree_name": wt_name or wt_path.name,
            "branch": current_branch,
            "commit": head,
            "dirty": bool(dirty),
            "files": needed,
        }
        if dirty:
            print(f"WARNING: worktree {wt_path} has uncommitted changes; "
                  f"frozen pins cover copied content only", file=sys.stderr)

    # Generated pod-side helpers.
    for name, content in (("check_env.py", CHECK_ENV_TEMPLATE),
                          ("status_arch1.py", STATUS_TEMPLATE),
                          ("start_arch1.sh", START_SH)):
        dest = out_dir / name
        dest.write_text(content, encoding="utf-8", newline="\n")
        pins.append({
            "path": name,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": "generated by build_architecture_screen1_bundle.py",
            "source_commit": None,
        })

    config_sha = sha256_file(out_dir / "research" / CONFIG_NAME)
    pins_doc = {
        "schema_version": 1,
        "name": cfg.get("name"),
        "generated_utc": now_utc(),
        "config_sha256": config_sha,
        "arms": list(cfg["arms"].keys()),
        "files": sorted(pins, key=lambda x: x["path"]),
    }
    pins_path = out_dir / "pins.json"
    pins_path.write_text(json.dumps(pins_doc, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")

    tar_path.parent.mkdir(parents=True, exist_ok=True)
    if tar_path.exists():
        tar_path.unlink()
    all_files = sorted(p for p in out_dir.rglob("*") if p.is_file())
    with tarfile.open(tar_path, "w:gz") as tf:
        for path in all_files:
            rel = path.relative_to(out_dir).as_posix()
            tf.add(path, arcname=rel)
    result = {
        "name": cfg.get("name"),
        "bundle_dir": str(out_dir),
        "tar_path": str(tar_path),
        "tar_bytes": tar_path.stat().st_size,
        "tar_sha256": sha256_file(tar_path),
        "pins_path": str(pins_path),
        "pins_count": len(pins_doc["files"]),
        "config_sha256": config_sha,
        "arms": arms_info,
        "generated_utc": now_utc(),
    }
    return result


def main() -> int:
    here = Path(__file__).resolve().parent
    repo_root = here.parent
    default_tmp = Path(os.environ.get(
        "TEMP", os.environ.get("TMP", "C:/Users/biris/AppData/Local/Temp")))
    default_worktree_root = default_tmp / "opencode"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(here / CONFIG_NAME))
    ap.add_argument("--out", "--bundle-dir", dest="out",
                    default=str(default_worktree_root / "arch1_bundle"))
    ap.add_argument("--tar", default=str(default_worktree_root / "arch1.tar"))
    ap.add_argument("--worktree-root", default=None,
                    help="optional root containing <worktree_name> dirs; "
                         "defaults to each arm's configured worktree path")
    ap.add_argument("--tokenizer", default=None)
    args = ap.parse_args()

    result = build_bundle(
        Path(args.config),
        Path(args.out),
        Path(args.tar),
        Path(args.worktree_root) if args.worktree_root else None,
        repo_root,
        Path(args.tokenizer) if args.tokenizer else None,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
