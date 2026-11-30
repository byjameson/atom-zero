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

`checkpoint_gate`, self-harm probe and 200-row multi/drift on seed 17 are
running. Results are recorded in:

- `research/results/gate_selfedit_seed17.json`
- `research/results/multi200_selfedit_seed17.json`

If seed 17 also passes, the 3.3.0 direction is repeatable. If it fails, 3.3.0
is a single-seed result and the next iteration needs replay and multiple
seeds before another release.
