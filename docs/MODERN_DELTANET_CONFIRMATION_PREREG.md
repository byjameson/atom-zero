# Modern block + Gated DeltaNet stack 3-seed paired confirmation (pre-registered)

Date: 2026-12-28. Status: **frozen pre-registration, no result claimed; local
CPU tests only; no GPU/pod launch**. No GPU training and no Lium pod launch
were part of preparing this package; all evidence here is local CPU tests,
CPU parameter counting, local deterministic bundle assembly, isolated bundle
preflight and `py_compile`. This is a **confirmation only**: a PASS confirms
the combined `modern_deltanet` stack against the paired confirmed `modern`
comparator on three fresh pre-registered seeds; it is not a release,
capability, ASI/RSI or Terminal-Bench claim. Publishing remains local-only.

## Branch, worktree, base and motivation

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_confirmation_wt`
- Branch: `research/modern-deltanet-confirmation`
- Base commit: `37339bec96cce382a8e98e21e942ab934c03568a` (`agent/dev` mainline
  with both architecture arms and all copied source files merged).
- Frozen config: `research/modern_deltanet_confirmation_config.json`
- Round tag: `modern_deltanet_confirmation_v1`
- Run name: `modern_deltanet_confirmation_63m_20261228`
- New harness files: `research/modern_deltanet_confirmation_schema.py`,
  `research/modern_deltanet_confirmation_runner.py`,
  `research/modern_deltanet_confirmation_aggregate.py`,
  `research/modern_deltanet_confirmation_watch.py`,
  `research/build_modern_deltanet_confirmation_bundle.py`,
  `tests/test_modern_deltanet_confirmation.py`, and this PREREG doc.
- Reused generic validation helpers: `research/arch2_confirmation_schema.py`
  is copied into the pod bundle and provides `finite_number`, `is_strict_int`,
  `run_id_for`, `find_metric`, `load_config_file`, `config_subset_mismatches`,
  CLI/parser helpers, etc.; the confirmation-specific config/artifact/gate
  logic lives in the new schema/aggregate modules.

### Provenance from the passed single-seed screen and confirmed source arms

Both architectures were independently confirmed PASS and merged into mainline
at `f5d8a8cd`:

- Modern block: `docs/MODERN_BLOCK_UPGRADES.md`, 3-seed paired PASS, mean
  `-0.258493` nats vs dense baseline, 63,027,047 params at `ff=2048`.
- Gated DeltaNet hybrid: `docs/ARCHITECTURE_SCREEN2.md` and
  `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_RESULTS.md`, 3-seed paired PASS, mean
  `-0.2254926537` nats vs dense baseline, 63,388,840 params at `ff=2771`.

The pre-registered single-seed screen (`docs/MODERN_DELTANET_SCREEN_PREREG.md`,
`docs/MODERN_DELTANET_SCREEN_RESULTS.md`, config SHA-256 LF
`30a71e3fd1642aaf07e0a4b20e2e48bc7f40fd9ed88eb0a0826b9670e78317ed`) ran all
four arms on one RTX 4090 pod with fresh seed `20270101` and **PASSED** with
`integrity_ok=true`, 4/4 runs VALID:

| Arm | Params | Eval loss (nats) | Delta vs dense |
| --- | ---: | ---: | ---: |
| `dense` | 63,389,184 | 3.4025809243 | 0 |
| `modern` | 63,027,047 | 3.1081823744 | -0.294399 |
| `deltanet` | 63,388,840 | 3.1669835374 | -0.235597 |
| `modern_deltanet` | 63,390,761 | 3.0946419798 | **-0.307939** |

The screen's primary gate passed (`modern_deltanet` vs dense
`-0.3079389445` nats <= `-0.01`) and additivity non-inferiority passed
(`modern_deltanet` vs best single arm `modern` = **-0.0135403946** nats,
within the `+0.01` tolerance; vs `deltanet` = `-0.0723415576`). Per the screen
pre-registration, PASS promotes `modern_deltanet` to this separate multi-seed
paired confirmation using the suggested fresh seeds `20270102`-`20270104` at
the identical frozen recipe, corpus, tokenizer and eval windows. The screen is
not reused as gate data here.

**Source-commit note (frozen):** the screen arms ran from older branch
snapshots (`modern` at `f6c68778`, screen `modern_deltanet` at `bd1fd001`).
This confirmation pins **current mainline base commit `37339bec`** for both
arms and ships identical copied source files for both arms, including the
mainline modern-throughput commit `0bf7e969` (`src/atomzero/transformer.py`
blob `defb8ac915e4fdfd499a0cb9d46770d7f18dc60f`) and the full import closure
(`gated_deltanet.py`, `muon.py`, `ttt_memory.py`) for both arms. CPU
instantiation on this exact mainline code verifies the expected counts remain
exactly **63,027,047** (`modern`, `--modern-block`) and **63,390,761**
(`modern_deltanet`, `--modern-deltanet`); no hyperparameters were retuned and
the only difference between arms is the frozen architecture CLI flag.

## Fresh seed slate, paired design and ambiguity resolution

Fresh seeds: **20270102, 20270103, 20270104** (3 seeds, 2 arms, 6 sequential
runs on one RTX 4090 pod; comparator first then candidate per seed):

1. `modern_s20270102` (`--modern-block`)
2. `modern_deltanet_s20270102` (`--modern-deltanet`)
3. `modern_s20270103`
4. `modern_deltanet_s20270103`
5. `modern_s20270104`
6. `modern_deltanet_s20270104`

Seed freshness check (performed before freezing): searched the repository,
`research/*.json`, `research/*.py`, `docs/*.md` and local worktrees for
`2027010[2-4]`. The only hits are the already-merged screen docs
(`docs/MODERN_DELTANET_STACK.md`, `docs/MODERN_DELTANET_SCREEN_PREREG.md`,
`docs/MODERN_DELTANET_SCREEN_RESULTS.md`) mentioning `20270102..20270104` as
the **suggested follow-up confirmation seeds**; no existing config, result or
script uses them as training/eval seeds. They are distinct from existing 63M
LM seed slates `20261226` (Screen 1/Screen 2), `20261227`-`20261229`
(modern-block / modern+Muon confirmations), `20261230`-`20261232` (arch2
confirmations), `20270101` (this stack's single-seed screen) and
`20241230`-`20241232` (modern-block confirmation). JEPA applied eval split
seeds are unrelated eval-split metadata and do not collide with this slate.
Only this new package uses `20270102`-`20270104`.

Ambiguities resolved (frozen):

1. **Two arms only, paired per seed:** comparator is the confirmed `modern`
   block (`--modern-block`, ff 2048), candidate is `modern_deltanet`
   (`--modern-deltanet`, ff 1870). No `dense` or `deltanet` arm is run; both
   run paired on the same pod/seed/shard/recipe, comparator first then
   candidate. No per-arm tuning.
2. **Gate metric:** `delta_s = eval_loss(modern_deltanet, s) -
   eval_loss(modern, s)` on the frozen last-64 held-out windows. **PASS iff
   all 6 runs are VALID AND all 3 per-seed deltas are strictly `< 0` AND
   `mean(delta_s) <= -0.01` nats.** `FAIL` only when all 6 runs are VALID and
   the gate is not met. `NO-DATA` (never PASS) whenever any run is
   missing/corrupt/schema-invalid, any frozen hash/pin/config/corpus/eval/
   checkpoint/CLI/params/identity check fails, or a technical retry is
   exhausted.
3. **Seeds are never dropped; no outcome-driven reruns/tuning.** Technical
   retries use identical frozen flags with `--resume` from the arm's own
   checkpoint only (max 2 train attempts, 3 eval attempts). Failed runs are
   kept and recorded; the runner continues remaining pre-registered runs.
4. **Capacity:** each arm's expected params must equal its exact CPU-computed
   count; actual `eval.json` params must equal expected exactly; each arm must
   lie within the frozen **1.0%** capacity tolerance of dense reference
   `63,389,184`; the paired delta is reported, not a tuning gate (see below).
5. **No optimizer/recipe changes:** default AdamW, cosine lr `6e-4`, warmup
   16, `--causal-sdpa`, `--no-checkpoint`; no Muon, TTT, speedrun, smear,
   unet-skip or bigram flags; no per-arm tuning.

## Exact arm configs, flags, parameter math and capacity evidence

All arms use frozen recipe flags `--dim 768 --layers 8 --heads 12 --seq 512`,
the shared runner recipe below, and the pinned 1 GB corpus-v6 shard. Both
arms copy the same 10 pinned mainline source files from base commit
`37339bec`; their only difference is the frozen `cli_args`.

| Arm | Role | Model | Expected params | Delta vs dense 63,389,184 | `cli_args` appended to frozen recipe |
| --- | --- | --- | ---: | ---: | --- |
| `modern` | comparator / paired baseline | 8L, dim 768, 12H, ff 2048, modern block preset | **63,027,047** | -362,137 (-0.571291%) | `--modern-block` |
| `modern_deltanet` | candidate | 8L, dim 768, 12H, ff 1870, combined modern + Gated DeltaNet (`L,L,L,F,L,L,L,F`) | **63,390,761** | +1,577 (+0.002488%) | `--modern-deltanet` |

Frozen expected config subsets (full dictionaries embedded in config):

- `modern`: `vocab=8192, dim=768, layers=8, heads=12, ff=2048, max_seq=512,
  causal_sdpa=true, modern_block=true, rope/rmsnorm/swiglu/qk_norm/
  value_residual/gated_attn=true, logit_softcap=0.0`; comparator eval config
  must also have `linear_attn_ratio` 0/absent, `layer_types` all full (or
  absent), `modern_deltanet` false/absent, TTT disabled, and speedrun/smear/
  unet/bigram false/absent.
- `modern_deltanet`: the fields above at `ff=1870` plus
  `modern_deltanet=true`, `linear_attn_ratio=0.75`, `hybrid_layers=null`,
  `linear_attn_impl="chunk"`, `linear_attn_chunk_size=64`,
  `linear_attn_conv_kernel=4`, `layer_types=["linear","linear","linear",
  "full","linear","linear","linear","full"]`, `ttt={"enabled": false}`,
  `speedrun_tricks/smear_gate/unet_skips/bigram_hash=false`.

Parameter math (fixed shape `vocab=8192, dim=768, layers=8, heads=12,
max_seq=512`, tied output head):

- Dense reference `ff=3072`: **63,389,184** params.
- `modern` `ff=2048`: SwiGLU on 8 layers, RoPE removes the `pos` table,
  RMSNorm/QK-norm/value residual/gated attention produce **63,027,047**
  (`-362,137`, `-0.571291%` vs dense); the fixed confirmed modern-block
  preset, not retuned. CPU-verified on mainline `37339bec`.
- `modern_deltanet` `ff=1870`: SwiGLU on all 8 layers gives slope
  `3*768*8 = 18,432` params per `ff` unit; exact equal-parameter solution
  `3072 - 3,282,473/18,432 = 1869.9144...`; nearest integer `ff=1870` gives
  **63,390,761** (`+1,577`, `+0.002488%`); `ff=1869` gives 63,372,329
  (`-16,855`), `ff=1871` gives 63,409,193 (`+20,009`). Breakdown: embedding
  `6,291,456`; final RMSNorm `768`; 6 GDN blocks
  `6*(1,536 + 2,979,160 + 4,308,480) = 43,735,056`; 2 full modern blocks
  `2*6,681,740 + 1 value_gate = 13,363,481`. CPU-verified on mainline
  `37339bec`.
- **Paired capacity delta (reported, not gated):** candidate - comparator =
  `63,390,761 - 63,027,047 = +363,714` params = **+0.577076%** of comparator
  (`+0.577%` rounded). Fail-closed capacity criterion:
  `baseline_params=63,389,184`, `tolerance_pct=1.0`; every arm's expected
  params must equal the exact CPU-computed count, every run's actual
  `eval.json` and `run.json` params and checkpoint metadata params must match
  expected exactly, and each arm must lie within 1.0% of the dense reference.

## Frozen recipe, data and evaluation pins

Identical to Architecture Screen 2 / arch2 confirmation / modern-deltanet
screen:

- **Recipe:** seq 512; batch 32 x grad_accum 8 = 131,072 tokens/step; 3,052
  steps = **400,031,744 tokens**; AdamW cosine lr `6e-4`, warmup 16,
  `causal_sdpa=true`, `gradient_checkpointing=false` (`--no-checkpoint`),
  log every 20, save every 500, val every 100; no per-arm tuning. Runner owns
  frozen recipe flags and schema rejects arm `cli_args` overriding them or
  extra recipe flags (`--resume` is only appended on a technical retry, never
  recorded in the frozen `cmd`).
- **Corpus:** one contiguous 1 GB prefix of `byjameson/atom-zero-corpus-v6`
  `tokens.bin`
  (`https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin`);
  full file 12,000,007,500 bytes SHA-256
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`;
  shard 1,000,000,000 bytes = 500,000,000 uint16 tokens SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
  vocab 8192; local path `data/corpus_v6_shard_1gb.bin`; runner downloads once
  by HTTP Range into the pod workspace and verifies byte size, token count,
  uint16 vocab range (every id in `[0,8192)`) and SHA-256 fail-closed; every
  `run.json` records corpus path/bytes/tokens/sha256 validated by the
  aggregate.
- **Tokenizer / eval:** shared tokenizer `data/chat_en_bpe8k.json` (copied into
  the bundle as bytes, pinned in `pins.json`, JSON-validated by preflight);
  final gate metric from `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shard> --tokenizer data/chat_en_bpe8k.json
  --seq 512 --windows 64 --device cuda --out <run_artifacts>/eval.json.tmp`
  on the last 64 held-out windows of the shared shard. `eval.json` step 3052,
  seen 400,031,744, params, config subset, literal metric key `"loss"` only
  (finite positive; `val_loss`/`nll` aliases rejected), required finite
  positive `ppl` and finite non-negative `bpb`, and `run.json` eval_loss
  equality are validated fail-closed; the trained final checkpoint metadata
  (`step=3052`, `seen=400031744`, expected params, config subset match) is
  recorded in `run.json.checkpoint` and validated by the aggregate. Every
  `run.json` requires positive `train_wall_seconds`, positive finite `tok_s`
  consistent with `tokens/train_wall_seconds` within `max(1.0, 1e-4*tok_s)`,
  positive `peak_memory_mib`, and **non-null** valid non-negative numeric GPU
  and RSS component samples (`peak_gpu_memory_mib`, `peak_rss_mb`); missing,
  null or invalid values are NO-DATA.
- **Checkpointing / resume:** trainer saves `ckpt/model.pt` at the final step
  3,052 (needed for gate eval); eval is never skipped for a valid fresh run.
  A run is skipped only when `run.json` + `eval.json` pass all fail-closed
  checks AND `ckpt/model.pt` exists with matching final step/seen/params/
  architecture config. A final checkpoint with matching metadata is reused
  for eval only; an intermediate checkpoint resumes with `--resume` on
  identical frozen flags (max 2 train attempts, 3 eval attempts).

## Frozen decision gate, NO-DATA rules and fail-closed harness

- **PASS** iff **all 6 runs are VALID** (3 `modern` + 3 `modern_deltanet`
  runs, exact identity/order/CLI/corpus/config-hash/source-manifest/params/
  checkpoint/eval checks) AND **all 3 per-seed paired deltas
  `delta_s = eval_loss(modern_deltanet, s) - eval_loss(modern, s)` are
  strictly `< 0`** AND **`mean(delta_s) <= -0.01` nats** (float representation
  tolerance `1e-12` only, far below the 0.01 gate, so an exact `-0.01`
  boundary mean passes; a delta of exactly `0.0` is not `< 0` and fails).
- **FAIL** iff all 6 runs are VALID and the gate conditions are not met
  (all-negative deltas but mean `> -0.01`; one non-negative delta; positive
  mean; etc.). Valid FAIL has `integrity_ok=true` and aggregate exit code 0.
- **NO-DATA** (never PASS) if the frozen config fails validation/sha pins,
  artifacts dir is missing, or any of the 6 runs is missing, corrupt or fails
  any schema/CLI/corpus/params/config/checkpoint/tok_s/peak-memory/eval check,
  or a technical retry is exhausted. Seeds are never dropped; no
  outcome-driven reruns, flag changes or tuning. Aggregate exit code is 0 for
  valid PASS/FAIL (`integrity_ok=true`) and 1 for NO-DATA/config/validation
  errors; summary is written atomically (stale `--out`/tmp removed first,
  write tmp then `os.replace`).
- **Frozen hash pins validated by aggregate:** raw config file SHA-256
  (reported for identity), LF-normalized config SHA-256
  `12ba10b383ae0baa6a65e5243619e7b3b3e031bb5d06a43809a1aa727bc6d1e0`,
  canonical JSON config SHA-256
  `88732fd0ab32904d07f485e79a637ffa137490198a30ae26671d39ffa0aa6a05`, and
  source-manifest canonical SHA-256
  `ce62080a459a6c87a8794cb7e0c63b4b660e980b7d057517a1e5e3117e10ecec`; every
  run.json must carry matching `config_sha256_lf`,
  `config_canonical_sha256`, `source_manifest_sha256` (plus a valid raw
  `config_sha256`) and exact source/worktree pins. The schema embeds the
  frozen expected source manifest (10 file blob SHA-1 + LF SHA-256 + commit
  37339bec for both arms) and validates exact equality plus canonical hash.
  Aggregate reports per-seed losses/deltas/params/ratios, `per_seed`,
  `per_seed_deltas_nats`, mean, sample sd (`ddof=1`), min, max, optional
  paired Cohen's dz (`mean/sd`, `None` if sd=0), mean comparator/candidate
  loss/bpb/ppl/wall/tok_s/peak memory and ratios candidate/comparator,
  capacity deltas vs dense and paired, exact gate condition booleans
  (`config_valid`, `all_6_runs_valid`, `all_3_per_seed_deltas_negative`,
  `mean_delta_lte_minus_0_01`), `integrity_ok` and verdict.

### Runner, watcher, aggregate and resume behavior (fail-closed)

- **Runner (`modern_deltanet_confirmation_runner.py`):** workspace
  `/workspace/moderndeltanet_conf`; validates frozen config + LF/canonical/
  manifest hashes, verifies `pins.json` (all 30 pinned files, config hashes,
  seeds, arms, per-arm source commit/blob/LF-sha pins), preflights both arms
  (needed files exist, every needed `.py` compiles via `compile()`, trainer
  `--help` accepts every configured arm flag, eval `--help` accepts required
  flags), verifies tokenizer JSON, downloads/verifies the 1 GB shard once,
  then runs the 6 paired runs sequentially in frozen order. Each run writes
  `artifacts/<arm>_s<seed>/{run.json,eval.json,ckpt/model.pt,
  train_console.log,eval_console.log}` and durable `status.json`/
  `artifacts/pod_summary.json`. Every `run.json` records full explicit train
  and eval commands, seed/run_index, source, model, CLI args, expected config
  subset, reconstructed checkpoint/eval config, params/expected params,
  checkpoint metadata, corpus hashes, wall/tok_s/peak memory (external
  nvidia-smi GPU sampling + `/proc` child RSS) and frozen hash fields.
  Technical retries reuse identical flags; intermediate checkpoints use
  `--resume`; eval writes `eval.json.tmp`, validates fail-closed, then
  atomically promotes. A failed run is recorded in `failed`, remaining runs
  continue, and overall pod `state=failed` if any failed. Before writing
  `state=done`, the runner re-validates all 6 final `run.json`/`eval.json`
  artifacts fail-closed with `validate_run_artifacts`; any invalid artifact
  records `state=failed` (including `stage=final_validation` problems) and
  exits 2, so schema-invalid peak/ppl/bpb or missing/alias metrics can never
  yield `state=done`. `--preflight-only` runs config/pins/compile/CLI-help/
  tokenizer preflight on CPU without corpus download/training and is
  side-effect-free (no `artifacts/` dir, no `artifacts/runner.log`, no
  `status.json`, no bytecode caches); it is used by the isolated bundle test.
- **Watcher (`modern_deltanet_confirmation_watch.py`):** self-contained, ASCII-
  safe console output (`errors='replace'` for Windows cp1254), prefix
  `moderndeltanet_conf`; removes stale done/failed/summary/manifest/aggregate-
  log files at start and clears stale done/summary before any failure. Pod
  info must be a SINGLE-pod JSON (one pod object, `{"pod": <pod>}` wrapper, or
  one-element list), with valid non-empty id/huid/name/ip and ssh port 22;
  multi-pod lists or corrupt/partial JSON fail closed with failed JSON and
  exit 2 (no traceback, no arbitrary pod selection). Polls remote `status.json`
  + driver liveness (`kill -0 driver.pid`) over ssh. Only accepts completion on
  explicit `state=done` whose identity/hashes match the frozen config,
  `failed` is empty, and `completed_runs` equals the six expected run ids in
  order; then verifies over ssh that all six `run.json`, `eval.json`,
  `ckpt/model.pt`, `train_console.log`, `eval_console.log`,
  `artifacts/pod_summary.json`, `artifacts/corpus_meta.json`, `status.json`,
  `pins.json` and harness files exist before download. Builds a remote tar
  excluding `artifacts/*/ckpt/model*.pt` (final checkpoints stay on the pod
  until download + validation complete; exclusion recorded in manifest),
  downloads via scp, extracts with a fail-closed safe extractor (rejects
  absolute paths, `..` traversal, links/devices/special files; extracts only
  safe regular files/dirs) and writes manifest with per-file bytes/SHA-256,
  tar size/SHA-256 and exclusion policy. Independently validates frozen config
  and all six run/eval pairs + logs locally; then destroys the pod with
  `lium rm --name-only <huid> -y` retries using the stable exact huid identity
  (never a row index or ambiguous name) and verifies absence via machine-
  readable `lium ps --json`: `removed_verified=true` ONLY when rc=0, stdout is
  a valid JSON list of records with string id/huid/name fields, and NO record
  exactly equals the watched pod's id, huid or name (never table/substring
  matching; nonzero rc, timeout, empty output or malformed JSON leave removal
  unverified and fail closed with no done JSON). Runs the local aggregate,
  writes aggregate log, and writes done JSON (exit 0) ONLY if aggregate rc=0,
  a fresh summary exists and passes identity/frozen-hash/integrity/gate-
  consistency validation (verdict PASS/FAIL consistent with `gate_pass` and
  exact condition booleans). Timeout, remote tar/scp failures/timeouts,
  driver stopped incomplete (best-effort diagnostics collected first,
  excluding checkpoint weights like the main tar so late-failure cleanup stays
  small), runner failure, aggregate timeout/error/nonzero, missing/stale/
  invalid summary all destroy the pod, clear done/summary, write failed JSON
  and exit 1; missing/invalid pod info returns 2 with failed JSON.
- **Aggregate (`modern_deltanet_confirmation_aggregate.py`):** validates
  frozen config + hashes + all 6 artifacts fail-closed; writes summary
  atomically; exit 0 on valid PASS or valid FAIL, 1 on NO-DATA/errors.

### Pre-launch audit hardening (no scientific design change)

This frozen package was hardened before any launch (seeds, arms, order, flags,
recipe, corpus, eval, gate, expected params, capacity, config bytes/canonical
hashes and source-manifest pins are unchanged):

1. Watcher pod absence is fail-closed via machine-readable `lium ps --json`
   with exact id/huid/name equality (no table text/substring checks); removal
   targets the exact stable `huid` with `lium rm --name-only <huid> -y`.
2. Watcher pod-info loading accepts only a single pod (object, `{"pod": ...}`
   wrapper, or one-element list), rejects multi-pod lists/corrupt/partial JSON
   with exit 2 and failed JSON, and requires id/huid/name/ip/port 22.
3. Schema validation requires non-null finite numeric `peak_gpu_memory_mib`
   and `peak_rss_mb`, literal eval metric key `"loss"` only (no aliases), and
   present finite `ppl` and `bpb`.
4. Both artifact and diagnostics tar extraction reject absolute paths, `..`
   traversal, symlinks/hardlinks/devices and extract only regular files/dirs;
   diagnostics tar excludes `artifacts/*/ckpt/model*.pt` like the main tar.
5. Runner re-validates all six final run/eval artifacts before `state=done`
   and records `state=failed` with problems if any is invalid.
6. Runner `--preflight-only` is side-effect-free (no artifacts dir/log/status/
   bytecode writes).

## Frozen source and harness file pins

Hashes are SHA-256 over LF-normalized bytes; sizes are LF-normalized bytes.
Bundle pins always cover actual bundled bytes (which may be CRLF on Windows
checkouts; `pins.json` records actual bytes/SHA-256 and `check_env.py`/
runner verify them; config LF/canonical hashes are platform independent).

### Frozen harness, config and tests (LF-normalized)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `research/modern_deltanet_confirmation_schema.py` | 65,411 | `60f791d4e7b4e0c953843384691a1fb7fe67a53901a9aeeefd4eb6aee830a380` |
| `research/modern_deltanet_confirmation_runner.py` | 62,728 | `ac7bd57b783df90870db2f5c91375d634983c980e79e45edc3447842da982e79` |
| `research/modern_deltanet_confirmation_aggregate.py` | 29,493 | `6a00e1d110ac4ab3e6f2c48eca689024f751cfa544cbce4b7d8096e5e20e962a` |
| `research/modern_deltanet_confirmation_watch.py` | 48,216 | `9ead090b16d3e0af7228308a27d23572be0ec6406176f03f45b20dda114c89bc` |
| `research/build_modern_deltanet_confirmation_bundle.py` | 33,357 | `7f294dff03340f996f6a16460ecf65dabda0c35f118ee08869773e7a5b51af05` |
| `research/modern_deltanet_confirmation_config.json` | 19,363 | `12ba10b383ae0baa6a65e5243619e7b3b3e031bb5d06a43809a1aa727bc6d1e0` |
| `tests/test_modern_deltanet_confirmation.py` | 136,803 | `d605c2f77db040baf071347c933d1c2846048809066a9e3eb88108d54f4b4e09` |

Config canonical JSON SHA-256 (`json.dumps(cfg, sort_keys=True,
separators=(",", ":"))` UTF-8):
`88732fd0ab32904d07f485e79a637ffa137490198a30ae26671d39ffa0aa6a05`.
Frozen source-manifest canonical SHA-256:
`ce62080a459a6c87a8794cb7e0c63b4b660e980b7d057517a1e5e3117e10ecec`.

### Pinned source files copied for both arms (commit `37339bec96cce382a8e98e21e942ab934c03568a`)

Both arms copy exactly this closure (same worktree branch
`research/modern-deltanet-confirmation`; bundle builder verifies each file's
git blob SHA-1 against `37339bec:<path>` and its LF SHA-256 against the frozen
source manifest, and rejects dirty needed files):

| File | LF bytes | Git blob SHA-1 | SHA-256 (LF) |
| --- | ---: | --- | --- |
| `src/atomzero/__init__.py` | 335 | `2d83268ca3cbba4c1bdf25e6acc8340f708fd6ba` | `592ee5c0fc91b2c2836aa090d8007737f04ad9b52616a5efd9811efce82ccf45` |
| `src/atomzero/transformer.py` | 34,021 | `defb8ac915e4fdfd499a0cb9d46770d7f18dc60f` | `fff77c7fccb057d898127cb57bc2ff5fb092c906d014cefbf972505ed92961af` |
| `src/atomzero/lora.py` | 41,390 | `45fe47633eccea16db811af6c9b773815fb02a9f` | `3b6b8cd4fa4e4c34b4357dd7ade7b0a920321b51bdd02a81cd2098279bc39ed3` |
| `research/__init__.py` | 57 | `5000358f9858ff2937a91ff6d7ab2655245b8ed0` | `56816291cd7f8ce2911bd9381123b83067ad9facd2bfc818b2bebca73c492bab` |
| `research/train_dense_lm.py` | 48,878 | `c2650545678f0b4d8e931e2e36fc633a36a94fb9` | `c4162a9fc604863b3105a62aeca16833ed3790ae6fd2e7a181f8726f0938df86` |
| `research/eval_pretrain.py` | 3,093 | `5f62f2c4bd126f62db57bec0965ca0cd39345c6f` | `a2113647e57a9d2830e4b15413fcedd018696858c6f475115dcd8ae01613b0a3` |
| `research/adapter_runtime.py` | 28,184 | `211ab1688c9d90ac6a5f47a6ada27bfe69b6a03a` | `0a38826614b5f9e16557d11180d6bc6652c7935bcab3a5b5199c7889aa000f91` |
| `src/atomzero/gated_deltanet.py` | 11,006 | `eed6180fc58d38fc6accf867f5e6ea2e53f8a232` | `d3a5177346573057d29bb908aff31f8549b93bda1a0f7307b4aee71913127e8c` |
| `src/atomzero/muon.py` | 10,697 | `19ed003fac528b1aeb1b058c0e2c6fb2d9cfffcf` | `7e7bd1a983221a88de12996ba2afd463fb8eb166826f7d7498ea74ea385749a4` |
| `src/atomzero/ttt_memory.py` | 11,737 | `46a795824a6af36cd2a5f8c16c93a3680bdeec46` | `8416215c902bed581f176fe74f2a910de9515bb4c66f618f10fdface5bc41771` |

Both arms declare all three extra files (`gated_deltanet.py`, `muon.py`,
`ttt_memory.py`) because mainline `transformer.py` imports
`atomzero.gated_deltanet` at top level and `train_dense_lm.py` imports
`atomzero.muon` at top level; shipping the identical full closure for both
arms avoids import asymmetry.

## Bundle metadata (built locally, not uploaded)

Deterministic isolated bundle built from `research/modern_deltanet_confirmation_config.json`
by `research/build_modern_deltanet_confirmation_bundle.py`:

- Tar: `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_confirmation_bundle.tar`
  - size **258,855 bytes**, SHA-256
    `2e883e98fbf0efb4e55bc782380a2b08fccb62f035fe7d985175d27a375a94f8`
  - deterministic: sorted tar entries, normalized tar metadata (mtime 0,
    uid/gid 0, fixed modes), gzip mtime 0, no build timestamp inside
    `pins.json`/config; rebuilds are byte-identical while bundled bytes are
    unchanged.
- Bundle dir: `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_confirmation_bundle`
- Build metadata JSON (with full per-file manifest): `C:/Users/biris/AppData/Local/Temp/opencode/modern_deltanet_confirmation_build_meta.json`
- `pins.json` inside bundle: 23,662 bytes, SHA-256
  `598864c74976e2176a9ffd322d47b777465863abdbf3ff6f2f41ccb43bb09923`;
  **30 pinned files** (plus `pins.json` itself = 31 files in bundle):
  - 20 arm source files (10 per arm) with `source_commit`,
    `source_blob_sha1`, `source_sha256_lf` pins;
  - `data/chat_en_bpe8k.json` (551,291 bytes, SHA-256
    `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`);
  - `research/modern_deltanet_confirmation_config.json` (19,363 bytes),
    `research/modern_deltanet_confirmation_{schema,runner,aggregate,watch}.py`,
    `research/arch2_confirmation_schema.py` (61,762 bytes, SHA-256
    `d744b6084e2d57f6c97d93f4b92729069c6b03df3ac0170d1b7a4afee60110aa`);
  - generated `check_env.py` (9,615 bytes, SHA-256
    `e21fbcb8cce19de572a0693688563187b331fededc31b940345dd703c91cd263`),
    `status_moderndeltanetconf.py` (2,892 bytes, SHA-256
    `eb41a6d9f0b2b9c777ff44c36da4316d24578a0a8ca59800c1cc7e278911925a`),
    `start_moderndeltanetconf.sh` (470 bytes, SHA-256
    `d3260be3a4fc33c07b04d1b47830b37cd282757f5f6bd7df97878900b17a8892`).
- Copied arm files in the bundle are actual worktree bytes (CRLF on this
  Windows checkout; e.g. `arms/<arm>/src/atomzero/transformer.py` 34,828
  bytes, SHA-256
  `b5dad2692a9732474c83988e9073ee37ba9002425bc70a0ca0be904a0ffa4bbd`;
  pins cover actual bytes; LF-normalized SHA-256 equals the source manifest
  above).
- Isolated verification (local CPU, no repo imports): extracted tar runs
  `check_env.py --skip-cuda` (pins 30/30, frozen config hashes, tokenizer
  JSON, numpy/torch imports), `modern_deltanet_confirmation_runner.py
  --preflight-only` (pins, config frozen hashes, compile of every arm file,
  trainer+eval `--help` flag acceptance, tokenizer), each arm's
  `train_dense_lm.py --help` and `eval_pretrain.py --help`, and real CPU
  `TransformerLM` construction with only that arm's bundle dir on
  `PYTHONPATH` (modern block and modern_deltanet paths), plus bundled
  aggregate/watch `--help`. Test also verifies two builds produce identical
  tar bytes/SHA-256 and pins cover every bundle file except `pins.json`.

## Time / cost estimate (planning only, not results)

One 1x RTX 4090 Lium pod, six sequential paired runs (3 seeds x 2 arms), no
parallel sweeps and no tuning. From the screen's measured walls (~3,565.6 s
modern; ~5,536.3 s modern_deltanet; ~2.54 h/seed for the pair), planning:
**~2.54 h/seed x 3 = ~7.6 h training** plus eval/download overhead;
**~$2.30 at $0.30/h** or **~$1.90 at $0.25/h** (frozen budget uses
`price_per_hour_usd=0.30`, `estimated_wall_hours=7.63`,
`estimated_cost_usd=2.29`). Proposed pod **TTL 11 h**, **spend cap $3.00**,
one pod. Actual wall time, tok/s and peak memory come from artifacts and are
reported for context only, not gated.

## Launch plan (not executed)

No pod was created and no bundle was uploaded. To launch later after a
separate audit (`$TEMP` = `C:/Users/biris/AppData/Local/Temp`, run from this
worktree root with `PYTHONPATH=.:src`; config already contains all 3 seeds so
no seed injection is needed — runner executes all 6 runs):

```bash
# 0) Local CPU contract tests, existing modern_deltanet/arch2 tests and syntax:
PYTHONPATH=.:src python -m pytest -q tests/test_modern_deltanet_confirmation.py
PYTHONPATH=.:src python -m pytest -q tests/test_modern_deltanet_screen.py \
  tests/test_modern_deltanet_stack.py tests/test_arch2_confirmation.py
PYTHONPATH=.:src python -m py_compile \
  research/modern_deltanet_confirmation_schema.py \
  research/modern_deltanet_confirmation_runner.py \
  research/modern_deltanet_confirmation_aggregate.py \
  research/modern_deltanet_confirmation_watch.py \
  research/build_modern_deltanet_confirmation_bundle.py

# 1) Rebuild/verify deterministic bundle (must match frozen SHA-256 above):
PYTHONPATH=.:src python research/build_modern_deltanet_confirmation_bundle.py \
  --config research/modern_deltanet_confirmation_config.json \
  --out "$TEMP/opencode/modern_deltanet_confirmation_bundle" \
  --tar "$TEMP/opencode/modern_deltanet_confirmation_bundle.tar" \
  --meta-out "$TEMP/opencode/modern_deltanet_confirmation_build_meta.json"
# Expected: 258,855 bytes, SHA-256
# 2e883e98fbf0efb4e55bc782380a2b08fccb62f035fe7d985175d27a375a94f8

# 2) Create ONE 1x RTX 4090 Lium pod named atomzero-moderndeltanetconf
#    (Pytorch/CUDA template, TTL 11 h, spend cap $3.00), upload/extract the
#    tar into /workspace/moderndeltanet_conf, then on the pod:
bash /workspace/moderndeltanet_conf/start_moderndeltanetconf.sh
python /workspace/moderndeltanet_conf/status_moderndeltanetconf.py \
  --workspace /workspace/moderndeltanet_conf

# 3) Save a SINGLE-pod info JSON for the watched pod (never a raw multi-pod
#    `lium ps --json` capture): query the exact pod by name/huid, or extract
#    the exact named pod into a {"pod": <pod>} wrapper. Accepted shapes: one
#    pod object, {"pod": <pod>}, or a one-element JSON list; multi-pod lists
#    and corrupt/partial info fail with exit 2 and failed JSON.
lium ps atomzero-moderndeltanetconf --json \
  > "$TEMP/opencode/lium_moderndeltanet_conf.json"
#    Equivalent wrapper extraction from a raw `lium ps --json` listing:
python -c "import json,subprocess; pods=json.loads(subprocess.check_output(['lium','ps','--json'])); m=[p for p in pods if p.get('name')=='atomzero-moderndeltanetconf']; assert len(m)==1, 'need exactly one named pod'; json.dump({'pod':m[0]}, open(r'$TEMP/opencode/lium_moderndeltanet_conf.json','w'))"
#    The watcher removes the watched pod by its exact stable huid via
#    `lium rm --name-only <huid> -y` and verifies absence with
#    `lium ps --json` exact id/huid/name equality (no table/substring checks).
PYTHONPATH=.:src python research/modern_deltanet_confirmation_watch.py \
  --pod-info "$TEMP/opencode/lium_moderndeltanet_conf.json" \
  --out-dir "$TEMP/opencode"

# 4) Standalone aggregation (also run automatically by the watcher):
PYTHONPATH=.:src python research/modern_deltanet_confirmation_aggregate.py \
  --artifacts "$TEMP/opencode/moderndeltanet_conf_artifacts/artifacts" \
  --config research/modern_deltanet_confirmation_config.json \
  --out "$TEMP/opencode/moderndeltanet_conf_summary.json"
```

The watcher destroys the pod immediately after verified artifact download
(including exact-identity `lium ps --json` absence check) and writes
`moderndeltanet_conf_watch_done.json` only after aggregate rc=0 with a valid
PASS/FAIL summary; partial/failed/timeout runs produce failed JSON and no done
JSON.

**Archive plan (not executed):** after a completed run and audit, archive the
frozen config, prereg doc, bundle tar/build metadata, watch log, done/failed
JSON, aggregate log, summary JSON, artifacts manifest and downloaded artifacts
(JSONs/logs; checkpoint weights remain excluded as in the screen) to the
Storage Box under `/atomzero-archive/2026-12-28/modern_deltanet_confirmation/`
using `research/archive_to_storage.py` (same per-file remote verification as
prior confirmations), then record the result doc and archive receipt. Nothing
was archived or uploaded in preparing this package.

## Caveats (frozen)

1. Confirmation only: a PASS confirms the combined `modern_deltanet` stack
   over the paired confirmed `modern` comparator on 3 fresh pre-registered
   seeds at the frozen 400M-token recipe; it is not a release, capability,
   ASI/RSI or Terminal-Bench claim.
2. The confirmation pins current mainline base commit `37339bec`, which
   includes the post-screen modern throughput commit `0bf7e969` (fp16
   attention/fused RMSNorm/RoPE) in the shared `transformer.py`; both arms
   ship identical source bytes and CPU-verified expected param counts are
   unchanged (63,027,047 and 63,390,761). It does not reproduce the older
   screen source blobs bit-for-bit; only architecture CLI flags differ
   between paired arms.
3. Capacity caveat: comparator `modern` is 63,027,047 (-0.571291% vs dense
   reference 63,389,184) and candidate `modern_deltanet` is 63,390,761
   (+0.002488%); actual params must match expected exactly and both lie within
   the frozen 1.0% tolerance; paired delta +363,714 params (+0.577076% of
   comparator) is reported, not gated.
4. Pure-PyTorch chunked Gated DeltaNet plus modern block is expected to be
   slower; wall time, tok/s and peak memory are context only, not gates;
   shared GPU conditions affect timing.
5. A NO-DATA verdict fails closed and cannot be reported as PASS; seeds are
   never dropped; failed/invalid runs and exact counts/hashes are kept; no
   outcome-driven retries or flag changes; only identical-flag technical
   retries with `--resume` are allowed.
6. Seed freshness: `20270102`-`20270104` appear elsewhere only as suggested
   confirmation seeds in the already-merged screen docs; no other config or
   run uses them. JEPA eval split seeds are unrelated metadata.
