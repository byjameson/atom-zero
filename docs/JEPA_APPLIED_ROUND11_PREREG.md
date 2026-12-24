# Pre-registration: Applied Round11 - residual 2-layer JEPA predictor on fresh E7 eval

Frozen 2026-12-24, before any Round11 training run and before any Round11/E7
scoring of the frozen E7 eval, on branch `research/jepa-applied-round11`
(base commit `2496707b`, Round10 NO-GO; Round8 baseline `b1d9a7d0`; local-only,
no push) in temp worktree
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round11_wt`.

## Motivation and single change vs Round8

Round8 (`docs/JEPA_APPLIED_ROUND8.md`) was a strict-G2 PASS on frozen E4 with
fresh seeds 12,13,14: gaps arith **+.1398**, date **+.2527**; `rolejepa_final`
.8028/.8870 vs `rolece_final` .6630/.6343 and `rolece_dense` .7222/.6472.
Round9 (aux weight 2.0, E5, seeds 15-17) was NO-GO: strict G2 arith gap
collapsed to **+.0435** (date +.2185) while `rolece_final` arith rose to
.7509 and `rolejepa_final` was .7944/.8231. Weight 2.0 was rejected; weight
1.0 remains the validated auxiliary setting.

Round10 (`docs/JEPA_APPLIED_ROUND10.md`; 3-layer JEPA predictor, E6, seeds
18-20) was NO-GO: G0/G1/G3/G4 true, **G2 false** with arith gap **+.0278**
(< .10) and date gap **+.1666** (combined +.0972); `rolejepa_final`
.7491/.8259 vs `rolece_final` .7213/.6593 and `rolece_dense` .7176/.5926.
E6 is consumed and must not be tuned on. The 3-layer capacity change is
reverted.

The arith margin remains fragile: Round7/Round8 pooled per-seed diagnostics
showed a pooled arith mean around +.060 with SD around .087 (Round7 prereg),
and in Round8 only 2 of 3 seeds individually cleared .10 (s12 +.0334,
s13 +.1611, s14 +.2250) even though the seed mean was +.1398; date was robust
(~+.15-.25). Round9/R10 failures on fresh splits reinforced that the arith
gap is the weak point, so Round11 returns to the exact Round8 baseline
(2-layer predictor 65,920 params, aux non-final weight 1.0, same-step teacher
target, `jepa_weight=2.0`, sigreg .1) and makes a single invariant change:
add a **residual connection around the 2-layer JEPA predictor** for
`rolejepa_final` (`jepa_predictor_residual=True`). In teacher mode
`pred_valid = h_valid + model.jepa_predictor(h_valid)` where
`model.jepa_predictor = nn.Sequential(nn.Linear(dim, hidden), nn.GELU(),
nn.Linear(hidden, dim))` (4 torch modules including the Sequential container,
65,920 params). Hypothesis: identity-biased residual mapping improves the
same-step teacher-latent mapping and arith representation without changing
parameter count, the proven objective, or the control models. Frozen config
key `jepa_predictor_residual=True` is recorded in every run JSON; the trainer
rejects missing or false values. Expected params: `rolece_dense` 1,725,952;
`rolejepa_final` **1,791,872** (unchanged vs Round8); `rolece_final`
1,725,952; `tokenlm` 1,330,304. The aux loss formula is unchanged:
`jepa_r11 = (sum_valid m_t + 1.0 * sum_valid_nonfinal m_t) / N_valid_steps`
with `m_t = mean_dim MSE(h_t + predictor(h_t), teacher_latents[i, t])`
(same-step, detached, no shift; padded steps excluded; date 1-step rows have
empty non-final set).

Everything else is frozen identical to Round8: same-step teacher target
(`jepa_target=teacher`, no shift), `jepa_aux_nonfinal_weight=1.0`,
`jepa_weight=2.0`, `sigreg_weight=.1`, `steps=32000`, `dim=128`, heads=4,
layers=2, ff=256, hidden=256, dec_hidden=256, max_seq=128,
max_answer_tokens=12, batch=64, lr=2e-3 cosine schedule (warmup=100,
min_lr_ratio=.05), weight_decay=.01, grad_clip=1.0, ema_decay=.99, tied
embeddings, train_sampling=all_families, date_sample_fraction=.5,
eval_batch=64; same frozen train-only augmentation manifest bytes
(`f107c02a...`, canonical `992f48fc...`, 10,000 arith + 10,000 date rows,
23,360 total train rows); same model order/gate code; fresh fixed seeds
**21,22,23** (no seed switching or selection; fresh seeds are not 0..20).

## Frozen data, augmentation and fresh E7 eval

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
- Previous frozen references excluded from E7: legacy Round5 eval
  (`aa30e93c...`/canonical `1d54792e...`), product E1
  (`jepa_applied_round6_e1_prompt_hashes.json` SHA `33adf9df...`, source
  manifest `be057b94...`, canonical `010aa4fb...`), Round6 E2
  (`jepa_applied_round7_e2_prompt_hashes.json` SHA `c841de75...`, source
  manifest `2ef754d7...`, canonical `abef0829...`), Round7 E3
  (`jepa_applied_round8_e3_prompt_hashes.json` SHA `ded231d2...`, source
  manifest `eb084975...`, canonical `96830c67...`), Round8 E4
  (`jepa_applied_round9_e4_prompt_hashes.json` SHA `0107f554...`, source
  manifest `research/jepa_applied_round8_eval_manifest.json` SHA `1932c8ea...`,
  canonical `0d3b9275...`), Round9 E5
  (`research/jepa_applied_round10_e5_prompt_hashes.json` SHA `3b61b875...`,
  source manifest `research/jepa_applied_round9_eval_manifest.json` SHA
  `77e60057...`, canonical `a4a8729a...`), and **Round10 E6**
  (`research/jepa_applied_round11_e6_prompt_hashes.json`, LF-normalized SHA
  `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`, generated
  from frozen E6 manifest `research/jepa_applied_round10_eval_manifest.json`
  LF-normalized SHA
  `44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389`,
  canonical E6 eval SHA
  `4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608`;
  360 arith + 360 date sorted unique normalized-prompt hashes).
- **Fresh frozen E7 eval** (`research/jepa_applied_round11_eval.py`, manifest
  `research/jepa_applied_round11_eval_manifest.json`, LF line endings): split
  version `skills_v24_applied_round11_eval_v1`, seed `20261230`, name
  `jepa_applied_round11_eval`, 720 rows (360 arith + 360 date, ids
  `applied-round11-eval-{family}-0000...`), same v24 templates a1-a8/d1-d4 and
  train-only Round5 date pool (244 dates), same template quotas (arith a1 46,
  a2 48, a3 46, a4 43, a5 44, a6 44, a7 45, a8 44; date d1 150, d2 152,
  d3 29, d4 29). E7 manifest file SHA-256
  `b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd`,
  canonical eval SHA-256
  `5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f`.
- E7 prompt-hash reference generated from frozen E7 manifest:
  `research/jepa_applied_round11_e7_prompt_hashes.json`, LF-normalized SHA
  `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`
  (source manifest SHA `b9a4578e...`, canonical `5af45c2d...`; 360+360 sorted
  unique hashes).
- E7 exclusions: all `skills_v24` source rows (4800), regenerated Round5
  augmentation (20000), legacy Round5 eval, E1, E2, E3, E4, E5 and E6 via
  pinned normalized-prompt-hash references; internal prompt/id overlap 0.
  Deterministic tool/router audit on E7 rows: 720 checked, 0 deterministic
  handled, 0 route mismatches, ok=true. No dev/eval labels used for training/
  augmentation; no frozen-eval tuning; holdout/mix files never opened.

## Frozen file SHAs (LF-normalized SHA-256, CRLF -> LF)

New Round11 files:

- `research/jepa_applied_round11_e6_prompt_hashes.json`
  `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`
- `research/jepa_applied_round11_e7_prompt_hashes.json`
  `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`
- `research/jepa_applied_round11_eval.py`
  `52f7b7c2393269bf0e649158fa335f9a15254574d5507a41e6975592c3159500`
- `research/jepa_applied_round11_eval_manifest.json`
  `b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd`
  (canonical eval SHA
  `5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f`)
- `research/jepa_applied_round11_skill_fallback.py`
  `b0968b354036bb621c54025593981fd92f31abf8976500e46ae15977bac7a96b`
- `research/jepa_applied_round11_aggregate.py`
  `ecd84329c1ab9f8ceee4fd197447ac9d4f27ac560dbcdd06f80dd678820d9e19`
- `tests/test_jepa_applied_round11_contracts.py`
  `fe95376f80e09a7d9f2e55cc0cdb71c73ff3d34947f6e22bb2cd7567721fa00d`

Unchanged frozen modules/references already present at base `2496707b`:
the Round8/Round10 helper set pinned in `jepa_applied_round11_eval.py`
(Round1/Round5 fallback modules, Round5 aug manifest,
`skill_acquisition_v24.py`, `eval_skill_trace.py`, E1/E2/E3/E4/E5 hash
references and source manifests, plus the new E6 reference and Round10 E6
source manifest above), `research/skill_v24_router.py` (LF-normalized SHA
`b7061894bf15761598120305eab3f97878c622a63205e8a86ea3c4ef26187a5a`), and the
Round10 branch files needed as derivation references. No data files are
modified or staged.

## Compute transport

All 12 final runs execute uniformly on a Lium RTX 4090 pod (`Pytorch (Cuda +
DinD)`) with `--device cuda` CLI flags; pod setup pins `tokenizers==0.23.3` and
includes `research/skill_v24_router.py`. Artifacts (`run_<model>_s<seed>.json`,
train logs, model/latent files) are copied back to
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round11_artifacts`;
the pod is destroyed immediately after download and `lium ps` verified empty.
The aggregate command then runs locally on the downloaded JSONs. Same frozen
code, config, data, E7 eval and gates; no local partial runs are used.

