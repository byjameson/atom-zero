# Modern Block Component Ablation Screen (pre-registered)

Date: 2026-12-28. Status: **frozen before launch**. No result is claimed here.
No GPU training and no Lium pod launch were part of preparing this change; all
evidence in this commit is local CPU tests, CPU parameter counting, synthetic
PASS/FAIL/NO-DATA gate tests, local bundle assembly and `py_compile`. This is a
single-seed screening package: it is **not** a release, capability, ASI/RSI or
Terminal-Bench claim. Publishing remains local-only.

## Goal and design choice

The confirmed modern block preset (RoPE + RMSNorm + SwiGLU + QK-norm + value
residual + gated attention; ff=2048, 63,027,047 params) beat the dense63m
baseline by mean **-0.2585 nats** on a 3-seed paired confirmation (seeds
20261227-20261229, per-seed [-0.2623, -0.2458, -0.2674], dz -22.90; see
`docs/MODERN_BLOCK_UPGRADES.md`). The confirmed gain does not say which of the
six components carries it, or whether a cheaper five-component subset retains
most of the gain.

This package pre-registers **leave-one-out** screening at the frozen 63M recipe:

- `modern_full` — the confirmed six-component preset (control);
- six `loo_<component>` arms — the other five components enabled individually,
  dropping exactly one component (`rope`, `rmsnorm`, `swiglu`, `qk_norm`,
  `value_residual`, `gated_attn`).

Leave-one-out directly measures the marginal value of each component inside the
confirmed block and yields six candidate cheaper subsets, each directly
comparable to both `modern_full` and the shared frozen dense baseline on one
seed and one pod. Add-one (dense + one component) arms are pre-computed and
listed under **deferred arms** for a later decomposition screen; running both
families would double pod time. Logit softcap is not part of the confirmed
preset and has no confirmed cap value, so it is deliberately deferred rather
than tuned into this screen.

