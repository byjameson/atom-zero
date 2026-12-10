# 4.6.0 rejection record

Status: **rejected on 2026-12-10.** No 4.6 release, no adapter publication,
and no 4.6 capability claim. 4.5 remains the latest release.

## Candidate

- Base: `byjameson/atom-zero-1.5b`
- Data: 22,317 rows = 20,432 v2 code rows + 1,885 verified repair rows,
  shuffled with seed 137 (private dataset
  `byjameson/atom-zero-code-sft-v3-22k`)
- Training: LoRA rank 32, alpha 64, 1,200 steps, seq 512, batch 1,
  grad-accum 8, lr 1e-4, seeds 13/17/23
- Pre-registration: `docs/PLAN_4.6.0.md`
- Platform: Kaggle stalled with 0 B output; AWS `eu-north-1` had no GPU
  capacity; the pre-agreed fallback ran three Vast 4090s, one seed each.

## Final gate (all three seeds required)

| seed | OOD-A 11-40 | clean OOD-B 41-70 | fresh 6 | tool gate | authored 24 | verdict |
|---|---:|---:|---:|---|---:|---|
| 13 | **7/30 fail** | 12/28 | 6/6 | pass | 15/24 | reject |
| 17 | 9/30 | 13/28 | 5/6 | pass | 12/24 | pass |
| 23 | 13/30 | 13/28 | 4/6 | pass | 13/24 | pass |

Overall: **2/3 seeds pass**. Seed 13 misses the frozen OOD-A bar (9/30), so
4.6 is rejected. Seeds 17 and 23 individually clear all four gates, but the
pre-registered rule requires every seed; there is no seed or step tuning and
no partial release.

## Evidence

- Result repo: `byjameson/atom-zero-46-results`
- Local per-task JSONs and final checker output:
  `research/results/atomzero_46/` (`gate_summary.json`, `ood_a_s*.json`,
  `ood_b_s*.json`, `authored_s*.json`, `summary_s*.json`)
- Private adapters:
  `byjameson/atom-zero-1.5b-code-lora-v3-s13`,
  `...-s17`, `...-s23` (each has `adapter_config.json`,
  `adapter_model.safetensors` and tokenizer files)
- Checker: `scripts/check_46_gate.py` prints `PASSED 2 / 3` and
  `REJECT_4.6 no seed or step tuning`.

## Harness defects found and fixed

These were evaluation bugs, not candidate results:

1. The trainer writes the adapter under `$OUT/adapter`; the first eval looked
   at `$OUT`. Fixed by evaluating `$OUT/adapter` and uploading the adapter
   before any eval.
2. The 24 authored code tasks have no `split` field; `--split holdout`
   selected zero tasks. Removed the filter.
3. The adapter folder has no `chat_template.jinja`; the authored evaluator now
   sets the template from the base model.
4. Direct `python research/<script>.py` imports failed without the repo root
   on `sys.path`; the affected eval scripts now bootstrap it.

## Decision

4.6 is rejected. The next code candidate needs a new pre-registration that
isolates the OOD-A regression (likely the repair-row mix or seed variance)
without tuning on the rejected run. The safety router v6 is separately
rejected on its holdout9 guard and also needs a fresh holdout10 for v7.
Neither affects 4.5.
