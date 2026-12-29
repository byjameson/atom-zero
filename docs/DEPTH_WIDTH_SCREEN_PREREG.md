# Depth/Width Capacity-Reallocation Screen (pre-registered)

Date: 2026-12-29. Status: **frozen before launch**. No result is claimed here.
At freeze time only local CPU tests, CPU parameter counting / finite CPU
forward checks, CLI parser checks, schema validation, synthetic aggregate gate
tests, watcher/runner fail-closed tests and local bundle assembly were run. No
GPU training, no Lium pod launch, no pod mutation and no push occurred. This is
a **screen only**: it is not a release, capability, ASI/RSI or Terminal-Bench
claim. Publishing remains local-only.

## Motivation and provenance

The current best confirmed 63M backbone on `agent/dev` is **Modern block +
Muon**: the confirmed modern block preset (RoPE, RMSNorm, SwiGLU, QK-norm,
value residual, gated attention, `--ff 2048`, 8 layers, dim 768, 12 heads,
63,027,047 params) trained with the confirmed Muon flags (`--optimizer muon
--muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
--muon-scale standard`). The merged Modern+Muon confirmation
(`docs/MODERN_MUON_CONFIRMATION_PREREG.md`,
`docs/MODERN_MUON_CONFIRMATION_RESULTS.md`) passed on seeds 20261227-20261229:
all 6 paired runs VALID, per-seed deltas
`[-0.1619329639, -0.1522139870, -0.1490955241]` nats vs paired modern AdamW,
mean `-0.1544141583` nats (-4.9771%), dz `-23.06`, identical 63,027,047
params, ~106.6k tok/s (~2.3% wall overhead over modern AdamW). The frozen
shared 63M recipe (400,031,744 tokens, pinned 1 GB shard, last-64 held-out
eval) and the Modern block + Muon flags are carried over unchanged.

This screen asks the next architecture question on that exact backbone:
**at matched capacity and identical training recipe/optimizer/flags, does
reallocating depth vs width improve held-out loss?** It is **config-only**:
all three arms use the same pinned source files at base commit
`93e12a83796cc7fbd0a6e9234607b4d1792193e4`; only the explicit `--layers`,
`--dim`, `--heads`, `--ff` geometry arguments differ. No `src/atomzero/` or
trainer/eval code changes are made or bundled (the frozen source manifest is
the same 10-file closure as the recent retention confirmation).

