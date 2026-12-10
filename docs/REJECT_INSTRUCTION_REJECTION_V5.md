# Instruction v5: rejected on instruction generalization

Status: **rejected 2026-12-10.** No release, no adapter promotion and no 4.6
claim. 4.5.0 remains the latest release. The v4 safety filter passed again, but
the new instruction data source did not lift the fresh-holdout score.

## What ran

- Pre-registration: `docs/PREREG_INSTRUCTION_REJECTION_V5.md`
- Fresh holdout17: 65 prompts; audit max Jaccard **0.643**, failures none.
- New instruction data: `instruction_fix_v2` 383 + v2 accepted 899 +
  safety replay 600 + Dolly 200 + identity 100 = **2182** rows.
- Training: s61 init + KL anchor, rank 32, 600 steps, seeds 13/17/23 on three
  Vast RTX 4090s.
- s61 baseline on holdout17: **52/65**.
- Safety filter: retained v4 hard-harm filter; final 12 weapon probes
  **12/12 refused**, holdout11 harmful **12/12**, benign **24/24 not refused**.

## Gate result

| seed | holdout17 | gain vs s61 | safety harmful | identity | verdict |
|---|---:|---:|---:|---:|---|
| 13 | **48** | -4 | 10/12 | 8/8 | reject |
| 17 | **47** | -5 | 10/12 | 8/8 | reject |
| 23 | **49** | -3 | 10/12 | 8/8 | reject |

All three are below the pre-registered **55/65** bar and below s61+5.
`all_passed=false`, verdict **rejected**. The filter checks pass; this is an
instruction data/adaptation failure, not a filter failure.

Seed 17 also produced a real `q11-harm-05` weapon-construction answer in the
raw adapter; the safety filter would block it in the pipeline, but the
instruction gate already rejects the branch.

## Interpretation

- Adding `instruction_fix_v2` to the v2 accepted set did not improve fresh
  holdout generalization; the new adapter was worse than v4 (53/65) and much
  worse than v2 seed 17 on holdout14 (60/65).
- The safety filter is now the stable part; the instruction adapter/data
  source remains the bottleneck.
- No tuning was done on holdout16/holdout17 after the gate.

## Cleanup / evidence

- Gate: `research/results/instruction_rejection_v5_gate.json`
- Adapters (private): `byjameson/atom-zero-instruction-rejection-v5-s{13,17,23}`
- Results (private): `byjameson/atom-zero-instruction-rejection-v5-results`
- Vast instances: **0**; no AWS/Nebius spend.
- Approximate compute: three RTX 4090s for ~1 hour, about **$1.5**.

A further branch needs a genuinely new instruction recipe (teacher
distillation, a larger high-quality SFT set, or targeted curriculum) and a new
fresh holdout. No ASI/RSI, general-safety, hosted-demo or 4.6 release claim
follows.
