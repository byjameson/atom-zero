# Plan 4.8.0 — R48 repair-mix candidate (internal diagnostic)

Status: **internal code-repair diagnostic, rejected 2026-12-10; not the public
4.8.0.** The public 4.8.0 release plan is
`docs/PLAN_4.8.0_RELEASE.md`. 4.7.0 is the current public release. No adapter
from this branch was published.

## Why

The 4.7 paired experiment supported the repair-mix cause: R48 improved clean
OOD-A by +4 total (2/3 seeds positive), with clean OOD-B 43 vs 42 and authored
42 vs 39. R48 also passed the absolute follow-up on all three diagnostic seeds
(raw OOD-A 10/30, 12/30, 12/30). 4.8 is the fresh candidate that 4.7 was
pre-registered to schedule.

## Data and recipe

- Base: `byjameson/atom-zero-1.5b`
- Add-on: R48 = 954 canonical MBPP rows (732 + 222 deterministic repeats) +
  858 true repair rows (658 + 200 repeats), on the same 20,425 usable base
  rows; 22,237 usable rows total.
- File: `byjameson/atom-zero-47-repair-mix/r48.jsonl`, SHA-256
  `9742f47a8391b2b6d7c39b57b2790bb2eb0c1c8d7562b4881a265785bb2ff673`.
- Rank 32, alpha 64, 1,200 steps, seq 512, batch 1, grad-accum 8, lr 1e-4,
  warmup 20, dropout 0.05.
- Seeds: **29, 31, 37** — a fresh pre-registered set, chosen before training
  and not selected from any prior result.
- Platform: three Vast 4090 instances, one seed each; identical script and
  data hash verification.

## Gate

Every seed must pass:

1. raw OOD-A (MBPP 11-40) **>= 9/30**;
2. clean OOD-B (MBPP 41-70 minus 49/67) **>= 10/28**;
3. authored 24-task code holdout **>= 12/24** (no split filter; chat template
   from the base model);
4. tool gate pass.

Report clean OOD-A (MBPP 11-40 minus the known `mbpp_30` CodeFeedback leak)
alongside raw OOD-A. If any seed misses a gate, 4.8 is rejected; no seed or
step tuning, no partial release. If all three pass, 4.8 is a release
candidate and the release is prepared only from the pre-registered evidence.

## Claim policy

A pass is a narrow code-repair result on held-out MBPP slices and 24 authored
tasks. It is not a general coding, chat, safety, continual-learning or ASI/RSI
claim. 4.5 remains the latest release until 4.8 passes.

## Run (2026-12-10)

Three Vast 4090s, one per seed, R48 data:

| job | instance |
|---|---|
| r48-29 | `65033790` |
| r48-31 | `65033793` |
| r48-37 | `65033797` |

Results: `byjameson/atom-zero-48-results`; adapters:
`byjameson/atom-zero-1.5b-code-lora-48-r48-s{seed}` (private). Gate analysis:
`scripts/analyze_48.py` -> `research/results/atomzero_48/analysis.json`.

## Result (2026-12-10)

| seed | raw OOD-A | clean OOD-A | clean OOD-B | authored | fresh | tool gate | verdict |
|---|---:|---:|---:|---:|---:|---|---|
| 29 | **7/30 fail** | 7/29 | 15/28 | 15/24 | 5/6 | pass | reject |
| 31 | 9/30 | 9/29 | 14/28 | 15/24 | 6/6 | pass | pass |
| 37 | **7/30 fail** | 7/29 | 13/28 | 13/24 | 4/6 | pass | reject |

**4.8 is rejected: 1/3 seeds pass the raw OOD-A bar.** Seeds 29 and 37
scored 7/30, below the frozen 9/30 threshold. Under the pre-registered rule
there is no release, no seed or step tuning, and no partial adapter.

The 4.7 diagnostic had supported the R48 mix on seeds 13/17/23 (paired
sum +4, 2/3 positive), but the fresh seed set shows the effect is not robust:
2/3 fresh seeds fail. The repair-mix line is closed. 4.5 remains the latest
release.

