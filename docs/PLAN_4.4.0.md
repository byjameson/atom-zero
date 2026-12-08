# Atom Zero 4.4.0 plan: from one replicated gain to a stronger code tier

4.3.0 proved the harness can measure a real OOD coding gain: a 1.5B code LoRA
scored **9/30, 11/30, 5/30** on MBPP 11-40 across seeds 13/17/23, with the
Qwen2.5-Coder-1.5B control at **8/30** and the 287M line at **0-1/30**.
4.4.0 must show that the gain survives more data and a **second unseen split**,
not just the split that selected the recipe.

## Pre-specified evaluation

The current eval uses MBPP test IDs 11-40. Two clean splits are still unused:

| split | MBPP test IDs | command |
|---|---|---|
| OOD-A (existing) | 11-40 | `--mbpp-offset 0 --mbpp-count 30` |
| OOD-B (new) | 41-70 | `--mbpp-offset 30 --mbpp-count 30` |
| OOD-C (new) | 71-100 | `--mbpp-offset 60 --mbpp-count 30` |

Training data uses MBPP 101-974, so 41-100 are genuinely held out. Every 4.4.0
candidate is evaluated on OOD-A + OOD-B; OOD-C is touched only once, after the
recipe is frozen.

Protocol per seed:
- deterministic `--policy pipeline`, file-fix prompt, real pytest;
- fresh six, valid/clean/patch, tool gate;
- three seeds, 2-of-3 rule, no cherry-picking;
- release gate only if task-pass improves on both OOD-A and OOD-B.

## Data v2

Built by `research/build_code_sft_v2.py`:

- **20,000** Python CodeFeedback rows (up from 7,800), 512-token assistant cap;
- 732 MBPP file-fix rows (IDs 101-974);
- 1,417 mutation-repair rows;
- shuffle with seed 13, 300-row valid split;
- no MBPP 11-40 / 41-70 / 71-100 rows.

`data/code_sft_v2_20k/train.jsonl` + `data/repair_sft/train.jsonl` ->
`data/code_sft_15b_v2/train.jsonl` (~22k rows).

## Training v2

- Base: `byjameson/atom-zero-1.5b`
- LoRA rank 32 (up from 16), alpha 64, lr 1e-4, 1,200 steps, seq 512,
  batch 1, grad-accum 8; merge for eval.
- Seeds 13/17/23, same recipe.
- Free first: Kaggle T4 kernel; local RTX 3050 only for a 20-step smoke.
- Paid GPU only if a bounded run is justified; every run uses
  `nebius/job_runner.sh` or `vast/job_runner.sh` so the instance uploads and
  deletes itself.

## Hypotheses

1. **More code SFT data + longer training** improves OOD-B without losing
   OOD-A. This is the cheap test.
2. **Code-aware continued pretrain** (100-200M Python tokens on the 1.5B base,
   then LoRA) is needed if SFT v2 plateaus. This is the expensive branch.
3. **Rank/sequence** is not the bottleneck; do not scale rank before data.

## Decision rule

- Baseline: the 4.3.0 seed-13 adapter scores **10/30** on OOD-B.
- Run all **3 seeds** (13/17/23). No partial release: 2/3 is not enough, even
  if both finished seeds pass.
- 4.4.0 candidate requires: **all 3 seeds at or above 10/28 clean OOD-B**,
  non-zero on OOD-A, tool gate pass on all three, no safety regression in the
  product suite.
- If a seed is below the bar, do not release; diagnose or run the next
  planned seed.
- If seed 13 is below 5/30 on OOD-B, stop the SFT-v2 branch and move to
  code-aware pretrain instead of more SFT.

## Instance lifecycle

Every paid run follows `docs/INSTANCE_LIFECYCLE.md`: upload, verify, delete in
the same job. The external reaper (`scripts/reap_instances.py`) deletes
`atom-zero*` instances older than 6 hours. The 4.3.0 run left an L40S up for
~80 minutes after the job finished; 4.4.0 does not repeat that.

## Deliverables

- `data/code_sft_v2_20k` and `data/code_sft_15b_v2`
- `kaggle/code_lora_15b_v2/` kernel + metadata (pushed; QUEUED)
- Kaggle dataset `gkhanava/atom-zero-code-sft-v2-20k` (21,849 train rows)
- OOD-A/B/C eval JSONs per seed in `research/results/`
- `docs/RELEASE_440_EVIDENCE.md` only if the gate passes
- No ASI/RSI claim at any point
