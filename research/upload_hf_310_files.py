"""Upload the staged 3.1.0 bridge files to Hugging Face one by one."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
STAGE = ROOT / "dist/hf/atom-zero-1.5b-3.1.0"
REPO = "byjameson/atom-zero-1.5b"


def token() -> str:
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("hugging face") and ":" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("no hugging face token")


def main() -> int:
    from huggingface_hub import HfApi
    api = HfApi(token=token())
    api.create_repo(repo_id=REPO, repo_type="model", exist_ok=True)
    order = ["model.safetensors", "config.json", "generation_config.json",
             "tokenizer.json", "tokenizer_config.json", "chat_template.jinja",
             "LICENSE", "NOTICE", "README.md"]
    for name in order:
        path = STAGE / name
        if not path.exists():
            print(f"skip missing {name}", flush=True)
            continue
        for attempt in range(3):
            try:
                t0 = time.time()
                api.upload_file(
                    path_or_fileobj=str(path), path_in_repo=name,
                    repo_id=REPO,
                    commit_message=f"release: Atom Zero 3.1.0 {name}")
                print(f"uploaded {name} {path.stat().st_size} "
                      f"{round(time.time() - t0, 1)}s", flush=True)
                break
            except Exception as exc:
                print(f"retry {name} attempt {attempt + 1}: "
                      f"{type(exc).__name__}: {str(exc)[:200]}", flush=True)
                time.sleep(5)
        else:
            print(f"FAILED {name}", flush=True)
            return 1
    api.update_repo_settings(repo_id=REPO, private=False)
    print("hf: done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
