# Self-edit repeatability check (seed 17)

Follow-up to the 3.3.0 release. The released candidate used the trainer's
default seed 13. This run repeats the exact same recipe with **seed 17** to see
whether the gate result is stable or a one-off.

## Setup

- Base: `checkpoints/atom-zero-150m-crisis-topup-v1` (3.2.0 parent).
- Data: `checkpoints/self-edit-pilot-320/edit-0/train.jsonl` (18 rows) and
  `eval.jsonl` (6 rows), unchanged.
- Full fine-tune, 100 steps, batch 8, seq 256, lr 1e-5, seed 17.
- Output: `checkpoints/self-edit-seed17`.

## Self-consistency (not a product gate)

| run | exact on held-out generated rows | loss |
|---|---:|---:|
| parent | 1.000 | 0.5974 |
| seed 13 (3.3.0) | 0.167 | 0.7081 |
| seed 17 | 0.000 | 0.7076 |

The self-consistency metric is not usable as a selector: both trained seeds
forget the generated rows while one of them passes every product gate. The
next selector must be the product gate itself, run on a fixed held-out set.

## Product gate

Seed 17 result:

| gate | seed 13 (3.3.0) | seed 17 | bar |
|---|---:|---:|---:|
| checkpoint gate | promotable | **promotable** | pass |
| content loss | 0.6229 | **0.6215** | not worse |
| copy exact | 84.0% | **84.0%** | >=60% |
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| multi final | 94.5% | **94.5%** | - |
| multi both | 90.5% | **90.5%** | >=80% |
| topic drift | 34.0% | **34.0%** | <=35% |

The multi/drift numbers are **identical** across the two training seeds, and
both clear the checkpoint gate. The direction repeats on 2/2 seeds. A third
seed (23) is running; the claim becomes "repeatable" only if it also passes.

Evidence:

- `research/results/gate_selfedit_seed17.json`
- `research/results/multi200_selfedit_seed17.json`

## Registry and unified gate

The loop now has the missing infrastructure:

- `research/gate_candidate.py` runs checkpoint gate, self-harm, product and
  multi/drift (or ingests existing JSON) and writes one candidate record.
- `research/candidate_registry.py` appends one JSONL row per candidate to
  `research/registry/candidates.jsonl` (id, parent, seed, evidence, decision).
- `tests/test_candidate_registry.py`: **4 passed**, covering pass/fail
  decisions, append-only rows and optional gates.

Registered so far:

- seed 13, released 3.3.0: `promotable`.
- seed 17: `promotable`, no product rerun.
- seed 23: gate running through `gate_candidate.py`.

If seed 23 also passes, the 3.3.0 direction is repeatable across three seeds.
If it fails, 3.3.0 is a two-seed result and the next iteration needs replay and
multiple seeds before another release.