## Branch, worktree and frozen source manifest

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/depth_width_wt`
- Branch: `research/depth-width-screen` (created off `agent/dev` at
  `93e12a83796cc7fbd0a6e9234607b4d1792193e4`; local only, no merge/push).
- Base commit / arm source commit: `93e12a83796cc7fbd0a6e9234607b4d1792193e4`.
- Harness files (new `depth_width_screen_*` names):
  `research/depth_width_screen_config.json`,
  `research/depth_width_screen_schema.py`,
  `research/depth_width_screen_runner.py`,
  `research/depth_width_screen_aggregate.py`,
  `research/depth_width_screen_watch.py`,
  `research/build_depth_width_screen_bundle.py`,
  `tests/test_depth_width_screen.py`, and this PREREG doc.
- Round tag / harness: `depth_width_v1` / `depth_width_screen`; package name
  `depth_width_screen_63m_20261229`.
- Frozen source closure (all three arms identical; 10 files, git blob SHA-1 +
  LF-normalized SHA-256 pinned in config `source_manifest`; canonical manifest
  SHA-256 `6ed7cb70ed8f30254c36f031fe97da81ca0fa81801801e64afb35f5cbbae2843`):
  `src/atomzero/__init__.py`, `src/atomzero/transformer.py`,
  `src/atomzero/lora.py`, `src/atomzero/gated_deltanet.py`,
  `src/atomzero/muon.py`, `src/atomzero/ttt_memory.py`,
  `research/__init__.py`, `research/train_dense_lm.py`,
  `research/eval_pretrain.py`, `research/adapter_runtime.py`.
  The bundle builder copies from this worktree at pinned commit `93e12a83`
  only after verifying every copied file's git blob SHA-1 and LF SHA-256
  against the frozen manifest; `needed files` must be clean.

## Seeds and freshness scan (frozen)

Seeds: **20270115, 20270116, 20270117, 20270118** (4 fresh paired seeds; all
three arms paired on each seed; 3 arms x 4 seeds = **12 sequential runs**).

Scan evidence (2026-12-29): exact regex `2027011[5-8]` searched across the main
repo and every `%TEMP%/opencode/*_wt` worktree (**52 roots**: main + 51
worktrees) over tracked files (`git grep` restricted to `*.json`, `*.md`,
`*.py`, `*.txt`, `*.sh`, `*.log`) and untracked same-extension files
(`Select-String`). Result: **0 tracked hits, 0 untracked hits**. Existing
nearby blocks are accounted for elsewhere: `20270101-20270104` in the
modern-deltanet screen/confirmation docs/config/tests, `20270108-20270110`
claimed by the modern-retention confirmation (worktree
`modern_retention_wt`), and `20270111-20270114` assigned to the options screen
elsewhere (no matching 63M LM trainer config/result/doc found in the scanned
roots). No collision was found for 20270115-20270118.

Documented fallback (not used): if any requested seed had collided, choose the
next contiguous unused block of 4 seeds `>= 20270119`, document the scan, and
freeze that block before launch. No existing 63M trainer config, result or doc
claims 20270115-20270118.

## Hypothesis and geometry / parameter freeze

Hypothesis: at equal tokens, recipe, tokenizer, data order per seed and
near-equal parameter count, a deeper/narrower or shallower/wider Modern+Muon
model may improve held-out NLL relative to the 8L/768/12H control. Both depth
directions are tested independently against the paired control; this is a
fixed-threshold screen, not a significance claim.

All three arms use the exact **same Modern block + Muon flags**:

```text
--modern-block
--optimizer muon
--muon-lr 0.02
--muon-momentum 0.95
--muon-ns-steps 5
--muon-wd 0.1
--muon-scale standard
```

plus explicit model args `--layers L --dim D --heads H --ff F` and the frozen
recipe flags below. All arms have even head_dim 64 (768/12, 640/10, 896/14),
so RoPE is valid and `dim % heads == 0`. `ff` was searched over multiples of
64 in `[1024, 4096]` minimizing `|params - 63,027,047|` without altering
layers/dim/heads. Exact parameter counts were computed on CPU from the pinned
`TransformerLM` at 93e12a83 (embedding tied with head; Modern block: RMSNorm,
QK-norm, SwiGLU, gated attention, RoPE (no pos), value-residual scalar gates on
layers 1..L-1).

| Arm | Geometry (L/D/H/ff) | head_dim | CPU params | Delta vs control | Verdict role |
| --- | --- | ---: | ---: | ---: | --- |
| `modern_muon_8l768_control` | 8 / 768 / 12 / 2048 | 64 | **63,027,047** | 0 (0%) | paired control (current best confirmed 63M) |
| `modern_muon_12l640` | 12 / 640 / 10 / 1664 | 64 | **63,367,427** | +340,380 (+0.540054%) | depth arm 1 |
| `modern_muon_6l896` | 6 / 896 / 14 / 2240 | 64 | **62,843,609** | -183,438 (-0.291046%) | depth arm 2 |

Exact ff search outcomes (frozen in `capacity_match.ff_search`):

- `modern_muon_12l640`: exact target ff ~1649.2257; nearest multiple of 64 is
  **1664** (1600 gives 61,892,867 = -1.7995%); no multiple-of-64 ff lies within
  0.5% of control. Nearest valid multiple-of-64 ff=1664 yields +340,380 params
  (+0.540054%), **0.040054 percentage points above the 0.5% design target**.
  Per the frozen instruction to choose the nearest valid multiple-of-64 ff and
  record the delta rather than altering geometry (and not to use non-multiple
  ff), **ff12=1664 is frozen**, the exact expected param count is enforced
  fail-closed, and the frozen capacity tolerance is **0.55%** (tightest clean
  bound above +0.540054%). This design tension is explicit: the stricter 0.5%
  target is mathematically infeasible under the multiple-of-64 ff rule for
  12L/640/10H; no layers/dim/heads/ff was fudged.
- `modern_muon_6l896`: exact target ff ~2251.37; nearest multiple of 64 is
  **2240** (2304 gives +848,754 = +1.3467%); 2240 yields -183,438 params
  (-0.291046%), within both 0.5% and 0.55%.

All arms: `vocab=8192`, `max_seq=512`, `causal_sdpa=true`, Modern preset
features all true (`modern_block`, `rope`, `rmsnorm`, `swiglu`, `qk_norm`,
`value_residual`, `gated_attn`; `logit_softcap=0.0`), `modern_deltanet=false`,
`linear_attn_ratio=0.0`, `ttt.enabled=false`, speedrun features false. Small
param-count differences are descriptive; every run's eval/run/checkpoint params
must equal its frozen expected count exactly and every arm must satisfy the
frozen 0.55% capacity tolerance vs `baseline_params=63,027,047`.

### Exact trainer command (per arm, seed)

```text
python research/train_dense_lm.py \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --out <workspace>/artifacts/<arm>_s<seed>/ckpt \
  --dim <D> --layers <L> --heads <H> --ff <F> \
  --seq 512 --batch 32 --grad-accum 8 --steps 3052 --lr 0.0006 \
  --warmup 16 --seed <seed> --log-every 20 --save-every 500 --val-every 100 \
  --causal-sdpa --no-checkpoint \
  --modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 \
  --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard
```

Evaluation command (per arm, seed):

```text
python research/eval_pretrain.py \
  --checkpoint <workspace>/artifacts/<arm>_s<seed>/ckpt \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --tokenizer <workspace>/data/chat_en_bpe8k.json \
  --seq 512 --windows 64 --device cuda \
  --out <workspace>/artifacts/<arm>_s<seed>/eval.json.tmp
```

Run order (seed-major): for each seed in 20270115, 20270116, 20270117,
20270118: control, then `modern_muon_12l640`, then `modern_muon_6l896`
(12 runs, one pod, sequential).

## Frozen recipe, data, evaluation and optimizer

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 B,
  SHA-256 `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  fetched once per pod by HTTP Range and verified fail-closed for size, vocab
  range, token count and pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e` (exact
  same 1 GB shard as confirmed modern/Muon packages). Train sampler consumes
  the first 781,312 non-overlapping 513-token chunks; validation is the last
  64 chunks.
- **Recipe**: `seq 512`, `batch 32`, `grad_accum 8`, effective 131,072
  tokens/step, **3,052 steps = 400,031,744 tokens**, AdamW fallback cosine
  `lr 6e-4` with betas `(0.9, 0.95)` and wd `0.1`, Muon base lr `0.02` (same
  cosine+warmup shape from base lrs; Nesterov enabled by default), `warmup 16`,
  `log_every 20`, `val_every 100`, `save_every 500`, `causal_sdpa=true`,
  gradient checkpointing off (`--causal-sdpa --no-checkpoint`), no per-arm
  tuning.
- **Optimizer routing**: Muon on all 2D hidden matrices (attention in/out
  projections, SwiGLU gate/up/down, 2D attn_gate weight), AdamW on embeddings /
  tied head, RMSNorm/QK-norm scales, biases and scalar value gates. Exact flags
  are identical on all three arms; checkpoints must carry runtime
  `optimizer_name="muon"`, matching `optimizer_config` (muon_lr 0.02,
  muon_momentum 0.95, muon_ns_steps 5, muon_nesterov true, muon_wd 0.1,
  muon_scale standard; AdamW fallback betas/eps/wd), `base_lr=6e-4` and
  `warmup=16`, validated fail-closed by the runner and re-validated remotely.
- **Gate metric**: `research/eval_pretrain.py` held-out next-token `loss`
  (literal `loss` key only) over 64 held-out windows, `seq 512`, tokenizer
  `data/chat_en_bpe8k.json`, device `cuda`; outputs ppl/bpb/params/step/seen/
  config validated fail-closed.
- **Descriptive telemetry**: `train_wall_seconds`, `tok_s` and peak memory
  (`peak_memory_mib`, plus GPU `peak_gpu_memory_mib` via external nvidia-smi
  sampling and child RSS `peak_rss_mb` via `/proc`) are recorded in every
  `run.json` and reported per seed/arm; they are descriptive context only and
  not gate inputs, except the pre-registered tie-break uses mean training wall
  seconds only when both depth arms PROMOTE within 0.005 nats.

## Frozen decision gate (fail-closed; pre-registered)

Integrity (global): all **12 expected runs** present and VALID with exact
frozen harness/round/name/seed/run_id/run_index/order/model/expected params/
param delta/architecture config/optimizer metadata/checkpoint metadata/CLI/
eval command/eval config/corpus SHA-256/config SHA-256 + LF hash + canonical
hash/source manifest hash/source commit/wall/tok_s/peak-memory pins. Any
missing, duplicate-key, duplicate-entry, corrupt, extra seed/arm artifact
directory, tampered, invalid or param-mismatched artifact -> **integrity
failure -> verdict `NO-DATA`** (never `PROMOTED`, never `CONTROL_RETAINED`
evidence). Seeds are never dropped; no outcome-driven reruns, flag changes,
threshold changes or per-arm tuning. Only identical-flag technical retries
with `--resume` are allowed; failed runs are kept and reported.

Per depth arm independently, paired per-seed delta on the same seed:
`delta_s = eval_loss(candidate, s) - eval_loss(paired control, s)` (negative =
candidate better). Candidate is **`PROMOTED`** iff:

1. `integrity_ok` is true (all 12 runs VALID, no problems/extra dirs); AND
2. **all 4** per-seed deltas are strictly negative with 1e-12 nats tolerance:
   `delta_s < -1e-12`; AND
3. the arithmetic mean of the 4 deltas is `<= -0.01 + 1e-12` nats (1e-12
   float-representation tolerance only at the exact boundary).

Otherwise, with valid integrity, the arm is **`NO-GO`**. This is a screening/
fixed-threshold (non-inferiority-style one-sided margin) comparison, **not a
significance test**; no multiplicity adjustment across the two depth contrasts.

Overall verdict / winner:
- Any integrity failure -> overall **`NO-DATA`**, `gate_pass=false`,
  `overall_winner=null`, `control_retained=false`.
- Exactly one depth arm `PROMOTED` -> overall **`PROMOTED`**, winner is that
  arm, no tie-break.
- Both depth arms `PROMOTED` -> overall **`PROMOTED`**; overall winner is the
  arm with the **lower mean eval loss** over its 4 seeds. Pre-registered
  tie-break: if `|mean_eval_loss(A) - mean_eval_loss(B)| <= 0.005` nats, prefer
  the arm with the **lower arithmetic mean training wall-clock seconds** over
  its 4 valid runs; if those means are exactly equal, prefer the arm with the
  **lower expected parameter count**; if still equal, prefer
  `modern_muon_12l640` before `modern_muon_6l896` (frozen depth-arm order).
  Exact rule is stored in config `decision.tie_break_rule`; the summary records
  `overall.tie_break` (`stage`, `winner`, mean losses, diff, mean walls,
  expected params, threshold-used flag).
- No depth arm `PROMOTED` -> overall **`CONTROL_RETAINED`** (control retained;
  winner is the control arm; `gate_pass=false`).

No post-run tuning, seed dropping or threshold changes. Reported per arm/seed:
per-seed eval loss, mean, sample sd (ddof=1), paired Cohen's dz =
mean/sd, per-seed deltas, mean delta, min/max, mean delta bpb, bpb/ppl, params,
wall, tok/s and peak memory. Aggregate CLI exits 0 when `integrity_ok` is true
(whether `PROMOTED` or `CONTROL_RETAINED`), 1 on `NO-DATA`/integrity failure;
summary written atomically after removing stale output.

## Budget, TTL and launch plan (NOT executed)

Planning estimates only, no pod was created by this commit. One Lium pod
(1x RTX 4090-class, template PyTorch/CUDA, `$0.30/h`), all 12 runs sequential
(no parallel sweeps), no per-arm tuning, no checkpoint upload during training.
Expected ~0.55-0.75 h/run -> ~7-10 h total (central estimate 8.5 h, ~$2.55 at
$0.30/h; earlier modern+Muon runs were ~1.0 h each on that pod, so estimate may
run longer). **Frozen budget: TTL 14 h, spend cap $4.50.** Watcher polls the
single pod, waits for the explicit `state=done` completion marker + 12/12 runs
and remote `artifacts/validated_complete.json`, verifies all 12 remote
run/eval/checkpoint/log files exist, downloads the remote tar via scp
(`--exclude='artifacts/*/ckpt/model*.pt'`), extracts safely, validates all 12
run/eval pairs fail-closed locally, destroys the pod via `lium rm --name-only
<huid> -y` retries and verifies absence via `lium ps --json` exact identity
matching, then runs the local aggregate. `depthwidth_watch_done.json` is
written only when aggregate exits 0 and a fresh, watcher-validated summary
exists; runner failure, timeout, download/extract failure, aggregate nonzero/
timeout/exception, missing/invalid summary or marker problems write
`depthwidth_watch_failed.json` and exit nonzero; timeout never reports done.
Console output is ASCII-safe (`errors='replace'`); stale done/summary files are
cleared at start and before failure results. Watcher defaults: remote workspace
`/workspace/depthwidth`, remote tar `/workspace/depthwidth_results.tar.gz`,
local prefix `depthwidth` (`depthwidth_watch_done.json`,
`depthwidth_watch_failed.json`, `depthwidth_summary.json`,
`depthwidth_results.tar.gz`, `depthwidth_artifacts/`,
`depthwidth_artifacts_manifest.json`, `depthwidth_watch.log`,
`depthwidth_aggregate.log`), default pod info
`$TEMP/opencode/lium_depthwidth.json`, timeout 14.0 h.

