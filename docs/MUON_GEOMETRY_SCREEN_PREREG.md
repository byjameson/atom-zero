# Muon Update-Geometry Calibration Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter/config checks,
trainer CLI parser and optimizer metadata checks, local bundle assembly and
`py_compile`. Publishing remains local-only; this package is not pushed or
merged. This is a single-seed screen plus a pre-registered paired confirmation
only: it is **not** a release, capability, ASI/RSI or Terminal-Bench claim.
Long-context claims are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/muon_geometry_wt`
- Branch: `research/muon-geometry-screen` (local only; no push, no merge)
- Base commit: `93e12a83796cc7fbd0a6e9234607b4d1792193e4` (`agent/dev`,
  `docs(storage): record modern_deltanet confirmation FAIL archive receipt`)
- Workspace on pod: `/workspace/muongeometry`
- Bundle tar: `%TEMP%/opencode/muon_geometry_bundle.tar`
- Frozen files:
  - `research/muon_geometry_screen_config.json` (Phase A)
  - `research/muon_geometry_confirm_lr001_config.json` (Phase B candidate 1)
  - `research/muon_geometry_confirm_lr004_config.json` (Phase B candidate 2)
  - `research/muon_geometry_confirm_wd0_config.json` (Phase B candidate 3)
  - `research/muon_geometry_config.json` (umbrella index of all phases, arms,
    seeds and expected params)
  - `research/muon_geometry_schema.py`, `research/muon_geometry_runner.py`,
    `research/muon_geometry_aggregate.py`, `research/muon_geometry_watch.py`,
    `research/build_muon_geometry_bundle.py`
  - `tests/test_muon_geometry_screen.py`
  - This prereg document

### Frozen config hashes

| File | LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `muon_geometry_screen_config.json` | `8379fb2be57506d21fa723e9b45df2d58e057c4f04267a5a42af38c0ff6cf81e` | `79ad4e0faea1f65d7db503e14d01613b7653263fcdfd532a16917d451a082f5a` |
| `muon_geometry_confirm_lr001_config.json` | `49bf54a8122ab071da67686e4824163c87f969351432b6d89789a856b5f4f9cc` | `5f1b87cbfddc78523a42e436006073f56eebe946cd21c1f25e603f0c11c6161a` |
| `muon_geometry_confirm_lr004_config.json` | `a64b02fdd9b3b5bbb423fc6fa76de490d8a77d1fd8cce9c939745b51d8f0bdfa` | `f1286bb06a034899cc83386c3b7d2c7fffe3b2042ffe2d1ff099ecbf635d1f95` |
| `muon_geometry_confirm_wd0_config.json` | `56d60bfb794021226574d4ed779ec247609577db7ee248a064d3578a09baa795` | `7e3f8c3b3d73ece2cb27dc58f9f5c34849fea79bee34ee828179ba8ffdd45728` |
| `muon_geometry_config.json` (umbrella) | `723d8b3ef01a9d177d3effa2300c842ff53993e17ccd3ab0166a7502720127f8` | `192350c9620dd9910d835abbb8ecec464abbc4088cea88c92dfc0c755af1f103` |

Frozen source manifest SHA-256 (canonical JSON of the 10 source files and
four identical arm file lists at base commit `93e12a83`):
`a4412d5711e065cf573aa33738be7c755fb9c1bd57c8148eaae934db3d7ab3bb`.
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/muon_geometry_bundle`
- Tar: `%TEMP%/opencode/muon_geometry_bundle.tar` — **384,966 bytes**,
  SHA-256 `3e3b877f8fd008cd16ae015a5c35885f27340ac550ad1b8f508bfac9a471ef19`
- SHA/size manifest: `%TEMP%/opencode/muon_geometry_bundle_sha256.txt`
- Build meta (exact pinned file list):
  `%TEMP%/opencode/muon_geometry_build_meta.json`
- `pins.json`: 62 pinned files (plus `pins.json` itself = 63 regular files in
  the tar; 4 arms x 10 source files = 40, 4 phase configs + umbrella + 5
  harness modules = 10, tokenizer = 1, generated `check_env.py` + 5 status
  scripts + 5 start scripts = 11), SHA-256
  `a6dcd718b4d900e977e099ab532822b1705b6af40d765c1a9550724f1a6ed47c`.
