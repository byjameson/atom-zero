# Clean Modern Block + Muon lr 0.01 Screen + Paired Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch; no result is claimed here.**
**No GPU training occurred at freeze time**, no Lium pod was launched or
mutated, and no training run was executed as part of preparing this package.
All evidence in this change is local CPU tests, CPU parameter/config checks,
CPU tiny-batch forward checks, local bundle assembly/preflight and
`py_compile`. Publishing remains local-only; this package is not pushed or
merged. This is a single-seed screen plus a pre-registered paired confirmation
only: it is **not** a release, capability, ASI/RSI or Terminal-Bench claim.
Long-context claims are not supported by seq 512.

## Branch, worktree, base and deliverables

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/clean_modern_muon_wt`
- Branch: `research/clean-modern-muon` (local only; no push, no merge)
- Base commit: `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b` (`agent/dev`,
  `docs(storage): record 2026-12-29 archive receipts`)
- Workspace on pod: `/workspace/cleanmodernmuon`
- Bundle tar: `%TEMP%/opencode/clean_modern_muon_bundle.tar`
- Frozen files:
  - `research/clean_modern_muon_screen_config.json` (Phase A)
  - `research/clean_modern_muon_confirm_modern_clean_lr001_config.json`
    (Phase B combined candidate)
  - `research/clean_modern_muon_confirm_modern_clean_lr002_config.json`
    (Phase B clean-only candidate)
  - `research/clean_modern_muon_confirm_modern_full_lr001_config.json`
    (Phase B lr-only candidate)
  - `research/clean_modern_muon_config.json` (umbrella index of all phases,
    arms, seeds and expected params)
  - `research/clean_modern_muon_schema.py`,
    `research/clean_modern_muon_runner.py`,
    `research/clean_modern_muon_aggregate.py`,
    `research/clean_modern_muon_watch.py`,
    `research/build_clean_modern_muon_bundle.py`
  - `tests/test_clean_modern_muon.py`
  - This prereg document

### Frozen config hashes

| File | LF SHA-256 | Canonical JSON SHA-256 |
| --- | --- | --- |
| `clean_modern_muon_screen_config.json` | `4de629ff8d1d351223f2e709f65aa0896441b6edd5479998ee39cc0ad60435dc` | `ee5e2e54c9e10597a5005023b5a6c7983453939cb233bec216ad907ba0a0b1a2` |
| `clean_modern_muon_confirm_modern_clean_lr001_config.json` | `8b91b8e51709f70ebd61ae1ed7ebda1fb05a42c64a3b1379569d74a559447713` | `2392b3583a7be47bf257a42f7706f2aad3f8433b3fbee880d815db61307c83ab` |
| `clean_modern_muon_confirm_modern_clean_lr002_config.json` | `df6f090fdd204f9cc8b06794f4f14ccf2d440926e0ac5af96cd8989b6526712e` | `4b213c21e0107aa21e8bd02327d13b6d3a4d17dccb86118c7cf28fbc70092c1f` |
| `clean_modern_muon_confirm_modern_full_lr001_config.json` | `0a07d12338a1ced27deece664da33ae4697878c70ffa8712e470dd5a4148a439` | `6cd34b256d0fd9c85620ee849204e4facd48bbf53d1c1e8879bccd72f3bdad96` |
| `clean_modern_muon_config.json` (umbrella) | `a59a15ad83d8bbf27f573bad35940787d220f2ea49fdb375246764ae89ba8467` | `c4801d4521b6e2cb52ed18c2038f5493d68d780dc850d6fe4b59d292d84c41a1` |

Frozen source manifest SHA-256 (canonical JSON of the 10 arm-source files and
four identical arm file lists at base commit `aebfc3f3`):
`02da9908240b21940ee13ce27c53cee7e59643e0a73c086944b24e4da87c0e41`.
The schema pins these hashes fail-closed; the runner, aggregate, watcher,
bundle builder and pod `check_env.py` all reject drift.

### Built bundle record (local only; no launch)

- Bundle dir: `%TEMP%/opencode/clean_modern_muon_bundle`
- Tar: `%TEMP%/opencode/clean_modern_muon_bundle.tar` - **389,509 bytes**,
  SHA-256 `1b0a88858887ad70b5af7b400b778bcb1ef4421dd1c983c0c69d1009eda314e0`
- SHA/size manifest: `%TEMP%/opencode/clean_modern_muon_bundle_sha256.txt`
- Build meta (exact pinned file list):
  `%TEMP%/opencode/clean_modern_muon_build_meta.json`
- `pins.json`: 62 pinned files (plus `pins.json` itself = 63 regular files in
  the tar; 4 arms x 10 source files = 40, 4 phase configs + umbrella + 5
  harness modules = 10, tokenizer = 1, generated `check_env.py` + 5 status
  scripts + 5 start scripts = 11), SHA-256
  `c66a9ee72a445cb2222fd56fdc65822061c434b8ce0204ee190c6356b84cef27`.
- Independently extracted and verified outside the worktree:
  `check_env.py --skip-cuda` ok, 62/62 pins; runner `--preflight-only` passes
  for `screen`, `confirmation --candidate modern_clean_lr001`,
  `confirmation --candidate modern_clean_lr002` and
  `confirmation --candidate modern_full_lr001` (all arm compile + trainer/eval
  `--help` flag acceptance); independent `--verify-tar` passes; deterministic
  rebuild after commit produces a byte-identical tar.

## Provenance and confirmed Modern+Muon / clean-block reference

1. **Confirmed Modern+Muon 63M baseline** (`docs/MODERN_MUON_COMBO.md`,
   `docs/MODERN_MUON_CONFIRMATION_PREREG.md`,
   `docs/MODERN_MUON_CONFIRMATION_RESULTS.md`): PASS on paired seeds
   20261227-20261229; exact confirmed flags `--modern-block --optimizer muon
   --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
   --muon-scale standard`, 8L/dim 768/12H/`ff=2048`, **63,027,047 params**
   (-362,137 / -0.571291% vs dense 63,389,184).
2. **Confirmed modern block clean implementation** (`modern_retention`
   package, `loo_both` arm, `research/modern_retention_confirmation_config.json`
   and `docs/MODERN_RETENTION_CONFIRMATION_PREREG.md`): explicit flags
   `--rope --swiglu --qk-norm --gated-attn` without `--modern-block` give
   `modern_block=false`, `rmsnorm=false` (LayerNorm instead), `value_residual=false`
   and **63,040,096 params** (+13,049 vs modern_full; +13,056 LayerNorm
   weight+bias on all 17 norms minus 7 scalar value-gate params). The package
   is reused unchanged as the clean arm config.
3. **Roadmap** `docs/ARCHITECTURE_ROADMAP_2026-12-27.md` common protocol:
   frozen 1 GB corpus shard, 8L/768/12H, seq 512, batch 32 x grad_accum 8,
   3052 steps = 400,031,744 tokens, AdamW fallback lr 6e-4 cosine warmup 16,
   `--causal-sdpa --no-checkpoint`, 64-window held-out eval.

### Config-only proof (no model code change)

This package is **config-only**: every arm uses the identical pinned 10-file
mainline source closure at base commit `aebfc3f3` (`src/atomzero/__init__.py`,
`transformer.py`, `lora.py`, `gated_deltanet.py`, `muon.py`, `ttt_memory.py`,
`research/__init__.py`, `train_dense_lm.py`, `eval_pretrain.py`,
`adapter_runtime.py`); the worktree adds only harness/config/test/doc files
and changes no `src/atomzero/` or trainer/eval code. CPU tests verify exact
parameter counts, exact `TransformerLM.config_dict()` equality with every
arm's frozen `expected_config_subset`, trainer CLI acceptance, optimizer
metadata (`optimizer_name=muon`, per-arm `muon_lr` 0.02 or 0.01, momentum
0.95, NS steps 5, Nesterov true, wd 0.1, scale standard; AdamW fallback lr
6e-4, betas 0.9/0.95, wd 0.1, eps 1e-8), and finite tiny-batch CPU forwards
for the full and clean blocks.

## Seed scan (fail-closed; no shift)

Requested and frozen seeds: screen `20270220`; paired confirmation
`20270221, 20270222, 20270223`. A 2026-12-29 fail-closed scan checked:

- main repo tracked and untracked text files (`git grep -F` plus full ripgrep
  text scan excluding only unreadable secret files): **0 hits**;
- git history across all refs (`git log --all -S` and `-G` for each seed):
  **0 hits**;
- all other registered git worktrees (68 roots, including the concurrent
  `depth_mix_wt`, `gated_attn_v2_wt`, `parallel_gdn_residual_wt` and
  `multiscale_causal_conv_wt` worktrees), all `*_wt` directories and
  top-level files under `%TEMP%/opencode`;
- result: **zero operational references** (no prior trainer config, result,
  selected seed, test fixture or run reservation assigns 20270220-20270223 to
  another branch). The only descriptive mentions outside this package are:
  - in the concurrent `multiscale_causal_conv_wt` worktree (which allocates
    its own different earlier seed block to itself), 5 research files mention
    the fallback string `>= 20270220` in `fallback_rule`; this is not a seed
    reservation or config assignment and that worktree was not modified;
  - top-level `%TEMP%/opencode/next_arch_report_recovered.txt` (the read-only
    Branch 5 design report) allocates 20270220-20270223 to this branch, plus
    multiscale helper/build scripts and this package's own temporary build
    scripts.

The frozen fallback rule would stop/report a blocker or document a shift if
any prior run reserved these seeds; because zero operational hits exist and
the mentioned files do not assign these seeds to another run, the frozen
seeds are retained with **no shift**. Evidence:
`%TEMP%/opencode/_clean_modern_muon_seed_scan.json`. No other worktree was
altered and no other branch's seed block is referenced as this package's seed.

## Frozen arms (exact flags and parameters)

All arms use `8L / dim 768 / 12 heads / ff=2048`, identical frozen recipe,
corpus, tokenizer, eval and pinned source closure. Full arms use the exact
confirmed Modern block preset (`--modern-block`: RoPE, RMSNorm, SwiGLU,
QK-norm, value residual, gated attention). Clean arms use the confirmed
`loo_both` explicit clean flags (`--rope --swiglu --qk-norm --gated-attn`:
explicit RoPE/SwiGLU/QK-norm/gated attention, LayerNorm, no RMSNorm, no value
residual; `modern_block=false`). Muon lr is the only optimizer difference.

| Arm | `cli_args` appended to common recipe | Architecture | Expected params | Delta vs dense 63,389,184 | Delta vs control |
| --- | --- | --- | ---: | ---: | ---: |
| `modern_full_muon` (control) | `--modern-block --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | modern block preset (RMSNorm + value residual) | **63,027,047** | -362,137 (-0.571291%) | 0 |
| `modern_clean_lr002` | `--rope --swiglu --qk-norm --gated-attn --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | clean explicit flags (LayerNorm, no value residual) | **63,040,096** | -349,088 (-0.550706%) | +13,049 (+0.020704%) |
| `modern_full_lr001` | `--modern-block --optimizer muon --muon-lr 0.01 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | modern block preset (RMSNorm + value residual) | **63,027,047** | -362,137 (-0.571291%) | 0 |
| `modern_clean_lr001` | `--rope --swiglu --qk-norm --gated-attn --optimizer muon --muon-lr 0.01 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard` | clean explicit flags (LayerNorm, no value residual) | **63,040,096** | -349,088 (-0.550706%) | +13,049 (+0.020704%) |

