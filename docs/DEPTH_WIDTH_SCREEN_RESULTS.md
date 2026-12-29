# Depth/Width Capacity-Reallocation Screen (Modern Block + Muon) - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - CONTROL RETAINED**.

This is a **pre-registered 4-seed paired screening round only**: it is not a
release, capability, ASI/RSI or Terminal-Bench claim. At matched capacity and
identical recipe/optimizer flags, neither depth/width reallocation beat the
frozen 8L/768 Modern+Muon control by the pre-registered margin. Both depth arms
are **NO-GO**; the control is retained; no frozen-eval tuning, seed selection,
threshold change or promotion was done. The results below were independently
recomputed from the downloaded raw `run.json`/`eval.json` artifacts.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/depth-width-screen`, package commit `7e0a936f`
  (base commit `93e12a83796cc7fbd0a6e9234607b4d1792193e4`; frozen package, no
  source-code changes, geometry flags only; local CPU suite passing before
  launch; publishing local-only).
- Frozen config `research/depth_width_screen_config.json`: 33,221 B, raw and
  LF SHA-256 `35889d054287b9535f20cc87cd61121e8782dd218914bddfafc7bbe50b9698cb`,
  canonical JSON (27,961 B) SHA-256
  `7a0e92186f57f788e66ca57ac78ebd3913a243df67a9c9927fd4ddd5c7dfdba2`;
  source manifest canonical SHA-256
  `6ed7cb70ed8f30254c36f031fe97da81ca0fa81801801e64afb35f5cbbae2843`
  (10-file frozen source closure, identical across arms); 40/40 bundle path
  pins matched. Bundle `depth_width_bundle.tar`: 309,365 B, SHA-256
  `f31b884cf41f1bc65e536e4b902b68c99809c84179713877bf18f48bf29db94a`.
- Arms (all Modern block + Muon flags, identical recipe; capacity-matched with
  frozen tolerance 0.55% vs `baseline_params=63,027,047`):

  | Arm | Geometry (L/D/H/ff) | head_dim | CPU / eval params | Delta vs control | Role |
  | --- | --- | ---: | ---: | ---: | --- |
  | `modern_muon_8l768_control` | 8 / 768 / 12 / 2048 | 64 | **63,027,047** | 0 (0%) | paired control |
  | `modern_muon_12l640` | 12 / 640 / 10 / 1664 | 64 | **63,367,427** | +340,380 (+0.540054%) | depth arm 1 |
  | `modern_muon_6l896` | 6 / 896 / 14 / 2240 | 64 | **62,843,609** | -183,438 (-0.291046%) | depth arm 2 |

  The 12L/640 nearest multiple-of-64 `ff=1664` gives +0.540054%, slightly above
  the 0.5% design target and inside the frozen 0.55% tolerance (0.5% is
  infeasible under the multiple-of-64 ff rule; documented in the prereg and
  config, geometry not altered). Every run's actual eval/run/checkpoint params
  must equal its frozen expected count exactly.
- Fresh seeds `20270115`, `20270116`, `20270117`, `20270118` (3 arms x 4
  seeds = 12 sequential runs, seed-major order: control, 12L/640, 6L/896).
- Frozen recipe: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; Muon optimizer flags identical on all arms
  (`--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95
  --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`), AdamW fallback
  lr 0.0006 cosine, warmup 16, causal SDPA, no gradient checkpointing,
  log/val/save 20/100/500; corpus = pinned 1 GB shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
  gate metric = fixed 64-window `research/eval_pretrain.py` held-out NLL
  (seq 512, tokenizer `data/chat_en_bpe8k.json`, device cuda).
- Gate (fail-closed): integrity requires all 12 runs present and VALID with
  exact frozen pins/hashes/params/config/optimizer metadata and no extra
  artifacts (any failure -> `NO-DATA`). Per depth arm independently:
  `PROMOTED` iff `integrity_ok` AND all 4 paired per-seed deltas
  (`delta_s = eval_loss(candidate, s) - eval_loss(paired control, s)`) are
  strictly negative (`< -1e-12` nats) AND the mean of the 4 deltas is
  `<= -0.01 + 1e-12` nats. Otherwise the arm is `NO-GO`; if no depth arm is
  `PROMOTED`, overall verdict is `CONTROL_RETAINED` with `gate_pass=false`.
  This is a fixed-threshold screen, not a significance test; no multiplicity
  adjustment. Wall time, tok/s and peak memory are descriptive only (except
  the pre-registered tie-break if both depth arms PROMOTE within 0.005 nats).

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-depthwidth`, huid `eager-wolf-7f`, id
  `de58916c-a2db-4d52-9669-fd7a326d648a`, ip `98.160.222.186`, port 3710,
  $0.28/h, spend cap $3.92, TTL 14 h, created `2026-12-29T00:41:23Z`,
  workspace `/workspace/depthwidth`.
