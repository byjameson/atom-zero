"""Publish Atom Zero 4.9.0: verifier pipeline, two adapters, package, GitHub.

Dry-run by default. Tokens are read from the environment and never written.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.9.0"
TAG = f"v{VERSION}"
GITHUB_REPO = "byjameson/atom-zero"
STAGE = ROOT / "dist" / "release_490"
MANIFEST = STAGE / "manifest.json"
PYPI_DIR = ROOT / "dist" / "pypi" / VERSION
PYPI_FILES = (f"atomzero-{VERSION}-py3-none-any.whl",
              f"atomzero-{VERSION}.tar.gz")
GITHUB_NOTES = ROOT / "docs" / "RELEASE_4.9.0_GITHUB.md"
TARGETS = ("pypi", "hf", "modelscope", "github")


def manifest() -> dict:
    if not MANIFEST.is_file():
        raise SystemExit(f"missing staged manifest: {MANIFEST}")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def token(*names: str) -> str:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def hf_token() -> str:
    return token("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN")


def pypi_token() -> str:
    return token("TWINE_PASSWORD", "PYPI_TOKEN")


def github_token() -> str:
    return token("GITHUB_TOKEN", "GH_TOKEN")


def modelscope_token() -> str:
    return token("MODELSCOPE_API_TOKEN", "MODELSCOPE_TOKEN")


def token_for(target: str) -> str:
    return {"hf": hf_token, "pypi": pypi_token, "github": github_token,
            "modelscope": modelscope_token}[target]()


def required_files() -> dict[str, Path]:
    files = {"github_notes": GITHUB_NOTES}
    for name in PYPI_FILES:
        files[name] = PYPI_DIR / name
    for adapter in manifest()["adapters"]:
        directory = STAGE / adapter["dir"]
        for name in ("adapter_config.json", "adapter_model.safetensors",
                     "README.md"):
            files[f"{adapter['dir']}/{name}"] = directory / name
    return files


def missing_files(files: dict[str, Path]) -> list[str]:
    return [name for name, path in files.items() if not path.is_file()]


def publish_hf(execute: bool) -> list[dict]:
    from huggingface_hub import HfApi

    results = []
    for adapter in manifest()["adapters"]:
        repo = adapter["repo"]
        directory = STAGE / adapter["dir"]
        if not execute:
            results.append({"target": "hf", "status": "dry-run", "repo": repo,
                            "url": f"https://huggingface.co/{repo}"})
            continue
        api = HfApi(token=hf_token())
        api.create_repo(repo_id=repo, repo_type="model", exist_ok=True)
        api.upload_folder(
            repo_id=repo, repo_type="model", folder_path=str(directory),
            commit_message=f"Atom Zero {VERSION} verifier pipeline adapter")
        results.append({"target": "hf", "status": "uploaded", "repo": repo,
                        "url": f"https://huggingface.co/{repo}"})
    return results


def _strip_front_matter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:].lstrip("\n")
    return text


def publish_modelscope(execute: bool) -> list[dict]:
    from modelscope.hub.api import HubApi

    results = []
    api = HubApi() if execute else None
    if execute:
        api.login(modelscope_token())
    for adapter in manifest()["adapters"]:
        repo = adapter["repo"]
        directory = STAGE / adapter["dir"]
        if not execute:
            results.append({"target": "modelscope", "status": "dry-run",
                            "repo": repo,
                            "url": f"https://modelscope.cn/models/{repo}"})
            continue
        try:
            api.create_model(repo)
        except Exception as exc:
            print(f"modelscope create_model: {exc}")
        api.upload_folder(repo_id=repo, folder_path=str(directory))
        card = directory / "README.md"
        stripped = _strip_front_matter(card.read_text(encoding="utf-8"))
        if stripped != card.read_text(encoding="utf-8"):
            tmp = directory / ".README.modelscope.md"
            tmp.write_text(stripped, encoding="utf-8")
            try:
                api.upload_file(
                    repo_id=repo, path_or_fileobj=str(tmp),
                    path_in_repo="README.md",
                    commit_message="docs: ModelScope card without HF front matter")
            finally:
                tmp.unlink(missing_ok=True)
        results.append({"target": "modelscope", "status": "uploaded",
                        "repo": repo,
                        "url": f"https://modelscope.cn/models/{repo}"})
    return results


def publish_pypi(execute: bool) -> dict:
    if not execute:
        return {"target": "pypi", "status": "dry-run",
                "url": f"https://pypi.org/project/atomzero/{VERSION}/"}
    env = dict(os.environ)
    env["TWINE_USERNAME"] = "__token__"
    env["TWINE_PASSWORD"] = pypi_token()
    files = [str(PYPI_DIR / name) for name in PYPI_FILES]
    subprocess.run(
        [sys.executable, "-m", "twine", "upload", "--skip-existing",
         "--non-interactive", *files], cwd=ROOT, check=True, env=env)
    return {"target": "pypi", "status": "uploaded",
            "url": f"https://pypi.org/project/atomzero/{VERSION}/"}


def _github_request(url: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={
            "Authorization": f"Bearer {github_token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "atomzero-release",
            "Content-Type": "application/json",
        },
        method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def publish_github(execute: bool) -> dict:
    if not execute:
        return {"target": "github", "status": "dry-run", "tag": TAG,
                "url": f"https://github.com/{GITHUB_REPO}/releases/tag/{TAG}"}
    tag_exists = subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"refs/tags/{TAG}"],
        cwd=ROOT, capture_output=True, text=True).returncode == 0
    if not tag_exists:
        subprocess.run(
            ["git", "tag", "-a", TAG, "-m",
             f"Atom Zero {VERSION} verifier-guided pipeline"],
            cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", TAG], cwd=ROOT, check=True)
    body = GITHUB_NOTES.read_text(encoding="utf-8")
    payload = {
        "tag_name": TAG,
        "name": f"Atom Zero {VERSION} - verifier-guided instruction pipeline",
        "body": body,
        "draft": False,
        "prerelease": False,
    }
    try:
        release = _github_request(
            f"https://api.github.com/repos/{GITHUB_REPO}/releases", payload)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        if exc.code == 422 and "already_exists" in detail:
            release = _github_request(
                f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{TAG}")
        else:
            raise
    return {"target": "github", "status": "published", "tag": TAG,
            "url": release.get("html_url", "")}


PUBLISHERS = {"hf": publish_hf, "modelscope": publish_modelscope,
              "pypi": publish_pypi, "github": publish_github}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--targets", nargs="+", choices=TARGETS,
                        default=list(TARGETS))
    args = parser.parse_args(argv)
    files = required_files()
    missing = missing_files(files)
    if missing:
        print(json.dumps({"missing_files": missing}, indent=2))
        return 2
    readiness = {target: bool(token_for(target)) for target in args.targets}
    missing_tokens = [name for name, ready in readiness.items() if not ready]
    plan = {
        "version": VERSION,
        "execute": bool(args.execute),
        "targets": args.targets,
        "tokens": {name: ("present" if ready else "missing")
                   for name, ready in readiness.items()},
        "adapters": [adapter["repo"] for adapter in manifest()["adapters"]],
        "files": {name: {"bytes": path.stat().st_size}
                  for name, path in files.items()},
    }
    print(json.dumps(plan, indent=2))
    if args.execute and missing_tokens:
        print(json.dumps({"error": "missing tokens; aborting before upload",
                          "missing": missing_tokens}, indent=2))
        return 2
    results = []
    for target in args.targets:
        if args.execute and not readiness[target]:
            continue
        results.append(PUBLISHERS[target](args.execute))
    print(json.dumps({"results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
