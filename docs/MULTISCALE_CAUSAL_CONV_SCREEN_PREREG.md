# Multi-Scale Causal Depthwise Convolution on Modern+Muon 63M: Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter counting,
CPU tiny-batch forward checks, init-parity checks, local bundle assembly and
`py_compile`. Publishing remains local-only; this package is not pushed or
merged. This is a single-seed screen plus a pre-registered paired confirmation
only: it is **not** a release, capability, ASI/RSI or Terminal-Bench claim.
Long-context claims are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/multiscale_causal_conv_wt`
- Branch: `research/multiscale-causal-conv` (local only; no push, no merge)
- Base commit (mainline `agent/dev`):
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`
- Feature implementation commit (pinned arm source closure):
  `ce8c6aa4e76cede685c78f94cf3a32e2059fac04`
  (`feat: add opt-in multi-scale causal depthwise conv (--ms-conv)`)
- Workspace on pod: `/workspace/multiscalecausalconv`
- Frozen files:
  - `research/multiscale_conv_screen_config.json` (Phase A)
  - `research/multiscale_conv_confirm_3scale_config.json` (Phase B candidate 1)
  - `research/multiscale_conv_confirm_local_config.json` (Phase B candidate 2)
  - `research/multiscale_conv_config.json` (umbrella index of both phases, arms,
    seeds and expected params)
  - `research/multiscale_conv_schema.py`, `research/multiscale_conv_runner.py`,
    `research/multiscale_conv_aggregate.py`, `research/multiscale_conv_watch.py`,
    `research/build_multiscale_conv_bundle.py`
  - `tests/test_multiscale_causal_conv.py`,
    `tests/test_multiscale_causal_conv_screen.py`
  - This prereg document

### Frozen config hashes

| File | LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `multiscale_conv_screen_config.json` | `ea39007e35010affe4f8d001a0738c60f58b6529f24c5708d0fe240eb8b15384` | `2903ac3a8597b3ce7411f92fee4f31147b4803150f1bc2925c34741f29c0b06a` |
| `multiscale_conv_confirm_3scale_config.json` | `2cf1e0b685c1937629b9c4dec865525f1ae9136ef6ae6ec392ffb895988bcf4b` | `b4cceecf09b077533073fa07f54bddc0404a47a5d085eeb07360d62e6176f93d` |
| `multiscale_conv_confirm_local_config.json` | `d80e1ad2715acea56269d6b43a1db9ac1bea63f6bcf6ad8e6b866b0e81d5b5f2` | `05971003c4d7bac9ccf6c727a62203758cf299b1bba7cb553bc895d15bf2ca49` |
| `multiscale_conv_config.json` (umbrella) | `1265cb419109dde87f4bdf84b952bfeea36085a6d85d98f90846cfb3512624f2` | `a09cb680d6163fcce296c92d0ffa655141520d61d8b9ca20b39374b36d6aff5c` |

