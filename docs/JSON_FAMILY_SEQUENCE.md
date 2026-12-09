# Third authored family: JSON/dict transformations

Status: **pre-registered, update1 rejected on the family gate; update2 not run.**

## Family

20 authored Python tasks on JSON/dict transformations, split into:

| split | tasks | use |
|---|---:|---|
| train1 | 6 | update 1 |
| train2 | 6 | update 2 (not run) |
| holdout | 8 | family gate |

The family is disjoint from HumanEval, MBPP and the 24-task authored code
holdout. Every solution passes its pytest check and every starter fails.

Files: `research/authored_json_family.py`,
`tests/test_authored_json_family.py`.

## Pre-registered protocol

`docs/PREREG_THIRD_FAMILY.md` fixed the seed, data, KL weight, step count and
the gates before training:

- update1: train1 six tasks, 10 steps, KL beta 2.0 to beta-2.0, seed 127;
- family gate: holdout must reach **baseline + 2**;
- full retention: HumanEval 50–99 >=27/50, MBPP 11–40 >=12/30, clean MBPP
  41-99 >=29/57 corrected (raw 30/59);
- update2 only if update1 passes; no seed or step tuning.

## Result

| stage | JSON holdout |
|---|---:|
| beta-2.0 baseline | **5/8** |
| update1 | **5/8** |
| required | **7/8** |

Update1 produced the **same 5/8** and the same failures as the baseline. The
family gate fails at step 1, so the pre-registered sequence stops: **update2
was not run**.

The full 50+30+59 retention gate was still run to document the rejection:

| slice | beta-2.0 parent | update1 |
|---|---:|---:|
| HumanEval 50–99 | 27/50 | **27/50** |
| MBPP 11–40 | 12/30 | **12/30** |
| MBPP 41-99 (corrected) | 29/57 | **29/57** |

Retention is unchanged on the corrected 57-task clean slice (29/57);
the raw slice is 30/59. The adapter is effectively a no-op on the gate slices.
The sequence is rejected because the **family gate** failed, not because of
forgetting. Raw report:
`research/results/continual_json_sequence.json`.

## Interpretation

- Six training tasks and ten KL steps did not transfer to the eight holdout
  tasks in this family.
- This is not evidence that the family is unlearnable; it is evidence that this
  update objective is too small/disjoint for the 1.5B adapter.
- The correct next move is to change the objective (for example, verified
  self-generated solutions or repair pairs inside the family), not to tune the
  seed or add steps to a failed run.
- No scale, chat, ASI/RSI or general capability claim.
