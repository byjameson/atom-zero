# Gated DeltaNet Structural Redesign Screen - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - NO-GO (no candidate selected)**.

This is a **pre-registered single-seed structural screen only**: it is not a
release, capability, ASI/RSI or Terminal-Bench claim. Neither structural
variant reached the frozen -0.01 nats screen threshold versus the
`deltanet75_muon_control`, so no candidate is selected, the screen is **NO-GO**,
and neither pre-frozen paired confirmation config was launched. No per-arm
tuning, reruns or seed changes were done.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/gdn-structural-screen`, freeze commit `deb8c1eb`
  (base commit `93e12a83796cc7fbd0a6e9234607b4d1792193e4`); worktree
  `gdn_structural_wt`; full protocol in
  [`GDN_STRUCTURAL_SCREEN_PREREG.md`](GDN_STRUCTURAL_SCREEN_PREREG.md).
- Frozen configs and hashes (all re-verified from branch files against the
  schema pins and this run's artifacts):

  | File | LF SHA-256 | Canonical JSON SHA-256 |
  | --- | --- | --- |
  | `gdn_structural_screen_config.json` | `ff12a07b1eec2b10ea9cce028af37b0475f6ca764c75395c87e221460c51854e` | `ab315ea6031f856f6a0bc3d00315f0343b0f5e8ae15ceee3b10c2f5fc7fecbf0` |
  | `gdn_structural_confirm_deltanet50_config.json` | `6cd434811008469fbadbf4a56e0c1ebec1004191ac24d3e5630ff8d7fb1d8ade` | `c904bb186a6028feb539024cf09364bcaf021607deb83a96f42130b8db539876` |
  | `gdn_structural_confirm_earlyfull_config.json` | `da3c39e8400f742708202b704afe2131d2bdc8b5913d792563c6774e00a3c123` | `9ae26f3519b64bb6a79cef03c0247b5073dc45cb24d878bf3e76a89e0e095df0` |
  | `gdn_structural_config.json` (umbrella) | `03f9366232509226e0baa3f7792799998f9b5850d7f11e1bf97fa8ca0b78aae0` | `0b142a7658544211a2fe24afe6cb684937b28d7bc5b5b7571ce7d40f37e3dbf5` |

- Source manifest SHA-256 `c3bf08f04b026a32d39b19c16c26daac51fffb0c620332932ec7fbd2b9c65e0a`
  (10 arm source files at base `93e12a83`); frozen bundle tar 330,404 B,
  SHA-256 `86128f975749c3870bd3a5961e54672bc2462a85e79881e1b99d7abd510ea62f`,
  43/43 pins.
- Seed shift (frozen before launch): requested screen seed 20270119 collided
  with a depth-width test fixture (`depth_width_wt/tests/test_depth_width_screen.py`
  `_s20270119`), so the frozen fallback block was used: screen seed
  **20270123**; pre-frozen confirmation seeds **20270124, 20270125, 20270126**
  (same slate in both confirmation configs).
- Screen design: three Gated DeltaNet hybrid + **Muon** arms at 63M scale on
  one seed (20270123), shared frozen recipe/eval, **no modern block**, no TTT,
  no speedrun flags; schedule order `L` = linear GDN, `F` = full attention:

  | Arm | Schedule | `ff` | Expected params | Delta vs dense 63,389,184 | Muon flags |
  | --- | --- | ---: | ---: | ---: | --- |
  | `deltanet75_muon_control` | `L,L,L,F,L,L,L,F` (`LLLFLLLF`) | 2771 | 63,388,840 | -344 (-0.000543%) | `--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` |
  | `deltanet50_muon` | `L,F,L,F,L,F,L,F` (`LFLFLFLF`) | 2871 | 63,384,856 | -4,328 (-0.006828%) | same Muon flags; `--linear-attn-ratio 0.50` |
  | `deltanet75_earlyfull_muon` | `F,L,L,L,F,L,L,L` (`FLLLFLLL`) | 2771 | 63,388,840 | -344 (-0.000543%) | same Muon flags; explicit `--hybrid-layers F,L,L,L,F,L,L,L` |

  All arms use chunk GDN impl (`--linear-attn-impl chunk --linear-attn-chunk-size 64`,
  conv kernel 4), 8 layers, dim 768, 12 heads; capacity match requires exact
  frozen param counts and <= 0.5% deviation from dense 63,389,184.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW lr 6e-4 + Muon base lr 0.02, cosine warmup 16,
  `--causal-sdpa --no-checkpoint`; one contiguous 1 GB corpus-v6 shard
  (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`);
  gate metric = fixed 64-window `research/eval_pretrain.py` held-out NLL
  (seq 512, `data/chat_en_bpe8k.json`, cuda).
