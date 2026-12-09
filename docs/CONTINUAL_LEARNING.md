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

| set | before | after | delta |
|---|---:|---:|---:|
| HumanEval 50-59 (new skill) | 6/10 | **0/10** | -6 |
| MBPP 11-20 (retention) | 3/10 | **2/10** | -1 |

```json
{
  "verdict": "rejected",
  "reason": "new skill regressed and old MBPP retention dropped; catastrophic interference"
}
```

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
