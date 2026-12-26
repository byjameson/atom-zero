# JEPA Applied Round14 Prereg (frozen)

Status: FROZEN before any Round14 model training or E10 scoring. Local-only research protocol; default-off; no product path or product claim.

## Base and frozen baseline
- Worktree branch: `research/jepa-applied-round14`
- Base commit: `5f659d4f` (Round13 NO-GO result/closure; Round13 E9 is consumed).
- Frozen baseline: Round8 non-residual baseline, verified commit `b1d9a7d06d7d274049ba5f6cdcef6ff89c27d46b` (`b1d9a7d0`). Round8 reported strict G2 PASS: arith +.1398, date +.2527; G0-G4 true.
- Baseline predictor/architecture (Round8): 2-layer non-residual JEPA predictor, 65,920 predictor params; total model 1,791,872 params; `jepa_aux_nonfinal_weight=1.0`, `jepa_target=teacher`, `jepa_weight=2.0`, `sigreg_weight=0.1`.
- Prior rounds (all NO-GO, frozen evals consumed): Round11 E7 (arith gap +.0379 / +.1463 date); Round12 E8 (`jepa_weight` 3.0: arith +.0222 / date +.3333); Round13 E9 (`jepa_target=teacher_direct`, identity alignment, predictor removed: arith +.0842 / date +.0556; both positive but below strict .10).
- Pooled R7-R13 analysis (planning evidence, not a frozen evaluation): arith gap jepa - rolece_dense +.0690 (sd .0771); date gap +.1858 (sd .1122). Three-seed 95% CI half-width .0872; five-seed .0675. Round14 therefore uses five fresh seeds (30-34) and restores the validated Round7 auxiliary objective.

## Single frozen change (vs Round8 baseline)
- `jepa_aux_nonfinal_weight`: 1.0 -> 0.0 on `rolejepa_final` only. Restores the Round7-style objective: the JEPA loss is the mean same-step teacher-target MSE over all valid steps, with no extra non-final-step term.
- Everything else is the Round8 baseline recipe: `jepa_target=teacher` (same-step target, not `teacher_direct`), 2-layer non-residual predictor (65,920 predictor params), `jepa_weight=2.0`, `sigreg_weight=0.1`, total `rolejepa_final` parameters 1,791,872; controls `rolece_final` 1,725,952, `rolece_dense` 1,725,952, `tokenlm` 1,330,304.
- Controls `rolece_final`, `rolece_dense`, `tokenlm` recipes are unchanged from Round8; they receive no latent JEPA loss (latent disabled). All models use the frozen config key values; no architecture/recipe/tuning change after E10 scoring.

## Frozen evaluation: E10
- Split version: `skills_v24_applied_round14_eval_v1`; fresh split seed `20261233`; fresh model seeds **30, 31, 32, 33, 34** (five seeds; 4 models x 5 seeds = **20 runs**).
- E10 manifest: `research/jepa_applied_round14_eval_manifest.json`, file SHA-256 `2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5`, canonical eval SHA-256 `de278479670f17d9c3af8a0b40a3097fd54fd6e1e8f5311467a586044335d75d`.
- E10 prompt hashes: `research/jepa_applied_round14_e10_prompt_hashes.json`, SHA-256 `8451fb126853bc6499e28e3b8d4108dbfd5190c43b4172dfd12a362376448d7d`; 360 arith + 360 date = 720 unique prompts, 1680 arith train + 1680 date train.
- All overlaps with source/augmentation/legacy/E1-E9 = 0 (enforced by the manifest audit); E7 and E10 prompt-hash references are pinned in provenance.
- Deterministic regeneration (`write_e10_manifest`) must be byte-identical; manifest tamper fails closed.
- **E10 is consumed by this round: exactly one attempt. No frozen-eval tuning, no post-hoc seed/recipe changes, no re-scoring.** E10 is marked consumed in the aggregate output and result doc.

## Gates (unchanged from Round8/Round13, fail-closed)
- G0 integrity ok (all 20 runs complete, valid config/params/seed hashes, no missing artifacts).
- G1 no collapse/ceiling: collapse diagnostics and model health criteria as implemented in the frozen aggregate; accuracy ceiling .90 (if a model exceeds .90 on a family, ceiling rule applies as in prior rounds).
- G2 strict per-family: mean accuracy gap of `rolejepa_final` over the best control must be >= .10 on **both** arith and date independently (and the combined rule must also hold); both gates must be true; no cherry-picking one family.
- G3/G4 as implemented in the frozen aggregate (retrieval/extraction/verifier integrity checks retained from Round8).
- G2 is the primary scientific gate: strict per-family PASS requires both family gaps >= .10; otherwise result is NO-GO.

## Run and budget rules
- All 20 runs execute from the frozen bundle on one Lium RTX 4090 pod (`atomzero-jepa14`), fresh `/workspace/jepar14`, driver output in `driver.log`, per-run artifacts in `artifacts/`.
- Resource limit: at most **2.5 pod-hours** and **$0.75** pod spend; pod is destroyed immediately after artifact download and completion.
- Environment pins: `tokenizers==0.23.3`, RTX 4090, CUDA available; check_env must report ok true before launch.
- No network/model change after launch; only code identical to the pinned SHAs above.

## Frozen code SHAs (LF-normalized SHA-256; CRLF -> LF)
- `research/jepa_applied_round14_eval.py`: `842a092624e6ba2914709dfd26324a6b384be44f8ff8fdac752e4a736fb54767`
- `research/jepa_applied_round14_skill_fallback.py`: `a1f2944cb88106cd16b7de301f350832a54e0dcfec0fe65e370779cf25926bff`
- `research/jepa_applied_round14_aggregate.py`: `c9b36ec05c480919218d9fc0120cd67732c1820ee08041a451f9ac8001a5a6e3`
- `research/jepa_applied_round14_eval_manifest.json`: `2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5`
- `research/jepa_applied_round14_e10_prompt_hashes.json`: `8451fb126853bc6499e28e3b8d4108dbfd5190c43b4172dfd12a362376448d7d`
- `tests/test_jepa_applied_round14_contracts.py`: `bf2e8829e1d1cb8fdd7e79ff2dd1050b54a9caa8df99f1ca73b17301a82040b7`

## Preparation verification (before any final run)
- E10 generated deterministically via renamed `jepa_applied_round14_eval.py` (`write_e10_manifest`); manifest and prompt hashes regenerated and pinned above; canonical eval SHA `de278479670f17d9c3af8a0b40a3097fd54fd6e1e8f5311467a586044335d75d`; deterministic checks 0/720 handled, 0/720 route mismatches; all overlaps 0 and internal prompt/id unique.
- Model parameter counts verified through the Round14 wrapper: `rolece_dense` 1,725,952; `rolejepa_final` 1,791,872 (predictor 65,920; 2 layers; residual false; `jepa_target=teacher`); `rolece_final` 1,725,952; `tokenlm` 1,330,304.
- `python -m pytest -q tests/test_jepa_applied_round14_contracts.py` (after freeze): **15 passed in 20.67s**. CPU contract suite covers manifest/prompt hashes, deterministic regeneration, overlap audit, single frozen config diff, parameter counts, hook identity, synthetic aux0 vs Round8 aux1 loss formula, date single-valid-step invariance, seed/aggregate guards, and stale verifier-name AST regression.
- No Round14 training run completed and no Round14/E10 frozen-eval scoring was performed during preparation (all checks are CPU contract tests / manifest verification).
