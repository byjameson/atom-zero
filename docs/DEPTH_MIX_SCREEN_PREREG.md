# Depth-Mix Residual Screen + Confirmation (pre-registered)

Date: 2026-12-29. Status: **frozen before launch**. No result is claimed here.
At freeze time only local CPU tests, CPU parameter counting / finite CPU
forward checks, CLI parser checks, schema validation, synthetic aggregate gate
tests, watcher/runner fail-closed tests, isolated extracted-bundle checks and
local bundle assembly were run. No GPU training, no Lium pod launch, no pod
mutation and no push occurred. This is a **screen + pre-frozen confirmation
package**: it is not a release, capability, ASI/RSI or Terminal-Bench claim.
Publishing remains local-only.

## Motivation and provenance

The current best confirmed 63M backbone on `agent/dev` is **Modern block +
Muon**: the confirmed modern block preset (RoPE, RMSNorm, SwiGLU, QK-norm,
value residual, gated attention, `--ff 2048`, 8 layers, dim 768, 12 heads,
63,027,047 params) trained with the confirmed Muon flags (`--optimizer muon
--muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1
--muon-scale standard`). The merged Modern+Muon confirmation passed on seeds
20261227-20261229 (mean paired delta -0.1544 nats vs paired modern AdamW).
The frozen shared 63M recipe (400,031,744 tokens, pinned 1 GB corpus-v6 shard,
last-64 held-out eval) and the Modern block + Muon flags are carried over
unchanged.

This package tests whether **opt-in learned cross-layer residual mixing**
(DenseFormer / Hyper-Connections-lite) on that exact backbone improves
held-out loss at negligible parameter and compute cost. The feature is
implemented in the source closure at source commit
`297f6cd4c072cc2308ed6cd0dd2836bb32f1e5a6` (branch `research/depth-mix-residual`,
worktree `C:/Users/biris/AppData/Local/Temp/opencode/depth_mix_wt`, based on
`agent/dev` commit `564251143d355987b07fc840992431879d4d6c59`):

- New opt-in `--depth-mix {none,static_vec,dynamic_scalar}` (default `none`,
  bit-identical baseline logits/state-dict keys/parameter count).
- Residual states `x_0 = embed`, `x_1..x_L = hidden after each block`. Before
  block `idx` (`idx=1..L-1`), replace block input `x_idx` with
  `x_idx + sum_{j<idx} w_{idx,j} (⊙) x_j` using prior stored states only; the
  stored `x_j` are never overwritten.
- `static_vec`: one learned per-channel vector per ordered prior-layer pair;
  8 layers => `sum_{idx=1..7} idx = 28` pairs x 768 channels =
  **21,504** zero-initialized params (`depth_mix_static`, shape `(28, 768)`).
  Exact baseline logits at step 0; total **63,048,551** params.
- `dynamic_scalar`: per-token scalar gate for each prior state computed from
  the current hidden at target block entry via small zero-initialized
  `Linear(768, idx)` for target blocks `idx=1..7`; params
  `sum (768*idx + idx) = 768*28 + 28 =` **21,532** zero-initialized params
  (`weight` and `bias` zero-init -> gates start at 0); total **63,048,579**
  params.
- Serialized in `config_dict`/`from_config`, trainer saved config and resume
  architecture mismatch validation; supported on both direct `forward` and
  `forward_checkpointed` paths with exact parity.
- Optimizer routing: every depth-mix parameter has a name containing
  `depth_mix` and is explicitly excluded from Muon and routed to AdamW; the
  baseline Muon groups/counts/routing are unchanged when the flag is off
  (control: 48 Muon params / 65 AdamW params; static: 48/66; dynamic: 48/79).

## Branch, worktree and frozen source manifest

- Worktree: `C:/Users/biris/AppData/Local/Temp/opencode/depth_mix_wt`
- Branch: `research/depth-mix-residual` (created off `agent/dev` at
  `564251143d355987b07fc840992431879d4d6c59`; local only, no merge/push).
- Base repo commit: `564251143d355987b07fc840992431879d4d6c59`.
- Arm source commit (contains updated `src/atomzero/transformer.py`,
  `src/atomzero/muon.py`, `research/train_dense_lm.py`):
  `297f6cd4c072cc2308ed6cd0dd2836bb32f1e5a6`.