Local commands (run after final commit so pins match; `$TEMP` =
`C:/Users/biris/AppData/Local/Temp`):

```bash
# 0) Local CPU suite:
PYTHONPATH=.:src python -m pytest tests/test_depth_width_screen.py -q
python -m py_compile research/depth_width_screen_schema.py \
  research/depth_width_screen_runner.py \
  research/depth_width_screen_aggregate.py \
  research/depth_width_screen_watch.py \
  research/build_depth_width_screen_bundle.py

# 1) Build bundle dir + tar + size/SHA-256 manifest:
python research/build_depth_width_screen_bundle.py \
  --config research/depth_width_screen_config.json \
  --out "$TEMP/opencode/depth_width_bundle" \
  --tar "$TEMP/opencode/depth_width_bundle.tar" \
  --sha256-out "$TEMP/opencode/depth_width_bundle_sha256.txt" \
  --meta-out "$TEMP/opencode/depth_width_bundle_build_meta.json"

# 2) Verify tar/manifest independently of git/worktree HEAD:
python research/build_depth_width_screen_bundle.py \
  --verify-tar "$TEMP/opencode/depth_width_bundle.tar" \
  --sha256-out "$TEMP/opencode/depth_width_bundle_sha256.txt"

# 3) Create ONE 1x RTX 4090 Lium pod (TTL 14 h, spend cap $4.50), upload
#    depth_width_bundle.tar into /workspace/depthwidth, extract, then:
bash /workspace/depthwidth/start_depthwidth.sh
python /workspace/depthwidth/status_depthwidth.py \
  --workspace /workspace/depthwidth

# 4) Record single-pod `lium ps <pod> --json` output to
#    $TEMP/opencode/lium_depthwidth.json and start the watcher:
python research/depth_width_screen_watch.py \
  --pod-info "$TEMP/opencode/lium_depthwidth.json" \
  --out-dir "$TEMP/opencode"

# 5) Standalone aggregation (watcher runs this automatically):
python research/depth_width_screen_aggregate.py \
  --artifacts "$TEMP/opencode/depthwidth_artifacts/artifacts" \
  --config research/depth_width_screen_config.json \
  --out "$TEMP/opencode/depthwidth_summary.json"
```

