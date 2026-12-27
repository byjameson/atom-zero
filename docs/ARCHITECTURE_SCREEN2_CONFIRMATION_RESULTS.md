# Architecture Screen 2 Capacity-Matched 3-Seed Confirmation — Results

Date: 2026-12-27. Status: **CONFIRMATION COMPLETE — BOTH PHASES PASS (`deltanet`, `ttt_res`)**.

This is a **confirmation only**, not a release, capability, ASI/RSI or Terminal-Bench claim.
Protocol is the frozen pre-registration in
[`ARCHITECTURE_SCREEN2_CONFIRMATION_PREREG.md`](ARCHITECTURE_SCREEN2_CONFIRMATION_PREREG.md)
(branch `research/architecture-screen2-confirmation`, pre-registration commit `e4914ec1`),
frozen before any confirmation run. Fresh, pre-registered seeds `20261230`, `20261231`,
`20261232` are distinct from Screen 2 seed `20261226` and modern-block confirmation seeds
`20261227`–`20261229`; Screen 2 numbers are reference only and are not part of the gate.

## 1. Pre-registered protocol (unchanged)

- Paired design per phase: baseline dense 63M (`63,389,184` params) vs capacity-matched
  candidate, same seed, same frozen recipe and frozen 64-window eval.
- Recipe (frozen): seq 512; batch 32 x grad_accum 8 = 131,072 tokens/step; 3,052 steps =
  400,031,744 tokens; AdamW lr 6e-4, warmup 16; causal SDPA; one contiguous 1 GB
  corpus-v6 shard; 64 held-out windows x 512 tokens (`research/eval_pretrain.py`
  next-token loss only).
- Gate (fail-closed): **PASS iff all 6 runs VALID AND all 3 per-seed deltas
  (candidate − baseline eval loss) < 0 AND mean(delta) <= −0.01 nats.** Any missing,
  corrupt or schema/CLI/corpus/param/config mismatch run makes the phase `NO-DATA`
  (never PASS). Capacity match: every arm's actual params equal expected params exactly
  and within 0.5% of baseline.
- Execution: one RTX 4090 Lium pod per phase, all 6 runs sequential on that pod
  (minimizes hardware/software drift). Each watcher downloaded artifacts, verified the
  frozen aggregate locally (exit 0), and destroyed its pod.

## 2. Phase `deltanet` (Gated DeltaNet hybrid) — PASS

- Config: `research/arch2_deltanet_confirmation_config.json`, SHA-256
  `013c4e265d76f28e0fb663de68a15d7f46c69ab368bbe13371c2a96daf1fcc5e`.
- Candidate: `deltanet` (Gated DeltaNet hybrid, layer schedule `L,L,L,F,L,L,L,F`,
  chunk 64, conv kernel 4), `ff=2771` → **63,388,840 params** vs baseline 63,389,184
  (−344 params, −0.000543%; nearest integer to exact equal-parameter solution).
- Summary generated 2026-12-27T17:27:34Z; `integrity_ok=true`, `problems=[]`, 6/6 runs
  VALID, `verdict=PASS`, `gate_pass=true`.

| Seed | Baseline loss | deltanet loss | Δ nats | Δ bpb | cand tok/s | cand wall (s) |
|---|---:|---:|---:|---:|---:|---:|
| 20261230 | 3.3909291923 | 3.1602961496 | −0.2306330428 | −0.086454 | 83,776 | 4,775.0 |
| 20261231 | 3.3553023040 | 3.1593875252 | −0.1959147789 | −0.073439 | 83,906 | 4,767.6 |
| 20261232 | 3.4068646915 | 3.1569345519 | −0.2499301396 | −0.093687 | 83,912 | 4,767.3 |

- Aggregate: mean Δ **−0.2254926537 nats** (−6.6628% of mean baseline), sample sd
  0.0273721, **Cohen's dz = −8.238**, mean Δ bpb −0.084527. Mean baseline loss
  3.38436539595 vs mean candidate loss 3.15887274221.
- Throughput context (not a gate): mean baseline 229,561 tok/s / 1,742.6 s vs candidate
  83,865 tok/s / 4,769.97 s → ~0.365x tok/s, **~2.74x wall time**.
- Screen 2 reference: `deltanet75` −0.2040600851 nats at +5.84% params. The
  capacity-matched confirmation reproduces the win at −0.000543% params.

## 3. Phase `ttt` (residual TTT fast-weight memory) — PASS

- Config: `research/arch2_ttt_confirmation_config.json`, SHA-256
  `01ede1e7a9699d91a349251c564369e995cb60453bcb52eb37b56de635c72246`.