- Frozen Muon flags: Nesterov on by default, `--muon-momentum 0.95`,
  `--muon-ns-steps 5`, `--muon-wd 0.1`, `--muon-scale standard`; AdamW fallback
  group lr 6e-4, betas (0.9, 0.95), weight_decay 0.1, eps 1e-8; both groups
  follow the same cosine schedule with warmup 16 from base lrs (`--lr 6e-4`
  for AdamW fallback, `--muon-lr` 0.02 or 0.01 for Muon).
- Capacity criterion fail-closed: `baseline_params = 63,389,184`,
  `tolerance_pct = 1.0`; every arm's expected and actual params must equal its
  exact CPU-verified count (63,027,047 full; 63,040,096 clean) and lie within
  1.0% of dense reference. Actual params/optimizer metadata/architecture config
  are validated fail-closed in eval.json, run.json and checkpoint metadata.
- CPU verification at base commit `aebfc3f3`:
  `sum(p.numel() for p in TransformerLM(...).parameters())` equals
  63,027,047 (`modern_full_muon`, `modern_full_lr001`) and 63,040,096
  (`modern_clean_lr002`, `modern_clean_lr001`); each model's `config_dict()`
  equals its frozen `expected_config_subset` exactly.

## Frozen recipe, data and evaluation

Identical to the confirmed Modern+Muon package and shared by every run:

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 B,
  SHA-256 `76503c41...bb7b0e`), fetched once per pod by HTTP Range and
  verified fail-closed for size, vocab range, token count and pinned shard
  SHA-256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
