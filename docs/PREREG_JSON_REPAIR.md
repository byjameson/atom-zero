# Pre-registration: JSON-family repair objective

Status: **frozen before training.** One seed, no seed or step tuning.

## Objective

Change the update objective inside the disjoint JSON/dict family. Instead of
training on canonical solutions alone, train on **verified repair pairs**:
buggy variants that compile and fail pytest, mapped back to the canonical
solution.

## Data

- family: `research/authored_json_family.py` (20 tasks; 12 train, 8 holdout);
- repair pairs: 16 verified mutants from 12 train tasks
  (`data/json_family_repair_v1/`);
- canonical rows: 12 train tasks;
- combined: 28 rows, shuffled with seed 137
  (`data/json_repair_objective_v1/train.jsonl`).

Every canonical solution passes pytest; every mutant compiles and fails pytest.

## Training

- start: beta-2.0 parent (`tmp/kl_update3_b2/adapter`);
- KL beta 2.0 to the parent, rank 32, lr 3e-6, 20 steps, seed 137;
- adapter output: `tmp/json_repair_v1`.

## Gates

1. JSON holdout 8 tasks: must reach **baseline + 2** (baseline measured before
   training).
2. HumanEval 50-99: **>= 27/50**.
3. MBPP 11-40: **>= 12/30**.
4. Corrected clean MBPP 41-99: **>= 29/57** (raw 30/59; excludes audited leaks
   `mbpp_49` and `mbpp_67`).

If the family gate fails, stop and report the retention gate anyway; do not
tune the seed or steps.

## Claim policy

A pass is a narrow, verifier-gated repair result on 8 authored tasks plus the
existing retention slices. It is not a release, general capability claim, or
ASI/RSI evidence.

## Result addendum (2026-12-09)

Update1 tied the family baseline at **5/8**; the required 7/8 gate failed.
Retention passed: HumanEval **28/50**, standard MBPP **12/30**, corrected
clean 41-99 **29/57**. The HumanEval +1 is a side effect; the target family did
not improve, so the objective is **rejected** and no promotion follows.
Report: `research/results/continual_json_repair_gate.json`.
