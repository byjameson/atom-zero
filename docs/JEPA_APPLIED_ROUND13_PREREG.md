# JEPA Applied Round13 Prereg (frozen)

Status: FROZEN before any Round13 model training or E9 scoring. Local-only research protocol; default-off; no product path or product claim.

## Base and frozen baseline
- Worktree branch: `research/jepa-applied-round13`
- Base commit: `498d084e0ee289952de3b3ab828d6408b6f43d29` (`498d084e`, Round12 result/closure).
- Frozen baseline: Round8 non-residual baseline, verified commit `b1d9a7d06d7d274049ba5f6cdcef6ff89c27d46b` (`b1d9a7d0`). Round8 reported strict G2 PASS: arith +.1398, date +.2527; G0-G4 true.
- Round12 (single change `jepa_weight` 2.0 -> 3.0) was NO-GO: strict per-family G2 arith gap +.0222 (< .10), date gap +.3333; G0/G1/G3/G4 true; E8 consumed exactly once.
- Baseline predictor/architecture (Round8): 2-layer non-residual JEPA predictor, 65,920 predictor params; total model 1,791,872 params; `jepa_aux_nonfinal_weight=1.0`, `jepa_target=teacher`, `jepa_weight=2.0`, `sigreg_weight=0.1`.

## Single frozen change (one key only)
- Round13 changes only `jepa_target` for `rolejepa_final`: `teacher` -> `teacher_direct` (identity alignment: `pred_t = h_t`; the training-only 2-layer predictor MLP with 65,920 params is removed, so `rolejepa_final` total becomes 1,725,952 params). This must affect `rolejepa_final` latent loss only.
- `jepa_weight` returns to the Round8 baseline 2.0 (Round12's 3.0 was its own single change and is reverted here).
- Everything else remains frozen: `jepa_aux_nonfinal_weight=1.0`, `sigreg_weight=0.1`, dim=128, steps=32000, non-residual (residual absent/false; fail-fast guard rejects residual true; no `jepa_predictor` module is built).
- Controls `rolece_final`, `rolece_dense`, and `tokenlm` recipes are unchanged from Round8; they receive no latent JEPA loss (latent disabled).
- No other configuration, architecture, training, or scoring change is permitted for Round13.

## Fresh E9 split (E9 consumed by scoring)
- Split version: `skills_v24_applied_round13_eval_v1`; split seed `20261232`.
- Exact eval counts: 360 arithmetic + 360 date = 720 examples per family/total; 720 unique IDs and 720 unique prompts; template quotas/generation conventions same as Round12.
- Zero prompt-hash overlap audited against E1-E8 and the legacy Round5 eval split; any overlap or duplicate rejects E9.
- E9 manifest: `research/jepa_applied_round13_eval_manifest.json`; SHA-256 (LF-normalized): `1859c7913243b430605e716832a85f687c0b9309a9969759c1cbc5c8e13d56a6`; canonical eval SHA-256: `f8f0bdc2052a3d0df0a42cea709f734385eaf5369b0d9d981f6ec88bd577b706`.
- E9 prompt hashes: `research/jepa_applied_round13_e9_prompt_hashes.json`; SHA-256 (LF-normalized): `c365ebc31a8aff3cf6b6a92b6b5d059a696d36c87beb78ebae8c2a28ce3043d3`.
- E9 is consumed immediately upon any scoring/aggregation attempt; one attempt only. No tuning, selection, or retraining on E9 is allowed.

## Prompt-hash references (E1-E8)
- E1: `research/jepa_applied_round6_e1_prompt_hashes.json` SHA-256 `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`
- E2: `research/jepa_applied_round7_e2_prompt_hashes.json` SHA-256 `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`
- E3: `research/jepa_applied_round8_e3_prompt_hashes.json` SHA-256 `ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148`
- E4: `research/jepa_applied_round9_e4_prompt_hashes.json` SHA-256 `0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825`
- E5: `research/jepa_applied_round10_e5_prompt_hashes.json` SHA-256 `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`
- E6: `research/jepa_applied_round11_e6_prompt_hashes.json` SHA-256 `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`
- E7: `research/jepa_applied_round11_e7_prompt_hashes.json` SHA-256 `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`
- E8: `research/jepa_applied_round12_e8_prompt_hashes.json` SHA-256 `6189dba639108a1bae795c511acd8806dcbcefba996239086a831d00a63c4799`

## Round13 frozen source and test SHA-256 pins
- `research/jepa_applied_round13_skill_fallback.py`: `2f4c33006de2a30ff122ff983bfddcd11b47fbd0c3f01a221d871374d4f019a9`
- `research/jepa_applied_round13_eval.py`: `8e1302790b098f06c46bb35087ef6f2db11b85c12dd3ff6be5ad5a53103cf94f`
- `research/jepa_applied_round13_aggregate.py`: `0c7eb1db1e9bb1664c0a0eb0d1085890fcb454e980bef2a70bb1f6a7fc86f7ab`
- `tests/test_jepa_applied_round13_contracts.py`: `f2dce7459c57ca0017b95b0ccde683b72ec888d2940a1eb1ae029afbb89e5291`

## Runs, seeds, budget, and gates
- Seeds: 27, 28, 29 (fresh; no Round12 seed reuse). Models: `rolejepa_final`, `rolece_final`, `rolece_dense`, `tokenlm` (4 models x 3 seeds = 12 runs only).
- Budget: 12 runs only; <= 1 pod-hour total; no extra runs, no reruns, no hyperparameter sweep; pin `tokenizers==0.23.3`.
- Primary comparison: `rolejepa_final - rolece_final` exact-rate gap on eval.
- Strict per-family G2: mean(`rolejepa_final - rolece_final`) >= .10 on arithmetic AND separately mean gap >= .10 on date. Both families must pass independently.
- Combined-only G2 passes are recorded but NEVER pass: if either family is below .10, strict G2 FAILS even when combined gap >= .10.
- Ceiling rule: G2 fails if `rolece_final` baseline mean exact rate reaches/exceeds .90 on either family (ceiling .90 triggers fail).
- Any missing run, missing seed, missing/incorrect SHA, manifest mismatch, or hash mismatch fails closed (non-zero/invalid result; no partial pass).
- Research path only, default-off (`main([])` does not run; no product exposure, no product claim).

## Freeze order and closure rule
- This prereg, generator, E9 manifest, prompt-hash files, implementation, and contract tests are committed in a freeze commit before any model training or E9 scoring.
- After scoring, E9 is marked consumed; result must be recorded without retuning. Fail-closed on any missing run/seed/hash.


## Preparation verification (before any final run)

- `python -m py_compile` on eval/skill_fallback/aggregate/contracts: ok.
- First live launch (2026-12-26 01:29:11 UTC, pod `atomzero-jepa13` on
  swift-raven-8e) failed after 2.5 s during the first `rolece_dense` seed27
  manifest verification with `AttributeError: module
  'jepa_applied_round13_eval' has no attribute 'verify_e8_manifest'`: two call
  sites still used the Round12 verifier name
  (`jepa_applied_round13_skill_fallback.py` line 678 and
  `jepa_applied_round13_aggregate.py` line 489); the contract tests did not
  exercise those call paths. No training step completed, no run JSON/model/eval
  result was produced and E9 was never scored or consumed. The pod was kept
  alive for relaunch (not destroyed; $1.90 spent, 7.6 h uptime as of 09:06 UTC).
- Pre-run bugfix: both call sites renamed `verify_e8_manifest` ->
  `verify_e9_manifest`; added regression test
  `test_round13_sources_only_reference_existing_eval_attributes` (AST scan:
  every `r13eval.<attr>` reference in the Round13 sources must exist on the
  eval module; no `verify_e8_manifest` string). Frozen E9
  data/manifest/config/change/gates unchanged.
- `python -m pytest -q tests/test_jepa_applied_round13_contracts.py` (after
  pre-run bugfix): **14 passed in 23.51s**.
- E9 manifest re-verified via `write_e9_manifest`: byte-identical; file SHA
  `1859c7913243b430605e716832a85f687c0b9309a9969759c1cbc5c8e13d56a6`,
  canonical eval SHA
  `f8f0bdc2052a3d0df0a42cea709f734385eaf5369b0d9d981f6ec88bd577b706`;
  deterministic checks 0/720 handled, 0/720 route mismatches; all overlaps 0
  (source/aug/legacy/E1-E8) and internal prompt/id unique.
- Parameter counts via Round13 wrapper: `rolece_dense` 1,725,952;
  `rolejepa_final` 1,725,952; `rolece_final` 1,725,952; `tokenlm` 1,330,304;
  predictor params 0 (no `jepa_predictor` module).
- No Round13 training run completed and no Round13/E9 frozen-eval scoring was
  performed in preparation or during the aborted 01:29 UTC launch (2.5 s
  failure before any completed training step/eval).