Resume/skip: a run is skipped only if its `run.json` and `eval.json` pass the
same fail-closed validation used by the aggregate AND its final checkpoint
(step 3052, seen 400,031,744) matches expected params/config/optimizer
metadata. A final checkpoint is reused for eval only; intermediate checkpoints
resume with `--resume` on identical frozen flags (runner validates final
checkpoint optimizer/arch metadata before promoting run.json; trainer also
validates resume metadata). Runner writes run/eval JSON atomically, continues
remaining pre-registered runs after a per-run failure (recording failure in
`status.json failed` and final `state=failed`), writes
`artifacts/validated_complete.json` only when all 12 runs re-validate, and
exits nonzero on any failure.

## Audit checklist (at freeze time; local CPU only)

- [x] Base commit `93e12a83` verified; branch/worktree off base; no merge/push.
- [x] Seeds 20270115-20270118 fresh: 0 tracked + 0 untracked hits across 52
      roots (main repo + 51 `*_wt`); claimed ranges 20270101-04, 20270108-10,
      20270111-14 documented; fallback block >=20270119 documented.
- [x] Exact CPU parameter counts verified for all 3 arms:
      63,027,047 / 63,367,427 / 62,843,609; head_dim 64 all; ff multiple of 64;
      capacity delta vs control 0 / +0.540054% / -0.291046% (frozen tolerance
      0.55%; 0.5% infeasibility for 12L640 documented).