- Harness files (new `depth_mix_*` names):
  `research/depth_mix_screen_config.json`,
  `research/depth_mix_confirm_static_vec_config.json`,
  `research/depth_mix_confirm_dynamic_scalar_config.json`,
  `research/depth_mix_config.json` (umbrella index),
  `research/depth_mix_schema.py`, `research/depth_mix_runner.py`,
  `research/depth_mix_aggregate.py`, `research/depth_mix_watch.py`,
  `research/build_depth_mix_bundle.py`, `tests/test_depth_mix.py`,
  `tests/test_depth_mix_screen.py`, and this PREREG doc.
- Round tags / harness: `depth_mix_screen_v1` /
  `depth_mix_confirmation_v1` / harness `depth_mix`; package names
  `depth_mix_screen_63m_20261229`,
  `depth_mix_confirm_static_vec_63m_20261229`,
  `depth_mix_confirm_dynamic_scalar_63m_20261229`.
- Frozen source closure (all three arms identical; 10 files, git blob SHA-1 +
  LF-normalized SHA-256 pinned in config `source_manifest`; canonical manifest
  SHA-256
  `73edeeb580477323128c63125c304ad83547998a94cd35181ea11a72c278636a`):
  `src/atomzero/__init__.py`, `src/atomzero/transformer.py`,
  `src/atomzero/lora.py`, `src/atomzero/gated_deltanet.py`,
  `src/atomzero/muon.py`, `src/atomzero/ttt_memory.py`,
  `research/__init__.py`, `research/train_dense_lm.py`,
  `research/eval_pretrain.py`, `research/adapter_runtime.py`.
  The bundle builder copies the exact LF git blob bytes at source commit
  `297f6cd4` only after verifying each worktree file's git blob SHA-1 and LF
  SHA-256 against the frozen manifest and cleanliness; all pinned files in
  the bundle are LF-only (global `core.autocrlf=true` is neutralized by using
  blob bytes / `newline='\n'`).

## Seeds and freshness scan (frozen)

Seeds: screen **20270204**; confirmation **20270205, 20270206, 20270207**
(3 fresh paired seeds). No collision/shift occurred.

Fail-closed scan immediately before freezing (2026-12-29T10:06:55Z): exact
regex `2027020[4-7]` over:
- main repo + every git worktree (65 unique roots including this worktree):
  `git grep` tracked hits = 0; ripgrep filesystem hits = 0 across 571,974
  listed files (excluding `.git`).
- top-level `%TEMP%/opencode` files (5,949 files): 1 hit,
  `next_arch_report_recovered.txt`, the read-only architecture planning report
  that proposes these Branch 1 seeds 20270204-20270207; not a trainer config,
  run, result or prior seed reservation (`prior_unexpected_hits: []`).
- git history across all refs (`git log --all -G` and `-S` per seed, 155
  refs): 0 hits.
Avoided/relevant used or reserved blocks: 20261226-20261232, 20270101-20270104,
20270105-20270107, 20270108-20270110, 20270111, 20270115-20270118,
20270119-20270122, 20270123-20270126, 20270127-20270130, 20270131-20270203.
Documented fallback (not used): if any requested seed had collided with a real
trainer config, result, seed assignment or reserved block, choose the next
contiguous unused block of 4 seeds `>= 20270208` and document the scan before
freezing. The full scan object is stored identically in every phase config and
the umbrella config under `seed_scan`.

## Arms and exact parameter freeze

All three arms use the exact **same Modern block + Muon flags** and geometry
8L/dim768/12H/ff2048 (head_dim 64; `vocab=8192`, `max_seq=512`,
`causal_sdpa=true`, Modern features all true, `logit_softcap=0.0`,
`modern_deltanet=false`, `linear_attn_ratio=0.0`, `ttt.enabled=false`,
speedrun features false); only opt-in `--depth-mix` differs:

```text
--modern-block
[--depth-mix static_vec | --depth-mix dynamic_scalar]
--optimizer muon
--muon-lr 0.02
--muon-momentum 0.95
--muon-ns-steps 5
--muon-wd 0.1
--muon-scale standard
```

| Arm | `--depth-mix` | Extra depth-mix params | CPU params | Delta vs control | Dense baseline |
| --- | --- | ---: | ---: | ---: | ---: |
| `modern_muon_8l768_control` | `none` (default, omitted) | 0 | **63,027,047** | 0 (0%) | 63,389,184 |
| `depthmix_static_vec` | `static_vec` | 28 × 768 = **21,504** | **63,048,551** | +21,504 (+0.034119%) | 63,389,184 |
| `depthmix_dynamic_scalar` | `dynamic_scalar` | 768×28 + 28 = **21,532** | **63,048,579** | +21,532 (+0.034163%) | 63,389,184 |

