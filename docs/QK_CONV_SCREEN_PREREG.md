# Attention-Internal Causal Q/K/V Depthwise Conv on Modern+Muon 63M: Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter counting,
CPU tiny-batch forward checks, init-parity checks, local bundle assembly and
`py_compile`. Publishing remains local-only; this package is not pushed or
merged. Launch is intentionally deferred until the in-flight residual-stream
`msconv` screen result is read; the package is built/verified/audit-ready now.
This is a single-seed screen plus a pre-registered paired confirmation only: it
is **not** a release, capability, ASI/RSI or Terminal-Bench claim.
Long-context claims are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/qk_conv_wt`
- Branch: `research/qk-conv` (local only; no push, no merge)
- Base commit (mainline `agent/dev`):
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b`
- Feature implementation commit (pinned arm source closure):
  `274372c14fdbc3d1e6c0499b6dbda6e97a5f75ce`
  (`feat: add opt-in attention-internal causal q/k/v conv (--qk-conv)`)
- Workspace on pod: `/workspace/qkconv`
- Frozen files:
  - `research/qk_conv_screen_config.json` (Phase A)
  - `research/qk_conv_confirm_qkv_config.json` (Phase B candidate `qkv`)
  - `research/qk_conv_confirm_qk_config.json` (Phase B candidate `qk`)
  - `research/qk_conv_config.json` (umbrella index of both phases, arms,
    seeds, expected params and frozen hashes)
  - `research/qk_conv_schema.py`, `research/qk_conv_runner.py`,
    `research/qk_conv_aggregate.py`, `research/qk_conv_watch.py`,
    `research/build_qk_conv_bundle.py`
  - `research/qk_conv_seed_scan.json` (read-only seed-scan receipt)
  - `tests/test_qk_conv.py`, `tests/test_qk_conv_screen.py`
  - This prereg document

### Frozen config hashes

| File | LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `qk_conv_screen_config.json` | `b2207319f3a3aff89d0353d3fd29b7c479e47ebd80064cf82a0b53516973cb4d` | `4cfbfac21933ff4205fc46e20c242db787540f4e191ed657d237a07dac104a47` |
| `qk_conv_confirm_qkv_config.json` | `accb272d1cc6bd4c156eaf996fa0683280c4695e48ae9a28ed896655de0b2070` | `4b605455e5fe0fcebfe35e924ffcc0a03c62c91db03be1a7f6a65b81bb1cb7d5` |
| `qk_conv_confirm_qk_config.json` | `24f0ef9318f54ce8d7a63eefabb8c316a9990860f0993f6297cd78bd1a0d0cf4` | `676ac90f75e157df0c1973e2b2a2a17826241e88fe9a6cf9bb402f74e0734b54` |
| `qk_conv_config.json` (umbrella) | `3b97893a031346eceedce1c0e3d32917e5bc0d74f86b570d3f92dd5705b6cf18` | `852d40d227d57dd5de0c9e99a63590d1ccc9ada77fa988ac4596b68fd4a1910c` |

Frozen source manifest SHA-256 (canonical JSON of the 10 arm-source files at
implementation commit `274372c1`):
`16f0bc3875a604d286bfbff54eea1abdb10ba81d6ec707a8a88f3b5014a00cf8`.
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir (staging): `%TEMP%/opencode/qk_conv_build_tmp/bundle_final`
- Tar: `%TEMP%/opencode/qk_conv_bundle.tar` - **344,332 bytes**,
  SHA-256 `475cb17ca29466020cb8b1ad0b8ea1c79067e527ab2bdda2a06f48c532fbd440`
  (two independent rebuilds under `qk_conv_build_tmp/bundle_a` and `bundle_b`
  produced byte-identical tars `475cb17c...bd440`; deterministic build).
- Build meta (exact pinned file list, hashes, worktree pins):
  `%TEMP%/opencode/qk_conv_build_tmp/qk_conv_build_meta.json`