- [x] CPU finite forward on a tiny batch for all three non-default/default
      geometries; RoPE head_dim even; config subsets match `TransformerLM`.
- [x] `research/train_dense_lm.py` parser (`build_parser().parse_args`) accepts
      all three geometries and Muon flags; `--help` acceptance checked again
      in bundle preflight and pod runner preflight (fail-closed).
- [x] Frozen recipe (seq 512, batch 32, grad_accum 8, 3052 steps =
      400,031,744 tokens, lr 6e-4, betas 0.9/0.95, wd 0.1, warmup 16,
      causal_sdpa, no checkpointing, log/val/save 20/100/500), pinned 1 GB
      shard SHA-256, tokenizer and 64-window eval identical to Modern+Muon
      confirmation.
- [x] Frozen fail-closed schema/config validation (including frozen canonical
      + LF config hashes, source manifest hash, exact arm specs, decision gate
      and tie-break text) and synthetic aggregate tests for PROMOTED / NO-GO /
      CONTROL_RETAINED / NO-DATA / tie-break stages (loss, wall, params) /
      threshold & negative tolerances / missing-extra-duplicate/tampered
      artifact rejection / stale output & atomic writes.
- [x] Runner tests: checkpoint optimizer/architecture metadata validation,
      skip-valid resume preserving run/eval bytes, `validated_complete.json`
      marker and `state=done`, atomic writes with no `.tmp` leftovers.
