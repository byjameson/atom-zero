# Pre-registration: Applied Round6 - next-step teacher latent target (`teacher_next`) on fresh E2 eval

Frozen 2026-12-24, before any Round6 training run and before any Round6/E2
scoring of the frozen E2 eval, on branch `research/jepa-applied-round6`
(base commit `d000d4f6`, Applied Round5 PASS; local-only, no push) in temp
worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round6_wt`.

## Motivation and single change vs Round5

Round5 (`docs/JEPA_APPLIED_ROUND5.md`) passed G0-G4 on the frozen Round1 eval
with seeds 0,1,2 and steps=32000: dense `.7241/.7231`, `rolejepa_final`
`.8009/.8843`, `rolece_final` `.7334/.7444`. G2, however, passed only through
the combined-gap rule (combined gap `.1037` >= .10, each family gap >= -.02):
the arith family gap `.0675` was below .10 while date gap was `.1399`. That
makes the same-step teacher target's JEPA-specific gain the weak/bottleneck
signal for a follow-up.

**Single frozen change vs Round5:** change the `rolejepa_final` JEPA target
from the same-step teacher latent (`jepa_target=teacher`) to the **next-step
teacher latent** (`jepa_target=teacher_next`):

- For valid step `t` of row `i` with length `L_i`, the detached MSE target is
  `teacher_latents[i, min(t + 1, L_i - 1)]`.
- Non-final steps therefore predict the next step's dense-teacher latent; the
  final step uses its same-step latent; padded steps are excluded from both
  predictor loss and target selection. Thus 1-step `date` rows are unchanged
  (same-step target), while 2-step `arith` rows shift step 0 to step 1 and
  step 1 stays same-step.
- `rolejepa_final` is still constructed with the frozen Round1 predictor MLP
  (`jepa_target=teacher` construction, then `jepa_target_mode="teacher_next"`
  in the Round6 wrapper), so parameter counts are unchanged.
- CE, SIGReg (`sigreg_weight=.1`), JEPA weight (`jepa_weight=2.0`), all other
  models (`rolece_dense`, `rolece_final`, `tokenlm`), and all other
  training/data/eval settings are unchanged.

Everything else is frozen identical to Round5: `dim=128`, steps=32000,
heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3
cosine schedule (warmup=100, min_lr_ratio=.05), weight_decay=.01,
grad_clip=1.0, ema_decay=.99, tied embeddings, train_sampling=all_families,
date_sample_fraction=.5, eval_batch=64; same frozen data/augmentation; same
model set; **fresh fixed seeds 6,7,8** (no seed switching or selection; fresh
seeds are not 0,1,2 or product seeds 3,4,5). Expected/verified params:
`rolece_dense` 1,725,952; `rolejepa_final` 1,791,872; `rolece_final`
1,725,952; `tokenlm` 1,330,304. Run order per seed: `rolece_dense` ->
`rolejepa_final` -> `rolece_final` -> `tokenlm`.

## Frozen data, augmentation and fresh E2 eval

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
- **Fresh frozen E2 eval** (`research/jepa_applied_round6_eval.py`,
  manifest `research/jepa_applied_round6_eval_manifest.json`, LF line
  endings): split version `skills_v24_applied_round6_eval_v1`, seed
  `20261225`, name `jepa_applied_round6_eval`, 720 rows (360 arith + 360 date,
  ids `applied-round6-eval-{family}-0000...`), same v24 templates a1-a8/d1-d4
  and train-only Round5 date pool (244 dates, disjoint from holdout dates),
  same template quotas as product E1/Round5 eval:
  arith a1 46, a2 48, a3 46, a4 43, a5 44, a6 44, a7 45, a8 44; date d1 150,
  d2 152, d3 29, d4 29. E2 manifest file SHA-256
  `2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c`,
  canonical eval SHA-256
  `abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62`.
- E2 exclusions (all verified zero overlap): all `skills_v24` train/dev/eval
  source prompts (4800 rows); regenerated Round5 augmentation (20000 rows,
  pinned above); legacy Round5 frozen eval (manifest LF-normalized SHA-256
  `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`,
  canonical eval SHA-256
  `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`, 720
  rows); and product E1 eval prompts via the already-created pinned reference
  `research/jepa_applied_round6_e1_prompt_hashes.json` (LF-normalized SHA-256
  `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`;
  source manifest SHA `be057b9405d70d20c034b2a19d07ce895789476eba8a3e8989ca49b10611a854`,
  E1 canonical `010aa4fb77039cb37cd4ccf7fb5441f53a212d5f3cba757270e6926ea466cbb5`).
  Internal prompt overlap 0, internal id overlap 0.
  E2 manifest/split_audit records all overlap counts = 0.
- Deterministic tool/router audit on E2 rows: 720 checked, 0 deterministic
  handled, 0 route mismatches, ok=true; token length audit recorded in the
  manifest. No dev/eval labels are used for training/augmentation; no frozen-
  eval tuning. Holdout/mix files (`data/skills_v26/*`, holdout, mix) are
  never opened.

## Frozen file SHAs (LF-normalized SHA-256, CRLF -> LF)

New Round6 files:

- `research/jepa_applied_round6_eval.py`
  `cbf8cc0468a37150addfd9c35795c5a5227cdc83ec3cbb5b42cabeacad0e3c53`
- `research/jepa_applied_round6_eval_manifest.json`
  `2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c`
  (canonical eval SHA
  `abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62`)
- `research/jepa_applied_round6_skill_fallback.py`
  `83009f5bb36103bdb9e48bbeb5a826e22899af2002a3d909fc0357a6894ca12a`
- `research/jepa_applied_round6_aggregate.py`
  `af3479949c071bac40ad854372aec07d454e56a73c9522518be4ff67eade08eb`
- `tests/test_jepa_applied_round6_contracts.py`
  `f35a95514c5ff0b771650fd916228990cb40e7744ea5b6e1676abb366e7d2784`

Unchanged frozen modules/references (LF-normalized):

- `research/jepa_applied_round1_skill_fallback.py`
  `7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6`
- `research/jepa_applied_round2_skill_fallback.py`
  `7227ea1859a9f741103e2246b92d7d6ba1b8ed3b73e268ea6a36e73ca0581e2a`
- `research/jepa_applied_round2_aggregate.py`
  `6058b9d595c5b5f708a69856306184c91044c8a3841fbbeaf3178e78aff06792`
- `research/jepa_applied_round3_skill_fallback.py`
  `33ca4951613e551ac0172d06d54b7a28a1e3c9037f31498c4e1c26f7591a3de4`
- `research/jepa_applied_round3_aggregate.py`
  `4ddb90bf0982d42ad0a335160d505cde5dbb35550c8780820657fa757375977e`
- `research/jepa_applied_round4_skill_fallback.py`
  `fcd64eaf99e3b963f3bea0cfb6dd657e95d737269725d2607f2898e1f469198f`
- `research/jepa_applied_round4_aggregate.py`
  `ece1d6c61c1a654a59cac01b45f074a06cc65f526e22b71c2c3539dfb2acf6a0`
- `research/jepa_applied_round5_skill_fallback.py`
  `74f70fe75e714278bed5b3d24e03db4cfa5fe058d2e537dedb545f96cc0ab0b0`
- `research/jepa_applied_round5_aggregate.py`
  `111f518205da9af0f8c5071d1732670db29766f51c4bc8a9249d4411618578bb`
- `research/jepa_applied_round5_aug_manifest.json`
  `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`
- `research/jepa_applied_round1_eval_manifest.json` (legacy Round5 eval)
  `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`
- `research/jepa_applied_round6_e1_prompt_hashes.json`
  `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`
- `research/skill_acquisition_v24.py`
  `8bf274b2c197bc8f5594e2ddea27ab7f6f35b1abd4082dbbf55ff3fcabc48ba6`
- `research/eval_skill_trace.py`
  `e9a12aa33c81628c8707d0175b7d2ea3497814955e9189584c3372b9bc95efd1`

The Round6 eval script pins the six helper/reference files above using
LF-normalized bytes (`raw.replace(b"\r\n", b"\n")`) so SHA checks are portable
across CRLF/LF checkouts.

## Compute transport

All 12 final runs execute uniformly on a Lium RTX 4090 pod (`Pytorch (Cuda +
DinD)`) with `--device cuda` CLI flags. Artifacts
(`run_<model>_s<seed>.json`, train logs, model/latent files) are copied back to
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round6_artifacts`;
the pod is destroyed immediately after download and `lium ps` verified empty.
The aggregate command then runs locally on the downloaded JSONs. Same frozen
code, config, data, E2 eval and gates; no local partial runs are used.

## Gates G0-G4 and decision rule

- **G0 integrity/leakage:** E2 manifest file/canonical SHAs, source/aug/legacy/
  E1 reference SHAs, split counts/templates, E2 zero overlap with source/aug/
  legacy/E1 and internal uniqueness, deterministic tool audit, per-seed
  teacher-latent SHA equality between `rolece_dense` saved latents and
  `rolejepa_final` loaded latents, config (`steps=32000`, `dim=128`,
  `jepa_target=teacher_next`, all other frozen config), params, aug
  provenance, no missing/extra runs, no holdout/mix opened. Any mismatch ->
  NO-GO.
- **G1 dense anchor:** `rolece_dense` exact >= .50 per family and extraction
  >= .95 per family.
- **G2 JEPA-specific gain (Round6 strict):** `rolejepa_final - rolece_final`
  exact mean gap >= **.10 on both arith and date** (each-family rule only).
  Combined-only pass (e.g. Round5's .0675 arith / .1399 date / .1037 combined)
  is **G2 false / NO-GO** even if the legacy combined-gap rule is true.
  Ceiling rule: if `rolece_final` family mean >= .90 on a family, G2 is false
  and outcome is NO-GO/INCONCLUSIVE. Underlying flags (`each_family_rule`,
  `combined_rule`, `ceiling_triggered`) and `round6_strict` are recorded in
  the aggregate output.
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

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round6_wt`
(branch `research/jepa-applied-round6`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round6_artifacts`.

Common flags for all 12 runs (seed `s` in 6,7,8; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher_next --data-dir data --eval-manifest research/jepa_applied_round6_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round6_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round6_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA next-step teacher target
python research/jepa_applied_round6_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round6_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round6_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round6_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round6_aggregate.py --artifacts <art> --out research/results/jepa_applied_round6_summary.json --data-dir data --manifest research/jepa_applied_round6_eval_manifest.json
```

## Preparation verification (before any final run)

- `python -m py_compile` on eval/trainer/aggregate/contracts: ok.
- `python -m pytest -q tests/test_jepa_applied_round6_contracts.py`:
  **10 passed in 70.13s (0:01:10)** (E2 manifest SHAs/counts/quotas/token
  audit; deterministic regeneration byte-identical and zero overlap incl.
  product E1 hash reference; manifest tamper rejection; LF-normalized helper
  SHA checks; next-step target shift/last-step/padding semantics; trainer
  config/choices/params/hooks/augmentation copy; strict-G2 aggregate synthetic
  PASS, combined-only NO-GO, G3/G4 PARTIAL behavior; no holdout/mix opened).
- E2 manifest regenerated via `write_e2_manifest` after freezing constants:
  byte-identical, file SHA `2ef754d7...`, canonical
  `abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62`;
  deterministic checks 0/720 handled, 0/720 route mismatches.
- Parameter counts via Round6 wrapper: `rolece_dense` 1,725,952;
  `rolejepa_final` 1,791,872; `rolece_final` 1,725,952; `tokenlm` 1,330,304.
- No Round6 training run and no Round6/E2 frozen-eval scoring was performed
  in preparation.
