# EMA Weight Averaging (Training Recipe) Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no GPU/Lium run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter/config/EMA
checks, tiny CPU trainer/eval runs, local bundle assembly/preflight and
`py_compile`. Publishing remains local-only; this package is not pushed or
merged. This is a single-seed screen plus a pre-registered paired confirmation
only: it is **not** a release, capability, ASI/RSI or Terminal-Bench claim.
Long-context claims are not supported by seq 512.

## Branch, worktree, base, source commit and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/ema_wt`
- Branch: `research/ema-screen` (local only; no push, no merge)
- Base commit: `c0cb77b25613469218684a82861445c48198a8c4` (`agent/dev`,
  `merge: integrate depth-mix residual screen package and NO-GO results`)
- Frozen EMA source commit (trainer/eval implementation):
  `7bedf969d6d7bf2116be72b05589523d228c0ddf`
  (`research(ema): implement opt-in EMA weight averaging in trainer and eval`)
- Workspace on pod: `/workspace/ema`
- Bundle tar: `%TEMP%/opencode/ema_bundle.tar`
- Frozen files:
  - `research/ema_screen_config.json` (Phase A)
  - `research/ema_confirm_ema_0p995_config.json` (Phase B)
  - `research/ema_confirm_ema_0p999_config.json` (Phase B)
  - `research/ema_config.json` (umbrella index of phases/arms/seeds/gates)
  - `research/ema_schema.py`, `research/ema_runner.py`,
    `research/ema_aggregate.py`, `research/ema_watch.py`,
    `research/build_ema_bundle.py`
  - `tests/test_ema.py`
  - `docs/EMA_WEIGHT_AVERAGING_SCREEN_PREREG.md` (this file)
  - minimal source changes on the branch: `research/train_dense_lm.py` and
    `research/eval_pretrain.py` (opt-in EMA flag/checkpoint/eval path; see
    below), committed at the frozen source commit and pinned in the source
    manifest.

### Frozen config hashes

| File | LF/raw SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `ema_screen_config.json` | `9296626d44aacc72c40814a54588642637d1d825f141b9310c8123c62800adb2` | `95cb3ee8526b850a0b41dcc9b2ffe707f2640198e5ce69da2c88ab12afacb7d4` |
| `ema_confirm_ema_0p995_config.json` | `e13acaad3d599a73872fa818a4fa429a8e22f97eea51bbb6fc9e5362e39e01b8` | `c7a939313370caac91e3cc1cb91d956f19c6af2d86ac1be909294f3c9fd14353` |
| `ema_confirm_ema_0p999_config.json` | `0befe7f76be13b8119d753f84a3fbae422eacb75500323cccc1d55613d0473d9` | `639221a13aab9fba1ddb0a2b7dafb2857ece03b4f6dc44c10f0496afa043e909` |
| `ema_config.json` (umbrella) | `be763cdc632f5ff5718b21858d69f7d0653b0318114437db098080f4a271e7b6` | `d9c8bf85f7362ffb29536c892d411490a3523f4dc063ee16964a85ebaf6bb792` |

Frozen source manifest SHA-256 (canonical JSON of the 12 pinned arm-source
files and three identical arm file lists at source commit `7bedf969`):
`c2d89f11bf70d2fc53221562f30d8d660fb1d652fc4ad9d624cb752c353c93fd`.

