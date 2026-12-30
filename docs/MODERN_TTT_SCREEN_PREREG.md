# Modern+Muon + TTT Residual Stack Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter counting,
CPU model-construction/config-parity checks, CPU tiny-batch forward/backward
checks, synthetic aggregate gate tests, fail-closed runner/watcher tests,
local bundle assembly and isolated extracted-bundle preflight. Publishing
remains local-only; this package is not pushed or merged. This is a
single-seed screen plus pre-registered paired confirmation only: it is **not**
a release, capability, ASI/RSI or Terminal-Bench claim. Long-context claims
are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_ttt_wt`
- Branch: `research/modern-ttt-screen` (local only; no push, no merge)
- Base commit: `c0cb77b25613469218684a82861445c48198a8c4` (`agent/dev`)
- Source/feature commit (pinned source closure): `1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e`
  (`fix(ttt): preserve trunk init RNG for paired residual TTT arms`)
- Workspace on pod: `/workspace/modernttt`
- Harness / round tags: `modern_ttt` / `modern_ttt_screen_v1` /
  `modern_ttt_confirmation_v1`
- Frozen configs:
  - `research/modern_ttt_screen_config.json` (Phase A)
  - `research/modern_ttt_confirm_ttt_2l_config.json` (Phase B candidate 1)
  - `research/modern_ttt_confirm_ttt_4l_config.json` (Phase B candidate 2)
  - `research/modern_ttt_config.json` (umbrella index)
- Harness modules: `research/modern_ttt_schema.py`,
  `research/modern_ttt_runner.py`, `research/modern_ttt_aggregate.py`,
  `research/modern_ttt_watch.py`,
  `research/build_modern_ttt_bundle.py`,
  `research/modern_ttt_seed_scan.json`,
  `research/arch2_confirmation_schema.py` (shared generic validator).
- Tests: `tests/test_modern_ttt_feature.py`,
  `tests/test_modern_ttt_package.py` (plus existing TTT tests).
- Generated pod-side static scripts (written into bundle by builder):
  `check_env.py`, `status_modern_ttt.py`, `start_modern_ttt.sh`, and
  per-phase wrappers `status_modern_ttt_screen.py`,
  `status_modern_ttt_confirmation_ttt_2l.py`,
  `status_modern_ttt_confirmation_ttt_4l.py`,
  `start_modern_ttt_screen.sh`,
  `start_modern_ttt_confirmation_ttt_2l.sh`,
  `start_modern_ttt_confirmation_ttt_4l.sh`.

### Frozen config hashes

| File | Raw/LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `modern_ttt_screen_config.json` | `f01e175cdbb2dd085ad073115a3f4642a3b528a4648597ab96a12ae74848f1fc` | `c27e4d2013e8c4c9a7582857bd9424f9a3cd2594078285785a31c381c6b50484` |
| `modern_ttt_confirm_ttt_2l_config.json` | `f6f8642a81978ef0a366603f9d24767282382da4114277d263186f1d279a0a18` | `1987c97667a35397dfd4104a1152d943001ed34a57728dafc11b8e716b827cce` |
| `modern_ttt_confirm_ttt_4l_config.json` | `05159fdd71f862995ac98ec96c7d655297d8c2515bd3344fe60aab143034c4a2` | `120099dfb380375a69afe5e7b35d3b3aa5250f7b35401b6ad2426bf324f234af` |
| `modern_ttt_config.json` (umbrella) | `a53d95c79376abad5ade93d7b9ab2c99ef79f34a03132aff7ff8d53b6e02d309` | `3d4c28225cf97892d73f77b1757b7f389e44bdd21f423fc4d0f2c3936f3df8c4` |

Frozen source manifest SHA-256 (canonical JSON of the 12 arm-source files at
source commit `1e6f424f`): `f3a81d66be3193607b2991ed0d153be4a8e17dbe1a0782ecf7e3291ba3678efe`.
The source closure includes `src/atomzero/jepa_lm.py` and `src/atomzero/jepa.py`
required by the updated trainer imports at base commit `c0cb77b2`; all 12
files are pinned per arm (identical closure for all three arms).
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/modern_ttt_bundle`
- Tar: `%TEMP%/opencode/modern_ttt_bundle.tar` - **418,043 bytes**,
  SHA-256 `55f1aae9322a33d48689ec892569662123f4af3e54fc551e45ea51b93b130fb0`
