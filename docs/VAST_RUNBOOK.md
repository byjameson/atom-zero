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

## Reconstruct the lost Modal 27,351 (optional, cheap)

The exact Modal 27,351 weights/optimizer/logs are gone. A usable replacement
can be rebuilt from the 27,200 snapshot that is still in HF git history:

```text
repo      byjameson/atom-zero-6b-v6-ms-clean
revision  27ea5af15   (2026-12-04 16:48 UTC)
manifest  sha d48a2da662b0adf0ebadc35269f3cd838a510743f1465774e4e6bcc2eee8b53d
```

Run `bash vast/reconstruct_27351.sh`: it joins that revision, runs 151 steps
(27,200 -> 27,351, ~5M tokens / ~2 minutes on a 4090) and uploads
`byjameson/atom-zero-6b-v6-ms-27351-reconstructed`. This is a
**reconstruction**, not a bit-identical recovery: the Modal optimizer/RNG and
logs are not available, so label it as such and do not use it for an exact
reproduction claim.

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
