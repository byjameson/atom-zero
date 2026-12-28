# Modern block + Gated DeltaNet stack single-seed screen (pre-registered)

Date: 2026-12-28. Status: **frozen before launch**. No result is claimed here.
No GPU training and no Lium pod launch were part of preparing this change; all
evidence in this commit is local CPU tests, CPU parameter counting, local bundle
assembly and `py_compile`. This is a **single-seed screen only**: it is not a
confirmation, release, capability, ASI/RSI or Terminal-Bench claim. Publishing
remains local-only.

## Branch, worktree, motivation and base

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_wt`
- Branch: `research/modern-deltanet-stack`
- Combined implementation commit: `bd1fd001b71ac0be56b8614447ad6c9c1ae4e473`
  (this package is a docs/scripts/tests descendant of that commit; the
  `modern_deltanet` arm pins `bd1fd001` and the bundle builder verifies every
  copied implementation file's git blob against that commit)
- Frozen config: `research/modern_deltanet_screen_config.json`
- Round tag in configs/artifacts: `modern_deltanet_screen_v1`
- Harness files (new): `research/modern_deltanet_screen_schema.py`,
  `research/modern_deltanet_screen_runner.py`,
  `research/modern_deltanet_screen_aggregate.py`,
  `research/modern_deltanet_screen_watch.py`,
  `research/build_modern_deltanet_screen_bundle.py`,
  `tests/test_modern_deltanet_screen.py`, plus this PREREG doc.
- Reused generic validation helpers: `research/arch2_confirmation_schema.py`
  is copied into the pod bundle and provides the pure helper functions
  (`finite_number`, `is_strict_int`, `run_id_for`, `find_metric`,
  `load_config_file`, `config_subset_mismatches`, etc.); the screen-specific
  config/artifact/gate logic lives in the new schema/aggregate modules.

Both source architectures were independently confirmed PASS and merged into
mainline at `f5d8a8cd`:

- Modern block: `docs/MODERN_BLOCK_UPGRADES.md`, 3-seed paired PASS, mean
  `-0.258493` nats vs dense baseline, 63,027,047 params at `ff=2048` (fixed
  confirmed arm, not retuned here).
- Gated DeltaNet hybrid: `docs/ARCHITECTURE_SCREEN2.md` and
  `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_RESULTS.md`, 3-seed paired PASS, mean
  `-0.2254926537` nats vs dense baseline, 63,388,840 params at `ff=2771`.
- Combined implementation design and intended composition:
  `docs/MODERN_DELTANET_STACK.md` (modern norm/FFN/SwiGLU on all layers;
  full-attention-only RoPE/QK-norm/value residual/gated attention; Gated
  DeltaNet layers keep their L2 q/k normalization, gated RMSNorm and short
  causal conv; no Muon coupling).

This screen tests whether the combined `modern_deltanet` stack beats the dense
baseline by the pre-declared margin and is non-inferior to both single-arm
winners in one controlled pod/seed run before any multi-seed confirmation.

## Fresh seed, single-run scope and ambiguity resolution

Seed: **20270101** (one fresh seed; 4 arms = 4 sequential runs on one pod,
ordered cheapest-estimated first: `dense`, `modern`, `deltanet`,
`modern_deltanet`).

Seed-freshness check (performed before freezing): searched the main repository
and all local git worktrees' `research/*.json`, `research/*.py` and `docs/*.md`
for `2027010[0-9]`; outside this new package there were 0 hits. Existing 63M
LM configs use seeds `20261226` (Screen 1/Screen 2), `20261227`-`20261229`
(modern-block/Muon confirmation) and `20261230`-`20261232` (arch2
confirmation); modern-block confirmation used `20241230`-`20241232`.
`20270101` is distinct from all of them and no existing screen/confirmation
config uses it. Only this new package uses `20270101`.

Ambiguities resolved (frozen):

1. **One seed vs paired design:** a single seed is a screen, not evidence of a
   general win. All 4 arms run sequentially on one pod against the same verified
   shard/seed/recipe so cross-pod drift is minimized; no per-arm tuning. A PASS
   promotes `modern_deltanet` to a separate pre-registered multi-seed
   confirmation (suggested fresh seeds `20270102`-`20270104`, not part of this
   package).
2. **Gate composition:** the primary gate is `modern_deltanet - dense <= -0.01`
   nats. Additivity non-inferiority is also a frozen PASS condition:
   `modern_deltanet <= min(modern, deltanet) + 0.01` nats. Both conditions are
   reported separately (`overall.primary_gate_pass`,
   `overall.additivity_noninferior`); **PASS requires all 4 runs VALID and both
   conditions true**. If `modern_deltanet` beats dense but loses to a
   single-arm winner by more than 0.01 nats, the verdict is `FAIL` with the
   non-additive diagnostic recorded.
3. **No-DATA:** any missing, corrupt or fail-closed-invalid run makes the
   overall verdict `NO-DATA` (never PASS), even if the surviving primary data
   look strong. A valid run requires all fail-closed checks including exact
   params, expected config subset, CLI/seed/corpus/config hash, positive
   training wall time, consistent `tok_s`, positive `peak_memory_mib`, and
   finite positive eval loss.
4. **Capacity matching:** `modern_deltanet` is matched at `ff=1870`
   (63,390,761, +0.002488%) and `deltanet` at its confirmed matched `ff=2771`
   (63,388,840, -0.000543%). The confirmed `modern` arm stays at its fixed
   `ff=2048` (63,027,047, -0.571291%), so the frozen capacity tolerance is
   **1.0%** (same spirit as the modern+Muon confirmation); every arm's actual
   params must equal its exact expected count. No `ff` is retuned per arm.
5. **Metrics:** training wall seconds, tok/s and peak memory
   (`peak_memory_mib` plus GPU/RSS component fields) are recorded for every arm
   and reported as ratios vs dense; they are not gate conditions because shared
   GPU conditions affect timing. The runner samples peak GPU memory externally
   with `nvidia-smi` and child host RSS from `/proc`; missing/invalid peak
   memory fails closed as NO-DATA.
6. **Optimizer:** default AdamW everywhere; no Muon flags and no optimizer
   coupling in this screen. Adding Muon later requires its own pre-registered
   arm.

## Exact arm configs

All arms use frozen recipe flags `--dim 768 --layers 8 --heads 12 --seq 512`,
the shared runner recipe below, and the pinned 1 GB corpus-v6 shard.

| Arm | Branch / worktree / pinned commit | Model | Expected params | Delta vs dense | `cli_args` appended to recipe | Extra files |
| --- | --- | --- | ---: | ---: | --- | --- |
| `dense` | `research/looped-transformer-ablation` / `looped_transformer_wt` / `723e5af4cdcab28731adfeeba4f5e431ee8291bd` | 8L, dim 768, 12H, ff 3072 dense | **63,389,184** | 0 (0%) | *(none)* | *(none)* |
| `modern` | `research/modern-block-upgrades` / `modern_block_wt` / `f6c68778dc62d5f5c85cb633975633116ea7c7f1` | 8L, dim 768, 12H, ff 2048 modern preset | **63,027,047** | -362,137 (-0.571291%) | `--modern-block` | *(none)* |
| `deltanet` | `research/gated-deltanet-hybrid` / `gated_deltanet_wt` / `069c0ed0db4148f36f3338cd03ffc7eb91388b71` | 8L, dim 768, 12H, ff 2771, hybrid L,L,L,F,L,L,L,F | **63,388,840** | -344 (-0.000543%) | `--linear-attn-ratio 0.75 --linear-attn-impl chunk --linear-attn-chunk-size 64` | `src/atomzero/gated_deltanet.py` |
| `modern_deltanet` | `research/modern-deltanet-stack` / `modern_deltanet_wt` / `bd1fd001b71ac0be56b8614447ad6c9c1ae4e473` | 8L, dim 768, 12H, ff 1870, combined modern+DeltaNet stack | **63,390,761** | +1,577 (+0.002488%) | `--modern-deltanet` | `src/atomzero/gated_deltanet.py`, `src/atomzero/muon.py`, `src/atomzero/ttt_memory.py` |

Frozen expected config subsets (config JSON embeds the full dictionaries):

- `dense`: `vocab=8192, dim=768, layers=8, heads=12, ff=3072, max_seq=512`.
- `modern`: the dense base fields at `ff=2048`, plus `causal_sdpa=true`,
  `modern_block=true`, `rope/rmsnorm/swiglu/qk_norm/value_residual/gated_attn=true`,
  `logit_softcap=0.0`.
- `deltanet`: dense base fields at `ff=2771`, `causal_sdpa=true`,
  `linear_attn_ratio=0.75`, `hybrid_layers=null`, `linear_attn_impl="chunk"`,
  `linear_attn_chunk_size=64`, `linear_attn_conv_kernel=4`,
  `layer_types=["linear","linear","linear","full","linear","linear","linear","full"]`.
- `modern_deltanet`: dense base fields at `ff=1870`, `causal_sdpa=true`,
  `modern_block=true`, `modern_deltanet=true`, the six modern flags true,
  `logit_softcap=0.0`, hybrid fields above plus `ttt={"enabled": false}`,
  `speedrun_tricks/smear_gate/unet_skips/bigram_hash=false`.

### Parameter math and capacity criterion

Fixed shape `vocab=8192, dim=768, layers=8, heads=12, max_seq=512`, tied output
head. Baseline dense `ff=3072`: `63,389,184` params, MLP slope per `ff` unit
`8*(2*768+1)=12,296`.

- `modern` preset `ff=2048`: SwiGLU on 8 layers, RoPE removes `pos` table,
  RMSNorm/QK-norm/value residual/gated attention produce `63,027,047`
  (`-362,137`, `-0.571291%`), the fixed confirmed modern-block arm.
- `deltanet` hybrid `ff=2771`: 6 GDN layers add `6*616,792=3,700,752` params
  independent of `ff`; exact equal solution `ff=2771.027976...`; nearest
  integer `ff=2771` -> `63,388,840` (`-344`, `-0.000543%`); neighbor `2770`
  is `63,376,544` (`-12,640`), `2772` is `63,401,136` (`+11,952`).
- `modern_deltanet` `ff=1870`: SwiGLU on all 8 layers gives slope
  `3*768*8=18,432` params per `ff` unit; exact equal solution
  `3072 - 3,282,473/18,432 = 1869.9144...`; nearest integer `ff=1870` ->
  `63,390,761` (`+1,577`, `+0.002488%`); `ff=1869` gives `63,372,329`
  (`-16,855`), `ff=1871` gives `63,409,193` (`+20,009`). Breakdown:
  embedding `6,291,456`; final RMSNorm `768`; 6 GDN blocks
  `6*(1,536 + 2,979,160 + 4,308,480) = 43,735,056`; 2 full modern blocks
  `2*6,681,740 + 1 value_gate = 13,363,481`.
- **Fail-closed capacity criterion:** `baseline_params=63,389,184`,
  `tolerance_pct=1.0`; every arm expected params must match the exact
  CPU-computed count, every run actual `eval.json` params must equal
  `expected_params` exactly and lie within 1.0% of baseline; config validation
  rejects any mutated params/ff/delta/tolerance.

## Frozen recipe, data, evaluation and pinned shard

Identical to Architecture Screen 2 / arch2 confirmation:

- **Recipe:** seq 512; batch 32 x grad_accum 8 = 131,072 tokens/step; 3,052
  steps = **400,031,744 tokens**; AdamW cosine lr `6e-4`, warmup 16,
  `causal_sdpa=true`, `gradient_checkpointing=false` (`--no-checkpoint`),
  log every 20, save every 500, val every 100; no per-arm tuning. The runner
  owns frozen recipe flags and rejects arm `cli_args` overriding them.
- **Corpus:** one contiguous 1 GB prefix of
  `byjameson/atom-zero-corpus-v6` `tokens.bin`
  (`https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin`);
  full file 12,000,007,500 bytes SHA-256
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`;
  shard 1,000,000,000 bytes = 500,000,000 uint16 tokens SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
  vocab 8192; local path `data/corpus_v6_shard_1gb.bin`; runner downloads once
  by HTTP Range and verifies byte size/token count/vocab range/SHA-256
  fail-closed.
- **Eval:** `research/eval_pretrain.py --windows 64 --seq 512 --device cuda
  --tokenizer data/chat_en_bpe8k.json`; main next-token loss only on the last
  64 held-out windows of the shared shard; `eval.json` config/params/step/seen
  validated against each arm's expected subset and params.

## Frozen harness file hashes

File hashes are SHA-256 over LF-normalized bytes; the config canonical JSON
hash is `json.dumps(cfg, sort_keys=True, separators=(",", ":"))` UTF-8. Bundle
pins always cover actual bundled bytes.

| File | SHA-256 (LF-normalized) |
| --- | --- |
| `research/modern_deltanet_screen_schema.py` | `46c1632ce95069d2577c9fe9217085fedea6c6771f962b5360cf650712baa56e` |
| `research/modern_deltanet_screen_runner.py` | `59ca8c90616cec9da3aa12fa7beaa845c2a80d889df4ab4918e63460efe01757` |
| `research/modern_deltanet_screen_aggregate.py` | `b6baa5ae700298ae48a2bd502a4ae0f54e998aa532cecac377028309009d72f0` |
| `research/modern_deltanet_screen_watch.py` | `aa058b0cc7678a522d61fb4d34f9728d95ef1591b66b94b0ab751d8d44b6b4a1` |
| `research/build_modern_deltanet_screen_bundle.py` | `d2ca5b487659406e13808ca27eabe33068626347740eae5af6b78bfe93b7af04` |
| `research/modern_deltanet_screen_config.json` | `30a71e3fd1642aaf07e0a4b20e2e48bc7f40fd9ed88eb0a0826b9670e78317ed` |
| `tests/test_modern_deltanet_screen.py` | `609fbc856ae5a62092f4849643683e0c5020353453bca4e2b021d1574b4f7a0d` |

Config canonical JSON SHA-256:
`f52a9749feb7247566c3b8b6b76bbb9c3e175720cc4002a815752d535094f0ee`.

Frozen bundle receipt from the builder at this revision (gzip mtimes are not
deterministic; `pins.json` file hashes are deterministic): tar size
**271,486 bytes**, 40 pinned files, tar SHA-256
`4cddb638276e5c7a9f19249940ae003a3d55bcd61721841ca0dd258b4a359842`.
The modern_deltanet arm's AST/import closure is covered by
`src/atomzero/transformer.py` (common), `__init__.py` (common), and extra files
`gated_deltanet.py`, `muon.py`, `ttt_memory.py`; the isolated-bundle test
extracts the built tar and runs each arm's `train_dense_lm.py --help` plus real
CPU model construction with only that arm directory/src on `PYTHONPATH`.

### Pinned arm source files (git blob SHA-1 / SHA-256)

`dense` (`looped_transformer_wt` at `723e5af4cdcab28731adfeeba4f5e431ee8291bd`,
worktree HEAD may be ahead; blobs verified against pinned commit):

| File | Blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `53e81b3a0eb3681486d2f52040d786b9712abe51` | `6bc7672017556c832bd4ec4e456ecbb2595be602dde4a7bb56412d96ac106ffe` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `1951d630292bbf1d44358ebb4fc34400d4535e1e` | `fa58558fc141a6d7d7e6effec6c169baa8391bf0f54a7eb2e19fc98872309a45` |
| `research/eval_pretrain.py` | `4ac49460c793e3d28386339e8648079e648887bf` | `78983be5cddab31884cbc54bbdd93ae37a0f27498e10ff31fe4ed3f9a9f60809` |
| `research/adapter_runtime.py` | `e68f51efb3d7a3f9bb64cbb3a8e9b596d410cbb1` | `f4c9f05162e4729773317e678ecf5f6cb15cf5b2bb8e1426e958f9dc73e36f5d` |

`modern` (`modern_block_wt` at `f6c68778dc62d5f5c85cb633975633116ea7c7f1`,
worktree HEAD equals commit):

| File | Blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `ad0471c4219a8881777b3809b594523256dd16b2` | `04728969d6fd234a86355989c140dcbb318c7cb6469cb67fe17887fcce0fa672` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `f2592c6cb17764105e5735048cbe09eefe3f57d0` | `aef620eeb8d2dc4238c6d3c85999fa0d5864162f3d4d1434b1d43e1dd99caf74` |
| `research/eval_pretrain.py` | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | `e68f51efb3d7a3f9bb64cbb3a8e9b596d410cbb1` | `f4c9f05162e4729773317e678ecf5f6cb15cf5b2bb8e1426e958f9dc73e36f5d` |

`deltanet` (`gated_deltanet_wt` at `069c0ed0db4148f36f3338cd03ffc7eb91388b71`,
worktree HEAD equals commit):

| File | Blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `270e88f7de4b25a1a586ad55f6f248d3fb3461db` | `f5fb6a43f2d52f7cbf8e5eab219fb8ea751f45dca6b7d60ea27f43523a62816f` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `e40402a46aedebafb454aeb0b3e6b611c6973e3f` | `27125d83316d34ef50ac1912088a183577633fb8f8305c40d7e2e159963f3ea5` |
| `research/eval_pretrain.py` | `bdad5c1f6fd717030bfed833918bdaf2155966c3` | `97dda774130592d28a29c87f0fb4839ffeb769910e580b998d226bae11f2795e` |
| `research/adapter_runtime.py` | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |
| `src/atomzero/gated_deltanet.py` | `eed6180fc58d38fc6accf867f5e6ea2e53f8a232` | `d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c` |

`modern_deltanet` (`modern_deltanet_wt` at
`bd1fd001b71ac0be56b8614447ad6c9c1ae4e473`; package commits after this are
docs/scripts/tests only, blobs verified against `bd1fd001`):

| File | Blob SHA-1 | SHA-256 |
| --- | --- | --- |
| `src/atomzero/__init__.py` | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | `f24edd1203f13816a4a09b6819a88b94de6e359d` | `b8e8848e0f8d04e87df055ad998e57a377b8039c40e320dd1ed1a10726b5674a` |
| `src/atomzero/lora.py` | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | `c2650545678f0b4d8e931e2e36fc633a36a94fb9` | `c4162a9fc604863b3105a62aeca16833ed3790ae6fd2e7a181f8726f0938df86` |
| `research/eval_pretrain.py` | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |
| `src/atomzero/gated_deltanet.py` | `eed6180fc58d38fc6accf867f5e6ea2e53f8a232` | `d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c` |
| `src/atomzero/muon.py` | `19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf` | `7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4` |
| `src/atomzero/ttt_memory.py` | `46a795824a6af36cd2a5f8c16c93a3680bdeec46` | `8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771` |

## Runner, watcher, aggregate and resume behavior (fail-closed)

- **Runner (`modern_deltanet_screen_runner.py`):** validates config/pins,
  preflights every arm's files and trainer `--help` flags, downloads/verifies
  the 1 GB shard once, then runs the 4 arms sequentially in frozen order.
  Each run writes `artifacts/<arm>_s20270101/{run.json,eval.json,ckpt,
  train_console.log,eval_console.log}` and durable `status.json`/
  `artifacts/pod_summary.json`. Peak memory is sampled during training
  (`peak_gpu_memory_mib` via `nvidia-smi`, `peak_rss_mb` via
  `/proc/<pid>/status`, combined `peak_memory_mib` = max) and recorded with
  `train_wall_seconds`/`tok_s` in every `run.json`.
  `run.json` captures source/commit, model, cli_args, expected config subset,
  reconstructed checkpoint config, params/expected params, cmd/eval_cmd,
  corpus SHA, eval loss/ppl/bpb, and peak memory. Train retries use `--resume`
  on intermediate checkpoints; final checkpoint (step 3052, seen 400031744) is
  reused for eval only; eval writes to `eval.json.tmp`, validates fail-closed,
  then promotes atomically. A failed run is recorded in `failed` and remaining
  runs continue; overall pod state is failed if any run failed.
- **Skip-valid resume:** a run is skipped only when existing `run.json` and
  `eval.json` pass the same `validate_run_artifacts` checks used by the
  aggregate (schema, harness, round/name/seed/arm/run_id, tokens/steps, exact
  params, expected config subset, eval windows/seq/step/seen/loss, corpus
  SHA/bytes/tokens/path, source commit/branch, CLI mapping, `tok_s`, peak
  memory).
- **Aggregate (`modern_deltanet_screen_aggregate.py`):** validates frozen
  config and all 4 artifacts fail-closed; reports per-arm loss/delta/bpb/ppl/
  params/wall/tok_s/peak memory and ratios vs dense, primary gate, additivity
  diagnostics (`primary_vs_modern_nats`, `primary_vs_deltanet_nats`,
  `primary_vs_best_single_arm_nats`, best single arm, non-inferiority flags),
  capacity match, and verdict `PASS` / `FAIL` / `NO-DATA`. `NO-DATA` is used
  whenever config or any run is missing/corrupt/invalid; `FAIL` only when all
  4 runs are valid and the gate conditions are not both met. Exit code is 0
  when integrity is ok (including a valid FAIL), 1 on any problem/NO-DATA.
- **Watcher (`modern_deltanet_screen_watch.py`):** clears stale
  done/failed/summary/manifest/aggregate-log files at start; polls pod
  `status.json`; on `state=done` builds remote tar excluding
  `artifacts/*/ckpt/model*.pt`, downloads via scp, extracts+hases a manifest,
  and attempts pod removal with `lium rm`. Remote tar/scp timeouts are caught;
  every failure/timeout path attempts pod removal, removes stale done/summary
  files, writes `moderndeltanet_screen_watch_failed.json`, and exits 1.
  `done` JSON is written and exit code 0 returned only when the local
  aggregate exits 0 and its fresh summary passes identity/integrity validation
  (harness, name, seed, config SHA-256, `integrity_ok=true`, empty problems and
  `PASS`/`FAIL` verdict consistent with `gate_pass`); aggregate timeout,
  exception, rc=1 or a missing/stale/invalid summary is fail-closed failed
  JSON + exit 1. `--destroy-on-failed` remains accepted for compatibility.
- **Bundle builder (`build_modern_deltanet_screen_bundle.py`):** validates the
  frozen config, copies the 4 pinned arm trees with git blob verification (and
  rejects dirty needed files), copies the config/runner/schema/shared helper/
  tokenizer, generates `check_env.py`, `status_moderndeltanet.py`,
  `start_moderndeltanet.sh`, and freezes all file SHA-256s in `pins.json`
  inside the tar. The runner re-verifies pins before any GPU/corpus work.

## Time / cost estimate (planning only, not results)

One 1x RTX 4090 Lium pod, four sequential arms, no parallel sweeps and no
per-arm tuning. Relative to the frozen dense baseline, planning estimates:
dense ~0.5 h, modern ~1.0 h, deltanet ~1.3 h, `modern_deltanet` ~2.5-3.5 h
conservatively (pure-PyTorch chunked Gated DeltaNet plus modern block), plus
shard download/eval overhead -> **about 6.5 h total**, **~$1.95 at $0.30/h**.
Proposed pod TTL **10 h**, spend cap **$3.00**. These are order-of-magnitude
estimates only; actual wall time, tok/s and peak memory come from artifacts.

## Launch / bundle instructions (not executed)

Run from the worktree root after committing this package
(`PYTHONPATH=.:src` in bash, or `$env:PYTHONPATH="$PWD;$PWD\src"` in
PowerShell; `$TEMP` = `C:/Users/biris/AppData/Local/Temp`):

```bash
# 0) Local CPU contract tests and syntax check:
PYTHONPATH=.:src python -m pytest tests/test_modern_deltanet_screen.py -q
PYTHONPATH=.:src python -m py_compile \
  research/modern_deltanet_screen_schema.py \
  research/modern_deltanet_screen_runner.py \
  research/modern_deltanet_screen_aggregate.py \
  research/modern_deltanet_screen_watch.py \
  research/build_modern_deltanet_screen_bundle.py

