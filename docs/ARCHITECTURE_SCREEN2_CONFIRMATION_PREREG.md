# Architecture Screen 2 Capacity-Matched Multi-Seed Confirmation (pre-registered)

Date: 2026-12-27. Status: frozen before launch. **No result is claimed here.**
No GPU training and no Lium pod launch were part of preparing this change; all
evidence in this commit is local CPU tests, CPU parameter counting, local
bundle assembly and `py_compile`. This is confirmation only: it is not a
release, capability, ASI/RSI or Terminal-Bench claim. Publishing remains
local-only.

This package contains **two independent pre-registered phases with separate
configs**, so each can run on its own pod when resources are free:

1. `deltanet` — paired fresh baseline vs capacity-matched Gated DeltaNet 3:1
   hybrid (`research/arch2_deltanet_confirmation_config.json`).
2. `ttt` — paired fresh baseline vs capacity-matched residual causal TTT
   memory (`research/arch2_ttt_confirmation_config.json`).

Neither phase touches existing frozen Screen 1/Screen 2 files, existing
worktrees or the main repository.

## Branch, worktree and base

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/arch2_confirmation_wt`
- Branch: `research/architecture-screen2-confirmation`
- Base: `ae8559e5560c294812d2e93f59d73dcc2e472ae8` (latest
  `research/architecture-screen-2` commit, Screen 2 results doc)
- Round tag in configs/artifacts: `architecture_screen2_confirmation_v1`
- Harness files (new, all with new `arch2_confirmation_*` names):
  `research/arch2_confirmation_schema.py`,
  `research/arch2_confirmation_runner.py`,
  `research/arch2_confirmation_aggregate.py`,
  `research/arch2_confirmation_watch.py`,
  `research/build_arch2_confirmation_bundle.py`,
  `tests/test_arch2_confirmation.py`, plus this PREREG doc.

## Motivation and Screen 2 provenance (verified from disk)

Architecture Screen 2 (`arch_screen2_wt`, branch
`research/architecture-screen-2`, commit
`ae8559e5560c294812d2e93f59d73dcc2e472ae8`, frozen config
`research/architecture_screen2_config.json` SHA-256
`3c14304725771c007aeb716953de6484698901bf29fdadff381a11e9a7fd0229`,
results doc `docs/ARCHITECTURE_SCREEN_2_RESULTS.md` blob SHA-256
`072838ad5ed11b81ad8cf0a991b0c75e012631b558fcd20427fddf4a9cc5cd57`,
protocol doc `docs/ARCHITECTURE_SCREEN2.md` blob SHA-256
`9626da840104a5c1da83b489e0512f3505dd6b35c33305398c5105e0f4131b40`)
reported `ARMS_WIN` on a single seed (`20261226`) with frozen dense baseline
eval loss **3.3584678508341312**:

| Screen 2 arm | Params | Eval loss | Delta vs baseline | Gate |
| --- | ---: | ---: | ---: | --- |
| frozen `dense63m` | 63,389,184 | 3.3584678508341312 | 0 | reference |
| `deltanet75` | 67,089,936 (+5.84%) | 3.1544077657163143 | -0.20406008511781693 | PASS |
| `ttt_res_e2` | 75,434,544 (+19.00%) | 3.28389685600996 | -0.07457099482417107 | PASS |

Screen 2 explicitly requires capacity-matched multi-seed confirmation before
any default promotion. These two phases supply that confirmation for the two
winners, one at a time, with fresh paired baselines on the same pod/seed.
Screen 2 numbers above are reference only and are **not** part of the
confirmation gate.

## Fresh seeds and paired run order

Seeds: **20261230, 20261231, 20261232** (3 fresh seeds per phase; 6 runs per
phase; identical seed slate in both configs). Run order per phase is paired
per seed, baseline first then candidate:

1. `baseline_s20261230`
2. `<candidate>_s20261230`
3. `baseline_s20261231`
4. `<candidate>_s20261231`
5. `baseline_s20261232`
6. `<candidate>_s20261232`

Seed-freshness check: no existing 63M LM training configuration
(`architecture_screen1_config.json` seed `20261226`,
`architecture_screen2_config.json` seed `20261226`, modern-block confirmation
seeds `20261227`-`20261229`, or looped-ablation configs) uses
`20261230`-`20261232`. A search of the main repo and all local worktrees found
these numbers only as unrelated JEPA applied evaluation *split* seeds in
`jepa_applied_round11/12/13` docs/manifests and `STATE.md` (`20261230`,
`20261231`, `20261232` respectively); they are not 63M LM trainer seeds and are
not used by any baseline/candidate run here. They are used as the
prompt-specified fresh slate for this confirmation.

## Exact arm configs

| Phase | Arm | Branch / worktree / pinned commit | Model | Expected params | Delta vs baseline | `cli_args` appended to recipe | Extra files |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `deltanet` | `baseline` | `research/looped-transformer-ablation` / `looped_transformer_wt` / `723e5af4cdcab28731adfeeba4f5e431ee8291bd` | 8L, dim 768, 12H, ff 3072 (dense) | **63,389,184** | 0 (0%) | *(none)* | *(none)* |
| `deltanet` | `deltanet` | `research/gated-deltanet-hybrid` / `gated_deltanet_wt` / `069c0ed0db4148f36f3338cd03ffc7eb91388b71` | 8L, dim 768, 12H, **ff 2771**, hybrid L,L,L,F,L,L,L,F | **63,388,840** | **-344 (-0.000543%)** | `--linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64` | `src/atomzero/gated_deltanet.py` |
| `ttt` | `baseline` | same baseline pin | 8L, dim 768, 12H, ff 3072 (dense) | **63,389,184** | 0 (0%) | *(none)* | *(none)* |
| `ttt` | `ttt_res` | `research/ttt-fast-weight-memory` / `ttt_memory_wt` / `fb5b501f203f34494324d308eb8904c168bda7cc` | 8L, dim 768, 12H, **ff 2092**, residual TTT on layers 0,2,4,6 | **63,384,464** | **-4,720 (-0.007446%)** | `--memory-module ttt --ttt-every 2 --ttt-mode residual --ttt-chunk 32` | `src/atomzero/ttt_memory.py` |

All other architecture and recipe hyperparameters are identical to Screen 2;
only `ff` is changed to capacity-match. `ff` is a positive integer with no
divisibility constraint in either trainer.

### Exact parameter math and capacity-match criterion

Standard dense baseline (`vocab 8192`, `dim 768`, `layers 8`, `heads 12`,
`max_seq 512`, tied head): non-block parameters `8192*768 + 512*768 + 2*768 =
6,686,208`; each block = LayerNorm `1,536` + `MultiheadAttention` `2,362,368`
+ LayerNorm `1,536` + MLP `(768*ff + ff) + (ff*768 + 768) = 1537*ff + 768`.
For `ff=3072`: `8 * 7,087,872 + 6,686,208 = 63,389,184`. Across 8 blocks, the
MLP slope is `8 * 1537 = 12,296` parameters per `ff` unit.

- **Deltanet phase**: each `GatedDeltaNet` mixer has `in_proj 768x2304 =
  1,769,472`, depthwise conv `3*768*4 + 3*768 = 11,520`, `z_proj 589,824`,
  `out_proj 589,824`, `a_proj/b_proj 2 * 9,216 = 18,432`, biases `24`,
  `o_norm 64` => `2,979,160`, vs full attention `2,362,368` => `+616,792` per
  linear layer. Six linear layers (`L,L,L,F,L,L,L,F`) => `+3,700,752`
  independent of `ff`. Exact equal-parameter solution:
  `ff = 3072 - 3,700,752 / 12,296 = 2771.0279765777486`; nearest integer
  `ff=2771` gives `63,388,840` (`-344`, `-0.0005426793315402199%`). Neighbor
  `ff=2770` gives `63,376,544` (`-12,640`); `ff=2772` gives `63,401,136`
  (`+11,952`). Confirmed by CPU model instantiation
  (`sum(p.numel() for p in model.parameters())`) from both the pinned arm
  branch and the merged confirmation branch.
- **TTT phase**: each `TTTLinearMemory` layer has `in_norm 1,536`,
  `q/k/v_proj 3 * 589,824 = 1,769,472`, `beta_proj 768*12+12 = 9,228`,
  `gate_proj 768*768+768 = 590,592`, `out_norm 1,536`, `out_proj 589,824`,
  learnable `init_state 12*64*64 = 49,152` => `3,011,340`; four TTT layers
  (`0,2,4,6`) => `+12,045,360` independent of `ff`. Exact equal-parameter
  solution: `ff = 3072 - 12,045,360 / 12,296 = 2092.383864671438`; nearest
  integer `ff=2092` gives `63,384,464` (`-4,720`, `-0.007446065246714644%`).
  Neighbor `ff=2093` gives `63,396,760` (`+7,576`); `ff=2091` gives
  `63,372,168` (`-17,016`). Confirmed by CPU model instantiation from both
  the pinned arm branch and the merged confirmation branch.
- **Fail-closed capacity criterion (frozen)**: `capacity_match.tolerance_pct =
  0.5`; every arm's expected params must be within 0.5% of
  `baseline_params=63,389,184`, `param_matched` must be `true`, and every
  run's actual `eval.json` params must equal `expected_params` exactly (and be
  within the same tolerance). Config validation rejects a mutated tolerance,
  params, `ff`, or delta percentage.

## Frozen recipe, data, evaluation and pinned shard

Identical per phase to Screen 2; both arms use the same settings:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 bytes,
  SHA-256 `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  fetched once per pod by HTTP Range, verified for size, vocab range, token
  count and pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`
  (`ee24177e...e428e`). Runner fails closed if the shard SHA-256 differs;
  aggregate validates every run's corpus bytes/tokens/SHA-256/path.
- **Data split**: train sampler consumes the first 781,312 non-overlapping
  513-token chunks; validation is the last 64 chunks, identical to Screen 2.
- **Recipe**: `seq 512`, `batch 32`, `grad_accum 8`, `tokens_per_step 131,072`,
  **3,052 steps = 400,031,744 tokens**, AdamW cosine `lr 6e-4`, `warmup 16`,
  `log_every 20`, `val_every 100`, `save_every 500`, `causal_sdpa=true`,
  `gradient_checkpointing=false` (`--causal-sdpa --no-checkpoint`). No
  `--val-chunks` override.
- **Gate evaluation**: each arm's own `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` (atomically promoted to `eval.json` after
  validation). Metric: main next-token `loss` over the last 64 held-out
  windows; bpb/ppl are reported but not gate inputs.
- **Pod layout**: workspace `/workspace/arch2conf_deltanet` or
  `/workspace/arch2conf_ttt`; per-arm code under `arms/<arm>/...`; artifacts
  under `artifacts/<arm>_s<seed>/` (`run.json`, `eval.json`, `ckpt/`, logs);
  durable `status.json`. Each phase has its own pod; no parallel arms on one
  pod and no sweeps.

## Fail-closed validation and frozen decision gate

Config validation (`validate_config`) rejects any mismatch in schema version,
round, phase, name, base commit, seeds, run order, arm keys/order, families,
models, expected params, delta percentages, source branch/worktree/commit/doc,
extra files, exact `cli_args`, documented defaults, expected config subsets,
capacity match, Screen 2 reference numbers/config SHA, recipe, corpus,
eval, decision rules, budget, runner settings or resume policy. Runner
preflight re-verifies every bundled file's SHA-256 and arm git blob pins from
`pins.json`; per-arm trainer `--help` must accept every configured arm flag.

`VALID` run: `run.json` and `eval.json` exist, parse, and pass all fail-closed
checks: expected schema/round/phase/name/run_id/arm/seed; tokens 400,031,744;
steps 3052; finite positive eval loss; windows 64; seq 512; `seen`
400,031,744; `step` 3052; params equal expected (baseline 63,389,184;
deltanet 63,388,840; ttt_res 63,384,464) and inside the 0.5% capacity
tolerance; eval checkpoint config matches the arm's full
`expected_config_subset` (including hybrid `layer_types`/ratio/impl/chunk/
conv and TTT `enabled`/layers/mode/chunk/heads/eps/learnable_init, plus ff);
train command carries the exact frozen recipe flags, exact configured
`cli_args` sequence, no duplicate/unexpected/forbidden recipe flags and no
overrides (`--max-tokens`, `--total-steps`, `--init`, `--hf-ckpt-repo`,
`--ddp`, `--grad-bucket`, etc.); eval command carries exact
`--seq/--windows/--device/--tokenizer` and the run's own checkpoint/output
paths; source commit/branch match; corpus bytes/tokens/SHA-256 equal the
pinned shard. Missing, corrupt or schema-invalid runs are `NO-DATA`.

For each pre-registered seed `s`, `delta_s = candidate_eval_loss_s -
baseline_eval_loss_s` (candidate is `deltanet` or `ttt_res`).

- **PASS** iff **all 6 runs are VALID** AND **all 3 per-seed deltas are strictly
  `< 0`** AND **`mean(delta) <= -0.01` nats** (a 1e-12 nats
  float-representation tolerance only lets an exact `-0.01` boundary pass).
- **FAIL** if all 6 runs are VALID but the gate is not met.
- **NO-DATA** if any of the 6 runs is missing/corrupt/invalid. NO-DATA never
  PASSes. Seeds are never dropped; no outcome-driven reruns, retries with
  changed flags, or per-arm tuning. Technical retries reuse identical flags
  and `--resume`; failed runs are recorded and kept. A strong mean cannot
  rescue a non-negative seed, and all-negative deltas cannot pass if the mean
  is above `-0.01`.

Reported per run/seed/aggregate: final eval loss, ppl, bpb, params/capacity
match, train wall seconds, tok/s, per-seed deltas and bpb deltas, wall/tok_s
ratios, mean/sample sd (ddof=1)/min/max, paired Cohen's dz, mean
baseline/candidate losses and each gate condition individually. Verdicts of the
two phases are independent; neither phase's gate can promote the other.

## Source pins and hashes (frozen)

### Harness, configs and tests (LF-normalized bytes SHA-256 = committed blob SHA-256)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `research/arch2_confirmation_schema.py` | 60350 | `ab6e7cd7986adf48e51014b0c7e2ad5f7fc58261b2af76713f4d8aff94b92250` |
| `research/arch2_confirmation_runner.py` | 40530 | `dfa9ce3cf79f8f9479f1d48d234300df27bbaaf85b2685e9caafef6b1c70942c` |
| `research/arch2_confirmation_aggregate.py` | 21138 | `b737767ddbab64b79e3148bed46671bd2c9e33985a6025d4b82da8ad284401b0` |
| `research/arch2_confirmation_watch.py` | 15054 | `8ea10c81816fd3c6bba1a2776ccbc0ec2baba36e59dc23db4bc2092483352f68` |
| `research/build_arch2_confirmation_bundle.py` | 23560 | `19d7d4aff4458c04e3e4c751ac56887198000845e50c6f2ef6d67fa6bc987589` |
| `research/arch2_deltanet_confirmation_config.json` | 13944 | `013c4e265d76f28e0fb663de68a15d7f46c69ab368bbe13371c2a96daf1fcc5e` |
| `research/arch2_ttt_confirmation_config.json` | 14032 | `01ede1e7a9699d91a349251c564369e995cb60453bcb52eb37b56de635c72246` |
| `tests/test_arch2_confirmation.py` | 65172 | `3a6f828123e2d64d45a1a09af181ea06658441f8fc0932f2d8a894efb65be107` |

Canonical JSON hashes (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`
UTF-8 bytes, independent of CRLF/LF checkout):

