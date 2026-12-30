# Scale Protocol S2 63M Control Results (corpus-v6, 2.532B tokens)

Status: **S2 63M control VALID**; paired gate **pending S2 126M** (not a GO/NO-GO decision by itself).
Date: 2026-12-30 (pod launched 2026-12-29T22:31:13Z, training finished 2026-12-30T02:57:45Z, pod removed 2026-12-30T02:58:14Z).
Harness: `scale_protocol`; phase key: `s2_63m`; name: `scale_protocol_s2_63m_20261229`.
Seed: **20270317** (frozen S2 screen seed). No tuning on frozen eval.

## 1. Decision and gate status

The pre-registered S2/S3 paired scale gate is defined on the **paired** difference
`delta = fresh_macro_nll(126M@2.532B) - fresh_macro_nll(63M@2.532B)`:
**PASS (PROMOTE)** iff both paired runs are VALID, finite, exact
schema/config/pin/params/seed/corpus/eval-manifest/sampler exclusion, all 8 slices
scored and hash-verified, E0 co-primary finite/valid, and
`delta <= -0.05 + 1e-12` nats; otherwise **NO-GO**; any mismatch/non-finite is
**NO-DATA** (never PASS).

This result covers only the **S2 63M control** half of that pair. The frozen
precondition requires the 63M control to be VALID before launching S2 126M; it
is VALID. The local aggregate for this single-phase watcher therefore reports
`aggregate.result = "PHASE_VALID_PENDING_PAIR"` and `aggregate.gate = null`
with `problems = []`; it does **not** claim PASS or NO-GO. The paired gate is
evaluated by the S2 126M watcher against this archived control. At finalization
time S2 126M (lr 0.02 variant selected by S1 `SELECT_LR002`) was still running;
this document does not pre-judge its outcome and records no scale promotion,
capability, ASI/RSI or release claim (`claims = "none"`).

- Frozen primary metric: **`fresh_macro_nll` = 1.9071544044030209** nats
  (BPB 0.7924339488133093; equal-weight macro mean over six fresh domain
  slices: code, fineweb_far, math, smoltalk, ultrachat, wikitext).
- Required co-primary: **`e0_nll` = 2.8336922079324722** nats
  (BPB 1.0622184714119178; ppl 17.008142635347717 on `e0_shard_last64`).
- Diagnostic only (not in primary macro, not used for tuning):
  `dev_fineweb` = 2.798429539427161 nats (BPB 1.0658095046406861).

## 2. Frozen protocol and exact configuration

- Model: Modern block preset, vocab 8192, seq 512, **8 layers, dim 768, 12 heads
  (head_dim 64), SwiGLU ff 2048**, RoPE + RMSNorm + QK-norm + value residual +
  gated attention, causal SDPA; no TTT, no speedrun tricks (smear/U-Net/bigram),
  no GDN/hybrid, no learned absolute positional embedding, no logit softcap.
  Exact parameter count **63,027,047**, matching the frozen iso-token 63M
  reference and prereg formula (CPU audit in preflight).
- Recipe: Muon `--modern-block --causal-sdpa --optimizer muon --muon-lr 0.02
  --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`;
  AdamW fallback group lr 6e-4, betas (0.9, 0.95), wd 0.1, eps 1e-8; warmup 16
  cosine to 0.1x over 19,317 steps; grad clip 1.0; fp16 autocast + GradScaler;
  batch 32 x grad_accum 8 = 131,072 tokens/step; `--no-checkpoint` retained
  (batch path `batch32xaccum8_nocheckpoint`, no memory/OOM fallback triggered).
- Schedule: **19,317 steps** x 131,072 = **2,531,917,824 tokens** over
  corpus-v6; checkpoint saved at step **19,317** / seen 2,531,917,824.