- **Data split**: first 781,312 non-overlapping 513-token chunks train;
  validation is the last 64 chunks.
- **Recipe**: seq 512, batch 32, grad_accum 8, tokens_per_step 131,072,
  **3052 steps = 400,031,744 tokens**; AdamW fallback lr 6e-4, Muon base lr
  0.02 or 0.01 by arm, betas 0.9/0.95, wd 0.1, cosine warmup 16, log_every 20,
  val_every 100 (trainer built-in 16-window limit), save_every 500,
  `causal_sdpa=true`, `gradient_checkpointing=false` (`--causal-sdpa
  --no-checkpoint`), vocab 8192, no `--val-chunks` override.
- **Gate evaluation**: `research/eval_pretrain.py --checkpoint
  <run_artifacts>/ckpt --corpus <shared shard> --tokenizer
  data/chat_en_bpe8k.json --seq 512 --windows 64 --device cuda --out
  <run_artifacts>/eval.json.tmp` atomically promoted to `eval.json`. Metric:
  main next-token literal `loss` over the last 64 held-out windows. Missing
  or alias metrics, non-finite/non-positive loss, wrong params/step/seen/
  windows/seq or config mismatch are fail-closed NO-DATA.

## Phase A - single-seed screen (config `research/clean_modern_muon_screen_config.json`)

