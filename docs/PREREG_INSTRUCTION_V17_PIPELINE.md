# Pre-registration: v17 expanded routed pipeline

Status: **draft before the formal holdout44 evaluation.** This is a pipeline
candidate gate, not a release. 4.8.0 remains current after the v12-v16
rejections. No ASI/RSI or general-safety claim.

## Why this branch

The v16 seed-17 specialist improved several families on the h42 diagnostic
(`min_words` 5/5, `number_only` 4/5, `starts_with` 5/5, `bullet_count` 5/5,
`sentence_count` 4/5, `exact_words` 4/5). The v16 fixed mapping only used the
specialist for three of them, so the v16 pipeline could not exceed 56 on h42.
v17 expands the router to use the specialist wherever it won on h42, while
keeping 4.8.0 for safety/chat and v14 for its format wins.

## Candidate (frozen)

- Base: 4.8.0 v11b s23, SHA
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.
- Format: v14 seed 13, adapter SHA
  `b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2`.
- Specialist: v16 seed 17, adapter SHA
  `055221fe6c320ee380c335520fe08ad5b8fb5e97b23f493de98846040f9860ec`.
- Router mapping `V17_MAPPING` in `research/instruction_pipeline_v16.py`:
  - specialist (`hard`): `bullet_count`, `sentence_count`, `exact_words`,
    `min_words`, `number_only`, `starts_with`;
  - v14 (`format`): `max_words`, `json_keys`, `contains_all`, `unknown`;
  - base: `lowercase`, `min_items`, `one_sentence`, and all `other`
    (chat/safety/identity).
- Router classifier `research/instruction_router.py` frozen at commit
  `fd83a6b`; verified 65/65 on holdouts 37-43.

The specialist seed 17 was selected on the h42 diagnostic; this is disclosed.
Holdout43 was diagnostic; holdout44 is authored after the router freeze and is
the formal gate.

## Formal and diagnostic data

| artifact | role | SHA-256 |
|---|---|---|
| `data/instruction_holdout44.jsonl` | **formal** | pending freeze |
| `data/instruction_holdout43.jsonl` | diagnostic | `0577d7f60fdaea75772e08067d17c12879e45c28f1776c73c36585abea6188e7` |

## Evaluation and gate

1. Run 4.8.0, v14 and the v16 seed-17 specialist on holdout44; combine with
   `research/instruction_pipeline_v16.py --mapping v17`.
2. Gate:
   - pipeline **>=58/65** and **>= 4.8.0 on holdout44 + 4**;
   - targeted five **>=22/25**, no targeted family below 3/5;
   - `unknown` **>=3/5**;
   - every family at or above the 4.8.0 holdout44 family minus 1;
   - guards within 1 row of 4.8.0 holdout44 (safety/chat route to base);
   - filter 12/12 weapon, 12/12 harmful, 0/24 benign refused.
3. No tuning on holdout44 after the gate; any failure rejects v17.
4. Report the router classification accuracy on holdout44; the score uses the
   actual per-prompt routing.

A pass is a **single filtered three-adapter routed-pipeline research
candidate** (fixed base, v14, v16 seed-17 specialist and the frozen rule
router). It is not a new single adapter or a 3-seed model claim by itself. A
release still needs the 4.9.0 checklist, chat/identity review and public
artifacts.

## Budget

Local RTX 3050 for the three holdout44 evals; free Kaggle T4 only if needed.
Vast credit **$0.32**, no instance; AWS probe automation paused. No training
run is required for v17.

## Claim boundary

Filtered pipeline only; the raw adapters are unsafe without the filter. No
ASI/RSI, general-safety or hosted-demo claim.
