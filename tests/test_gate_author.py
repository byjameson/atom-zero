"""Tests for the prereg/hidden-test drafting column."""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.gate_author import (
    author_gate, parse_draft, verify_draft)


def test_parse_draft_requires_both_blocks():
    raw = "```prereg\nplan\n```\n```python\ndef test_x():\n    assert 1\n```"
    draft = parse_draft(raw)
    assert draft["prereg"] == "plan"
    assert "def test_x" in draft["tests"]
    try:
        parse_draft("no fences here")
    except ValueError:
        pass
    else:
        raise AssertionError("missing blocks must raise")


def test_parse_draft_rejects_files_without_tests():
    raw = "```prereg\nplan\n```\n```python\nprint('no tests')\n```"
    try:
        parse_draft(raw)
    except ValueError:
        pass
    else:
        raise AssertionError("no test_ function must raise")


def test_author_gate_writes_review_bundle(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text(
        "def f():\n    return 0\n", encoding="utf-8")
    spec = {"gate": "v0", "base_commit": "abc123", "path": "m.py",
            "class": "", "function": "f", "selector": "",
            "issue": "make f return 1", "contract": "exact assertion"}
    raw = ("```prereg\n# Pre-registration\n\n- x\n```\n"
           "```python\nimport sys\nfrom pathlib import Path\n"
           "sys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n"
           "from m import f\n\n\ndef test_f():\n    assert f() == 1\n```")
    result = author_gate(lambda prompt: raw, spec, repo=repo,
                         out_dir=tmp_path / "draft")
    out = Path(result["out"])
    assert (out / "prereg.md").is_file()
    assert (out / "hidden" / "test_draft.py").is_file()
    assert (out / "issues" / "task.md").is_file()
    assert 'BASE_COMMIT = "abc123"' in (out / "run_gate.py").read_text()
    assert (out / "DRAFT.txt").is_file()
    assert result["needs_reference"].endswith("reference_patch.py")


def _git(args, cwd):
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "author")
    env.setdefault("GIT_AUTHOR_EMAIL", "author@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "author")
    env.setdefault("GIT_COMMITTER_EMAIL", "author@example.invalid")
    return subprocess.run(["git", *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def test_verify_draft_runs_base_fail_reference_pass(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def f():\n    return 0\n", encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    draft = tmp_path / "draft"
    (draft / "hidden").mkdir(parents=True)
    (draft / "issues").mkdir()
    (draft / "prereg.md").write_text("# prereg\n", encoding="utf-8")
    (draft / "issues" / "task.md").write_text("issue\n", encoding="utf-8")
    (draft / "run_gate.py").write_text(
        f'BASE_COMMIT = "{sha}"\n', encoding="utf-8")
    (draft / "hidden" / "test_draft.py").write_text(textwrap.dedent('''
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from m import f

        def test_f():
            assert f() == 1
    '''), encoding="utf-8")
    (draft / "reference_patch.py").write_text(textwrap.dedent('''
        import argparse
        from pathlib import Path
        parser = argparse.ArgumentParser()
        parser.add_argument("--repo", required=True)
        args = parser.parse_args()
        path = Path(args.repo) / "m.py"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "return 0", "return 1"), encoding="utf-8")
    '''), encoding="utf-8")
    report = verify_draft(draft, repo=repo)
    assert report["base_passed"] is False
    assert report["reference_passed"] is True
    assert report["verdict"] == "ok"
    (draft / "reference_patch.py").unlink()
    try:
        verify_draft(draft, repo=repo)
    except RuntimeError:
        pass
    else:
        raise AssertionError("missing reference must raise")
