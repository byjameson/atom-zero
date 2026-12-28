# JEPA Applied Round13 PLAN (not frozen)

Status: PLAN ONLY - draft for the Round13 freeze commit; NOT the frozen prereg.
No Round13 training or E9 scoring has been run. Local-only research protocol;
default-off; no product path or product claim.

Planning date: 2026-12-25. Repo: `C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean`.
Branch: `research/jepa-applied-round13`; worktree:
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round13_wt`.
Base commit: `498d084e` (`498d084e...`, Round12 result/closure on top of freeze
`51cd3f5b` and Round11 tip `c8f9fbd5`). Frozen baseline: Round8 non-residual
baseline, verified commit `b1d9a7d0` (`b1d9a7d06d7d274049ba5f6cdcef6ff89c27d46b`).
No push; `src/atomzero` untouched; no frozen prior-round artifacts modified.

## 1. Why strict G2 keeps failing (prior-round evidence only)

Strict per-family G2 requires `rolejepa_final - rolece_final` exact-rate mean
gap >= .10 **separately** on arithmetic and date. Combined-only never passes;
ceiling rule fails G2 if `rolece_final` family mean >= .90.

| Round | Frozen single change vs Round8 baseline | Eval | Seeds | Arith gap | Date gap | Outcome |
|---|---|---|---:|---:|---:|---|
| 7 | same-step teacher (`teacher`), no aux (baseline) | E3 | 9-11 | +.1278 | +.1278 | PASS |
| 8 | + aux non-final weight 1.0, 2-layer predictor, `jepa_weight=2.0` | E4 | 12-14 | +.1398 | +.2527 | PASS |
| 9 | aux non-final weight 1.0 -> 2.0 | E5 | 15-17 | +.0435 | +.2185 | NO-GO |
| 10 | 2-layer -> 3-layer predictor (131,712 params) | E6 | 18-20 | +.0278 | +.1666 | NO-GO |
| 11 | add residual around 2-layer predictor | E7 | 21-23 | +.0379 | +.1463 | NO-GO |
| 12 | `jepa_weight` 2.0 -> 3.0, Round8 non-residual 2-layer | E8 | 24-26 | +.0222 | +.3333 | NO-GO |

Evidence from the result docs and committed summaries:

- The failure is **always arithmetic**, never date: R9-R12 all pass date >= .10
  (date gaps +.1463 to +.3333) and all fail arith (+.0222 to +.0435).
- `rolejepa_final` arith mean is stable across fresh splits/seeds
  (.7491-.8028 in R8-R12; R12 .7805), while the matched `rolece_final` control
  arith mean drifted up to .7213-.7583 in R10-R12 (per-seed R12 .7417/.7694/
  .7639). R12 `rolece_final` arith .7583 vs date .5935; `rolejepa_final`
  arith .7805 vs date .9268. Arithmetic is a 2-step task where the final-only
  CE control is already strong; date is 1-step where the latent objective at
  the answer step gives a large gain.
- R12 last loss parts show `rolejepa_final` final-answer CE is already near
  zero on train batches (.0012/.0140/.0042) while `rolece_final` CE is
  .0633/.0652/.0682, so **more latent pressure** is not obviously the missing
  ingredient: increasing auxiliary weight 1->2 (R9) and total `jepa_weight`
  2->3 (R12) both lowered arith gap, and increasing predictor capacity
  (3-layer R10) or adding a residual path (R11) also failed arith.
- The untried direction on the validated dense-teacher latent-JEPA axis is
  **removing predictor indirection**: all applied rounds so far use
  `pred_t = jepa_predictor(h_t)` (65,920-param 2-layer MLP). The frozen Round1
  harness already defines a `teacher_direct` target mode (`MSE(h_t, target)`,
  no predictor) but it was never used in any applied round. Prior failures
  with more predictor capacity/pressure bracket the direction toward a
  stronger direct constraint on `h_t` itself.

## 2. Single frozen change for Round13

**Remove the training-only predictor MLP for `rolejepa_final`; align the
student latent directly to the same-step dense-teacher latent**
(`jepa_target=teacher_direct`, identity predictor `pred_t = h_t`). This is one
invariant change: the Round8 baseline formula is preserved exactly with the
predictor replaced by identity.

For valid steps `t` of row `i` with per-step MSE

```
m_t = mean over latent dim of MSE(h_t, teacher_latents[i, t])
```

(same-step teacher target, detached, no shift), define

```
jepa_r13 = (sum_{valid t} m_t
            + 1.0 * sum_{valid non-final t} m_t) / N_valid_steps
