# Clean Modern Block + Muon lr 0.01 Screen - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - CANDIDATE_SELECTED (`modern_clean_lr002` selected for confirmation only; no promotion)**.

This is a **pre-registered single-seed screen only**: it is not a confirmation,
a significance test, a superiority claim, a release, capability, ASI/RSI or
Terminal-Bench claim. All 4 runs were VALID and the frozen gate passed. Only
the clean retention screen passed (`modern_clean_lr002` within +0.01 nats of
the `modern_full_muon` control), so `modern_clean_lr002` is selected for the
pre-frozen paired confirmation on seeds 20270221-20270223. The Muon lr 0.01
arm `modern_full_lr001` (delta -0.0092191882 nats) missed the -0.01 nats
superiority threshold and is **not advanced**. The combined arm
`modern_clean_lr001` is descriptive only and is **not selected**. No tuning,
no extra seeds and no threshold changes were done. The results below were
independently recomputed from the downloaded `run.json`/`eval.json` artifacts.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/clean-modern-muon`, freeze commit
  `16e5e585d969ce1ec68c592b2250147a272812e7` (base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`); worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/clean_modern_muon_wt`; full
  protocol in [`CLEAN_MODERN_MUON_SCREEN_PREREG.md`](CLEAN_MODERN_MUON_SCREEN_PREREG.md).
- Config-only package: every arm uses the identical pinned 10-file mainline
  source closure at base `aebfc3f3`. Frozen configs and hashes (re-verified
  from branch files, bundle SHA manifest and run artifacts):

  | File | LF SHA-256 | Canonical JSON SHA-256 |
  | --- | --- | --- |
  | `clean_modern_muon_screen_config.json` | `4de629ff8d1d351223f2e709f65aa0896441b6edd5479998ee39cc0ad60435dc` | `ee5e2e54c9e10597a5005023b5a6c7983453939cb233bec216ad907ba0a0b1a2` |
  | `clean_modern_muon_confirm_modern_clean_lr001_config.json` | `8b91b8e51709f70ebd61ae1ed7ebda1fb05a42c64a3b1379569d74a559447713` | `2392b3583a7be47bf257a42f7706f2aad3f8433b3fbee880d815db61307c83ab` |
  | `clean_modern_muon_confirm_modern_clean_lr002_config.json` | `df6f090fdd204f9cc8b06794f4f14ccf2d440926e0ac5af96cd8989b6526712e` | `4b213c21e0107aa21e8bd02327d13b6d3a4d17dccb86118c7cf28fbc70092c1f` |
  | `clean_modern_muon_confirm_modern_full_lr001_config.json` | `0a07d12338a1ced27deece664da33ae4697878c70ffa8712e470dd5a4148a439` | `6cd34b256d0fd9c85620ee849204e4facd48bbf53d1c1e8879bccd72f3bdad96` |
  | `clean_modern_muon_config.json` (umbrella) | `a59a15ad83d8bbf27f573bad35940787d220f2ea49fdb375246764ae89ba8467` | `c4801d4521b6e2cb52ed18c2038f5493d68d780dc850d6fe4b59d292d84c41a1` |

  The screen config is LF-only (no CRLF), so raw and LF SHA-256 are identical.
- Source manifest SHA-256 (10-file closure at base `aebfc3f3`):
  `02da9908240b21940ee13ce27c53cee7e59643e0a73c086944b24e4da87c0e41`.
- Frozen bundle `clean_modern_muon_bundle.tar`: 389,509 B, SHA-256
  `1b0a88858887ad70b5af7b400b778bcb1ef4421dd1c983c0c69d1009eda314e0`,
  63 files, 62 pinned files (`pins.json` SHA-256
  `c66a9ee72a445cb2222fd56fdc65822061c434b8ce0204ee190c6356b84cef27`); bundle
  SHA/size manifest `clean_modern_muon_bundle_sha256.txt`: 1,967 B, SHA-256
  `72e01ca1eb6959a8ecf0777602e38240b376f98e2cd2fedbf3c105aeca0feb18`.
- Screen design: 4 sequential runs on one RTX 4090 pod, single frozen seed
  **20270220**, frozen order `modern_full_muon` (control), `modern_clean_lr002`,
  `modern_full_lr001`, `modern_clean_lr001`. All arms use 8 layers, dim 768,
  12 heads, `ff=2048`, vocab 8192. Full arms use the confirmed modern block
  preset (`--modern-block`: RMSNorm + value residual, **63,027,047** params);
  clean arms use explicit `--rope --swiglu --qk-norm --gated-attn`
  (`modern_block=false`, LayerNorm, no value residual, **63,040,096** params,
  +13,049 / +0.020704% vs control; -349,088 / -0.550706% vs dense baseline
  63,389,184). Capacity match is fail-closed: exact expected params on
  eval.json/run.json/checkpoint and within 1.0% of dense baseline.
- Optimizer: Muon on all 2D hidden matrices, AdamW fallback lr 6e-4, betas
  0.9/0.95, wd 0.1; frozen Muon flags `--muon-momentum 0.95 --muon-ns-steps 5
  --muon-wd 0.1 --muon-scale standard` (Nesterov on), `--muon-lr 0.02` for
  `modern_full_muon` and `modern_clean_lr002`, `--muon-lr 0.01` for
  `modern_full_lr001` and `modern_clean_lr001`; cosine warmup 16.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; `--causal-sdpa --no-checkpoint`; pinned 1 GB corpus-v6
  shard (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`);
  gate metric is fixed 64-window `research/eval_pretrain.py` held-out NLL
  (seq 512, `data/chat_en_bpe8k.json`, cuda).
