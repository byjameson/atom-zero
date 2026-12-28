# Pre-registration: Applied Round10 - 3-layer JEPA predictor on fresh E6 eval

Frozen 2026-12-24, before any Round10 training run and before any Round10/E6
scoring of the frozen E6 eval, on branch `research/jepa-applied-round10`
(parent commit `b1d9a7d0`, Applied Round8 PASS; local-only, no push) in temp
worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round10_wt`.

## Motivation and single change vs Round8

Round7 (same-step teacher, E3, seeds 9-11) and Round8 (same-step teacher +
auxiliary non-final same-step JEPA loss weight 1.0, E4, seeds 12-14) were
strict-G2 PASS: Round7 gaps arith +.1278/date +.1278; Round8 gaps arith
+.1398/date +.2527, rolejepa_final .8028/.8870 vs rolece_final .6630/.6343 and
rolece_dense .7222/.6472. Round9 (aux weight 2.0, E5, seeds 15-17) was NO-GO:
strict G2 arith gap collapsed to **+.0435** (date +.2185) while rolece_final
arith rose to .7509 and rolejepa_final was .7944/.8231. Weight 2.0 was rejected;
weight 1.0 remains the validated auxiliary setting.

The remaining weak point is arith seed robustness: rolejepa_final arith sits
around .79-.80 while rolece_final varies .66-.75. This branch keeps the
validated Round8 objective (same-step teacher, aux non-final weight 1.0)
unchanged and makes a single architectural change for `rolejepa_final`: replace
the 2-layer JEPA predictor (`Linear(dim, hidden) -> GELU -> Linear(hidden, dim)`,
65,920 params) with a **3-layer JEPA predictor**
(`Linear(dim, hidden) -> GELU -> Linear(hidden, hidden) -> GELU ->
Linear(hidden, dim)`, 131,712 params). Hypothesis: additional predictor
capacity improves the same-step teacher-latent mapping and the resulting
arith latent representation without altering the proven objective or the
control models. Frozen config key `jepa_predictor_layers=3` is recorded in
every run JSON config and rejected otherwise. Expected params:
`rolece_dense` 1,725,952; `rolejepa_final` **1,857,664** (+65,792);
`rolece_final` 1,725,952; `tokenlm` 1,330,304.

Everything else is frozen identical to Round8: same-step teacher target
(`jepa_target=teacher`, no shift), `jepa_aux_nonfinal_weight=1.0`,
`jepa_weight=2.0`, `sigreg_weight=.1`, `steps=32000`, `dim=128`, heads=4,
layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3 cosine schedule
(warmup=100, min_lr_ratio=.05), weight_decay=.01, grad_clip=1.0, ema_decay=.99,
tied embeddings, train_sampling=all_families, date_sample_fraction=.5,
eval_batch=64; same frozen train-only augmentation manifest bytes
(`f107c02a...`, canonical `992f48fc...`, 10,000 arith + 10,000 date rows,
23,360 total train rows); same model order/gate code; fresh fixed seeds
**18,19,20** (no seed switching or selection; fresh seeds are not 0..17).

## Frozen data, augmentation and fresh E6 eval

- Source files/SHAs unchanged (read-only, raw bytes): arith_train
  `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`,
  date_train `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`,
  skills_v24 manifest `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf`,
  tokenizer `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- Round5 train-only augmentation manifest bytes unchanged:
  `research/jepa_applied_round5_aug_manifest.json` LF-normalized SHA-256
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`
  (canonical `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`);
  rows SHA arith `10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274`,
  date `c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473`;
  10,000 arith + 10,000 date rows, 23,360 total train rows; zero source/dev/
  eval prompt overlap.
- Previous frozen references excluded from E6: legacy Round5 eval
  (`aa30e93c...`/canonical `1d54792e...`), product E1
  (`jepa_applied_round6_e1_prompt_hashes.json` SHA `33adf9df...`, source
  manifest `be057b94...`, canonical `010aa4fb...`), Round6 E2
  (`jepa_applied_round7_e2_prompt_hashes.json` SHA `c841de75...`, source
  manifest `2ef754d7...`, canonical `abef0829...`), Round7 E3
  (`jepa_applied_round8_e3_prompt_hashes.json` SHA `ded231d2...`, source
  manifest `eb084975...`, canonical `96830c67...`), Round8 E4
  (`jepa_applied_round9_e4_prompt_hashes.json` SHA `0107f554...`, source
  manifest `research/jepa_applied_round8_eval_manifest.json` SHA `1932c8ea...`,
  canonical `0d3b9275...`; both helper files included in this branch), and
  **Round9 E5** (`research/jepa_applied_round10_e5_prompt_hashes.json`,
  LF-normalized SHA `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`,
  source manifest `research/jepa_applied_round9_eval_manifest.json` SHA
  `77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054`,
  canonical `a4a8729adb00501d608b33b4965efc33612bcae5b3b8d755ba15356ae8726d38`;
  source manifest included in this branch).
- **Fresh frozen E6 eval** (`research/jepa_applied_round10_eval.py`, manifest
  `research/jepa_applied_round10_eval_manifest.json`, LF line endings): split
  version `skills_v24_applied_round10_eval_v1`, seed `20261229`, name
  `jepa_applied_round10_eval`, 720 rows (360 arith + 360 date, ids
  `applied-round10-eval-{family}-0000...`), same v24 templates a1-a8/d1-d4 and
  train-only Round5 date pool, same template quotas (arith a1 46, a2 48, a3
  46, a4 43, a5 44, a6 44, a7 45, a8 44; date d1 150, d2 152, d3 29, d4 29).
  E6 manifest file SHA-256
  `44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389`,
  canonical eval SHA-256
  `4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608`.
- E6 exclusions: all `skills_v24` source rows (4800), regenerated Round5
  augmentation (20000), legacy Round5 eval, E1, E2, E3, E4 and E5 via pinned
  normalized-prompt-hash references; internal prompt/id overlap 0.
  Deterministic tool/router audit on E6 rows: 720 checked, 0 deterministic
  handled, 0 route mismatches, ok=true. No dev/eval labels used for training/
  augmentation; no frozen-eval tuning; holdout/mix files never opened.

## Frozen file SHAs (LF-normalized SHA-256, CRLF -> LF)

New/copied Round10 files:

- `research/jepa_applied_round10_e5_prompt_hashes.json`
  `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`
- `research/jepa_applied_round10_eval.py`
  `a0c12a528c1acd1773549f3639a3f5888f446200a088e0cc91eeaea13312351d`
- `research/jepa_applied_round10_eval_manifest.json`
  `44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389`
  (canonical eval SHA
  `4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608`)
- `research/jepa_applied_round10_skill_fallback.py`
  `e88a36bb2b5b67be3f9cfbeea3a72ebdd23a5cf310e936662501ae4db11dc6e1`
- `research/jepa_applied_round10_aggregate.py`
  `d161648a9d0eef682bfcc77910414230763d2e44aa047ccde99db8f393314ae2`
- `tests/test_jepa_applied_round10_contracts.py`
  `bf68cca183e0d62e14f9fafbefa6fab31fa5afddd8fbc6fbe8fed20ba0bf713b`
- Copied helper references from the Round9 branch:
  `research/jepa_applied_round9_e4_prompt_hashes.json` SHA
  `0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825`,
  `research/jepa_applied_round9_eval_manifest.json` SHA
  `77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054`.

Unchanged frozen modules/references: the Round8 frozen helper set pinned in
`jepa_applied_round10_eval.py` (Round1/Round5 fallback modules, Round5 aug
manifest, `skill_acquisition_v24.py`, `eval_skill_trace.py`, E1/E2/E3/E4 hash
references and source manifests) plus the new E5 references above.

## Compute transport

All 12 final runs execute uniformly on a Lium RTX 4090 pod (`Pytorch (Cuda +
DinD)`) with `--device cuda` CLI flags; pod setup pins `tokenizers==0.23.3` and
includes `research/skill_v24_router.py`. Artifacts (`run_<model>_s<seed>.json`,
train logs, model/latent files) are copied back to
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round10_artifacts`;
the pod is destroyed immediately after download and `lium ps` verified empty.
The aggregate command then runs locally on the downloaded JSONs. Same frozen
code, config, data, E6 eval and gates; no local partial runs are used.

