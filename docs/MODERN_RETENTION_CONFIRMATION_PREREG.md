# Modern-block retention confirmation: 3-seed paired non-inferiority gate (pre-registered)

Date: 2026-12-29. Status: **frozen pre-registration, no result claimed; local
CPU tests only; no GPU training and no pod launch**. All preparation evidence in
this commit is local CPU tests, CPU parameter counting for all four arms,
synthetic NONINFERIOR/RETAINED/NO-DATA aggregate cases, fail-closed
runner/watcher tests and deterministic bundle assembly/verification (`py_compile`
and isolated extracted-bundle preflight). **No GPU training and no Lium pod
launch occurred at freeze time.** This is a **retention / non-inferiority
confirmation only**: it is not a significance test, not a superiority claim,
does not show any component is unnecessary or harmful, and does not show the
modern block is replaced. It is not a release, capability, ASI/RSI or
Terminal-Bench claim. Publishing remains local-only.

## Goal and provenance from the single-seed ablation

The pre-registered single-seed modern-block leave-one-out ablation
(`docs/MODERN_BLOCK_ABLATION_PREREG.md`,
`docs/MODERN_BLOCK_ABLATION_RESULTS.md`; seed 20261226, frozen dense63m
baseline 3.3584678508341312) screened seven arms on one RTX 4090 pod. Key
single-seed evidence:

| Ablation arm (seed 20261226) | Params | Eval loss (nats) | Drop vs `modern_full` | tok/s |
| --- | ---: | ---: | ---: | ---: |
| `modern_full` (`--modern-block`, ff=2048) | 63,027,047 | 3.0917890 | -- | 111,803 |
| `loo_value_residual` (ff=2048) | 63,027,040 | 3.0938943 | +0.002105 | 118,764 |
| `loo_rmsnorm` (ff=2048) | 63,040,103 | 3.0961415 | +0.004353 | 127,622 |

The ablation explicitly classified only `loo_rmsnorm` and `loo_value_residual`
as **retention candidates** (both stayed within the screening +/-0.01-nat
margin at one seed) and required a separate fresh multi-seed paired
candidate-vs-`modern_full` confirmation before any claim. It also noted that
six single-seed contrasts had no multiplicity adjustment and that +/-0.01 nats
is a screening margin, not a significance test.

This package pre-registers that confirmation: **four arms paired within each of
three fresh seeds** (12 sequential runs on one RTX 4090-class pod), frozen
400,031,744-token recipe, pinned 1 GB corpus-v6 shard, identical last-64
held-out eval, no per-arm tuning:

- `modern_full` — paired control/comparator (`--modern-block`, ff=2048,
  expected **63,027,047** params).
- `loo_rmsnorm` — primary retention candidate from the ablation (explicit flags
  without RMSNorm, ff=2048, expected **63,040,103** params).
- `loo_value_residual` — primary retention candidate from the ablation
  (explicit flags without value residual, ff=2048, expected **63,027,040**
  params).
- `loo_both` — **new pre-registered exploratory/combined arm, NOT in the
  ablation**: removes both RMSNorm and value residual via explicit flags
  (ff=2048). Exact expected params computed on CPU at freeze time:
  **63,040,096** (= 63,027,047 + 13,056 restored LayerNorm params - 7 value
  residual gates). It uses the same frozen gate but is labeled
  exploratory/combined; it is supported for simplification only if it passes
  NONINFERIOR and is reported as prospective evidence, not as a replicated
  screen.

This is config-only using existing trainer flags; no model code changes are
made. All arms ship identical pinned source files from base commit
`93e12a83796cc7fbd0a6e9234607b4d1792193e4`; only the frozen architecture CLI
flags differ.

