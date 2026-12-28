# JEPA Applied Round18 — Frozen E14 Result (NO-GO)

**Date:** 2026-12-28  
**Branch:** `research/jepa-applied-round18`  
**Freeze commit:** `9ad0727a` (`research(jepa-applied-round18): freeze FSV-JEPA prereg, E14 manifest/eval, aggregate, driver, preflight, tests and bundle metadata`)  
**Base commit:** `7a9deb76` (`docs(jepa-applied-round17): record Round17 G0 failure (NO-GO) and frozen E13 artifacts`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND18_PREREG.md`  
**Manifest:** `research/jepa_applied_round18_eval_manifest.json` — SHA-256 `2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d`  
**Canonical eval SHA-256:** `bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`  
**Aggregate summary:** `research/results/jepa_applied_round18_summary.json` (SHA-256 `959db8b731c41d6ba2d24d3f38386a93a5bc5e9c5964c1e6c9a459cd9d38f18d`)  
**Provenance repair manifest:** `research/results/jepa_applied_round18_trunk_provenance_repair.json` (SHA-256 `9bfdc89a1dfb40da332020e27c8234eb9dd93e54fa8ecf18f0a2ccd4739e1743`)

## Verdict

**NO-GO.** The corrected frozen aggregate completed on all **60/60 runs** with `integrity_ok=true`, `manifest_ok=true`, `problems=[]`, and both baseline gates **G0** and **G1** true. The primary hypothesis fails the frozen Tier 1 arithmetic rule and the target-sanity check: **`sol_teacher` arith .55445** vs `ce_final` .71500 (paired gap **-0.16055**, 95% CI [-0.213999, -0.107101], T1a requires gap > 0 with CI lower > +.02) and vs `ce_dense` .70057 (gap **-0.14612**, 95% CI [-0.181126, -0.111114], T1b requires CI lower > 0). Date exact match is high: `sol_teacher` **.88000** vs `ce_final` .69777 (gap **+0.18223**, 95% CI [0.118481, 0.245979], T1c passes) and vs `ce_dense` .69998 (gap **+0.18002**, T1c passes); health T1d passes. **T1e fails**: the frozen target-view `z_0` ridge probe mean is **.009722** vs majority baseline .022222, labelled **"target view uninformative"** in all 10 seeds (online `h_0` probe .025556). Tier 2 also fails against every comparator (arithmetic paired gaps `sigreg_only` -0.17000, `margin_aux` -0.17694, `masked_teacher` -0.24028). E14 is consumed; no tuning, seed dropping, retraining, or rerun.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity/provenance | **true** | 60/60 runs complete, finite, correct arm/seed, E14 pins valid, target teacher identity verified; `problems=[]` after post-run trunk-hash metadata repair (see below) |
| G1 baseline/ceiling anchors | **true** | `ce_dense` arith .70057 >= .50; all control family means < .90 (ceiling pass); extraction >= .95 all runs |
| T1a primary arith vs `ce_final` | **false** | mean -0.16055, 95% CI [-0.213999, -0.107101] |
| T1b primary arith vs `ce_dense` | **false** | mean -0.14612, 95% CI [-0.181126, -0.111114] |
| T1c primary date non-inferiority | **true** | vs `ce_final` +0.18223 [0.118481, 0.245979]; vs `ce_dense` +0.18002 |
| T1d health/extraction | **true** | all runs complete/finite, extraction >= .95 per family (min arith .9889, date .9806), latent health all seeds OK |
| T1e target-view sanity | **false** | target probe mean .009722 <= threshold; "target view uninformative" 10/10 seeds |
| Tier 1 | **false** | requires T1a–T1e; T1a, T1b, T1e false |
| Tier 2 comparators | **false** | paired arith vs `sigreg_only` -0.17000, `margin_aux` -0.17694, `masked_teacher` -0.24028 (all CIs < 0) |
| Outcome | **NO-GO** | `PASS` iff G0 AND Tier 1 AND Tier 2; both tiers false |

## Results (mean over 10 fresh seeds 60–69, arithmetic / date exact match)

| Arm | Params | Arith | Date | Extr. arith / date | Health fails | Target probe | Online probe |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ce_final` | 1,725,952 | .71500 | .69777 | 1.00000 / .99278 | 0/10 | n/a | .1278 |
| `ce_dense` | 1,725,952 | .70057 | .69998 | .99804 / .99304 | 0/10 | n/a | .0272 |
| `sigreg_only` | 1,725,952 | .72445 | .65943 | 1.00000 / .99555 | 0/10 | n/a | .1156 |
| `margin_aux` | 1,725,952 | .73139 | .68861 | .99972 / .99666 | 0/10 | n/a | .1233 |
| `sol_teacher` (**primary**) | 1,791,872 (+1,725,952 frozen) | .55445 | .88000 | .99777 / .99777 | 0/10 | .0097 | .0256 |
| `masked_teacher` | 1,791,872 (+1,725,952 frozen) | .79473 | .90667 | .99972 / .99833 | 0/10 | .0097 | .0414 |

- Control arms (`ce_final`, `ce_dense`, `sigreg_only`, `margin_aux`) beat both teacher-target JEPA arms on arithmetic exact match; `masked_teacher` is strongest on date (.90667) and much stronger than `sol_teacher` on arithmetic (.79473 vs .55445) despite identical architecture/recipe except the teacher-target view/outcome head.
- Both target arms' frozen target-view `z_0` ridge probe is far below the .50 informative threshold and below the .0222 majority baseline in mean, so the solution-view target latent is **uninformative** under the frozen probe definition in every seed; this is a T1e failure, not a pass.
- Extraction passed the frozen `.95` threshold in every run (`extraction_arith_min` .9889, `extraction_date_min` .9806 across all arms/seeds), and latent health passed in all 60 runs (`T1d=true`).
- Trivial baselines on E14 (no holdout files): arithmetic majority exact 7/360 (.0194), copy-first 0, copy-last 2/360; date majority exact 2/360 (.0056), copy-date 0. All learned arms far exceed trivial baselines on both families.
- Matched-pair contingency for `sol_teacher` vs `ce_final` arithmetic: both_correct 1,800; primary_only_correct 360; comparator_only_correct 0; both_wrong 1,440 (total 3,600 across 10 seeds).

## Post-run provenance repair (reason aggregate initially failed closed)

- The first aggregate attempt found a provenance inconsistency: every run JSON's `trunk_sha256` and every saved checkpoint's metadata field `online_trunk_sha256` held the model's **initial** online trunk hash, captured at model build and never refreshed after training. This is a metadata-defect in the generator, not a training or checkpoint defect.
- All 60 checkpoints were downloaded in full and verified against their run JSON `saved_model_sha256` (60/60 match). The repair deterministically recomputed each run's final online trunk hash from the unmodified checkpoint `state_dict` and rewrote **only** the `trunk_sha256` field in the combined run JSONs; raw combined JSONs are preserved in `...\opencode\jepa18_artifacts_raw`.
- Repair manifest records all 60 raw/repaired run-JSON SHA-256s, canonical full-state_dict SHA-256s, old/new trunk hashes, target-teacher cross-shard identity, and confirms all 60 checkpoint metadata fields were stale (60/60). `target_trunk_sha256` fields were already correct (taken from the actual frozen dense-CE teacher checkpoint) and remain unchanged; target teacher trunk matches its same-seed `ce_dense` checkpoint for 30/30 target runs.
- Generator fix + regression test: training now refreshes `model.online_trunk_sha256 = module_trunk_sha256(model)` after training before `round18_info`/checkpoint save; the frozen-code SHA pins in prereg are updated to post-fix files (pre-run SHAs retained) and the added regression assertion proves post-training hash refresh and trained-checkpoint round-trip validation. No recipe, model state, metric, gate, threshold, eval row, seed, or frozen E14 data changed. Corrected aggregate exited `0` with `integrity_ok=true` and the same NO-GO outcome.

## Frozen scope (no post-freeze changes)

- **Single frozen formulation family (E14, six arms x 10 fresh seeds 60–69):** `ce_final`, `ce_dense`, `sigreg_only`, `margin_aux`, `sol_teacher` (**primary**), `masked_teacher`; recipe steps 32,000, batch 64, dim 128, heads 4, layers 2; target arms have 1,791,872 trainable + 1,725,952 frozen teacher parameters; controls have 1,725,952 trainable. All arms use the frozen Round5 train-only augmentation (23,360 rows) and identical source data SHAs.
- **Eval:** fresh E14 split `skills_v24_applied_round18_eval_v1`, split seed **20261237**; fresh model seeds **60–69**; 360 arithmetic + 360 date = 720 unique prompts; E1–E13 and legacy Round5 eval are consumed and excluded via pinned prompt-hash references; E14 is consumed by this round (exactly one attempt; no retraining/reruns after scoring).
- **Gates:** unchanged from the frozen prereg: G0 integrity/provenance; G1 baseline/ceiling; Tier 1 (T1a arithmetic `sol_teacher - ce_final` > 0 & CI lower > +.02; T1b vs `ce_dense` > 0 & CI lower > 0; T1c date non-inferiority; T1d health; T1e target sanity .50); Tier 2 vs each of `sigreg_only`, `margin_aux`, `masked_teacher`; `PASS` iff G0 AND Tier 1 AND Tier 2; any failure -> NO-GO.
- **Consumed evidence:** E14 is consumed; no frozen-eval tuning or post-hoc selection is permitted.

## Execution and integrity

- Frozen bundle SHA-256 `b171d80881f08ec08a590eb9dde65eea6fe85b33545d2f39d4a6a156f3ecffbf` (11,264,000 B) was launched on two Lium RTX 4090 pods, each running 30 runs (seeds 60–64 on `atomzero-jepa18-a`; seeds 65–69 on `atomzero-jepa18-b`) with the frozen commit `9ad0727a` and explicit recipe flags. Both pods completed 30/30 runs and 30/30 model checkpoints; the watcher downloaded full artifacts (including all checkpoints) before destroying each pod. Shard A completed 07:50:59Z, shard B completed 08:47Z; both pods absent from `lium ps` afterwards.
- Shard downloads verified: A tar 259,611,523 B → 90 files / 288,871,922 B; B tar 259,640,950 B → 90 files / 288,873,400 B. Combined run JSONs: 60 final JSONs (using repaired `trunk_sha256`), 60 raw JSONs preserved, 60 model checkpoints retained in per-pod artifact directories.
- Aggregate ran locally on the 60 final run JSONs with the frozen manifest/E14 verification: `python research/jepa_applied_round18_aggregate.py --artifacts ... --out ... --manifest ... --data-dir ...` rc=0; `integrity_ok=true`, `manifest_ok=true`, `problems=[]`; summary written to `research/results/jepa_applied_round18_summary.json`. The first aggregate attempt failed closed on the stale trunk-hash metadata and is preserved in the archive log.
- Contract suite: `python -m pytest -q tests/test_jepa_applied_round18_contracts.py` → **15 passed** after the post-run provenance fix/regression test and prereg pin update (CPU, 2026-12-28). Aggregate/contract results were produced locally from the downloaded artifacts; no pod was left running.

## Honesty notes, limitations and next step

- The Round18 FSV-JEPA hypothesis was **not supported** on fresh E14: primary `sol_teacher` is strongly negative on arithmetic vs both CE controls, fails target-view sanity, and its date gain (+.18) is paired with a large arithmetic loss and an uninformative target representation; `masked_teacher` is descriptively stronger on both families but was not the primary arm. Frozen decision remains **NO-GO**; no capability, release, ASI/RSI, Terminal-Bench, or default-promotion claim is made.
- Narrow synthetic, default-off local research protocol with no product wiring. E14 is consumed; any future round must define a materially different, preregistered hypothesis on fresh E15 before new scoring. No Round19 is claimed here.
- The post-run repair changed only stale metadata fields; all metrics, model state dicts, eval rows, gates, and frozen data were unchanged, and the full raw→repaired hash trail is archived for audit.

## Archive receipt (Storage Box)

- Remote root: `/atomzero-archive/2026-12-28/jepa18_round18` (SFTP, per-file remote byte-size verification, `ok=true`, 0 errors, 441 files / 617,692,852 bytes, elapsed 280.1 s at 2026-12-28T13:15:31Z; local report `...\opencode\jepa18_upload_report.json`, log `...\opencode\jepa18_upload.log`).
  - `jepa18_artifacts_a` -> 90 files / 288,871,922 B (30 runs, 30 model checkpoints, 30 train logs for seeds 60-64)
  - `jepa18_artifacts_b` -> 90 files / 288,873,400 B (30 runs, 30 model checkpoints, 30 train logs for seeds 65-69)
  - `jepa18_artifacts_repaired` -> 120 files / 18,595,232 B (60 final run JSONs with repaired `trunk_sha256` + 60 train logs)
  - `jepa18_artifacts_raw` -> 120 files / 18,595,232 B (60 raw pre-repair run JSONs + 60 train logs)
  - `jepa18_result_meta` -> 21 files / 2,757,066 B (docs, prereg, summary, repair manifest/script, harness manifest/EVAL hashes, driver/watch/aggregate/launch logs, lium pod JSONs, bundle metadata)
- Full details and final receipts are recorded in `docs/STORAGE_2026-12-28.md`.