Pinned source closure (12 files, identical for all three arms; verified
against git blob SHA-1 and LF-normalized SHA-256 at `7bedf969` by schema,
runner, aggregate, watcher, bundle builder and pod `check_env.py`):
`src/atomzero/__init__.py`, `transformer.py`, `lora.py`, `gated_deltanet.py`,
`muon.py`, `ttt_memory.py`, `jepa_lm.py`, `jepa.py`,
`research/__init__.py`, `train_dense_lm.py`, `eval_pretrain.py`,
`adapter_runtime.py`. (`jepa_lm.py`/`jepa.py` are required because the base
`agent/dev` trainer imports them at module import time even when
`--jepa-mode none`.)

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/ema_bundle`
- Tar: `%TEMP%/opencode/ema_bundle.tar` - **426,085 bytes**, SHA-256
  `4e3422a9b88be888200929d3a340c058ca048c52070b5dea80b8b9f08db1568e`
  (deterministic rebuild after clean commit is byte-identical)
- SHA/size manifest: `%TEMP%/opencode/ema_bundle_sha256.txt`
- Build meta: `%TEMP%/opencode/ema_build_meta.json`
- `pins.json`: 55 pinned files (plus `pins.json` itself = 56 regular files in
  the tar; 3 arms x 12 source files = 36, 3 phase configs + umbrella + 5
  harness modules = 9, tokenizer = 1, generated `check_env.py` + 2 generic
  scripts + 3 phase start + 3 phase status scripts = 9), SHA-256
  `907d2eabfa04cd7787c50c45329d3f3aeaac82772f8e463f6b999153460b7354`.

## Provenance and confirmed Modern+Muon control

1. **Confirmed Modern+Muon 63M baseline** (`docs/MODERN_MUON_COMBO.md`,
   `docs/MODERN_MUON_CONFIRMATION_PREREG.md`,
   `docs/MODERN_MUON_CONFIRMATION_RESULTS.md`): PASS on paired seeds
   20261227-20261229; exact confirmed flags `--modern-block --optimizer muon
   --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
   --muon-scale standard`, 8L/dim 768/12H/`ff=2048`, **63,027,047 params**
   (-362,137 / -0.571291% vs dense 63,389,184).
2. **Best cheap companion branch (EMA weight averaging)** from the 2026-12-29
   architecture synthesis (`%TEMP%/opencode/arch_synthesis_after_qk.md`,
   ranked recommendation #3): same params/architecture, zero inference cost,
   untested for this LM pretraining setup; expected uncertain gain
   ~0.005-0.02 nats.
3. **No existing trainer/eval EMA implementation**: checked `research/` and
   `src/atomzero/` history across all refs; no `--ema-decay` or trainer weight
   EMA existed (JEPA config `ema_decay` refers to JEPA target encoders, not
   model-weight checkpoint EMA). The minimal implementation is confined to
   this branch and pinned at source commit `7bedf969`.

## EMA semantics (frozen, fail-closed, implemented and tested)

- **Flag**: `--ema-decay` (`float`, default `0.0`). `0.0` is disabled and is
  an **exact no-op**: no shadow allocation, no extra RNG, no parameter/buffer
  added, no optimizer-group change, no checkpoint/log key changes, bit-
  identical trained weights/losses/eval metrics versus the unmodified base
  trainer (verified by CPU parity test against `c0cb77b2` base trainer).
  Enabled values must be finite and strictly in `(0, 1)`; `nan`, `inf`,
  negative, `>= 1`, bool/string are rejected fail-closed before data/model
  creation. `--ema-decay` is rejected with `--jepa-mode` other than `none`.
- **Formula (no bias correction)**:
  `shadow = decay * shadow + (1 - decay) * param` (in-place fp32 update,
  no grad), applied **after every completed optimizer step** (after
  `scaler.step` / `scaler.update`). Shadow is initialized from the initial
  trainable weights (post `--init`; restored from checkpoint on `--resume`);
  no bias correction is applied (standard initialized-EMA convention; after
  `t` steps the initial weight contributes `decay**t`). For `0.995` and
  `3052` steps that is `~2.2e-7`; for `0.999` it is `~0.047` (documented
  as the frozen no-bias-correction behaviour; not tuned post hoc).
- **Tracked tensors**: trainable parameters only (`named_parameters()` with
  `requires_grad=True`), buffers excluded. At 63M: 113 parameter tensors,
  **63,027,047** params tracked; fp32 shadow size **252,108,188 bytes**
  (~240.4 MiB / ~0.25 GiB) on the same device as the parameters. The tied
  LM head/embedding weight (`tok.weight` aliased by `head.weight`) is a
  single Parameter and is tracked once (`ema_state` key `tok.weight`, 113
  keys; raw `state` has 114 keys including the alias).
- **Checkpoint metadata** (added only when EMA enabled; control payload is
  unchanged): `ema_decay` (`float`), `ema_state` (dict param name -> fp32
  shadow tensor; all trainable names, exact shapes, finite, validated at
  save and load), `ema_config` (exact frozen dict:
  `formula = "shadow = decay * shadow + (1 - decay) * param"`,
  `bias_correction = false`, `initialized_from = "initial_weights"`,
  `update = "after_each_optimizer_step"`, `shadow_dtype = "float32"`,
  `tracks = "trainable_parameters_only"`, `buffers_tracked = false`).
  Startup trainer log/run-config for EMA arms also records `ema_decay` and
  `ema_config`; control log is unchanged.
- **Resume**: trainer restores `ema_state` fail-closed on `--resume`:
  missing EMA metadata/state on an EMA resume, EMA checkpoint resumed without
  `--ema-decay`, decay mismatch (`> 1e-12`), `ema_config` mismatch, missing/
  extra/wrong-shape/wrong-dtype/non-finite shadow tensors all abort with an
  explicit `SystemExit` before training. A control checkpoint resumed with
  `--ema-decay` aborts. A resumed one-step shadow update was verified to
  equal `d * S_prev + (1 - d) * w_new` exactly in CPU tests.
- **Evaluation path (no silent raw fallback)**: EMA checkpoints store raw
  `state` plus `ema_state`; `research/eval_pretrain.py` refuses to evaluate a
  checkpoint containing EMA metadata unless `--use-ema` is explicitly passed,
  and refuses `--use-ema` on a non-EMA (control) checkpoint. With
  `--use-ema` it validates `ema_decay` (and `--expected-ema-decay` if given,
  tolerance `1e-12`), `ema_config` exact match, exact trainable parameter key
  set/shapes/finite fp32 values, then copies each EMA tensor into the **live
  Parameter** (so tied `tok.weight`/`head.weight` both update; a state-dict
  key merge would have been overwritten by the raw `head.weight` alias -- this
  bug class is covered by tests). Buffers (none in this model) would stay
  from raw `state`. Every eval row records `ema_used_for_eval` (bool),
  `ema_decay` (float or null), `ema_config` (exact dict or null),
  `ema_params_applied` (63,027,047 for EMA arms, 0 for control) and
  `ema_tensors_applied` (113 for EMA arms, 0 for control). Runner invokes
  eval for EMA arms with `--use-ema --expected-ema-decay 0.995|0.999` and for
  control with neither flag; runner's `run.json` records `ema_decay`,
  `ema_enabled`, `eval_ema_used`, and checkpoint EMA metadata
  (`ema_decay`, `ema_state_present`, `ema_state_ok`, `ema_config`,
  `ema_tensors`, `ema_params`).
- **Fail-closed validation**: schema/aggregate/watcher validate every EMA
  metadata field in `eval.json`, `run.json`, eval command flags, train
  command flags and checkpoint metadata; missing/mismatched/extra EMA fields,
  wrong decay/config/params/tensors, raw-weight fallback (`ema_used_for_eval`
  false for an EMA arm or true for control), control carrying EMA state, or
  EMA checkpoint missing/invalid shadow are NO-DATA (integrity_ok=false).

## Seed scan (fail-closed; no shift)

Requested and frozen seeds: screen **20270324**; paired confirmation
**20270325, 20270326, 20270327**. A 2026-12-29 fail-closed scan checked:

- main repo tracked/untracked text files (`git grep -F` and recursive
  ripgrep excluding `.git`/caches/large binaries): **0 hits**;
- git history across all refs (`git log --all --oneline -S<seed>` and
  `-G<seed>` for each seed): only commit `f37e129c` (scale-protocol S0
  package); exact seeds appear there solely inside
  `scale_protocol_config.json` `seed_scan.spare_fallback_seeds` arrays and
  `scale_protocol_seed_scan.json` `spare_seeds` (non-operational fallback
  metadata; scale protocol's own run seeds are 20270317-20270320 and its
  fallback was never activated);
- all registered worktrees and `*_wt` directories under `%TEMP%/opencode`:
  0 hits outside the scale_protocol worktree's 12 config/seed-scan metadata
  files; no other branch/fixture assigns these seeds;
- recursive `%TEMP%/opencode` temp tree scan: 1192 files contain an exact
  seed string, all of them scale_protocol config/seed-scan/build/audit copies
  (spare metadata or seed-scan helper regex) plus the single read-only design
  report `arch_synthesis_after_qk.md` proposing 20270324-20270327 for this EMA
  branch; no trainer config, run_order, result, selected seed, test fixture or
  reservation assigns them operationally;
- neighboring planned blocks are disjoint and checked: Modern+TTT proposed
  screen 20270320 / confirm 20270321-23; scale protocol S3 20270318 / S4
  20270319; conditional stack 20270328-30; active confirmations clean modern
  20270221-23, config sweep 2 20270314-16, msconv 20270217-19. The reserved
  negative-mutation retention fixture seed 20270111 is not used in any config
  or test.

Result: **zero operational collisions; requested seeds retained with no
shift.** Evidence receipt: `%TEMP%/opencode/ema_seed_scan.json` (SHA-256
`a9d2d06b6ba1130f37ca91793108627c037f99d32423cab3fc2396358ed09c28`; includes
the later concurrent `modern_ttt_wt` package note: it shifted its own seeds to
20270401-20270404 and mentions 20270324-27 only in prose/seed-scan/negative
test assertion). No other worktree was altered. Concurrent agents may add
descriptive prose around seeds; only operational assignments/reservations
block freezing.

## Frozen arms (exact flags and parameters)

All arms use `8L / dim 768 / 12 heads / ff=2048`, the identical confirmed
Modern+Muon recipe, corpus, tokenizer, evaluation and pinned 12-file source
closure. All arms have identical architecture/params **63,027,047**
(-362,137 / -0.571291% vs dense 63,389,184; zero paired param delta); Muon
and AdamW fallback groups are unchanged. The only arm difference is the
frozen EMA training-recipe flag.

| Arm | `cli_args` appended to common recipe | EMA decay | Expected params | Capacity vs dense | Shadow / eval |
| --- | --- | ---: | ---: | ---: | --- |
| `modern_muon_control` (control) | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | none (flag absent; exact no-op) | **63,027,047** | -362,137 (-0.571291%) | no EMA state; raw eval (`ema_used_for_eval=false`, `ema_decay=null`) |
| `ema_0p995` | control flags + `--ema-decay 0.995` | 0.995 | **63,027,047** | -362,137 (-0.571291%) | fp32 shadow 252,108,188 B (~0.25 GiB); eval with `--use-ema --expected-ema-decay 0.995` |
| `ema_0p999` | control flags + `--ema-decay 0.999` | 0.999 | **63,027,047** | -362,137 (-0.571291%) | fp32 shadow 252,108,188 B (~0.25 GiB); eval with `--use-ema --expected-ema-decay 0.999` |

- Frozen Muon flags: Nesterov on (default), `--muon-momentum 0.95`,
  `--muon-ns-steps 5`, `--muon-wd 0.1`, `--muon-scale standard`; AdamW
  fallback group lr 6e-4, betas (0.9, 0.95), weight_decay 0.1, eps 1e-8.
  Both groups follow the same warmup 16 + cosine schedule from base lrs.
- Capacity fail-closed: `baseline_params = 63,389,184`,
  `tolerance_pct = 1.0`; actual params/eval.json/run.json/checkpoint params
  must equal exact expected 63,027,047 and lie within 1.0% of dense
  reference (they are identical so delta 0). CPU-verified
  `TransformerLM(8192,768,8,12,2048,max_seq=512,causal_sdpa=True,modern_block=True)`
  equals 63,027,047 params and its `config_dict()` equals the frozen
  29-key `expected_config_subset` (including `depth_mix="none"` from base
  `c0cb77b2`) exactly.

## Frozen recipe, data and evaluation

Identical to the confirmed Modern+Muon package and shared by every run:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 B,
  SHA-256 `76503c41...bb7b0e`), fetched once per pod by HTTP Range and
  verified fail-closed for size, vocab range, token count and pinned shard
  SHA-256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
- **Data split**: first 781,312 non-overlapping 513-token chunks train;
  validation is the last 64 chunks.
- **Recipe**: seq 512, batch 32, grad_accum 8, tokens_per_step 131,072,
  **3052 steps = 400,031,744 tokens**; AdamW fallback lr 6e-4, Muon base lr
  0.02, betas 9e-1/0.95, wd 0.1, cosine warmup 16, log_every 20, val_every
  100 (trainer built-in 16-window limit), save_every 500, causal_sdpa=true,
  gradient_checkpointing=false (`--causal-sdpa --no-checkpoint`), vocab 8192,
  no `--val-chunks` override. `--ff 2048` and `--heads 12` are owned by the
  runner (arm `cli_args` contains the frozen Modern+Muon flags plus optional
  `--ema-decay`); runner rejects arm flags overriding recipe flags.
- **Gate evaluation**: `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` atomically promoted to `eval.json`; for EMA
  arms the runner also passes `--use-ema --expected-ema-decay
  0.995|0.999` (never for control). Metric: main next-token literal `loss`
  over the last 64 held-out windows. Missing/alias metrics (`nll` etc.),
  non-finite/non-positive loss, wrong params/step/seen/windows/seq, config
  mismatch, or any EMA metadata mismatch are fail-closed NO-DATA.

## Phase A - single-seed screen (config `research/ema_screen_config.json`)

- **3 arms x screen seed 20270324 = 3 sequential runs** on one RTX 4090 pod,
  frozen order:
  1. `modern_muon_control_s20270324` (control)
  2. `ema_0p995_s20270324`
  3. `ema_0p999_s20270324`
- Artifacts phase-scoped under `artifacts/screen/<arm>_s<seed>/`; status
  `status_screen.json`; summary `ema_screen_summary.json`; done/failed
  `ema_screen_watch_done.json` / `ema_screen_watch_failed.json`.
- **VALID** requires strict-schema (duplicate JSON keys rejected) `run.json`
  + `eval.json` matching frozen config/phase/name/arm/seed/run_index, tokens
  400,031,744, steps 3052, finite positive eval loss, windows 64, seq 512,
  `seen` 400,031,744, params equal exact expected 63,027,047 and inside 1.0%
  capacity tolerance, exact 29-key eval architecture config, exact recipe CLI
  + exact arm `cli_args` (no duplicate/unexpected/forbidden flags; control
  has no `--ema-decay`; EMA arms carry `--ema-decay 0.995|0.999`), exact eval
  command pins (EMA `--use-ema --expected-ema-decay`; control neither),
  EMA metadata/state fields (`ema_decay`, `eval_ema_used`, eval
  `ema_used_for_eval`/`ema_decay`/`ema_config`/`ema_params_applied`/
  `ema_tensors_applied`, checkpoint `ema_decay`/`ema_state_present`/
  `ema_state_ok`/`ema_config`/`ema_tensors`/`ema_params`), source commit/
  branch pins, pinned corpus sha/bytes/tokens, and run optimizer metadata
  equal frozen Muon config.
- **Fail-closed**: missing, extra, duplicate, corrupt, tampered, param/
  config/EMA/eval-pin mismatching runs => **NO-DATA** (integrity_ok=false,
  exit 1, never selects). Extra directories/files in artifacts dir are
  rejected (only known metadata `runner.log`, `corpus_meta.json`,
  `pod_summary.json` allowed).
- **Screen gate** (boundary inclusive with `1e-12` float tolerance): each
  candidate passes iff all 3 runs VALID and
  `delta = eval_loss(candidate) - eval_loss(modern_muon_control) <= -0.01 +
  1e-12` nats.
- **Selection rule** (deterministic, pre-registered):
  1. among passing candidates choose the lowest screen eval loss;
  2. any passing candidate within `<= 0.005 + 1e-12` nats of the minimum
     passing eval loss forms the practical tie group; the tie group is
     resolved by frozen priority **`ema_0p995` > `ema_0p999`** (0.995 is
     cheaper/less lagging than 0.999);
  3. passing candidate(s) yield `verdict = CANDIDATE_SELECTED`,
     `gate_pass = true`, `selected_candidate`/`selected_arm` set;
  4. no passing candidate => `verdict = NO-GO`, `gate_pass = false`,
     `selected_candidate = null` (all 3 runs still VALID; valid NO-GO
     completes watcher rc=0 with done JSON, no confirmation pod may launch);
  5. any integrity/validation problem => `NO-DATA` (never selects; watcher
     rc=1 failed JSON, no confirmation).
- Reported metrics: all 3 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; candidate deltas vs control in nats/bpb; pass booleans;
  min passing loss/tie group/tie flag; selected candidate/reason/verdict/
  gate_pass; EMA metadata per run; config/manifest hashes.

## Phase B - paired confirmation (two pre-frozen candidate configs)

Two independent confirmation configs are frozen before any screen result:

- `research/ema_confirm_ema_0p995_config.json`: comparator
  `modern_muon_control` vs candidate `ema_0p995`, 6 runs, `gate_type =
  superiority`.
- `research/ema_confirm_ema_0p999_config.json`: comparator
  `modern_muon_control` vs candidate `ema_0p999`, 6 runs, `gate_type =
  superiority`.

Both use paired fresh seeds **20270325, 20270326, 20270327**, sequential run
order per seed comparator first then candidate (`modern_muon_control_s<seed>`,
`ema_0p995_s<seed>` / `ema_0p999_s<seed>`), identical frozen
recipe/source/corpus/eval/EMA semantics, and candidate-specific arms/decision.
**Only the screen winner's confirmation config may be launched** (screen
`CANDIDATE_SELECTED` candidate X => launch only `confirmation --candidate X`;
screen NO-GO or NO-DATA => launch no confirmation pod). Artifacts are
phase-scoped under `artifacts/confirmation_<candidate>/` with status
`status_confirmation_<candidate>.json`, summary
`ema_confirmation_<candidate>_summary.json`, done/failed files
`ema_confirmation_<candidate>_watch_done.json` /
`ema_confirmation_<candidate>_watch_failed.json`.

- **Confirmation gate**: with `delta_s = eval_loss(candidate, s) -
  eval_loss(modern_muon_control, s)` for each paired seed s and `mean(delta)`
  the arithmetic mean: **PASS iff all 6 expected runs are VALID AND all 3
  per-seed deltas are strictly negative (`delta_s < 0`) AND `mean(delta) <=
  -0.01 + 1e-12` nats**. Valid runs but gate unmet => `FAIL` (`gate_pass =
  false`; watcher rc=0 with done JSON, never promotes). Any missing/extra/
  duplicate/corrupt/tampered/param/config/optimizer/EMA/eval-pin mismatch =>
  `NO-DATA` (never PASS/FAIL; watcher rc=1 failed JSON). Seeds are never
  dropped; no outcome-driven reruns or per-arm tuning; technical retries
  reuse identical frozen flags with `--resume`.
- **Mandatory summary gate checks before promotion/launch**:
  - Screen summary must have `integrity_ok = true`, `verdict =
    CANDIDATE_SELECTED`, `gate_pass = true`, and `selected_candidate` in
    `{ema_0p995, ema_0p999}` (with matching `selected_arm`) before launching
    a confirmation pod. NO-GO/NO-DATA launch nothing.
  - Confirmation summary may be reported as PASS only if `integrity_ok =
    true`, `verdict = PASS`, and `gate_pass = true`; valid FAIL and NO-GO are
    retained as negative evidence and never promote; NO-DATA never yields a
    claim.
- Reported per seed/aggregate: eval loss/ppl/bpb/params/capacity match; paired
  deltas nats/bpb; mean, sample sd (ddof=1), min, max, paired Cohen's dz
  (`mean/sd`), mean comparator/candidate losses; wall/tok/s/peak memory means
  and ratios (**descriptive only**, not gate inputs); condition booleans,
  gate_type, gate_pass, verdict, no-data runs, config/manifest pins, EMA
  metadata.
- **Caveats**: single-seed screen only (seed 20270324); confirmation covers
  3 fresh seeds only; not a significance test or broad capability claim;
  long-context claims unsupported at seq 512; throughput/wall/memory
  descriptive only; no release/ASI/RSI/Terminal-Bench claim; publishing
  local-only.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar extracts directly to `/workspace/ema`:
  `arms/<arm>/...` (three arms, each with identical pinned 12-file mainline
  source closure), `data/chat_en_bpe8k.json`, `research/<3 phase configs +
  umbrella + schema/runner/aggregate/watch + arch2_confirmation_schema.py>`,
  `check_env.py`, `status_ema.py` plus `status_ema_<phase_key>.py`,
  `start_ema.sh` plus `start_ema_<phase_key>.sh`, `pins.json`.
- **Launcher compatibility**: the proven `x_run_combo_pod.ps1` helper takes no
  extra args for StartScript (`bash $StartScript`) and appends only
  `--workspace $RemoteWs` to StatusScript. Therefore per-phase scripts embed
  phase/candidate directly:
  `start_ema_screen.sh` embeds `--phase screen`;
  `start_ema_confirmation_ema_0p995.sh` embeds `--phase confirmation
  --candidate ema_0p995`; `start_ema_confirmation_ema_0p999.sh` embeds
  `--phase confirmation --candidate ema_0p999`; matching status scripts
  default to the same phase/candidate. Generic `start_ema.sh` and
  `status_ema.py` are bundled for manual use only. The helper performs **no
  cleanup on launch failure**: if it fails before a watcher is started,
  remove the exact pod from its InfoPath via
  `lium rm --name-only <huid> -y` and verify absence with `lium ps --json`
  (never wildcard/substring removal).
- **Runner** (`research/ema_runner.py`): selects phase with `--phase screen`
  or `--phase confirmation --candidate ema_0p995|ema_0p999` (or `--config`).
  Verifies all bundle file pins, frozen config hashes, arm source blob/LF
  pins and source manifest; preflight compiles arm files, checks trainer/eval
  `--help` flags (`--ema-decay`, `--use-ema`, `--expected-ema-decay`) and
  runs a tiny CPU-only EMA end-to-end behavior check per arm (trainer 2-step
  CPU run, checkpoint EMA keys/config/shadow validation, eval metadata
  validation, and negative fail-closed eval path); downloads/verifies the
  shared 1 GB shard once; runs frozen run_order sequentially; atomic
  run/eval/status writes; safe skip-valid and `--resume` on intermediate
  checkpoints with strict EMA checkpoint validation; writes `state=done` only
  after every expected run re-validates fail-closed. Failure of one run is
  recorded in `status_<phase_key>.json` `failed` and remaining runs continue;
  overall state `failed` if any run failed. Phase artifacts never collide.
- **Watcher** (`research/ema_watch.py`): exact CLI `--phase ... --candidate
  ... --pod-info PATH --out-dir DIR` (plus optional `--remote-root`,
  `--remote-tar`, `--poll-seconds`, `--timeout-hours`, `--ssh-key`,
  `--known-hosts-dir`, `--lium-bin`, `--python`, `--aggregate-script`,
  `--recover-local`, `--destroy-on-failed`). Clears stale done/failed/summary/
  aggregate logs (never a needed prior manifest), polls remote status+driver
  liveness, requires exact `state=done` with all expected runs in order,
  checks expected remote run/eval/console/log files and non-empty final
  `ckpt/model.pt` before download, downloads/extracts safely (rejects
  traversal/absolute/ADS/links/devices), hashes a manifest recording pod
  identity, validates all expected run/eval pairs locally with the same
  fail-closed schema as aggregate (including EMA metadata), **only then**
  destroys the pod via `lium rm --name-only <huid> -y` retries and verifies
  absence via machine-readable `lium ps --json` exact equality on
  id/huid/name (never table text/substrings; nonzero rc, timeout, empty or
  malformed JSON never verifies absence), runs phase aggregate, and writes
  done JSON only if aggregate rc=0 and summary identity/integrity/verdict/
  gate all validate. On any failure/timeout it clears stale done/summary,
  writes failed JSON, attempts pod removal, and never reports done. Console
  output is cp1254/ASCII-safe. Watcher rc=0 + done JSON also for valid
  screen NO-GO and valid confirmation FAIL (gate_pass false, no selection/
  promotion); NO-DATA fails closed rc=1.
- **Timeout cleanup policy**: watcher default timeout equals frozen TTL
  (10 h screen, 14 h confirmation). On runner failure, driver death, missing
  remote files, tar/scp/aggregate failure/timeout, or watch timeout the
  watcher removes the exact pod (retries + exact `lium ps --json` absence
  check) and writes failed JSON. Final checkpoints stay on pod only until
  download+validation succeed.
- **Recovery**: `--recover-local` skips SSH/download and recovers aggregate +
  done from existing extracted artifacts + manifest, re-verifying every
  manifest file hash, local artifact schema (including EMA metadata),
  manifest pod identity, and exact pod absence via `lium ps --json` (or
  removing the pod if still present). If SSH fails during polling and
  `lium ps --json` proves the exact pod absent, the watcher recovers from
  local artifacts+manifest if present (same pod identity required), else
  fails closed. A watcher crash after pod removal is recoverable without the
  pod.
- **Budget/TTL plan (planning estimates only, not results; ~0.7-0.9 h/run
  confirmed control; EMA adds tiny update overhead but same steps)**:
  - Screen pod: 1x RTX 4090, 3 sequential runs -> expected ~2.6-3.0 h,
    planning ~$0.8 ($0.84 at $0.30/h), **spend cap $3.50, TTL 10 h**.
  - Confirmation pod (only screen winner config): 1x RTX 4090, 6 sequential
    runs -> expected ~5.0-5.5 h, planning ~$1.5 ($1.56 at $0.30/h),
    **spend cap $5.50, TTL 14 h**.
  - EMA shadow adds ~0.25 GiB VRAM (63,027,047 fp32 params = 252,108,188 B)
    and ~252 MB per saved checkpoint (save_every 500 => ~7 saves on pod;
    checkpoint includes raw + EMA states); baseline confirmed Modern+Muon
    peak ~9.1 GiB, so expected EMA peak ~9.35 GiB << 24 GiB RTX 4090.
    No extra training steps or inference cost; eval loads raw+EMA checkpoint
    on CPU/GPU with same 63M model memory (EMA copy applied to params; GPU
    eval footprint unchanged).
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Exact launch commands (local helper; no launch performed now)

**Mandatory pre-launch checks**: confirm frozen seeds 20270324-27 still have
no operational use (re-run seed scan), bundle SHA-256 matches the frozen
record, extracted check_env passes all pins, and per-phase preflight-only
passes on CPU.

Screen launch (one 1x RTX 4090 pod, cap $3.50, TTL 10h; helper embeds phase
args in per-phase scripts and appends only `--workspace` to StatusScript):

```powershell
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-ema" `
  -TarPath "$env:TEMP\opencode\ema_bundle.tar" `
  -RemoteWs "/workspace/ema" `
  -StartScript "/workspace/ema/start_ema_screen.sh" `
  -StatusScript "/workspace/ema/status_ema_screen.py" `
  -InfoPath "$env:TEMP\opencode\lium_ema_screen.json" `
  -Ttl "10h" -Budget "3.50"

# Screen watcher (after pod is ready; validates locally then removes pod + aggregates):
python research/ema_watch.py --phase screen `
  --pod-info "$env:TEMP\opencode\lium_ema_screen.json" `
  --out-dir "$env:TEMP\opencode"
```

