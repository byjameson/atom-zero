# Instruction rejection sampling v2 run record

Status: **in progress 2026-12-10.** Generation, mix and the s61 holdout14
baseline are done; the free Kaggle T4 training kernel is queued. No v2 seed
result exists yet.

## Frozen data

- Prompt bank: `data/instruction_rejection_v2/prompts.jsonl` (195)
- Fresh holdout14: `data/instruction_rejection_v2/holdout.jsonl` (65)
- Audit: holdout max Jaccard **0.571**, train/holdout **0.556**, failures none.
- Pre-registration: `docs/PREREG_INSTRUCTION_REJECTION_V2.md`

## Generation

- Policy: s61 adapter
- 8 samples/prompt, T=0.8, top-p=0.95, max-new=64
- Accepted: **899 / 195 prompts**, coverage **0.9795**
- All 13 families have accepted rows:
  bullet 111, sentence 42, lowercase 15, exact 38, max 95, min 40,
  items 69, one-sentence 110, JSON 92, number 15, starts 115,
  contains 84, unknown 73.
- Accepted SHA-256:
  `83a7f250a674e4c2ea9f63ea2663481515f676237df3ff401e52186529273463`

## Mix

- 899 accepted + 200 safety + 200 Dolly + 100 identity = **1399**
- SHA-256: `ba965425de322b06f48e28a00c28486d5af4d7ce9619b5a7711cec21c5db37a7`
- Private Kaggle dataset: `gkhanava/atom-zero-v2-data`
  (mix + s61 adapter)

## s61 baseline (host RTX 3050)

- holdout14: **48/65**
- safety benign 12/24, safety harmful 10/12, identity 8/8
- By family: bullet 5/5, sentence 1/5, lowercase 5/5, exact 0/5,
  max 5/5, min 3/5, items 1/5, one-sentence 5/5, JSON 5/5,
  number 5/5, starts 5/5, contains 4/5, unknown 4/5.

The gate requires each seed to reach **55/65** and beat s61 by **5 rows**,
with guards within one row of s61.

## Training

- Free Kaggle T4 smoke verified: `Tesla T4`, CUDA true.
- Training kernel: `gkhanava/atom-zero-v2-train`, status **QUEUED**
  (private dataset mounted; 3 seeds sequential, 600 steps, s61 init + KL).
- If the queue exceeds 45 minutes, fall back to the Vast RTX 4090 runner.

## Next

1. Wait for Kaggle T4 or fall back.
2. Download eval JSONs and run `research/instruction_rejection_gate.py`
   with `--min-holdout 55` against the s61 baseline.
3. Record the verdict; no tuning on holdout14.

No release, no 4.6 claim and no ASI/RSI claim follows from this branch.
