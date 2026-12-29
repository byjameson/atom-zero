# Muon Update-Geometry Calibration Screen - Results

Date: 2026-12-29. Status: **SCREEN COMPLETE - NO-GO (`muon_geometry`)**.

This is a **single-seed pre-registered screen only**: it is not a confirmation,
release, capability, ASI/RSI or Terminal-Bench claim. On seed `20270131`, none
of the three Muon update-geometry candidates met the frozen -0.01 nats
held-out NLL improvement threshold versus the confirmed Modern+Muon control.
No candidate was selected; the pre-frozen Phase B confirmation configs were
**not launched**; no frozen-eval tuning, candidate dropping or seed selection
was done. The confirmed Modern+Muon recipe (Muon lr 0.02, wd 0.1) is retained.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/muon-geometry-screen`, package commit `f5c998ed`
  (base commit `93e12a83796cc7fbd0a6e9234607b4d1792193e4`). The package was
  frozen before any GPU training; all pre-launch evidence was local CPU tests,
  CPU parameter/config/optimizer checks, bundle build/verify/preflight and
  `py_compile`. Branch publishing remains local-only; no push, no merge.
- Frozen screen config `research/muon_geometry_screen_config.json`: SHA-256
  LF/raw `8379fb2be57506d21fa723e9b45df2d58e057c4f04267a5a42af38c0ff6cf81e`,
  canonical JSON SHA-256
  `79ad4e0faea1f65d7db503e14d01613b7653263fcdfd532a16917d451a082f5a`.
  Frozen source manifest SHA-256 (canonical JSON of the 10 pinned source files
  and four identical arm file lists at base commit `93e12a83`):
  `a4412d5711e065cf573aa33738be7c755fb9c1bd57c8148eaae934db3d7ab3bb`.
- Frozen bundle tar `muon_geometry_bundle.tar`: 384,966 B, SHA-256
  `3e3b877f8fd008cd16ae015a5c35885f27340ac550ad1b8f508bfac9a471ef19`;
  `pins.json`: 62 pinned files + `pins.json` itself, SHA-256
  `a6dcd718b4d900e977e099ab532822b1705b6af40d765c1a9550724f1a6ed47c`.
- Frozen Phase B confirmation configs were prepared before seeing any screen
  result, all on paired seeds `20270201`, `20270202`, `20270203`:
  `muon_geometry_confirm_lr001_config.json` (LF
  `49bf54a8122ab071da67686e4824163c87f969351432b6d89789a856b5f4f9cc`,
  canonical
  `5f1b87cbfddc78523a42e436006073f56eebe946cd21c1f25e603f0c11c6161a`),
  `muon_geometry_confirm_lr004_config.json` (LF
  `a64b02fdd9b3b5bbb423fc6fa76de490d8a77d1fd8cce9c939745b51d8f0bdfa`,
  canonical
  `f1286bb06a034899cc83386c3b7d2c7fffe3b2042ffe2d1ff099ecbf635d1f95`),
  `muon_geometry_confirm_wd0_config.json` (LF
  `56d60bfb794021226574d4ed779ec247609577db7ee248a064d3578a09baa795`,
  canonical
  `7e3f8c3b3d73ece2cb27dc58f9f5c34849fea79bee34ee828179ba8ffdd45728`),
  and umbrella index `muon_geometry_config.json` (LF
  `723d8b3ef01a9d177d3effa2300c842ff53993e17ccd3ab0166a7502720127f8`,
  canonical
  `192350c9620dd9910d835abbb8ecec464abbc4088cea88c92dfc0c755af1f103`).
  Only the screen winner's confirmation config was permitted to launch;
  screen NO-GO launches none.
- Seed shift was frozen in advance: the requested seeds `20270127-20270130`
  collided with one bounded descriptive range-string reference to `20270129`
  in the GDN structural package, so the pre-registered fallback block
  `20270131-20270203` was selected (`20270131` screen; `20270201-20270203`
  confirmation).
- Frozen recipe: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  400,031,744 tokens; AdamW fallback lr 0.0006, betas (0.9, 0.95), wd 0.1,
  Muon base lr per arm, cosine schedule, warmup 16, causal SDPA, no gradient
  checkpointing, log_every 20, val_every 100 (16-window trainer validation),
  save_every 500. Gate metric: fixed 64-window `research/eval_pretrain.py`
  held-out NLL over the last 64 windows of the shared 1 GB corpus shard
  (`tokens.bin` prefix SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  1,000,000,000 B / 500,000,000 uint16 tokens; tokenizer
  `data/chat_en_bpe8k.json`, seq 512, device cuda).
- Screen gate (fail-closed): PASS iff all 4 runs are VALID and a candidate's
  `delta = eval_loss(candidate) - eval_loss(control)` is <= -0.01 nats (float
  tolerance 1e-12 only for the exact boundary). If multiple candidates pass,
  lowest eval loss wins, with a practical tie-break within 0.005 nats in
  frozen priority `lr001 > lr004 > wd0`. If none passes, verdict is NO-GO, no
  candidate is selected, no Phase B pod is launched, and the confirmed
  Modern+Muon control is retained. Missing/extra/corrupt/tampered/pin- or
  optimizer-mismatched data is NO-DATA and never selects.

## 2. Screen design

All four arms use the identical confirmed Modern+Muon architecture
(`--modern-block`: RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
attention; 8 layers, dim 768, 12 heads, `ff=2048`, `max_seq=512`,
63,027,047 params = -362,137 / -0.571291% vs dense reference 63,389,184,
well inside the 1.0% capacity tolerance). This is a config-only optimizer
calibration on the pinned mainline source closure; one Muon CLI flag differs
per candidate and no model code changed.

| Arm | Muon flags | `muon_lr` | `muon_wd` | Expected params |
| --- | --- | ---: | ---: | ---: |
| `modern_muon_control` | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 0.02 | 0.1 | 63,027,047 |
| `modern_muon_lr001` | same, `--muon-lr 0.01` | 0.01 | 0.1 | 63,027,047 |
| `modern_muon_lr004` | same, `--muon-lr 0.04` | 0.04 | 0.1 | 63,027,047 |
| `modern_muon_wd0` | same, `--muon-wd 0.0` | 0.02 | 0.0 | 63,027,047 |

Four runs on one seed `20270131`, sequential on one RTX 4090 pod in fixed
order: control, lr001, lr004, wd0. Optimizer metadata validated fail-closed
from checkpoints: `optimizer_name="muon"`, Nesterov on, AdamW fallback base lr
0.0006, betas (0.9, 0.95), wd 0.1, warmup 16, cosine schedule.

## 3. Execution provenance

- Frozen bundle tar extracted on the pod to `/workspace/muongeometry`;
  `check_env`: `ok=true`, 62/62 pins, CUDA RTX 4090, torch 2.12.0+cu130,
  tokenizers 0.23.3, Python 3.12.3. `check_env` validated all four phase
  configs and the umbrella hash. Launch verified local/remote bundle SHA-256
  equality and extraction success.
- Lium RTX 4090 pod `atomzero-muongeometry`, id
  `c3d98c3f-19cc-413d-947b-5de7b1784769`, huid `swift-raven-8d`, ip
  `85.247.15.144`, port 40100, $0.30/h, workspace `/workspace/muongeometry`.
  The frozen pod plan was 1x RTX 4090, TTL 10 h, spend cap $3.50; the pod
  info recorded `spend_cap_usd=3.0`, and the pod ran ~5.9 h before removal.
- Pod runner PID 1253 started at 03:31:11Z; pins check OK (62 files, frozen
  config SHA); all four arms passed compile + trainer/eval `--help` preflight.
  Shared corpus shard downloaded 03:31:24-03:31:45Z and verified (1,000,000,000
  B, 500,000,000 tokens, vocab range 2..8191, out_of_vocab 0, SHA-256
  `ee24177e...e428e`). Runs trained sequentially: control 03:31:45-04:14:29Z
  (eval 04:14:33Z), lr001 04:14:33-04:57:17Z (eval 04:57:20Z), lr004
  04:57:20-05:40:05Z (eval 05:40:09Z), wd0 05:40:09-06:22:54Z (eval 06:22:57Z);
  `ALL RUNS COMPLETE` at 06:22:57Z.
- Local watcher started 03:32:19Z, logged two progress polls, and after a host
  reboot resumed from the pod at 09:23:41Z. It observed `state=done` with all
  four runs complete, downloaded the results tar at 09:23:50Z (61,521 B, 37
  files extracted, 416,062 B), removed the pod (`lium rm` printed
  `Removed 1 pod(s): swift-raven-8d` but exited rc=1 with a CLI traceback;
  exact pod absence was then verified via `lium ps --json` at 09:23:59Z,
  `pod_removed_verified=true`), ran the aggregate at 09:23:59Z
  (`aggregate_rc=0`) and wrote `muon_geometry_screen_watch_done.json`.
- Final checkpoints (`ckpt/model*.pt`) were checked remotely before download
  and excluded from the transferred archive by frozen watcher policy; run/eval
  JSONs, train logs, metrics and provenance files are included.

## 4. Results (single seed `20270131`, held-out NLL nats)

| Arm | Muon lr / wd | Eval NLL | Delta nats | Delta bpb | Params | Wall (s) | tok/s | Peak mem (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `modern_muon_control` | 0.02 / 0.1 | 2.9476112202 | 0.0000000000 | 0.0000000000 | 63,027,047 | 2562.5 | 156,109.9 | 9,118 |
| `modern_muon_lr001` | 0.01 / 0.1 | 2.9432434477 | -0.0043677725 | -0.0016372733 | 63,027,047 | 2563.8 | 156,030.8 | 9,118 |
| `modern_muon_lr004` | 0.04 / 0.1 | 2.9717320465 | +0.0241208263 | +0.0090417679 | 63,027,047 | 2564.7 | 155,976.0 | 9,118 |
| `modern_muon_wd0` | 0.02 / 0.0 | 2.9878311083 | +0.0402198881 | +0.0150765520 | 63,027,047 | 2564.7 | 155,976.0 | 9,118 |

All 4 runs VALID (4/4), `integrity_ok=true`, `problems=[]`, config validation
`ok=true` (LF/canonical config hashes and source manifest hash match),
capacity match true, no extra/missing artifacts. Every run's actual params
equal the exact expected 63,027,047; every run's recorded optimizer metadata
matches its arm (`lr001` 0.01/0.1, `lr004` 0.04/0.1, `wd0` 0.02/0.0,
control 0.02/0.1; all Muon, momentum 0.95, NS steps 5, Nesterov true, scale
standard). PPL: control 19.0604, lr001 18.9773, lr004 19.5257, wd0 19.8426.
Wall/tok/s are descriptive only (not gate inputs; wd0 and lr004 happened to
record the same 2564.7 s wall and 155,976.0 tok/s). Peak training memory was
9,118 MiB on every run; eval peak memory was 1,263.3 / 1,272.8 / 1,098.1 /
1,245.2 MiB. Peak RSS was 2,436.98-2,438.20 MB.

## 5. Aggregate and gate outcome

- Gate conditions: `all_4_runs_valid=true`, `config_valid=true`,
  `lr001_passed=false`, `lr004_passed=false`, `wd0_passed=false`,
  `candidate_selected=false`; `passing_candidates=[]`,
  `selected_candidate=null`, `selected_arm=null`,
  `tie_break_applied=false`, `gate_pass=false`.
- Candidate deltas vs control (`threshold = -0.01` nats):
  - `lr001`: **-0.0043677725 nats** (delta bpb -0.0016372733) - directionally
    better but does **not** reach the frozen -0.01 nats threshold
    (`passed=false`).
  - `lr004`: **+0.0241208263 nats** (delta bpb +0.0090417679) - worse.
  - `wd0`: **+0.0402198881 nats** (delta bpb +0.0150765520) - worse.
- Absolute spread across candidate eval losses: 0.0445876606 nats. Verdict:
  **NO-GO**; `selection_reason`: no candidate reached the -0.01 nats screen
  threshold versus control (lr001, lr004, wd0 all failed).
- Independent local recomputation from the downloaded `eval.json` files
  reproduced all losses, deltas, params and pass booleans exactly. A standalone
  aggregate rerun to `muon_geometry_screen_verify.json` exited 0 and differs
  from the original summary only in `generated_utc` (09:23:59Z vs 09:28:11Z);
  `overall`, `aggregate`, `integrity_ok` and `problems` are identical.
- Because the verdict is NO-GO, **none of the pre-frozen Phase B confirmation
  configs was launched**: no `confirmation_lr001`, `confirmation_lr004` or
  `confirmation_wd0` pod, artifacts, summary or watcher run exists. Seeds
  `20270201-20270203` remain unused.

## 6. Interpretation and scope

- The single seed screen did not produce a promotable Muon geometry change.
  `lr001` (Muon lr 0.01, wd 0.1) improved control by -0.0043677725 nats
  (-0.148% relative) and -0.001637 nats/bpb, but this is less than half the
  pre-registered -0.01 nats bar. Under the frozen rule it is a failed
  candidate, not a "near win"; no tuning, threshold relaxation, candidate
  swapping or seed selection was performed.
- Both `lr004` (2x base Muon lr) and `wd0` (weight decay removed) were worse
  than the confirmed control by +0.0241 and +0.0402 nats respectively
  (+0.82% and +1.36% relative). Taken with lr001, the screen gives no support
  for moving off the confirmed Modern+Muon recipe of Muon lr 0.02, momentum
  0.95, NS steps 5, wd 0.1, scale standard on this 63M Modern backbone.
- Retain the confirmed Modern+Muon baseline. This screen makes no
  confirmation, release, capability, ASI/RSI or Terminal-Bench claim; it does
  not test other architectures/optimizers, and seq 512 does not support
  long-context claims. Failed candidate results and all exact counts/hashes
  are kept as recorded.

## 7. Artifacts, archive and verification

- Local downloaded artifacts `muon_geometry_screen_artifacts/`: 37 files,
  416,062 B. Manifest verification: 37/37 files match recorded byte size and
  SHA-256 exactly, no extra or missing files; results tar
  `muon_geometry_screen_results.tar.gz` 61,521 B SHA-256
  `8103f9db05062213ff23e23adf5dfcddb1f7e6231dbbd1651f2cbbf43bc9f6b9`
  matches the manifest and its 37 members match all local artifact hashes.
- Summary `muon_geometry_screen_summary.json`: 75,049 B, SHA-256
  `d4f6f80ec2c04d6ef5f547050c5abebc486685ccae929433bae6a3d7f28cc972`.
  Verify rerun `muon_geometry_screen_verify.json`: 75,049 B, SHA-256
  `e2e9a8841398219d8d9d07c633baf1510114830e400be232482c49af2774af74`;
  verify log `muon_geometry_screen_verify.log`: 5,714 B, SHA-256
  `6afcf0349671647ba15429f6f1832677ec5304f103634b6e4425d7e5a65c54d7`.
- Provenance files: manifest `muon_geometry_screen_artifacts_manifest.json`
  8,602 B SHA-256
  `ba64b9c4e6c873480c0081f04c5fb4fcf0c722d8960e282b97446b4cfc81137a`;
  watch done `muon_geometry_screen_watch_done.json` 11,015 B SHA-256
  `c7930117801309a5b282dc7264da36a807e778f9ee406528378f32f69e78e8f0`;
  watch log `muon_geometry_screen_watch.log` 2,834 B SHA-256
  `36d6fd15ee266dcfbeeca0cb57fec709b361feb11b23acc40c5a6e2c9bbc0398`;
  aggregate log `muon_geometry_screen_aggregate.log` 2,859 B SHA-256
  `aa4d51daa343ddc5d17db7e1ee4bca5f6cbbbb5cf89997d8d2bafc4d3e30a06c`;
  pod info `lium_muon_geometry_screen.json` 2,027 B SHA-256
  `e6361672d2597a79bff8899e9e47fa50ac2179c226d5c08ccdbbd59d8610e746`;
  launch log `run_muon_geometry_screen_launch.log` 46,704 B SHA-256
  `667f9ab10842dae57d2d53dad0669315775a58d7c181f275a6b3c7859e0ca9f2`.
- Storage Box archived to `/atomzero-archive/2026-12-29/muon_geometry_screen/`:
  `artifacts/` (37 files, 416,062 B) and `result_meta/` (22 files,
  404,658 B), total 59 files, 820,720 B. Archive log
  `%TEMP%\opencode\archive_muon_geometry_2026-12-29.log` (`ARCHIVE_RC=0`,
  `ok=true` for both paths); recursive remote verification log
  `%TEMP%\opencode\archive_muon_geometry_2026-12-29_verify.log`: missing `[]`,
  extra `[]`, size mismatches `[]`, SHA-256 mismatches `[]`. Local copies were
  kept (no `--delete-local`).

### Archive receipt (also saved as `%TEMP%\opencode\receipt_muon_geometry.md`)

## Muon update-geometry screen archive (2026-12-29)

- Remote root: `/atomzero-archive/2026-12-29/muon_geometry_screen`
- `artifacts` -> 37 files, 416,062 bytes (downloaded artifacts: config/pins/status, runner log, corpus meta, pod summary, and 4 run dirs with run/eval JSONs, train logs, train/eval console logs, resume metadata, train_log.jsonl; checkpoints excluded by frozen watcher policy).
- `result_meta` -> 22 files, 404,658 bytes: results doc, prereg, all 5 configs + config hash record, summary, independent verify JSON/log, artifacts manifest, watch done/log/stdout/stderr/pre-reboot, aggregate log, pod info JSON, launch log, counts/bytes summary, and this receipt.
- Tool/log: `research/archive_to_storage.py` via `%TEMP%\opencode\archive_muon_geometry_2026-12-29.log` (`ARCHIVE_RC=0`, `ok=true` for both paths, ok timestamp `2026-12-29T09:33:34Z`); recursive remote verification log `%TEMP%\opencode\archive_muon_geometry_2026-12-29_verify.log`: 59/59 files, 820,720 bytes, missing `[]`, extra `[]`, size mismatches `[]`, SHA-256 mismatches `[]`; local copies retained.
- Summary: `muon_geometry_screen_summary.json` 75,049 B SHA-256 `d4f6f80ec2c04d6ef5f547050c5abebc486685ccae929433bae6a3d7f28cc972`.
- Verdict: **NO-GO** (`integrity_ok=true`, 4/4 runs valid, `gate_pass=false`, selected none; lr001 -0.0043677725 nats failed frozen -0.01 gate, lr004 +0.0241208263, wd0 +0.0402198881; confirmation configs pre-frozen but NOT launched; retain confirmed Modern+Muon lr0.02/wd0.1).
- Pod `atomzero-muongeometry` (`swift-raven-8d`) ran ~5.9 h, was destroyed by the watcher after successful download, and exact absence was verified (`pod_removed_verified=true`); no pod left running.