Capacity freeze: `baseline_params = 63,027,047` (confirmed Modern+Muon
control), frozen tolerance **0.10%** from control, fail-closed; exact expected
params per arm are enforced on every eval.json/run.json/checkpoint and both
candidates sit ~0.034% above control (and ~-0.537% vs dense 63,389,184). No
`ff` change or per-arm tuning.

### Exact trainer command (per arm, seed)

```text
python research/train_dense_lm.py \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --out <workspace>/artifacts/<phase_key>/<arm>_s<seed>/ckpt \
  --dim 768 --layers 8 --heads 12 --ff 2048 \
  --seq 512 --batch 32 --grad-accum 8 --steps 3052 --lr 0.0006 \
  --warmup 16 --seed <seed> --log-every 20 --save-every 500 --val-every 100 \
  --causal-sdpa --no-checkpoint \
  --modern-block [--depth-mix static_vec|dynamic_scalar] \
  --optimizer muon --muon-lr 0.02 --muon-momentum 0.95 \
  --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard
```

Evaluation command (per arm, seed):

```text
python research/eval_pretrain.py \
  --checkpoint <workspace>/artifacts/<phase_key>/<arm>_s<seed>/ckpt \
  --corpus <workspace>/data/corpus_v6_shard_1gb.bin \
  --tokenizer <workspace>/data/chat_en_bpe8k.json \
  --seq 512 --windows 64 --device cuda \
  --out <workspace>/artifacts/<phase_key>/<arm>_s<seed>/eval.json.tmp
```

Run orders:
- **Phase A screen (seed 20270204), 3 sequential runs:**
  `modern_muon_8l768_control_s20270204` -> `depthmix_static_vec_s20270204` ->
  `depthmix_dynamic_scalar_s20270204`.
- **Phase B confirmation (seeds 20270205-20270207), 6 sequential runs per
  candidate:** `modern_muon_8l768_control_s20270205` ->
  `<candidate>_s20270205` -> `modern_muon_8l768_control_s20270206` ->
  `<candidate>_s20270206` -> `modern_muon_8l768_control_s20270207` ->
  `<candidate>_s20270207`. Artifacts are phase-scoped under
  `artifacts/screen`, `artifacts/confirmation_static_vec` and
  `artifacts/confirmation_dynamic_scalar` so screen and both confirmation
  configs never collide. Both confirmation configs are pre-frozen now and are
  identical except candidate-specific fields (candidate name/arm/description/
  wording and candidate-specific expected params/deltas/config subset
  `depth_mix` value); an explicit test enforces this. **Only the screen
  winner's pre-frozen confirmation config may ever be launched.**

## Frozen recipe, data, evaluation and optimizer