Frozen source manifest SHA-256 (canonical JSON of the 10 arm-source files at
implementation commit `ce8c6aa4`):
`25ab3bb0e2b8533e951eee6c2eced87c9da9f40605b9ab48a2f83d5866f18d26`.
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/multiscale_causal_conv_bundle`
- Tar: `%TEMP%/opencode/multiscale_causal_conv_bundle.tar` — **336,409
  bytes**, SHA-256 `4d831dc5b1a02f0b0ba4e530d0576b9861e566c9f6eac91e14eaac3cb095f846`
- SHA/size manifest: `%TEMP%/opencode/multiscale_causal_conv_bundle_sha256.txt`
- Build meta (exact pinned file list):
  `%TEMP%/opencode/multiscale_causal_conv_build_meta.json`
- `pins.json`: 43 pinned files (plus `pins.json` itself = 44 regular files in
  the tar; 3 arms x 10 source files = 30, 3 phase configs + umbrella + 5
  harness modules = 9, tokenizer = 1, generated `check_env.py` /
  `status_multiscale_conv.py` / `start_multiscale_conv.sh` = 3), SHA-256
  `07b59c5f96c6f74cdb9013ebcb0da6e660f07b12e655f344ad6738466b789684`.
- Independently extracted and verified outside the worktree:
  `check_env.py --skip-cuda` ok, all pins; runner `--preflight-only` passes for
  `screen`, `confirmation --candidate 3scale`, and
  `confirmation --candidate local` (all arm compile + trainer/eval `--help`
  flag acceptance including `--ms-conv`).

## Feature design and confirmed Modern+Muon baseline

Baseline recipe is the confirmed Modern+Muon 63M backbone: 8L/dim 768/12H,
`--modern-block` preset (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
attention), ff=2048, vocab 8192, seq 512, causal SDPA, no gradient
checkpointing (`--no-checkpoint`), frozen Muon flags `--optimizer muon
--muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
--muon-scale standard`, AdamW fallback lr 6e-4, betas 0.9/0.95, wd 0.1;
confirmed control parameter count **63,027,047**.

Feature `--ms-conv {none,3scale,local}` (default `none`, bit-identical off):

- Per full-attention block, before block computation:
  `x = x + sum_{d in dilations} DepthwiseConv1d(dim, dim, kernel_size=4,
  dilation=d, groups=dim, bias=False)(pad_left(x))`, with causal left padding
  `d * (4 - 1)`, operating on hidden layout `(B,T,D)` transposed to `(B,C,L)`
  for Conv1d, taking the last `T` positions. `3scale` uses dilations (1,2,4);
  `local` uses dilation (1) only. Kernel size is 4. Conv weights are 3D shape
  `(dim, 1, 4)` (out_channels=dim, in_channels=dim with groups=dim, kernel).
- Conv weights are **zero-initialized via an overridden `reset_parameters`
  that consumes no RNG**, so adding the feature does not shift trunk
  initialization: at tiny dims with identical seeds, control and candidate
  shared trunk keys have identical init hashes and step-0 logits are exactly
  equal (zero conv contribution). All conv weights are 3D, so
  `is_muon_parameter` (rank check `param.ndim != 2`) keeps them on the AdamW
  group and never routes them to Muon; `config_dict`/`from_config` serialize
  and validate `ms_conv` / `ms_conv_dilations` / `ms_conv_kernel`, and resume
  `architecture_mismatch` rejects any mismatch. Both normal `model(x)` and
  `forward_checkpointed(model, x)` paths apply the conv inside each block.
- Causality: position `t` only sees tokens `t, t-d, t-2d, t-3d`; future
  tokens never affect earlier outputs, and arbitrary `T` (including `T < 4`)
  works. Tested in `tests/test_multiscale_causal_conv.py`.

## Seed scan and provenance

The 2026-12-29 fail-closed scan for exact regex `2027021[6-9]` covered:

- the main repo (`agent/dev`) and all linked git worktrees (65 roots total:
  tracked `git grep` plus untracked text files) — **0 hits**;
- top-level `%TEMP%/opencode` text/json/md/py/sh/ps1/log/tsv files — the only
  hits are `next_arch_report_recovered.txt`, the read-only next-arch design
  report that allocated seeds **20270216-20270219** to Branch 4; this is
  provenance for the requested seeds, not a prior config/result/test
  fixture/run reservation;
- git history (`git log --all -G '2027021[6-9]'`) — **0 hits**.

Frozen seeds (fresh block; no shift):

- **Phase A screen seed: `20270216`**
- **Phase B paired confirmation seeds: `20270217, 20270218, 20270219`**
  (identical slate in both confirmation configs)

This package references only its own seed block and does not enumerate other
branches' reserved seeds.

## Frozen arms (exact flags, parameters)

All arms are the confirmed Modern+Muon backbone with the identical frozen
recipe/optimizer/eval and identical implementation commit `ce8c6aa4`; only the
opt-in `--ms-conv` mode/dilations and ff capacity offset differ.

| Arm | `cli_args` appended to common recipe | `--ms-conv` | `ff` | Conv params | Expected params | Delta vs control |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `modern_muon_control` | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `none` | 2048 | 0 | **63,027,047** | 0 (0.0%) |
| `msconv_3scale` | `--modern-block --ms-conv 3scale --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `3scale` (1,2,4) | 2044 | 9,216/layer x8 = 73,728 | **63,027,047** | 0 (0.0%) |
| `msconv_local` | `--modern-block --ms-conv local --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `local` (1) | 2047 | 3,072/layer x8 = 24,576 | **63,033,191** | +6,144 (+0.009748%) |

- Capacity math: each depthwise conv of kernel 4 over dim 768 has 3,072 params.
  `msconv_3scale`: 3 convolutions x 8 layers = 73,728 conv params; ff 2048->2044
  saves 4 x 18,432 = 73,728 MLP params -> exact 63,027,047 (0 delta).
  `msconv_local`: 1 convolution x 8 layers = 24,576 conv params; ff 2048->2047
  saves 18,432 -> 63,033,191 (+6,144 net, +0.009748%). Capacity criterion is
  fail-closed: frozen `tolerance_pct = 0.5`, and every arm's expected and
  actual run/eval/checkpoint params must equal the exact frozen count.
- CPU-verified from the pinned implementation: parameter counts, `config_dict`
  equals the frozen `expected_config_subset`, `--modern-block`/`--ms-conv`/
  Muon flags parse, zero-init conv weights, init-hash parity, step-0 logits
  equality, causal future-token isolation, gradients reaching conv weights at
  step 1, Muon routing keeping 3D conv weights on AdamW, checkpoint
  save/load/`from_config`/resume mismatch, `forward_checkpointed` parity and
  finite tiny CPU train steps.
- No per-arm or post-run tuning. `--ms-conv` is default-off and control is
  bit-identical to a legacy model without the new keys.

## Frozen recipe, data, evaluation

Identical to confirmed Modern+Muon / depth-width / GDN screens and shared by
every run:

- Corpus: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 bytes,
  SHA-256 `76503c41...bb7b0e`), fetched once per pod by HTTP Range and verified
  for size/token count/vocab range and pinned shard SHA-256
  **`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`**.
  Runner fails closed on mismatch.
- Data split: first 781,312 non-overlapping 513-token chunks train; validation
  is the last 64 chunks.
- Recipe: seq 512, batch 32, grad_accum 8, tokens_per_step 131,072,
  **3052 steps = 400,031,744 tokens**; AdamW lr 6e-4, Muon base lr 0.02,
  betas 0.9/0.95, wd 0.1, cosine warmup 16, log_every 20, val_every 100
  (trainer built-in 16-window limit), save_every 500, `causal_sdpa=true`,
  `gradient_checkpointing=false` (`--causal-sdpa --no-checkpoint`), vocab
  8192, no `--val-chunks` override.
- Gate evaluation: `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` atomically promoted to `eval.json`. Metric:
  main next-token `loss` over the last 64 held-out windows. Missing/alias
  metrics, non-finite/non-positive loss, wrong params/step/seen/windows/seq or
  config mismatch are fail-closed NO-DATA.

## Phase A - single-seed screen (config `research/multiscale_conv_screen_config.json`)

- 3 arms x seed **20270216** = **3 runs**, sequential on one RTX 4090 pod, run
  order: `modern_muon_control_s20270216`, `msconv_3scale_s20270216`,
  `msconv_local_s20270216`.
- Artifacts are phase-scoped: `artifacts/screen/<arm>_s<seed>/`; status is
  `status_screen.json`; summary output is
  `multiscale_conv_screen_summary.json`; no collision with confirmation
  artifacts.
- **VALID** requires strict-schema `run.json` + `eval.json` matching frozen
  config/phase/name/arm/seed/run_index, tokens 400,031,744, steps 3052, finite
  positive eval loss, windows 64, seq 512, `seen` 400,031,744, params equal
  expected exact count and inside 0.5% capacity tolerance, full expected eval
  config subset (modern block flags on, ms_conv mode/dilations/kernel exact, no
  TTT/speedrun/hybrid flags), exact recipe CLI + exact arm cli_args (no
  duplicate/unexpected/forbidden flags), source commit/branch pins, pinned
  corpus sha/bytes/tokens, eval cmd pins, checkpoint metadata
  step/seen/params/config match.
- **Missing, extra, duplicate, corrupt, tampered, param/config/eval-pin
  mismatching runs => NO-DATA** (integrity_ok=false, exit 1, never selects).
  Extra directories/files in the artifacts directory are rejected fail-closed
  (only known metadata files `runner.log`, `corpus_meta.json`,
  `pod_summary.json` are allowed alongside expected run dirs). Duplicate JSON
  keys are rejected by strict loaders.
- Candidate gate: with `delta = eval_loss(candidate) - eval_loss(control)`, each
  candidate (`3scale` = `msconv_3scale`, `local` = `msconv_local`) **PASSES
  screen iff all 3 runs are VALID and `delta <= -0.01` nats** (equivalently
  `eval_loss(candidate) <= control_eval_loss - 0.01`). Float handling:
  threshold comparison is `delta <= -0.01 + 1e-12`; the 1e-12 nats
  float-representation tolerance only lets an exact `-0.01` boundary pass.
- Selection rule (pre-registered):
  1. Neither candidate passes => overall verdict **`NO-GO`**; no candidate
     selected (`selected_candidate=null`); `gate_pass=false`; do not launch
     Phase B; retain confirmed Modern+Muon control.
  2. Exactly one passes => that candidate is selected
     (`verdict = CANDIDATE_SELECTED`).
  3. Both pass => overall winner is the candidate with the **lower screen eval
     loss**; **practical tie-break**: if
     `|eval_loss(msconv_3scale) - eval_loss(msconv_local)| <= 0.005` nats (with
     1e-12 float tolerance, so the exact 0.005 boundary is a tie), select
     **`3scale`**. `tie_break_applied` and `selection_reason` are reported.
- Reported metrics: all 3 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; candidate deltas vs control in nats and bpb; both pass booleans;
  absolute loss difference; tie-break applied and reason; aggregate config
  validation/integrity status and problems.

## Phase B - paired confirmation (two pre-frozen configs, only screen winner launched)

Two frozen confirmation configs and arm sets are prepared now before any
screen result:

- `research/multiscale_conv_confirm_3scale_config.json`: comparator
  `modern_muon_control` vs candidate `msconv_3scale` (6 runs).
- `research/multiscale_conv_confirm_local_config.json`: comparator
  `modern_muon_control` vs candidate `msconv_local` (6 runs).

Both use paired seeds **20270217, 20270218, 20270219**, sequential run order
per seed comparator first then candidate (`control_s<seed>`,
`candidate_s<seed>`). **Only the screen winner's confirmation config may be
launched** (`3scale` winner -> `confirm_3scale`; `local` winner ->
`confirm_local`; screen NO-GO -> launch neither). Artifacts are phase-scoped
under `artifacts/confirmation_3scale/` or `artifacts/confirmation_local/` with
phase-specific `status_*.json`, summary
(`multiscale_conv_confirmation_<candidate>_summary.json`), manifest and watcher
done/failed files so they can never collide with screen artifacts or each
other.

- **Gate (fail-closed)**: **PASS iff all 6 expected paired runs are VALID**
  (same full schema/config/param/corpus/eval pins as above) **AND all 3
  per-seed deltas `candidate_eval_loss - control_eval_loss < 0` AND
  `mean(delta) <= -0.01` nats** (`mean <= -0.01 + 1e-12` float tolerance only
  lets an exact -0.01 boundary pass). Otherwise **FAIL** if all 6 runs are
  valid, or **NO-DATA** if any run is missing/extra/duplicate/corrupt/tampered/
  param/config/eval-pin mismatching or config invalid. **NO-DATA => never
  promote.** Seeds are never dropped; no outcome-driven reruns or per-arm
  tuning; technical retries reuse identical flags with `--resume`.
- A strong mean cannot rescue a non-negative seed; all-negative deltas cannot
  pass if mean > -0.01.
- Reported per seed/aggregate: eval loss, ppl, bpb, params/capacity match,
  per-seed deltas and bpb deltas, mean, sample sd (ddof=1), min, max, paired
  Cohen's dz (`mean/sd`; None for sd=0 or <2 deltas), mean comparator/candidate
  losses, wall/tok/s/peak-memory means and ratios (**descriptive only**, not
  gate inputs), all gate conditions, no-data run ids, exact config/manifest
  pins.
- **Caveats**: long-context claims are **not supported by seq 512**; the
  multi-scale conv max lag is 12 tokens (dilation 4 x kernel 4), and the local
  arm's max lag is 3 tokens. Wall/tok/s/mem are descriptive. A PASS promotes
  the candidate (proposes it for default/follow-up lines); otherwise NO-GO and
  retain confirmed Modern+Muon. Confirmation only: not a release, capability,
  ASI/RSI or Terminal-Bench claim. No frozen-eval tuning; failed/invalid runs
  and exact counts/hashes are kept and reported.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar layout extracts directly to `/workspace/multiscalecausalconv`:
  `arms/<arm>/...` (three arms, pinned source closure at commit `ce8c6aa4`),
  `data/chat_en_bpe8k.json`,
  `research/<configs/schema/runner/aggregate/watch>`,
  `research/arch2_confirmation_schema.py`, `check_env.py`,
  `status_multiscale_conv.py`, `start_multiscale_conv.sh`, `pins.json`.
- Pod-side runner selects phase with `--phase screen` or `--phase confirmation
  --candidate 3scale|local` (or `--config`). It verifies all pins/config/source
  manifest, preflights arm compile and trainer/eval `--help` flag acceptance
  (including `--ms-conv`), downloads/verifies the shared shard once, runs only
  the selected config's pre-registered run order sequentially, writes
  phase-scoped `status_<phase_key>.json`, atomic run/eval/status writes, safe
  skip-valid and `--resume` on intermediate checkpoints, and final
  `state=done` only after every expected run re-validates. Artifacts from
  screen and both confirmation candidates never collide.
- Local watcher selects the same phase/candidate config, clears stale
  done/failed/summary/aggregate logs, polls remote status + driver liveness,
  requires exact `state=done` with all expected runs, verifies all expected
  remote run/eval/log files **and final non-empty `ckpt/model.pt`** exist before
  download, downloads the phase artifacts tar via scp (checkpoint weights
  excluded), safely extracts (rejects traversal/links/devices), hashes a
  manifest recording pod identity, validates all expected run/eval pairs
  locally with the same fail-closed schema as the aggregate, **only then**
  destroys the pod with `lium rm --name-only <huid> -y` retries and exact
  `lium ps --json` identity absence verification, runs the phase aggregate,
  and writes phase-specific done JSON only if aggregate rc=0 and summary
  identity/integrity/verdict/gate all validate. On any failure/timeout it
  clears stale done/summary, writes failed JSON, attempts pod removal, and
  never reports done. Console output is cp1254/ASCII-safe.
- **Timeout cleanup policy**: watcher timeout equals the frozen TTL (10 h
  screen, 14 h confirmation). On runner failure, driver death, missing remote
  files, tar/scp/aggregate failure/timeout, or watch timeout the watcher
  removes the pod (retries + exact `lium ps --json` absence check) and writes
  failed JSON - no idle pods are left running. Final checkpoints stay on the
  pod only until download+validation succeed.
- **Recovery**: `--recover-local` skips SSH/download and recovers aggregate +
  done from existing extracted artifacts + manifest, re-verifying every
  manifest file hash, local artifact schema, manifest pod identity, and exact
  pod absence via `lium ps --json` (or removing the pod if still present). If
  SSH fails during polling and `lium ps --json` proves the exact pod is absent,
  the watcher recovers from local artifacts+manifest if present (same pod
  identity required), else fails closed. A watcher crash after pod removal is
  thus recoverable without the pod.
- **Pod/budget plan (planning estimates only, not results; next-arch report
  basis ~0.75 h/run at ~160.7k tok/s plus eval/overhead and ~5% ms-conv
  overhead)**:
  - **Phase A screen pod**: 1x RTX 4090, 3 sequential runs ~2.9 h; planning
    price $0.30/h -> estimated $0.87; **spend cap $3.50, TTL 10 h**.
  - **Phase B confirmation pod** (only screen winner config): 1x RTX 4090, 6
    sequential runs ~5.3 h; estimated $1.59 at $0.30/h; **spend cap $5.50,
    TTL 14 h**.
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Invocations (local machine; adjust names/paths as needed)

```bash
# Build frozen bundle dir + tar + meta (local; writes under %TEMP%/opencode):
python research/build_multiscale_conv_bundle.py \
  --out "$TEMP/opencode/multiscale_causal_conv_bundle" \
  --tar "$TEMP/opencode/multiscale_causal_conv_bundle.tar" \
  --meta-out "$TEMP/opencode/multiscale_causal_conv_build_meta.json"

