"""Build a ready-to-upload pod bundle for the pre-registered modern block
+ Muon confirmation package.

Assembles the frozen confirmation config, pod runner/schema, shared tokenizer,
and the minimal branch-specific ``src/`` and ``research/`` files for the paired
``modern`` (modern block AdamW baseline) and ``modern_muon`` (modern block
+ Muon candidate) arms from the read-only pinned worktrees. Writes
frozen file pins, pod-side ``check_env.py`` / ``status_modernmuonconf.py`` /
``start_modernmuonconf.sh``, and a tar archive whose extraction into the
configured workspace (``/workspace/modernmuonconf`` for the primary reuse
config, ``/workspace/modernmuonconf_paired`` for the paired fallback config)
matches the runner layout:

  arms/<arm>/src/atomzero/...
  arms/<arm>/research/{__init__.py,train_dense_lm.py,eval_pretrain.py,adapter_runtime.py}
  arms/<arm>/<extra_files from config, e.g. src/atomzero/muon.py>
  data/chat_en_bpe8k.json
  research/<config>.json
  research/modernmuon_confirmation_runner.py
  research/modernmuon_confirmation_schema.py
  check_env.py, status_modernmuonconf.py, start_modernmuonconf.sh, pins.json

Source pins are explicit and fail-closed: every arm's worktree branch must
equal the configured branch, the pinned commit must be an ancestor of the
worktree HEAD (the confirmation branch may advance with docs/config-only
commits after the pinned code commit), and every copied arm file's git blob
hash is verified against the pinned commit. The pinned config is validated
before anything is copied. No multi-GB corpora are copied; the pod runner
downloads the shared 1 GB shard once by HTTP Range and verifies its pinned
SHA-256. Worktrees are only read, never modified.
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

try:
    from research.modernmuon_confirmation_schema import (
        load_config_file,
        validate_config,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modernmuon_confirmation_schema import (  # type: ignore
        load_config_file,
        validate_config,
    )

CONFIG_NAME_BY_MODE = {
    "reuse_modern_frozen": "modernmuon_confirmation_config.json",
    "paired": "modernmuon_confirmation_paired_config.json",
}
RUNNER_NAME = "modernmuon_confirmation_runner.py"
SCHEMA_NAME = "modernmuon_confirmation_schema.py"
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


def arm_needed_files(arm_name: str, arm: dict) -> list[str]:
    extra = arm.get("extra_files")
    if not isinstance(extra, list) or not all(isinstance(x, str) for x in extra):
        raise RuntimeError(
            f"arm {arm_name} must declare extra_files as a list of strings")
    files = list(COMMON_SRC_FILES) + list(COMMON_RESEARCH_FILES)
    for rel in extra:
        if rel not in files:
            files.append(rel)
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
    env = (os.environ.get("MODERNMUONCONF_TOKENIZER")
           or os.environ.get("MODERNCONF_TOKENIZER")
           or os.environ.get("MODERN_TOKENIZER")
           or os.environ.get("ARCH2_TOKENIZER"))
    if env:
        candidates.append(Path(env))
    for path in candidates:
        if path.is_file():
            return path
    raise RuntimeError(
        "shared tokenizer data/chat_en_bpe8k.json not found; pass "
        "--tokenizer PATH (data/ is gitignored so linked worktrees may lack it)")


CHECK_ENV_TEMPLATE = '''"""Pod-side environment and frozen-pin check for the Modern block+Muon confirmation."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
from pathlib import Path

CONFIG_NAME = "__CONFIG_NAME__"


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
    ap.add_argument("--min-free-gb", type=float, default=12.0)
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
        bundle / "research" / "modernmuon_confirmation_runner.py",
        bundle / "research" / "modernmuon_confirmation_schema.py",
        bundle / "data" / "chat_en_bpe8k.json",
        bundle / "start_modernmuonconf.sh",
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
    if pins.get("harness") != "modernmuon_confirmation":
        report["errors"].append(
            f"pins harness {pins.get('harness')!r} != 'modernmuon_confirmation'")
    if pins.get("round") != cfg.get("round"):
        report["errors"].append(
            f"pins round {pins.get('round')!r} != config round "
            f"{cfg.get('round')!r}")
    if pins.get("baseline_mode") != cfg.get("baseline_mode"):
        report["errors"].append(
            f"pins baseline_mode {pins.get('baseline_mode')!r} != config "
            f"{cfg.get('baseline_mode')!r}")
    if pins.get("name") != cfg.get("name"):
        report["errors"].append(
            f"pins name {pins.get('name')!r} != config name {cfg.get('name')!r}")
    cfg_sha = None
    cfg_path = bundle / "research" / CONFIG_NAME
    if cfg_path.is_file():
        cfg_sha = sha256_file(cfg_path)
        if pins.get("config_sha256") != cfg_sha:
            report["errors"].append(
                f"config sha256 {cfg_sha} != pinned {pins.get('config_sha256')}")
    report["config_sha256"] = cfg_sha
    report["phase"] = cfg.get("phase")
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