```

i.e. the exact Round8 `jepa_aux_nonfinal_weight=1.0` formula with
`pred_valid = h_valid` in place of `model.jepa_predictor(h_valid)`. Non-final
valid steps carry weight 2 (base 1 + aux 1), final valid steps weight 1,
denominator is the unweighted valid-step count, padded steps excluded. Date
rows have 1 valid step (non-final set empty), so date loss is the base term
only; 2-step arith rows get the extra same-step term on step 0.

- Config key changed vs Round8: `jepa_target` `teacher` -> `teacher_direct`
  (plus absence of `jepa_predictor`; `jepa_predictor_layers` absent;
  `jepa_predictor_residual` absent/false; fail-fast guards).
- Expected/verified params: `rolece_dense` 1,725,952; `rolejepa_final`
  **1,725,952** (was 1,791,872; minus 65,920 predictor params);
  `rolece_final` 1,725,952; `tokenlm` 1,330,304.
- Everything else frozen identical to Round8: same-step teacher target,
  `jepa_aux_nonfinal_weight=1.0`, `jepa_weight=2.0`, `sigreg_weight=0.1`,
  `steps=32000`, `dim=128`, heads=4, layers=2, ff=256, hidden=256,
  dec_hidden=256, max_seq=128, max_answer_tokens=12, batch=64, lr=2e-3 cosine
  schedule (warmup=100, min_lr_ratio=.05), weight_decay=.01, grad_clip=1.0,
  ema_decay=.99, tied embeddings, train_sampling=all_families,
  date_sample_fraction=.5, eval_batch=64; same frozen Round5 train-only
  augmentation manifest bytes (`f107c02a...`, canonical `992f48fc...`,
  10,000 arith + 10,000 date rows, 23,360 total train rows); same
  model order/gate code; controls (`rolece_final`, `rolece_dense`, `tokenlm`)
  remain latent-disabled and recipe-unchanged.
- Hypothesis: predictor-mediated MSE lets the MLP absorb the mapping so `h_t`
  need not itself occupy the teacher latent geometry; direct alignment forces
  the recurrent state to match the dense per-step teacher representation that
  carries the intermediate arithmetic result, which should raise arith
  robustness (the failing family) without changing date supervision semantics
  except through the same direct alignment. This is a qualitative
  architecture/objective change, not a hyperparameter re-tune of R9/R10/R11/R12
  knobs.

Honest fragility note: direct alignment may over-constrain `h_t`, hurt final
CE or date, or fail arith like R9-R12. It is an untested hypothesis; one
attempt; results recorded honestly as-is; no gate rule is weakened or bundled.

## 3. Fresh E9 split (E9 consumed by scoring)

Follow Round12 E8 generator conventions exactly with round/seed advanced:

- New generator: `research/jepa_applied_round13_eval.py`; new split version
  `skills_v24_applied_round13_eval_v1`; split seed `20261232`; name
  `jepa_applied_round13_eval`; manifest
  `research/jepa_applied_round13_eval_manifest.json`; IDs
  `applied-round13-eval-{family}-0000...0359`; split row tag
  `applied_round13_eval`.
- Same `skills_v24` templates a1-a8/d1-d4 and restricted Round5 train-only
  date pool (244 dates); same counts 360 arith + 360 date = 720 total, 720
  unique IDs, 720 unique prompts; same per-template quotas: arith a1 46,
  a2 48, a3 46, a4 43, a5 44, a6 44, a7 45, a8 44; date d1 150, d2 152, d3 29,
  d4 29.
- Deterministic stdlib-only generation: `hashlib/json/random/sys/pathlib`; per
  family/template RNG seeded by
  `int.from_bytes(sha256("<split_version>|<seed>|<family>|<template>")[:8],
  "big")`; draws from `v24.arith_train(template, rng)` or
  `v24.date_prompt(template, rng, R5_DATE_POOL, False)`. Because the split
  version and seed are new, the RNG stream is fresh and not derived from E1-E8
  eval items; E1-E8 prompt hashes are additionally excluded.
- Zero prompt-hash overlap audited against: all source rows (4800),
  regenerated Round5 augmentation (20000, verified against frozen canonical/
  rows SHAs), legacy Round5 eval (720), and pinned E1-E8 prompt-hash reference
  files; any overlap or duplicate rejects E9. Internal prompt/id overlap 0.
  Deterministic tool/router audit on E9 rows must be 720 checked, 0
  deterministic handled, 0 route mismatches, ok=true. Holdout/mix files never
  opened.
- Reference pins to embed in `jepa_applied_round13_eval.py`:
  - E1: `research/jepa_applied_round6_e1_prompt_hashes.json` SHA
    `33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2`
    (source manifest `be057b94...`, canonical `010aa4fb...`)
  - E2: `research/jepa_applied_round7_e2_prompt_hashes.json` SHA
    `c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7`
    (source manifest `2ef754d7...`, canonical `abef0829...`)
  - E3: `research/jepa_applied_round8_e3_prompt_hashes.json` SHA
    `ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148`
    (source manifest `eb084975...`, canonical `96830c67...`)
  - E4: `research/jepa_applied_round9_e4_prompt_hashes.json` SHA
    `0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825`
    (source manifest `1932c8ea...`, canonical `0d3b9275...`)
  - E5: `research/jepa_applied_round10_e5_prompt_hashes.json` SHA
    `3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c`
    (source manifest `77e60057...`, canonical `a4a8729a...`)
  - E6: `research/jepa_applied_round11_e6_prompt_hashes.json` SHA
    `1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071`
    (source manifest `44098955...`, canonical `4c790d6e...`)
  - E7: `research/jepa_applied_round11_e7_prompt_hashes.json` SHA
    `a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01`
    (source manifest `b9a4578e...`, canonical `5af45c2d...`)
  - E8: `research/jepa_applied_round12_e8_prompt_hashes.json` SHA
    `6189dba639108a1bae795c511acd8806dcbcefba996239086a831d00a63c4799`
    (source manifest `41181551be8c4fb6eaeb6e600481c2dc15319c2c28ddf0a7142becdcbe91fc3c`,
    canonical `4654778024b825574429c178d6fb9dd172595d3920dab8ac585f5f6efd5180ea`)
  - Source raw-byte SHAs unchanged: arith_train
    `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`,
    date_train `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`,
    skills manifest `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf`,
    tokenizer `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
  - Round5 aug manifest bytes SHA
    `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`
    (canonical `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`,
    rows arith `10e7a462...`, date `c1afa276...`).
  - Legacy Round5 eval manifest SHA
    `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`
    (canonical `1d54792e...`).
