# Depth-Mix Residual Screen (Modern Block + Muon) - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - NO-GO (control retained)**.

This is a **pre-registered single-seed screen only**: it is not a release,
capability, ASI/RSI or Terminal-Bench claim. At matched capacity and identical
recipe/optimizer flags, neither opt-in depth-mix variant reached the frozen
-0.01 nats screen threshold versus the `modern_muon_8l768_control`, so no
candidate is selected, the screen is **NO-GO**, the control is retained, and
neither pre-frozen paired confirmation config was launched. No per-arm tuning,
reruns, seed changes or threshold changes were done. The results below were
independently recomputed from the downloaded raw `run.json`/`eval.json`
artifacts (107/107 checks passed, zero discrepancies).

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/depth-mix-residual`, feature commit `297f6cd4`,
  freeze commit `d3931f06`, frozen-bundle evidence commit `03faf170` (base
  commit `564251143d355987b07fc840992431879d4d6c59`); worktree
  `depth_mix_wt`; full protocol in
  [`DEPTH_MIX_SCREEN_PREREG.md`](DEPTH_MIX_SCREEN_PREREG.md) (31,923 B,
  SHA-256 `04914819c2dc9f9c982779ed93171e542c2008ce793d5ac27e374dd74d113675`).
  Publishing remains local-only.
- Frozen configs and hashes (all re-verified from branch files against the
  prereg, schema pins, summary and this run's artifacts; all four files are
  LF-only, so raw SHA-256 equals LF SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/depth_mix_screen_config.json` | 31,369 | `3dde1aae0ea3c9c000145bd2a2d2a84b5d35172661548a6f5207a18d3e632ff0` | `a1211b3381ce9ba5dc96913396b4e3495195711880af2b5ca2d90206bdda3fd9` |
  | `research/depth_mix_confirm_static_vec_config.json` | 25,321 | `8daabcd26fb17d23ee6d7e0cac2145ef5170d094550d4cddfb44fab225cb92e3` | `53af017b027a9f879137d4fb992a544b5b09c7132cc0d834c79aef457aad92b8` |
  | `research/depth_mix_confirm_dynamic_scalar_config.json` | 25,449 | `cc26e4208384dd7f6b93bbb1c46a467389def7a8d193c0a98ae804c8b8ce8b77` | `96c74469115798e6ba56edddd81e56cf966c7f43482e15744c774414a03c110c` |
  | `research/depth_mix_config.json` (umbrella) | 9,759 | `8083b37660c11f6908ddc59619cfb35fe072a48ffb252d3eb605f46c4325c88a` | `2259d92567067d0f760e23e8c5926bdce5ece3e589eebd5ce15fb4ab5a75965a` |

- Source manifest canonical SHA-256
  `73edeeb580477323128c63125c304ad83547998a94cd35181ea11a72c278636a`
  (10 arm source files at source commit `297f6cd4`; every git blob SHA-1 and
  LF SHA-256 matches the worktree and all three arm copies). Frozen bundle
  `depth_mix_bundle.tar`: 337,018 B, SHA-256
  `fd4ce6d9ed2a634729473b39aaa6874842326b7935ba947f10ae87398d1e9fc5`;
  `pins.json`: 37,507 B, SHA-256
  `fd10a7258f13e86dfac0e0dbeabf36f66508b37297103bbe8ccfff4490fd80e9`,
  49/49 pinned files verified (30 arm copies + 19 generated/config/harness
  entries; build-meta manifest 50 entries including `pins.json` verified).
