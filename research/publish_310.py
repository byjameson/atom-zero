"""Publish Atom Zero 3.1.0 (internal release helper, never committed).

PyPI is uploaded separately with twine. This helper handles the HF and
ModelScope weights, the git tag and the GitHub release.
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
STAGE = ROOT / "dist/hf/atom-zero-1.5b-3.1.0"
VERSION = "3.1.0"
REPO = "byjameson/atom-zero"
HF_REPO = "byjameson/atom-zero-1.5b"
MS_REPO = "byjameson/atom-zero-1.5b"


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
    api = HfApi(token=token)
    api.create_repo(repo_id=HF_REPO, repo_type="model", exist_ok=True)
    api.upload_folder(
        repo_id=HF_REPO, folder_path=str(STAGE),
        commit_message=f"Atom Zero {VERSION}: 1.5B bridge tier")
    api.update_repo_settings(repo_id=HF_REPO, private=False)
    print("hf: uploaded", HF_REPO)


def publish_modelscope() -> None:
    from modelscope.hub.api import HubApi
    tok = tokens()["modelscope"]
    try:
        HubApi().create_model(MS_REPO, token=tok)
    except Exception as exc:
        print("modelscope: create_model skipped:", type(exc).__name__,
              flush=True)
    subprocess.run(
        [sys.executable, str(ROOT / "research/ms_upload_sharded_file.py"),
         "--stage", str(STAGE.relative_to(ROOT)), "--version", VERSION,
         "--file", "model.safetensors", "--repo", MS_REPO],
        cwd=ROOT, check=True)
    print("modelscope: uploaded", MS_REPO)


def git_push(token: str) -> None:
    files = [
        "README.md", "NOTICE", "pyproject.toml",
        "docs/MODEL_CARD.md", "docs/MODEL_CARD_1.5B.md",
        "docs/RELEASE_ATOMZERO_3.1.0.md", "docs/NEXT_SESSION.md",
        "docs/RELEASE_3.1_NEGATIVE.md", "docs/RELEASE_3.1_PLAN.md",
        "docs/RELEASE_3.1_SOCIAL.md", "docs/RELEASE_3.1_EVIDENCE.md",
        "docs/SCALING_PLAN.md",
        "src/atomzero/__init__.py", "src/atomzero/chat_server.py",
        "src/atomzero/hf_backend.py", "src/atomzero/quickstart.py",
        "src/atomzero/identity_router.py",
        "tests/test_chat_server.py", "tests/test_quickstart.py",
        "tests/test_hf_backend.py", "tests/test_identity_router.py",
        "tests/test_safety_checks.py", "tests/test_smoke.py",
        "scripts/verify_release.py",
        "research/build_15b_card.py", "research/build_15b_release_notes.py",
        "research/build_15b_article.py", "research/build_31_release_notes.py",
        "research/update_cards_300.py",
        "research/refresh_stage_card.py",
        "research/stage_hf_release.py", "research/publish_300.py",
        "research/publish_310.py", "research/release_300_local.ps1",
        "research/ms_upload_sharded_file.py", "research/hf_gate.py",
        "research/hf_copy_probe.py", "research/hf_multi_probe.py",
        "research/hf_benign_probe.py", "research/merge_qwen_lora.py",
        "research/hf_sample.py", "research/multi_reference_overlap.py",
        "research/smoke_hf_server.py", "research/merge_gate_sections.py",
        "research/hf_system_probe.py", "research/update_profiles_300.py",
        "research/hf_prompt_ab.py", "research/safety_checks.py",
        "research/build_crisis_repair.py", "research/train_dense_lm.py",
        "research/make_chat_corpus_scaled.py",
    ]
    existing = [name for name in files if (ROOT / name).exists()]
    subprocess.run(["git", "add", *existing], cwd=ROOT, check=True)
    message = f"release: Atom Zero {VERSION} 1.5B bridge tier"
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
        subprocess.run(["git", "tag", "-f", f"v{VERSION}"], cwd=ROOT,
                       check=True)
        subprocess.run(["git", "push", "-f", "origin", f"v{VERSION}"],
                       cwd=ROOT, check=True, capture_output=True)
    finally:
        subprocess.run(["git", "remote", "set-url", "origin", clean],
                       cwd=ROOT, check=True, capture_output=True)
    print("git: pushed main and tag", f"v{VERSION}")


def github_release(token: str) -> None:
    body = (ROOT / f"docs/RELEASE_ATOMZERO_{VERSION}.md").read_text(
        encoding="utf-8")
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
    release_id = data["id"]
    print("github: release", data.get("html_url"))
    for path in sorted((ROOT / "dist/pypi/3.1.0").glob("*")):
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


def main() -> int:
    map_ = tokens()
    hf = map_.get("hugging face", "")
    gh = map_.get("github", "")
    if not hf or not gh:
        print("missing token labels")
        return 1
    targets = sys.argv[1:]
    if not targets or "hf" in targets:
        publish_hf(hf)
    if not targets or "ms" in targets:
        publish_modelscope()
    if not targets or "git" in targets:
        git_push(gh)
    if not targets or "gh" in targets:
        github_release(gh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