## Gates G0-G4 and decision rule

- **G0 integrity/leakage:** E6 manifest file/canonical SHAs, source/aug/legacy/
  E1-E5 reference SHAs, split counts/templates, E6 zero overlap with source/
  aug/legacy/E1-E5 and internal uniqueness, deterministic tool audit, per-seed
  teacher-latent SHA equality between `rolece_dense` saved latents and
  `rolejepa_final` loaded latents, config (`steps=32000`, `dim=128`,
  `jepa_target=teacher`, `jepa_aux_nonfinal_weight=1.0`,
  `jepa_predictor_layers=3`, all other frozen config), params (rolejepa_final
  1,857,664), aug provenance, no missing/extra runs, no holdout/mix opened.
  Any mismatch -> NO-GO.
- **G1 dense anchor:** `rolece_dense` exact >= .50 per family and extraction
  >= .95 per family.
- **G2 JEPA-specific gain (strict rule unchanged):**
  `rolejepa_final - rolece_final` exact mean gap >= **.10 on both arith and
  date** (each-family rule only). Combined-only pass is **G2 false / NO-GO**
  even if legacy combined-gap rule is true. Ceiling rule: if `rolece_final`
  family mean >= .90 on a family, G2 is false and outcome is NO-GO/INCONCLUSIVE.
