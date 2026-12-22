"""Hidden audit tests for gate_loop: UTF-8 BOM runner and BASE_COMMIT parsing.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path, read-only safeguards are
the caller's responsibility; tests themselves write only under tmp_path).
"""
from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(os.environ.get(
    "AUDIT_REPO",
    r"C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean",
)).resolve()
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research.gate_loop import (  # noqa: E402
    base_commit,
    discover,
    validate,
    validate_behavior,
)


def _write_runner(folder: Path, body: str, bom: bool = False) -> None:
    data = body.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    (folder / "run_gate.py").write_bytes(data)


def _gate_package(root: Path, version: int = 99, runner: str | None = None,
                  bom: bool = False):
    folder = root / "data" / f"cava_selfmaint_v{version}"
    (folder / "hidden").mkdir(parents=True)
    (folder / "issues").mkdir()
    _write_runner(
        folder,
        runner if runner is not None else "print('runner')\n",
        bom=bom,
    )
    (folder / "reference_patch.py").write_text(
        "print('reference')\n", encoding="utf-8")
    (folder / "hidden" / "test_t1.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    (folder / "issues" / "t1.md").write_text("issue\n", encoding="utf-8")
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / f"PREREG_CAVA_AGENT_SELFMAINT_V{version}.md").write_text(
        "prereg\n", encoding="utf-8")
    return folder


def _git(args, cwd):
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "gate-loop-audit")
    env.setdefault("GIT_AUTHOR_EMAIL", "gate-audit@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "gate-loop-audit")
    env.setdefault("GIT_COMMITTER_EMAIL", "gate-audit@example.invalid")
    return subprocess.run(
        ["git", *args], cwd=str(cwd), env=env,
        capture_output=True, text=True)


def _make_repo(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def f():\n    return 0\n", encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    return repo, sha


HIDDEN = textwrap.dedent('''\
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from m import f

    def test_f():
        assert f() == 1
''')

FIX_PATCH = textwrap.dedent('''\
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / "m.py"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "return 0", "return 1"), encoding="utf-8")
''')


def test_base_commit_reads_utf8_bom_first_line(tmp_path):
    sha = "abcdef1234567890"
    _gate_package(
        tmp_path, version=99,
        runner=f'BASE_COMMIT = "{sha}"\n', bom=True)
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert validate(gate) == []
    assert base_commit(gate) == sha


def test_validate_behavior_ok_with_bom_runner(tmp_path):
    repo, sha = _make_repo(tmp_path)
    folder = _gate_package(
        tmp_path, version=98,
        runner=f'BASE_COMMIT = "{sha}"\n', bom=True)
    (folder / "reference_patch.py").write_text(FIX_PATCH, encoding="utf-8")
    (folder / "hidden" / "test_t1.py").write_text(HIDDEN, encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    report = validate_behavior(gate, repo=repo, timeout=120)
    assert report["base_commit"] == sha
    assert report["problems"] == []
    assert report["base_passed"] is False
    assert report["reference_passed"] is True
    assert report["verdict"] == "ok"
    assert not (repo / "tmp" / "gate_loop" / gate.name).exists()


def test_plain_utf8_runner_still_extracts_commit_control(tmp_path):
    sha = "123456abcdef"
    _gate_package(
        tmp_path, version=97,
        runner=f'BASE_COMMIT = "{sha}"\n', bom=False)
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert base_commit(gate) == sha


def test_bom_with_commit_on_later_line_works_control(tmp_path):
    sha = "fedcba654321"
    body = f'"""runner"""\nBASE_COMMIT = "{sha}"\n'
    _gate_package(tmp_path, version=96, runner=body, bom=True)
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert base_commit(gate) == sha


def test_validate_behavior_missing_base_commit_control(tmp_path):
    _gate_package(tmp_path, version=95, runner="print('runner')\n", bom=False)
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert validate(gate) == []
    assert base_commit(gate) is None
    report = validate_behavior(gate, repo=tmp_path, timeout=10)
    assert report["problems"] == ["missing BASE_COMMIT in run_gate.py"]
    assert report["verdict"] == "invalid-package"


def test_validate_behavior_plain_runner_ok_control(tmp_path):
    repo, sha = _make_repo(tmp_path)
    folder = _gate_package(
        tmp_path, version=94,
        runner=f'BASE_COMMIT = "{sha}"\n', bom=False)
    (folder / "reference_patch.py").write_text(FIX_PATCH, encoding="utf-8")
    (folder / "hidden" / "test_t1.py").write_text(HIDDEN, encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    report = validate_behavior(gate, repo=repo, timeout=120)
    assert report["verdict"] == "ok"
