"""Publish Atom Zero 4.15.0 (eight exact-skill tools + chat correction v27).

Dry-run by default. With ``--execute`` uploads to every selected target; if a
required token is missing it aborts before uploading anything. Tokens are read
from the environment and never printed.

    python scripts/publish_415.py
    python scripts/publish_415.py --execute
    python scripts/publish_415.py --execute --targets pypi hf github
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.15.0"
TAG = f"v{VERSION}"
ADAPTER_REPO = "byjameson/atom-zero-1.5b-chat-correction-v27"
GITHUB_REPO = "byjameson/atom-zero"
ADAPTER = ROOT / "tmp" / "hf_chat_correction_v27"
PYPI_DIR = ROOT / "dist" / "pypi" / VERSION
PYPI_FILES = (f"atomzero-{VERSION}-py3-none-any.whl",
              f"atomzero-{VERSION}.tar.gz")
GITHUB_NOTES = ROOT / "docs" / "RELEASE_4.15.0_GITHUB.md"
TARGETS = ("pypi", "hf", "modelscope", "github")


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


def required_files() -> dict[str, Path]:
    files = {
        "adapter_config": ADAPTER / "adapter_config.json",
        "adapter_weights": ADAPTER / "adapter_model.safetensors",
        "adapter_readme": ADAPTER / "README.md",
        "github_notes": GITHUB_NOTES,
    }
    for name in PYPI_FILES:
        files[name] = PYPI_DIR / name
    return files


def missing_files(files: dict[str, Path]) -> list[str]:
    return [name for name, path in files.items() if not path.is_file()]


def _git_with_token(args: list[str]) -> None:
    env = dict(os.environ)
    env["GH_TOKEN"] = github_token()
    with tempfile.TemporaryDirectory() as td:
        askpass = Path(td) / "askpass.cmd"
        askpass.write_text("@echo off\r\necho %GH_TOKEN%\r\n",
                           encoding="ascii")
        env["GIT_ASKPASS"] = str(askpass)
        env["GIT_TERMINAL_PROMPT"] = "0"
        subprocess.run(
            ["git", "-c", "credential.helper=", "-c",
             f"core.askpass={askpass}", *args],
            cwd=ROOT, check=True, env=env)


def publish_hf(execute: bool) -> dict:
    if not execute:
        return {"target": "hf", "status": "dry-run", "repo": ADAPTER_REPO,
                "url": f"https://huggingface.co/{ADAPTER_REPO}"}
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token())
    api.create_repo(repo_id=ADAPTER_REPO, repo_type="model", exist_ok=True)
    api.upload_folder(
        repo_id=ADAPTER_REPO, repo_type="model", folder_path=str(ADAPTER),
        commit_message="Atom Zero 4.15.0: v27 chat correction stack")
    return {"target": "hf", "status": "uploaded",
            "url": f"https://huggingface.co/{ADAPTER_REPO}"}


def _strip_front_matter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:].lstrip("\n")
    return text


def _modelscope_exists(repo: str) -> bool:
    try:
        request = urllib.request.Request(
            f"https://modelscope.cn/api/v1/models/{repo}",
            headers={"User-Agent": "atomzero-release"})
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status == 200
    except Exception:
        return False


def publish_modelscope(execute: bool) -> dict:
    if not execute:
        return {"target": "modelscope", "status": "dry-run",
                "repo": ADAPTER_REPO,
                "url": f"https://modelscope.cn/models/{ADAPTER_REPO}"}
    from modelscope.hub.api import HubApi

    api = HubApi()
    api.login(modelscope_token())
    if not _modelscope_exists(ADAPTER_REPO):
        try:
            api.create_model(ADAPTER_REPO)
        except Exception as exc:  # already exists is acceptable
            print(f"modelscope create_model: {exc}")
    api.upload_folder(repo_id=ADAPTER_REPO, folder_path=str(ADAPTER))
    card = ADAPTER / "README.md"
    stripped = _strip_front_matter(card.read_text(encoding="utf-8"))
    if stripped != card.read_text(encoding="utf-8"):
        tmp = ADAPTER / ".README.modelscope.md"
        tmp.write_text(stripped, encoding="utf-8")
        try:
            api.upload_file(
                repo_id=ADAPTER_REPO, path_or_fileobj=str(tmp),
                path_in_repo="README.md",
                commit_message="docs: ModelScope card without HF front matter")
        finally:
            tmp.unlink(missing_ok=True)
    return {"target": "modelscope", "status": "uploaded",
            "url": f"https://modelscope.cn/models/{ADAPTER_REPO}"}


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
         "--non-interactive", *files],
        cwd=ROOT, check=True, env=env)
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
             "Atom Zero 4.15.0: chat correction v27 stack"],
            cwd=ROOT, check=True)
    _git_with_token([
        "push", f"https://byjameson@github.com/{GITHUB_REPO}.git",
        f"refs/tags/{TAG}"])
    body = GITHUB_NOTES.read_text(encoding="utf-8")
    payload = {
        "tag_name": TAG,
        "target_commitish": "main",
        "name": f"Atom Zero {VERSION} - chat correction v27 stack",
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
    for name in PYPI_FILES:
        path = PYPI_DIR / name
        data = path.read_bytes()
        upload = urllib.request.Request(
            f"https://uploads.github.com/repos/{GITHUB_REPO}/releases/"
            f"{release['id']}/assets?name={name}",
            data=data, method="POST",
            headers={
                "Authorization": f"Bearer {github_token()}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/octet-stream",
                "User-Agent": "atomzero-release",
            })
        try:
            with urllib.request.urlopen(upload, timeout=300) as response:
                asset = json.loads(response.read().decode("utf-8"))
            print("asset", asset["name"], asset["size"])
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code == 422 and "already_exists" in detail:
                print("asset exists", name)
            else:
                raise
    return {"target": "github", "status": "published", "tag": TAG,
            "url": release.get("html_url", "")}


PUBLISHERS = {
    "hf": publish_hf,
    "modelscope": publish_modelscope,
    "pypi": publish_pypi,
    "github": publish_github,
}


def token_for(target: str) -> str:
    return {
        "hf": hf_token,
        "modelscope": modelscope_token,
        "pypi": pypi_token,
        "github": github_token,
    }[target]()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true",
                        help="actually upload; without it this is a dry-run")
    parser.add_argument("--targets", nargs="+", choices=TARGETS,
                        default=list(TARGETS))
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    files = required_files()
    missing = missing_files(files)
    if missing:
        print(json.dumps({"missing_files": missing}, indent=2))
        return 2
    readiness = {target: bool(token_for(target)) for target in args.targets}
    missing_tokens = [name for name, ready in readiness.items() if not ready]
    plan = {
        "version": VERSION,
        "adapter_repo": ADAPTER_REPO,
        "execute": bool(args.execute),
        "targets": args.targets,
        "tokens": {name: ("present" if ready else "missing")
                   for name, ready in readiness.items()},
        "files": {name: {"bytes": path.stat().st_size}
                  for name, path in files.items()},
    }
    print(json.dumps(plan, indent=2))
    if args.execute and missing_tokens:
        print(json.dumps({"missing_tokens": missing_tokens}))
        return 2
    results = []
    for target in args.targets:
        results.append(PUBLISHERS[target](args.execute))
    print(json.dumps({"results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
