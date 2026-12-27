# Architecture Screen 2 (63M multi-arm screen, pre-registered)

Date: 2026-12-27. Status: frozen before launch. **No GPU or training run was
launched for this change**; all evidence below is local CPU code/tests and a
local bundle-build smoke test. No result is claimed here.

## Base, worktree and ported arm implementations

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/arch_screen2_wt`
- Branch: `research/architecture-screen-2`
- Base: `bf02653e18f960f758ca725a015a4c6ce459cd78` (the frozen screen-1
  harness commit), so screen-1 files, config and behavior are inherited
  unchanged and the running screen-1 worktree `arch_screen_wt` is not touched.
- Ported opt-in arm implementations onto this branch, preserving screen-1 files:
  - TTT fast-weight memory: cherry-picked `fb5b501f` (`research/ttt-fast-weight-memory`)
  - Gated DeltaNet hybrid: cherry-picked `069c0ed0` (`research/gated-deltanet-hybrid`)
  - Speedrun tricks: cherry-picked `c0810fc8` (`research/speedrun-tricks`)
- Conflicts were limited to `src/atomzero/transformer.py`,
  `research/train_dense_lm.py` and the eval/sample loaders. Resolutions keep
  every extension default-off and preserve the dense module tree/state-dict
  keys: a single `TransformerLM` accepts TTT, Gated DeltaNet and speedrun
  arguments; `TransformerLM.from_config` / `transformer_from_config` rebuild
  all three (plus legacy dense configs); checkpoint `config_dict()` records
  all opt-in keys; the trainer accepts all three flag families and checks
  TTT/hybrid/speedrun config mismatches on resume. TTT on a Gated DeltaNet
  linear layer is rejected (fail-closed; no arm combines them). Merged arm-code
  commit on this branch: `4757f9c3a5eccbea2aa048e4c6dc81c6e8c4b4f9`; later
  commits only add screen-2 harness/docs/tests.
- Screen-1 arms (`muon`, `modern`, `mtp2`) and `research/architecture_screen1_*`
  remain in the branch unchanged. They are **not rerun** by this config; their
  original branch worktrees and pinned commits are untouched.

## Reused baseline and frozen gate (same as screen 1)

- Baseline arm: `dense63m`, 8 layers, dim 768, 12 heads, ff 3072,
  **63,389,184 parameters**, frozen reference final eval loss
  **3.3584678508341312** nats/token on the fixed 64-window held-out split,
  seq 512 (reconstructed-from-checkpoint caveat carried over unchanged; see
  `research/architecture_screen1_config.json` / `docs/ARCHITECTURE_SCREEN_1.md`).
- Corpus/recipe/eval unchanged from screen 1: one contiguous 1 GB shard of
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (SHA-256 recorded per pod),
  seed 20261226, seq 512, batch 32, grad_accum 8, 3052 steps =
  400,031,744 tokens, AdamW lr 6e-4 cosine, warmup 16, `causal_sdpa=true`,
  gradient checkpointing off, final eval `research/eval_pretrain.py` on the
  last 64 windows with `data/chat_en_bpe8k.json`.
- PASS threshold reused: per-arm WIN iff final eval loss
  `<= baseline.eval_loss - 0.01` = **`<= 3.3484678508341312`**. Invalid,
  missing, or config/param-mismatched artifacts are `NO-DATA`; overall verdict
  is `ARMS_WIN` / `NO_WIN` / `INCOMPLETE` as in screen 1.

## Arms included (exact CLI flags; documented defaults only)

All arms use the frozen recipe and model shape `dim=768, layers=8, heads=12,
ff=3072, max_seq=512`; no per-arm tuning. Each arm is trained/evaluated from
its own pinned original branch worktree (bundle copies only the needed files),
while the screen-2 branch also contains the tested merged implementations.

| Arm | Branch / worktree / commit (pinned) | Exact `cli_args` appended to common recipe | Expected params | Delta vs baseline |
| --- | --- | --- | ---: | ---: |
| `speedrun` | `research/speedrun-tricks` / `speedrun_tricks_wt` / `c0810fc8` | `--speedrun-tricks --bigram-buckets 2048` | 64,965,888 | +1,576,704 (+2.49%) |
| `deltanet75` | `research/gated-deltanet-hybrid` / `gated_deltanet_wt` / `069c0ed0` | `--linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64` | 67,089,936 | +3,700,752 (+5.84%) |
| `ttt_rep_all` | `research/ttt-fast-weight-memory` / `ttt_memory_wt` / `fb5b501f` | `--memory-module ttt --ttt-layers all --ttt-mode replace_ffn --ttt-chunk 32` | 49,688,160 | -13,701,024 (-21.62%) |
| `ttt_res_e2` | `research/ttt-fast-weight-memory` / `ttt_memory_wt` / `fb5b501f` | `--memory-module ttt --ttt-every 2 --ttt-mode residual --ttt-chunk 32` | 75,434,544 | +12,045,360 (+19.00%) |

Full commit SHAs and per-arm `documented_defaults` / `expected_config_subset`
live in `research/architecture_screen2_config.json`:

- speedrun `c0810fc84fe582268bb4557cf026a4f0a434b5d8` — SmearGate (+768),
  U-Net skips (+3,072), hashed causal bigram embedding 2048x768 (+1,572,864).
- deltanet75 `069c0ed0db4148f36f3338cd03ffc7eb91388b71` — layer schedule
  `L,L,L,F,L,L,L,F`, chunk 64, conv kernel 4 default, chunkwise impl.
- ttt_rep_all / ttt_res_e2 `fb5b501f203f34494324d308eb8904c168bda7cc` —
  TTT heads 12 (model heads), eps 1e-6, learnable init on, chunk 32;
  `ttt_rep_all` selects layers `[0..7]` replace_ffn, `ttt_res_e2` selects
  `[0,2,4,6]` residual.
- `extra_files` are pinned per arm: `src/atomzero/ttt_memory.py` for both TTT
  arms, `src/atomzero/gated_deltanet.py` for deltanet75, none for speedrun.
- Parameter counts above were verified on CPU by constructing each merged
  arm configuration (`sum(p.numel())`); no training was run.

Caveats carried into the gate: all three architecture arms and speedrun have
non-identical parameter counts vs dense (see table) so a win promotes only to
a capacity-matched/multi-seed follow-up; `ttt_rep_all` is 21.62% smaller,
`ttt_res_e2` +19.00%, `deltanet75` +5.84%, `speedrun` +2.49% (bigram table
dominates). Pure-PyTorch TTT/Gated DeltaNet kernels are expected to cost more
wall time per token than dense SDPA/MLP, so wall time and `tok_s` are reported
alongside loss.

## Exact CLI/config capture and fail-closed checks

- Pod-side runner `research/architecture_screen2_runner.py` validates the
  config before any download/GPU work: required fields, computed token budget,
  per-arm source commit (40-hex), model dims, positive `expected_params`,
  string `cli_args`, non-empty `expected_config_subset`, safe `extra_files`,
  no duplicate CLI flags, and no arm flag overriding frozen recipe flags
  (`--dim`, `--steps`, `--lr`, `--seed`, etc.).
- Preflight requires every arm file (common + `extra_files`), checks
  `pins.json` config SHA/name/arm list when present, and runs each arm
  trainer's `--help` to verify every `--flag` in `cli_args` is accepted.
- After evaluation, `eval.json` must include the reconstructed checkpoint
  `config`; the runner and aggregate check `params == expected_params`, model
  dims/layers/heads/ff/seq, and every key in `expected_config_subset`
  (including nested `ttt` layers/mode/chunk/heads/eps/learnable_init, hybrid
  `layer_types`/ratio/impl/chunk_size/conv_kernel, speedrun flags/buckets).
  Any mismatch is `NO-DATA` (fail-closed), never a PASS.
- `artifacts/<arm>/run.json` records `cli_args`, `expected_config_subset`,
  `architecture_config`, `config_matches_expected`, `params`,
  `params_expected`, `source_commit`, `source`, `model`, `cmd` and `eval_cmd`.
  `status.json` carries `arms_meta` (every arm's exact CLI/model/params/config
  expectations) from the start and per-arm actual `params`, `cli_args`,
  `architecture_config`, `config_matches_expected` as they complete.
- Resume skip requires valid `run.json` + `eval.json` including exact
  `cli_args`, source commit, params and architecture config match.

## Expected compute/time relative to screen 1 (estimates, not results)

Screen 1 has 3 arms and was estimated at ~2-3 h / ~$0.50-$0.75 on one RTX 4090
(dense 63M ~1766 s / ~226k tok/s on the looped-ablation pod; cost ~$0.25/h).
Screen 2 has 4 arms and is ordered cheapest-estimated first (`speedrun`,
`deltanet75`, `ttt_rep_all`, `ttt_res_e2`) so a partial run still covers the
most arms if the pod ends early. Relative to one screen-1 dense-equivalent arm
(~30 min training):

- `speedrun`: ~1.0-1.2x per step (roughly 30-45 min) — small extra embedding
  lookup and skip-activation retention; unmeasured on GPU.
- `deltanet75`: ~1.3-2.5x per step (roughly 40-80 min) — pure-PyTorch chunked
  Gated DeltaNet is slower than SDPA at seq 512 (documented microbenchmark:
  fp16 GDN fwd+bwd ~80k tok/s vs causal SDPA ~565k tok/s per layer).
- `ttt_rep_all`: ~1.5-3x per step (roughly 45-90 min) — 8 TTT layers replace
  8 MLPs, chunk-32 triangular scans are pure PyTorch.
- `ttt_res_e2`: ~2-4x per step (roughly 60-120 min) — 4 TTT residual layers on
  top of attention+FFN; expected slowest arm.

Total pod estimate: roughly **2.5-5.5 h** training plus a few minutes for the
shared shard download and 64-window evals; at $0.25/h about **$0.65-$1.50**.
These are order-of-magnitude estimates only; actual wall time/`tok_s` come from
artifacts. Suggested pod TTL 9 h (watcher default `ARCH2_TIMEOUT_HOURS=9.0`),
spend cap $2.50; same one-pod, sequential, no-tuning, download-once protocol as
screen 1.

## What still needs a separate pod / can be added as a new arm

- The four active arms are intended for **one screen-2 pod** with the order
  above; none requires a code change to run. If TTL/credit is tight, the clean
  split is two pods with the same config entries: screen-2a `speedrun` +
  `deltanet75` (~1.2-2.5 h) and screen-2b `ttt_rep_all` + `ttt_res_e2`
  (~2-4 h) by copying those entries into a smaller config (runner/aggregate
  are config-driven).
- `speedrun_ff3200_control` (dense `ff=3200`, 64,962,048 params, +2.49% matched
  to speedrun) is deferred but ready as a **new arm entry only** (no code
  change); use it for the capacity-matched follow-up before attributing a
  speedrun win to the tricks.
- `deltanet50` (65,856,352 params) and `deltanet_all_linear` (68,323,520) are
  deferred ratio variants; add as new config arms (same branch/files) in a
  follow-up pod/screen.
- Other TTT schedules/chunks are deferred follow-up arms; config-only.
- The **looped transformer** was already tested with its own runner/harness
  (`research/looped-transformer-ablation`, NO-GO) and needs its own pod/harness,
  not this screen-2 config.
- Screen-1 arms (`muon`, `modern`, `mtp2`) are preserved and can be re-added as
  config entries (with `expected_config_subset`/`extra_files` added) if a
  same-pod rerun is ever wanted; they are not active here.

## Commands (local; no pod is started by this change)

```bash
# CPU tests (screen-2 + preserved screen-1 + three arm branches)
python -m pytest tests/test_architecture_screen2.py \
  tests/test_architecture_screen1_aggregate.py tests/test_ttt_memory.py \
  tests/test_gated_deltanet_hybrid.py tests/test_speedrun_tricks.py -q

