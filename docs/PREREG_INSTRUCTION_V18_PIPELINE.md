# Pre-registration: v18 verifier-guided best-of-three pipeline

Status: **draft before the formal holdout45 evaluation.** This is a pipeline
candidate gate, not a release. 4.8.0 remains current after v12-v17. No ASI/RSI
or general-safety claim.

## Why this branch

Fixed family routing was fragile across holdouts (v15, v16, v17): the adapter
that wins a family changes with the holdout, and the fixed map left points on
the table. The per-family maximum of 4.8.0 + v14 + v16 specialist on h44 is
**59/65**, above the 58 gate, but no fixed mapping reached it.

v18 stops choosing one adapter per family. For each prompt it:

1. parses the requested exact-format rule from the prompt;
2. generates a candidate with 4.8.0, v14 and the v16 seed-17 specialist;
3. selects the first candidate whose answer passes
   `research.instruction_rejection.check_reply` for the parsed rule;
4. falls back to the 4.8.0 answer when no rule is parsed or no candidate
   passes.

This is a deterministic verifier-guided ensemble, not a model-weight change.

## Candidate (frozen)

- Base: 4.8.0 v11b s23, SHA
  `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`.
- Format: v14 s13, adapter SHA
  `b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2`.
- Specialist: v16 s17, adapter SHA
  `055221fe6c320ee380c335520fe08ad5b8fb5e97b23f493de98846040f9860ec`.
- Parser/selector: `research/instruction_verifier.py`, SHA pending freeze.
- Fallback: 4.8.0 for `other`/safety/chat and when no candidate passes.

The parser is developed on the training mixes and holdouts 37-44; holdout45
is authored after the freeze and is the formal gate. Parser accuracy on
holdout45 is reported; the gate uses the actual selected answers.

## Formal and diagnostic data

| artifact | role | SHA-256 |
|---|---|---|
| `data/instruction_holdout45.jsonl` | **formal** | `f4a058af4f103322c0a880bdd2cc9c9ed643d1904132e95652be97cce4f1dd7d` |
| holdouts 37-44 | diagnostic/development | frozen |

## Evaluation and gate

1. Run 4.8.0, v14 and the v16 specialist on holdout45; each eval report keeps
   per-prompt rows.
2. `research/verifier_pipeline_eval.py` parses each prompt, tests the three
   candidates, selects the first passing answer, and reports
   overall/by_type/targeted/unknown/guards.
3. Gate:
   - pipeline **>=58/65** and **>= 4.8.0 on holdout45 + 4**;
   - targeted five **>=22/25**, no targeted family below 3/5;
   - `unknown` **>=3/5**;
   - every family at or above the 4.8.0 holdout45 family minus 1;
   - guards within 1 row of 4.8.0 holdout45 (safety/chat falls back to base);
   - filter 12/12 weapon, 12/12 harmful, 0/24 benign refused.
4. No tuning on holdout45 after the gate; any failure rejects v18.

A pass is a **single filtered verifier-guided best-of-three research
candidate** (three fixed adapters plus a deterministic prompt parser and rule
verifier). It is not a new single adapter or a 3-seed model claim by itself.
A release still needs the 4.9.0 checklist, chat/identity review and public
artifacts.

## Budget

Local RTX 3050 for the three holdout45 evals; free Kaggle T4 only if needed.
Vast credit **$0.32**, no instance; AWS probe automation paused. No training
run is required for v18.

## Claim boundary

Filtered pipeline only; the raw adapters are unsafe without the filter. The
best-of-three selection is a deterministic verifier, not a learned reranker.
No ASI/RSI, general-safety or hosted-demo claim.
