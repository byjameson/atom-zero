# JEPA Applied Round14 — Frozen E10 Result (NO-GO)

**Date:** 2026-12-26  
**Branch:** `research/jepa-applied-round14`  
**Freeze commit:** `fa190eb4` (`research(jepa-applied-round14): freeze prereg, E10 manifest, eval, aggregate and contract tests (aux_nonfinal 1.0->0.0, seeds 30-34)`)  
**Follow-up commits:** `82fafe59` (post-run aggregate bugfix: `verify_manifest` compared E10 manifest `round` against stale `13`; now `ROUND` = 14 + regression test `test_aggregate_verify_manifest_accepts_frozen_e10_manifest`)  
**Base commit:** `5f659d4f` (`research(jepa-applied-round13): record NO-GO result doc + aggregate summary`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND14_PREREG.md`  
**Manifest:** `research/jepa_applied_round14_eval_manifest.json` — SHA-256 `2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5`  
**Canonical eval SHA-256:** `de278479670f17d9c3af8a0b40a3097fd54fd6e1e8f5311467a586044335d75d`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`

## Verdict

**NO-GO.** Strict Round14 G2 is false. The single-change hypothesis is not established: per-family strict G2 requires `rolejepa_final - rolece_final >= .10` **separately** for arithmetic and date (and the combined rule must also hold). Arithmetic gap is **+.0812** (`< .10`); date gap is **+.1867** (`>= .10`); combined gap is +.1339 (combined-only rule true, not sufficient). The ceiling rule (`.90`) was not triggered.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity | true | 20/20 runs present, `integrity_ok=true`, `problems=[]` |
| G1 working latent signal | true | `rolece_dense` exact arith .6939 / date .7161; extraction 1.0000 / .9944 |
| G2 strict per-family | **false** | arith gap +.0812 (< .10); date gap +.1867 (>= .10); combined gap +.1339 (combined-only not sufficient) |
| G3 baseline signal | true | vs `tokenlm`: arith gap +.7406, date gap +.1906; each-family rule true, combined gap +.4655 |
| G4 contract / leakage | true | freeze contract tests 15 passed; post-fix suite 16 passed in 25.25s; E10 fresh/no overlap with source/aug/legacy/E1–E9, consumed once; collapse_ok=true (effective_rank 32.5392, energy_fraction .9223, mean_cosine .0781); extraction arith/date .9983/.9983 |

## Frozen scope (no post-freeze changes)

- **Single frozen change:** `jepa_aux_nonfinal_weight` `1.0 -> 0.0` on `rolejepa_final` only. Restores the Round7-style objective: the JEPA loss is the mean same-step teacher-target MSE over all valid steps, with no extra non-final-step term.
- **Everything else is the Round8 baseline recipe:** `jepa_target=teacher` (same-step target), 2-layer non-residual predictor (65,920 predictor params), `jepa_weight=2.0`, `sigreg_weight=0.1`; total params `rolejepa_final` 1,791,872, `rolece_final`/`rolece_dense` 1,725,952, `tokenlm` 1,330,304. Controls receive no latent JEPA loss.
- **Eval:** fresh E10 split `skills_v24_applied_round14_eval_v1`, seed `20261233`; 360 arith + 360 date = 720 unique prompts; no E1–E9 reuse, no E10 tuning, no retraining, no reruns after scoring. Deterministic checks: 0/720 handled, 0/720 route mismatches; all overlaps 0 with source/aug/legacy/E1–E9 and internal prompt/id unique.
- **Seeds:** `30, 31, 32, 33, 34` fresh, one run per method per seed.
- **Methods:** `rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm` — 4 methods × 5 seeds = 20 runs.
- **Consumed evidence:** E10 is consumed by this result and must not be reused for a future selection or tuning claim.

## Results (mean over seeds 30–34; per-seed exact-match in parentheses)

| Method | Arith mean (seeds 30/31/32/33/34) | Date mean (seeds 30/31/32/33/34) | Combined | Extraction arith / date |
|---|---:|---:|---:|---:|
| `rolece_dense` | .6939 (.7000 / .7000 / .7389 / .6889 / .6417) | .7161 (.7389 / .7417 / .7278 / .6639 / .7083) | .7050 | 1.0000 / .9944 |
| `rolejepa_final` | **.7895** (.7861 / .8222 / .8556 / .7806 / .7028) | **.9189** (.8583 / .9611 / .9750 / .8611 / .9389) | ***.8542*** | .9983 / .9983 |
| `rolece_final` | .7083 (.7750 / .7278 / .6333 / .6806 / .7250) | .7322 (.6139 / .8167 / .7556 / .7639 / .7111) | .7203 | .9989 / .9961 |
| `tokenlm` | .0489 (.0389 / .0556 / .0500 / .0389 / .0611) | .7283 (.7778 / .7278 / .7611 / .6972 / .6778) | .3886 | .9917 / .9911 |

- Arithmetic gap (`rolejepa_final - rolece_final`): **+.0812** (fails strict .10 per-family threshold).
- Date gap: **+.1867** (passes strict .10 threshold).
- Combined gap: +.1339 (combined-only rule true; not sufficient alone).
- Ceiling rule: not triggered; `rolece_final` means are .7083 (arith) and .7322 (date), both below .90.
- Baselines (frozen train-derived split, n=360 per family): arith majority .0111, copy-first-integer .0028, copy-last-integer .0028; date majority .0056, copy-prompt-date .0000.

## Execution and integrity

- Driver ran on Lium pod `atomzero-jepa14` (swift-shark-86, RTX 4090, $0.30/h spot): start 2026-12-26 16:11:19 UTC; `ALL 20 RUNS COMPLETE` at 18:31:39 UTC (~140 min total; per-run seconds in summary). Pod destroyed at 18:35:17 UTC (`lium ps`: `No active pods`, confirmed again in main archive receipt); artifacts downloaded before destroy.
- Budget schedule note: `lium up --budget 0.75` set a provider removal schedule at 18:30:45 UTC before the last run would finish; the schedule was cancelled via `lium schedules rm 1` at ~16:43 UTC so no run was cut; pod was closed by the watcher after artifact download.
- Aggregate bug and fix: the first aggregate run exited 1 solely because `verify_manifest` compared the E10 manifest `round` against a stale `13` (copy-paste from Round13). Fixed to `ROUND` (14) in `82fafe59` with regression test `test_aggregate_verify_manifest_accepts_frozen_e10_manifest`; analysis-side only — training/eval scripts and the E10 manifest are unchanged (`manifest_sha256` still `2769ebb6...`). Contract tests after fix: **16 passed in 25.25s**. Aggregate rerun: exit 0, `integrity_ok=true`, `problems=[]`.
- Aggregate summary: `research/results/jepa_applied_round14_summary.json` — 553,293 bytes, SHA-256 `698e174a37651f201f45dffedbf7410d9ce177e1caa5bd7514a4b610497d2e8f` (same bytes as `$env:TEMP\opencode\jepa14_summary.json`).
- Artifacts manifest: `$env:TEMP\opencode\jepa14_artifacts_manifest.json` — 65 files, 264,594,488 bytes; manifest SHA-256 `86647ae1662bece2801fdd24c4661dc0d949f1540b873a809f0cbd82fab4eb11`.
- Cleanup/logging note: the watcher's `lium rm` log line shows exit code 1 even though its output said `Removed 1 pod(s): swift-shark-86`; `lium ps` after removal confirmed `No active pods` (same quirk as Round13). Download tar.gz was 211,164,862 bytes; extracted artifacts 65 files / 264,594,488 bytes.

## Honesty notes

- The preregistered hypothesis that restoring the Round7 auxiliary objective (`jepa_aux_nonfinal_weight 0.0`) would lift the strict per-family arithmetic AND date gap to >= .10 is **not supported** on fresh E10: date gap +.1867 passes, but arithmetic gap +.0812 is below .10, so the gate is NO-GO and no product/ability claim is made. (`rolejepa_final` did beat all controls on both family means and the combined metric, but strict G2 is pre-registered as each-family must pass.)
- This is a narrow, synthetic, CPU-only research gate; no default-on behavior and no product wiring. A future Round15 would need a fresh E11 split and fresh seeds, with one frozen change; E10 remains consumed.
- Artifacts archive: `/atomzero-archive/2026-12-26/jepa14_artifacts` (65 files, 264,594,488 bytes) and `/atomzero-archive/2026-12-26/jepa14_result_meta` (4 files) on Storage Box; `archive_to_storage.py` returned `ok: true` (`archive_exit=0`), log `$env:TEMP\opencode\archive_jepa14_2026-12-26.log`. See `docs/STORAGE_2026-12-26.md` on main for the archive receipt.