Only after `%TEMP%/opencode/ema_screen_summary.json` reports
`integrity_ok=true`, `verdict=CANDIDATE_SELECTED`, `gate_pass=true`, and
`selected_candidate` is one of `ema_0p995` / `ema_0p999` (with matching
`selected_arm`), set `<candidate>` to that value and launch ONLY that
candidate's confirmation config. If `verdict=NO-GO` launch no confirmation
pod; if `NO-DATA` launch none and treat as failed evidence. Mandatory summary
gate checks:

```powershell
python -c "import json,os; s=json.load(open(os.path.expandvars(r'%TEMP%\opencode\ema_screen_summary.json'))); print(s['integrity_ok'], s['overall']['verdict'], s['overall']['gate_pass'], s['overall']['selected_candidate']); assert s['integrity_ok'] is True and s['overall']['verdict']=='CANDIDATE_SELECTED' and s['overall']['gate_pass'] is True and s['overall']['selected_candidate'] in ('ema_0p995','ema_0p999')"
```

Confirmation launch (one 1x RTX 4090 pod, cap $5.50, TTL 14h) for the
selected `<candidate>` in {`ema_0p995`, `ema_0p999`}:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-ema-confirm" `
  -TarPath "$env:TEMP\opencode\ema_bundle.tar" `
  -RemoteWs "/workspace/ema" `
  -StartScript "/workspace/ema/start_ema_confirmation_<candidate>.sh" `
  -StatusScript "/workspace/ema/status_ema_confirmation_<candidate>.py" `
  -InfoPath "$env:TEMP\opencode\lium_ema_confirmation_<candidate>.json" `
  -Ttl "14h" -Budget "5.50"

# Confirmation watcher:
python research/ema_watch.py --phase confirmation --candidate <candidate> `
  --pod-info "$env:TEMP\opencode\lium_ema_confirmation_<candidate>.json" `
  --out-dir "$env:TEMP\opencode"
```