- `pins.json`: 43 pinned files (plus `pins.json` itself = 44 regular files in
  the tar; 3 arms x 10 source files = 30, 3 phase configs + umbrella + 5
  harness modules = 9, tokenizer = 1, generated `check_env.py` /
  `status_qk_conv.py` / `start_qk_conv.sh` = 3), SHA-256
  `9ff5fc172edb2707b0afd90eb25e1f60b4fb01709c3c854da0543fab3775e83c`.
- Independently extracted to
  `%TEMP%/opencode/qk_conv_bundle_verify/extracted` (outside the worktree):
  `check_env.py --skip-cuda` rc=0 with `ok=true`, 43/43 pins checked, 0 errors;
  runner `--preflight-only` rc=0 for `screen`, `confirmation --candidate qkv`,
  and `confirmation --candidate qk` (all arm compile checks, trainer/eval
  `--help` flag acceptance including `--qk-conv`, pins ok). Actual trainer CLI
  parser acceptance was also verified on the extracted arms for the exact
  frozen arm flags: `--modern-block --qk-conv none --ff 2048` -> 63,027,047;
  `--modern-block --qk-conv qkv --ff 2044` -> 63,027,047;
  `--modern-block --qk-conv qk --ff 2045` -> 63,020,903, each with
  `model.config_dict()` exactly equal to its frozen `expected_config_subset`.

## Feature design and confirmed Modern+Muon baseline

Baseline recipe is the confirmed Modern+Muon 63M backbone: 8L/dim 768/12H,
`--modern-block` preset (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated
attention), ff=2048, vocab 8192, seq 512, causal SDPA, no gradient
checkpointing (`--no-checkpoint`), frozen Muon flags `--optimizer muon
--muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
--muon-scale standard`, AdamW fallback lr 6e-4, betas 0.9/0.95, wd 0.1;
confirmed control parameter count **63,027,047**. Dense non-Modern ff=3072
baseline is **63,389,184** (control delta -362,137 / -0.571291%; qk_conv_qk
delta -368,281 / -0.580984%).

Feature `--qk-conv {none,qkv,qk}` (default `none`, bit-identical off):

- **Frozen placement**: inside `Block._modern_attn` on the projected q/k/v
  chunks `q, k, v = qkv.chunk(3, dim=-1)` (each `(B, T, dim)`), **after** the
  qkv projection/chunk and **before** the head reshape, RoPE and QK-norm:
  `q = q + conv_q(q)`, `k = k + conv_k(k)` and (for `qkv` only)
  `v = v + conv_v(v)`. Each conv is `nn.Conv1d(dim, dim, kernel_size=4,
  groups=dim, bias=False)` applied to `(B, C, L)` with left zero padding
  `kernel - 1 = 3`, taking the last `T` outputs; output at position `t` sees
  only `t, t-1, t-2, t-3`. Depthwise channels are the projected `dim` channels
  (contiguous head columns are independent, so this equals per-head per-channel
  temporal conv after the head split). `qkv` uses 3 conv tensors per layer;
  `qk` uses 2 (v is unchanged). Weight shape is 3D `(dim, 1, 4)`.
- Conv weights are **zero-initialized via an overridden `reset_parameters`
  that consumes no RNG**, so trunk initialization is unchanged. Because the
  conv branch is residual (`x + conv(x)`), zero-init makes the conv contribution
  exact zero: at tiny dims with identical seeds the shared trunk keys have
  identical init hashes and step-0 logits are exactly equal to control.
- All conv weights are 3D, so `is_muon_parameter` (rank check `param.ndim != 2`)
  keeps them in the AdamW group and never routes them to Muon; this is verified
  in `tests/test_qk_conv.py` and `tests/test_qk_conv_screen.py` including group
  counts and a finite Muon optimizer step.
