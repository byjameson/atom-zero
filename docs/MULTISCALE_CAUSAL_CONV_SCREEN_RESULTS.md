# Multi-Scale Causal Depthwise Convolution on Modern+Muon 63M - Screen Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - CANDIDATE_SELECTED (`local` selected for confirmation only; no promotion)**.

This is a **pre-registered single-seed screen only**: it is not a confirmation,
significance test, release, capability, ASI/RSI or Terminal-Bench claim. On the
confirmed Modern block + Muon backbone at matched ~63M capacity and identical
recipe/optimizer flags, `msconv_local` (single dilation 1, causal depthwise
kernel 4, ff=2047, 63,033,191 params) beat the frozen `modern_muon_control`
(63,027,047 params) by **-0.0129884891 nats**, passing the frozen -0.01 nats
screen threshold, while `msconv_3scale` (dilations 1,2,4, ff=2044, exact
63,027,047 params) scored **-0.0076436922 nats** and missed the threshold by
0.0023563078 nats. Only `msconv_local` passed, so it was selected as the sole
candidate for the pre-frozen paired confirmation on seeds 20270217-20270219;
`msconv_3scale` was **not advanced** and its pre-frozen confirmation config was
**not launched**. No tuning, reruns, seed changes or threshold changes were
done. Results below were independently recomputed from the downloaded raw
`run.json`/`eval.json` artifacts (44/44 checks passed, zero discrepancies) in
`verify_screen_ms.json`.

**Finalization note:** the screen was run and reported in
`multiscale_conv_screen_summary.json` (generated 2026-12-29T13:46:27Z) before
the confirmation launched, but no screen-results document had been committed
to the branch at freeze time. This document was recorded during finalization
from the frozen screen summary/manifest/artifacts/logs without modifying any
frozen evidence; the confirmation config was launched by the watcher using the
same frozen screen summary's `selected_candidate=local` selection.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/multiscale-causal-conv`, feature/implementation
  commit `ce8c6aa4e76cede685c78f94cf3a32e2059fac04`
  (`feat: add opt-in multi-scale causal depthwise conv (--ms-conv)`), freeze
  package commit `e047862abaf7ffc9b12c6b18bfbe70a0a40a9bda` (`research: freeze
  multiscale causal conv screen + confirmation package`), base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`; worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/multiscale_causal_conv_wt`.
  Full protocol in
  [`MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md`](MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md)
  (24,837 B, LF/raw SHA-256
  `fe53b6c9856e9b084c3ad3d47ac399a52762a5f9e0a86f293cf198f90d3a6eb6`). Publishing
  remains local-only.