Mandatory confirmation summary gate check before any PASS claim:

```powershell
python -c "import json,os; s=json.load(open(os.path.expandvars(r'%TEMP%\opencode\ema_confirmation_<candidate>_summary.json'))); print(s['integrity_ok'], s['overall']['verdict'], s['overall']['gate_pass']); assert s['integrity_ok'] is True and s['overall']['verdict'] in ('PASS','FAIL'); print('PASS' if (s['overall']['verdict']=='PASS' and s['overall']['gate_pass'] is True) else 'NOT PASS')"
```

Crash recovery after pod download/removal without the pod (same phase):

```powershell
python research/ema_watch.py --phase screen --recover-local `
  --out-dir "$env:TEMP\opencode"
python research/ema_watch.py --phase confirmation --candidate <candidate> `
  --recover-local --out-dir "$env:TEMP\opencode"
```

Standalone aggregation (after local artifacts exist):

```powershell
python research/ema_aggregate.py --phase screen `
  --artifacts "$env:TEMP\opencode\ema_screen_artifacts\artifacts\screen" `
  --out "$env:TEMP\opencode\ema_screen_summary.json"
python research/ema_aggregate.py --phase confirmation --candidate <candidate> `
  --artifacts "$env:TEMP\opencode\ema_confirmation_<candidate>_artifacts\artifacts\confirmation_<candidate>" `
  --out "$env:TEMP\opencode\ema_confirmation_<candidate>_summary.json"
```