- Independently extracted and verified outside the worktree:
  `check_env.py --skip-cuda` ok, 62/62 pins; runner `--preflight-only` passes
  for `screen`, `confirmation --candidate lr001`,
  `confirmation --candidate lr004`, and `confirmation --candidate wd0` (all
  arm compile + trainer/eval `--help` flag acceptance); independent
  `--verify-tar` passes; deterministic rebuild produces byte-identical tar.

## Provenance and confirmed Modern+Muon baseline

**Best confirmed 63M baseline is Modern+Muon** (`docs/MODERN_MUON_COMBO.md`,
`docs/MODERN_MUON_CONFIRMATION_PREREG.md`,
`docs/MODERN_MUON_CONFIRMATION_RESULTS.md`): 3-seed paired confirmation PASS on
fresh seeds `20261227`, `20261228`, `20261229` (all 6 paired runs VALID).
Candidate `modern_muon` vs paired modern-block AdamW baseline:
per-seed losses `20261227`: `3.1071103439` / `2.9451773800`; `20261228`:
`3.1028023548` / `2.9505883679`; `20261229`: `3.0975624099` /
`2.9484668858`; per-seed deltas `[-0.1619329639, -0.1522139870,
-0.1490955241]` nats, mean delta **-0.1544141583 nats** (dz -23.06). The
confirmed candidate mean eval loss over the 3 confirmed seeds is
**2.9480775446** nats; exact confirmed 3-seed mean for the Modern+Muon recipe
used as the best-baseline reference (old pre-throughput-fix pod ~106.6k tok/s,
~3,750 s/run). Modern+Muon exact flags (verified from the confirmed config
`research/modernmuon_confirmation_config.json` and results docs):

```text
--modern-block
--optimizer muon
--muon-lr 0.02
--muon-momentum 0.95
--muon-ns-steps 5
--muon-wd 0.1
--muon-scale standard
```

Confirmed architecture: Modern block preset (RoPE, RMSNorm, SwiGLU, QK-norm,
value residual, gated attention), 8 layers, dim 768, 12 heads, `ff=2048`,
`max_seq=512`, `causal_sdpa=true`, **63,027,047 params** (-362,137 /
-0.571291% vs dense reference 63,389,184), `logit_softcap=0.0`,
`modern_deltanet=false`, `linear_attn_ratio=0.0`, TTT/speedrun flags false.
Muon routes 48 tensors / 56,696,832 params (all 2D hidden matrices including
SwiGLU gate/up/down and 2D `attn_gate.weight`) while AdamW handles 65 tensors
/ 6,330,215 params (tied embedding/head, RMSNorm/QK-norm scales, biases,
scalar value gates). The dense reference baseline is 63,389,184 params.

### Config-only proof (no model code change)

This package is **config-only**: every arm uses the identical pinned 10-file
mainline source closure at base commit `93e12a83`; the worktree adds only
harness/config/test/doc files and changes no `src/atomzero/` or trainer/eval
code. All four arms have identical `expected_config_subset` (the exact
`TransformerLM.config_dict()` for the Modern preset at `ff=2048`), identical
model spec and identical parameter count 63,027,047; only one Muon optimizer
CLI flag differs per candidate. CPU tests verify exact parameter count, config
dict equality, Muon parameter routing, trainer CLI parsing, and live
optimizer/checkpoint metadata for every arm.

## Seed scan and documented shift

Requested seeds (per task example block) were screen `20270127` and paired
confirmation `20270128, 20270129, 20270130`. A 2026-12-29 strict
bounded-reference scan of the main repo (tracked and untracked text files), all
52 other `%TEMP%/opencode/*_wt` worktrees (53 roots total, excluding the new
`muon_geometry_wt`), top-level `%TEMP%/opencode` config/log/txt/ps1/md/tsv
files, and git history across all refs (3,684 commits) using bounded regex
`(^|[^0-9])seed([^0-9]|$)` for `20270127-20270203` found:

- **20270127, 20270128, 20270130**: zero bounded hits.
- **20270129**: exactly one bounded textual hit, in the GDN structural
  package's descriptive scan-range string `fallback block 20270123-20270129`
  (`gdn_structural_wt/research/gdn_structural_schema.py` and configs, commit
  `deb8c1eb`). It is not assigned to any run, but the strict zero-hit rule
  counts descriptive references; no downstream fixture or config assigns it.