- **Corpus**: one contiguous 1 GB shard = 500,000,000 uint16 tokens from
  `byjameson/atom-zero-corpus-v6` `tokens.bin` (full file 12,000,007,500 B,
  SHA-256 `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`),
  fetched once per pod by HTTP Range and verified fail-closed for size, vocab
  range, token count and pinned shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`. Train
  sampler consumes the first 781,312 non-overlapping 513-token chunks;
  validation is the last 64 chunks.
- **Recipe**: `seq 512`, `batch 32`, `grad_accum 8`, effective 131,072
  tokens/step, **3,052 steps = 400,031,744 tokens**, AdamW fallback cosine
  `lr 6e-4` with betas `(0.9, 0.95)` and wd `0.1`, Muon base lr `0.02` (same
  cosine+warmup shape; Nesterov enabled by default), `warmup 16`,
  `log_every 20`, `val_every 100`, `save_every 500`, `causal_sdpa=true`,
  gradient checkpointing off (`--causal-sdpa --no-checkpoint`); no per-arm
  tuning; no TTT/GDN/speedrun flags.
- **Optimizer routing**: Muon on all 2D hidden matrices (attention in/out
  projections, Modern SwiGLU gate/up/down, 2D `attn_gate.weight`); AdamW on
  embeddings/tied head, RMSNorm/QK-norm scales, 1D norms/gates/biases and all
  `depth_mix` parameters (static 2D pair matrix, dynamic Linear weights and
  biases; names contain `depth_mix`). Baseline Muon groups/counts/routing are
  unchanged when `depth_mix=none`. Checkpoints must carry runtime
  `optimizer_name="muon"`, matching `optimizer_config` (muon_lr 0.02,
  muon_momentum 0.95, muon_ns_steps 5, muon_nesterov true, muon_wd 0.1,
  muon_scale standard; AdamW fallback betas/eps/wd), `base_lr=6e-4` and
  `warmup=16`, validated fail-closed by runner/aggregate.
- **Gate metric**: `research/eval_pretrain.py` held-out next-token `loss`
  (literal `loss` key only) over 64 held-out windows, `seq 512`, tokenizer
  `data/chat_en_bpe8k.json`, device `cuda`; outputs ppl/bpb/params/step/seen/
  config validated fail-closed against the exact 29-key
  `expected_config_subset` (including `depth_mix`).
- **Descriptive telemetry**: `train_wall_seconds`, `tok_s` and peak memory
  (`peak_memory_mib`, plus GPU/RSS components) are recorded in every `run.json`
  and reported per arm/seed; descriptive context only, never gate inputs.

## Frozen decision gates (fail-closed; pre-registered)

### Phase A screen (`depth_mix_screen_config.json`, seed 20270204, 3 runs)

Integrity (`integrity_ok`): all 3 expected runs present and VALID with exact
frozen harness/round/phase/phase_key/candidate/name/seed/run_id/run_index/
order/arm/model/expected params/architecture config (`depth_mix` value)/
optimizer metadata/checkpoint metadata/CLI/eval command/eval config/corpus
SHA-256/config raw+LF+canonical hash/source manifest hash/source commit/wall/
tok_s/peak-memory pins. Any missing, duplicate-key, duplicate-entry, corrupt,
extra seed/arm artifact directory/file, tampered, invalid or param-mismatched
artifact -> **NO-DATA** (`gate_pass=false`, `selected_candidate=null`). Seeds
are never dropped; no outcome-driven reruns/flag/threshold changes.

Per candidate vs paired `modern_muon_8l768_control` on seed 20270204:
`delta = eval_loss(candidate) - eval_loss(control)` (negative = candidate
better). Candidate passes iff `delta <= -0.01 + 1e-12` nats (1e-12
float-representation tolerance only at the exact boundary).

Screen verdict:
- Neither candidate passes -> **`NO-GO`**, `gate_pass=false`,
  `selected_candidate=null`, `selected_arm=null`, no confirmation pod launched;
  retain confirmed Modern+Muon 8L/768 control.
- Exactly one passes -> **`CANDIDATE_SELECTED`**, that candidate/arm selected.
- Both pass -> **`CANDIDATE_SELECTED`**, select the candidate with the lower
  screen eval loss; pre-registered tie-break: if
  `|eval_loss(static_vec) - eval_loss(dynamic_scalar)| <= 0.005 + 1e-12` nats,
  select **`static_vec`** (smaller/cleaner constant mixing) and set
  `tie_break_applied=true`.
- Summary records `selection_reason`, `tie_break` (`threshold_nats: 0.005`,
  `choice: "static_vec"`, `applied`, `abs_eval_loss_diff_candidates_nats`,
  `rule`) in both `aggregate` and `overall`; `gate_pass=true` iff
  `CANDIDATE_SELECTED`. Aggregate CLI exits 0 when `integrity_ok` is true
  (whether CANDIDATE_SELECTED or NO-GO), 1 on NO-DATA/problems; summary is
  written atomically after removing stale output.

### Phase B confirmation (per-candidate configs, seeds 20270205-20270207, 6 runs)

Integrity requires all 6 expected paired runs VALID with the same exact
fail-closed pins (including both candidate and control config/architecture
checks and paired seed/candidate matching). Per seed:
`delta_s = eval_loss(candidate, s) - eval_loss(control, s)`. Verdict:
- **`PASS`** iff all 6 runs VALID AND all 3 per-seed deltas are strictly
  `< 0` (no tolerance) AND mean delta `<= -0.01 + 1e-12` nats
  (`gate_pass=true`).
- **`FAIL`** if all 6 runs VALID and at least one per-seed delta `>= 0` or
  mean `> -0.01 + 1e-12` nats (`gate_pass=false`).
- **`NO-DATA`** on any config/validation/missing/extra/duplicate/corrupt/
  tampered artifact problem (`gate_pass=false`; never promotes).
- Confirmation PASS only when `verdict == "PASS"` and `gate_pass == true`;
  aggregate exits 0 for valid PASS/FAIL, 1 for NO-DATA.

### Watcher summary gate (exact, documented)

Watcher exits 0 even for valid screen `NO-GO` or valid confirmation `FAIL`
(valid data with `integrity_ok=true` writes done JSON; failure/timeout/invalid
summary writes failed JSON and exits nonzero). The launcher/operator summary
gate is:

```text
Launch a confirmation pod ONLY IF:
  screen summary integrity_ok is true
  AND screen overall.verdict == "CANDIDATE_SELECTED"
  AND screen overall.gate_pass is true
  AND screen overall.selected_candidate in {"static_vec", "dynamic_scalar"}
  AND that candidate's pre-frozen confirmation config is launched (never both)
