#!/usr/bin/env bash
# Vast.ai RTX 4090 job: 1.5B code LoRA v2 seed 23, rank 32, 1,200 steps.
# Runs through vast/job_runner.sh, which uploads and destroys the instance.
set -euo pipefail
: "${HF_TOKEN:?set HF_TOKEN}"
export HF_TOKEN HF_HUB_DISABLE_XET=1 HF_ENDPOINT=https://huggingface.co

cd /workspace/atom-zero
python -m pip install -q "torch==2.7.0" --index-url https://download.pytorch.org/whl/cu128
python -m pip install -q --upgrade pip
python -m pip install -q "datasets==2.19.2" "pyarrow==16.1.0" \
  "transformers==4.46.3" "peft==0.13.2" accelerate tokenizers \
  "huggingface_hub>=0.23" "numpy<2" pytest
# The Vast PyTorch image can ship a torchvision built for another torch;
# transformers does not need it for text models.
python -m pip uninstall -y torchvision >/dev/null 2>&1 || true

if [ ! -s /workspace/train.jsonl ]; then
  python -c "import os; from huggingface_hub import hf_hub_download; p = hf_hub_download('byjameson/atom-zero-code-sft-v2-20k', 'train.jsonl', repo_type='dataset', token=os.environ['HF_TOKEN']); os.replace(p, '/workspace/train.jsonl')"
fi
test -s /workspace/train.jsonl
echo "rows $(wc -l < /workspace/train.jsonl)"

python research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data /workspace/train.jsonl \
  --out /workspace/code_lora_v2_s23 \
  --steps 1200 --seq 512 --batch 1 --grad-accum 8 --lr 1e-4 \
  --rank 32 --alpha 64 --seed 23 \
  --merge-out /workspace/code_15b_merged_v2_s23

for pair in "ood_a 0" "ood_b 30"; do
  set -- $pair
  python research/controller_eval.py \
    --policy pipeline \
    --base /workspace/code_15b_merged_v2_s23 \
    --adapter "" --max-new 512 \
    --mbpp-count 30 --mbpp-offset "$2" \
    --out "/workspace/pipeline_15b_lora_v2_s23_$1.json"
done

python - <<'PY'
import glob
import os
from huggingface_hub import HfApi
api = HfApi(token=os.environ["HF_TOKEN"])
repo = "byjameson/atom-zero-1.5b-code-lora-v2-s23"
api.create_repo(repo, repo_type="model", private=True, exist_ok=True)
api.upload_folder(repo_id=repo, repo_type="model",
                  folder_path="/workspace/code_lora_v2_s23",
                  commit_message="vast v2 seed 23 rank 32")
for path in glob.glob("/workspace/pipeline_15b_lora_v2_s23_*.json"):
    api.upload_file(path_or_fileobj=path,
                    path_in_repo=os.path.basename(path),
                    repo_id="byjameson/atom-zero-6b-v6-ms-vast",
                    repo_type="model",
                    commit_message=os.path.basename(path))
print("uploaded")
PY
