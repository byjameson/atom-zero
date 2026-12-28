# Round18 FSV-JEPA train-only preflight (non-gated)

**Date:** 2026-12-28
**Scope:** Non-gated preflight run **before freezing the Round18 prereg and before any E14 model training/scoring**. It uses only frozen `skills_v24` **train arithmetic rows** (1,680 rows, source split version v1 seed 17; row-id SHA-256 `2ef4fbb59b5350d1fc6a212c906c748e3073de48f858b39a6fe3300b41501f4a`) and existing frozen R14 `rolece_dense` dense-teacher checkpoints (`jepa14_artifacts/model_rolece_dense_aug_s30..34.pt`). **E14 manifest/eval rows were never opened by the preflight script** (`e14_manifest_read=false` in the JSON record). No training, pod, checkpoint modification, or GPU launch occurred (CPU, 41.5 s).

**Artifact JSON:** `research/results/jepa_applied_round18_preflight.json`
**Script:** `research/jepa_applied_round18_preflight.py`
**Probe protocol (exact R17 ridge probe):** 5 folds by `int(sha256(id).hexdigest(),16) % 5`; per-train-fold feature standardization (mean/std, std clamp 1e-6); targets centered on train-fold mean; closed-form ridge lambda = 1.0; predictions rounded to nearest integer; accuracy = exact integer match to gold arithmetic step-0 intermediate result. Majority-class baseline mean = `0.020833`.

## Quantitative results (mean over 5 frozen R14 dense checkpoints, 1,680 train rows each)

| Target state at step 0 z_0 | View | Ridge exact accuracy | Mean label |
|---|---|---:|---|
| hidden state (`encoder/cell/ln`) | masked context | **0.027619** | target view uninformative |
| hidden state (`encoder/cell/ln`) | gold solution | **0.013690** | target view uninformative |
| decoder-query outcome state (`dec_ln(h + dec_cell([h, tok(BOS)]))`) | masked context | **0.023095** | target view uninformative |
| decoder-query outcome state | gold solution | **0.014762** | target view uninformative |

Per-checkpoint (seed: hidden_gold / query_gold / hidden_masked / query_masked):
- seed 30: 0.014286 / 0.011310 / 0.029167 / 0.025000 (file SHA `fc9ba2b8...`, trunk SHA `859dcd93...`)
- seed 31: 0.013095 / 0.012500 / 0.027976 / 0.027976 (file SHA `93db1012...`, trunk SHA `89d52707...`)
- seed 32: 0.015476 / 0.019643 / 0.023810 / 0.019643 (file SHA `8d730e0c...`, trunk SHA `4ce3d6b0...`)
- seed 33: 0.017857 / 0.015476 / 0.028571 / 0.020238 (file SHA `0f5bc93e...`, trunk SHA `4c388f2f...`)
- seed 34: 0.007738 / 0.014881 / 0.028571 / 0.022619 (file SHA `6b046a98...`, trunk SHA `e3e6b661...`)

**Teacher's own teacher-forced step-0 result-token exact** (same train rows, mean over checkpoints): masked view row exact `1.000000`, token accuracy `1.000000`; gold view row exact `0.832262`, token accuracy `0.905712`. Thus the dense teacher's outcome is present in its step-0 state under its own dense decoder, while the scalar linear ridge probe is near the majority floor (~2%).

## Decision and reported issue

- Both gold-view hidden-state `z_0` (0.013690) and the pre-registered fallback decoder-query outcome-state `z_0` (0.014762) are **clearly below the .50 T1e threshold**.
- **Pre-registered fallback applied** (before any E14 training/scoring): Round18 uses the **frozen dense-CE teacher decoder-query outcome state** `u_t = dec_ln(h_t + dec_cell([h_t, tok(BOS)]))` on the step-causal gold solution view for primary `sol_teacher` (and the same outcome state on the masked context view for `masked_teacher` control). Target trunk is the full same-seed frozen `rolece_dense` shared module (encoder + cell + ln + dec_cell + dec_ln = 1,725,952 params; no EMA; no RNG on load).
- **Issue reported (not silently changing gates):** the frozen scalar-ridge T1e threshold `.50` was **kept unchanged** in the prereg/gate code, even though this preflight indicates both hidden-state and fallback decoder-query gold-view `z_0` probes are near ~1.5% on train rows. The scalar linear exact-match probe appears insensitive relative to the teacher's own high teacher-forced step-0 result-token exact rate. This is flagged for independent audit **before launch**; no E14 data was used to change the threshold, and no tuning on E14 occurs. If the audit keeps T1e at `.50`, Round18 Tier1(e) is at high risk of failing by probe insensitivity even if accuracy improves.
