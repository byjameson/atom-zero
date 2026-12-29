# Multi-Scale Causal Depthwise Convolution (`msconv_local`) 3-Seed Confirmation - Results

Date: 2026-12-29. Status: **CONFIRMATION COMPLETE - FAIL (`msconv_local`; valid data, frozen gate not met, not promoted)**.

This is a **pre-registered paired confirmation only**: it is not a release,
capability, ASI/RSI or Terminal-Bench claim. On three fresh paired seeds at
matched ~63M capacity and the frozen 64-window held-out evaluation, all 6 runs
were VALID and all 3 per-seed deltas were negative, but the mean paired delta
was **-0.0077049434 nats**, short of the frozen **-0.01 nats** threshold by
**0.0022950566 nats**. The frozen gate therefore **FAILED** (`gate_pass=false`,
`verdict=FAIL`); `msconv_local` is **not promoted**, the `msconv_3scale`
confirmation config was never launched (it failed the screen), and the
confirmed Modern block + Muon control is retained. No frozen-eval tuning,
retry, seed change or threshold change was done. Results below were
independently recomputed from the downloaded raw `run.json`/`eval.json`
artifacts and the exact frozen aggregate was re-run for parity (105/105 checks
passed, zero discrepancies).

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/multiscale-causal-conv`, feature/implementation
  commit `ce8c6aa4e76cede685c78f94cf3a32e2059fac04` (`feat: add opt-in
  multi-scale causal depthwise conv (--ms-conv)`), freeze-package commit
  `e047862abaf7ffc9b12c6b18bfbe70a0a40a9bda` (`research: freeze multiscale
  causal conv screen + confirmation package`), base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`; worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/multiscale_causal_conv_wt`.
  Publishing remains local-only.
- The confirmation pre-registration is **Phase B** of the frozen
  [`MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md`](MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md)
  (24,837 B, LF/raw SHA-256
  `fe53b6c9856e9b084c3ad3d47ac399a52762a5f9e0a86f293cf198f90d3a6eb6`), frozen
  before the screen launched; there is no separate confirmation prereg file
  because the screen and both candidate confirmation configs were frozen
  together in the same package. The Phase A screen result that selected this
  candidate is in [`MULTISCALE_CAUSAL_CONV_SCREEN_RESULTS.md`](MULTISCALE_CAUSAL_CONV_SCREEN_RESULTS.md)
  (21,788 B, LF/raw SHA-256
  `1e39c26a75d59fc092df59053c438300a8bc15ff6423d7c1b0f973fb198f5307`;
  recorded during finalization from frozen screen evidence because no screen
  results doc was committed at freeze/launch time). The frozen screen summary
  (`multiscale_conv_screen_summary.json`, 58,591 B, SHA-256
  `ad8e480194e5512454e59836373456ee174bbf81d2a588a546179243b3a323e5`) had
  `verdict=CANDIDATE_SELECTED`, `selected_candidate=local`,
  `selected_arm=msconv_local` (screen delta -0.0129884891 nats on seed
  20270216; `msconv_3scale` -0.0076436922 nats failed), so only the pre-frozen
  `local` confirmation config was launched.
- Frozen config hashes (all re-verified from branch files, artifact copies,
  bundle pins and summary; all LF-only with no BOM, so raw SHA-256 equals LF
  SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/multiscale_conv_confirm_local_config.json` | 23,992 | `d80e1ad2715acea56269d6b43a1db9ac1bea63f6bcf6ad8e6b866b0e81d5b5f2` | `05971003c4d7bac9ccf6c727a62203758cf299b1bba7cb553bc895d15bf2ca49` |
  | `research/multiscale_conv_config.json` (umbrella) | 8,063 | `1265cb419109dde87f4bdf84b952bfeea36085a6d85d98f90846cfb3512624f2` | `a09cb680d6163fcce296c92d0ffa655141520d61d8b9ca20b39374b36d6aff5c` |
  | `research/multiscale_conv_screen_config.json` (Ph. A) | 28,579 | `ea39007e35010affe4f8d001a0738c60f58b6529f24c5708d0fe240eb8b15384` | `2903ac3a8597b3ce7411f92fee4f31147b4803150f1bc2925c34741f29c0b06a` |

  The other pre-frozen Phase B config
  (`multiscale_conv_confirm_3scale_config.json`, 24,050 B, LF
  `2cf1e0b685c1937629b9c4dec865525f1ae9136ef6ae6ec392ffb895988bcf4b`, canonical
  `b4cceecf09b077533073fa07f54bddc0404a47a5d085eeb07360d62e6176f93d`) was
  **not launched** because `3scale` failed the screen.
