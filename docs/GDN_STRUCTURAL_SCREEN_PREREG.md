# Gated DeltaNet Structural Redesign Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter counting,
CPU tiny-batch forward checks, CPU mainline-vs-confirmed parity checks, local
bundle assembly and `py_compile`. Publishing remains local-only; this package
is not pushed or merged. This is a single-seed screen plus a pre-registered
paired confirmation only: it is **not** a release, capability, ASI/RSI or
Terminal-Bench claim. Long-context claims are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/gdn_structural_wt`
- Branch: `research/gdn-structural-screen` (local only; no push, no merge)
- Base commit: `93e12a83796cc7fbd0a6e9234607b4d1792193e4` (`agent/dev`,
  `docs(storage): record modern_deltanet confirmation FAIL archive receipt`)
- Workspace on pod: `/workspace/gdnstructural`
- Frozen files:
  - `research/gdn_structural_screen_config.json` (Phase A)
  - `research/gdn_structural_confirm_deltanet50_config.json` (Phase B candidate 1)
  - `research/gdn_structural_confirm_earlyfull_config.json` (Phase B candidate 2)
  - `research/gdn_structural_config.json` (umbrella index of both phases, arms,
    seeds and expected params)
  - `research/gdn_structural_schema.py`, `research/gdn_structural_runner.py`,
    `research/gdn_structural_aggregate.py`, `research/gdn_structural_watch.py`,
    `research/build_gdn_structural_bundle.py`
  - `tests/test_gdn_structural_screen.py`
  - This prereg document

### Frozen config hashes

| File | LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `gdn_structural_screen_config.json` | `ff12a07b1eec2b10ea9cce028af37b0475f6ca764c75395c87e221460c51854e` | `ab315ea6031f856f6a0bc3d00315f0343b0f5e8ae15ceee3b10c2f5fc7fecbf0` |
| `gdn_structural_confirm_deltanet50_config.json` | `6cd434811008469fbadbf4a56e0c1ebec1004191ac24d3e5630ff8d7fb1d8ade` | `c904bb186a6028feb539024cf09364bcaf021607deb83a96f42130b8db539876` |
| `gdn_structural_confirm_earlyfull_config.json` | `da3c39e8400f742708202b704afe2131d2bdc8b5913d792563c6774e00a3c123` | `9ae26f3519b64bb6a79cef03c0247b5073dc45cb24d878bf3e76a89e0e095df0` |
| `gdn_structural_config.json` (umbrella) | `03f9366232509226e0baa3f7792799998f9b5850d7f11e1bf97fa8ca0b78aae0` | `0b142a7658544211a2fe24afe6cb684937b28d7bc5b5b7571ce7d40f37e3dbf5` |

Frozen source manifest SHA-256 (canonical JSON of the 10 arm-source files at
base commit `93e12a83`): `c3bf08f04b026a32d39b19c16c26daac51fffb0c620332932ec7fbd2b9c65e0a`.
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/gdn_structural_bundle`
- Tar: `%TEMP%/opencode/gdn_structural_bundle.tar` — **330,404 bytes**,
  SHA-256 `86128f975749c3870bd3a5961e54672bc2462a85e79881e1b99d7abd510ea62f`
- SHA/size manifest: `%TEMP%/opencode/gdn_structural_bundle_sha256.txt`
- Build meta (exact pinned file list): `%TEMP%/opencode/gdn_structural_build_meta.json`
- `pins.json`: 43 pinned files (plus `pins.json` itself = 44 regular files in
  the tar; 3 arms x 10 source files = 30, 3 phase configs + umbrella + 5
  harness modules = 9, tokenizer = 1, generated `check_env.py` /
  `status_gdn_structural.py` / `start_gdn_structural.sh` = 3), SHA-256
  `835f8d9ff893470bf137c005cd2c1f06fdb410ab1b81479c2e4bd458ab829445`.