- **G3 vs token LM (unchanged):** `rolejepa_final - tokenlm` >= .10 per family
  OR combined >= .10 with each family >= 0.
- **G4 health (unchanged):** `rolejepa_final` collapse effective_rank >= 3.0,
  energy_fraction >= .05, and extraction >= .95 per family.
- **Outcome:** PASS iff G0-G4 all true; PARTIAL if G0+G1+strict-G2 true but G3
  or G4 fails; NO-GO otherwise. Results recorded honestly regardless; one
  attempt; no frozen-eval tuning; `src/atomzero` untouched; no product wiring,
  capability or ASI claim (product integration remains blocked until a
  separate product-wiring branch + gate).

## Frozen commands

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round10_wt`
(branch `research/jepa-applied-round10`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round10_artifacts`.

Common flags for all 12 runs (seed `s` in 18,19,20; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --jepa-aux-nonfinal-weight 1.0 --jepa-predictor-layers 3 --data-dir data --eval-manifest research/jepa_applied_round10_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round10_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round10_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA same-step teacher target + 3-layer predictor + aux non-final weight 1.0
python research/jepa_applied_round10_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round10_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round10_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round10_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round10_aggregate.py --artifacts <art> --out research/results/jepa_applied_round10_summary.json --data-dir data --manifest research/jepa_applied_round10_eval_manifest.json
```

## Preparation verification (before any final run)

- `python -m py_compile` on eval/skill_fallback/aggregate/contracts: ok.
- `python -m pytest -q tests/test_jepa_applied_round10_contracts.py`:
  **11 passed in 80.40s** (E6 manifest SHAs/counts/quotas/token audit;
  deterministic regeneration byte-identical and zero overlap incl. source/aug/
  legacy/product E1-E5 hash references; manifest tamper rejection; LF-normalized
  helper/reference SHA checks incl. copied E4/E5 references; loss semantics:
  date 1-step loss matches Round7/Round1 on stub, arith 2-step step0 weight 2x /
  step1 weight 1x with unweighted valid-step denominator, padded excluded, no
  shift, `teacher_next` rejected, missing/wrong-dim latents rejected; trainer
  config/choices/params/hooks/augmentation copy incl.
  `jepa_aux_nonfinal_weight=1.0` and `jepa_predictor_layers=3`; rolejepa_final
  predictor is a 5-module Sequential with Linear 128->256->256->256->128,
  131,712 predictor params, rolejepa_final params 1,857,664; rejects
  jepa_predictor_layers=2; strict-G2 aggregate synthetic PASS, combined-only
  NO-GO, G3/G4 PARTIAL behavior; no holdout/mix opened).
- E6 manifest regenerated via `write_e6_manifest`: byte-identical, file SHA
  `44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389`,
  canonical `4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608`;
  deterministic checks 0/720 handled, 0/720 route mismatches; all overlaps 0
  (source/aug/legacy/E1-E5) and internal prompt/id unique.
- No Round10 training run and no Round10/E6 frozen-eval scoring was performed
  in preparation.

## Honest fragility note

Increasing predictor capacity is an untested hypothesis: it could improve the
same-step teacher-latent mapping / arith representation, or it could overfit or
redistribute learning and fail strict G2. Round9 (weight 2.0) failed arith; this
branch returns to the validated Round8 objective and changes only the predictor
architecture. No gate rule is weakened or bundled; one attempt; results
recorded honestly as-is.