- Source manifest canonical SHA-256
  `25ab3bb0e2b8533e951eee6c2eced87c9da9f40605b9ab48a2f83d5866f18d26`
  (10 pinned arm source files at `ce8c6aa4`: `src/atomzero/__init__.py`,
  `transformer.py`, `lora.py`, `gated_deltanet.py`, `muon.py`,
  `ttt_memory.py`, `research/__init__.py`, `train_dense_lm.py`,
  `eval_pretrain.py`, `adapter_runtime.py`; each git blob SHA-1 and LF SHA-256
  re-verified from `git cat-file blob`). Frozen bundle
  `multiscale_causal_conv_bundle.tar`: 336,409 B, SHA-256
  `4d831dc5b1a02f0b0ba4e530d0576b9861e566c9f6eac91e14eaac3cb095f846`;
  build metadata `multiscale_causal_conv_build_meta.json`: 36,398 B, SHA-256
  `c3e0d3dce3f1f4928f9da1885ab8fd7cba229064f85a3318e66d76eeff5d2089`;
  `multiscale_causal_conv_bundle_sha256.txt`: 2,043 B, SHA-256
  `3ffe248280bcb860dbc6513e562cbc0f3b0e602f4d4559ee0c250d900d2742a8`;
  `pins.json`: 37,103 B, SHA-256
  `07b59c5f96c6f74cdb9013ebcb0da6e660f07b12e655f344ad6738466b789684`,
  43/43 pinned files verified against the bundle directory.
- Seeds: confirmation **20270217, 20270218, 20270219** (screen seed 20270216).
  The frozen 2026-12-29 fail-closed scan found zero operational references to
  these seeds; a finalization read-only scan of main/worktrees found only the
  packages' own files plus coarse planning-range prose (`20270204-20270223`) in
  other packages' `reserved_seeds_avoided` metadata (no config, run_order,
  result or fixture assignment). No shift, pairing change or seed dropping.
