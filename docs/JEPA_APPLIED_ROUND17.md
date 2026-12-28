# JEPA Applied Round17 — Frozen E13 Result (NO-GO)

**Date:** 2026-12-27  
**Branch:** `research/jepa-applied-round17`  
**Freeze commit:** `42ae91b0` (`research(jepa-applied-round17): freeze EMA solution-view JEPA prereg, E13 manifest/eval, aggregate and contract tests`)  
**Base commit:** `ce152be5` (`docs(jepa-applied-round16): record Round16 Candidate #2 results (NO-GO)`)  
**Prereg:** `docs/JEPA_APPLIED_ROUND17_PREREG.md`  
**Manifest:** `research/jepa_applied_round17_eval_manifest.json` — SHA-256 `51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3`  
**Canonical eval SHA-256:** `5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56`  
**Aug manifest SHA-256:** `f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2`  
**Aug canonical SHA-256:** `992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c`

## Verdict

**NO-GO.** The frozen fail-closed **G0** integrity/provenance gate is **false**. The aggregate checks all 70 expected run files and their schemas, E13 pins, augmentation provenance, optimizer audit, losses, and latent health. Exactly 10 problems were found, all for **`ema_multi_shuffled` seeds 50–59**: in every seed, the predictor latent `p_V` failed `latent_health.p_V.effective_rank_ok` (effective rank below the frozen `3.0` threshold; mean ~1.6339, range 1.2106–1.9676) and consequently `latent_health.collapse_ok=false`. All other 60 runs passed latent health. The other G0 checks passed (`manifest_ok=true`); the frozen aggregate returns `integrity_ok=false`, exits rc=1, and does **not** evaluate Tier 1 or Tier 2 (early G0 stop). Under the frozen rule any G0 failure → **NO-GO**; E13 is consumed and no post-hoc gate evaluation, seed dropping, tuning, or rerun is performed.

| Gate | Result | Basis |
|---|---|---|
| G0 integrity/provenance | **false** | 70/70 run files complete, but 10 `latent_health` problems in `ema_multi_shuffled` seeds 50–59 (`p_V.effective_rank_ok` false, effective rank < 3.0); `manifest_ok=true`; `integrity_ok=false`; `problems` length 10 |
| Tier 1 (T1a–T1e) | not evaluated | Frozen aggregate stops fail-closed on G0 failure; descriptive metrics are reported below only, not gate-scored |
| Tier 2 (JEPA-specific) | not evaluated | Same early G0 stop |
| Outcome | **NO-GO** | `NO-GO` iff G0 failure or Tier 1/Tier 2 not both satisfied; here G0 is false |

## Results (descriptive only; mean over seeds 50–59, arithmetic / date exact match)

