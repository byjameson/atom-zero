"""Tests for the held-out error-path atomicity benchmark."""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research import atomicity_bench


def _git(args, cwd):
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "bench")
    env.setdefault("GIT_AUTHOR_EMAIL", "bench@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "bench")
    env.setdefault("GIT_COMMITTER_EMAIL", "bench@example.invalid")
    return subprocess.run(["git", *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def _repo_with_commit(tmp_path, source):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text(source, encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    return repo, sha


def _manifest(tmp_path, sha, function):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"cases": [{
        "id": f"m-{function}", "base_commit": sha, "path": "m.py",
        "class": "Store", "function": function,
        "pattern": "save-without-rollback",
    }]}), encoding="utf-8")
    return manifest


def test_run_bench_hits_unguarded_save_in_temp_repo(tmp_path):
    source = (
        "class Store:\n"
        "    def add(self, item):\n"
        "        self.items.append(item)\n"
        "        self._save()\n")
    repo, sha = _repo_with_commit(tmp_path, source)
    manifest = _manifest(tmp_path, sha, "add")
    report = atomicity_bench.run_bench(manifest, repo=repo)
    assert report["summary"]["cases"] == 1
    assert report["summary"]["hits"] == 1
    assert report["summary"]["recall"] == 1.0
    assert report["summary"]["flagged"] == 1
    assert report["summary"]["precision"] == 1.0
    assert report["results"][0]["hit"] is True
    assert report["results"][0]["functions"] == ["Store.add"]


def test_run_bench_does_not_flag_guarded_save(tmp_path):
    source = (
        "class Store:\n"
        "    def add(self, item):\n"
        "        self.items.append(item)\n"
        "        try:\n"
        "            self._save()\n"
        "        except Exception:\n"
        "            self._reload()\n"
        "            raise\n")
    repo, sha = _repo_with_commit(tmp_path, source)
    manifest = _manifest(tmp_path, sha, "add")
    report = atomicity_bench.run_bench(manifest, repo=repo)
    assert report["results"][0]["hit"] is False
    assert report["results"][0]["flagged"] == 0
    assert report["results"][0]["functions"] == []
    assert report["summary"]["recall"] == 0.0


def test_real_manifest_has_ten_cases():
    cases = atomicity_bench.load_manifest(
        REPO / "data" / "atomicity_bench" / "manifest.json")
    assert len(cases) == 10
    assert all(c["pattern"] == "save-without-rollback" for c in cases)