- 4 arms x screen seed **20270220** = **4 sequential runs** on one RTX 4090
  pod, frozen order:
  1. `modern_full_muon_s20270220` (control)
  2. `modern_clean_lr002_s20270220`
  3. `modern_full_lr001_s20270220`
  4. `modern_clean_lr001_s20270220`
- Artifacts are phase-scoped under `artifacts/screen/<arm>_s<seed>/`; status is
  `status_screen.json`; summary is `clean_modern_muon_screen_summary.json`.
- **VALID** requires strict-schema `run.json` + `eval.json` (duplicate JSON
  keys rejected) matching frozen config/phase/name/arm/seed/run_index, tokens
  400,031,744, steps 3052, finite positive eval loss, windows 64, seq 512,
  `seen` 400,031,744, params equal the arm's exact expected count and inside
  1.0% capacity tolerance, full expected eval config subset (exact
  `TransformerLM.config_dict()`), exact recipe CLI + exact arm `cli_args` (no
  duplicate/unexpected/forbidden flags), source commit/branch pins, pinned
  corpus sha/bytes/tokens, eval cmd pins, checkpoint metadata
  step/seen/params/config/optimizer match, and run optimizer_name/optimizer_config
  equal to the arm's frozen Muon config.
- **Missing, extra, duplicate, corrupt, tampered, param/config/eval-pin
  mismatching runs => NO-DATA** (integrity_ok=false, exit 1, never selects).
  Extra directories/files in the artifacts directory are rejected fail-closed
  (only known metadata files `runner.log`, `corpus_meta.json`,
  `pod_summary.json` allowed alongside expected run dirs).
- **Two distinct pre-registered single-seed screens** (both versus the shared
  control `modern_full_muon` on seed 20270220; boundary comparisons inclusive
  with `1e-12` float tolerance):
  1. **Clean retention screen** (`modern_clean_lr002`): passes iff
     `eval_loss(modern_clean_lr002) <= eval_loss(modern_full_muon) + 0.01`
     nats, i.e. `delta_clean = loss(clean_lr002) - loss(control) <= +0.01 +
     1e-12`.
  2. **Muon lr screen** (`modern_full_lr001`): passes iff
     `eval_loss(modern_full_lr001) <= eval_loss(modern_full_muon) - 0.01`
     nats, i.e. `delta_lr = loss(full_lr001) - loss(control) <= -0.01 +
     1e-12`.
- The fourth arm `modern_clean_lr001` (combined) is run for descriptive
  completeness; its screen loss is **not** an input to selection.
- **Frozen selection rule** (fail-closed; no loss comparison or tie-break
  between candidates):
  1. both screens pass => `verdict = CANDIDATE_SELECTED`,
     `selected_candidate = modern_clean_lr001`
     (`selected_arm = modern_clean_lr001`), `gate_pass = true`;
  2. only clean retention passes => `selected_candidate = modern_clean_lr002`,
     `selected_arm = modern_clean_lr002`, `gate_pass = true`;
  3. only Muon lr passes => `selected_candidate = modern_full_lr001`,
     `selected_arm = modern_full_lr001`, `gate_pass = true`;
  4. neither passes => `verdict = NO-GO`, `gate_pass = false`,
     `selected_candidate = null`, `selected_arm = null`.
  Any integrity/validation problem => `NO-DATA` (never CANDIDATE_SELECTED,
  never NO-GO).