- Corpus-v6: 12,000,007,500 bytes, 6,000,003,750 uint16 tokens, SHA-256
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`;
  corpus verified on the pod (`corpus_verified = true`, ridge check free disk
  91.99 GiB). Scale sampler exclusion of all 8 frozen eval ranges was active
  via the frozen wrapper and pinned trainer source.
- Frozen scale eval (`mode = "frozen_scale_slices"`): all 8 pinned slices
  scored fail-closed with manifest SHA-256
  `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`;
  `frozen_eval_slices_scored = true`, `all_finite = true`, `problems = []`.

## 3. S2 63M result (seed 20270317, 19,317 steps)

Training wall time (trainer `elapsed_s`): **15,428.88 s** (~4.286 h) including
the frozen eval; training throughput over the run was in the healthy range
(watcher min 97,699.9 tok/s, peak 167,741.4 tok/s; no abort trigger), peak GPU
memory **9,108 MiB**. The watcher ran with a $3.50 hard budget cap and 10 h
TTL; the Lium pod was created with `spend_cap_usd` **$3.00** (launch log
`cap=3.0`) and TTL 10 h (`removal_scheduled_at` 2026-12-30T08:31:13Z).
Actual pod uptime was ~4.45 h including corpus setup, and spend stayed below
both caps. Watcher monitors: 475 polls, 0 SSH errors, states seen downloading
-> training -> complete.

| Metric | Value |
| --- | ---: |
| `fresh_macro_nll` (primary) | **1.9071544044030209** nats |
| `fresh_macro_nll` BPB | 0.7924339488133093 |
| `e0_nll` (co-primary) | **2.8336922079324722** nats |
| `e0_nll` BPB / PPL | 1.0622184714119178 / 17.008142635347717 |
| `dev_fineweb` diagnostic NLL / BPB | 2.798429539427161 / 1.0658095046406861 |
| Final train loss (last row, step 19,317) | 2.3182 |
| Steps / tokens | 19,317 / 2,531,917,824 |
| Params | 63,027,047 |
| Trainer elapsed | 15,428.88 s |
| Peak GPU memory | 9,108 MiB |
| Final checkpoint | step 19,317 / seen 2,531,917,824, 646,379,616 bytes |

Per-slice results (all 8 frozen slices, token-mean CE):

| Slice | NLL (nats) | BPB | Role |
| --- | ---: | ---: | --- |
| `fresh_code` | 0.9165064683184028 | 0.6883660923992106 | primary macro |
| `fresh_fineweb_far` | 2.859467726200819 | 1.0802577844183836 | primary macro |
| `fresh_math` | 1.0845773164182901 | 0.5004788690934132 | primary macro |
| `fresh_smoltalk` | 1.685332341119647 | 0.6335354970550073 | primary macro |
| `fresh_ultrachat` | 2.093301299959421 | 0.7526388157852891 | primary macro |
| `fresh_wikitext` | 2.8037412744015455 | 1.0993266341285517 | primary macro |
| `e0_shard_last64` | 2.8336922079324722 | 1.0622184714119178 | co-primary (required) |
| `dev_fineweb` | 2.798429539427161 | 1.0658095046406861 | diagnostic only |

Exact slice files and manifest are pinned in the source package; per-slice
token ranges, SHA-256 pins, ppl and token counts are recorded in
`artifacts/s2_63m/eval.json`.

## 4. Artifacts and provenance

Local run artifacts (11 files, 477,125 bytes) packaged in
`s2_63m_results.tar.gz` (94,991 bytes, deterministic watcher result tar):

- `artifacts/s2_63m/summary.json` (4,805 B): status VALID, frozen eval summary,
  checkpoint metadata and no-claim flags.
- `artifacts/s2_63m/eval.json` (9,618 B): 8-slice frozen eval, `all_finite=true`,
  `frozen_eval_slices_scored=true`, `problems=[]`.
- `artifacts/s2_63m/run.json` (6,799 B): phase/seed/config/corpus/params,
  `batch_path_used=batch32xaccum8_nocheckpoint`, steps/tokens, final loss.
- `artifacts/s2_63m/checkpoint_meta.json` (1,750 B): exact checkpoint metadata
  and SHA-256 `a7e0874288a2128b8326e4d48489636cc76375e07a953fbb12470f3282815978`,
  bytes 646,379,616, step 19,317, seen 2,531,917,824.
- `artifacts/s2_63m/train_log.jsonl` (214,228 B, 1,933 rows) and
  `train_batch32xaccum8_nocheckpoint.out` (215,389 B): training trace; last
  logged step 19,317, last loss 2.3182.
- `artifacts/s2_63m/eval.out` (9,619 B), `status_s2_63m.json` (3,681 B),
  `artifacts/s2_63m/sampler_batch32xaccum8_nocheckpoint.json` (2,437 B),
  `artifacts/preflight_s2_63m.json` (5,095 B), `runner.log` (3,704 B).

Frozen config/protocol hashes (raw LF SHA-256, file has no CRLF):

- `research/scale_protocol_s2_63m_config.json`: raw/LF
  `4e61f1be362a122df5be1ec955174762e790fb55a11dcb77d386c7f7fb5d893b`,
  canonical JSON
  `085283591195567b5d5557d64e773dee6a4c1be5dca1d83c165cdf3aafdd4df6`
  (same values recorded by the run).
- `research/scale_protocol_s2_126m_config.json`: raw/LF
  `708d49d387196512c43d5e40f1fff39a0834c3b24aa05c39011be5cbf6454856`,
  canonical `517c3beed22f5c32a020d5fd262844881ddf5cd841dcf3623b6099c62c3310f9`.
- Prereg `docs/SCALE_PROTOCOL_PREREG.md`: `e2cfd50e46ad83a0b808e8f7c7b87907dbda83ba6c4c2a13381a4d27b2fe10a4`.
- Eval manifest: `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`.
- S1 frozen decision doc `docs/SCALE_PROTOCOL_S1_RESULTS.md`:
  `2527ec54273d570a7b80f7529efcc018f350dbb5f7aa6e270f9912ccab6ea6a1`;
  S1 selected default **lr 0.02** (`SELECT_LR002`), so S2 uses the primary
  `s2_63m` / `s2_126m` variant, not the lr001 alternate.
- Watcher launch tar `scale_protocol_bundle.tar`: raw SHA-256
  `13b3766342db6407fcd16a6de42b0ee22d0af2718d5cc64756393a2f8a29da55`
  (556,777 B).

Preflight evidence (`preflight_s2_63m.json`): `ok=true`, no errors, exact CPU
parameter audit 63,027,047, pinned source closure, eval/slice hashes, seed-scan
zero-collision receipt and config pins verified; remote corpus check was
required and satisfied on the pod (`corpus_verified=true`). Runner performed
frozen eval fail-closed and recorded no problems.

## 5. Operational provenance and validation checks

- Pod: `atomzero-scale126m-s2-63m`, id `bc0760fd-1085-49a8-9cdd-2480b805e3e6`,
  huid `golden-matrix-bb`, ip `94.70.140.195:20098`, RTX 4090, $0.30/h, Lium
  pod cap $3.00 (`spend_cap_usd`) and watcher budget cap $3.50, TTL 10 h;
  created 2026-12-29T22:31:13Z via the pinned bundle and frozen start script.
  Finished 2026-12-30T02:58:14Z.
- Watcher: `research/scale_protocol_watch.py --phase s2_63m`; 475 polls, 0 SSH
  errors; status observed downloading -> training -> complete; pod destroyed
  at 02:58:14Z and absence verified by `lium ps --json`
  (`pod_removed_verified=true`, `lium_ps_absent=true`; no unrelated pods
  touched).
- Watch done/receipt local SHA-256
  `b6cf703a0cff894d582c0017311a67dda53ebb34d53d772d5f4f99410f45f5cc`
  (`s2_63m_watch_done.json` and `receipts/s2_63m_receipt.json` are the same
  receipt object); result tar SHA-256
  `c5d6805b4fbc4a6b837c83a95b1cdf6963f5a9dcde4dd1d43314baebd798d65a`.
  Watcher downloaded 12 files = 11 result artifacts (477,125 B) + result tar
  (94,991 B) = 572,116 B, with per-file SHA-256 verification; tar member bytes
  equal the extracted files (verified).
- Local aggregate (`aggregate_s2_63m.json`): `result =
  "PHASE_VALID_PENDING_PAIR"`, `gate = null`, `problems = []`; no GO/NO-GO
  decision yet (paired 126M artifact not yet archived). Watcher did not download
  the 646 MB checkpoint for
  S2 63M control (prereg only downloads final checkpoints for 126M phases);
  checkpoint metadata and remote SHA-256 are recorded, and no checkpoint bytes
  were archived locally.
- Independent finalization checks in
  `research/results/scale_protocol_s2_63m_finalization_receipt.json` cover
  strict JSON parsing, schema/hash pins, summary/eval/run/checkpoint metadata
  agreement, exact params/steps/tokens, all-slice finiteness and primary macro
  recomputation, train-log finiteness, tar member equality, watcher receipts,
  and read-only pod-absence and budget checks.

## 6. Archive

Verbatim evidence archived to the Hetzner Storage Box under
`/atomzero-archive/2026-12-30/scale_protocol_s2_63m/`:

- `artifacts/`: the 11 extracted result artifacts (477,125 B total), covered
  by the per-file SHA-256 manifest in `result_meta`.
- `result_meta/`: this results doc, finalization receipt, verification report,
  prereg/S1 docs and receipts, frozen configs/umbrella/eval manifest/seed
  receipt/source manifest, package scripts/tests, watcher logs, launch logs,
  result tar, watcher done/receipt and aggregate.

The archive manifest and fixed-point count/bytes records are included under
`result_meta/`. Recursive remote SHA-256 verification was performed after
upload; its result and the final merge/ledger commits are recorded in
`docs/STORAGE_2026-12-30.md`.

## 7. No-claim

This is a single-seed 63M control run for a scale-protocol screen. It is not a
promotion, capability, ASI/RSI or release claim, and does not establish that
the 126M model beats 63M. The paired S2 126M run and its pre-registered
`delta <= -0.05` gate are required before any scale decision; S3/S4 remain
conditional on the paired gate and budget. No tuning was performed on the
frozen eval slices.