| Config | Canonical JSON bytes | Canonical JSON SHA-256 |
| --- | ---: | --- |
| `research/arch2_deltanet_confirmation_config.json` | 12390 | `9e429a7605d7c0a162e99e43aaec19f5359da49d14f1e56ab4a64bac773ede6b` |
| `research/arch2_ttt_confirmation_config.json` | 12413 | `34ab56653e23a920dd891d54d1e15344fec7bd857b5f76ee33382a470c2509de` |

`pins.json` generated per phase bundle records each copied file's actual bytes
and SHA-256 plus arm git blob SHA-1/commit pins; the runner and pod
`check_env.py` verify them fail-closed. The table hashes are over LF-normalized
bytes (equal to the committed git blob bytes and equal to the current LF
working files); canonical JSON hashes are independent of CRLF/LF checkout
settings. Bundle pins always cover the actual bundled bytes.

### Pinned arm source files (git blob SHA-1 / blob-content SHA-256)

Baseline (`research/looped-transformer-ablation` commit
`723e5af4cdcab28731adfeeba4f5e431ee8291bd`; the worktree HEAD is the later
docs/tests commit `12fad83a`, and the bundle builder verifies every copied
file blob against `723e5af4`):

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `53e81b3a0eb3681486d2f52040d786b9712abe51` | `6bc7672017556c832bd4ec4e456ecbb2595be602dde4a7bb56412d96ac106ffe` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `1951d630292bbf1d44358ebb4fc34400d4535e1e` | `fa58558fc141a6d7d7e6effec6c169baa8391bf0f54a7eb2e19fc98872309a45` |
| `research/eval_pretrain.py` | `4ac49460c793e3d28386339e8648079e648887bf` | `78983be5cddab31884cbc54bbdd93ae37a0f27498e10ff31fe4ed3f9a9f60809` |
| `research/adapter_runtime.py` | `e68f51efb3d7a3f9bb64cbb3a8e9b596d410cbb1` | `f4c9f05162e4729773317e678ecf5f6cb15cf5b2bb8e1426e958f9dc73e36f5d` |