## Branch, worktree and base

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_ablation_wt`
- Branch: `research/modern-block-ablation`
- Base / pinned arm-code commit:
  `f5d8a8cd9d013ae3a6ebe3d1116a4d71ed3c1a98` (merged mainline modern block
  code; this ablation branch only adds research/config/docs/tests, no model
  code changes)
- Round tag in config/artifacts: `modern_block_ablation_v1`
- Phase: `modern_block_ablation`
- Harness files (new `modernablation_*` names):
  `research/modernablation_schema.py`, `research/modernablation_runner.py`,
  `research/modernablation_aggregate.py`,
  `research/modernablation_watch.py`,
  `research/build_modernablation_bundle.py`,
  `research/modernablation_config.json`, `tests/test_modernablation.py`, and
  this PREREG doc.

Every arm's `source` pin points at the same branch/worktree/commit
`research/modern-block-ablation` / `modern_ablation_wt` /
`f5d8a8cd9d013ae3a6ebe3d1116a4d71ed3c1a98`. The bundle builder verifies the
pinned commit is an ancestor of the worktree HEAD, the branch matches, the
needed files are clean (ignoring this harness's config/docs/research/test
additions), and every copied file's git blob matches `f5d8a8cd` exactly.

### Frozen arm import closure (all 7 arms)

Every arm's frozen bundle and pins include the complete pinned local import
closure for the trainer/model/eval stack from commit `f5d8a8cd` (verified by
recursive AST closure + isolated extracted-tar imports):

- `src/atomzero/__init__.py`
- `src/atomzero/transformer.py`
- `src/atomzero/gated_deltanet.py` (top-level `transformer` import)
- `src/atomzero/muon.py` (`train_dense_lm` imports `build_optimizer`)
- `src/atomzero/ttt_memory.py` (`TransformerLM` resolves TTT layers on every
  construction; `Block` imports `TTTLinearMemory` when TTT is enabled)
- `src/atomzero/lora.py` (`eval_pretrain` -> `research.adapter_runtime` ->
  `atomzero.lora`)

The recursive AST closure from `research/train_dense_lm.py` resolves exactly
`atomzero.gated_deltanet`, `atomzero.muon`, `atomzero.transformer`,
`atomzero.ttt_memory` plus package `__init__.py`; `lora.py` is additionally
required by the eval/adapter import path. Config `extra_files` for all seven
arms is therefore
`["src/atomzero/gated_deltanet.py", "src/atomzero/muon.py",
"src/atomzero/ttt_memory.py"]`; runner and bundle builder common source lists
include all six `src/atomzero/*.py` files. Every arm bundle therefore contains
10 closure files (`src/atomzero/*.py` six + four `research/*.py`), and
`pins.json` records git blob/source-commit pins for all of them. Optional lazy
`research.routed_model` is only imported by `adapter_runtime` if a checkpoint
directory contains `router.json`, which these artifacts do not; it is not part
of this closure.

## Seed and frozen baseline

Single-seed screen convention from Architecture Screen 1/2: **seed 20261226**,
with the **shared frozen dense63m baseline** reused unchanged (not rerun on
this pod):

- `dense63m`: 8 layers, dim 768, 12 heads, ff 3072, **63,389,184 params**,
  frozen final eval loss **3.3584678508341312** nats/token on the fixed
  64-window held-out split (seq 512, `research/eval_pretrain.py`). Its
  reconstructed-final-point caveat is carried over unchanged (see
  `research/architecture_screen1_config.json` and
  `research/architecture_screen2_config.json`).
- Seed-freshness note: `20261226` is the exact Screen-1/2 single-seed screen
  seed and matches the frozen baseline recipe. `20261227`-`20261229` were the
  confirmed modern-block seeds; `20261230`-`20261232` are the reserved fresh
  slate of the architecture Screen-2 confirmation. Using a different seed
  would break comparability with the shared frozen dense baseline unless a
  fresh paired baseline were added; that is deferred as confirmation work.

## Frozen recipe, corpus and evaluation

Identical to Screen 1/2 and the confirmed modern-block package; no per-arm
tuning of optimization or data order:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 bytes,
  SHA-256 `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  fetched once per pod by HTTP Range, verified for size, vocab range, token
  count and pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
  Runner and aggregate fail closed on any shard mismatch.
- **Data split**: train sampler consumes the first 781,312 non-overlapping
  513-token chunks; validation is the last 64 chunks, identical to Screen 2.
- **Recipe**: `--dim 768 --layers 8 --heads 12 --seq 512 --batch 32
  --grad-accum 8 --steps 3052 --lr 6e-4 --warmup 16 --seed 20261226
  --log-every 20 --val-every 100 --save-every 500 --causal-sdpa
  --no-checkpoint`; tokens/step 131,072; total 400,031,744 tokens; AdamW
  (default, `--optimizer` not passed). Per-arm model width `--ff` comes from
  the frozen arm model and may not be overridden by arm `cli_args`.
- **Gate evaluation**: each arm's own `research/eval_pretrain.py
  --checkpoint <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` (atomically promoted to `eval.json` after
  validation). Primary metric: main next-token `loss` over the last 64 held-out
  windows (nats/token); `bpb`/`ppl` reported but not gate inputs.
- **Pod layout**: workspace `/workspace/modernablation`; per-arm code under
  `arms/<arm>/...`; artifacts under `artifacts/<arm>/` (`run.json`,
  `eval.json`, `ckpt/`, logs); durable `status.json`. One pod, seven arms
  sequential, no parallel sweeps, no per-arm tuning.

## Active arms: exact CLI args, models and expected configs

All arms use `dim=768, layers=8, heads=12, max_seq=512, vocab=8192,
causal_sdpa=true`, `logit_softcap=0.0`, AdamW lr 6e-4, warmup 16. Exact
`cli_args` are appended after the frozen recipe flags in the runner command:

| Arm | Role / dropped | ff | Exact `cli_args` | Expected params | Delta vs dense |
| --- | --- | ---: | --- | ---: | ---: |
| `modern_full` | control (none) | 2048 | `--modern-block` | **63,027,047** | -362,137 (-0.5713%) |
| `loo_rope` | leave-one-out: rope | 2048 | `--rmsnorm --swiglu --qk-norm --value-residual --gated-attn` | **63,420,263** | +31,079 (+0.0490%) |
| `loo_rmsnorm` | leave-one-out: rmsnorm | 2048 | `--rope --swiglu --qk-norm --value-residual --gated-attn` | **63,040,103** | -349,081 (-0.5507%) |
| `loo_swiglu` | leave-one-out: swiglu | 3099 | `--rope --rmsnorm --qk-norm --value-residual --gated-attn` | **63,389,759** | +575 (+0.0009%) |
| `loo_qk_norm` | leave-one-out: qk_norm | 2048 | `--rope --rmsnorm --swiglu --value-residual --gated-attn` | **63,026,023** | -363,161 (-0.5729%) |
| `loo_value_residual` | leave-one-out: value_residual | 2048 | `--rope --rmsnorm --swiglu --qk-norm --gated-attn` | **63,027,040** | -362,144 (-0.5713%) |
| `loo_gated_attn` | leave-one-out: gated_attn | 2048 | `--rope --rmsnorm --swiglu --qk-norm --value-residual` | **62,953,223** | -435,961 (-0.6878%) |

### Valid flag combinations (verified against merged mainline trainer)

`--modern-block` forces all six modern flags on; there are no preset
"minus-one" switches. Therefore `modern_full` uses `--modern-block`, while
every leave-one-out arm omits `--modern-block` and passes exactly the five
individual component flags listed above. All flags are accepted by
`research/train_dense_lm.py --help` on the pinned commit and map to
`TransformerLM` keyword arguments. No TTT/hybrid/speedrun/Muon/softcap flags
are used on active arms; the reconstructed checkpoint config must have those
families disabled/absent (fail-closed check).

`expected_config_subset` per arm asserts `vocab 8192, dim 768, layers 8,
heads 12, ff <arm ff>, max_seq 512, causal_sdpa true, modern_block
<true only for modern_full>, rope/rmsnorm/swiglu/qk_norm/value_residual/
gated_attn <exact per-arm booleans>, logit_softcap 0.0`. Any mismatch between
the checkpoint config and the frozen subset is `NO-DATA`, never a PASS.

### Parameter math and capacity match (fail-closed)

Standard dense baseline (`ff=3072`): non-block params `8192*768 + 512*768 +
2*768 = 6,686,208`; each block = LayerNorm `1,536` + attention `2,362,368` +
LayerNorm `1,536` + MLP `(768*ff + ff) + (ff*768 + 768) = 1537*ff + 768`; for
`ff=3072`, `63389184` total. Across 8 blocks, dense-MLP slope is
`8*1537 = 12,296` params per ff unit.

Modern block at `ff=2048` (all six features): non-block embed + final RMSNorm
`6,292,224`; per block RMSNorm `1,536` + attention `2,362,368` + qk-norm
`128` + gated-attn `768*12+12 = 9,228` + SwiGLU `3*768*2048 = 4,718,592` +
value-residual gates `7` across layers 1..7; total **63,027,047** (-0.5713% vs
dense). Component parameter deltas vs dense at fixed config: RoPE removes
`pos` (-393,216); RMSNorm removes norm biases (-13,056 on 17 norms); QK-norm
adds `2*64*8 = 1,024`; value residual adds 7 scalar gates; gated attention adds
`73,824`; SwiGLU vs dense MLP at `ff=2048` adds `1,570,048` per layer
(`+12,560,384` total).

- `loo_rope`: removes RoPE -> restores `pos` table: `63027047 + 393216 =
  63,420,263` (+0.0490%).
- `loo_rmsnorm`: LayerNorm instead of RMSNorm: `63027047 + 13,056 =
  63,040,103` (-0.5507%).
- `loo_swiglu`: dense GELU MLP at `ff=3099`; modern-minus-swiglu total
  `25,284,455 + 12,296*3099 = 63,389,759` (+575, +0.0009%; neighbor `ff=3098`
  gives 63,377,463, `ff=3100` gives 63,402,055). This is a width-matched
  SwiGLU-vs-GELU-MLP comparison, not same-ff.
- `loo_qk_norm`: `63027047 - 1024 = 63,026,023` (-0.5729%).
- `loo_value_residual`: `63027047 - 7 = 63,027,040` (-0.5713%).
- `loo_gated_attn`: `63027047 - 73,824 = 62,953,223` (-0.6878%).

**Capacity criterion (frozen)**: `capacity_match.baseline_params =
63,389,184`, `capacity_match.tolerance_pct = 1.0`; every arm's
`expected_params`, `param_delta_vs_baseline_pct`, `model.ff` and
`param_matched=true` are frozen in config and rejected if mutated. Every
run's `eval.json` params must equal its `expected_params` exactly and be within
1.0% of baseline. All counts above were verified by CPU instantiation
(`sum(p.numel() for p in model.parameters())`) on the pinned mainline commit.

## Deferred arms (config-only, not run in this screen)

`research/modernablation_config.json` also freezes six add-one arms
(dense baseline plus one component) for a later decomposition screen; each is
within 0.62% of dense63m params:

| Deferred arm | ff | Exact `cli_args` | Expected params |
| --- | ---: | --- | ---: |
| `add_rope` | 3072 | `--rope` | 62,995,968 |
| `add_rmsnorm` | 3072 | `--rmsnorm` | 63,376,128 |
| `add_swiglu` | 2048 | `--swiglu` | 63,358,464 |
| `add_qk_norm` | 3072 | `--qk-norm` | 63,390,208 |
| `add_value_residual` | 3072 | `--value-residual` | 63,389,191 |
| `add_gated_attn` | 3072 | `--gated-attn` | 63,463,008 |

Logit softcap (`--logit-softcap C`, zero params) is deferred because the
confirmed preset deliberately omits it and no cap value has been confirmed; a
follow-up arm must pre-register `C` explicitly. The schema validates the
deferred arm specs too, and tests verify their CPU parameter counts.

## Frozen gate, metrics and attribution rule

Config validation is strict/fail-closed; runner/aggregate validate artifacts
against the frozen config, pinned source commit, pinned corpus SHA-256, exact
CLI commands, exact params and full `expected_config_subset`.

- **Per-arm outcome**: `PASS` (`WIN`) iff artifacts are `VALID` and final eval
  loss `<= baseline.eval_loss - 0.01` = **`<= 3.3484678508341312`** (a 1e-12
  nats float-representation tolerance only lets an exact boundary pass).
  `FAIL` if valid but above threshold. `NO-DATA` if `run.json`/`eval.json` is
  missing, corrupt, or fails any schema/CLI/param/config/corpus check. Overall
  verdict: `INCOMPLETE` if any arm is `NO-DATA`; else `ARMS_WIN` if any arm
  passes; else `NO_WIN`. `NO-DATA` never passes.
- **Pre-registered component screening contrast** (descriptive, single seed):
  for each leave-one-out arm `C`, `drop_cost_C = eval_loss(loo_C) -
  eval_loss(modern_full)`. Report `drop_cost_C`, `beats_dense_gate`, and
  `retains_modern_gain_within_margin = valid AND PASS vs dense AND
  drop_cost_C <= +0.01 nats` (`retention_margin_nats = 0.01`, same 1e-12
  float tolerance). `component_hurts_beyond_margin = drop_cost_C > +0.01`.
  If `modern_full` is `NO-DATA`, all contrasts are `NO-DATA` (null).
- **Reported per arm/aggregate**: final eval loss, delta vs dense baseline
  (nats), params/expected/match/capacity, param delta %, exact `cli_args`,
  reconstructed architecture config, train wall seconds, tok/s, ppl/bpb,
  source/artifact/corpus hashes, drop cost vs `modern_full`, dense-gate flag
  and retention label.
- **Multiple comparisons / caveat (frozen)**: six leave-one-out contrasts are
  screened at one seed with **no multiplicity adjustment**. The +/-0.01 nats
  margin equals the dense gate threshold but is small relative to the
  confirmed modern-block per-seed paired sd 0.0113 nats (though paired
  differences were highly consistent, dz -22.9 over 3 seeds). Treat any
  single-seed contrast near +/-0.01-0.02 nats as unresolved; no component may
  be called unnecessary or harmful, and no arm promoted, without a fresh
  multi-seed paired confirmation. No outcome-driven reruns, seed dropping or
  flag changes are allowed; technical retries reuse identical flags and
  `--resume`.
- **No-claim wording**: screening only; not a release, capability, ASI/RSI or
  Terminal-Bench claim.

## Fail-closed validation implemented

- `modernablation_schema.validate_config` rejects any mutation in schema
  version, round, phase, name, base commit, seed, capacity match, baseline,
  corpus (including pinned shard SHA-256), recipe, eval, arm order/keys/roles/
  dropped components/source/model/ff/expected params/param delta/CLI flags/
  documented defaults/expected config subsets/caveats, run order, decision
  gate/retention margin/no-claim wording, resume, runner settings, budget and
  deferred arm specs.
- `modernablation_runner`: verifies `pins.json` (every bundled file bytes/
  SHA-256, config SHA-256, arm file git blob/source-commit pins), checks every
  arm trainer's `--help` accepts all configured flags, downloads/verifies the
  1 GB shard SHA-256 and vocab range, validates final checkpoint metadata
  (step/seen/deduplicated params/config/base_lr/warmup/optimizer) before
  reuse/acceptance, validates each `eval.json` through the schema before
  atomic promotion, and writes fail-closed `run.json` + `status.json`.
  Checkpoint param counting deduplicates shared tensor storages so the tied
  `tok.weight`/`head.weight` pair is counted once, matching
  `sum(p.numel() for p in model.parameters())`; wrong param counts still fail
  closed. Invalid/mismatched artifacts are skipped only if they already pass
  full validation; otherwise they are regenerated or reported failed.
- `modernablation_aggregate`: validates config and every arm's
  `run.json`/`eval.json` through the schema (exact tokens/steps/seed/harness/
  round/name, exact train and eval command flag sets, corpus provenance,
  params and checkpoint config subset, required finite `run.eval_loss`
  matching eval.json and required `run.baseline_eval_loss` matching the frozen
  baseline), recomputes gate and contrasts, and exits nonzero on any integrity
  problem.
- `modernablation_watch`: clears stale local summary/done/failed files at the
  start of every watch and again before aggregation; every failure path
  (runner failure, watch timeout, tar/scp failure or timeout, extraction
  failure, aggregate failure/timeout) clears stale summary/done and writes
  fail-closed failed JSON; success writes done only after aggregate exits 0
  with a valid summary. The remote tar includes the config, runner and schema;
  extraction uses path-traversal/link checks plus the tarfile `data` filter
  where available.
- `build_modernablation_bundle.py`: validates config, copies pinned files,
  checks worktree branch/ancestor/blob pins, writes `pins.json` and the
  checksum-verifying `check_env.py` / `status_modernablation.py` /
  `start_modernablation.sh` pod helpers.

## Validation evidence (local CPU; no GPU/pod run)

Commands (run on this branch; `$TEMP` = `C:/Users/biris/AppData/Local/Temp`):

```bash
PYTHONPATH=.:src python -m pytest tests/test_modernablation.py \
  tests/test_modern_block.py tests/test_transformer_causal.py \
  tests/test_transformer_generate_penalty.py -q
python -m py_compile research/modernablation_schema.py \
  research/modernablation_runner.py \
  research/modernablation_aggregate.py \
  research/modernablation_watch.py \
  research/build_modernablation_bundle.py
PYTHONPATH=.:src python research/build_modernablation_bundle.py \
  --out "$TEMP/opencode/modernablation_bundle" \
  --tar "$TEMP/opencode/modernablation.tar"
```

Validation result recorded after the frozen files were written:

- `python -m pytest tests/test_modernablation.py -q` -> **29 passed in
  247.71s** (includes CPU parameter instantiation for all 7 active + 6 deferred
  arms, recursive AST import-closure check, **extracted-tar isolated per-arm
  integration test** that sets cwd to each arm directory and `PYTHONPATH` only
  to `<armdir>;<armdir>/src`, runs `research/train_dense_lm.py --help` and a
  tiny + full-size model construction check with exact PREREG params and
  module paths inside the extracted arm, real CPU TransformerLM state_dict
  save/load through `_checkpoint_metadata` for `modern_full` and `loo_swiglu`
  proving tied `tok.weight`/`head.weight` params are deduplicated to the exact
  expected counts while wrong counts fail closed, tiny forward/backward/
  causality/config roundtrip per active arm, config mutation rejection,
  fail-closed artifact mutations, synthetic PASS/FAIL/NO-DATA gate + retention
  boundary tests, watcher stale-output/timeout/extract-failure paths, bundle
  pin verification, and current-hash checks).
- `python -m pytest tests/test_modernablation.py tests/test_modern_block.py
  tests/test_transformer_causal.py tests/test_transformer_generate_penalty.py
  -q` -> **80 passed in 296.07s**.
- `python -m py_compile` on all five harness modules -> clean (exit 0).
- `python research/build_modernablation_bundle.py --out
  "$TEMP/opencode/modernablation_bundle" --tar
  "$TEMP/opencode/modernablation.tar"` (rebuilt from the clean final commit)
  -> exit 0, **77 pinned files** (per arm: 6 `src/atomzero/*.py` closure files
  + 4 `research/*.py` = 10, x7 = 70; plus config/runner/schema/tokenizer =
  4; plus generated check_env/status/start = 3), non-empty tar;
  `verify_bundle_pins` validated every bundled file and arm blob pin, and the
  tar listing contains `muon.py` and `ttt_memory.py` (and `gated_deltanet.py`)
  for every arm.

### Final bundle build receipt (this frozen package)

- Bundle dir: `$TEMP/opencode/modernablation_bundle`; tar:
  `$TEMP/opencode/modernablation.tar`
- **Tar size:** 454,918 bytes; **SHA-256:**
  `3a2c2f0fec3c9153e702b7b771847945ef15392e4f48a85796f1eccdbb24c651`
- **Pins count:** 77; `pins.json` config SHA-256 =
  `bb41f4b4fd2434442fc5784844768ea6c1eb3b16993e1d6e8c64856c77eef8f3`
  (matches bundled/raw config file SHA-256); canonical config SHA-256 =
  `db874995202c5603f1abc485ab093562df1f9af4d2d3c3c4700e2a9755dd1c25`.
- `verify_bundle_pins` problems = `[]`; all arm metadata
  `worktree_dirty=false`, pinned source commit `f5d8a8cd` verified as ancestor
  with every copied file blob matching the pinned commit.
- Tar listing verified to contain
  `arms/<arm>/src/atomzero/{__init__,transformer,lora,gated_deltanet,muon,ttt_memory}.py`
  and the four pinned `research/` files for all 7 arms.
- Isolated extracted-tar check (fresh temp extraction; per arm cwd =
  extracted `arms/<arm>`, `PYTHONPATH=<armdir>;<armdir>/src` only,
  `PYTHONNOUSERSITE=1`): all 7 arms `train_dense_lm.py --help` rc=0 with no
  `ModuleNotFoundError`, tiny forward logits shape `(2,16,64)` finite, all
  imported `atomzero.*`/`research.*` module files resolved inside that arm's
  extracted directory, and exact CPU full-model params matched PREREG:
  `modern_full` 63,027,047; `loo_rope` 63,420,263; `loo_rmsnorm` 63,040,103;
  `loo_swiglu` 63,389,759; `loo_qk_norm` 63,026,023;
  `loo_value_residual` 63,027,040; `loo_gated_attn` 62,953,223.

No GPU result exists yet.

## Launch plan, pod setup and compute estimate (not executed)

One separate Lium pod, **1x RTX 4090**, template Pytorch/CUDA (`$0.30/h`), all
seven arms sequential on that pod; no parallel sweeps, no per-arm tuning, no
checkpoint upload during training. Estimated wall time: ~3,665 s (~1.02 h) per
modern-class arm from the confirmed modern-block runs, x7 = ~7.1 h training
plus one shared 1 GB shard download and seven 64-window evals => **~7.5 h**,
**~$2.25** at $0.30/h. Propose TTL **12.0 h**, spend cap **$3.60**. If pod
time is tight, the clean split is two pods using the same frozen config/code
by copying subsets of arm entries (pod A: `modern_full` + first three LOO arms
~3.6 h; pod B: remaining three ~3.1 h); no code change is needed, but this
screen is pre-registered as one-pod sequential.

```bash
# Local CPU contract tests and syntax check (run after final commit):
python -m pytest tests/test_modernablation.py -q
python -m py_compile research/modernablation_schema.py \
  research/modernablation_runner.py \
  research/modernablation_aggregate.py \
  research/modernablation_watch.py \
  research/build_modernablation_bundle.py

# Build bundle dir + tar from the frozen config and pinned worktree:
python research/build_modernablation_bundle.py \
  --out "$TEMP/opencode/modernablation_bundle" \
  --tar "$TEMP/opencode/modernablation.tar"

# Upload/extract tar to /workspace/modernablation on a 1x RTX 4090 pod, then:
bash /workspace/modernablation/start_modernablation.sh
python /workspace/modernablation/status_modernablation.py \
  --workspace /workspace/modernablation

# Local watcher (record `lium ps --json` pod info first):
python research/modernablation_watch.py \
  --pod-info "$TEMP/opencode/lium_modernablation.json" --out-dir "$TEMP/opencode"

# Standalone aggregation (also run automatically by the watcher):
python research/modernablation_aggregate.py \
  --artifacts "$TEMP/opencode/modernablation_artifacts/artifacts" \
  --out "$TEMP/opencode/modernablation_summary.json"
```

Resume/skip: an arm is skipped only if existing `run.json` + `eval.json` pass
the aggregate's fail-closed validation; a valid final checkpoint (step 3052,
seen 400,031,744) is reused for eval only; partial checkpoints resume with
`--resume` (trainer checks full architecture config); failed arms are recorded
in `status.json` and remaining arms continue. Watcher downloads artifacts
(without `model*.pt`, including config/runner/schema/pins), destroys the pod
immediately with `lium rm`, clears stale summary/done/failed files at start
and before aggregation, aggregates, and writes done JSON only if the aggregate
exits 0 with `integrity_ok=true`; otherwise clears stale done/summary and
writes fail-closed failed JSON (including tar/scp/extract/aggregate timeouts).

## Source pins and hashes (frozen)

### Harness, config and tests (LF-normalized bytes SHA-256 = committed blob SHA-256)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `research/modernablation_schema.py` | 53581 | `d97fc8b1453359873cbb0102eaff988c5c58fe6248860d41af9da8b1632433cd` |
| `research/modernablation_runner.py` | 43012 | `0fca2d095c01f8dff32e35a2a4665d9a9853a38d461b0f50819fc7ad2c0e69cb` |
| `research/modernablation_aggregate.py` | 14948 | `cd9f84a9b652a6686dbe801a14fc76c888d9e55034478fe2b01fe784a099abef` |
| `research/modernablation_watch.py` | 17453 | `26e438219aa0bca413d6a4c5459d4f1519159dec411d921eff9733d4d19415d2` |
| `research/build_modernablation_bundle.py` | 22895 | `adf02dad9591e1960dd81518c2a02950ff87b5857a19132202eba76c2b34792d` |
| `research/modernablation_config.json` | 33919 | `bb41f4b4fd2434442fc5784844768ea6c1eb3b16993e1d6e8c64856c77eef8f3` |
| `tests/test_modernablation.py` | 58861 | `3d2d9c02d98797011d72f30b50519010474ab54d77d18310e8104d86e1c7abfe` |

Canonical JSON hash (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`
UTF-8 bytes, independent of CRLF/LF checkout) for
`research/modernablation_config.json`: 26,809 bytes, SHA-256
`db874995202c5603f1abc485ab093562df1f9af4d2d3c3c4700e2a9755dd1c25`.

`pins.json` generated per bundle records each copied file's actual bytes and
SHA-256 plus arm git blob SHA-1/commit pins; the runner and pod `check_env.py`
verify them fail-closed. Table hashes are over LF-normalized bytes (equal to
committed git blob bytes); bundle pins cover actual bundled bytes.

### Pinned arm source files (commit `f5d8a8cd9d013ae3a6ebe3d1116a4d71ed3c1a98`)

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `749cb67504ea88d92639c59532b6a4f63508a602` | `51b4cae394542b8b6768f2aeb958034eee1ee17fde6275a80fc438a5e7128b59` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `src/atomzero/gated_deltanet.py` | `eed6180fc58d38fc6accf867f5e6ea2e53f8a232` | `d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c` |
| `src/atomzero/muon.py` | `19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf` | `7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4` |
| `src/atomzero/ttt_memory.py` | `46a795824a6af36cd2a5f8c16c93a3680bdeec46` | `8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `64a4f0f0f8a24ace8b7444af7cef319b290e9ea7` | `e9dd7d2db4e5a01816b6d778a2b426458ab833bdb448c5794028729c86e20863` |
| `research/eval_pretrain.py` | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |

## Caveats (frozen)

1. Screening only; no release/capability/ASI/RSI/Terminal-Bench claim.
2. Single seed (20261226) and frozen historical dense baseline with its
   reconstructed-final-point caveat; all seven live arms share one pod, but
   cross-pod baseline nondeterminism remains a residual caveat.
3. Six leave-one-out contrasts at one seed with no multiplicity adjustment;
   +/-0.01 nats is a screening margin, not a significance test, and is small
   relative to the ~0.0113 nats modern-block per-seed paired sd. Treat
   contrasts near +/-0.01-0.02 nats as unresolved and confirm any survivor with
   a fresh multi-seed paired candidate-vs-modern_full confirmation.
4. Capacity matched within 1.0% via frozen per-arm ff. Only `loo_swiglu`
   changes ff (3099) to match dense-GELU params; it therefore tests a
   width-matched SwiGLU-vs-GELU-MLP contrast, not the same ff. Other LOO arms
   keep ff=2048 and differ by <=0.69% params.
5. Leave-one-out measures marginal contribution in the presence of the other
   five components; interactions mean a component could be removable alone yet
   helpful in combination. Add-one and multi-removal subsets are deferred
   follow-up, as is logit softcap with an explicit pre-registered cap.
6. Modern block is ~2x slower than dense (~109k vs ~217k tok/s in the
   confirmed runs); wall time/tok_s are reported for context and vary with
   shared GPU conditions. Final eval loss on fixed held-out windows is the
   gate metric.
7. Local CPU verification of this frozen package (parameter counts, guarded
   tests, synthetic PASS/FAIL/NO-DATA gate and contrast tests, fail-closed
   schema mutations, bundle pin checks) is the only evidence before launch;
   GPU results do not exist yet. Negative results and failed runs are kept
   and reported with exact counts, hashes and blockers. Publishing remains
   local-only.

## Post-run validator correction (2026-12-28, after all 7 arms completed)

After all seven arms completed on `atomzero-modernablation` (pod destroyed,
full artifacts downloaded), the frozen aggregate exited rc=1 with one
problem per arm: `run.json expected_params=None expected <n>`. Root cause:
`modernablation_runner.py` records the expected parameter count in
`run.json` under `params_expected` (and the actual count under `params`),
while `modernablation_schema.validate_run_artifacts` read the nonexistent
`expected_params` key; the test fixture had supplied both keys, masking the
mismatch. No arm config, recipe, eval data, threshold, gate or verdict logic
was changed.

Correction: `validate_run_artifacts` now reads `params_expected` (fail-closed:
must equal the frozen config expected count exactly; `params` equality is
checked separately as before), and the test fixture no longer supplies the
nonexistent `expected_params` key. Re-running the corrected aggregate on the
unchanged downloaded artifacts (config SHA-256
`bb41f4b4fd2434442fc5784844768ea6c1eb3b16993e1d6e8c64856c77eef8f3`) exits 0
with `integrity_ok=true`, `problems=[]`, all 7 arms PASS, verdict `ARMS_WIN`.
Run/eval artifacts are unmodified; both original and corrected hashes are
recorded here for audit.

| File (post-run corrected) | Bytes | SHA-256 |
| --- | ---: | --- |
| `research/modernablation_schema.py` | 53581 | `3514f2782cfb94248e955c065a3b6d72fd9f550c5787df5d1264dc74ef311463` |
| `tests/test_modernablation.py` | 58806 | `bc884e5f0f3fb1a095689cf3083cd8edf11fe30ae1e980261227c0be3328068c` |