Confirmation promotion requires:
  confirmation overall.verdict == "PASS"
  AND confirmation overall.gate_pass is true
```

A screen NO-GO cannot be misread as promotable (`selected_candidate` is null
and `gate_pass` false); a confirmation NO-DATA/FAIL can never be promoted.

## Budget, TTL and launch plan (NOT executed)

Planning estimates only; no pod was created by this commit. One Lium pod per
phase (1x RTX 4090-class, `$0.30/h`), no parallel sweeps, no per-arm tuning,
no checkpoint upload during training.

- **Phase A screen pod**: 1 pod, 3 sequential runs, expected **~2.7 h**
  (~0.75-0.95 h/run incl. shared shard download/eval/overhead), estimated
  **$0.81**; frozen spend cap **$3.50**, TTL **10 h**. Launcher defaults are
  lower: pass explicit `-Ttl "10h" -Budget "3.50"` at launch.
- **Phase B confirmation pod** (only screen winner's config): 1 pod, 6
  sequential paired runs, expected **~5.0 h**, estimated **$1.50**; frozen
  spend cap **$5.50**, TTL **14 h**. Launcher defaults are lower: pass
  explicit `-Ttl "14h" -Budget "5.50"` at launch.
- Suggested pod names (<=30 chars): screen **`atomzero-depthmix`**;
  confirmation **`atomzero-depthmix-confirm`**. Workspace:
  `/workspace/depthmix`. Info JSON paths:
  `%TEMP%/opencode/lium_depth_mix_screen.json`,
  `%TEMP%/opencode/lium_depth_mix_confirmation_static_vec.json`,
  `%TEMP%/opencode/lium_depth_mix_confirmation_dynamic_scalar.json`
  (also watcher default from prefix `depth_mix_<phase_key>`).
- Watcher polls single pod, requires explicit `state=done` + expected run IDs
  + remote `pod_summary.json`, checks all remote run/eval/checkpoint/log files
  exist, downloads phase artifacts via scp **excluding checkpoint weights**
  (`--exclude='artifacts/*/*/ckpt/model*.pt'`; final checkpoint weights remain
  excluded by frozen watcher policy; remote existence + non-empty size are
  checked before download and checkpoints stay on pod until verified download/
  local validation, then pod is destroyed), extracts safely, validates all
  run/eval pairs fail-closed, destroys pod (`lium rm --name-only <huid> -y`
  retries + exact `lium ps --json` identity absence), runs local aggregate, and
  writes done JSON only when aggregate rc=0 and summary passes validation;
  else clears stale done/summary, writes failed JSON and exits 1. Timeout
  equals frozen TTL; failure/timeout paths always attempt pod removal. Watcher
  recovers local artifacts+manifest if pod is already absent or via
  `--recover-local`; console output is ASCII-safe (cp1254 `errors='replace'`).
  Phase prefixes: `depth_mix_screen`,
  `depth_mix_confirmation_static_vec`,
  `depth_mix_confirmation_dynamic_scalar` (done/failed/summary/artifacts/
  manifest/log files use these prefixes in `--out-dir`).

Local commands (run after final commit so pins match; `$TEMP` =
`C:/Users/biris/AppData/Local/Temp`):

```powershell
# 0) Local CPU suite:
$env:PYTHONPATH = ".;src"
python -m pytest tests/test_depth_mix.py tests/test_depth_mix_screen.py -q

# 1) Build frozen bundle dir + tar + meta + SHA manifest:
python research/build_depth_mix_bundle.py `
  --out "$env:TEMP\opencode\depth_mix_bundle" `
  --tar "$env:TEMP\opencode\depth_mix_bundle.tar" `
  --meta-out "$env:TEMP\opencode\depth_mix_build_meta.json" `
  --sha256-out "$env:TEMP\opencode\depth_mix_bundle_sha256.txt"

