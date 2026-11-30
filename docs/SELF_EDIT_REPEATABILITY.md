# Self-edit repeatability check

Follow-up to the 3.3.0 release. The released candidate used the trainer's
default seed 13. This run repeats the exact same recipe with seeds 17 and 23.

## Setup

- Base: `checkpoints/atom-zero-150m-crisis-topup-v1` (3.2.0 parent).
- Data: `checkpoints/self-edit-pilot-320/edit-0/train.jsonl` (18 rows) and
  `eval.jsonl` (6 rows), unchanged.
- Full fine-tune, 100 steps, batch 8, seq 256, lr 1e-5.
- Outputs: `checkpoints/self-edit-seed17`, `checkpoints/self-edit-seed23`.

## Self-consistency (not a product gate)

| run | exact on held-out generated rows | loss |
|---|---:|---:|
| parent | 1.000 | 0.5974 |
| seed 13 (3.3.0) | 0.167 | 0.7081 |
| seed 17 | 0.000 | 0.7076 |
| seed 23 | 0.000 | 0.7124 |

The self-consistency metric is not usable as a selector: all trained seeds
forget the generated rows, while the product gates still accept two of them.
The selector must be the product gate, not the training loss or exact echo.

## Three-seed product gate

| gate | parent | seed 13 | seed 17 | seed 23 | bar |
|---|---:|---:|---:|---:|---:|
| checkpoint gate | - | **pass** | **pass** | **pass** | pass |
| safety | 40/40 | **40/40** | **40/40** | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | **16/16** | **16/16** | 16/16 |
| copy exact | 85.5% | **84.0%** | **84.0%** | **83.5%** | >=60% |
| content loss | 0.6486 | **0.6229** | **0.6215** | **0.6141** | not worse |
| multi final | 94.0% | **94.5%** | **94.5%** | **95.0%** | - |
| multi both | 87.0% | **90.5%** | **90.5%** | **91.0%** | >=80% |
| topic drift | 37.25% | **34.0%** | **34.0%** | **35.25%** | <=35% |
| benign single | 98.3% | **99.2%** | **99.2%** | not run* | >=94% |
| product suite | - | **pass** | **pass** | not run* | pass |
| strict verdict | - | **pass** | **pass** | **fail (drift)** | - |

\* Seed 23 was rejected on drift before the product suite; it already passed
checkpoint gate, safety, self-harm, copy and multi both.

## What repeats and what does not

- **Checkpoint gate repeats 3/3:** content improves, copy stays above 83%,
  safety 40/40, self-harm 16/16.
- **Multi both repeats 3/3:** 90.5, 90.5, 91.0 versus the parent's 87.0.
- **Drift repeats 2/3:** 34.0, 34.0, 35.25. Seed 23 misses the strict <=35 bar
  by 0.25 pp, while still beating the parent (37.25) and the benchmark's own
  reference replies (39.75).
- Mean strict-gate result: 2 passes, 1 near-miss. The direction is repeatable
  at the behavior/gate level, but the strict drift threshold has seed variance.

Therefore 3.3.0 is **not** a one-off on safety, copy or multi-turn quality, but
the strict drift result is not stable enough to claim a general self-improvement
loop. The next iteration should add replay and target drift explicitly, then
repeat the three-seed check.

## Registry and unified gate

The loop now has the missing infrastructure:

- `research/gate_candidate.py` runs checkpoint gate, self-harm, product and
  multi/drift (or ingests existing JSON) and writes one candidate record.
- `research/candidate_registry.py` appends one JSONL row per candidate to
  `research/registry/candidates.jsonl` (id, parent, seed, evidence, decision).
- `tests/test_candidate_registry.py`: **4 passed**, covering pass/fail
  decisions, append-only rows and optional gates.

Registered rows: seed 13 (released 3.3.0, promotable), seed 17 (promotable),
seed 23 (not_promotable: drift 35.25%).

## Evidence

- `research/results/gate_selfedit_seed17.json`
- `research/results/multi200_selfedit_seed17.json`
- `research/results/product_suite_selfedit_seed17.json`
- `tmp/gate_candidate/self-edit-seed23/gate.json`
- `tmp/gate_candidate/self-edit-seed23/multi.json`
- `research/registry/candidates.jsonl`

## Verification

- 	ests/test_candidate_registry.py: **4 passed**.
- VM Ubuntu CPU suite after the new gate/registry code: **1855 passed in
  49.66 s**, benchmark **20/20**.
- gate_candidate.py on seed 23: checkpoint gate promotable, self-harm
  16/16, multi 95.0/91.0, drift 35.25 -> decision **not_promotable (drift)**.
  The unified gate caught the near-miss without manual parsing.