- Candidate: `ttt_res` (residual TTT memory on layers `[0,2,4,6]`, chunk 32, 12 heads,
  learnable init), `ff=2092` → **63,384,464 params** vs baseline 63,389,184
  (−4,720 params, −0.007446%; nearest integer to exact equal-parameter solution).
- Summary generated 2026-12-27T18:25:18Z; `integrity_ok=true`, `problems=[]`, 6/6 runs
  VALID, `verdict=PASS`, `gate_pass=true`.

| Seed | Baseline loss | ttt_res loss | Δ nats | Δ bpb | cand tok/s | cand wall (s) |
|---|---:|---:|---:|---:|---:|---:|
| 20261230 | 3.3857625946 | 3.2991330959 | −0.0866294987 | −0.032473 | 67,089 | 5,962.7 |
| 20261231 | 3.3601158038 | 3.3031271659 | −0.0569886379 | −0.021362 | 70,092 | 5,707.2 |
| 20261232 | 3.4025617018 | 3.2997700907 | −0.1027916111 | −0.038532 | 70,954 | 5,637.9 |

- Aggregate: mean Δ **−0.0821365826 nats** (−2.4281% of mean baseline), sample sd
  0.0232297, **Cohen's dz = −3.5358**, mean Δ bpb −0.030789. Mean baseline loss
  3.38281336675 vs mean candidate loss 3.30067678417.
- Throughput context (not a gate): mean baseline 220,019 tok/s / 1,818.17 s vs candidate
  69,379 tok/s / 5,769.27 s → ~0.315x tok/s, **~3.17x wall time**.
- Screen 2 reference: `ttt_res_e2` −0.0745709948 nats at +19.00% params. The
  capacity-matched confirmation reproduces the win at −0.007446% params.

## 4. Gate outcomes

| Phase | Candidate | Params (baseline → candidate) | Mean Δ nats | Δ % | dz | Verdict |
|---|---|---:|---:|---:|---:|---|
| `deltanet` | `deltanet` | 63,389,184 → 63,388,840 (−344, −0.000543%) | −0.2254926537 | −6.66% | −8.24 | **PASS** |
| `ttt` | `ttt_res` | 63,389,184 → 63,384,464 (−4,720, −0.007446%) | −0.0821365826 | −2.43% | −3.54 | **PASS** |

Per phase all four gate conditions hold: `all_6_runs_valid=true`, `config_valid=true`,
`all_3_per_seed_deltas_negative=true`, `mean_delta_lte_minus_0_01=true`.

## 5. Integrity, provenance and archive receipts

- Local artifacts (downloaded from pods, verified against the frozen aggregate):
  - `arch2conf_deltanet_artifacts`: 52 files, 544,074 bytes; manifest SHA-256
    `4f7700103032fb5011aa2a43b909058c3b52663c8d026c43a4b5b2d8e8cca887`.
  - `arch2conf_ttt_artifacts`: 52 files, 540,410 bytes; manifest SHA-256
    `766bbd5d9a7be559e32b5e85b3cbb71692e09ab1b7f08178733b33bd9931e043`.
- Summary JSON SHA-256:
  - `arch2conf_deltanet_summary.json` (63,602 bytes):
    `721d9873b95c1c4331dc26704bc1ce6b0a1a37dd336fafe04e4c68aa35b42a18`.
  - `arch2conf_ttt_summary.json` (62,357 bytes):
    `fd585bc25896d2c061dd30607c8fb8b554a005328fc4e72fcd76443d7d1b9334`.
- Storage Box (Hetzner, `/atomzero-archive/2026-12-27/arch2_confirmation/`):
  `deltanet_artifacts/`, `deltanet_result_meta/`, `ttt_artifacts/`,
  `ttt_result_meta/` (per-file remote byte-size verification `ARCHIVE_OK`).
  `*_result_meta/` contains this doc, the phase summary JSON, watch done JSON,
  watcher/aggregate logs and artifacts manifest.
- Pods `atomzero-arch2conf-deltanet` and `atomzero-arch2conf-ttt` were destroyed by
  their watchers after successful download + aggregation (`arch2conf_*_watch_done.json`,
  `aggregate_rc=0`).

## 6. What this does and does not claim

- It confirms on three fresh pre-registered seeds, at matched parameter count and the
  frozen 63M/400M-token recipe, that both Screen 2 architecture wins are real:
  Gated DeltaNet hybrid (`deltanet`) and residual TTT memory (`ttt_res`).
- It does **not** claim release readiness, capability, ASI/RSI or Terminal-Bench
  performance; publishing remains local-only. Only after this confirmation may these
  architectures be proposed for default promotion or follow-up design lines.
- Wall-clock/tok/s differences are reported for context only; the gate is the frozen
  held-out eval loss.
