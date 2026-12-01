# Corpus v4 and compute-optimal 300M branch

Started: 2026-12-01

## Why

3.7.0 is still a pilot: 600M pretrain tokens for 286.6M parameters is
**2.09 tokens/parameter**, far below the compute-optimal range. The next
capability step is not another copy SFT; it is more pretrain tokens and a
broader corpus.

## Corpus v4 build

- Builder: `research/make_chat_corpus_scaled.py`
- Fixed: tokenizer path now defaults to
  `checkpoints/atom-zero-150m-crisis-topup-v1/chat_en_bpe8k.json` and can be
  overridden with `--tokenizer`.
- Target: **1,500,000,000 tokens** (3.0 GB uint16), 5.2 tokens/parameter.
- Live build:
  `data/scratch_corpus_v4/tokens.bin`
- Quotas:

| source | tokens |
|---|---:|
| code | 400,000,000 |
| smoltalk | 350,000,000 |
| ultrachat | 350,000,000 |
| math | 150,000,000 |
| tiny_stories | 150,000,000 |
| wikitext | 100,000,000 |
| dolly | 5,000,000 |

The build streams from the HF datasets cache/network, deduplicates by content
hash, tokenizes with the 8k BPE and appends `<|end|>`. Smoke test:
`data/scratch_corpus_v4_smoke` — **200,214 tokens / 400,428 bytes**, tokenizer
`chat_en_bpe8k.json`.

## Build result

The first pass exhausted math (92,342,729 / 150M) and ultrachat
(296,686,163 / 350M) and stopped at **1,392,337,964 tokens**. A code top-up
appended the next unseen slice (`skip_tokens=400,021,210`, **107,686,003**
tokens, 19,668 docs) to reach:

- **tokens: 1,500,023,967**
- **bytes: 3,000,047,934**
- tokenizer: `chat_en_bpe8k.json` (8,192 vocab)
- `<|end|>` separator, uint16-le

The supervisor accepts this manifest and launches the A100 run.

Private HF artifacts (uploaded before the instance):

- dataset `byjameson/atom-zero-corpus-v4` → `tokens.bin` 3,000,047,934 B
- model `byjameson/atom-zero-300m-pretrain` → `model.pt` 1,146,570,842 B

Live run: Vast instance **63468137**, A100 SXM4 40GB, `atom-zero-300m-v4`,
step 51 at **41,322 tok/s**, loss 1.581; ETA ~10h, auto-destroy by the
launcher. Logs: `/workspace/out/job.log` on the instance.

## Training plan

- Initialize from the 300M pretrain checkpoint
  (`dist/vastai/manual/atom-zero-300m-pilot/model.pt`, 1,146,570,842 bytes).
- 14 layers, width 1,280, 16 heads, FF 5,120, 512 context.
- Batch 8 x accum 8 x seq 512 on a Vast A100 40GB.
- 1.5B tokens at the measured ~33.5k tok/s ≈ **12.5 h / ~$7**.
- The stripped checkpoint has `step=total_steps=18,311`. `train_dense_lm.py`
  now has `--init <checkpoint/model.pt>` for a fresh optimizer/schedule and
  `--total-steps` to override the schedule length. A 1.5B-token run at
  64 sequences/step needs about 45,776 steps.
- After pretrain: re-run the 300M SFT/safety top-up and the full gate. Do not
  assume behavior follows loss.
- Same-split raw reference: the init scores **loss 1.0929 / bpb 0.9952** on the
  corpus-v4 held-out split (`docs/CORPUS_V4_EVAL_BASELINE.md`). After download,
  `scripts/vastai/finalize_v4.py` strips the optimizer, evaluates the final
  checkpoint on that split, and fails if it does not beat 1.0929.

## Launch command (after the corpus manifest hits 1.5B)

```powershell
`scripts/vastai/wait_and_launch_v4.py` picks a **fresh** A100 SXM4 offer at
launch time (hardcoded Vast ids go stale): `gpu_name=A100_SXM4 num_gpus=1`,
`dph<0.70`, `inet_up>=2000`, `disk>=55`, and `dph * 13.7h <= $8.95`.
The supervisor then calls the launcher with that id and dph. A recent dry-run
selected a 40GB A100 at ~$0.641/h, worst case **$8.78**.

Manual fallback:

```powershell
python scripts/vastai/launch_pretrain.py `
  --offer-id <fresh-id> --dph <fresh-dph> `
  --corpus data/scratch_corpus_v4/tokens.bin `
  --init dist/vastai/manual/atom-zero-300m-pilot/model.pt `
  --run-name atom-zero-300m-v4 `
  --steps 45776 --batch 8 --grad-accum 8 --lr 1e-4 `
  --max-hours 13.7 --disk 55 --execute
```
The launcher refuses to run if any `atomzero-` instance is already active and
destroys the instance in `finally`.

Supervisor: `scripts/vastai/wait_and_launch_v4.py` polls the corpus manifest,
refuses to launch unless `tokens >= 1,500,000,000` and `bytes` matches
`tokens.bin`, rebuilds the code bundle, then calls the launcher. It is running
in the background.

## Disk

- Corpus v4 target: ~3.0 GB.
- Current free disk during the build: ~9 GB before the output grows; clean old
  checkpoints if the build plus training artifacts exceed the budget.

## Next

1. Finish the corpus v4 build and verify the manifest token count.
2. Patch `train_dense_lm.py` for a continuation schedule and test one step on
   the host (frozen/partial) or a tiny Vast smoke.
3. Rent a fast-download A100, train 1.5B tokens, destroy the instance.
4. Re-SFT and gate; only then decide on a 3.8.0 claim.
5. In parallel, fix the 7B teacher prompt-file path and build a
   verifier-filtered teacher set for the next SFT mix.
