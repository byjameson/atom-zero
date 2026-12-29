# Modern Block Retention Confirmation (3-Seed Paired Non-Inferiority) - Results

Date: 2026-12-29. Status: **CONFIRMATION COMPLETE - `ALL_NONINFERIOR` (`loo_rmsnorm`, `loo_value_residual`, exploratory `loo_both`)**.

This is a **pre-registered paired retention / non-inferiority confirmation only**:
it is not a release, capability, ASI/RSI or Terminal-Bench claim. On three fresh
seeds at matched parameter count and the frozen 64-window held-out evaluation,
all three leave-one-out arms stayed **within the frozen +0.01-nat non-inferiority
margin** versus paired `modern_full`. Non-inferiority is **not** superiority and
does **not** show that RMSNorm or value residual are unnecessary or harmful, or
that the modern block is replaced; the modern block is retained as the baseline.
No frozen-eval tuning or seed selection was done. The candidate arms are
simplifications that may be considered for follow-up.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/modern-retention-confirmation`, freeze package
  commit `7c5e49eb`, base commit
  `93e12a83796cc7fbd0a6e9234607b4d1792193e4`. Package tests before launch:
  `tests/test_modern_retention_confirmation.py` 92 passed in 222.07 s
  (`modern_retention_pytest.log`), plus deterministic bundle build/verify and
  isolated CPU preflight (no GPU training at freeze time).
- Frozen config `research/modern_retention_confirmation_config.json`:
  33,053 B, SHA-256 raw and LF
  `979f7ff598d19392684fa16c495f49c42e70c3abd80a8095a10c7609a68b3a77`,
  canonical SHA-256
  `0aa815dc7bcba9da5304f3c21209606d0407d41183e9b5dcbcdb57d951e575de`;
  source manifest SHA-256
  `330dbaa15cb1422b5f96cabf8e879173d577f7740e17f597d3e67176b2ddcc87`
  (10 pinned source files, 50 bundle pins). Bundle
  `modern_retention_bundle.tar`: 352,038 B, SHA-256
  `ba04d4f0e15bcab95f007ae307929d1592e1eaead1016bd09de879015e468ac3`.
- Arms (all ff=2048, dim 768, 8 layers, 12 heads, max_seq 512, vocab 8192,
  AdamW lr 6e-4, warmup 16, causal SDPA, no gradient checkpointing; all within
  0.69% of dense reference 63,389,184; exact params required fail-closed):
  - `modern_full` comparator (`--modern-block`, 63,027,047 params;
    -0.571291% vs dense).
  - `loo_rmsnorm` primary retention candidate (explicit
    `--rope --swiglu --qk-norm --value-residual --gated-attn`, no RMSNorm,
    63,040,103 params; +13,056 / +0.020715% vs `modern_full`).
  - `loo_value_residual` primary retention candidate (explicit
    `--rope --rmsnorm --swiglu --qk-norm --gated-attn`, no value residual,
    63,027,040 params; -7 / -0.000011% vs `modern_full`).
  - `loo_both` **new pre-registered exploratory/combined arm** not present in
    the single-seed ablation (explicit `--rope --swiglu --qk-norm --gated-attn`,
    drops RMSNorm and value residual, 63,040,096 params; +13,049 / +0.020704%
    vs `modern_full`). Same frozen gate; exploratory/prospective evidence only,
    not a replicated screen.
- Fresh seeds `20270108`, `20270109`, `20270110` (preferred triple
  20270105-20270107 was scanned and 20270105 hit one rejected-mutation test
  literal, so the next contiguous unused triple was frozen; zero prior hits).
  Twelve sequential runs in frozen paired order per seed: `modern_full`,
  `loo_rmsnorm`, `loo_value_residual`, `loo_both`.
- Frozen recipe: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW cosine lr 6e-4, warmup 16, causal SDPA, no
  gradient checkpointing, log every 20, val every 100, save every 500. Corpus:
  one contiguous 1 GB prefix shard (500,000,000 uint16 tokens) of
  `byjameson/atom-zero-corpus-v6` `tokens.bin`, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  verified on the pod once and shared by all 12 runs. Gate metric: fixed
  64-window `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda), literal key `loss`.
