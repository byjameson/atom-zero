# JEPA Applied Round12 — Frozen E8 Result (NO-GO)

**Date:** 2026-12-24  
**Branch:** `research/jepa-applied-round12`  
**Freeze commit:** `51cd3f5b` (`research: freeze JEPA Applied Round12 prereg, E8 manifest and contract tests`)  
**Base commit:** `c8f9fbd5` (`research/jepa-applied-round11: record NO-GO result doc + aggregate summary (strict G2 arith gap +.0379 < .10...`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND12_PREREG.md`  
**Manifest:** `research/jepa_applied_round12_eval_manifest.json` — SHA-256 `41181551be8c4fb6eaeb6e600481c2dc15319c2c28ddf0a7142becdcbe91fc3c`  
**Canonical eval SHA-256:** `4654778024b825574429c178d6fb9dd172595d3920dab8ac585f5f6efd5180ea`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`

## Verdict

**NO-GO.** Strict Round12 G2 is false. The single-change hypothesis is not established: per-family strict G2 requires `rolejepa_final - rolece_final >= .10` **separately** for arithmetic and date. Arithmetic gap is **+.0222** (`< .10`); date gap is **+.3333** (`>= .10`). Combined-only is true but cannot substitute for per-family confirmation. The ceiling rule (`.90`) was not triggered.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity | true | 12/12 runs present, `integrity_ok=true`, `problems=[]` |
| G1 working latent signal | true | Round8 2-layer non-residual predictor, latent-only JEPA |
| G2 strict per-family | **false** | arith gap +.0222 (< .10); date gap +.3333 (>= .10); combined-only true not sufficient |
| G3 ceiling | true | no family `rolece_final` mean >= .90 (arith .7583, date .5935) |
| G4 contract / leakage | true | frozen contract tests 13 passed; E8 fresh/no overlap with E1–E7, consumed once |

## Frozen scope (no post-freeze changes)

- **Single frozen change:** latent JEPA loss weight `jepa_weight 2.0 -> 3.0` for `rolejepa_final`, applied to the Round8 **non-residual 2-layer predictor** architecture (65,920 predictor params; 1,791,872 total trainable per model); aux weight `1.0`; same-step target teacher; latent-only loss; residual guard `residual=false`; controls remain latent-disabled.
- **Eval:** fresh E8 split `skills_v24_applied_round12_eval_v1`, seed `20261231`; No E1–E7 reuse, no E8 tuning, no retraining, no reruns after scoring.
- **Seeds:** `24, 25, 26` fresh, one run per method per seed.
- **Methods:** `rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm` — 4 methods × 3 seeds = 12 runs.
- **Consumed evidence:** E8 is consumed by this result and must not be reused for a future selection or tuning claim.

## Results (mean over seeds 24–26; per-seed exact-match in parentheses)

| Method | Arith mean (seeds 24/25/26) | Date mean (seeds 24/25/26) | Combined | Extraction arith / date |
|---|---:|---:|---:|---:|
| `rolece_dense` | .6917 (.6742 / .7059) | .7370 (.8148 / .7593) | .7143 | .4688 / .4757 |
| `rolejepa_final` | **.7805** (.7510 / .7494) | **.9268** (.9548 / .9316) | .8537 | .4537 / .4851 |
| `rolece_final` | .7583 (.7254 / .7740) | .5935 (.5886 / .5616) | .6760 | .4098 / .3917 |
| `tokenlm` | .0435 (.0454 / .0386) | .7806 (.8352 / .6657) | .4120 | .0505 / .0484 |

- Arithmetic gap (`rolejepa_final - rolece_final`): **+.0222** (fails strict .10 per-family threshold).
- Date gap: **+.3333** (passes .10 per-family threshold).
- Combined gap: +.1777 (combined-only rule true, **not sufficient**).
- Ceiling rule: not triggered; `rolece_final` means are .7583 (arith) and .5935 (date), both below .90.

## Interpretation and honesty notes

- The preregistered hypothesis that increasing latent JEPA weight from 2.0 to 3.0 on the Round8 non-residual predictor would lift the strict per-family arithmetic gap to >= .10 is **not supported** on fresh E8. Date improved strongly, but arithmetic did not; therefore the gate is NO-GO and no product/ability claim is made.
- This is a narrow, synthetic, CPU-only research gate; no default-on behavior and no product wiring. A future Round13 would need a fresh E9 split and fresh seeds, with one frozen change; E8 remains consumed.
- **Cleanup/logging note (honest):** after the 12 runs completed, artifacts were downloaded, and `lium rm` destroyed the JEPA12 pod, the Windows watcher process hit a stdout `UnicodeEncodeError` (`charmap` encoding of the `✓` character in `lium rm` output). This was a post-cleanup logging failure, not a scoring change: all run artifacts were already on disk and `integrity_ok=true`. The summary was then aggregated manually with `research/jepa_applied_round12_aggregate.py` (exit 0, `problems=[]`), producing: **`$env:TEMP\opencode\jepa12_summary.json`** — 344,206 bytes, SHA-256 `241b598978c740c28b605d1d26afaf3d3f45f44b877c49710fad96b66889bced`; the same bytes are committed at `research/results/jepa_applied_round12_summary.json`.
- Pod cleanup verified: `atomzero-jepa12` removed; `lium ps` shows no JEPA12 pod.
- Artifacts archive: `/atomzero-archive/2026-12-24/jepa12_artifacts` on Storage Box; `archive_to_storage.py` returned `ok:true` for 39 files / 158,756,086 bytes (`$env:TEMP\opencode\archive_jepa12_2026-12-24.log`). See `docs/STORAGE_2026-12-24.md` on main for the archive receipt.