- [x] Watcher tests: defaults/tar/required-file helpers, safe tar extraction,
      single-pod info strictness, exact `lium ps --json` removal verification,
      done JSON only on valid aggregate + fresh summary, timeout and aggregate
      failure fail-closed with no done JSON, summary consistency rejection,
      stale done cleared, ASCII-safe console output.
- [x] Bundle builder: deterministic tar + SHA-256/size manifest, frozen pins,
      source blob/LF pin checks, `verify-tar` independent of worktree HEAD,
      extracted-bundle `check_env.py --skip-cuda --skip-torch` and runner
      `--preflight-only` pass locally.
- [x] Bundle assembled under `%TEMP%/opencode` with verified size/SHA-256;
      no GPU training, no pod launch, no pod mutation, no push.

## Frozen hashes

`pins.json` in the bundle records each copied file's actual bytes and SHA-256
plus arm git blob SHA-1/commit pins; the runner and pod `check_env.py` verify
them fail-closed. The canonical JSON hash is
`json.dumps(obj, sort_keys=True, separators=(",", ":"))` UTF-8 bytes; LF hash
normalizes CRLF to LF.

- Config `research/depth_width_screen_config.json`: raw/LF bytes
  33221, LF SHA-256 `35889d054287b9535f20cc87cd61121e8782dd218914bddfafc7bbe50b9698cb`, canonical JSON bytes
  27961, canonical SHA-256 `7a0e92186f57f788e66ca57ac78ebd3913a243df67a9c9927fd4ddd5c7dfdba2`.
