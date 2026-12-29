# Parallel Low-Rank Gated DeltaNet Residual (Parallel-GDN) Screen - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - NO-GO (control retained)**.

This is a **pre-registered single-seed screen only**: it is not a release,
capability, ASI/RSI or Terminal-Bench claim. On the confirmed Modern block +
Muon backbone at matched ~63M capacity and identical recipe/optimizer flags,
neither parallel low-rank Gated DeltaNet residual variant reached the frozen
-0.01 nats screen threshold versus `modern_muon_control`: `pgdn_r192_all8`
(63,023,007 params, -4,040 / -0.006410%) scored **-0.0044784583 nats**
(directionally better, but 0.0055215417 nats above the threshold), and
`pgdn_r256_all8` (63,017,391 params, -9,656 / -0.015320%) scored
**-0.0035123825 nats** (also better, but 0.0064876175 nats above the
threshold). The screen is **NO-GO**, no candidate is selected, the confirmed
Modern+Muon control (63,027,047 params) is retained, and neither pre-frozen
paired confirmation config was launched. No per-arm tuning, reruns, seed
changes or threshold changes were done. Results below were independently
recomputed from the downloaded raw `run.json`/`eval.json` artifacts and
final `model.pt` checkpoints (136/136 checks passed, zero discrepancies) in
`parallel_gdn_verification.json`.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/parallel-gdn-residual`, feature/source commit
  `96ebbd8f18d8577da7a19df3524825fa6c03d253` (`feat(parallel-gdn): add
  opt-in low-rank Gated DeltaNet residual branch`), freeze-package commits
  through `6bf60a7990c0352ed3b509977bec7033b617350a` (`docs(parallel-gdn-residual):
  record clean rebuild receipt hashes`; base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`; worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/parallel_gdn_residual_wt`,
  clean). Full protocol in
  [`PARALLEL_GDN_RESIDUAL_SCREEN_PREREG.md`](PARALLEL_GDN_RESIDUAL_SCREEN_PREREG.md)
  (29,191 B, SHA-256
  `d57d1888ea9da357afa4e035004963a1067aba37a537bd31890435e3e36fd5c1`).
  Publishing remains local-only.
- Frozen configs and hashes (all re-verified from branch files against the
  prereg, schema pins, bundle pins, summary and this run's artifacts; all four
  files are LF-only with no BOM, so raw SHA-256 equals LF SHA-256):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/parallel_gdn_residual_screen_config.json` | 30,825 | `8e417ca7094c928735992d81eb183d05b0bb17db0e84db82f0b900a24fedbab8` | `e201ecdc98585c12f6144be796265f3274d6b8f28eb1433de5d8f95631e45a58` |
  | `research/parallel_gdn_residual_confirm_r192_config.json` | 24,900 | `85793fa3631cfb3cbf33cab81d25e1a56f459733eb971c4436002a3de840108f` | `4f42e88936aa9b7ef217ee420e5cb33101cf09212dbdc6b063ebf5ad02d4d70f` |
  | `research/parallel_gdn_residual_confirm_r256_config.json` | 24,900 | `65e5a9b72212aa9258219dbc7ddf771bdbbc3f4a54d7f231d52c69d1ab13bf9e` | `0e6c03c348cc01257de79e8ca518ae6b8fece89c155b9876a30e426681e7c05b` |
  | `research/parallel_gdn_residual_config.json` (umbrella) | 9,213 | `22d8cd1980c33fa015c7bb739a453977d8fddb890520d22eea0c8b8049facb97` | `ed53369a4e522086191ce56d0cb43b73f587d2e9ca644ea7f1e1525e825b078b` |

- Source manifest canonical SHA-256
  `f68d19bfac056233ebae11f43675de4a7545fb1ebbffa7310c91151415f852f8`
  (10 arm source files at feature commit `96ebbd8f`: `src/atomzero/__init__.py`,
  `src/atomzero/transformer.py`, `src/atomzero/lora.py`,
  `src/atomzero/gated_deltanet.py`, `src/atomzero/muon.py`,
  `src/atomzero/ttt_memory.py`, `research/__init__.py`,
  `research/train_dense_lm.py`, `research/eval_pretrain.py`,
  `research/adapter_runtime.py`; all three arm copies share the same pinned
  source closure). Frozen bundle `parallel_gdn_residual_bundle.tar`: 344,235 B,
  SHA-256 `d0b3d08f69f488122b29b7e05ef16c29e424e9bda2e58fe2f84e9ef0dd33c8b5`;
  build metadata `parallel_gdn_residual_build_meta.json`: 36,461 B, SHA-256
  `1d817d8bde07c750bfcdac23770660858c12130bf5815e21d53d5cb7fe6b8666`;
  `parallel_gdn_residual_bundle_sha256.txt`: 322 B, SHA-256
  `12aa2754ec1123a0256f3fc4a2ac249acabd516313d6ee2a19b892df10ee3cad`;
  `pins.json`: 37,108 B, SHA-256
  `93c8f7fa1894f85614f77ae491626a5412e8b6ae64b75a14f229229b4439fecf`,
  43/43 pinned files (30 arm copies = 3 x 10 + 3 phase configs + umbrella +
  5 harness modules + tokenizer + 3 generated pod scripts).
  `research/parallel_gdn_residual_schema.py`: 108,132 B, SHA-256
  `9c1c2ad9a5d77379c440d84c1f8ba41407bd2bf257adecdd242322fa851db1e7`.