## Gates G0-G4 and decision rule

- **G0 integrity/leakage:** E7 manifest file/canonical SHAs, source/aug/legacy/
  E1-E6 reference SHAs, split counts/templates, E7 zero overlap with source/
  aug/legacy/E1-E6 and internal uniqueness, deterministic tool audit, per-seed
  teacher-latent SHA equality between `rolece_dense` saved latents and
  `rolejepa_final` loaded latents, config (`steps=32000`, `dim=128`,
  `jepa_target=teacher`, `jepa_aux_nonfinal_weight=1.0`,
  `jepa_predictor_residual=True`, all other frozen config), params
  (rolejepa_final 1,791,872), residual predictor present (2-layer, 65,920
  params), aug provenance, exactly 12 expected runs/no extra run JSONs, no
  holdout/mix opened. Any mismatch -> NO-GO.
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

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round11_wt`
(branch `research/jepa-applied-round11`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round11_artifacts`.

Common flags for all 12 runs (seed `s` in 21,22,23; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --jepa-aux-nonfinal-weight 1.0 --jepa-predictor-residual true --data-dir data --eval-manifest research/jepa_applied_round11_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round11_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round11_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA same-step teacher target + residual 2-layer predictor + aux non-final weight 1.0
python research/jepa_applied_round11_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round11_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round11_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round11_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round11_aggregate.py --artifacts <art> --out research/results/jepa_applied_round11_summary.json --data-dir data --manifest research/jepa_applied_round11_eval_manifest.json
```

## Preparation verification (before any final run)

- `python -m py_compile` on eval/skill_fallback/aggregate/contracts: ok.
- First live launch (2026-12-24 15:32, pod `atomzero-jepa11` on
  noble-matrix-49) failed after 7.5 s at the first `rolece_dense` seed21 step
  with `RuntimeError: Round11 requires residual JEPA predictor`: the residual
  marker check in `round11_compute_loss` was applied before the `use_latent`
  path, so non-latent controls (`rolece_dense`/`rolece_final`) were rejected.
  No training step completed, no run JSON/model/eval result was produced and
  E7 was never scored; pod destroyed (~$0.01, `lium ps` empty). Pre-run
  bugfix: require the residual marker only on the latent teacher path
  (`use_latent and mode == "teacher"`), matching the intended single frozen
  change; added regression test
  `test_non_latent_control_loss_does_not_require_residual_marker`. Frozen
  E7 data/manifest/config/change/gates unchanged.
- `python -m pytest -q tests/test_jepa_applied_round11_contracts.py` (after
  pre-run bugfix): **13 passed in 81.28s** (E6/E7 prompt-hash references, E7
  manifest SHAs/counts/quotas/token audit; deterministic regeneration
  byte-identical and zero overlap incl. source/aug/legacy/product E1-E6;
  manifest tamper rejection incl. E6 provenance/audit; LF-normalized
  helper/reference SHA checks incl. copied E6 reference and Round10 E6
  manifest; loss semantics: residual formula exact on stubs with date 1-step,
  arith 2-step step0 weight 2x / step1 weight 1x with unweighted valid-step
  denominator, padded excluded, no shift, `teacher_next` rejected,
  missing/wrong-dim latents rejected, `residual=False`/missing rejected on
  latent teacher path, non-latent controls unaffected; trainer
  config/choices/params/hooks/augmentation copy incl.
  `jepa_predictor_residual=True`; rolejepa_final predictor is a 3-child
  Sequential (4 torch modules including container) Linear 128->256->128,
  65,920 predictor params, rolejepa_final params 1,791,872; strict-G2
  aggregate synthetic PASS, combined-only NO-GO, G3/G4 PARTIAL behavior,
  extra/missing run rejection; no holdout/mix opened).
- E7 manifest regenerated via `write_e7_manifest`: byte-identical, file SHA
  `b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd`,
  canonical `5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f`;
  deterministic checks 0/720 handled, 0/720 route mismatches; all overlaps 0
  (source/aug/legacy/E1-E6) and internal prompt/id unique.
- E6 prompt-hash reference generated from frozen Round10 E6 manifest:
  360 arith + 360 date unique sorted hashes; LF-normalized file SHA
  `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`.
- E7 prompt-hash reference generated from frozen E7 manifest: 360+360 unique
  sorted hashes; LF-normalized file SHA
  `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`.
- Parameter counts via Round11 wrapper: `rolece_dense` 1,725,952;
  `rolejepa_final` 1,791,872; `rolece_final` 1,725,952; `tokenlm` 1,330,304;
  predictor 65,920.
- No Round11 training run completed and no Round11/E7 frozen-eval scoring was
  performed in preparation or during the aborted 15:32 launch (7.5 s failure
  before any completed training step/eval; pod destroyed).

## Honest fragility note

The residual connection is an untested hypothesis: it could improve the
same-step teacher-latent mapping / arith representation, or it could overfit
or redistribute learning and fail strict G2. The arith JEPA gap has a history
of fragility (Round8 only 2/3 seeds individually cleared .10; Round9 and
Round10 failed strict G2 on fresh splits). This branch changes only the
predictor residual wiring (same 2-layer capacity 65,920 params and same
validated Round8 objective); no gate rule is weakened or bundled; one attempt;
results recorded honestly as-is. No product wiring, capability or ASI claim.
