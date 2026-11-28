"""Publish Atom Zero 2.5.0 (internal release helper, never committed)."""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
STAGE = ROOT / "dist/hf/atom-zero-63m-2.6.0"
VERSION = "2.6.0"
REPO = "byjameson/atom-zero"
HF_REPO = "byjameson/atom-zero-63m-balanced"
MS_REPO = "byjameson/atom-zero-63m-balanced"


def tokens() -> dict[str, str]:
    found = {}
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        found[label.strip().lower()] = value.strip()
    return found


def publish_hf(token: str) -> None:
    from huggingface_hub import HfApi
    HfApi(token=token).upload_folder(
        repo_id=HF_REPO, folder_path=str(STAGE),
        commit_message=f"Atom Zero {VERSION}: spillover adapter + identity tool")
    print("hf: uploaded", HF_REPO)


def publish_modelscope(token: str) -> None:
    from modelscope.hub.api import HubApi
    HubApi().upload_folder(repo_id=MS_REPO, folder_path=str(STAGE),
                           commit_message=f"Atom Zero {VERSION}",
                           token=token)
    print("modelscope: uploaded", MS_REPO)


def git_push(token: str) -> None:
    files = [
        "README.md", "docs/MODEL_CARD.md", "docs/RELEASE_ATOMZERO_2.6.0.md",
        "docs/NEXT_SESSION.md", "pyproject.toml", "src/atomzero/__init__.py",
        "src/atomzero/chat_server.py", "src/atomzero/format_router.py",
        "src/atomzero/identity_router.py",
        "src/atomzero/numeric_router.py", "src/atomzero/recall_router.py",
        "tests/test_identity_router.py", "tests/test_numeric_router.py",
        "tests/test_recall_router.py", "tests/test_format_router.py",
        "tests/test_smoke.py",
        "research/stage_release.py", "research/ms_upload_sharded.py",
        "research/instruction_eval.py", "research/instruction_eval_routed.py",
        "research/filler_audit.py", "research/arc_baseline_v2.py",
        "research/build_dolly_mix.py", "research/dolly_probe.py",
        "research/build_format_pack.py", "research/build_format_pack_fast.py",
        "research/build_multiturn_fix.py", "research/build_instruction_mix_v3.py",
        "research/publish_260.py", "research/update_cards_250.py",
    ]
    subprocess.run(["git", "add", *files], cwd=ROOT, check=True)
    message = f"release: Atom Zero {VERSION} broad-data adapter"
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT)
    if staged.returncode != 0:
        subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    clean = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                           check=True, capture_output=True, text=True).stdout.strip()
    remote = f"https://byjameson:{token}@github.com/{REPO}.git"
    try:
        subprocess.run(["git", "remote", "set-url", "origin", remote],
                       cwd=ROOT, check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT,
                       check=True, capture_output=True)
        subprocess.run(["git", "tag", "-f", f"v{VERSION}"], cwd=ROOT, check=True)
        subprocess.run(["git", "push", "-f", "origin", f"v{VERSION}"], cwd=ROOT,
                       check=True, capture_output=True)
    finally:
        subprocess.run(["git", "remote", "set-url", "origin", clean],
                       cwd=ROOT, check=True, capture_output=True)
    print("git: pushed main and tag", f"v{VERSION}")


def github_release(token: str) -> None:
    body = (ROOT / "docs/RELEASE_ATOMZERO_2.6.0.md").read_text(encoding="utf-8")
    payload = json.dumps({
        "tag_name": f"v{VERSION}",
        "target_commitish": "main",
        "name": f"Atom Zero {VERSION}",
        "body": body,
        "draft": False,
        "prerelease": False,
    }).encode()
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases",
        data=payload, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "User-Agent": "atomzero-release"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    print("github: release", data.get("html_url"))


def main() -> int:
    map_ = tokens()
    hf = map_.get("hugging face", "")
    ms = map_.get("modelscope", "")
    gh = map_.get("github", "")
    if not hf or not ms or not gh:
        print("missing token labels")
        return 1
    targets = sys.argv[1:]
    if not targets or "hf" in targets:
        publish_hf(hf)
    if not targets or "ms" in targets:
        publish_modelscope(ms)
    if not targets or "git" in targets:
        git_push(gh)
    if not targets or "gh" in targets:
        github_release(gh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