- Gate (fail-closed): `NONINFERIOR` for a candidate iff all 12 runs VALID,
  `integrity_ok=true`, mean paired delta (`candidate - modern_full`) <= +0.01
  nats AND every one of the 3 per-seed deltas <= +0.01 nats (float tolerance
  1e-12); otherwise `RETAINED` (default retain). Any integrity problem =>
  `NO-DATA`, never `NONINFERIOR`. `loo_both` uses the same gate but is labeled
  exploratory/combined. No multiplicity adjustment; throughput, wall time and
  peak memory are descriptive context only, not gate inputs.
- Pre-registration rationale: the single-seed modern-block leave-one-out
  ablation (seed 20261226) classified only `loo_rmsnorm` (drop +0.004353 nats)
  and `loo_value_residual` (drop +0.002105 nats) as retention candidates within
  the screening +/-0.01-nat margin; this round re-tested them on three fresh
  seeds paired against `modern_full`, plus the new exploratory `loo_both` arm.
  Thresholds, arms, seeds and source pins were frozen before launch.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-modernretention`, huid `golden-shark-93`, id
  `f2339ce1-bf1b-4031-af68-557f4cc4eeba`, ip `105.30.48.146`, port 20031,
  $0.25/h, spend cap $3.50, TTL 14h (removal scheduled 14:09 UTC), workspace
  `/workspace/modernretention`; created 2026-12-29T00:09:35Z. Launch log
  confirms bundle SHA-256 `ba04d4f0...e468ac3` matched after upload, extract
  and `tokenizers==0.23.3` install succeeded, `start.sh` returned rc 0.
- Runner PID 1128 started 00:10:54Z; pins check 50/50 OK; all four arm
  preflights `compile_ok=True cli_help_ok=True`; 1 GB shard downloaded and
  verified (sha256 `ee24177e...`) at 00:26:52Z. All 12 runs completed
  sequentially on attempt 1/2 (eval attempt 1/3, no retries or resumes) between
  00:26:52Z and 07:54:49Z; runner log ends `ALL RUNS COMPLETE`, status
  `state=done`, `failed={}`, `final_validation_problems=[]`.
- Watcher started 00:12:11Z. The host rebooted / watcher stopped after
  03:33:24Z (pre-reboot watch log preserved as
  `modernretention_watch_pre_reboot.log`); the watcher was restarted at
  09:23:41Z against the same pod, saw `state=done` at 09:23:44Z, downloaded
  `modernretention_results.tar.gz` at 09:24:00Z (199,189 B), safely extracted
  96 files / 1,195,568 B at 09:24:02Z, removed the pod with `lium rm` at
  09:24:05Z, verified absence via `lium ps --json` returning `[]` at
  09:24:07Z (`pod_removed_verified=true`), ran the aggregate at 09:24:08Z
  (`aggregate_rc=0`) and wrote `modernretention_watch_done.json`.
  Note: `lium rm` printed `Removed 1 pod(s): golden-shark-93` and then exited
  rc 1 with a traceback; pod absence was independently verified by the empty
  `lium ps --json` result. No pod remains running.
- Checkpoints (`artifacts/*/ckpt/model*.pt`) were verified remotely before
  download and excluded from the transferred archive by design; run/eval
  JSONs, logs, status and provenance files are included.

## 3. Results (per paired seed, held-out NLL nats)

| Seed | Arm | Eval NLL | Delta vs `modern_full` (nats) | Delta bpb | Wall (s) | tok/s | Peak mem (MiB) |
|---|---|---:|---:|---:|---:|---:|---:|
| 20270108 | `modern_full` | 3.1012079604 | -- | -- | 2276.1 | 175,753.1 | 9,110 |
| 20270108 | `loo_rmsnorm` | 3.1047743559 | +0.0035663955 | +0.0013368746 | 2279.9 | 175,460.2 | 9,112 |
| 20270108 | `loo_value_residual` | 3.1032871902 | +0.0020792298 | +0.0007794059 | 2194.1 | 182,321.6 | 8,942 |
| 20270108 | `loo_both` | 3.1050987281 | +0.0038907677 | +0.0014584666 | 2196.7 | 182,105.8 | 8,944 |
| 20270109 | `modern_full` | 3.1032853425 | -- | -- | 2275.3 | 175,814.9 | 9,110 |
| 20270109 | `loo_rmsnorm` | 3.0967026912 | -0.0065826513 | -0.0024675276 | 2280.0 | 175,452.5 | 9,112 |
| 20270109 | `loo_value_residual` | 3.1116355695 | +0.0083502270 | +0.0031301090 | 2194.5 | 182,288.3 | 8,942 |
| 20270109 | `loo_both` | 3.0973006189 | -0.0059847236 | -0.0022433925 | 2195.6 | 182,197.0 | 8,944 |
| 20270110 | `modern_full` | 3.1002252959 | -- | -- | 2274.6 | 175,869.1 | 9,110 |
| 20270110 | `loo_rmsnorm` | 3.0953422673 | -0.0048830286 | -0.0018304187 | 2280.2 | 175,437.1 | 9,112 |
| 20270110 | `loo_value_residual` | 3.1029270366 | +0.0027017407 | +0.0010127560 | 2193.1 | 182,404.7 | 8,942 |
| 20270110 | `loo_both` | 3.0983764455 | -0.0018488504 | -0.0006930474 | 2202.0 | 181,667.5 | 8,944 |

All 12 paired runs VALID (12/12; 3/3 seeds), `integrity_ok=true`,
`problems=[]`, config validation and capacity match true, no extra artifact
directories. Peak memory is max(peak GPU, peak RSS) per run; bpb deltas are
per-seed `candidate - modern_full`.

## 4. Aggregate and gate outcome

- Comparator `modern_full` mean held-out NLL **3.1015728662** (mean ppl
  22.232911, mean bpb 1.1626343820).
- `loo_rmsnorm` (primary retention candidate): mean NLL **3.0989397715**,
  per-seed deltas `[+0.0035663955, -0.0065826513, -0.0048830286]`, mean delta
  **-0.0026330948 nats** (mean delta bpb -0.0009870239), sample sd
  0.0054357556, paired Cohen's dz -0.4844, min -0.0065826513, max
  +0.0035663955. Both gate conditions true (`all_per_seed_deltas_lte_margin`,
  `mean_delta_lte_margin`) => **NONINFERIOR**.
- `loo_value_residual` (primary retention candidate): mean NLL
  **3.1059499321**, per-seed deltas `[+0.0020792298, +0.0083502270,
  +0.0027017407]` (all three per-seed deltas positive, i.e. slightly worse
  on each seed), mean delta **+0.0043770658 nats** (mean delta bpb
  +0.0016407570), sample sd 0.0034549077, paired Cohen's dz +1.2669, min
  +0.0020792298, max +0.0083502270. Both gate conditions true (mean and all
  per-seed deltas <= +0.01) => **NONINFERIOR** within the frozen margin.
- `loo_both` (**exploratory/combined**, prospective evidence only): mean NLL
  **3.1002585975**, per-seed deltas `[+0.0038907677, -0.0059847236,
  -0.0018488504]`, mean delta **-0.0013142688 nats** (mean delta bpb
  -0.0004926578), sample sd 0.0049594017, paired Cohen's dz -0.2650, min
  -0.0059847236, max +0.0038907677. Both gate conditions true =>
  **NONINFERIOR**; labeled `exploratory_combined`, `is_exploratory=true`,
  `replicated_screen_candidate=false`, `prospective_evidence_only=true`.
- Overall verdict **`ALL_NONINFERIOR`**; `gate_pass=true` for all three
  contrasts; `primary_decisions={"loo_rmsnorm": "NONINFERIOR",
  "loo_value_residual": "NONINFERIOR"}`; `exploratory_decision="NONINFERIOR"`;
  `noninferior_candidates=[loo_rmsnorm, loo_value_residual, loo_both]`;
  `retained_candidates=[]`; `no_data_candidates=[]`.
- **Gate semantics (explicit):** non-inferiority means staying within the
  frozen +0.01-nat margin relative to paired `modern_full`; it is **not** a
  significance test, **not** a superiority claim, and **not** proof that
  RMSNorm or value residual is unnecessary or harmful. `loo_value_residual`
  was worse on all three seeds yet still passed because every delta and the
  mean stayed below +0.01 nats. No multiplicity adjustment across the three
  contrasts. `loo_both` is a new exploratory/combined arm, not a replicated
  screen.
- Descriptive cost/throughput (not gate inputs; candidate vs comparator):
  mean wall `loo_rmsnorm` 2280.03 s (ratio 1.0021), `loo_value_residual`
  2193.90 s (0.9642), `loo_both` 2198.10 s (0.9661) vs `modern_full`
  2275.33 s; mean tok/s 175,450.0 (0.9979), 182,338.2 (1.0371), 181,990.1
  (1.0351) vs 175,812.4; mean peak memory 9,112 MiB (1.0002), 8,942 MiB
  (0.9816), 8,944 MiB (0.9818) vs 9,110 MiB.
- Params/capacity: all 12 actual `eval.json` / `run.json` / checkpoint params
  match expected exactly: `modern_full` 63,027,047, `loo_rmsnorm` 63,040,103,
  `loo_value_residual` 63,027,040, `loo_both` 63,040,096; all within 1.0% of
  dense reference 63,389,184 (-0.571291%, -0.550695%, -0.571303%, -0.550706%);
  paired capacity deltas vs `modern_full` +13,056, -7, +13,049 params
  (reported, not tuning gates).

## 5. What this does and does not claim

- It records a passed pre-registered **retention / non-inferiority** gate on
  three fresh paired seeds for the two ablation retention candidates and the
  new exploratory combined arm: all stayed within the frozen +0.01-nat margin
  versus paired `modern_full` at the frozen 400,031,744-token recipe and fixed
  64-window held-out evaluation.
- It does **not** establish superiority or statistically significant
  improvement, and does **not** show that RMSNorm, value residual, or both are
  unnecessary or harmful. `NONINFERIOR` only means the observed loss difference
  stayed within the pre-registered +0.01-nat margin on these three seeds.
- The modern block remains the retained baseline (`modern_full`); no
  architecture default was changed and no candidate is promoted into the
  release path here. The candidate arms are recorded as simplifications that
  may be considered for follow-up (with `loo_both` prospective/exploratory
  only), without any release, capability, ASI/RSI or Terminal-Bench claim.
- No frozen-eval tuning, seed dropping, outcome-driven reruns or threshold
  changes were done; all runs were attempt 1 and no run was dropped. Seeds
  20270108-20270110 are small in number (3) and no multiplicity adjustment is
  applied across the three contrasts.
- Checkpoints were excluded from the transferred archive by the frozen
  watcher policy after remote existence verification; the archive contains
  run/eval JSONs, logs, status and provenance files. Publishing remains
  local-only.

## 6. Artifacts, archive and verification

- Local artifacts `modernretention_artifacts/`: 96 files, 1,195,568 B (12 run
  directories with `run.json`, `eval.json`, train/eval console logs,
  `ckpt/train_log.jsonl`, `resume_meta.json`, `train_spent_seconds.json`, plus
  `corpus_meta.json`, `pod_summary.json`, `runner.log`, `status.json`,
  `runner.out`, `driver.pid`, `pins.json`, bundled `research/` files).
  Manifest `modernretention_artifacts_manifest.json` 18,734 B SHA-256
  `426f7494711fa6d238e90d1bf66eef0f592c41b3e91f21f921637129b161cd9b`
  (96/96 files and bytes independently re-hashed: 0 missing, 0 extra,
  0 mismatches). Archive `modernretention_results.tar.gz` 199,189 B SHA-256
  `c0e61fb9b680a8772936284b1d6e45aaeb23153c5ce17523fa1248da43ec5f7c`
  (96 members, 1,195,568 B, byte-identical to the extracted tree).
- Summary `modernretention_summary.json`: 202,489 B SHA-256
  `76ed2b3cb3fc2160a3247dad0d11bac20b509add8eb063f6387b3c09e8e7bd1f`
  (generated 2026-12-29T09:24:08Z). Independent aggregate rerun to
  `modernretention_verify.json` (202,418 B SHA-256
  `bb4ccd203bd341bb0bf0466c1a7ab75df49630c80047bbc9dd6f142f93512387`,
  rc 0) differs from the summary only in `generated_utc`
  (09:24:08Z vs 09:29:21Z) and the path-only `config_path` string; `overall`,
  `integrity_ok`, `problems`, `aggregate`, `contrasts` and all run metrics are
  identical. An independent verifier recomputed all 12 runs, deltas, means,
  sd, dz, gate booleans, params/config subsets, source pins (10/10 git blobs
  at base commit), config/source-manifest hashes and manifest/tar hashes and
  matched the summary with 0 problems (`modernretention_independent_verify.json`
  13,787 B SHA-256
  `a32ca142695c8196387ce86902c1cc746ec7cd588087fa9ff88c68a4f8610b1d`).
- Result meta inputs: `modernretention_watch_done.json` 18,369 B SHA-256
  `765483aea574fca4d7083f74174f740335819626782e7c1191b96d73a10ab5e0`;
  `modernretention_aggregate.log` 3,337 B SHA-256
  `1b040c2e561a46ad2fb57626e1bc28f4a997641c98a368f3eee738f06839e2c6`;
  `modernretention_watch.log` 52,567 B SHA-256
  `5d368cafdf09424bfab031881d7ffe142e0c53e217764c0f9a17517f61932552`;
  `modernretention_watch_pre_reboot.log` 50,755 B SHA-256
  `de4c183c0276ce895ec26e7242fc70aa90f7da38008b7f9c583549f53fe9033e`;
  `lium_modernretention.json` 1,232 B SHA-256
  `9cf8deadff9266684f42ebbade8d5e3d6f04aa601d272c3d2c16cdcb82d20b14`;
  `run_modernretention_launch.log` 29,934 B SHA-256
  `47a51001e5880767779a6dee1bf2ad04cb5aee70a598701c5273e244cb12a92c`.
- Storage Box `/atomzero-archive/2026-12-29/modernretention_confirmation/`:
  `artifacts/` (96 files, 1,195,568 B; all downloaded artifact files) and
  `result_meta/` (23 files, 1,291,562 B; manifest, summary,
  aggregate log, watch done/log/pre-reboot/stdout/stderr, pod info and launch
  log, config, prereg, this results doc, bundle build files, verify outputs and
  computed `archive_summary.json`). Archive via `research/archive_to_storage.py`
  with `ok: true` and per-file remote byte-size verification; log
  `...\opencode\archive_modernretention_2026-12-29.log`. Recursive remote
  verification: 119 files, 2,487,130 bytes, missing `[]`, extra
  `[]`, size mismatches `[]`, SHA-256 mismatches `[]`; log
  `...\opencode\archive_modernretention_2026-12-29_verify.log`.
- Pod `atomzero-modernretention` (`golden-shark-93`) destroyed by the watcher
  after successful download and `aggregate_rc=0`; `lium ps --json` returned
  `[]` and confirmed no active pod. Confirmation-only result: the modern block
  is retained, and the three candidate simplifications are recorded as
  within-margin on these seeds with no release claim.