- Seeds: screen **20270204**; pre-frozen confirmation seeds **20270205,
  20270206, 20270207** (same slate in both confirmation configs). The frozen
  fail-closed scan (2026-12-29, 65 roots, 571,974 files, 155 refs) found 0
  tracked/untracked/filesystem/git-history collisions and 1 expected mention
  of the seed block in the read-only planning report
  `next_arch_report_recovered.txt` (`collisions_found=[]`,
  `prior_unexpected_hits=[]`). Independent read-only re-verification: across
  72 linked worktrees, only `depth_mix_wt` assigns seed 20270204 in its configs
  (`depth_mix_config.json`, `depth_mix_screen_config.json`); six other
  worktrees mention 20270204 only as an avoided/reserved range or engine
  validation test; main repo tracked grep 0 hits; top-level `%TEMP%/opencode`
  files (6,629 scanned) have only three non-package mentions
  (`gav2_gen_configs.py` reserved note, `next_arch_report_recovered.txt`
  planning report, `_clean_modern_muon_seed_scan.json` avoidance records);
  0 trainer configs outside depth-mix select seed 20270204. Active package
  seeds are disjoint: gated-attn-v2 20270208, parallel-gdn 20270212,
  multiscale-conv 20270216-20270219, clean-modern-muon/cmm 20270220-20270223,
  future-head 20270224, muon-cautious 20270228-20270231, parallel-block
  20270301, peri-norm 20270305-20270308, qk-conv 20270309-20270312,
  config-sweep-2 20270313-20270316, scale-protocol 20270317-20270320.
  **Note:** the actual screen seed is 20270204; 20270306 is not used by this
  package (it is a pre-frozen confirmation seed of the separate active
  peri_norm package, `peri_norm_confirm_config.json` seeds 20270306-20270308).
- Screen design: three arms at 63M scale on one seed (20270204), shared frozen
  Modern block + Muon recipe/eval; only opt-in `--depth-mix` differs, no TTT,
  GDN, modern-deltanet or speedrun flags; capacity matched within 0.10% of
  control with exact expected params enforced fail-closed:

  | Arm | `--depth-mix` | Extra params | Expected/actual params | Delta vs control | Delta vs dense 63,389,184 | Muon flags |
  | --- | --- | ---: | ---: | ---: | ---: | --- |
  | `modern_muon_8l768_control` | `none` (omitted) | 0 | 63,027,047 | 0 (0%) | -0.571291% | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `depthmix_static_vec` | `static_vec` | 21,504 | 63,048,551 | +21,504 (+0.034119%) | -0.537368% | same Muon flags |
  | `depthmix_dynamic_scalar` | `dynamic_scalar` | 21,532 | 63,048,579 | +21,532 (+0.034163%) | -0.537324% | same Muon flags |

  Depth-mix params: static_vec = 28 ordered prior-layer pairs x 768 channels
  = 21,504 zero-initialized params; dynamic_scalar = sum_{idx=1..7}(768*idx +
  idx) = 21,532 zero-initialized params (7 small Linear(768, idx) gates).
  All arms use 8 layers, dim 768, 12 heads, `ff 2048`, vocab 8192, max_seq
  512, full-attention layers, Modern block features (RoPE, RMSNorm, SwiGLU,
  QK-norm, value residual, gated attention), `causal_sdpa=true`, no
  gradient checkpointing; all depth-mix params route to AdamW, baseline Muon
  groups/routing unchanged. Maximum actual param deviation from control is
  0.034163% << 0.10% tolerance; exact frozen expected counts match on every
  `eval.json`, `run.json` and checkpoint metadata.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW fallback lr 6e-4 cosine betas (0.9, 0.95) wd
  0.1, Muon base lr 0.02 with Nesterov default on, warmup 16, log/val/save
  20/100/500; pinned 1 GB corpus-v6 shard (1,000,000,000 B, 500,000,000
  uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2 max_id 8191, out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key).
- Screen gate (fail-closed): all 3 expected runs VALID with exact frozen
  pins/hashes/params/config/CLI/eval/checkpoint/optimizer metadata and no
  missing/extra/duplicate/tampered artifacts (any failure -> `NO-DATA`).
  Each candidate passes iff `delta = eval_loss(candidate) - eval_loss(control)
  <= -0.01 + 1e-12` nats. If both pass, lower screen eval loss wins with a
  pre-registered 0.005 nats tie-break favoring `static_vec`. If neither
  passes -> **NO-GO**, `gate_pass=false`, no candidate selected, no
  confirmation pod/config launched; retain confirmed Modern+Muon 8L/768
  control. The all-per-seed-negative condition applies only to Phase B
  confirmation, not this single-seed screen.
