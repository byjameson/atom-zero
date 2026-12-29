# Attention-Internal Causal Q/K/V Depthwise Conv (QK-Conv) Screen - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - NO-GO (control retained)**.

This is a **pre-registered single-seed screen only**: it is not a release,
capability, ASI/RSI or Terminal-Bench claim. On the confirmed Modern block +
Muon backbone at matched 63M capacity and identical recipe/optimizer flags,
neither attention-internal causal depthwise conv variant reached the frozen
-0.01 nats screen threshold versus `modern_muon_control`: `qk_conv_qkv`
(63,027,047 params, exact capacity match) scored -0.0009939522 nats (slightly
better, but 0.0090060478 nats above the threshold), and `qk_conv_qk`
(63,020,903 params, -6,144 / -0.009748%) scored +0.0026248172 nats (worse).
The screen is **NO-GO**, no candidate is selected, the confirmed Modern+Muon
control (63,027,047 params) is retained, and neither pre-frozen paired
confirmation config was launched. No per-arm tuning, reruns, seed changes or
threshold changes were done. Results below were independently recomputed from
the downloaded raw `run.json`/`eval.json` artifacts (112/112 checks passed,
zero discrepancies) in `qk_conv_verification.json`.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/qk-conv`, feature/source commit
  `274372c14fdbc3d1e6c0499b6dbda6e97a5f75ce` (`feat: add opt-in
  attention-internal causal q/k/v conv (--qk-conv)`), freeze-package commit
  `8cc04f11da7cee63f37a21669bafc4f9455577a9` (base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`; worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/qk_conv_wt`). Full protocol in
  [`QK_CONV_SCREEN_PREREG.md`](QK_CONV_SCREEN_PREREG.md) (28,867 B, SHA-256
  `5150c23a29942e657881b0ee0cff1c49722ee6a745218396ec7357623eef3173`). Publishing remains local-only.
- Frozen configs and hashes (all re-verified from branch files against the
  prereg, schema pins, bundle pins, summary and this run's artifacts; all four
  files are LF-only with no BOM, so raw SHA-256 equals LF SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/qk_conv_screen_config.json` | 30,584 | `b2207319f3a3aff89d0353d3fd29b7c479e47ebd80064cf82a0b53516973cb4d` | `4cfbfac21933ff4205fc46e20c242db787540f4e191ed657d237a07dac104a47` |
  | `research/qk_conv_confirm_qkv_config.json` | 25,023 | `accb272d1cc6bd4c156eaf996fa0683280c4695e48ae9a28ed896655de0b2070` | `4b605455e5fe0fcebfe35e924ffcc0a03c62c91db03be1a7f6a65b81bb1cb7d5` |
  | `research/qk_conv_confirm_qk_config.json` | 25,049 | `24f0ef9318f54ce8d7a63eefabb8c316a9990860f0993f6297cd78bd1a0d0cf4` | `676ac90f75e157df0c1973e2b2a2a17826241e88fe9a6cf9bb402f74e0734b54` |
  | `research/qk_conv_config.json` (umbrella) | 8,796 | `3b97893a031346eceedce1c0e3d32917e5bc0d74f86b570d3f92dd5705b6cf18` | `852d40d227d57dd5de0c9e99a63590d1ccc9ada77fa988ac4596b68fd4a1910c` |

- Source manifest canonical SHA-256
  `16f0bc3875a604d286bfbff54eea1abdb10ba81d6ec707a8a88f3b5014a00cf8` (10 arm source files at commit `274372c1`:
  `src/atomzero/__init__.py`, `src/atomzero/transformer.py`,
  `src/atomzero/lora.py`, `src/atomzero/gated_deltanet.py`,
  `src/atomzero/muon.py`, `src/atomzero/ttt_memory.py`,
  `research/__init__.py`, `research/train_dense_lm.py`,
  `research/eval_pretrain.py`, `research/adapter_runtime.py`; every git blob
  SHA-1 and LF SHA-256 matches the worktree files and all three arm copies =
  30 bundled source files). Frozen bundle `qk_conv_bundle.tar`: 344,332 B,
  SHA-256 `475cb17ca29466020cb8b1ad0b8ea1c79067e527ab2bdda2a06f48c532fbd440`, 44 regular file entries (43 pinned files +
  `pins.json`, no directories; deterministic rebuilds byte-identical; the
  `.tar` file is a gzip-compressed tar stream, magic `1f8b`, verified with
  `tarfile` gzip mode). `pins.json`: 35,978 B, SHA-256
  `9ff5fc172edb2707b0afd90eb25e1f60b4fb01709c3c854da0543fab3775e83c`, 43/43 pinned files verified (30 arm copies = 3 x 10 + 13
  non-arm config/harness/tokenizer/helper entries). Build metadata
  `qk_conv_build_meta.json`: 35,757 B, SHA-256 `27981c8d159653183cc80b9ab6ca9fdf530c20b73110d7a398f0453adcfe109c`;
  `qk_conv_bundle_sha256.txt`: 163 B, SHA-256 `e553d63d4191c1b1969a4af25788220a18d26175f9f84f738ff5123e0586b382`.
  `research/qk_conv_schema.py`: 96,372 B, SHA-256 `a82c0a3d0a33f434f6ed1e0612a8cab2561bc1641cdf92f3d52f2bb32db370f6`; seed-scan
  receipt `research/qk_conv_seed_scan.json`: 13,039 B, SHA-256
  `c4c468900242e72683c0086fc348969ad2f6590123cc716ae12a3f19c8fcc081`; generated `qk_conv_source_manifest.json` in
  `result_meta` re-derives the canonical hash. Extracted-bundle local CPU
  `check_env.py --skip-cuda` re-verified `ok=true`, pins 43/43, errors/warnings
  `[]` (`result_meta/qk_conv_check_env_extracted.json`, 3,000 B, SHA-256
  `2865261acc7eacaf109265e4cd250122fe97a91415207b4eb376a9f6d2f276a5`).