# Pod (after upload/extract to /workspace/multiscalecausalconv), check env then start:
python /workspace/multiscalecausalconv/check_env.py --bundle /workspace/multiscalecausalconv --pins /workspace/multiscalecausalconv/pins.json
bash /workspace/multiscalecausalconv/start_multiscale_conv.sh --phase screen
# only after screen selects a candidate, launch ONLY its confirmation config:
bash /workspace/multiscalecausalconv/start_multiscale_conv.sh --phase confirmation --candidate 3scale
# or: bash /workspace/multiscalecausalconv/start_multiscale_conv.sh --phase confirmation --candidate local

# Pod status (helper appends only --workspace; embed --phase/--candidate):
python /workspace/multiscalecausalconv/status_multiscale_conv.py --phase screen --workspace /workspace/multiscalecausalconv
python /workspace/multiscalecausalconv/status_multiscale_conv.py --phase confirmation --candidate 3scale --workspace /workspace/multiscalecausalconv

# Local watcher (single-pod JSON from `lium ps <pod> --json`):
python research/multiscale_conv_watch.py --phase screen \
  --pod-info "$TEMP/opencode/lium_multiscale_conv_screen.json" \
  --out-dir "$TEMP/opencode"
python research/multiscale_conv_watch.py --phase confirmation --candidate 3scale \
  --pod-info "$TEMP/opencode/lium_multiscale_conv_confirmation_3scale.json" \
  --out-dir "$TEMP/opencode"