- Phase B confirmation configs (`confirm_static_vec`, `confirm_dynamic_scalar`,
  6 paired runs each on seeds 20270205-20270207) were pre-frozen before the
  screen; only a screen winner's config was permitted to launch.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-depthmix`, huid `brave-wolf-f2`, id
  `daf20934-fe0c-47c0-8cb1-7248d8c98e8d`, ip `209.121.195.116`, port 43899,
  $0.30/h, workspace `/workspace/depthmix`, created
  `2026-12-29T11:44:04Z`, TTL 10 h (removal scheduled `21:43:58Z`). Actual pod
  spend cap was `$3.00` (launch log `cap=3.0`, pod info `spend_cap_usd=3.0`),
  below the frozen config `$3.50` budget ceiling; actual usage ~2.3 h
  (~$0.69 at $0.30/h), below both. No confirmation pod was launched.
- Environment `check_env`: `ok=true`, pins `checked=49 expected=49`,
  errors `[]`, warnings `[]`, Python 3.12.3, torch 2.12.0+cu130, tokenizers
  0.23.3, numpy 2.5.4, 1x NVIDIA GeForce RTX 4090, CUDA available; bundle
  tar SHA-256 verified local=remote
  `fd4ce6d9ed2a634729473b39aaa6874842326b7935ba947f10ae87398d1e9fc5`;
  extraction OK; runner preflight compile + `--help` passed for all 3 arms;
  1 GB shard range-downloaded and verified at `11:44:38Z`
  (sha/bytes/tokens/range/out_of_vocab).
- Runner started `11:43:59Z` (pins check OK 49 files, config SHA
  `3dde1aae...`); all 3 runs completed sequentially on the pod with no run
  retries/resumes:
  `modern_muon_8l768_control_s20270204` 11:44:38Z-12:24:51Z,
  `depthmix_static_vec_s20270204` 12:24:51Z-13:12:58Z,
  `depthmix_dynamic_scalar_s20270204` 13:12:58Z-14:01:54Z; runner logged
  `ALL RUNS COMPLETE` at 14:01:54Z (`state=done`, `failed={}`,
  `final_validation_problems=[]`, 3/3 completed in `pod_summary.json` and
  `status_screen.json`).
- Watcher started `11:45:52Z`; observed `state=done` at `14:02:48Z`,
  downloaded the results tar at `14:02:59Z` (50,227 B), extracted 30 files /
  322,650 B, validated all runs locally, removed the pod at `14:03:03Z`
  (`Removed 1 pod(s): brave-wolf-f2`; the lium CLI then emitted a traceback
  and rc=1, the same known post-removal CLI behavior seen in prior rounds),
  verified exact pod absence via `lium ps --json` at `14:03:07Z`
  (`rc=0`, `pod_removed_verified=true`, no `atomzero-depthmix` entry), ran the
  aggregate (`aggregate_rc=0`), and wrote
  `depth_mix_screen_watch_done.json` (`ts=2026-12-29T14:03:07Z`,
  `recovered_local=false`). No pods were launched/stopped/modified during
  this finalization; other active pods were left untouched.
