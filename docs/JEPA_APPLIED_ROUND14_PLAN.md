# JEPA Applied Round14 PLAN (not frozen)

Status: PLAN ONLY - draft for freeze. Local-only research protocol; default-off;
no product path or product claim.

## Strategic answer first: should Atom Zero keep using JEPA?

Yes - the applied evidence says JEPA is already the strongest training recipe in
the Atom Zero lineup, and the problem is not "JEPA vs no JEPA" but a noisy
strict per-family arithmetic threshold. Pooled over all 21 applied seed-runs
(Rounds 7-13, E3-E9, fresh splits each round):

- arithmetic exact: `rolejepa_final` mean .7825 (sd .0462), `rolece_dense`
  teacher anchor .7030 (sd .0435), `rolece_final` matched control .7135
  (sd .0593).
- date exact: `rolejepa_final` .8577 (sd .0635), `rolece_dense` .6854
  (sd .0795), `rolece_final` .6718 (sd .0835).
- paired `rolejepa_final - rolece_final` gap: arithmetic mean +.0690
  (sd .0771), date mean +.1858 (sd .1122).
- `rolejepa_final - rolece_dense` gap: arithmetic mean +.0795 (sd .0404),
  date mean +.1722 (sd .1015).

So the JEPA latent objective already beats the dense CE teacher anchor on both
families, on average, across seven fresh eval splits. The only strict-G2 PASSes
in applied history came from the minimal non-residual recipe family: Round7
(exact same-step teacher + 2-layer predictor, aux weight 0.0, gaps
arith +.1278 / date +.1278) and Round8 (same plus aux non-final weight 1.0,
arith +.1398 / date +.2527). Every later attempt to add latent pressure,
capacity, residual structure, remove the predictor, or change the target failed
strict G2 on arithmetic (Rounds 9-13).

The better plan is therefore not another pressure/capacity knob and not
abandoning JEPA. It is a clean fresh-split replication of the minimal winning
recipe (Round7 recipe: Round8 baseline with the auxiliary non-final weight
turned off), with a protocol precision fix: 5 fresh seeds instead of 3 because
the measured 3-seed confidence interval is wider than the .10 gate itself.
If that replication fails, the pooled evidence says the minimal JEPA
arithmetic margin is truly ~.07 and the next round must change the mechanism
(structural / loss formulation), not tweak a scalar.

## Base and frozen references

- Worktree branch: `research/jepa-applied-round14`
- Base commit: `5f659d4fd386324d15cb9c8260b3d6df0e1956f1` (`5f659d4f`,
  Round13 result/closure). Round14 is created from this closure commit; all
  Round13 artifacts, E9 data, and the consumed E9 eval stay untouched.
- Frozen baseline recipe: Round8 non-residual baseline, verified commit
  `b1d9a7d06d7d274049ba5f6cdcef6ff89c27d46b` (`b1d9a7d0`): same-step teacher
  target (`jepa_target=teacher`), 2-layer non-residual JEPA predictor
  (65,920 params; total `rolejepa_final` 1,791,872 params), `jepa_weight=2.0`,
  `sigreg_weight=0.1`, `jepa_aux_nonfinal_weight=1.0`.
- Round13 result: NO-GO on fresh E9 (consumed once): strict G2 arith gap
  +.0842 (< .10), date gap +.0556 (< .10); G0/G1/G3/G4 true; summary
  `research/results/jepa_applied_round13_summary.json`; result doc
  `docs/JEPA_APPLIED_ROUND13.md`.

## Prior applied results (all on fresh, consumed evals)

| Round | Single change vs Round8 baseline | Eval | Seeds | Arith gap | Date gap | Outcome |
|-------|----------------------------------|------|-------|-----------|----------|---------|
| 6 | JEPA objective introduction | E1 | - | -.0139 | +.1870 | NO-GO |
| 7 | aux non-final weight 0 (no aux term) | E3 | 9-11 | +.1278 | +.1278 | PASS |
| 8 | aux non-final weight 1.0 | E4 | 12-14 | +.1398 | +.2527 | PASS |
| 9 | aux non-final weight 2.0 | E5 | 15-17 | +.0435 | +.2185 | NO-GO |
| 10 | 3-layer predictor | E6 | 18-20 | +.0278 | +.1667 | NO-GO |
| 11 | residual 2-layer predictor | E7 | 21-23 | +.0379 | +.1463 | NO-GO |
| 12 | jepa_weight 3.0 | E8 | 24-26 | +.0222 | +.3333 | NO-GO |
| 13 | teacher_direct (predictor removed) | E9 | 27-29 | +.0842 | +.0556 | NO-GO |

