# Modern Block + Muon Optimizer Confirmation (pre-registered)

Date: 2026-12-27. Status: **frozen before launch**. No result is claimed here.
No GPU training, no Lium pod launch and no pod mutation were part of preparing
this change; all evidence in this commit is local CPU tests, CPU parameter
counting/routing verification, local bundle assembly and `py_compile`. This is
confirmation only: it is not a release, capability, ASI/RSI or Terminal-Bench
claim. Publishing remains local-only.

## Motivation and provenance (verified from disk)

The confirmed modern-block package (worktree
`C:/Users/biris/AppData/Local/Temp/opencode/modern_confirmation_wt`, branch
`research/modern-block-confirmation`, pre-registration commit
`fccc70cc011c9ef1a18b234cc8523adb7b6c1392`, results commit
`1d093774c8dabf1a9bb2d7a36148aa359f804ae5`) produced a 3-seed paired PASS for
the modern-block arm on fresh seeds 20261227-20261229:

- Frozen config `research/modern_confirmation_config.json` (name
  `modern_block_confirmation_63m_20261227`, schema_version 1):
  raw/LF bytes 11434, SHA-256
  `9e58671e80ebae2d6a7fe55fc4704a0c615242a63995d3f9ecae6fc0948225d2`;
  canonical JSON (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`)
  bytes 10118, SHA-256
  `a8abee1e0b75ad160b53e6b68b1afee0040df33e30748763e741bf15e4e695b4`.
- Arms at the frozen 63M/400M-token recipe (3052 steps):
  - `baseline`: dense 63M control, 8L/dim 768/12H/ff 3072,
    **63,389,184 params** (dense reference / capacity baseline);
  - `modern`: same width/depth/heads with the modern block preset (RoPE,
    RMSNorm, SwiGLU, QK-norm, value residual, gated attention), ff=2048,
    **63,027,047 params** (-362,137 / -0.57% vs dense).
- Result doc `docs/ARCHITECTURE_MODERN_CONFIRMATION.md` records PASS: 6/6 runs
  VALID, all 3 per-seed deltas negative, mean delta
  `-0.2584926337003708` nats, sample sd `0.011286950141669872`, paired Cohen's
  dz `-22.901902680162593`. Per-seed losses (baseline / modern):
  `20261227`: `3.3694148994982243` / `3.107110343873501` (delta
  `-0.26230455562472343`); `20261228`: `3.348595641553402` /
  `3.1028023548424244` (delta `-0.24579328671097755`); `20261229`:
  `3.364942468702793` / `3.0975624099373817` (delta
  `-0.2673800587654114`). Caveat: modern is ~2x slower than dense
  (`~109,134` vs `~217,494` tok/s).

The audited Modern + Muon combination worktree (worktree
`C:/Users/biris/AppData/Local/Temp/opencode/modern_muon_wt`, branch
`research/modern-muon-combo`, audited PASS at HEAD
`4bcefb6eda2dd199e84ed44fa12e27aec237c307`, clean) merges the two Architecture
Screen 1 winners:

- modern block: `research/modern-block-upgrades`, commit
  `f6c68778dc62d5f5c85cb633975633116ea7c7f1`
  (`docs/MODERN_BLOCK_UPGRADES.md`);
- Muon optimizer: `research/muon-optimizer`, commit
  `5ae28263a808308b7d408f93a0aed2d47b27206c` (`docs/MUON_OPTIMIZER.md`).

Combination doc: `docs/MODERN_MUON_COMBO.md`. The combined arm uses the exact
modern architecture at ff=2048, **63,027,047 params** (Muon does not change the
parameter count), and the opt-in Muon flags below. CPU verification of the
combined 63M model on the audited commit confirms 63,027,047 total params, and
`route_parameters` partitions all of them exactly once: **Muon: 48 tensors,
56,696,832 params** (all 2D hidden matrices: attention `in_proj_weight`/
`out_proj.weight`, SwiGLU `gate_proj`/`up_proj`/`down_proj`, and the 2D
`attn_gate.weight` projection) and **AdamW: 65 tensors, 6,330,215 params**
(token embedding tied with head, RMSNorm/QK-norm scales, 1D gates/biases,
scalar `value_gate`). **Parameter-count note:** the frozen dense
reference/capacity baseline is 63,389,184 params; the confirmed modern-block
architecture arm (and therefore both paired arms in this package) is exactly
63,027,047 params (-0.57% vs dense, as confirmed in the prior modern-block
package). Candidate and paired AdamW baseline have identical parameter count
(delta 0).

This is the combined stack: confirmed modern block architecture (RoPE,
RMSNorm, SwiGLU, QK-norm, value residual, gated attention, ff=2048) + Muon
optimizer, compared against the frozen confirmed modern-block AdamW runs on the
same seeds (plus dense baseline reporting). Only the optimizer changes between
the paired arms; architecture, init, data order, token budget, recipe and eval
windows are identical.

## Branch, worktree and base

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_muon_conf_wt`
- Branch: `research/modern-muon-confirmation`
- Base / audited combo HEAD: `4bcefb6eda2dd199e84ed44fa12e27aec237c307`
  (`fix(train): validate full resume config and optimizer metadata`; parent
  combo chain includes the audited modern+Muon merge and tests; no DeltaNet
  modifications carried).
- Harness files (new `modernmuon_confirmation_*` names):
  `research/modernmuon_confirmation_schema.py`,
  `research/modernmuon_confirmation_runner.py`,
  `research/modernmuon_confirmation_aggregate.py`,
  `research/modernmuon_confirmation_watch.py`,
  `research/build_modernmuon_confirmation_bundle.py`,
  `research/modernmuon_confirmation_config.json` (primary reuse config),
  `research/modernmuon_confirmation_paired_config.json` (paired fallback
  config), `tests/test_modernmuon_confirmation.py`, and this PREREG doc.
- Round tag in configs/artifacts: `modern_muon_confirmation_v1`.
- Phase: `modern_muon`.

## Frozen candidate arm and exact flags

Confirmed modern architecture (identical to the frozen confirmed modern-block
package): 8 layers, dim 768, 12 heads, ff=2048, max_seq 512,
`causal_sdpa=true`, modern block preset enabled (`--modern-block`: RoPE,
RMSNorm, SwiGLU, QK-norm, value residual, gated attention,
`logit_softcap=0.0`). Parameters: **63,027,047** (verified from the frozen
confirmed modern config/artifacts and by CPU instantiation on the audited combo
commit). Dense reference arm is ff=3072, **63,389,184 params**, no extra flags.

Exact `cli_args` appended to the frozen recipe command:

```text
--modern-block
--optimizer muon
--muon-lr 0.02
--muon-momentum 0.95
--muon-ns-steps 5
--muon-wd 0.1
--muon-scale standard
```

(Nesterov enabled by default; AdamW fallback group uses `--lr 6e-4`, betas
(0.9, 0.95), weight_decay 0.1; both groups follow the same warmup+cosine
schedule shape from their base lrs.)

Paired baseline arm `modern` uses exactly the first flag (`--modern-block`)
and legacy AdamW (`--optimizer` omitted / default `adamw`), same `--ff 2048`,
same recipe and eval. In the primary reuse config the three `modern_s<seed>`
runs are the frozen confirmed modern-block AdamW artifacts; in the paired
fallback config they are rerun fresh with the same pinned baseline source
(`modern_block_wt` commit `f6c68778dc62d5f5c85cb633975633116ea7c7f1`). Dense
reference arm `baseline` is `ff=3072`, 63,389,184 params, no extra flags.

### Parameter routing evidence (local CPU, frozen in tests)

On the full candidate model (`ff=2048`, 63,027,047 params), `route_parameters`
partitions all trainable parameters exactly once:

- **Muon: 48 tensors, 56,696,832 params** — every 2D hidden matrix: attention
  `in_proj_weight`/`out_proj.weight`, SwiGLU `gate_proj`/`up_proj`/`down_proj`
  and gated attention `attn_gate.weight` (2D hidden projection, intentionally
  routed to Muon; `attn_gate.bias` stays on AdamW).
- **AdamW: 65 tensors, 6,330,215 params** — tied token embedding/head
  (`tok.weight`), RMSNorm weights (`ln1`, `ln2`, `ln`), QK-norm weights
  (`q_norm`, `k_norm`), all biases, and scalar `value_gate` (layers 1..7).
  RoPE removes `pos.weight` from the model entirely.

Focused tests `tests/test_modern_muon_combo.py` (from the audited combo
commit) cover combined flags, exact 63,027,047 parameter count and 48/65
tensor routing, legacy AdamW bit-identical default, combined forward/backward/
optimizer step, checkpoint/resume architecture+optimizer validation, and a tiny
CPU smoke train. Local CPU suite result at freeze time:
`tests/test_modern_muon_combo.py` + `tests/test_modern_block.py` +
`tests/test_muon_optimizer.py` + `tests/test_transformer_causal.py` +
`tests/test_transformer_generate_penalty.py` = **75 passed in 31.36s**;
confirmation harness tests `tests/test_modernmuon_confirmation.py` = **45
passed in 43.20s** (all local CPU; includes synthetic PASS/FAIL/NO-DATA gate
tests, fail-closed frozen SHA-256 pin checks, bundle pin verification, plus
audit regression tests for paired watcher output isolation/12 h timeout,
aggregate atomic fail-closed writes, watcher stale-summary/timeout fail-closed
handling, and runtime checkpoint optimizer/architecture metadata validation on
fresh, final-checkpoint-reuse and resume paths).

## Frozen recipe, data, evaluation and pinned shard

Identical to the confirmed modern-block package; shared by every run:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 bytes,
  SHA-256 `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  fetched once per pod by HTTP Range, verified for size, vocab range, token
  count and pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
  Runner fails closed if the computed shard SHA-256 differs.
- **Data split**: train sampler consumes the first 781,312 non-overlapping
  513-token chunks; validation is the last 64 chunks, identical to the
  confirmed modern-block package.
- **Recipe**: `seq 512`, `batch 32`, `grad_accum 8`, effective
  **131,072 tokens/step**, **3,052 steps = 400,031,744 tokens**, AdamW cosine
  `lr 6e-4` (Muon base `lr 0.02`), `warmup 16`, `log_every 20`,
  `val_every 100`, `save_every 500`, `causal_sdpa=true`,
  `gradient_checkpointing=false` (`--causal-sdpa --no-checkpoint`). No
  `--val-chunks` override.
- **Gate evaluation**: each run's own `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` (atomically promoted to `eval.json` after
  validation). Metric: main next-token `loss` over the last 64 held-out
  windows; bpb/ppl/params/step/seen/config are validated fail-closed.

## Seeds, run plan and compute efficiency

Seeds: **20261227, 20261228, 20261229** — the exact confirmed modern-block
slate (distinct from Screen 1 seed 20261226). Reusing the identical
seeds/config/shard/frozen artifacts is what makes the paired per-seed
`muon - adamw` deltas valid.

### Primary config: `research/modernmuon_confirmation_config.json`

Mode `baseline_mode = "reuse_modern_frozen"`. Runs **ONLY 3 candidate runs**
(one pod, sequential):

1. `modern_muon_s20261227` (modern block + Muon)
2. `modern_muon_s20261228`
3. `modern_muon_s20261229`

Paired baseline artifacts are read from the frozen confirmed modern-block
artifacts directory (pinned default
`C:/Users/biris/AppData/Local/Temp/opencode/modconf_artifacts/artifacts`,
overridable with `--baseline-artifacts`):

- 3 paired modern-block AdamW baseline runs `modern_s<seed>` (gate comparison).
- 3 dense baseline runs `baseline_s<seed>` (validated and reported as delta vs
  dense; not a gate input).

Integrity pins for reused artifacts (fail-closed in the aggregate): every
reused `run.json` and `eval.json` must match its pinned SHA-256 in
`modern_baseline_pin.artifact_sha256` (all 6 artifacts: 3 `modern_s<seed>` + 3
`baseline_s<seed>`); each reused `run.json` must carry modern-confirmation
`schema_version=1`, `name="modern_block_confirmation_63m_20261227"`, exact
source branch/commit/worktree pins (`modern_s<seed>`:
`research/modern-block-upgrades` / `f6c68778...`; dense `baseline_s<seed>`:
`research/looped-transformer-ablation` / `723e5af4...`), exact frozen
train/eval commands (and NO Muon flags in AdamW/dense commands), params
63,027,047 (modern) / 63,389,184 (dense), expected modern/dense eval config,
`windows=64`, `seq=512`, `step=3052`, `seen=400031744`, corpus
bytes/tokens/shard SHA-256, finite positive loss, and no Muon optimizer
metadata. The aggregate records actual and expected SHA-256 hashes of every
reused `run.json`/`eval.json` and the modern config pin.

**Documented fallback if expected baseline artifacts are missing/mismatched**:
the primary verdict is fail-closed `NO-DATA` (never PASS, no mixing partial,
mutated or silently substituted baselines); build and run the paired fallback
config `research/modernmuon_confirmation_paired_config.json` on one pod
(below).

### Fallback config: `research/modernmuon_confirmation_paired_config.json`

Mode `baseline_mode = "paired"`. Runs **6 pre-registered runs** sequentially on
one pod: for each seed, `modern_s<seed>` (AdamW baseline) then
`modern_muon_s<seed>` (candidate), using the same arm code pins, exact flags,
recipe, shard and eval. Dense reference `baseline_s<seed>` is reused from the
frozen modern artifacts directory when available (reported only; missing dense
reference is a warning and reports delta vs dense as null; present-invalid
dense fails closed). No outcome-driven retries, flag changes, seed dropping or
per-arm tuning.

## Fail-closed validation and frozen decision gate

Config validation (`validate_config`) rejects any mismatch in schema_version,
round, phase, name, baseline_mode, config_role/counterpart, base commit, seeds,
run order, capacity match, dense reference spec, optimizer flags, corpus,
recipe, eval, modern baseline pin (including every artifact SHA-256),
modern reference numbers, arms (order, families, source pins, extra files,
models, expected params, delta percentages, cli_args, documented defaults,
expected config subsets, optimizer metadata), decision rules, resume policy,
runner settings or budget. The pod runner verifies all bundled file
pins/blobs/config SHA-256 and arm trainer `--help` acceptance before GPU work;
the aggregate validates artifacts fail-closed.

`VALID` run: `run.json` and `eval.json` exist, parse, and pass all checks:
expected harness/round/name/phase/run_id/arm/seed, tokens 400,031,744, steps
3052, finite positive eval loss, windows 64, seq 512, `seen` 400,031,744,
`step` 3052, params equal expected (63,027,047 for both paired arms; dense
63,389,184) and inside the 1.0% capacity tolerance vs dense baseline, eval
config matches the arm's `expected_config_subset` (modern_block/RoPE/RMSNorm/
SwiGLU/QK-norm/value-residual/gated-attn true, logit_softcap 0.0,
causal_sdpa true for modern and candidate; modern features off/absent for
dense), exact frozen train/eval commands and configured `cli_args` (no
duplicate/unexpected/forbidden recipe flags, no Muon flags on the AdamW/dense
baselines), source commit/branch match, corpus bytes/tokens/SHA-256 equal the
pinned shard, and optimizer metadata: candidate `optimizer_name="muon"` with
exact `optimizer_config` (`muon_lr 0.02`, `muon_momentum 0.95`,
`muon_ns_steps 5`, `muon_nesterov true`, `muon_wd 0.1`, `muon_scale
standard`); paired baseline `adamw`/null; reused modern baselines must not
claim Muon metadata and must match their pinned file SHA-256s.

Runner checkpoint metadata is runtime-verified, not hardcoded: before eval on
both fresh training completion and final-checkpoint reuse (step 3052, seen
400,031,744), and before `--resume` from an intermediate checkpoint, the runner
reads the checkpoint's `optimizer_name`, `optimizer_config`, `base_lr`,
`warmup` and `config` and validates them fail-closed against the selected
arm/config and frozen recipe (candidate must carry explicit Muon metadata
matching the pinned Muon config; architecture config must match the arm's
`expected_config_subset`; base lr 6e-4 and warmup 16). The pinned legacy
`modern_block_wt` paired-baseline trainer did not write `optimizer_name`/
`optimizer_config`; absent optimizer metadata is accepted as legacy AdamW/null
for the paired `modern` baseline arm only, while any non-AdamW claim fails.
`config_matches_expected` and the `optimizer_name`/`optimizer_config`/
`architecture_config` written into `run.json` come from the validated runtime
checkpoint metadata. A mismatch or missing required metadata fails closed with
a nonzero runner exit and no `run.json` for that run.

For each pre-registered seed `s`, `delta_s = modern_muon_eval_loss_s -
modern_eval_loss_s` (muon - adamw).

- **PASS** iff **all 6 paired runs are VALID** (3 `modern_s<seed>` AdamW
  baselines + 3 `modern_muon_s<seed>` candidates) AND **all 3 per-seed
  deltas are strictly `< 0`** AND **`mean(delta) <= -0.01` nats** (a 1e-12
  nats float-representation tolerance only lets an exact `-0.01` boundary
  pass). Dense reference artifacts do not enter the gate.
- **FAIL** if all 6 paired runs are VALID and the gate is not met.
- **NO-DATA** if any of the 6 paired runs is missing/corrupt/schema-invalid,
  any reused modern baseline fails its pinned SHA-256 or schema validation,
  or if present-but-corrupt/invalid/mismatched dense reference artifacts fail
  validation (missing dense artifacts alone are only a warning). NO-DATA can
  never PASS. Seeds are never dropped; no outcome-driven reruns, retries with
  changed flags or per-arm tuning. Technical retries reuse identical flags and
  `--resume`; failed runs are recorded and kept.

Reported per run/seed/aggregate: final eval loss (nats), ppl, bpb, params and
capacity match; per-seed paired delta (muon - adamw); per-seed delta vs dense
(candidate - dense and AdamW baseline - dense) when dense reference is
complete; bpb deltas; train wall seconds, tok/s and wall/tok_s ratios
(candidate / paired baseline); aggregate mean, sample sd (ddof=1), min, max,
paired Cohen's dz = mean(delta)/sd(delta); mean baseline/candidate/dense
losses and each gate condition individually; reused artifact SHA-256
provenance hashes (actual and expected). Wall/tok_s are reported for context
and may vary with shared GPU conditions; final eval loss on frozen held-out
windows is the gate metric.

## Budget, TTL and launch plan (NOT executed)

All planning estimates only, not results; no pod is created by this commit.
One separate Lium pod (1x RTX 4090, template Pytorch/CUDA, `$0.30/h`), all
runs sequential, no parallel sweeps, no per-arm tuning, no checkpoint upload
during training.

- **Primary reuse config**: 3 candidate runs only. Estimate ~4.0 h / ~$1.20
  at $0.30/h (assuming ~3,800 s per modern-block+Muon run = confirmed modern
  AdamW ~3,665 s plus small single-digit Muon orthogonalization overhead, one
  shared 1 GB shard download and three 64-window evals). Frozen budget: TTL
  **8.0 h**, spend cap **$2.40**.
- **Paired fallback config**: 6 runs (3 modern AdamW ~3,665 s + 3 Muon
  candidate ~3,800 s). Estimate ~7.0 h / ~$2.10 at $0.30/h. Frozen budget:
  TTL **12.0 h**, spend cap **$3.60**.
- Watcher polls status over ssh; on `state=done` builds remote tar with
  `--exclude='artifacts/*/ckpt/model*.pt'`, downloads via scp, extracts and
  hashes a manifest, destroys the pod immediately with `lium rm`, removes any
  stale summary/done/failed files, runs the local aggregate/gate (passing
  `--baseline-artifacts`/config default), and only after aggregate exits 0 with
  a valid summary writes done JSON + summary/log. Aggregate itself removes a
  stale `--out` up front and writes via temp file + atomic replace. On runner
  failure/timeout, or aggregate timeout/exception/nonzero or missing/invalid
  summary, the watcher writes a failed JSON (`reason` set), returns nonzero,
  writes no done JSON and leaves the pod for inspection unless
  `--destroy-on-failed` is passed.
- Watcher defaults are derived from the selected `--config` (CLI/env overrides
  still work). Primary config (`--config` omitted or
  `research/modernmuon_confirmation_config.json`): remote workspace
  `/workspace/modernmuonconf`, timeout 8.0 h (`budget.ttl_hours`), remote tar
  `/workspace/modernmuonconf_results.tar.gz`, local prefix `modernmuonconf`
  (`modernmuonconf_watch_done.json`, `modernmuonconf_watch_failed.json`,
  `modernmuonconf_summary.json`, `modernmuonconf_results.tar.gz`,
  `modernmuonconf_artifacts/`, `modernmuonconf_artifacts_manifest.json`,
  `modernmuonconf_watch.log`, `modernmuonconf_aggregate.log`), default pod info
  `$TEMP/opencode/lium_modernmuonconf.json`.
- Paired fallback config: **required flag** `--config
  research/modernmuon_confirmation_paired_config.json` selects remote workspace
  `/workspace/modernmuonconf_paired`, timeout 12.0 h (`budget.ttl_hours`),
  remote tar `/workspace/modernmuonconf_paired_results.tar.gz`, local prefix
  `modernmuonconf_paired` (`modernmuonconf_paired_watch_done.json`,
  `modernmuonconf_paired_watch_failed.json`, `modernmuonconf_paired_summary.json`,
  `modernmuonconf_paired_results.tar.gz`,
  `modernmuonconf_paired_artifacts/`,
  `modernmuonconf_paired_artifacts_manifest.json`,
  `modernmuonconf_paired_watch.log`, `modernmuonconf_paired_aggregate.log`),
  and default pod info `$TEMP/opencode/lium_modernmuonconf_paired.json`.
  Primary and paired outputs never collide; a paired watch does not delete
  primary artifacts. The paired config contains the required
  `runner.workspace` and `budget.ttl_hours` fields used for derivation. Optional
  `--baseline-artifacts` points at the frozen modern artifacts directory for
  dense-reference delta reporting only (not a gate input).

Commands (local machine; run after final commit so pins match; `$TEMP` =
`C:/Users/biris/AppData/Local/Temp`):

```bash
# 0) Local CPU contract tests / syntax:
PYTHONPATH=src python -m pytest tests/test_modern_muon_combo.py \
  tests/test_modern_block.py tests/test_muon_optimizer.py \
  tests/test_transformer_causal.py tests/test_transformer_generate_penalty.py \
  tests/test_modernmuon_confirmation.py -q
python -m py_compile research/modernmuon_confirmation_schema.py \
  research/modernmuon_confirmation_runner.py \
  research/modernmuon_confirmation_aggregate.py \
  research/modernmuon_confirmation_watch.py \
  research/build_modernmuon_confirmation_bundle.py

# 1) Build the primary bundle dir + tar (3 candidate runs):
python research/build_modernmuon_confirmation_bundle.py \
  --config research/modernmuon_confirmation_config.json \
  --out "$TEMP/opencode/modernmuonconf_bundle" \
  --tar "$TEMP/opencode/modernmuonconf.tar"

# 2) Create ONE 1x RTX 4090 Lium pod (TTL 8.0 h, spend cap $2.40), upload and
#    extract modernmuonconf.tar into /workspace/modernmuonconf, then:
bash /workspace/modernmuonconf/start_modernmuonconf.sh
python /workspace/modernmuonconf/status_modernmuonconf.py \
  --workspace /workspace/modernmuonconf

# 3) Record `lium ps --json` pod info to $TEMP/opencode/lium_modernmuonconf.json
#    and start the local watcher (downloads artifacts, destroys pod, aggregates
#    against the frozen modern artifacts; override --baseline-artifacts if the
#    modern confirmation artifacts were saved elsewhere):
python research/modernmuon_confirmation_watch.py \
  --pod-info "$TEMP/opencode/lium_modernmuonconf.json" \
  --out-dir "$TEMP/opencode" \
  --baseline-artifacts "$TEMP/opencode/modconf_artifacts/artifacts"

# 4) Standalone aggregation (also run automatically by the watcher):
python research/modernmuon_confirmation_aggregate.py \
  --artifacts "$TEMP/opencode/modernmuonconf_artifacts/artifacts" \
  --config research/modernmuon_confirmation_config.json \
  --baseline-artifacts "$TEMP/opencode/modconf_artifacts/artifacts" \
  --out "$TEMP/opencode/modernmuonconf_summary.json"

# 5) Fallback ONLY if frozen modern baseline artifacts are missing/invalid:
python research/build_modernmuon_confirmation_bundle.py \
  --config research/modernmuon_confirmation_paired_config.json \
  --out "$TEMP/opencode/modernmuonconf_paired_bundle" \
  --tar "$TEMP/opencode/modernmuonconf_paired.tar"
# create one pod (TTL 12.0 h, spend cap $3.60), extract into
# /workspace/modernmuonconf_paired, then:
bash /workspace/modernmuonconf_paired/start_modernmuonconf.sh
python /workspace/modernmuonconf_paired/status_modernmuonconf.py \
  --workspace /workspace/modernmuonconf_paired
# record `lium ps --json` pod info to
# $TEMP/opencode/lium_modernmuonconf_paired.json and start the paired watcher
# (`--config` is required for paired selection; it derives the paired remote
# workspace, 12.0 h timeout, remote tar and modernmuonconf_paired_* local
# outputs; optionally pass --baseline-artifacts for dense delta reporting):
python research/modernmuon_confirmation_watch.py \
  --pod-info "$TEMP/opencode/lium_modernmuonconf_paired.json" \
  --out-dir "$TEMP/opencode" \
  --config research/modernmuon_confirmation_paired_config.json \
  [--baseline-artifacts "$TEMP/opencode/modconf_artifacts/artifacts"]
```

Resume/skip: a run is skipped only if its `run.json` and `eval.json` pass the
same fail-closed validation used by the aggregate; a final checkpoint (step
3052, seen 400,031,744) is reused for eval only; partial checkpoints resume
with `--resume` (checkpoint optimizer metadata must match `--optimizer muon`;
legacy AdamW checkpoints are treated as AdamW). The runner continues
remaining pre-registered runs after a failure and records failures in
`status.json`.

## Source pins and hashes (frozen)

### Harness, configs and tests (LF-normalized bytes SHA-256 = committed blob SHA-256)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `research/modernmuon_confirmation_schema.py` | 66147 | `073176a17cb011ea27f16075afcfbc212deaf2b4903a7e142eb418de6c72ba10` |
| `research/modernmuon_confirmation_runner.py` | 53841 | `f1fbc3c8a229097009cc64024f36634a8d6644a6d129ac9e583bfb19be2e0b59` |
| `research/modernmuon_confirmation_aggregate.py` | 36728 | `a21eaaeb8b1aee27eb87b04a1ebbad3e83c2f6e2674bbeb2ff644d613a7ef0d2` |
| `research/modernmuon_confirmation_watch.py` | 20566 | `7ebe311fe223f76b01c09f91f953ee85ad1198ab20c9fecb4b34f027c250e064` |
| `research/build_modernmuon_confirmation_bundle.py` | 24064 | `6cf45e61966b6cbeaa09cf11a99624bd5466ec15853788d98b832b8965d79ecd` |
| `research/modernmuon_confirmation_config.json` | 25435 | `feb4cf2bf64e4050cefb75a9ae935846f072f68167409049799dc0f440b524fc` |
| `research/modernmuon_confirmation_paired_config.json` | 25330 | `5b6fb42532e59a57d4fcd443cf92289d22efa938ed25e264d10cf4d4d723255c` |
| `tests/test_modernmuon_confirmation.py` | 93624 | `8ea0a60698c0373af9b3e93cdebea9162f4578b716ed01bdcad993d213f1c977` |

Canonical JSON hashes (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`
UTF-8 bytes, independent of CRLF/LF checkout):

