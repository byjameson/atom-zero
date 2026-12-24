"""Opt-in runner for agent-bridge packets.

The bridge produces a bounded packet; this runner can prepare an isolated git
worktree, optionally invoke a configured external agent command, verify that
only allowed files changed, and run the packet's allowlisted checks. It never
merges, pushes, tags or publishes, and it does not invent an agent: without an
explicit opt-in and a runner command it only prepares the worktree.

    atomzero-agent-run prepare --packet packet.json --opt-in --repo .
    atomzero-agent-run verify --packet packet.json --worktree PATH --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

from atomzero.evaluation import evaluate_gate

__all__ = ["RunnerError", "prepare", "run_packet", "verify"]

_BRANCH_RE = re.compile(r"\A[A-Za-z0-9._/-]{1,80}\Z")
_COMMIT_SHA_RE = re.compile(r"\A(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_CHECK_KINDS = frozenset({"pytest", "aisc", "manual"})


class RunnerError(ValueError):
    pass


def _repository_relative(value: str, label: str) -> None:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise RunnerError(
            f"{label} must be one line without control characters: {value!r}")
    normalized = value.replace("\\", "/")
    windows = PureWindowsPath(value)
    if (windows.drive or windows.root or windows.is_absolute()
            or PurePosixPath(value).is_absolute()
            or normalized.startswith("//")):
        raise RunnerError(f"{label} is not repository-relative: {value}")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") or part != part.rstrip(" .")
           or ":" in part for part in parts):
        raise RunnerError(
            f"{label} must name a repository-relative path: {value}")
    if any(part.startswith("~") for part in parts):
        raise RunnerError(f"{label} must not use '~': {value}")


def _check_entry(value) -> dict:
    if not isinstance(value, str) or not value.strip():
        raise RunnerError("packet.checks entries must be non-empty strings")
    check = value.strip()
    kind, separator, target = check.partition(":")
    kind = kind.strip().lower()
    target = target.strip()
    if not separator or not kind:
        raise RunnerError(f"check must be kind:target: {value}")
    if kind not in _CHECK_KINDS:
        raise RunnerError(f"unknown check kind: {kind}")
    if not target:
        raise RunnerError(f"{kind} check requires a non-empty target")
    _repository_relative(target, "check target")
    return {"name": target, "kind": kind, "target": target, "check": check}


def _packet(packet: dict) -> dict:
    if not isinstance(packet, dict):
        raise RunnerError("packet must be an object")
    if packet.get("requires_human") is not True:
        raise RunnerError("packet is not human-gated")
    if packet.get("auto_start") is not False:
        raise RunnerError("packet must have auto_start false")
    if packet.get("handoff") != "external_agent_harness_only":
        raise RunnerError("packet handoff must be external_agent_harness_only")
    action_id = str(packet.get("action_id") or "").strip()
    if not action_id:
        raise RunnerError("packet.action_id is required")
    files = packet.get("allowed_files")
    checks = packet.get("checks")
    if not isinstance(files, list) or not files:
        raise RunnerError("packet.allowed_files must be a non-empty list")
    if not isinstance(checks, list) or not checks:
        raise RunnerError("packet.checks must be a non-empty list")
    for value in files:
        if not str(value).strip():
            raise RunnerError(
                f"allowed file is not repository-relative: {value}")
        _repository_relative(str(value), "allowed file")
    for value in checks:
        _check_entry(value)
    return packet


def _branch(packet: dict, explicit: str | None) -> str:
    if explicit:
        branch = explicit.strip()
    else:
        action = re.sub(r"[^A-Za-z0-9._-]+", "-", packet["action_id"])
        branch = f"agent/{action}"
    if not _BRANCH_RE.fullmatch(branch):
        raise RunnerError("invalid branch name")
    return branch


def _git(args, cwd, timeout=120):
    completed = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    return completed


def _base_commit(repo, base: str) -> str:
    """Resolve a base revision to a full commit SHA before any git work.

    A leading '-' is rejected so a caller cannot smuggle a git option into
    ``git worktree add`` or ``git diff``. ``rev-parse`` then verifies that the
    revision exists and peels it to a commit; the SHA is the only value passed
    to later git commands.
    """
    value = str(base or "").strip()
    if not value:
        raise RunnerError("base revision is required")
    if value.startswith("-"):
        raise RunnerError(
            f"base revision must not start with '-': {value}")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise RunnerError("base revision contains control characters")
    completed = _git(
        ["rev-parse", "--verify", "--quiet", "--end-of-options",
         f"{value}^{{commit}}"], cwd=repo)
    sha = (completed.stdout or "").strip()
    if completed.returncode != 0 or not _COMMIT_SHA_RE.fullmatch(sha):
        raise RunnerError(f"base revision is not a commit: {value}")
    return sha


def prepare(packet: dict, *, repo_root, base: str = "main",
            worktree_root=None, branch: str | None = None) -> dict:
    """Create an isolated worktree and write the packet inside it."""
    packet = _packet(packet)
    repo = Path(repo_root).expanduser().resolve()
    if not (repo / ".git").exists():
        raise RunnerError(f"not a git repository: {repo}")
    base_commit = _base_commit(repo, base)
    branch = _branch(packet, branch)
    if worktree_root is None:
        worktree = repo.parent / f"atom-zero-{branch.replace('/', '-')}"
    else:
        worktree = Path(worktree_root).expanduser().resolve()
    if worktree.exists():
        raise RunnerError(f"worktree already exists: {worktree}")
    # Serialize first: a packet that cannot be written must not leave a
    # worktree and branch behind that wedge every retry.
    serialized = json.dumps(packet, ensure_ascii=False, indent=2)
    completed = _git(
        ["worktree", "add", "-b", branch, str(worktree), base_commit],
        cwd=repo)
    if completed.returncode != 0:
        raise RunnerError(
            "git worktree add failed: " + (completed.stderr or "").strip())
    packet_path = worktree / ".agent-task.json"
    try:
        packet_path.write_text(serialized, encoding="utf-8")
    except OSError:
        _git(["worktree", "remove", "--force", str(worktree)], cwd=repo)
        _git(["branch", "-D", branch], cwd=repo)
        raise
    return {
        "status": "prepared",
        "worktree": str(worktree),
        "branch": branch,
        "base_commit": base_commit,
        "packet_path": str(packet_path),
        "auto_applied": False,
    }


def _changed_files(worktree: Path, base_commit: str) -> list[str]:
    if not _COMMIT_SHA_RE.fullmatch(str(base_commit or "")):
        raise RunnerError("base revision must be a resolved commit SHA")
    files = set()

    def add(value: str) -> None:
        normalized = value.replace("\\", "/")
        if normalized and normalized != ".agent-task.json":
            files.add(normalized)

    committed = _git(
        ["diff", "--name-only", "--no-renames", "-z",
         f"{base_commit}...HEAD"],
        cwd=worktree)
    if committed.returncode != 0:
        raise RunnerError(
            "git diff failed: " + (committed.stderr or "").strip())
    for value in committed.stdout.split("\0"):
        add(value)
    # Two-dot diff: base commit against the working tree. This catches files
    # reverted to the base with a reset, which both the committed diff and
    # `git status` would miss.
    working = _git(
        ["diff", "--name-only", "--no-renames", "-z", base_commit],
        cwd=worktree)
    if working.returncode != 0:
        raise RunnerError(
            "git diff failed: " + (working.stderr or "").strip())
    for value in working.stdout.split("\0"):
        add(value)
    completed = _git(["status", "--porcelain", "-z", "-uall"], cwd=worktree)
    if completed.returncode != 0:
        raise RunnerError(
            "git status failed: " + (completed.stderr or "").strip())
    entries = iter(completed.stdout.split("\0"))
    for entry in entries:
        if len(entry) < 4:
            continue
        status = entry[:2]
        add(entry[3:])
        if "R" in status or "C" in status:
            # Rename/copy entries carry the original path as a second field.
            add(next(entries, ""))
    return sorted(files)


def verify(packet: dict, *, worktree, base: str = "main",
           aisc_path: str = "", archive=None, timeout: int = 300) -> dict:
    """Check scope and run the packet's allowlisted gate."""
    packet = _packet(packet)
    path = Path(worktree).expanduser().resolve()
    if not path.is_dir():
        raise RunnerError(f"worktree not found: {path}")
    base_commit = _base_commit(path, base)
    changed = _changed_files(path, base_commit)
    allowed = {str(value).replace("\\", "/") for value in packet["allowed_files"]}
    out_of_scope = [name for name in changed if name not in allowed]
    if out_of_scope:
        gate = {"ok": False, "skipped": True, "reason": "out_of_scope",
                "checks": [],
                "summary": {"total": 0, "passed": 0, "failed": 0,
                            "manual_required": 0},
                "auto_apply": False, "weights_changed": False,
                "method": "allowlisted_evaluation_gate_v1"}
    else:
        normalized = []
        for value in packet["checks"]:
            item = _check_entry(value)
            # evaluate_gate expects kind/target, not the combined check string.
            normalized.append({"name": item["name"], "kind": item["kind"],
                               "target": item["target"]})
        try:
            gate = evaluate_gate(
                normalized, project_root=path, aisc_path=aisc_path,
                timeout=timeout)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            gate = {"ok": False, "checks": [],
                    "summary": {"total": 0, "passed": 0, "failed": 0,
                                "manual_required": 0},
                    "error": f"{type(exc).__name__}: {exc}",
                    "auto_apply": False, "weights_changed": False,
                    "method": "allowlisted_evaluation_gate_v1"}
    if archive is not None:
        from atomzero.evaluation import (
            archive_report, load_archive, write_archive)
        entries = load_archive(archive)
        entry = archive_report(gate)
        entries.append(entry)
        write_archive(archive, entries)
        gate["gate_id"] = entry["gate_id"]
    ok = not out_of_scope and gate.get("ok") is True
    return {
        "status": "verified" if ok else "failed",
        "worktree": str(path),
        "base_commit": base_commit,
        "changed_files": changed,
        "out_of_scope": out_of_scope,
        "gate": gate,
        "ok": ok,
        "auto_merge": False,
        "auto_apply": False,
        "weights_changed": False,
    }