## Branch, worktree, base and frozen harness files

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/modern_retention_wt`
- Branch: `research/modern-retention-confirmation`
- Base commit: `93e12a83796cc7fbd0a6e9234607b4d1792193e4` (`agent/dev`
  mainline; `loo_rmsnorm`, `loo_value_residual` and `modern_full` params match
  the ablation-verified counts on this exact code).
- Harness / phase / round tag: `modern_retention_confirmation` /
  `modern_retention_confirmation_v1`
- Run name: `modern_retention_confirmation_63m_20261229`
- Frozen config: `research/modern_retention_confirmation_config.json`
- New harness files (self-contained schema, stdlib only; no arch2 import):
  - `research/modern_retention_confirmation_schema.py`
  - `research/modern_retention_confirmation_runner.py`
  - `research/modern_retention_confirmation_aggregate.py`
  - `research/modern_retention_confirmation_watch.py`
  - `research/build_modern_retention_confirmation_bundle.py`
  - `tests/test_modern_retention_confirmation.py`
  - this PREREG doc.

### Frozen arm import closure

Every arm bundle and its `pins.json` include the complete pinned local import
closure from commit `93e12a83` (same blobs as the ablation/confirmation
closures):

- `src/atomzero/__init__.py`
- `src/atomzero/transformer.py`
- `src/atomzero/lora.py`
- `src/atomzero/gated_deltanet.py` (`transformer` top-level import)
- `src/atomzero/muon.py` (`train_dense_lm` imports `build_optimizer`)
- `src/atomzero/ttt_memory.py` (`TransformerLM` resolves TTT layers)
- `research/__init__.py`
- `research/train_dense_lm.py`
- `research/eval_pretrain.py` (via `research.adapter_runtime` -> `atomzero.lora`)
- `research/adapter_runtime.py`

Each arm directory contains all 10 source files; config `extra_files` lists
`["src/atomzero/gated_deltanet.py", "src/atomzero/muon.py",
"src/atomzero/ttt_memory.py"]`.

## Fresh seed slate, freshness scan and paired run order

**Frozen seeds: 20270108, 20270109, 20270110** (3 seeds x 4 arms = 12
sequential runs on one pod).

Seed freshness scan performed before freezing (2026-12-29; documented):

1. Preferred triple `20270105, 20270106, 20270107` was scanned first across
   the main repo (worktree files, tracked `research/`, `docs/`, `tests/`,
   `src/`, `scripts/`), git history (`git log --all -S`), local temp files
   and all `50` local `C:\Users\biris\AppData\Local\Temp\opencode\*_wt`
   worktrees (including hidden files, excluding `.git`/binaries). Result:
   `20270106` and `20270107` had zero hits; `20270105` occurred **once**, as a
   rejected-mutation literal in `tests/test_modern_deltanet_confirmation.py:439`
   (`("seeds", [20270102, 20270103, 20270105])`) — not as a trainer config,
   result or summary. Conservatively treating that occurrence as a collision
   (fail-closed), the slate was shifted.
2. Next contiguous unused triple `>= 20270108`: **`20270108, 20270109,
   20270110`**. Scan over the same scope (main repo files, `research/*.json`,
   docs, tests, src, scripts, git history `-S` for each seed, temp
   configs/results/docs, and all 50 `*_wt` worktrees) returned **zero hits**
   outside this new package. No existing 63M trainer config, result, summary
   or script uses these seeds.
3. Existing/old seed slates not reused: `20261226` (Screen 1/2 and ablation
   screen), `20261227`-`20261229` (modern-block / modern+Muon confirmations),
   `20261230`-`20261232` (arch2 confirmations), `20270101` (modern-deltanet
   screen), `20270102`-`20270104` (modern-deltanet confirmation),
   `20241230`-`20241232` (earlier modern-block confirmation). JEPA applied
   eval-split seeds are unrelated metadata.

Ambiguities resolved (frozen, fail-closed):

1. **Four arms paired within each seed**, frozen order per seed:
   `modern_full` (comparator) first, then `loo_rmsnorm`, `loo_value_residual`,
   `loo_both`. Full 12-run order is frozen in config `run_order` and validated
   exactly by schema/aggregate/watcher. No `dense` baseline is rerun; the
   primary contrast is paired candidate-vs-`modern_full` on the same seed.
2. **Comparator vs candidate serialization:** `modern_full` uses
   `--modern-block`, so checkpoint/eval config serializes `modern_block=true`
   plus all six component booleans true. Every LOO arm omits `--modern-block`
   and passes the exact individual component flags, so its config serializes
   `modern_block=false` plus exact per-component booleans (e.g.
   `loo_rmsnorm`: `rmsnorm=false`; `loo_value_residual`:
   `value_residual=false`; `loo_both`: both false). This matches the ablation
   package's captured serialization and is frozen in each arm's
   `expected_config_subset` (including `modern_deltanet=false`,
   `linear_attn_ratio=0.0`, `hybrid_layers=null`, `ttt={"enabled": false}`,
   speedrun/smear/unet/bigram false).
3. **`loo_both` classification:** new exploratory/combined arm, not in the
   ablation; same frozen gate; labeled `exploratory_combined`,
   `is_exploratory=true`, `replicated_screen_candidate=false`,
   `prospective_evidence_only=true`; `supported_for_simplification` only when
   its decision is `NONINFERIOR`.
4. **Seeds never dropped; no outcome-driven reruns/tuning.** Technical retries
   use identical frozen flags with `--resume` from the arm's own checkpoint
   only (max 2 train attempts, 3 eval attempts). Failed/invalid runs are kept
   and reported; aggregate fail-closed `NO-DATA` if any run is missing/corrupt/
   invalid/extra.

## Exact arm flags, expected params and capacity evidence

All arms use `dim=768, layers=8, heads=12, max_seq=512, vocab=8192,
causal_sdpa=true, logit_softcap=0.0`, ff=2048, AdamW lr 6e-4, warmup 16.

| Arm | Role | Dropped | Exact `cli_args` appended to frozen recipe | Expected params | Delta vs dense 63,389,184 | Paired delta vs `modern_full` |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `modern_full` | control / comparator | none | `--modern-block` | **63,027,047** | -362,137 (-0.571291%) | 0 |
| `loo_rmsnorm` | primary retention candidate | rmsnorm | `--rope --swiglu --qk-norm --value-residual --gated-attn` | **63,040,103** | -349,081 (-0.550695%) | +13,056 (+0.020715%) |
| `loo_value_residual` | primary retention candidate | value_residual | `--rope --rmsnorm --swiglu --qk-norm --gated-attn` | **63,027,040** | -362,144 (-0.571303%) | -7 (-0.000011%) |
| `loo_both` | exploratory / combined (new) | rmsnorm + value_residual | `--rope --swiglu --qk-norm --gated-attn` | **63,040,096** | -349,088 (-0.550706%) | +13,049 (+0.020704%) |

Parameter math (CPU-verified on pinned base commit `93e12a83` by
`sum(p.numel() for p in TransformerLM(...).parameters())`):
`modern_full` 63,027,047 (`--modern-block`); `loo_rmsnorm` restores LayerNorm
weight+bias on 17 norms (+13,056 -> 63,040,103); `loo_value_residual` drops
seven scalar value gates (-7 -> 63,027,040); `loo_both` combines both
(+13,056 - 7 = +13,049 -> 63,040,096). The ablation single-seed values are
identical for the three shared arms. All four are within 0.69% of dense
reference 63,389,184.

**Capacity criterion (frozen, fail-closed):** `capacity_match.baseline_params
= 63,389,184`, `tolerance_pct = 1.0`; every arm's expected params must equal
its exact CPU-computed count; every run's actual `eval.json`, `run.json` and
checkpoint params must match its expected params exactly; every run must lie
within 1.0% of dense reference. `expected_params`,
`paired_delta_params_candidate_minus_comparator` (`loo_rmsnorm` 13056,
`loo_value_residual` -7, `loo_both` 13049) and paired percentages are frozen
and rejected on mutation. Paired capacity deltas are reported, not tuning
gates; no per-arm tuning.

## Frozen recipe, data and evaluation pins

Identical to the frozen 63M protocol / Screen 1-2 / modern-block confirmation
and ablation screen:

- **Recipe:** seq 512; batch 32 x grad_accum 8 = 131,072 tokens/step; 3,052
  steps = **400,031,744 tokens**; AdamW cosine lr `6e-4`, warmup 16,
  `causal_sdpa=true`, gradient checkpointing off (`--no-checkpoint`), log
  every 20, val every 100, save every 500. Runner owns these flags and schema
  rejects arm `cli_args` overriding them (`--resume` only on technical retry,
  never recorded in frozen `cmd`).
- **Corpus:** one contiguous 1 GB prefix (500,000,000 uint16 tokens,
  `byjameson/atom-zero-corpus-v6` `tokens.bin`; full file 12,000,007,500 bytes
  SHA-256 `76503c41...`) with pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
  Runner downloads once by HTTP Range into the pod workspace and verifies byte
  size, token count, vocab range `[0,8192)` and SHA-256 fail-closed.
- **Tokenizer / eval:** shared `data/chat_en_bpe8k.json` (pinned in bundle);
  final gate metric from `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shard> --tokenizer data/chat_en_bpe8k.json
  --seq 512 --windows 64 --device cuda --out <run_artifacts>/eval.json.tmp` on
  the last 64 held-out windows. `eval.json` requires literal key `"loss"` only
  (aliases `val_loss`/`nll` rejected), finite positive `ppl`, finite
  non-negative `bpb`, exact `step=3052`, `seen=400031744`, `params`, and full
  expected config subset. `run.json` requires positive `train_wall_seconds`,
  consistent positive `tok_s`, positive `peak_memory_mib` and non-null valid
  non-negative `peak_gpu_memory_mib` and `peak_rss_mb`; missing/null/invalid
  is NO-DATA.
- **Pod layout / cadence:** workspace `/workspace/modernretention`; per-arm
  code under `arms/<arm>/...`; artifacts under
  `artifacts/<arm>_s<seed>/` (`run.json`, `eval.json`, `ckpt/model.pt`,
  `train_console.log`, `eval_console.log`, atomic JSON writes); durable
  `status.json`; same save/eval cadence as the ablation (log 20, val 100,
  save 500, final eval at step 3052).
- **Checkpointing / resume:** a run is skipped only if `run.json` +
  `eval.json` pass full fail-closed validation AND `ckpt/model.pt` exists with
  matching final step/seen/params/config. Final checkpoint with matching
  metadata is reused for eval only; intermediate checkpoint resumes with
  `--resume` on identical flags. Before `state=done` the runner re-validates
  all 12 final run/eval artifacts fail-closed; any invalid artifact yields
  `state=failed` and exit 2.

## Frozen decision gate (pre-registered before launch)

**Integrity (fail-closed):** aggregation validates the frozen config LF and
canonical SHA-256 and source manifest SHA-256; all 12 expected runs must be
present and VALID with exact expected seed/arm/run_id/run_index/order/harness/
round/name/CLI commands/corpus provenance/config hashes/source pins/params/
checkpoint/eval metrics/config subset. Duplicate, missing, extra, corrupt or
schema-invalid run/eval artifacts, extra artifact directories, or any config/
hash failure => `integrity_ok=false`, verdict `NO-DATA`, aggregate exit 1;
never `NONINFERIOR` and never treated as retention evidence.

**Primary contrast per candidate arm** (`loo_rmsnorm`, `loo_value_residual`,
and identically for exploratory `loo_both`): for each seed `s`, paired delta
= `eval_loss(candidate, s) - eval_loss(modern_full, s)` on the SAME seed
(positive = candidate worse). Candidate decision:

- `NONINFERIOR` iff all 12 runs are VALID, `integrity_ok=true`,
  `mean(delta_s) <= +0.01` nats **AND every one of the 3 per-seed deltas
  `delta_s <= +0.01` nats** (float-representation tolerance `1e-12` nats only,
  far below the 0.01 margin, so an exact +0.01 boundary passes and
  `+0.01 + 2e-12` fails);
- otherwise `RETAINED` (default retain when all 12 runs are VALID but the
  gate is not met);
- `NO-DATA` if integrity fails (never NONINFERIOR).

**This is a non-inferiority / retention gate, NOT a significance test and NOT a
superiority claim.** No multiplicity adjustment is applied. All three
contrasts (the two primary ablation retention candidates plus exploratory
`loo_both`) are reported descriptively with per-seed deltas, mean, sample sd
(`ddof=1`), min, max, Cohen's `dz = mean/sd` (`None` if sd=0 or fewer than 2
deltas), and exact gate condition booleans.

**Claim limits (frozen):** do NOT claim any component is "unnecessary",
"harmful", or removable outside the frozen +0.01-nat margin, and do not claim
the modern block is replaced. A `NONINFERIOR` decision only says dropping the
component stayed within the frozen +0.01-nat margin on these three fresh
seeds. `loo_both` is exploratory/combined prospective evidence only, not a
replicated screen; it is supported for simplification only if it passes
`NONINFERIOR`.

**Descriptive context only:** throughput (tok/s), training wall time and peak
memory are reported as descriptive context (candidate vs paired
`modern_full`, with ratios) and are **not gate inputs**.

**Verdicts / exit codes (frozen):** per candidate decision
`NONINFERIOR` / `RETAINED` / `NO-DATA`; overall verdict `ALL_NONINFERIOR` if
all three NONINFERIOR, `ALL_RETAINED` if all three RETAINED, `MIXED`
otherwise when integrity is valid; `NO-DATA` if integrity fails. Aggregate
exits 0 only when `integrity_ok=true` (complete validated 12-run data,
whether candidate decisions are NONINFERIOR or RETAINED) and 1 on any
NO-DATA/config/integrity error. Summary written atomically (stale `--out`
removed first, tmp + `os.replace`).

**No post-run tuning, seed dropping, or threshold changes** are allowed;
technical retries reuse identical flags and `--resume` only.

## Fail-closed harness behavior (implemented and tested)

- **Schema (`modern_retention_confirmation_schema.py`):** self-contained
  stdlib-only validator; strict exact-key frozen config validation (seeds,
  order, 4 arms, flags, roles/exploratory labels, expected params/percentages,
  paired deltas, capacity, recipe/corpus/eval/decision/budget/runner/resume,
  canonical config hash, source manifest exact pins/hash); fail-closed eval
  literal-metric and run artifact validation (exact params, commands, config
  subset, corpus, source/commit, config hashes, checkpoint metadata, tok_s,
  peak memory); rejects extra/missing/malformed fields.
- **Aggregate (`modern_retention_confirmation_aggregate.py`):** validates
  config+hash pins and all 12 run/eval pairs, flags extra/missing/corrupt/
  invalid artifacts, computes paired deltas and descriptive stats, applies
  gate per candidate, labels `loo_both` exploratory/prospective, writes
  summary atomically, exit 0 valid / 1 NO-DATA or error.
- **Runner (`modern_retention_confirmation_runner.py`):** workspace
  `/workspace/modernretention`; verifies `pins.json` (all 50 bundled files,
  config raw/LF/canonical/manifest hashes, arm blob/LF/commit pins, safe
  relative paths), preflights all 4 arms (files, `compile()`, trainer `--help`
  accepts configured flags, eval `--help` flags), tokenizer JSON, downloads/
  verifies 1 GB shard once, runs 12 runs sequentially in frozen order, writes
  per-run `run.json`/`eval.json` atomically, samples GPU/RSS/peak memory, skip-
  valid resume only with matching final checkpoint, retries identical flags
  with `--resume` on intermediate checkpoints, records failures and continues,
  re-validates all 12 final artifacts before `state=done` (invalid =>
  `state=failed`, exit 2). `--preflight-only` runs CPU config/pins/compile/CLI-
  help/tokenizer preflight side-effect-free (no artifacts/status/log/pyc).
- **Watcher (`modern_retention_confirmation_watch.py`):** self-contained
  single-pod watcher; ASCII-safe stdout (`errors='replace'`, cp1254-safe);
  clears stale done/failed/summary/manifest/aggregate-log files at start and
  stale done/summary before any failure; accepts only a single-pod info JSON
  (object, `{"pod": ...}`, or one-element list; valid id/huid/name/ip/ssh
  port 22) and fails closed with exit 2 + failed JSON on missing/corrupt/
  multi-pod info; polls remote `status.json` + `driver.pid` liveness; accepts
  completion only on explicit `state=done` with matching identity/hashes, no
  failures, all 12 completed run ids in order; verifies all remote required
  files exist including checkpoints/logs; downloads artifacts tar via scp
  **excluding** `artifacts/*/ckpt/model*.pt` (final checkpoints stay on pod
  until download+local validation complete; recorded in manifest), safe
  extracts (rejects traversal/absolute/links/devices), hashes manifest,
  validates all 12 run/eval pairs locally; destroys pod with `lium rm
  --name-only <huid> -y` retries and verifies absence via machine-readable
  `lium ps --json` exact id/huid/name equality (never table/substring; errors/
  empty/malformed JSON => unverified); runs local aggregate, writes
  `modernretention_watch_done.json` only if aggregate rc=0, fresh summary
  exists and `summary_problems` validates identity/frozen hashes/integrity/
  decisions/verdict/exploratory labels. All failures/timeouts/removal
  unverified => failed JSON, no done JSON, exit 1.
- **Bundle builder (`build_modern_retention_confirmation_bundle.py`):**
  validates frozen config; copies config/runner/schema/aggregate/watch,
  tokenizer and pinned 10-file arm closure for all 4 arms from the pinned
  worktree verifying branch, ancestor commit, clean needed files, blob SHA-1
  and LF SHA-256 against the frozen source manifest; writes deterministic
  `pins.json` (no worktree HEAD/dirty/timestamp fields) and deterministic tar
  (sorted entries, normalized metadata, gzip mtime 0); generates
  `check_env.py`, `status_modernretention.py`,
  `start_modernretention.sh`, `start.sh`; writes a SHA-256/size manifest
  (`modern_retention_bundle_sha256.txt`) with tar SHA-256/bytes and every tar
  member hash/size; `--verify-tar` verifies tar+manifest without consulting
  git or worktree HEAD (independent of worktree HEAD). Self-checks fresh
  bundle; tampered config/source pins rejected.

## Budget / TTL estimate (planning only, not results)

One RTX 4090-class Lium pod, 12 sequential runs (4 arms x 3 seeds), no parallel
sweeps, no per-arm tuning. After the modern throughput fix, expected
~0.4-0.7 h/run => **~5-9 h total** training plus eval/download overhead;
central planning estimate ~7.0 h / ~$2.10 at `$0.30/h`. **Frozen TTL 14 h,
spend cap $4.50**, one pod; watcher destroys the pod immediately after verified
artifact download and local validation. Actual wall/tok_s/peak memory come
from artifacts and are reported as context only, not gated.

## Validation evidence (local CPU only; no GPU/pod run)

Commands (run in this worktree; `$TEMP` = `C:/Users/biris/AppData/Local/Temp`):

```bash
PYTHONPATH=.:src python -m pytest tests/test_modern_retention_confirmation.py -q
PYTHONPATH=.:src python -m py_compile \
  research/modern_retention_confirmation_schema.py \
  research/modern_retention_confirmation_runner.py \
  research/modern_retention_confirmation_aggregate.py \
  research/modern_retention_confirmation_watch.py \
  research/build_modern_retention_confirmation_bundle.py
