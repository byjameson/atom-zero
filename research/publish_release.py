"""Publish one gated release to PyPI, HF, ModelScope, GitHub and the repo tag.

This is the mechanical half of a release. It refuses to run unless the release
plan for the version exists, is not a dry run, and independently re-checks the
candidate gate. Uploading requires `--execute`; without it the script only
prints the preflight.

Tokens are read from the local token file and are never printed. PyPI uses
environment variables, and git uses an askpass helper with the token only in
the environment.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.release_pipeline import check_candidate, provenance  # noqa: E402

TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
REPO = "byjameson/atom-zero"
HF_REPO = "byjameson/atom-zero-150m"
MS_REPO = "byjameson/atom-zero-150m"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


def tokens() -> dict[str, str]:
    found: dict[str, str] = {}
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        found[label.strip().lower()] = value.strip()
    return found


def _run(cmd: list[str], *, label: str, env: dict[str, str] | None = None) -> None:
    print("+", label, flush=True)
    try:
        subprocess.run(cmd, cwd=ROOT, check=True, env=env,
                       capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()[-400:]
        raise SystemExit(f"{label} failed (exit {exc.returncode}): {detail}")


def publish_hf(token: str, stage: Path, version: str,
               repo: str = HF_REPO) -> None:
    from huggingface_hub import HfApi
    api = HfApi(token=token)
    api.create_repo(repo_id=repo, repo_type="model", exist_ok=True)
    api.upload_folder(repo_id=repo, folder_path=str(stage),
                      commit_message=f"Atom Zero {version}: gated release")
    api.update_repo_settings(repo_id=repo, private=False)
    print("hf: uploaded", repo)


def publish_modelscope(token: str, stage: Path, version: str,
                       repo: str = MS_REPO) -> None:
    from modelscope.hub.api import HubApi
    try:
        HubApi().create_model(repo, token=token)
    except Exception as exc:
        print("modelscope: create_model skipped:", type(exc).__name__)
    _run([sys.executable, "research/ms_upload_sharded_file.py",
          "--stage", str(stage), "--version", version, "--file", "model.pt",
          "--repo", repo], label="modelscope upload")
    print("modelscope: uploaded", repo)


def publish_pypi(version: str, token: str) -> None:
    folder = ROOT / f"dist/pypi/{version}"
    wheels = sorted(folder.glob(f"*{version}*.whl"))
    sdists = sorted(folder.glob(f"*{version}*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit(f"expected one wheel and one sdist in {folder}")
    files = [str(wheels[0]), str(sdists[0])]
    _run([sys.executable, "-m", "twine", "check", *files],
         label="twine check")
    env = dict(os.environ)
    env.update({"TWINE_USERNAME": "__token__", "TWINE_PASSWORD": token,
                "TWINE_NON_INTERACTIVE": "1"})
    _run([sys.executable, "-m", "twine", "upload", "--skip-existing",
          "--non-interactive", *files], label="pypi upload", env=env)
    print("pypi: uploaded", version)


def _github(method: str, url: str, token: str,
            data: bytes | None = None) -> tuple[int, object]:
    request = urllib.request.Request(
        url, data=data, method=method,
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "atomzero-release",
                 **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        if exc.code in {404, 422}:
            return exc.code, {}
        raise


def publish_github(token: str, notes: Path, version: str) -> None:
    tag = f"v{version}"
    body = notes.read_text(encoding="utf-8")
    status, release = _github(
        "GET", f"https://api.github.com/repos/{REPO}/releases/tags/{tag}", token)
    if status == 200:
        release_id = release["id"]
        _github("PATCH", f"https://api.github.com/repos/{REPO}/releases/{release_id}",
                token, json.dumps({"name": f"Atom Zero {version}",
                                   "body": body}).encode())
        print("github: updated", release.get("html_url"))
    else:
        payload = json.dumps({
            "tag_name": tag, "target_commitish": "main",
            "name": f"Atom Zero {version}", "body": body,
            "draft": False, "prerelease": False,
        }).encode()
        status, release = _github(
            "POST", f"https://api.github.com/repos/{REPO}/releases", token, payload)
        if status != 201:
            raise SystemExit(f"github release create failed: {status}")
        release_id = release["id"]
        print("github: release", release.get("html_url"))

    status, assets = _github(
        "GET", f"https://api.github.com/repos/{REPO}/releases/{release_id}/assets",
        token)
    items = assets if isinstance(assets, list) else (
        assets.get("assets", []) if isinstance(assets, dict) else [])
    existing = {a.get("name") for a in items} if status == 200 else set()
    for path in sorted((ROOT / f"dist/pypi/{version}").glob("*")):
        if path.suffix not in {".whl", ".gz"} or path.name in existing:
            continue
        name = urllib.parse.quote(path.name)
        request = urllib.request.Request(
            f"https://uploads.github.com/repos/{REPO}/releases/"
            f"{release_id}/assets?name={name}",
            data=path.read_bytes(), method="POST",
            headers={"Authorization": f"Bearer {token}",
                     "Accept": "application/vnd.github+json",
                     "Content-Type": "application/octet-stream",
                     "User-Agent": "atomzero-release"})
        with urllib.request.urlopen(request, timeout=300) as response:
            asset = json.load(response)
        print("github: asset", asset.get("name"), asset.get("size"))


def _askpass() -> tuple[Path, Path]:
    folder = Path(tempfile.mkdtemp(prefix="atomzero-git-"))
    if os.name == "nt":
        script = folder / "askpass.cmd"
        script.write_text("@echo off\r\necho %GH_TOKEN%\r\n", encoding="ascii")
    else:
        script = folder / "askpass.sh"
        script.write_text('#!/bin/sh\nprintf "%s\\n" "$GH_TOKEN"\n', encoding="ascii")
        script.chmod(0o700)
    return folder, script


def git_push(token: str, version: str, files: list[str]) -> None:
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                            cwd=ROOT, capture_output=True, text=True,
                            check=True).stdout.strip()
    if branch != "main":
        raise SystemExit(f"refusing to release from branch {branch!r}")
    files = [name for name in files if name and (ROOT / name).exists()]
    if not files:
        raise SystemExit("no existing files to commit")
    subprocess.run(["git", "add", "--", *files], cwd=ROOT, check=True)
    staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--", *files],
                            cwd=ROOT, capture_output=True, text=True,
                            check=True).stdout.splitlines()
    if staged:
        subprocess.run(["git", "commit", "-m", f"release: Atom Zero {version}",
                        "--", *files], cwd=ROOT, check=True)

    tag = f"v{version}"
    exists = subprocess.run(["git", "tag", "--list", tag], cwd=ROOT,
                            capture_output=True, text=True,
                            check=True).stdout.strip()
    if exists:
        tagged = subprocess.run(["git", "rev-list", "-n1", tag], cwd=ROOT,
                                capture_output=True, text=True,
                                check=True).stdout.strip()
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True,
                              check=True).stdout.strip()
        if tagged != head:
            raise SystemExit(f"tag {tag} already points at another commit")
    else:
        subprocess.run(["git", "tag", "-a", tag, "-m",
                        f"Atom Zero {version}"], cwd=ROOT, check=True)

    folder, script = _askpass()
    env = dict(os.environ)
    env.update({"GH_TOKEN": token, "GIT_ASKPASS": str(script),
                "GIT_TERMINAL_PROMPT": "0"})
    remote = f"https://byjameson@github.com/{REPO}.git"
    try:
        _run(["git", "-c", "credential.helper=", "push", remote,
              "HEAD:main"], label="git push main", env=env)
        _run(["git", "-c", "credential.helper=", "push", remote, tag],
             label="git push tag", env=env)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("git: pushed main and tag", tag)


def _verify_plan(plan_path: Path, args, stage: Path, notes: Path) -> None:
    if not plan_path.is_file():
        raise SystemExit(f"release plan missing: {plan_path}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    decision = plan.get("decision") or {}
    if decision.get("release_ok") is not True:
        raise SystemExit("release plan is not release_ok")
    if plan.get("version") != args.version:
        raise SystemExit("release plan version mismatch")
    if plan.get("dry_run") is not False:
        raise SystemExit("refusing a dry-run plan")
    if plan.get("staged") is not True or plan.get("built") is not True:
        raise SystemExit("release plan is not staged and built")
    recorded_stage = Path(plan.get("stage_dir") or "")
    if not recorded_stage.is_absolute():
        recorded_stage = ROOT / recorded_stage
    if recorded_stage.resolve() != stage.resolve():
        raise SystemExit("release plan stage mismatch")
    if not stage.is_dir():
        raise SystemExit(f"stage is not a directory: {stage}")
    if not notes.is_file():
        raise SystemExit(f"notes file missing: {notes}")
    for name in ("model.pt", "config.json", "README.md"):
        if not (stage / name).is_file():
            raise SystemExit(f"stage missing {name}")
    config = json.loads((stage / "config.json").read_text(encoding="utf-8"))
    if config.get("version") != args.version:
        raise SystemExit("stage config version mismatch")

    candidate_path = Path(plan.get("candidate_json") or "")
    if not candidate_path.is_absolute():
        candidate_path = ROOT / candidate_path
    if not candidate_path.is_file():
        raise SystemExit("candidate JSON missing")
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    if args.version == "4.2.0":
        from research.release_4_2_check import check as check_4_2
        from research.release_4_2_check import reference_4_1
        eval_report = None
        base_eval = plan.get("base_eval")
        if base_eval:
            eval_path = Path(base_eval)
            if not eval_path.is_absolute():
                eval_path = ROOT / eval_path
            if not eval_path.is_file():
                raise SystemExit(f"base eval missing: {eval_path}")
            eval_report = json.loads(eval_path.read_text(encoding="utf-8"))
        strict = check_4_2(candidate, reference=reference_4_1(),
                           eval_report=eval_report,
                           require_improvement=True)
        if not strict.get("release_ok"):
            raise SystemExit(
                f"candidate re-check failed: {strict.get('reasons')}")
        reasons = []
    elif args.version in {"3.8.0", "3.9.0", "4.0.0", "4.1.0"}:
        from research.release_3_8_check import check_3_8
        strict = check_3_8(candidate)
        if not strict.get("release_ok"):
            raise SystemExit(
                f"candidate re-check failed: {strict.get('reasons')}")
        reasons = []
    else:
        decision = check_candidate(
            candidate, parent_both=float(plan["parent_both"]),
            parent_drift=float(plan["parent_drift"]),
            parent_final=float(plan["parent_final"]),
            min_both=float(plan.get("min_both", 0.94)),
            max_drift=float(plan.get("max_drift", 0.19)))
        reasons = list(decision["reasons"])
    reasons.extend(provenance(candidate, version=args.version,
                              parent=plan["parent"]))
    if reasons:
        raise SystemExit(f"candidate re-check failed: {reasons}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--notes", required=True)
    parser.add_argument("--plan", default="")
    parser.add_argument("--hf-repo", default=HF_REPO)
    parser.add_argument("--ms-repo", default=MS_REPO)
    parser.add_argument("--targets", nargs="+",
                        default=["pypi", "hf", "modelscope", "git", "github"])
    parser.add_argument("--git-add", nargs="*", default=[])
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)

    if not VERSION_RE.match(args.version):
        raise SystemExit("version must look like MAJOR.MINOR.PATCH")
    stage = Path(args.stage)
    notes = Path(args.notes)
    if not stage.is_absolute():
        stage = ROOT / stage
    if not notes.is_absolute():
        notes = ROOT / notes
    plan_path = Path(args.plan) if args.plan else (
        ROOT / f"dist/release_plan_{args.version}.json")
    if not plan_path.is_absolute():
        plan_path = ROOT / plan_path

    _verify_plan(plan_path, args, stage, notes)

    known = {"hf": "hugging face", "modelscope": "modelscope",
             "pypi": "pypi token", "git": "github", "github": "github"}
    unknown = [target for target in args.targets if target not in known]
    if unknown:
        raise SystemExit(f"unknown targets: {unknown}")
    if "git" in args.targets and not args.git_add:
        raise SystemExit("--git-add is required for the git target")

    map_ = tokens() if args.execute else {}
    if args.execute:
        missing = sorted({known[t] for t in args.targets if not map_.get(known[t])})
        if missing:
            raise SystemExit(f"missing token labels: {missing}")

    print(json.dumps({"version": args.version, "stage": str(stage),
                      "notes": str(notes), "targets": args.targets,
                      "execute": args.execute}, indent=2))
    if not args.execute:
        return 0

    if "pypi" in args.targets:
        publish_pypi(args.version, map_["pypi token"])
    if "hf" in args.targets:
        publish_hf(map_["hugging face"], stage, args.version, args.hf_repo)
    if "modelscope" in args.targets:
        publish_modelscope(map_["modelscope"], stage, args.version, args.ms_repo)
    if "git" in args.targets:
        git_push(map_["github"], args.version, args.git_add)
    if "github" in args.targets:
        publish_github(map_["github"], notes, args.version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
