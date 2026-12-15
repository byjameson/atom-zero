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

import subprocess


def test_classify_draft_run_matrix():
    from research.gate_author import classify_draft_run

    assert classify_draft_run(0, "1 passed") == "passes-on-base"
    assert classify_draft_run(1, "FAILED test_x - assert 0 == 1") == "base-fail"
    assert classify_draft_run(2, "ERROR collecting test_x\nImportError") == "invalid"
    assert classify_draft_run(
        1, "FAILED test_x - NameError: name 'json' is not defined") == "invalid"
    assert classify_draft_run(5, "no tests ran") == "no-tests"


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def f():\n    return 0\n", encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    return repo, sha


BAD_TEST = "from missing_module import x\n\ndef test_x():\n    assert x\n"
GOOD_TEST = (
    "import sys\nfrom pathlib import Path\n"
    "sys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n"
    "from m import f\n\ndef test_f():\n    assert f() == 1\n")


def test_refine_draft_repairs_bad_test(tmp_path):
    from research.gate_author import refine_draft

    repo, sha = _repo(tmp_path)
    spec = {"gate": "v0", "base_commit": sha, "path": "m.py",
            "class": "", "function": "f", "selector": "",
            "issue": "make f return 1", "contract": "assert f() == 1"}

    def model(prompt):
        if "does not work yet" in prompt:
            return "```python\n" + GOOD_TEST + "\n```"
        return ("```prereg\n# prereg\n```\n```python\n"
                + BAD_TEST + "```")

    report = refine_draft(model, spec, repo=repo,
                          out_dir=tmp_path / "draft", max_rounds=2)
    assert report["accepted"] is True
    assert report["status"] == "base-fail"
    assert report["rounds"] == 1
    assert "def test_f" in (tmp_path / "draft" / "hidden"
                            / "test_draft.py").read_text()


def test_refine_draft_rejects_persistently_bad_test(tmp_path):
    from research.gate_author import refine_draft

    repo, sha = _repo(tmp_path)
    spec = {"gate": "v1", "base_commit": sha, "path": "m.py",
            "class": "", "function": "f", "selector": "",
            "issue": "make f return 1", "contract": "assert f() == 1"}

    def model(prompt):
        if "does not work yet" in prompt:
            return "```python\n" + BAD_TEST + "\n```"
        return ("```prereg\n# prereg\n```\n```python\n"
                + BAD_TEST + "```")

    report = refine_draft(model, spec, repo=repo,
                          out_dir=tmp_path / "draft2", max_rounds=2)
    assert report["accepted"] is False
    assert report["status"] == "invalid"
    assert report["rounds"] == 2

def test_build_prompt_includes_construction_and_signature():
    from research.gate_author import build_prompt

    spec = {"path": "m.py", "function": "f", "class": "C",
            "constructor": "C(tmp_path / \"store.json\")",
            "signature": "f(user, rating=0)", "setup": "c = C(tmp_path)"}
    prompt = build_prompt(spec, "def f(user, rating=0): ...")
    assert "tmp_path" in prompt
    assert "C(tmp_path / \"store.json\")" in prompt
    assert "f(user, rating=0)" in prompt
    assert "c = C(tmp_path)" in prompt

def test_refine_draft_survives_bad_repair_block(tmp_path):
    from research.gate_author import refine_draft

    repo, sha = _repo(tmp_path)
    spec = {"gate": "v2", "base_commit": sha, "path": "m.py",
            "class": "", "function": "f", "selector": "",
            "issue": "make f return 1", "contract": "assert f() == 1"}
    calls = {"repair": 0}

    def model(prompt):
        if "does not work yet" in prompt:
            calls["repair"] += 1
            if calls["repair"] == 1:
                return "```python\nno tests here\n```"
            return "```python\n" + GOOD_TEST + "\n```"
        return "```prereg\n# prereg\n```\n```python\n" + BAD_TEST + "```"

    report = refine_draft(model, spec, repo=repo,
                          out_dir=tmp_path / "draft3", max_rounds=2)
    assert report["accepted"] is True
    assert report["status"] == "base-fail"
    assert report["rounds"] == 2


def test_refine_draft_handles_model_error(tmp_path):
    from research.gate_author import refine_draft

    repo, sha = _repo(tmp_path)
    spec = {"gate": "v3", "base_commit": sha, "path": "m.py",
            "class": "", "function": "f", "selector": "",
            "issue": "make f return 1", "contract": "assert f() == 1"}

    def model(prompt):
        if "does not work yet" in prompt:
            raise TimeoutError("read timed out")
        return "```prereg\n# prereg\n```\n```python\n" + BAD_TEST + "```"

    report = refine_draft(model, spec, repo=repo,
                          out_dir=tmp_path / "draft4", max_rounds=2)
    assert report["accepted"] is False
    assert report["status"] == "model-error"