| Config | Canonical JSON bytes | Canonical JSON SHA-256 |
| --- | ---: | --- |
| `research/modernmuon_confirmation_config.json` | 22321 | `4223b923ccdd439b7ddf356f24f5ef358326f39b445768100448f5c4e0302098` |
| `research/modernmuon_confirmation_paired_config.json` | 22138 | `face76cd82c5203f015f0c367fc657bc576083d2519d3c51d9ef8624dedb2fab` |

`pins.json` generated per bundle records each copied file's actual bytes and
SHA-256 plus arm git blob SHA-1/commit pins; the runner and pod `check_env.py`
verify them fail-closed. Bundle pins cover actual bundled bytes; the table
hashes are over LF-normalized bytes (equal to committed blob bytes).

### Pinned candidate arm source files (commit `4bcefb6eda2dd199e84ed44fa12e27aec237c307`)

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `ad0471c4219a8881777b3809b594523256dd16b2` | `04728969d6fd234a86355989c140dcbb318c7cb6469cb67fe17887fcce0fa672` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `66d20c22363981b2d7d11fee88533f0698f7cb40` | `c06bf8bd4565bc9ec2527bad57747f73ce290a8e7dc78127e181a017cf20d17c` |
| `research/eval_pretrain.py` | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | `e68f51efb3d7a3f9bb64cbb3a8e9b596d410cbb1` | `f4c9f05162e4729773317e678ecf5f6cb15cf5b2bb8e1426e958f9dc73e36f5d` |
| `src/atomzero/muon.py` | `19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf` | `7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4` |

