"""Upload the 3.1.0 model cards to HF and ModelScope for both tiers."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
STAGE_63 = ROOT / "dist/hf/atom-zero-63m-2.6.0"
STAGE_15 = ROOT / "dist/hf/atom-zero-1.5b-3.1.0"


def tokens() -> dict[str, str]:
    found = {}
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        found[label.strip().lower()] = value.strip()
    return found


def upload(card: Path, hf_repo: str, ms_repo: str,
           hf_token: str, ms_token: str, extra: list[Path] | None = None) -> None:
    from huggingface_hub import HfApi
    api = HfApi(token=hf_token)
    api.upload_file(
        path_or_fileobj=str(card), path_in_repo="README.md",
        repo_id=hf_repo,
        commit_message="docs: Atom Zero 3.1.0 tier cards")
    for path in extra or []:
        api.upload_file(
            path_or_fileobj=str(path), path_in_repo=path.name,
            repo_id=hf_repo,
            commit_message="config: Atom Zero 3.1.0 packaging")
    print("hf: README updated", hf_repo)
    from modelscope.hub.api import HubApi
    HubApi().upload_file(
        repo_id=ms_repo, path_or_fileobj=str(card), path_in_repo="README.md",
        token=ms_token, commit_message="docs: Atom Zero 3.1.0 tier cards")
    for path in extra or []:
        HubApi().upload_file(
            repo_id=ms_repo, path_or_fileobj=str(path), path_in_repo=path.name,
            token=ms_token, commit_message="config: Atom Zero 3.1.0 packaging")
    print("modelscope: README updated", ms_repo)


def main() -> int:
    tok = tokens()
    card_63 = ROOT / "docs/MODEL_CARD.md"
    card_15 = ROOT / "docs/MODEL_CARD_1.5B.md"
    upload(card_63, "byjameson/atom-zero-63m-balanced",
           "byjameson/atom-zero-63m-balanced", tok["hugging face"],
           tok["modelscope"],
           extra=[STAGE_63 / "config.json"])
    upload(card_15, "byjameson/atom-zero-1.5b",
           "byjameson/atom-zero-1.5b", tok["hugging face"],
           tok["modelscope"])
    print(json.dumps({"updated": [str(card_63), str(card_15)]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