- Screen gates (fail-closed; all 4 runs must be VALID; boundary inclusive with
  `1e-12` nats float tolerance):
  - Clean retention screen (`modern_clean_lr002`): PASS iff
    `delta = eval_loss(modern_clean_lr002) - eval_loss(modern_full_muon) <= +0.01`.
  - Muon lr screen (`modern_full_lr001`): PASS iff
    `delta = eval_loss(modern_full_lr001) - eval_loss(modern_full_muon) <= -0.01`.
  - Selection: both pass -> `modern_clean_lr001`; only clean retention ->
    `modern_clean_lr002`; only Muon lr -> `modern_full_lr001`; neither ->
    NO-GO; any integrity/validation failure -> NO-DATA (never selects).
    `modern_clean_lr001` is descriptive only and not a selection input.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-cmm-screen`, huid `golden-shark-c0`, id
  `05ec9d4c-b5e0-4d0b-9af0-5f536315effc`, ip `105.30.48.146`, port 20031,
  $0.25/h, spend cap $2.50 recorded in pod info, TTL 10 h (created
  `2026-12-29T11:35:57Z`, removal scheduled `2026-12-29T21:35:51Z`), workspace
  `/workspace/cleanmodernmuon`.
- Runner started `2026-12-29T11:37:22Z`; pins check OK (62 files), preflight
  compile + `--help` OK for all 4 arms; corpus shard downloaded and verified
  `2026-12-29T11:53:32Z` (bytes 1,000,000,000; tokens 500,000,000; min_id 2;
  max_id 8191; out_of_vocab 0; pinned SHA-256).
- All 4 runs completed sequentially on the first attempt (no retries, no
  resumes): `modern_full_muon_s20270220` 11:53:32Z-12:33:46Z;
  `modern_clean_lr002_s20270220` 12:33:46Z-13:12:37Z;
  `modern_full_lr001_s20270220` 13:12:37Z-13:52:48Z;
  `modern_clean_lr001_s20270220` 13:52:48Z-14:31:38Z. Runner logged
  `ALL RUNS COMPLETE` and `pod_summary.json` `finished_utc` is
  `2026-12-29T14:31:38Z`.
- Watcher started `2026-12-29T11:38:25Z`; observed `state=done` (watch log
  14:31:36Z), `RUN_DONE` at 14:31:40Z, downloaded and validated the results at
  14:31:51Z (tar 63,765 B; 37 files, 420,833 B extracted), removed the pod at
  14:31:55Z, verified exact pod absence via `lium ps --json` at 14:31:58Z,
  ran the aggregate (`aggregate_rc=0`) at 14:31:59Z, and wrote
  `clean_modern_muon_screen_watch_done.json` (`ts=2026-12-29T14:31:59Z`).
  Note: the `lium rm` targeting huid `golden-shark-c0` printed
  `Removed 1 pod(s): golden-shark-c0` but exited rc=1 after a lium traceback;
  the subsequent `lium ps --json` returned rc=0 with no entry matching the
  watched id/huid/name (`pod_removed_verified=true`). The watch log and pod
  runner timestamps differ by ~2 s (local vs pod clock); validation,
  manifest and aggregate are consistent.
- Final checkpoints (`artifacts/screen/<run_id>/ckpt/model*.pt`) are excluded
  from the local download by frozen watcher policy after remote
  existence/non-empty checks (per manifest `exclusion_note`); local artifacts
  include `run.json`, `eval.json`, train/eval console logs,
  `ckpt/train_log.jsonl`, resume/spent metadata, corpus/pod/runner metadata,
  `status_screen.json`, `pins.json`, `research/` configs, `driver_screen.pid`
  and `runner_screen.out`.

## 3. Results (single seed 20270220, held-out NLL nats)

| Arm | Role | Run ID | Seed | Params | Eval NLL | Delta vs control (nats) | Delta bpb | Status |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `modern_full_muon` | control (confirmed Modern+Muon lr 0.02) | `modern_full_muon_s20270220` | 20270220 | 63,027,047 | 2.9470772109925747 | 0 (ref) | 0 (ref) | VALID |
| `modern_clean_lr002` | clean retention candidate (clean flags + Muon lr 0.02) | `modern_clean_lr002_s20270220` | 20270220 | 63,040,096 | 2.9434938058257103 | -0.003583405166864395 | -0.0013432507412558525 | VALID |
| `modern_full_lr001` | Muon lr 0.01 candidate (Modern block) | `modern_full_lr001_s20270220` | 20270220 | 63,027,047 | 2.937858022749424 | -0.009219188243150711 | -0.003455841822158634 | VALID |
| `modern_clean_lr001` | combined clean + Muon lr 0.01 (descriptive only) | `modern_clean_lr001_s20270220` | 20270220 | 63,040,096 | 2.9426348842680454 | -0.004442326724529266 | -0.0016652201991564919 | VALID |

- All 4 runs VALID, `integrity_ok=true`, `problems=[]`, no `no_data_runs`;
  config validation true (`config_sha256_lf`, `config_canonical_sha256` and
  source-manifest hashes match); capacity match true (actual params equal exact
  expected counts in `eval.json`, `run.json` and checkpoint metadata; all arms
  within 1.0% of dense 63,389,184). Each arm's CLI args, architecture config,
  optimizer metadata (`muon`), corpus pins, eval command pins and checkpoint
  step 3052 / seen 400,031,744 match the frozen config.
- Exact per-run details: `modern_full_muon` ppl 19.050192585421886, bpb
  1.1047211978175544, wall 2,410.3 s, 165,967.6 tok/s, peak 9,110 MiB;
  `modern_clean_lr002` ppl 18.982050190703028, bpb 1.1033779470762985, wall
  2,327.7 s, 171,857.1 tok/s, peak 8,432 MiB; `modern_full_lr001` ppl
  18.875372362393485, bpb 1.1012653559953958, wall 2,408.9 s, 166,064.1
  tok/s, peak 9,110 MiB; `modern_clean_lr001` ppl 18.965753098549374, bpb
  1.103055977618398, wall 2,326.8 s, 171,923.6 tok/s, peak 8,432 MiB.
  Throughput/wall/memory are descriptive context only, not gate inputs.
- Control eval loss: `2.9470772109925747`. Recomputed deltas from raw
  `eval.json` losses match the summary bit-for-bit:
  clean `-0.003583405166864395`, Muon lr `-0.009219188243150711`, combined
  `-0.004442326724529266` nats.

## 4. Aggregate and gate outcome

- Overall conditions: `config_valid=true`, `all_4_runs_valid=true`,
  `clean_retention_passed=true`, `muon_lr_passed=false`,
  `candidate_selected=true`, `gate_pass=true`, `verdict=CANDIDATE_SELECTED`,
  `selected_candidate=modern_clean_lr002`,
  `selected_arm=modern_clean_lr002`, `no_data_runs=[]`.
- Clean retention (`modern_clean_lr002`): delta `-0.003583405166864395` nats
  is `<= +0.01 + 1e-12` -> **PASS** (noninferiority/retention gate only).
- Muon lr (`modern_full_lr001`): delta `-0.009219188243150711` nats is **not**
  `<= -0.01 + 1e-12` (it is above the -0.01 threshold) -> **FAIL** (not
  advanced). The combined arm's screen loss is not an input to selection.
- Selection reason (exact): "only the clean retention screen passed
  (modern_clean_lr002 within +0.01 nats of control; Muon lr screen failed) ->
  confirm modern_clean_lr002". Per the pre-registered rule, only
  `modern_clean_lr002` may advance to Phase B confirmation.
- Independent checks from local artifacts: 37/37 manifest files present with
  exact sizes and SHA-256, no missing/extra files; tar entries match the
  manifest; 4/4 expected runs valid; summary, aggregate log, manifest and
  watch-done values are mutually consistent.

## 5. What this does and does not prove; next step

- **Does**: closes the pre-registered Phase A screen and shows that on the
  single frozen screen seed 20270220, `modern_clean_lr002` (explicit clean
  flags + Muon lr 0.02, 63,040,096 params) was within the frozen +0.01 nats
  noninferiority margin of the confirmed `modern_full_muon` control (delta
  -0.0035834052 nats), satisfying the clean retention screen; it is therefore
  selected for the pre-frozen paired confirmation.
- **Does not**: establish superiority, significance, promotion or a new
  default. This is a single-seed noninferiority/retention screen, not
  confirmation evidence and not a capability, release, ASI/RSI or
  Terminal-Bench claim. It does not test confirmation seeds or long context
  (seq 512); throughput/wall/memory are descriptive only.
  `modern_full_lr001` failed the -0.01 nats threshold and is not advanced;
  `modern_clean_lr001` is descriptive only and not selected.
- **Next step (pre-frozen, launched separately)**: only the selected
  candidate's pre-frozen confirmation config
  `research/clean_modern_muon_confirm_modern_clean_lr002_config.json` (LF
  SHA-256 `df6f090fdd204f9cc8b06794f4f14ccf2d440926e0ac5af96cd8989b6526712e`,
  canonical SHA-256 `4b213c21e0107aa21e8bd02327d13b6d3a4d17dccb86118c7cf28fbc70092c1f`)
  is to be run on fresh seeds **20270221, 20270222, 20270223**: 6 paired runs
  on one RTX 4090 pod in order `modern_full_muon` then `modern_clean_lr002`
  per seed, identical frozen recipe/source/corpus/eval, TTL 14 h, spend cap
  $5.50. Confirmation **PASS** iff all 6 runs are VALID AND
  `mean(delta_s) <= +0.01 + 1e-12` nats AND every per-seed
  `delta_s <= +0.01 + 1e-12` nats, where
  `delta_s = eval_loss(modern_clean_lr002, s) - eval_loss(modern_full_muon, s)`.
  **FAIL** iff all 6 runs are VALID and the pass_rule does not hold
  (`gate_pass=false`, not promoted). **NO-DATA** if the config/hashes fail
  validation, or any expected run is missing, corrupt, extra, duplicate or
  fails any fail-closed schema/identity/order/CLI/corpus/config-hash/
  optimizer/params/checkpoint/eval check (never PASS, never FAIL evidence,
  never promotes). No confirmation result is claimed here.
- **No tuning / no extra seeds**: no per-arm tuning, no extra or dropped
  seeds, no threshold or config changes and no outcome-driven reruns. Only the
  pre-frozen `modern_clean_lr002` confirmation config may be launched; the
  other two pre-frozen confirmation configs are not advanced. Publishing
  remains local-only.

## 6. Artifacts, manifest and verification

- Local downloaded artifacts `%TEMP%/opencode/clean_modern_muon_screen_artifacts/`:
  37 files, 420,833 B (4 run dirs x 7 files + `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, 2 `research/` configs, `driver_screen.pid`,
  `pins.json`, `runner_screen.out`, `status_screen.json`). Manifest
  `clean_modern_muon_screen_artifacts_manifest.json`: 8,632 B, SHA-256
  `cfab26170f2c4578f6e78a885516317f473d39d236b6357c67265974851ce74f`
  (`generated_utc=2026-12-29T14:31:51Z`, `count=37`, `bytes=420833`,
  `tar_bytes=63765`, `tar_sha256=f7179cbcdb31669dacdf58eed6987a05ca8d363288ad0855da4e141a5d8af4a8`);
  all 37 entries verified (sizes + SHA-256) with no missing or extra files.