- Final checkpoints (`artifacts/screen/*/ckpt/model*.pt`) were checked
  remotely (existence + non-empty size) before download and excluded from
  transfer by frozen watcher policy; local artifacts/tar contain `run.json`,
  `eval.json`, train/eval console logs, `ckpt/train_log.jsonl`,
  `resume_meta.json`, `train_spent_seconds.json`, `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, `pins.json`, `research/` screen + umbrella
  configs, `driver_screen.pid`, `runner_screen.out`, `status_screen.json`.

## 3. Results (single seed 20270204, held-out NLL nats)

| Arm | `--depth-mix` | Params | Eval NLL | bpb | Delta vs control (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `modern_muon_8l768_control` | `none` | 63,027,047 | 2.9502921104 | 1.1059263130 | 0.0000000000 (ref) | 0.0000000000 | 19.1115 | 2410.3 | 165,967.6 | 9,116 | VALID |
| `depthmix_static_vec` | `static_vec` | 63,048,551 | 2.9422464333 | 1.1029103656 | -0.0080456771 | -0.0030159475 | 18.9584 | 2884.6 | 138,678.4 | 9,428 | VALID |
| `depthmix_dynamic_scalar` | `dynamic_scalar` | 63,048,579 | 2.9435940832 | 1.1034155364 | -0.0066980273 | -0.0025107767 | 18.9840 | 2934.2 | 136,334.2 | 9,596 | VALID |

- All 3 runs VALID with empty `problems`; `integrity_ok=true`;
  `problems=[]`; config validation true (LF/canonical/source-manifest hashes
  match); capacity matching true for all arms (actual params equal frozen
  exact counts on eval/run/checkpoint; max deviation 0.034163% << 0.10%).
  All arms use matching architecture configs (`depth_mix` none/static_vec/
  dynamic_scalar), exact frozen CLI/trainer/eval commands, `optimizer_name`
  `muon` with frozen `optimizer_config` (muon_lr 0.02, momentum 0.95,
  nesterov true, ns_steps 5, wd 0.1, scale standard; base_lr 6e-4, warmup
  16), exact corpus/eval pins, no forbidden flags (no TTT, GDN,
  modern-deltanet, speedrun, smear/unet/bigram flags, no AdamW optimizer),
  and positive wall/tok-s/peak-memory telemetry.
- Exact losses: control `2.9502921104431152`, `depthmix_static_vec`
  `2.9422464333474636`, `depthmix_dynamic_scalar` `2.9435940831899643`.
  Exact deltas vs control: static_vec `-0.008045677095651627` nats
  (`-0.003015947463204549` bpb); dynamic_scalar `-0.00669802725315094` nats
  (`-0.002510776664593539` bpb). Absolute candidate difference
  `0.0013476498425006866` nats (inside the 0.005 tie band, but the tie-break
  was not invoked because neither candidate passed).
- Re-derived telemetry (descriptive only, single seed, not gate inputs):
  control wall 2,410.3 s, 165,967.6 tok/s, peak memory 9,116 MiB (peak RSS
  2,597.676 MiB, eval peak 494.0 MiB); static_vec wall 2,884.6 s (1.197x),
  138,678.4 tok/s (0.836x), peak 9,428 MiB (1.034x; RSS 2,596.812 MiB, eval
  peak 494.0 MiB); dynamic_scalar wall 2,934.2 s (1.217x), 136,334.2 tok/s
  (0.821x), peak 9,596 MiB (1.053x; RSS 2,632.094 MiB, eval peak 1,532.32
  MiB). Both candidates were slightly worse in held-out NLL and slower, with
  slightly higher peak memory.

## 4. Aggregate and gate outcome

- Independent recomputation from the downloaded raw `run.json`/`eval.json`
  matches the aggregate summary exactly (`depth_mix_verification.json`:
  107/107 checks passed, mismatches `[]`); JSON duplicate-key parse checks,
  exact per-arm values, summary `per_arm`/`runs`/`aggregate`/`overall`,
  capacity block, config hashes, manifest/tar and watch-done checks all pass.
  Rerunning `research/depth_mix_aggregate.py --phase screen` exits 0 and
  reproduces the summary identically except `generated_utc` (original
  `2026-12-29T14:03:07Z`; rerun `2026-12-29T14:13:46Z`; rerun summary
  61,413 B SHA-256
  `a58ec446001a27da785996e723d67b43fa5d066666c3364a86d5bcac6b11d5f0`;
  rerun log 3,352 B SHA-256
  `d471fb6c83b0a59259dcb33b9574ef9472922db9589656d18d9afe08e0f1990e`).
- Manifest check: 30/30 files present with exact sizes and SHA-256, no
  missing or extra files, total 322,650 B; results tar matches manifest
  exactly (30 regular files + 7 directories, 50,227 B, SHA-256
  `eecd13774ea2d2af3673c8ac4a0b5f6c14d7e5afd058b4a88f8fdef899fa703f`);
  3/3 expected runs present; `problems=[]`.
- Overall conditions: `config_valid=true`, `all_3_runs_valid=true`,
  `static_vec_passed=false`, `dynamic_scalar_passed=false`,
  `candidate_selected=false`, `gate_pass=false`, `verdict=NO-GO`,
  `selected_candidate=null`, `selected_arm=null`, `no_data_runs=[]`,
  `tie_break_applied=false`; selection reason: "neither static_vec nor
  dynamic_scalar reached the -0.01 nats screen threshold versus control".
- Candidate thresholds: `depthmix_static_vec` delta `-0.0080456771` nats is
  above `-0.01 + 1e-12` (`passed=false`; 0.0019543229 nats short of the
  threshold); `depthmix_dynamic_scalar` delta `-0.0066980273` nats is above
  `-0.01 + 1e-12` (`passed=false`; 0.0033019727 nats short). Both fail the
  only per-candidate screen condition; no secondary condition applies on a
  single-seed screen and the tie-break is not invoked.
- Per the pre-registered rule, **NO-GO means no Phase B confirmation launch**.
  The pre-frozen `depth_mix_confirm_static_vec_config.json` and
  `depth_mix_confirm_dynamic_scalar_config.json` were not launched; no
  confirmation pod, artifacts, summary, manifest or watch-done files exist
  locally, and no confirmation result is claimed.

## 5. What this does and does not claim

- It closes the pre-registered depth-mix residual screen as **NO-GO**:
  static cross-layer residual mixing (-0.0080 nats) and dynamic per-token
  scalar gating (-0.0067 nats) both improved on the matched-seed control but
  fell short of the frozen -0.01 nats improvement bar; neither candidate is
  selected or promoted. The control is retained.
- For context only (not part of this screen's gate, different seed block and
  prior confirmation round, from the existing
  `modern_muon_conf_wt/docs/MODERN_MUON_CONFIRMATION_RESULTS.md` /
  `docs/MODERN_MUON_CONFIRMATION_RESULTS.md`): the prior 3-seed confirmation
  on seeds 20261227-20261229 passed with candidate mean held-out loss
  **2.9480775446** (rounded 2.948078); this screen's control is the
  single-seed (20270204) run at 2.9502921104, and all screen comparisons are
  only against that matched-seed control.
- It does not test any confirmation seeds (20270205-20270207), and makes no
  confirmation, promotion, release, capability, ASI/RSI or Terminal-Bench
  claim. No frozen-eval tuning, per-arm tuning, reruns or seed selection was
  done. Long-context claims are not supported at seq 512; the depth-mix
  retention/memory/throughput trade-offs beyond seq 512 remain untested.
- Both candidates were slower (0.836x and 0.821x control tok/s) with slightly
  higher peak memory (1.034x and 1.053x); these telemetry observations are
  descriptive only and were never gate inputs. Seeds are never dropped;
  failed/NO-GO results are kept with exact counts, hashes and blockers.

## 6. Artifacts, archive and verification

- Local downloaded artifacts `depth_mix_screen_artifacts/`: 30 files,
  322,650 B (3 run dirs x 7 files + 3 shared screen files + `pins.json`,
  `status_screen.json`, `driver_screen.pid`, `runner_screen.out`, 2 research
  configs; manifest `depth_mix_screen_artifacts_manifest.json` 7,280 B SHA-256
  `ff3d5fc91244ffad1599defe7f40f3a847cb7ad0a943bef790707ef6ea4b903b`;
  recursive path/size/SHA-256 check 30/30 matched, no missing/extra files;
  results tar `depth_mix_screen_results.tar.gz` 50,227 B SHA-256
  `eecd13774ea2d2af3673c8ac4a0b5f6c14d7e5afd058b4a88f8fdef899fa703f`,
  30 files/322,650 B inside).
- Summary `depth_mix_screen_summary.json`: 61,413 B SHA-256
  `873cf96f636accc1a494f23641b646eb1d9266ba366f5827462186a3573a9c4a`.
  Aggregate log `depth_mix_screen_aggregate.log`: 3,314 B SHA-256
  `dbdf97798533d68b16bb29b1881c5a7841c9ce47ec404e9cc69a74f5b852eebd`.
  Watch done `depth_mix_screen_watch_done.json`: 10,800 B SHA-256
  `ecb314eaae6690c212d1fe30d52dd4f74917b95b565510f405899378c90fcd03`.
  Watch log `depth_mix_screen_watch.log`: 37,996 B SHA-256
  `87bc98d13b19f64371b884dba7cf973890d15a47e7b8db557b2111eb0aef5130`;
  stdout log 37,986 B SHA-256
  `4276cee25070ae14c9e5df856eefbbebe08e24979c57f152d9d3583c57b50746`;
  stderr log 0 B (SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).
  Pod info `lium_depth_mix_screen.json`: 2,027 B SHA-256
  `fcf1a24c7f3e349cb91298b43ccfee522ff29961e5db05e39cdb4bd72690a8ff`;
  `lium_up_atomzero-depthmix.json`: 6,212 B SHA-256
  `c2473bb3ce93a9e3720bf628c11b2baec79af7aa4cd7d874c12144dbed1f1617`.
  Launch log `run_depth_mix_screen_launch.log`: 41,280 B SHA-256
  `d6e98f7a21c9533ba93ae171260105082e96cbaac09be4ab7e2c72a6987a4215`.
  Bundle SHA-256 manifest `depth_mix_bundle_sha256.txt`: 111 B SHA-256
  `8ef048d6cb9dd90251cb95f4f90934294ffbc73f5c3f6898c8df750b91f5c6c5`.
- Independent verification files (in `result_meta`): script
  `verify_depth_mix_independent.py` (50,767 B, SHA-256
  `6ad5192b2a787df767ca610451c86c988ebf0cae761034fde8bd4655b87ae4a7`),
  output `verify_depth_mix_independent.out` (4,671 B, SHA-256
  `5882f1bb90b22b9bf5c3b6805b97198ea0bbf2191c1342dbf76d4b3646b15ee0`),
  JSON `depth_mix_verification.json` (31,085 B, SHA-256
  `841773411857daad5e19e134d860d8066bbc328bff4692b35a897ab6814e0a85`),
  independent aggregate rerun summary `depth_mix_screen_summary_verify.json`
  and log `depth_mix_screen_aggregate_verify.log` (hashes above).
- Storage Box archive: `/atomzero-archive/2026-12-29/depthmix_screen/` with
  `artifacts/` (30 files, 322,650 B) and `result_meta/` (25 files,
  562456 B; total 55 files, 885106 B). Receipt
  (`...\opencode\receipt_depth_mix.md`, also archived as
  `result_meta/receipt_depth_mix.md`):

<!-- RECEIPT_START -->
## Depth-Mix Residual Screen archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/depthmix_screen`
- `artifacts` -> 30 files, 322650 bytes (downloaded
  `depth_mix_screen_artifacts/`: three screen run dirs with
  `run.json`/`eval.json`/train/eval console logs, `ckpt/train_log.jsonl`,
  `resume_meta.json`, `train_spent_seconds.json`, `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, `pins.json` (37,507 B, SHA-256
  `fd10a7258f13e86dfac0e0dbeabf36f66508b37297103bbe8ccfff4490fd80e9`),
  `research/` screen + umbrella configs, `driver_screen.pid`,
  `runner_screen.out`, `status_screen.json`; final checkpoints
  `artifacts/*/*/ckpt/model*.pt` excluded by frozen watcher policy).
- `result_meta` -> 25 files, 562456 bytes:
  `DEPTH_MIX_SCREEN_RESULTS.md`, `DEPTH_MIX_SCREEN_PREREG.md`,
  `receipt_depth_mix.md`, `depth_mix_screen_config.json` + both pre-frozen
  confirmation configs + umbrella `depth_mix_config.json`,
  `depth_mix_screen_summary.json` (61,413 B, SHA-256
  `873cf96f636accc1a494f23641b646eb1d9266ba366f5827462186a3573a9c4a`),
  `depth_mix_screen_artifacts_manifest.json` (7,280 B, SHA-256
  `ff3d5fc91244ffad1599defe7f40f3a847cb7ad0a943bef790707ef6ea4b903b`),
  `depth_mix_screen_results.tar.gz` (50,227 B, SHA-256
  `eecd13774ea2d2af3673c8ac4a0b5f6c14d7e5afd058b4a88f8fdef899fa703f`),
  `depth_mix_screen_aggregate.log`, `depth_mix_screen_watch_done.json`,
  `depth_mix_screen_watch.log` (+ stdout/stderr logs),
  `lium_depth_mix_screen.json`, `lium_up_atomzero-depthmix.json`,
  `run_depth_mix_screen_launch.log`, `depth_mix_bundle_sha256.txt`,
  independent verification script/output/JSON, independent aggregate rerun
  summary/log and `depth_mix_screen_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` from the existing `depth_mix_wt`
  worktree (`--remote-root /atomzero-archive/2026-12-29/depthmix_screen`, no
  `--delete-local`); log `...\opencode\archive_depth_mix_2026-12-29.log`
  (`ARCHIVE_RC=0`, `ok=true` for both paths at `2026-12-29T14:23:22Z`; the final
  embedded-receipt pass re-verified this results doc, receipt and counts
  summary); recursive remote verify log
  `...\opencode\archive_depth_mix_2026-12-29_verify.log`:
  55/55 files, 885106 bytes, missing `[]`,
  extra `[]`, size mismatches `[]`, SHA-256 mismatches `[]`.
- Archive ok timestamp: `2026-12-29T14:23:22Z`.
- Summary SHA-256: `873cf96f636accc1a494f23641b646eb1d9266ba366f5827462186a3573a9c4a`;
  verdict **NO-GO** (`integrity_ok=true`, 3/3 runs VALID, neither candidate
  reached the -0.01 nats threshold, `gate_pass=false`, selected none; single
  seed 20270204, 400,031,744 tokens per arm; control
  `modern_muon_8l768_control` 2.9502921104; `depthmix_static_vec`
  2.9422464333 (-0.0080456771 nats vs control); `depthmix_dynamic_scalar`
  2.9435940832 (-0.0066980273 nats vs control); screen threshold -0.01 nats;
  neither pre-frozen confirmation config was launched). Local copies kept at
  `...\opencode\depth_mix_screen_artifacts\`,
  `...\opencode\depth_mix_screen_summary.json` and staged
  `...\opencode\depth_mix_archive_2026-12-29\{artifacts,result_meta}\`.
<!-- RECEIPT_END -->

## 7. Warnings and observations

- Actual pod spend cap was `$3.00` (launch log `cap=3.0`, pod info
  `spend_cap_usd=3.0`) rather than the frozen config ceiling `$3.50`; TTL was
  the frozen 10 h (`removal_scheduled_at=2026-12-29T21:43:58Z` from creation
  `11:44:04Z`), and actual cost was ~$0.69, below both. This is a lower
  safety cap than frozen, not a gate input, and did not affect training,
  evaluation or the gate; recorded for provenance completeness.
- The `lium rm` invocation at `14:03:03Z` printed
  `Removed 1 pod(s): brave-wolf-f2` then raised a CLI traceback with rc=1;
  exact pod absence was verified by `lium ps --json` rc=0 at `14:03:07Z`
  (`pod_removed_verified=true`). The watcher's captured `pod_ps` field is
  2,103 chars and ends mid-JSON (truncated lium output); it contains no
  `atomzero-depthmix` entry. No active pod was touched during finalization.
- `depth_mix_screen_watch.log` and `watch_stdout.log` have 142 lines each and
  differ only on two lium-output lines by replacement-character encoding
  (`\ufffd` vs `?`); `watch_stderr.log` is 0 bytes. The launch log is
  UTF-16LE with BOM (41,280 B); all SHA-256 values use raw file bytes.
- The raw `run.json` files carry `final_train_val_loss: null` and no
  `final_eval_loss` key; the aggregate's `final_eval_loss` is derived from
  the literal `eval.json` `loss` key, which was independently verified and
  matches `run.json`'s `eval_loss` exactly for all arms.
- Final checkpoint weights remain excluded from the local artifact archive
  per frozen watcher policy; remote existence and non-empty size were checked
  by the watcher before download, and checkpoints are not needed to verify
  the gate metric because `eval.json` is captured for all 3 runs.
- Seed note: the frozen screen seed is 20270204. The value 20270306 is not a
  depth-mix seed; it belongs to the separate active peri_norm confirmation
  slate (20270306-20270308), which was not touched or overlapped.