# ... or --candidate local for the local confirmation config.
# Crash recovery after pod download/removal without the pod:
python research/multiscale_conv_watch.py --phase screen --recover-local \
  --out-dir "$TEMP/opencode"

# Standalone aggregation:
python research/multiscale_conv_aggregate.py --phase screen \
  --artifacts "$TEMP/opencode/multiscale_conv_screen_artifacts/artifacts/screen" \
  --out "$TEMP/opencode/multiscale_conv_screen_summary.json"
python research/multiscale_conv_aggregate.py --phase confirmation --candidate 3scale \
  --artifacts "$TEMP/opencode/multiscale_conv_confirmation_3scale_artifacts/artifacts/confirmation_3scale" \
  --out "$TEMP/opencode/multiscale_conv_confirmation_3scale_summary.json"
```

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate (`validate_config`) and frozen LF/canonical hashes +
      source manifest match schema; umbrella index validates.
- [ ] `tests/test_multiscale_causal_conv.py` and
      `tests/test_multiscale_causal_conv_screen.py` pass locally (CPU params,
      causality, init parity, exact configs, trainer flags, finite tiny
      forward/backward, screen/confirmation trust-boundary, runner
      resume/skip, watcher success/failure/timeout/removal/recovery/ASCII/
      summary tamper, bundle determinism/verification).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes
      all pins; runner `--preflight-only` passes all arm compile/`--help`
      checks for screen and both confirmation configs.
- [ ] Confirm frozen seeds (20270216 screen; 20270217-19 confirmation) still
      unused at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/multiscalecausalconv`,
      `check_env` ok, single phase per pod; screen winner only for Phase B.
- [ ] Remote completion requires state=done, all expected run/eval pairs,
      non-empty final checkpoints and logs; watcher validates locally before
      pod removal; removal verified by exact `lium ps --json` identity absence;
      done JSON only after aggregate rc=0 + valid summary; failed/timeout
      clears done/summary, writes failed JSON and cleans up pod.
- [ ] Report per-seed deltas, mean, sample sd, dz, mean losses, wall/tok/s/mem
      (descriptive), params/capacity, integrity/problems; no capability,
      release, ASI/RSI or Terminal-Bench claim; note seq 512 long-context
      limitations; no post-run tuning.

**Freeze attestation:** No GPU training occurred at freeze time; no Lium pod
was launched; all checks above except the GPU execution itself are local CPU
tests/commands. No result is claimed by this pre-registration.