- Reported metrics: all 4 runs' eval loss/ppl/bpb/params/capacity/wall/tok-s/
  peak memory; all three candidate deltas vs control in nats and bpb; both
  screen booleans; selected candidate/arm, selection reason, verdict and
  gate_pass; aggregate config validation/integrity status and problems.

## Phase B - paired confirmation (three pre-frozen candidate configs)

Three independent confirmation configs are frozen before any screen result:

- `research/clean_modern_muon_confirm_modern_clean_lr002_config.json`:
  comparator `modern_full_muon` vs candidate `modern_clean_lr002` (6 runs),
  gate_type `noninferiority`.
- `research/clean_modern_muon_confirm_modern_full_lr001_config.json`:
  comparator `modern_full_muon` vs candidate `modern_full_lr001` (6 runs),
  gate_type `superiority`.
- `research/clean_modern_muon_confirm_modern_clean_lr001_config.json`:
  comparator `modern_full_muon` vs combined candidate `modern_clean_lr001`
  (6 runs), gate_type `combined`.

All three use paired fresh seeds **20270221, 20270222, 20270223**, sequential
run order per seed comparator first then candidate (`control_s<seed>`,
`candidate_s<seed>`), identical frozen recipe/source/corpus/eval, and
candidate-specific arms/decision. **Only the screen winner's confirmation
config may be launched** (screen `CANDIDATE_SELECTED` candidate X => launch
only `confirmation --candidate X`; screen NO-GO => launch no confirmation pod).
Artifacts are phase-scoped under `artifacts/confirmation_<candidate>/` with
phase-scoped `status_confirmation_<candidate>.json`, summary
`clean_modern_muon_confirmation_<candidate>_summary.json`, manifest and watcher
done/failed files.

- **All confirmation gates require all 6 expected paired runs VALID** (same
  full schema/config/param/optimizer/corpus/eval pins as screen) and no
  extra/missing/duplicate/tampered artifact. With `delta_s =
  eval_loss(candidate, s) - eval_loss(modern_full_muon, s)` on the paired seed
  s and `mean(delta)` the arithmetic mean:
  1. **clean-only `modern_clean_lr002` - noninferiority gate**: PASS iff all 6
     runs VALID AND `mean(delta) <= +0.01 + 1e-12` nats AND every per-seed
     `delta_s <= +0.01 + 1e-12` nats. Otherwise FAIL (valid but gate unmet) or
     NO-DATA (integrity issue). Non-inferiority/retention gate only, not a
     significance or superiority claim.
  2. **lr-only `modern_full_lr001` - standard superiority gate**: PASS iff all
     6 runs VALID AND every one of the 3 per-seed deltas `delta_s < 0`
     (strictly negative; boundary 0 excluded) AND `mean(delta) <= -0.01 +
     1e-12` nats. Otherwise FAIL or NO-DATA.
  3. **combined `modern_clean_lr001` - explicit fail-closed combined gate**:
     PASS iff all 6 runs VALID AND **both** condition families hold:
     (a) clean noninferiority: `mean(delta) <= +0.01 + 1e-12` AND every
     per-seed `delta_s <= +0.01 + 1e-12`; and (b) superiority: every per-seed
     `delta_s < 0` strictly AND `mean(delta) <= -0.01 + 1e-12`. All condition
     booleans are computed and recorded; `gate_pass = all_6_valid AND
     clean_noninferiority_passed AND superiority_passed`. Otherwise FAIL or
     NO-DATA. (Numerically superiority implies clean noninferiority; both are
     still explicitly required/evaluated fail-closed so no ambiguity exists.)
- **PASS only if `gate_pass = true`; valid but gate unmet => FAIL; any
  integrity/validation issue/missing/extra/duplicate/corrupt/tampered/param/
  config/optimizer/eval-pin mismatch => NO-DATA (never PASS, never promotes).**
  Seeds are never dropped; no outcome-driven reruns or per-arm tuning;
  technical retries reuse identical frozen flags with `--resume`.
- Reported per seed/aggregate: eval loss, ppl, bpb, params/capacity match,
  per-seed deltas and bpb deltas, mean, sample sd (ddof=1), min, max, paired
  Cohen's dz (`mean/sd`; None for sd=0 or <2 deltas), mean comparator/candidate
  losses, wall/tok/s/peak-memory means and ratios (**descriptive only**, not
  gate inputs), all condition booleans, gate_type, gate_pass, verdict, no-data
  runs, exact config/manifest pins and optimizer metadata.
- **Caveats**: long-context claims are not supported by seq 512; throughput/
  wall/memory are descriptive only; screen is single-seed only; confirmation
  covers 3 fresh seeds only; no significance or broader superiority claim.