# 1) Build the frozen pod bundle dir + tar (includes local smoke output path):
PYTHONPATH=.:src python research/build_modern_deltanet_screen_bundle.py \
  --config research/modern_deltanet_screen_config.json \
  --out "$TEMP/opencode/moderndeltanet_screen_bundle" \
  --tar "$TEMP/opencode/moderndeltanet_screen.tar"

# 2) Create ONE 1x RTX 4090 Lium pod (Pytorch/CUDA template, TTL 10 h,
#    spend cap $3.00), upload/extract the tar into
#    /workspace/moderndeltanet_screen, then on the pod:
bash /workspace/moderndeltanet_screen/start_moderndeltanet.sh
python /workspace/moderndeltanet_screen/status_moderndeltanet.py \
  --workspace /workspace/moderndeltanet_screen

# 3) Record `lium ps --json` pod info to
#    $TEMP/opencode/lium_moderndeltanet_screen.json and start the local watcher:
PYTHONPATH=.:src python research/modern_deltanet_screen_watch.py \
  --pod-info "$TEMP/opencode/lium_moderndeltanet_screen.json" \
  --out-dir "$TEMP/opencode"

# 4) Standalone aggregation (also run automatically by the watcher):
PYTHONPATH=.:src python research/modern_deltanet_screen_aggregate.py \
  --artifacts "$TEMP/opencode/moderndeltanet_screen_artifacts/artifacts" \
  --config research/modern_deltanet_screen_config.json \
  --out "$TEMP/opencode/moderndeltanet_screen_summary.json"
