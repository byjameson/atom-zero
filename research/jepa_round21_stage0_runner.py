"""Local sequential runner for the JEPA Round21 Stage 0 LC-BLJ pilot.

Runs the frozen 12-run P15 Modern+Muon pilot on the local RTX 3050:
4 arms (``base``, ``blj_only`` Round20 control, ``lc_dyn`` primary,
``lc_perm`` control) x 3 fresh paired seeds (20270451-20270453),
1526 steps / 50,003,968 tokens per run, ``dev_fineweb_r21`` eval + block /
decoder mechanism probes + trunk hidden-rank probes + per-window NLL
diagnostics.  No Lium/pod code: Stage 0 is local-only.

Fail-closed preflight before any training:
* config semantics + frozen raw/LF/canonical SHA-256 pins;
* source file SHA-256 pins for all runtime files;
* seed freshness scan across main repo, all git worktrees (tracked and
  untracked text files), top-level temp text files and git history (all
  refs), with the Round21 allowlist; files under the runner-owned
  ``<workspace>/<artifacts_root>`` tree are skipped, while seed-bearing files
  anywhere else fail closed;
* R21 slice manifest SHA pin + R19/R20 reference manifest pins + ranges;
* tokenizer SHA pin (workspace path or main repo data fallback);
* local 1 GB corpus shard check/download URL report;
* exact CLI flags audit against the trainer/eval parsers and ``--help``;
* CPU parameter count verification (trunk 13,791,401; blj_only head 53,888
  trainable + 24,768 frozen EMA = 78,656 extra; lc_dyn/lc_perm head 78,848
  trainable incl 24,960 decoder + 24,768 frozen EMA = 103,616 extra).

Artifact layout (under ``artifacts/jepa_round21_stage0``)::

    runner.log
    status.json
    seed_scan.json
    corpus_meta.json
    preflight.json
    slices/dev_fineweb_r21.bin
    <run_id>/run.json
    <run_id>/eval.json
    <run_id>/train.log
    <run_id>/eval.log
    <run_id>/ckpt/model.pt
    <run_id>/ckpt/train_log.jsonl

Usage:
  python research/jepa_round21_stage0_runner.py --preflight-only
  python research/jepa_round21_stage0_runner.py
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from research import jepa_round21_stage0_schema as schema  # noqa: E402
from research.build_jepa_r21_slices import (  # noqa: E402
    fetch_range_bytes,
    sha256_bytes,
    sha256_file,
    strict_json_loads,
    validate_manifest,
    validate_r21_slice_ranges,
)
from research import build_jepa_lm_slices as r19_slices  # noqa: E402
from research import build_jepa_blocklatent_slices as r20_slices  # noqa: E402

# ---------------------------------------------------------------------------
# Basic utilities
# ---------------------------------------------------------------------------
STATUS_FIXED: dict = {}


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def ascii_safe(text: str) -> str:
    if not isinstance(text, str):
        text = str(text)
    return text.encode("ascii", "backslashreplace").decode("ascii")


def log(msg: str, logfile: Path | None) -> None:
    line = f"[{now_utc()}] {ascii_safe(msg)}"
    print(line, flush=True)
    if logfile is not None:
        logfile.parent.mkdir(parents=True, exist_ok=True)
        with logfile.open("a", encoding="ascii", newline="\n") as fh:
            fh.write(line + "\n")


def atomic_write_json(path: Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
        encoding="ascii", newline="\n")
    os.replace(tmp, path)


def write_status(path: Path, **kw) -> None:
    merged = dict(STATUS_FIXED)
    merged.update(kw)
    merged["updated_utc"] = now_utc()
    atomic_write_json(path, merged)


def stable_sha256(obj) -> str:
    def _norm(value):
        if isinstance(value, dict):
            return {str(k): _norm(v) for k, v in sorted(
                value.items(), key=lambda kv: str(kv[0]))}
        if isinstance(value, (list, tuple)):
            return [_norm(v) for v in value]
        if isinstance(value, np.ndarray):
            return _norm(value.tolist())
        if isinstance(value, np.integer):
            return int(value)
        if isinstance(value, np.floating):
            return float(value)
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, (bytes, bytearray)):
            return {"__hex__": bytes(value).hex()}
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return {"__repr__": repr(value)}
    data = json.dumps(_norm(obj), ensure_ascii=True, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


class RunnerError(RuntimeError):
    """Fail-closed runner error."""


# ---------------------------------------------------------------------------
# Workspace / source pins / seed freshness scan (mirrors R19 semantics)
# ---------------------------------------------------------------------------
def git_output(args: list[str], cwd: Path, timeout: float = 120.0) -> str:
    try:
        res = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        raise RunnerError(f"git {' '.join(args)} failed: {exc!r}") from exc
    if res.returncode != 0:
        raise RunnerError(
            f"git {' '.join(args)} rc={res.returncode}: "
            f"{(res.stderr or res.stdout).strip()[:300]}")
    return res.stdout


def list_git_worktrees(workspace: Path) -> list[dict]:
    out = git_output(["worktree", "list", "--porcelain"], workspace)
    entries: list[dict] = []
    current: dict = {}
    for line in out.splitlines():
        if not line.strip():
            if current:
                entries.append(current)
                current = {}
            continue
        if line.startswith("worktree "):
            current["path"] = line[len("worktree "):].strip()
        elif line.startswith("HEAD "):
            current["head"] = line[len("HEAD "):].strip()
        elif line.startswith("branch "):
            current["branch"] = line[len("branch "):].strip()
        elif line == "bare":
            current["bare"] = True
    if current:
        entries.append(current)
    return entries


def repo_main_root(workspace: Path) -> Path | None:
    try:
        common = git_output(["rev-parse", "--git-common-dir"], workspace).strip()
    except RunnerError:
        return None
    path = Path(common)
    if not path.is_absolute():
        path = (workspace / path).resolve()
    if path.name == ".git":
        return path.parent
    return None


def _norm_path(path: Path) -> str:
    try:
        resolved = Path(path).resolve()
    except OSError:
        resolved = Path(path).absolute()
    return os.path.normcase(str(resolved))


def _is_within_path(path: Path, root: Path) -> bool:
    p = _norm_path(path)
    r = _norm_path(root)
    try:
        return os.path.commonpath([p, r]) == r
    except ValueError:
        return False


def _is_text_candidate(path: Path, max_bytes: int = 5_000_000) -> bool:
    text_exts = {
        ".py", ".json", ".jsonl", ".md", ".txt", ".sh", ".ps1", ".yaml",
        ".yml", ".toml", ".cfg", ".ini", ".tsv", ".csv", ".log", ".rst",
        ".ipynb", ".bat", ".cmd",
    }
    try:
        if path.stat().st_size > max_bytes:
            return False
    except OSError:
        return False
    return path.suffix.lower() in text_exts


def _scan_text_file(path: Path, rel_label: str, seeds: list[str],
                    allowlist: set[str], source: str,
                    root_label: str) -> tuple[list[dict], list[dict], int]:
    allowed: list[dict] = []
    forbidden: list[dict] = []
    hits = 0
    try:
        raw = path.read_bytes()
    except OSError:
        return allowed, forbidden, hits
    if b"\x00" in raw[:4096]:
        return allowed, forbidden, hits
    text = raw.decode("utf-8", errors="replace")
    rel_posix = rel_label.replace("\\", "/")
    is_allowed = rel_posix in allowlist or any(
        rel_posix.endswith("/" + a) for a in allowlist)
    for lineno, line in enumerate(text.splitlines(), start=1):
        for seed in seeds:
            if seed in line:
                hits += 1
                hit = {
                    "seed": int(seed), "path": rel_posix, "line": lineno,
                    "source": source, "root": root_label,
                    "allowlisted": bool(is_allowed),
                }
                (allowed if is_allowed else forbidden).append(hit)
    return allowed, forbidden, hits


def scan_worktree_files(root: Path, seeds: list[str],
                        allowlist: set[str], source: str, *,
                        exclude_roots: tuple[Path, ...] | list[Path] | None = None
                        ) -> tuple[list[dict], list[dict], int]:
    allowed: list[dict] = []
    forbidden: list[dict] = []
    total_hits = 0
    root = Path(root)
    excludes: list[Path] = []
    for raw in exclude_roots or []:
        p = Path(raw)
        if not p.is_absolute():
            p = root / p
        try:
            excludes.append(p.resolve())
        except OSError:
            excludes.append(p.absolute())
    if not root.is_dir():
        forbidden.append({
            "seed": None, "path": str(root), "line": 0,
            "source": "worktree_missing", "root": str(root),
            "allowlisted": False, "error": "worktree directory missing",
        })
        return allowed, forbidden, total_hits
    grep_pathspec = [
        "research", "src", "tests", "docs", "scripts",
        "*.json", "*.md", "*.py", "*.txt", "*.sh", "*.ps1", "*.yaml",
        "*.yml", "*.toml", "*.cfg", "*.ini", "*.tsv", "*.csv", "*.log",
        "*.ipynb", "*.bat", "*.cmd",
    ]
    try:
        res = subprocess.run(
            ["git", "-C", str(root), "grep", "-n", "-I", "-F",
             *[arg for s in seeds for arg in ("-e", s)],
             "--", *grep_pathspec],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120)
        if res.returncode not in (0, 1):
            raise RunnerError(
                f"git grep rc={res.returncode}: "
                f"{(res.stderr or res.stdout).strip()[:200]}")
        for line in res.stdout.splitlines():
            parts = line.split(":", 2)
            if len(parts) < 3:
                continue
            rel, lineno_s, content = parts
            try:
                lineno = int(lineno_s)
            except ValueError:
                continue
            rel_posix = rel.replace("\\", "/")
            if any(_is_within_path(root / rel_posix, ex) for ex in excludes):
                continue
            is_allowed = rel_posix in allowlist or any(
                rel_posix.endswith("/" + a) for a in allowlist)
            for seed in seeds:
                if seed in content:
                    total_hits += 1
                    hit = {
                        "seed": int(seed), "path": rel_posix,
                        "line": lineno, "source": "git_grep_tracked",
                        "root": str(root), "allowlisted": bool(is_allowed),
                    }
                    (allowed if is_allowed else forbidden).append(hit)
    except subprocess.TimeoutExpired as exc:
        forbidden.append({
            "seed": None, "path": str(root), "line": 0,
            "source": "git_grep_timeout", "root": str(root),
            "allowlisted": False, "error": repr(exc),
        })
    except RunnerError as exc:
        forbidden.append({
            "seed": None, "path": str(root), "line": 0,
            "source": "git_grep_error", "root": str(root),
            "allowlisted": False, "error": str(exc),
        })
    try:
        res = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--others",
             "--exclude-standard"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120)
        if res.returncode != 0:
            raise RunnerError(f"git ls-files rc={res.returncode}")
        for rel in res.stdout.splitlines():
            rel = rel.strip()
            if not rel:
                continue
            path = root / rel
            if any(_is_within_path(path, ex) for ex in excludes):
                continue
            if not path.is_file() or not _is_text_candidate(path):
                continue
            a, f, h = _scan_text_file(
                path, rel, seeds, allowlist, "untracked_text", str(root))
            allowed.extend(a)
            forbidden.extend(f)
            total_hits += h
    except Exception as exc:  # noqa: BLE001
        forbidden.append({
            "seed": None, "path": str(root), "line": 0,
            "source": "untracked_scan_error", "root": str(root),
            "allowlisted": False, "error": repr(exc),
        })
    return allowed, forbidden, total_hits


def scan_git_history(workspace: Path, seeds: list[str],
                     allowlist: set[str]) -> tuple[list[dict], list[dict],
                                                   list[str], bool]:
    allowed: list[dict] = []
    forbidden: list[dict] = []
    commits: set[str] = set()
    ok = True
    pattern = "|".join(re.escape(s) for s in seeds)
    pathspec = [
        "research", "src", "tests", "docs", "scripts",
        "*.json", "*.md", "*.py", "*.txt", "*.sh", "*.ps1", "*.yaml",
        "*.yml", "*.toml", "*.cfg", "*.ini", "*.tsv", "*.csv", "*.log",
        "*.ipynb", "*.bat", "*.cmd",
    ]
    try:
        out = git_output(
            ["log", "--all", "--pretty=format:@@COMMIT@@%H",
             "--name-only", "-G", pattern, "--", *pathspec],
            workspace, timeout=180.0)
    except RunnerError as exc:
        forbidden.append({
            "seed": None, "pattern": pattern, "path": "<git-history>",
            "line": 0, "source": "git_log_error", "root": str(workspace),
            "allowlisted": False, "error": str(exc),
        })
        return allowed, forbidden, [], False
    current_commit = None
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("@@COMMIT@@"):
            current_commit = line[len("@@COMMIT@@"):]
            commits.add(current_commit)
            continue
        rel_posix = line.replace("\\", "/")
        is_allowed = rel_posix in allowlist or any(
            rel_posix.endswith("/" + a) for a in allowlist)
        hit = {
            "seed": None, "pattern": pattern, "path": rel_posix,
            "line": 0, "source": "git_history",
            "root": str(workspace), "commit": current_commit,
            "allowlisted": bool(is_allowed),
        }
        (allowed if is_allowed else forbidden).append(hit)
    return allowed, forbidden, sorted(commits), ok


def scan_temp_top_level(workspace: Path, seeds: list[str],
                        allowlist: set[str]) -> tuple[list[dict], list[dict],
                                                       int]:
    allowed: list[dict] = []
    forbidden: list[dict] = []
    total = 0
    temp_root = Path(tempfile.gettempdir()) / "opencode"
    if not temp_root.is_dir():
        return allowed, forbidden, total
    try:
        entries = list(temp_root.iterdir())
    except OSError:
        return allowed, forbidden, total
    for path in entries:
        if not path.is_file():
            continue
        if not _is_text_candidate(path):
            continue
        a, f, h = _scan_text_file(
            path, str(path), seeds, allowlist, "temp_top_level_text",
            str(temp_root))
        allowed.extend(a)
        forbidden.extend(f)
        total += h
    return allowed, forbidden, total


def scan_seed_freshness(workspace: Path, cfg: dict) -> dict:
    """Full fail-closed seed freshness scan; writes no files."""
    workspace = Path(workspace).resolve()
    freshness = cfg.get("seed_freshness") if isinstance(cfg, dict) else None
    required = (freshness or {}).get("required_seeds",
                                     list(schema.EXPECTED_SEEDS))
    reserved = (freshness or {}).get("reserved_stage1_seeds",
                                     list(schema.RESERVED_STAGE1_SEEDS))
    allowlist_paths = list(
        (freshness or {}).get("allowlist_paths",
                              schema.SEED_FRESHNESS_SPEC["allowlist_paths"]))
    allowlist = set(allowlist_paths)
    seeds = [str(s) for s in list(required) + list(reserved)]
    allowed_hits: list[dict] = []
    forbidden_hits: list[dict] = []
    errors: list[str] = []
    worktree_entries: list[dict] = []
    try:
        worktree_entries = list_git_worktrees(workspace)
    except RunnerError as exc:
        errors.append(str(exc))
    if not worktree_entries:
        worktree_entries = [{"path": str(workspace)}]
        errors.append("git worktree list failed; only workspace scanned")
    main_root = repo_main_root(workspace)
    worktree_paths = []
    for entry in worktree_entries:
        p = entry.get("path")
        if not p:
            continue
        resolved = Path(p).resolve()
        if str(resolved) not in [str(x) for x in worktree_paths]:
            worktree_paths.append(resolved)
    main_resolved = (Path(main_root).resolve()
                     if main_root is not None else None)
    if main_resolved is not None and main_resolved.is_dir() and \
            str(main_resolved) not in [str(x) for x in worktree_paths]:
        worktree_paths.append(main_resolved)
    if str(workspace) not in [str(x) for x in worktree_paths]:
        worktree_paths.append(workspace)
    main_scanned = bool(
        (main_resolved is not None and main_resolved in worktree_paths)
        or (main_resolved is None and workspace in worktree_paths))
    runner_cfg = cfg.get("runner") if isinstance(cfg, dict) else None
    artifacts_rel = (runner_cfg or {}).get("artifacts_root") \
        if isinstance(runner_cfg, dict) else None
    exclude_roots: tuple[Path, ...] = ()
    if isinstance(artifacts_rel, str) and artifacts_rel.strip():
        try:
            exclude_roots = ((workspace / artifacts_rel).resolve(),)
        except OSError:
            exclude_roots = ((workspace / artifacts_rel).absolute(),)
    workers = max(2, min(10, os.cpu_count() or 4))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for wt in worktree_paths:
            fut = pool.submit(scan_worktree_files, wt, seeds, allowlist,
                              "worktree", exclude_roots=exclude_roots)
            futures.append(("worktree", fut))
        futures.append(("temp", pool.submit(
            scan_temp_top_level, workspace, seeds, allowlist)))
        futures.append(("history", pool.submit(
            scan_git_history, workspace, seeds, allowlist)))
        hist_ok = False
        commits: list[str] = []
        for kind, fut in futures:
            try:
                result = fut.result()
            except Exception as exc:  # noqa: BLE001
                forbidden_hits.append({
                    "seed": None, "path": "<scan-error>", "line": 0,
                    "source": f"{kind}_scan_error", "root": str(workspace),
                    "allowlisted": False, "error": repr(exc)})
                if kind == "history":
                    errors.append("git history scan error")
                continue
            if kind == "worktree":
                a, f, _h = result
                allowed_hits.extend(a)
                forbidden_hits.extend(f)
            elif kind == "temp":
                a, f, _h = result
                allowed_hits.extend(a)
                forbidden_hits.extend(f)
            else:
                hist_allowed, hist_forbidden, commits, hist_ok = result
                allowed_hits.extend(hist_allowed)
                forbidden_hits.extend(hist_forbidden)
    if not hist_ok:
        errors.append("git history scan error")
    allowed_hits.sort(key=lambda h: (str(h.get("path")), h.get("line", 0),
                                     str(h.get("seed"))))
    forbidden_hits.sort(key=lambda h: (str(h.get("path")),
                                       h.get("line", 0),
                                       str(h.get("seed"))))
    scanned_roots = [str(p) for p in worktree_paths] + [
        str(Path(tempfile.gettempdir()) / "opencode")]
    coverage = {
        "main_repo_scanned": bool(main_scanned),
        "all_worktrees_scanned": bool(worktree_paths),
        "git_history_checked": bool(hist_ok),
        "worktrees_scanned": len(worktree_paths),
        "worktree_paths": [str(p) for p in worktree_paths],
        "git_history_commits_hits": commits,
        "temp_top_level_scanned": True,
    }
    ok = (not forbidden_hits and not errors
          and coverage["main_repo_scanned"]
          and coverage["all_worktrees_scanned"]
          and coverage["git_history_checked"])
    return {
        "schema": schema.SEED_SCAN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "created_utc": now_utc(),
        "ok": bool(ok),
        "required_seeds": list(required),
        "reserved_stage1_seeds": list(reserved),
        "scanned_tokens": seeds,
        "allowlist_paths": allowlist_paths,
        "scanned_roots": scanned_roots,
        "scanned_roots_sha256": schema.canonical_json_sha256(scanned_roots),
        "coverage": coverage,
        "allowlisted_hit_count": len(allowed_hits),
        "allowlisted_hits": allowed_hits[:200],
        "forbidden_hits": forbidden_hits,
        "errors": errors,
    }


def resolve_seed_scan_artifact(artifacts_root: Path, fresh_scan: dict,
                               logfile: Path | None = None
                               ) -> tuple[dict, str]:
    path = Path(artifacts_root) / "seed_scan.json"
    fresh_problems = schema.validate_seed_scan(fresh_scan)
    if fresh_problems or fresh_scan.get("ok") is not True:
        raise RunnerError(
            "fresh seed scan invalid: " + "; ".join(fresh_problems[:6]))
    fresh_canon_sha = schema.canonical_json_sha256(fresh_scan)
    if path.is_file():
        try:
            existing = schema.load_json_strict(path, "seed_scan")
        except ValueError as exc:
            raise RunnerError(
                f"existing seed_scan.json invalid: {exc}") from exc
        problems = schema.validate_seed_scan(existing)
        if problems:
            raise RunnerError(
                "existing seed_scan.json invalid: "
                + "; ".join(problems[:6]))
        existing_sha = sha256_file(path)
        log(f"seed_scan existing valid reused sha256={existing_sha} "
            f"fresh_scan_canonical_sha256={fresh_canon_sha}", logfile)
        return existing, existing_sha
    atomic_write_json(path, fresh_scan)
    written_sha = sha256_file(path)
    log(f"seed_scan written sha256={written_sha} "
        f"fresh_scan_canonical_sha256={fresh_canon_sha}", logfile)
    return fresh_scan, written_sha


# ---------------------------------------------------------------------------
# Tokenizer / corpus / slice manifest helpers
# ---------------------------------------------------------------------------
def find_tokenizer(workspace: Path, cfg: dict) -> Path:
    rel = cfg["corpus"]["tokenizer_path"]
    candidates = [Path(workspace) / rel]
    main_root = repo_main_root(Path(workspace))
    if main_root is not None:
        candidates.append(Path(main_root) / rel)
    candidates.append(ROOT / rel)
    for candidate in candidates:
        if candidate.is_file():
            if sha256_file(candidate) != schema.EXPECTED_TOKENIZER_SHA256:
                raise RunnerError(
                    f"tokenizer sha256 mismatch for {candidate}: "
                    f"{sha256_file(candidate)} != "
                    f"{schema.EXPECTED_TOKENIZER_SHA256}")
            return candidate
    raise RunnerError(
        f"tokenizer {rel} SHA {schema.EXPECTED_TOKENIZER_SHA256} not found "
        "in workspace or main repo data directory")


def verify_tokenizer_path(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise RunnerError(f"tokenizer missing: {path}")
    size = path.stat().st_size
    sha = sha256_file(path)
    if sha != schema.EXPECTED_TOKENIZER_SHA256:
        raise RunnerError(
            f"tokenizer sha256 {sha} != pinned "
            f"{schema.EXPECTED_TOKENIZER_SHA256}")
    if size != schema.EXPECTED_TOKENIZER_BYTES:
        raise RunnerError(
            f"tokenizer bytes {size} != pinned "
            f"{schema.EXPECTED_TOKENIZER_BYTES}")
    return {"path": str(path), "bytes": size, "sha256": sha,
            "sha256_match": True}


def verify_slice_manifest(workspace: Path, cfg: dict) -> dict:
    path = Path(workspace) / cfg["corpus"]["slices_manifest"]
    if not path.is_file():
        raise RunnerError(f"slice manifest missing: {path}")
    raw = path.read_bytes()
    file_sha = sha256_bytes(raw)
    if file_sha != schema.EXPECTED_SLICE_MANIFEST_SHA256:
        raise RunnerError(
            f"slice manifest sha256 {file_sha} != pinned "
            f"{schema.EXPECTED_SLICE_MANIFEST_SHA256}")
    try:
        manifest = strict_json_loads(raw, "slices_manifest")
    except ValueError as exc:
        raise RunnerError(str(exc)) from exc
    problems = validate_manifest(manifest, require_frozen=True)
    if problems:
        raise RunnerError(
            "slice manifest validation failed: " + "; ".join(problems))
    r19_path = Path(workspace) / cfg["corpus"]["r19_slices_manifest"]
    if not r19_path.is_file():
        raise RunnerError(f"R19 reference manifest missing: {r19_path}")
    r19_raw = r19_path.read_bytes()
    r19_sha = sha256_bytes(r19_raw)
    if r19_sha != schema.EXPECTED_R19_MANIFEST_SHA256:
        raise RunnerError(
            f"R19 reference manifest sha256 {r19_sha} != pinned "
            f"{schema.EXPECTED_R19_MANIFEST_SHA256}")
    try:
        r19_manifest = strict_json_loads(r19_raw, "r19_slices_manifest")
    except ValueError as exc:
        raise RunnerError(str(exc)) from exc
    r19_problems = r19_slices.validate_manifest(
        r19_manifest, require_frozen=True)
    if r19_problems:
        raise RunnerError(
            "R19 reference manifest invalid: "
            + "; ".join(r19_problems[:6]))
    r20_path = Path(workspace) / cfg["corpus"]["r20_slices_manifest"]
    if not r20_path.is_file():
        raise RunnerError(f"R20 reference manifest missing: {r20_path}")
    r20_raw = r20_path.read_bytes()
    r20_sha = sha256_bytes(r20_raw)
    if r20_sha != schema.EXPECTED_R20_MANIFEST_SHA256:
        raise RunnerError(
            f"R20 reference manifest sha256 {r20_sha} != pinned "
            f"{schema.EXPECTED_R20_MANIFEST_SHA256}")
    try:
        r20_manifest = strict_json_loads(r20_raw, "r20_slices_manifest")
    except ValueError as exc:
        raise RunnerError(str(exc)) from exc
    r20_problems = r20_slices.validate_manifest(
        r20_manifest, require_frozen=True)
    if r20_problems:
        raise RunnerError(
            "R20 reference manifest invalid: "
            + "; ".join(r20_problems[:6]))
    entry = manifest["slices"].get(schema.EXPECTED_SLICE_NAME)
    if not isinstance(entry, dict):
        raise RunnerError("slice manifest missing dev_fineweb_r21")
    if entry.get("sha256") != schema.EXPECTED_SLICE_SHA256:
        raise RunnerError("slice manifest dev_fineweb_r21 sha mismatch")
    if entry.get("prefix_sha256") != schema.EXPECTED_SLICE_PREFIX_SHA256 or \
            entry.get("decoded_min_id") != \
            schema.EXPECTED_SLICE_DECODED_MIN_ID or \
            entry.get("decoded_max_id") != \
            schema.EXPECTED_SLICE_DECODED_MAX_ID or \
            entry.get("decoded_prefix") != \
            schema.EXPECTED_SLICE_DECODED_PREFIX:
        raise RunnerError("slice manifest dev_fineweb_r21 decoded metadata "
                          "mismatch")
    if entry.get("token_start") != schema.EXPECTED_SLICE_TOKEN_START or \
            entry.get("token_end_exclusive") != \
            schema.EXPECTED_SLICE_TOKEN_END or \
            entry.get("bytes") != schema.EXPECTED_SLICE_BYTES or \
            entry.get("byte_start") != schema.EXPECTED_SLICE_BYTE_START or \
            entry.get("byte_end_inclusive") != \
            schema.EXPECTED_SLICE_BYTE_END:
        raise RunnerError("slice manifest dev_fineweb_r21 range mismatch")
    if validate_r21_slice_ranges(entry):
        raise RunnerError("slice manifest dev_fineweb_r21 range/overlap "
                          "validation failed")
    return {"path": str(path), "sha256": file_sha, "manifest": manifest,
            "r19_manifest_sha256": r19_sha,
            "r20_manifest_sha256": r20_sha}


def ensure_stage0_slice(cfg: dict, manifest: dict, slices_dir: Path,
                        logfile: Path | None = None, *,
                        opener=None) -> dict:
    entry = manifest["slices"][schema.EXPECTED_SLICE_NAME]
    slices_dir = Path(slices_dir)
    slices_dir.mkdir(parents=True, exist_ok=True)
    target = slices_dir / f"{schema.EXPECTED_SLICE_NAME}.bin"
    if target.is_file():
        data = target.read_bytes()
        if len(data) == entry["bytes"] and \
                sha256_bytes(data) == entry["sha256"]:
            log(f"slice {schema.EXPECTED_SLICE_NAME} cached verified",
                logfile)
            return {"path": str(target), "sha256": entry["sha256"],
                    "bytes": len(data), "fetched": False}
        raise RunnerError(
            f"cached slice {target} fails size/SHA verification")
    url = manifest["corpus"]["url"]
    try:
        data = fetch_range_bytes(
            url, entry["byte_start"], entry["byte_end_inclusive"],
            attempts=4, timeout=90.0, opener=opener)
    except Exception as exc:  # noqa: BLE001
        raise RunnerError(f"R21 slice fetch failed: {exc}") from exc
    if len(data) != entry["bytes"]:
        raise RunnerError(
            f"R21 slice bytes {len(data)} != {entry['bytes']}")
    sha = sha256_bytes(data)
    if sha != entry["sha256"]:
        raise RunnerError(
            f"R21 slice sha256 {sha} != {entry['sha256']}")
    tmp = target.with_suffix(".bin.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, target)
    log(f"slice {schema.EXPECTED_SLICE_NAME} fetched verified sha={sha}",
        logfile)
    return {"path": str(target), "sha256": sha, "bytes": len(data),
            "fetched": True}


def check_local_corpus(workspace: Path, cfg: dict, *,
                       verify_sha: bool = False) -> dict:
    target = Path(workspace) / cfg["corpus"]["local_shard_path"]
    report = {
        "path": str(target),
        "expected_bytes": schema.EXPECTED_SHARD_BYTES,
        "expected_tokens": schema.EXPECTED_SHARD_TOKENS,
        "expected_sha256": schema.EXPECTED_SHARD_SHA256,
        "download_url": cfg["corpus"]["url"],
        "download_range": "bytes=0-999999999",
        "download_bytes": schema.EXPECTED_SHARD_BYTES,
    }
    if not target.is_file():
        report.update({
            "present": False, "status": "missing_download_required",
            "note": ("runner downloads the 1GB shard by HTTP Range and "
                     "verifies SHA-256 before training"),
        })
        return report
    size = target.stat().st_size
    report["present"] = True
    report["bytes"] = size
    if size != schema.EXPECTED_SHARD_BYTES:
        report.update({"status": "size_mismatch"})
        return report
    if verify_sha:
        sha = sha256_file(target)
        report["sha256"] = sha
        report["sha256_match"] = sha == schema.EXPECTED_SHARD_SHA256
        report["status"] = ("verified" if report["sha256_match"]
                            else "sha256_mismatch")
    else:
        report["status"] = "present_size_ok_sha_unchecked"
    return report


def download_shard(url: str, size: int, dest: Path,
                   logfile: Path | None, chunk: int = 64 * 1024 * 1024,
                   attempts: int = 8, opener=None) -> None:
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size == size:
        log(f"shard already present bytes={size}", logfile)
        return
    part = dest.with_suffix(dest.suffix + ".part")
    if part.exists():
        part.unlink()
    pos = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    log(f"download start url={url} bytes={size} chunk={chunk}", logfile)
    opener = opener or (lambda req, timeout=180: urllib.request.urlopen(
        req, timeout=timeout))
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
                            "User-Agent": "atomzero-jepa-round21/1",
                            "Range": f"bytes={pos}-{end}",
                        })
                    with opener(req, timeout=180) as resp:
                        data = resp.read()
                        code = getattr(resp, "status", None) or resp.getcode()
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
                raise RunnerError(
                    f"download failed at byte {pos}: {last_err}")
            fh.write(data)
            fh.flush()
            pos += len(data)
            if pos == size or (pos // chunk) % 4 == 0:
                log(f"download {pos}/{size} ({pos / size:.1%})", logfile)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(part, dest)
    log("download complete", logfile)


def verify_corpus(path: Path, cfg: dict, logfile: Path | None = None) -> dict:
    path = Path(path)
    if not path.is_file():
        raise RunnerError(f"corpus shard missing: {path}")
    size = path.stat().st_size
    if size % 2 != 0:
        raise RunnerError(f"shard bytes {size} not divisible by 2")
    if size != schema.EXPECTED_SHARD_BYTES:
        raise RunnerError(
            f"shard bytes {size} != expected {schema.EXPECTED_SHARD_BYTES}")
    arr = np.memmap(path, dtype=np.uint16, mode="r")
    n = int(len(arr))
    if n != schema.EXPECTED_SHARD_TOKENS:
        raise RunnerError(
            f"shard tokens {n} != expected {schema.EXPECTED_SHARD_TOKENS}")
    lo = 65535
    hi = 0
    bad = 0
    step = 50_000_000
    for start in range(0, n, step):
        a = np.asarray(arr[start:start + step], dtype=np.int64)
        lo = min(lo, int(a.min()))
        hi = max(hi, int(a.max()))
        bad += int(((a < 0) | (a >= 8192)).sum())
    del arr
    sha = sha256_file(path)
    meta = {
        "bytes": size, "tokens": n, "min_id": lo, "max_id": hi,
        "out_of_vocab": bad, "sha256": sha, "verified_utc": now_utc(),
    }
    log(f"corpus verified {json.dumps(meta, sort_keys=True)}", logfile)
    if bad or hi >= 8192:
        raise RunnerError(f"corpus ids out of range: max={hi} bad={bad}")
    if sha != schema.EXPECTED_SHARD_SHA256:
        raise RunnerError(
            f"corpus sha256 {sha} != pinned {schema.EXPECTED_SHARD_SHA256}")
    return meta


# ---------------------------------------------------------------------------
# Command construction and hyperparameter tech checks
# ---------------------------------------------------------------------------
def build_train_cmd(workspace: Path, cfg: dict, arm: str, seed: int,
                    corpus_abs: Path, ckpt_dir: Path,
                    resume: bool = False) -> list[str]:
    workspace = Path(workspace)
    cmd = [
        sys.executable,
        str(workspace / "research" / "train_lm_block_jepa_dec.py"),
        "--corpus", str(corpus_abs),
        "--out", str(ckpt_dir),
    ]
    cmd += schema.expected_trainer_flags(arm, seed)
    if resume:
        cmd.append("--resume")
    return cmd


def build_eval_cmd(workspace: Path, cfg: dict, ckpt_dir: Path,
                   corpus_abs: Path, tokenizer_abs: Path,
                   manifest_abs: Path, slices_dir: Path, out_path: Path,
                   device: str = "cuda") -> list[str]:
    workspace = Path(workspace)
    cmd = [
        sys.executable,
        str(workspace / "research" / "eval_lm_block_jepa_dec.py"),
        "--checkpoint", str(ckpt_dir),
        "--corpus", str(corpus_abs),
        "--tokenizer", str(tokenizer_abs),
        "--manifest", str(manifest_abs),
        "--slice-dir", str(slices_dir),
        "--device", str(device),
        "--expected-corpus-sha256", schema.EXPECTED_SHARD_SHA256,
        "--expected-tokenizer-sha256", schema.EXPECTED_TOKENIZER_SHA256,
        "--expected-manifest-sha256",
        schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "--out", str(out_path),
    ]
    cmd += schema.expected_eval_flags()
    return cmd


def audit_cli_help(workspace: Path, cfg: dict) -> list[str]:
    problems: list[str] = []
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        str(Path(workspace)), str(Path(workspace) / "src"),
        env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    scripts = [
        (Path(workspace) / "research" / "train_lm_block_jepa_dec.py",
         ["--corpus", "--out", "--dim", "--layers", "--heads", "--ff",
          "--seq", "--batch", "--grad-accum", "--steps", "--lr", "--warmup",
          "--seed", "--log-every", "--save-every", "--val-every",
          "--causal-sdpa", "--no-checkpoint", "--modern-block", "--optimizer",
          "--muon-lr", "--muon-momentum", "--muon-ns-steps", "--muon-wd",
          "--muon-scale", "--jepa-mode", "--jepa-weight",
          "--jepa-sigreg-weight", "--jepa-dec-weight", "--block-size",
          "--proj-dim", "--pred-hidden", "--ema-decay", "--device",
          "--resume"]),
        (Path(workspace) / "research" / "eval_lm_block_jepa_dec.py",
         ["--checkpoint", "--corpus", "--tokenizer", "--manifest", "--seq",
          "--windows", "--device", "--slices", "--slice-dir",
          "--probe-windows", "--probe-batch-size",
          "--expected-corpus-sha256", "--expected-tokenizer-sha256",
          "--expected-manifest-sha256", "--out"]),
    ]
    for script, required_flags in scripts:
        if not script.is_file():
            problems.append(f"script missing: {script}")
            continue
        try:
            res = subprocess.run(
                [sys.executable, str(script), "--help"], cwd=str(workspace),
                env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{script.name} --help failed: {exc!r}")
            continue
        if res.returncode != 0:
            problems.append(
                f"{script.name} --help rc={res.returncode}: "
                f"{(res.stderr or res.stdout).strip()[:300]}")
            continue
        help_text = (res.stdout or "") + "\n" + (res.stderr or "")
        for flag in required_flags:
            if flag not in help_text:
                problems.append(
                    f"{script.name} --help missing required flag {flag}")
    return problems


def cpu_param_audit(cfg: dict) -> dict:
    """Instantiate P15 trunk + BLJ/LC heads on CPU and verify exact counts."""
    import torch
    from atomzero.jepa_block import (
        build_block_head, count_all_params, count_ema_params,
        count_trainable_params, head_param_counts,
    )
    from atomzero.jepa_block_dec import (
        build_block_dec_head, head_dec_param_counts,
    )
    from atomzero.transformer import TransformerLM

    report: dict = {"ok": False, "problems": []}
    state = torch.random.get_rng_state()
    try:
        torch.manual_seed(0)
        model = TransformerLM.from_config(dict(schema.P15_MODEL))
        trunk = int(sum(p.numel() for p in model.parameters()))
        report["trunk_params"] = trunk
        if trunk != schema.P15_TRUNK_PARAMS:
            report["problems"].append(
                f"trunk params {trunk} != {schema.P15_TRUNK_PARAMS}")
        if model.config_dict() != schema.P15_MODEL:
            report["problems"].append(
                "TransformerLM P15 config_dict != frozen P15_MODEL")
        emb_ids = {id(p) for p in model.tok.parameters()}
        # Round20 BLJ head (blj_only control).
        rng_before = torch.random.get_rng_state()
        head = build_block_head(
            schema.P15_MODEL["dim"], schema.EXPECTED_PROJ_DIM,
            schema.EXPECTED_PRED_HIDDEN, seed=12345)
        rng_after = torch.random.get_rng_state()
        if not torch.equal(rng_before, rng_after):
            report["problems"].append(
                "build_block_head consumed global torch RNG")
        counts = head_param_counts(
            schema.P15_MODEL["dim"], schema.EXPECTED_PROJ_DIM,
            schema.EXPECTED_PRED_HIDDEN)
        if counts["projector_params"] != schema.P15_PROJECTOR_PARAMS:
            report["problems"].append(
                f"projector params {counts['projector_params']} != "
                f"{schema.P15_PROJECTOR_PARAMS}")
        if counts["predictor_params"] != schema.P15_PREDICTOR_PARAMS:
            report["problems"].append(
                f"predictor params {counts['predictor_params']} != "
                f"{schema.P15_PREDICTOR_PARAMS}")
        head_params = count_trainable_params(head)
        ema_params = count_ema_params(head)
        all_params = count_all_params(head)
        report.update({
            "projector_params": counts["projector_params"],
            "predictor_params": counts["predictor_params"],
            "head_params": head_params,
            "ema_projector_params": ema_params,
            "extra_params_incl_frozen": all_params,
        })
        if head_params != schema.P15_HEAD_PARAMS:
            report["problems"].append(
                f"head trainable params {head_params} != "
                f"{schema.P15_HEAD_PARAMS}")
        if ema_params != schema.P15_EMA_PARAMS:
            report["problems"].append(
                f"EMA projector params {ema_params} != "
                f"{schema.P15_EMA_PARAMS}")
        if all_params != schema.P15_EXTRA_PARAMS_INCL_FROZEN:
            report["problems"].append(
                f"extra params incl frozen {all_params} != "
                f"{schema.P15_EXTRA_PARAMS_INCL_FROZEN}")
        total = trunk + head_params
        report["total_trainable_params"] = total
        if total != schema.P15_BLOCK_TOTAL_PARAMS:
            report["problems"].append(
                f"total trainable params {total} != "
                f"{schema.P15_BLOCK_TOTAL_PARAMS}")
        overhead = 100.0 * head_params / trunk
        extra_overhead = 100.0 * all_params / trunk
        report["head_overhead_pct"] = overhead
        report["extra_overhead_pct"] = extra_overhead
        if round(overhead, 3) != schema.HEAD_OVERHEAD_PCT:
            report["problems"].append("head overhead pct mismatch")
        if round(extra_overhead, 3) != schema.EXTRA_OVERHEAD_PCT:
            report["problems"].append("extra overhead pct mismatch")
        if any("tok" in k or "embed" in k for k in head.state_dict()):
            report["problems"].append(
                "blj head state_dict unexpectedly owns embedding keys")
        if any(id(p) in emb_ids for p in head.parameters()):
            report["problems"].append(
                "blj head owns token embedding parameter")
        # Round21 LC head (lc_dyn / lc_perm).
        rng_before = torch.random.get_rng_state()
        dec_head = build_block_dec_head(
            schema.P15_MODEL["dim"], schema.EXPECTED_PROJ_DIM,
            schema.EXPECTED_PRED_HIDDEN, seed=12345)
        rng_after = torch.random.get_rng_state()
        if not torch.equal(rng_before, rng_after):
            report["problems"].append(
                "build_block_dec_head consumed global torch RNG")
        dcounts = head_dec_param_counts(
            schema.P15_MODEL["dim"], schema.EXPECTED_PROJ_DIM,
            schema.EXPECTED_PRED_HIDDEN)
        if dcounts["projector_params"] != schema.P15_PROJECTOR_PARAMS or \
                dcounts["predictor_params"] != \
                schema.P15_PREDICTOR_PARAMS or \
                dcounts["decoder_params"] != schema.P15_DECODER_PARAMS:
            report["problems"].append("LC component param counts mismatch")
        lc_head_params = count_trainable_params(dec_head)
        lc_ema_params = count_ema_params(dec_head)
        lc_all_params = count_all_params(dec_head)
        lc_decoder_params = int(sum(
            p.numel() for p in dec_head.decoder.parameters()))
        report.update({
            "decoder_params": lc_decoder_params,
            "lc_head_params": lc_head_params,
            "lc_ema_projector_params": lc_ema_params,
            "lc_extra_params_incl_frozen": lc_all_params,
            "lc_total_trainable_params": trunk + lc_head_params,
        })
        if lc_head_params != schema.P15_LC_HEAD_PARAMS:
            report["problems"].append(
                f"LC head trainable params {lc_head_params} != "
                f"{schema.P15_LC_HEAD_PARAMS}")
        if lc_ema_params != schema.P15_EMA_PARAMS:
            report["problems"].append("LC EMA projector params mismatch")
        if lc_all_params != schema.P15_LC_EXTRA_PARAMS_INCL_FROZEN:
            report["problems"].append(
                f"LC extra params incl frozen {lc_all_params} != "
                f"{schema.P15_LC_EXTRA_PARAMS_INCL_FROZEN}")
        if lc_decoder_params != schema.P15_DECODER_PARAMS:
            report["problems"].append(
                f"decoder params {lc_decoder_params} != "
                f"{schema.P15_DECODER_PARAMS}")
        if trunk + lc_head_params != schema.P15_LC_TOTAL_PARAMS:
            report["problems"].append("LC total trainable mismatch")
        lc_overhead = 100.0 * lc_head_params / trunk
        lc_extra_overhead = 100.0 * lc_all_params / trunk
        report["lc_head_overhead_pct"] = lc_overhead
        report["lc_extra_overhead_pct"] = lc_extra_overhead
        if round(lc_overhead, 3) != schema.LC_HEAD_OVERHEAD_PCT:
            report["problems"].append("LC head overhead pct mismatch")
        if round(lc_extra_overhead, 3) != schema.LC_EXTRA_OVERHEAD_PCT:
            report["problems"].append("LC extra overhead pct mismatch")
        if any("tok" in k or "embed" in k
               for k in dec_head.state_dict()):
            report["problems"].append(
                "LC head state_dict unexpectedly owns embedding keys")
        if any(id(p) in emb_ids for p in dec_head.parameters()):
            report["problems"].append(
                "LC head owns token embedding parameter")
        # Sync schema expected jepa_config with trainer resolve function.
        from research import train_lm_block_jepa_dec as trainer
        parser = trainer.build_parser()
        for arm in schema.EXPECTED_ARMS:
            for seed in schema.EXPECTED_SEEDS[:1]:
                flags = schema.expected_trainer_flags(arm, seed)
                try:
                    args = parser.parse_args(flags)
                except SystemExit as exc:
                    report["problems"].append(
                        f"flag parse failed arm={arm}: {exc}")
                    continue
                try:
                    resolved = trainer.resolve_jepa_config(args)
                except ValueError as exc:
                    report["problems"].append(
                        f"resolve_jepa_config failed arm={arm}: {exc}")
                    continue
                if arm == "base":
                    if resolved.get("mode") != "none":
                        report["problems"].append(
                            "base resolve_jepa_config mode != none")
                    continue
                expected = schema.arm_jepa_config(arm, seed)
                if resolved != expected:
                    report["problems"].append(
                        f"schema/trainer jepa_config mismatch arm={arm}")
    except Exception as exc:  # noqa: BLE001
        report["problems"].append(f"cpu audit failed: {exc!r}")
    finally:
        torch.random.set_rng_state(state)
    report["ok"] = not report["problems"]
    return report


# ---------------------------------------------------------------------------
# Checkpoint / data-order inspection
# ---------------------------------------------------------------------------
def initial_trunk_hash_for_config(model_cfg: dict, seed: int) -> str:
    import torch
    from atomzero.jepa_lm import hash_state_dict
    from atomzero.transformer import TransformerLM

    state = torch.random.get_rng_state()
    try:
        torch.manual_seed(int(seed))
        model = TransformerLM.from_config(dict(model_cfg))
        return hash_state_dict(model.state_dict())
    finally:
        torch.random.set_rng_state(state)


def replay_sampler_order(data_len: int, seq: int, seed: int,
                         draws: int) -> dict:
    from research.train_dense_lm import ChunkSampler

    sampler = ChunkSampler(int(data_len), int(seq), int(seed), val_chunks=64)
    starts: list[int] = []
    for _ in range(int(draws)):
        starts.append(int(sampler.next_start()))
    digest = hashlib.sha256()
    for s in starts:
        digest.update(int(s).to_bytes(8, "little", signed=False))
    final_state = sampler.state()
    return {
        "draws": int(draws),
        "seq": int(seq),
        "seed": int(seed),
        "sampler_state": final_state,
        "sampler_state_sha256": stable_sha256(final_state),
        "data_order_hash": digest.hexdigest(),
        "first_draw": starts[0] if starts else None,
        "last_draw": starts[-1] if starts else None,
        "epoch": int(sampler.epoch),
        "index": int(sampler.index),
    }


def replay_for_cfg(cfg: dict, seed: int) -> dict:
    draws = (schema.EXPECTED_STEPS * schema.EXPECTED_GRAD_ACCUM
             * schema.EXPECTED_BATCH)
    return replay_sampler_order(
        schema.EXPECTED_SHARD_TOKENS, schema.EXPECTED_SEQ, int(seed), draws)


def _expected_optimizer_config() -> dict:
    r = schema.P15_RECIPE
    return {
        "muon_lr": float(r["muon_lr"]),
        "muon_momentum": float(r["muon_momentum"]),
        "muon_ns_steps": int(r["muon_ns_steps"]),
        "muon_nesterov": bool(r["muon_nesterov"]),
        "muon_wd": float(r["muon_wd"]),
        "muon_scale": r["muon_scale"],
        "betas": [float(b) for b in r["adamw_betas"]],
        "eps": float(r["adamw_eps"]),
        "weight_decay": float(r["adamw_weight_decay"]),
    }


def inspect_checkpoint_basic(model_pt: Path, arm: str, cfg: dict) -> dict:
    import torch

    model_pt = Path(model_pt)
    if not model_pt.is_file():
        raise RunnerError(f"checkpoint missing: {model_pt}")
    try:
        ckpt = torch.load(model_pt, map_location="cpu",
                          weights_only=False)
    except Exception as exc:  # noqa: BLE001
        raise RunnerError(f"cannot load checkpoint: {exc!r}") from exc
    if not isinstance(ckpt, dict):
        raise RunnerError("checkpoint is not a dict")
    for key in ("config", "state", "step", "total_steps", "seen",
                "optimizer_name", "optimizer", "sampler", "warmup",
                "base_lr"):
        if key not in ckpt:
            raise RunnerError(f"checkpoint missing key {key}")
    if ckpt.get("config") != schema.P15_MODEL:
        raise RunnerError("checkpoint config != frozen P15_MODEL")
    if not isinstance(ckpt.get("state"), dict) or not ckpt["state"]:
        raise RunnerError("checkpoint state missing/empty")
    if ckpt.get("optimizer_name") != "muon":
        raise RunnerError(
            f"checkpoint optimizer_name {ckpt.get('optimizer_name')!r} != "
            "'muon'")
    if int(ckpt.get("warmup", -1)) != schema.EXPECTED_WARMUP:
        raise RunnerError("checkpoint warmup mismatch")
    try:
        if not math.isclose(float(ckpt.get("base_lr")), schema.EXPECTED_LR,
                            rel_tol=1e-12, abs_tol=0.0):
            raise RunnerError("checkpoint base_lr mismatch")
    except (TypeError, ValueError) as exc:
        raise RunnerError("checkpoint base_lr invalid") from exc
    step = ckpt.get("step")
    seen = ckpt.get("seen")
    total_steps = ckpt.get("total_steps")
    if not all(schema.strict_int(x) for x in (step, seen, total_steps)):
        raise RunnerError("checkpoint step/seen/total_steps invalid")
    if total_steps != schema.EXPECTED_STEPS:
        raise RunnerError(
            f"checkpoint total_steps {total_steps} != {schema.EXPECTED_STEPS}")
    if step < 0 or step > schema.EXPECTED_STEPS:
        raise RunnerError(f"checkpoint step out of range: {step}")
    if seen != step * schema.EXPECTED_TOKENS_PER_STEP:
        raise RunnerError(
            f"checkpoint seen {seen} != step*{schema.EXPECTED_TOKENS_PER_STEP}")
    block_keys = (
        "jepa_config", "jepa_head", "jepa_head_optimizer", "trunk_params",
        "head_params", "ema_projector_params", "extra_params_incl_frozen",
        "total_trainable_params", "initial_trunk_hash", "final_trunk_hash",
        "jepa_optimizer_groups")
    jepa_cfg = ckpt.get("jepa_config")
    is_lc = arm in ("lc_dyn", "lc_perm")
    if arm == "base":
        if any(k in ckpt for k in block_keys):
            raise RunnerError(
                "mode none checkpoint contains BlockJEPA payload fields")
        if "decoder_params" in ckpt:
            raise RunnerError("base checkpoint contains decoder fields")
    else:
        if not isinstance(jepa_cfg, dict):
            raise RunnerError("block checkpoint missing jepa_config")
        expected_schema = (
            "atomzero.jepa_block_dec.config.v1" if is_lc else
            "atomzero.jepa_block.config.v1")
        if jepa_cfg.get("schema") != expected_schema or \
                jepa_cfg.get("mode") != \
                schema.arm_spec(arm)["trainer_jepa_mode"]:
            raise RunnerError("block checkpoint jepa_config mode mismatch")
        if not isinstance(ckpt.get("jepa_head"), dict):
            raise RunnerError("block checkpoint missing jepa_head state")
        if is_lc:
            if not schema.strict_int(ckpt.get("decoder_params")):
                raise RunnerError("LC checkpoint missing decoder_params")
        elif "decoder_params" in ckpt:
            raise RunnerError("blj_only checkpoint has decoder fields")
    return {
        "step": step, "seen": seen, "total_steps": total_steps,
        "model_sha256": sha256_file(model_pt),
        "model_size": model_pt.stat().st_size,
        "checkpoint": ckpt,
    }


def inspect_checkpoint_full(model_pt: Path, arm: str, seed: int, cfg: dict,
                            *, expected_initial_hash: str | None = None,
                            replay: dict | None = None) -> dict:
    import torch
    from atomzero.jepa_block import (
        BlockJepaHead, count_all_params, count_ema_params,
        count_trainable_params,
    )
    from atomzero.jepa_block_dec import BlockJepaDecHead
    from atomzero.jepa_lm import hash_state_dict
    from atomzero.transformer import TransformerLM

    basic = inspect_checkpoint_basic(model_pt, arm, cfg)
    ckpt = basic["checkpoint"]
    if basic["step"] != schema.EXPECTED_STEPS or \
            basic["seen"] != schema.EXPECTED_TOKENS:
        raise RunnerError(
            f"checkpoint incomplete: step={basic['step']} "
            f"seen={basic['seen']}")
    model = TransformerLM.from_config(dict(schema.P15_MODEL))
    try:
        model.load_state_dict(ckpt["state"], strict=True)
    except RuntimeError as exc:
        raise RunnerError(
            f"checkpoint trunk state is not strict-loadable: {exc}") from exc
    trunk_params = int(sum(p.numel() for p in model.parameters()))
    if trunk_params != schema.P15_TRUNK_PARAMS:
        raise RunnerError(
            f"checkpoint trunk params {trunk_params} != "
            f"{schema.P15_TRUNK_PARAMS}")
    if set(ckpt["state"]) != set(model.state_dict()):
        raise RunnerError("checkpoint state keys != trunk state keys")
    final_hash = hash_state_dict(ckpt["state"])
    saved_opt_cfg = ckpt.get("optimizer_config")
    expected_opt = _expected_optimizer_config()
    if not isinstance(saved_opt_cfg, dict):
        raise RunnerError("checkpoint optimizer_config missing")
    for key, want in expected_opt.items():
        old = saved_opt_cfg.get(key)
        if key == "betas":
            if tuple(float(x) for x in old or []) != tuple(want):
                raise RunnerError("checkpoint optimizer betas mismatch")
        elif key == "muon_nesterov":
            if bool(old) != want:
                raise RunnerError("checkpoint optimizer nesterov mismatch")
        elif key == "muon_scale":
            if str(old) != str(want):
                raise RunnerError("checkpoint optimizer scale mismatch")
        else:
            try:
                if not math.isclose(float(old), float(want), rel_tol=1e-12,
                                    abs_tol=0.0):
                    raise RunnerError(
                        f"checkpoint optimizer {key} mismatch")
            except (TypeError, ValueError) as exc:
                raise RunnerError(
                    f"checkpoint optimizer {key} invalid") from exc
    if replay is None:
        replay = replay_for_cfg(cfg, seed)
    saved_sampler = ckpt.get("sampler")
    if saved_sampler != replay["sampler_state"]:
        raise RunnerError(
            "checkpoint sampler state != deterministic data-order replay")
    saved_samplers = ckpt.get("samplers")
    if not isinstance(saved_samplers, list) or len(saved_samplers) != 1 or \
            saved_samplers[0] != replay["sampler_state"]:
        raise RunnerError("checkpoint samplers[0] != replayed sampler state")
    actual_sampler_sha = stable_sha256(saved_sampler)
    if actual_sampler_sha != replay["sampler_state_sha256"]:
        raise RunnerError("checkpoint sampler state hash mismatch")
    spec = schema.arm_spec(arm)
    payload_initial = ckpt.get("initial_trunk_hash")
    payload_final = ckpt.get("final_trunk_hash")
    head_params = 0
    ema_params = 0
    extra_params = 0
    decoder_params = 0
    jepa_head_ok = False
    if arm == "base":
        if payload_initial is not None or payload_final is not None:
            raise RunnerError("base checkpoint has JEPA hash fields")
        initial_hash = expected_initial_hash
    else:
        expected_jepa = schema.arm_jepa_config(arm, seed)
        if ckpt.get("jepa_config") != expected_jepa:
            raise RunnerError("checkpoint jepa_config != expected arm config")
        if not isinstance(payload_initial, str) or \
                not schema.is_hex64(payload_initial):
            raise RunnerError("checkpoint initial_trunk_hash invalid")
        if payload_final != final_hash:
            raise RunnerError(
                "checkpoint final_trunk_hash != hashed trunk state")
        if ckpt.get("trunk_params") != schema.P15_TRUNK_PARAMS:
            raise RunnerError("checkpoint trunk_params mismatch")
        if ckpt.get("head_params") != spec["expected_head_params"]:
            raise RunnerError("checkpoint head_params mismatch")
        if arm in ("lc_dyn", "lc_perm"):
            if ckpt.get("decoder_params") != \
                    spec["expected_decoder_params"]:
                raise RunnerError("checkpoint decoder_params mismatch")
        elif "decoder_params" in ckpt:
            raise RunnerError("blj_only checkpoint has decoder_params")
        if ckpt.get("ema_projector_params") != \
                spec["expected_ema_projector_params"]:
            raise RunnerError("checkpoint ema_projector_params mismatch")
        if ckpt.get("extra_params_incl_frozen") != \
                spec["expected_extra_params_incl_frozen"]:
            raise RunnerError("checkpoint extra_params_incl_frozen mismatch")
        if ckpt.get("total_trainable_params") != \
                spec["expected_total_trainable_params"]:
            raise RunnerError("checkpoint total_trainable_params mismatch")
        head_state = ckpt.get("jepa_head")
        if not isinstance(head_state, dict):
            raise RunnerError("checkpoint jepa_head missing")
        jepa_cfg = ckpt["jepa_config"]
        head_cfg = jepa_cfg.get("head") or {}
        is_lc_arm = arm in ("lc_dyn", "lc_perm")
        head_cls = BlockJepaDecHead if is_lc_arm else BlockJepaHead
        head = head_cls(
            schema.P15_MODEL["dim"], int(head_cfg.get("proj_dim", 64)),
            int(head_cfg.get("pred_hidden", 64)))
        if set(head_state) != set(head.state_dict()):
            raise RunnerError("checkpoint jepa_head keys mismatch")
        try:
            head.load_state_dict(head_state, strict=True)
        except RuntimeError as exc:
            raise RunnerError(f"checkpoint jepa_head load failed: {exc}") \
                from exc
        for param in head.ema_projector.parameters():
            param.requires_grad_(False)
        head_params = count_trainable_params(head)
        ema_params = count_ema_params(head)
        extra_params = count_all_params(head)
        expected_head = (
            schema.P15_LC_HEAD_PARAMS if is_lc_arm else
            schema.P15_HEAD_PARAMS)
        expected_extra = (
            schema.P15_LC_EXTRA_PARAMS_INCL_FROZEN if is_lc_arm else
            schema.P15_EXTRA_PARAMS_INCL_FROZEN)
        if head_params != expected_head:
            raise RunnerError(
                f"checkpoint loaded head params {head_params} != "
                f"{expected_head}")
        if ema_params != schema.P15_EMA_PARAMS:
            raise RunnerError(
                f"checkpoint EMA params {ema_params} != "
                f"{schema.P15_EMA_PARAMS}")
        if extra_params != expected_extra:
            raise RunnerError("checkpoint extra params mismatch")
        if any("tok" in k or "embed" in k for k in head_state):
            raise RunnerError("checkpoint jepa_head owns embedding params")
        if is_lc_arm:
            decoder_params = int(sum(
                p.numel() for p in head.decoder.parameters()))
            if decoder_params != schema.P15_DECODER_PARAMS:
                raise RunnerError("checkpoint decoder params count mismatch")
        jepa_head_ok = True
        head_opt = ckpt.get("jepa_head_optimizer")
        if not isinstance(head_opt, dict) or \
                not isinstance(head_opt.get("param_groups"), list) or \
                len(head_opt["param_groups"]) != 1:
            raise RunnerError("checkpoint jepa_head_optimizer malformed")
        group = head_opt["param_groups"][0]
        if tuple(float(x) for x in group.get("betas", [])) != (0.9, 0.95):
            raise RunnerError("head optimizer betas mismatch")
        if not math.isclose(float(group.get("weight_decay")),
                            0.1, rel_tol=1e-12, abs_tol=0.0):
            raise RunnerError("head optimizer weight_decay mismatch")
        if not math.isclose(float(group.get("eps")),
                            1e-8, rel_tol=1e-12, abs_tol=0.0):
            raise RunnerError("head optimizer eps mismatch")
        expected_tensors = 12 if is_lc_arm else 10
        opt_params = group.get("params")
        if not isinstance(opt_params, list) or \
                len(opt_params) != expected_tensors:
            raise RunnerError(
                f"head optimizer param count tensors != {expected_tensors} "
                "(EMA excluded)")
        if len(head_opt.get("state") or {}) != expected_tensors:
            raise RunnerError("head optimizer state missing trainable steps")
        groups_meta = ckpt.get("jepa_optimizer_groups")
        if not isinstance(groups_meta, dict):
            raise RunnerError("checkpoint jepa_optimizer_groups missing")
        if groups_meta.get("head_params_excluded_from_muon") is not True or \
                groups_meta.get(
                    "ema_projector_excluded_from_optimizer") is not True:
            raise RunnerError(
                "checkpoint head/EMA exclusion metadata mismatch")
        trunk_meta = groups_meta.get("trunk")
        head_meta = groups_meta.get("head")
        if not isinstance(trunk_meta, dict) or \
                trunk_meta.get("optimizer") != "muon" or \
                trunk_meta.get("param_count") != schema.P15_TRUNK_PARAMS or \
                trunk_meta.get("muon_group_count") != 1 or \
                trunk_meta.get("adamw_group_count") != 1:
            raise RunnerError("checkpoint trunk optimizer group metadata "
                              "mismatch")
        if not isinstance(head_meta, dict) or \
                head_meta.get("optimizer") != "AdamW" or \
                head_meta.get("param_count") != expected_head or \
                not math.isclose(float(head_meta.get("base_lr")),
                                 0.0006, rel_tol=1e-12, abs_tol=0.0) or \
                head_meta.get("excluded_from_muon") is not True or \
                head_meta.get("ema_projector_params") != \
                schema.P15_EMA_PARAMS or \
                head_meta.get("ema_projector_excluded") is not True or \
                not math.isclose(float(head_meta.get("ema_decay")),
                                 0.996, rel_tol=1e-12, abs_tol=0.0):
            raise RunnerError("checkpoint head optimizer metadata mismatch")
        if is_lc_arm:
            if head_meta.get("decoder_params") != decoder_params or \
                    not math.isclose(float(head_meta.get("decoder_weight")),
                                     0.1, rel_tol=1e-12, abs_tol=0.0):
                raise RunnerError(
                    "checkpoint LC head decoder metadata mismatch")
        if expected_initial_hash is not None and \
                payload_initial != expected_initial_hash:
            raise RunnerError(
                "checkpoint initial_trunk_hash != recomputed P15 init hash")
        initial_hash = payload_initial
    return {
        "model_sha256": basic["model_sha256"],
        "model_size": basic["model_size"],
        "trunk_params": trunk_params,
        "head_params": head_params,
        "decoder_params": decoder_params,
        "ema_projector_params": ema_params,
        "extra_params_incl_frozen": extra_params,
        "total_trainable_params": trunk_params + head_params,
        "final_trunk_hash": final_hash,
        "initial_trunk_hash": initial_hash,
        "payload_initial_trunk_hash": payload_initial if arm != "base" else None,
        "payload_final_trunk_hash": payload_final if arm != "base" else None,
        "jepa_head_loaded_ok": jepa_head_ok,
        "jepa_payload_verified": True,
        "isolated_load_ok": True,
        "sampler_state_sha256": actual_sampler_sha,
        "data_order_hash": replay["data_order_hash"],
        "data_order_replay": {
            "draws": replay["draws"], "seq": replay["seq"],
            "seed": replay["seed"],
            "sampler_state_sha256": replay["sampler_state_sha256"],
            "data_order_hash": replay["data_order_hash"],
            "first_draw": replay["first_draw"],
            "last_draw": replay["last_draw"],
            "epoch": replay["epoch"], "index": replay["index"],
        },
    }


def classify_existing_run(run_dir: Path, arm: str, seed: int, cfg: dict
                          ) -> dict:
    run_dir = Path(run_dir)
    if not run_dir.exists():
        return {"action": "fresh", "reason": "no artifacts"}
    if not run_dir.is_dir():
        return {"action": "fail", "reason": "run path is not a directory"}
    entries = {p.name for p in run_dir.iterdir()}
    if not entries:
        return {"action": "fresh", "reason": "empty run dir"}
    allowed_top = {"run.json", "eval.json", "train.log", "eval.log", "ckpt"}
    extra = sorted(entries - allowed_top)
    if extra:
        return {"action": "fail",
                "reason": f"unexpected files in run dir: {extra}"}
    run_json = run_dir / "run.json"
    eval_json = run_dir / "eval.json"
    ckpt_dir = run_dir / "ckpt"
    model_pt = ckpt_dir / "model.pt"
    if run_json.exists() or eval_json.exists():
        valid, problems, _rec = schema.validate_run_artifacts(
            run_dir, arm, seed, cfg)
        if valid:
            return {"action": "skip", "reason": "complete valid artifacts"}
        return {"action": "fail",
                "reason": "existing run.json/eval.json invalid: "
                          + "; ".join(problems[:6])}
    if ckpt_dir.exists() and not ckpt_dir.is_dir():
        return {"action": "fail", "reason": "ckpt path is not a directory"}
    if ckpt_dir.is_dir():
        extra_ckpt = sorted(
            {p.name for p in ckpt_dir.iterdir()}
            - {"model.pt", "model.prev.pt", "train_log.jsonl"})
        if extra_ckpt:
            return {"action": "fail",
                    "reason": f"unexpected files in ckpt dir: {extra_ckpt}"}
    if not model_pt.is_file():
        if entries == {"ckpt"} or entries <= {"train.log", "ckpt"}:
            return {"action": "fresh",
                    "reason": "incomplete run without checkpoint"}
        return {"action": "fresh", "reason": "train/eval logs only"}
    try:
        basic = inspect_checkpoint_basic(model_pt, arm, cfg)
    except RunnerError as exc:
        return {"action": "fail",
                "reason": f"existing checkpoint invalid: {exc}"}
    if basic["step"] < schema.EXPECTED_STEPS:
        return {"action": "fail",
                "reason": (f"partial checkpoint step={basic['step']} fails "
                           "closed: mid-run resume unsupported"),
                "step": basic["step"]}
    if basic["step"] == schema.EXPECTED_STEPS and \
            basic["seen"] == schema.EXPECTED_TOKENS:
        return {"action": "reuse_checkpoint",
                "reason": "complete checkpoint without eval/run artifacts",
                "step": basic["step"]}
    return {"action": "fail",
            "reason": f"unexpected checkpoint step/seen "
                      f"{basic['step']}/{basic['seen']}"}


# ---------------------------------------------------------------------------
# Subprocess wrappers
# ---------------------------------------------------------------------------
def run_external(cmd: list[str], cwd: Path, env: dict,
                 log_path: Path) -> tuple[int, str]:
    try:
        res = subprocess.run(
            cmd, cwd=str(cwd), env=env, capture_output=True, timeout=None)
        rc = int(res.returncode)
        raw = (res.stdout or b"") + (b"\n" if res.stderr else b"") + (
            res.stderr or b"")
    except Exception as exc:  # noqa: BLE001
        rc = 127
        raw = f"subprocess failed: {exc!r}".encode("utf-8", "replace")
    text = ascii_safe(raw.decode("utf-8", errors="replace"))
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="ascii", newline="\n") as fh:
        fh.write(text)
        if not text.endswith("\n"):
            fh.write("\n")
    return rc, text


def _query_gpu_mem_mib() -> float | None:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3)
        if res.returncode != 0:
            return None
        vals = []
        for line in res.stdout.splitlines():
            line = line.strip()
            if line:
                try:
                    vals.append(float(line))
                except ValueError:
                    pass
        return max(vals) if vals else None
    except Exception:  # noqa: BLE001
        return None


class GpuMemorySampler:
    def __init__(self, interval: float = 1.0):
        self.interval = max(0.2, float(interval))
        self._stop = threading.Event()
        self._peak: float | None = None
        self._thread: threading.Thread | None = None

    def _run(self):
        while not self._stop.is_set():
            value = _query_gpu_mem_mib()
            if value is not None:
                if self._peak is None or value > self._peak:
                    self._peak = value
            self._stop.wait(self.interval)

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> float | None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        return self._peak


def run_train_subprocess(cmd: list[str], workspace: Path, env: dict,
                         log_path: Path) -> tuple[int, str]:
    return run_external(cmd, workspace, env, log_path)


def run_eval_subprocess(cmd: list[str], workspace: Path, env: dict,
                        log_path: Path) -> tuple[int, str]:
    return run_external(cmd, workspace, env, log_path)


# ---------------------------------------------------------------------------
# Preflight
# ---------------------------------------------------------------------------
def preflight(cfg: dict, cfg_path: Path, workspace: Path,
              raw_bytes: bytes | None = None, *,
              run_seed_scan: bool = True, check_help: bool = True,
              check_source_pins: bool = True,
              check_params: bool = True) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    report: dict = {
        "ok": False, "problems": problems, "warnings": warnings,
        "config_path": str(cfg_path), "workspace": str(workspace),
        "config_sha256": sha256_bytes(raw_bytes) if raw_bytes else None,
        "config_sha256_lf": (schema.lf_normalized_sha256(raw_bytes)
                             if raw_bytes else None),
        "config_canonical_sha256": schema.canonical_json_sha256(cfg),
        "cuda_available": None,
    }
    cfg_problems = schema.validate_config(cfg)
    if raw_bytes is not None:
        cfg_problems += schema.frozen_config_problems(cfg, raw_bytes)
    else:
        cfg_problems.append("config bytes missing")
    problems.extend(cfg_problems)
    source_ok = True
    if check_source_pins:
        pin_problems = schema.verify_source_pins(cfg, workspace)
        problems.extend(pin_problems)
        report["source_pins_ok"] = not pin_problems
    else:
        report["source_pins_ok"] = None
    if isinstance(cfg, dict) and cfg.get("source_pins"):
        for rel in cfg["source_pins"]:
            if rel.endswith(".py"):
                path = Path(workspace) / rel
                if not path.is_file():
                    problems.append(f"runtime python missing: {rel}")
                    source_ok = False
                    continue
                try:
                    compile(path.read_text(encoding="utf-8"), str(path),
                            "exec")
                except Exception as exc:  # noqa: BLE001
                    problems.append(f"compile failed for {rel}: {exc!r}")
                    source_ok = False
    report["source_compile_ok"] = source_ok
    manifest_info = None
    try:
        manifest_info = verify_slice_manifest(workspace, cfg)
        report["slice_manifest_ok"] = True
        report["slice_manifest_sha256"] = manifest_info["sha256"]
        report["r19_manifest_sha256"] = manifest_info["r19_manifest_sha256"]
        report["r20_manifest_sha256"] = manifest_info[
            "r20_manifest_sha256"]
    except Exception as exc:  # noqa: BLE001
        report["slice_manifest_ok"] = False
        problems.append(str(exc))
    try:
        tok_path = find_tokenizer(workspace, cfg)
        report["tokenizer"] = verify_tokenizer_path(tok_path)
        report["tokenizer_ok"] = True
    except Exception as exc:  # noqa: BLE001
        report["tokenizer_ok"] = False
        problems.append(str(exc))
    try:
        report["corpus_local_check"] = check_local_corpus(
            workspace, cfg, verify_sha=False)
    except Exception as exc:  # noqa: BLE001
        report["corpus_local_check"] = {"error": str(exc)}
        problems.append(f"corpus local check failed: {exc}")
    seed_scan = None
    if run_seed_scan:
        try:
            seed_scan = scan_seed_freshness(workspace, cfg)
            report["seed_scan_ok"] = bool(seed_scan.get("ok"))
            report["seed_scan_summary"] = {
                "ok": seed_scan.get("ok"),
                "forbidden_hit_count": len(seed_scan.get("forbidden_hits",
                                                         [])),
                "allowlisted_hit_count": seed_scan.get(
                    "allowlisted_hit_count"),
                "coverage": seed_scan.get("coverage"),
            }
            report["seed_scan"] = seed_scan
            if not seed_scan.get("ok"):
                problems.append(
                    "seed freshness scan failed: "
                    f"{len(seed_scan.get('forbidden_hits', []))} forbidden "
                    "hits")
        except Exception as exc:  # noqa: BLE001
            report["seed_scan_ok"] = False
            problems.append(f"seed freshness scan error: {exc!r}")
    else:
        report["seed_scan_ok"] = None
    if isinstance(cfg, dict) and cfg.get("arms"):
        for arm in schema.EXPECTED_ARMS:
            if not cfg.get("seeds"):
                continue
            flags = schema.expected_trainer_flags(arm, cfg["seeds"][0])
            if arm == "base" and any(f.startswith("--jepa") or
                                     f.startswith("--block") or
                                     f == "--ema-decay" or
                                     f.startswith("--proj") or
                                     f.startswith("--pred") for f in flags):
                problems.append("base arm flags contain block JEPA flags")
            if arm != "base":
                for required in (
                        "--jepa-mode", "--jepa-weight",
                        "--jepa-sigreg-weight", "--block-size", "--proj-dim",
                        "--pred-hidden", "--ema-decay"):
                    if required not in flags:
                        problems.append(f"{arm} flags missing {required}")
            if arm == "blj_only" and "--jepa-dec-weight" in flags:
                problems.append("blj_only flags must not contain decoder flags")
            if arm in ("lc_dyn", "lc_perm"):
                if "--jepa-dec-weight" not in flags or \
                        flags[flags.index("--jepa-dec-weight") + 1] != "0.1":
                    problems.append(
                        f"{arm} flags must set --jepa-dec-weight 0.1")
    if check_params:
        audit = cpu_param_audit(cfg)
        report["param_audit"] = audit
        if not audit["ok"]:
            problems.extend(audit["problems"])
    if check_help:
        help_problems = audit_cli_help(workspace, cfg)
        report["help_problems"] = help_problems
        problems.extend(help_problems)
    try:
        import torch
        report["cuda_available"] = bool(torch.cuda.is_available())
    except Exception:  # noqa: BLE001
        report["cuda_available"] = False
    report["ok"] = not problems
    return report


# ---------------------------------------------------------------------------
# Per-run execution
# ---------------------------------------------------------------------------
def _final_train_log_row(log_path: Path) -> tuple[dict | None, str, list[dict]]:
    raw = log_path.read_bytes()
    sha = sha256_bytes(raw)
    text = raw.decode("utf-8", errors="replace")
    rows = []
    final = None
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            obj = strict_json_loads(s, "train_log_line")
        except ValueError:
            continue
        if isinstance(obj, dict) and "step" in obj and "loss" in obj:
            rows.append(obj)
            final = obj
    return final, sha, rows


def _probe_summary(probe: dict) -> dict:
    return {
        "pred_effective_rank": probe["pred_effective_rank"],
        "pred_energy_fraction": probe["pred_energy_fraction"],
        "pred_mean_cosine": probe["pred_mean_cosine"],
        "target_effective_rank": probe["target_effective_rank"],
        "target_energy_fraction": probe["target_energy_fraction"],
        "target_mean_cosine": probe["target_mean_cosine"],
        "prediction_gain": probe["prediction_gain"],
        "block_loss": probe["block_loss"],
        "copy_loss": probe["copy_loss"],
        "valid_pairs": probe["valid_pairs"],
    }


def _decoder_probe_summary(probe: dict) -> dict:
    return {
        "decoder_ce_truthful": probe["decoder_ce_truthful"],
        "decoder_ce_permuted": probe["decoder_ce_permuted"],
        "decoder_uniform_ce": probe["decoder_uniform_ce"],
        "decoder_ce_gain_vs_uniform": probe["decoder_ce_gain_vs_uniform"],
        "decoder_top1_accuracy": probe["decoder_top1_accuracy"],
        "decoder_top5_accuracy": probe["decoder_top5_accuracy"],
        "target_token_entropy": probe["target_token_entropy"],
        "valid_pairs": probe["valid_pairs"],
    }


def execute_run(cfg: dict, cfg_path: Path, cfg_raw: bytes, workspace: Path,
                artifacts_root: Path, manifest_info: dict,
                tokenizer_info: dict, corpus_meta: dict,
                seed_scan_info: dict, seed_scan_sha: str,
                arm: str, seed: int, index: int,
                logfile: Path | None, *,
                initial_hash_cache: dict | None = None,
                replay_cache: dict | None = None,
                device: str = "cuda") -> dict:
    run_id = schema.run_id_for(arm, seed)
    run_dir = Path(artifacts_root) / run_id
    ckpt_dir = run_dir / "ckpt"
    model_pt = ckpt_dir / "model.pt"
    eval_json = run_dir / "eval.json"
    run_json = run_dir / "run.json"
    initial_hash_cache = initial_hash_cache if initial_hash_cache is not None \
        else {}
    replay_cache = replay_cache if replay_cache is not None else {}
    state = classify_existing_run(run_dir, arm, seed, cfg)
    action = state["action"]
    if action == "fail":
        raise RunnerError(f"run {run_id} existing artifacts invalid: "
                          f"{state['reason']}")
    if action == "skip":
        valid, problems, rec = schema.validate_run_artifacts(
            run_dir, arm, seed, cfg)
        if not valid:
            raise RunnerError(
                f"run {run_id} skip validation failed: {problems[:4]}")
        recorded_seed_scan_sha = rec["run"].get("seed_scan_sha256")
        if recorded_seed_scan_sha != seed_scan_sha:
            raise RunnerError(
                f"run {run_id} seed_scan_sha256 mismatch: "
                f"{recorded_seed_scan_sha} != {seed_scan_sha}")
        log(f"run {run_id} SKIP complete valid artifacts", logfile)
        return {"action": "skip", "run_id": run_id,
                "eval_loss": rec["run"].get("eval_loss"),
                "record": rec}
    if seed not in initial_hash_cache:
        initial_hash_cache[seed] = initial_trunk_hash_for_config(
            schema.P15_MODEL, seed)
    expected_init = initial_hash_cache[seed]
    if seed not in replay_cache:
        replay_cache[seed] = replay_for_cfg(cfg, seed)
    replay = replay_cache[seed]
    run_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        str(workspace), str(workspace / "src"),
        env.get("PYTHONPATH", "")])
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    corpus_abs = Path(workspace) / cfg["corpus"]["local_shard_path"]
    tok_abs = Path(tokenizer_info["path"])
    manifest_abs = Path(manifest_info["path"])
    slices_dir = Path(artifacts_root) / "slices"
    wall0 = time.time()
    peak_memory_mib = None
    if action == "fresh":
        cmd = build_train_cmd(
            workspace, cfg, arm, seed, corpus_abs, ckpt_dir, resume=False)
        log(f"run {run_id} train start action={action} "
            f"cmd={' '.join(cmd)}", logfile)
        mem_sampler = GpuMemorySampler().start()
        try:
            rc, _text = run_train_subprocess(
                cmd, workspace, env, run_dir / "train.log")
        finally:
            peak_memory_mib = mem_sampler.stop()
        if rc != 0:
            raise RunnerError(f"run {run_id} trainer exited rc={rc}")
        if not model_pt.is_file():
            raise RunnerError(f"run {run_id} trainer produced no model.pt")
        log(f"run {run_id} train finished rc=0 "
            f"peak_memory_mib={peak_memory_mib}", logfile)
    else:
        log(f"run {run_id} REUSE complete checkpoint (eval only)", logfile)
    ckpt_info = inspect_checkpoint_full(
        model_pt, arm, seed, cfg, expected_initial_hash=expected_init,
        replay=replay)
    train_log_path = ckpt_dir / "train_log.jsonl"
    if not train_log_path.is_file():
        raise RunnerError(f"run {run_id} missing train_log.jsonl")
    final_row, train_log_sha, all_rows = _final_train_log_row(train_log_path)
    if final_row is None:
        raise RunnerError(f"run {run_id} train_log has no loss rows")
    if final_row.get("step") != schema.EXPECTED_STEPS or \
            final_row.get("tokens") != schema.EXPECTED_TOKENS:
        raise RunnerError(
            f"run {run_id} train_log final step/tokens mismatch: "
            f"{final_row.get('step')}/{final_row.get('tokens')}")
    for row in all_rows:
        if not schema.finite_number(row.get("loss")):
            raise RunnerError(f"run {run_id} non-finite train loss row")
    if not math.isfinite(float(final_row.get("loss"))):
        raise RunnerError(f"run {run_id} non-finite final loss")
    train_wall = round(max(time.time() - wall0, 1e-3), 2)
    eval_tmp = run_dir / "eval.json.tmp"
    eval_cmd = build_eval_cmd(
        workspace, cfg, ckpt_dir, corpus_abs, tok_abs, manifest_abs,
        slices_dir, eval_tmp, device=device)
    log(f"run {run_id} eval start cmd={' '.join(eval_cmd)}", logfile)
    rc, _text = run_eval_subprocess(
        eval_cmd, workspace, env, run_dir / "eval.log")
    if rc != 0:
        raise RunnerError(f"run {run_id} eval exited rc={rc}")
    if not eval_tmp.is_file():
        raise RunnerError(f"run {run_id} eval produced no output JSON")
    try:
        eval_raw = eval_tmp.read_bytes()
        eval_obj = strict_json_loads(eval_raw, "eval.json")
    except ValueError as exc:
        raise RunnerError(f"run {run_id} eval JSON invalid: {exc}") from exc
    problems = schema.validate_eval_report(
        eval_obj, arm, seed, cfg,
        checkpoint_sha256=ckpt_info["model_sha256"])
    if problems:
        raise RunnerError(
            f"run {run_id} eval validation failed: " + "; ".join(problems[:8]))
    os.replace(eval_tmp, eval_json)
    eval_sha = sha256_bytes(eval_raw)
    dev = eval_obj["slice_results"][schema.EXPECTED_SLICE_NAME]
    probes = eval_obj.get("probes")
    probe_summary = None
    fresh_probe_summary = None
    if arm != "base":
        probe_summary = _probe_summary(probes)
        fresh_probe_summary = _probe_summary(
            eval_obj["block_probe_fresh_slice"])
    decoder_summary = None
    fresh_decoder_summary = None
    if arm in ("lc_dyn", "lc_perm"):
        decoder_summary = _decoder_probe_summary(
            eval_obj["decoder_probe"])
        fresh_decoder_summary = _decoder_probe_summary(
            eval_obj["decoder_probe_fresh_slice"])
    hp = eval_obj["hidden_probe"]
    hp_fixed = hp["probe"]
    hp_fresh = hp["fresh_slice"]
    hidden_summary = {
        "probe_effective_rank": hp_fixed["effective_rank"],
        "probe_energy_fraction": hp_fixed["energy_fraction"],
        "probe_mean_cosine": hp_fixed["mean_cosine"],
        "probe_samples": hp_fixed["samples"],
        "probe_window_token_sha256": hp["probe_window_token_sha256"],
        "fresh_effective_rank": hp_fresh["effective_rank"],
        "fresh_energy_fraction": hp_fresh["energy_fraction"],
        "fresh_mean_cosine": hp_fresh["mean_cosine"],
        "fresh_samples": hp_fresh["samples"],
        "fresh_windows_sha256": hp["fresh_slice_windows_sha256"],
    }
    exp_params = {
        "trunk": schema.arm_spec(arm)["expected_trunk_params"],
        "head_trainable": schema.arm_spec(arm)["expected_head_params"],
        "decoder": schema.arm_spec(arm)["expected_decoder_params"],
        "ema_projector_frozen":
            schema.arm_spec(arm)["expected_ema_projector_params"],
        "extra_incl_frozen":
            schema.arm_spec(arm)["expected_extra_params_incl_frozen"],
        "total_trainable":
            schema.arm_spec(arm)["expected_total_trainable_params"],
    }
    record = {
        "schema": schema.RUN_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "round": schema.EXPECTED_ROUND,
        "stage": schema.EXPECTED_STAGE,
        "name": schema.EXPECTED_NAME,
        "run_id": run_id,
        "arm": arm,
        "seed": int(seed),
        "order_index": int(index),
        "config_sha256": schema.EXPECTED_CONFIG_SHA256,
        "config_sha256_lf": schema.EXPECTED_CONFIG_SHA256_LF,
        "config_canonical_sha256":
            schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "slice_manifest_sha256": schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "corpus_sha256": schema.EXPECTED_SHARD_SHA256,
        "tokenizer_sha256": schema.EXPECTED_TOKENIZER_SHA256,
        "model_config": schema.P15_MODEL,
        "trainer_flags": schema.expected_trainer_flags(arm, seed),
        "trainer_jepa_mode": schema.arm_spec(arm)["trainer_jepa_mode"],
        "variant": schema.arm_spec(arm)["variant"],
        "expected_trunk_params": exp_params["trunk"],
        "expected_head_params": exp_params["head_trainable"],
        "expected_decoder_params": exp_params["decoder"],
        "expected_ema_projector_params":
            exp_params["ema_projector_frozen"],
        "expected_extra_params_incl_frozen": exp_params["extra_incl_frozen"],
        "expected_total_trainable_params": exp_params["total_trainable"],
        "trunk_params": ckpt_info["trunk_params"],
        "head_params": ckpt_info["head_params"],
        "decoder_params": ckpt_info["decoder_params"],
        "ema_projector_params": ckpt_info["ema_projector_params"],
        "extra_params_incl_frozen": ckpt_info["extra_params_incl_frozen"],
        "total_trainable_params": ckpt_info["total_trainable_params"],
        "expected_params": exp_params,
        "actual_params": {
            "trunk": ckpt_info["trunk_params"],
            "head_trainable": ckpt_info["head_params"],
            "decoder": ckpt_info["decoder_params"],
            "ema_projector_frozen": ckpt_info["ema_projector_params"],
            "extra_incl_frozen": ckpt_info["extra_params_incl_frozen"],
            "total_trainable": ckpt_info["total_trainable_params"],
        },
        "step": schema.EXPECTED_STEPS,
        "tokens": schema.EXPECTED_TOKENS,
        "train_log_final_row": final_row,
        "train_log_sha256": train_log_sha,
        "final_train_loss": float(final_row["loss"]),
        "train_wall_seconds": float(train_wall),
        "tok_s": float(final_row.get("tok_s") or 1.0),
        "peak_memory_mib": peak_memory_mib,
        "peak_rss_mb": None,
        "eval_loss": float(dev["loss"]),
        "e0_loss": float(eval_obj["e0"]["loss"]),
        "eval_dev_slice_sha256": dev["sha256"],
        "probe_summary": probe_summary,
        "block_probe_fresh_slice_summary": fresh_probe_summary,
        "decoder_probe_summary": decoder_summary,
        "decoder_probe_fresh_slice_summary": fresh_decoder_summary,
        "hidden_rank_summary": hidden_summary,
        "checkpoint_file": "ckpt/model.pt",
        "checkpoint_sha256": ckpt_info["model_sha256"],
        "checkpoint_size_bytes": ckpt_info["model_size"],
        "eval_json_sha256": eval_sha,
        "initial_trunk_hash": ckpt_info["initial_trunk_hash"],
        "final_trunk_hash": ckpt_info["final_trunk_hash"],
        "trunk_state_sha256": ckpt_info["final_trunk_hash"],
        "initial_trunk_hash_source": (
            "checkpoint_payload" if arm != "base" else "cpu_instantiation"),
        "payload_initial_trunk_hash":
            ckpt_info["payload_initial_trunk_hash"],
        "payload_final_trunk_hash": ckpt_info["payload_final_trunk_hash"],
        "data_order_hash": ckpt_info["data_order_hash"],
        "sampler_state_sha256": ckpt_info["sampler_state_sha256"],
        "data_order_replay": ckpt_info["data_order_replay"],
        "isolated_load_ok": True,
        "jepa_head_loaded_ok": ckpt_info["jepa_head_loaded_ok"],
        "jepa_payload_verified": True,
        "seed_scan_ok": True,
        "seed_scan_sha256": seed_scan_sha,
        "status": "complete",
    }
    problems = schema.validate_run_record(
        record, arm, seed, cfg, eval_report=eval_obj,
        eval_json_sha256=eval_sha)
    if problems:
        raise RunnerError(
            f"run {run_id} run record validation failed: "
            + "; ".join(problems[:8]))
    atomic_write_json(run_json, record)
    log(f"run {run_id} complete eval_loss={record['eval_loss']:.6f} "
        f"e0_loss={record['e0_loss']:.6f}", logfile)
    return {"action": action, "run_id": run_id,
            "eval_loss": record["eval_loss"], "record": record}


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="")
    ap.add_argument("--workspace", default="")
    ap.add_argument("--preflight-only", action="store_true",
                    help="run CPU preflight (pins/config/seed scan/manifest/"
                         "tokenizer/CLI/params) and exit without training")
    return ap.parse_args(argv)


def resolve_config_path(args, workspace: Path) -> Path:
    if args.config:
        path = Path(args.config)
        if path.is_absolute():
            return path
        cand = workspace / path
        if cand.is_file():
            return cand
        return path.resolve()
    return workspace / schema.EXPECTED_CONFIG_PATH


def main(argv=None) -> int:
    args = parse_args(argv)
    here = Path(__file__).resolve().parents[1]
    cfg_path_hint = Path(args.config) if args.config else None
    workspace = Path(args.workspace) if args.workspace else None
    cfg = None
    if cfg_path_hint is not None:
        probe_path = resolve_config_path(args, here)
        cfg, _err = schema.load_config_file(probe_path)
        if isinstance(cfg, dict) and workspace is None:
            ws = (cfg.get("runner") or {}).get("workspace")
            if isinstance(ws, str) and ws:
                workspace = Path(ws)
    if workspace is None:
        workspace = here
    workspace = workspace.resolve()
    cfg_path = resolve_config_path(args, workspace)
    raw_bytes = None
    try:
        raw_bytes = cfg_path.read_bytes()
    except OSError as exc:
        print(ascii_safe(f"config unreadable: {exc}"), flush=True)
        return 2
    cfg2, err = schema.load_config_file(cfg_path)
    if err or cfg2 is None:
        print(ascii_safe(f"config failed: {err}"), flush=True)
        return 2
    cfg = cfg2
    if args.preflight_only:
        report = preflight(cfg, cfg_path, workspace, raw_bytes)
        print(json.dumps(report, ensure_ascii=True, indent=2,
                         sort_keys=True), flush=True)
        return 0 if report["ok"] else 1
    artifacts_root = workspace / cfg["runner"]["artifacts_root"]
    artifacts_root.mkdir(parents=True, exist_ok=True)
    logfile = artifacts_root / "runner.log"
    status_path = artifacts_root / "status.json"
    STATUS_FIXED.clear()
    STATUS_FIXED.update({
        "schema": "atomzero.jepa_round21.status.v1",
        "harness": schema.EXPECTED_HARNESS,
        "name": schema.EXPECTED_NAME,
        "round": schema.EXPECTED_ROUND,
        "stage": schema.EXPECTED_STAGE,
        "config_sha256": schema.EXPECTED_CONFIG_SHA256,
        "config_sha256_lf": schema.EXPECTED_CONFIG_SHA256_LF,
        "config_canonical_sha256": schema.EXPECTED_CONFIG_CANONICAL_SHA256,
        "slice_manifest_sha256": schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "seeds": list(schema.EXPECTED_SEEDS),
        "arms": list(schema.EXPECTED_ARMS),
        "expected_runs": schema.EXPECTED_RUNS,
        "expected_steps": schema.EXPECTED_STEPS,
        "expected_tokens": schema.EXPECTED_TOKENS,
        "run_order": schema.expected_run_order(),
        "artifacts_root": str(artifacts_root),
    })

    def fail(stage: str, msg: str, **extra) -> int:
        log(f"{stage} failed: {msg}", logfile)
        status = {
            "state": "failed", "stage": stage, "error": msg,
            "errors": [msg], "completed_runs": extra.get(
                "completed_runs", []),
            "failed": extra.get("failed", {}),
            "run_index": extra.get("run_index", 0),
            "total_runs": schema.EXPECTED_RUNS,
            "current_run_id": extra.get("current_run_id"),
            "current_arm": extra.get("current_arm"),
            "current_seed": extra.get("current_seed"),
            "step": extra.get("step", 0),
            "tokens": extra.get("tokens", 0),
        }
        write_status(status_path, **status)
        return 1

    write_status(status_path, state="starting", stage="config",
                 completed_runs=[], failed={}, run_index=0,
                 total_runs=schema.EXPECTED_RUNS, error=None)
    log(f"runner start workspace={workspace} config={cfg_path} "
        f"harness={schema.EXPECTED_HARNESS}", logfile)
    pf = preflight(cfg, cfg_path, workspace, raw_bytes)
    if not pf["ok"]:
        return fail("preflight", "; ".join(pf["problems"][:12]))
    try:
        seed_scan, seed_scan_sha = resolve_seed_scan_artifact(
            artifacts_root, pf["seed_scan"], logfile)
    except Exception as exc:  # noqa: BLE001
        return fail("seed_scan", str(exc))
    if not pf.get("cuda_available"):
        return fail("cuda", "CUDA is required for the Stage0 local pilot")
    write_status(status_path, state="corpus", stage="corpus",
                 completed_runs=[], failed={}, run_index=0,
                 total_runs=schema.EXPECTED_RUNS, error=None)
    try:
        corpus_abs = workspace / cfg["corpus"]["local_shard_path"]
        download_shard(
            cfg["corpus"]["url"], schema.EXPECTED_SHARD_BYTES, corpus_abs,
            logfile,
            chunk=int(cfg["runner"]["download_chunk_bytes"]),
            attempts=int(cfg["runner"]["download_attempts_per_chunk"]))
        corpus_meta = verify_corpus(corpus_abs, cfg, logfile)
        atomic_write_json(artifacts_root / "corpus_meta.json", corpus_meta)
    except Exception as exc:  # noqa: BLE001
        return fail("corpus", str(exc))
    try:
        manifest_info = verify_slice_manifest(workspace, cfg)
        slices_info = ensure_stage0_slice(
            cfg, manifest_info["manifest"],
            artifacts_root / "slices", logfile)
        tokenizer_path = find_tokenizer(workspace, cfg)
        tokenizer_info = verify_tokenizer_path(tokenizer_path)
        atomic_write_json(
            artifacts_root / "preflight.json",
            {k: v for k, v in pf.items() if k != "seed_scan"})
    except Exception as exc:  # noqa: BLE001
        return fail("slices", str(exc))
    log(f"preflight OK seed_scan_sha={seed_scan_sha} "
        f"slice_sha={slices_info['sha256']}", logfile)

    completed_runs: list[str] = []
    failed: dict = {}
    initial_hash_cache: dict = {}
    replay_cache: dict = {}
    order = schema.expected_run_order()
    for index, run_id in enumerate(order):
        arm = run_id.split("_s", 1)[0]
        seed = int(run_id.rsplit("_s", 1)[1])
        arm_dir_check = run_id == schema.run_id_for(arm, seed)
        if not arm_dir_check:
            return fail("run_order", f"malformed run_id {run_id}",
                        completed_runs=completed_runs, failed=failed,
                        run_index=index, current_run_id=run_id,
                        current_arm=arm, current_seed=seed)
        write_status(status_path, state="training", stage="run",
                     completed_runs=list(completed_runs), failed=failed,
                     run_index=index + 1, total_runs=schema.EXPECTED_RUNS,
                     current_run_id=run_id, current_arm=arm,
                     current_seed=seed, step=0, tokens=0, error=None)
        log(f"run {index + 1}/{schema.EXPECTED_RUNS} {run_id} "
            f"arm={arm} seed={seed}", logfile)
        try:
            info = execute_run(
                cfg, cfg_path, raw_bytes, workspace, artifacts_root,
                manifest_info, tokenizer_info, corpus_meta, seed_scan,
                seed_scan_sha, arm, seed, index, logfile,
                initial_hash_cache=initial_hash_cache,
                replay_cache=replay_cache)
        except Exception as exc:  # noqa: BLE001
            failed[run_id] = {"stage": "run", "error": str(exc)}
            return fail("run", f"{run_id}: {exc}",
                        completed_runs=completed_runs, failed=failed,
                        run_index=index + 1, current_run_id=run_id,
                        current_arm=arm, current_seed=seed)
        completed_runs.append(run_id)
        write_status(status_path, state="training", stage="run",
                     completed_runs=list(completed_runs), failed=failed,
                     run_index=index + 1, total_runs=schema.EXPECTED_RUNS,
                     current_run_id=run_id, current_arm=arm,
                     current_seed=seed, step=schema.EXPECTED_STEPS,
                     tokens=schema.EXPECTED_TOKENS,
                     last_eval_loss=info.get("eval_loss"),
                     last_action=info.get("action"), error=None)
    final_problems: list[str] = []
    for run_id, arm, seed in [
            (rid, rid.split("_s", 1)[0], int(rid.rsplit("_s", 1)[1]))
            for rid in order]:
        valid, problems, _rec = schema.validate_run_artifacts(
            artifacts_root / run_id, arm, seed, cfg)
        if not valid:
            final_problems.append(f"{run_id}: {'; '.join(problems[:4])}")
    if final_problems:
        return fail("final_validation", "; ".join(final_problems[:8]),
                    completed_runs=completed_runs, failed=failed,
                    run_index=len(order))
    write_status(status_path, state="completed", stage="done",
                 completed_runs=list(completed_runs), failed={},
                 run_index=schema.EXPECTED_RUNS,
                 total_runs=schema.EXPECTED_RUNS, step=schema.EXPECTED_STEPS,
                 tokens=schema.EXPECTED_TOKENS, error=None)
    log(f"runner complete 12/12 runs artifacts={artifacts_root}", logfile)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
