# Vast.ai 4090 runbook — resume the 6B run

Status 2026-12-05. Use this when the ModelScope quota/session ends and Vast
credit is topped up. The latest checkpoint must be on HF first (the 18:35 UTC
cap automation uploads it to `byjameson/atom-zero-6b-v6-ms-<step>`).

## Target

- GPU: RTX 4090 24GB (or 3090 24GB). The model is ~287M params; full
  fine-tune uses ~18.6GB peak on the A10, so 24GB fits with
  `--no-checkpoint`.
- Host: `inet_down >= 500 Mbps`, reliability >= 0.98, `dph_total <= $0.50/h`.
- Disk: 30GB. Corpus 12GB + checkpoint 3.4GB + model.
- Estimated remaining from step 60k: ~130k steps x 32,768 = ~4.26B tokens.
  At 55-65k tok/s: **18-21 hours**, **$7-10**; budget **$10-12** with buffer.
  From step 50k: ~4.6B, 20-24h, $8-11.

## Reconstruct the lost Modal 27,351 (NOT NEEDED)

The Modal account/volume is gone, but the exact checkpoint is safe on HF:
`byjameson/atom-zero-6b-v6-modal-27351` (13 parts, 3,439,751,748 bytes, sha
`23a6dbb4...`, saved at step 27,400 / last log 27,351). The earlier 404 was a
wrong `-ms-modal-` repo name. `vast/reconstruct_27351.sh` is obsolete and
should not be run.

## Start

1. Add ~$15-20 to Vast. Create an instance from a PyTorch CUDA 12 image
   (e.g. `pytorch/pytorch:2.4.0-cuda12.1-cudnn9-devel`) with 30GB disk.
2. Pass the HF token and the checkpoint repo as environment variables (do not
   commit them):
   `HF_TOKEN=hf_...`, `CKPT_REPO=byjameson/atom-zero-6b-v6-ms-<step>`.
3. Run `bash vast/run_6b.sh` inside the instance (the repo is cloned by the
   script; clone it first or paste the script).
4. Watch `/workspace/train_vast.log`; checkpoints upload to
   `byjameson/atom-zero-6b-v6-ms-vast` every 200 steps.
5. When the schedule reaches step 190,600, stop and **destroy** the instance.
   Download/verify the final checkpoint from HF.

## Fallbacks

- OOM: remove `--no-checkpoint` (enable gradient checkpointing) and use
  `--batch 16 --grad-accum 4`.
- Slow host: destroy and pick another; check `inet_down` before renting.
- The A10/Kaggle can run in parallel from their own checkpoints; do not merge
  branches casually. HF is the source of truth.