```

The watcher destroys the pod immediately after successful artifact download.
`start_moderndeltanet.sh` runs `check_env.py` first and fails closed if any
pinned file/config hash/CUDA/tokenizer/free-disk check fails.

## Caveats (frozen)

1. Single-seed screen only; a PASS promotes `modern_deltanet` to a separate
   multi-seed confirmation, not a release, capability, ASI/RSI or
   Terminal-Bench claim.
2. Both source arms were confirmed against the dense baseline independently;
   a combination win is not guaranteed to be additive. That is exactly what
   the pre-declared additivity non-inferiority condition diagnoses.
3. `modern` is 0.571% smaller than dense; `deltanet` is 0.00054% smaller;
   `modern_deltanet` is 0.00249% larger; all expected actual params must match
   exactly and lie within the frozen 1.0% capacity tolerance. No per-arm
   hyperparameter tuning.
4. Pure-PyTorch chunked Gated DeltaNet plus modern block is expected to be
   slower per token; wall time, tok/s and peak memory are reported for context
   and are not gate criteria. Shared GPU conditions can affect timing.
5. A NO-DATA verdict fails closed and cannot be reported as PASS; failed or
   invalid runs and exact counts/hashes are kept. No outcome-driven retries or
   flag changes; only `--resume` on identical frozen flags is allowed.
6. Seed search found no prior use of `20270101` across the main repository and
   local worktrees; it is used only by this new screen package. The suggested
   follow-up confirmation seeds `20270102`-`20270104` are not part of this
   screen and must be frozen separately.