The bundle builder verifies every copied candidate-arm file's git blob hash
against commit `4bcefb6e` even if the confirmation branch HEAD later advances
with docs/config/test-only commits (the pinned commit must be an ancestor of
worktree HEAD).

### Pinned paired baseline arm source files (`modern_block_wt`, commit `f6c68778dc62d5f5c85cb633975633116ea7c7f1`)

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `ad0471c4219a8881777b3809b594523256dd16b2` | `04728969d6fd234a86355989c140dcbb318c7cb6469cb67fe17887fcce0fa672` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `f2592c6cb17764105e5735048cbe09eefe3f57d0` | `aef620eeb8d2dc4238c6d3c85999fa0d5864162f3d4d1434b1d43e1dd99caf74` |
| `research/eval_pretrain.py` | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | `e68f51efb3d7a3f9bb64cbb3a8e9b596d410cbb1` | `f4c9f05162e4729773317e678ecf5f6cb15cf5b2bb8e1426e958f9dc73e36f5d` |

Dense reference (`baseline_s<seed>`) source remains `looped_transformer_wt`
commit `723e5af4cdcab28731adfeeba4f5e431ee8291bd` (validated fail-closed from
the frozen artifacts; not rerun and not bundled).

## No-claim wording (frozen)

**Confirmation only.** A PASS confirms the confirmed modern block + Muon
optimizer stack (ff=2048, 63,027,047 params, frozen 63M/400M-token recipe,
seeds 20261227-20261229) beats the frozen paired modern block AdamW baseline on
all 3 pre-registered seeds with mean delta <= -0.01 nats. It is **not a
release**, capability, ASI/RSI or Terminal-Bench claim, and does not by itself
promote the stack to the default/product path; only after this confirmation
may the combined stack be proposed for default promotion or follow-up design
lines. Publishing remains local-only. Negative results and failed runs are
kept and reported with exact counts, hashes and blockers.

