# JEPA Applied Round12 Prereg (frozen)

Status: FROZEN before any Round12 model training or E8 scoring. Local-only research protocol; default-off; no product path or product claim.

## Base and frozen baseline
- Worktree branch: `research/jepa-applied-round12`
- Base commit: `c8f9fbd558f7e352283fa296976b7999f8450fed` (`c8f9fbd5`, Round11 result/closure).
- Frozen baseline: Round8 non-residual baseline, verified commit `b1d9a7d06d7d274049ba5f6cdcef6ff89c27d46b` (`b1d9a7d0`). Round8 reported strict G2 PASS: arith +.1398, date +.2527; G0-G4 true.
- Baseline predictor/architecture: 2-layer non-residual JEPA predictor, 65,920 predictor params; total model 1,791,872 params; `jepa_aux_nonfinal_weight=1.0`, `jepa_target=teacher`, `jepa_weight=2.0`, `sigreg_weight=0.1`.

## Single frozen change (one key only)
- Round12 changes only `jepa_weight`: 2.0 -> 3.0 for `rolejepa_final`. This must affect `rolejepa_final` latent loss only.
- Everything else remains frozen: 2-layer 65,920-param predictor, total 1,791,872 params, `jepa_aux_nonfinal_weight=1.0`, `jepa_target=teacher`, `sigreg_weight=0.1`, non-residual predictor (residual absent/false; fail-fast guard rejects residual true).
- Controls `rolece_final`, `rolece_dense`, and `tokenlm` recipes are unchanged from Round8; they receive no latent JEPA loss (latent disabled).
- No other configuration, architecture, training, or scoring change is permitted for Round12.

## Fresh E8 split (E8 consumed by scoring)
- Split version: `skills_v24_applied_round12_eval_v1`; split seed `20261231`.
- Exact eval counts: 360 arithmetic + 360 date = 720 examples per family/total; 720 unique IDs and 720 unique prompts; template quotas/generation conventions same as Round11.
- Zero prompt-hash overlap audited against E1-E7 and the legacy Round5 eval split; any overlap or duplicate rejects E8.
- E8 manifest: `research/jepa_applied_round12_eval_manifest.json`; SHA-256 (LF-normalized): `41181551be8c4fb6eaeb6e600481c2dc15319c2c28ddf0a7142becdcbe91fc3c`; canonical eval SHA-256: `4654778024b825574429c178d6fb9dd172595d3920dab8ac585f5f6efd5180ea`.
- E8 prompt hashes: `research/jepa_applied_round12_e8_prompt_hashes.json`; SHA-256 (LF-normalized): `6189dba639108a1bae795c511acd8806dcbcefba996239086a831d00a63c4799`.
- E8 is consumed immediately upon any scoring/aggregation attempt; one attempt only. No tuning, selection, or retraining on E8 is allowed.

## Prompt-hash references (E1-E7)
- E1: `research/jepa_applied_round6_e1_prompt_hashes.json` SHA-256 `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`
- E2: `research/jepa_applied_round7_e2_prompt_hashes.json` SHA-256 `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`
- E3: `research/jepa_applied_round8_e3_prompt_hashes.json` SHA-256 `ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148`
- E4: `research/jepa_applied_round9_e4_prompt_hashes.json` SHA-256 `0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825`
- E5: `research/jepa_applied_round10_e5_prompt_hashes.json` SHA-256 `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`
- E6: `research/jepa_applied_round11_e6_prompt_hashes.json` SHA-256 `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`
- E7: `research/jepa_applied_round11_e7_prompt_hashes.json` SHA-256 `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`

## Round12 frozen source and test SHA-256 pins
- `research/jepa_applied_round12_skill_fallback.py`: `5eeccd59e550fec489a23ffd539c722865b3f24507fd5124b5a9155d9df80991`
- `research/jepa_applied_round12_eval.py`: `e1f54c831bdee1e3bc9dc240b202af5f7f6493d82219d879f2212a8f1e5b9025`
- `research/jepa_applied_round12_aggregate.py`: `cd4a11220be17923206cc202704b98bc1532c626d4ef5a9bcb2e04724f9f16c2`
- `tests/test_jepa_applied_round12_contracts.py`: `6c9dc4504886fb8bcec7e23e5b1e9366854c67ea0ee40486123689d0a9ebb2d9`

## Runs, seeds, budget, and gates
- Seeds: 24, 25, 26 (fresh; no Round11 seed reuse). Models: `rolejepa_final`, `rolece_final`, `rolece_dense`, `tokenlm` (4 models x 3 seeds = 12 runs only).
- Budget: 12 runs only; <= 1 pod-hour total; no extra runs, no reruns, no hyperparameter sweep; pin `tokenizers==0.23.3`.
- Primary comparison: `rolejepa_final - rolece_final` exact-rate gap on eval.
- Strict per-family G2: mean(`rolejepa_final - rolece_final`) >= .10 on arithmetic AND separately mean gap >= .10 on date. Both families must pass independently.
- Combined-only G2 passes are recorded but NEVER pass: if either family is below .10, strict G2 FAILS even when combined gap >= .10.
- Ceiling rule: G2 fails if `rolece_final` baseline mean exact rate reaches/exceeds .90 on either family (ceiling .90 triggers fail).
- Any missing run, missing seed, missing/incorrect SHA, manifest mismatch, or hash mismatch fails closed (non-zero/invalid result; no partial pass).
- Research path only, default-off (`main([])` does not run; no product exposure, no product claim).

## Freeze order and closure rule
- This prereg, generator, E8 manifest, prompt-hash files, implementation, and contract tests are committed in a freeze commit before any model training or E8 scoring.
- After scoring, E8 is marked consumed; result must be recorded without retuning. Fail-closed on any missing run/seed/hash.
