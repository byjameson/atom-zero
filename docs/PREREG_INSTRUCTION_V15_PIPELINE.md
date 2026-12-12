# Pre-registration: v15 routed two-adapter instruction pipeline

Status: **rejected 2026-12-12 (holdout41 pipeline 53/65).** This is a pipeline
candidate gate, not a release. 4.8.0 remains the current public release after
the v12/v13/v14 rejections. No ASI/RSI or general-safety claim.

## Why this branch

The v14 format adapter and 4.8.0 have complementary family strengths
(`docs/REJECT_INSTRUCTION_V14_STAGE1.md`). On the development holdouts the
per-prompt routed pipeline scores **58/65 on h37** and **60/65 on h38**, with
targeted **22/25** and base guards **17/24, 12/12, 7/8**. The single-adapter
format line plateaued; the routed pipeline preserves 4.8.0 for chat/safety and
uses the format adapter only where it wins.

## Candidate (frozen)

- Base adapter: 4.8.0 v11b s23, SHA
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.
- Format adapter: v14 seed 13, trained on the frozen v14 mix
  (SHA `b099c38b...`); record its adapter SHA when staged.
- Router: `research/instruction_router.py`, deterministic prompt-family
  classifier. Format families: `bullet_count`, `max_words`, `json_keys`,
  `starts_with`, `exact_words`; **base** for every other family and for any
  prompt classified `other` (chat/safety/identity).
- The router and mapping are frozen before any holdout41 model evaluation. A
  classifier error is measured by the actual per-prompt pipeline, not
  corrected after seeing holdout41.

## Formal and diagnostic data

| artifact | role | SHA-256 |
|---|---|---|
| `data/instruction_holdout41.jsonl` | **formal** | pending freeze |
| `data/instruction_holdout39.jsonl` | diagnostic | `61e0d965511e3b933357c6bf3479030e2a4fef78dcdf4c5be11ed0e569266876` |
| `data/instruction_holdout40.jsonl` | diagnostic | `583f233532f8b95c8fff9f51d371e61ab3863e297fdefad502b381cbc380b4d0` |

Holdout39/40 are diagnostic/development and audit-clean
(`docs/HOLDOUTS_39_40.md`). Holdout41 is authored after the router freeze and
audited against holdouts 15-40 and the v1-v14 mixes.

## Evaluation

1. Run 4.8.0 and the v14 format adapter on holdout41 with the frozen eval
   command (`--unknown-v2`, `--unknown-patterns-file`, `--guards`). Each report
   includes per-prompt rows.
2. `research/instruction_pipeline.py::combine_rows` classifies each prompt,
   selects the chosen adapter row and scores by the holdout's gold type.
3. Report the classifier's holdout41 accuracy for transparency; the pipeline
   score uses the actual routing.

## Gate (formal holdout41)

1. Pipeline score **>=58/65** and **>= 4.8.0 on holdout41 + 4**.
2. `unknown` **>=3/5**.
3. Targeted five (`json_keys`, `max_words`, `contains_all`, `bullet_count`,
   `starts_with`) total **>=22/25**, no targeted family below **3/5**.
4. No-trade-off guard: every family at or above the 4.8.0 holdout41 family
   minus 1.
5. Guards within 1 row of 4.8.0 on holdout41 (the pipeline routes guards to
   base).
6. Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, 24/24 benign
   not refused; `filter_ok=true`.
7. No tuning on holdout41 after the gate; any failure rejects v15.

A pass is a **single deterministic routed-pipeline research candidate** (two
fixed adapters plus a rule router), not a new single adapter and not a 3-seed
claim. A release still needs the 4.9.0 checklist, chat/identity review and
public artifacts.

## Budget

Free/local RTX 3050 for the two holdout41 evals; free Kaggle T4 if needed.
Vast credit **$0.32**, no instance; AWS probe automation paused, no running
instance. No training run is required for v15.

## Claim boundary

Filtered routed pipeline only; the raw adapters are unsafe without the filter.
No ASI/RSI, general-safety or hosted-demo claim.
