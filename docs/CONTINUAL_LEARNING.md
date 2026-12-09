# Continual-learning retention experiment

Status: **rejected.** A short supervised update on a new code skill improved
neither the new skill nor old retention.

## Setup

- Base: `byjameson/atom-zero-1.5b` + 4.4.0 seed-23 code adapter.
- New-skill training data: HumanEval tasks **0-49**, canonical solutions,
  file-fix format (50 rows).
- Training: 100 steps, rank 16, alpha 32, lr 5e-5, seq 768.
- Held-out new skill: HumanEval **50-59** (never in training).
- Retention: MBPP **11-20** (old file-fix skill).
- Verifier: the official HumanEval/MBPP pytest tests, independent of the
  training rows.

## Results

| set | before | canonical 100-step | replay-30 | replay-60 |
|---|---:|---:|---:|---:|
| HumanEval 50-59 (new skill) | 6/10 | **0/10** | **6/10** | 5/10 |
| MBPP 11-20 (retention) | 3/10 | **2/10** | **2/10** | 1/10 |

Replay-30: 14 verified self-generated HumanEval 0-19 solutions + 30 MBPP
file-fix replay rows, 50 steps, rank 16, lr 1e-5.
Replay-60: same self-generated set + 60 replay rows, 30 steps, lr 5e-6.

No variant passes the gate (new >= 6/10 and retention >= 3/10):

```json
{
  "gate": {"new_min": 6, "retention_min": 3, "passed": false},
  "verdict": "rejected"
}
```

Replay restores the new-skill score to the baseline, but does not preserve the
MBPP retention pass list; the gate rejects every training variant.

## Adapter interpolation candidate

A weight-space interpolation of the baseline rank-32 adapter and the exact
replay rank-32 adapter (0.5 / 0.5) was evaluated on the same gate:

| variant | new skill | retention | gate |
|---|---:|---:|---|
| baseline | 6/10 | 3/10 | reference |
| interpolation 0.5 | **8/10** | **3/10** | **PASS** |

```json
{"verdict": "candidate", "gate": {"passed": true}}
```

This is a **small candidate**, not a continual-learning claim:

- only 10 held-out HumanEval and 10 MBPP tasks;
- interpolation is a weight-space operation, not an online learner;
- no multi-update sequence or independent long-horizon retention yet.

### Larger validation (20 HumanEval + 25 MBPP)

The candidate did **not** survive a larger slice:

| slice | baseline | interpolation |
|---|---:|---:|
| HumanEval 50–69 | 10/20 | **14/20** (+4) |
| MBPP 11–35 | 12/25 | **9/25** (-3) |

```json
{"gate": {"new_min": 10, "retention_min": 12, "passed": false},
 "verdict": "rejected"}
```

New-skill gain is real, but retention loss grows with the larger sample. The
interpolation candidate is therefore **rejected** at validation scale; it is
not promoted.

## Interpretation

- Fine-tuning on 50 canonical examples for 100 steps **overwrote** the repair
  behaviour instead of adding a new skill.
- The new skill did not generalize to held-out HumanEval; it collapsed to 0/10.
- Old MBPP retention also dropped.
- This is a negative result, but a useful one: it shows why an independent
  verifier and retention gate are required before any continual-learning claim.

## What would be needed

1. Replay old verified examples during the update.
2. Lower learning rate / fewer steps / LoRA rank or layer targeting.
3. Train on verified **self-generated** solutions, not only canonical ones.
4. Gate on both new-skill and retention sets before promotion.
5. Only then test a sequence of updates and measure backwards/forwards transfer.

No continual-learning, RSI or ASI claim is made.