- Independently extracted and verified outside the worktree:
  `check_env.py --skip-cuda` ok, 43/43 pins; runner `--preflight-only` passes
  for `screen`, `confirmation --candidate deltanet50`, and
  `confirmation --candidate earlyfull` (all arm compile + trainer/eval
  `--help` flag acceptance).

## Provenance and confirmed GDN+Muon package re-verification

1. **Confirmed Gated DeltaNet75 + Muon** (worktree
   `deltanet_muon_conf_wt`, branch `research/deltanet-muon-confirmation`,
   package fix commit `bd412461`, code integration commit
   `64b7c946284e44152864e8d2bf68c55d6386f70f`, results commit `f28894c8`;
   merge branch `merge/deltanet-muon-confirmation-20261227` `c8a36403`):
   `docs/DELTANET_MUON_CONFIRMATION_RESULTS.md` PASS on paired seeds
   20261230-20261232, mean delta -0.1784858555 nats, all 6 runs VALID.
   Confirmed arm flags verified from `research/deltamuon_confirmation_config.json`
   and docs: `--linear-attn-ratio 0.75 --linear-attn-impl chunk
   --linear-attn-chunk-size 64 --optimizer muon --muon-lr 0.02
   --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
   --muon-scale standard`, `--ff 2771`, schedule `L,L,L,F,L,L,L,F`,
   **63,388,840 params** (dense 63,389,184, -344 / -0.000543%).
2. **Architecture Screen 2** (`docs/ARCHITECTURE_SCREEN_2_RESULTS.md`,
   `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_PREREG.md`): capacity-matched
   Gated DeltaNet75 (`ff=2771`, 63,388,840 params) confirmed over dense with
   frozen recipe; Screen 1 Muon on dense confirmed separately.
3. **Roadmap** `docs/ARCHITECTURE_ROADMAP_2026-12-27.md` common protocol:
   frozen 1 GB corpus shard, 8L/768/12H, seq 512, batch 32 x grad_accum 8,
   3052 steps = 400,031,744 tokens, AdamW lr 6e-4 cosine warmup 16,
   `--causal-sdpa --no-checkpoint`, 64-window held-out eval.

### Mainline flag/implementation check and parity finding

The confirmed GDN+Muon branch is **not** an ancestor of mainline `93e12a83`
(its harness/docs live on `deltanet_muon_conf_wt` / merge `c8a36403`), but the
core GDN+Muon implementation is already present on mainline:
`src/atomzero/gated_deltanet.py` and `src/atomzero/muon.py` have the **same git
blob SHA-1** at base `93e12a83` and at the confirmed code integration pin
`64b7c946` (`eed6180f...` and `19ed003f...`). Mainline
`src/atomzero/transformer.py` and `research/train_dense_lm.py` are strict
supersets (modern block/TTT/speedrun/modern-deltanet added with defaults off);
mainline accepts the exact confirmed flags `--linear-attn-ratio`,
`--linear-attn-impl`, `--linear-attn-chunk-size`, `--linear-attn-conv-kernel`,
`--hybrid-layers`, `--optimizer muon`, `--muon-lr`, `--muon-momentum`,
`--muon-ns-steps`, `--muon-wd`, `--muon-scale`, `--muon-no-nesterov`.
Mainline `--hybrid-layers F,L,L,L,F,L,L,L` overrides ratio and produces
`layer_types = full,linear,linear,linear,full,linear,linear,linear` with
63,388,840 params at ff=2771.

CPU parity tests in `tests/test_gdn_structural_screen.py` verify: identical
GDN/Muon blob pins vs `64b7c946`; extracted confirmed implementation vs
mainline produces matching tiny hybrid forward logits and identical full 63M
param counts (`63,388,840` control / `63,384,856` deltanet50 / `63,388,840`
earlyfull), and Muon parameter routing builds two groups. **No minimal port
was required**; all arms use existing mainline code at base `93e12a83` with no
modern block, no TTT and no speedrun flags. Mainline checkpoints additionally
record explicit false modern/TTT/speedrun architecture keys; the aggregate
fail-closed validates the full expected config subset and rejects any modern
block/TTT/speedrun flag enabled.

