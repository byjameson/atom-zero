# Vast.ai 4090 runbook — resume the 6B run

Status 2026-12-07 00:30 UTC: **completed**. Instance `64364835` reached
**190,600 / 190,600** at ~00:15 UTC and the watchdog destroyed it
(`vastai show instances` returns `NO_INSTANCES`). Final checkpoint:
`byjameson/atom-zero-6b-v6-ms-vast-190600`, 13 parts / 3,439,751,748 bytes,
sha `9dcdd178...`, internal step 190,600, finite. The run averaged
**52-58k tok/s** and cost roughly **$8-9** of the balance.

The live run uses the new `vast/run_6b.sh`: training saves locally every 200
steps, a separate uploader pushes a unique `-vast-<step>` checkpoint every
10,000 steps (not every save), and a status uploader pushes
`train_log.jsonl` to `byjameson/atom-zero-6b-v6-ms-vast`. The old
`--hf-ckpt-repo` per-save upload was removed because it would have pushed
3.4GB every 200 steps.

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

## Live 4090 offers (2026-12-05 20:20 UTC)

| Host ID | Price/h | Net down | Reliability | RAM / VRAM | Note |
|---|---|---|---|---|---|
| 57970553 (US) | $0.4046 | 845 Mbps | 99.1% | 42.9GB / 24.6GB | best reliability |
| 64131901 (DE) | $0.3913 | 889 Mbps | 97.3% | 24GB / 24.6GB | good value/network |
| 61962169 (CN) | $0.3527 | 667 Mbps | 99.9% | 32GB / 24.6GB | cheapest; HF access from China may be slow |
| 155088 (TR) | $0.4014 | 181 Mbps | 99.0% | 32GB / 24.6GB | avoid: slow download |

Verify the host's real HF download speed with a quick test before starting the
run; destroy and switch if the 3.4GB checkpoint takes more than a few minutes.
The shortlist is a guide; prices change.

## If Vast credit runs out: RTX 3050 6GB options

The 3050 does **not** fit the A10 config (18.8GB peak) because of optimizer
state and activations, not the weights. It can be made to fit, at a large
speed cost:

- fp16 weights are only ~0.57GB; Adam fp32 state is ~2.3GB and gradients
  ~0.57GB. Offload the optimizer/gradients to CPU RAM with DeepSpeed
  ZeRO-Offload, FSDP CPU offload, or 8-bit Adam (bitsandbytes).
- Use gradient checkpointing, batch 1-2 and gradient accumulation 16-32 to
  keep the effective 32,768 tokens/step. This is a different, much slower
  schedule than the A10/4090 run.
- SSD/NVMe offload (ZeRO-Infinity) can hold what RAM cannot, but PCIe/SSD
  bandwidth becomes the bottleneck.
- Even when it fits, the 3050 is roughly 1/8-1/10 of a 4090. The remaining
  ~2.9B tokens would take **~5-17 days** of continuous laptop training, with
  thermal throttling and reboots. Not practical for the main pretrain.
- Better uses for the 3050: SFT/LoRA, dense evals, data prep, small pilots.
  For the 6B pretrain, prefer Kaggle 2xT4 (free, ~3 weeks) or a small Vast
  top-up (~$5-6 finishes the current run).

## Start

One-command launch once Vast is funded (token/repo stay in env, never in git):

```bash
export HF_TOKEN=...                      # private HF token
export CKPT_REPO=byjameson/atom-zero-6b-v6-ms-<step>
vastai create instance <OFFER_ID> \
  --image pytorch/pytorch:2.4.0-cuda12.1-cudnn9-devel \
  --disk 30 --ssh --direct --label atom-zero-6b \
  --env "-e HF_TOKEN=$HF_TOKEN -e CKPT_REPO=$CKPT_REPO" \
  --onstart-cmd "wget -qO /workspace/run_6b.sh https://raw.githubusercontent.com/byjameson/atom-zero/main/vast/run_6b.sh && bash /workspace/run_6b.sh"
```

`run_6b.sh` clones the repo, joins the checkpoint, downloads the corpus, trains
and uploads to `byjameson/atom-zero-6b-v6-ms-vast`. Use `--ssh` to watch the
log; destroy the instance when done.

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