- **Fallback block `20270131-20270203`**: zero bounded hits across all scanned
  roots and git history.

Pre-registered fallback rule: if any requested seed has any bounded reference
(including a descriptive scan-range string), select the next contiguous unused
4-seed block `>= 20270127` with zero bounded hits and document the shift
before freezing. Therefore the frozen seeds are:

- **Phase A screen seed: `20270131`** (shifted from `20270127`)
- **Phase B paired confirmation seeds: `20270201, 20270202, 20270203`**
  (shifted from `20270128-20270130`; identical slate in all three confirmation
  configs)

Reserved/used seeds avoided: `20261226-20261232`, `20270101-20270104`,
`20270105-20270107` (fixture risk), modern retention `20270108-20270110`,
`20270111` (fixture), depth-width `20270115-20270118`, `20270119` (fixture),
GDN structural `20270123-20270126`. No seed pairing, dropping or reuse with
any earlier 63M LM run occurs. No downstream fixture collision with
`20270131-20270203` was found.

## Frozen arms (exact flags, parameters)

All four arms: exact confirmed Modern+Muon architecture (`--modern-block`,
8L/dim 768/12H/`ff=2048`, 63,027,047 params), identical frozen recipe, corpus,
tokenizer, eval and source commit. One Muon flag differs per candidate; no
tuning, no other flag changes.

