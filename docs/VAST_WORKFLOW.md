# Vast.ai workflow

## Artifact store (no repeated home uploads)

Private HF dataset: **`byjameson/atomzero-artifacts`**

It holds the reusable Vast bundles:

- `atomzero63-v1.tar` - 63M corpus, host checkpoint and dense trainer
- `atomzero32-v1.tar` - 3.2 instruction-repair data and SFT/merge scripts
- final from-scratch checkpoints can be added here instead of re-uploading
  them from the home connection

A fresh instance downloads at datacenter speed:

```python
from huggingface_hub import snapshot_download
snapshot_download("byjameson/atomzero-artifacts", repo_type="dataset",
                  local_dir="/workspace/artifacts")
```

The home upload happens once; GPU billing starts only after the data is ready.

## Instance checklist

1. Search offers with `reliability2 >= 0.97`, `inet_up >= 400`, 24 GB+ VRAM.
2. Prefer `pytorch/pytorch:2.4.0-cuda12.1-cudnn9-runtime`; it has torch and
   numpy.
3. Create with `--ssh --direct --disk 40`, label `atomzero-*`.
4. **Never run a bare `pip install peft transformers bitsandbytes`**: pip
   resolves `torch` to the newest CUDA 13 wheel and replaces the image torch,
   breaking imports. Install pinned, no-deps packages:
   `pip install --no-deps transformers==4.44.2 peft==0.12.0
   bitsandbytes==0.43.3 accelerate==0.33.0` and only the missing pure-python
   dependencies.
5. Run training under `nohup`/`tmux`, log to `/workspace/train.log`.
6. Download the checkpoint with `scp`, then `vastai destroy instance <id>`.
7. Check `vastai show instances` after every run; never leave an idle box.

## Measured speeds

- 63M dense, batch 32 x seq 512, RTX 4090: **149,500 tok/s**, 4.1 GB VRAM.
  One 200M-token pass in ~22-26 min at ~$0.30/h.
- Home upload: ~1.9-2.4 MB/s; HF-to-instance download is limited by the
  instance link (500-1000 Mbps).