Deltanet (`research/gated-deltanet-hybrid` commit
`069c0ed0db4148f36f3338cd03ffc7eb91388b71`, worktree HEAD equals commit, plus
extra architecture file `src/atomzero/gated_deltanet.py`):

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `270e88f7de4b25a1a586ad55f6f248d3fb3461db` | `f5fb6a43f2d52f7cbf8e5eab219fb8ea751f45dca6b7d60ea27f43523a62816f` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `e40402a46aedebafb454aeb0b3e6b611c6973e3f` | `27125d83316d34ef50ac1912088a183577633fb8f8305c40d7e2e159963f3ea5` |
| `research/eval_pretrain.py` | `bdad5c1f6fd717030bfed833918bdaf2155966c3` | `97dda774130592d28a29c87f0fb4839ffeb769910e580b998d226bae11f2795e` |
| `research/adapter_runtime.py` | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |
| `src/atomzero/gated_deltanet.py` | `eed6180fc58d38fc6accf867f5e6ea2e53f8a232` | `d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c` |

TTT (`research/ttt-fast-weight-memory` commit
`fb5b501f203f34494324d308eb8904c168bda7cc`, worktree HEAD equals commit, plus
extra architecture file `src/atomzero/ttt_memory.py`):

| File | Git blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `00ed6992a5f30b07a05eac89e5ba8f334094722e` | `2fb7c6f6eae236ba1eb128c03b47c892eb31691fa5c36cf3bd9c13019a251918` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `9857f895438700a4673a32dd04a5b2e008cde4b6` | `ecbce255f3d688797a1179829d7b6089dd679387b8661f26a7b5b9b6c4b35bea` |
| `research/eval_pretrain.py` | `bdad5c1f6fd717030bfed833918bdaf2155966c3` | `97dda774130592d28a29c87f0fb4839ffeb769910e580b998d226bae11f2795e` |
| `research/adapter_runtime.py` | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |
| `src/atomzero/ttt_memory.py` | `46a795824a6af36cd2a5f8c16c93a3680bdeec46` | `8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771` |

