"""Tests for the held-out timestamp/timezone benchmark."""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research import timestamp_bench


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
        "class": "", "function": function,
        "pattern": "strict-iso-strptime",
    }]}), encoding="utf-8")
    return manifest


def test_run_bench_hits_timestamp_bug_in_temp_repo(tmp_path):
    source = (
        "from datetime import datetime\n"
        "def age(raw):\n"
        "    return datetime.strptime(raw, \"%Y-%m-%dT%H:%M:%S\")\n")
    repo, sha = _repo_with_commit(tmp_path, source)
    manifest = _manifest(tmp_path, sha, "age")
    report = timestamp_bench.run_bench(manifest, repo=repo)
    assert report["summary"]["cases"] == 1
    assert report["summary"]["hits"] == 1
    assert report["summary"]["recall"] == 1.0
    assert report["summary"]["flagged"] == 1
    assert report["summary"]["precision"] == 1.0


def test_run_bench_clean_function_is_not_flagged(tmp_path):
    source = (
        "import time\n"
        "from datetime import datetime\n"
        "def build(now=None):\n"
        "    stamp = (now.strftime(\"%Y-%m-%d\")\n"
        "             if isinstance(now, datetime)\n"
        "             else time.strftime(\"%Y-%m-%d\"))\n"
        "    return stamp\n")
    repo, sha = _repo_with_commit(tmp_path, source)
    manifest = _manifest(tmp_path, sha, "build")
    report = timestamp_bench.run_bench(manifest, repo=repo)
    assert report["results"][0]["hit"] is False
    assert report["results"][0]["flagged"] == 0


def test_real_manifest_keeps_known_cases_and_adds_new_rule_cases():
    cases = timestamp_bench.run_bench.__globals__["_issue_bench"].load_manifest(
        REPO / "data" / "timestamp_bench" / "manifest.json")
    assert len(cases) == 14
    ids = {case["id"] for case in cases}
    assert {
        "v13-priority-naive-now",
        "v17-scoreboard-lexical-order",
        "v20-briefing-now-anchor",
        "v21-briefing-datetime-stamp",
        "v22-adapter-datetime-stamp",
    }.issubset(ids)
    patterns = {case["pattern"] for case in cases}
    assert {
        "lexical-timestamp-compare",
        "aware-date-without-conversion",
        "literal-z-without-utc",
        "strict-iso-strptime",
    }.issubset(patterns)