Pod-side manual commands (after bundle extraction to `/workspace/ema`; always
use absolute paths):

```bash
python /workspace/ema/check_env.py --bundle /workspace/ema --pins /workspace/ema/pins.json
# Phase A only:
bash /workspace/ema/start_ema_screen.sh
python /workspace/ema/status_ema_screen.py --workspace /workspace/ema
# Phase B only (selected candidate):
bash /workspace/ema/start_ema_confirmation_<candidate>.sh
python /workspace/ema/status_ema_confirmation_<candidate>.py --workspace /workspace/ema
# Generic scripts also work manually:
bash /workspace/ema/start_ema.sh screen
bash /workspace/ema/start_ema.sh confirmation <candidate>
python /workspace/ema/status_ema.py --phase screen --workspace /workspace/ema
python /workspace/ema/status_ema.py --phase confirmation --candidate <candidate> --workspace /workspace/ema
```

Expected outputs: remote `/workspace/ema/status_<phase_key>.json`,
`artifacts/<phase_key>/<arm>_s<seed>/{run.json,eval.json,ckpt/model.pt,
train_console.log,eval_console.log}`, `artifacts/<phase_key>/pod_summary.json`;
local `%TEMP%/opencode/ema_screen_summary.json` or
`ema_confirmation_<candidate>_summary.json` plus
`ema_<phase_key>_watch_done.json` (or `_watch_failed.json` on failure/timeout)
and `ema_<phase_key>_artifacts_manifest.json`. Failure cleanup: watcher
removes the exact pod and verifies absence; if launching outside the watcher,
remove only the exact pod with `lium rm --name-only <huid> -y` and verify with
`lium ps --json`.

