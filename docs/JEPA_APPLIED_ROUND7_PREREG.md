# Pre-registration: Applied Round7 - revert to same-step teacher latent target (`teacher`) on fresh E3 eval

Frozen 2026-12-24, before any Round7 training run and before any Round7/E3
scoring of the frozen E3 eval, on branch `research/jepa-applied-round7`
(parent commit `131d0f45`, Applied Round6 NO-GO; local-only, no push) in temp
worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round7_wt`.

## Motivation and single change vs Round6

Round6 (`docs/JEPA_APPLIED_ROUND6.md`) was a NO-GO on the frozen E2 eval with
seeds 6,7,8: G0, G1, G3 and G4 were true, but strict G2 failed. Family gaps
(`rolejepa_final - rolece_final`) were arith `-0.0139`, date `+0.1870`, combined
`0.0866`; strict G2 required each-family gap `>= .10` on both arith and date,
and the ceiling rule was not triggered. Round6's single change vs Round5 was
`jepa_target=teacher_next`. Because `date` rows are 1-step, `teacher_next` is
identical to `teacher` on date rows; only arith step 0 shifted its target to
step 1 (arith step 1 stays same-step). The Round6 E2 eval is consumed and is
not tuned on further.

**Single frozen change vs Round6:** revert the `rolejepa_final` JEPA target to
the **same-step teacher latent** (`jepa_target=teacher`), the frozen
Round1/Round5 same-step path:

- For every valid step `t` of row `i`, the detached MSE target is
  `teacher_latents[i, t]`; padded steps are excluded from both predictor loss
  and target selection. There is no next-step shifting of any kind.
- `rolejepa_final` is constructed with the frozen Round1 predictor MLP
  (`jepa_target=teacher`); parameter counts are unchanged.
- CE, SIGReg (`sigreg_weight=.1`), JEPA weight (`jepa_weight=2.0`), all other
  models (`rolece_dense`, `rolece_final`, `tokenlm`), and all other
  training/data/eval settings are unchanged from Round6/Round5.

Honest expectation: the date rows are a replication of the same-step target
because Round6's `teacher_next` did not change 1-step date rows; arith step 0
is the only training signal reverted. The strict per-family arith `>= .10`
threshold may be capacity-limited at dim=128/steps=32000, but **no gate-rule
change is bundled**: the Round6 strict G2 rule is kept unchanged and combined
diagnostics are recorded without weakening the decision rule.

Everything else is frozen identical to Round6: `dim=128`, steps=32000,
heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, batch=64, lr=2e-3
cosine schedule (warmup=100, min_lr_ratio=.05), weight_decay=.01,
grad_clip=1.0, ema_decay=.99, tied embeddings, train_sampling=all_families,
date_sample_fraction=.5, eval_batch=64; same frozen data/augmentation; same
model set; **fresh fixed seeds 9,10,11** (no seed switching or selection; fresh
seeds are not 0,1,2, 3,4,5 or 6,7,8). Expected/verified params:
`rolece_dense` 1,725,952; `rolejepa_final` 1,791,872; `rolece_final`
1,725,952; `tokenlm` 1,330,304. Run order per seed: `rolece_dense` ->
`rolejepa_final` -> `rolece_final` -> `tokenlm`.

## Frozen data, augmentation and fresh E3 eval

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
- **Fixed frozen Round6 E2 prompt-hash reference (excluded from E3):**
  `research/jepa_applied_round7_e2_prompt_hashes.json` stores sorted
  normalized-prompt SHA-256 lists for the consumed Round6 E2 eval (360 arith +
  360 date, globally unique), LF-normalized file SHA-256
  `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`; source
  manifest `research/jepa_applied_round6_eval_manifest.json` LF-normalized SHA
  `2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c`,
  canonical E2 eval SHA
  `abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62`.
- **Fresh frozen E3 eval** (`research/jepa_applied_round7_eval.py`,
  manifest `research/jepa_applied_round7_eval_manifest.json`, LF line
  endings): split version `skills_v24_applied_round7_eval_v1`, seed
  `20261226`, name `jepa_applied_round7_eval`, 720 rows (360 arith + 360 date,
  ids `applied-round7-eval-{family}-0000...`), same v24 templates a1-a8/d1-d4
  and train-only Round5 date pool (244 dates, disjoint from holdout dates),
  same template quotas as product E1/Round5/Round6 eval:
  arith a1 46, a2 48, a3 46, a4 43, a5 44, a6 44, a7 45, a8 44; date d1 150,
  d2 152, d3 29, d4 29. E3 manifest file SHA-256
  `eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23`,
  canonical eval SHA-256
  `96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a`.
- E3 exclusions (all verified zero overlap): all `skills_v24` train/dev/eval
  source prompts (4800 rows); regenerated Round5 augmentation (20000 rows,
  pinned above); legacy Round5 frozen eval (manifest LF-normalized SHA-256
  `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`,
  canonical eval SHA-256
  `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`, 720
  rows); product E1 eval prompts via the pinned reference
  `research/jepa_applied_round6_e1_prompt_hashes.json` (LF-normalized SHA-256
  `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`;
  source manifest SHA `be057b9405d70d20c034b2a19d07ce895789476eba8a3e8989ca49b10611a854`,
  E1 canonical `010aa4fb77039cb37cd4ccf7fb5441f53a212d5f3cba757270e6926ea466cbb5`);
  and the frozen Round6 E2 eval prompts via the pinned reference above.
  Internal prompt overlap 0, internal id overlap 0.
  E3 manifest/split_audit records all overlap counts = 0.
- Deterministic tool/router audit on E3 rows: 720 checked, 0 deterministic
  handled, 0 route mismatches, ok=true; token length audit recorded in the
  manifest. No dev/eval labels are used for training/augmentation; no frozen-
  eval tuning. Holdout/mix files (`data/skills_v26/*`, holdout, mix) are
  never opened.

## Frozen file SHAs (LF-normalized SHA-256, CRLF -> LF)

New Round7 files:

- `research/jepa_applied_round7_e2_prompt_hashes.json`
  `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`
- `research/jepa_applied_round7_eval.py`
  `c52aecd07ec4f066db5ccb92be5c95aa24bddd82da86f2d5e8e7462be043d1b3`
- `research/jepa_applied_round7_eval_manifest.json`
  `eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23`
  (canonical eval SHA
  `96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a`)
- `research/jepa_applied_round7_skill_fallback.py`
  `41d16fed212b87540f3bb0f221e0fa616f530625cb4749a375d4f30add920804`
- `research/jepa_applied_round7_aggregate.py`
  `edc714f4bad01cefd165b1ad7172ff4b42c6d0eb7318ded84dfc6d46e02f26cf`
- `tests/test_jepa_applied_round7_contracts.py`
  `82801dbed2aa59eec7a6a1b51c23afe8e977baa2d89ad5f075fc637b12628e94`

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
- `research/jepa_applied_round6_eval_manifest.json` (E2 source manifest)
  `2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c`
- `research/jepa_applied_round6_eval.py`
  `cbf8cc0468a37150addfd9c35795c5a5227cdc83ec3cbb5b42cabeacad0e3c53`
- `research/jepa_applied_round6_skill_fallback.py`
  `83009f5bb36103bdb9e48bbeb5a826e22899af2002a3d909fc0357a6894ca12a`
- `research/jepa_applied_round6_aggregate.py`
  `af3479949c071bac40ad854372aec07d454e56a73c9522518be4ff67eade08eb`
- `research/skill_acquisition_v24.py`
  `8bf274b2c197bc8f5594e2ddea27ab7f6f35b1abd4082dbbf55ff3fcabc48ba6`
- `research/eval_skill_trace.py`
  `e9a12aa33c81628c8707d0175b7d2ea3497814955e9189584c3372b9bc95efd1`

The Round7 eval script pins eight helper/reference files above using
LF-normalized bytes (`raw.replace(b"\r\n", b"\n")`) so SHA checks are portable
across CRLF/LF checkouts: Round1 and Round5 fallback modules, Round5 aug
manifest, `skill_acquisition_v24.py`, `eval_skill_trace.py`, the Round6 E1
prompt-hash reference, the new Round7 E2 prompt-hash reference, and the Round6
E2 eval manifest.

## Compute transport

All 12 final runs execute uniformly on a Lium RTX 4090 pod (`Pytorch (Cuda +
DinD)`) with `--device cuda` CLI flags. Artifacts
(`run_<model>_s<seed>.json`, train logs, model/latent files) are copied back to
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round7_artifacts`;
the pod is destroyed immediately after download and `lium ps` verified empty.
The aggregate command then runs locally on the downloaded JSONs. Same frozen
code, config, data, E3 eval and gates; no local partial runs are used.

## Gates G0-G4 and decision rule

- **G0 integrity/leakage:** E3 manifest file/canonical SHAs, source/aug/legacy/
  E1/E2 reference SHAs, split counts/templates, E3 zero overlap with source/
  aug/legacy/E1/E2 and internal uniqueness, deterministic tool audit, per-seed
  teacher-latent SHA equality between `rolece_dense` saved latents and
  `rolejepa_final` loaded latents, config (`steps=32000`, `dim=128`,
  `jepa_target=teacher`, all other frozen config), params, aug provenance, no
  missing/extra runs, no holdout/mix opened. Any mismatch -> NO-GO.
- **G1 dense anchor:** `rolece_dense` exact >= .50 per family and extraction
  >= .95 per family.
- **G2 JEPA-specific gain (Round7 strict, unchanged from Round6):**
  `rolejepa_final - rolece_final` exact mean gap >= **.10 on both arith and
  date** (each-family rule only). Combined-only pass is **G2 false / NO-GO**
  even if the legacy combined-gap rule is true. Ceiling rule: if
  `rolece_final` family mean >= .90 on a family, G2 is false and outcome is
  NO-GO/INCONCLUSIVE. Underlying flags (`each_family_rule`, `combined_rule`,
  `ceiling_triggered`) and `round7_strict`, plus combined diagnostics, are
  recorded in the aggregate output.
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

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round7_wt`
(branch `research/jepa-applied-round7`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round7_artifacts`.

Common flags for all 12 runs (seed `s` in 9,10,11; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round7_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round7_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round7_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA same-step teacher target
python research/jepa_applied_round7_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round7_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round7_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round7_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round7_aggregate.py --artifacts <art> --out research/results/jepa_applied_round7_summary.json --data-dir data --manifest research/jepa_applied_round7_eval_manifest.json
```

## Preparation verification (before any final run)

- `python -m py_compile` on eval/trainer/aggregate/contracts: ok.
- `python -m pytest -q tests/test_jepa_applied_round7_contracts.py`:
  **10 passed in 58.18s** (E3 manifest SHAs/counts/quotas/token audit;
  deterministic regeneration byte-identical and zero overlap incl source/aug/
  legacy/product E1/E2 hash references; manifest tamper rejection; LF-
  normalized helper/reference SHA checks; same-step teacher target semantics
  with multi-step rows, padded-step exclusion and no next-step shift; trainer
  config/choices/params/hooks/augmentation copy; strict-G2 aggregate synthetic
  PASS, combined-only NO-GO, G3/G4 PARTIAL behavior; no holdout/mix opened).
- E3 manifest regenerated via `write_e3_manifest` after freezing constants:
  byte-identical, file SHA `eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23`,
  canonical `96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a`;
  deterministic checks 0/720 handled, 0/720 route mismatches; all overlap
  audits 0 (source/aug/legacy/E1/E2) and internal prompt/id unique.
- E2 prompt-hash reference generated from the frozen Round6 E2 manifest:
  360 arith + 360 date unique sorted hashes; LF-normalized file SHA
  `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`.
- Parameter counts via Round7 wrapper: `rolece_dense` 1,725,952;
  `rolejepa_final` 1,791,872; `rolece_final` 1,725,952; `tokenlm` 1,330,304.
- No Round7 training run and no Round7/E3 frozen-eval scoring was performed
  in preparation.
