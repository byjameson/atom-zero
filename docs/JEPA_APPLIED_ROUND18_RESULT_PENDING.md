# JEPA Applied Round18 — Result Placeholder (PENDING)

**Date:** 2026-12-28
**Branch:** `research/jepa-applied-round18`
**Base commit:** `7a9deb76` (Round17 G0 NO-GO result commit)
**Prereg:** `docs/JEPA_APPLIED_ROUND18_PREREG.md` (frozen; see pins there)
**Preflight evidence:** `docs/preflight/JEPA_APPLIED_ROUND18_PREFLIGHT.md`
and `research/results/jepa_applied_round18_preflight.json`
**Manifest:** `research/jepa_applied_round18_eval_manifest.json`
**Prompt hashes:** `research/jepa_applied_round18_e14_prompt_hashes.json`

## Status

**PENDING — no Round18 model training or E14 scoring has been run.** No
Tier1/Tier2 outcome, PASS/NO-GO verdict, or capability/product claim is made
here. E14 is frozen but becomes consumed only when scored; exactly one
attempt is allowed, with no E14 tuning, no seed dropping/addition, and no
reruns after scoring.

## Frozen protocol summary (see prereg for full contract)

- Single formulation: FSV-JEPA with same-seed frozen dense-CE teacher target
  on the step-causal gold solution view (`sol_teacher`, primary) and masked
  context view (`masked_teacher` control). Target state is the pre-registered
  fallback decoder-query outcome state
  `u_t = dec_ln(h_t + dec_cell([h_t, tok(BOS)]))` (1,725,952 frozen params;
  no EMA; no RNG on load). Predictor 65,920; target arms trainable 1,791,872;
  controls 1,725,952; total target state 3,517,824. Loss unchanged:
  `CE_final + 2.0*L_align + 0.1*(SIGReg(h_V)+SIGReg(p_V))`.
- Arms x seeds: 6 arms (`ce_final`, `ce_dense`, `sigreg_only`, `margin_aux`,
  `sol_teacher`, `masked_teacher`) x seeds `60..69` = **60 runs**; E14 split
  `skills_v24_applied_round18_eval_v1`, seed `20261237`, 720 prompts
  (360 arith + 360 date), zero overlap with consumed E1-E13.
- Gates: frozen fail-closed G0 integrity/provenance/health, G1 anchor/sanity/
  ceiling, Tier 1 (T1a-T1e), Tier 2 vs `sigreg_only`, `margin_aux`,
  `masked_teacher`; outcome PASS/TIER1_ONLY/TIER2_ONLY/NO-GO exactly as
  prereg. T1e scalar ridge threshold remains **0.50** unchanged.
- Preflight issue flagged for audit: gold-view z_0 scalar ridge probes were
  near the ~2% floor for both hidden-state (0.013690) and decoder-query
  outcome-state (0.014762) target views on 1,680 frozen train rows, while the
  dense teacher's own teacher-forced step-0 result-token exact rate was high
  (masked 1.000000 / gold 0.832262). No silent gate change was made.

## Execution status

- Frozen bundle tar and pod-driver metadata are prepared locally; **no Lium
  pod or GPU training was launched** during preparation. Bundle metadata and
  SHA-256 are recorded in the Round18 bundle receipt committed with this
  branch.
- Expected runtime: ~15-16 GPU-hours total (60 runs); recommended two-pod
  sharding `--seeds 60 61 62 63 64` and `--seeds 65 66 67 68 69` (~7.5-8 h
  each) under TTL, budget guard 20 pod-hours / $6.00 total; verify `lium ps`
  empty after use.
- After the approved run: fill E14 frozen results, aggregate summary, exact
  counts/gates, archive receipt, and honest NO-GO/PASS reporting in the final
  result doc. E13 and all earlier evals remain consumed; no previous eval is
  re-scored or reused.