- Seeds: screen **20270212**; pre-frozen confirmation seeds **20270213,
  20270214, 20270215** (not run). The 2026-12-29 freshness scan described in
  the prereg found zero prior hits for the frozen block 20270212-20270215 in
  the main repo and git history (the concurrently running `gated_attn_v2`
  worktree mentions the block only as negative fixtures/fallback text); no
  fallback shift was needed.
- Screen design: three arms at 63M scale on one seed (20270212), shared frozen
  Modern block + Muon recipe/eval; only the opt-in `--parallel-gdn` branch
  and the capacity-matching `ff` differ. Feature `--parallel-gdn` /
  `--parallel-gdn-dim R` (default off; control bit-identical to base) adds a
  zero-gated residual branch `x = x + attn(h) + g_i * up(gdn(down(h)))` to
  every full-attention block, reusing the existing chunkwise
  `GatedDeltaNet(R, heads=R//64, chunk_size=64, impl="chunk", conv_kernel=4)`
  with a per-layer scalar gate initialized to zero (so control logits are
  bit-identical at step 0). The 2D branch matrices route to Muon; the scalar
  gate, 3D conv weights/biases, decay/beta biases and norm weights stay on
  AdamW. `R` must be a positive multiple of 64 (heads = R/64, head_dim 64).
  Capacity is fail-closed: exact frozen expected counts on `eval.json`,
  `run.json` and checkpoint metadata, and inside the frozen 0.5% tolerance of
  control baseline 63,027,047:

  | Arm | `--parallel-gdn` | `ff` | Branch params/layer | Expected/actual params | Delta vs control | Muon flags |
  | --- | --- | ---: | ---: | ---: | ---: | --- |
  | `modern_muon_control` | off (omitted) | 2048 | 0 | 63,027,047 | 0 (0.0%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `pgdn_r192_all8` | `--parallel-gdn --parallel-gdn-dim 192` | 1838 | 483,335 (3 heads) | 63,023,007 | -4,040 (-0.006410%) | same Muon flags |
  | `pgdn_r256_all8` | `--parallel-gdn --parallel-gdn-dim 256` | 1732 | 726,857 (4 heads) | 63,017,391 | -9,656 (-0.015320%) | same Muon flags |

  Branch parameter math per layer: `2*768*R + 5*R^2 + 15*R + 2*R*heads +
  2*heads + 64 + 1` scalar gate; `ff` changes remove `24*768*delta_ff` across
  8 layers (R=192: 3,866,680 branch params minus 3,870,720 = -4,040; R=256:
  5,814,856 branch params minus 5,824,512 = -9,656). All arms use 8 layers,
  dim 768, 12 heads, vocab 8192, max_seq 512, full-attention layers, Modern
  block features (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
  attention), `causal_sdpa=true`, no gradient checkpointing. Control omits
  `parallel_gdn` keys from its serialized config; candidates serialize
  `parallel_gdn=true` and exact `parallel_gdn_dim`.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW fallback lr 6e-4 cosine betas (0.9, 0.95) wd
  0.1, Muon base lr 0.02 momentum 0.95 Nesterov on NS steps 5 wd 0.1 scale
  standard, warmup 16, log/val/save 20/100/500; pinned 1 GB corpus-v6 shard
  (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2 max_id 8191 out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL (seq 512, tokenizer
  `data/chat_en_bpe8k.json`, device cuda, literal `loss` key, bytes 126,114 /
  tokens 32,768 on all arms).
- Screen gate (fail-closed): all 3 expected runs VALID with exact frozen
  pins/hashes/params/config/CLI/corpus/eval/checkpoint metadata checks and no
  missing/extra/duplicate/tampered artifacts (any failure -> `NO-DATA`).
  Candidate `r192`/`r256` passes independently iff
  `delta = eval_loss(candidate) - eval_loss(control) <= -0.01 + 1e-12` nats.
  If both pass, lower screen eval loss wins with a pre-registered 0.005 nats
  tie-break favoring `r192`; if one passes, that candidate; if neither passes
  -> **NO-GO**, `gate_pass=false`, `selected_candidate=null`, no confirmation
  pod launched; retain the confirmed Modern+Muon 8L/768/12H/ff2048
  63,027,047 control.
- Phase B pre-frozen confirmation configs (`confirmation_r192`,
  `confirmation_r256`: 6 paired runs each on seeds 20270213-20270215, PASS iff
  all 6 VALID, all 3 per-seed deltas < 0 and mean delta <= -0.01 nats) were
  frozen before the screen and were NOT launched. Both configs exist in the
  frozen package and must never be launched after this NO-GO.

## 2. Execution provenance, watcher interruption and recovery

- Lium RTX 4090 pod `atomzero-parallelgdn`, huid `brave-matrix-2c`, id
  `f36d5177-c033-4851-b3c1-f2155a23e388`, ip `94.70.140.195`, port 20100,
  $0.30/h, workspace `/workspace/parallelgdnresidual`, created
  `2026-12-29T13:59:07Z` (`lium up` transcript
  `lium_up_atomzero-parallelgdn.json`, 6,624 B, SHA-256
  `c8ec6c01e4b0bafb7573433716fc1de6f3e8c3a7d685c62fdc840c3bf00ecaac`), TTL
  12 h (removal scheduled `2026-12-30T01:59:01Z`). Launch `lium up` printed
  `Budget $4.00 at $0.30/h ≈ 13.3h of runtime` (frozen ceiling $4.00);
  launch log and pod info record actual spend cap `$3.60` (12 h x $0.30
  safety cap, below the frozen ceiling; see Warnings). Actual pod lifetime
  was ~3.9 h (~$1.18 at $0.30/h; `lium rm` reported `3.9h at $0.30`). No
  confirmation pod was launched.
- Launch log `run_parallel_gdn_residual_screen_launch.log` (UTF-16LE BOM,
  32,576 B, SHA-256
  `80431c2a167501021f53953cec801c6bc34176278c3ef1cbdae155181d3efab0`):
  `UP_EXIT=0`, `POD f36d5177-... brave-matrix-2c ip=94.70.140.195 port=20100
  status=RUNNING price=0.3 cap=3.6`, `SSH_READY attempt=1`, `SCP attempt=1
  rc=0`, `EXTRACT_OK attempt=1`, `TOK_INSTALL rc=0` (tokenizers 0.23.3),
  `START rc=0`; `check_env` `ok=true`, pins `checked=43`, errors/warnings
  `[]`, Python 3.12.3, torch 2.12.0+cu130, numpy 2.5.4, tokenizers 0.23.3,
  1x NVIDIA GeForce RTX 4090, `cuda_available=true`; runner
  `STARTED_PID 1198 PHASE_KEY screen`.
- Pod info `lium_parallel_gdn_residual_screen.json` (2,026 B, SHA-256
  `4b3faa63ede47c95841e9dbb2dea6de1cc5cf56c48aa9f6cde355c960024667f`)
  records the same identity, `spend_cap_usd=3.6`, and
  `removal_scheduled_at=2026-12-30T01:59:01.660839`.
- Runner started `2026-12-29T14:00:38Z` (pins check OK files=43, config SHA
  `8e417ca7...`); preflight compile + `--help` passed for all 3 arms
  (14:00:40-14:00:44Z); 1 GB shard range-downloaded and verified at
  `2026-12-29T14:02:21Z` (bytes 1,000,000,000; tokens 500,000,000; min_id 2;
  max_id 8191; out_of_vocab 0; pinned SHA-256). All 3 runs completed
  sequentially on the first attempt (train attempt 1/2 and eval attempt 1/3
  only, no retries/resumes):
  `modern_muon_control_s20270212` finished eval `14:42:39Z` (wall 2,415.3 s),
  `pgdn_r192_all8_s20270212` finished eval `15:46:43Z` (wall 3,839.5 s),
  `pgdn_r256_all8_s20270212` finished eval `16:53:57Z` (wall 4,029.8 s);
  runner logged `ALL RUNS COMPLETE` at `16:53:57Z` and
  `status_screen.json` reached `state=done`, `error=null`, `failed={}`,
  `run_index=3`, `total_runs=3`, `step=3052`, `tokens=400031744`;
  `pod_summary.json` records `completed_runs` all 3, `failed={}`,
  `final_validation_problems=[]`, `finished_utc=16:53:57Z`.
- **Watcher interruption (incident), 16:54Z.** Watcher started
  `2026-12-29T14:01:32Z` (`WATCH_START`), observed `state=done` at
  `16:54:01Z` and logged `RUN_DONE downloading artifacts` at `16:54:05Z`.
  The watcher process was then killed mid-download at ~16:54Z (emergency
  stop; `parallel_gdn_residual_screen_watch_stdout.log` ends at the
  `16:54:05Z RUN_DONE downloading artifacts` line; no done or failed file
  was written by that process). Safeguards and recovery:
  - Non-checkpoint artifacts were obtained via the pod's small artifact tar
    `parallel_gdn_residual_screen_small.tar.gz` (51,043 B, SHA-256
    `11b833cdf1919d399c0b1584e3949e5df483d2980f7454ee37ae7e8e982af62c`;
    37 entries = 30 files + 7 directories, no checkpoint weights).
  - All three final `ckpt/model.pt` weights (~530 MB each) were downloaded
    individually and SHA-256-verified against the remote checkpoint metadata
    with `download_parallelgdn_models.ps1` (4,395 B, SHA-256
    `fa93852e26b957442bd0ddb22ec2e6bcf40fc13d921368d49c545c14888a9171`);
    `parallel_gdn_model_download.log` records `DOWNLOAD_START` at
    `17:05:10Z`, three parallel `scp` transfers (`FINISHED_PROC` at
    `17:49:10Z`, `17:52:05Z`, `17:52:05Z`), per-file SHA-256 `VERIFIED` at
    `17:52:06-17:52:08Z` and `DOWNLOAD_OK_ALL` at `17:52:14Z`.
  - The local artifact manifest was reconstructed from the complete local
    tree with `pgdn_build_manifest.py` (5,683 B, SHA-256
    `52c45e4d73dc5bbfc599bf13ec59073bb4f2cdc7aeb3f0044c41b6db9feb6fa3`)
    using the frozen watcher validators and format; the 33-file manifest
    (9,945 B, SHA-256
    `2ddfe865f87c6940a33eb204607b95c5c4d572a6a1b40a129803980326da8261`,
    generated `17:54:15Z`) validated manifest + local artifacts with `[]`
    problems. Because the packaged results tar never transferred, the
    manifest records `tar_path=""`, `tar_bytes=0`, `tar_sha256=null` and a
    `recovery_note`; aggregate/done do not depend on the tar field.
  - `parallel_gdn_residual_watch.py --phase screen --recover-local --out-dir
    ...` ran at `17:54:52Z` (`WATCH_RECOVER_LOCAL`, rc=0): it re-validated
    the manifest, all 33 local artifacts (including strict CPU safety load +
    strict `TransformerLM.from_config` / `load_state_dict(strict=True)` and
    optimizer/schedule metadata validation for all three final checkpoints)
    and training-evidence logs before any pod removal, removed the exact pod
    at `17:55:15Z` (`lium rm --name-only brave-matrix-2c -y` printed
    `Removed 1 pod(s): brave-matrix-2c`; the CLI then emitted the known
    post-removal traceback with rc=1), verified exact absence via `lium ps
    --json` rc=0 at `17:55:19Z`, reran the aggregate (`aggregate_rc=0`), and
    wrote `parallel_gdn_residual_screen_watch_done.json` at
    `17:55:19Z` (`summary_exists=true`, `recovered_local=true`,
    `pod_removed_attempted=true`, `pod_removed_verified=true`,
    `checkpoint_validation_passed=true`,
    `training_evidence_validation_passed=true`, `artifact_files=33`,
    `artifact_bytes=1589527056`). The recover stdout log
    (`parallel_gdn_residual_screen_recover_stdout.log`, UTF-16LE, 3,366 B,
    SHA-256
    `178b11b8dde99c057191cd734ba7a810c2efe5955380584b125926bff193ac61`)
    captures the same events.
  - Finalization read-only snapshot `lium ps --json` at `2026-12-29T17:59:48Z`
    (rc=0, 3,813 B, SHA-256
    `d801feafc890bbfb4b764d17f5dc7ae7b889f2be8657561713d7fdf6ec733a3f`,
    saved as `lium_ps_parallel_gdn_final.json`) listed 3 running pods:
    `atomzero-config2-confirm`, `atomzero-cmm-clean2`,
    `atomzero-msconv-confirm`; the target id/huid/name are absent and no
    pods were launched, stopped, modified or removed during finalization.
    Other active pods/watchers were left untouched.
- Finalization stayed CPU-only: no GPU training, no pod launches/mutations,
  no StreamFT/JEPA pilot work. The removed pod's identity/huid/name appear
  nowhere in the fresh `lium ps --json` snapshot.

## 3. Results (single seed 20270212, held-out NLL nats)

| Arm | Branch / ff | Params | Eval NLL | bpb | Delta vs control (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) | Pass | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `modern_muon_control` | off / 2048 | 63,027,047 | 2.9422305040 | 1.1029043944 | 0.0000000000 (ref) | 0.0000000000 | 18.9581 | 2415.3 | 165,624.04 | 9,108 | n/a | VALID |
| `pgdn_r192_all8` | R=192 (3h) / 1838 | 63,023,007 | 2.9377520457 | 1.1012256302 | **-0.0044784583** | -0.0016787642 | 18.8734 | 3839.5 | 104,188.50 | 11,524 | false | VALID |
| `pgdn_r256_all8` | R=256 (4h) / 1732 | 63,017,391 | 2.9387181215 | 1.1015877667 | **-0.0035123825** | -0.0013166277 | 18.8916 | 4029.8 | 99,268.39 | 12,084 | false | VALID |

- All 3 runs VALID with empty `problems`; `integrity_ok=true`;
  `problems=[]`; config validation true (LF/canonical/source-manifest hashes
  match); capacity matching true for all arms (actual params equal frozen
  exact count on eval/run/checkpoint; max deviation 0.015320% << 0.5%
  tolerance). All arms use matching architecture configs (only
  `parallel_gdn=true` + `parallel_gdn_dim` and capacity-matching `ff` differ;
  control omits parallel_gdn keys), exact frozen CLI/trainer/eval commands,
  `optimizer muon` via frozen Muon flags (AdamW fallback lr 6e-4, betas
  0.9/0.95, wd 0.1, warmup 16), exact corpus/eval pins, no forbidden flags,
  and positive wall/tok-s/peak-memory telemetry.
- Exact losses: control `2.9422305040061474`, `pgdn_r192_all8`
  `2.9377520456910133`, `pgdn_r256_all8` `2.938718121498823`. Exact deltas
  vs control: r192 `-0.0044784583151340485` nats
  (`-0.0016787642399787028` bpb); r256 `-0.0035123825073242188` nats
  (`-0.001316627673075832` bpb). Absolute candidate eval-loss difference
  `0.0009660758078098297` nats (inside the 0.005 tie band, but the tie-break
  is not invoked because neither candidate passed). Candidate PPL: r192
  `18.873372111946313`, r256 `18.89161403027468`, control
  `18.958085272807466`. Both candidates were directionally better than the
  matched control, but both fell short of the frozen -0.01 nats bar: r192
  by 0.0055215417 nats (44.8% of the required 0.01 nats improvement achieved;
  55.2% shortfall) and r256 by 0.0064876175 nats (35.1% achieved; 64.9%
  shortfall).
- Re-derived telemetry (descriptive only, single seed, not gate inputs):
  control wall 2,415.3 s, 165,624.04 tok/s, peak memory 9,108 MiB (RSS
  2,446.031 MiB, eval peak 1,412.414 MiB); r192 wall 3,839.5 s (1.58967x),
  104,188.50 tok/s (0.62907x), peak 11,524 MiB (1.26526x; RSS 2,797.457 MiB,
  eval peak 1,647.602 MiB); r256 wall 4,029.8 s (1.66845x), 99,268.39 tok/s
  (0.59936x), peak 12,084 MiB (1.32675x; RSS 2,797.793 MiB, eval peak
  1,581.723 MiB). Both candidates were slower and used more peak memory; these
  observations are not gate inputs.

## 4. Aggregate and gate outcome

- Independent recomputation from the downloaded raw `run.json`/`eval.json`
  and final `model.pt` checkpoints matches the aggregate summary exactly
  (`parallel_gdn_verification.json`: 136/136 checks passed, failed `[]`);
  strict duplicate-key/non-finite JSON parse checks, exact per-arm/run values,
  summary `per_arm`/`runs`/`aggregate`/`overall`, capacity block, config
  hashes, manifest/local tree (33/33 files, exact bytes and SHA-256),
  manifest schema + local artifact + training-evidence + summary validators
  (all `[]`), watch-done consistency, and pod identity/absence checks all
  pass. Frozen validators
  `watch.validate_manifest(manifest, cfg, artifacts_dir)`,
  `watch.validate_local_artifacts(cfg, artifacts_dir, expected_ids, config,
  manifest_obj=manifest)` and `watch.summary_problems(summary, config, cfg)`
  all return `[]`; each final checkpoint strict-validates with
  `torch.load(..., weights_only=True)`, exact `params`/`step=3052`/
  `seen=400031744` and `TransformerLM.from_config` +
  `load_state_dict(strict=True)`.
- Rerunning `research/parallel_gdn_residual_aggregate.py --phase screen
  --artifacts <artifacts/screen> --out <audit temp>` with
  `PYTHONDONTWRITEBYTECODE=1` from `parallel_gdn_residual_wt` exits 0 and
  reproduces the summary identically except `generated_utc` (original
  `generated_utc=2026-12-29T17:55:19Z`; rerun `2026-12-29T18:02:40Z`; rerun
  summary 60,465 B SHA-256
  `22a0abf23dcd489f4ee2f64275aadfc66f3926e5e740335848960b50453bfeb9`;
  rerun log 2,830 B SHA-256
  `a913acf77ca068f6d34b2c9ed9bb9d47232d8f8c1de4878fced9c64f0d8b1e69`;
  diff keys `["generated_utc"]`).
- Manifest check: 33/33 files present with exact sizes and SHA-256 (total
  1,589,527,056 B), no missing or extra files; 3/3 expected runs present;
  `problems=[]`; includes all three final `model.pt` files and
  `ckpt/train_log.jsonl` training evidence for each run. Full results tar
  from the pod was never transferred (manifest `tar_path=""`, `tar_bytes=0`,
  `tar_sha256=null`, `recovery_note` present).
- Overall conditions: `config_valid=true`, `all_3_runs_valid=true`,
  `r192_passed=false`, `r256_passed=false`, `candidate_selected=false`,
  `gate_pass=false`, `verdict=NO-GO`, `selected_candidate=null`,
  `selected_arm=null`, `no_data_runs=[]`, `tie_break_applied=false`;
  selection reason: "neither r192 nor r256 reached the -0.01 nats screen
  threshold versus control".
- Threshold: r192 delta `-0.0044784583` nats is above `-0.01 + 1e-12`
  (`passed=false`; 0.0055215417 nats above the threshold); r256 delta
  `-0.0035123825` nats is above `-0.01 + 1e-12` (`passed=false`;
  0.0064876175 nats above the threshold). Neither candidate passes; no
  tie-break or secondary condition applies.
- Per the pre-registered rule, **NO-GO means no Phase B confirmation
  launch**. Neither pre-frozen confirmation config (`r192` or `r256`) was
  launched; no confirmation pod, artifacts, summary, manifest, done or
  failed files exist locally, and no confirmation result is claimed. The
  confirmation configs must never be launched after this NO-GO.

## 5. What this does and does not claim

- It closes the pre-registered Parallel-GDN residual screen as **NO-GO**:
  on the frozen matched seed 20270212, neither parallel low-rank Gated
  DeltaNet residual branch (`pgdn_r192_all8`, 63,023,007 params; or
  `pgdn_r256_all8`, 63,017,391 params) reached the frozen -0.01 nats
  improvement bar versus the confirmed Modern+Muon control. r192 was
  directionally better at -0.0044784583 nats (short by 0.0055215417 nats),
  r256 was directionally better at -0.0035123825 nats (short by
  0.0064876175 nats). Neither candidate is selected or promoted; the
  confirmed Modern block + Muon control is retained.
- It isolates an opt-in parallel low-rank GDN residual branch added to every
  full-attention Modern block at matched capacity (-4,040 / -0.006410% for
  r192; -9,656 / -0.015320% for r256), with identical Modern block + Muon
  flags, recipe, corpus, eval and 10-file source closure; the branch gate is
  zero-initialized (exact baseline logits at step 0) and the branch matrices
  route through Muon.
- It does not test confirmation seeds 20270213-20270215, and makes no
  confirmation, promotion, release, capability, ASI/RSI or Terminal-Bench
  claim. Long-context claims are not supported at seq 512; the parallel GDN
  branch is a chunkwise causal sequence mixer and its long-context behavior
  is untested. Wall/tok-s/peak memory are descriptive only. No frozen-eval
  tuning, per-arm tuning, reruns or seed selection was done. Seeds are never
  dropped; failed/NO-GO results are kept with exact counts, hashes and
  blockers.

## 6. Artifacts, archive and verification

- Local downloaded artifacts `parallel_gdn_residual_screen_artifacts/`:
  33 files, 1,589,527,056 B (3 run dirs x 8 files including `ckpt/model.pt`,
  `ckpt/train_log.jsonl`, `run.json`, `eval.json`, train/eval console logs,
  `resume_meta.json`, `train_spent_seconds.json`; plus
  `artifacts/screen/{corpus_meta.json,pod_summary.json,runner.log}`,
  `pins.json`, `research/` screen + umbrella configs,
  `driver_screen.pid`, `runner_screen.out`, `status_screen.json`; manifest
  `parallel_gdn_residual_screen_artifacts_manifest.json` 9,945 B SHA-256
  `2ddfe865f87c6940a33eb204607b95c5c4d572a6a1b40a129803980326da8261`;
  strict recursive check 33/33 matched, no missing/extra files). Checkpoints:
  control `529,642,144 B` SHA-256
  `95967f49d023fa1af688917b05cdfb84f7e80f4bbbc5efe2457fb61405215b53`;
  r192 `529,787,872 B` SHA-256
  `e51a31caa3c2aa754f617cd8ea7299f9ee0fcff8c00a7026c082ecd7d343f79c`;
  r256 `529,773,856 B` SHA-256
  `4e28ad72da7c97351fc5914e3dc6024ea534e5dae743c5bc9187be2392b37e83`.
- Summary `parallel_gdn_residual_screen_summary.json`: 60,465 B SHA-256
  `4b2478ba8570691801cd586f7319f369c987f1e07faa166760984047ee13e61f`.
  Watch done `parallel_gdn_residual_screen_watch_done.json`: 10,529 B SHA-256
  `460be355beafa627e250a0f6996f36212b6cfc7c421e3e1f7205eea3266c7080`.
  Artifact manifest: 9,945 B SHA-256
  `2ddfe865f87c6940a33eb204607b95c5c4d572a6a1b40a129803980326da8261`.
  Aggregate log `parallel_gdn_residual_screen_aggregate.log`: 2,340 B
  SHA-256
  `312b992aea00961ccbd8560f638e983820f71ea89e58d274ef13f527e9302a8d`.
  Watch log `parallel_gdn_residual_screen_watch.log`: 43,525 B SHA-256
  `b9ff2209c59ce261c41bd559cfdc0f8fd0b6bf23e45fb9467e21a229b7c9e11b`;
  stdout log 41,833 B SHA-256
  `4c90551eb0aaafacc3e47f8f443a324b311b40cdd25dc68197742a7f6c8495fe`
  (ASCII-safe, ends at interrupted `16:54:05Z RUN_DONE`); stderr log 0 B
  (SHA-256
  `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`);
  recover stdout log 3,366 B SHA-256
  `178b11b8dde99c057191cd734ba7a810c2efe5955380584b125926bff193ac61`.
  Model download log `parallel_gdn_model_download.log`: 1,754 B SHA-256
  `bb8df73bec57cb27107d4a93354ba6ce011ff3cb71db43a83170a9b086b736fa`.
- Independent verification files: script `verify_parallel_gdn.py` (28,758 B,
  SHA-256
  `ab989b275d2a5781c0700fbad94dbef059e368be125ef12fb1a5eadb19d69499`),
  output `verify_parallel_gdn.out` (3,514 B, SHA-256
  `af2dd807f0b85af98f0b0246ecf4d4601de4b9ce21e313828ddbbcf1c14b0e2a`), JSON
  `parallel_gdn_verification.json` (26,776 B, SHA-256
  `64311771391a978e87ea672ffbf806f6b380fac012280b43bfff659a0c80cd9c`),
  independent aggregate rerun summary
  `parallel_gdn_residual_screen_summary_verify.json` (60,465 B, SHA-256
  `22a0abf23dcd489f4ee2f64275aadfc66f3926e5e740335848960b50453bfeb9`) and
  log `parallel_gdn_residual_screen_aggregate_verify.log` (2,830 B, SHA-256
  `a913acf77ca068f6d34b2c9ed9bb9d47232d8f8c1de4878fced9c64f0d8b1e69`),
  fresh pod snapshot `lium_ps_parallel_gdn_final.json` (3,813 B, SHA-256
  `d801feafc890bbfb4b764d17f5dc7ae7b889f2be8657561713d7fdf6ec733a3f`).
- Storage Box archive: `/atomzero-archive/2026-12-29/parallel_gdn_residual_screen/`
  with `artifacts/` and `result_meta/`. Uploaded with the repo's official
  `research/archive_to_storage.py` (from the results worktree, `--remote-root
  /atomzero-archive/2026-12-29/parallel_gdn_residual_screen`, no
  `--delete-local`); read-only probe before pass 1 recorded remote root
  absent (`remote_probe_initial.json`, `exists=false`,
  `target_name_in_parent=false`; parent entries contained only prior
  2026-12-29 archives). Archive passes and final recursive remote SHA-256
  verification:
  - Read-only probe `2026-12-29T18:03:20Z` (`remote_probe_initial.json`, 583 B, SHA-256
    `174a08a0bd2de27e0163f0b756f3f6d5f6fa635653f185eff29f62172dbc3d5c`): target remote root
    absent (`exists=false`, `target_name_in_parent=false`); parent entries were
    only prior 2026-12-29 archives and no other folder was modified.
  - Official tool `research/archive_to_storage.py` from `parallel_gdn_results_wt`
    (`--remote-root /atomzero-archive/2026-12-29/parallel_gdn_residual_screen`,
    no `--delete-local`), log
    `...\parallel_gdn_finalize_tmp\archive_parallel_gdn_2026-12-29.log`. Pass 1
    (`PASS1_ARTIFACTS`) uploaded the 33 artifact files / 1,589,527,056 B from
    `...\archive_stage_2026-12-29\artifacts` over 2026-12-29T18:03:39Z to
    2026-12-29T18:50:28Z (`ARCHIVE_RC=0`, `ok=true`). Pass 2 (`PASS2_FINAL_ARCHIVE`)
    over 2026-12-29T18:52:19Z to 2026-12-29T18:53:23Z covered both paths
    (`ARCHIVE_RC=0`, 33 artifact + 36 `result_meta` files,
    1,589,527,056 + 1062491 B) and uploaded the final `result_meta` tree;
    final refresh passes synced the final docs/receipt/counts after
    detection of same-size changed files (all pass timestamps and verify
    reports in the finalization receipt).
  - Recursive remote SHA-256 verification log
    `...\parallel_gdn_finalize_tmp\archive_parallel_gdn_2026-12-29_verify.log`
    (two final passes after the final refresh):
    69/69 files, 1590589547/1590589547 bytes,
    11/11 directories, missing `[]`, extra `[]`, missing/extra dirs `[]`,
    size mismatches `[]`, SHA-256 mismatches `[]` (all 33 artifact files
    including the three `model.pt` checkpoints plus all
    36 `result_meta` files verified by SHA-256).

<!-- RECEIPT_START -->
## Parallel-GDN Screen archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/parallel_gdn_residual_screen`
- `artifacts` -> 33 files, 1589527056 bytes (downloaded
  `parallel_gdn_residual_screen_artifacts/`: three screen run dirs with
  `run.json`/`eval.json`/train/eval console logs, `ckpt/model.pt`,
  `ckpt/train_log.jsonl`, `resume_meta.json`, `train_spent_seconds.json`;
  `corpus_meta.json`, `pod_summary.json`, `runner.log`, `pins.json` (37,108 B,
  SHA-256 `93c8f7fa1894f85614f77ae491626a5412e8b6ae64b75a14f229229b4439fecf`,
  43 pinned files), `research/` screen + umbrella configs,
  `driver_screen.pid`, `runner_screen.out`, `status_screen.json`; includes all
  three final checkpoints: control 529,642,144 B SHA-256
  `95967f49d023fa1af688917b05cdfb84f7e80f4bbbc5efe2457fb61405215b53`; r192
  529,787,872 B SHA-256
  `e51a31caa3c2aa754f617cd8ea7299f9ee0fcff8c00a7026c082ecd7d343f79c`; r256
  529,773,856 B SHA-256
  `4e28ad72da7c97351fc5914e3dc6024ea534e5dae743c5bc9187be2392b37e83`).
- `result_meta` -> 36 files, 1062491 bytes:
  `PARALLEL_GDN_SCREEN_RESULTS.md`, `PARALLEL_GDN_RESIDUAL_SCREEN_PREREG.md`,
  `receipt_parallel_gdn_screen.md`, `parallel_gdn_residual_screen_summary.json`
  (60,465 B, SHA-256
  `4b2478ba8570691801cd586f7319f369c987f1e07faa166760984047ee13e61f`),
  `parallel_gdn_residual_screen_artifacts_manifest.json` (9,945 B, SHA-256
  `2ddfe865f87c6940a33eb204607b95c5c4d572a6a1b40a129803980326da8261`),
  `parallel_gdn_residual_screen_watch_done.json`, aggregate log, watch
  log/stdout/stderr + recover stdout log, `parallel_gdn_model_download.log`,
  `download_parallelgdn_models.ps1`, `pgdn_build_manifest.py`,
  `lium_parallel_gdn_residual_screen.json`,
  `lium_up_atomzero-parallelgdn.json`, launch log,
  `parallel_gdn_residual_build_meta.json`,
  `parallel_gdn_residual_bundle_sha256.txt`,
  `parallel_gdn_residual_bundle.tar`,
  `parallel_gdn_residual_screen_small.tar.gz` (51,043 B, SHA-256
  `11b833cdf1919d399c0b1584e3949e5df483d2980f7454ee37ae7e8e982af62c`,
  30 non-checkpoint files), screen + both pre-frozen confirmation configs +
  umbrella config, `parallel_gdn_residual_schema.py`,
  `parallel_gdn_source_manifest.json`, independent verification JSON /
  script / output (`parallel_gdn_verification.json`,
  `verify_parallel_gdn.py`, `verify_parallel_gdn.out`), aggregate rerun
  summary/log, fresh pod snapshot `lium_ps_parallel_gdn_final.json`,
  `remote_probe_initial.json`, remote verification script
  (`verify_remote_parallel_gdn_archive.py`), and
  `parallel_gdn_screen_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` from `parallel_gdn_results_wt`
  (`--remote-root /atomzero-archive/2026-12-29/parallel_gdn_residual_screen`,
  no `--delete-local`); log
  `...\parallel_gdn_finalize_tmp\archive_parallel_gdn_2026-12-29.log`:
  pass 1 artifacts over 2026-12-29T18:03:39Z to 2026-12-29T18:50:28Z
  (`ARCHIVE_RC=0`, 33 files, 1589527056 B); final `result_meta` passes and
  recursive remote verification log
  `...\parallel_gdn_finalize_tmp\archive_parallel_gdn_2026-12-29_verify.log`
  (two final passes after the final refresh upload): 69/69
  files, 1590589547 bytes, 11/11 dirs, missing `[]`, extra `[]`,
  missing/extra dirs `[]`, size mismatches `[]`, SHA-256 mismatches `[]`.
- Archive ok timestamp: 2026-12-29T18:50:28Z.
- Summary SHA-256: `4b2478ba8570691801cd586f7319f369c987f1e07faa166760984047ee13e61f`;
  verdict **NO-GO** (`integrity_ok=true`, 3/3 runs VALID, `problems=[]`,
  `gate_pass=false`, selected none; single seed 20270212, 400,031,744 tokens
  per arm; control `modern_muon_control` 2.9422305040; `pgdn_r192_all8`
  2.9377520457 (-0.0044784583 nats vs control); `pgdn_r256_all8`
  2.9387181215 (-0.0035123825 nats vs control); screen threshold -0.01 nats;
  neither pre-frozen confirmation config was launched; fresh read-only
  `lium ps --json` lists 3 other running pods, no atomzero-parallelgdn or
  confirmation pod). Local copies kept at
  `...\opencode\parallel_gdn_residual_screen_artifacts\` (incl. 3
  model.pt), `...\opencode\parallel_gdn_residual_screen_summary.json` and
  staged `...\parallel_gdn_finalize_tmp\archive_stage_2026-12-29\{artifacts,result_meta}\`.
<!-- RECEIPT_END -->

## 7. Warnings and observations

- **Watcher interruption and no final full results tar**: the original watcher
  was killed mid-download at ~16:54Z after `RUN_DONE`; no full results tar
  containing checkpoints was transferred. The 30 non-checkpoint files came
  from the remote small tar (`parallel_gdn_residual_screen_small.tar.gz`,
  51,043 B, SHA-256
  `11b833cdf1919d399c0b1584e3949e5df483d2980f7454ee37ae7e8e982af62c`),
  and all three final `model.pt` files were downloaded individually and
  SHA-256-verified. The reconstructed manifest therefore has
  `tar_path=""`, `tar_bytes=0`, `tar_sha256=null` and a `recovery_note`.
  Local artifact tree was retained (not deleted) after archive; its
  1.59 GB is the only local copy of the three final checkpoints and is now
  also backed up on the Storage Box.
- Known lium behavior: the `lium rm` invocation at `17:55:15Z` printed
  `Removed 1 pod(s): brave-matrix-2c` then raised a CLI traceback with rc=1;
  exact pod absence was verified by `lium ps --json` rc=0 at `17:55:19Z`
  (`pod_removed_verified=true`) and by the fresh read-only snapshot
  `lium_ps_parallel_gdn_final.json` (3 other running pods, no
  `atomzero-parallelgdn` identity). No active pod was touched during
  finalization.
- `watch_done.pod_ps` is a truncated 2,103-char `lium ps --json` output with
  no target identity. `watch.log` (UTF-8, 171 lines including recovery
  lines) and `watch_stdout.log` (ASCII-safe, 162 lines ending at interrupted
  `RUN_DONE`) plus 0 B stderr; the recovered process appended its events to
  `watch.log` and recover stdout is separate UTF-16LE.
- Actual pod spend cap was `$3.60` (launch log `cap=3.6`, pod info
  `spend_cap_usd=3.6`) versus the frozen config ceiling `$4.00`; `lium up`
  printed `Budget $4.00 at $0.30/h ≈ 13.3h`, TTL was the frozen 12 h and
  actual usage was ~3.9 h (~$1.18), below both. This lower safety cap is not
  a gate input and did not affect training, evaluation or the gate.
- Raw `run.json` files carry `final_train_val_loss: null`; the gate metric is
  the literal `eval.json` `loss` key, verified equal to `run.json`'s
  `eval_loss` for all three arms.
- `archive_to_storage.py` compares only remote byte size before deciding to
  upload; same-size changed files are skipped. Finalization verified every
  remote file by SHA-256 (not size only); any same-size stale files detected
  were removed from our own archive root and re-uploaded (see archive note).
  Other archive date/folders were not modified.

## 8. Next action

Retain the confirmed Modern+Muon 8L/768/12H/ff2048 63,027,047 control; do not
launch the pre-frozen Phase B Parallel-GDN confirmation pods (`r192` or
`r256`); do not tune or rerun Parallel-GDN on seed 20270212. This NO-GO
result and its receipt are integrated locally into `agent/dev` (no
push/publication); the frozen package remains on branch
`research/parallel-gdn-residual` / worktree `parallel_gdn_residual_wt`
(untouched). The valid NO-GO is recorded with full evidence and hashes, and
the local artifact tree and checkpoints are archived on the Storage Box.
