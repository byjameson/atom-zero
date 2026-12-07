"""Upload the finished Nebius controller JSON to the HF status repo."""
import json
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

path = Path(sys.argv[1] if len(sys.argv) > 1
            else "/workspace/two_model_eval_6b_sft_v2_512.json")
api = HfApi(token=os.environ["HF_TOKEN"])
api.upload_file(
    path_or_fileobj=str(path),
    path_in_repo=path.name,
    repo_id=os.environ.get("STATUS_REPO", "byjameson/atom-zero-6b-v6-ms-vast"),
    repo_type="model",
    commit_message=f"Nebius L40S controller recheck ({path.name})",
)
print("uploaded", path.name)