## Seed scan and documented shift

Requested seeds were screen `20270119` and paired confirmation
`20270120, 20270121, 20270122`. A 2026-12-29 scan of the main repo (tracked
and untracked text files), every `%TEMP%/opencode/*_wt` worktree, top-level
`%TEMP%/opencode` JSON/log/txt/ps1/md/tsv files, and git history (`-S`/`-G`)
found:

- **Collision (fixture risk) on 20270119**: `depth_width_wt/tests/
  test_depth_width_screen.py:696` uses `f"{CONTROL}_s20270119"` as a synthetic
  extra-run fixture directory, and `depth_width_wt/research/
  depth_width_screen_config.json` / `depth_width_screen_schema.py` mention
  `20270119` in the seed-scan fallback rule (`next block >= 20270119`). No
  real trainer config/result uses 20270119, but per the frozen fallback rule
  test-fixture references count as collisions.
- **20270120-20270122**: zero hits across all scanned roots.
- **Fallback block 20270123-20270126**: zero hits across all scanned roots and
  git history.

Pre-registered fallback rule: if any requested seed collides with any config,
result, doc, test fixture or git-history reference, select the next contiguous
unused block `>= 20270123` and document the shift before freezing. Therefore
the frozen seeds are:

- **Phase A screen seed: `20270123`** (shifted from 20270119)
- **Phase B paired confirmation seeds: `20270124, 20270125, 20270126`**
  (shifted from 20270120-20270122; identical slate in both confirmation configs)

Reserved/used seeds avoided: 20261226-20261232, 20270101-20270104,
20270105-20270107 (fixture risk), retention 20270108-20270110, 20270111
(fixture), depth-width 20270115-20270118. No seed pairing, dropping or reuse
with any earlier 63M LM run occurs.

## Frozen arms (exact flags, schedules, parameters)

All arms are Gated DeltaNet hybrid + Muon, **no modern block**, identical
frozen recipe/optimizer/eval. All arms run 8 layers, dim 768, 12 heads;
`dim % heads == 0`, `head_dim = 64` (even; RoPE-capable though RoPE is off).
The optional all-linear boundary arm is intentionally **omitted** to keep the
screen to 3 arms and the budget lean. No per-arm or post-run tuning.

