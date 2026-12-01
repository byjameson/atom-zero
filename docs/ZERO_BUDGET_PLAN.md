# Zero-budget development plan

Status: **no new Vast.ai spend until sponsor credit arrives.** The current v4
pretrain is the last paid run for now. This plan keeps Atom Zero and Streamft
moving on the host GPU, the CPU VM and free compute.

## Host capability

```text
NVIDIA GeForce RTX 3050 6GB Laptop GPU
6144 MiB VRAM
Windows host
VMware Ubuntu VM (CPU, tests/gates)
```

What the host can do:

- 300M **SFT** with `--freeze first-half`, batch 1, max-seq 256 (current v4
  pipeline uses this).
- 300M **gate/eval**, router checks, quantization and adapter merges.
- 150M full SFT and 150M/300M LoRA or Streamft adapters.
- Corpus build/validation, tokenization, data filtering, teacher-row harvesting
  from existing outputs.
- Streamft development and CPU/GPU tests.

What it cannot do:

- 6B-token 300M pretrain (~40 h on A100).
- 600M/1B pretrain.
- Large 7B teacher inference at useful speed; use 4-bit or free GPU for small
  batches only.

## Free compute (optional, no card spend)

| source | what it is good for | limits |
|---|---|---|
| Kaggle | 30 GPU h/week, T4/P100 16 GB; 300M SFT/eval | weekly quota, session limits |
| Colab free | short T4 runs, evals, teacher batches | disconnects, no long jobs |
| Oracle Cloud free ARM | CPU tests, data work | no GPU |
| GitHub Actions | CPU test matrix | no GPU |
| HF Spaces | CPU demos | GPU is paid |

Rules: never put tokens in notebooks; treat free instances as ephemeral; upload
checkpoints to HF/Storage Box before the session ends; do not use them for
private user data.

## Workstreams without Vast

### Atom Zero

1. Finish the current v4 checkpoint and run finalize -> SFT A -> strict gate.
2. If A is not releasable, run SFT B on the host; release only on strict `0`.
3. Build 3.8.x data on the host: teacher rows, copy/router replay, held-out
   evals; no pretrain.
4. Keep 150M as the copy tier and 300M as the capacity tier; improve routing
   and data quality before scaling.
5. Upload corpus v6 to HF after the v4 download; training waits for sponsor.

### Streamft

1. 1.1.0 is released.
2. Next branch: resumable LM-shard training, quant-store integrity checks,
   adapter/serve diagnostics.
3. Use the host GPU for small adapter runs and the CPU VM for tests.
4. Every new Streamft 0.1 gets its own dev.to article and release.

## Sponsor path

Targets:

- **$30**: one 300M v6 pretrain (6B tokens, ~40 h A100).
- **$110**: one 600M / 12B run.
- **$300**: one 1B / 20B run.

Surfaces:

- GitHub Sponsors tiers ($5 supporter, $25 compute sponsor, $100 release
  sponsor) with a transparent budget table.
- HF and ModelScope model cards with a "sponsor one run" link.
- dev.to/X/LinkedIn posts showing concrete small-model results and the exact
  cost of the next run.
- Applications to legitimate GPU grant programs (HF community grants, NVIDIA
  Inception, cloud startup credits). Do not use a card without user approval.

## Guardrails

- No new Vast instance until sponsor credit is confirmed.
- One instance at a time; destroy immediately after checkpoint verification.
- Checkpoint to HF/Storage Box before destroying any GPU.
- No live trading, no wallet keys, no untrusted kernel/firmware packages.
- Keep negative results; do not publish research branches or private data.

## Next 7 days

1. v4 checkpoint -> finalize -> SFT A -> strict gate.
2. Release 3.8.0 only on strict pass; otherwise SFT B/hold.
3. Upload corpus v6 to private HF after the checkpoint download.
4. Streamft 1.2.0 branch on the host; CPU VM tests.
5. Sponsor page + one new post with the budget table; apply to one GPU grant.