| Arm | Params | Arith | Date | Extr. arith / date | Health fails | Target probe | Online probe |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ce_final` | 1,725,952 | .6858 | .6994 | .9994 / .9950 | 0/10 | n/a | .1031 |
| `ce_dense` | 1,725,952 | .6658 | .6917 | .9975 / .9939 | 0/10 | n/a | .0269 |
| `sigreg_only` | 1,725,952 | .6872 | .6728 | .9994 / .9953 | 0/10 | n/a | .1086 |
| `margin_aux` | 1,725,952 | .7022 | .6681 | .9986 / .9956 | 0/10 | n/a | .1144 |
| `ema_single` | 1,791,872 | .5314 | .7508 | .9983 / .9967 | 0/10 | .0669 | .0658 |
| `ema_multi` (primary) | 1,791,872 | .2620 | .6805 | .9928 / .9950 | 0/10 | .0125 | .0142 |
| `ema_multi_shuffled` | 1,791,872 | .6722 | .7647 | .9989 / .9969 | **10/10** | .0347 | .1044 |

- Descriptive only: **`ema_multi` arith .2620** is far below `ce_final` (.6858) and `ce_dense` (.6658); its date .6805 is slightly below `ce_final` (.6994). `ema_multi` target-view `z_0` ridge probe mean .0125 is labelled **"target view uninformative"** in all 10 seeds (below the T1e `.50` threshold); online `h_0` probe .0142. `ema_multi_shuffled` date .7647 is the highest date mean descriptively, but its predictor latent `p_V` has mean effective rank 1.6339 (range 1.2106–1.9676, below 3.0) and triggers G0. `ema_single` arith .5314 / date .7508 with target probe .0669 (also low/informative-check would fail descriptively).
- Latent health details: all arms' online `h_V` passed; EMA target `z_V` passed all checks; `ema_single` and `ema_multi` `p_V` passed (effective rank means 17.40 and 36.54); only `ema_multi_shuffled` `p_V` failed effective-rank (energy fraction .3640–.5355 still above .05). Health fail seeds for every other arm: none.
- Extraction passed the `.95` threshold in every one of the 70 runs (`extraction_arith_min` across arms/runs > .95; means shown above).
- Ceiling/paired/Tier statistics were not computed by the frozen aggregate after G0 failed and are not claimed here. Expected T1/T2 comparisons are `ema_multi` vs `ce_final`, `ce_dense`, `sigreg_only`, `margin_aux`, `ema_single`, `ema_multi_shuffled` (paired per seed, two-sided 95% t CI, t_{.975,9}=2.262), but they remain **unevaluated** due to G0.

## Frozen scope (no post-freeze changes)

- **Single frozen formulation family (E13, seven arms x 10 fresh seeds):** `ce_final`, `ce_dense`, `sigreg_only`, `margin_aux`, `ema_single`, `ema_multi` (primary), `ema_multi_shuffled`; recipe steps 32,000, batch 64, dim 128, heads 4, layers 2; EMA arms have 1,791,872 trainable params, controls 1,725,952. All arms use the frozen Round5 train-only augmentation (23,360 rows) and identical source data SHAs.
- **Eval:** fresh E13 split `skills_v24_applied_round17_eval_v1`, seed **20261236**; fresh model seeds **50–59**; 360 arithmetic + 360 date = 720 unique prompts; E1–E12 and legacy Round5 eval are consumed and excluded via pinned prompt-hash references; E13 is consumed by this round (exactly one attempt; no retraining/reruns after scoring).
- **Gates:** unchanged from the frozen prereg: G0 integrity/provenance; Tier 1 (T1a arithmetic `ema_multi - ce_final` > 0 & CI lower > +.02; T1b vs `ce_dense` > 0 & CI lower > 0; T1c date non-inferiority; T1d health; T1e target sanity .50); Tier 2 vs each of `sigreg_only`, `margin_aux`, `ema_single`, `ema_multi_shuffled`; `PASS` iff G0 AND Tier 1 AND Tier 2; `TIER1_ONLY` / `TIER2_ONLY` per prereg; any G0 failure -> `NO-GO`. Because G0 failed, the frozen aggregate exits before tier evaluation; this result does not reinterpret the tier rules.
- **Consumed evidence:** E13 is consumed; no frozen-eval tuning or post-hoc selection is permitted.

## Execution and integrity

- Driver ran on Lium pod `atomzero-jepa17` (`id=68f6f547-2834-41c3-a8a9-b232e0bbca7f`, `huid=cosmic-matrix-bc`, `146.120.227.147:20200`, 1x RTX 4090, $0.30/h, cap $3.50, TTL 11h / removal scheduled 2026-12-28T03:28Z) using frozen commit `42ae91b0`. Driver started 2026-12-27T16:31:23Z. Its first seven runs (`ce_final`/`ce_dense`/`sigreg_only` seed 50 plus others) completed; at 17:43:07Z the driver halted fail-closed on `ema_multi_shuffled` seed 50 because `p_V` effective rank was below 3.0 (`invalid output from run: latent_health`).
- Continuation used the frozen `research/run_round17_continue.py` on local shards against the same frozen code/artifact contract: all **70/70 runfiles and 70/70 model checkpoints** are present and complete (`ALL_SHARDS_DONE 2026-12-27T22:41:10Z shards_done=4/4 completed=54 failed=9 runfiles=70 models=70`; `failed` counts are latent-health-contract failures recorded in run files, not missing runs). Final validation at aggregation: all 70 run JSONs present, complete (steps 32,000), finite, `diagnostic=false`, `frozen_eval=true`, round 17, correct arm/seed, E13 pins valid.
- Aggregate ran locally on the 70 final run JSONs: `python research/jepa_applied_round17_aggregate.py --run-dir ...` rc=1; **`manifest_ok=true`, `integrity_ok=false`, `problems=10`**; no `--out` summary was written because G0 failed early. Frozen stdout saved as `research/results/jepa_applied_round17_aggregate_stdout.json`. A derived diagnostics summary `research/results/jepa_applied_round17_g0_summary.json` records per-arm/per-seed metrics and the G0 failure list for traceability (not a replacement for frozen stdout; no gate output exists for tiers after G0 stop).
- Artifact provenance: full pod artifacts tar **`jepa17_artifacts.tar`**, 710,236,160 bytes, SHA-256 `22a550a88eed7e83fe5a45ed39d071e01f2206c3e3f56d4c006f2c6af27147bb`; uploaded to `/atomzero-archive/2026-12-27/jepa17_confirmation/jepa17_artifacts.tar` (upload report `ok=true`, remote size confirmed 710,236,160 B, remote SHA-256 verified equal; upload 160.1 s, verify 1199.7 s). A small local extracted copy (70 run JSONs + 70 train logs; 29,470,720 B tar) was used for aggregation with local paths recorded in the frozen stdout problems. `lium ps --json` returned `[]` at 2026-12-27T23:56:08Z, confirming the pod is gone; pod spent $2.04/$3.30 at 23:18Z before destruction.

## Honesty notes, limitations and next step

- The Round17 EMA solution-view JEPA hypothesis was **not supported** after G0 failed on predictor-latent collapse in `ema_multi_shuffled`; the frozen gate is **NO-GO**, E13 is consumed, and no capability/product/default-promotion claim is made. Descriptively (not gate-evaluated), primary `ema_multi` had weak arithmetic exact match (.2620) and an uninformative target probe (.0125), while controls were much better on arithmetic; date means were mixed.
- This is a narrow synthetic research protocol (default-off, no product wiring). The latent-health failure is a code/contract finding at the `p_V` solution-view predictor level for the EMA multi-target configuration, not a license to tune E13; the next round must hypothesize a materially different fix on a fresh E14 split (and preregister it) before new scoring. No round18 is claimed here.
- The frozen G0 failure prevented tier scoring; therefore no claim is made about T1 or T2 pass/fail based on the G0-invalid aggregate. The per-arm table and latent health statistics above are descriptive diagnostics from the valid schema run JSONs, with all 70 runs checked.

## Archive receipt (Storage Box)

- Remote directory: `/atomzero-archive/2026-12-27/jepa17_confirmation`.
- `jepa17_artifacts.tar` -> `/atomzero-archive/2026-12-27/jepa17_confirmation/jepa17_artifacts.tar`: 710,236,160 bytes, SHA-256 `22a550a88eed7e83fe5a45ed39d071e01f2206c3e3f56d4c006f2c6af27147bb`; Storage Box upload report `ok=true`, remote size 710,236,160 B, remote SHA-256 verified equal to local pod SHA-256.
- `jepa17_result_meta` -> `/atomzero-archive/2026-12-27/jepa17_confirmation/jepa17_result_meta` (archived after this doc/commit; local meta contains this doc copy, summary JSON, frozen aggregate stdout, upload report, watcher/continuation logs, and checksums). Pod `atomzero-jepa17` was already absent from `lium ps` at 2026-12-27T23:56:08Z.