- New E9 prompt-hash reference generated from the just-frozen E9 manifest:
  `research/jepa_applied_round13_e9_prompt_hashes.json` (360+360 sorted unique
  normalized-prompt hashes; file SHA pinned after generation and embedded in
  `jepa_applied_round13_eval.py` and the frozen prereg).
- E9 manifest pins (file SHA and canonical eval SHA) are generated once during
  freeze preparation, then pinned in `jepa_applied_round13_eval.py`, the
  contracts, and the frozen prereg BEFORE any training. E9 is consumed
  immediately upon any scoring/aggregation attempt; one attempt only; no E9
  tuning, selection, or retraining.

## 4. Seeds, arms, budget, gates, and integrity checks

- Fresh seeds: **27, 28, 29** (no Round12 seed reuse, no selection/switching).
  Models/arms (exact Round12 naming): `rolece_dense`, `rolejepa_final`,
  `rolece_final`, `tokenlm`; 4 models x 3 seeds = **12 runs only**, run in that
  order per seed. Artifacts: `run_<model>_s<seed>.json`, train logs, model
  checkpoints, and 3 teacher-latent tensors.
- Budget/transport: 12 runs only; <= 1 pod-hour total; no extra runs, no
  reruns, no hyperparameter sweep; uniformly on a Lium RTX 4090 pod
  (`Pytorch (Cuda + DinD)`) with `--device cuda`, pinning
  `tokenizers==0.23.3` and including `research/skill_v24_router.py`; pod
  destroyed immediately after artifact download, `lium ps` verified empty;
  artifacts copied to
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round13_artifacts`;
  aggregate runs locally on downloaded JSONs; no local partial runs used.
- Expected runtime: ~45-60 min pod wall for 12 runs (based on R11/R12:
  per-model mean seconds ~255-300 s `rolece_dense`/`rolece_final`/`rolejepa_final`,
  ~85-90 s `tokenlm`; `rolece_dense`/`rolece_final`/`tokenlm` recipes are
  unchanged, and `rolejepa_final` loses the training-only predictor so it
  should be slightly cheaper than R12). Expected cost ~$0.20-$0.30 at
  ~$0.25/h.
- Primary comparison: `rolejepa_final - rolece_final` exact-rate gap on E9.
- **G0 integrity/leakage:** E9 manifest file/canonical SHAs, source/aug/legacy/
  E1-E8 reference SHAs, split counts/templates, E9 zero overlap with source/
  aug/legacy/E1-E8 and internal uniqueness, deterministic tool audit, per-seed
  teacher-latent SHA equality between `rolece_dense` saved latents and
  `rolejepa_final` loaded latents, config (`steps=32000`, `dim=128`,
  `jepa_target=teacher_direct`, `jepa_aux_nonfinal_weight=1.0`,
  `jepa_weight=2.0`, `sigreg_weight=0.1`, non-residual/absent predictor),
  params (`rolejepa_final` 1,725,952; controls unchanged), aug provenance,
  exactly 12 expected runs/no extra run JSONs, no holdout/mix opened. Any
  mismatch -> NO-GO.
- **G1 dense anchor:** `rolece_dense` exact >= .50 per family and extraction
  >= .95 per family.
- **G2 strict per-family:** mean(`rolejepa_final - rolece_final`) >= .10 on
  arithmetic AND separately >= .10 on date. Combined-only passes recorded but
  NEVER pass. Ceiling rule: G2 fails if `rolece_final` family mean >= .90 on
  either family.
- **G3 vs token LM:** `rolejepa_final - tokenlm` >= .10 per family OR combined
  >= .10 with each family >= 0.
- **G4 health:** `rolejepa_final` collapse effective_rank >= 3.0,
  energy_fraction >= .05, extraction >= .95 per family.
- Outcome: PASS iff G0-G4 all true; PARTIAL if G0+G1+strict-G2 true but G3 or
  G4 fails; NO-GO otherwise. Any missing run/seed/hash/manifest mismatch fails
  closed (non-zero/invalid; no partial pass).
- Contract checks before any run (CPU-only): `python -m py_compile` on
  eval/skill_fallback/aggregate/contracts; pytest for
  `tests/test_jepa_applied_round13_contracts.py` covering E8/E9 prompt-hash
  references, E9 manifest SHAs/counts/quotas/token audit, deterministic
  byte-identical regeneration, zero overlap incl. source/aug/legacy/E1-E8,
  manifest tamper rejection, loss semantics with identity predictor (base+aux
  exact on stubs, date 1-step, arith 2-step step0 double weight, unweighted
  denominator, padded excluded, no shift, `teacher_next` rejected,
  missing/wrong-dim latents rejected, `jepa_predictor` absent, total params
  1,725,952), single frozen config diff vs Round8 (only `jepa_target` and
  predictor absence), trainer guards/choices, strict-G2 aggregate synthetic
  PASS/combined-only NO-GO/G3/G4 PARTIAL/extra-missing run rejection, no
  holdout/mix opened; verify `main([])` does not run.

## 5. Frozen commands (to be executed only after freeze commit)

Worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round13_wt`
(branch `research/jepa-applied-round13`); artifacts `<art>` =
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round13_artifacts`.

Common flags for all 12 runs (seed `s` in 27,28,29; model `m`):

```powershell
--steps 32000 --aug-arith 10000 --aug-date 10000 --batch 64 --dim 128 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher_direct --jepa-aux-nonfinal-weight 1.0 --data-dir data --eval-manifest research/jepa_applied_round13_eval_manifest.json --aug-manifest research/jepa_applied_round5_aug_manifest.json --device cuda --log-every 250 --out <art>/run_<m>_s<s>.json
```

Per-model extras (run in order per seed `s`):

```powershell
# 1) dense anchor/teacher-latent producer
python research/jepa_applied_round13_skill_fallback.py --model rolece_dense --seed s <common> --save-train-latents <art>/teacher_latents_aug_round13_s<s>.pt --save-model <art>/model_rolece_dense_aug_s<s>.pt