- Seeds: screen **20270309**; pre-frozen confirmation seeds **20270310,
  20270311, 20270312** (not run). The 2026-12-29 read-only fail-closed scan
  for exact regex `202703(09|1[0-2])` covered 77 roots (main repo, all 71
  linked worktrees, 4 unregistered worktree dirs, recursive
  `%TEMP%/opencode` excluding planning/build tmp), `git grep HEAD` and
  `git log --all -G`: 0 collisions (`collisions_found=[]`; only the excluded
  planning report mention is provenance), no fallback block needed.
- Screen design: three arms at 63M scale on one seed (20270309), shared frozen
  Modern block + Muon recipe/eval; only opt-in `--qk-conv` mode and the
  capacity-matching `--ff` differ. Feature `--qk-conv {none,qkv,qk}`
  (default `none`, bit-identical off) applies inside `Block._modern_attn` on
  the projected q/k/v chunks after the qkv projection/chunk and before head
  reshape/RoPE/QK-norm: `q = q + conv_q(q)`, `k = k + conv_k(k)` and (for
  `qkv` only) `v = v + conv_v(v)`, each a depthwise `Conv1d(dim, dim,
  kernel_size=4, groups=dim, bias=False)` with left zero padding 3 (max lag
  3 tokens; position t sees t, t-1, t-2, t-3). Conv weights are
  zero-initialized via an overridden `reset_parameters` that consumes no RNG
  (residual branch exact zero at init, trunk init unchanged); conv weights are
  3D `(dim, 1, 4)` so they stay in the AdamW group and never route to Muon.
  Capacity is fail-closed: exact frozen expected counts on `eval.json`,
  `run.json` and checkpoint metadata, and inside the frozen 0.5% tolerance of
  control baseline 63,027,047 (dense ff=3072 baseline is 63,389,184; control
  -362,137 / -0.571291%, qk -368,281 / -0.580984%):

  | Arm | `--qk-conv` | `--ff` | Conv params | Expected/actual params | Delta vs control | Muon flags |
  | --- | --- | ---: | ---: | ---: | ---: | --- |
  | `modern_muon_control` | `none` (explicit) | 2048 | 0 | 63,027,047 | 0 (0.0%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `qk_conv_qkv` | `qkv` | 2044 | 73,728 | 63,027,047 | 0 (0.0%) | same Muon flags |
  | `qk_conv_qk` | `qk` | 2045 | 49,152 | 63,020,903 | -6,144 (-0.009748%) | same Muon flags |

  Conv math: each depthwise conv of kernel 4 over dim 768 has 3,072 params.
  `qk_conv_qkv`: 3 conv tensors (q,k,v) x 8 layers x 3,072 = 73,728 conv
  params offset exactly by `ff 2048 -> 2044` (-4 x 18,432 = -73,728 MLP
  params) -> exact 63,027,047. `qk_conv_qk`: 2 conv tensors (q,k) x 8 layers
  x 3,072 = 49,152 conv params minus `ff 2048 -> 2045` savings 55,296 =
  -6,144 net -> 63,020,903. All arms use 8 layers, dim 768, 12 heads, vocab
  8192, max_seq 512, full-attention layers, Modern block features (RoPE,
  RMSNorm, SwiGLU, QK-norm, value residual, gated attention),
  `causal_sdpa=true`, no gradient checkpointing. Control omits qk_conv keys
  from its serialized config (bit-identical baseline); candidates serialize
  `qk_conv` mode, `qk_conv_kernel=4` and
  `qk_conv_placement=after_qkv_projection_before_rope_qk_norm`.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW fallback lr 6e-4 cosine betas (0.9, 0.95) wd
  0.1, Muon base lr 0.02 momentum 0.95 Nesterov on NS steps 5 wd 0.1 scale
  standard, warmup 16, log/val/save 20/100/500; pinned 1 GB corpus-v6 shard
  (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2 max_id 8191 out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key).
- Screen gate (fail-closed): all 3 expected runs VALID with exact frozen
  pins/hashes/params/config/CLI/corpus/eval/checkpoint/metadata checks and no
  missing/extra/duplicate/tampered artifacts (any failure -> `NO-DATA`).
  Candidate `qkv`/`qk` passes independently iff
  `delta = eval_loss(candidate) - eval_loss(control) <= -0.01 + 1e-12` nats.
  If both pass, lower screen eval loss wins with a pre-registered 0.005 nats
  tie-break favoring `qkv`; if one passes, that candidate; if neither passes
  -> **NO-GO**, `gate_pass=false`, `selected_candidate=null`, no confirmation
  pod launched; retain the confirmed Modern+Muon 8L/768/12H/ff2048
  63,027,047 control.
- Phase B pre-frozen confirmation configs (`confirmation_qkv`,
  `confirmation_qk`: 6 paired runs each on seeds 20270310-20270312, PASS iff
  all 6 VALID, all 3 per-seed deltas < 0 and mean delta <= -0.01 nats) were
  frozen before the screen and were NOT launched.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-qkconv`, huid `brave-matrix-57`, id
  `184a709d-06a0-4875-936b-8310422014aa`, ip `82.66.156.220`, port 20020,
  $0.26/h, workspace `/workspace/qkconv`, created
  `2026-12-29T14:27:32Z`, TTL 10 h (removal scheduled
  `2026-12-30T00:27:27Z`). Launch `lium up` printed `Budget $3.50 at
  $0.26/h` (frozen ceiling $3.50); pod info/launch log record actual spend cap
  `$2.60` (lower 10 h TTL safety cap, below the frozen ceiling; see
  Warnings). Actual usage was ~2.3 h (~$0.60 at $0.26/h), below both. No
  confirmation pod was launched.
- Launch log `run_qk_conv_screen_launch.log` (UTF-16LE BOM, 39,348 B, SHA-256
  `8a78522acaa00f801ee045548e810179f7bae6b50483cffa0f6eed55dfae7a19`): `UP_EXIT=0`, `POD 184a709d-... brave-matrix-57
  ip=82.66.156.220 port=20020 status=RUNNING price=0.26 cap=2.6`,
  `SSH_READY attempt=1`, `SCP attempt=1 rc=0`, bundle tar SHA-256 verified
  local=remote `475cb17ca29466020cb8b1ad0b8ea1c79067e527ab2bdda2a06f48c532fbd440`, `EXTRACT_OK attempt=1`, `TOK_INSTALL rc=0`
  (tokenizers 0.23.3), `START rc=0`; `check_env` `ok=true`, pins
  `checked=43 expected=43`, errors/warnings `[]`, Python 3.12.3, torch
  2.12.0+cu130, numpy 2.5.4, tokenizers 0.23.3, 1x NVIDIA GeForce RTX 4090,
  CUDA available; runner `STARTED_PID 1110 PHASE_KEY screen`. `lium_up`
  transcript `lium_up_atomzero-qkconv.json` (UTF-16LE, 6,922 B, SHA-256
  `6764b31bbd982904135dbd5fd69dc85e512e386f44a2fc09da8483408aac3ad9`) records budget `$3.50 at $0.26/h`, scheduled 10.0 h
  removal `2026-12-30 00:27 UTC`, pod identity and `spend_cap_usd 2.6`.
- Runner started `2026-12-29T14:28:06Z` (pins check OK files=43, config SHA
  `b2207319...`); preflight compile + `--help` passed for all 3 arms; 1 GB
  shard range-downloaded and verified at `2026-12-29T14:28:28Z` (bytes
  1,000,000,000; tokens 500,000,000; min_id 2; max_id 8191; out_of_vocab 0;
  pinned SHA-256). All 3 runs completed sequentially on the first attempt
  (train attempt 1/2 and eval attempt 1/3 only, no retries/resumes):
  `modern_muon_control_s20270309` 14:28:28Z-15:09:20Z (wall 2,447.5 s),
  `qk_conv_qkv_s20270309` 15:09:20Z-15:58:13Z (wall 2,929.5 s),
  `qk_conv_qk_s20270309` 15:58:13Z-16:46:04Z (wall 2,868.8 s); runner logged
  `ALL RUNS COMPLETE` at 16:46:04Z (`pod_summary.json`: completed_runs all 3,
  `failed={}`, `final_validation_problems=[]`, `finished_utc=16:46:04Z`;
  `status_screen.json`: `state=done`, `error=null`, `failed={}`,
  `run_index=3`, `total_runs=3`, `step=3052`, `tokens=400031744`,
  `updated_utc=16:46:04Z`).
- Watcher started `2026-12-29T14:28:59Z` (`WATCH_START`); observed `state=done`
  at 16:46:32Z, `RUN_DONE` downloading artifacts at 16:46:33Z, downloaded the
  results tar at 16:46:36Z (50,446 B), extracted 30 files / 317,301 B and
  validated all 3 runs locally, removed the pod at 16:46:40Z
  (`Removed 1 pod(s): brave-matrix-57`; the lium CLI then emitted a
  traceback and rc=1, the same known post-removal CLI behavior seen in prior
  rounds), verified exact pod absence via `lium ps --json` rc=0 at 16:46:42Z
  (`pod_removed_verified=true`; the captured `pod_ps` field is 2,103 chars and
  contains no target identity), ran the aggregate (`aggregate_rc=0`), and
  wrote `qk_conv_screen_watch_done.json` (`ts=2026-12-29T16:46:43Z`,
  `summary_exists=true`, `recovered_local=false`). During finalization a
  fresh read-only `lium ps --json` snapshot (`lium_ps_qk_conv_final.json`,
  5,171 B, SHA-256 `1b6812968909cfcb79c53411fa0e1636a691ac8b469a34c1f02a29e70830177d`) listed 4 running pods
  (`atomzero-config2-confirm`, `atomzero-cmm-clean2`,
  `atomzero-parallelgdn`, `atomzero-msconv-confirm`), no `atomzero-qkconv`
  and no confirmation pod. No pods were launched/stopped/modified during
  finalization; other active pods were left untouched.
- Final checkpoints (`artifacts/screen/*/ckpt/model*.pt`) were checked
  remotely (existence + non-empty size) before download and excluded from
  transfer by frozen watcher policy (`excluded_patterns` =
  `artifacts/*/*/ckpt/model*.pt`, `artifacts/*/ckpt/model*.pt`). Local
  artifacts/tar contain `run.json`, `eval.json`, train/eval console logs,
  `ckpt/train_log.jsonl`, `resume_meta.json`, `train_spent_seconds.json`,
  `corpus_meta.json`, `pod_summary.json`, `runner.log`, `pins.json`,
  `research/` screen + umbrella configs, `driver_screen.pid`,
  `runner_screen.out`, `status_screen.json`; no checkpoint weights.

## 3. Results (single seed 20270309, held-out NLL nats)

| Arm | `--qk-conv` / ff | Params | Eval NLL | bpb | Delta vs control (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `modern_muon_control` | `none` / 2048 | 63,027,047 | 2.9396082871 | 1.1019214481 | 0.0000000000 (ref) | 0.0000000000 | 18.9084 | 2447.5 | 163,445.04 | 9,153 | VALID |
| `qk_conv_qkv` | `qkv` / 2044 | 63,027,047 | 2.9386143349 | 1.1015488620 | -0.0009939522 | -0.0003725861 | 18.8897 | 2929.5 | 136,552.91 | 9,365 | VALID |
| `qk_conv_qk` | `qk` / 2045 | 63,020,903 | 2.9422331043 | 1.1029053691 | +0.0026248172 | +0.0009839210 | 18.9581 | 2868.8 | 139,442.19 | 9,541 | VALID |

- All 3 runs VALID with empty `problems`; `integrity_ok=true`;
  `problems=[]`; config validation true (LF/canonical/source-manifest hashes
  match); capacity matching true for all arms (actual params equal frozen
  exact count on eval/run/checkpoint; max deviation 0.009748% << 0.5%
  tolerance). All arms use matching architecture configs (only `qk_conv`
  mode/kernel/placement and capacity-matching `ff` differ; control omits
  qk_conv keys), exact frozen CLI/trainer/eval commands, `optimizer muon` via
  frozen Muon flags (`--optimizer muon --muon-lr 0.02 --muon-momentum 0.95
  --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`; AdamW fallback lr
  6e-4, betas 0.9/0.95, wd 0.1, warmup 16), exact corpus/eval pins, no
  forbidden flags, and positive wall/tok-s/peak-memory telemetry.
- Exact losses: control `2.9396082870662212`, `qk_conv_qkv`
  `2.938614334911108`, `qk_conv_qk` `2.9422331042587757`. Exact deltas vs
  control: qkv `-0.0009939521551132202` nats
  (`-0.0003725861037078282` bpb); qk `+0.002624817192554474` nats
  (`+0.0009839210123832043` bpb). Candidate PPL: qkv
  `18.889653435861508`, qk `18.958134568682617`, control
  `18.908438181626174`. Absolute qkv-vs-qk eval-loss difference
  `0.003618769347667694` nats (inside the 0.005 tie band, but the tie-break
  is not invoked because neither candidate passed).
- Re-derived telemetry (descriptive only, single seed, not gate inputs):
  control wall 2,447.5 s, 163,445.04 tok/s, peak memory 9,153 MiB (RSS
  2,434.395 MiB, eval peak 1,340.578 MiB); qkv wall 2,929.5 s (1.19694x),
  136,552.91 tok/s (0.83547x), peak 9,365 MiB (1.02316x; RSS 2,590.824 MiB,
  eval peak 1,341.344 MiB); qk wall 2,868.8 s (1.17213x), 139,442.19 tok/s
  (0.85314x), peak 9,541 MiB (1.04239x; RSS 2,591.996 MiB, eval peak 1,397.43
  MiB). Both candidates were slower with slightly higher peak memory; these
  observations are not gate inputs.

## 4. Aggregate and gate outcome

- Independent recomputation from the downloaded raw `run.json`/`eval.json`
  matches the aggregate summary exactly (`qk_conv_verification.json`:
  112/112 checks passed, failed `[]`); strict duplicate-key/non-finite JSON
  parse checks, exact per-arm/run values, summary
  `per_arm`/`runs`/`aggregate`/`overall`, capacity block, config hashes,
  manifest/tar/roundtrip, watch-done/log/pod evidence, bundle/pins/check_env
  and current pod absence checks all pass. Rerunning
  `research/qk_conv_aggregate.py --phase screen --artifacts
  <tar-extracted artifacts/screen> --out <audit temp>` with
  `PYTHONDONTWRITEBYTECODE=1` from `qk_conv_wt` exits 0 and reproduces the
  summary identically except `generated_utc` and path-only `artifacts_dir`
  (original `generated_utc=2026-12-29T16:46:43Z`; rerun
  `2026-12-29T17:04:55Z`; rerun summary 58,185 B SHA-256
  `0f9b80dc28d0c9925cdde87fb768c086191fcb0b1c3256611720b5c3e62e6b09`; rerun log 2,115 B SHA-256 `727264b11f0029a4701137712b7b735b25137700343772a50bb833d370f245a0`).
- Manifest check: 30/30 files present with exact sizes and SHA-256, no
  missing or extra files, total 317,301 B; results tar matches manifest
  exactly (30 regular files + 7 directories, 50,446 B, SHA-256
  `2fdd9e2e7d87f8bc1b4ad01dc80580959c9f221769c5d8df4b716c34fd6d1ede`); roundtrip extraction is byte-identical to the downloaded
  artifacts; 3/3 expected runs present; `problems=[]`; no checkpoint weights.
- Overall conditions: `config_valid=true`, `all_3_runs_valid=true`,
  `qkv_passed=false`, `qk_passed=false`, `candidate_selected=false`,
  `gate_pass=false`, `verdict=NO-GO`, `selected_candidate=null`,
  `selected_arm=null`, `no_data_runs=[]`, `tie_break_applied=false`;
  selection reason: "neither qkv nor qk reached the -0.01 nats screen
  threshold versus control".
- Threshold: `qk_conv_qkv` delta `-0.0009939522` nats is above
  `-0.01 + 1e-12` (`passed=false`; 0.0090060478 nats above the threshold);
  `qk_conv_qk` delta `+0.0026248172` nats is above `-0.01 + 1e-12`
  (`passed=false`; 0.0126248172 nats above the threshold). Neither candidate
  passes; no tie-break or secondary condition applies.
- Per the pre-registered rule, **NO-GO means no Phase B confirmation
  launch**. Neither pre-frozen confirmation config (`qkv` or `qk`) was
  launched; no confirmation pod, artifacts, summary, manifest, done or
  failed files exist locally, and no confirmation result is claimed.

## 5. What this does and does not claim

- It closes the pre-registered qk-conv screen as **NO-GO**: on the frozen
  matched seed 20270309, neither causal attention-internal depthwise conv on
  q/k/v (`qk_conv_qkv`, exact 63,027,047 param match) nor on q/k only
  (`qk_conv_qk`, 63,020,903 params) reached the frozen -0.01 nats improvement
  bar versus the confirmed Modern+Muon control. qkv was -0.0009939522 nats
  (better but 0.0090060478 nats short), qk was +0.0026248172 nats (worse).
  Neither candidate is selected or promoted; the confirmed Modern block +
  Muon control is retained.
- It isolates an attention-internal causal short-conv residual on projected
  q/k(/v) tensors after the qkv projection and before RoPE/QK-norm, at
  exactly matched capacity for qkv (0 delta) and -6,144 / -0.009748% for qk,
  with identical Modern block + Muon flags, recipe, corpus, eval and 10-file
  source closure; conv weights are zero-initialized (exact baseline logits at
  step 0) and remain on AdamW (3D weights, never Muon).
- It does not test confirmation seeds 20270310-20270312, and makes no
  confirmation, promotion, release, capability, ASI/RSI or Terminal-Bench
  claim. Long-context claims are not supported at seq 512 (max conv lag 3
  tokens); wall/tok-s/peak memory are descriptive only. No frozen-eval
  tuning, per-arm tuning, reruns or seed selection was done. Seeds are never
  dropped; failed/NO-GO results are kept with exact counts, hashes and
  blockers.

## 6. Artifacts, archive and verification

- Local downloaded artifacts `qk_conv_screen_artifacts/`: 30 files, 317,301 B
  (3 run dirs x 7 files + 3 shared screen files + 4 top-level files including
  `pins.json` + 2 research config files; manifest
  `qk_conv_screen_artifacts_manifest.json` 7,076 B SHA-256
  `8577346efc7da67e78ecbe1a28c9e9c2b5def1058bc0461a2e6cfbaaf75a74fb`; recursive path/size/SHA-256 check 30/30 matched, no
  missing/extra files; results tar `qk_conv_screen_results.tar.gz` 50,446 B
  SHA-256 `2fdd9e2e7d87f8bc1b4ad01dc80580959c9f221769c5d8df4b716c34fd6d1ede`, 30 files / 317,301 B inside).
- Summary `qk_conv_screen_summary.json`: 58,176 B SHA-256
  `5bb0e94bcc1838c1b817fcd7a5734eca60fb08b73b3691e5dfced8440b8fc7a1`. Aggregate log `qk_conv_screen_aggregate.log`: 2,153 B
  SHA-256 `b86153adfe84f7248fa6c236bee38518d8c20c99cf16003066888f4a0b6eeb9b`. Watch done
  `qk_conv_screen_watch_done.json`: 9,658 B SHA-256 `35576787ff1a4882c2228e194d213fd8e6783aa28a37ce86540b8853105a1026`.
  Watch log `qk_conv_screen_watch.log`: 35,034 B SHA-256
  `53a0f987a071abcc88b65da036800d0e45923f0be52e2d29d7260d6800751e8e`; stdout log 35,024 B SHA-256 `2ca4d2623ef9185b3a7d36cf96ed7f7acbc07d3a9de3ff6e0a94f702d25cd35c`;
  stderr log 0 B (SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).
  Pod info `lium_qk_conv_screen.json`: 2,022 B SHA-256 `0a4bfd1199207d1331a7fcfb046a0d3782a8d31153fa5159bb758cade33a11cd`;
  `lium_up_atomzero-qkconv.json`: 6,922 B SHA-256 `6764b31bbd982904135dbd5fd69dc85e512e386f44a2fc09da8483408aac3ad9`; launch
  log `run_qk_conv_screen_launch.log`: 39,348 B SHA-256
  `8a78522acaa00f801ee045548e810179f7bae6b50483cffa0f6eed55dfae7a19`; fresh pod snapshot `lium_ps_qk_conv_final.json`:
  5,171 B SHA-256 `1b6812968909cfcb79c53411fa0e1636a691ac8b469a34c1f02a29e70830177d`.
- Independent verification files (in `result_meta`): script
  `verify_qk_conv_independent.py` (57,352 B, SHA-256
  `20215dbcdd6119ed64f14b4735afd1fe35865d4e75b8338f3afb641733e246fc`), output `verify_qk_conv_independent.out` (5,197 B,
  SHA-256 `70fc23e6bc0f52c7280308b07ecf3548980f8fda4b70d3d69bacddfebca99061`), JSON `qk_conv_verification.json` (32,805 B,
  SHA-256 `ff8c3fc334783ae7f103491a5f7a73477eafd54e8ac7b9ae461c0118ae62961c`), independent aggregate rerun summary
  `qk_conv_screen_summary_verify.json` (58,185 B, SHA-256
  `0f9b80dc28d0c9925cdde87fb768c086191fcb0b1c3256611720b5c3e62e6b09`) and log `qk_conv_screen_aggregate_verify.log`
  (2,115 B, SHA-256 `727264b11f0029a4701137712b7b735b25137700343772a50bb833d370f245a0`), plus
  `qk_conv_check_env_extracted.json` (3,000 B, SHA-256 `2865261acc7eacaf109265e4cd250122fe97a91415207b4eb376a9f6d2f276a5`).
- Storage Box archive: `/atomzero-archive/2026-12-29/qk_conv_screen/` with
  `artifacts/` (30 files, 317,301 B) and `result_meta/`
  (32 files, 717202 B; total 62 files,
  1034503 B). Uploaded with the official
  `research/archive_to_storage.py` from `qk_conv_wt` (pass 1 placeholder for
  remote-root creation; final embedded-receipt pass; then a refresh pass
  after removing four same-size changed verification files that the
  size-only upload check had skipped); recursive remote verification after
  the refresh pass (two passes; logs in
  `C:\Users\biris\AppData\Local\Temp\opencode\qk_conv_finalize_tmp\`)
  confirmed 62/62 files,
  1034503/1034503 bytes, no missing/extra files or dirs, and
  no size/SHA-256 mismatches. Receipt
  (`...\opencode\qk_conv_finalize_tmp\receipt_qk_conv_screen.md`, also
  archived as `result_meta/receipt_qk_conv_screen.md`):

<!-- RECEIPT_START -->
## QK-Conv Screen archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/qk_conv_screen`
- `artifacts` -> 30 files, 317301 bytes (downloaded
  `qk_conv_screen_artifacts/`: three screen run dirs with
  `run.json`/`eval.json`/train/eval console logs, `ckpt/train_log.jsonl`,
  `resume_meta.json`, `train_spent_seconds.json`, `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, `pins.json` (35,978 B, SHA-256
  `9ff5fc172edb2707b0afd90eb25e1f60b4fb01709c3c854da0543fab3775e83c`, 43 pinned files), `research/` screen + umbrella configs,
  `driver_screen.pid`, `runner_screen.out`, `status_screen.json`; final
  checkpoints `artifacts/*/*/ckpt/model*.pt` excluded by frozen watcher
  policy).
- `result_meta` -> 32 files, 717202 bytes:
  `QK_CONV_SCREEN_RESULTS.md`, `QK_CONV_SCREEN_PREREG.md`,
  `receipt_qk_conv_screen.md`, `qk_conv_screen_config.json` + pre-frozen
  confirmation configs `qkv`/`qk` + umbrella `qk_conv_config.json`,
  `qk_conv_schema.py`, `qk_conv_seed_scan.json`,
  `qk_conv_source_manifest.json`, `qk_conv_build_meta.json`,
  `qk_conv_bundle_sha256.txt`, `qk_conv_screen_summary.json` (58,176 B,
  SHA-256 `5bb0e94bcc1838c1b817fcd7a5734eca60fb08b73b3691e5dfced8440b8fc7a1`),
  `qk_conv_screen_artifacts_manifest.json` (7,076 B, SHA-256
  `8577346efc7da67e78ecbe1a28c9e9c2b5def1058bc0461a2e6cfbaaf75a74fb`), `qk_conv_screen_results.tar.gz` (50,446 B, SHA-256
  `2fdd9e2e7d87f8bc1b4ad01dc80580959c9f221769c5d8df4b716c34fd6d1ede`), `qk_conv_screen_aggregate.log`,
  `qk_conv_screen_watch_done.json`, `qk_conv_screen_watch.log` (+
  stdout/stderr logs), `lium_qk_conv_screen.json`,
  `lium_up_atomzero-qkconv.json`, `run_qk_conv_screen_launch.log`,
  independent verification script/output/JSON
  (`verify_qk_conv_independent.py`, `verify_qk_conv_independent.out`,
  `qk_conv_verification.json`), independent aggregate rerun summary/log
  (`qk_conv_screen_summary_verify.json`,
  `qk_conv_screen_aggregate_verify.log`), fresh pod snapshot
  `lium_ps_qk_conv_final.json`, `qk_conv_check_env_extracted.json`, remote
  verification script (`verify_remote_qk_conv_archive.py`) and
  `qk_conv_screen_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` from `qk_conv_wt`
  (`--remote-root /atomzero-archive/2026-12-29/qk_conv_screen`, no
  `--delete-local`); log
  `...\opencode\qk_conv_finalize_tmp\archive_qk_conv_2026-12-29.log`
  (`ARCHIVE_RC=0`, `ok=true` for both paths at 2026-12-29T17:03:24Z; the final
  embedded-receipt pass and the final refresh pass for four same-size
  changed verification files re-verified the results doc, receipt and counts
  summary); recursive remote verify log
  `...\opencode\qk_conv_finalize_tmp\archive_qk_conv_2026-12-29_verify.log`
  (two passes after the final refresh upload): 62/62
  files, 1034503 bytes, missing `[]`, extra `[]`, missing/extra dirs
  `[]`, size mismatches `[]`, SHA-256 mismatches `[]`.
- Archive ok timestamp: 2026-12-29T17:03:24Z.
- Summary SHA-256: `5bb0e94bcc1838c1b817fcd7a5734eca60fb08b73b3691e5dfced8440b8fc7a1`; verdict **NO-GO**
  (`integrity_ok=true`, 3/3 runs VALID, neither candidate reached the -0.01
  nats threshold, `gate_pass=false`, selected none; single seed 20270309,
  400,031,744 tokens per arm; control `modern_muon_control` 2.9396082871;
  `qk_conv_qkv` 2.9386143349 (-0.0009939522 nats vs control); `qk_conv_qk`
  2.9422331043 (+0.0026248172 nats vs control); screen threshold -0.01 nats;
  neither pre-frozen confirmation config was launched; fresh read-only
  `lium ps --json` shows no atomzero-qkconv pod and no confirmation pod).
  Local copies kept at `...\opencode\qk_conv_screen_artifacts\`,
  `...\opencode\qk_conv_screen_summary.json` and staged
  `...\opencode\qk_conv_finalize_tmp\archive_stage_2026-12-29\{artifacts,result_meta}\`.
<!-- RECEIPT_END -->

## 7. Warnings and observations

- Known lium behavior: the `lium rm` invocation at 16:46:40Z printed
  `Removed 1 pod(s): brave-matrix-57` then raised a CLI traceback with rc=1;
  exact pod absence was verified by `lium ps --json` rc=0 at 16:46:42Z
  (`pod_removed_verified=true`) and by the fresh read-only snapshot
  `lium_ps_qk_conv_final.json` (4 other running pods, no `atomzero-qkconv`
  identity). No active pod was touched during finalization.
- Watcher `pod_ps` is a truncated 2,103-char `lium ps --json` output with no
  target pod identity. `watch.log` (UTF-8) and `watch_stdout.log` (ASCII-safe)
  have the same number of lines and differ only on U+FFFD vs `?` replacement
  characters in the lium rm output; `watch_stderr.log` is 0 B and the final
  `2026-12-29T16:46:43Z WATCH_DONE` line is present in both logs.
  `watch_done.json` is valid strict JSON with `summary_exists=true`,
  `aggregate_rc=0`, `pod_removed_verified=true`.
- Actual pod spend cap was `$2.60` (launch log `cap=2.6`, pod info
  `spend_cap_usd=2.6`) versus the frozen config ceiling `$3.50`; `lium up`
  printed `Budget $3.50 at $0.26/h`, TTL was the frozen 10 h and actual usage
  was ~2.3 h (~$0.60), below both. This lower safety cap is not a gate input
  and did not affect training, evaluation or the gate.
- `qk_conv_bundle.tar` is a gzip-compressed tar stream despite the `.tar`
  suffix (magic `1f8b`); its 344,332 B size and SHA-256 `475cb17ca29466020cb8b1ad0b8ea1c79067e527ab2bdda2a06f48c532fbd440`
  match the prereg, the launch log verifies local=remote, and all 44 regular
  entries verify with `tarfile` gzip mode.
- Raw `run.json` files carry `final_train_val_loss: null`; the gate metric is
  the literal `eval.json` `loss` key, which was verified equal to
  `run.json`'s `eval_loss` for all three arms.
- Final checkpoint weights remain excluded from the local artifact archive
  per frozen watcher policy; remote existence and non-empty size were checked
  by the watcher before download, and checkpoints are not needed to verify
  the gate metric because `eval.json` is captured for all 3 runs.
- Seed note: the frozen screen seed is 20270309; pre-frozen confirmation
  seeds 20270310-20270312 were not run because the screen verdict is NO-GO.
- Archive-tool caveat: `research/archive_to_storage.py` compares only remote
  byte size before deciding to upload. Four `result_meta` verification files
  changed content with unchanged size between pass 1 and the final pass; the
  recursive remote SHA-256 verification detected them, the four files were
  removed from `/atomzero-archive/2026-12-29/qk_conv_screen/result_meta` (our
  own archive root only) and re-uploaded in the refresh pass; the two final
  recursive verification passes matched all 62 files with exact
  sizes and SHA-256.

## 8. Next action

Retain the confirmed Modern+Muon 8L/768/12H/ff2048 63,027,047 control; do not
launch the pre-frozen Phase B qk-conv confirmation pods (`qkv` or `qk`); do
not tune or rerun qk-conv on seed 20270309. The package and this NO-GO result
are integrated into the local `agent/dev` branch (no push/publication); the
valid NO-GO is recorded with full evidence and hashes.
