# EMA Weight Averaging (ema_0p995) 3-Seed Paired Superiority Confirmation Results

Status: **PASS** — 6/6 runs VALID, `integrity_ok=true`, paired mean delta
**-0.0222282981 nats** versus paired within-pod `modern_muon_control`
(threshold `<= -0.01 - 1e-12` nats), all 3/3 per-seed deltas negative and
below the threshold. This is a 63M seq-512 LM confirmation, not a release,
capability, ASI/RSI or Terminal-Bench claim.

## 1. Frozen protocol

- Pre-registration: `docs/EMA_WEIGHT_AVERAGING_SCREEN_PREREG.md` (38,872 B,
  SHA-256 `6bcd2eaeec2c3b462a4637ccb8767325c922bca6c9527cba12ddc0cee690be5d`),
  frozen before launch.
- Package branch: `research/ema-screen` at `fc30c5cd78033508f4c43d5b76e91c40e71ee7ab`;
  base `agent/dev` `c0cb77b25613469218684a82861445c48198a8c4`; EMA
  implementation source commit `7bedf969d6d7bf2116be72b05589523d228c0ddf`.
- Confirmation config: `research/ema_confirm_ema_0p995_config.json`,
  raw/LF SHA-256
  `e13acaad3d599a73872fa818a4fa429a8e22f97eea51bbb6fc9e5362e39e01b8`,
  canonical JSON SHA-256
  `c7a939313370caac91e3cc1cb91d956f19c6af2d86ac1be909294f3c9fd14353`.
  Frozen source manifest SHA-256
  `c2d89f11bf70d2fc53221562f30d8d660fb1d652fc4ad9d624cb752c353c93fd`
  (12 pinned source files per arm, verified against git blobs and LF SHA-256).
- Candidate selected by screen: `ema_0p995` (seed 20270324, delta
  -0.0222176276 nats vs control, screen gate PASS; see
  `docs/EMA_WEIGHT_AVERAGING_SCREEN_RESULTS.md`).
- Confirmation design: 3 fresh paired seeds `20270325`, `20270326`,
  `20270327` (fresh-slice block 20270325-45; screen used 20270324). Each seed
  runs paired `modern_muon_control` and `ema_0p995` within the same pod, 6
  runs total, order control then EMA per seed. Precondition was the selected
  screen result; no post-screen tuning and no new arms. Pre-frozen
  `ema_confirm_ema_0p999_config.json` was not launched.
- Recipe (identical to confirmed Modern+Muon control): Modern block 8 layers,
  dim 768, 12 heads, ff 2048, **63,027,047 params** per arm (paired delta 0;
  EMA shadow is not a model parameter), capacity matched against dense
  reference 63,389,184 (-0.571291%). 3052 steps x batch 32 x grad_accum 8 x
  seq 512 = 400,031,744 tokens; AdamW fallback lr 6e-4, Muon base lr 0.02,
  betas 0.9/0.95, wd 0.1, cosine warmup 16, causal SDPA, no gradient
  checkpointing; log_every 20, val_every 100, save_every 500.
- EMA semantics: fp32 shadow initialized from initial trainable weights,
  updated after every completed optimizer step in-place as
  `shadow = decay * shadow + (1 - decay) * param` (no bias correction);
  `decay=0.995`; 113 parameter tensors / 63,027,047 params tracked; fp32
  shadow 252,108,188 bytes (~240.4 MiB) on device. EMA arm evaluates EMA
  weights explicitly (`--use-ema --expected-ema-decay 0.995`, decoded
  metadata `eval_ema_used=true`); missing/mismatched EMA metadata fails
  closed. Control evaluates raw weights (`eval_ema_used=false`, decay null).
- Evaluation: fixed 64-window held-out NLL (`research/eval_pretrain.py`,
  seq 512, tokenizer `data/chat_en_bpe8k.json`), main next-token loss.
- Gate: superiority PASS iff mean paired delta `<= -0.01 - 1e-12` nats
  (equivalently all criteria as coded in `research/ema_aggregate.py`:
  `integrity_ok`, 6/6 valid, mean delta <= margin, all per-seed deltas
  negative, capacity/params exact match, config/source hashes match).
  Practical tie threshold 0.005 nats.