- Source manifest canonical SHA-256:
  `6ed7cb70ed8f30254c36f031fe97da81ca0fa81801801e64afb35f5cbbae2843`.

| File | Bytes (LF) | SHA-256 (LF-normalized = committed blob bytes) |
| --- | ---: | --- |
| `research/depth_width_screen_schema.py` | 81436 | `03ff4274ef52aaf4b19334149d2f1f492fccd82fa8686ef0bbbfbb1af9c0424e` |
| `research/depth_width_screen_runner.py` | 73908 | `807e31c69a8be02bb84651b19cca518e5302ce02f9a83711fbbd830ba7d11975` |
| `research/depth_width_screen_aggregate.py` | 48145 | `bb4a20b55c30beb42f19bd0e0aa96ec7f47a42171a553ce173a9c3a800a4ccb0` |
| `research/depth_width_screen_watch.py` | 60243 | `d9b4a12600425cdf6b8bbdbdeeca1966750f271e75cb4894e9244ffbec045e9e` |
| `research/build_depth_width_screen_bundle.py` | 43789 | `4eab2775042c6d96d2decee367ca0a0b3664d5dfb4c64a818444dbd739b29b40` |
| `research/depth_width_screen_config.json` | 33221 | `35889d054287b9535f20cc87cd61121e8782dd218914bddfafc7bbe50b9698cb` |
| `tests/test_depth_width_screen.py` | 70493 | `84bd5dd44d5187e66fc1d5bf0d8b02c380fcf50f561445ecab62996b04b04b33` |

## No-claim wording (frozen)

**Screen only.** `PROMOTED` for a depth arm only says that on these four fresh
pre-registered seeds its frozen 4-seed mean paired held-out delta vs the paired
8L/768 Modern+Muon control is <= -0.01 nats with all 4 per-seed deltas < 0
(1e-12 tolerance), with valid integrity and exact frozen pins. It is not a
significance test, carries no multiplicity adjustment, is not a superiority
claim beyond the fixed threshold, and is not a release, capability, ASI/RSI or
Terminal-Bench claim. If both depth arms promote, the designated winner follows
the pre-registered lower-mean-loss / 0.005-nat tie-break rule. It does not by
itself promote any geometry to the default/product path; publishing remains
local-only. Negative results and failed runs are kept and reported with exact
counts, hashes and blockers.

## Caveats (frozen)

1. Screening only; no release/capability/ASI/RSI/Terminal-Bench claim; no
   significance or multiplicity claim.
2. Capacity tension: ff12=1664 is the nearest multiple of 64 to the exact
   param-matching ff and yields +340,380 params (+0.540054%), slightly above
   the 0.5% design target; frozen tolerance is 0.55% to accommodate it, and
   exact expected params are enforced fail-closed. Geometry was not altered.
   Alternative non-multiple-of-64 ff (~1650, +0.028%) was rejected per the
   frozen multiple-of-64 rule.
3. Modern block + Muon is ~2x slower than dense and Muon adds small
   single-digit-percent overhead; wall/tok/s/peak memory may vary with shared
   GPU conditions and are descriptive only (except the frozen tie-break).
   Final held-out eval loss on fixed windows is the gate metric.
4. A `NO-DATA` verdict fails closed and can never be reported as `PROMOTED` or
   `CONTROL_RETAINED` evidence; failed/invalid runs and exact counts/hashes are
   kept; seeds are never dropped; no outcome-driven retries or flag/threshold
   changes.
5. Preparation evidence at freeze time is local CPU only (CPU parameter
   counts/forward, schema/config validation, synthetic gate/tie-break tests,
   fail-closed runner/watcher/bundle tests); no GPU training or pod launch
   occurred. Any GPU result requires this exact frozen bundle/config.
