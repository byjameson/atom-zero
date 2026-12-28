# JEPA Applied Round16 — Frozen E12 Result (NO-GO)

**Date:** 2026-12-27  
**Branch:** `research/jepa-applied-round16`  
**Freeze commit:** `7e561f6b` (`research(jepa-applied-round16): freeze soft outcome-distribution JEPA prereg, E12 manifest/eval, aggregate, driver, bundle and contracts`)  
**Base commit:** `d99d70e5` (`research(jepa-candidate2): soft outcome-distribution JEPA experimental core, CPU contract tests and design doc`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND16_PREREG.md`  
**Design doc:** `docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md`  
**Manifest:** `research/jepa_applied_round16_eval_manifest.json` — SHA-256 `77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb`  
**Canonical eval SHA-256:** `8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041`  
**E12 prompt-hash file SHA-256:** `f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`

## Verdict

**NO-GO.** Strict Round16 G2 is false. The single frozen formulation change (Candidate #2 soft outcome-distribution JEPA) did **not** lift `rolejepa_final` above `rolece_final` on either family: arithmetic gap is **-0.0495** (reversed negative; `.6855` vs `.7350`) and date gap is **+0.0456** (below `.10`; `.7406` vs `.6950`). Combined gap is **-0.0019** (`.7131` vs `.7150`). Both the each-family rule and the combined rule are false; the ceiling rule (`.90`) was not triggered; strict each-family `>= .10` is false. Gates: **G0 true, G1 true, G2 false, G3 false, G4 true**; outcome rule `PASS` iff G0–G4 all true, so the outcome is **NO-GO**. No capability, product or default promotion is claimed.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity | true | 20/20 runs present, `integrity_ok=true`, `problems=[]`, frozen E12 manifest/eval/prompt-hash pins valid, top-k target provenance valid |
| G1 working latent signal | true | `rolece_dense` exact arith .6833 / date .6384; extraction .9978 / .9939 |
| G2 strict per-family | **false** | arith gap -0.0495; date gap +0.0456; combined gap -0.0019; each-family rule false, combined rule false; ceiling not triggered |
| G3 baseline signal | false | vs `tokenlm`: arith gap +0.6072, date gap -0.0033; each-family rule false; combined gap +0.3020 (combined rule false because date gap < 0) |
| G4 contract / health | true | freeze contract suite 26 passed in 58.66 s; `collapse_ok=true` (effective_rank 15.6171, energy_fraction .9483, mean_cosine .0491); extraction arith/date 1.0000/.9994 |

## Results (mean over seeds 40–44; per-seed exact-match in parentheses)

| Method | Arith mean (seeds 40/41/42/43/44) | Date mean (seeds 40/41/42/43/44) | Combined | Extraction arith / date |
|---|---:|---:|---:|---:|
| `rolece_dense` | .6833 (.6750 / .6861 / .6750 / .6806 / .7000) | .6384 (.7417 / .7167 / .6056 / .5222 / .6056) | .6609 | .9978 / .9939 |
| `rolejepa_final` | **.6855** (.7472 / .6861 / .6250 / .6333 / .7361) | **.7406** (.7667 / .6750 / .8083 / .7111 / .7417) | .7131 | 1.0000 / .9994 |
| `rolece_final` | .7350 (.7000 / .7667 / .7194 / .7611 / .7278) | .6950 (.6194 / .7444 / .6500 / .7472 / .7139) | .7150 | .9994 / .9944 |
| `tokenlm` | .0783 (.0722 / .0972 / .0583 / .0944 / .0694) | .7439 (.7444 / .7389 / .7028 / .7500 / .7833) | .4111 | .9894 / .9928 |

- Arithmetic gap (`rolejepa_final - rolece_final`): **-0.0495** (paired seed gains +.0472 / -.0806 / -.0944 / -.1278 / +.0083; 2/5 seeds positive; fails strict .10).
- Date gap: **+0.0456** (paired seed gains +.1473 / -.0694 / +.1583 / -.0361 / +.0278; 3/5 seeds positive; below .10).
- Combined gap: **-0.0019** (paired seed gains +.0973 / -.0750 / +.0320 / -.0819 / +.0181; 3/5 seeds positive; combined-only rule false).
- vs dense: arith +.0022, date +.1022, combined +.0522; vs `tokenlm`: arith +.6072, date -.0033, combined +.3020. The G3 arith/date asymmetry is recorded as a diagnostic only, not as a win; `tokenlm` date mean (.7439) is slightly above `rolejepa_final` (.7406).
- Ceiling rule: not triggered; `rolece_final` means are .7350 (arith) and .6950 (date), both below .90.
- Baselines (frozen train-derived E12, n=360 per family): arith majority "92" .0167 (6/360), copy-first-integer .0028 (1/360), copy-last-integer .0028 (1/360); date majority "2006-04-06" .0056 (2/360), copy-prompt-date .0000.

## Frozen scope (no post-freeze changes)

- **Single frozen formulation (Candidate #2 soft outcome-distribution JEPA, `rolejepa_final` only):** same-seed frozen `rolece_dense` teacher top-k targets (`K=16`, raw logits, `tau=1.0`, renormalized over the top-k support) supervise the existing shared result decoder through the 2-layer non-residual `jepa_predictor` outcome head; student full-vocab softmax (`8193`) matches `q` over the top-k support with `L_outcome = tau^2 * CE(q || p)` averaged over all valid `(step, result-token position)` pairs; total loss `CE_final + 2.0 * L_outcome + 0.1 * SIGReg(h_valid)`; teacher logits/ids are detached constants; no rollout predictor or role embeddings. `rolece_dense`, `rolece_final` and `tokenlm` receive no outcome loss.
- **Frozen parameter counts (verified on all 5 seeds):** `rolejepa_final` **1,791,872** (1,725,952 shared + 65,920 `jepa_predictor` as outcome head; no new parameters vs Round14); `rolece_dense` 1,725,952; `rolece_final` 1,725,952; `tokenlm` 1,330,304.
- **Eval:** fresh E12 split `skills_v24_applied_candidate2_eval_v1`, seed `20261235`; 360 arith + 360 date = 720 unique prompts; zero overlap with `skills_v24` source train/dev/eval, frozen Round5 train-only augmentation, legacy Round5 frozen eval, and consumed E1–E11 prompt-hash references (including E11); deterministic audit 720/720 checked, 0/720 handled, 0/720 route mismatches; no E12 tuning, no retraining, no reruns after scoring.
- **Seeds / methods:** `40, 41, 42, 43, 44` fresh; 4 methods x 5 seeds = **20 runs** (`rolece_dense`, `rolejepa_final`, `rolece_final`, `tokenlm`).
- **Gate rules:** unchanged from Round14/Round15 (fail-closed G0–G4; strict per-family G2 `>= .10` separately on arithmetic and date; combined-only never sufficient; ceiling threshold .90; `PASS` iff G0–G4 all true, `PARTIAL` if G0+G1+G2 true but G3 or G4 fails, otherwise `NO-GO`).
- **Consumed evidence:** E12 is consumed by this result and must not be reused for future selection or tuning claims; E1–E11 remain consumed.

## Execution and integrity

- Driver ran on Lium pod `atomzero-jepa16` (id `7c5d907d-ec06-4a94-bd3d-d51bc2dc6d00`, `105.30.48.146`, 1x RTX 4090, $0.25/h per watcher removal line): first `START rolece_dense seed=40` at 2026-12-27 08:47:10 UTC; `ALL 20 RUNS COMPLETE` at 2026-12-27 10:40:06 UTC (~112.9 min wall; sum of per-model mean `seconds` = 1323.4 s per seed, ~110.3 min over 5 seeds). Per-model mean `seconds`: dense 405.3, jepa 432.3, ce_final 376.1, tokenlm 109.7. Pod was destroyed after artifact download; the watcher's `lium rm` line logged rc=1 despite `Removed 1 pod(s): calm-eagle-ad` (same display quirk as Rounds 13–15). Watcher `LIUM_PS_AFTER_RM` at 10:47:46 UTC and an independent read-only `lium ps` at packaging on 2026-12-27 showed only `atomzero-modconf` active, with **no `atomzero-jepa16`**.
- Artifacts downloaded before destroy: tar.gz 205,861,803 bytes (SHA-256 `835f3a50762dab40da535df4789eff2048aaeab42ab2290b2f7bc3674c8a6d78`); extracted 65 files, 346,004,081 bytes (20 run JSON, 20 train logs, 20 model checkpoints, 5 teacher outcome top-k targets); artifact manifest `$env:TEMP\opencode\jepa16_artifacts_manifest.json` (65 files, 346,004,081 bytes, manifest SHA-256 `b8adb72277f5ac29b4608ad07027d258ab53a6edb4864a9f433d915a2c2df4ae`). Watch log 12,475 bytes, `jepa16_watch_done.json` 731 bytes; watcher `WATCH_DONE` at 2026-12-27 10:48:05 UTC.
- Aggregate ran on the 20 run JSONs: rc=0, `integrity_ok=true`, `problems=[]`. Aggregate summary: `research/results/jepa_applied_round16_summary.json` — 552,949 bytes, SHA-256 `7883d989e2b41d8cb5421184ec79425e36b26ef9e1ee23b1dd3548c68d622ce9` (same bytes as `$env:TEMP\opencode\jepa16_summary.json`).
- Freeze-time/package verification: all eight frozen file SHA-256 pins in the prereg re-verified byte-identical (manifest, prompt hashes, five scripts, contract test file); frozen Round14/Round15 files unchanged; CPU contract suite `tests/test_jepa_applied_round16_contracts.py` re-run at packaging: **26 passed in 58.66 s**. Top-k target provenance (`rolece_dense` saved targets matched same-seed `rolejepa_final` targets; controls carried `outcome_topk_meta=null`) was enforced by the frozen aggregate.

## Honesty notes, limitations and next step

- The preregistered Candidate #2 hypothesis that direct soft outcome-distribution supervision would raise arithmetic above Round14's +.0812 and clear the strict per-family G2 on both families is **not supported** on fresh E12: `rolejepa_final` did not beat `rolece_final` on either family (arithmetic reversed to -0.0495; date only +0.0456 < .10; combined -0.0019). The gate is **NO-GO**; no capability, product or default promotion is made, and JEPA remains an experimental branch.
- G3 is also false because `tokenlm` matches/slightly exceeds `rolejepa_final` on date (-0.0033) despite the large arithmetic gap (+0.6072); this is a diagnostic asymmetry, not a win. Cross-split comparisons with Round14/Round15 (consumed E10/E11, different splits and dense anchors) are not used as evidence.
- This is a narrow, synthetic research protocol (default-off, no product wiring). E12 is consumed. The next hypothesis should be materially different rather than another scalar-weight tweak on the same harness — for example the prereg's falsifiable-outcome map points toward direct-on-`h_t` decoder supervision or a frozen outcome-latent/rollout term, which would require a new prereg and a fresh E13 split; no new experiment result is claimed here.

## Archive receipt (Storage Box)

- Remote directory: `/atomzero-archive/2026-12-27/jepa_applied_round16`.
- `jepa16_artifacts` -> `/atomzero-archive/2026-12-27/jepa_applied_round16/jepa16_artifacts`: 65 files, 346,004,081 bytes (20 run JSON, 20 train logs, 20 model checkpoints, 5 teacher top-k targets).
- `jepa16_result_meta` -> `/atomzero-archive/2026-12-27/jepa_applied_round16/jepa16_result_meta`: 7 files including this committed result doc copy; payload files (summary JSON, results tar.gz 205,861,803 bytes, artifacts manifest, aggregate log, watch log, watch_done) total 206,440,080 bytes, plus the result doc copy verified at the same byte size/SHA-256 as the committed file.
- Archived 2026-12-27T12:03:16Z (started 11:46:22Z) with `research/archive_to_storage.py` (`ok: true`, per-file remote byte-size verification); the committed result doc copy was archived to the same remote meta directory after this commit and verified. Log `$env:TEMP\opencode\archive_jepa16_2026-12-27.log`, remote listing verification `$env:TEMP\opencode\jepa16_archive_verify.log`. Local copies kept at `$env:TEMP\opencode\jepa16_*`; main storage receipt in `docs/STORAGE_2026-12-27.md`. Pod `atomzero-jepa16` absent from `lium ps` (only `atomzero-modconf` active).
