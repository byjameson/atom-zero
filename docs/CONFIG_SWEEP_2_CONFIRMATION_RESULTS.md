# Config Sweep 2 - Logit Softcap 15 3-Seed Paired Confirmation - Results

Date: 2026-12-29. Status: **CONFIRMATION COMPLETE - PASS (`logit_softcap_15`; pre-registered paired superiority gate)**.

This is a **pre-registered 3-seed paired confirmation only**: it is not a
significance test, release, capability, ASI/RSI or Terminal-Bench claim, and it
does not support long-context claims at seq 512. On three fresh paired seeds at
matched ~63M capacity and the frozen 64-window held-out evaluation, the
config-only candidate `logit_softcap_15` (existing trainer flag
`--logit-softcap 15`, serialized `logit_softcap=15.0`, 63,027,047 params) beat
the same-seed `modern_muon_control` (63,027,047 params) on **all 3 paired
seeds** and met the frozen mean threshold: per-seed deltas
`[-0.0095563345, -0.0138872489, -0.0107187256]` nats, all strictly negative,
mean paired delta **-0.0113874363 nats** (threshold `<= -0.01 + 1e-12` nats),
mean candidate eval loss **2.9310089561** vs comparator **2.9423963924**
(-0.3870%, mean delta -0.0042686165 bpb), sample sd 0.0022415587, paired
Cohen's dz -5.0801 (descriptive). **Only the Phase A screen winner was
confirmed** (`logit_softcap_15`, selected by the frozen tie-break); no
post-hoc changes, tuning, seed dropping, reruns or threshold changes were
done. The exact frozen aggregate was re-run for parity (only `generated_utc`
differs) and an independent verification passed 304/304 checks with zero
discrepancies.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/config-sweep-2`, freeze commit
  `9cdfc270786d14234636fb18f590f6c3855db080` (`research(config-sweep-2):
  freeze config-only Modern+Muon screen/confirmation package`), base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`; source worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/config_sweep_2_wt` (clean, HEAD
  `9cdfc270`). Publishing remains local-only. The pre-registration is
  [`CONFIG_SWEEP_2_SCREEN_PREREG.md`](CONFIG_SWEEP_2_SCREEN_PREREG.md) on
  `research/config-sweep-2` @ `9cdfc270` (39,587 B, LF/raw SHA-256
  `814457c11b952edae83a21d02bcc85c63f2f5d78ebb870211d3104cda14d7330`); that
  branch is not merged into `agent/dev`, so the frozen doc is referenced at
  its branch commit.
- Frozen configs (all UTF-8 LF, raw SHA-256 = LF SHA-256; hashes re-verified
  from branch files, artifact copies and pins):

  | File | Bytes | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | ---: | --- | --- |
  | `research/config_sweep_2_confirm_logit_softcap_15_config.json` | 26,668 | `c9a3a6c1b653456dbc082bdf268a702705b09064d98349ba0a6951bd5e05cf8b` | `283bc7ee81403afaab9735ad9f60f4b39b491d6aa4fe6928770264323fb8f301` |
  | `research/config_sweep_2_config.json` (umbrella) | 15,710 | `d6326ba179b6f268feba9663b350814c25c174a844a9698d3e1f53faefbb367b` | `0116a820d48f24a3960d67a2e188429c89c308568f92135854d76fe6f5e5e735` |
  | `research/config_sweep_2_screen_config.json` (Phase A) | 40,146 | `537df1ac4ddc16c105c3b0af062bb2ae4f15c80a43b3b222e6ba6674d7e99a43` | `c850cdf7e8a472d6b436a4a52887c741a30cbd2c643329baf94716d7a7679bc3` |
  | `research/config_sweep_2_confirm_logit_softcap_30_config.json` (not launched) | 26,668 | `4df771b41a179144c01d9310c0b11cc5691888646d560debabe627efbedb04af` | `2a0337e39be61200481a6afec61c8a471899ce5230a1007a6bc1ac6277b75aac` |
  | `research/config_sweep_2_confirm_heads_8_config.json` (not launched) | 26,445 | `06060f92a74b67e896ccda46bb8b729d6d7e97a4f1f54c2a33d6ff05c32b913d` | `aae4d9e0a50208a9ed8b0f245bdd48c620c60ae05605d19f66fb6ed139ec34b0` |
  | `research/config_sweep_2_confirm_heads_16_config.json` (not launched) | 26,462 | `5f041fa212efb4995e65e6f8205e48ac65e179c419169a69664a6a901fd8b9fd` | `b24eb55f83cd374dde6eb651afed237316fed50bc51090ddf0d50a7caa5793f4` |

- Source manifest canonical SHA-256
  `3af95b1c1aedb4a580e7c057384aacab1fff296239d098e0139e05b351b0718b`
  (10 pinned source files at base `aebfc3f3`: `src/atomzero/__init__.py`,
  `transformer.py`, `lora.py`, `gated_deltanet.py`, `muon.py`,
  `ttt_memory.py`, `research/__init__.py`, `train_dense_lm.py`,
  `eval_pretrain.py`, `adapter_runtime.py`; every git blob SHA-1 and LF
  SHA-256 re-verified). This package is **config-only**: `git diff aebfc3f3 --
  <10 source files>` is empty; only harness/config/test/doc files were added.
  Frozen bundle `config_sweep_2_bundle.tar`: 443,814 B, SHA-256
  `e345f6c94a66007c808162e8be6877cfdbfb101916404a429d8bc649953641c7`
  (local = remote on the pod; `pins.json`: 75 pinned files, 61,404 B, SHA-256
  `cdb90d68c163323d78aa7f459542aaa443ba6cd8e76e42709a317a1468edf0d0`,
  verified in artifact manifest).
- Seeds: screen **20270313**; confirmation **20270314, 20270315, 20270316**
  (fresh; the frozen fail-closed seed scan found zero operational collisions
  across tracked/untracked files, git history, worktrees and temp files, so
  no shift was needed).
- Phase A screen winner: on seed 20270313, 5 arms ran; control
  `modern_muon_control` eval loss 2.94074385240674. `logit_softcap_15`
  scored 2.930622886866331 (delta -0.0101209655 nats, passed `<= -0.01`);
  `logit_softcap_30` scored 2.928209614008665 (delta -0.0125342384 nats,
  passed); `heads_8` delta -0.0025623627 and `heads_16` delta +0.0088358335
  did not pass. The two passing candidates were 0.0024132729 nats apart,
  inside the frozen 0.005-nat practical tie threshold, so the frozen priority
  `logit_softcap_15 > logit_softcap_30 > heads_8 > heads_16` selected
  **`logit_softcap_15`** (`tie_break_applied=true`). Screen summary
  `config_sweep_2_screen_summary.json` (95,688 B, SHA-256
  `421f4cea0b307271e992b4634e91f00bdfaf65aa1a180f2d265115a9a8047dbb`,
  generated 2026-12-29T16:33:48Z, `integrity_ok=true`, 5/5 runs VALID,
  verdict `CANDIDATE_SELECTED`) is the sole selection evidence. **Only the
  screen winner's pre-frozen confirmation config was launched**; the
  `logit_softcap_30`, `heads_8` and `heads_16` confirmation configs were
  never launched.
- Confirmation design: two arms x 3 fresh paired seeds = **6 sequential runs**
  on one RTX 4090 pod, frozen order comparator then candidate per seed:
  `modern_muon_control_s20270314`, `logit_softcap_15_s20270314`,
  `modern_muon_control_s20270315`, `logit_softcap_15_s20270315`,
  `modern_muon_control_s20270316`, `logit_softcap_15_s20270316`.

  | Arm | Role | Frozen `cli_args` appended to the common recipe | Heads / `logit_softcap` | Params | Delta vs control |
  | --- | --- | --- | --- | ---: | ---: |
  | `modern_muon_control` | comparator | `--modern-block --heads 12 --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 12 / 0.0 | **63,027,047** | 0 (0.0%) |
  | `logit_softcap_15` | candidate | `--modern-block --logit-softcap 15 --heads 12 --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 12 / 15.0 | **63,027,047** | 0 (0.0%) |

  `--logit-softcap 15` is the existing trainer flag applying Gemma-style
  `logits = 15 * tanh(logits / 15)` at the head in train and eval through the
  serialized config (`logit_softcap=15.0`); it adds zero parameters. **Capacity
  match (fail-closed):** both arms are exactly 63,027,047 params (0 delta,
  0.0%), equal to the CPU-verified exact count and within the frozen 0.10%
  tolerance of control baseline 63,027,047; every run's `eval.json`,
  `run.json`, checkpoint metadata and architecture config matched exactly.
- Frozen recipe/eval: 3,052 steps x batch 32 x grad_accum 8 x seq 512 =
  **400,031,744 tokens**; 8 layers, dim 768, heads 12, `ff=2048`, vocab 8192,
  max_seq 512, Modern block preset (RoPE, RMSNorm, SwiGLU, QK-norm, value
  residual, gated attention), `causal_sdpa=true`, no gradient checkpointing;
  AdamW fallback lr 6e-4, betas (0.9, 0.95), wd 0.1; Muon base lr 0.02,
  momentum 0.95, Nesterov on, NS steps 5, wd 0.1, scale standard; cosine
  warmup 16; log/val/save 20/100/500; pinned 1 GB corpus-v6 shard
  (1,000,000,000 B, 500,000,000 uint16 tokens, SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  min_id 2, max_id 8191, out_of_vocab 0); gate metric = fixed 64-window
  `research/eval_pretrain.py` held-out NLL over the last 64 chunks (seq 512,
  tokenizer `data/chat_en_bpe8k.json`, device cuda, literal `loss`, bytes
  126,114, tokens 32,768 on every run).
- Frozen gate (fail-closed): `gate_type=superiority`. Let
  `delta_s = eval_loss(logit_softcap_15, s) - eval_loss(modern_muon_control, s)`.
  **PASS** iff all 6 expected paired runs are VALID (exact schema/config/
  hashes/CLI/corpus/optimizer/params/checkpoint/eval pins; no missing, extra,
  duplicate, corrupt or tampered artifacts) AND all 3 per-seed deltas are
  strictly negative (`delta_s < 0`) AND `mean(delta_s) <= -0.01 + 1e-12` nats.
  **FAIL** iff all 6 runs are VALID and the pass rule does not hold. **NO-DATA**
  on any integrity/validation failure (never PASS/FAIL evidence). Seeds are
  never dropped; no outcome-driven reruns, tuning or threshold changes. The
  non-inferiority margin +0.01 nats is recorded as a diagnostic
  (`noninferiority_passed=true`) but is not the gate. Wall time, tok/s and peak
  memory are descriptive only and not gate inputs.

## 2. Execution provenance

- Lium RTX 4090 pod **`atomzero-config2-confirm`**, huid `gentle-hawk-e7`, id
  `ac39eab8-d78c-4813-92ce-f13b84101748`, ip `105.30.48.146`, port 20051,
  $0.25/h, workspace `/workspace/configsweep2`, created
  `2026-12-29T16:43:33.941704Z`, removal scheduled
  `2026-12-30T06:43:28Z` (14 h TTL). Pod info
  `lium_config_sweep_2_confirmation_logit_softcap_15.json` (1,742 B, SHA-256
  `cc6bf2b222ed29e33bee3db5f76772743bee61957b07e097a33a378d1c1fd2eb`)
  records `spend_cap_usd=3.50`; launch log `cap=3.5` (below the frozen $5.50
  planning ceiling; lower safety cap, not a gate input; see Warnings).
- Launch log
  `run_config_sweep_2_confirmation_logit_softcap_15_launch.log` (UTF-16LE,
  32,424 B, SHA-256
  `173044415151924da3e5a1f739f05fc876758f1e4d49d127ec2d35ac15994ecc`):
  `UP_EXIT=0`, exact pod identity above, `SSH_READY attempt=1`,
  `SCP attempt=1 rc=0`, bundle SHA-256 local = remote
  `e345f6c94a66007c808162e8be6877cfdbfb101916404a429d8bc649953641c7`,
  `EXTRACT_OK attempt=1`, tokenizers 0.23.3 installed and `START rc=0`.
  Extracted-bundle `check_env`: `ok=true`, `errors=[]`, `warnings=[]`, pins
  75/75, Python 3.12.3, torch 2.12.0+cu130, numpy 2.5.4, tokenizers 0.23.3,
  1x NVIDIA GeForce RTX 4090, `cuda_available=true`, free disk 41.72 GB,
  umbrella LF/canonical hashes match.
- Runner started `2026-12-29T16:44:52Z`
  (`pins check OK files=75 phase_key=confirmation_logit_softcap_15
  config_sha=c9a3a6c1...`); preflight compile + `--help` passed for both arms
  at 16:44:56-16:45:00Z; the 1 GB shard was range-downloaded once and
  verified at `16:52:43Z` (bytes 1,000,000,000; tokens 500,000,000; min_id 2;
  max_id 8191; out_of_vocab 0; pinned SHA-256). All 6 runs completed
  sequentially on first attempts (train attempt 1/2, eval attempt 1/3; no
  retries/resumes; `status_confirmation_logit_softcap_15.json` state=done,
  `failed={}`, `final_validation_problems=[]`, `run_index=6/6`, step 3052,
  tokens 400,031,744; `pod_summary.json` finished 21:05:37Z; runner logged
  `ALL RUNS COMPLETE` at 21:05:37Z):

  | # | Run ID | Train window (UTC) | Train wall (s) | Eval loss (nats) |
  | ---: | --- | --- | ---: | ---: |
  | 1 | `modern_muon_control_s20270314` | 16:52:43-17:33:59 | 2,474.8 | 2.941140428185463 |
  | 2 | `logit_softcap_15_s20270314` | 17:34:03-18:16:57 | 2,574.0 | 2.931584093719721 |
  | 3 | `modern_muon_control_s20270315` | 18:17:01-18:58:18 | 2,476.2 | 2.944893714040518 |
  | 4 | `logit_softcap_15_s20270315` | 18:58:22-19:41:10 | 2,567.6 | 2.9310064651072025 |
  | 5 | `modern_muon_control_s20270316` | 19:41:14-20:22:37 | 2,482.2 | 2.941155035048723 |
  | 6 | `logit_softcap_15_s20270316` | 20:22:41-21:05:33 | 2,571.6 | 2.930436309427023 |

- Watcher started `16:45:48Z` (`WATCH_START`), observed `state=done` at
  `21:06:36Z`, `RUN_DONE downloading artifacts` at `21:06:39Z`, downloaded
  the results tar (`download ok bytes=75925` at `21:06:48Z`) and extracted
  51 files / 567,357 B at `21:06:48Z`. It removed the exact pod at
  `21:06:53Z` (`Removed 1 pod(s): gentle-hawk-e7`; known lium CLI
  post-removal traceback with rc=1), verified exact absence via
  `lium ps --json` rc=0 at `21:06:57Z`, ran the aggregate (`aggregate rc=0`)
  and wrote `WATCH_DONE` at `21:06:57Z`. Watch done JSON has
  `summary_exists=true`, `pod_removed_attempted=true`,
  `pod_removed_verified=true`, `aggregate_rc=0`, `artifact_files=51`,
  `artifact_bytes=567357`; no failed file exists. A fresh read-only
  `lium ps --json` at finalization (`21:12Z`) listed exactly the three
  untouched pods `atomzero-scale126m-s1`, `atomzero-ema`, `atomzero-modernttt`
  and **no** `atomzero-config2-confirm` (id/huid absent). No pods,
  watchers or pilot processes were modified.

## 3. Results

### Paired per-seed results (gate inputs)

| Seed | Comparator loss | Candidate loss | Delta (nats) | Delta (bpb) | Delta % of control |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20270314 | 2.941140428185463 | 2.931584093719721 | **-0.009556334465742111** | -0.00358222214822268 | -0.3249% |
| 20270315 | 2.944893714040518 | 2.9310064651072025 | **-0.013887248933315277** | -0.0052056791110794975 | -0.4716% |
| 20270316 | 2.941155035048723 | 2.930436309427023 | **-0.010718725621700287** | -0.004017948143236749 | -0.3644% |

- All 3 same-seed paired deltas are **strictly negative**: the candidate had
  lower held-out eval loss than `modern_muon_control` on every paired seed
  (by 0.00956-0.01389 nats, or 0.00358-0.00521 bpb).
- Mean candidate eval loss **2.9310089560846486** vs comparator
  **2.9423963924249015**; mean delta **-0.011387436340252558 nats**
  (-0.3870% of mean comparator loss), mean delta bpb
  -0.004268616467512976; sample sd 0.0022415587322639264 (ddof=1), min
  -0.013887248933315277, max -0.009556334465742111, paired Cohen's dz
  -5.080141856801356 (descriptive, not a significance test).
- **PASS gate:** all 6 runs VALID, all 3 per-seed deltas strictly negative,
  mean delta `-0.011387436340252558 <= -0.01 + 1e-12` (margin
  0.00138743634 nats beyond the threshold). `gate_type=superiority`,
  `gate_pass=true`, `superiority_passed=true`, `noninferiority_passed=true`
  (diagnostic margin +0.01 at `noninferiority_margin_nats=0.01`),
  `overall.verdict=PASS`, `integrity_ok=true`, `problems=[]`,
  `no_data_runs=[]`. Seeds were not dropped; no per-arm tuning, reruns or
  post-hoc changes.
- Mean candidate bpb **1.098697961730454** vs comparator
  **1.102966578197967**.

### Capacity, latency and memory (descriptive only; not gate inputs)

| Metric (3-seed mean) | Comparator | Candidate | Ratio (cand/comp) |
| --- | ---: | ---: | ---: |
| Params | **63,027,047** | **63,027,047** | 1.0000 (0 delta) |
| Eval loss (nats) | 2.9423963924 | 2.9310089561 | 0.9961 |
| Train wall (s) | 2,477.7333 | 2,571.0667 | **1.0377 (+3.8%)** |
| Throughput (tok/s) | 161,450.9558 | 155,589.9623 | **0.9637 (~3.6% slower)** |
| Peak memory (MiB) | 9,116.0 | 9,372.0 | **1.0281 (+2.8%)** |

Per-seed wall/tok-s/peak-memory: seed 20270314 candidate 2,574.0 s /
155,412.5 tok/s / 9,372 MiB vs control 2,474.8 s / 161,642.0 tok/s / 9,116
MiB; seed 20270315 2,567.6 s / 155,799.9 / 9,372 vs 2,476.2 s / 161,550.7 /
9,116; seed 20270316 2,571.6 s / 155,557.5 / 9,372 vs 2,482.2 s / 161,160.2 /
9,116. The intervention trades about +3.8% train wall time, ~3.6% lower
throughput and +2.8% peak GPU memory for the measured held-out loss gain;
shared-GPU timing variation means these are descriptive context only.

## 4. Integrity, parity and independent verification

- Summary `config_sweep_2_confirmation_logit_softcap_15_summary.json`
  (109,302 B, SHA-256
  `04189b05d9255979101161660dd5a7871881e60981d2bef400f245ac01e72d72`,
  generated 2026-12-29T21:06:57Z) reports `integrity_ok=true`, `problems=[]`,
  6/6 runs VALID in exact frozen order, config/manifest/source hashes match,
  expected tokens 400,031,744, params both 63,027,047, gate PASS.
- Manifest `..._artifacts_manifest.json` (12,723 B, SHA-256
  `27f5ccfbc56c5a8470f973491040eca34e9d001baf3adf7f07552251771c09da`)
  lists 51 files / 567,357 B with SHA-256 per file; every file and byte
  matches the local artifact tree (6 run dirs with `run.json`, `eval.json`,
  `train_console.log`, `eval_console.log`, `resume_meta.json`,
  `train_spent_seconds.json`, `ckpt/train_log.jsonl`; plus `corpus_meta.json`,
  `pod_summary.json`, `runner.log`, `pins.json` (75 pins), frozen config
  copies, `status_confirmation_logit_softcap_15.json`, driver pid, runner
  output). Results tar `..._results.tar.gz` (75,925 B, SHA-256
  `4ed4cebef14fe304e360521f3a0cd5d9213d7ff655051a95f8d73a0f08567a7b`)
  contains the same 51 files and every member hash matches the manifest.
  Final checkpoints `artifacts/*/*/ckpt/model*.pt` are absent locally **by
  frozen watcher policy** (existence and non-empty size were checked
  remotely before download; the pod was then destroyed); all checkpoint
  metadata (`step=3052`, `seen=400031744`, params, architecture config,
  Muon optimizer config) validated in `run.json`/`resume_meta.json` and
  accepted by the frozen validator.
- Aggregate log `..._aggregate.log` (1,985 B, SHA-256
  `76e74afd4d800862edad643d002421f51e4aff545f2218573e643c5fc23cd9d8`)
  has `integrity_ok=true`, `problems=[]`, same verdict/gate and compact
  aggregate; `done` JSON (10,092 B, SHA-256
  `3b20b70355b06a5fbe5a7b2e5d938b84b002306bf58891b20b5b365370613d3e`)
  matches summary overall/aggregate and hashes and records pod removal
  verified. Watch log contains `WATCH_START` ... `download ok bytes=75925`,
  `extracted files=51 bytes=567357`, `pod absence verified via lium ps --json
  (download_ok)`, `aggregate rc=0`, `WATCH_DONE`; watch stderr is 0 B.
- Independent verification (`verify_config_sweep_2_confirmation.py`, CPU-only,
  read-only) passed **304/304 checks** with zero discrepancies: strict JSON
  (duplicate keys and non-finite constants rejected) for all 6
  `run.json`/`eval.json` plus metadata; exact per-seed loss/delta/bpb/ppl/
  mean/sd/dz/wall/tok-s/memory recomputation from raw artifacts; config
  raw/LF/canonical hashes; 10 source manifest blob SHA-1/LF SHA-256 checks
  and empty source diff; 51/51 manifest files and tar members byte/hash
  match; pins 75 and confirmation config pin; status/pod_summary/done/log
  consistency; and fresh `lium ps --json` absence. Frozen aggregate re-run
  produced an identical summary except `generated_utc` (all other fields
  byte-equal). `tests/test_config_sweep_2.py` passed 57/57 in 73.64 s on CPU;
  CPU-only `TransformerLM` reconstruction confirmed exact 63,027,047 params
  and exact 28-key `config_dict()` match for both confirmed arms. Full
  report and values are in `config_sweep_2_confirmation_verification.json`.

## 5. Claim scope, caveats and no further confirmation

- **Claim scope:** this result confirms **one** intervention - logit softcap
  15 (`--logit-softcap 15`, value 15.0, `15 * tanh(logits / 15)`) - on the
  clean confirmed Modern+Muon 8L/768/12H/ff2048 63,027,047-param recipe,
  under the pre-registered 3-seed paired superiority gate. It does not claim
  that other configs in the sweep (softcap 30, heads 8/16) are confirmed or
  refuted for confirmation; only the screen winner was confirmed and no
  post-hoc changes were made. No further confirmation config is needed or
  authorized by this result; do not tune or rerun on these seeds.
- **Absolute cross-seed caveat:** absolute eval loss depends on the seed and
  frozen evaluation set (e.g. screen seed 20270313 values differ from
  confirmation seeds 20270314-20270316). Do not compare an absolute
  cross-seed loss as a "new best" claim without explicitly noting the seed
  and that the gate is paired same-seed delta; the confirmation evidence is
  the within-seed paired deltas above.
- **Limits:** 3 fresh seeds only; not a significance test and not a broad
  capability/superiority claim beyond the frozen gate; seq 512 means
  long-context claims are not supported; this is not a release, capability,
  ASI/RSI or Terminal-Bench claim; publishing remains local-only.
- **Operational warnings:** actual pod display name
  `atomzero-config2-confirm` (prereg planned `atomzero-configsweep2-confirm`)
  and actual $3.50 spend cap vs $5.50 prereg planning ceiling; identity,
  workspace, bundle SHA and config pins were verified unchanged and the
  lower cap is not a gate input. Known lium post-removal traceback rc=1
  followed `Removed 1 pod(s): gentle-hawk-e7`; absence was verified
  independently via `lium ps --json`. `done.pod_ps` is a truncated preview
  without target identity; fresh `lium ps --json` confirms absence. Final
  `model.pt` weights were excluded locally/archived by the frozen watcher
  policy and removed with the pod; only metadata is retained. Watching,
  launching and finalization used no GPU compute.

## 6. Evidence and archive

- Evidence archived to the Storage Box under
  `/atomzero-archive/2026-12-29/config_sweep_2_confirmation_logit_softcap_15`
  (artifacts + result_meta) and recorded in `docs/STORAGE_2026-12-29.md`;
  machine-readable receipt
  `research/results/config_sweep_2_confirmation_finalization_receipt.json`.
  Local watcher evidence and the downloaded artifacts tree remain at
  `C:/Users/biris/AppData/Local/Temp/opencode/next_wave_scan_tmp/config_sweep_2_watch/`
  and the frozen source branch/worktree remain untouched.
