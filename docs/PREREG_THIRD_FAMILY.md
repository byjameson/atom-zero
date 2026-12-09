# Pre-registration: third authored family, two-update sequence

Status: **frozen before any update is trained.** One seed, no seed shopping.

## Family

A third authored task family, disjoint from HumanEval, MBPP and the 24-task
authored code holdout:

- 20 Python tasks on JSON/dict transformations;
- splits: `train1` 6, `train2` 6, `holdout` 8;
- every solution passes its pytest check; every starter fails.

Files: `research/authored_json_family.py`,
`tests/test_authored_json_family.py`.

## Parent

`tmp/kl_update3_b2/adapter` (the beta-2.0 KL candidate): HumanEval 50–99
27/50, standard MBPP 11–40 12/30, clean MBPP 41–99 30/59. These are the
retention minima for every step.

## Update 1

- data: `train1` six tasks, file-fix prompts;
- start: beta-2.0 parent;
- KL beta 2.0 to the parent, rank 32, lr 3e-6, 10 steps, seed 127.

## Update 2

Only run if update 1 passes every gate. Data: `train2` six tasks; start:
update 1 adapter; KL beta 2.0 to update 1; same settings, seed 131.

## Gates at every step

1. `holdout` 8-task JSON family: must beat the baseline by **at least +2**
   tasks (baseline measured before training).
2. HumanEval 50–99: **>= 27/50** (no regression).
3. MBPP 11–40: **>= 12/30** (no regression).
4. Clean MBPP 41–99: **>= 30/59** (no regression).

If update 1 fails, the sequence stops and is reported as rejected. Update 2
must also keep the JSON holdout at or above update 1 (no forgetting within the
family) and pass all retention slices.

## Verifier

Every task is checked by an independent pytest harness, not by string match.
The full gate uses the same 50/30/59 slices as earlier releases.

## Claim policy

A pass is one narrow, verifier-gated result on 8 authored tasks plus the
existing retention slices. It is not a release, a general capability claim, or
ASI/RSI evidence.

## Post-run audit addendum (2026-12-09)

The two audited leaked MBPP solutions `mbpp_49` and `mbpp_67` are inside the
41-70 slice. The raw clean scores are therefore reported as 16/30 (41-70) and
30/59 (41-99); the corrected scores are **15/28** and **29/57** for both the
parent and update1. The correction is symmetric, so the family-gate rejection
and retention verdict are unchanged. See `docs/OOD_CONTAMINATION.md`.
