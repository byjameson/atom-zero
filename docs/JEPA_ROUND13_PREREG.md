# Pre-registration: JEPA Round13 - real-token arith skill-trace executor (generated easy subset)

Frozen 2026-12-22, before any trained Round13 model is evaluated on the frozen
eval split, on branch `research/jepa-round13` (from Round12 NO-GO `90295a4c` in
the separate temp worktree). Round12 was NO-GO because the real-token dense
anchor failed to learn `skills_v24` train->holdout traces (year/template/step
shift + under-training); train-only diagnostics showed no core implementation
bug. Round13 keeps the real BPE token interface and input masking but fixes the
learnability and split discipline:

- **Source**: deterministic rows generated only from the pinned
  `research/skill_acquisition_v24.py` `arith_train` function (generator script
  SHA-256 `388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462`),
  seed `1313`, 12000 unique prompts, templates `a1..a8`; both multiplication
  operands in the first trace step are restricted to `<= 9`
  (`GEN_MAX_FACTOR = 9`). No `skills_v24` train/mix/holdout data file is opened.
  Canonical generated-source JSONL SHA-256:
  `ff2ea9c594261dcb5fd3770a7b090672ed5f408bf73ae3ad5f8163709eb636e7`.
  Tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- **Fresh split**: deterministic stratified 70/15/15 split (`SPLIT_VERSION =
  skills_v24_arith_generated_stratified_v1`, seed 13) by template/steps, using
  digest-sorted Hamilton quotas: 8400 train / 1800 dev / 1800 eval; normalized
  prompt overlap 0, id overlap 0, all strata covered in every split. Dev is
  train-derived and used only for diagnostic/pilot checks; eval is frozen by
  `research/jepa_round13_eval_manifest.json` before final runs.
- **Frozen eval manifest**: `research/jepa_round13_eval_manifest.json`,
  canonical eval token-tensor SHA-256
  `9423248593749d475944403c648d3a18eb6bf535a13b31691b72c46727d2de12`;
  aggregate and runner reject missing runs, config/SHA mismatches, diagnostic
  runs, wrong split version/seed, or altered manifest fields.

## Train-derived feasibility pilots (no frozen eval read)

- `rolece_dense` on the easy generated arith source (12000 rows, digest-split
  train/dev): dev exact `.1793` at 500 steps, `.5896` at 1000, `.8792` at 1500,
  `.9610` at 2000; extraction 1.0; 2000-step pilot wall ~269 s on RTX 3050.
- JEPA dev pilot: ``rolejepa_final` predictor w1 seed0 (dev600): dev exact `.3133` at 1000 steps; `rolece_final` seed0 (dev600): `.2117` at 1000 steps (gap `+.1016`) and `.6533` at 2000 steps while `rolejepa_final` predictor w1 `.6700` (gap `+.0167`); `rolece_dense` seed0 full dev `.5896` at 1000, `.8750` dev600 at 1250, `.9610` at 2000. The 1000-step sparse budget was pinned before freezing because the dense anchor is above the `.50` learnability floor while the pilot JEPA gap is ~`.10`; `jepa_weight=5` gave `.4183` (worse) and direct-h (`no predictor`) gave `.5417` at 2000 vs predictor `.6700`.`
- Larger `skills_v24` arith complement (24k all-range rows) reached only
  `.6277` dev at 3000 steps under the same architecture/budget; the easy
  factor<=9 subset was chosen before freezing to guarantee a learnable dense
  anchor within free local-GPU budget.

## Frozen models/optimization

All arms share tied input/output token embeddings, dim=96, heads=4, layers=2,
ff=256, hidden=256, dec_hidden=256, max_seq=128, max_answer_tokens=12,
batch=64, steps=1000, AdamW lr=2e-3 with 100-step linear warmup then cosine
decay to 0.05*base, weight_decay=0.01, grad clip 1.0, ema_decay=0.99,
sigreg_weight=0.1, train sampling all_arith, eval_batch=64, seeds 0,1,2, one
local RTX 3050 job at a time.

1. `rolejepa_final`: final-answer token CE only at the final step + JEPA latent
   MSE of a dedicated predictor MLP `predictor(h_t)` to the EMA target encoder
   of the gold step text (detached) + 0.1 SIGReg; no dense per-step CE.
2. `rolece_final`: identical architecture; final-answer token CE only; no
   target encoder/JEPA/SIGReg.
3. `rolece_dense`: identical architecture; dense token CE on every valid step
   result; no JEPA/SIGReg (learnability anchor).
4. `tokenlm`: matched causal token transformer (2 blocks, tied embeddings) over
   prompt + masked step stream; final-answer token CE only.

## Pre-registered gates and decision

Primary metric: strict final-answer exact match via `eval_skill_trace` on the
frozen train-derived eval split (1800 arith rows), mean over seeds 0,1,2.

- **G1 dense-anchor learnability:** `rolece_dense` mean exact >= 0.50 (pilot-calibrated
  learnability floor) AND mean extraction >= 0.95.
- **G2 JEPA-specific contribution:** `rolejepa_final - rolece_final` mean exact
  >= 0.10 (combined is arith only) AND ceiling rule not triggered; ceiling rule:
  if `rolece_final` mean exact >= 0.90, G2 is uninformative -> outcome
  NO-GO/INCONCLUSIVE; no eval tuning.
- **G3 vs matched token LM:** `rolejepa_final` mean exact >= `tokenlm` mean
  exact + 0.10.
- **G4 health:** `rolejepa_final` collapse at eval has effective_rank >= 4.0
  (pilot floor; observed online ranks ~4.6-6.1) and energy_fraction >= 0.05,
  and extraction >= 0.95.

Outcome: PASS = G1..G4 all true; PARTIAL = G1 and G2 true but G3 or G4 fails;
NO-GO otherwise (including anchor/ceiling failure).

## Frozen run order and commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_round13_wt`,
one GPU job at a time, output JSONs under temp
`jepa_round13_artifacts/run_{model}_s{seed}.json`:

1. `rolejepa_final` seeds 0,1,2
2. `rolece_final` seeds 0,1,2
3. `rolece_dense` seeds 0,1,2
4. `tokenlm` seeds 0,1,2

Command per run:
`python research/jepa_round13_skill_executor.py --model <model> --seed <seed>
--steps 1000 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256
--hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 1.0 --data-dir data
--eval-manifest research/jepa_round13_eval_manifest.json --device cuda
--out <run_json>`

Aggregate: `python research/jepa_round13_aggregate.py --artifacts <dir> --out
research/results/jepa_round13_summary.json`.

Results committed to branch regardless of outcome; no product integration or
capability claim without a separate applied/release gate.