- SHA/size manifest: `%TEMP%/opencode/modern_ttt_bundle_sha256.txt`
- Build meta: `%TEMP%/opencode/modern_ttt_build_meta.json`; `pins.json`:
  **56 pinned files** (+ `pins.json` itself = 57 tar members), SHA-256
  `a80e8f20764ddd1db3b4b42fa3f0cd870dc53df8da68b637081ac6bae4232ad5`
  (3 arms x 12 source files = 36, 3 phase configs + umbrella + 6 harness/
  receipt modules = 10, tokenizer = 1, generated check_env/status/start +
  per-phase wrappers = 9).
- Deterministic rebuild byte-identical (two independent rebuilds produced the
  same 418,043-byte tar SHA-256 and identical `pins.json`); extracted
  outside the worktree: `check_env.py --skip-cuda` ok, **56/56 pins**; runner
  `--preflight-only` ok for `screen`, `confirmation --candidate ttt_2l`, and
  `confirmation --candidate ttt_4l` with exact arm compile + trainer/eval
  `--help` + CPU model construction params 63,027,047 / 63,022,463 /
  63,017,879, zero config_dict mismatches, and TTT same-geometry trunk init
  RNG parity true.

## Motivation and provenance

The confirmed 63M backbone on `agent/dev` is **Modern block + Muon**:
8 layers, dim 768, 12 heads, ff 2048, 63,027,047 params, trained with the
confirmed Modern preset (`--modern-block`) and confirmed Muon flags
(`--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5
--muon-wd 0.1 --muon-scale standard`). The frozen 63M recipe is identical to
the confirmed Modern+Muon packages: 3,052 steps x batch 32 x grad_accum 8 x
seq 512 = 400,031,744 tokens, pinned 1 GB corpus-v6 shard SHA-256
`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`, cosine
warmup 16, causal SDPA, no gradient checkpointing, last-64-window held-out
eval (`research/eval_pretrain.py`).

This branch tests whether adding the existing opt-in **residual causal TTT
fast-weight memory** stack (TTT-Linear chunk-32 delta rule) on top of
Modern+Muon improves held-out loss at matched capacity and identical
training recipe/optimizer/flags. The TTT residual arm (`ttt_res_e2`, layers
0,2,4,6) previously confirmed on dense AdamW (-0.0821 nats); it has not been
tested with Modern+Muon. TTT is the only large standalone architecture
mechanism still untested on Modern+Muon (parallel GDN and Modern+GDN did not
stack additively); the expected result is high-variance and TTT is slow
(2-3x wall).

### TTT residual specification (frozen; no tuning)

TTT flags match the confirmed Architecture Screen 2 `ttt_res_e2`
implementation and defaults:

- `src/atomzero/ttt_memory.py` unchanged from base commit `c0cb77b2`
  (pinned): `TTTLinearMemory(dim=768, heads=12, chunk_size=32, eps=1e-6,
  learnable_init=True)` with `in_norm`, `q_proj`, `k_proj`, `v_proj`,
  `beta_proj` (per-token/per-head inner learning rate), `gate_proj`
  (per-token/per-channel output gate), `out_norm`, `out_proj`, and learned
  zero-initialized `init_state` `(heads, head_dim, head_dim)`; beta/gate
  biases reset to -2.0 after init.
- Mode `residual`: after each selected block's attention + SwiGLU MLP, the
  hidden state gets `x = x + ttt(x)`; attention and MLP are retained.
- Selected layers are 0-indexed: `ttt_2l` uses `--ttt-layers 0,4`;
  `ttt_4l` uses `--ttt-every 2` (layers 0,2,4,6). `--ttt-heads 12` matches
  the confirmed model-heads default; `--ttt-eps` default 1e-6; learnable
  init default on.