## Pod layout, runner, watcher, recovery, budget/TTL

- Bundle tar layout extracts directly to `/workspace/cleanmodernmuon`:
  `arms/<arm>/...` (four arms, each with identical pinned 10-file mainline
  source closure), `data/chat_en_bpe8k.json`,
  `research/<4 phase configs + umbrella + schema/runner/aggregate/watch +
  arch2_confirmation_schema.py>`, `check_env.py`,
  `status_clean_modern_muon.py` plus phase-specific
  `status_clean_modern_muon_<phase_key>.py` scripts,
  `start_clean_modern_muon.sh` plus phase-specific
  `start_clean_modern_muon_<phase_key>.sh` scripts, `pins.json`.
- **Static script/helper compatibility**: the proven `x_run_combo_pod.ps1`
  helper takes no extra args for StartScript (runs `bash $StartScript`) and
  appends only `--workspace $RemoteWs` to StatusScript. Therefore per-phase
  scripts embed the phase/candidate directly:
  `start_clean_modern_muon_screen.sh` embeds `--phase screen`;
  `start_clean_modern_muon_confirmation_<candidate>.sh` embeds `--phase
  confirmation --candidate <candidate>`;
  `status_clean_modern_muon_screen.py` defaults to `--phase screen`;
  `status_clean_modern_muon_confirmation_<candidate>.py` defaults to `--phase
  confirmation --candidate <candidate>`. Generic
  `start_clean_modern_muon.sh` (accepts `screen` or `confirmation <candidate>`)
  and `status_clean_modern_muon.py` (accepts `--phase ... [--candidate ...]`)
  are also bundled for manual use.
- Pod-side runner selects phase with `--phase screen` or `--phase confirmation
  --candidate modern_clean_lr001|modern_clean_lr002|modern_full_lr001` (or
  `--config`). It verifies all pins/config/source manifest, preflights arm
  compile and trainer/eval `--help` flag acceptance, downloads/verifies the
  shared shard once, runs only the selected config's frozen run order
  sequentially, writes phase-scoped `status_<phase_key>.json`, atomic
  run/eval/status writes, safe skip-valid and `--resume` on intermediate
  checkpoints, validates checkpoint optimizer/architecture metadata, and
  writes final `state=done` only after every expected run re-validates
  fail-closed. Artifacts from screen and three confirmation candidates never
  collide.
- Local watcher selects the same phase/candidate config, clears stale
  done/failed/summary/aggregate logs (never a needed prior manifest), polls
  remote status + driver liveness, requires exact `state=done` with all
  expected runs in order, verifies all expected remote run/eval/log files and
  non-empty final `ckpt/model.pt` exist before download, downloads the phase
  artifacts tar via scp (checkpoint weights excluded), safely extracts
  (rejects traversal/absolute paths, drive/ADS, links and devices), hashes a
  manifest recording pod identity, validates all expected run/eval pairs
  locally with the same fail-closed schema as aggregate, **only then**
  destroys the pod with `lium rm --name-only <huid> -y` retries and verifies
  absence via machine-readable `lium ps --json` exact equality on watched
  id/huid/name fields (never table text/substrings; nonzero rc, timeout, empty
  or malformed JSON never verifies absence), runs the phase aggregate, and
  writes phase-specific done JSON only if aggregate rc=0 and summary
  identity/integrity/verdict/gate all validate. On any failure/timeout it
  clears stale done/summary, writes failed JSON, attempts pod removal, and
  never reports done. Console output is cp1254/ASCII-safe.
- **Timeout cleanup policy**: watcher timeout equals the frozen TTL (10 h
  screen, 14 h confirmation). On runner failure, driver death, missing remote
  files, tar/scp/aggregate failure/timeout, or watch timeout the watcher
  removes the pod (retries + exact `lium ps --json` absence check) and writes
  failed JSON. Final checkpoints stay on the pod only until download+validation
  succeed. If the launch helper fails before a watcher is started, remove the
  pod explicitly with `lium rm --name-only <huid> -y` and confirm absence with
  `lium ps --json` (only the exact pod from its pod-info JSON; never wildcard
  or substring removal).
- **Recovery**: `--recover-local` skips SSH/download and recovers aggregate +
  done from existing extracted artifacts + manifest, re-verifying every
  manifest file hash, local artifact schema, manifest pod identity, and exact
  pod absence via `lium ps --json` (or removing the pod if still present). If
  SSH fails during polling and `lium ps --json` proves the exact pod is absent,
  the watcher recovers from local artifacts+manifest if present (same pod
  identity required), else fails closed. A watcher crash after pod removal is
  thus recoverable without the pod.
