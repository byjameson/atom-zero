"""Upload a small ModelScope process/GPU probe to the HF status repo."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from huggingface_hub import HfApi

REPO = "byjameson/atom-zero-6b-v6-ms"


def main() -> int:
    token = Path("/mnt/workspace/.hf_token").read_text(
        encoding="utf-8").strip()
    ps = subprocess.run(["ps", "-ef"], capture_output=True, text=True,
                        check=False).stdout
    processes = [
        line for line in ps.splitlines()
        if any(key in line for key in
               ("controller_eval", "ms_eval_6b", "train_dense_lm",
                "ms_status_upload", "restart_after_eval",
                "ms_restart_6b"))
    ]
    gpu = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,memory.free",
         "--format=csv,noheader"],
        capture_output=True, text=True, check=False).stdout.strip()
    eval_log = Path("/mnt/workspace/ms_eval.nohup")
    train_log = Path("/mnt/workspace/train_6b.log")
    payload = {
        "processes": processes,
        "gpu": gpu,
        "eval_log_tail": (
            eval_log.read_text(encoding="utf-8", errors="replace")[-6000:]
            if eval_log.is_file() else ""),
        "train_log_tail": (
            train_log.read_text(encoding="utf-8", errors="replace")[-2500:]
            if train_log.is_file() else ""),
    }
    path = Path("/mnt/workspace/eval_probe.json")
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    HfApi(token=token).upload_file(
        path_or_fileobj=str(path), path_in_repo="eval_probe.json",
        repo_id=REPO, repo_type="model",
        commit_message="eval process/GPU probe")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