- Fail-closed validation: unknown mode/kernel/placement rejected in
  `TransformerLM`/`from_config`; `qk_conv != none` requires the full Modern block
  preset, `causal_sdpa=True`, dense full-attention layers and rejects
  hybrid/GDN (`linear_attn_ratio`, `hybrid_layers`, `modern_deltanet`), TTT
  memory flags, and speedrun flags. Trainer `main` rejects the same forbidden
  CLI combinations before touching the corpus/GPU.
- Serialization/checkpointing: `config_dict()` adds no keys when off, so the
  control config/checkpoint remains bit-identical to the pre-feature baseline;
  enabled modes serialize `qk_conv`, `qk_conv_kernel` (4) and
  `qk_conv_placement` (`after_qkv_projection_before_rope_qk_norm`).
  `from_config` validates all three, `architecture_mismatch`/resume reject
  drift, and the trainer checkpoint payload records `qk_conv` metadata
  `{mode, kernel, placement, params, layers, dim}` only when enabled (control
  checkpoint payload keys/state/config are unchanged). Both direct `model(x)`
  and `forward_checkpointed(model, x)` paths apply the conv inside each block;
  `eval_pretrain.py` loads via `transformer_from_config` and strict
  `load_state_dict` (tested for none/qkv/qk).
- Causality: direct module tests verify the causal impulse response (position
  13 sees 13/12/11/10; future tokens at >=14 never affect <=13 q/k/v) and
  model-level future-token isolation of past logits; arbitrary `T` including
  `T < 4` works. Tests in `tests/test_qk_conv.py`.

## Seed scan and provenance

The 2026-12-29 read-only fail-closed scan for exact regex
`202703(09|1[0-2])` (seeds 20270309-20270312) was performed **before** writing
any frozen config, across 77 distinct roots (main repo, all 71 linked git
worktrees including this worktree at base, 4 unregistered temp worktree dirs,
and the recursive `%TEMP%/opencode` tree excluding planning/build tmp), plus
`git grep HEAD` and `git log --all --oneline -G`:

- **0 hits** in main repo, all worktrees, unregistered worktrees and temp tree;
  **0** git grep/HEAD hits; **0** git-history commits (elapsed 417.5s).
- The temporary scoping report
  `%TEMP%/opencode/next_wave_scan_tmp/next_wave_report.txt` (excluded planning
  tmp) mentions seeds 20270309-20270312 as the allocation for candidate 5
  `research/qk-conv`; this is provenance for the requested seeds, not a prior
  config, result, test fixture or run reservation.
- Engine validation: the same ripgrep binary matched known seed `20270204` in
  `depth_mix_wt/research/depth_mix_screen_config.json`, proving the scan regex/
  engine was live.
- Full receipt: `research/qk_conv_seed_scan.json` and
  `%TEMP%/opencode/qk_conv_build_tmp/seed_scan_20270309_20270312.json`.

Frozen seeds (fresh block; no shift):

- **Phase A screen seed: `20270309`**
- **Phase B paired confirmation seeds: `20270310, 20270311, 20270312`**
  (identical slate in both confirmation configs)

This package references only its own seed block and does not enumerate other
branches' reserved seeds.

## Frozen arms (exact flags, parameters)

All arms are the confirmed Modern+Muon backbone with the identical frozen
recipe/optimizer/eval and identical implementation commit `274372c1`; only the
opt-in `--qk-conv` mode and ff capacity offset differ. Every arm passes an
explicit `--qk-conv` mode on the CLI.