## 2. Execution provenance

- Pod: `atomzero-ema-confirm` (id
  `135d2524-83f6-4f2a-b3e0-5a07493f5d88`, huid `eager-fox-45`, RTX4090,
  $0.25/h, spend cap $3.50, remote workspace `/workspace/ema`). Watcher log
  started `2026-12-29T21:44:42Z`; launch log
  `run_ema_confirmation_ema_0p995_launch.log` records upload/extract/preflight.
- Bundle: `ema_bundle.tar` 426,085 B, SHA-256
  `4e3422a9b88be888200929d3a340c058ca048c52070b5dea80b8b9f08db1568e`
  (deterministic rebuild from clean commit; 56 files including `pins.json`).
- All 6 runs completed (`modern_muon_control_s20270325`,
  `ema_0p995_s20270325`, `modern_muon_control_s20270326`,
  `ema_0p995_s20270326`, `modern_muon_control_s20270327`,
  `ema_0p995_s20270327`), each 3052 steps / 400,031,744 tokens;
  `state=done` at `2026-12-30T01:58:44Z`, failed none; per-run final checks
  in watcher.
- Artifacts downloaded at `2026-12-30T01:58:57Z` (tar bytes 100,473;
  extracted 51 files / 554,494 B), `aggregate rc=0` at
  `2026-12-30T01:59:02Z`.
- Pod removed by watcher at `2026-12-30T01:59:00Z` (target `eager-fox-45`);
  pod absence verified via read-only `lium ps --json` at
  `2026-12-30T01:59:02Z` (`pod_removed_verified=true`). No confirmation pod
  remains active from this experiment.
- Summary: `ema_confirmation_ema_0p995_summary.json` (116,686 B, SHA-256
  `9c37b15ef316c563229369e39a0ba414264fcb29fbcec4a3e07b0291f6df3223`),
  `integrity_ok=true`, `problems=[]`, 6/6 VALID,
  `aggregate.gate_pass=true`, `overall.verdict=PASS`,
  `selected_candidate/arm=ema_0p995`. Watch done:
  `ema_confirmation_ema_0p995_watch_done.json` (9,147 B, SHA-256
  `67caac8da52e2308d95fc0cd4fcaa8144b5d37a33adf97f47fd21e088056457d`)
  with `aggregate_rc=0`, `pod_removed_verified=true`,
  `checkpoint_validation_passed=true`,
  `training_evidence_validation_passed=true`. Artifact manifest:
  `ema_confirmation_ema_0p995_artifacts_manifest.json` (12,098 B, SHA-256
  `c7b61948fbd87d0e73df87b673409baf6aab21e3ececf86d69e4b55bfdde7ee4`).

## 3. Results and gate math

Paired per-seed results (eval 64-window NLL, nats; step 3052; seen
400,031,744 tokens; params 63,027,047 for every run):

| Seed | Arm | Eval loss | Delta vs paired control | tok/s | Wall (s) | Peak MiB | eval_ema_used | ema_decay |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 20270325 | `modern_muon_control` | 2.943915620446205 | 0 | 162,458.8 | 2,483.5 | 9,110 | false | null |
| 20270325 | `ema_0p995` | 2.921572297811508 | -0.02234332263469696 | 161,598.4 | 2,495.2 | 9,354 | true | 0.995 |
| 20270326 | `modern_muon_control` | 2.9432776160538197 | 0 | 162,623.0 | 2,462.7 | 9,110 | false | null |
| 20270326 | `ema_0p995` | 2.9237563088536263 | -0.019521307200193405 | 162,009.5 | 2,443.0 | 9,354 | true | 0.995 |
| 20270327 | `modern_muon_control` | 2.9510291777551174 | 0 | 162,045.9 | 2,451.9 | 9,110 | false | null |
| 20270327 | `ema_0p995` | 2.9262089133262634 | -0.02482026442885399 | 161,712.5 | 2,479.9 | 9,354 | true | 0.995 |

Aggregate:

- Control mean eval loss: **2.9460741381 nats**; candidate `ema_0p995` mean
  eval loss: **2.9238458400 nats**; mean paired delta
  **-0.02222829808791479 nats** (-0.75% perplexity-equivalent in nats; bpb
  delta mean -0.008328... check receipt for exact bpb/ppl).
- Per-seed deltas: `[-0.02234332263469696, -0.019521307200193405,
  -0.02482026442885399]`; max delta (least negative) =
  **-0.019521307200193405 nats**, all 3/3 negative and below -0.01;
  `all_per_seed_deltas_lte_margin=true`,
  `all_per_seed_deltas_negative=true`.
- Gate: **PASS** (`gate_pass=true`), superiority over paired control is not
  a practical tie (|delta| > 0.005 all seeds). No per-seed rescaling,
  exclusions or tuning were applied.
- Cost: mean wall time 2,472.9 s (cand) vs 2,464.2 s (control), mean
  throughput 161,766 tok/s vs 162,335 tok/s, peak memory 9,354 MiB vs
  9,110 MiB. The gain is effectively inference-free (same params, no extra
  parameters; EMA state is training-time shadow and eval uses it directly)
  with a small ~0.3% throughput / +244 MiB encoder-time memory overhead.
- Capacity: all runs actual params 63,027,047 = expected exact; paired delta
  0; within 1.0% of dense reference 63,389,184 (-0.571291%). Config and
  source manifest hash checks passed (`config_valid=true`).

## 4. Independent verification at finalization

- Local re-verification (after pod removal) checked: summary integrity
  `true`, problems empty; 6/6 runs expected and valid; gate PASS; mean delta
  equals mean of per-seed deltas to <1e-12; config raw/LF/canonical hashes
  match summary; all 51 artifact files match the manifest SHA-256 and
  manifest completeness (51 listed = 51 actual, 554,494 B); each run's
  `eval.json` loss/params/step/seen and `run.json` EMA metadata
  (`ema_decay=0.995`, `eval_ema_used=true` for candidate; null/false for
  control) match summary; screen integrity/selected candidate verified.
- Local CPU test rerun: `python -B -m pytest -q tests/test_ema.py` at
  package HEAD `fc30c5cd`; result recorded in finalization receipt
  (`research/results/ema_weight_averaging_confirmation_finalization_receipt.json`).
- Finalization document SHA-256 and receipt SHA-256 are recorded in the
  receipt and at git HEAD; receipt validation checks passed before merge.

## 5. Archive and merge

- Confirmation artifacts archived to Storage Box:
  `/atomzero-archive/2026-12-30/ema_confirmation_ema_0p995_artifacts`
  (51 files, 554,494 B); screen artifacts:
  `/atomzero-archive/2026-12-30/ema_screen_artifacts` (30 files, 336,644 B).
  Metadata (summary, watch done/log, aggregate log, manifest, config,
  prereg, docs, receipt, bundle/build record) archived under
  `/atomzero-archive/2026-12-30/ema_confirmation_ema_0p995_result_meta`
  (and screen meta under `/atomzero-archive/2026-12-30/ema_screen_result_meta`).
  Recursive remote SHA-256 verification, manifest hash, archive log paths
  and merge commits are recorded in
  `research/results/ema_weight_averaging_confirmation_finalization_receipt.json`
  and the STORAGE ledger.
- Package branch `research/ema-screen` (`fc30c5cd`) and these docs/receipt
  were merged into `agent/dev` with `--no-ff`; final HEAD and LF SHA-256
  checks are in the receipt. No push was performed.

## 6. Interpretation and limits

The frozen no-bias-correction initialized EMA with decay 0.995 produced a
consistent paired improvement of about 0.022 nats at 63M while adding no
model parameters and no inference-time cost; concave 0.999 was harmful in the
screen (+0.081 nats) and was not promoted. The result is specific to the
63M Modern+Muon recipe, seq 512, this 1 GB corpus slice, and the fixed
64-window eval; it does not establish long-context, capability, or scaling
claims. No StreamFT/Cava work was involved.

## No-claim statement

This is a 3-seed single-corpus paired confirmation of an EMA training recipe
on the 63M Modern+Muon surface, not a release, capability, ASI/RSI or
Terminal-Bench claim.