# 2) Independent tar verify (no worktree/git dependency):
python research/build_depth_mix_bundle.py `
  --verify-tar "$env:TEMP\opencode\depth_mix_bundle.tar" `
  --sha256-out "$env:TEMP\opencode\depth_mix_bundle_sha256.txt" `
  --meta-out "$env:TEMP\opencode\depth_mix_build_meta.json"

# 3) Phase A screen launch (ONE pod, cap $3.50, TTL 10h), using the launcher
#    helper which passes no args to StartScript and appends only --workspace
#    to StatusScript; wrapper script names embed phase/candidate args:
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-depthmix" `
  -TarPath "$env:TEMP\opencode\depth_mix_bundle.tar" `
  -RemoteWs "/workspace/depthmix" `
  -StartScript "start_depth_mix_screen.sh" `
  -StatusScript "status_depth_mix_screen.py" `
  -InfoPath "$env:TEMP\opencode\lium_depth_mix_screen.json" `
  -Ttl "10h" -Budget "3.50"

# 4) Watcher (records summary/done JSON; destroys pod after verified download):
python research/depth_mix_watch.py --phase screen `
  --pod-info "$env:TEMP\opencode\lium_depth_mix_screen.json" `
  --out-dir "$env:TEMP\opencode"

# 5) Phase B: ONLY after screen selects a winner AND the summary gate above
#    passes, launch ONLY that candidate's confirmation pod. Example static_vec
#    (use dynamic_scalar wrapper/status/config/InfoPath if dynamic_scalar won):
powershell -ExecutionPolicy Bypass -File "$env:TEMP\opencode\x_run_combo_pod.ps1" `
  -PodName "atomzero-depthmix-confirm" `
  -TarPath "$env:TEMP\opencode\depth_mix_bundle.tar" `
  -RemoteWs "/workspace/depthmix" `
  -StartScript "start_depth_mix_confirmation_static_vec.sh" `
  -StatusScript "status_depth_mix_confirmation_static_vec.py" `
  -InfoPath "$env:TEMP\opencode\lium_depth_mix_confirmation_static_vec.json" `
  -Ttl "14h" -Budget "5.50"

python research/depth_mix_watch.py --phase confirmation --candidate static_vec `
  --pod-info "$env:TEMP\opencode\lium_depth_mix_confirmation_static_vec.json" `
  --out-dir "$env:TEMP\opencode"

# Crash recovery without pod:
python research/depth_mix_watch.py --phase screen --recover-local `
  --out-dir "$env:TEMP\opencode"

# Standalone aggregation:
python research/depth_mix_aggregate.py --phase screen `
  --artifacts "$env:TEMP\opencode\depth_mix_screen_artifacts\artifacts\screen" `
  --out "$env:TEMP\opencode\depth_mix_screen_summary.json"
python research/depth_mix_aggregate.py --phase confirmation --candidate static_vec `
  --artifacts "$env:TEMP\opencode\depth_mix_confirmation_static_vec_artifacts\artifacts\confirmation_static_vec" `
  --out "$env:TEMP\opencode\depth_mix_confirmation_static_vec_summary.json"
```

Pod-side manual commands (after extract to `/workspace/depthmix`); generic
helpers accept phase/candidate args and per-phase wrapper scripts embed them:

```bash
python /workspace/depthmix/check_env.py --bundle /workspace/depthmix --pins /workspace/depthmix/pins.json
bash /workspace/depthmix/start_depth_mix.sh screen
bash /workspace/depthmix/start_depth_mix.sh confirmation static_vec
bash /workspace/depthmix/start_depth_mix_confirmation_dynamic_scalar.sh
python /workspace/depthmix/status_depth_mix.py --phase screen --workspace /workspace/depthmix
python /workspace/depthmix/status_depth_mix.py --phase confirmation --candidate static_vec --workspace /workspace/depthmix
python /workspace/depthmix/status_depth_mix_confirmation_static_vec.py --workspace /workspace/depthmix
```

Resume/skip: a run is skipped only if its `run.json` and `eval.json` pass the
same fail-closed validation used by the aggregate AND its final checkpoint
(step 3052, seen 400,031,744) matches expected params/config/optimizer
metadata. A final checkpoint is reused for eval only; intermediate checkpoints
resume with `--resume` on identical frozen flags. Runner writes run/eval JSON
atomically, continues remaining pre-registered runs after a per-run failure
(recording failure in `status_<phase_key>.json failed` and final
`state=failed`), writes `artifacts/<phase_key>/pod_summary.json`, and writes
`status_<phase_key>.json state=done` only when all expected runs re-validate;
exits nonzero on any failure.

## Audit checklist (at freeze time; local CPU only)

- [x] Base commit `56425114` verified; branch/worktree off base; no merge/push;
      source commit `297f6cd4` contains updated transformer/muon/trainer.
- [x] Seeds 20270204-20270207 fresh fail-closed scan: 0 tracked/untracked/
      filesystem hits across 65 roots (571,974 files), 0 git-history hits
      across 155 refs; 1 expected planning-report mention in top-level
      `%TEMP%/opencode/next_arch_report_recovered.txt`; 0 prior/unexpected
      collisions; reserved blocks avoided; fallback block >=20270208
      documented and unused.
