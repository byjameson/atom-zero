"""Deterministic gate orchestrator for the Cava self-maintenance loop.

It does not call a model and does not author tasks. It discovers gate
packages, refuses consumed or incomplete ones, and can run a validated gate
with one command:

    python research/gate_loop.py --list
    python research/gate_loop.py --gate cava_selfmaint_v41 --validate
    python research/gate_loop.py --gate cava_selfmaint_v41 --validate --quick
    python research/gate_loop.py --gate cava_selfmaint_v41 --run \
        --url https://host/generate

``--validate`` also runs the base-fail/reference-pass check in throwaway
worktrees; ``--quick`` only checks the package files.

A gate package is ``data/cava_selfmaint_v<N>/`` with ``run_gate.py``,
``reference_patch.py``, ``hidden/test_*.py`` and ``issues/*.md``; the
pre-registration lives in ``docs/PREREG_CAVA_AGENT_SELFMAINT_V<N>.md``.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Gate:
    name: str
    path: Path
    version: int
    prereg: Path | None
    results: Path


def _version(folder: Path) -> int | None:
    try:
        return int(folder.name.rsplit("v", 1)[1])
    except (IndexError, ValueError):
        return None


def discover(root: Path, docs: Path) -> list[Gate]:
    gates = []
    for folder in sorted(root.glob("cava_selfmaint_v*")):
        if not folder.is_dir():
            continue
        version = _version(folder)
        if version is None:
            continue
        prereg = docs / f"PREREG_CAVA_AGENT_SELFMAINT_V{version}.md"
        gates.append(Gate(
            name=folder.name, path=folder, version=version,
            prereg=prereg if prereg.is_file() else None,
            results=folder / "results"))
    return gates


def consumed(gate: Gate) -> bool:
    return (gate.results / "summary.json").is_file()


def validate(gate: Gate) -> list[str]:
    problems: list[str] = []
    for name in ("run_gate.py", "reference_patch.py"):
        path = gate.path / name
        if not path.is_file():
            problems.append(f"missing {name}")
            continue
        try:
            compile(path.read_text(encoding="utf-8-sig"), str(path), "exec")
        except (OSError, UnicodeDecodeError, SyntaxError) as exc:
            problems.append(f"{name} does not compile: {exc}")
    hidden = gate.path / "hidden"
    if not any(hidden.glob("test_*.py")):
        problems.append("missing hidden tests")
    if not any((gate.path / "issues").glob("*.md")):
        problems.append("missing issue text")
    if gate.prereg is None:
        problems.append("missing pre-registration")
    if consumed(gate):
        problems.append("already consumed (summary.json exists)")
    return problems


def expected_verdict(base_passed: bool, reference_passed: bool) -> str:
    if base_passed:
        return "invalid-base-passes"
    if not reference_passed:
        return "invalid-reference-fails"
    return "ok"


def base_commit(gate: Gate) -> str | None:
    try:
        text = (gate.path / "run_gate.py").read_text(encoding="utf-8-sig")
    except OSError:
        return None
    match = re.search(r'^BASE_COMMIT = "([0-9a-f]{6,40})"', text, re.M)
    return match.group(1) if match else None


def _run(command: list[str], cwd: Path, timeout: int = 300):
    return subprocess.run(
        command, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def _remove_worktree(repo: Path, path: Path) -> None:
    if not path.exists():
        return
    _run(["git", "worktree", "remove", "--force", str(path)], repo)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def validate_behavior(gate: Gate, repo: Path | None = None,
                      timeout: int = 300) -> dict:
    """Run base-fail/reference-pass in throwaway worktrees."""
    repo = Path(repo or ROOT)
    report = {
        "gate": gate.name,
        "problems": validate(gate),
        "base_commit": base_commit(gate),
        "base_passed": None,
        "reference_passed": None,
        "verdict": "not-runnable",
    }
    if report["problems"]:
        return report
    if not report["base_commit"]:
        report["problems"].append("missing BASE_COMMIT in run_gate.py")
        report["verdict"] = "invalid-package"
        return report
    work = repo / "tmp" / "gate_loop" / gate.name
    _remove_worktree(repo, work)
    added = _run(["git", "worktree", "add", "--detach", str(work),
                  report["base_commit"]], repo)
    if added.returncode != 0:
        report["problems"].append(
            "worktree add failed: " + (added.stderr or "")[-300:])
        report["verdict"] = "invalid-base"
        return report
    try:
        tests_dir = work / "tests"
        tests_dir.mkdir(exist_ok=True)
        copied = []
        for source in sorted((gate.path / "hidden").glob("test_*.py")):
            target = tests_dir / ("test_gatecheck_" + source.name)
            target.write_text(source.read_text(encoding="utf-8"),
                              encoding="utf-8")
            copied.append(str(target))
        if not copied:
            report["problems"].append("no hidden tests to run")
            report["verdict"] = "invalid-package"
            return report
        base = _run([sys.executable, "-B", "-m", "pytest", *copied, "-q"],
                    work, timeout)
        report["base_passed"] = base.returncode == 0
        fix = _run([sys.executable, str(gate.path / "reference_patch.py"),
                    "--repo", str(work)], repo, timeout)
        if fix.returncode != 0:
            report["problems"].append(
                "reference patch failed: " + (fix.stderr or "")[-300:])
            report["verdict"] = "invalid-reference"
            return report
        for cache in work.rglob("__pycache__"):
            shutil.rmtree(cache, ignore_errors=True)
        reference = _run([sys.executable, "-B", "-m", "pytest", *copied, "-q"],
                         work, timeout)
        report["reference_passed"] = reference.returncode == 0
        report["verdict"] = expected_verdict(
            report["base_passed"], report["reference_passed"])
    finally:
        _remove_worktree(repo, work)
    return report


def run_gate(gate: Gate, url: str, timeout: int = 900) -> dict:
    problems = validate(gate)
    if problems:
        raise RuntimeError("gate not runnable: " + "; ".join(problems))
    command = [sys.executable, str(gate.path / "run_gate.py"),
               "--url", url]
    env = os.environ.copy()
    env["ATOMZERO_GENERATE_URL"] = url
    subprocess.run(command, cwd=str(ROOT), env=env, check=False,
                   timeout=timeout)
    summary = gate.results / "summary.json"
    if not summary.is_file():
        raise RuntimeError("runner did not write summary.json")
    return json.loads(summary.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT / "data"))
    parser.add_argument("--docs", default=str(ROOT / "docs"))
    parser.add_argument("--gate", default="")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--url", default=os.environ.get(
        "ATOMZERO_GENERATE_URL", ""))
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args(argv)

    gates = discover(Path(args.root), Path(args.docs))
    if args.list or not args.gate:
        rows = [{
            "name": gate.name,
            "consumed": consumed(gate),
            "problems": validate(gate),
        } for gate in gates]
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0 if rows else 1

    match = [gate for gate in gates if gate.name == args.gate]
    if not match:
        print(f"unknown gate: {args.gate}", file=sys.stderr)
        return 2
    gate = match[0]
    if args.validate:
        if args.quick:
            problems = validate(gate)
            report = {"gate": gate.name, "problems": problems}
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if not problems else 1
        report = validate_behavior(gate, timeout=args.timeout)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["verdict"] == "ok" else 1
    if args.run:
        if not args.url:
            print("--url is required with --run", file=sys.stderr)
            return 2
        summary = run_gate(gate, args.url, args.timeout)
        print(json.dumps(summary, indent=2, ensure_ascii=False)[:3000])
        total = summary.get("total")
        passed = summary.get("passed")
        return 0 if (isinstance(total, int)
                      and not isinstance(total, bool)
                      and total > 0
                      and passed == total) else 1
    print("nothing to do; use --list, --validate or --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