| Arm | `cli_args` appended to common recipe | `--qk-conv` | `ff` | Conv params | Expected params | Delta vs control |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `modern_muon_control` | `--modern-block --qk-conv none --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `none` | 2048 | 0 | **63,027,047** | 0 (0.0%) |
| `qk_conv_qkv` | `--modern-block --qk-conv qkv --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `qkv` | 2044 | 3 x 768 x 4 x 8 = 73,728 | **63,027,047** | 0 (0.0%) |
| `qk_conv_qk` | `--modern-block --qk-conv qk --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `qk` | 2045 | 2 x 768 x 4 x 8 = 49,152 | **63,020,903** | -6,144 (-0.009748%) |

- Capacity math: each depthwise conv of kernel 4 over dim 768 has 3,072 params.
  `qk_conv_qkv`: 3 conv tensors (q,k,v) x 8 layers = 73,728 conv params; ff
  2048->2044 saves 4 x 18,432 = 73,728 MLP params -> exact 63,027,047 (0
  delta vs control; -362,137 / -0.571291% vs dense 63,389,184).
  `qk_conv_qk`: 2 conv tensors (q,k) x 8 layers = 49,152 conv params; ff
  2048->2045 saves 3 x 18,432 = 55,296 -> 63,020,903 (-6,144 net, -0.009748%
  vs control; -368,281 / -0.580984% vs dense 63,389,184). Capacity criterion
  is fail-closed: frozen `tolerance_pct = 0.5`, and every arm's expected and
  actual run/eval/checkpoint params must equal the exact frozen count.
- CPU-verified from the pinned implementation: parameter counts, `config_dict`
  equals the frozen `expected_config_subset` (control omits qk_conv keys;
  candidates include mode/kernel/placement), `--modern-block`/`--qk-conv`/Muon
  flags parse, forbidden combos reject, zero-init conv residual weights,
  init-hash/state-dict parity, step-0 logits equality, causal future-token
  isolation (q/k/v and logits), gradients reaching conv weights at step 1,
  Muon routing keeping 3D conv weights on AdamW, checkpoint metadata and
  save/load/`from_config`/resume mismatch, `forward_checkpointed` parity,
  eval strict load, and finite tiny CPU train steps.
- No per-arm or post-run tuning. `--qk-conv` is default-off and control is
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

## Phase A - single-seed screen (config `research/qk_conv_screen_config.json`)

- 3 arms x seed **20270309** = **3 runs**, sequential on one RTX 4090 pod, run
  order: `modern_muon_control_s20270309`, `qk_conv_qkv_s20270309`,
  `qk_conv_qk_s20270309`.
- Artifacts are phase-scoped: `artifacts/screen/<arm>_s<seed>/`; status is
  `status_screen.json`; summary output is `qk_conv_screen_summary.json`; no
  collision with confirmation artifacts.
- **VALID** requires strict-schema `run.json` + `eval.json` matching frozen
  config/phase/name/arm/seed/run_index, tokens 400,031,744, steps 3052, finite
  positive eval loss, windows 64, seq 512, `seen` 400,031,744, params equal
  expected exact count and inside 0.5% capacity tolerance, full expected eval
  config subset (modern block flags on, qk_conv mode/kernel/placement exact for
  candidates, no qk_conv keys on the bit-identical control, no TTT/speedrun/
  hybrid flags), exact recipe CLI + exact arm cli_args (explicit `--qk-conv`,
  no duplicate/unexpected/forbidden flags), source commit/branch pins, pinned
  corpus sha/bytes/tokens, eval cmd pins, checkpoint metadata
  step/seen/params/config match (including qk_conv metadata for candidates in
  the pod runner).
- **Missing, extra, duplicate, corrupt, tampered, param/config/eval-pin
  mismatching runs => NO-DATA** (integrity_ok=false, exit 1, never selects).
  Extra directories/files in the artifacts directory are rejected fail-closed
  (only known metadata files `runner.log`, `corpus_meta.json`,
  `pod_summary.json` are allowed alongside expected run dirs). Duplicate JSON
  keys are rejected by strict loaders.
- Candidate gate: with `delta = eval_loss(candidate) - eval_loss(control)`, each
  candidate (`qkv` = `qk_conv_qkv`, `qk` = `qk_conv_qk`) **PASSES screen iff
  all 3 runs are VALID and `delta <= -0.01` nats** (equivalently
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
     `|eval_loss(qk_conv_qkv) - eval_loss(qk_conv_qk)| <= 0.005` nats (with
     1e-12 float tolerance, so the exact 0.005 boundary is a tie), select
     **`qkv`** (`qk_conv_qkv`), because it is an exact capacity match to
     control (63,027,047 params, 0 delta) with cleaner attribution (conv on
     projected q,k,v vs qk's -6,144 / -0.009748% deficit and no v conv).
     `tie_break_applied` and `selection_reason` are reported.
- Reported metrics: all 3 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; candidate deltas vs control in nats and bpb; both pass booleans;
  absolute loss difference; tie-break applied and reason; aggregate config
  validation/integrity status and problems.

## Phase B - paired confirmation (two pre-frozen configs, only screen winner launched)

Two frozen confirmation configs and arm sets are prepared now before any
screen result:

- `research/qk_conv_confirm_qkv_config.json`: comparator
  `modern_muon_control` vs candidate `qk_conv_qkv` (6 runs).
- `research/qk_conv_confirm_qk_config.json`: comparator `modern_muon_control`
  vs candidate `qk_conv_qk` (6 runs).

Both use paired seeds **20270310, 20270311, 20270312**, sequential run order
per seed comparator first then candidate (`control_s<seed>`,
`candidate_s<seed>`). **Only the screen winner's confirmation config may be
launched** (`qkv` winner -> `confirm_qkv`; `qk` winner -> `confirm_qk`; screen
NO-GO -> launch neither). Artifacts are phase-scoped under
`artifacts/confirmation_qkv/` or `artifacts/confirmation_qk/` with
phase-specific `status_*.json`, summary
(`qk_conv_confirmation_<candidate>_summary.json`), manifest and watcher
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
  causal conv max lag is 3 tokens (kernel 4, left pad 3) and applies inside
  attention on projected q/k/v only. Wall/tok/s/mem are descriptive. A PASS
  promotes the candidate (proposes it for default/follow-up lines); otherwise
  NO-GO and retain confirmed Modern+Muon. Confirmation only: not a release,
  capability, ASI/RSI or Terminal-Bench claim. No frozen-eval tuning; failed/
  invalid runs and exact counts/hashes are kept and reported.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar layout extracts directly to `/workspace/qkconv`:
  `arms/<arm>/...` (three arms, pinned source closure at commit `274372c1`),
  `data/chat_en_bpe8k.json`,
  `research/<configs/schema/runner/aggregate/watch>`,
  `research/arch2_confirmation_schema.py`, `check_env.py`,
  `status_qk_conv.py`, `start_qk_conv.sh`, `pins.json`.
- Pod-side runner selects phase with `--phase screen` or `--phase confirmation
  --candidate qkv|qk` (or `--config`). It verifies all pins/config/source
  manifest, preflights arm compile and trainer/eval `--help` flag acceptance
  (including `--qk-conv`), downloads/verifies the shared shard once, runs only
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
  screen, 16 h confirmation). On runner failure, driver death, missing remote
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
- **GPU timing estimate (from ~160.7k tok/s confirmed Modern+Muon baseline,
  planning only; not results)**: 400,031,744 tokens / 160,700 tok/s = 0.6915 h
  pure train per run. Add ~0.06 h final 64-window eval/overhead -> 0.75 h per
  control run. Expected qk-conv overhead ~5-10% (conservative planning
  assumption 10%) -> 0.761 h train + 0.06 h = 0.82 h per candidate run.
  - **Phase A screen**: 3 runs = 0.75 + 0.82 + 0.82 = 2.39 h + ~0.4 h shared
    shard download/setup = **~2.8 h**; at $0.30/h -> **~$0.84**. Frozen
    **spend cap $3.50, TTL 10 h** (cap headroom 4.17x, TTL headroom 3.57x,
    both >=2x).
  - **Phase B confirmation**: 6 runs = 3 x (0.75 + 0.82) = 4.71 h + ~0.3 h
    shared shard download/setup = **~5.0 h**; at $0.30/h -> **~$1.50**. Frozen
    **spend cap $5.50, TTL 16 h** (cap headroom 3.67x, TTL headroom 3.20x,
    both >=2x).
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Invocations (local machine; adjust names/paths as needed)

```bash
# Build frozen bundle dir + tar + meta (local; writes under %TEMP%/opencode):
python research/build_qk_conv_bundle.py \
  --out "$TEMP/opencode/qk_conv_build_tmp/bundle_final" \
  --tar "$TEMP/opencode/qk_conv_bundle.tar" \
  --meta-out "$TEMP/opencode/qk_conv_build_tmp/qk_conv_build_meta.json"