- [x] Exact CPU parameter counts verified: control 63,027,047; static_vec
      63,048,551 (+21,504, +0.034119%); dynamic_scalar 63,048,579 (+21,532,
      +0.034163%); dense baseline 63,389,184; capacity tolerance 0.10% from
      control fail-closed; exact expected params per arm.
- [x] CPU finite forward/backward/checkpointed parity, zero-init baseline
      equality, causality, depth-mix gradient flow/step update, flag-off
      bit-identical parity against pre-change commit `56425114`, optimizer
      routing exclusion + baseline Muon group/count parity (48/65 control,
      48/66 static, 48/79 dynamic), strict CPU param counts.
- [x] `research/train_dense_lm.py` parser accepts `--depth-mix
      {none,static_vec,dynamic_scalar}` default `none`; exact arm CLI flags
      validated fail-closed; config/eval/checkpoint/optimizer pins validated.
- [x] Frozen fail-closed schema/config validation (canonical + LF hashes,
      source manifest hash, arm specs, capacity, gates/tie-break, exact
      confirm config equality except candidate fields) and synthetic aggregate
      tests for CANDIDATE_SELECTED / NO-GO / PASS / FAIL / NO-DATA / tie-break
      / threshold boundaries / missing-extra-duplicate-tamper / seed mismatch /
      6-run count / atomic stale output handling.
- [x] Runner/watcher tests: checkpoint optimizer/architecture metadata
      validation, skip-valid resume, partial resume, phase isolation, preflight,
      pod destruction fail-closed, timeout/driver failure/removal-unverified/
      summary tamper/ASCII-safe/recover-local/pod-already-gone.
- [x] Bundle builder: deterministic byte-identical rebuild, FATAL source blob +
      LF pin checks, LF-only pinned files (no CRLF), `verify-tar` independent
      of git, extracted-bundle `check_env.py --skip-cuda` and runner
      `--preflight-only` for screen + both confirmations, helper arg parsing
      and phase-embedded wrapper scripts.
- [x] Local bundle assembled under `%TEMP%/opencode` with verified size/SHA-256;
      no GPU training, no pod launch, no pod mutation, no push.

## Frozen hashes

`pins.json` in the bundle records each copied file's actual LF bytes and
SHA-256 plus arm git blob SHA-1/source commit pins; the runner and pod
`check_env.py` verify them fail-closed. Canonical JSON hash =
`json.dumps(obj, sort_keys=True, separators=(",", ":"))` UTF-8 bytes; LF hash
normalizes CRLF to LF. All pinned bundle files are LF-only.

- `research/depth_mix_screen_config.json`: LF SHA-256
  `3dde1aae0ea3c9c000145bd2a2d2a84b5d35172661548a6f5207a18d3e632ff0`,
  canonical SHA-256
  `a1211b3381ce9ba5dc96913396b4e3495195711880af2b5ca2d90206bdda3fd9`.
- `research/depth_mix_confirm_static_vec_config.json`: LF SHA-256
  `8daabcd26fb17d23ee6d7e0cac2145ef5170d094550d4cddfb44fab225cb92e3`,
  canonical SHA-256
  `53af017b027a9f879137d4fb992a544b5b09c7132cc0d834c79aef457aad92b8`.
- `research/depth_mix_confirm_dynamic_scalar_config.json`: LF SHA-256
  `cc26e4208384dd7f6b93bbb1c46a467389def7a8d193c0a98ae804c8b8ce8b77`,
  canonical SHA-256
  `96c74469115798e6ba56edddd81e56cf966c7f43482e15744c774414a03c110c`.
- `research/depth_mix_config.json` (umbrella): LF SHA-256
  `8083b37660c11f6908ddc59619cfb35fe072a48ffb252d3eb605f46c4325c88a`,
  canonical SHA-256
  `2259d92567067d0f760e23e8c5926bdce5ece3e589eebd5ce15fb4ab5a75965a`.
- Source manifest canonical SHA-256:
  `73edeeb580477323128c63125c304ad83547998a94cd35181ea11a72c278636a`.