## Watcher, archive and launch plan (not executed)

One separate Lium pod per phase (or reuse a free pod for the other phase
later), **1x RTX 4090**, template Pytorch/CUDA; all 6 runs sequentially on that
pod; no parallel sweeps, no per-arm tuning, no checkpoint upload during
training.

- `deltanet`: planning estimate ~6.5 h / ~$1.95 at $0.30/h (TTL 10 h, spend cap
  $3.00).
- `ttt`: planning estimate ~5.8 h / ~$1.74 at $0.30/h (TTL 9 h, spend cap
  $2.80).
  Estimates only, not results (based on Screen 2 baseline ~1884 s and winner
  ~5194 s / ~4457 s training per run plus download/eval overhead). No pod is
  created by this commit.

Watcher behavior (`research/arch2_confirmation_watch.py --phase <phase>`):
polls status over ssh; when `state=done` builds the remote tar with
`--exclude='artifacts/*/ckpt/model*.pt'` (so huge checkpoint weights are not
downloaded, while run.json/eval.json/logs/status/pins/research harness remain),
downloads via scp, extracts and hashes a manifest, destroys the pod immediately
with `lium rm`, runs the local phase aggregate/gate, and writes
`arch2conf_<phase>_watch_done.json` + summary/log. On runner failure/timeout it
writes a failed JSON and leaves the pod for inspection unless
`--destroy-on-failed` is passed. Artifacts/output names are phase-prefixed so
the two phases never overwrite each other.