All listed gaps are mean `rolejepa_final - rolece_final` exact-rate gaps;
strict G2 requires both families >= .10.

## Measurement audit and why 5 seeds this round

Using all 21 seed-runs from Rounds 7-13 (3 seeds per round):

- The per-seed paired arithmetic gap has sd .0771. A 3-seed mean has a 95%
  confidence half-width of .0872 - almost the entire .10 gate. Only 5 of 21
  individual seed-runs reached +.10, and seed gaps ranged from -.0583 to
  +.2250 (Round13 seed28 was -.0583 while seed27 was +.2250).
- The per-seed paired date gap has sd .1122; 3-seed 95% half-width .1269.
- With 5 seeds those half-widths shrink to .0675 (arithmetic) and .0983
  (date). This does not guarantee more PASSes; it makes the verdict less
  likely to flip on one seed draw, in either direction. A recipe whose true
  arithmetic margin is .07 SHOULD honestly fail the .10 gate with 5 seeds
  rather than passing by luck with 3.

Protocol precision decision (not a recipe change): Round14 uses 5 fresh seeds
(10 more runs than the recent 12-run budget). Gate thresholds, strict
per-family rule, ceiling rule, and arm definitions are unchanged. All 5 seeds
enter the mean; no seed may be dropped, added, or selected after seeing any
partial result. No mid-round aggregate/peeking at E10 before all 20 runs
complete.

## Single frozen change (one recipe key only)

Round14 changes only `jepa_aux_nonfinal_weight` for `rolejepa_final`:
`1.0` -> `0.0` on the validated Round8 baseline recipe.

- This exactly recovers the Round7 objective: same-step teacher target,
  2-layer non-residual predictor, base `jepa_weight=2.0`, `sigreg_weight=0.1`,
  and `jepa_aux_nonfinal_weight=0.0` so the auxiliary term contributes zero.
  For valid steps `t` of row `i` with per-step MSE
  `m_t = mean over latent dim of MSE(predictor(h_t), teacher_latents[i, t])`:

```
jepa_r14 = (sum_valid m_t + 0.0 * sum_valid_nonfinal m_t) / N_valid_steps
         = sum_valid m_t / N_valid_steps
```

  Date rows (1 valid step) are unaffected by the change; 2-step arith rows
  lose the extra step-0 MSE term that Round8 added. Underlying per-step MSE
  formula, same-step (no shift) teacher target, detach, and valid-step
  masking are unchanged.