| Arm | `cli_args` appended to common recipe | Schedule (`layer_types`) | `ff` | Expected params | Delta vs dense 63,389,184 |
| --- | --- | --- | ---: | ---: | ---: |
| `deltanet75_muon_control` | `--linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64 --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `L,L,L,F,L,L,L,F` (`LLLFLLLF`) | 2771 | **63,388,840** | -344 (-0.000543%) |
| `deltanet50_muon` | `--linear-attn-ratio 0.50 --linear-attn-impl chunk --linear-attn-chunk-size 64 --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `L,F,L,F,L,F,L,F` (`LFLFLFLF`) | 2871 | **63,384,856** | -4,328 (-0.006828%) |
| `deltanet75_earlyfull_muon` | `--hybrid-layers F,L,L,L,F,L,L,L --linear-attn-impl chunk --linear-attn-chunk-size 64 --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | `F,L,L,L,F,L,L,L` (`FLLLFLLL`) | 2771 | **63,388,840** | -344 (-0.000543%) |

- Confirmed Muon flags are exact: Nesterov on by default, AdamW fallback
  lr 6e-4, betas (0.9, 0.95), weight_decay 0.1; both groups follow the same
  warmup 16 + cosine schedule shape from base lrs (Muon base lr 0.02).
- `--ff` is emitted by the runner from each arm's frozen `model.ff`; trainer
  defaults for conv kernel (4) and chunk impl (`chunk`, chunk 64) are explicit
  in flags for ratio arms; earlyfull uses explicit `--hybrid-layers` override.
- Capacity math: dense baseline 63,389,184; GDN block adds +616,792 params
  per linear layer vs full attention; MLP slope 12,296 params per `ff` across
  8 layers. GDN75 (6 linear) exact equal `ff=2771.028`, nearest `ff=2771`
  gives 63,388,840 (-344). GDN50 (4 linear) exact equal `ff=2871.35`, nearest
  `ff=2871` gives 63,384,856 (-4,328). Capacity criterion fail-closed:
  `tolerance_pct = 0.5`; every arm expected/actual params must equal the exact
  frozen count and be within 0.5% of dense 63,389,184. All three arms pass
  (max deviation 0.006828%).
- Re-verified on CPU from mainline base `93e12a83`:
  `sum(p.numel() for p in TransformerLM(...).parameters())` equals
  63,388,840 (control), 63,384,856 (deltanet50), 63,388,840 (earlyfull);
  schedules parse to `LLLFLLLF`, `LFLFLFLF`, `FLLLFLLL`; finite tiny-batch CPU
  forwards pass for all arms.

## Frozen recipe, data, evaluation

Identical to confirmed Gated DeltaNet+Muon / Screen 2 and shared by every run:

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
- Agent context format, not result claims.

## Phase A — single-seed screen (config `research/gdn_structural_screen_config.json`)

- 3 arms x seed **20270123** = **3 runs**, sequential on one RTX 4090 pod,
  run order: `deltanet75_muon_control_s20270123`,
  `deltanet50_muon_s20270123`, `deltanet75_earlyfull_muon_s20270123`.
- Artifacts are phase-scoped: `artifacts/screen/<arm>_s<seed>/`; status is
  `status_screen.json`; no collision with confirmation artifacts.
- **VALID** requires strict-schema `run.json` + `eval.json` matching frozen
  config/phase/name/arm/seed/run_index, tokens 400,031,744, steps 3052, finite
  positive eval loss, windows 64, seq 512, `seen` 400,031,744, params equal
  expected exact count and inside 0.5% capacity tolerance, full expected
  eval config subset (no modern/TTT/speedrun flags), exact recipe CLI + exact
  arm cli_args (no duplicate/unexpected/forbidden flags), source commit/branch
  pins, pinned corpus sha/bytes/tokens, eval cmd pins, checkpoint metadata
  step/seen/params/config match.
- **Missing, extra, duplicate, corrupt, tampered, param/config/eval-pin
  mismatching runs => NO-DATA** (integrity_ok=false, exit 1, never selects).
  Extra directories/files in the artifacts directory are rejected fail-closed
  (only known metadata files `runner.log`, `corpus_meta.json`,
  `pod_summary.json` are allowed alongside expected run dirs). Duplicate JSON
  keys are rejected by strict loaders.
- Candidate gate: with `delta = eval_loss(candidate) - eval_loss(control)`,
  each candidate (`deltanet50` = `deltanet50_muon`, `earlyfull` =
  `deltanet75_earlyfull_muon`) **PASSES screen iff all 3 runs are VALID and
  `delta <= -0.01` nats** (equivalently `eval_loss(candidate) <=
  control_eval_loss - 0.01`). Float handling: threshold comparison is
  `delta <= -0.01 + 1e-12`; the 1e-12 nats float-representation tolerance only
  lets an exact `-0.01` boundary pass.
- Selection rule (pre-registered):
  1. Neither candidate passes => overall verdict **`NO-GO`**; no candidate
     selected; `gate_pass=false`; do not launch Phase B; retain confirmed
     `deltanet75+Muon`.
  2. Exactly one passes => that candidate is selected
     (`verdict = CANDIDATE_SELECTED`).
  3. Both pass => overall winner is the candidate with the **lower screen eval
     loss**; **practical tie-break**: if
     `|eval_loss(deltanet50_muon) - eval_loss(deltanet75_earlyfull_muon)| <=
     0.005` nats (with 1e-12 float tolerance, so the exact 0.005 boundary is a
     tie), select **`deltanet50`** (fewer slow GDN layers, expected faster).
     `tie_break_applied` and `selection_reason` are reported.
- Reported metrics: all 3 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; candidate deltas vs control in nats and bpb; both pass booleans;
  absolute loss difference; tie-break applied and reason; aggregate config
  validation/integrity status and problems.

## Phase B — paired confirmation (two pre-frozen configs, only screen winner launched)

Two frozen confirmation configs and arm sets are prepared now before any
screen result:

- `research/gdn_structural_confirm_deltanet50_config.json`: comparator
  `deltanet75_muon_control` vs candidate `deltanet50_muon` (6 runs).
- `research/gdn_structural_confirm_earlyfull_config.json`: comparator
  `deltanet75_muon_control` vs candidate `deltanet75_earlyfull_muon` (6 runs).

Both use paired seeds **20270124, 20270125, 20270126**, sequential run order
per seed comparator first then candidate (`control_s<seed>`,
`candidate_s<seed>`). **Only the screen winner's confirmation config may be
launched** (`deltanet50` winner -> `confirm_deltanet50`; `earlyfull` winner ->
`confirm_earlyfull`; screen NO-GO -> launch neither). Artifacts are phase-scoped
under `artifacts/confirmation_deltanet50/` or
`artifacts/confirmation_earlyfull/` with phase-specific `status_*.json`,
summary, manifest and watcher done/failed files so they can never collide with
screen artifacts or each other.

- **Gate (fail-closed)**: **PASS iff all 6 expected paired runs are VALID**
  (same full schema/config/param/corpus/eval pins as above) **AND all 3
  per-seed deltas `candidate_eval_loss - control_eval_loss < 0` AND
  `mean(delta) <= -0.01` nats** (`mean <= -0.01 + 1e-12` float tolerance only
  lets an exact -0.01 boundary pass). Otherwise **FAIL** if all 6 runs are
  valid, or **NO-DATA** if any run is missing/extra/duplicate/corrupt/tampered/
  param/config/eval-pin mismatching or config invalid. **NO-DATA/missing/
  duplicate/corrupt/tampered/param mismatch/config mismatch => FAIL, never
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
- **Caveats**: long-context claims are **not supported by seq 512**. The
  `deltanet50` 1:1 schedule uses four linear GDN and four full-attention layers
  (vs six linear / two full in control), so its long-context trade-off is
  untested. `earlyfull` keeps six linear / two full layers but moves full
  attention to layers 0 and 4; long-context behavior is untested. Equal-token
  held-out NLL is the gate; wall/tok/s/mem are descriptive.
- A PASS promotes the candidate (proposes it for default/follow-up lines);
  otherwise NO-GO and retain confirmed `deltanet75+Muon`. Confirmation only:
  not a release, capability, ASI/RSI or Terminal-Bench claim. No frozen-eval
  tuning; failed/invalid runs and exact counts/hashes are kept and reported.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar layout extracts directly to `/workspace/gdnstructural`:
  `arms/<arm>/...` (three arms, pinned mainline source closure),
  `data/chat_en_bpe8k.json`, `research/<configs/schema/runner/aggregate/watch>`,
  `research/arch2_confirmation_schema.py`, `check_env.py`,
  `status_gdn_structural.py`, `start_gdn_structural.sh`, `pins.json`.
- Pod-side runner selects phase with `--phase screen` or
  `--phase confirmation --candidate deltanet50|earlyfull` (or `--config`).
  It verifies all pins/config/source manifest, preflights arm compile and
  trainer/eval `--help` flag acceptance, downloads/verifies the shared shard
  once, runs only the selected config's pre-registered run order sequentially,
  writes phase-scoped `status_<phase_key>.json`, atomic run/eval/status writes,
  safe skip-valid and `--resume` on intermediate checkpoints, and final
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
- **Pod/budget plan (planning estimates only, not results; ~80k tok/s => ~5,000 s
  / ~1.39 h per run)**:
  - **Phase A screen pod**: 1x RTX 4090, 3 sequential runs ≈ 4.2 h; planning
    price $0.30/h -> estimated $1.26; **spend cap $3.50, TTL 10 h**.
  - **Phase B confirmation pod** (only screen winner config): 1x RTX 4090, 6
    sequential runs ≈ 8.4 h; estimated $2.52 at $0.30/h; **spend cap $5.50,
    TTL 16 h**.
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Invocations (local machine; adjust names/paths as needed)

```bash
# Build frozen bundle dir + tar + meta (local; writes under %TEMP%/opencode):
python research/build_gdn_structural_bundle.py \
  --out "$TEMP/opencode/gdn_structural_bundle" \
  --tar "$TEMP/opencode/gdn_structural_bundle.tar" \
  --meta-out "$TEMP/opencode/gdn_structural_build_meta.json"