## Verification evidence at freeze time (local CPU only; no GPU launch)

- New suite: `python -m pytest tests/test_ema.py -q` => **48 passed in
  536.32s (0:08:56)** (CPU-only; includes default-off bit parity vs base
  `c0cb77b2` trainer, exact EMA update math/no bias correction, checkpoint
  save/load/resume shadow restoration fail-closed cases, eval EMA weights and
  metadata validation incl. tied-weight correctness, flags/params/config
  parity, seed/fixture checks, tie/boundary gates, aggregate/runner/watcher/
  bundle tamper and fail-closed cases).
- Targeted existing tests: `python -m pytest tests/test_modern_muon_combo.py
  tests/test_transformer_causal.py tests/test_muon_optimizer.py -q` =>
  **26 passed in 13.76s**.
- Extracted bundle outside worktree (`%TEMP%/ema_verify_extract_final`):
  `check_env.py --skip-cuda` => rc=0, `ok=true`, 55/55 pins checked, no errors/
  warnings (python 3.11.9, torch 2.13.0+cu126, tokenizers 0.23.3);
  runner `--preflight-only` => rc=0, `ok=true`, `config_valid=true`,
  `pins_ok=true`, `tokenizer_ok=true`, `problems=[]`, and every arm
  `compile_ok=true`, `cli_help_ok=true`, `ema_behavior_ok=true` for `screen`
  (all 3 arms), `confirmation --candidate ema_0p995` (control + 995) and
  `confirmation --candidate ema_0p999` (control + 999). Preflight was CPU-only
  under concurrent local CPU load (123.27s / 73.16s / 83.98s wall; on pod
  preflight runs once per phase).
