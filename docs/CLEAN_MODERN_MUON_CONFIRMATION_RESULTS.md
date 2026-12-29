# Clean Modern Block + Muon (lr 0.02) 3-Seed Paired Non-Inferiority Confirmation - Results

Date: 2026-12-29. Status: **CONFIRMATION COMPLETE - PASS (`modern_clean_lr002`; non-inferiority / retention only, NOT superiority)**.

This is a **pre-registered paired non-inferiority / retention confirmation only**:
it is not a superiority claim, significance test, release, capability, ASI/RSI or
Terminal-Bench claim. On three fresh paired seeds at matched ~63M capacity and the
frozen 64-window held-out evaluation, the clean-block candidate
`modern_clean_lr002` (explicit clean flags: LayerNorm instead of RMSNorm, no value
residual, 63,040,096 params) stayed **within the frozen +0.01-nat non-inferiority
margin** versus `modern_full_muon` (confirmed Modern block, 63,027,047 params):
mean paired delta **+0.0014163653 nats** (candidate slightly worse on average),
per-seed deltas `[+0.0014278404, -0.0025631301, +0.0053843856]` nats, every
per-seed delta and the mean `<= +0.01 + 1e-12` nats. The frozen **superiority**
diagnostic did **not** pass (`superiority_passed=false`,
`all_per_seed_deltas_negative=false`, `mean_delta_lte_superiority_threshold=false`),
so this result is **retention / non-inferiority only, not superiority** and the
candidate is **not promoted**; the confirmed Modern block remains the baseline.
No frozen-eval tuning, seed dropping, rerun or threshold change was done. All
results below were independently recomputed from the downloaded raw
`run.json`/`eval.json` artifacts and the exact frozen aggregate was re-run for
parity (109/109 checks passed, zero discrepancies).

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/clean-modern-muon`; freeze/package commit
  `16e5e585d969ce1ec68c592b2250147a272812e7` (`research: freeze clean Modern +
  Muon lr0.01 screen/confirmation package`), base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`
  (`docs(storage): record 2026-12-29 archive receipts`); worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/clean_modern_muon_wt`; screen
  results commit `6eea1038` (`docs: finalize clean Modern+Muon screen result`).
  Publishing remains local-only.
- The confirmation pre-registration is **Phase B** of the frozen
  [`CLEAN_MODERN_MUON_SCREEN_PREREG.md`](CLEAN_MODERN_MUON_SCREEN_PREREG.md)
  (33,980 B, LF/raw SHA-256
  `298419254f0c1bf832e46f6e350b8b97044ef14a24176c74113841067ec4420b`), frozen
  before the screen launched; there is no separate confirmation prereg file
  because the screen and all three candidate confirmation configs were frozen
  together in the same package. The Phase A screen result that selected this
  candidate is in [`CLEAN_MODERN_MUON_SCREEN_RESULTS.md`](CLEAN_MODERN_MUON_SCREEN_RESULTS.md)
  (15,914 B, LF/raw SHA-256
  `2c16014bea5eabf6889e535fe0d31a2442ecf39a5ba16bffa756511c28f0b5de`): on
  seed 20270220 `modern_clean_lr002` was within the +0.01-nat retention screen
  (delta -0.0035834052 nats), the Muon lr 0.01 arm failed, and only
  `modern_clean_lr002` advanced to Phase B.
- Frozen config hashes (all re-verified from branch files, artifact copies,
  bundle pins and summary; all are LF-only with no BOM, so raw SHA-256 equals
  LF SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/clean_modern_muon_confirm_modern_clean_lr002_config.json` | 26,174 | `df6f090fdd204f9cc8b06794f4f14ccf2d440926e0ac5af96cd8989b6526712e` | `4b213c21e0107aa21e8bd02327d13b6d3a4d17dccb86118c7cf28fbc70092c1f` |
  | `research/clean_modern_muon_config.json` (umbrella) | 13,532 | `a59a15ad83d8bbf27f573bad35940787d220f2ea49fdb375246764ae89ba8467` | `c4801d4521b6e2cb52ed18c2038f5493d68d780dc850d6fe4b59d292d84c41a1` |
  | `research/clean_modern_muon_screen_config.json` (Ph. A) | 34,314 | `4de629ff8d1d351223f2e709f65aa0896441b6edd5479998ee39cc0ad60435dc` | `ee5e2e54c9e10597a5005023b5a6c7983453939cb233bec216ad907ba0a0b1a2` |

  The other two pre-frozen Phase B configs
  (`clean_modern_muon_confirm_modern_clean_lr001_config.json`, 25,990 B, LF
  `8b91b8e51709f70ebd61ae1ed7ebda1fb05a42c64a3b1379569d74a559447713`;
  `clean_modern_muon_confirm_modern_full_lr001_config.json`, 25,626 B, LF
  `0a07d12338a1ced27deece664da33ae4697878c70ffa8712e470dd5a4148a439`) were
  **not launched** (the screen selected only `modern_clean_lr002`).