# Pod (after upload/extract to /workspace/gdnstructural), check env then start:
python /workspace/gdnstructural/check_env.py --bundle /workspace/gdnstructural --pins /workspace/gdnstructural/pins.json
bash /workspace/gdnstructural/start_gdn_structural.sh screen
# only after screen selects a candidate, launch ONLY its confirmation config:
bash /workspace/gdnstructural/start_gdn_structural.sh confirmation deltanet50
# or: bash /workspace/gdnstructural/start_gdn_structural.sh confirmation earlyfull

# Pod status:
python /workspace/gdnstructural/status_gdn_structural.py --phase screen --workspace /workspace/gdnstructural
python /workspace/gdnstructural/status_gdn_structural.py --phase confirmation --candidate deltanet50 --workspace /workspace/gdnstructural

# Local watcher (single-pod JSON from `lium ps <pod> --json`):
python research/gdn_structural_watch.py --phase screen \
  --pod-info "$TEMP/opencode/lium_gdn_structural_screen.json" \
  --out-dir "$TEMP/opencode"
python research/gdn_structural_watch.py --phase confirmation --candidate deltanet50 \
  --pod-info "$TEMP/opencode/lium_gdn_structural_confirmation_deltanet50.json" \
  --out-dir "$TEMP/opencode"