STATUS_TEMPLATE = '''"""Print Modern block+Muon confirmation pod status, runner tail, artifact inventory."""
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

START_SH_TEMPLATE = """#!/bin/bash
set -e
cd __WORKSPACE__
python check_env.py --bundle __WORKSPACE__ --pins __WORKSPACE__/pins.json
rm -f runner.out driver.pid runner.pid
nohup python research/modernmuon_confirmation_runner.py --config research/__CONFIG_NAME__ --workspace __WORKSPACE__ > runner.out 2>&1 &
echo $! > driver.pid
echo $! > runner.pid
sleep 2
echo "STARTED_PID $(cat driver.pid)"
"""


def build_bundle(config_path: Path, out_dir: Path, tar_path: Path,
                 worktree_root: Path | None, repo_root: Path,
                 tokenizer_path: Path | None) -> dict:
    cfg, cfg_err = load_config_file(config_path)
    if cfg_err or cfg is None:
        raise RuntimeError(cfg_err or f"cannot load config {config_path}")
    cfg_problems = validate_config(cfg)
    if cfg_problems:
        raise RuntimeError(
            "config failed pre-registered validation: " + "; ".join(cfg_problems))
    phase = cfg["phase"]
    mode = cfg["baseline_mode"]
    config_name = CONFIG_NAME_BY_MODE[mode]
    if config_path.name != config_name:
        raise RuntimeError(
            f"config filename {config_path.name!r} != expected {config_name!r}")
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
    copy_file(config_path, f"research/{config_name}",
              f"confirmation config {config_path.as_posix()}")
    runner_path = repo_root / "research" / RUNNER_NAME
    copy_file(runner_path, f"research/{RUNNER_NAME}",
              f"confirmation runner {runner_path.as_posix()}")
    schema_path = repo_root / "research" / SCHEMA_NAME
    copy_file(schema_path, f"research/{SCHEMA_NAME}",
              f"confirmation schema {schema_path.as_posix()}")
    tok_src = resolve_tokenizer(repo_root, tokenizer_path)
    copy_file(tok_src, "data/chat_en_bpe8k.json", "shared tokenizer")

    # Candidate arm trees from read-only worktrees with explicit commit pins.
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
            raise RuntimeError(f"worktree for arm {arm_name} not found: {wt_path}")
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
                f"arm {arm_name} commit {commit} is not an ancestor of "
                f"worktree HEAD {head}") from exc
        needed = arm_needed_files(arm_name, arm)
        needed_dirty = git_out(wt_path, ["status", "--porcelain", "--", *needed])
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
            expected_blob = git_out(
                wt_path, ["rev-parse", f"{commit}:{rel}"])
            actual_blob = git_out(wt_path, ["hash-object", str(src)])
            if actual_blob != expected_blob:
                raise RuntimeError(
                    f"arm {arm_name} file {rel} blob {actual_blob} != "
                    f"{commit}:{rel} blob {expected_blob}")
            copy_file(
                src, f"arms/{arm_name}/{rel}",
                f"{branch}@{commit}:{rel}", commit,
                extra={"source_blob_sha1": expected_blob,
                       "worktree_head": head})
            copied.append({"path": rel, "source_blob_sha1": expected_blob})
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
    templates = {
        "check_env.py": CHECK_ENV_TEMPLATE.replace("__CONFIG_NAME__",
                                                   config_name),
        "status_modernmuonconf.py": STATUS_TEMPLATE.replace(
            "__WORKSPACE__", workspace),
        "start_modernmuonconf.sh": START_SH_TEMPLATE.replace(
            "__CONFIG_NAME__", config_name).replace("__WORKSPACE__", workspace),
    }
    for name, content in templates.items():
        dest = out_dir / name
        dest.write_text(content, encoding="utf-8", newline="\n")
        pins.append({
            "path": name,
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "source": "generated by build_modernmuon_confirmation_bundle.py",
            "source_commit": None,
        })

    config_sha = sha256_file(out_dir / "research" / config_name)
    pins_doc = {
        "schema_version": 1,
        "harness": "modernmuon_confirmation",
        "phase": phase,
        "baseline_mode": mode,
        "round": cfg.get("round"),
        "name": cfg.get("name"),
        "generated_utc": now_utc(),
        "config_sha256": config_sha,
        "arms": list(cfg["arms"].keys()),
        "arm_metadata": arms_info,
        "capacity_match": cfg.get("capacity_match"),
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
        "phase": phase,
        "baseline_mode": mode,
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
    ap.add_argument("--config", default=str(
        here / CONFIG_NAME_BY_MODE["reuse_modern_frozen"]))
    ap.add_argument("--out", "--bundle-dir", dest="out", default="")
    ap.add_argument("--tar", default="")
    ap.add_argument("--worktree-root", default=None,
                    help="optional root containing <worktree_name> dirs; "
                         "defaults to each arm's configured worktree path")
    ap.add_argument("--tokenizer", default=None)
    args = ap.parse_args()
    config_path = Path(args.config)
    cfg, err = load_config_file(config_path)
    if err or cfg is None or cfg.get("baseline_mode") not in CONFIG_NAME_BY_MODE:
        raise SystemExit(
            err or f"cannot determine baseline_mode from {config_path}")
    out_dir = Path(args.out) if args.out else (
        default_worktree_root / "modernmuonconf_bundle")
    tar_path = Path(args.tar) if args.tar else (
        default_worktree_root / "modernmuonconf.tar")
    result = build_bundle(
        config_path,
        out_dir,
        tar_path,
        Path(args.worktree_root) if args.worktree_root else None,
        repo_root,
        Path(args.tokenizer) if args.tokenizer else None,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