- Results tar `clean_modern_muon_screen_results.tar.gz`: 63,765 B, SHA-256
  `f7179cbcdb31669dacdf58eed6987a05ca8d363288ad0855da4e141a5d8af4a8`;
  37 entries match the manifest exactly.
- Summary `clean_modern_muon_screen_summary.json`: 77,431 B, SHA-256
  `a02b3dbdf1bef7f0a778f9fa6ac6944e20897714e800c61aba9307c02c896a2d`
  (`generated_utc=2026-12-29T14:31:59Z`, `integrity_ok=true`, `problems=[]`).
  Aggregate log `clean_modern_muon_screen_aggregate.log`: 3,529 B, SHA-256
  `a8ece419782ed1deab76a076a4d4f6126e5907e2c07b39bc057b44e106fef88e`.
  Watch done `clean_modern_muon_screen_watch_done.json`: 11,830 B, SHA-256
  `a48cf941a1c4d08379bf09200dbc4b98ca44f66d79116324899108b57ae3503d`
  (`ts=2026-12-29T14:31:59Z`, `aggregate_rc=0`, `artifact_files=37`,
  `artifact_bytes=420833`, `pod_removed_attempted=true`,
  `pod_removed_verified=true`, `recovered_local=false`). Watch log
  `clean_modern_muon_screen_watch.log`: 45,202 B, SHA-256
  `39ce52bf113e85d2dd59d8b3e2ae3b92c6fa15b3e5ada449337d0a596df50f45`.
- Pod removal: exact watched pod (`atomzero-cmm-screen`, id
  `05ec9d4c-b5e0-4d0b-9af0-5f536315effc`, huid `golden-shark-c0`) absent from
  `lium ps --json` output (rc=0) at 2026-12-29T14:31:58Z; no other pod was
  modified.