- Screen gate (fail-closed): all 3 runs VALID; each candidate passes iff
  `delta = eval_loss(candidate) - eval_loss(control) <= -0.01` nats
  (1e-12 float tolerance). If both pass, lower eval loss wins, with a frozen
  practical tie-break at `|loss diff| <= 0.005` nats favoring `deltanet50`.
  If neither passes -> **NO-GO**, no candidate selected, no confirmation pod
  launched; retain confirmed `deltanet75+Muon`.
- Phase B confirmation configs (`confirm_deltanet50`, `confirm_earlyfull`,
  6 paired runs each on seeds 20270124-20270126) were pre-frozen before the
  screen; only the screen winner's config was permitted to launch.

## 2. Execution provenance

- Lium RTX 4090 pod `atomzero-gdnstructural`, huid `brave-wolf-41`, id
  `0a69c490-05bd-4d24-834b-8f41c5d9159c`, ip `82.66.156.220`, port 20020,
  $0.26/h, spend cap $2.60, TTL 10h, workspace `/workspace/gdnstructural`,
  created 2026-12-29T01:20:18Z.
- Pod `check_env`: `ok=true`, 43/43 pins, Python 3.12.3, torch 2.12.0+cu130,
  tokenizers 0.23.3, numpy 2.5.4, NVIDIA GeForce RTX 4090 (1 device), errors
  `[]`; bundle tar SHA verified after scp, extracted cleanly; runner preflight
  compile + `--help` passed for all 3 arms; shard downloaded and verified
  (sha/bytes/token range) at 01:21:18Z.
- Runner started 01:20:54Z; all 3 runs sequential on the pod:
  `deltanet75_muon_control_s20270123` 01:21:18Z-02:44:27Z,
  `deltanet50_muon_s20270123` 02:44:27Z-03:50:42Z,
  `deltanet75_earlyfull_muon_s20270123` 03:50:42Z-05:13:01Z; runner reached
  `state=done` with all 3 runs complete at 05:13:01Z.
- Watcher first ran 01:21:59Z-03:32:41Z (pre-reboot log), was interrupted by a
  local host reboot while run 2 was training, and restarted at 09:23:41Z. It
  observed `state=done`, downloaded the results at 09:23:47Z (tar 50,155 B;
  30 files, 318,353 B extracted), verified all expected files/checkpoints and
  local schema, removed the pod at 09:23:53Z, verified exact pod absence via
  `lium ps --json` at 09:23:57Z, ran the aggregate (`aggregate_rc=0`), and
  wrote `gdn_structural_screen_watch_done.json` at 09:23:57Z. Note: the
  `lium rm --name-only brave-wolf-41 -y` invocation printed `Removed 1 pod(s):
  brave-wolf-41` but exited rc=1 after a lium traceback; the subsequent
  `lium ps --json` confirmed the pod absent (`pod_removed_verified=true`), and
  the watcher reported no remaining active screen pod. No confirmation pod
  was launched.
- Final checkpoints (`artifacts/*/*/ckpt/model*.pt`) were verified remotely
  before download and excluded from the transferred archive by frozen watcher
  policy; local artifacts contain `run.json`, `eval.json`, train/eval console
  logs, `ckpt/train_log.jsonl`, resume/spent metadata, `pod_summary.json`,
  `runner.log`, `corpus_meta.json`, `status_screen.json`, pod `pins.json`,
  `research/` configs, `driver_screen.pid` and `runner_screen.out`.

## 3. Results (single seed 20270123, held-out NLL nats)

| Arm | Params | Eval NLL | Delta vs control (nats) | Delta bpb | PPL | Wall (s) | tok/s | Peak mem (MiB) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `deltanet75_muon_control` | 63,388,840 | 2.9861469828 | 0.0000000000 (ref) | 0.0000000000 | 19.8092 | 4983.0 | 80,279.3 | 14,263 | VALID |
| `deltanet50_muon` | 63,384,856 | 2.9974692613 | +0.0113222785 | +0.0042441919 | 20.0348 | 3970.7 | 100,745.9 | 11,389 | VALID |
| `deltanet75_earlyfull_muon` | 63,388,840 | 2.9988745898 | +0.0127276070 | +0.0047709837 | 20.0629 | 4934.4 | 81,070.0 | 13,801 | VALID |

- All 3 runs VALID with empty `problems`; `integrity_ok=true`; config
  validation true (LF/canonical/source-manifest hashes match); capacity match
  true for all arms (actual params equal frozen exact counts, max deviation
  0.006828% << 0.5%); dense baseline 63,389,184. All 3 schedules, `ff`, Muon
  flags (Nesterov default on), no-modern-block/TTT/speedrun configs, corpus
  pins, eval command pins and checkpoint metadata match the frozen config.