# 2) JEPA same-step teacher target, direct identity alignment (no predictor), aux non-final weight 1.0
python research/jepa_applied_round13_skill_fallback.py --model rolejepa_final --seed s <common> --teacher-latents <art>/teacher_latents_aug_round13_s<s>.pt --save-model <art>/model_rolejepa_final_aug_s<s>.pt

# 3) matched final-CE control
python research/jepa_applied_round13_skill_fallback.py --model rolece_final --seed s <common> --save-model <art>/model_rolece_final_aug_s<s>.pt

# 4) token LM control
python research/jepa_applied_round13_skill_fallback.py --model tokenlm --seed s <common> --save-model <art>/model_tokenlm_aug_s<s>.pt
```

Aggregate after all 12 runs:

```powershell
python research/jepa_applied_round13_aggregate.py --artifacts <art> --out research/results/jepa_applied_round13_summary.json --data-dir data --manifest research/jepa_applied_round13_eval_manifest.json
```

## 6. Freeze checklist (commit BEFORE any training or E9 scoring)

Generate E9 manifest and prompt-hash reference locally (CPU-only, no training):

```powershell
python research/jepa_applied_round13_eval.py --data-dir data --out research/jepa_applied_round13_eval_manifest.json --prompt-hashes-out research/jepa_applied_round13_e9_prompt_hashes.json
```

Then fill the generated E9 manifest file SHA, canonical eval SHA, and E9
prompt-hash file SHA into `research/jepa_applied_round13_eval.py` (including
the `E8_PROMPT_HASHES_SHA`/manifest pins), the contract tests, and the frozen
prereg; regenerate once to confirm byte-identical manifest/prompt hashes.

Exact files to create and commit in the freeze commit (following Round12
freeze `51cd3f5b` file set; do not modify any frozen prior-round artifact):

1. `docs/JEPA_APPLIED_ROUND13_PREREG.md` - frozen prereg with status FROZEN
   before any run; includes all pins above, exact single change, E9 pins,
   seeds/arms, gates, commands, budget, honest fragility note.
2. `research/jepa_applied_round13_eval.py` - E9 generator/verifier/model with
   E8 prompt-hash and E9 pins.
3. `research/jepa_applied_round13_eval_manifest.json` - generated E9 manifest.
4. `research/jepa_applied_round13_e9_prompt_hashes.json` - generated E9
   prompt-hash reference.
5. `research/jepa_applied_round13_skill_fallback.py` - trainer wrapper:
   `jepa_target=teacher_direct`, no predictor, identity predictor loss
   formula, Round13 seeds 27-29, E9 manifest pins, guards (no residual, no
   `jepa_predictor`, params `rolejepa_final` 1,725,952), `main([])` does not
   run.
6. `research/jepa_applied_round13_aggregate.py` - Round13 aggregate with pinned
   E9/sources/aug/params/config (including no predictor and
   `jepa_target=teacher_direct`), strict G2, ceiling rule, fail-closed checks.
7. `tests/test_jepa_applied_round13_contracts.py` - CPU contract tests listed
   in section 4.

Freeze commit message example:
`research: freeze JEPA Applied Round13 prereg, E9 manifest and contract tests`
on branch `research/jepa-applied-round13`; NO PUSH. Verify `git status` clean
after commit and all frozen pins match (manifest file/canonical SHA, prompt
hash SHA, source/aug/legacy/E1-E8 SHAs, helper SHAs, LF-normalized file SHAs
for the new files recorded in the prereg).

Next steps after the freeze commit: run `python -m pytest -q
tests/test_jepa_applied_round13_contracts.py` (and py_compile), provision
Lium RTX4090 pod with `tokenizers==0.23.3` + router, run the 12 frozen commands
in order, download artifacts, destroy pod and verify `lium ps` empty, run
aggregate locally, commit `research/results/jepa_applied_round13_summary.json`
and `docs/JEPA_APPLIED_ROUND13.md` recording PASS/PARTIAL/NO-GO with exact
counts/hashes/seconds; mark E9 consumed; no frozen-eval tuning. If PASS, no
product wiring follows without a separate product-wiring branch/gate.