PYTHONPATH=.:src python research/build_modern_retention_confirmation_bundle.py \
  --out "$TEMP/opencode/modern_retention_bundle" \
  --tar "$TEMP/opencode/modern_retention_bundle.tar" \
  --sha256-out "$TEMP/opencode/modern_retention_bundle_sha256.txt" \
  --meta-out "$TEMP/opencode/modern_retention_bundle_build_meta.json"
PYTHONPATH=.:src python research/build_modern_retention_confirmation_bundle.py \
  --verify-tar "$TEMP/opencode/modern_retention_bundle.tar" \
  --manifest "$TEMP/opencode/modern_retention_bundle_sha256.txt"
```

Validation results recorded at freeze time (no GPU run exists):

- CPU parameter counts (`sum(p.numel() for p in model.parameters())` on pinned
  code): `modern_full` **63,027,047**; `loo_rmsnorm` **63,040,103**;
  `loo_value_residual` **63,027,040**; `loo_both` **63,040,096**. All match
  config expected params exactly and lie within 1.0% of dense 63,389,184;
  `TransformerLM.config_dict()` matches each frozen
  `expected_config_subset` (`modern_block=true` for `modern_full`,
  `modern_block=false` for all three LOO arms).
- Synthetic aggregate tests cover `NONINFERIOR`, `RETAINED`, `MIXED`,
  `ALL_NONINFERIOR`, `ALL_RETAINED`, `NO-DATA` (missing/corrupt/extra/
  tampered run/eval/config/hash/params/checkpoint/CLI/corpus/peak/tok_s),
  exact +0.01 boundary with 1e-12 tolerance, multi-arm integrity, and
  `loo_both` exploratory labeling.
- Deterministic bundle built locally: 50 pinned files + `pins.json` = 51
  files; tar deterministic across rebuilds; `verify_tar_manifest` passes and
  is independent of git/worktree HEAD; extracted bundle `check_env.py
  --skip-cuda` verifies 50/50 pins; isolated `runner --preflight-only` passes
  for all 4 arms; per-arm isolated `train_dense_lm.py --help`,
  `eval_pretrain.py --help` and tiny CPU `TransformerLM` construction pass
  with only that arm's bundle dir on `PYTHONPATH`.
- `test_modern_retention_confirmation.py` result (run at freeze time):
  `PYTHONPATH=.:src python -m pytest
  tests/test_modern_retention_confirmation.py -q` -> **92 passed in 222.07s**;
  `python -m py_compile` on all five harness modules -> exit 0. Final file
  hashes are recorded below; **no GPU result exists yet**.

### Frozen bundle receipt

- Bundle dir: `C:/Users/biris/AppData/Local/Temp/opencode/modern_retention_bundle`
- Tar: `C:/Users/biris/AppData/Local/Temp/opencode/modern_retention_bundle.tar`
  - size **352,038 bytes**, SHA-256
    `ba04d4f0e15bcab95f007ae307929d1592e1eaead1016bd09de879015e468ac3`
- SHA-256/size manifest:
  `C:/Users/biris/AppData/Local/Temp/opencode/modern_retention_bundle_sha256.txt`
  (tar SHA-256/bytes + every tar member SHA-256/bytes; verifier independent
  of worktree HEAD)
- Build metadata:
  `C:/Users/biris/AppData/Local/Temp/opencode/modern_retention_bundle_build_meta.json`
- `pins.json`: **50 pinned files** (+ `pins.json` = 51 files in tar);
  `pins.json` SHA-256 `d08f05f84be1ef6110a76e26142c62e20abd211af53235871932cc8078a4293c`.
- Config raw/LF SHA-256 `979f7ff598d19392684fa16c495f49c42e70c3abd80a8095a10c7609a68b3a77`
  (LF hash `979f7ff598d19392684fa16c495f49c42e70c3abd80a8095a10c7609a68b3a77`),
  canonical config SHA-256
  `0aa815dc7bcba9da5304f3c21209606d0407d41183e9b5dcbcdb57d951e575de`,
  source manifest SHA-256
  `330dbaa15cb1422b5f96cabf8e879173d577f7740e17f597d3e67176b2ddcc87`.
  `verify_bundle_pins` problems `[]`; all arm files verified as blob/LF pins
  against base commit `93e12a83`.

### Frozen harness, config and test file pins (LF-normalized bytes)

| File | LF bytes | SHA-256 |
| --- | ---: | --- |
| `research/modern_retention_confirmation_schema.py` | 75,917 | `869bfae50389015d879193803f20afa3834606d5b5a80119bbe27184a15cd163` |
| `research/modern_retention_confirmation_runner.py` | 67,700 | `0a162bdeb52589d8d3f2161a1090758ae893afe1cd71fd557accc977368e596c` |
| `research/modern_retention_confirmation_aggregate.py` | 38,279 | `f0980fc5e6a3d5657ce25db7b859144eb26db2c3b6cb6b9048c8c2c595e61ef7` |
| `research/modern_retention_confirmation_watch.py` | 54,274 | `5863ce3b07a962656837c2d0f1823f45d60954d139d35f542326e17553998d0b` |
| `research/build_modern_retention_confirmation_bundle.py` | 43,590 | `9e334edd24fd694ed292a092bc474c75d2ad903d075b4bede5537908f5a2db24` |
| `research/modern_retention_confirmation_config.json` | 33,053 | `979f7ff598d19392684fa16c495f49c42e70c3abd80a8095a10c7609a68b3a77` |
| `tests/test_modern_retention_confirmation.py` | 118,017 | `7b0dc584ddaceb2644dec5f0987a229005375c774b4a0f71774fc0a87718d46e` |

Canonical JSON hash (`json.dumps(cfg, sort_keys=True, separators=(",", ":"))`
UTF-8 bytes, independent of CRLF/LF checkout) for
`research/modern_retention_confirmation_config.json`: 28,684 bytes, SHA-256
`0aa815dc7bcba9da5304f3c21209606d0407d41183e9b5dcbcdb57d951e575de`.
`pins.json` generated per bundle records actual bundled bytes/SHA-256 and arm
git blob/LF/commit pins; runner and pod `check_env.py` verify them fail-closed.
Hashes in this table are over LF-normalized bytes (committed git blob bytes);
bundle pins cover actual bundled bytes (CRLF or LF depending on checkout).

### Pinned source files (commit `93e12a83796cc7fbd0a6e9234607b4d1792193e4`)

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

## Launch plan (NOT executed at freeze time)

No pod was created and no bundle was uploaded. After a separate audit (run
from this worktree root, `$TEMP` = `C:/Users/biris/AppData/Local/Temp`):

```bash
# 0) Local CPU tests / syntax / bundle build + independent verify:
PYTHONPATH=.:src python -m pytest tests/test_modern_retention_confirmation.py -q
PYTHONPATH=.:src python -m py_compile \
  research/modern_retention_confirmation_schema.py \
  research/modern_retention_confirmation_runner.py \
  research/modern_retention_confirmation_aggregate.py \
  research/modern_retention_confirmation_watch.py \
  research/build_modern_retention_confirmation_bundle.py