- Source manifest canonical SHA-256
  `02da9908240b21940ee13ce27c53cee7e59643e0a73c086944b24e4da87c0e41`
  (10 pinned arm source files at base commit `aebfc3f3`:
  `src/atomzero/__init__.py`, `transformer.py`, `lora.py`,
  `gated_deltanet.py`, `muon.py`, `ttt_memory.py`, `research/__init__.py`,
  `train_dense_lm.py`, `eval_pretrain.py`, `adapter_runtime.py`; each git blob
  SHA-1 and LF SHA-256 re-verified from `git cat-file blob`). This package is
  **config-only**: no model/trainer/eval source change versus base `aebfc3f3`.
  Frozen bundle `clean_modern_muon_bundle.tar`: 389,509 B, SHA-256
  `1b0a88858887ad70b5af7b400b778bcb1ef4421dd1c983c0c69d1009eda314e0`;
  build metadata `clean_modern_muon_build_meta.json`: 50,005 B, SHA-256
  `3595b0b666426af931964ff8a8fa0b08d5a0a8860cefc517020f6150686d4874`;
  `clean_modern_muon_bundle_sha256.txt`: 1,967 B, SHA-256
  `72e01ca1eb6959a8ecf0777602e38240b376f98e2cd2fedbf3c105aeca0feb18`;
  `pins.json`: 50,359 B, SHA-256
  `c66a9ee72a445cb2222fd56fdc65822061c434b8ce0204ee190c6356b84cef27`,
  62/62 pinned files verified against the bundle directory (4 arms x 10 source
  files + 4 phase configs + umbrella + 5 harness modules + tokenizer +
  `check_env.py` + 5 status/start scripts + `arch2_confirmation_schema.py`;
  `pins.json` itself is the 63rd file in the tar).
- Seeds: confirmation **20270221, 20270222, 20270223** (screen seed 20270220).
  The frozen 2026-12-29 fail-closed scan found zero operational references to
  these seeds; a finalization read-only scan of main/worktrees found only the
  packages' own files plus coarse planning-range prose (`20270204-20270223`) in
  other packages' `reserved_seeds_avoided` metadata (no config, run_order,
  result or fixture assignment). No seed shift, pairing change or seed dropping.
- Confirmation design: two arms x 3 fresh paired seeds = **6 sequential runs**
  on one RTX 4090 pod, frozen order per seed comparator `modern_full_muon`
  first, then candidate `modern_clean_lr002`:

  | Arm | Role | CLI flags appended to common recipe | Architecture | Params | Delta vs control / dense |
  | --- | --- | --- | --- | ---: | --- |
  | `modern_full_muon` | comparator (confirmed Modern block + Muon lr 0.02) | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | Modern preset: RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention (`modern_block=true`) | **63,027,047** | 0 vs control; -362,137 / -0.571291% vs dense 63,389,184 |
  | `modern_clean_lr002` | candidate (clean retention, Muon lr 0.02) | `--rope --swiglu --qk-norm --gated-attn --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | Clean explicit flags: LayerNorm (no RMSNorm), no value residual, `modern_block=false`; RoPE/SwiGLU/QK-norm/gated attention on | **63,040,096** | **+13,049 / +0.020704%** vs control; -349,088 / -0.550706% vs dense |

  **Capacity note (verified):** the candidate parameter count is **63,040,096**,
  not 63,027,047; the comparator is 63,027,047. The capacity rule is fail-closed:
  every arm's actual `eval.json`/`run.json`/checkpoint params must equal its
  exact CPU-verified count (reconfirmed from `TransformerLM.from_config` on CPU
  in the worktree: 63,027,047 and 63,040,096, exact config match) and lie within
  the frozen 1.0% tolerance of dense reference 63,389,184. Muon lr is identical
  (0.02) on both arms; only the architecture flags differ.
- Frozen recipe/eval (identical to the screen and confirmed Modern+Muon
  package): 3,052 steps x batch 32 x grad_accum 8 x seq 512 = **400,031,744
  tokens**; AdamW fallback lr 6e-4, betas (0.9, 0.95), wd 0.1; Muon momentum
  0.95, Nesterov on, NS steps 5, wd 0.1, scale standard, lr 0.02; cosine warmup
  16; log/val/save 20/100/500; `--causal-sdpa --no-checkpoint`; 8 layers, dim
  768, 12 heads, vocab 8192, max_seq 512; pinned 1 GB corpus-v6 shard
  (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`, min_id 2,
  max_id 8191, out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key).
