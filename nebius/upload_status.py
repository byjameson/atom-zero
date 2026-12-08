"""Upload a finished job's status and log to the HF status repo.

Verifies the remote file sizes after upload. Retries are handled by the caller
(nebius/job_runner.sh) with a hard 600 s timeout per attempt.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

status_path = Path(sys.argv[1])
log_path = Path(sys.argv[2])
repo = sys.argv[3] if len(sys.argv) > 3 else "byjameson/atom-zero-6b-v6-ms-vast"
token = os.environ["HF_TOKEN"]

api = HfApi(token=token)
paths = [status_path, log_path]
for path in paths:
    api.upload_file(
        path_or_fileobj=str(path),
        path_in_repo=f"jobs/{path.name}",
        repo_id=repo,
        repo_type="model",
        commit_message=f"job status: {path.name}",
    )

info = api.model_info(repo, files_metadata=True)
remote = {s.rfilename: s.size for s in info.siblings}
for path in paths:
    name = f"jobs/{path.name}"
    if remote.get(name) != path.stat().st_size:
        raise SystemExit(
            f"size mismatch for {name}: remote={remote.get(name)} "
            f"local={path.stat().st_size}")
print("verified", {p.name: p.stat().st_size for p in paths})