PYTHONPATH=.:src python research/build_modern_retention_confirmation_bundle.py
PYTHONPATH=.:src python research/build_modern_retention_confirmation_bundle.py \
  --verify-tar "$TEMP/opencode/modern_retention_bundle.tar" \
  --manifest "$TEMP/opencode/modern_retention_bundle_sha256.txt"

# 1) Create ONE 1x RTX 4090-class Lium pod (TTL 14 h, cap $4.50), upload/extract
#    modern_retention_bundle.tar into /workspace/modernretention, then:
bash /workspace/modernretention/start.sh
#    (start.sh execs start_modernretention.sh; check_env.py runs first)
python /workspace/modernretention/status_modernretention.py \
  --workspace /workspace/modernretention

# 2) Save a SINGLE-pod info JSON (never a raw multi-pod capture), then watch:
python -c "import json,subprocess; pods=json.loads(subprocess.check_output(['lium','ps','--json'])); m=[p for p in pods if p.get('name')=='atomzero-modernretention']; assert len(m)==1; json.dump({'pod':m[0]}, open(r'$TEMP/opencode/lium_modernretention.json','w'))"
PYTHONPATH=.:src python research/modern_retention_confirmation_watch.py \
  --pod-info "$TEMP/opencode/lium_modernretention.json" \
  --out-dir "$TEMP/opencode"