- **Pod/budget plan (planning estimates only, not results; ~80k tok/s =>
  ~5,000 s / ~1.39 h per run)**:
  - **Phase A screen pod**: 1x RTX 4090, 4 sequential runs -> estimated 2.56 h
    / $0.77 at $0.30/h; **spend cap $3.50, TTL 10 h**.
  - **Phase B confirmation pod** (only the screen winner config): 1x RTX 4090,
    6 sequential runs -> estimated 3.84 h / $1.15 at $0.30/h; **spend cap
    $5.50, TTL 14 h**.
  - One pod per phase, one shared shard download, no sweeps, no checkpoint
    upload during training, no per-arm tuning. Local-only project: no
    publishing; no GPU training launched by this change.

## Exact launch commands (local helper; no launch performed now)

Screen command embeds phase args in the per-phase scripts (helper takes no
extra StartScript args; appends only `--workspace` to StatusScript):

```powershell
# Phase A launch (one 1x RTX 4090 pod, cap $3.50, TTL 10h):
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-clean-modern-muon-screen" `
  -TarPath "$env:TEMP\opencode\clean_modern_muon_bundle.tar" `
  -RemoteWs "/workspace/cleanmodernmuon" `
  -StartScript "/workspace/cleanmodernmuon/start_clean_modern_muon_screen.sh" `
  -StatusScript "/workspace/cleanmodernmuon/status_clean_modern_muon_screen.py" `
  -InfoPath "$env:TEMP\opencode\lium_clean_modern_muon_screen.json" `
  -Ttl "10h" -Budget "3.50"

# Phase A watcher (after pod is ready; performs removal+validation+aggregate):
python research/clean_modern_muon_watch.py --phase screen `
  --pod-info "$env:TEMP\opencode\lium_clean_modern_muon_screen.json" `
  --out-dir "$env:TEMP\opencode"
```

Only after `clean_modern_muon_screen_summary.json` reports
`overall.verdict = CANDIDATE_SELECTED`, set `<candidate>` to its
`overall.selected_candidate` (`modern_clean_lr001`, `modern_clean_lr002` or
`modern_full_lr001`) and launch ONLY that confirmation config. If screen
verdict is `NO-GO`, launch no confirmation pod; if `NO-DATA`, do not launch and
treat as failed evidence:

```powershell
# Phase B launch (one 1x RTX 4090 pod, cap $5.50, TTL 14h) for selected candidate:
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-clean-modern-muon-<candidate>" `
  -TarPath "$env:TEMP\opencode\clean_modern_muon_bundle.tar" `
  -RemoteWs "/workspace/cleanmodernmuon" `
  -StartScript "/workspace/cleanmodernmuon/start_clean_modern_muon_confirmation_<candidate>.sh" `
  -StatusScript "/workspace/cleanmodernmuon/status_clean_modern_muon_confirmation_<candidate>.py" `
  -InfoPath "$env:TEMP\opencode\lium_clean_modern_muon_confirmation_<candidate>.json" `
  -Ttl "14h" -Budget "5.50"

# Phase B watcher:
python research/clean_modern_muon_watch.py --phase confirmation --candidate <candidate> `
  --pod-info "$env:TEMP\opencode\lium_clean_modern_muon_confirmation_<candidate>.json" `
  --out-dir "$env:TEMP\opencode"
```

```powershell
# Crash recovery after pod download/removal without the pod (same phase):
python research/clean_modern_muon_watch.py --phase screen --recover-local `
  --out-dir "$env:TEMP\opencode"
python research/clean_modern_muon_watch.py --phase confirmation --candidate <candidate> `
  --recover-local --out-dir "$env:TEMP\opencode"

# Standalone aggregation:
python research/clean_modern_muon_aggregate.py --phase screen `
  --artifacts "$env:TEMP\opencode\clean_modern_muon_screen_artifacts\artifacts\screen" `
  --out "$env:TEMP\opencode\clean_modern_muon_screen_summary.json"
python research/clean_modern_muon_aggregate.py --phase confirmation --candidate <candidate> `
  --artifacts "$env:TEMP\opencode\clean_modern_muon_confirmation_<candidate>_artifacts\artifacts\confirmation_<candidate>" `
  --out "$env:TEMP\opencode\clean_modern_muon_confirmation_<candidate>_summary.json"
```

Pod-side manual commands (after bundle extraction to
`/workspace/cleanmodernmuon`; always use absolute paths):

