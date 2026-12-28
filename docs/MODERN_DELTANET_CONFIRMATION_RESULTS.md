# Modern Block + Gated DeltaNet 3-Seed Confirmation - Results

Date: 2026-12-28. Status: **CONFIRMATION COMPLETE - FAIL (`modern_deltanet`)**.

This is a **pre-registered paired confirmation only**: it is not a release,
capability, ASI/RSI or Terminal-Bench claim. On three fresh seeds at matched
parameter count and the frozen 64-window held-out evaluation, the combined
`modern_deltanet` arm did not beat the frozen `modern` comparator by the
pre-registered margin. The earlier single-seed screen improvement (-0.013540
nats) did not replicate. The combined arm is **not promoted**; no frozen-eval
tuning or seed selection was done.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/modern-deltanet-confirmation`, hardened package
  commit `5952d74e` (independent re-audit PASS, no blocking findings; 239
  package tests passing before launch). Base commit
  `37339bec96cce382a8e98e21e942ab934c03568a`.
- Frozen config `research/modern_deltanet_confirmation_config.json`:
  SHA-256 raw and LF `12ba10b3...c6d1e0`, canonical SHA-256
  `88732fd0ab32904d07f485e79a637ffa137490198a30ae26671d39ffa0aa6a05`;
  source manifest SHA-256 `ce62080a...`; 30/30 path pins matched. Bundle
  `modern_deltanet_confirmation_bundle.tar`: 258,855 B, SHA-256
  `2e883e98fbf0efb4e55bc782380a2b08fccb62f035fe7d985175d27a375a94f8`.
- Arms (both capacity-matched within 1%): comparator `modern` (`--modern-block`,
  `--ff 2048`, AdamW, 63,027,047 params); candidate `modern_deltanet`
  (modern block + gated DeltaNet schedule `L,L,L,F,L,L,L,F`, chunk 64, conv
  kernel 4, `--ff 1870`, AdamW, TTT disabled and no Muon flags, 63,390,761
  params).
- Fresh seeds `20270102`, `20270103`, `20270104` (distinct from screen seed
  `20270101`). Paired `modern_s<seed>` comparator and candidate
  `modern_deltanet_s<seed>` trained on the pod with the identical frozen
  recipe.
- Frozen recipe: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW lr 0.0006, cosine schedule, warmup 16, causal
  SDPA, no gradient checkpointing, save_every 500; gate metric = fixed
  64-window `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda).
- Gate (fail-closed): PASS iff all 6 paired runs are VALID, all 3 per-seed
  deltas (`modern_deltanet - modern`) are strictly negative, and the mean
  delta is <= -0.01 nats (float tolerance 1e-12). Capacity match: every arm's
  actual eval.json params must equal its frozen expected count exactly.