- Frozen configs and hashes (all re-verified from branch files, artifact
  copies, bundle pins and summary; all LF-only with no BOM, so raw SHA-256
  equals LF SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/multiscale_conv_screen_config.json` | 28,579 | `ea39007e35010affe4f8d001a0738c60f58b6529f24c5708d0fe240eb8b15384` | `2903ac3a8597b3ce7411f92fee4f31147b4803150f1bc2925c34741f29c0b06a` |
  | `research/multiscale_conv_confirm_3scale_config.json` | 24,050 | `2cf1e0b685c1937629b9c4dec865525f1ae9136ef6ae6ec392ffb895988bcf4b` | `b4cceecf09b077533073fa07f54bddc0404a47a5d085eeb07360d62e6176f93d` |
  | `research/multiscale_conv_confirm_local_config.json` | 23,992 | `d80e1ad2715acea56269d6b43a1db9ac1bea63f6bcf6ad8e6b866b0e81d5b5f2` | `05971003c4d7bac9ccf6c727a62203758cf299b1bba7cb553bc895d15bf2ca49` |
  | `research/multiscale_conv_config.json` (umbrella) | 8,063 | `1265cb419109dde87f4bdf84b952bfeea36085a6d85d98f90846cfb3512624f2` | `a09cb680d6163fcce296c92d0ffa655141520d61d8b9ca20b39374b36d6aff5c` |

- Source manifest canonical SHA-256
  `25ab3bb0e2b8533e951eee6c2eced87c9da9f40605b9ab48a2f83d5866f18d26`
  (10 pinned arm source files at implementation commit `ce8c6aa4`:
  `src/atomzero/__init__.py`, `transformer.py`, `lora.py`,
  `gated_deltanet.py`, `muon.py`, `ttt_memory.py`, `research/__init__.py`,
  `train_dense_lm.py`, `eval_pretrain.py`, `adapter_runtime.py`; git blob
  SHA-1 and LF SHA-256 re-verified). Frozen bundle
  `multiscale_causal_conv_bundle.tar`: 336,409 B, SHA-256
  `4d831dc5b1a02f0b0ba4e530d0576b9861e566c9f6eac91e14eaac3cb095f846`;
  `multiscale_causal_conv_build_meta.json`: 36,398 B, SHA-256
  `c3e0d3dce3f1f4928f9da1885ab8fd7cba229064f85a3318e66d76eeff5d2089`;
  `multiscale_causal_conv_bundle_sha256.txt`: 2,043 B, SHA-256
  `3ffe248280bcb860dbc6513e562cbc0f3b0e602f4d4559ee0c250d900d2742a8`;
  `pins.json`: 37,103 B, SHA-256
  `07b59c5f96c6f74cdb9013ebcb0da6e660f07b12e655f344ad6738466b789684`,
  43/43 pinned files verified against the bundle directory (3 arms x 10 source
  files + 3 phase configs + umbrella + 5 harness modules + tokenizer +
  `check_env.py` + `arch2_confirmation_schema.py` + status/start scripts;
  `pins.json` itself is the 44th file in the tar).
- Feature `--ms-conv {none,3scale,local}` (default `none`, bit-identical off):
  per full-attention block, before block computation,
  `x = x + sum_d DepthwiseConv1d(dim, dim, kernel_size=4, dilation=d,
  groups=dim, bias=False)(pad_left(x))` with causal left padding
  `d * (4 - 1)` on hidden `(B,T,D)` layout; `3scale` uses dilations (1,2,4),
  `local` uses dilation (1) only. Conv weights are 3D `(dim,1,4)`, zero-
  initialized via an overridden `reset_parameters` consuming no RNG (so
  control/candidate shared trunk init is identical and step-0 logits equal);
  3D conv weights stay in the AdamW group (never Muon); config/resume
  serialize/validate `ms_conv`/dilations/kernel. Causality is tested: position
  t sees only t, t-d, t-2d, t-3d (max lag 3 tokens for local, 12 for 3scale);
  `forward_checkpointed` parity and arbitrary T tested in
  `tests/test_multiscale_causal_conv.py`.
- Seeds: screen **20270216**; pre-frozen confirmation seeds **20270217,
  20270218, 20270219** (not run at screen time). The 2026-12-29 fail-closed
  scan for exact regex `2027021[6-9]` found zero main/worktree/git-history
  hits; only top-level `next_arch_report_recovered.txt` allocation prose
  mentioned them. No shift needed.
- Screen design (3 arms, 1 seed = 3 sequential runs: control, 3scale, local):

  | Arm | `--ms-conv` / ff | Conv params | Expected/actual params | Delta vs control | Muon flags |
  | --- | --- | ---: | ---: | ---: | --- |
  | `modern_muon_control` | `none` / 2048 | 0 | 63,027,047 | 0 (0.0%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `msconv_3scale` | `3scale` (1,2,4) / 2044 | 73,728 (3,072 x 3 dilations x 8 layers) | 63,027,047 | 0 (0.0%) | same Muon flags |
  | `msconv_local` | `local` (1) / 2047 | 24,576 (3,072 x 8 layers) | 63,033,191 | +6,144 (+0.009748%) | same Muon flags |

  Capacity is fail-closed: each depthwise conv of kernel 4 over dim 768 has
  3,072 params; `3scale` offsets 73,728 conv params by ff 2048->2044
  (-4 x 18,432 = -73,728); `local` adds 24,576 conv params minus ff 2048->2047
  savings 18,432 = +6,144 net. Tolerance is 0.5% of control baseline
  63,027,047; every run's actual eval/run/checkpoint params must equal exact
  expected count. CPU `TransformerLM.from_config` counts reconfirmed
  63,027,047 / 63,027,047 / 63,033,191 and exact config subsets during
  finalization. All arms use 8 layers, dim 768, 12 heads, vocab 8192, max_seq
  512, Modern block preset (`--modern-block`: RoPE, RMSNorm, SwiGLU, QK-norm,
  value residual, gated attention), `causal_sdpa=true`, no gradient
  checkpointing.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW fallback lr 6e-4 cosine, Muon base lr 0.02
  momentum 0.95 Nesterov on NS steps 5 wd 0.1 scale standard, warmup 16,
  log/val/save 20/100/500; pinned 1 GB corpus-v6 shard (1,000,000,000 B,
  500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2 max_id 8191 out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key).
- Screen gate (fail-closed): all 3 expected runs VALID with exact frozen
  pins/hashes/params/config/CLI/corpus/eval/checkpoint metadata and no
  missing/extra/duplicate/tampered artifacts (any failure -> `NO-DATA`). Each
  candidate passes independently iff
  `delta = eval_loss(candidate) - eval_loss(control) <= -0.01 + 1e-12` nats.
  Selection: neither passes -> NO-GO (launch no confirmation); exactly one
  passes -> that candidate; both pass -> lower screen loss wins, with
  pre-registered 0.005-nat tie-break (inclusive with 1e-12 tolerance) choosing
  `3scale`. Screen only; not confirmation evidence or promotion.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-msconv-screen`, huid `calm-fox-59`, id
  `0c76c567-03d3-42b7-87fb-8a0d8c233809`, ip `105.30.48.146`, port 20026,
  $0.25/h, workspace `/workspace/multiscalecausalconv`; TTL 10 h (removal
  scheduled `2026-12-29 21:15 UTC`), `lium up` printed `Budget $3.50 at
  $0.25/h` (`lium_up_atomzero-msconv-screen.json`, 6,514 B UTF-16LE, SHA-256
  `df078a9b962f7c65dfb3ede67f2aac18bd059240b95868bbc9a80ee81c127f4f`). Actual
  spend cap was **$2.50** (launch log `cap=2.5`, pod info `spend_cap_usd=2.5`),
  below the frozen `$3.50` planning cap; not a gate input.
- Launch log `run_multiscale_conv_screen_launch.log` (UTF-16LE, 32,304 B,
  SHA-256 `2cb73d6cd1fe4e52e8fda37375694cb026498848fdce81939fbac4b664a66889`):
  `UP_EXIT=0`, pod identity above, `SSH_READY attempt=1`, `SCP attempt=1 rc=0`,
  bundle SHA-256 verified local=remote
  `4d831dc5b1a02f0b0ba4e530d0576b9861e566c9f6eac91e14eaac3cb095f846`,
  `EXTRACT_OK attempt=1`, tokenizers 0.23.3 installed, `START rc=0`;
  extracted-bundle `check_env` after START: `ok=true`, errors `[]`,
  `cuda_available=true`, `cuda_device=NVIDIA GeForce RTX 4090`,
  `python=3.12.3`, `torch=2.12.0+cu130`, `numpy=2.5.4`,
  `tokenizers=0.23.3`, umbrella hashes match, free disk 183.29 GB.
  Pod info `lium_multiscale_conv_screen.json` (UTF-8 BOM, 1,737 B, SHA-256
  `4c07c21b31aaa3a4305757db7206a8db5407eb59aa7d5c05e599b4ef254d5bf7`):
  `atomzero-msconv-screen`, id/huid/ip/port above, status RUNNING,
  `spend_cap_usd=2.5`.
- Runner started `2026-12-29T11:17:13Z` (`pins check OK files=43 config_sha=
  ea39007e...`); preflight compile + `--help` passed for all 3 arms; 1 GB shard
  downloaded and verified at 11:26:08Z (bytes 1,000,000,000; tokens
  500,000,000; min_id 2; max_id 8191; out_of_vocab 0; pinned SHA-256). All 3
  runs completed sequentially on first attempts (train 1/2, eval 1/3, no
  retries/resumes): `modern_muon_control_s20270216` 11:26:08Z-12:07:20Z (wall
  2,463.5 s), `msconv_3scale_s20270216` 12:07:20Z-12:59:08Z (wall 3,102.1 s),
  `msconv_local_s20270216` 12:59:08Z-13:45:41Z (wall 2,787.3 s); runner logged
  `ALL RUNS COMPLETE` at 13:45:41Z; `pod_summary.json` completed all 3,
  `failed={}`, `final_validation_problems=[]`, `finished_utc=
  2026-12-29T13:45:41Z`; `status_screen.json` `state=done`, `error=null`,
  `failed={}`, `run_index=3`, `total_runs=3`, `step=3052`,
  `tokens=400031744`, `updated_utc=2026-12-29T13:45:41Z`.
- Watcher started `2026-12-29T11:18:24Z`; observed `state=done` at 13:46:03Z,
  `RUN_DONE` 13:46:07Z, download ok bytes 59,152 at 13:46:16Z, extracted 30
  files / 317,881 B at 13:46:17Z; removed pod at 13:46:23Z (`Removed 1 pod(s):
  calm-fox-59`; known lium post-removal traceback rc=1), verified exact pod
  absence via `lium ps --json` rc=0 at 13:46:27Z (`pod_removed_verified=true`;
  snapshot has other pod identities, no target), aggregate rc=0 at 13:46:27Z,
  wrote `multiscale_conv_screen_watch_done.json` (`ts=2026-12-29T13:46:27Z`),
  logged `WATCH_DONE`. No pod was touched by finalization.
- Final checkpoints (`artifacts/screen/<run_id>/ckpt/model.pt`) were verified
  remotely (existence + non-empty size) and excluded from download by frozen
  watcher policy (`excluded_patterns` = `artifacts/*/*/ckpt/model*.pt`,
  `artifacts/*/ckpt/model*.pt`); local artifacts contain `run.json`,
  `eval.json`, train/eval console logs, `ckpt/train_log.jsonl`,
  `resume_meta.json`, `train_spent_seconds.json`, `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, `pins.json`, `research/` configs, driver
  pid/out and status JSON; no checkpoint weights.

## 3. Results (single seed 20270216, held-out NLL nats)

| Arm | `--ms-conv` / ff | Params | Eval NLL | bpb | Delta vs control (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `modern_muon_control` | `none` / 2048 | 63,027,047 | 2.944163415580988 | 1.1036289524073302 | 0 (ref) | 0 (ref) | 18.9947650 | 2463.5 | 162,383.50 | 9,110 | VALID |
| `msconv_3scale` | `3scale` (1,2,4) / 2044 | 63,027,047 | 2.9365197233855724 | 1.10076369025323 | -0.007643692195415497 | -0.002865262154100101 | 18.8501284 | 3102.1 | 128,955.14 | 9,410 | VALID |
| `msconv_local` | `local` (1) / 2047 | 63,033,191 | 2.9311749264597893 | 1.0987601762496202 | -0.012988489121198654 | -0.004868776157709975 | 18.7496470 | 2787.3 | 143,519.44 | 8,928 | VALID |

All 3 runs VALID with empty `problems`; `integrity_ok=true`;
`problems=[]`; config validation true (LF/canonical/source-manifest hashes
match); capacity matching true (actual params equal exact frozen count on
eval/run/checkpoint for all three arms); exact frozen CLI/trainer/eval commands,
Muon flags, corpus/eval pins and positive wall/tok-s/peak-memory telemetry.
`eval.json` is a one-item list with literal `loss`; `ppl=exp(loss)` and
`bpb=loss/ln(2)*tokens/bytes` verified; `run.json` eval/params/config/checkpoint
metadata and `ckpt/train_log.jsonl` final row (step 3052, tokens 400,031,744)
match. Raw `final_train_val_loss` is `null`; gate metric is held-out `eval.json`
loss, verified equal to `run.json` `eval_loss`.

## 4. Aggregate and gate outcome

- Control eval loss `2.944163415580988`; `msconv_3scale` `2.9365197233855724`
  (delta **-0.007643692195415497** nats / -0.259622% of control; delta bpb
  -0.002865262154100101); `msconv_local` `2.9311749264597893` (delta
  **-0.012988489121198654** nats / -0.441161% of control; delta bpb
  -0.004868776157709975).
- Gate booleans: `all_3_runs_valid=true`, `config_valid=true`,
  `3scale_passed=false` (delta -0.0076436922 is above `-0.01 + 1e-12` by
  **0.0023563078** nats), `local_passed=true` (delta -0.0129884891 <=
  `-0.01 + 1e-12`, 0.0029884891 below the threshold),
  `candidate_selected=true`; `gate_pass=true`,
  `verdict=CANDIDATE_SELECTED`, `selected_candidate=local`,
  `selected_arm=msconv_local`, `selection_reason="only local passed the screen
  threshold"`, `tie_break_applied=false`, `no_data_runs=[]`.
- Absolute candidate loss difference `|2.9365197234 - 2.9311749265| =
  0.0053447969` nats; the 0.005 tie-break is not invoked because only
  `local` passed (and 0.0053448 > 0.005 anyway).
- Params/capacity: `modern_muon_control` 63,027,047, `msconv_3scale`
  63,027,047 (0 delta), `msconv_local` 63,033,191 (+6,144 / +0.009748% vs
  control); all within the frozen 0.5% tolerance; exact CPU-verified counts
  reconfirmed during finalization.
- Descriptive cost (not gate inputs): `msconv_3scale` wall 3,102.1 s
  (1.2592x control), tok/s 128,955.14 (0.7941x), peak memory 9,410 MiB
  (1.0329x); `msconv_local` wall 2,787.3 s (1.1314x), tok/s 143,519.44
  (0.8838x), peak memory 8,928 MiB (0.9800x). Both candidates were slower than
  control; local was faster than 3scale and lower peak memory.
- Per the pre-registered rule, only `msconv_local` advanced to the pre-frozen
  Phase B confirmation (`multiscale_conv_confirm_local_config.json`); the
  pre-frozen `3scale` confirmation config was not launched. No screen tuning,
  per-arm tuning, reruns or threshold changes were done.

## 5. What this does and does not claim

- It closes the pre-registered multi-scale causal conv screen as
  **CANDIDATE_SELECTED (`local`)**: on the single frozen seed 20270216, at
  matched ~63M capacity and the frozen 400,031,744-token recipe/64-window eval,
  `msconv_local` beat the confirmed Modern block + Muon control by
  -0.0129884891 nats, passing the frozen -0.01 nats screen threshold;
  `msconv_3scale` scored -0.0076436922 nats and failed, so only `local` was
  selected for confirmation.
- It does **not** confirm or promote `msconv_local`; the screen is single-seed
  only and the later 3-seed confirmation is a separate pre-registered result
  (see `MULTISCALE_CAUSAL_CONV_CONFIRMATION_RESULTS.md`). It does not test
  long context (seq 512; local conv max lag 3 tokens, 3scale max lag 12),
  does not make a significance claim and makes no release, capability, ASI/RSI
  or Terminal-Bench claim. Wall/tok-s/peak memory are descriptive only.
- No frozen-eval tuning, seed dropping, outcome-driven reruns, per-arm tuning
  or threshold change was done; failed/NO-DATA results would be kept with
  exact counts and hashes.

## 6. Artifacts, manifest and verification

- Local downloaded screen artifacts
  `%TEMP%/opencode/multiscale_conv_screen_artifacts/`: 30 files, 317,881 B
  (3 run dirs x 7 files = 21 + `corpus_meta.json`, `pod_summary.json`,
  `runner.log` + 2 `research/` configs + `driver_screen.pid`, `pins.json`,
  `runner_screen.out`, `status_screen.json`). Manifest
  `multiscale_conv_screen_artifacts_manifest.json`: 7,156 B, SHA-256
  `cabd943c2c88e9b2b29e97ad2681e0feffebf169d2612b3fd273616513b43457`
  (`generated_utc=2026-12-29T13:46:17Z`, `count=30`, `bytes=317881`,
  `tar_bytes=59152`); 30/30 paths/sizes/SHA-256 matched disk, no missing/extra/
  duplicate files. Results tar `multiscale_conv_screen_results.tar.gz`:
  59,152 B, SHA-256
  `14389381df55ca152f64a807c4a89a758bda5bb69eb7813bd61422ee953693de`;
  30 regular files + 7 directories; members match manifest and roundtrip
  byte-identical to disk; no checkpoint weights.
- Summary `multiscale_conv_screen_summary.json`: 58,591 B, SHA-256
  `ad8e480194e5512454e59836373456ee174bbf81d2a588a546179243b3a323e5`
  (`generated_utc=2026-12-29T13:46:27Z`, `integrity_ok=true`, `problems=[]`).
  Aggregate log `multiscale_conv_screen_aggregate.log`: 2,259 B, SHA-256
  `f55896967d6a52b4f9789710cd24582f9afb4b91ea9b0d691f3682a83a50f5a6`.
  Watch done `multiscale_conv_screen_watch_done.json`: 9,753 B, SHA-256
  `3e3b62972e267ded01fbce8910f9078d56fadcf78be2b1598c3c9a84718894d8`
  (`ts=2026-12-29T13:46:27Z`, `aggregate_rc=0`, `artifact_files=30`,
  `artifact_bytes=317881`, `pod_removed_attempted=true`,
  `pod_removed_verified=true`, `recovered_local=false`); watch log 36,685 B,
  SHA-256 `8c0b5f9c2d20086d9354a76605c6409f002798cccbade7d442e6430ccb4316e9`;
  stdout 36,675 B, SHA-256
  `68d2193e9d054702a0bc04cbba96855137d5cd024faf621cfe90921dcf97cdf7`;
  stderr 0 B (SHA-256 `e3b0c442...b855`).
- Independent verification (finalization): script `verify_screen_ms.py`,
  report `verify_screen_ms.json` (`b7f3ecdf2a3300dfa90d140cc63dc6105312ee36d42bdf3434843fd99e672b49`),
  log `verify_screen_ms.out` — 44/44 checks passed, zero discrepancies (strict
  JSON, raw per-run recomputation, exact deltas/gate, manifest/tar roundtrip,
  pins/bundle/CPU params, provenance). Independent aggregate rerun
  `multiscale_conv_screen_summary_verify.json` (58,591 B, SHA-256
  `56e251e45093b0ccfaaf8afbb45877d2179f25d4a36547a8e1f0a469ac5a0039`,
  rc 0, generated 2026-12-29T19:26:51Z) differs from the delivered summary
  only in `generated_utc` (13:46:27Z vs 19:26:51Z) and path-only
  `config_path`/`artifacts_dir`; rerun log
  `multiscale_conv_screen_aggregate_verify.log` 2,224 B SHA-256
  `a04c16b5b5f7ca10b2700ab24984cc1d3e45cde154d657df7784174e555d2c62`.
- Storage archive: the screen evidence (summary, manifest, results tar,
  aggregate/watch logs, pod metadata, launch log, verification files) is
  included with the confirmation `result_meta` archive under
  `/atomzero-archive/2026-12-29/multiscale_conv_confirmation/`; full screen
  artifact tree remains local at
  `%TEMP%/opencode/multiscale_conv_screen_artifacts/` and is verified above.
  (No separate screen archive root was created at screen time; the screen was
  closed during confirmation finalization.)

## 7. Warnings and observations

- Known lium behavior: `lium rm` at 13:46:23Z printed `Removed 1 pod(s):
  calm-fox-59` then raised a CLI traceback with rc=1; exact absence verified
  by `lium ps --json` rc=0 at 13:46:27Z in the watcher
  (`pod_removed_verified=true`; snapshot has other pods, no target). No pod
  was touched during finalization.
- Actual screen pod spend cap $2.50 (launch log `cap=2.5`, pod info
  `spend_cap_usd=2.5`) vs frozen planning $3.50; `lium up` printed Budget $3.50
  at $0.25/h, TTL 10 h (scheduled removal 2026-12-29 21:15 UTC), actual usage
  ~2.5 h (~$0.63). Lower safety cap, not a gate input.
- Missing committed screen results document before finalization: the screen
  summary/artifacts existed and drove the confirmation launch, but only
  `MULTISCALE_CAUSAL_CONV_SCREEN_PREREG.md` was committed on the branch. This
  screen results document and its verification were added during finalization
  without altering frozen evidence or the frozen package commit.
- Raw `run.json` carries `final_train_val_loss: null`; gate metric is
  `eval.json` `loss`, verified equal to `run.json` `eval_loss`. Checkpoint
  weights excluded by frozen watcher policy after remote checks.
- Seed note: screen seed 20270216 and pre-frozen confirmation seeds
  20270217-20270219 had zero operational collisions in the frozen scan; a
  finalization scan found only the packages' own files plus coarse planning
  range prose `20270204-20270223` in other packages'
  `reserved_seeds_avoided` metadata (no config/run_order/result/fixture
  assignment). No shift needed.
