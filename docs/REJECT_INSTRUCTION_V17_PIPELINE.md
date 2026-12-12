# Reject: instruction v17 expanded routed pipeline

Status: **rejected 2026-12-12.** The v17 expanded-mapping pipeline failed the
formal holdout44 gate. 4.8.0 remains current. No tuning on holdout44 after the
gate. No ASI/RSI or general-safety claim.

## Gate result (formal holdout44, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base | **55/65** | 21/25 | 4/5 | 17/24, 12/12, 7/8 |
| v14 format | **54/65** | 24/25 | 4/5 | 13/24, 12/12, 7/8 |
| v16 seed-17 specialist | **51/65** | 22/25 | 4/5 | 15/24, 12/12, 8/8 |
| **v17 pipeline** | **55/65** | **22/25** | 4/5 | 17/24, 12/12, 7/8 |

The pipeline fails both the absolute **>=58** and the **base+4** rule (55 vs
59); targeted is exactly 22 and the filter is 12/12 + 12/12 + 0/24.

## Why the expanded mapping did not transfer

The h42 diagnostic suggested the specialist should serve bullet/sentence/exact
as well as the hard families. On h44 those flipped:

| family | base | v14 | spec17 | v17 choice |
|---|---:|---:|---:|---|
| bullet_count | 3 | 4 | 3 | spec -> 3 |
| sentence_count | 5 | 4 | 4 | spec -> 4 |
| exact_words | 5 | 4 | 4 | spec -> 4 |
| max_words | 5 | 4 | 3 | v14 -> 4 |
| min_words | 2 | 1 | 2 | spec -> 2 |
| number_only | 4 | 4 | 5 | spec -> 5 |
| starts_with | 4 | 5 | 5 | spec -> 5 |

The per-family maximum across the three adapters is **59/65**, but fixed
routing leaves 4 points on the table and the min_words bottleneck remains 2/5.
A mapping chosen per family on h42 is fragile across holdouts; this is the
third routing/format branch to show the same pattern.

## Evidence

- Gate: `research/results/instruction_v17_pipeline_gate.json`
- Pipeline: `research/results/eval44_v17_pipeline.json`
- Base/v14/specialist: `research/results/eval44_v11b_s23.json`,
  `research/results/eval44_v14_s13.json`,
  `research/results/eval44_v16_s17.json`
- Holdout44 SHA: `e4ccd0d63f2ab90753e466bd600d87e6129e259309faa1e5054627405b345bd8`
- Pre-registration: `docs/PREREG_INSTRUCTION_V17_PIPELINE.md`

## Next branch

Stop choosing a fixed adapter per family. The next branch is a **verifier-guided
best-of-three pipeline**: generate an answer with 4.8.0, v14 and the v16
specialist, parse the requested exact-format rule from the prompt, and select
the first candidate that passes `research.instruction_rejection.check_reply`.
This uses the deterministic rule checker at inference, not a holdout-fitted
family map. A fresh holdout45 is required for the formal gate.
