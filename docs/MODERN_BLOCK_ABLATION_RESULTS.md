# Modern Block Leave-One-Out Ablation (63M) - Results

Date: 2026-12-28. Status: **SCREEN COMPLETE - `ARMS_WIN`
(`integrity_ok=true`)**. This is a **single-seed pre-registered screen**; no
component removal, release or capability claim follows from it. The only
pre-registered follow-up it identifies is retention-candidate handling for
`loo_rmsnorm` and `loo_value_residual` at one seed.

## Frozen package and execution

- Branch `research/modern-block-ablation`; pre-registration
  `docs/MODERN_BLOCK_ABLATION_PREREG.md` frozen at commit `ed570f2a`
  (`modernablation_config.json` SHA-256
  `bb41f4b4fd2434442fc5784844768ea6c1eb3b16993e1d6e8c64856c77eef8f3`).
- Pod `atomzero-modernablation` (`calm-comet-5b`, id
  `60eca997-9e43-4cd5-9050-b664a46f547c`, ip `82.66.156.220`,
  `/workspace/modernablation`, RTX 4090, $0.26/h, cap $3.12, TTL 12h).
  Watcher started 2026-12-28T01:54:57Z; all seven arms completed by
  08:24:17Z; pod destroyed 08:24:39Z after full artifact download (6.5h
  total). Run seed `20261226`, 400,031,744 tokens per arm, 63M dense-sized
  capacity, final evaluation on 64 held-out windows of 512 tokens.
- Artifacts downloaded from the pod: 59 files, 677,510 B uncompressed
  (`modernablation_results.tar.gz` 98,475 B; manifest
  `modernablation_artifacts_manifest.json`). Baseline is the frozen
  historical dense63m reference `3.3584678508341312` reused unchanged from
  Screen 1/2 (`mismatch_with_config=false`), not rerun on this pod.
- Summary JSON: `research/results/modern_block_ablation_summary.json`
  (36,005 B, SHA-256
  `854a2afcb46c2c69ae3f7ed24fd539752ffb9ba786ea5b40c1430173db56461a`).
  Final aggregate exit 0, `integrity_ok=true`, `problems=[]`.

## Gate result

`overall.verdict = ARMS_WIN`: `modern_control_pass=true`; all 7/7 arms
VALID/PASS (`wins` = all seven arms; `fails=[]`, `no_data=[]`,
`extra_artifact_arms=[]`). The frozen gate is `eval_loss <= dense - 0.01`
nats (float tolerance 1e-12); every arm beats dense by at least 0.2106 nats.
Retention contrasts use the frozen +/-0.01-nat screen margin around
`modern_full` (`3.0917889811`):
`retention_candidate_arms = [loo_rmsnorm, loo_value_residual]`.

| Arm | Role | Params | Eval loss | Delta vs dense | Drop cost vs full | tok/s | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `modern_full` | control | 63,027,047 | 3.0917890 | -0.266679 | -- | 111,803 | PASS |
| `loo_value_residual` | leave-one-out | 63,027,040 | 3.0938943 | -0.264574 | +0.002105 | 118,764 | PASS |
| `loo_rmsnorm` | leave-one-out | 63,040,103 | 3.0961415 | -0.262326 | +0.004353 | 127,622 | PASS |
| `loo_swiglu` | leave-one-out | 63,389,759 | 3.1281538 | -0.230314 | +0.036365 | 111,445 | PASS |
| `loo_qk_norm` | leave-one-out | 63,026,023 | 3.1359572 | -0.222511 | +0.044168 | 133,920 | PASS |
| `loo_gated_attn` | leave-one-out | 62,953,223 | 3.1364761 | -0.221992 | +0.044687 | 115,419 | PASS |
| `loo_rope` | leave-one-out | 63,420,263 | 3.1479013 | -0.210567 | +0.056112 | 119,738 | PASS |

All actual parameter counts equal expected counts exactly and all seven arms
lie within the 1.0% capacity tolerance of dense63m (`loo_swiglu` adjusts
`ff` to 3,099 for capacity matching, so it isolates width-matched SwiGLU vs
dense GELU MLP, not same-`ff`).

## Interpretation (single-seed screen only)

- The modern-block gain over dense is not carried by one component: every
  leave-one-out arm still beats dense by 0.211-0.265 nats.
- Dropping `rope` (+0.0561), `gated_attn` (+0.0447), `qk_norm` (+0.0442) or
  `swiglu` (+0.0364) costs more than the frozen 0.01-nat retention margin at
  this seed (`component_hurts_beyond_margin=true`).
- Dropping `rmsnorm` (+0.00435) or `value_residual` (+0.00211) stays within
  the 0.01-nat retention margin; these are **retention candidates only**.
  The pre-registered multiplicity note is explicit: six single-seed
  leave-one-out contrasts have no multiple-comparison adjustment, and
  margins near +/-0.01-0.02 nats are unresolved given the modern-block
  per-seed paired sd of 0.0113 nats in the 3-seed confirmation. Do not claim
  either component is unnecessary or harmful without a separate multi-seed
  paired confirmation.
- Leave-one-out contrasts measure marginal contribution in the presence of
  the other five components; add-one and multi-removal arms remain deferred
  follow-up. Logit softcap was not in the preset and is not tested here.

## Post-run validator correction (audit note)

The first aggregate run after all seven arms completed exited 1 with one
problem per arm: `run.json expected_params=None expected <n>`. The runner
writes the expected count under `params_expected`, while the frozen schema
validator read `expected_params`; the test fixture had supplied both keys,
hiding the mismatch. No arm config, recipe, eval data, threshold, gate or
verdict logic changed. Commit `c5e0dd12` updates
`research/modernablation_schema.py` to read `params_expected` fail-closed and
removes the nonexistent key from `tests/test_modernablation.py`;
`docs/MODERN_BLOCK_ABLATION_PREREG.md` records the correction and the
post-run hashes for both files. Re-running the corrected aggregate on the
unchanged downloaded artifacts exits 0 with `integrity_ok=true`, all 7 arms
PASS and verdict `ARMS_WIN`. The earlier failed aggregate output is retained
in `modernablation_watch_failed.json` for audit, and the corrected rerun
report is `modernablation_aggregate_rerun.json`.

## Caveats (carried from the frozen summary)

- Single seed (`20261226`); frozen historical dense63m baseline reused from
  Screen 1/2, not rerun here.
- Six leave-one-out arms at one seed with no multiple-comparison adjustment;
  +/-0.01 nats is a screening margin, not a significance test.
- Capacity-matched arms; `loo_swiglu` uses width-matched `ff=3099`.
- Marginal component contributions in the presence of the other five
  components; interactions are not resolved by LOO alone.
- Modern block is ~2x slower than dense; wall/tok_s vary with shared GPU
  conditions; final eval loss is the gate metric.
- No outcome-driven reruns, seed dropping or flag changes; publishing remains
  local-only.