- Frozen gate (fail-closed): `gate_type=noninferiority`, margin **+0.01 nats**
  (float tolerance 1e-12). Let `delta_s = eval_loss(modern_clean_lr002, s) -
  eval_loss(modern_full_muon, s)`. **PASS** iff all 6 expected paired runs are
  VALID and `mean(delta_s) <= +0.01 + 1e-12` nats AND every per-seed
  `delta_s <= +0.01 + 1e-12` nats. **FAIL** iff all 6 runs are VALID and the
  pass rule does not hold (gate_pass=false, not promoted). **NO-DATA** on any
  missing/extra/duplicate/corrupt/tampered/param/config/optimizer/CLI/corpus/
  eval-pin mismatch or config/hash failure (never PASS, never FAIL evidence).
  The summary also records a frozen superiority diagnostic (`delta_s < 0` on all
  3 seeds AND `mean <= -0.01 + 1e-12`) for transparency; it is **not** the
  confirmation gate and **did not pass**. Non-inferiority/retention only, not a
  significance test and not a superiority claim. Seeds are never dropped; no
  outcome-driven reruns or per-arm tuning; throughput/wall/peak memory are
  descriptive only, not gate inputs.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-cmm-clean2`, huid `gentle-eagle-b8`, id
  `3f05645b-43a3-4507-96c1-da2d72dc6980`, ip `144.31.250.244`, port 19849,
  $0.31/h, workspace `/workspace/cleanmodernmuon`; TTL 14 h (removal scheduled
  `2026-12-30 04:52 UTC` in `lium_up_atomzero-cmm-clean2.json`, 6,778 B
  UTF-16LE, SHA-256
  `602207c9184ea493db5a8bcce300f76d9022022b2ad96d3d93705730575a7ca6`,
  listing `Budget $5.50 at $0.31/h`). Actual pod spend cap was **$4.34**
  (launch log `cap=4.34`, pod info `spend_cap_usd=4.34`), below the frozen
  `$5.50` planning ceiling; this lower safety cap is not a gate input (see
  Warnings).
- Launch log `run_clean_modern_muon_confirmation_modern_clean_lr002_launch.log`
  (UTF-16LE, 31,010 B, SHA-256
  `0800979f96a7105bf7923ff67d51a98b26ff6a9052b5b21efe1cb6555b559014`):
  `UP_EXIT=0`, pod identity above, `SSH_READY attempt=1`, `SCP attempt=1 rc=0`,
  bundle SHA-256 verified local=remote
  `1b0a88858887ad70b5af7b400b778bcb1ef4421dd1c983c0c69d1009eda314e0`,
  `EXTRACT_OK attempt=1`, tokenizers 0.23.3 installed, `START rc=0`.
  Extracted-bundle `check_env` JSON after `START rc=0`: `ok=true`, errors `[]`,
  `cuda_available=true`, `cuda_device=NVIDIA GeForce RTX 4090`, `python=3.12.3`,
  `torch=2.12.0+cu130`, `numpy=2.5.4`, `tokenizers=0.23.3`, umbrella LF/canonical
  hashes match, free disk 413.49 GB.
- Pod info `lium_clean_modern_muon_confirmation_modern_clean_lr002.json`
  (UTF-8 BOM, 2,030 B, SHA-256
  `dc522225763b5b5ada0e8b533b92a2f72f2796e33f4bf5e2a46023e30cba6cb7`):
  pod `atomzero-cmm-clean2`, id/huid/ip/port above, status RUNNING,
  `spend_cap_usd=4.34`, `price_per_hour=0.31`.
- Runner started `2026-12-29T14:54:12Z` (`pins check OK files=62 phase_key=
  confirmation_modern_clean_lr002 config_sha=df6f090f...`); preflight compile
  and `--help` passed for both arms; 1 GB shard range-downloaded and verified
  at `2026-12-29T14:55:38Z` (bytes 1,000,000,000; tokens 500,000,000; min_id 2;
  max_id 8191; out_of_vocab 0; pinned SHA-256). All 6 runs completed
  sequentially on the first attempts (train attempt 1/2, eval attempt 1/3, no
  retries or resumes): `modern_full_muon_s20270221` 14:55:38Z-15:38:57Z (wall
  2,592.5 s), `modern_clean_lr002_s20270221` 15:38:57Z-16:20:55Z (wall
  2,512.5 s), `modern_full_muon_s20270222` 16:20:55Z-17:04:32Z (wall 2,611.6 s),
  `modern_clean_lr002_s20270222` 17:04:32Z-17:46:23Z (wall 2,504.0 s),
  `modern_full_muon_s20270223` 17:46:23Z-18:29:47Z (wall 2,599.0 s),
  `modern_clean_lr002_s20270223` 18:29:47Z-19:11:28Z (wall 2,495.8 s). Runner
  logged `ALL RUNS COMPLETE` at 19:11:28Z; `pod_summary.json` has all 6
  completed_run ids in order, `failed={}`, `final_validation_problems=[]`,
  `finished_utc=2026-12-29T19:11:28Z`; `status_confirmation_modern_clean_lr002.json`
  has `state=done`, `error=null`, `failed={}`, `run_index=6`, `total_runs=6`,
  `step=3052`, `tokens=400031744`, `updated_utc=2026-12-29T19:11:28Z`.
- Watcher started `2026-12-29T14:55:07Z` (`WATCH_START`); observed `state=done`
  at 19:12:11Z, `RUN_DONE` 19:12:14Z, download ok bytes 82,847 at 19:12:21Z,
  extracted 51 files / 555,576 B at 19:12:21Z; removed the pod at 19:12:26Z
  (`Removed 1 pod(s): gentle-eagle-b8`; known lium CLI post-removal traceback
  with rc=1), verified exact pod absence via `lium ps --json` rc=0 at
  19:12:30Z (`pod_removed_verified=true`; snapshot lists only
  `atomzero-config2-confirm`, no target identity), ran aggregate rc=0 at
  19:12:30Z, wrote `clean_modern_muon_confirmation_modern_clean_lr002_watch_done.json`
  (`ts=2026-12-29T19:12:30Z`), and logged `WATCH_DONE`. No Lium API calls or pod
  actions were made during finalization; active pods (`atomzero-modernttt`,
  `atomzero-config2-confirm`) and all other pods were untouched.
- Final checkpoints (`artifacts/confirmation_modern_clean_lr002/<run_id>/ckpt/model.pt`)
  were checked remotely for existence/non-empty size and excluded from download
  by the frozen watcher policy (`excluded_patterns` = `artifacts/*/*/ckpt/model*.pt`,
  `artifacts/*/ckpt/model*.pt`); local artifacts contain `run.json`, `eval.json`,
  train/eval console logs, `ckpt/train_log.jsonl`, `resume_meta.json`,
  `train_spent_seconds.json`, `corpus_meta.json`, `pod_summary.json`,
  `runner.log`, `pins.json`, `research/` configs, driver pid/out and status JSON;
  no checkpoint weights.

## 3. Results (per paired seed, held-out NLL nats)

| Seed | Arm | Eval NLL | Delta vs comparator (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20270221 | `modern_full_muon` | 2.941651176661253 | 0 (ref) | 0 (ref) | 18.9471055 | 2592.5 | 154,303.47 | 9,110 |
| 20270221 | `modern_clean_lr002` | 2.9430790171027184 | +0.0014278404414653778 | +0.0005352304978314404 | 18.9741783 | 2512.5 | 159,216.61 | 8,432 |
| 20270222 | `modern_full_muon` | 2.9470147378742695 | 0 (ref) | 0 (ref) | 19.0490025 | 2611.6 | 153,174.97 | 9,110 |
| 20270222 | `modern_clean_lr002` | 2.9444516077637672 | -0.002563130110502243 | -0.0009607974149015153 | 19.0002399 | 2504.0 | 159,757.09 | 8,432 |
| 20270223 | `modern_full_muon` | 2.9483332596719265 | 0 (ref) | 0 (ref) | 19.0741356 | 2599.0 | 153,917.56 | 9,110 |
| 20270223 | `modern_clean_lr002` | 2.9537176452577114 | +0.005384385585784912 | +0.0020183539378109128 | 19.1771151 | 2495.8 | 160,281.97 | 8,432 |

- All 6 paired runs VALID (6/6; 3/3 seeds), `integrity_ok=true`, `problems=[]`,
  config validation true (LF/canonical/source-manifest hashes match), capacity
  match true (actual params equal exact expected on `eval.json`, `run.json` and
  checkpoint metadata for every run), no extra/missing/duplicate artifacts,
  empty `no_data_runs`. Each run matches the frozen arm identity/config/CLI/order
  (`run_index` 1-6), optimizer metadata (`optimizer_name=muon`, per-arm
  `optimizer_config` exactly `muon_lr=0.02, momentum=0.95, nesterov=true,
  ns_steps=5, wd=0.1, scale=standard`), corpus/eval pins (windows 64, seq 512,
  bytes 126,114, tokens 32,768, step 3052, seen 400,031,744) and checkpoint
  metadata (step 3052, seen 400,031,744, params exact).
- Exact losses: comparator mean `2.945666391402483`, candidate mean
  `2.9470827567080655`. Exact per-seed deltas (candidate - comparator):
  `+0.0014278404414653778`, `-0.002563130110502243`,
  `+0.005384385585784912` nats. Candidate is slightly worse on 2 of 3 seeds
  (20270221, 20270223) and better on 20270222.
- `eval.json` is a one-item list with the literal `loss` key; `run.json`
  `eval_loss`, `ppl`/`bpb` formulas (`ppl=exp(loss)`,
  `bpb=loss/ln(2)*tokens/bytes`), `final_row` (step 3052, tokens 400,031,744),
  `resume_meta.json`, `train_spent_seconds.json` and `ckpt/train_log.jsonl`
  final row all agree with the summary for all 6 runs. Raw
  `final_train_val_loss` is `null`; the gate metric is the held-out
  `eval.json` `loss`, verified equal to `run.json` `eval_loss`.
- Params/capacity: comparator 63,027,047, candidate 63,040,096 (+13,049 /
  +0.020704% vs comparator; -349,088 / -0.550706% vs dense 63,389,184); exact
  match on all 6 runs and exact CPU parameter count/config match.

## 4. Aggregate and gate outcome

- Per-seed deltas `[+0.0014278404414653778, -0.002563130110502243,
  +0.005384385585784912]` nats. **Mean delta +0.0014163653055826824 nats**
  (+0.048083% of comparator mean; mean delta bpb +0.0005309290069135386); sample
  sd (ddof=1) 0.003973770274530263; paired Cohen's dz +0.35642858236190067;
  min -0.002563130110502243; max +0.005384385585784912. Mean candidate bpb
  1.1047232766465165 vs comparator 1.104192347639603; mean candidate PPL
  19.050511102929246 vs comparator 19.0234145341027.
- Gate conditions (all recorded): `all_6_runs_valid=true`,
  `all_3_seeds_valid=true`, `config_valid=true`,
  `all_per_seed_deltas_lte_margin=true` (worst delta +0.0053843856 <= +0.01),
  `mean_delta_lte_margin=true` (+0.0014163653 <= +0.01),
  `clean_noninferiority_passed=true`; **superiority diagnostic**:
  `all_per_seed_deltas_negative=false`,
  `mean_delta_lte_superiority_threshold=false`, `superiority_passed=false`.
  `gate_type=noninferiority`, `gate_pass=true`, **`verdict=PASS`**,
  `no_data_runs=[]`.
- Threshold arithmetic: +0.01 margin is 0.0085836347 nats above the mean delta
  and 0.0046156144 nats above the worst per-seed delta; the -0.01 superiority
  threshold is 0.0114163653 nats below the mean delta. No condition is near
  the 1e-12 float tolerance boundary.
- **What PASS means here:** the clean-block candidate stayed within the frozen
  +0.01-nat non-inferiority margin on all three fresh paired seeds; it is
  **not** superiority, not a significance test and not proof that RMSNorm/value
  residual are unnecessary or harmful. The candidate was slightly worse on
  average (+0.0014 nats) and on 2/3 seeds, and the superiority diagnostic is
  false. No threshold, arm, seed or recipe was altered after seeing results.
- Descriptive cost/throughput (not gate inputs; candidate vs comparator): mean
  wall 2,504.10 s vs 2,601.03 s (ratio 0.9627, -3.73% wall); mean tok/s
  159,751.89 vs 153,798.67 (ratio 1.0387, +3.87%); mean peak memory 8,432 MiB
  vs 9,110 MiB (ratio 0.9256, -7.44%). Peak memory is the max GPU/RSS figure
  recorded per run; throughput varies with shared GPU conditions.
- Params/capacity: all actual `eval.json`/`run.json`/checkpoint params match
  expected exactly (comparator 63,027,047; candidate 63,040,096; paired delta
  +13,049 / +0.020704%); both within the 1.0% dense tolerance; dense reference
  63,389,184 (-0.571291% / -0.550706%). Reported deltas are not tuning gates.

## 5. What this does and does not claim

- It closes the pre-registered 3-seed paired confirmation of the clean Modern
  block simplification as a **non-inferiority / retention PASS**: on seeds
  20270221-20270223, at matched ~63M capacity, the frozen 400,031,744-token
  recipe and fixed 64-window held-out eval, `modern_clean_lr002` stayed within
  the frozen +0.01-nat margin of `modern_full_muon` (mean +0.001416 nats;
  in-margin on all 3 seeds).
- It does **not** show superiority, statistically significant improvement, or
  that RMSNorm and value residual are unnecessary or harmful; the candidate was
  slightly worse on average and on 2 of 3 seeds, and the superiority diagnostic
  is false. It is not a promotion claim and changes no default: the confirmed
  Modern block + Muon baseline (63,027,047 params) remains retained; the clean
  candidate is recorded as a within-margin simplification for any future
  follow-up that would need its own pre-registered gate.
- It makes no release, capability, ASI/RSI or Terminal-Bench claim; long-context
  claims are not supported at seq 512; wall/tok-s/peak memory are descriptive
  only. No frozen-eval tuning, per-arm tuning, seed dropping, outcome-driven
  reruns or threshold changes were done; failed/NO-GO/NO-DATA results would be
  kept with exact counts and hashes.

## 6. Artifacts, archive and verification

- Local downloaded artifacts
  `%TEMP%/opencode/clean_modern_muon_confirmation_modern_clean_lr002_artifacts/`:
  51 files, 555,576 B (6 run dirs x 7 files = 42 + `corpus_meta.json`,
  `pod_summary.json`, `runner.log` + 2 `research/` configs + `driver_confirmation_modern_clean_lr002.pid`,
  `pins.json`, `runner_confirmation_modern_clean_lr002.out`,
  `status_confirmation_modern_clean_lr002.json`). Manifest
  `clean_modern_muon_confirmation_modern_clean_lr002_artifacts_manifest.json`:
  12,784 B, SHA-256
  `9bb2f7344be546749044196460fd6ff6e5d319a31c2198c09afdec5744763783`
  (`generated_utc=2026-12-29T19:12:21Z`, `count=51`, `bytes=555576`,
  `tar_bytes=82847`); 51/51 paths/sizes/SHA-256 matched disk with no missing,
  extra or duplicate files. Results tar
  `clean_modern_muon_confirmation_modern_clean_lr002_results.tar.gz`: 82,847 B,
  SHA-256 `d8c9cf170acba3f5d04ffb5728413edc9530fe1c6b2b9de710530f9a0fdd1043`;
  51 regular files + 13 directories, members match manifest exactly and
  roundtrip byte-identical to disk. No checkpoint weights.
- Summary `clean_modern_muon_confirmation_modern_clean_lr002_summary.json`:
  110,276 B, SHA-256
  `b8e60122cd9a3f2fbdee47d7b9d118165493b46277f8485b405cc132b59460d5`
  (`generated_utc=2026-12-29T19:12:30Z`, `integrity_ok=true`, `problems=[]`).
  Aggregate log `clean_modern_muon_confirmation_modern_clean_lr002_aggregate.log`:
  1,973 B, SHA-256
  `92a3a92c3f3c72267f537237744c1f3ba3f543a9e3e88b675f90c570d76f3ce3`.
  Watch done `clean_modern_muon_confirmation_modern_clean_lr002_watch_done.json`:
  9,340 B, SHA-256
  `386f5a9b73f6462d698c0775cd9adb3bb298c3802186964b8618b4b7daaf4431`
  (`ts=2026-12-29T19:12:30Z`, `aggregate_rc=0`, `artifact_files=51`,
  `artifact_bytes=555576`, `pod_removed_attempted=true`,
  `pod_removed_verified=true`, `recovered_local=false`). Watch log: 77,244 B,
  SHA-256 `09646674a8fdf5463e7ad02411279ce7f869646d2b2e27c4045500633eabcc02`;
  stdout 77,234 B, SHA-256
  `8fb772b1ed3c2b106b33d30aa887efb7f26c36beecd7779093041aaa4b140f94`;
  stderr 0 B (SHA-256 `e3b0c442...b855`).
- Independent verification: script
  `verify_confirmation_independent.py`, report
  `verify_confirmation_clean.json`, log `verify_confirmation_clean.out`
  (109/109 checks passed, 0 failed, discrepancies `[]`; strict JSON duplicate/
  non-finite rejection, raw per-run recomputation of all 6 losses/deltas/means/
  sd/dz, capacity/params, config/source-manifest/pins/bundle hashes, manifest/
  tar roundtrip, watch/aggregate/launch provenance, and CPU param count
  63,027,047 / 63,040,096). Independent aggregate rerun
  `clean_modern_muon_confirmation_modern_clean_lr002_summary_verify.json`
  (110,276 B, SHA-256
  `b65d9c1946a1986ab1c3dc4b6524024ac82074b97933cb9e573ce5819f2d0650`,
  rc 0, generated 2026-12-29T19:24:36Z) differs from the delivered summary only
  in `generated_utc` (19:12:30Z vs 19:24:36Z) and path-only
  `config_path`/`artifacts_dir`; aggregate, conditions, runs and gate booleans
  are identical. Rerun log
  `clean_modern_muon_confirmation_modern_clean_lr002_aggregate_verify.log`:
  1,951 B, SHA-256
  `dfbe3f72d5a0896d0e9649780e45814fda803b72d2101ee824b37db8714ab93c`.
<!-- ARCHIVE_DETAIL_START -->
- Storage Box archive: `/atomzero-archive/2026-12-29/clean_modern_muon_confirmation/`
  with `artifacts/` (51 files, 555,576 B) and `result_meta/`
  (37 files, 1,409,197 B; total 88 files,
  1,964,773 B). Uploaded with the official
  `research/archive_to_storage.py` from `clean_modern_muon_wt` (no
  `--delete-local`); logs
  `...\opencode\cmm_msconv_finalize_tmp\archive_clean_modern_muon_2026-12-29.log` and
  `..._verify.log`; recursive remote SHA-256 verification (two final passes)
  confirmed 88/88 files, 1964773/1964773
  bytes, 17/17 dirs, no missing/extra files or dirs and
  zero size/SHA-256 mismatches. Receipt
  (`...\opencode\cmm_msconv_finalize_tmp\receipt_clean_modern_muon_confirmation.md`, also
  archived as `result_meta/receipt_clean_modern_muon_confirmation.md`) and finalization receipt
  JSON are embedded below/alongside.
<!-- ARCHIVE_DETAIL_END -->

<!-- RECEIPT_START -->
## Clean Modern+Muon Confirmation archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/clean_modern_muon_confirmation`
- `artifacts` -> 51 files, 555576 bytes (downloaded
  `clean_modern_muon_confirmation_modern_clean_lr002_artifacts/`: six confirmation run dirs with `run.json`/`eval.json`/train+eval console logs, `ckpt/train_log.jsonl`, `resume_meta.json`, `train_spent_seconds.json`; `corpus_meta.json`, `pod_summary.json`, `runner.log`, `pins.json` (50,359 B, SHA-256 `c66a9ee72a445cb2222fd56fdc65822061c434b8ce0204ee190c6356b84cef27`, 62 pinned files), `research/` screen + confirmation + umbrella configs, driver pid/out, status JSON; final checkpoints `artifacts/*/*/ckpt/model*.pt` excluded by frozen watcher policy).
- `result_meta` -> 37 files, 1409197 bytes: `CLEAN_MODERN_MUON_SCREEN_PREREG.md`, `CLEAN_MODERN_MUON_SCREEN_RESULTS.md`, `CLEAN_MODERN_MUON_CONFIRMATION_RESULTS.md`, receipt markdown/finalization receipt JSON, summary (110,276 B, SHA-256 `b8e60122cd9a3f2fbdee47d7b9d118165493b46277f8485b405cc132b59460d5`), manifest (12,784 B, SHA-256 `9bb2f7344be546749044196460fd6ff6e5d319a31c2198c09afdec5744763783`), results tar (82,847 B, SHA-256 `d8c9cf170acba3f5d04ffb5728413edc9530fe1c6b2b9de710530f9a0fdd1043`), aggregate log, watch done/log/stdout/stderr, pod info/up/launch logs, all 5 configs, schema, seed scan, source manifest, build meta, bundle SHA manifest and bundle tar, independent verification script/JSON/log + CPU param check + aggregate rerun summary/log, pytest log, remote verification script, and `clean_modern_muon_confirmation_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` from `clean_modern_muon_wt`
  (`--remote-root /atomzero-archive/2026-12-29/clean_modern_muon_confirmation`, no `--delete-local`); logs
  `...\cmm_msconv_finalize_tmp\archive_clean_modern_muon_2026-12-29.log` and
  `...\cmm_msconv_finalize_tmp\archive_clean_modern_muon_2026-12-29_verify.log`. Passes at build:
  PASS1_INITIAL 2026-12-29T19:34:43Z->2026-12-29T19:36:41Z rc=0 ok=true; PASS2_FINAL 2026-12-29T19:37:01Z->2026-12-29T19:38:04Z rc=0 ok=true; PASS3_FINAL_REFRESH 2026-12-29T19:40:08Z->2026-12-29T19:41:24Z rc=0 ok=true. Post-upload recursive remote SHA-256 verification (two
  passes after the final refresh) confirmed 88/88 files,
  1964773/1964773 bytes, 17/17 directories,
  missing `[]`, extra `[]`, missing/extra dirs `[]`, size mismatches `[]`,
  SHA-256 mismatches `[]`.
- Archive ok timestamp: 2026-12-29T19:36:41Z.
- Summary SHA-256: `b8e60122cd9a3f2fbdee47d7b9d118165493b46277f8485b405cc132b59460d5`; verdict **PASS**
  (noninferiority/retention ONLY, `integrity_ok=true`, 6/6 runs VALID, 3 seeds, `gate_type=noninferiority` margin +0.01 nats, `gate_pass=true`, `clean_noninferiority_passed=true`, `superiority_passed=false`; mean delta +0.0014163653 nats, per-seed [+0.0014278404, -0.0025631301, +0.0053843856], all <= +0.01; candidate `modern_clean_lr002` 63,040,096 params vs `modern_full_muon` 63,027,047; NOT superiority/promotion; fresh seeds 20270221-20270223; 400,031,744 tokens/arm; no tuning). Local copies kept at
  `...\opencode\clean_modern_muon_confirmation_modern_clean_lr002_artifacts\`, `...\opencode\clean_modern_muon_confirmation_modern_clean_lr002_summary.json`
  and staged `...\cmm_msconv_finalize_tmp\clean_stage_2026-12-29\{artifacts,result_meta}\`.

<!-- RECEIPT_END -->

## 7. Warnings and observations

- Known lium behavior: the `lium rm` invocation at 19:12:26Z printed
  `Removed 1 pod(s): gentle-eagle-b8` then raised a CLI traceback with rc=1;
  exact pod absence was verified by the watcher with read-only `lium ps --json`
  rc=0 at 19:12:30Z (`pod_removed_verified=true`; snapshot contains
  `atomzero-config2-confirm` only and no target id/huid/name). No active pod was
  touched during finalization; no Lium API calls were made by the finalizer.
- Actual pod spend cap was **$4.34** (launch log `cap=4.34`, pod info
  `spend_cap_usd=4.34`) versus the frozen config planning ceiling `$5.50`;
  `lium up` printed `Budget $5.50 at $0.31/h`, TTL was 14 h (scheduled removal
  2026-12-30 04:52 UTC), and actual usage was ~4.3 h (~$1.33 at $0.31/h), below
  both. This lower safety cap is not a gate input and did not affect training,
  evaluation or the gate.
- **Capacity clarification:** the user-facing summary line listed the confirmed
  control count 63,027,047; the candidate `modern_clean_lr002` is **63,040,096
  params** (+13,049 / +0.020704% vs comparator) as frozen in the config,
  recorded in every run/eval/checkpoint and reconfirmed by CPU parameter count.
  No capacity discrepancy or tamper was found.
- `watch_done.pod_ps` is a truncated 2,103-char `lium ps --json` snapshot with
  no target identity. Watch log (UTF-8) and watch stdout (ASCII-safe) have the
  same line count and differ only on U+FFFD vs `?` replacement characters in
  the lium rm traceback; stderr is 0 B and the final
  `2026-12-29T19:12:30Z WATCH_DONE` line is present in both.
- Raw `run.json` carries `final_train_val_loss: null`; the gate metric is the
  literal `eval.json` `loss` key, verified equal to `run.json` `eval_loss` for
  all 6 runs. Final checkpoint weights were excluded from the local archive by
  frozen watcher policy after remote existence/non-empty checks; checkpoint
  metadata is captured in `run.json`/`eval.json` for every run.
- Seed note: confirmation seeds 20270221-20270223 had zero operational
  collisions in the frozen scan; a finalization scan found only the packages'
  own files plus coarse planning-range prose `20270204-20270223` inside other
  packages' `reserved_seeds_avoided` metadata (no config/run_order/result/
  fixture assignment). No seed shift was needed.
- Archive-tool caveat: `research/archive_to_storage.py` compares only remote
  byte size before deciding to upload. Finalization verified every remote file
  by SHA-256 and refreshed any same-size changed files from this archive root
  only (see receipt). Other date folders/archives were not touched.

## 8. Next action

Record this 3-seed paired result as a **non-inferiority / retention PASS only**
for `modern_clean_lr002`; do **not** claim superiority, significance or
promotion, and do not alter thresholds or rerun on these seeds. Retain the
confirmed Modern block + Muon 8L/768/12H/ff2048 63,027,047 baseline; the clean
simplification remains a within-margin follow-up candidate requiring its own
pre-registered promotion gate if ever pursued. This result and its receipt are
integrated locally into `agent/dev` (no push/publication); exact hashes and
counts are archived on the Storage Box.