# ... or --candidate earlyfull for the earlyfull confirmation config.
# Crash recovery after pod download/removal without the pod:
python research/gdn_structural_watch.py --phase screen --recover-local \
  --out-dir "$TEMP/opencode"

# Standalone aggregation:
python research/gdn_structural_aggregate.py --phase screen \
  --artifacts "$TEMP/opencode/gdn_structural_screen_artifacts/artifacts/screen" \
  --out "$TEMP/opencode/gdn_structural_screen_summary.json"
python research/gdn_structural_aggregate.py --phase confirmation --candidate deltanet50 \
  --artifacts "$TEMP/opencode/gdn_structural_confirmation_deltanet50_artifacts/artifacts/confirmation_deltanet50" \
  --out "$TEMP/opencode/gdn_structural_confirmation_deltanet50_summary.json"
```

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate (`validate_config`) and frozen LF/canonical hashes +
      source manifest match schema; umbrella index validates.
- [ ] `tests/test_gdn_structural_screen.py` passes locally (CPU params,
      schedules, trainer flags, finite tiny forward, mainline-vs-confirmed
      parity, screen/confirmation trust-boundary, runner resume/skip, watcher
      success/failure/timeout/removal/recovery/ASCII/summary tamper, bundle
      determinism/verification).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes
      all pins; runner `--preflight-only` passes all arm compile/`--help`
      checks.
- [ ] Confirm frozen seeds (20270123 screen; 20270124-26 confirmation) still
      unused at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/gdnstructural`,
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
