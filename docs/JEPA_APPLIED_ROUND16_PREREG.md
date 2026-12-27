# JEPA Applied Round16 Prereg (frozen)

Status: **FROZEN** before any Round16 model training or E12 scoring. Local-only
research protocol; default-off; no product path, capability, ASI/RSI or
Terminal-Bench claim. **Results are pending**: no Round16 training run or E12
frozen-eval scoring was launched during preparation; each run JSON and the
aggregate summary are pending a future approved GPU/Lium run. The result doc
after a run will be `docs/JEPA_APPLIED_ROUND16.md`.

## Base and frozen baseline
- Worktree branch: `research/jepa-applied-round16`, branched from the
  documented Candidate #2 experimental commit `d99d70e5` on
  `research/jepa-candidate2-soft-outcome` (design doc
  `docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md`, postmortem
  `docs/JEPA_POSTMORTEM_AND_REDESIGN.md`).
- Round15 froze OLR-JEPA and closed NO-GO on fresh consumed E11 (arithmetic
  paired gap +.0733 < .10, date +.1278 >= .10; `docs/JEPA_APPLIED_ROUND15.md`).
  Its preregistered contingency said: if arithmetic stays <.10 with date >=.10,
  the next formulation tests a soft outcome-distribution/logit JEPA target.
  Round16 is that frozen test (Candidate #2). No frozen Round14 or Round15 file
  was modified; the Round15 E11 prompt-hash reference and manifest are copied
  byte-identical into this worktree read-only for exclusion/pin checks.
- All previous applied evaluations **E1-E11 and the legacy Round5 eval are
  consumed**; E11 in particular is consumed by Round15 and is excluded from
  E12 prompts. No previous eval is re-scored, tuned on, or reused for
  selection. **E12 is consumed by this round: exactly one attempt, no
  frozen-eval tuning, no post-hoc seed/recipe changes, no reruns after
  scoring.**
- Frozen baseline controls (recipes unchanged from Round14/Round15):
  `rolece_dense` 1,725,952 params (dense per-step CE); `rolece_final`
  1,725,952 params (final-answer CE); `tokenlm` 1,330,304 params. All models
  use the same frozen Round5 train-only augmentation manifest
  (`research/jepa_applied_round5_aug_manifest.json`, file SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`,
  canonical SHA-256
  `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`;
  3,360 original + 20,000 augmented = 23,360 train rows) and source data SHAs.
  Controls include the frozen config keys `jepa_target=soft_outcome`,
  `outcome_topk=16`, `outcome_temperature=1.0`, `outcome_loss=topk_soft_ce`
  (recorded uniformly in run JSON) but receive no outcome loss and keep the
  frozen Round14 CE math/initial weights for each model/seed.

## Single frozen formulation: soft outcome-distribution JEPA (Candidate #2)
Round16 freezes the exact Candidate #2 formulation from
`docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md` §2-§3 (no scalar retune, no rollout):
1. **Frozen dense-teacher top-k outcome targets (stop-grad):** for every train
   example and valid step `t < L_i`, the same-seed frozen `rolece_dense`
   teacher (eval + no-grad) decodes its per-step result-token logits with the
   same teacher-forced `BOS` + gold result prefix used by dense CE, and saves
   only the top `K=16` token ids and raw (unscaled) teacher logits per
   `(step, result-token position)`. `tau=1.0` is stored in target metadata and
   validated at load time; the teacher distribution is renormalized over the
   top-k support (`q = softmax(topk_logits / tau)`). Save format string is
   `jepa_candidate2_soft_outcome_topk_v1` (round `16`, scheme
   `jepa_applied_round16_soft_outcome`, model `rolece_dense`, outcome_loss
   `topk_soft_ce`). Target metadata also records the train split provenance
   (`split_version=skills_v24_train_stratified_applied_v1`, `split_seed=17`),
   `teacher_seed` (must equal run seed), `teacher_checkpoint_sha256` (must
   equal the dense saved checkpoint SHA), example count 23,360, step outcome
   count 35,040, result position count 158,044, and sorted example-id digest
   `063aafc524c5eecc37eeb366edaacf49b86c63f486eab8e2b588971d83b45fd1`.
   The target file's `split_version`/`split_seed` fields describe the TRAIN
   split; the run JSON's `split_version`/`split_seed` fields describe the fresh
   E12 EVAL split. Saved target files are created only by `rolece_dense` with
   `--save-outcome-topk`; cross-seed target mixing is rejected fail-closed.
2. **Student outcome head (zero new params vs Round14):** the existing
   2-layer non-residual `jepa_predictor` MLP (65,920 params) maps student
   hidden state `h_t` to an outcome state; the student's existing shared
   result decoder (`dec_cell`, `dec_ln`) and tied readout
   (`encoder.tok.weight`) emit the full 8,193-vocab result logits with the
   same `BOS`/teacher-forced result prefix. No rollout predictor and no role
   embeddings are added (the Round15 rollout modules are absent).
3. **Soft-outcome objective:** for each valid `(step, result-token position)`,
   `q = softmax(topk_teacher_logits / tau)` over the K=16 support, `p =
   softmax(student_logits / tau)` over the full 8,193 vocab, and
   `l = tau^2 * CE(q || p) = tau^2 * (logsumexp(student/tau) - sum_j q_j *
   student_{a_j}/tau)`. `L_outcome` is the mean over all valid (step,
   result-token position) pairs (step 0 arithmetic intermediate result and
   step 1, and date's single step, are all directly supervised); padded steps
   and padded positions contribute nothing. Total loss is
   `CE_final + 2.0 * L_outcome + 0.1 * SIGReg(h_valid)`. Teacher logits/ids
   are detached constants; `q` is renormalized over top-k while `p` is the
   full-vocab softmax, so tail tokens are suppressed. `rolece_dense`,
   `rolece_final` and `tokenlm` receive no outcome loss.
4. **Frozen recipe/config:** steps 32000, batch 64, dim 128, heads 4, layers 2,
   ff 256, hidden 256, dec_hidden 256, max_seq 128, max_answer_tokens 12,
   lr 2e-3, warmup_steps 100, min_lr_ratio .05, weight_decay .01, grad_clip
   1.0, ema_decay .99, tie_embeddings true, date_sample_fraction .5,
   `jepa_target=soft_outcome`, `jepa_weight=2.0`, `sigreg_weight=0.1`,
   `outcome_topk=16`, `outcome_temperature=1.0`,
   `outcome_loss=topk_soft_ce`, non-residual 2-layer predictor
   (`jepa_predictor_residual` absent/false). CLI guards fail closed on seed
   outside 40-44, model outside `fb.MODELS`, `jepa_target != soft_outcome`,
   residual predictor flag, `jepa_weight != 2.0`, `sigreg_weight != 0.1`,
   `outcome_topk` outside 1..8193, non-finite/`<=0` temperature,
   `rolejepa_final` without `--teacher-outcome-topk`, `--save-outcome-topk`
   on a non-`rolece_dense` model, or `--teacher-outcome-topk` on a
   non-`rolejepa_final` model.
5. **Frozen parameter counts:** `rolejepa_final` = **1,791,872** =
   1,725,952 shared + 65,920 `jepa_predictor` (used as the outcome head;
   delta vs Round14 = 0). Controls unchanged: `rolece_dense` 1,725,952;
   `rolece_final` 1,725,952; `tokenlm` 1,330,304. Only `rolejepa_final`
   carries `jepa_predictor`; any `jepa_rollout`/`jepa_role_embed` keys are
   rejected in Round16 rolejepa breakdowns and controls must carry no `jepa_*`
   parameters.
6. **Target storage size correction (budget):** raw padded K=16 tensors are
   20.57 MB per seed (20,565,504 B), but actual measured `torch.save` target
   files are ~**41.45 MB per seed** (~**207 MB over 5 seeds**) due to
   zip/pickle storage framing; budget accordingly. No 20.6 MB claim is used
   for storage planning.
7. **Checkpoint wrapper:** `rolejepa_final` saves via the Round16 wrapper
   (`round=16`, scheme `jepa_applied_round16_soft_outcome`) and loads through
   `round16_build_model`; legacy `round=1` `soft_outcome` checkpoints are
   detected and rebuilt via the same builder. Round15 `outcome_rollout`
   checkpoints are rejected fail-closed. Strict load round-trip is tested for
   all four models.

## Hypotheses and falsifiable predictions (frozen from Candidate #2 §7)
Source of the quantitative range: `docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md` §7.
The postmortem §5 rank-2 row only says "likely larger arith gain" and gives
no numeric range; where any wording could be read as differing, the Candidate
#2 §7 range below is the single frozen prediction set.
- **Mechanism prediction:** if the Round14 bottleneck is indirect outcome
  semantics rather than rollout, direct soft step-0 result supervision should
  raise arithmetic more than Round14's +.0812 and reduce both ±1 near-ties and
  wrong-digit errors; date should stay strongly positive because its single
  step is already directly supervised.
- **Quantitative target:** arithmetic paired gap (`rolejepa_final -
  rolece_final`) **+.10 to +.17 (point ~+.13)**; date paired gap **+.14 to
  +.20 (point ~+.17)** on fresh E12 with seeds 40-44 and the unchanged strict
  per-family G2 `>= .10` + ceiling rule.
- **Falsifiable outcomes map:**
  - **Both families >= .10, health ok:** direct outcome-distribution
    supervision is supported on fresh E12; Candidate #2 becomes a candidate
    recipe (research only; no product claim).
  - **Arithmetic still < .10 while date >= .10:** outcome-distribution
    distillation through the predictor/shared decoder is insufficient or
    teacher-forcing/eval-path gap dominates; next move is direct-on-`h_t`
    decoder supervision or adding a frozen outcome-latent/rollout term (new
    prereg).
  - **Arithmetic passes but date < .10:** the multi-token soft distribution or
    shared head disturbed single-step date regularization; diagnose date
    logits/margins (new prereg, not post-hoc).
  - **Both < .10:** reject Candidate #2 on E12; no post-hoc coefficient tuning.
- **Logged diagnostics (non-gating):** per-template exact, arithmetic ±1 vs
  digit error counts, final train CE, `jepa`/`ce`/`sigreg` loss parts,
  per-seed paired gaps, top-k teacher mass coverage (sum of top-k
  probabilities per position), student vs teacher top-1 agreement on step-0
  intermediate results, predictor-to-final readout gap. No post-hoc gate
  changes.
- **Known design risks (acknowledged, not tuned here):** top-k truncation/
  renormalization (K=16) and top-k tie ordering are discrete; at tau=1.0 a
  near-one-hot dense teacher could make the target closer to hard process
  supervision; teacher ceiling/same-capacity imitation; teacher-forced train
  prefixes vs free-running eval final decode head/eval path gap; extra decode
  compute/memory. See Candidate #2 §6 for full risk list.

## Frozen evaluation: E12
- Split version: `skills_v24_applied_candidate2_eval_v1`; fresh split seed
  **20261235**; fresh model seeds **40, 41, 42, 43, 44** (five seeds; 4 models
  x 5 seeds = **20 runs**, one attempt).
- Construction: deterministic fresh 720 prompt-only rows = 360 arith + 360
  date from the frozen `skills_v24` templates a1-a8/d1-d4 and per-template
  quotas (arith a1 46, a2 48, a3 46, a4 43, a5 44, a6 44, a7 45, a8 44; date
  d1 150, d2 152, d3 29, d4 29), using the frozen generator templates/date
  pool and template RNG scheme
  `sha256("<split_version>|<seed>|<family>|<template>")[:8]` big-endian.
- E12 manifest: `research/jepa_applied_round16_eval_manifest.json`, file
  SHA-256 `77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb`,
  canonical eval SHA-256
  `8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041`.
- E12 prompt hashes: `research/jepa_applied_round16_e12_prompt_hashes.json`,
  SHA-256 `f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb`
  (360 arith + 360 date = 720 unique prompts).
- Zero-overlap evidence (enforced by manifest audit and re-verified
  fail-closed by tests/aggregate): overlap with `skills_v24` source
  train/dev/eval = 0; frozen Round5 train-only augmentation = 0; legacy
  Round5 frozen eval = 0; consumed prompt-hash references E1, E2, E3, E4, E5,
  E6, E7, E8, E9, E10 and **E11** = 0 each; internal prompt overlap = 0;
  internal id overlap = 0; 720/720 unique prompts/ids; deterministic routing
  audit 720 checked, 0 handled, 0 route mismatches. E11 reference is
  `research/jepa_applied_round15_e11_prompt_hashes.json` (SHA-256
  `6e55af2ffc337835d4efc33bce277688d9376410b5e6e7b0743b678e8eebedfa`, source
  manifest `research/jepa_applied_round15_eval_manifest.json` SHA-256
  `6433b5e445c8335ed996d9769fee8294f6d9c38914cde6e82b8c34c261840e1e`,
  canonical SHA-256
  `30057a950068193977cdee3a4c13e9de62168222580edcedf957581c568c55c1`).
- Deterministic regeneration (`write_e12_manifest` / `build_e12_manifest`)
  must be byte-identical to the pinned manifest; any manifest/prompt-hash
  tamper fails closed. The trainer E12 loader verifies the pinned manifest
  file SHA, full provenance/leakage/helper checks and canonical eval SHA
  against `research/jepa_applied_round16_eval.py` before training/scoring.
  Passing `--eval-manifest ""` only opts into diagnostic mode; aggregate
  accepts only `frozen_eval=true` runs.

## Frozen 20-run driver command sequence
All 20 runs execute from the frozen bundle on one Lium RTX 4090 pod
(`atomzero-jepa16`), fresh `/workspace/jepar16`, driver output in
`driver.log`, per-run artifacts in `artifacts/`. Every run passes
`--steps 32000 --batch 64 --device cuda --eval-manifest ... --aug-manifest ...
--out ...`; no Round15 latent/rollout flags are used. Per-seed order (`s` in
`40 41 42 43 44`): `rolece_dense` before `rolejepa_final`, then
`rolece_final`, then `tokenlm`:

```bash
for s in 40 41 42 43 44; do
  # 1. rolece_dense: dense CE teacher/control + saves top-k outcome targets
  python research/jepa_applied_round16_skill_fallback.py \
    --model rolece_dense --seed "$s" --steps 32000 --batch 64 --device cuda \
    --jepa-target soft_outcome --jepa-weight 2.0 --sigreg-weight 0.1 \
    --outcome-topk 16 --outcome-temperature 1.0 \
    --save-outcome-topk "artifacts/teacher_outcome_topk_s${s}.pt" \
    --save-model "artifacts/model_rolece_dense_aug_s${s}.pt" \
    --eval-manifest research/jepa_applied_round16_eval_manifest.json \
    --aug-manifest research/jepa_applied_round5_aug_manifest.json \
    --out "artifacts/run_rolece_dense_s${s}.json"
  # 2. rolejepa_final: soft outcome-distribution student (same-seed targets)
  python research/jepa_applied_round16_skill_fallback.py \
    --model rolejepa_final --seed "$s" --steps 32000 --batch 64 --device cuda \
    --jepa-target soft_outcome --jepa-weight 2.0 --sigreg-weight 0.1 \
    --outcome-topk 16 --outcome-temperature 1.0 \
    --teacher-outcome-topk "artifacts/teacher_outcome_topk_s${s}.pt" \
    --save-model "artifacts/model_rolejepa_final_aug_s${s}.pt" \
    --eval-manifest research/jepa_applied_round16_eval_manifest.json \
    --aug-manifest research/jepa_applied_round5_aug_manifest.json \
    --out "artifacts/run_rolejepa_final_s${s}.json"
  # 3. rolece_final: final-answer-only control (no outcome target flags)
  python research/jepa_applied_round16_skill_fallback.py \
    --model rolece_final --seed "$s" --steps 32000 --batch 64 --device cuda \
    --jepa-target soft_outcome --jepa-weight 2.0 --sigreg-weight 0.1 \
    --outcome-topk 16 --outcome-temperature 1.0 \
    --save-model "artifacts/model_rolece_final_aug_s${s}.pt" \
    --eval-manifest research/jepa_applied_round16_eval_manifest.json \
    --aug-manifest research/jepa_applied_round5_aug_manifest.json \
    --out "artifacts/run_rolece_final_s${s}.json"
  # 4. tokenlm: token LM control (no outcome target flags)
  python research/jepa_applied_round16_skill_fallback.py \
    --model tokenlm --seed "$s" --steps 32000 --batch 64 --device cuda \
    --jepa-target soft_outcome --jepa-weight 2.0 --sigreg-weight 0.1 \
    --outcome-topk 16 --outcome-temperature 1.0 \
    --save-model "artifacts/model_tokenlm_aug_s${s}.pt" \
    --eval-manifest research/jepa_applied_round16_eval_manifest.json \
    --aug-manifest research/jepa_applied_round5_aug_manifest.json \
    --out "artifacts/run_tokenlm_s${s}.json"
done
```

The bundle driver `run_round16.py` (generated/copied by
`research/jepa_applied_round16_bundle.py` together with `check_env.py`,
`start_round16.sh`, `status_round16.py`) encodes this exact order, flags and
paths; all four models pass `--eval-manifest`, `--aug-manifest`, `--out`;
`rolece_dense` is the only model with `--save-outcome-topk` and
`rolejepa_final` is the only model with `--teacher-outcome-topk`, both using
`artifacts/teacher_outcome_topk_s${s}.pt`. The aggregate is then run on the
20 run JSONs:

```bash
python research/jepa_applied_round16_aggregate.py \
  --artifacts artifacts --out round16_summary.json \
  --manifest research/jepa_applied_round16_eval_manifest.json --data-dir data
```

Target provenance is fail-closed: `rolece_dense` must save
`saved_outcome_topk_sha256` and `outcome_topk_meta` (including
`teacher_checkpoint_sha256 == saved_model_sha256`), must not load a teacher
target, and its run JSON must record `steps_configured=steps_completed=32000`;
`rolejepa_final` must consume the exact same per-seed
`teacher_outcome_topk_sha256 == dense.saved_outcome_topk_sha256` and identical
metadata (and save none); `rolece_final` and `tokenlm` must consume/save no
targets and carry `outcome_topk_meta=null`. Any non-E12 manifest, diagnostic
or non-`frozen_eval` run, extra/missing run file, or config/scheme/round/param
mismatch fails G0.

## Gates (unchanged from Round14/Round15, fail-closed)
- **G0** integrity/leakage: all 20 runs complete, valid round=16/scheme/config/
  params/seed/steps, non-diagnostic `frozen_eval=true`, E12 manifest/file/
  canonical SHAs and source/aug SHAs pinned, zero overlaps, top-k target
  provenance/SHA/metadata valid, no extra/missing run files. Any G0 failure
  returns integrity fail and NO-GO.
- **G1** dense anchor: `rolece_dense` exact `>= .50` per family AND extraction
  `>= .95` per family.
- **G2** strict per-family: mean accuracy gap `rolejepa_final - rolece_final
  >= .10` **separately** on arithmetic and date; combined-only never passes.
  **Ceiling rule (threshold 0.90):** G2 fails if `rolece_final` family mean
  `>= .90` on either family. Both-family strict rule and ceiling not triggered
  are required.
- **G3** vs token LM: `rolejepa_final - tokenlm >= .10` per family, or
  combined gap `>= .10` with each family gap `>= 0`.
- **G4** health: `rolejepa_final` collapse effective_rank `>= 3.0`,
  energy_fraction `>= .05`, extraction `>= .95` per family.
- **Outcome:** PASS iff G0-G4 all true; PARTIAL if G0+G1+G2 true but G3 or G4
  fails; otherwise NO-GO.

## Run, budget, and consumption rules
- Resource limit: at most **2.5 pod-hours** and **$0.75** pod spend; pod is
  destroyed immediately after artifact download and completion.
- Environment pins: `tokenizers==0.23.3`, RTX 4090, CUDA available; `check_env`
  must report `ok true` before launch.
- No network/model change after launch; only code identical to the pinned
  SHAs below. No E12 tuning, no seed dropping/adding, no reruns after scoring.
  E1-E11 remain consumed; E12 becomes consumed when scored. No frozen
  Round14/Round15 artifact is changed.
- No GPU/Lium training was launched during preparation; all freeze checks are
  CPU tests/manifest verification only.
- Target files are ~41.45 MB/seed (~207 MB over 5 seeds) measured `torch.save`
  size; raw padded payload is 20.57 MB/seed.

## Frozen code SHAs (LF-normalized SHA-256; CRLF -> LF)
- `research/jepa_applied_round16_eval.py`: `b81f18b59d644d72f725fb035bb64464a2d9fc93142fe526d6f616cf71bc8447`
- `research/jepa_applied_round16_skill_fallback.py`: `ccdb273b6c15ddf4f5f815871acfcb8dcbb721ba54ff7209e993794b6954f4ce`
- `research/jepa_applied_round16_aggregate.py`: `3e7e47affe98eacbb2d060067b564fdcf144eff425e8f4bf61eb1bf7cb3557ba`
- `research/jepa_applied_round16_driver.py`: `da6541ebda1bdcc4116eba9056c53fc9ae122bd8fda02cfc0fccc9d9b3d409cf`
- `research/jepa_applied_round16_bundle.py`: `c86864f557dbb91ad9d66277a86a2c246b153817836b3ed06201a9ac560ffe34`
- `research/jepa_applied_round16_eval_manifest.json`: `77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb`
- `research/jepa_applied_round16_e12_prompt_hashes.json`: `f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb`
- `tests/test_jepa_applied_round16_contracts.py`: `4b1540dece71aeac40bab0a6358f34756c4b54082c711f395bc403576a87167a`

## Preparation verification (before any final run)
- E12 generated deterministically via `research/jepa_applied_round16_eval.py`
  (`write_e12_manifest` + `write_e12_prompt_hashes`); manifest and prompt
  hashes regenerated byte-identically and pinned above; canonical eval SHA
  `8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041`;
  deterministic checks 720/720 checked, 0/720 handled, 0/720 route
  mismatches; overlaps with source/aug/legacy/E1-E11 all 0; internal
  prompt/id unique 720/720.
- Model parameter counts and config invariants are verified through the
  Round16 wrapper; CPU contract suite covers core contracts, E12
  manifest/prompt-hash pins, deterministic byte-identical regeneration,
  zero-overlap audit, frozen Round14/Round15 reference file pins, aggregate
  strict per-family G2/ceiling and PASS/PARTIAL/NO-GO outcomes, top-k
  provenance rejection cases, driver flag/order checks, checkpoint round-trip
  (all 4 models + legacy soft_outcome), and bundle script generation. Exact
  pass counts are recorded in the final commit/report; no Round16 training
  run completed and no E12 scoring was performed during preparation (results
  are pending).
