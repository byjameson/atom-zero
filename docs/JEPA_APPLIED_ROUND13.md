# JEPA Applied Round13 — Frozen E9 Result (NO-GO)

**Date:** 2026-12-26  
**Branch:** `research/jepa-applied-round13`  
**Freeze commit:** `f04cd91a` (`research(jepa-applied-round13): freeze prereg, E9 manifest, eval, aggregate and contract tests (teacher_direct single change, seeds 27-29)`)  
**Follow-up commits:** `ac3ef303` (pre-run bugfix: stale `verify_e8_manifest` call sites -> `verify_e9_manifest` + AST regression test), `04df92b2` (prereg pytest timing fix)  
**Base commit:** `498d084e` (`research/jepa-applied-round12: record NO-GO result doc + aggregate summary`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND13_PREREG.md`  
**Manifest:** `research/jepa_applied_round13_eval_manifest.json` — SHA-256 `1859c7913243b430605e716832a85f687c0b9309a9969759c1cbc5c8e13d56a6`  
**Canonical eval SHA-256:** `f8f0bdc2052a3d0df0a42cea709f734385eaf5369b0d9d981f6ec88bd577b706`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`

## Verdict

**NO-GO.** Strict Round13 G2 is false. The single-change hypothesis is not established: per-family strict G2 requires `rolejepa_final - rolece_final >= .10` **separately** for arithmetic and date. Arithmetic gap is **+.0842** (`< .10`); date gap is **+.0556** (`< .10`). Combined-only is false too (combined gap +.0699). The ceiling rule (`.90`) was not triggered.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity | true | 12/12 runs present, `integrity_ok=true`, `problems=[]` |
| G1 working latent signal | true | `rolece_dense` exact arith .7324 / date .7583; extraction .9991 / .9954 |
| G2 strict per-family | **false** | arith gap +.0842 (< .10); date gap +.0556 (< .10); combined gap +.0699 (combined-only not sufficient) |
| G3 ceiling | true | no family `rolece_final` mean >= .90 (arith .6982, date .7842) |
| G4 contract / leakage | true | frozen contract tests 14 passed; E9 fresh/no overlap with E1–E8, consumed once; collapse_ok=true (effective_rank 26.5036, energy_fraction .8736, mean_cosine .1247) |

## Frozen scope (no post-freeze changes)

- **Single frozen change:** `jepa_target=teacher_direct` identity alignment — the latent teacher target is taken directly from the teacher hidden state (no learned predictor); predictor removed (`rolejepa_final` has 1,725,952 total trainable params, same as `rolece_dense`/`rolece_final`; 0 predictor params).
- **Eval:** fresh E9 split `skills_v24_applied_round13_eval_v1`, seed `20261232`; no E1–E8 reuse, no E9 tuning, no retraining, no reruns after scoring. Deterministic checks: 0/720 handled, 0/720 route mismatches; all overlaps 0 with source/aug/legacy/E1–E8 and internal prompt/id unique.
- **Seeds:** `27, 28, 29` fresh, one run per method per seed.
- **Methods:** `rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm` — 4 methods × 3 seeds = 12 runs.
- **Consumed evidence:** E9 is consumed by this result and must not be reused for a future selection or tuning claim.

## Results (mean over seeds 27–29; per-seed exact-match in parentheses)

| Method | Arith mean (seeds 27/28/29) | Date mean (seeds 27/28/29) | Combined | Extraction arith / date |
|---|---:|---:|---:|---:|
| `rolece_dense` | .7324 (.8083 / .6694 / .7194) | .7583 (.7556 / .7222 / .7972) | .7454 | .9991 / .9954 |
| `rolejepa_final` | **.7824** (.8750 / .7056 / .7667) | **.8398** (.8194 / .8778 / .8222) | .8111 | .9981 / .9991 |
| `rolece_final` | .6982 (.6500 / .7639 / .6806) | .7842 (.7583 / .7944 / .8000) | .7412 | 1.0000 / .9963 |
| `tokenlm` | .0648 (.0333 / .0611 / .1000) | .7648 (.8250 / .7361 / .7333) | .4148 | .9852 / .9889 |

- Arithmetic gap (`rolejepa_final - rolece_final`): **+.0842** (fails strict .10 per-family threshold).
- Date gap: **+.0556** (fails strict .10 per-family threshold).
- Combined gap: +.0699 (combined-only rule false; not sufficient regardless).
- Ceiling rule: not triggered; `rolece_final` means are .6982 (arith) and .7842 (date), both below .90.
- Baselines (frozen train-derived split, n=360 per family): arith majority .0139, copy-first-integer .0000, copy-last-integer .0028; date majority .0056, copy-prompt-date .0000.

## Execution and integrity

- Driver ran on Lium pod `atomzero-jepa13` (swift-raven-8e, RTX 4090, $0.25/h): start 2026-12-26 09:22:14 UTC; `ALL 12 RUNS COMPLETE` at 10:24:27 UTC (~62 min total; per-run seconds in summary). Pod destroyed at 10:30:29 UTC (`lium ps`: No active pods); artifacts downloaded before destroy.
- Aggregate: `research/jepa_applied_round13_aggregate.py` exit 0, `integrity_ok=true`, `problems=[]`; summary `research/results/jepa_applied_round13_summary.json` — 343,873 bytes, SHA-256 `a27f55593f04bc584af733029f480385dfcee33be17857283c7c2882f1bf7a9c` (same bytes as `$env:TEMP\opencode\jepa13_summary.json`).
- Launch-1 (01:29:11 UTC) died after 2.5 s on a stale Round12 verifier name (`verify_e8_manifest`) before any training step or E9 scoring; fixed in `ac3ef303` (both call sites -> `verify_e9_manifest` + AST regression test `test_round13_sources_only_reference_existing_eval_attributes`; pins updated); E9 was not consumed by launch-1.
- Contract tests after bugfix: **14 passed in 23.10–23.51s**; all freeze pins verified (`ALL_PINS_OK=True`).
- Cleanup/logging note: the watcher's `lium rm` exit code was 1 in its log line even though its own output said `Removed 1 pod(s): swift-raven-8e`; `lium ps` after rm confirmed `No active pods`. Artifacts (39 files, 157,960,763 bytes) were already downloaded and hashed before removal.

## Honesty notes

- The preregistered hypothesis that teacher-direct identity alignment (predictor removed) would lift the strict per-family arithmetic AND date gap to >= .10 is **not supported** on fresh E9; both gaps are below .10, so the gate is NO-GO and no product/ability claim is made.
- This is a narrow, synthetic, CPU-only research gate; no default-on behavior and no product wiring. A future Round14 would need a fresh E10 split and fresh seeds, with one frozen change; E9 remains consumed.
- Artifacts archive: `/atomzero-archive/2026-12-26/jepa13_artifacts` on Storage Box; `archive_to_storage.py` returned `ok:true` for 39 files / 157,960,763 bytes (`$env:TEMP\opencode\archive_jepa13_2026-12-26.log`). See `docs/STORAGE_2026-12-26.md` on main for the archive receipt.
