"""Re-upload the updated model card (README.md) to HF and ModelScope."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
STAGE = ROOT / "dist/hf/atom-zero-63m-2.5.0"


def tokens() -> dict[str, str]:
    found = {}
    for line in Path(r"C:\Users\biris\Desktop\tokenlar.txt").read_text(
            encoding="utf-8", errors="replace").splitlines():
        low = line.lower()
        if ":" in line and low.startswith("hugging face"):
            found["hf"] = line.split(":", 1)[1].strip()
        elif ":" in line and low.startswith("modelscope"):
            found["ms"] = line.split(":", 1)[1].strip()
    return found


def main() -> int:
    shutil.copy2(ROOT / "docs/MODEL_CARD.md", STAGE / "README.md")
    tok = tokens()
    from huggingface_hub import HfApi
    HfApi().upload_file(
        path_or_fileobj=str(STAGE / "README.md"), path_in_repo="README.md",
        repo_id="byjameson/atom-zero-63m-balanced", token=tok["hf"],
        commit_message="docs: Atom Zero 2.5.0 links")
    print("hf: README updated")
    from modelscope.hub.api import HubApi
    HubApi().upload_file(
        repo_id="byjameson/atom-zero-63m-balanced",
        path_or_fileobj=str(STAGE / "README.md"), path_in_repo="README.md",
        token=tok["ms"], commit_message="docs: Atom Zero 2.5.0 links")
    print("modelscope: README updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