- Exact losses: control `2.9861469827592373`, `deltanet50_muon`
  `2.997469261288643`, `deltanet75_earlyfull_muon` `2.9988745898008347`.
  Exact deltas vs control: `deltanet50` `+0.011322278529405594` nats
  (`+0.004244191856383583` bpb); `earlyfull` `+0.012727607041597366` nats
  (`+0.004770983686446684` bpb). Absolute candidate difference
  `0.0014053285121917725` nats (inside the 0.005 tie band, but the tie-break
  was not invoked because neither candidate passed).
- Throughput/memory context (descriptive only, single seed, not gate inputs):
  `deltanet50_muon` reached 100,745.9 tok/s vs control 80,279.3 tok/s
  (1.255x, ~25.5% higher tok/s; wall 3,970.7 s vs 4,983.0 s, ratio 0.797;
  peak memory 11,389 vs 14,263 MiB, ratio 0.798), but was +0.011322 nats
  worse in held-out NLL. `deltanet75_earlyfull_muon` was ~1.0% higher tok/s
  (81,070.0 vs 80,279.3), 4,934.4 s wall, 13,801 MiB peak, and +0.012728
  nats worse.

## 4. Aggregate and gate outcome

- Independent recomputation from the downloaded `eval.json` files matches the
  aggregate summary exactly; rerunning `research/gdn_structural_aggregate.py`
  (`--phase screen`) exits 0 and reproduces the summary identically except
  `generated_utc`. Manifest check: 30/30 files present with exact sizes and
  SHA-256, no missing or extra files; tar content matches the manifest
  exactly; 3/3 expected runs present; `problems=[]`.
- Overall conditions: `config_valid=true`, `all_3_runs_valid=true`,
  `deltanet50_passed=false`, `earlyfull_passed=false`,
  `candidate_selected=false`, `gate_pass=false`, `verdict=NO-GO`,
  `selected_candidate=null`, `selected_arm=null`,
  `tie_break_applied=false`; selection reason: "neither deltanet50 nor
  earlyfull reached the -0.01 nats screen threshold versus control".
- Candidate thresholds: `deltanet50_muon` delta `+0.0113222785` nats is above
  `-0.01` (`passed=false`); `deltanet75_earlyfull_muon` delta
  `+0.0127276070` nats is above `-0.01` (`passed=false`).
- Per the pre-registered rule, **NO-GO means no Phase B confirmation launch**.
  The pre-frozen `gdn_structural_confirm_deltanet50_config.json` and
  `gdn_structural_confirm_earlyfull_config.json` were not launched; no
  confirmation pod, artifacts, summary or watch-done files exist locally, and
  no confirmation result is claimed.

## 5. What this does and does not claim

- It closes the pre-registered structural-redesign screen as **NO-GO**:
  neither `deltanet50` (1:1 schedule, four linear + four full layers) nor
  `earlyfull` (full attention at layers 0 and 4) came close to the -0.01 nats
  improvement bar; both were worse than the `deltanet75_muon_control` by
  +0.0113 and +0.0127 nats respectively. The ~25% tok/s speedup and lower
  memory of `deltanet50` are descriptive context only and do not offset the
  quality regression under the frozen equal-token NLL gate.
- Retain the confirmed `deltanet75+Muon` stack. For context only (not part of
  this screen's gate, different seed block/round, from the existing
  `deltanet_muon_conf_wt/docs/DELTANET_MUON_CONFIRMATION_RESULTS.md`):
  the 3-seed confirmation on seeds 20261230-20261232 passed with mean delta
  -0.1784858555 nats vs the `deltanet` AdamW baseline and candidate mean
  held-out loss 2.9803868867; this screen's control is the single-seed
  (20270123) run at 2.9861469828, and all screen comparisons are only against
  that matched-seed control.
- It does not test any confirmation seeds (20270124-20270126) and makes no
  confirmation, promotion, release, capability, ASI/RSI or Terminal-Bench
  claim. No frozen-eval tuning, per-arm tuning, reruns or seed selection was
  done. Long-context claims are not supported at seq 512; the 1:1 schedule
  and early-full placement long-context trade-offs remain untested.

## 6. Artifacts, archive and verification

