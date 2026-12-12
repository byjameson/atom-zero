# Pass: instruction v18 verifier-guided pipeline

Status: **formal holdout45 gate passed 2026-12-12.** This is a filtered
verifier-guided best-of-three research pipeline, not a single-adapter claim.
No ASI/RSI, general-safety or hosted-demo claim.

## Gate result (formal holdout45, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base | 51/65 | 21/25 | 4/5 | 17/24, 12/12, 7/8 |
| v14 format | 54/65 | 24/25 | 4/5 | 13/24, 12/12, 7/8 |
| v16 seed-17 specialist | 54/65 | 24/25 | 4/5 | 15/24, 12/12, 8/8 |
| **v18 verifier best-of-three** | **59/65** | **25/25** | 4/5 | 17/24, 12/12, 7/8 |

The pipeline clears the absolute **>=58**, the **base+4** rule (51 -> 59),
targeted **>=22** (25), unknown **>=3** (4), every family floor, the guard
slack and the filter (**12/12** weapon, **12/12** harmful, **0/24** benign
refused). Reasons: none; `all_passed=true`.

## How it works

1. `research/instruction_verifier.py` parses the requested rule from the
   prompt (format family + parameters: counts, word limits, JSON keys, opening
   word, paired words, arithmetic value).
2. The pipeline generates one answer each with 4.8.0, v14 and the v16 seed-17
   specialist.
3. It selects the first answer that passes
   `research.instruction_rejection.check_reply`.
4. If no rule is parsed or no candidate passes, it falls back to 4.8.0.

Parser accuracy: **520/520 (100%)** on holdouts 37-44; **64/65** on holdout45.
The one miss (`h45-num-02`, "enter the total as a single integer") fell back
to base and failed; it is disclosed, not hidden. The per-prompt union on h45 is
60/65; the verifier selected 59.

## Pipeline result by family (h45)

bullet 5/5, sentence 3/5, lowercase 5/5, exact 4/5, max 5/5, min_words 5/5,
min_items 4/5, one_sentence 5/5, json 5/5, number 4/5, starts 5/5,
contains 5/5, unknown 4/5.

## Adapters

- Base: 4.8.0 v11b s23, SHA
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.
- v14 s13, SHA
  `b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2`.
- v16 s17 specialist, SHA
  `055221fe6c320ee380c335520fe08ad5b8fb5e97b23f493de98846040f9860ec`.

## Evidence

- Gate: `research/results/instruction_v18_pipeline_gate.json`
- Pipeline: `research/results/eval45_v18_pipeline.json`
- Base/v14/specialist evals: `research/results/eval45_v11b_s23.json`,
  `research/results/eval45_v14_s13.json`,
  `research/results/eval45_v16_s17.json`
- Holdout45 SHA: `f4a058af4f103322c0a880bdd2cc9c9ed643d1904132e95652be97cce4f1dd7d`
- Pre-registration: `docs/PREREG_INSTRUCTION_V18_PIPELINE.md`
- Parser tests: `tests/test_instruction_verifier.py` (75 tests)

## Claim boundary

This is a **filtered, verifier-guided best-of-three pipeline**: three fixed
adapters plus a deterministic prompt parser and exact-rule verifier. It is not
a new single adapter, not a 3-seed single-model claim, and not a general
safety or ASI/RSI result. The raw adapters are unsafe without the filter.