- Built bundle tar (deterministic, from the frozen package):
  **337,018 bytes**, SHA-256
  `fd4ce6d9ed2a634729473b39aaa6874842326b7935ba947f10ae87398d1e9fc5`;
  `pins.json` 37,507 bytes, SHA-256
  `fd10a7258f13e86dfac0e0dbeabf36f66508b37297103bbe8ccfff4490fd80e9`,
  49 pinned files (50 tar entries including `pins.json`); an independent
  rebuild produced byte-identical tar/pins; extracted-bundle `check_env.py
  --skip-cuda` passed 49/49 pins and runner `--preflight-only` passed for
  screen + both confirmations outside the worktree with clean PYTHONPATH.

| File | Bytes (LF) | SHA-256 (LF-normalized = committed blob bytes) |
| --- | ---: | --- |
| `research/depth_mix_schema.py` | 96742 | `1d26fbecfe9eabb383e6dc0632c799976bdf503d8e835b686266db9027a9307b` |
| `research/depth_mix_runner.py` | 70615 | `169a74dfc6e044730aa1fbb9fa81a49b16a5e0a559b65437a56fa73ef1640f72` |
| `research/depth_mix_aggregate.py` | 40356 | `35ee26fb6d9222f32236a04989058df9a94976bc558f60a8de7b8befdd6127df` |
| `research/depth_mix_watch.py` | 76303 | `2ac78f2089659e6f9f0dc8f838491cba88d7f63235fead90f0d7207c54ba6034` |
| `research/build_depth_mix_bundle.py` | 50510 | `5d585ae00dd6646803a516a28e2baf0d6b7343ae3fd4fc2e9f6a27c3aef598e3` |
| `research/depth_mix_screen_config.json` | 31369 | `3dde1aae0ea3c9c000145bd2a2d2a84b5d35172661548a6f5207a18d3e632ff0` |
| `research/depth_mix_confirm_static_vec_config.json` | 25321 | `8daabcd26fb17d23ee6d7e0cac2145ef5170d094550d4cddfb44fab225cb92e3` |
| `research/depth_mix_confirm_dynamic_scalar_config.json` | 25449 | `cc26e4208384dd7f6b93bbb1c46a467389def7a8d193c0a98ae804c8b8ce8b77` |
| `research/depth_mix_config.json` | 9759 | `8083b37660c11f6908ddc59619cfb35fe072a48ffb252d3eb605f46c4325c88a` |
| `tests/test_depth_mix.py` | 20051 | `93f82da4be9ac7383bb1ef948ccfe4967bca608a651cc5dea96ab09f3b262ebe` |
| `tests/test_depth_mix_screen.py` | 118365 | `9427eabbe1916a40a4ae808bef263d5824b49558a429800798825d96929881d0` |

## No-claim wording (frozen)

**Screen + pre-frozen confirmation only.** A screen `CANDIDATE_SELECTED`
verdict only promotes the selected candidate to its pre-frozen 3-seed paired
confirmation; it is not a confirmation, significance test, multiplicity-
adjusted claim, release, capability, ASI/RSI or Terminal-Bench claim. A
confirmation `PASS` only says that on these three fresh paired seeds the
candidate's frozen mean paired held-out delta vs control is <= -0.01 nats with
all 3 per-seed deltas < 0 (1e-12 tolerance at the mean boundary), with valid
integrity and exact frozen pins; it is not a release, capability, ASI/RSI or
Terminal-Bench claim. Failed results and NO-DATA are kept and reported with
exact counts, hashes and blockers; publishing remains local-only.

## Caveats (frozen)

1. Screening/confirmation only; no release/capability/ASI/RSI/Terminal-Bench
   claim; no significance or multiplicity claim.
2. Gates may learn near-zero weights (no effect) or dynamic gates may overfit;
   storing all residual states slightly changes activation retention/memory
   and skip adds may cost a few percent throughput; wall/tok/s/peak memory are
   descriptive only and not gate inputs.
3. Capacity tolerance is tight: 0.10% from control 63,027,047; both candidates
   are ~0.034% above control; exact expected params are fail-closed.
4. Long-context claims are not supported by seq 512; only the frozen
   400,031,744-token seq-512 protocol is tested.
5. Final checkpoint weights remain excluded from watcher download by frozen
   policy (`--exclude='artifacts/*/*/ckpt/model*.pt'`); remote existence and
   non-empty size are checked before download and checkpoints stay on pod until
   verified download/local validation before destruction. They are not needed
   to verify the gate metric (eval.json is captured).
6. A NO-DATA verdict fails closed and is never promotable or usable evidence;
   failed/invalid runs, counts and hashes are kept; seeds are never dropped; no
   outcome-driven retries/flag/threshold changes.
7. Preparation evidence at freeze time is local CPU only; no GPU training,
   pod launch or pod mutation occurred. Any GPU result requires this exact
   frozen bundle/config.
