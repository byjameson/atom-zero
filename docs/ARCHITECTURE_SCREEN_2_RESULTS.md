# Architecture Screen 2 — Results (63M multi-arm screen)

Date: 2026-12-27 (pre-registered 2026-12-27 UTC; results written 2026-12-27 UTC).

Status: **SCREENING COMPLETE — ARMS_WIN (deltanet75 PASS, ttt_res_e2 PASS, speedrun FAIL, ttt_rep_all FAIL)**.

This is a **screening** result, not a release or capability claim. See the pre-registered
protocol in [`ARCHITECTURE_SCREEN2.md`](ARCHITECTURE_SCREEN2.md) and frozen config
`research/architecture_screen2_config.json` on branch `research/architecture-screen-2`
(pre-registration commit `261660b8`).

## 1. Pre-registered protocol (unchanged)

- Baseline: frozen dense 63M control (`dense63m`), 63,389,184 params, eval loss
  **3.3584678508341312** (bpb 1.258932278111453, ppl 28.745115318240234). Reused
  from Screen 1; not rerun in this screen.
- PASS gate per arm: valid frozen-protocol eval AND `val_loss <= 3.3484678508341312`
  (baseline − 0.01 nats), fail-closed on pin/param/config/CLI mismatch.
- Recipe: seed 20261226; seq 512; batch 32 × grad_accum 8 = 131,072 tokens/step;
  3,052 steps = 400,031,744 tokens; AdamW lr 6e-4, warmup 16; one contiguous 1 GB
  corpus-v6 shard (SHA-256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`);
  64 held-out windows × 512 tokens (`eval_pretrain.py`, main next-token loss only).
- All four arms ran sequentially on one pod (same sku), one config flush per arm.
  The pod was destroyed after artifacts were downloaded; aggregate was produced and
  reproduced locally from the downloaded artifacts.

## 2. Arms and results

| Arm | Family | Params | Eval loss | Δ vs baseline | bpb | ppl | Train wall (s) | Tok/s | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| baseline `dense63m` (frozen) | dense | 63,389,184 | 3.3584678508341312 | 0 | 1.258932278111453 | 28.745115318240234 | n/a | n/a | reference |
| `speedrun` | speedrun tricks | 64,965,888 (+2.49%) | 3.364152129739523 | +0.005684278905391693 | 1.2610630480070195 | 28.90897584413389 | 1884.0 | 212,331 | **FAIL** |
| `deltanet75` | architecture (Gated DeltaNet hybrid) | 67,089,936 (+5.84%) | **3.1544077657163143** | **−0.20406008511781693** | 1.1824397108935814 | 23.439151510973176 | 5194.2 | 77,015 | **PASS** |
| `ttt_rep_all` | architecture (TTT memory) | 49,688,160 (−21.62%) | 3.432807084172964 | +0.07433923333883286 | 1.2867985744516344 | 30.963437848434506 | 6970.2 | 57,392 | **FAIL** |
| `ttt_res_e2` | architecture (TTT memory) | 75,434,544 (+19.00%) | **3.28389685600996** | **−0.07457099482417107** | 1.2309791052467152 | 26.67953670482307 | 4456.8 | 89,758 | **PASS** |

Notes:
- `deltanet75` = Gated DeltaNet hybrid with layer schedule `L,L,L,F,L,L,L,F` (6 of 8
  layers linear), chunk 64, conv kernel 4, chunkwise impl. It gives the largest loss
  gain in the screen: **−0.20406 nats (−6.08%)**.
- `ttt_res_e2` = TTT fast-weight memory on residual branch at layers `[0,2,4,6]`
  (every 2), chunk 32, 12 heads, learnable init. It beats the baseline by
  **−0.07457 nats (−2.22%)** while `ttt_rep_all` (TTT replacing all 8 FFNs, chunk 32)
  is **+0.07434 nats (+2.21%) worse** and also 21.62% smaller. Under this recipe,
  **residual TTT on alternate layers helps; full replace-FFN TTT hurts**.
- `speedrun` = SmearGate, U-Net skips, hashed causal bigram embedding (2048 buckets);
  its parameters are dominated by the bigram table (+1,576,704), almost exactly the
  whole +2.49% parameter delta. It matched baseline loss (+0.00568 nats, ~0.17%
  worse) and was the fastest arm (212,331 tok/s).
- All arms completed 3,052 steps / 400,031,744 tokens with seed 20261226 and the
  fixed 64-window eval. Per-arm `params == expected_params` and
  `config_matches_expected` are true for all four arms; no arm problems were recorded.

## 3. Gate outcomes

- **deltanet75: PASS** — −0.20406008511781693 nats better than the frozen baseline
  (−6.08%), far beyond the −0.01 gate, at +5.84% parameters.
- **ttt_res_e2: PASS** — −0.07457099482417107 nats better than the frozen baseline
  (−2.22%), at +19.00% parameters.
- **speedrun: FAIL** — +0.005684278905391693 nats worse than baseline (+0.17%) at
  +2.49% parameters; no loss win under the frozen gate.
- **ttt_rep_all: FAIL** — +0.07433923333883286 nats worse than baseline (+2.21%) at
  −21.62% parameters.
- **Aggregate:** `integrity_ok=true`, `verdict=ARMS_WIN`, `wins=[deltanet75, ttt_res_e2]`,
  `fails=[speedrun, ttt_rep_all]`, `no_data=[]`, `problems=[]`
  (`arch2_summary.json`, config SHA-256
  `3c14304725771c007aeb716953de6484698901bf29fdadff381a11e9a7fd0229`). Re-running the
  frozen aggregate locally reproduces the same verdict/wins/fails and only differs in
  the `generated_utc` timestamp.

## 4. Caveats and interpretation

1. **Single seed** (20261226) and the same frozen historical baseline caveat as
   Screen 1: the baseline is a reconstructed-final-point reference from an earlier
   pod, not a fresh same-pod run. All live arms shared one pod, but baseline
   hardware/software nondeterminism remains a residual caveat.
2. **Not capacity-matched.** `deltanet75` has +5.84% parameters and `ttt_res_e2`
   has +19.00% parameters. These wins promote each arm to a capacity-matched,
   multi-seed confirmation; they do not by themselves attribute the gain to the
   architecture mechanism.
3. **Throughput cost.** Pure-PyTorch kernels are slower: `deltanet75` 77,015 tok/s
   (~2.8× `speedrun`, ~1.7× slower than `ttt_res_e2`), `ttt_res_e2` 89,758 tok/s.
   No throughput claim is made beyond reporting wall time and tok/s; kernel
   optimization is needed before any default adoption.
4. **TTT split result.** The two TTT configurations differ in both placement and
   mode, so the PASS/FAIL split does not separately isolate residual vs replace-FFN
   from layer coverage. Follow-up should pre-register capacity-matched TTT variants
   if TTT is advanced.
5. **Speedrun.** Its loss is close to baseline (+0.0057 nats) and its speed is
   attractive (212k tok/s), but the pre-registered gate is loss-only; it did not win.
   The prepared `speedrun_ff3200_control` capacity-matched control remains ready as a
   deferred, config-only follow-up if speedrun is revisited.

## 5. Decision and next steps

- **Decision (screening only):** advance `deltanet75` and `ttt_res_e2` to
  capacity-matched, multi-seed confirmation work before any default change or claim.
  Do not promote either to default now. `speedrun` and `ttt_rep_all` are screened out
  for now; preserve their branches and evidence.
- **Immediate follow-ups required before any default change:**
  1. Pre-register and run paired confirmation of baseline vs `deltanet75` with
     capacity-matched parameter budget (or explicit capacity control) and multiple
     fresh seeds.
  2. Pre-register and run paired confirmation of baseline vs `ttt_res_e2` with
     capacity control and multiple fresh seeds, including a TTT variant isolating
     residual vs replace-FFN placement.
  3. Audit/optimize the Gated DeltaNet chunk kernel and TTT kernel for throughput;
     evaluate whether a future speedrun control is worth a separate screen.
  4. Combine winners only after their individual confirmations (e.g., deltanet +
     modern/muon from Screen 1) under a new pre-registered protocol.
- Archived artifacts: `arch2_results.tar.gz` (Screen 2 metadata/evals/logs, 36 files
  313,853 bytes uncompressed), `arch2_summary.json`, `arch2_aggregate.log`,
  `arch2_artifacts_manifest.json`, `arch2_watch.log`, `arch2_watch_done.json`.

## 6. Storage Box archive receipt

- Archive completed on 2026-12-27T10:27:04Z; `research/archive_to_storage.py`
  reported `ok: true` after per-file remote byte-size verification (log
  `...\opencode\arch2_archive.log`). Remote root:
  `/atomzero-archive/2026-12-27/architecture_screen2`.
- Remote files (per-file remote byte-size verification reported `ok: true`):
  - `arch2_results.tar.gz` — 51,061 bytes, SHA-256
    `722abd1695166589ab8f7bd5bf372c2f25490b73aee1be8c737ef99ca7e5fcb5`
  - `arch2_summary.json` — 21,704 bytes, SHA-256
    `0cdd34a9347bced7949dd9738985d63365b7948d6ee2f8db5b991394e65c1794`
  - `arch2_aggregate.log` — 2,210 bytes, SHA-256
    `065c37efac026aac07f6aa272a1a045599cdb0c0a633b167cb207aaf52d12173`
  - `arch2_artifacts_manifest.json` — 6,261 bytes, SHA-256
    `4e7b8d89c780b6d48b37085b2597241dc4967a15c2f5b94743fcd928d6acd946`
  - `arch2_watch.log` — 53,460 bytes, SHA-256
    `d0ebf03ed5cff82da341e60840a89357cd15587c0a67983e49ccbdc830534ab3`
  - `arch2_watch_done.json` — 1,231 bytes, SHA-256
    `bb7a146ec2a8e204d582ff8eeb3db481aa10d1aaa922a921279a78b24d8ee22a`
- Local copies remain at `...\opencode\arch2_results.tar.gz`,
  `...\opencode\arch2_summary.json`, `...\opencode\arch2_aggregate.log`,
  `...\opencode\arch2_artifacts_manifest.json`, `...\opencode\arch2_watch.log`,
  `...\opencode\arch2_watch_done.json` and `...\opencode\arch2_artifacts\`.