- Local artifacts `gdn_structural_screen_artifacts/`: 30 files, 318,353 B;
  manifest `gdn_structural_screen_artifacts_manifest.json` 7,284 B SHA-256
  `073348719e7d19c1cb3145157af7338518906a5cbbcdecf0beb9a835d7a5beae`; results tar `gdn_structural_screen_results.tar.gz`
  50,155 B SHA-256 `b5b230370e461a1c519f578f129c0572010cbd588439fc2fb295e722e7172b0a`; summary
  `gdn_structural_screen_summary.json` 58,143 B SHA-256 `873485766b47c84d6e80a8d2a5b7ea6c9fc3ec19b9ee64d9d1f0cd19f3ec4001`;
  watch done 9,713 B SHA-256 `264c7f8f8be96e078f2ad7dbb053394e2ff76b9abc3c79ce2988c9ae121087e4`; aggregate log 2,391 B
  SHA-256 `c0a84cf9a469a5e6dc23f8f274d91b7b2894077c8498e70690b65b48c261e9db`; watch log 34,582 B SHA-256 `b6a63214059e0e79a70c70d342a9cb5aca6497d48e61884df17f47ae528b8a34`.
- Independent aggregate rerun `gdn_structural_screen_summary_verify.json`
  58,143 B SHA-256 `254ac0f6bcb2094701e24b8a88b55133ee728c8eab61881b246f2305c735e242` (differs from original summary only in
  `generated_utc`; rc 0); rerun log 2,410 B SHA-256 `6e16da6015425efd8e1fddd0043ecaa904e20b1877865ee68c663afd500aad2e`.
  Package tests `tests/test_gdn_structural_screen.py`: 39 passed locally.
- Storage Box archive: `/atomzero-archive/2026-12-29/gdn_structural_screen/`
  with `artifacts/` and `result_meta/`. Receipt:

## Gated DeltaNet structural screen archive (2026-12-29 09:34 UTC)

- Remote root: `/atomzero-archive/2026-12-29/gdn_structural_screen`
- `artifacts` -> `/atomzero-archive/2026-12-29/gdn_structural_screen/artifacts`
  - 30 files, 318,353 bytes: downloaded screen artifacts tree (3 runs'
    `run.json`/`eval.json`, train/eval console logs, `ckpt/train_log.jsonl`,
    `pod_summary.json`, `runner.log`, `research/` screen + umbrella configs,
    `pins.json`, `driver_screen.pid`, `runner_screen.out`,
    `status_screen.json`; final checkpoints excluded by frozen watcher policy).
- `result_meta` -> `/atomzero-archive/2026-12-29/gdn_structural_screen/result_meta`
  - 22 files, 489,957 bytes: `GDN_STRUCTURAL_SCREEN_PREREG.md`,
    `GDN_STRUCTURAL_SCREEN_RESULTS.md`, `receipt_gdn_structural.md`,
    `gdn_structural_screen_summary.json` (58,143 B, SHA-256
    `873485766b47c84d6e80a8d2a5b7ea6c9fc3ec19b9ee64d9d1f0cd19f3ec4001`), screen + both pre-frozen confirmation configs + umbrella
    config, `gdn_structural_screen_artifacts_manifest.json` (7,284 B,
    SHA-256 `073348719e7d19c1cb3145157af7338518906a5cbbcdecf0beb9a835d7a5beae`), `gdn_structural_screen_watch_done.json`,
    watch log/stdout/stderr/pre-reboot log, aggregate log,
    `gdn_structural_screen_results.tar.gz` (50,155 B, SHA-256
    `b5b230370e461a1c519f578f129c0572010cbd588439fc2fb295e722e7172b0a`), pod info (`lium_gdn_structural_screen.json`), launch log,
    independent aggregate rerun summary/log + independent verification JSON,
    and `gdn_structural_screen_counts_bytes.json`.
- Tool: `research/archive_to_storage.py` (`ok: true`, verified per-file remote
  byte sizes); log `...\opencode\archive_gdn_structural_2026-12-29.log`
  (`ok: true` at 2026-12-29T09:34:13Z for the base pass; later entries in the same log
  re-verify this results doc, receipt and counts summary). Local copies kept at
  `...\opencode\gdn_structural_screen_artifacts` and
  `...\opencode\gdn_structural_archive_2026-12-29`.
- Result: **NO-GO** (`integrity_ok=true`, 3/3 runs VALID, `verdict=NO-GO`,
  `gate_pass=false`, selected none). Single seed 20270123, 400,031,744 tokens
  per arm; control `deltanet75_muon_control` 2.9861469828;
  `deltanet50_muon` 2.9974692613 (+0.0113222785 nats vs control);
  `deltanet75_earlyfull_muon` 2.9988745898 (+0.0127276070 nats vs control);
  screen threshold -0.01 nats. `deltanet50` was ~25% faster in tok/s
  (100,745.9 vs 80,279.3) but worse quality; neither pre-frozen confirmation
  config was launched.