# Pod (after upload/extract to /workspace/qkconv), check env then start:
python /workspace/qkconv/check_env.py --bundle /workspace/qkconv --pins /workspace/qkconv/pins.json
bash /workspace/qkconv/start_qk_conv.sh --phase screen
# only after screen selects a candidate, launch ONLY its confirmation config:
bash /workspace/qkconv/start_qk_conv.sh --phase confirmation --candidate qkv
# or: bash /workspace/qkconv/start_qk_conv.sh --phase confirmation --candidate qk

# Pod status (helper runs StatusScript with only appended --workspace; embed --phase/--candidate):
python /workspace/qkconv/status_qk_conv.py --phase screen --workspace /workspace/qkconv
python /workspace/qkconv/status_qk_conv.py --phase confirmation --candidate qkv --workspace /workspace/qkconv
python /workspace/qkconv/status_qk_conv.py --phase confirmation --candidate qk --workspace /workspace/qkconv

# Local watcher (single-pod JSON from `lium ps <pod> --json`):
python research/qk_conv_watch.py --phase screen \
  --pod-info "$TEMP/opencode/lium_qk_conv_screen.json" \
  --out-dir "$TEMP/opencode"
python research/qk_conv_watch.py --phase confirmation --candidate qkv \
  --pod-info "$TEMP/opencode/lium_qk_conv_confirmation_qkv.json" \
  --out-dir "$TEMP/opencode"