- **Trunk-init RNG preservation fix (`1e6f424f`)**: `TransformerLM` now
  builds and initializes the default-off trunk exactly as control first,
  then attaches TTT branches after trunk init while saving/restoring the
  RNG state around attachment (`self.blocks[idx].ttt = branch`). TTT
  parameters keep the same distributions (linear weights normal std 0.02
  via `_init`, LayerNorm defaults, zero `init_state`, beta/gate biases -2.0)
  and `state_dict` keys are unchanged (`blocks.<idx>.ttt.*`). For identical
  geometry, control and TTT arms have bit-identical shared trunk tensors and
  identical post-construction RNG state. Default-off behavior is bit-identical
  to base commit `c0cb77b2`. For the frozen ff-adjusted arms (ff=1721/1394)
  shared trunk parameters up to the first MLP width change match, while the
  different SwiGLU ff widths necessarily change subsequent global RNG draws as
  in prior ff-matched packages; this is documented and not hidden.
- **Muon routing**: unchanged generic rule routes all 2D hidden matrices to
  Muon, including TTT `q_proj/k_proj/v_proj/gate_proj/out_proj/beta_proj`
  weights (6 matrices per TTT layer, 12 for ttt_2l, 24 for ttt_4l);
  embeddings/tied head, all norms/biases, TTT 3D `init_state`, and 1D
  parameters stay on AdamW. With TTT off, baseline routing is unchanged.

### CPU parameter audit and discrepancies vs synthesis planning

All parameter counts and `config_dict()` values were independently verified
on CPU by constructing the exact models from the frozen CLI/model configs:

- `modern_muon_control`: ff=2048 -> **63,027,047** params
  (-362,137 / -0.571291% vs dense 63,389,184).
- TTT addition per selected layer: 5*768*768 (q/k/v/gate/out weights) +
  768*12+12 (beta_proj weight+bias) + 768 (gate_proj bias) + 4*768
  (in_norm/out_norm weights+biases) + 12*64*64 (init_state) = **3,011,340**
  params/layer.
- `ttt_2l` (`--ttt-layers 0,4`, ff=1721): TTT +6,022,680; SwiGLU
  ff 2048->1721 removes 24*768*327 = 6,027,264; net **-4,584** params ->
  **63,022,463** (-0.007273% vs control; -0.578523% vs dense 63,389,184).
  Matches the synthesis planning estimate.
- `ttt_4l` (`--ttt-every 2`, layers 0,2,4,6, ff=1394): TTT +12,045,360;
  SwiGLU ff 2048->1394 removes 24*768*654 = 12,054,528; net **-9,168**
  params -> **63,017,879** (-0.014546% vs control; -0.585755% vs dense
  63,389,184).
  **Discrepancy documented:** the synthesis report's planning estimate
  63,019,799 is not achievable at any integer ff (it differs by 1,920; one
  ff step = 18,432 params). CPU-verified exact count is 63,017,879. ff=1394
  is the nearest valid integer ff to control (ff=1395 gives 63,036,311,
  overshooting by +9,264 vs -9,168 for ff=1394); no ff tuning beyond nearest
  match was performed.
- Capacity criterion fail-closed: `baseline_params=63,389,184` (dense
  reference), `tolerance_pct=1.0` (proven Modern+Muon package convention;
  control itself is -0.571291% from dense). Every arm's expected_params must
  equal its exact CPU-verified count and every actual
  eval.json/run.json/checkpoint param count must equal expected_params
  exactly and lie within 1.0% of dense baseline 63,389,184. Paired deltas vs
  control are reported (-4,584 and -9,168), not tuning gates. No tolerance
  was loosened relative to confirmed Modern+Muon packages.

## Fresh seed slate, collision and fail-closed shift (frozen)

Requested in the task/synthesis: screen **20270320**, confirmation
**20270321-20270323** (synthesis cited `SCALE_PROTOCOL_PREREG.md` §5 spare
block 20270320-20270331). Independent fail-closed scan on 2026-12-29 found
**no active trainer run** with these seeds, but found a real machine-readable
claim/collision:

- `scale_protocol_wt` lists **20270320** in
  `research/scale_protocol_schema.py` `SEED_SCAN.requested_seeds` and
  `fresh_seeds`, in every `research/scale_protocol_*config.json`
  `seed_scan.requested_seeds/fresh_seeds`, in the umbrella
  `scale_protocol_config.json` `seeds` array, and in
  `research/scale_protocol_seed_scan.json` `requested_seeds/fresh_seeds`;
  its runner accepts any seed in `fresh_seeds` and its builder allows
  20270320. `tied_future_head` and `config_sweep_2` docs also describe
  `scale_protocol_wt` as using seeds 20270317-20270320.