```bash
python /workspace/cleanmodernmuon/check_env.py --bundle /workspace/cleanmodernmuon --pins /workspace/cleanmodernmuon/pins.json
# Phase A only:
bash /workspace/cleanmodernmuon/start_clean_modern_muon_screen.sh
python /workspace/cleanmodernmuon/status_clean_modern_muon_screen.py --workspace /workspace/cleanmodernmuon
# Phase B only (selected candidate):
bash /workspace/cleanmodernmuon/start_clean_modern_muon_confirmation_<candidate>.sh
python /workspace/cleanmodernmuon/status_clean_modern_muon_confirmation_<candidate>.py --workspace /workspace/cleanmodernmuon
# Generic scripts also work manually:
bash /workspace/cleanmodernmuon/start_clean_modern_muon.sh screen
bash /workspace/cleanmodernmuon/start_clean_modern_muon.sh confirmation <candidate>
python /workspace/cleanmodernmuon/status_clean_modern_muon.py --phase screen --workspace /workspace/cleanmodernmuon
python /workspace/cleanmodernmuon/status_clean_modern_muon.py --phase confirmation --candidate <candidate> --workspace /workspace/cleanmodernmuon
```

Expected outputs: remote `/workspace/cleanmodernmuon/status_<phase_key>.json`,
`artifacts/<phase_key>/<arm>_s<seed>/{run.json,eval.json,ckpt/model.pt,
train_console.log,eval_console.log}`, `artifacts/<phase_key>/pod_summary.json`;
local `%TEMP%/opencode/clean_modern_muon_screen_summary.json` or
`clean_modern_muon_confirmation_<candidate>_summary.json` plus
`*_watch_done.json` (or `*_watch_failed.json` on failure/timeout) and
`*_artifacts_manifest.json`. Failure cleanup: watcher removes the exact pod
and verifies absence; if launching outside the watcher, remove only the exact
pod with `lium rm --name-only <huid> -y` and verify with `lium ps --json`.

## Verification evidence at freeze time (local CPU only; no GPU launch)

- Targeted tests: `python -m pytest tests/test_clean_modern_muon.py -q`
  => **52 passed** (configs/hashes/umbrella, config-only CPU params/config/
  trainer optimizer metadata, tiny CPU forward, selection boundaries, all
  three confirmation gate boundaries, aggregate pass/fail/NO-DATA, tamper/
  missing/extra/duplicate cases, expected 6-run pairing, runner smoke/skip/
  resume/checkpoint optimizer validation, watcher success/failure/timeout/
  removal/recovery/ASCII/summary tamper, deterministic bundle build/verify).
- Extracted bundle outside worktree:
  `check_env.py --skip-cuda` ok, 62/62 pins;
  runner `--preflight-only` returns `ok=true` for `screen`, and
  `confirmation --candidate modern_clean_lr001|modern_clean_lr002|
  modern_full_lr001` (all arm compile + trainer/eval `--help` flags accepted).
- Independent `--verify-tar` ok, 63 files, 62 pins; deterministic rebuild
  produces byte-identical tar (SHA-256
  `1b0a88858887ad70b5af7b400b778bcb1ef4421dd1c983c0c69d1009eda314e0`).
- Seed scan evidence at `%TEMP%/opencode/_clean_modern_muon_seed_scan.json`:
  zero operational hits in main repo, git history and other worktrees; only
  descriptive mentions documented above; no other branch's seed block is used.

## Audit checklist (pre-launch / pre-promotion)

- [ ] Configs validate and frozen LF/canonical hashes + source manifest match
      schema; umbrella index validates.
- [ ] `tests/test_clean_modern_muon.py` passes locally (CPU params, clean
      flags vs loo_both, trainer flags/optimizer metadata, boundaries,
      selection/screen/confirmation trust-boundary, runner skip/resume, watcher
      success/failure/timeout/removal/recovery/ASCII/summary tamper, bundle
      determinism/verification).
- [ ] Bundle tar builds deterministically; extracted `check_env.py` passes all
      62 pins; runner `--preflight-only` passes screen and all three
      confirmation configs.
- [ ] Confirm frozen seeds (20270220 screen; 20270221-20270223 confirmation)
      still unused operationally at launch; no elapsed-reserved/used seed.
- [ ] Pod uses exact bundle tar SHA, workspace `/workspace/cleanmodernmuon`,
      `check_env` ok, single phase per pod; only the screen winner's
      confirmation config is launched; NO-GO launches none.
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