| Arm | `cli_args` appended to common recipe | `muon_lr` | `muon_wd` | Expected params |
| --- | --- | ---: | ---: | ---: |
| `modern_muon_control` | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 0.02 | 0.1 | **63,027,047** |
| `modern_muon_lr001` | `--modern-block --optimizer muon --muon-lr 0.01 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 0.01 | 0.1 | **63,027,047** |
| `modern_muon_lr004` | `--modern-block --optimizer muon --muon-lr 0.04 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | 0.04 | 0.1 | **63,027,047** |
| `modern_muon_wd0` | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.0 --muon-scale standard` | 0.02 | 0.0 | **63,027,047** |

- Exact confirmed Muon flags are the control; Nesterov on by default, AdamW
  fallback group lr 6e-4, betas (0.9, 0.95), weight_decay 0.1; both groups
  follow the same warmup 16 + cosine schedule shape from their base lrs.
- Capacity criterion fail-closed: `baseline_params = 63,389,184` (dense
  reference), `tolerance_pct = 1.0`; every arm's expected_params and actual
  eval/run/checkpoint params must equal **63,027,047** exactly and lie within
  1.0% of dense (-0.571291%). Muon hyperparameters do not change parameter
  count; candidate vs control delta is exactly 0 params.
- Checkpoints must carry runtime `optimizer_name="muon"` and matching
  `optimizer_config` (`muon_lr`, momentum 0.95, NS steps 5, Nesterov true,
  `muon_wd`, scale standard; AdamW fallback betas 0.9/0.95, eps 1e-8,
  weight_decay 0.1), `base_lr=0.0006` and `warmup=16`, validated fail-closed
  by the runner and schema.

## Frozen recipe, data and evaluation

Identical to the confirmed Modern+Muon package and shared by every run:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 B,
  SHA-256 `76503c41...bb7b0e`), fetched once per pod by HTTP Range and verified
  fail-closed for size, vocab range, token count and pinned shard SHA-256
  **`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`**.
- **Data split**: first 781,312 non-overlapping 513-token chunks train;
  validation is the last 64 chunks.
- **Recipe**: seq 512, batch 32, grad_accum 8, tokens_per_step 131,072,
  **3052 steps = 400,031,744 tokens**; AdamW fallback lr 6e-4, Muon base lr
  per arm (control 0.02), betas 0.9/0.95, wd 0.1, cosine warmup 16,
  log_every 20, val_every 100 (trainer built-in 16-window limit), save_every
  500, `causal_sdpa=true`, `gradient_checkpointing=false`
  (`--causal-sdpa --no-checkpoint`), vocab 8192, no `--val-chunks` override.
- **Gate evaluation**: `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` atomically promoted to `eval.json`. Metric:
  main next-token `loss` over the last 64 held-out windows. Missing/alias
  metrics, non-finite/non-positive loss, wrong params/step/seen/windows/seq,
  optimizer metadata or config mismatch are fail-closed NO-DATA.

## Phase A — single-seed screen (`muon_geometry_screen_config.json`)

- 4 arms x seed **20270131** = **4 runs**, sequential on one RTX 4090 pod in
  order: `modern_muon_control_s20270131`, `modern_muon_lr001_s20270131`,
  `modern_muon_lr004_s20270131`, `modern_muon_wd0_s20270131`.
- Artifacts are phase-scoped: `artifacts/screen/<arm>_s<seed>/`; status is
  `status_screen.json`; no collision with confirmation artifacts.
- **VALID** requires strict-schema `run.json` + `eval.json` matching frozen
  config/phase/name/arm/seed/run_index, tokens 400,031,744, steps 3052, finite
  positive eval loss/ppl, non-negative bpb, windows 64, seq 512, `seen`
  400,031,744, params equal expected exact 63,027,047 and inside 1.0% capacity
  tolerance, full 28-key Modern `expected_config_subset` (modern_block true,
  all six features true, ff=2048, no modern_deltanet/TTT/speedrun), exact
  recipe CLI + exact arm cli_args (no duplicate/unexpected/forbidden flags),
  source commit/branch pins, pinned corpus sha/bytes/tokens, eval cmd pins,
  checkpoint step/seen/params/config/optimizer metadata match.
- **Missing, extra, duplicate, corrupt, tampered, param/config/optimizer/
  eval-pin mismatching runs => NO-DATA** (`integrity_ok=false`, exit 1, never
  selects). Extra directories/files in the artifacts directory are rejected
  fail-closed (only known metadata files `runner.log`, `corpus_meta.json`,
  `pod_summary.json` allowed alongside expected run dirs). Duplicate JSON keys
  rejected by strict loaders.
- Candidate gate: with `delta = eval_loss(candidate) - eval_loss(control)`,
  each candidate (`lr001` = `modern_muon_lr001`, `lr004` =
  `modern_muon_lr004`, `wd0` = `modern_muon_wd0`) **PASSES screen iff all 4
  runs are VALID and `delta <= -0.01` nats** (float handling:
  `delta <= -0.01 + 1e-12`; the 1e-12 tolerance only lets an exact -0.01
  boundary pass).
- Selection rule (pre-registered):
  1. No candidate passes => overall verdict **`NO-GO`**; no candidate selected;
     `gate_pass=false`; launch no Phase B pod; retain confirmed Modern+Muon
     control (lr 0.02, wd 0.1).
  2. Exactly one passes => that candidate is selected
     (`verdict=CANDIDATE_SELECTED`).
  3. Multiple pass => select the candidate with the **lowest screen eval
     loss**. **Practical tie-break**: if two or more passing candidates are
     within `<= 0.005` nats (inclusive, with 1e-12 tolerance) of the lowest
     passing screen eval loss, restrict to that tied-lowest passing set and
     select the first candidate in the frozen conservative priority order
     **`lr001 > lr004 > wd0`**. Justification: prefer a learning-rate change
     over removing weight decay entirely (preserves nonzero decoupled
     regularization on Muon-hidden matrices), and between LR changes prefer
     the conservative lower LR `0.01` (0.5x confirmed base, smaller update
     steps) over higher LR `0.04` (2x). `tie_break_applied`,
     `passing_candidates`, `tied_candidates` and `selection_reason` are
     reported.
- Reported metrics: all 4 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; candidate deltas vs control in nats and bpb; all pass booleans;
  abs loss spread; tie-break applied/tied set/reason; aggregate config
  validation/integrity status and problems.

## Phase B — paired confirmation (three pre-frozen configs, only winner launched)

Three frozen confirmation configs and arm sets are prepared before any screen
result:

- `research/muon_geometry_confirm_lr001_config.json`: comparator
  `modern_muon_control` vs candidate `modern_muon_lr001` (6 runs).
- `research/muon_geometry_confirm_lr004_config.json`: comparator
  `modern_muon_control` vs candidate `modern_muon_lr004` (6 runs).
- `research/muon_geometry_confirm_wd0_config.json`: comparator
  `modern_muon_control` vs candidate `modern_muon_wd0` (6 runs).

All use paired seeds **20270201, 20270202, 20270203**, sequential order per
seed comparator first then candidate (`control_s<seed>`,
`candidate_s<seed>`). **Only the screen winner's confirmation config may be
launched** (`lr001` winner -> `confirm_lr001`; `lr004` winner ->
`confirm_lr004`; `wd0` winner -> `confirm_wd0`; screen NO-GO -> launch
none). Artifacts are phase-scoped under
`artifacts/confirmation_{lr001,lr004,wd0}/` with phase-specific
`status_*.json`, summary, manifest and watcher done/failed files so they can
never collide with screen artifacts or each other.

- **Gate (fail-closed)**: **PASS iff all 6 expected paired runs are VALID**
  (same full schema/config/optimizer-metadata/param/corpus/eval pins as above)
  **AND all 3 per-seed deltas `candidate_eval_loss - control_eval_loss < 0`
  AND `mean(delta) <= -0.01` nats** (`mean <= -0.01 + 1e-12` float tolerance
  only lets an exact -0.01 boundary pass). Otherwise **FAIL** if all 6 runs
  are valid, or **NO-DATA** if any run is missing/extra/duplicate/corrupt/
  tampered/param/config/eval-pin mismatching or config invalid.
  **NO-DATA/missing/duplicate/corrupt/tampered/optimizer/param/config mismatch
  => FAIL, never promote.** Seeds are never dropped; no outcome-driven reruns
  or per-arm tuning; technical retries reuse identical flags with `--resume`.
- A strong mean cannot rescue a non-negative seed; all-negative deltas cannot
  pass if mean > -0.01.
- Reported per seed/aggregate: eval loss, ppl, bpb, params/capacity match,
  per-seed deltas and bpb deltas, mean, sample sd (ddof=1), min, max, paired
  Cohen's dz (`mean/sd`; None for sd=0 or <2 deltas), mean comparator/candidate
  losses, wall/tok/s/peak-memory means and ratios (**descriptive only**, not
  gate inputs), all gate conditions, no-data run ids, exact config/manifest
  pins.
- **Caveats**: long-context claims are **not supported by seq 512**.
  Config-only optimizer calibration on the confirmed Modern+Muon backbone;
  no model code changes. Equal-token held-out NLL is the gate; wall/tok/s/mem
  are descriptive. A PASS promotes the candidate for follow-up; otherwise
  retain confirmed Modern+Muon. Confirmation only: not a release, capability,
  ASI/RSI or Terminal-Bench claim. No frozen-eval tuning; failed/invalid runs
  and exact counts/hashes are kept and reported.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar extracts directly to `/workspace/muongeometry`:
  `arms/<arm>/...` (four arms, pinned mainline source closure),
  `data/chat_en_bpe8k.json`, `research/<configs/schema/runner/aggregate/watch>`,
  `research/arch2_confirmation_schema.py`, `check_env.py`,
  generic `status_muon_geometry.py` / `start_muon_geometry.sh`, per-phase
  generated `status_muon_geometry_<phase_key>.py` and
  `start_muon_geometry_<phase_key>.sh` (phase/candidate args embedded so the
  launcher helper can run `bash STARTSCRIPT` with no args and
  `python STATUSSCRIPT --workspace WS`), `pins.json`.
- Pod-side runner selects phase with `--phase screen` or
  `--phase confirmation --candidate lr001|lr004|wd0` (or `--config`). It
  verifies all pins/config/source manifest, preflights arm compile and
  trainer/eval `--help` flag acceptance, downloads/verifies the shared shard
  once, runs only the selected config's pre-registered run order sequentially,
  writes phase-scoped `status_<phase_key>.json`, atomic run/eval/status writes,
  safe skip-valid and `--resume` on intermediate checkpoints, and final
  `state=done` only after every expected run re-validates including checkpoint
  optimizer/architecture metadata. Artifacts from screen and all confirmation
  candidates never collide.
- Local watcher selects the same phase/candidate config (4 phase keys),
  clears stale done/failed/summary/aggregate logs, polls remote status +
  driver liveness, requires exact `state=done` with all expected runs,
  verifies all expected remote run/eval/log files **and final non-empty
  `ckpt/model.pt`** exist before download, downloads the phase artifacts tar
  via scp (checkpoint weights excluded), safely extracts (rejects
  traversal/links/devices), hashes a manifest recording pod identity, validates
  all expected run/eval pairs locally with the same fail-closed schema as the
  aggregate, **only then** destroys the pod with
  `lium rm --name-only <huid> -y` retries and exact `lium ps --json` identity
  absence verification, runs the phase aggregate, and writes phase-specific
  done JSON only if aggregate rc=0 and summary identity/integrity/verdict/gate
  all validate. On any failure/timeout it clears stale done/summary, writes
  failed JSON, attempts pod removal, and never reports done. Console output is
  cp1254/ASCII-safe.
- **Return-code semantics**: watcher exit code is 0 whenever the run produced
  valid data and the aggregate rc=0, including a valid screen `NO-GO` and a
  valid confirmation `FAIL` (both are valid outcomes and write done JSON with
  `verdict=NO-GO`/`FAIL`, `gate_pass=false`). Nonzero exit is reserved for
  integrity/NO-DATA failures, pod/download/aggregate failures and timeouts.
- **Timeout cleanup policy**: watcher timeout equals the frozen TTL (10 h
  screen, 16 h confirmation). On runner failure, driver death, missing remote
  files, tar/scp/aggregate failure/timeout, or watch timeout the watcher
  removes the pod (retries + exact `lium ps --json` absence check) and writes
  failed JSON — no idle pods are left running. Final checkpoints stay on the
  pod only until download+validation succeed.
- **Recovery**: `--recover-local` skips SSH/download and recovers aggregate +
  done from existing extracted artifacts + manifest, re-verifying every
  manifest file hash, local artifact schema, manifest pod identity, and exact
  pod absence via `lium ps --json` (or removing the pod if still present). If
  SSH fails during polling and `lium ps --json` proves the exact pod is absent,
  the watcher recovers from local artifacts+manifest if present (same pod
  identity required), else fails closed. A watcher crash after pod removal is
  thus recoverable without the pod.
- **Pod/budget plan (planning estimates only, not results; ~176-180k tok/s
  -> ~38 min/run)**:
  - **Phase A screen pod**: 1x RTX 4090, 4 sequential runs; planning estimate
    ~2,300 s (~0.64 h) per run including shared shard download, 64-window eval
    and overhead -> ~2.56 h total, estimated **$0.77** at $0.30/h.
    **Spend cap $3.50, TTL 10 h**. TTL 10 h at $0.30/h = $3.00 effective max
    rental window, so **TTL binds** below the $3.50 cap; both frozen.
  - **Phase B confirmation pod** (only screen winner config): 1x RTX 4090,
    6 sequential runs ≈ 3.84 h, estimated **$1.15** at $0.30/h.
    **Spend cap $5.50, TTL 16 h**. TTL 16 h at $0.30/h = $4.80 effective max
    rental window, so **TTL binds** below the $5.50 cap; both frozen.
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Invocations (local machine; adjust names/paths as needed)

```powershell
# Build frozen bundle dir + tar + meta + SHA manifest (local; no GPU):
python research/build_muon_geometry_bundle.py `
  --out "$env:TEMP\opencode\muon_geometry_bundle" `
  --tar "$env:TEMP\opencode\muon_geometry_bundle.tar" `
  --meta-out "$env:TEMP\opencode\muon_geometry_build_meta.json" `
  --sha256-out "$env:TEMP\opencode\muon_geometry_bundle_sha256.txt"