# Build bundle dir + tar from the frozen config and pinned arm worktrees
python research/build_architecture_screen2_bundle.py \
  --out "$TEMP/opencode/arch2_bundle" --tar "$TEMP/opencode/arch2.tar"

# Pod (after upload/extract to /workspace/arch2)
bash /workspace/arch2/start_arch2.sh

# Local watcher (pod info JSON from `lium ps --json`)
python research/architecture_screen2_watch.py \
  --pod-info "$TEMP/opencode/lium_arch2.json" --out-dir "$TEMP/opencode"

# Standalone aggregation
python research/architecture_screen2_aggregate.py \
  --artifacts "$TEMP/opencode/arch2_artifacts/artifacts" \
  --out "$TEMP/opencode/arch2_summary.json"
```

## Risks / notes

- Screen-2 config is `schema_version: 2` and requires `extra_files` +
  `expected_config_subset` on every arm; the screen-2 validator is stricter
  than screen-1's and will not accept a screen-1 config without those fields
  (screen-1 files themselves are untouched and still test/pass unchanged).
- Bundle builder requires each pinned worktree HEAD/branch to match config and
  pins every copied file plus config SHA and arm metadata; dirty worktrees warn
  and are pinned by copied content only.
- Merged branch configs are supersets (e.g. `ttt: {"enabled": false}` on
  non-TTT arms); per-arm bundles still use the original branch code, and
  expected subsets only assert fields that branch actually writes.
- Single-seed gate; baseline is a frozen historical reference with the
  reconstructed-final-point caveat; shared GPU conditions affect wall time;
  no release/capability/ASI/RSI/Terminal-Bench claim follows from a win.
