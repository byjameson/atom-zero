# EMA Weight Averaging (ema_0p995 / ema_0p999) 63M Screen Results

Status: **CANDIDATE_SELECTED (screen PASS)** — `ema_0p995` advanced to the
pre-frozen paired confirmation. Single-seed screen only; no capability,
release, ASI/RSI or Terminal-Bench claim is made here.

## 1. Frozen protocol

- Pre-registration: `docs/EMA_WEIGHT_AVERAGING_SCREEN_PREREG.md` (38,872 B,
  SHA-256 `6bcd2eaeec2c3b462a4637ccb8767325c922bca6c9527cba12ddc0cee690be5d`),
  frozen before launch.
- Package branch: `research/ema-screen` at `fc30c5cd78033508f4c43d5b76e91c40e71ee7ab`;
  base `agent/dev` commit `c0cb77b25613469218684a82861445c48198a8c4`; EMA
  implementation source commit `7bedf969d6d7bf2116be72b05589523d228c0ddf`.
- Config: `research/ema_screen_config.json`, raw/LF SHA-256
  `9296626d44aacc72c40814a54588642637d1d825f141b9310c8123c62800adb2`,
  canonical JSON SHA-256
  `95cb3ee8526b850a0b41dcc9b2ffe707f2640198e5ce69da2c88ab12afacb7d4`.
  Source manifest SHA-256 `c2d89f11bf70d2fc53221562f30d8d660fb1d652fc4ad9d624cb752c353c93fd`.
- Arms: `modern_muon_control` (raw weights), `ema_0p995`, `ema_0p999`.
  All arms use the confirmed Modern+Muon 63M recipe: 8L, dim 768, 12 heads,
  ff 2048, **63,027,047 params** each (EMA shadow is not a model parameter;
  paired parameter delta 0), capacity matched against dense reference
  63,389,184 (-0.571291%). Recipe: 3052 steps x batch 32 x grad_accum 8 x
  seq 512 = 400,031,744 tokens; AdamW fallback lr 6e-4, Muon lr 0.02,
  betas 0.9/0.95, wd 0.1, cosine warmup 16, causal SDPA.
- EMA semantics: opt-in `--ema-decay 0.995` or `0.999`; fp32 shadow
  initialized from initial trainable weights and updated after every
  optimizer step as `shadow = decay * shadow + (1 - decay) * param`, no bias
  correction. EMA arms evaluate EMA weights explicitly (`--use-ema
  --expected-ema-decay`, `ema_used_for_eval=true`); missing/mismatched EMA
  metadata fails closed. Control uses raw weights.
- Seed: single fresh screen seed `20270324` (seed-scan block 20270324-45;
  screen reserved seeds 20270324-25). Evaluation: fixed 64-window held-out
  NLL (`research/eval_pretrain.py`, seq 512, tokenizer
  `data/chat_en_bpe8k.json`), main next-token loss.
- Gate: candidate passes iff `delta_nats <= -0.01 + 1e-12` vs paired
  within-pod control; lowest passing eval loss selects a candidate; practical
  tie threshold 0.005 nats.

## 2. Execution provenance

- Pod: `atomzero-ema` (id `63a1cfa5-54c1-4e2c-8277-9ba59316900f`, huid
  `golden-orbit-4a`, RTX4090, $0.25/h class, remote workspace
  `/workspace/ema`). Watcher log started `2026-12-29T19:26:08Z`.
- Runner completed all 3 runs (`modern_muon_control_s20270324`,
  `ema_0p995_s20270324`, `ema_0p999_s20270324`), step 3052, seen 400,031,744
  tokens; `state=done` at `2026-12-29T21:38:20Z`, failed none.
- Artifacts downloaded (63,117 B tar, 30 files / 336,644 B extracted) and
  aggregated with `aggregate rc=0` at `2026-12-29T21:38:38Z`.
- Pod removed by watcher at `2026-12-29T21:38:35Z` (target
  `golden-orbit-4a`); pod absence verified via read-only `lium ps --json` at
  `2026-12-29T21:38:38Z` (`pod_removed_verified=true`).
- Summary: `ema_screen_summary.json` (66,844 B, SHA-256
  `dcf61f77aba1c8adebce8d8c2e6fe93a9eb666ae3653c5fcf3a98e49f7ad37e8`),
  `integrity_ok=true`, `problems=[]`, 3/3 runs VALID. Watch done:
  `ema_screen_watch_done.json` (11,029 B, SHA-256
  `2aec127650a80713c9b70a4cc6cffb8a9a4ac2b05b952cd70d173ce55dd984b7`).
  Artifact manifest: `ema_screen_artifacts_manifest.json` (7,032 B, SHA-256
  `7fdb1ef3859c4a82e7bf58ae868a609a1d6a43b66ca4bf26383b5ad5edfccdb4`).

## 3. Results

Seed `20270324`, step 3052, seen 400,031,744 tokens, eval 64 windows:

| Arm | Eval loss (nats) | Delta vs control (nats) | Pass <= -0.01 | Params | tok/s | Wall (s) | Peak MiB |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| `modern_muon_control` | 2.9419717751443386 | 0 (reference) | — | 63,027,047 | 162,297.9 | 2,464.8 | 9,110 |
| `ema_0p995` | 2.919754147529602 | **-0.022217627614736557** | YES | 63,027,047 | 161,779.3 | 2,472.7 | 9,354 |
| `ema_0p999` | 3.02291738986969 | +0.08094561472535133 | NO | 63,027,047 | 161,857.9 | 2,471.5 | 9,354 |

- Gate: **PASS** (`gate_pass=true`), selected candidate/arm `ema_0p995`;
  selection reason: `ema_0p995` passed with delta <= -0.01 nats and had the
  lowest passing eval loss (no practical tie within 0.005 nats).
- `ema_0p999` regressed strongly (+0.080946 nats) under the frozen
  no-bias-correction initialized-EMA formula; it is not promoted.
- Speed/memory cost of evaluating EMA weights is negligible in the screen
  (~0.3% slower, +244 MiB peak vs control); training itself performs the same
  optimizer work plus the shadow update.

## 4. Archive and verification

- Screen artifacts archived to Storage Box under
  `/atomzero-archive/2026-12-30/ema_screen_artifacts` (30 files, 336,644 B);
  recursive remote SHA verification and manifest hash are recorded in
  `research/results/ema_weight_averaging_confirmation_finalization_receipt.json`.
- The screen selected only `ema_0p995` for the pre-frozen Phase B 3-seed
  paired superiority confirmation (seeds 20270325-27, 6 paired runs); see
  `docs/EMA_WEIGHT_AVERAGING_CONFIRMATION_RESULTS.md`. `ema_0p999` Phase B
  config was pre-frozen but not launched.

## 5. Interpretation and limits

The single-seed -0.0222 nats gain exceeded the -0.01 gate and motivated the
paired confirmation; a single-seed screen is not a confirmation and seed noise
is unresolved until Phase B. No architecture change or extra parameters were
introduced. Scope is the 63M Modern+Muon stack, seq 512, one 1 GB corpus and
the fixed 64-window eval slice; no long-context or capability claims.