## Caveats (frozen)

1. Confirmation only; no release/capability/ASI/RSI/Terminal-Bench claim.
2. The confirmed modern-block PASS numbers are the frozen paired baseline
   provenance (exact artifacts reused in primary mode); Screen 1
   single-seed numbers are not gate inputs. Seeds 20261227-20261229 are
   reused deliberately because they are the confirmed modern-block slate.
3. Parameter counts verified from disk: dense reference/capacity baseline
   63,389,184; confirmed modern block (ff=2048) and modern+Muon candidate both
   exactly 63,027,047 (-362,137 / -0.57% vs dense; Muon vs AdamW delta 0). No
   component-level attribution between modern architecture and optimizer is
   claimed beyond the frozen combined arm vs frozen modern AdamW baseline.
4. Primary reuse mode is compute-efficient (3 candidate runs only) and depends
   on the frozen confirmed modern-block AdamW artifacts; all 6 reused artifact
   files are SHA-256 pinned. If those expected baseline artifacts are
   missing/mismatched the verdict is fail-closed NO-DATA and the documented
   paired fallback config is the only permitted rerun plan (6 fresh runs on
   one pod). Dense reference is reported, not a gate input; missing dense
   artifacts are a warning while corrupt/invalid/mismatched dense artifacts
   fail closed.
5. Modern block is ~2x slower than dense and Muon Newton-Schulz on 48 hidden
   matrices adds a small single-digit percent compute overhead; wall time and
   tok/s are reported for context and may vary with shared GPU conditions.
   Final eval loss on the fixed held-out windows is the gate metric.
6. Local CPU verification of this frozen package (parameter counts/routing,
   guarded/serialized tests, synthetic PASS/FAIL/NO-DATA gate tests, frozen
   SHA-256 pin checks and bundle pins) is the only evidence before launch; GPU
   results do not exist yet.