- Confirmation design: two arms x 3 fresh paired seeds = **6 sequential runs**
  on one RTX 4090 pod, frozen order per seed comparator `modern_muon_control`
  first, then candidate `msconv_local`:

  | Arm | Role | `ms_conv` / ff | Conv params | Expected params | Delta vs control | Muon flags |
  | --- | --- | --- | ---: | ---: | ---: | --- |
  | `modern_muon_control` | comparator (confirmed Modern block + Muon lr 0.02) | `none` / 2048 | 0 | **63,027,047** | 0 (0.0%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `msconv_local` | candidate (Modern block + Muon + local causal conv, dilation 1) | `local` (1) / 2047 | 24,576 (3,072 x 8 layers) | **63,033,191** | **+6,144 / +0.009748%** | same Muon flags |

  **Capacity note (verified):** comparator params are **63,027,047** and the
  candidate `msconv_local` params are **63,033,191**, not 63,027,047. The
  capacity criterion is fail-closed: exact frozen expected count on
  `eval.json`/`run.json`/checkpoint for every run (CPU `TransformerLM.from_config`
  reconfirmed 63,027,047 / 63,033,191 and exact config subsets during
  finalization) and within the frozen 0.5% tolerance of control baseline
  63,027,047. Conv weights are 3D depthwise `(dim,1,4)` zero-initialized via an
  RNG-free override, so shared trunk init is identical and conv stays on AdamW
  (never Muon). All arms use 8 layers, dim 768, 12 heads, vocab 8192, max_seq
  512, Modern block preset (`--modern-block`: RoPE, RMSNorm, SwiGLU, QK-norm,
  value residual, gated attention), `causal_sdpa=true`, no gradient
  checkpointing; only `--ms-conv` mode/dilations and the capacity-matching `ff`
  differ.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  **400,031,744 tokens**; AdamW fallback lr 6e-4 cosine, Muon base lr 0.02
  momentum 0.95 Nesterov on NS steps 5 wd 0.1 scale standard, warmup 16,
  log/val/save 20/100/500; pinned 1 GB corpus-v6 shard (1,000,000,000 B,
  500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2 max_id 8191 out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key).
- Frozen gate (fail-closed): let `delta_s = eval_loss(msconv_local, s) -
  eval_loss(modern_muon_control, s)`. **PASS** iff all 6 expected paired runs
  are VALID AND all 3 per-seed `delta_s < 0` strictly AND `mean(delta_s) <=
  -0.01 + 1e-12` nats. **FAIL** (valid data, gate not met) if all 6 runs are
  VALID and at least one condition fails; **NO-DATA** on any missing/extra/
  duplicate/corrupt/tampered/config/hash/CLI/corpus/params/eval-config failure
  (never PASS, never promotes). Seeds are never dropped; no outcome-driven
  reruns or per-arm tuning; throughput/wall/peak memory are descriptive only,
  not gate inputs. On PASS the candidate would be promoted/proposed for
  follow-up; on FAIL/NO-DATA the confirmed Modern+Muon control is retained.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-msconv-confirm`, huid `lunar-eagle-5f`, id
  `d68d8e23-527a-4919-ab77-61e3283f57b4`, ip `105.30.48.146`, port 20026,
  $0.25/h, workspace `/workspace/multiscalecausalconv`; TTL 14 h (removal
  scheduled `2026-12-30 03:52 UTC`), `lium up` printed `Budget $5.50 at
  $0.25/h` (`lium_up_atomzero-msconv-confirm.json`, 6,570 B UTF-16LE, SHA-256
  `d44c663409a993293191928cac81ea1259288911cd1c2e745be93ad84479df84`). Actual
  pod spend cap was **$3.50** (launch log `cap=3.5`, pod info
  `spend_cap_usd=3.5`), below the frozen `$5.50` planning ceiling; not a gate
  input (see Warnings).
- Launch log `run_multiscale_conv_confirmation_local_launch.log` (UTF-16LE,
  27,698 B, SHA-256
  `b4b2b756e251cd159d415278251f8fe7f29ab3a3053736775276943588ed79d4`):
  `UP_EXIT=0`, pod identity above, `SSH_READY attempt=1`, `SCP attempt=1 rc=0`,
  bundle SHA-256 verified local=remote
  `4d831dc5b1a02f0b0ba4e530d0576b9861e566c9f6eac91e14eaac3cb095f846`,
  `EXTRACT_OK attempt=1`, tokenizers 0.23.3 installed, `START rc=0`;
  extracted-bundle `check_env` after START: `ok=true`, errors `[]`,
  `cuda_available=true`, `cuda_device=NVIDIA GeForce RTX 4090`,
  `python=3.12.3`, `torch=2.12.0+cu130`, `numpy=2.5.4`,
  `tokenizers=0.23.3`, umbrella hashes match, free disk 183.29 GB.
  Pod info `lium_multiscale_conv_confirmation_local.json` (UTF-8 BOM, 1,741 B,
  SHA-256 `8999326bf10a40ab344df897d27aa73ba28700f1f87ae554517d2bbbb0d3d60d`):
  `atomzero-msconv-confirm`, id/huid/ip/port above, status RUNNING,
  `spend_cap_usd=3.5`, `price_per_hour=0.25`.
- Runner started `2026-12-29T13:54:22Z` (`pins check OK files=43 phase_key=
  confirmation_local config_sha=d80e1ad2...`); preflight compile + `--help`
  passed for both arms; 1 GB shard downloaded/verified at
  `2026-12-29T14:05:29Z` (one initial range-download retry `IncompleteRead`
  before training, then verified bytes 1,000,000,000; tokens 500,000,000;
  min_id 2; max_id 8191; out_of_vocab 0; pinned SHA-256). All 6 runs completed
  sequentially on first attempts (train 1/2, eval 1/3, no retries/resumes):
  `modern_muon_control_s20270217` 14:05:29Z-14:46:42Z (wall 2,465.2 s),
  `msconv_local_s20270217` 14:46:42Z-15:33:18Z (wall 2,789.8 s),
  `modern_muon_control_s20270218` 15:33:18Z-16:14:27Z (wall 2,463.6 s),
  `msconv_local_s20270218` 16:14:27Z-17:01:03Z (wall 2,789.5 s),
  `modern_muon_control_s20270219` 17:01:03Z-17:42:12Z (wall 2,463.6 s),
  `msconv_local_s20270219` 17:42:12Z-18:28:46Z (wall 2,787.7 s). Runner logged
  `ALL RUNS COMPLETE` at 18:28:46Z; `pod_summary.json` completed all 6 in order,
  `failed={}`, `final_validation_problems=[]`,
  `finished_utc=2026-12-29T18:28:46Z`; `status_confirmation_local.json`
  `state=done`, `error=null`, `failed={}`, `run_index=6`, `total_runs=6`,
  `step=3052`, `tokens=400031744`, `updated_utc=2026-12-29T18:28:46Z`.
- Watcher started `2026-12-29T13:55:21Z` (`WATCH_START`); observed `state=done`
  at 18:29:08Z, `RUN_DONE` 18:29:19Z, download ok bytes 96,186 at 18:29:30Z,
  extracted 51 files / 533,675 B at 18:29:31Z; removed pod at 18:29:36Z
  (`Removed 1 pod(s): lunar-eagle-5f`; known lium post-removal traceback
  rc=1), verified exact pod absence via `lium ps --json` rc=0 at 18:29:41Z
  (`pod_removed_verified=true`; snapshot contains other pods such as
  `atomzero-config2-confirm` and no target identity), ran aggregate rc=0 at
  18:29:41Z, wrote `multiscale_conv_confirmation_local_watch_done.json`
  (`ts=2026-12-29T18:29:41Z`), and logged `WATCH_DONE`. No Lium API calls or
  pod actions were made during finalization; active pods
  (`atomzero-modernttt`, `atomzero-config2-confirm`) and all other pods were
  untouched.
- Final checkpoints (`artifacts/confirmation_local/<run_id>/ckpt/model.pt`)
  were checked remotely for existence/non-empty size and excluded from download
  by frozen watcher policy (`excluded_patterns` = `artifacts/*/*/ckpt/model*.pt`,
  `artifacts/*/ckpt/model*.pt`); local artifacts contain `run.json`, `eval.json`,
  train/eval console logs, `ckpt/train_log.jsonl`, `resume_meta.json`,
  `train_spent_seconds.json`, `corpus_meta.json`, `pod_summary.json`,
  `runner.log`, `pins.json`, `research/` configs, driver pid/out and status JSON;
  no checkpoint weights.

## 3. Results (per paired seed, held-out NLL nats)

| Seed | Arm | Eval NLL | Delta vs comparator (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20270217 | `modern_muon_control` | 2.9428103491663933 | 0 (ref) | 0 (ref) | 18.9690812 | 2465.2 | 162,271.52 | 9,110 |
| 20270217 | `msconv_local` | 2.935182422399521 | -0.007627926766872406 | -0.0028593524334323828 | 18.8249369 | 2789.8 | 143,390.83 | 8,928 |
| 20270218 | `modern_muon_control` | 2.9457441568374634 | 0 (ref) | 0 (ref) | 19.0248146 | 2463.6 | 162,376.91 | 9,110 |
| 20270218 | `msconv_local` | 2.93697577342391 | -0.008768383413553238 | -0.0032868562083858688 | 18.8587269 | 2789.5 | 143,406.25 | 8,928 |
| 20270219 | `modern_muon_control` | 2.940623462200165 | 0 (ref) | 0 (ref) | 18.9276433 | 2463.6 | 162,376.91 | 9,110 |
| 20270219 | `msconv_local` | 2.933904942125082 | -0.006718520075082779 | -0.002518458463599771 | 18.8009038 | 2787.7 | 143,498.85 | 8,928 |

- All 6 paired runs VALID (6/6; 3/3 seeds), `integrity_ok=true`, `problems=[]`,
  config validation true (LF/canonical/source-manifest hashes match), capacity
  match true (actual params equal exact expected on `eval.json`, `run.json` and
  checkpoint metadata for every run), no extra/missing/duplicate artifacts,
  empty `no_data_runs`. Each run matches frozen arm identity/config/CLI/order
  (`run_index` 1-6), exact frozen Muon CLI flags (`--optimizer muon
  --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
  --muon-scale standard`; 3D conv weights on AdamW), corpus/eval pins (windows
  64, seq 512, bytes 126,114, tokens 32,768, step 3052, seen 400,031,744) and
  checkpoint metadata (step 3052, seen 400,031,744, params exact, config
  match).
- Exact losses: comparator mean `2.943059322734674`, candidate mean
  `2.935354379316171`. Exact per-seed deltas (candidate - comparator):
  `-0.007627926766872406`, `-0.008768383413553238`,
  `-0.006718520075082779` nats. All 3 per-seed deltas are negative (candidate
  directionally better on every seed), but the mean misses the -0.01 threshold.
- `eval.json` is a one-item list with literal `loss`; `run.json` `eval_loss`,
  `ppl`/`bpb` formulas (`ppl=exp(loss)`, `bpb=loss/ln(2)*tokens/bytes`),
  `final_row` (step 3052, tokens 400,031,744), `resume_meta.json`,
  `train_spent_seconds.json` and `ckpt/train_log.jsonl` final row agree with
  summary for all 6 runs. Raw `final_train_val_loss` is `null`; the gate metric
  is held-out `eval.json` `loss`, verified equal to `run.json` `eval_loss`.
  Note: the multiscale raw `run.json`/summary schema records optimizer identity
  through the exact frozen CLI flags/command (and config) rather than separate
  `optimizer_name`/`optimizer_config` fields (unlike the clean-modern package);
  exact CLI and config hashes were verified fail-closed.
- Params/capacity: comparator 63,027,047, candidate 63,033,191 (+6,144 /
  +0.009748% vs comparator; tolerance 0.5% of control baseline 63,027,047);
  exact match on all 6 runs and exact CPU parameter count/config match.

## 4. Aggregate and gate outcome

- Per-seed deltas `[-0.007627926766872406, -0.008768383413553238,
  -0.006718520075082779]` nats. **Mean delta -0.007704943418502808 nats**
  (-0.261800% of comparator mean; mean delta bpb -0.002888222368472748);
  sample sd (ddof=1) 0.00102709960572117; paired Cohen's dz -7.50165161741333;
  min -0.008768383413553238; max -0.006718520075082779. Mean candidate bpb
  1.1003268573492881 vs comparator 1.103215079717761; mean candidate PPL
  18.82818920485013 vs comparator 18.97384636164058.
- Gate conditions (all recorded): `all_6_runs_valid=true`,
  `all_3_seeds_valid=true`, `config_valid=true`,
  `all_3_per_seed_deltas_negative=true` (all 3 < 0), but
  `mean_delta_lte_minus_0_01=false` (**-0.0077049434 > -0.01**;
  **0.0022950566 nats above the threshold**). `gate_pass=false`,
  **`verdict=FAIL`**, `no_data_runs=[]`. This is a valid-data FAIL, not
  NO-DATA: no integrity/validation problem was found; the frozen gate simply
  was not met.
- **What FAIL means here:** the pre-registered PASS rule required **both**
  all-negative per-seed deltas **and** a mean <= -0.01 nats; a strong mean
  could not rescue a non-negative seed, and all-negative seeds cannot pass if
  the mean is above -0.01. The screen gain (-0.0129884891 nats on seed
  20270216) did not replicate to the frozen confirmation threshold on seeds
  20270217-20270219, despite the candidate being directionally better on all
  three seeds. `msconv_local` is **not promoted**; no threshold or arm was
  altered after seeing results.
- Descriptive cost/throughput (not gate inputs; candidate vs comparator): mean
  wall **2,789.00 s vs 2,464.13 s** (control wall 2,464.133333333333 s; ratio
  1.13184, **+13.18% wall**); mean tok/s **143,431.98 vs 162,341.78** (ratio
  0.88352, **-11.65%**); mean peak memory **8,928 MiB vs 9,110 MiB** (ratio
  0.98002, -2.00%). Candidate was ~13% slower in wall time and ~11.6% lower
  throughput; descriptive only.
- Params/capacity: all actual `eval.json`/`run.json`/checkpoint params match
  expected exactly (comparator 63,027,047; candidate 63,033,191; paired delta
  +6,144 / +0.009748%); within the frozen 0.5% tolerance; exact CPU counts
  reconfirmed.

## 5. What this does and does not claim

- It closes the multi-scale causal depthwise conv line as a failed
  pre-registered confirmation: on three fresh paired seeds at matched ~63M
  capacity and the frozen 400,031,744-token/64-window protocol, `msconv_local`
  improved on the paired control on all 3 seeds individually but its mean
  delta -0.0077049434 nats missed the frozen -0.01 nats threshold by
  0.0022950566 nats. The single-seed screen gain did not clear the frozen
  confirmation bar; the candidate is **not promoted** and the confirmed
  Modern block + Muon control (63,027,047 params) is retained.
- It does not test `msconv_3scale` confirmation (its config was never
  launched), does not tune or retry the failed candidate, and does not make a
  significance, release, capability, ASI/RSI or Terminal-Bench claim.
  Long-context claims are not supported at seq 512 (local conv max lag 3
  tokens; 3scale max lag 12); wall/tok-s/peak memory are descriptive only. No
  frozen-eval tuning, seed dropping, outcome-driven reruns or threshold
  changes were done; the valid FAIL is kept with exact counts and hashes.

## 6. Artifacts, archive and verification

- Local downloaded artifacts
  `%TEMP%/opencode/multiscale_conv_confirmation_local_artifacts/`: 51 files,
  533,675 B (6 run dirs x 7 files = 42 + `corpus_meta.json`,
  `pod_summary.json`, `runner.log` + 2 `research/` configs +
  `driver_confirmation_local.pid`, `pins.json`,
  `runner_confirmation_local.out`, `status_confirmation_local.json`). Manifest
  `multiscale_conv_confirmation_local_artifacts_manifest.json`: 12,018 B,
  SHA-256 `8ffbfcc60422067735d8ed0ef2edd94337737b220f4aca8e293e7d0259583c57`
  (`generated_utc=2026-12-29T18:29:31Z`, `count=51`, `bytes=533675`,
  `tar_bytes=96186`); 51/51 paths/sizes/SHA-256 matched disk with no missing,
  extra or duplicate files. Results tar
  `multiscale_conv_confirmation_local_results.tar.gz`: 96,186 B, SHA-256
  `f8766bfe845ee7101b0464e16f9a6edae2531a40365979ffbffb463e519fc771`;
  51 regular files + 13 directories, members match manifest exactly and
  roundtrip byte-identical to disk. No checkpoint weights.
- Summary `multiscale_conv_confirmation_local_summary.json`: 105,425 B,
  SHA-256 `ac3782bc3e287414226afe367b146588ac84527b4d3d2a252eadaf1f110ebb5d`
  (`generated_utc=2026-12-29T18:29:41Z`, `integrity_ok=true`, `problems=[]`).
  Aggregate log `multiscale_conv_confirmation_local_aggregate.log`: 1,472 B,
  SHA-256 `7e96a967b97ae4f4b3d6ae0c403619fdc868ed29b4203458a9d2a89dc880ab33`.
  Watch done `multiscale_conv_confirmation_local_watch_done.json`: 9,458 B,
  SHA-256 `0e302e493cc1740ae7c618b83f1c727bf5eb0df4b2f61e576083e9054d5aa4d6`
  (`ts=2026-12-29T18:29:41Z`, `aggregate_rc=0`, `artifact_files=51`,
  `artifact_bytes=533675`, `pod_removed_attempted=true`,
  `pod_removed_verified=true`, `recovered_local=false`). Watch log: 78,239 B,
  SHA-256 `529b90c2180323d39b1cadcc2ac7c6bd4dfde2c0c4dede7ff40cf07b35dffe44`;
  stdout 78,229 B, SHA-256
  `368aa2b0f444c7097fd758b98bade5437f8df9442d32b7b8e0d6b7c4704ae123`;
  stderr 0 B (SHA-256 `e3b0c442...b855`).
- Independent verification: script
  `verify_confirmation_independent.py`, report `verify_confirmation_ms.json`,
  log `verify_confirmation_ms.out` (105/105 checks passed, 0 failed, zero
  discrepancies; strict JSON duplicate/non-finite rejection, raw per-run
  recomputation of all 6 losses/deltas/means/sd/dz, capacity/params,
  config/source-manifest/pins/bundle hashes, manifest/tar roundtrip,
  watch/aggregate/launch provenance, and CPU param count 63,027,047 /
  63,033,191). Independent aggregate rerun
  `multiscale_conv_confirmation_local_summary_verify.json` (105,425 B, SHA-256
  `88e650c421824ec5deeb1edacd8755ca71afd6418c9a22b6b86dd4889fd32dc4`,
  rc 0, generated 2026-12-29T19:24:38Z) differs from the delivered summary only
  in `generated_utc` (18:29:41Z vs 19:24:38Z) and path-only
  `config_path`/`artifacts_dir`; aggregate, conditions, runs and gate booleans
  are identical. Rerun log
  `multiscale_conv_confirmation_local_aggregate_verify.log`: 1,460 B, SHA-256
  `b95427e8303ce144a0f54e1a208600ddd2f60b0d0c194297ff412709631d8477`.
- Screen evidence verification (finalization): `verify_screen_ms.py` /
  `verify_screen_ms.json` (44/44 checks, zero discrepancies) and independent
  screen aggregate rerun `multiscale_conv_screen_summary_verify.json`
  (58,591 B, SHA-256
  `56e251e45093b0ccfaaf8afbb45877d2179f25d4a36547a8e1f0a469ac5a0039`, rc 0,
  differs only in `generated_utc` 13:46:27Z vs 19:26:51Z and path-only fields);
  see `MULTISCALE_CAUSAL_CONV_SCREEN_RESULTS.md`.
<!-- ARCHIVE_DETAIL_START -->
- Storage Box archive: `/atomzero-archive/2026-12-29/multiscale_conv_confirmation/`
  with `artifacts/` (51 files, 533,675 B) and `result_meta/`
  (52 files, 1,579,801 B; total 103 files,
  2,113,476 B). Uploaded with the official
  `research/archive_to_storage.py` from `multiscale_causal_conv_wt` (no
  `--delete-local`); logs
  `...\opencode\cmm_msconv_finalize_tmp\archive_multiscale_conv_2026-12-29.log` and
  `..._verify.log`; recursive remote SHA-256 verification (two final passes)
  confirmed 103/103 files, 2113476/2113476
  bytes, 17/17 dirs, no missing/extra files or dirs and
  zero size/SHA-256 mismatches. Receipt
  (`...\opencode\cmm_msconv_finalize_tmp\receipt_multiscale_conv_confirmation.md`, also
  archived as `result_meta/receipt_multiscale_conv_confirmation.md`) and finalization receipt
  JSON are embedded below/alongside.
<!-- ARCHIVE_DETAIL_END -->

<!-- RECEIPT_START -->
## Multi-Scale Causal Conv Confirmation archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/multiscale_conv_confirmation`
- `artifacts` -> 51 files, 533675 bytes (downloaded
  `multiscale_conv_confirmation_local_artifacts/`: six confirmation run dirs with `run.json`/`eval.json`/train+eval console logs, `ckpt/train_log.jsonl`, `resume_meta.json`, `train_spent_seconds.json`; `corpus_meta.json`, `pod_summary.json`, `runner.log`, `pins.json` (37,103 B, SHA-256 `07b59c5f96c6f74cdb9013ebcb0da6e660f07b12e655f344ad6738466b789684`, 43 pinned files), `research/` confirmation + umbrella configs, driver pid/out, status JSON; final checkpoints `artifacts/*/*/ckpt/model*.pt` excluded by frozen watcher policy).
- `result_meta` -> 52 files, 1579801 bytes: `MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md`, `MULTISCALE_CAUSAL_CONV_SCREEN_RESULTS.md`, `MULTISCALE_CAUSAL_CONV_CONFIRMATION_RESULTS.md`, receipt markdown/finalization receipt JSON, summary (105,425 B, SHA-256 `ac3782bc3e287414226afe367b146588ac84527b4d3d2a252eadaf1f110ebb5d`), manifest (12,018 B, SHA-256 `8ffbfcc60422067735d8ed0ef2edd94337737b220f4aca8e293e7d0259583c57`), results tar (96,186 B, SHA-256 `f8766bfe845ee7101b0464e16f9a6edae2531a40365979ffbffb463e519fc771`), aggregate log, watch done/log/stdout/stderr, pod info/up/launch logs, all 4 configs, schema, screen evidence (summary/manifest/results tar/watch done/aggregate+watch logs/pod info/up/launch log), source manifest, build meta, bundle SHA manifest and bundle tar, independent confirmation+screen verification scripts/JSON/logs + CPU param check + aggregate rerun summaries/logs, pytest log, remote verification script, and `multiscale_conv_confirmation_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` from `multiscale_causal_conv_wt`
  (`--remote-root /atomzero-archive/2026-12-29/multiscale_conv_confirmation`, no `--delete-local`); logs
  `...\cmm_msconv_finalize_tmp\archive_multiscale_conv_2026-12-29.log` and
  `...\cmm_msconv_finalize_tmp\archive_multiscale_conv_2026-12-29_verify.log`. Passes at build:
  PASS1_INITIAL 2026-12-29T19:34:43Z->2026-12-29T19:36:47Z rc=0 ok=true; PASS2_FINAL 2026-12-29T19:37:01Z->2026-12-29T19:38:18Z rc=0 ok=true; PASS3_FINAL_REFRESH 2026-12-29T19:40:08Z->2026-12-29T19:41:37Z rc=0 ok=true. Post-upload recursive remote SHA-256 verification (two
  passes after the final refresh) confirmed 103/103 files,
  2113476/2113476 bytes, 17/17 directories,
  missing `[]`, extra `[]`, missing/extra dirs `[]`, size mismatches `[]`,
  SHA-256 mismatches `[]`.
- Archive ok timestamp: 2026-12-29T19:36:47Z.
- Summary SHA-256: `ac3782bc3e287414226afe367b146588ac84527b4d3d2a252eadaf1f110ebb5d`; verdict **FAIL**
  (valid data, gate not met, NOT promoted, `integrity_ok=true`, 6/6 runs VALID, 3 seeds, `gate_pass=false`, `verdict=FAIL`, `all_3_per_seed_deltas_negative=true` (all 3 negative) but `mean_delta_lte_minus_0_01=false`; mean delta -0.0077049434 nats vs threshold -0.01 (0.0022950566 nats short); per-seed [-0.0076279268, -0.0087683834, -0.0067185201]; candidate `msconv_local` 63,033,191 params vs `modern_muon_control` 63,027,047; fresh seeds 20270217-20270219; 400,031,744 tokens/arm; no tuning/retry; 3scale confirmation not launched). Local copies kept at
  `...\opencode\multiscale_conv_confirmation_local_artifacts\`, `...\opencode\multiscale_conv_confirmation_local_summary.json`
  and staged `...\cmm_msconv_finalize_tmp\ms_stage_2026-12-29\{artifacts,result_meta}\`.

<!-- RECEIPT_END -->

## 7. Warnings and observations

- Known lium behavior: the `lium rm` invocation at 18:29:36Z printed
  `Removed 1 pod(s): lunar-eagle-5f` then raised a CLI traceback with rc=1;
  exact pod absence was verified by the watcher with read-only `lium ps --json`
  rc=0 at 18:29:41Z (`pod_removed_verified=true`; snapshot contains other pods
  such as `atomzero-config2-confirm` and no target id/huid/name). No active pod
  was touched during finalization; no Lium API calls were made by the finalizer.
- Actual pod spend cap was **$3.50** (launch log `cap=3.5`, pod info
  `spend_cap_usd=3.5`) versus the frozen config planning ceiling `$5.50`;
  `lium up` printed `Budget $5.50 at $0.25/h`, TTL was 14 h (scheduled removal
  2026-12-30 03:52 UTC), and actual usage was ~4.6 h (~$1.15 at $0.25/h), below
  both. This lower safety cap is not a gate input and did not affect training,
  evaluation or the gate.
- **Capacity clarification:** the user-facing summary line listed the confirmed
  control count 63,027,047; the candidate `msconv_local` is **63,033,191
  params** (+6,144 / +0.009748% vs control) as frozen in the config, recorded
  in every run/eval/checkpoint and reconfirmed by CPU parameter count. No
  capacity discrepancy or tamper was found.
- Screen results document gap: only `MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md`
  was committed at freeze/launch time; no `MULTISCALE_CAUSAL_CONV_SCREEN_RESULTS.md`
  existed even though the frozen screen summary had selected `local`. During
  finalization the missing screen results doc and its independent verification
  were recorded from the frozen screen summary/manifest/artifacts/logs without
  altering frozen evidence; the confirmation launch already used the same
  frozen screen summary selection.
- One corpus range-download retry (`IncompleteRead` at 13:56:43Z) occurred before
  training; no training/eval retries or resumes occurred. Raw `run.json`
  carries `final_train_val_loss: null`; gate metric is `eval.json` `loss`,
  verified equal to `run.json` `eval_loss`. Final checkpoint weights were
  excluded from the local archive by frozen watcher policy after remote
  existence/non-empty checks; checkpoint metadata is captured in
  `run.json`/`eval.json` for every run.
- Multiscale raw `run.json` records optimizer identity via exact CLI flags/command
  and config pins (no separate `optimizer_name`/`optimizer_config` fields);
  the exact frozen Muon flags and config hashes were verified for all 6 runs.
- Seed note: confirmation seeds 20270217-20270219 (and screen 20270216) had zero
  operational collisions in the frozen scan; a finalization scan found only the
  packages' own files plus coarse planning-range prose `20270204-20270223`
  inside other packages' `reserved_seeds_avoided` metadata (no config/
  run_order/result/fixture assignment). No seed shift was needed.
- Archive-tool caveat: `research/archive_to_storage.py` compares only remote
  byte size before deciding to upload. Finalization verified every remote file
  by SHA-256 and refreshed any same-size changed files from this archive root
  only (see receipt). Other date folders/archives were not touched.

## 8. Next action

Record this 3-seed paired confirmation as a valid-data **FAIL**: do not promote
`msconv_local`, do not tune/retry it on these seeds, and do not launch the
pre-frozen `3scale` confirmation config. Retain the confirmed Modern block +
Muon 8L/768/12H/ff2048 63,027,047 control; the multi-scale causal conv line is
closed unless a future *new* pre-registered hypothesis is frozen. This result
and its receipt are integrated locally into `agent/dev` (no push/publication);
exact hashes and counts are archived on the Storage Box.