# Independent tar verifier (no worktree HEAD needed):
python research/build_muon_geometry_bundle.py `
  --verify-tar "$env:TEMP\opencode\muon_geometry_bundle.tar" `
  --meta-out "$env:TEMP\opencode\muon_geometry_build_meta.json" `
  --sha256-out "$env:TEMP\opencode\muon_geometry_bundle_sha256.txt"

# Phase A launch (one 1x RTX 4090 pod, cap $3.50, TTL 10h), using the proven
# helper script; StartScript/StatusScript embed phase args (no extra args):
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-muongeometry" `
  -TarPath "$env:TEMP\opencode\muon_geometry_bundle.tar" `
  -RemoteWs "/workspace/muongeometry" `
  -StartScript "start_muon_geometry_screen.sh" `
  -StatusScript "status_muon_geometry_screen.py" `
  -InfoPath "$env:TEMP\opencode\lium_muon_geometry_screen.json" `
  -Ttl "10h" -Budget "3.50"

# Phase A watcher (after pod is ready):
python research/muon_geometry_watch.py --phase screen `
  --pod-info "$env:TEMP\opencode\lium_muon_geometry_screen.json" `
  --out-dir "$env:TEMP\opencode"

# Phase B: ONLY after screen selects a winner, launch ONLY its confirmation
# config. Example for lr001 (replace lr001 with lr004 or wd0 for the winner):
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-muongeometry-lr001" `
  -TarPath "$env:TEMP\opencode\muon_geometry_bundle.tar" `
  -RemoteWs "/workspace/muongeometry" `
  -StartScript "start_muon_geometry_confirmation_lr001.sh" `
  -StatusScript "status_muon_geometry_confirmation_lr001.py" `
  -InfoPath "$env:TEMP\opencode\lium_muon_geometry_confirmation_lr001.json" `
  -Ttl "16h" -Budget "5.50"

python research/muon_geometry_watch.py --phase confirmation --candidate lr001 `
  --pod-info "$env:TEMP\opencode\lium_muon_geometry_confirmation_lr001.json" `
  --out-dir "$env:TEMP\opencode"

# Crash recovery after pod download/removal without the pod:
python research/muon_geometry_watch.py --phase screen --recover-local `
  --out-dir "$env:TEMP\opencode"

