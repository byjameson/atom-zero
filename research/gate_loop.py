"""Deterministic gate orchestrator for the Cava self-maintenance loop.

It does not call a model and does not author tasks. It discovers gate
packages, refuses consumed or incomplete ones, and can run a validated gate
with one command:

    python research/gate_loop.py --list
    python research/gate_loop.py --gate cava_selfmaint_v41 --validate
    python research/gate_loop.py --gate cava_selfmaint_v41 --run \
        --url https://host/generate

A gate package is ``data/cava_selfmaint_v<N>/`` with ``run_gate.py``,
``reference_patch.py``, ``hidden/test_*.py`` and ``issues/*.md``; the
pre-registration lives in ``docs/PREREG_CAVA_AGENT_SELFMAINT_V<N>.md``.
"""
from __future__ import annotations

import argparse
import json
import os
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
        if not (gate.path / name).is_file():
            problems.append(f"missing {name}")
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
        problems = validate(gate)
        print(json.dumps({"gate": gate.name, "problems": problems},
                         indent=2, ensure_ascii=False))
        return 0 if not problems else 1
    if args.run:
        if not args.url:
            print("--url is required with --run", file=sys.stderr)
            return 2
        summary = run_gate(gate, args.url, args.timeout)
        print(json.dumps(summary, indent=2, ensure_ascii=False)[:3000])
        return 0 if summary.get("passed") == summary.get("total") else 1
    print("nothing to do; use --list, --validate or --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