- Bundle determinism: independent `--verify-tar` => ok, 56 files, 55 pins,
  426,085 bytes, SHA-256
  `4e3422a9b88be888200929d3a340c058ca048c52070b5dea80b8b9f08db1568e`;
  clean-worktree rebuild produces a byte-identical tar (`rebuild_sha ==
  build_sha`).
- Seed scan evidence at `%TEMP%/opencode/ema_seed_scan.json`: zero
  operational hits/collisions; only non-operational spare-metadata/planning
  mentions documented above; no seed shift.
- No GPU training, CUDA call, Lium pod, watcher launch or main-tree edit
  occurred during build/freeze; main tree is untouched by this worktree (note:
  main `agent/dev` advanced concurrently from base `c0cb77b2` to other
  commits; this branch remains based on the inspected `c0cb77b2` and was not
  rebased/merged).
- Full build report: `%TEMP%/opencode/ema_build_report.md`.

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate and frozen LF/canonical hashes + source manifest match
      schema; umbrella index validates.
- [ ] `tests/test_ema.py` passes locally (default-off bit parity, EMA math/
      bias-correction, shadow save/load/resume, eval EMA weights + fail-closed
      metadata, tie-break/boundaries/NO-GO/FAIL, aggregate tamper/NO-DATA,
      runner preflight/commands/failure/resume, watcher fail-closed/removal/
      recovery/ASCII, bundle determinism/pins).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes all
      55 pins; runner `--preflight-only` passes screen and both confirmation
      configs on CPU.
- [ ] Confirm frozen seeds (20270324 screen; 20270325-20270327 confirmation)
      still unused operationally at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/ema`, check_env ok,
      single phase per pod; only the screen winner's confirmation config is
      launched; NO-GO/NO-DATA launches none.
- [ ] Remote completion requires state=done, all expected run/eval pairs,
      non-empty final checkpoints and logs; watcher validates locally before
      pod removal; removal verified by exact `lium ps --json` identity
      absence; done JSON only after aggregate rc=0 + valid summary; failed/
      timeout clears done/summary, writes failed JSON and cleans up pod.
- [ ] EMA eval path audited: EMA arms evaluated with `--use-ema` and EMA
      metadata true/matching; control false/null; no silent raw fallback.
- [ ] Report per-seed deltas, mean, sd, dz, mean losses, wall/tok/s/mem
      (descriptive), params/capacity, EMA metadata, integrity/problems; no
      capability/release/ASI/RSI/Terminal-Bench claim; note seq 512
      long-context limitations; no post-run tuning.

**Freeze attestation:** No GPU training occurred at freeze time; no Lium pod
was launched; all checks above except the GPU execution itself are local CPU
tests/commands. No result is claimed by this pre-registration.