- Environment `check_env`: `ok=true`, 40/40 pins, tokenizers 0.23.3,
  torch 2.12.0+cu130, Python 3.12.3, CUDA 1x NVIDIA GeForce RTX 4090; bundle
  SHA-256 verified local=remote
  `f31b884cf41f1bc65e536e4b902b68c99809c84179713877bf18f48bf29db94a`;
  corpus 1 GB shard verified `2026-12-29T00:42:56Z` (500,000,000 tokens,
  sha256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`).
  Runner PID 1090 started `00:42:07Z`; watcher started `00:43:14Z`.
- All 12 runs completed sequentially with no run retries/resumes; final run
  eval finished and `ALL RUNS COMPLETE` logged at `09:11:00Z` (only corpus
  range-download retries occurred before training). Local machine rebooted
  during the run; the pre-reboot watch log was preserved
  (`depthwidth_watch_pre_reboot.log`), and the watcher restarted at
  `09:23:41Z`, observed `state=done`, 12/12 completed, `failed={}`.
- Watcher downloaded the results tar at `09:24:01Z` (205,649 B), extracted
  at `09:24:03Z` (97 files, 1,235,798 B), removed the pod at `09:24:07Z`
  (`Removed 1 pod(s): eager-wolf-7f`; the lium CLI emitted a post-removal
  traceback/rc=1, and absence was verified at `09:24:09Z` via
  `lium ps --json` -> `[]`, `pod_removed_verified=true`). Aggregate ran at
  `09:24:09Z` with `aggregate_rc=0`; watcher wrote
  `depthwidth_watch_done.json` (`ts=2026-12-29T09:24:09Z`) and exited.
- Checkpoints (`artifacts/*/ckpt/model*.pt`) were verified remotely before
  download and excluded from the transferred archive by frozen watcher
  policy; run/eval JSONs, logs, corpus/pod metadata and provenance files are
  included.

## 3. Results (per seed, held-out NLL nats)

| Seed | 8L/768 control | 12L/640 | Delta 12L/640 | 6L/896 | Delta 6L/896 |
|---|---:|---:|---:|---:|---:|
| 20270115 | 2.9365154058 | 2.9328986369 | -0.0036167689 | 2.9534626044 | +0.0169471987 |
| 20270116 | 2.9493932724 | 2.9323366173 | -0.0170566551 | 2.9555290528 | +0.0061357804 |
| 20270117 | 2.9406288825 | 2.9413505979 | +0.0007217154 | 2.9613133036 | +0.0206844211 |
| 20270118 | 2.9403766841 | 2.9333561286 | -0.0070205554 | 2.9577274621 | +0.0173507780 |

Per-run detail (loss, paired delta vs control, bpb, delta bpb, wall seconds,
tok/s, peak memory MiB):

| Seed | Arm | Eval loss | Delta nats | bpb | Delta bpb | Wall (s) | tok/s | Peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 20270115 | control 8L/768 | 2.9365154058 | 0.0000000000 | 1.1007620718 | 0.0000000000 | 2492.7 | 160,481.3 | 9109 |
| 20270115 | 12L/640 | 2.9328986369 | -0.0036167689 | 1.0994063146 | -0.0013557572 | 2763.3 | 144,766.0 | 10381 |
| 20270115 | 6L/896 | 2.9534626044 | +0.0169471987 | 1.1071147827 | +0.0063527109 | 2369.3 | 168,839.6 | 8309 |
| 20270116 | control 8L/768 | 2.9493932724 | 0.0000000000 | 1.1055893807 | 0.0000000000 | 2480.8 | 161,251.1 | 9109 |
| 20270116 | 12L/640 | 2.9323366173 | -0.0170566551 | 1.0991956397 | -0.0063937410 | 2736.1 | 146,205.1 | 10381 |
| 20270116 | 6L/896 | 2.9555290528 | +0.0061357804 | 1.1078893974 | +0.0023000166 | 2369.5 | 168,825.4 | 8309 |
| 20270117 | control 8L/768 | 2.9406288825 | 0.0000000000 | 1.1023040215 | 0.0000000000 | 2495.4 | 160,307.7 | 9109 |
| 20270117 | 12L/640 | 2.9413505979 | +0.0007217154 | 1.1025745588 | +0.0002705373 | 2767.3 | 144,556.7 | 10381 |
| 20270117 | 6L/896 | 2.9613133036 | +0.0206844211 | 1.1100576421 | +0.0077536205 | 2363.9 | 169,225.3 | 8309 |
| 20270118 | control 8L/768 | 2.9403766841 | 0.0000000000 | 1.1022094841 | 0.0000000000 | 2490.4 | 160,629.5 | 9109 |
| 20270118 | 12L/640 | 2.9333561286 | -0.0070205554 | 1.0995778068 | -0.0026316774 | 2764.6 | 144,697.9 | 10381 |
| 20270118 | 6L/896 | 2.9577274621 | +0.0173507780 | 1.1087134781 | +0.0065039939 | 2361.8 | 169,375.8 | 8309 |

Per-arm aggregate over the 4 valid seeds:

| Arm | Mean loss | Sample sd | Mean bpb | Mean ppl | Mean delta | Delta bpb | Params | Mean wall (s) | Mean tok/s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control 8L/768 | 2.9417285612 | 0.0054455380 | 1.1027162395 | 18.9488 | 0 | 0 | 63,027,047 | 2489.825 | 160,667.4 | 9109 |
| 12L/640 | 2.9349854952 | 0.0042638363 | 1.1001885800 | 18.8214 | -0.0067430660 | -0.0025276596 | 63,367,427 | 2757.825 | 145,056.4 | 10381 |
| 6L/896 | 2.9570081057 | 0.0033571009 | 1.1084438251 | 19.2404 | +0.0152795445 | +0.0057275855 | 62,843,609 | 2366.125 | 169,066.5 | 8309 |

All 12 runs VALID (4 control + 4 12L/640 + 4 6L/896), `integrity_ok=true`,
`integrity_status=VALID`, `problems=[]`, `extra_artifact_dirs=[]`, config
validation true, capacity match true, all exact expected params matched on
`eval.json`/`run.json` (and checkpoint metadata recorded in `run.json`),
optimizer metadata `muon` with the frozen flags on every run.

## 4. Aggregate and gate outcome

- **12L/640 (`modern_muon_12l640`)**: per-seed deltas
  `[-0.0036167689, -0.0170566551, +0.0007217154, -0.0070205554]` nats; 3/4 are
  negative but seed 20270117 is worse by `+0.0007217154`, so
  `all_per_seed_deltas_strictly_negative=false`. Mean delta
  **-0.0067430660 nats** (-0.2292% relative to control; sample sd
  0.0075706410; paired Cohen's dz -0.8907; min -0.0170566551, max
  +0.0007217154; mean delta bpb -0.0025276596). The mean is **not** `<= -0.01`
  nats (`mean_delta_lte_threshold=false`). **Both** promotion conditions fail;
  the arm is **NO-GO**.
- **6L/896 (`modern_muon_6l896`)**: per-seed deltas
  `[+0.0169471987, +0.0061357804, +0.0206844211, +0.0173507780]` nats; 0/4
  are negative (`all_per_seed_deltas_strictly_negative=false`), all four are
  worse. Mean delta **+0.0152795445 nats** (+0.5194% relative to control;
  sample sd 0.0063217137; paired Cohen's dz +2.4170; min +0.0061357804, max
  +0.0206844211; mean delta bpb +0.0057275855). The mean is **not**
  `<= -0.01` nats (`mean_delta_lte_threshold=false`). **Both** promotion
  conditions fail; the arm is **NO-GO**.
- Mean held-out loss: control 8L/768 **2.9417285612**, 12L/640
  **2.9349854952**, 6L/896 **2.9570081057** (mean ppl 18.9488 / 18.8214 /
  19.2404). Control is retained; no depth arm is promoted.
- Cost/throughput (descriptive only, not gate inputs): 12L/640 mean wall
  2757.825 s vs control 2489.825 s (ratio 1.1076), mean tok/s 145,056.4 vs
  160,667.4 (ratio 0.9028), peak memory 10,381 vs 9,109 MiB (ratio 1.1396).
  6L/896 mean wall 2366.125 s (ratio 0.9503), mean tok/s 169,066.5 (ratio
  1.0523), peak memory 8,309 MiB (ratio 0.9122).
- Params/capacity: control 63,027,047; 12L/640 63,367,427 (+340,380 /
  +0.540054%, inside frozen 0.55% tolerance but above the 0.5% design target
  as documented); 6L/896 62,843,609 (-183,438 / -0.291046%). All exact
  expected counts enforced fail-closed and matched.
- `gate_pass=false`; overall verdict **CONTROL_RETAINED**;
  `overall_winner=modern_muon_8l768_control`; both depth arms `NO-GO`;
  `promoted_arms=[]`; `tie_break=null`; `no_data_arms=[]`. The frozen harness
  and an independent recomputation both report the same outcome; no threshold
  or arm was altered after seeing results.

## 5. What this does and does not claim

- The 8L/768 Modern+Muon control is **retained** as the frozen 63M reference
  on this screen. Reallocating to 12L/640 was a near-miss on mean loss
  (-0.0067 nats better) but is **not promoted**: it fails the frozen mean
  threshold (-0.01) and the all-4-seeds-negative condition (seed 20270117 is
  +0.0007217 worse). Reallocating to 6L/896 is worse on every seed (mean
  +0.0153 nats), so it is **NO-GO** despite lower wall time and memory.
- It is a **single pre-registered screen** on four fresh seeds; it is not a
  confirmation round, not a significance test, and carries no multiplicity
  adjustment claim. No post-run tuning, seed dropping, retry-driven selection
  or threshold change was done.
- It makes no capability, release, ASI/RSI or Terminal-Bench claim, does not
  change the default/product path, and publishing remains local-only. Any
  follow-up (e.g. confirming a geometry) would require a new pre-registered
  round and is not claimed here.

## 6. Artifacts, archive and verification

- Local downloaded artifacts `depthwidth_artifacts/`: 97 files, 1,235,798 B
  (manifest `depthwidth_artifacts_manifest.json` 19,501 B SHA-256
  `125805f918e0fbe17f4cc922032cd4ef4a97166fd2bfa392543ca5e3d4fbfd9e`;
  recursive path/size/SHA-256 check 97/97 matched, no missing/extra files;
  results tar `depthwidth_results.tar.gz` 205,649 B SHA-256
  `b56ca24b1cbafcbe5a9506c00761b7e7e5a2e7a679f6b441a060a9a7ec7f7649`,
  97 files/1,235,798 B inside).
- Summary `depthwidth_summary.json`: 212,843 B SHA-256
  `4b7f1039a9cc40906da3e2a8359b37a0d430bedde06e6e481c07c143c9df451b`.
  Aggregate log `depthwidth_aggregate.log`: 3,546 B SHA-256
  `8ca790b7f2014c086c3e00aa52fbc873c37a2dc5416d903c5833ae1604309547`.
  Watch done `depthwidth_watch_done.json`: 19,819 B SHA-256
  `b254c1972b0884055beed9f4bc54ad5fc811abf7b4d240af55fd1baf6365159d`.
  Watch log `depthwidth_watch.log`: 49,660 B SHA-256
  `0f1d6cae82c7fad3165a00c24f2a5e8188989f3e9094aa45a499bc028fb012e9`
  (plus stdout/stderr/pre-reboot logs). Pod info `lium_depthwidth.json`:
  1,356 B SHA-256
  `e471b547e3fb84aaf98ec36ceae7e1badc6f44a8a9874fc9817dcd73b84c5765`.
  Launch log `run_depthwidth_launch.log`: 36,670 B SHA-256
  `48097beaad52d3fc20016fbb1f84233d3d7d51dd391d29c10edda5a1458ead6f`.
  Prereg `docs/DEPTH_WIDTH_SCREEN_PREREG.md`: 25,959 B SHA-256
  `05a3208272024e3aada309434cde996fb3d0945df28e0744c63ad6e82dbe2e08`.
- Independent recomputation from raw `run.json`/`eval.json` (script/log in
  `result_meta`): 48/48 checks passed, zero discrepancies against summary,
  aggregate log and watch-done values; re-derived all per-seed losses/deltas,
  means, sd, dz, gate conditions, capacity checks, config/summary hashes,
  pins and 97-file manifest/tar hashes.
- Storage Box receipt (also saved as `%TEMP%\opencode\receipt_depthwidth.md`;
  local copies kept; pod destroyed and `lium ps --json` verified `[]`):

<!-- RECEIPT_START -->
## Depth/Width Capacity-Reallocation Screen archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/depthwidth_screen`
- `artifacts` -> 97 files, 1,235,798 bytes (downloaded `depthwidth_artifacts/`:
  12 run dirs with `run.json`/`eval.json`/train/eval logs, corpus_meta,
  pod_summary, runner.log, validated_complete.json, pins.json, status.json,
  driver.pid, runner.out and research harness copies; final checkpoints
  `artifacts/*/ckpt/model*.pt` excluded by frozen watcher policy).
- `result_meta` -> 19 files, 718539 bytes:
  `DEPTH_WIDTH_SCREEN_RESULTS.md`, `DEPTH_WIDTH_SCREEN_PREREG.md`,
  `depth_width_screen_config.json`, `depthwidth_summary.json`,
  `depthwidth_results.tar.gz`, `depthwidth_artifacts_manifest.json`,
  `depthwidth_aggregate.log`, `depthwidth_watch_done.json`,
  `depthwidth_watch.log` (+ stdout/stderr/pre-reboot logs),
  `lium_depthwidth.json`, `lium_up_atomzero-depthwidth.json`,
  `run_depthwidth_launch.log`, bundle SHA-256 manifest, independent
  verification script/output and `depthwidth_counts_bytes.json`.
- Tool: main repo `research/archive_to_storage.py`
  (`--remote-root /atomzero-archive/2026-12-29/depthwidth_screen`, no
  `--delete-local`); log `...\opencode\archive_depthwidth_2026-12-29.log`
  (`ARCHIVE_RC=0`, `ok=true` for both paths, per-file remote byte-size
  verification); recursive remote verify log
  `...\opencode\archive_depthwidth_2026-12-29_verify.log`:
  116/116 files, 1954337 bytes, missing `[]`,
  extra `[]`, size mismatches `[]`, SHA-256 mismatches `[]`.
- Archive ok timestamp: `2026-12-29T09:36:48Z`.
- Summary SHA-256: `4b7f1039a9cc40906da3e2a8359b37a0d430bedde06e6e481c07c143c9df451b`;
  verdict **CONTROL_RETAINED** (`integrity_ok=true`, 12/12 runs VALID, both
  depth arms NO-GO, `gate_pass=false`; 12L/640 mean delta -0.0067430660 nats
  fails threshold and seed 20270117 is +0.0007217154; 6L/896 mean delta
  +0.0152795445 fails all-negative and threshold; control 8L/768 mean
  2.9417285612). Local copies kept at `...\opencode\depthwidth_artifacts\`,
  `...\opencode\depthwidth_summary.json` and staged
  `...\opencode\depthwidth_archive_2026-12-29\{artifacts,result_meta}\`.
<!-- RECEIPT_END -->