- `SCALE_PROTOCOL_PREREG.md` §5 says scale protocol configs actually use only
  20270317/18/19 and the spare block 20270320-20270331 is unallocated, but
  `scale_protocol_wt` machine metadata `spare_fallback_seeds` covers
  20270320-20270331 and `fresh_seeds` includes 20270320. Under the mandatory
  fail-closed rule, 20270320-20270323 cannot be frozen as clean: 20270320 is
  claimed in scale `fresh_seeds/requested_seeds`, and the contiguous block
  overlaps the scale protocol declared `allocated_seed_block`
  [20270317,20270331], the proposed EMA block 20270324-20270327 and the
  proposed stack block 20270328-20270330.
- Descriptive fallback/prose mentions in the main repo (6 lines in 6 files):
  `research/qk_conv_{config,screen_config,confirm_qk_config,confirm_qkv_config}.json`
  and `qk_conv_schema.py` fallback_rule `>= 20270320`, and
  `docs/DEPTH_MIX_SCREEN_RESULTS.md` prose `scale-protocol 20270317-20270320`.
  Git history `-S` for 20270320 hits only package/fallback commits
  (82f28fae, 8cc04f11, 9cdfc270, 7414223b, f37e129c, 334539e4); 20270321-23
  hit only f37e129c. No operational run uses them.

**Frozen replacement block (fail-closed shift):**

- **Phase A screen seed: `20270401`**
- **Phase B paired confirmation seeds: `20270402, 20270403, 20270404`**

This is the next contiguous 4-seed block outside all existing and planned
allocations (after scale protocol block end 20270331, EMA block 20270324-27,
stack block 20270328-30, and active confirmation seeds <= 20270316). Fresh
scan for `20270401`-`20270404`: 0 main-repo hits, 0 worktree hits, 0
temp/artifact hits, 0 git-history `-S`/grep commits. Full scan commands and
evidence: `research/modern_ttt_seed_scan.json` and
`%TEMP%/opencode/modern_ttt_build_tmp/seed_scan_receipt.json`. No existing
trainer config/result/test fixture assigns the selected block; requested
seeds 20270320-20270323 appear in this package only as rejected/source-scan
provenance and negative tests (`seeds` fields use only 20270401-04).

## Frozen arms (exact flags, parameters, capacity)

All arms use vocab 8192, max_seq 512, causal_sdpa, `--modern-block`
(RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention,
`logit_softcap=0.0`), `depth_mix=none`, no GDN/parallel conv/retention/EMA,
and the exact confirmed 63M recipe/Muon flags. `dim=768`, `layers=8`,
`heads=12` (head_dim 64) for all arms.

| Arm | TTT schedule | ff | Expected params | Delta vs control | Delta vs dense 63,389,184 | Role |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `modern_muon_control` | off | 2048 | **63,027,047** | 0 | -362,137 (-0.571291%) | paired control |
| `ttt_2l` | `--ttt-layers 0,4` (2 layers) | 1721 | **63,022,463** | -4,584 (-0.007273%) | -366,721 (-0.578523%) | screen candidate |
| `ttt_4l` | `--ttt-every 2` (layers 0,2,4,6; 4 layers) | 1394 | **63,017,879** | -9,168 (-0.014546%) | -371,305 (-0.585755%) | screen candidate |

Arm CLI args appended to the common recipe (trainer supplies `--dim 768
--layers 8 --heads 12 --ff <F> --seq 512 --batch 32 --grad-accum 8 --steps
3052 --lr 0.0006 --warmup 16 --seed <seed> --log-every 20 --save-every 500
--val-every 100 --causal-sdpa --no-checkpoint`):

- control: `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum
  0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`
- ttt_2l: `--modern-block --memory-module ttt --ttt-layers 0,4 --ttt-mode
  residual --ttt-chunk 32 --ttt-heads 12 --optimizer muon --muon-lr 0.02
  --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`
- ttt_4l: `--modern-block --memory-module ttt --ttt-every 2 --ttt-mode
  residual --ttt-chunk 32 --ttt-heads 12 --optimizer muon --muon-lr 0.02
  --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`

Full per-arm command example (runner builds exactly this with absolute
pod paths):

