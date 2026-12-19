"""Reference fix for empty runner validation in agent_runner.run_packet."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = 'def run_packet(packet: dict, *, opt_in: bool, repo_root, runner_command=None,\n               base: str = "main", worktree_root=None, branch=None,\n               aisc_path: str = "", archive=None, timeout: int = 1800) -> dict:\n    """Prepare, optionally run an external command, then verify the packet."""\n    if opt_in is not True:\n        raise RunnerError("opt-in is required")\n    prepared = prepare(\n        packet, repo_root=repo_root, base=base,\n        worktree_root=worktree_root, branch=branch)\n    worktree = Path(prepared["worktree"])\n    if runner_command is not None:\n        if isinstance(runner_command, str):\n            command = shlex.split(runner_command)\n        else:\n            command = [str(item) for item in runner_command]\n        if not command:\n            raise RunnerError("runner command is empty")\n        prompt = str(packet.get("goal") or packet.get("title") or "")\n        command = [\n            arg.replace("{worktree}", str(worktree)).replace(\n                "{packet}", str(prepared["packet_path"])).replace(\n                "{prompt}", prompt)\n            for arg in command]\n        try:\n            completed = subprocess.run(\n                command, cwd=str(worktree), capture_output=True, text=True,\n                encoding="utf-8", errors="replace", timeout=timeout,\n                check=False)\n        except subprocess.TimeoutExpired as exc:\n            stdout = (exc.stdout.decode("utf-8", "replace")\n                      if isinstance(exc.stdout, bytes) else (exc.stdout or ""))\n            stderr = (exc.stderr.decode("utf-8", "replace")\n                      if isinstance(exc.stderr, bytes) else (exc.stderr or ""))\n            prepared["runner_returncode"] = None\n            prepared["runner_output"] = (\n                f"runner timed out after {timeout}s\\n"\n                + f"{stdout}{stderr}"[-3800:])\n            prepared["status"] = "runner_timeout"\n            return prepared\n        prepared["runner_returncode"] = completed.returncode\n        prepared["runner_output"] = (\n            (completed.stdout or "") + (completed.stderr or ""))[-4000:]\n        if completed.returncode != 0:\n            prepared["status"] = "runner_failed"\n            return prepared\n    # Pin the base for the whole run even if the named branch moves meanwhile.\n    result = verify(packet, worktree=worktree, base=prepared["base_commit"],\n                    aisc_path=aisc_path, archive=archive)\n    result.update({\n        "branch": prepared["branch"],\n        "packet_path": prepared["packet_path"],\n        "runner_returncode": prepared.get("runner_returncode"),\n    })\n    return result\n'

NEW_FUNCTION = 'def run_packet(packet: dict, *, opt_in: bool, repo_root, runner_command=None,\n               base: str = "main", worktree_root=None, branch=None,\n               aisc_path: str = "", archive=None, timeout: int = 1800) -> dict:\n    """Prepare, optionally run an external command, then verify the packet."""\n    if opt_in is not True:\n        raise RunnerError("opt-in is required")\n    command = None\n    if runner_command is not None:\n        if isinstance(runner_command, str):\n            command = shlex.split(runner_command)\n        else:\n            command = [str(item) for item in runner_command]\n        if not command:\n            raise RunnerError("runner command is empty")\n    prepared = prepare(\n        packet, repo_root=repo_root, base=base,\n        worktree_root=worktree_root, branch=branch)\n    worktree = Path(prepared["worktree"])\n    if command is not None:\n        prompt = str(packet.get("goal") or packet.get("title") or "")\n        command = [\n            arg.replace("{worktree}", str(worktree)).replace(\n                "{packet}", str(prepared["packet_path"])).replace(\n                "{prompt}", prompt)\n            for arg in command]\n        try:\n            completed = subprocess.run(\n                command, cwd=str(worktree), capture_output=True, text=True,\n                encoding="utf-8", errors="replace", timeout=timeout,\n                check=False)\n        except subprocess.TimeoutExpired as exc:\n            stdout = (exc.stdout.decode("utf-8", "replace")\n                      if isinstance(exc.stdout, bytes) else (exc.stdout or ""))\n            stderr = (exc.stderr.decode("utf-8", "replace")\n                      if isinstance(exc.stderr, bytes) else (exc.stderr or ""))\n            prepared["runner_returncode"] = None\n            prepared["runner_output"] = (\n                f"runner timed out after {timeout}s\\n"\n                + f"{stdout}{stderr}"[-3800:])\n            prepared["status"] = "runner_timeout"\n            return prepared\n        prepared["runner_returncode"] = completed.returncode\n        prepared["runner_output"] = (\n            (completed.stdout or "") + (completed.stderr or ""))[-4000:]\n        if completed.returncode != 0:\n            prepared["status"] = "runner_failed"\n            return prepared\n    # Pin the base for the whole run even if the named branch moves meanwhile.\n    result = verify(packet, worktree=worktree, base=prepared["base_commit"],\n                    aisc_path=aisc_path, archive=archive)\n    result.update({\n        "branch": prepared["branch"],\n        "packet_path": prepared["packet_path"],\n        "runner_returncode": prepared.get("runner_returncode"),\n    })\n    return result'


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runner.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: run_packet")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: run_packet")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runner_empty_command reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
