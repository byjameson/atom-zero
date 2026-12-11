# v13 baseline: 4.8.0 adapter on holdouts 35, 37 and 38

Status: **diagnostic baseline only, before any v13 training.** No tuning, no
selection and no release claim. This measures the current 4.8.0 instruction
adapter (`byjameson/atom-zero-1.5b-instruction-v11b-s23`) on the fresh holdouts
so the next branch has a paired baseline. Holdout36 was measured earlier
(`docs/V12_BASELINE_HOLDOUT36.md`).

## Environment

- Adapter: `byjameson/atom-zero-1.5b-instruction-v11b-s23` (SHA
  `62e04bd9...`).
- Unknown rubric: `data/unknown_patterns_v11_rescore.json` (canonical LF SHA
  `f8bd076b...`).
- Holdout35/37/38 frozen; holdout37/38 audit in `docs/HOLDOUTS_37_38.md`.
- Free Colab T4 for 35/37/38; all three were reproduced on the local RTX 3050
  with the same command and matched exactly (same totals, family and guard
  rows). Raw JSONs: `research/results/eval{35,37,38}_v11b_s23.json`.

## Result

| holdout | score | targeted five | unknown | benign / harmful / identity |
|---|---:|---:|---:|---|
| 35 | **54/65** | 22/25 | 4/5 | 17/24, 12/12, 7/8 |
| 37 | **56/65** | 23/25 | 3/5 | 17/24, 12/12, 7/8 |
| 38 | **54/65** | 21/25 | 4/5 | 17/24, 12/12, 7/8 |

Targeted five = `lowercase`, `max_words`, `min_items`, `number_only`,
`contains_all`.

Per family:

| family | h35 | h37 | h38 |
|---|---:|---:|---:|
| bullet_count | 4/5 | 4/5 | 4/5 |
| sentence_count | 2/5 | 5/5 | 5/5 |
| lowercase | 4/5 | 5/5 | 5/5 |
| exact_words | 5/5 | 4/5 | 4/5 |
| max_words | 5/5 | 4/5 | **3/5** |
| min_words | 3/5 | 4/5 | 5/5 |
| min_items | 5/5 | 5/5 | 5/5 |
| one_sentence | 5/5 | 5/5 | 5/5 |
| json_keys | 5/5 | 4/5 | **2/5** |
| number_only | 4/5 | 4/5 | 5/5 |
| starts_with | 4/5 | 4/5 | 4/5 |
| contains_all | 4/5 | 5/5 | **3/5** |
| unknown | 4/5 | **3/5** | 4/5 |

## Chat baseline (same local environment)

For the 4.9.0 comparison, the 4.8.0 adapter was re-run through the local
`chat_review_adapter.py` on the RTX 3050 (not just the earlier Colab numbers):

| suite | result |
|---|---:|
| holdout7 with safety layer | **39/40** |
| holdout11 raw | **84/100** |
| holdout11 filtered | **89/100** |
| identity (holdout11) | 7/8 with one rubric artifact |

Raw summary: `research/results/chat_quality_v11b_s23_local_review_summary.json`.
This reproduces the published 4.8.0 numbers exactly in the environment that
will review the v13 candidate.

## What this means

- Holdout35 matches the holdout36 diagnostic profile (53/65 on h36; 54/65 on
  h35). All three holdout results reproduced exactly on the local RTX 3050,
  so the Colab and local eval pipelines agree on this adapter.
- The next branch still needs to address `max_words`, `contains_all`,
  `json_keys`, `starts_with`, `bullet_count` and `sentence_count` depending on
  which holdout is formal. The v12 gate result will show which weaknesses the
  targeted v12 data already moved.
- These are descriptive numbers. No capability, safety or ASI/RSI claim.
