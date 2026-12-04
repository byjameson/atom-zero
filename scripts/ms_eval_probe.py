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
    api = HfApi(token=token)
    eval_json = Path("/mnt/workspace/two_model_eval_6b.json")
    if eval_json.is_file():
        data = json.loads(eval_json.read_text(encoding="utf-8"))
        fresh = data.get("fresh", [])
        mbpp = data.get("mbpp", [])
        payload["eval_counts"] = {
            "fresh": f"{sum(1 for r in fresh if r.get('success'))}/{len(fresh)}",
            "mbpp": f"{sum(1 for r in mbpp if r.get('success'))}/{len(mbpp)}",
        }
        api.upload_file(
            path_or_fileobj=str(eval_json),
            path_in_repo="two_model_eval_6b.json",
            repo_id=REPO, repo_type="model",
            commit_message="dense 6B-base controller eval")
        payload["eval_json_uploaded"] = True
    path = Path("/mnt/workspace/eval_probe.json")
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    api.upload_file(
        path_or_fileobj=str(path), path_in_repo="eval_probe.json",
        repo_id=REPO, repo_type="model",
        commit_message="eval process/GPU probe")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
