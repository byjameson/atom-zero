"""Tests for the held-out issue-discovery benchmark."""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.issue_bench import load_manifest, run_bench, summarize


def test_load_manifest_skips_invalid_entries(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"cases": [
        {"base_commit": "abc123", "path": "m.py", "function": "f"},
        {"base_commit": "", "path": "m.py", "function": "f"},
        {"base_commit": "abc123", "path": "m.txt", "function": "f"},
        {"base_commit": "abc123", "path": "m.py"},
        "not-a-dict",
    ]}), encoding="utf-8")
    cases = load_manifest(path)
    assert cases == [{"id": "m:f", "base_commit": "abc123",
                      "path": "m.py", "class": "", "function": "f",
                      "pattern": ""}]


def test_summarize_recall_and_precision():
    rows = [
        {"hit": True, "flagged": 2, "known": 2},
        {"hit": False, "flagged": 3, "known": 1},
        {"hit": True, "flagged": 1, "known": 1},
    ]
    summary = summarize(rows)
    assert summary["cases"] == 3
    assert summary["hits"] == 2
    assert summary["recall"] == round(2 / 3, 4)
    assert summary["flagged"] == 6
    assert summary["precision"] == round(2 / 6, 4)
    assert summary["known_flags"] == 4
    assert summary["effective_precision"] == round(4 / 6, 4)
    assert summarize([])["precision"] == 0.0


def _git(args, cwd):
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "bench")
    env.setdefault("GIT_AUTHOR_EMAIL", "bench@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "bench")
    env.setdefault("GIT_COMMITTER_EMAIL", "bench@example.invalid")
    return subprocess.run(["git", *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def test_run_bench_hits_known_bug_in_temp_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text(
        "class C:\n"
        "    def get(self, name):\n"
        "        for item in self.items:\n"
        "            if item['name'] == name:\n"
        "                return item\n"
        "        return None\n", encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"cases": [{
        "id": "m-get", "base_commit": sha, "path": "m.py",
        "class": "C", "function": "get",
    }]}), encoding="utf-8")
    report = run_bench(manifest, repo=repo)
    assert report["summary"]["hits"] == 1
    assert report["summary"]["recall"] == 1.0
    assert report["summary"]["precision"] == 1.0
    assert report["results"][0]["hit"] is True