# 3) Standalone aggregation (same script the watcher runs):
PYTHONPATH=.:src python research/modern_retention_confirmation_aggregate.py \
  --artifacts "$TEMP/opencode/modernretention_artifacts/artifacts" \
  --config research/modern_retention_confirmation_config.json \
  --out "$TEMP/opencode/modernretention_summary.json"
```

The watcher downloads artifact JSON/logs (excluding checkpoint weights
`artifacts/*/ckpt/model*.pt`), verifies all 12 run/eval JSONs and expected
counts, destroys the pod with `lium rm` retries and verifies absence, runs the
aggregate, and writes `modernretention_watch_done.json` only if aggregate
exits 0 with a valid summary; failures/timeouts write failed JSON and never
done.

## Caveats (frozen)

1. Retention/non-inferiority confirmation only; decisions state only whether
   dropping a component stayed within the frozen +0.01-nat margin on three
   fresh seeds versus paired `modern_full`. Not a significance test, not a
   superiority claim; do not claim any component is unnecessary or harmful,
   and do not claim the modern block is replaced. Not a release, capability,
   ASI/RSI or Terminal-Bench claim.
2. Seeds 20270108-20270110 were selected after scanning the preferred
   20270105-20270107 triple; `20270105` appeared once as a rejected-mutation
   test literal (not a run seed), conservatively treated as a collision. The
   chosen triple has zero hits across the main repo, docs, git history, temp
   files and all 50 local `*_wt` worktrees.
3. Capacity caveat: all arms ff=2048, within 0.69% of dense 63,389,184;
   actual params must equal expected exactly; paired capacities vs
   `modern_full` are +13,056, -7, +13,049 params and reported, not gated.
4. `loo_both` is new exploratory/combined (not in the ablation); prospective
   evidence only, not a replicated screen. Three contrasts with no
   multiplicity adjustment.
5. Throughput/wall/peak memory vary with shared GPU conditions; descriptive
   context only, not gate inputs. Final eval loss on fixed held-out windows is
   the decision metric.
6. A NO-DATA verdict fails closed and cannot be reported as NONINFERIOR or
   RETAINED evidence; seeds are never dropped; failed runs and exact counts/
   hashes are kept; no outcome-driven retries, tuning, threshold or flag
   changes.
7. Preparation evidence at freeze time is local CPU only (CPU param counts,
   synthetic gate tests, fail-closed runner/watcher tests, deterministic
   bundle build/verify and isolated extracted-bundle preflight); no GPU
   training and no pod launch occurred. Negative/failed runs would be kept and
   reported. Publishing remains local-only.
