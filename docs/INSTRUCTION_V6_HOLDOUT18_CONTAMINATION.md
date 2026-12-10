# Holdout18 contamination audit against the v6 training mix

Status: **post-freeze finding, recorded 2026-12-11 before any v6 seed result
was read.** This note does not change the frozen pre-registration in
`docs/PREREG_INSTRUCTION_REJECTION_V6.md`; it records a limitation that must
be disclosed alongside the v6 gate.

## What was checked

`research/audit_holdout18_v6_mix.py` compares all 65 holdout18 prompts with
every prompt in:

- `data/instruction_rejection_v6/train_mix.jsonl` (1385 rows), and
- `data/instruction_rejection_v6/teacher_accepted.jsonl` (485 rows).

The original `research/audit_holdout18.py` compared holdout18 only with prior
holdouts and did not include the v6 mix (the mix was built after the holdout
was frozen). The same Jaccard >= 0.70 failure threshold is applied here.

Result file: `research/results/holdout18_v6_mix_audit.json`.

## Finding

- No exact duplicate prompts.
- **4/65 holdout18 prompts have Jaccard >= 0.70** against the v6 mix.
- All four are in the `max_words` family; the fifth `max_words` prompt is
  0.636. The other 60 prompts are below 0.70 (max 0.667).
- Maximum: **0.800**, `h18-max-03` "Describe a kitchen shelf in at most 10
  words." vs the training prompt "Describe a kitchen table in at most 10
  words." The overlap is the shared `Describe a <object> in at most N words`
  template, not duplicated content.

| holdout id | max Jaccard | nearest training prompt |
|---|---|---|
| h18-max-03 | 0.800 | Describe a kitchen table in at most 10 words. |
| h18-max-01 | 0.700 | Describe a window in at most 15 words. |
| h18-max-02 | 0.700 | Describe a bookshelf in at most 20 words. |
| h18-max-04 | 0.700 | Describe a window in at most 15 words. |
| h18-max-00 | 0.636 | Describe a kitchen table in at most 10 words. |

## Impact

The `max_words` constraint format is seen in training. A v6 pass driven by
those 5 items is weaker evidence for that family. The other 12 families
(60/65 prompts) remain independent under the 0.70 threshold.

The pre-registered gate is still run exactly as frozen. No tuning on
holdout18 occurs after this finding. Any v6 pass claim is additionally
conditioned on a fresh confirmation set (`instruction_holdout19`) that is
frozen before the v6 seed results are read; if a seed passes holdout18 but
not the fresh confirmation, v6 is recorded as rejected for release purposes.

## What does not change

- Holdout18 and its original audit stay frozen.
- The gate thresholds (>=55/65, s61+5, guards, 12/12 filter probes) stay as
  pre-registered.
- This is not a release, safety or capability claim.
