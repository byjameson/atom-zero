"""Publish Atom Zero 3.4.0 (internal release helper).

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
STAGE = ROOT / "dist/hf/atom-zero-150m-3.4.0"
VERSION = "3.4.0"
REPO = "byjameson/atom-zero"
HF_REPO = "byjameson/atom-zero-150m"
MS_REPO = "byjameson/atom-zero-150m"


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
        commit_message=f"Atom Zero {VERSION}: 150M safety-routed self-edit tier")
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
         "--file", "model.pt", "--repo", MS_REPO],
        cwd=ROOT, check=True)
    print("modelscope: uploaded", MS_REPO)


def git_push(token: str) -> None:
    files = [
        "README.md", "NOTICE", "pyproject.toml", "CHANGELOG.md",
        "docs/MODEL_CARD.md", "docs/MODEL_CARD_150M.md",
        "docs/MODEL_CARD_1.5B.md", "docs/MODEL_CARD_150M_340.md",
        "docs/RELEASE_ATOMZERO_3.4.0.md", "docs/RELEASE_3.4_ARTICLE.md",
        "docs/RELEASE_3.4_SOCIAL.md", "docs/ROUTED_SELF_EDIT.md",
        "docs/SELF_EDIT_V2_V3.md",
        "docs/RELEASE_3.2_ARTICLE.md", "docs/RELEASE_3.2_SOCIAL.md",
        "docs/RELEASE_3.2_GATE_DECISION.md", "docs/RELEASE_3.2_NEGATIVE.md",
        "docs/RELEASE_3.3_ARTICLE.md", "docs/RELEASE_3.3_SOCIAL.md",
        "docs/SELF_EDIT_PILOT_2026_11_30.md", "docs/RELEASE_3.2_EVIDENCE.md",
        "docs/INKLING_REVIEW.md", "docs/PHILOSOPHY_LOOP.md",
        "docs/SCALING_PLAN.md", "docs/NEXT_SESSION.md",
        "src/atomzero/__init__.py", "src/atomzero/quickstart.py",
        "tests/test_smoke.py",
        "scripts/verify_release.py", "research/stage_release_150m.py",
        "research/publish_340.py", "research/ms_upload_sharded_file.py",
        "research/routed_model.py", "research/bundle_routed_checkpoint.py",
        "research/make_router_checkpoint.py", "research/gate_candidate.py",
        "research/candidate_registry.py", "research/propose_edit.py",
        "research/build_self_edit_v3.py", "research/merge_checkpoints.py",
        "research/verify_modelscope_release.py",
        "research/run_self_edit_150m.py", "research/self_edit_loop.py",
        "research/results/gate150_crisis_topup.json",
        "research/results/multi200_150m_crisis_topup.json",
        "research/results/product_suite_150m_crisis_topup.json",
        "research/results/sft150_crisis_topup.json",
        "research/results/gate_selfedit_320_edit0.json",
        "research/results/product_suite_selfedit_320_edit0.json",
        "research/results/multi200_selfedit_320_edit0.json",
        "research/results/ms320_verify.json",
        "research/results/product_suite_routed_v3_s13.json",
        "research/results/routed_s13_gate.json",
        "research/results/routed_s13_multi.json",
        "research/results/routed_s17_gate.json",
        "research/results/routed_s17_multi.json",
        "research/results/routed_s17_product.json",
        "research/results/routed_s23_gate.json",
        "research/results/routed_s23_multi.json",
        "research/results/routed_s23_product.json",
        "research/results/sft_selfedit_v3_seed13_retrain.json",
        "research/results/sft_selfedit_v3_seed17.json",
        "research/results/sft_selfedit_v3_seed23.json",
    ]
    existing = [name for name in files if (ROOT / name).exists()]
    subprocess.run(["git", "add", *existing], cwd=ROOT, check=True)
    message = f"release: Atom Zero {VERSION} 150M safety-routed self-edit tier"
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
        subprocess.run(["git", "remote", "set-url", "origin", clean], cwd=ROOT,
                       check=True, capture_output=True)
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
    for path in sorted((ROOT / f"dist/pypi/{VERSION}").glob("*")):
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
    targets = sys.argv[1:] or ["hf", "modelscope", "git", "github"]
    if "hf" in targets:
        publish_hf(hf)
    if "modelscope" in targets:
        publish_modelscope()
    if "git" in targets:
        git_push(gh)
    if "github" in targets:
        github_release(gh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