- Restored Round8 components relative to Round13's codebase: `jepa_target`
  returns to `teacher` (same-step teacher latent target, not identity) and
  the training-only 2-layer non-residual predictor MLP
  (`Linear(128, 256) -> GELU -> Linear(256, 128)`, 65,920 params) is restored,
  so `rolejepa_final` total params = 1,791,872. `jepa_weight` returns to the
  baseline 2.0 (Round12's 3.0 was its own single change and is reverted).
- Everything else remains frozen as in Round8: `sigreg_weight=0.1`,
  `jepa_aux_nonfinal_weight` is the only changed key, dim=128, steps=32000,
  non-residual, same architecture/training/eval pipeline. Controls
  `rolece_final`, `rolece_dense`, and `tokenlm` recipes are unchanged from
  Round8; they receive no latent JEPA loss (latent disabled).
- No other configuration, architecture, training, or scoring change is
  permitted for Round14. Because Round14 reconstructs the Round8 objective on
  the Round13 harness, the implementation must prove equivalence by tests:
  (a) config has `jepa_target=teacher`, `jepa_aux_nonfinal_weight=0.0`,
  `jepa_weight=2.0`; (b) `rolejepa_final` params 1,791,872 and predictor
  params 65,920; (c) with aux weight 0.0 the loss equals the Round7-style
  base MSE formula (no non-final double count) on a synthetic batch, and with
  aux weight 1.0 it equals the Round8 formula (sanity check of the restored
  path); (d) date single-valid-step loss is invariant to the aux weight.

## Rejected alternatives (and why)

- Keep aux weight 1.0 (replicate Round8 recipe): Round8 already passed on E4;
  re-running the identical recipe would test split robustness, not the
  aux-axis hypothesis. Round9 (aux 2.0) failed arith; the untested inverse
  direction (aux 0.0) has a direct Round7 PASS and is the cleaner falsifiable
  replication.
- `jepa_weight` 2.0 -> 1.0: untested direction; lowering could weaken both
  family gains, and Round12 showed the weight axis is sensitive but no prior
  PASS anchors 1.0.
- Teacher_direct + aux 0.0: two changes vs Round8 (target + aux) with no
  prior PASS for the combination; R13 showed teacher_direct loses date margin
  (+.0556).
- 3-layer / residual predictor / aux 2.0 / weight 3.0 / teacher_direct:
  already tried and rejected on fresh evals; retrying them would reuse the
  same hypotheses without new evidence.
- Changing the G2 threshold or control arm: moving goalposts; thresholds and
  control stay exactly as preregistered.

## Fresh E10 split (E10 consumed by scoring)

- Split version: `skills_v24_applied_round14_eval_v1`; split seed `20261233`.
- Exact eval counts: 360 arithmetic + 360 date = 720 examples per
  family/total; 720 unique IDs and 720 unique prompts; template quotas and
  generation conventions same as Round13 (`skills_v24` templates a1-a8,
  d1-d4).
- Zero prompt-hash overlap audited against E1-E9, the legacy Round5 eval
  split, skills_v24 source rows, and augmented rows; any overlap or duplicate
  rejects E10.
- E10 manifest: `research/jepa_applied_round14_eval_manifest.json`; E10
  prompt hashes: `research/jepa_applied_round14_e10_prompt_hashes.json`.
  Their SHA-256 pins (LF-normalized file SHA, canonical eval SHA, prompt-hash
  SHA) are generated and frozen during freeze, exactly as Round13 did.
- E10 is consumed immediately upon any scoring/aggregation attempt; one
  attempt only. No tuning, selection, or retraining on E10 is allowed.

## Prompt-hash references (E1-E9, frozen prior evals)

- E1: `research/jepa_applied_round6_e1_prompt_hashes.json` SHA-256 `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`
- E2: `research/jepa_applied_round7_e2_prompt_hashes.json` SHA-256 `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`
- E3: `research/jepa_applied_round8_e3_prompt_hashes.json` SHA-256 `ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148`
- E4: `research/jepa_applied_round9_e4_prompt_hashes.json` SHA-256 `0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825`
- E5: `research/jepa_applied_round10_e5_prompt_hashes.json` SHA-256 `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`
- E6: `research/jepa_applied_round11_e6_prompt_hashes.json` SHA-256 `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`
- E7: `research/jepa_applied_round11_e7_prompt_hashes.json` SHA-256 `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`
- E8: `research/jepa_applied_round12_e8_prompt_hashes.json` SHA-256 `6189dba639108a1bae795c511acd8806dcbcefba996239086a831d00a63c4799`
- E9: `research/jepa_applied_round13_e9_prompt_hashes.json` SHA-256 `c365ebc31a8aff3cf6b6a92b6b5d059a696d36c87beb78ebae8c2a28ce3043d3`

## Arms, parameters, and seeds

- Models (all 4, no latent loss for controls): `rolece_dense` 1,725,952
  params; `rolejepa_final` 1,791,872 params (2-layer predictor 65,920);
  `rolece_final` 1,725,952 params; `tokenlm` 1,330,304 params.
- Fresh seeds: 30, 31, 32, 33, 34 (no reuse of Round7-13 seeds). 4 models x
  5 seeds = 20 runs only. Per seed run order: `rolece_dense` (also saves
  teacher latents), `rolejepa_final`, `rolece_final`, `tokenlm`.
- Training config (identical to Round8 unless noted): steps=32000, dim=128,
  heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, max_seq=128,
  max_answer_tokens=12, batch=64, lr=2e-3, warmup_steps=100,
  min_lr_ratio=0.05, weight_decay=0.01, grad_clip=1.0, ema_decay=0.99,
  tied embeddings, all_families with `date_sample_fraction=0.5`,
  aug_arith=10000, aug_date=10000, sigreg_weight=0.1, jepa_weight=2.0,
  jepa_target=teacher, jepa_aux_nonfinal_weight=0.0, non-residual predictor.
- Budget: 20 runs only; <= 2.5 pod-hours total; target cost <= $0.75 on one
  RTX4090 pod at $0.25/h (Round8 runtimes were 294.4s rolejepa_final,
  257.1s rolece_dense, 252.6s rolece_final, 85.4s tokenlm per seed = 889.5s
  per seed, so 5 seeds = ~74 min training + overhead). No extra runs, no
  reruns, no hyperparameter sweep; pin `tokenizers==0.23.3`.
- No GPU job is launched until the freeze commit is complete and contract
  tests pass. Upload bundle to Hugging Face or direct scp as budget/time
  allows; destroy the pod after downloading artifacts.

## Gates (identical to Round8/Round13; no threshold changes)

- G0 integrity/leakage: manifest/source/aug/eval SHAs, split counts, configs,
  pinned checks; zero overlap with E1-E9, legacy, source/aug rows; unique
  IDs/prompts; deterministic routing.
- G1 dense anchor learns: `rolece_dense` exact >= .50 AND extraction >= .95
  per family.
- G2 strict per-family JEPA gain: mean(`rolejepa_final - rolece_final`) >= .10
  on arithmetic AND separately mean gap >= .10 on date. Both families must
  pass independently; combined-only G2 passes are recorded but NEVER pass.
- Ceiling rule: G2 fails if `rolece_final` baseline mean exact rate reaches
  or exceeds .90 on either family.
- G3 vs token LM: `rolejepa_final - tokenlm` >= .10 per family, or combined
  gap >= .10 with each family gap >= 0.
- G4 health: `rolejepa_final` collapse effective_rank >= 3.0,
  energy_fraction >= .05, extraction >= .95 per family.
- Outcome: PASS iff G0-G4 all true; PARTIAL if G0+G1+G2 true; otherwise
  NO-GO. Any missing run/seed, missing or incorrect SHA, manifest mismatch,
  config mismatch, or hash mismatch fails closed (non-zero/invalid result;
  no partial pass). Research path only; default-off (`main([])` does not
  run; no product exposure or product claim).

## Freeze checklist (commit BEFORE any training or E10 scoring)

Generate E10 manifest and prompt-hash reference locally (CPU-only, no
training):

```powershell
python research/jepa_applied_round14_eval.py --data-dir data --out research/jepa_applied_round14_eval_manifest.json --prompt-hashes-out research/jepa_applied_round14_e10_prompt_hashes.json
```

Then fill the generated E10 manifest file SHA, canonical eval SHA, and E10
prompt-hash file SHA into `research/jepa_applied_round14_eval.py`, the
contract tests, and the frozen prereg; regenerate once to confirm
byte-identical manifest/prompt hashes.

Implementation lineage (to minimize bug risk):

- `research/jepa_applied_round14_eval.py`: start from Round13 eval (E10 support
  for E1-E9 references and overlap audits); retarget split version/seed to
  Round14 E10; rename E9 constants/helpers consistently to E10, including
  verifier `verify_e10_manifest` and all call sites.
- `research/jepa_applied_round14_skill_fallback.py`: start from the validated
  Round8 implementation (teacher target + 2-layer predictor + aux formula),
  retarget seeds 30-34, E10 manifest pins, and argparse/config for Round14;
  default/guard `jepa_aux_nonfinal_weight=0.0`; keep `jepa_weight=2.0`.
  Do not patch Round13's teacher_direct path by hand where Round8 code can be
  reused; every restored path needs tests.
- `research/jepa_applied_round14_aggregate.py`: start from Round13 aggregate;
  retarget E10/pins/seeds/models/params, aux 0.0 config check, strict G2 and
  ceiling unchanged; call `r14eval.verify_e10_manifest` everywhere.
- `tests/test_jepa_applied_round14_contracts.py`: start from Round13 contract
  suite (14 tests), retarget pins/names, and add:
  `test_round14_sources_only_reference_existing_eval_attributes` (AST scan of
  every `r14eval.<attr>` in Round14 sources; stale verifier-name regression
  from Round13 launch-1), aux-0.0 loss-equivalence to Round7 base formula,
  aux-1.0 sanity equivalence to Round8 formula, date single-step invariance,
  seed count 5 / 20 runs enforcement, predictor param count 65,920 and
  `rolejepa_final` total 1,791,872, no residual, `jepa_target=teacher`.
  Also scan the copied sources for stale `round13`, `E9_`, `verify_e9`,
  `teacher_direct`, `SEEDS = (27, 28, 29)` references before commit.

Exact files to create and commit in the freeze commit (do not modify any
frozen prior-round artifact):

1. `docs/JEPA_APPLIED_ROUND14_PREREG.md` - frozen prereg with status FROZEN
   before any run; includes all pins, exact single change, E10 pins, seeds/
   arms, gates, commands, budget, honest fragility note, prep verification.
2. `research/jepa_applied_round14_eval.py` - E10 generator/verifier/model with
   E1-E9 prompt-hash and E10 pins.
3. `research/jepa_applied_round14_eval_manifest.json` - generated E10 manifest.
4. `research/jepa_applied_round14_e10_prompt_hashes.json` - generated E10
   prompt-hash reference.
5. `research/jepa_applied_round14_skill_fallback.py` - trainer wrapper:
   `jepa_target=teacher`, 2-layer non-residual predictor restored,
   `jepa_aux_nonfinal_weight=0.0`, `jepa_weight=2.0`, Round14 seeds 30-34,
   E10 manifest pins, guards (no residual, params `rolejepa_final` 1,791,872,
   predictor 65,920), `main([])` does not run.
6. `research/jepa_applied_round14_aggregate.py` - Round14 aggregate with pinned
   E10/sources/aug/params/config, strict G2, ceiling rule, fail-closed checks,
   `verify_e10_manifest`.
7. `tests/test_jepa_applied_round14_contracts.py` - CPU contract tests
   described above.

Freeze commit message example:
`research: freeze JEPA Applied Round14 prereg, E10 manifest and contract tests`
on branch `research/jepa-applied-round14`; NO PUSH. Verify `git status` clean
after commit and all frozen pins match (manifest file/canonical SHA, prompt
hash SHA, source/aug/legacy/E1-E9 SHAs, helper SHAs, LF-normalized file SHAs
for the new files recorded in the prereg).

## Commands and after-freeze run plan

Common flags for all 20 runs (seed `s` in 30,31,32,33,34; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --jepa-aux-nonfinal-weight 0.0 --data-dir data --eval-manifest research/jepa_applied_round14_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round14_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round14_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA same-step teacher target, 2-layer non-residual predictor, aux non-final weight 0.0
python research/jepa_applied_round14_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round14_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round14_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round14_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 20 runs:

```powershell
python research/jepa_applied_round14_aggregate.py --artifacts <art> --out research/results/jepa_applied_round14_summary.json --data-dir data --manifest research/jepa_applied_round14_eval_manifest.json
```

## Decision rules and next after Round14 (precommitted)

- PASS (strict per-family G2 on fresh E10 with 5 seeds): the minimal JEPA
  recipe has two independent fresh-split passes (R7 E3 + R14 E10) with a
  powered verdict. Consolidate the recipe; only then plan a separate
  product-wiring branch/gate and consider feeding the JEPA objective into
  StreamFT/Atom Zero training loops. No claim beyond the frozen eval.
- NO-GO: do not tune on E10 and do not run another scalar knob round without
  a new mechanism hypothesis. The pooled evidence (arith gap ~.07) points to
  a structural/objective change for Round15 on fresh E11 (candidates to
  design and prereg: verifier/extraction-weighted latent alignment on arith
  steps, multi-step latent prediction across valid steps, or a
  teacher-anchor comparison; pick one by analysis of R14 per-template errors
  only).
- In all cases: E10 consumed, artifacts archived to Storage Box, pod
  destroyed, result doc + summary committed, no push.

## Risks / honest fragility note

- 5 seeds shrink but do not eliminate noise; if the true minimal-recipe
  arithmetic gap is ~.07, Round14 will likely be an honest NO-GO.
- Restoring the Round8 predictor path on the Round13 harness is the main
  code-regression risk; the freeze must add loss-equivalence and AST/attr
  regression tests before any GPU run, and a pre-run smoke manifest check
  must run before the driver starts (cost of a 2.5-second failure on the pod
  was already paid in Round13 launch-1).
- E10 prompt generation depends on the frozen `skills_v24` templates and
  input files; verify all input SHAs and zero overlaps before freezing.

## Harness status / working paths

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round14_wt`
(branch `research/jepa-applied-round14`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round14_artifacts`.
No active Lium pod at plan time.