```text
python research/train_dense_lm.py \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --out <workspace>/artifacts/<phase_key>/<arm>_s<seed>/ckpt \
  --dim 768 --layers 8 --heads 12 --ff <F> \
  --seq 512 --batch 32 --grad-accum 8 --steps 3052 --lr 0.0006 \
  --warmup 16 --seed <seed> --log-every 20 --save-every 500 --val-every 100 \
  --causal-sdpa --no-checkpoint <arm cli_args>
```

Eval command per run:

```text
python research/eval_pretrain.py \
  --checkpoint <workspace>/artifacts/<phase_key>/<arm>_s<seed>/ckpt \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --tokenizer <workspace>/data/chat_en_bpe8k.json \
  --seq 512 --windows 64 --device cuda \
  --out <workspace>/artifacts/<phase_key>/<arm>_s<seed>/eval.json.tmp
```

## Frozen recipe, data, evaluation and optimizer

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16-le tokens
  (SHA-256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`,
  1,000,000,000 bytes) from `byjameson/atom-zero-corpus-v6` `tokens.bin`
  (full 12,000,007,500 bytes, SHA-256 `76503c41...7b0e`), downloaded once per
  pod by HTTP Range; runner verifies size/tokens/vocab range and SHA-256.
  Train sampler consumes first 781,312 non-overlapping 513-token chunks;
  validation uses last 64.
- **Recipe**: seq 512, batch 32, grad_accum 8, 131,072 tokens/step, 3,052
  steps = 400,031,744 tokens; AdamW fallback cosine lr 6e-4, betas
  (0.9,0.95), wd 0.1, eps 1e-8; Muon base lr 0.02 with identical
  cosine+warmup shape; warmup 16; log_every 20; val_every 100 (trainer
  built-in 16-window validation); save_every 500; causal SDPA; no gradient
  checkpointing; gate metric = fixed 64-window `research/eval_pretrain.py`
  held-out NLL. No per-arm tuning. Batch16xaccum16 fallback is **not**
  included: it is not supported/frozen in the proven Modern+Muon packages;
  OOM/TTL failure fails closed and the watcher destroys the pod.
- **Eval validation**: literal `loss` positive finite, `ppl` positive,
  `bpb` non-negative, windows 64, seq 512, step 3052, seen 400,031,744,
  params exact expected, full `config_dict()` exact expected subset
  (including `depth_mix="none"`, control `ttt={"enabled": false}`, candidate
  exact `ttt` enabled/layers/mode/chunk/heads/eps/learnable_init), exact
  train/eval commands (no duplicate/unexpected/forbidden flags), corpus
  sha/bytes/tokens, checkpoint metadata equalities and source/config pins.
- **Checkpoint validation**: `ckpt/model.pt` is loaded fail-closed
  (`weights_only=True`), must carry exact `config`, `step=3052`,
  `seen=400031744`, exact params (tied-head aware), optimizer_name `muon`,
  exact optimizer_config (muon_lr 0.02, momentum 0.95, ns_steps 5,
  Nesterov true, wd 0.1, scale standard; AdamW betas (0.9,0.95), eps 1e-8,
  wd 0.1), base_lr 6e-4, warmup 16, total_steps 3052, two optimizer groups
  (Muon + AdamW), strict `from_config` round-trip and state_dict load, plus
  `ckpt/train_log.jsonl` final-row evidence and non-empty final
  `model.pt`. Intermediate resume checkpoints must pass the same metadata/
  config checks (step < 3052); invalid checkpoints are refused for resume and
  never accepted as valid final artifacts.
- **Capacity/parity**: fail-closed schema/aggregate/watcher/runner checks
  above; params equal expected exactly and within 1.0% of dense reference
  63,389,184.

## Frozen gates and decision rules

**Phase A screen** (seed 20270401, one pod, 3 runs in order
`modern_muon_control` -> `ttt_2l` -> `ttt_4l`):

- Any missing/extra/duplicate/corrupt/tampered run, config/pin/CLI/params/
  eval/checkpoint/optimizer/log mismatch, or non-finite value -> **NO-DATA**
  (never selects, no confirmation may launch).
- All 3 runs VALID, control finite: each candidate passes iff
  `delta = eval_loss(candidate) - eval_loss(control) <= -0.01 + 1e-12` nats
  (exact -0.01 boundary inclusive).
- One passes -> `CANDIDATE_SELECTED` that candidate. Both pass -> lower
  screen eval loss wins; if `|eval_loss(ttt_2l) - eval_loss(ttt_4l)| <=
  0.005 + 1e-12` nats, pre-registered practical tie-break chooses `ttt_2l`
  (fewer slow TTT layers: 2 vs 4), recording `tie_break_applied=true`.
  Neither passes -> **NO-GO**, `selected_candidate=null`, no confirmation pod
  may launch. `selection_reason` is always recorded.

**Phase B paired confirmation** (only the screen winner's pre-frozen config;
BOTH candidate configs are frozen now: `confirmation_ttt_2l` and
`confirmation_ttt_4l`; seeds 20270402, 20270403, 20270404; 6 sequential runs
in seed-major order control then candidate per seed):

- PASS iff all 6 runs VALID, all 3 per-seed deltas strictly `< 0`, and
  arithmetic mean delta `<= -0.01 + 1e-12` nats.
- All 6 VALID but gate unmet -> **FAIL**. Any integrity/validation problem
  -> **NO-DATA** (never PASS/FAIL evidence). Only the screen winner's config
  may ever launch.

## Budget, TTL and operational timing notes (frozen)

- **Phase A screen**: 1x RTX 4090 pod, 3 sequential runs, frozen TTL **12 h**,
  spend cap **$4.50** (planning estimate ~5.5 h / $1.65 at $0.30/h:
  control ~0.7 h, ttt_2l ~1.8-2.0 h, ttt_4l ~2.2-2.6 h; ~5-6 h total at
  50-60k tok/s). Pod name suggestion `atomzero-modernttt`; info file
  `%TEMP%/opencode/lium_modern_ttt_screen.json`.
- **Phase B confirmation**: 1x RTX 4090 pod, 6 sequential paired runs, frozen
  TTL **18 h**, spend cap **$8.00** (planning estimate ~13.5 h / $4.05:
  3 x (control ~0.7 h + candidate ~1.9-2.5 h) = ~12-15 h). Pod name
  suggestion `atomzero-modernttt-confirm`; info file
  `%TEMP%/opencode/lium_modern_ttt_confirmation_<candidate>.json`.
- TTL tightness warnings: TTT pure-PyTorch chunk-32 scans are 2-3x slower
  than SDPA+MLP; if the straight-line estimate reaches ~2.8 h for ttt_4l
  (screen) or ~2.6 h per TTT confirmation run, the 12 h screen / 18 h
  confirmation TTL may be tight. Watcher timeout equals frozen TTL and its
  failure/timeout path destroys the exact pod and writes failed JSON; no
  batch16xaccum16 fallback is supported/frozen, so do not launch if observed
  early throughput makes the frozen TTL clearly insufficient. No pod/GPU was
  launched at freeze time.

## Pod layout, runner, watcher, recovery

- Bundle tar extracts directly to `/workspace/modernttt`: `arms/<arm>/...`
  (three arms each with identical pinned 12-file source closure),
  `data/chat_en_bpe8k.json`, `research/<4 configs + 5 harness modules +
  seed receipt>`, generated `check_env.py`, generic/per-phase start/status
  wrappers, `pins.json`.
- **Helper launcher compatibility**: `x_run_combo_pod.ps1` runs
  `bash $StartScript` with no extra args and `python $StatusScript
  --workspace $RemoteWs`; per-phase wrappers embed the phase/candidate args,
  so launch commands pass wrapper paths (or embed args inside the
  StartScript/StatusScript string). Docs below use the embedded-args
  per-phase wrappers.
- Runner preflight verifies every bundle pin, frozen config/source hashes,
  arm compile, trainer/eval `--help` flag acceptance, and CPU model
  construction (exact params and config_dict subset; TTT same-geometry trunk
  init RNG parity); then downloads/SHA-verifies corpus once, runs config
  `run_order` sequentially under phase-scoped
  `artifacts/screen` or `artifacts/confirmation_<candidate>` with
  `status_<phase_key>.json`, atomic writes, skip only if full artifacts +
  checkpoint metadata + training log validate, resume valid intermediate
  checkpoints, retries train (max 2) and eval (max 3), continues remaining
  runs on run failure, and writes explicit `state=done` only when all
  expected runs pass final validation.
- Watcher (`--phase screen | --phase confirmation --candidate ttt_2l|ttt_4l
  --pod-info <json> --out-dir <dir>`): clears stale done/summary; polls exact
  phase status/driver; requires `state=done` with exact expected runs order
  and empty failed; checks all remote required files before tar download;
  downloads final `model.pt` + `train_log.jsonl` (never `model.prev.pt`/
  `*.tmp`), hashes manifest with pod identity, validates all artifacts/
  checkpoints/optimizer/config/training evidence locally with schema BEFORE
  any pod removal; removes only exact identity pod via `lium rm --name-only
  <huid> -y` retries + verifies absence via `lium ps --json` exact
  id/huid/name match; runs aggregate, validates summary identity/integrity/
  verdict, writes `modern_ttt_<phase_key>_watch_done.json` only after
  aggregate rc=0 and summary consistent. On failure/timeout clears stale
  done/summary, writes `_watch_failed.json`, removes exact pod. Watcher rc=0
  and `_watch_done.json` also occur for valid screen NO-GO or confirmation
  FAIL; **mandatory summary gate inspection** is required before treating
  done as a win (check `overall.verdict`, `overall.gate_pass`,
  `overall.selected_candidate`, `integrity_ok` in
  `modern_ttt_<phase_key>_summary.json`). `--recover-local` recovers
  aggregate/done from validated extracted artifacts+manifest after a crash
  following pod download/removal, verifying pod absence via `lium ps --json`.
  Console output ASCII-safe; JSON ASCII-escaped atomic writes.

## Invocations (local machine; no launch occurred at freeze time)

```powershell
# Build frozen bundle dir + tar + meta (local; no GPU):
python research/build_modern_ttt_bundle.py

# Phase A screen: one 1x RTX 4090 pod, TTL 12h, budget cap $4.50.
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-modernttt" `
  -TarPath "$env:TEMP\opencode\modern_ttt_bundle.tar" `
  -RemoteWs "/workspace/modernttt" `
  -StartScript "start_modern_ttt_screen.sh" `
  -StatusScript "status_modern_ttt_screen.py" `
  -InfoPath "$env:TEMP\opencode\lium_modern_ttt_screen.json" `
  -Ttl "12h" -Budget "4.50"

# Phase A watcher (after pod info is written):
python research/modern_ttt_watch.py --phase screen `
  --pod-info "$env:TEMP\opencode\lium_modern_ttt_screen.json" `
  --out-dir "$env:TEMP\opencode"

# Phase B: ONLY after screen summary reports CANDIDATE_SELECTED; launch ONLY
# that candidate's pre-frozen confirmation config (6 paired runs, TTL 18h,
# cap $8.00). Example for ttt_2l (replace ttt_2l with ttt_4l if ttt_4l wins):
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-modernttt-confirm" `
  -TarPath "$env:TEMP\opencode\modern_ttt_bundle.tar" `
  -RemoteWs "/workspace/modernttt" `
  -StartScript "start_modern_ttt_confirmation_ttt_2l.sh" `
  -StatusScript "status_modern_ttt_confirmation_ttt_2l.py" `
  -InfoPath "$env:TEMP\opencode\lium_modern_ttt_confirmation_ttt_2l.json" `
  -Ttl "18h" -Budget "8.00"

python research/modern_ttt_watch.py --phase confirmation --candidate ttt_2l `
  --pod-info "$env:TEMP\opencode\lium_modern_ttt_confirmation_ttt_2l.json" `
  --out-dir "$env:TEMP\opencode"
# For ttt_4l use start_modern_ttt_confirmation_ttt_4l.sh,
# status_modern_ttt_confirmation_ttt_4l.py, candidate ttt_4l and
# lium_modern_ttt_confirmation_ttt_4l.json.

# Crash recovery after pod download/removal without the pod:
python research/modern_ttt_watch.py --phase screen --recover-local `
  --out-dir "$env:TEMP\opencode"
python research/modern_ttt_watch.py --phase confirmation --candidate ttt_2l `
  --recover-local --out-dir "$env:TEMP\opencode"

# Standalone aggregation:
python research/modern_ttt_aggregate.py --phase screen `
  --artifacts "$env:TEMP\opencode\modern_ttt_screen_artifacts\artifacts\screen" `
  --out "$env:TEMP\opencode\modern_ttt_screen_summary.json"
```

Expected outputs in out-dir (default `%TEMP%/opencode`):
`modern_ttt_screen_summary.json` (screen) or
`modern_ttt_confirmation_ttt_2l_summary.json` /
`modern_ttt_confirmation_ttt_4l_summary.json` (confirmation), plus
`modern_ttt_<phase_key>_watch_done.json` or `_watch_failed.json`,
`_artifacts_manifest.json`, `_watch.log`, `_aggregate.log`. On screen
NO-GO / confirmation FAIL, watcher still rc=0 with done JSON where summary
verdict is NO-GO/FAIL — inspect summary/overall before any next launch.

## Verification evidence at freeze time (local CPU only; no GPU launch)

- Tests (new suite + existing TTT contract tests, CPU-only):
  `python -m pytest tests/test_modern_ttt_feature.py
  tests/test_modern_ttt_package.py tests/test_ttt_memory.py -q`
  => **85 passed in 375.83s** (57 package tests + 17 new feature tests +
  11 TTT contract tests). Relevant existing tests:
  `python -m pytest tests/test_modern_block.py
  tests/test_modern_muon_combo.py tests/test_muon_optimizer.py
  tests/test_architecture_screen2.py -q` => **82 passed in 68.39s**.
- Extracted bundle outside worktree: `check_env.py --skip-cuda` rc=0,
  `ok=true`, pins 56/56, errors/warnings empty; runner `--preflight-only`
  rc=0 for all three phases:
  - screen: control params 63,027,047; ttt_2l params 63,022,463
    (rng_parity_ok true, config_match true); ttt_4l params 63,017,879
    (rng_parity_ok true, config_match true); pins_ok true.
  - confirmation ttt_2l: control + ttt_2l params 63,027,047 / 63,022,463,
    rng_parity_ok true, config_match true, pins_ok true.
  - confirmation ttt_4l: control + ttt_4l params 63,027,047 / 63,017,879,
    rng_parity_ok true, config_match true, pins_ok true.
- Deterministic rebuild: two independent builds byte-identical; tar SHA/size
  recorded in `%TEMP%/opencode/modern_ttt_bundle_sha256.txt` and build report
  `%TEMP%/opencode/modern_ttt_build_report.md`.
- Seed scan: requested 20270320-20270323 rejected/shifted as documented;
  selected 20270401-20270404 zero prior hits; receipt
  `research/modern_ttt_seed_scan.json`.
- No GPU training, no Lium pod launch, no pod mutation, no push/merge
  occurred at freeze time. No result is claimed; all verdicts remain to be
  produced by the pre-registered runs.

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate and frozen LF/canonical hashes + source manifest match
      schema; umbrella index validates.
- [ ] `tests/test_modern_ttt_feature.py`, `tests/test_modern_ttt_package.py`,
      existing `tests/test_ttt_memory.py` pass locally (CPU params/schedules/
      flags, capacity, seed shift, init/RNG parity, gates boundaries/ties/
      missing/extra/tamper, runner failure/resume/checkpoint validation,
      watcher fail-closed/removal/recovery/summary tamper/ASCII, bundle/pins).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes
      all pins; runner `--preflight-only` passes for screen and both
      confirmation configs.
- [ ] Confirm frozen selected seeds 20270401-20270404 still unused at launch;
      no requested 20270320-20270323 reuse.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/modernttt`,
      `check_env` ok, one phase per pod; only the screen winner's
      confirmation config is launched; NO-GO launches none; NO-DATA blocked.
- [ ] Remote completion requires state=done, all expected run/eval/checkpoint/
      train_log pairs, watcher validates locally before pod removal; exact
      pod removal verified via `lium ps --json`; done JSON only after
      aggregate rc=0 + valid summary; summary gate manually inspected.
- [ ] Report per-seed deltas, mean, sd, dz, mean losses, wall/tok/s/mem
      (descriptive), params/capacity, integrity/problems, tie_break_applied
      and selection_reason; no capability, release, ASI/RSI or Terminal-Bench
      claim; note seq 512 long-context limitation; no post-run tuning.

**Freeze attestation:** No GPU training occurred at freeze time; no Lium pod
was launched or mutated; all checks above except GPU execution are local
CPU tests/commands. No result is claimed by this pre-registration.