Commands (local machine; run after commit so pins match the committed harness;
`$TEMP` = `C:/Users/biris/AppData/Local/Temp`):

```bash
# 0) Local CPU contract tests and syntax check:
python -m pytest tests/test_arch2_confirmation.py -q
python -m py_compile research/arch2_confirmation_schema.py \
  research/arch2_confirmation_runner.py \
  research/arch2_confirmation_aggregate.py \
  research/arch2_confirmation_watch.py \
  research/build_arch2_confirmation_bundle.py

# 1) Build phase bundle dir + tar (repeat with the ttt config for phase 2):
python research/build_arch2_confirmation_bundle.py \
  --config research/arch2_deltanet_confirmation_config.json \
  --out "$TEMP/opencode/arch2conf_deltanet_bundle" \
  --tar "$TEMP/opencode/arch2conf_deltanet.tar"
python research/build_arch2_confirmation_bundle.py \
  --config research/arch2_ttt_confirmation_config.json \
  --out "$TEMP/opencode/arch2conf_ttt_bundle" \
  --tar "$TEMP/opencode/arch2conf_ttt.tar"

# 2) Create ONE 1x RTX 4090 Lium pod for a phase (TTL/spend cap above), upload
#    and extract its tar into /workspace/arch2conf_<phase>, then:
bash /workspace/arch2conf_deltanet/start_arch2conf.sh   # or arch2conf_ttt
python /workspace/arch2conf_deltanet/status_arch2conf.py \
  --workspace /workspace/arch2conf_deltanet

# 3) Record `lium ps --json` pod info to $TEMP/opencode/lium_arch2conf_<phase>.json
#    and start the local watcher (downloads artifacts, destroys pod, aggregates):
python research/arch2_confirmation_watch.py \
  --phase deltanet \
  --pod-info "$TEMP/opencode/lium_arch2conf_deltanet.json" \
  --out-dir "$TEMP/opencode"
# later, when resources are free, independently:
python research/arch2_confirmation_watch.py \
  --phase ttt \
  --pod-info "$TEMP/opencode/lium_arch2conf_ttt.json" \
  --out-dir "$TEMP/opencode"

# 4) Standalone aggregation (also run automatically by the watcher):
python research/arch2_confirmation_aggregate.py \
  --artifacts "$TEMP/opencode/arch2conf_deltanet_artifacts/artifacts" \
  --config research/arch2_deltanet_confirmation_config.json \
  --out "$TEMP/opencode/arch2conf_deltanet_summary.json"
```

