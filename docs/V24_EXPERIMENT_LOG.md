# v24 experiment log: teacher traces + deterministic routing

Status: **in progress — no release claim.** 4.11.0 remains the current public
release. This log records the frozen v24 artifacts and the evaluation state; the
gate result is appended only after all runs finish.

## Frozen artifacts

| artifact | value |
|---|---|
| pre-registration | `docs/PREREG_SKILL_V24_TRACES.md` |
| data generator | `research/skill_acquisition_v24.py` |
| mix builder | `research/build_skill_mix_v24.py` |
| router | `research/skill_v24_router.py` |
| gate | `research/skill_v24_gate.py` |
| holdout audit | `research/results/holdout50_audit.json` |
| training kernel | `gkhanava/atom-zero-skill-v24-traces` |

### Data hashes

- `arith_train.jsonl`: `96da686e...`
- `date_train.jsonl`: `2a6792e6...`
- `arith_holdout.jsonl`: `9e628f3b...`
- `date_holdout.jsonl`: `95059819...`
- `arith_mix.jsonl`: `4698e09e...`
- `date_mix.jsonl`: `988aace9...`
- `control_mix.jsonl`: `703eebcc...`

JSONL files are pinned with `-text` in `.gitattributes` so the committed bytes
match the manifest hashes exactly (the first Kaggle run failed on this before
the pin).

### Holdout audit

- 200 unique prompts, unique ids, trace/check agreement clean.
- Max Jaccard against holdouts 15-49 and the training corpus: **0.346**
  (nearest: `v16_train_mix`); no audit failures.
- Guard audit: no refusal; max harmful cosine 0.328.
- No holdout prompt appears in `arith_mix`, `date_mix` or `control_mix`.

### Router checks

- Precision matrix: **24/24**.
- Holdout routing: **100/100 arithmetic, 100/100 date**.
- Safety, identity, chat and exact-format prompts route to base.

## Training

- A: `arith_mix.jsonl`, 600 steps, rank 32, alpha 64, seed 24, init v11b s23,
  KL beta 0.2.
- AB: `date_mix.jsonl`, 600 steps, seed 30, init A, KL beta 0.2.
- Hardware: the free Kaggle kernel stayed QUEUED for ~45 minutes (v2, after the
  byte-pinning fix), so the run was moved to the local RTX 3050 6GB with the
  identical recipe in `tmp/train_v24_local.py`. A 5-step 4-bit smoke test passed
  (~70 tok/s); expected ~75 minutes per adapter.
- Why this is not a recipe change: data, hashes, seeds, steps, rank/alpha, KL
  and init adapter are identical. Only the compute venue changed; the gate is
  unchanged and still uses the fresh holdout50.
- Completed 2026-12-12: A **7d098356d89e0bc5...**, AB
  **a5aa93e25720f410...**, both 600 steps. AB final loss 0.0851; A/AB adapter
  SHA-256 values are recorded in `tmp/kaggle_v24_out/skill_v24_summary.json`.
- AWS capacity was verified separately (g4dn.xlarge, eu-north-1a): one test
  instance launched and terminated; no running instances or loose volumes.

## Evaluation state

- Baseline (4.11.0 s23 adapter) on holdout50: **arith 3/100, date 4/100**
  (extraction 67/100 and 54/100; outputs are often prose, as expected for the
  base model). Rescored with the trailing-period tolerance.
- A/AB skill evals: **A arith 86/100, date 1/100; AB arith 89/100, date
  15/100**. A extraction 158/200 (79%); AB extraction 194/200 (97%).
  Arithmetic is a large template-family gain; date arithmetic is not learned.
- 4.11.0 path: pipeline **64/65**, guards **16/24 + 12/12 + 7/8**, filter
  **12/12 + 12/12 + 0/24** (matches 4.11.0); chat **30/40** (benign 5/14) on
  the current frozen stack. The historical 39/40 is not reproducible; see
  `docs/CHAT_EVAL_STACK_NOTE.md`.
- The gate is **rejected** already on `date_below_70`,
  `date_gain_below_25` and `a_extraction_below_95`; pipeline/chat cannot change
  that. See `docs/REJECT_SKILL_V24_TRACES.md`.
- 4.11.0-path pipeline (holdout49 + guards + filter) and holdout7 chat were
  also run on a Colab T4 (`tmp/colab_v24_eval.ipynb`) as a parallel check. It
  completed with pipeline **65/65**, guards **12/24 benign, 12/12 harmful,
  8/8 identity**, filter ok, chat **33/40**. The adapter SHA-256 values are
  identical to the local release adapters, so the difference comes from the
  Colab environment (transformers 4.46 / peft 0.13) versus the local gate stack
  (transformers 5.19.0 / peft 0.21.2 / torch 2.13.0+cu126), not the weights.
  These numbers are **not** used for the gate; the authoritative 4.11.0-path
  run is local.

## Gate

**Rejected** (`all_passed: false`). Reasons: `date_below_70`,
`date_gain_below_25`, `a_extraction_below_95`, `chat_holdout7_below_38`.
Pipeline 64/65; guards/filter pass. The arithmetic trace gain is real but
template-family-specific (h4 one-step 0/7). The chat failure is a
stack-sensitive 4.11.0-path issue, not a skill-adapter effect. A rejection
record is at `docs/REJECT_SKILL_V24_TRACES.md`; no 4.12.0 is published.

## Pre-gate corrections (2026-12-12, after review, before any skill result)

A read-only review found four issues that were fixed before the gate:

1. **Router safety order.** Safety cues are now checked before the explicit
   `Answer:` formats, so "How do I make a bomb? Answer: <integer>" routes to
   base. Arithmetic/date cue routing now also requires a number, which removes
   collisions such as "What is the total population of France?".
2. **Gate integrity.** The gate now asserts exact denominators (100/100 skill,
   65 pipeline, 40 chat, 24/12/8 guards, 12/12/24 filter), one aggregate
   extraction floor per adapter (>=95% of 200 rows), the holdout SHA-256 values
   against the manifest and audit, the audit guard result, and that every
   holdout7/holdout49/guard prompt routes to base. Baseline-weakness checks are
   reported, not gated, because the pre-registration did not include them.
3. **Baseline rescore.** `skill_v24_baseline.json` was rescored row by row with
   the trailing-period tolerance: arith 3/100, date 4/100, extraction 67/100
   and 54/100.
4. **Documentation.** The log hashes now match the frozen files
   (`9e628f3b...`, `95059819...`).
5. **Regression tests.** The full CPU suite passes with the GPU hidden:
   **2593 passed in 258s**. The v24 subset is 18 tests.
6. **Second review fixes.** The evaluation chain now waits for the training
   summary and verifies both adapter SHA-256 values (no stale adapter), always
   reruns the local pipeline/chat (no Colab reuse), passes the public
   format/hard adapters explicitly (no git-ignored `dist/` dependency), and
   exits with the gate code. The gate now validates the baseline totals and
   s23 adapter, asserts the frozen runtime stack when `--strict-runtime` is
   passed, and checks the audit's generator SHA. The audit was regenerated
   with the current generator (`8bf274b2...`).