def run_packet(packet: dict, *, opt_in: bool, repo_root, runner_command=None,
               base: str = "main", worktree_root=None, branch=None,
               aisc_path: str = "", archive=None, timeout: int = 1800) -> dict:
    """Prepare, optionally run an external command, then verify the packet."""
    if opt_in is not True:
        raise RunnerError("opt-in is required")
    command = None
    if runner_command is not None:
        if isinstance(runner_command, str):
            command = shlex.split(runner_command)
        else:
            command = [str(item) for item in runner_command]
        if not command:
            raise RunnerError("runner command is empty")
    prepared = prepare(
        packet, repo_root=repo_root, base=base,
        worktree_root=worktree_root, branch=branch)
    worktree = Path(prepared["worktree"])
    if command is not None:
        prompt = str(packet.get("goal") or packet.get("title") or "")
        command = [
            arg.replace("{worktree}", str(worktree)).replace(
                "{packet}", str(prepared["packet_path"])).replace(
                "{prompt}", prompt)
            for arg in command]
        try:
            completed = subprocess.run(
                command, cwd=str(worktree), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=timeout,
                check=False)
        except subprocess.TimeoutExpired as exc:
            stdout = (exc.stdout.decode("utf-8", "replace")
                      if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
            stderr = (exc.stderr.decode("utf-8", "replace")
                      if isinstance(exc.stderr, bytes) else (exc.stderr or ""))
            prepared["runner_returncode"] = None
            prepared["runner_output"] = (
                f"runner timed out after {timeout}s\n"
                + f"{stdout}{stderr}"[-3800:])
            prepared["status"] = "runner_timeout"
            return prepared
        prepared["runner_returncode"] = completed.returncode
        prepared["runner_output"] = (
            (completed.stdout or "") + (completed.stderr or ""))[-4000:]
        if completed.returncode != 0:
            prepared["status"] = "runner_failed"
            return prepared
    # Pin the base for the whole run even if the named branch moves meanwhile.
    result = verify(packet, worktree=worktree, base=prepared["base_commit"],
                    aisc_path=aisc_path, archive=archive)
    result.update({
        "branch": prepared["branch"],
        "packet_path": prepared["packet_path"],
        "runner_returncode": prepared.get("runner_returncode"),
    })
    return result

def _load_packet(path: str) -> dict:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(
        encoding="utf-8-sig")
    try:
        data = json.loads(raw)
    except RecursionError as exc:
        raise RunnerError("packet JSON is nested too deeply") from exc
    if not isinstance(data, dict):
        raise RunnerError("packet must be a JSON object")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "verify", "run"])
    parser.add_argument("--packet", required=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--worktree", default="")
    parser.add_argument("--worktree-root", default="")
    parser.add_argument("--base", default="main")
    parser.add_argument("--branch", default="")
    parser.add_argument("--runner", default="")
    parser.add_argument(
        "--runner-arg", action="append", default=[], metavar="VALUE",
        help="argument passed to the runner command; repeatable "
             "(use --runner-arg=VALUE when VALUE starts with '-')")
    parser.add_argument("--aisc-path", default=os.environ.get("AISC_PATH", ""))
    parser.add_argument("--archive", default="")
    parser.add_argument("--opt-in", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        packet = _load_packet(args.packet)
        if args.command == "prepare":
            if not args.opt_in:
                raise RunnerError("--opt-in is required for prepare")
            result = prepare(
                packet, repo_root=args.repo, base=args.base,
                worktree_root=args.worktree_root or None,
                branch=args.branch or None)
        elif args.command == "run":
            runner_command = None
            if args.runner:
                runner_command = shlex.split(args.runner) + list(args.runner_arg)
            elif args.runner_arg:
                raise RunnerError("--runner-arg requires --runner")
            result = run_packet(
                packet, opt_in=args.opt_in, repo_root=args.repo,
                runner_command=runner_command, base=args.base,
                worktree_root=args.worktree_root or None,
                branch=args.branch or None, aisc_path=args.aisc_path,
                archive=args.archive or None)
        else:
            if not args.worktree:
                raise RunnerError("--worktree is required for verify")
            result = verify(
                packet, worktree=args.worktree, base=args.base,
                aisc_path=args.aisc_path, archive=args.archive or None)
    except (OSError, RunnerError, ValueError, json.JSONDecodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", result.get("status") == "prepared") else 1


if __name__ == "__main__":
    raise SystemExit(main())