- Pre-registration rationale: the Modern+Gated DeltaNet screen passed at
  seed 20270101 (`modern_deltanet` 3.094642 vs `modern` 3.108182, delta
  -0.013540 nats). This round re-tested that stack on three fresh seeds; the
  threshold and single-change set were frozen before launch.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-moderndeltanetconf`, huid `golden-matrix-e0`,
  id `d7c6f39d-c0bf-4ca9-ab07-1ee58b85442b`, ip `105.30.48.146`, port 20031,
  $0.25/h, cap $2.75, TTL 11h, workspace `/workspace/moderndeltanet_conf`.
- Environment `check_env`: `ok=true`, 30/30 pins, tokenizers 0.23.3,
  torch 2.12.0+cu130, Python 3.12.3; frozen corpus present. Runner PID 1124
  started 15:03:48Z; watcher PID 114124 started 15:05:18Z.
- All six runs completed and the watcher downloaded the results at
  21:22:20Z (55 files, 752,445 B extracted; 138,019 B tar). The pod was
  removed at 21:22:28Z; absence was verified with `lium ps --json` (`[]`).
  Aggregate ran at 21:22:32Z with `aggregate_rc=0`; watcher wrote
  `moderndeltanet_conf_watch_done.json` and exited.
- Checkpoints (`artifacts/*/ckpt/model*.pt`) were verified remotely before
  download and excluded from the transferred archive by design; run/eval
  JSONs and provenance files are included.

## 3. Results (per paired seed, held-out NLL nats)

| Seed | modern AdamW | modern+DeltaNet | Delta (cand - modern) | Delta bpb | Cand wall (s) | Cand tok/s |
|---|---:|---:|---:|---:|---:|---:|
| 20270102 | 3.1042277738 | 3.0975573286 | -0.0066704452 | -0.0025004374 | 4947.4 | 80,857.0 |
| 20270103 | 3.0989997871 | 3.1098918393 | +0.0108920522 | +0.0040829202 | 4951.6 | 80,788.4 |
| 20270104 | 3.0998566151 | 3.0887019113 | -0.0111547038 | -0.0041813759 | 4951.2 | 80,794.9 |

All 6 paired runs VALID (3 candidate + 3 comparator), `integrity_ok=true`,
`problems=[]`, config validation and capacity match true.

## 4. Aggregate and gate outcome

- Per-seed deltas: `[-0.0066704452, +0.0108920522, -0.0111547038]` nats;
  only 2/3 are negative (seed 20270103 is worse by +0.010892 nats), so
  `all_deltas_negative=false`.
- Mean delta: **-0.0023110323 nats (-0.0745% relative to `modern`)**;
  sample sd 0.0116519622; paired Cohen's dz -0.1983; mean delta bpb
  -0.0008662977; min delta -0.0111547038, max +0.0108920522.
- The threshold check also fails: mean delta -0.002311 is not <= -0.01
  nats (`mean_delta_lte_threshold=false`, threshold_nats -0.01).
- Mean held-out loss: comparator `modern` 3.1010280587, candidate
  `modern_deltanet` 3.0987170264; candidate mean ppl 22.1703 vs 22.2208.
- Cost/throughput (context, not gate): candidate mean wall 4950.07 s vs
  comparator 2279.93 s (ratio 2.171); candidate tok/s 80,813.4 vs 175,457.7
  (ratio 0.4606); candidate peak memory 15,226 MiB vs 9,110 MiB (ratio
  1.671).
- Params: `modern` 63,027,047, `modern_deltanet` 63,390,761 (+363,714 /
  +0.577% vs modern; both within 1% of dense 63,389,184; candidate vs dense
  +1,577 / +0.0025%).
- `gate_pass=false`; verdict **FAIL**. The frozen harness reported both gate
  conditions false; no threshold or arm was altered after seeing results.

## 5. What this does and does not claim

- It closes the combined Modern+Gated DeltaNet line as a failed pre-registered
  confirmation: the single-seed screen gain did not hold across fresh seeds,
  and the mean effect (-0.0023 nats) is far below the -0.01 nats bar. The
  combined arm is not promoted into the architecture or release path.
- It does not invalidate previous component confirmations (standalone modern
  block, modern+Muon, standalone DeltaNet hybrid, TTT residual); those remain
  separate confirmed results. It also does not test Muon on this stack.
- It makes no capability, release, ASI/RSI or Terminal-Bench claim. No
  frozen-eval tuning was done.

## 6. Artifacts, archive and verification

- Local artifacts `moderndeltanet_conf_artifacts/`: 55 files, 752,445 B;
  summary `moderndeltanet_conf_summary.json` 90,312 B SHA-256
  `21f2ad6cdac73569e3558dc78ab91f6f08785dc27bb481f2fe5db853273bf04e`;
  results tar 138,019 B SHA-256
  `079528ec6b42b295fb5baca6c2e65496656be0cf36cc27b6ae58c8245330fcc9`.
- Independent aggregate rerun to `moderndeltanet_conf_verify.json` (90,312 B
  SHA-256 `6ba86fb81d0a0ba214b51d410c6baba0bc487238e816c7ebd9d7d22fd25f9c5d`,
  rc 0) differs from the original summary only in `generated_utc`
  (21:22:32Z vs 21:57:08Z); `overall`, `integrity_ok` and `problems` are
  identical. Rerun log 6,976 B SHA-256
  `0bf5e6a91b8e2bccacce628dc9ab668b1e732bae9570e09cfb0ca453466dee6f`.
- Result meta `moderndeltanet_conf_result_meta/` (9 files, 454,711 B):
  `moderndeltanet_conf_watch_done.json` 6,256 B SHA-256
  `dddd815ce9911ed7bcfc9c483ae2d9685518b2af4a9f00b653dcad0a63433ab0`;
  `moderndeltanet_conf_artifacts_manifest.json` 10,922 B SHA-256
  `d0639f16baf43e772d5d1fd89505fa0f0b8caabcad83c24a6255e319a3ef3ec0`;
  `moderndeltanet_conf_aggregate.log` 3,490 B SHA-256
  `031fa9a1e128d5da9ed7bc243496d2bda3c0822a3ea466603969eb6083bd7361`;
  `moderndeltanet_conf_watch.log` 100,068 B SHA-256
  `457e3d34c99cf80386e2c138af48961ed2301f37936bcbbfdb51704f62e1e7d5`;
  plus `moderndeltanet_conf_results.tar.gz`, summary, verification JSON/log
  and this results doc.
- Storage Box `/atomzero-archive/2026-12-28/moderndeltanet_confirmation/`:
  `moderndeltanet_conf_artifacts/` (55 files, 752,445 B) and
  `moderndeltanet_conf_result_meta/` (9 files, 454,711 B). Recursive
  remote verification: missing `[]`, extra `[]`, size mismatches `[]`,
  SHA-256 mismatches `[]`; log
  `...\opencode\archive_moderndeltanet_2026-12-28.log` (`ARCHIVE_RC=0`,
  `ok=true` for both paths).
- Pod destroyed by watcher after successful download and `aggregate_rc=0`;
  `lium ps --json` confirmed no active pods. Confirmation-only result:
  permits recording this combined arm as not promoted, with no release claim.