python research/qk_conv_watch.py --phase confirmation --candidate qk \
  --pod-info "$TEMP/opencode/lium_qk_conv_confirmation_qk.json" \
  --out-dir "$TEMP/opencode"
# ... or --candidate qk for the qk confirmation config.
# Crash recovery after pod download/removal without the pod:
python research/qk_conv_watch.py --phase screen --recover-local \
  --out-dir "$TEMP/opencode"

# Standalone aggregation:
python research/qk_conv_aggregate.py --phase screen \
  --artifacts "$TEMP/opencode/qk_conv_screen_artifacts/artifacts/screen" \
  --out "$TEMP/opencode/qk_conv_screen_summary.json"
python research/qk_conv_aggregate.py --phase confirmation --candidate qkv \
  --artifacts "$TEMP/opencode/qk_conv_confirmation_qkv_artifacts/artifacts/confirmation_qkv" \
  --out "$TEMP/opencode/qk_conv_confirmation_qkv_summary.json"
```

Suggested pods: `atomzero-qkconv` (screen) and `atomzero-qkconv-confirm`
(single confirmation winner only). StartScript is
`start_qk_conv.sh` (no args -> screen; `--phase confirmation --candidate
qkv|qk` for Phase B); StatusScript is `status_qk_conv.py` (launcher appends
only `--workspace`; embed `--phase`/`--candidate` in the helper args above).

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate (`validate_config`) and frozen LF/canonical hashes +
      source manifest match schema; umbrella index validates.
- [ ] `tests/test_qk_conv.py` and `tests/test_qk_conv_screen.py` pass locally
      (CPU params, causality, init parity, exact configs, trainer flags,
      finite tiny forward/backward, screen/confirmation trust-boundary, runner
      resume/skip, watcher success/failure/timeout/removal/recovery/ASCII/
      summary tamper, bundle determinism/verification).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes
      all 43 pins; runner `--preflight-only` passes all arm compile/`--help`
      checks for screen and both confirmation configs.
- [ ] Confirm frozen seeds (20270309 screen; 20270310-12 confirmation) still
      unused at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/qkconv`,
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
