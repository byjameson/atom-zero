"""Publish one gated release to PyPI, HF, ModelScope, GitHub and the repo tag.

This is the mechanical half of a release. It refuses to run unless the release
plan for the version exists and says `release_ok: true`. Uploading requires
`--execute`; without it the script only prints what it would do.

Tokens are read from the local token file and are never printed.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
REPO = "byjameson/atom-zero"
HF_REPO = "byjameson/atom-zero-150m"
MS_REPO = "byjameson/atom-zero-150m"


def tokens() -> dict[str, str]:
    found: dict[str, str] = {}
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        found[label.strip().lower()] = value.strip()
    return found


def _run(cmd: list[str], **kwargs) -> None:
    print("+", " ".join(cmd[:4]), "...", flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True, **kwargs)


def publish_hf(token: str, stage: Path, version: str) -> None:
    from huggingface_hub import HfApi
    api = HfApi(token=token)
    api.create_repo(repo_id=HF_REPO, repo_type="model", exist_ok=True)
    api.upload_folder(repo_id=HF_REPO, folder_path=str(stage),
                      commit_message=f"Atom Zero {version}: gated 150M release")
    api.update_repo_settings(repo_id=HF_REPO, private=False)
    print("hf: uploaded", HF_REPO)


def publish_modelscope(stage: Path, version: str) -> None:
    from modelscope.hub.api import HubApi
    tok = tokens()["modelscope"]
    try:
        HubApi().create_model(MS_REPO, token=tok)
    except Exception as exc:
        print("modelscope: create_model skipped:", type(exc).__name__)
    _run([sys.executable, "research/ms_upload_sharded_file.py",
          "--stage", str(stage.relative_to(ROOT)), "--version", version,
          "--file", "model.pt", "--repo", MS_REPO])
    print("modelscope: uploaded", MS_REPO)


def publish_pypi(version: str) -> None:
    token = tokens()["pypi token"]
    artifacts = sorted((ROOT / f"dist/pypi/{version}").glob("*"))
    files = [str(p) for p in artifacts if p.suffix in {".whl", ".gz"}]
    if not files:
        raise SystemExit(f"no PyPI artifacts in dist/pypi/{version}")
    _run([sys.executable, "-m", "twine", "upload", "--username", "__token__",
          "--password", token, *files])
    print("pypi: uploaded", version)


def git_push(token: str, version: str, files: list[str]) -> None:
    existing = [name for name in files if (ROOT / name).exists()]
    if existing:
        _run(["git", "add", *existing])
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT)
    if staged.returncode != 0:
        _run(["git", "commit", "-m", f"release: Atom Zero {version}"])
    clean = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                           check=True, capture_output=True, text=True).stdout.strip()
    remote = f"https://byjameson:{token}@github.com/{REPO}.git"
    try:
        subprocess.run(["git", "remote", "set-url", "origin", remote],
                       cwd=ROOT, check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT,
                       check=True, capture_output=True)
        subprocess.run(["git", "tag", "-f", f"v{version}"], cwd=ROOT, check=True)
        subprocess.run(["git", "push", "-f", "origin", f"v{version}"],
                       cwd=ROOT, check=True, capture_output=True)
    finally:
        subprocess.run(["git", "remote", "set-url", "origin", clean], cwd=ROOT,
                       check=True, capture_output=True)
    print("git: pushed main and tag", f"v{version}")


def github_release(token: str, notes: Path, version: str) -> None:
    body = notes.read_text(encoding="utf-8")
    payload = json.dumps({
        "tag_name": f"v{version}", "target_commitish": "main",
        "name": f"Atom Zero {version}", "body": body,
        "draft": False, "prerelease": False,
    }).encode()
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases", data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "User-Agent": "atomzero-release"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    release_id = data["id"]
    print("github: release", data.get("html_url"))
    for path in sorted((ROOT / f"dist/pypi/{version}").glob("*")):
        if path.suffix not in {".whl", ".gz"}:
            continue
        asset_request = urllib.request.Request(
            f"https://uploads.github.com/repos/{REPO}/releases/"
            f"{release_id}/assets?name={path.name}",
            data=path.read_bytes(), method="POST",
            headers={"Authorization": f"Bearer {token}",
                     "Accept": "application/vnd.github+json",
                     "Content-Type": "application/octet-stream",
                     "User-Agent": "atomzero-release"})
        with urllib.request.urlopen(asset_request, timeout=300) as response:
            asset = json.load(response)
        print("github: asset", asset.get("name"), asset.get("size"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--notes", required=True)
    parser.add_argument("--plan", default="")
    parser.add_argument("--targets", nargs="+",
                        default=["hf", "modelscope", "pypi", "git", "github"])
    parser.add_argument("--git-add", nargs="*", default=[])
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)

    plan_path = Path(args.plan) if args.plan else (
        ROOT / f"dist/release_plan_{args.version}.json")
    if not plan_path.is_file():
        raise SystemExit(f"release plan missing: {plan_path}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not (plan.get("decision") or {}).get("release_ok"):
        raise SystemExit("release plan is not release_ok")

    stage = Path(args.stage)
    notes = Path(args.notes)
    if not stage.is_absolute():
        stage = ROOT / stage
    if not notes.is_absolute():
        notes = ROOT / notes
    for required in (stage, notes):
        if not required.exists():
            raise SystemExit(f"missing release input: {required}")

    map_ = tokens()
    known = {"hf": "hugging face", "modelscope": "modelscope",
             "pypi": "pypi token", "git": "github", "github": "github"}
    unknown = [t for t in args.targets if t not in known]
    if unknown:
        raise SystemExit(f"unknown targets: {unknown}")
    missing = sorted({known[t] for t in args.targets if not map_.get(known[t])})
    if missing:
        raise SystemExit(f"missing token labels: {missing}")

    print(json.dumps({"version": args.version, "stage": str(stage),
                      "notes": str(notes), "targets": args.targets,
                      "execute": args.execute}, indent=2))
    if not args.execute:
        return 0

    if "hf" in args.targets:
        publish_hf(map_["hugging face"], stage, args.version)
    if "modelscope" in args.targets:
        publish_modelscope(stage, args.version)
    if "pypi" in args.targets:
        publish_pypi(args.version)
    if "git" in args.targets:
        git_push(map_["github"], args.version, args.git_add)
    if "github" in args.targets:
        github_release(map_["github"], notes, args.version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