# Standalone aggregation:
python research/muon_geometry_aggregate.py --phase screen `
  --artifacts "$env:TEMP\opencode\muon_geometry_screen_artifacts\artifacts\screen" `
  --out "$env:TEMP\opencode\muon_geometry_screen_summary.json"
python research/muon_geometry_aggregate.py --phase confirmation --candidate lr001 `
  --artifacts "$env:TEMP\opencode\muon_geometry_confirmation_lr001_artifacts\artifacts\confirmation_lr001" `
  --out "$env:TEMP\opencode\muon_geometry_confirmation_lr001_summary.json"
```

Pod-side manual commands (after extract to `/workspace/muongeometry`):

```bash
python /workspace/muongeometry/check_env.py --bundle /workspace/muongeometry --pins /workspace/muongeometry/pins.json
bash /workspace/muongeometry/start_muon_geometry.sh screen
bash /workspace/muongeometry/start_muon_geometry_confirmation_lr001.sh
python /workspace/muongeometry/status_muon_geometry_confirmation_lr001.py --workspace /workspace/muongeometry
```

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate (`validate_config`) and frozen LF/canonical hashes +
      source manifest match schema; umbrella index validates.
- [ ] `tests/test_muon_geometry_screen.py` passes locally (CPU params,
      config-only proof, trainer flags/optimizer metadata, finite tiny
      forward, screen/confirmation trust-boundary, tie-break/boundaries,
      runner resume/skip, watcher success/failure/timeout/removal/recovery/
      ASCII/summary tamper, bundle determinism/verification/generated scripts).
- [ ] Bundle tar builds deterministically; independent `--verify-tar` passes;
      extracted `check_env.py --skip-cuda` passes all 62 pins; runner
      `--preflight-only` passes screen and all three confirmation configs.
- [ ] Confirm frozen seeds (20270131 screen; 20270201-20270203 confirmation)
      still unused at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/muongeometry`,
      `check_env` ok, single phase per pod; screen winner only for Phase B.
- [ ] Remote completion requires state=done, all expected run/eval pairs,
      non-empty final checkpoints and logs; watcher validates locally before
      pod removal; removal verified by exact `lium ps --json` identity absence;
      done JSON only after aggregate rc=0 + valid summary; failed/timeout
      clears done/summary, writes failed JSON and cleans up pod; valid screen
      NO-GO and valid confirmation FAIL still write done JSON with rc=0.
- [ ] Report per-seed deltas, mean, sample sd, dz, mean losses, wall/tok/s/mem
      (descriptive), params/capacity, integrity/problems; no capability,
      release, ASI/RSI or Terminal-Bench claim; note seq 512 long-context
      limitations; no post-run tuning.

**Freeze attestation:** No GPU training occurred at freeze time; no Lium pod
was launched; all checks above except the GPU execution itself are local CPU
tests/commands. No result is claimed by this pre-registration.