Resume/skip: a run is skipped only if its existing `run.json` and `eval.json`
pass the same fail-closed validation used by the aggregate; a final checkpoint
(step 3052, seen 400,031,744) is reused for eval only; partial checkpoints
resume with `--resume`. The runner continues remaining pre-registered runs
after a failure and records failures in `status.json`.

## Caveats (frozen)

1. Confirmation only; no release/capability/ASI/RSI/Terminal-Bench claim.
2. Screen 2 reference numbers are single-seed and not gate inputs; this
   confirmation reruns fresh paired baselines and candidates on the same pod
   per seed.
3. Capacity matching adjusts only `ff` (deltanet 2771, ttt 2092) to within
   0.000543% / 0.007446% of baseline params; no component-level attribution is
   claimed beyond the frozen architecture, and no other hyperparameters are
   tuned.
4. Pure-PyTorch Gated DeltaNet/TTT kernels are expected to be slower per
   token; wall time and tok/s are reported for context and may vary with
   shared GPU conditions. Final eval loss on the fixed held-out windows is the
   gate metric.
5. Seed search found `20261230`-`20261232` only as unrelated JEPA applied
   evaluation split seeds in JEPA branch docs/manifests/STATE; no 63M LM
   training config/run uses them.
6. A NO-DATA verdict fails closed and cannot be reported as PASS; failed or
   invalid runs and exact counts/hashes are kept. No outcome-driven retries,
   seed dropping, or per-arm tuning. Publishing remains local-only.
7. Local CPU verification of this frozen package (including exact parameter
   instantiation and synthetic PASS/FAIL/NO-DATA gate tests) is the only
   evidence before launch; GPU results do not exist yet.
