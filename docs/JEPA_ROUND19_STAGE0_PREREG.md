# JEPA Round19 Stage 0 Prereg -- Local LM-Latent-JEPA Pilot (P15, RTX 3050)

**Status: Stage 0 PREREG -- frozen pending audit/launch; NOT RUN, NO RESULT.**
No Stage 0 pilot run, no Lium pod, no Stage 1 confirmation and no frozen-eval
scoring was launched for this document. Only local CPU contract tests and a
2-step RTX 3050 build smoke (explicitly not gate evidence; Section 11) were
run. This is a screen prereg, not a capability, release, ASI/RSI or
Terminal-Bench claim.

- **Date:** 2026-12-29
- **Branch:** `research/jepa-round19-lm-jepa`
- **Worktree:** `C:/Users/biris/AppData/Local/Temp/opencode/jepa_round19_wt`
- **Base (main agent/dev):** `93e12a83796cc7fbd0a6e9234607b4d1792193e4`
- **Design proposal:** `docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md`
  (`research/jepa-new-direction` @ `f7faaf29`,
  SHA-256 `125728672a88da7482e1e2969c73258677d28512529f976086c53eea14771759`)
- **Frozen Stage 0 config:** `research/jepa_round19_stage0_config.json`
  SHA-256 `a418e3562fcd92595b3f6cf29fcee9f76f25cefa7345f5e93347a765b608c1a1`
- **Frozen slice manifest:** `research/jepa_newdirection_slices_manifest.json`
  SHA-256 `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`
- **Target hardware:** local NVIDIA GeForce RTX 3050 6GB Laptop GPU (local
  only; no paid cloud/Lium code in this package)

## 1. Hypothesis and scope

**H1 (primary, LM-Latent-JEPA / LLJ).** Adding a small training-only
stop-gradient next-hidden-state prediction loss (conditioned on the next token
embedding) to the Atom Zero causal LM pretraining objective forces the final
normalized hidden state to act as a compressed belief state, improving
held-out next-token NLL on dev slice D0 at matched trunk parameters (+0.884%
total trainable overhead) while the inference graph, state dict and logits stay
unchanged.

This Stage 0 local pilot is a **screen only**: its only authority is whether
the program should spend approximately $4 on the Stage 1 63M Lium
confirmation. It is NOT a world-model, planning, capability, product, release,
ASI/RSI or Terminal-Bench claim. One-step next-latent regression is not a
rollout world model; rollout acceptance is a non-gating diagnostic.

## 2. Frozen recipe (P15 Modern+Muon, local RTX 3050)

| Item | Frozen value |
|---|---|
| Model | P15: vocab 8192, dim 384, layers 6, heads 6, ff 1024, max_seq 512, `modern_block=True` (RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention), `causal_sdpa=True`, no gradient checkpointing |
| Trunk params | **13,791,401** (exactly identical across arms) |
| Latent head | `LatentDynamicsHead(384, hidden=96=384/4)`: LayerNorm(2d) -> 2-hidden-layer GELU MLP (768->96->96->384) with residual `h_t + MLP(LayerNorm([h_t ; e(x_{t+1})]))`, all Linears with bias, LayerNorm affine; tied token embedding referenced, never owned; **121,920** params |
| Total trainable (latent arms) | **13,913,321** (+121,920 = **+0.884%**, within 1% tolerance) |
| Objective | `L = CE + lambda_latent * L_latent`; `lambda_latent = 1.0` frozen |
| Latent loss | `SmoothL1(pred_{t+1}, stopgrad(h_{t+1}), beta=1.0)`, mean over masked valid transitions |
| Valid mask | Exclude `t == T-1` (no `h_{t+1}`) and transitions where current token or next token is `END_ID = 2` |
| Primary arm | `latent_dyn` (`--jepa-mode nextlat`), variant `latent_dyn` |
| Permuted control | `latent_perm` (`--jepa-mode perm`), same head/params/loss profile; target `h_{t+1}` paired with batch row `(b+1) % B`; valid mask computed from row `b` so numerator/denominator profile matches primary |
| Optional/reserved variants | `nextlat_sigreg` (`latent_dyn_sigreg`, `CE + lambda*L_latent + beta*SIGReg(pred_valid)`) and `sigreg_only` (`CE + beta*SIGReg(h_valid)`, no head; not in Stage 0 gate) |
| SIGReg (if variant used) | `atomzero.jepa.sigreg`: 256 deterministic directions (seed 0), 17 knots, `t_max = 3.0`, frozen `beta = 0.1`; `sigreg_only` uses `h_t` at the same valid transition positions |
| Steps / tokens | seq 512, batch 16, grad_accum 4 -> **32,768 tokens/step**; **1526 steps = 50,003,968 tokens/run** |
| Trunk optimizer | Muon (`--optimizer muon --muon-lr 0.02 --muon-momentum 0.95 --muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`, Nesterov enabled) on 2D hidden matrices; AdamW lr `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1` on embeddings/norms/1D/head; warmup 16, cosine schedule |
| Head optimizer | Separate AdamW: lr base `6e-4`, betas `(0.9, 0.95)`, eps `1e-8`, wd `0.1`, same warmup (16) + cosine schedule as trunk; head params excluded from trunk/Muon optimizer; separate grad clip norm 1.0; group metadata recorded in checkpoint (`jepa_optimizer_groups`) |
| Head initialization | Separate `torch.Generator` seeded with `seed + 1,000,003`; Linear weights normal(0, 0.02), biases 0, LayerNorm affine 1/0; global torch RNG preserved so trunk initialization is bit-identical across arms for the same seed |
| Data order | Same `ChunkSampler` seed per seed across arms; `torch.manual_seed(seed)` trunk init; no extra global RNG consumption in JEPA paths; data-order hash and sampler state verified against deterministic replay |
| Logging / saving | log every 20 steps, val_every 0, save_every 1526 (final-only checkpoint), causal SDPA, no gradient checkpointing; ASCII-safe JSON logs |
| Seeds | **20261251, 20261252, 20261253** (3 paired fresh seeds) |
| Arms x seeds | `base`, `latent_dyn`, `latent_perm` x 3 seeds = **9 runs**, one attempt each; no reruns after scoring |

## 3. Arms (exact differences)

| Arm | Trainer `--jepa-mode` | Variant | Objective | Trunk params | Head params | Total |
|---|---|---|---:|---:|---:|---:|
| `base` | `none` | base | CE only (default-off; bit-identical baseline behavior/logs/checkpoint) | 13,791,401 | 0 | 13,791,401 |
| `latent_dyn` (**PRIMARY**) | `nextlat` | `latent_dyn` | `CE + 1.0 * L_latent` (stop-grad next hidden) | 13,791,401 | 121,920 | 13,913,321 |
| `latent_perm` (control) | `perm` | `latent_perm` | `CE + 1.0 * L_latent` with target row `(b+1)%B` | 13,791,401 | 121,920 | 13,913,321 |

`--jepa-mode none` consumes no head/optimizer/RNG and produces baseline-key-
exact payload/logs; `--jepa-weight` guard allows exactly `{0.25, 0.5, 1.0}`
(Stage 0 freezes 1.0, no grid), `--jepa-sigreg-weight` guard allows exactly
`0.1`, and forbidden flag combinations fail closed before data/model creation.

## 4. Fresh slices, corpus and overlap checks

Training uses only the first 1 GB shard of `byjameson/atom-zero-corpus-v6`
`tokens.bin`: tokens `[0, 500,000,000)`, 1,000,000,000 bytes, SHA-256
`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e` (full file
12,000,007,500 bytes / 6,000,003,750 tokens, SHA-256
`76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`). Tokenizer
`chat_en_bpe8k.json` SHA-256
`158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.

The frozen manifest was regenerated from the public pinned corpus manifest
(SHA-256 `f22bae909a42265b74abca7b7b556904bb90dbfd0df1079ce733fb9e218881ce`)
and live HTTP Range fetches on 2026-12-29; all seven slice SHA-256 values match
the design preview exactly, all uint16 ids are in `[0, 8192)`, and integer
range checks prove zero overlap with training tokens `[0, 500,000,000)`, E0,
each other, and source blocks (sum 6,000,003,750 tokens). The frozen manifest
file SHA-256 is
`54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`.
Because the manifest embeds a `created_utc` timestamp, a regenerated copy is
semantically equivalent but not byte-identical (different file SHA-256); only
the frozen manifest bytes above are authoritative and pinned, and Stage 0
does not regenerate or rewrite them. The slice builder resolves the ignored
tokenizer from the main repo via git common dir (or explicit `--tokenizer
PATH`), and `--verify-only [--verify-live]` accepts `--tokenizer`. Slice
protocol: 64 non-overlapping windows of 513 tokens = 32,832 tokens / 65,664
bytes; x=ids[:-1], y=ids[1:], token-mean CE/bpb.

| Slice | Role | Domain | Token start | Token end (excl) | Byte range (inclusive) | SHA-256 |
|---|---|---|---:|---:|---|---|
| `dev_fineweb` | stage0_local_pilot_only | fineweb_edu | 1,000,000,000 | 1,000,032,832 | 2,000,000,000-2,000,065,663 | `5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18` |
| `fresh_code` | stage1_fresh_domain_suite | code | 4,445,402,910 | 4,445,435,742 | 8,890,805,820-8,890,871,483 | `8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd` |
| `fresh_fineweb_far` | stage1_fresh_domain_suite | fineweb_edu | 2,000,000,000 | 2,000,032,832 | 4,000,000,000-4,000,065,663 | `5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5` |
| `fresh_math` | stage1_fresh_domain_suite | math | 5,185,404,244 | 5,185,437,076 | 10,370,808,488-10,370,874,151 | `43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d` |
| `fresh_smoltalk` | stage1_fresh_domain_suite | smoltalk | 5,484,863,513 | 5,484,896,345 | 10,969,727,026-10,969,792,689 | `49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398` |
| `fresh_ultrachat` | stage1_fresh_domain_suite | ultrachat | 5,854,864,123 | 5,854,896,955 | 11,709,728,246-11,709,793,909 | `b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a` |
| `fresh_wikitext` | stage1_fresh_domain_suite | wikitext | 3,857,655,081 | 3,857,687,913 | 7,715,310,162-7,715,375,825 | `56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941` |

- **Stage 0 uses ONLY `dev_fineweb` (D0)**; the six Stage 1 fresh-domain
  slices are NOT opened/scored in Stage 0 (asserted fail-closed by schema,
  runner, eval and aggregate). D0 is dev-only and not used in Stage 1 gates.
- **E0 co-metric:** standard `research/eval_pretrain.py --windows 64 --seq 512`
  on the last 64 windows of shard 1 (identical windows to the confirmed
  modern/muon packages); reported alongside D0, not tuned post hoc.
- **Local shard at freeze:** `data/corpus_v6_shard_1gb.bin` is absent on the
  build machine. This does not block manifest freeze; the runner downloads it
  once by HTTP Range (`Range: bytes=0-999999999`, 1,000,000,000 bytes) from
  `https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin`
  and verifies the pinned SHA-256 before any training. Present-but-mismatched
  local shard/slice files fail closed.
- **Consumed-evidence separations:** no `skills_v24` files, no E1-E14 splits,
  no seeds 0-69, no seeds 20261221-20261237; retired R7-R18 mechanisms are not
  repeated. Reserve Stage 1 seeds 20261261-20261263 are untouched.

## 5. Seed freshness scan receipt

- Required Stage 0 seeds: `20261251, 20261252, 20261253`.
- Reserved Stage 1 seeds (scanned too): `20261261, 20261262, 20261263`.
- Forbidden consumed seed ranges: `0-69` and `20261221-20261237`.
- Method (`research/jepa_round19_stage0_runner.py --preflight-only`, fail
  closed): tracked + untracked text scan of the main repo and all git
  worktrees, top-level temp text files, and `git log --all -G` history scan;
  the runner-owned artifacts tree (`<workspace>/<artifacts_root>`) is
  explicitly excluded from the file scan and ignored by git
  (`.gitignore` `artifacts/`), while seed-bearing files outside it (including
  tracked/untracked files and other worktrees) still fail closed. An existing
  valid `seed_scan.json` artifact is strict-loaded, validated, and reused
  byte-for-byte across restarts (invalid/tampered existing artifacts or a
  fresh forbidden hit fail closed; `run.json` seed-scan hash linkage is
  re-verified on SKIP). Design/prereg/config/tests of this Round19 branch are
  allowlisted because they declare the seeds by design.
- Result at pre-launch fix preflight (pre-commit, worktree
  `jepa_round19_fix_wt`): `ok = true`, **0 forbidden hits**, 500 allowlisted
  hits, **65 worktrees** scanned (main repo included and this worktree
  included), temp top-level scanned, git history checked (only allowlisted
  Round19 paths matched); config/source pins/manifest/tokenizer/CLI
  help/param audit all passed. Preflight receipt is under
  `%TEMP%/opencode/jepa_round19_fix_tmp`; the runner re-runs the scan
  fail-closed before training and refuses to launch on any forbidden hit.
  A non-preflight scratch `main()` run under the same temp dir wrote
  `status.json`/`seed_scan.json` and passed preflight to the corpus stage
  (stopped before download/training; no GPU training launched).

## 6. Metrics and mechanism probes (T4)

- **Primary metric:** D0 token-mean NLL (`eval_lm_jepa.py`, 64 windows, seq
  512, strict trunk-only load) and bpb; E0 co-metric identical protocol.
- **T4 probe:** fixed first 8 E0 windows on final checkpoints. Computes
  `atomzero.jepa.collapse_metrics` for predicted and target latents
  (`effective_rank`, `energy_fraction`, `mean_cosine`), SmoothL1 prediction
  error vs copy baseline `L_copy = SmoothL1(h_t, h_{t+1})` on valid
  transitions, `prediction_gain = 1 - L_latent / L_copy`, per-dim MSE/cosine,
  per-position errors and greedy latent-rollout acceptance (lengths 1-8;
  non-gating). Base arm skips probes (`skipped_no_jepa_head`).
- **Non-gating diagnostics:** paired seed deltas/95% t-CIs, throughput, wall
  seconds, peak memory, train-loss curves, latent/SIGReg loss components.

## 7. Stage 0 gate (frozen; all fail-closed)

**Boundary semantics:** `<=`/`>=` threshold comparisons apply `+1e-12`
tolerance in the pass direction (`delta_D0 <= -0.005 + 1e-12`;
`effective_rank >= 3.0 - 1e-12`; `energy_fraction >= 0.05 - 1e-12`;
`prediction_gain >= 0.10 - 1e-12`); strict per-seed `< 0` and base NLL
`< 6.0` remain strict.

- **S0-G0 integrity:** 9/9 runs complete 1526 steps / 50,003,968 tokens,
  finite losses; exact frozen configs/CLI flags/model configs/params
  (trunk 13,791,401; head 121,920 for latent arms, 0 for base; totals
  13,913,321 / 13,791,401); final trunk hash matches checkpoint/eval;
  per-seed initial trunk hash equality across arms; per-seed data-order
  equality (order hash + sampler state + replay); E0/probe window hashes
  identical across arms; D0 slice SHA-256 pinned match; manifest no-overlap
  checks; no fresh Stage 1 slice scored; no forbidden seeds; seed scan ok;
  checkpoint files SHA match; no missing/extra/duplicate/tampered artifacts.
- **S0-G1 mechanics/health (primary `latent_dyn`, all 3 seeds):**
  head params == 121,920; trunk == 13,791,401; T4 probe on the fixed first 8
  E0 windows: predicted AND target latents `effective_rank >= 3.0` and
  `energy_fraction >= 0.05`; prediction gain (`prediction_gain`) >= 0.10;
  CE finite; `base` final D0 NLL `< 6.0` nats (all base seeds).
- **Pre-launch audit erratum (2026-12-29):** the design proposal Section 5.6
  informally says "on D0" for S0-G1 mechanics; the frozen implementation
  and this prereg use the T4 mechanism probe on the fixed first 8 E0
  windows (`probe_source = fixed_first_8_e0_windows`). D0 remains the
  spoken-LM NLL co-metric and S0-G2 signal slice. This wording clarification
  was made before any Stage 0 pilot run; thresholds and data are unchanged.
- **S0-G2 directional signal:** paired mean over 3 seeds
  `delta_D0 = NLL_latent_dyn(D0) - NLL_base(D0) <= -0.005` nats; at least 2/3
  per-seed deltas `< 0`; mean `latent_dyn` D0 NLL `<` mean `latent_perm` D0
  NLL with at least 2/3 paired deltas `(latent_dyn - latent_perm) < 0`.
- **Verdicts:** any config/manifest/artifact/G0 integrity failure ->
  **NO-DATA** (fail closed, exit 1). Otherwise **PASS** iff S0-G1 and S0-G2
  all true; else **NO-GO** (valid integrity, exit 0). On NO-GO, record exact
  paired deltas/health/blocker and do NOT spend Lium money; next action is a
  new preregistered hypothesis, not tuning on consumed evidence.

## 8. No-tuning policy (no-tuning)

Frozen before launch: seeds, arms, model, recipe, `lambda_latent = 1.0`,
`beta = 0.1`, thresholds, boundary tolerance, D0 slice, eval protocol, probe
batch and gate rules. No lambda grid, width/optimizer tuning, seed dropping,
reruns after scoring, extra seeds, or frozen-eval tuning in Stage 0. The six
Stage 1 fresh slices are not used in Stage 0. Any optional later diagnostic
must be separately documented before Stage 1 freeze and cannot alter Stage 1
eval data or Stage 0 gates. Any technical interruption uses identical flags
only; the runner skips complete valid artifacts and refuses invalid/tampered
ones.

## 9. Consumed-evidence mapping

| Consumed item | Values | Status |
|---|---|---|
| Applied JEPA splits E1-E14 + legacy Round5 eval | split seeds 20261225-20261237, versions `skills_v24_applied_*eval_v1`, legacy seed 17 | Consumed; never reused |
| JEPA skill-harness model seeds | 0-69 (R12-R16 and R1-R18) | Consumed; never reused |
| 63M architecture seeds | 20261226, 20261227-20261229, architecture screen 20261221-20261237 | Consumed for those comparisons; not reused |
| Retired mechanisms | same-step dense teacher MSE, R15 OLR, R16 soft-outcome top-k, R17 EMA, R18 FSV teacher, looped transformer, TTT residual primary, dense retrieval JEPA reranker | Do not repeat |
| Frozen E0 | standard `eval_pretrain.py --windows 64` shard 1 tail | Standard held-out validation, paired fresh seeds, co-metric only, not tuned |

## 10. Budget, time estimate, launch command and artifacts

- **Budget:** local RTX 3050 6GB only, $0, no Lium/pod code, no TTL needed.
  Design probe ~25.7k tok/s -> ~33 min/run -> ~5-6.5 h sequential for 9 runs.
  Build smoke (Section 11) measured 31,627 tok/s on step 2 (steady interval)
  and 2,569 MiB peak memory for P15 `latent_dyn`; overall wall includes process
  startup. Checkpoint size actual ~124.5 MB/run (full baseline optimizer +
  head state, final-only save), so 9 checkpoints ~1.1 GB; plan ~1.5 GB disk
  for artifacts. Design estimate 20-50 MB was low; final-only saving keeps
  disk bounded.
- **Launch command (ONLY after audit; do not launch automatically here):**
  ```
  cd C:\Users\biris\AppData\Local\Temp\opencode\jepa_round19_wt
  python research/jepa_round19_stage0_runner.py --preflight-only
  python research/jepa_round19_stage0_runner.py
  python research/jepa_round19_stage0_aggregate.py --artifacts artifacts/jepa_round19_stage0 --config research/jepa_round19_stage0_config.json --out artifacts/jepa_round19_stage0/summary.json
  ```
  The runner is sequential on the local GPU; it downloads and SHA-verifies the
  1 GB training shard if absent, fetches/verifies D0, runs 9 runs, writes
  per-run `run.json`/`eval.json`, and writes `status.json`, `runner.log`,
  `seed_scan.json`, `corpus_meta.json`, `preflight.json`, `slices/dev_fineweb.bin`,
  and `summary.json` (aggregate). Logs are ASCII-safe.
- **Artifact outputs:** as above under `artifacts/jepa_round19_stage0/`.

## 11. Build verification (not gate evidence, no results)

- CPU contract tests: `tests/test_jepa_lm.py` and
  `tests/test_jepa_newdirection_contracts.py` plus existing relevant tests
  were run locally; exact counts/timings are recorded in the commit report.
  They cover exact param counts (13,791,401 / 121,920 / 13,913,321;
  63,027,047 / 483,456 / 63,510,503), EOS/final-position mask, stop-gradient,
  perm pairing, SIGReg semantics, default-off bit-exact baseline, trunk-init
  and data-order equality, slice manifest SHAs/ranges/tamper, slice builder
  fail-closed freeze, seed scan forbidden/allowlist, runner commands and
  resume/skip validation, eval CPU E0 equivalence/probes/slice macro/tamper,
  aggregate PASS/NO-GO/boundaries/+1e-12 semantics/tamper/missing/extra/dup.
- RTX 3050 tiny smoke: actual trainer CLI P15 `--jepa-mode nextlat` 2 optimizer
  steps (batch 16, grad_accum 4, seq 512 = 65,536 tokens, random tokens,
  non-pilot seed) completed forward/backward/save/load and
  `eval_lm_jepa.py --device cuda --slices dev_fineweb` (D0 slice + E0 64 windows + T4 probes)
  with rc 0, e0 loss finite, probe rank/energy finite, rollout n_starts=128.
  This is a build smoke only, not gate evidence.
- **Known design clarifications/deviations:** (1) `sigreg_only` applies SIGReg
  to the flattened hidden state `h_t` at the same valid transition positions
  (`t<T-1`, current/next non-EOS); (2) `latent_perm` keeps row-b valid mask
  while shifting target row `(b+1)%B`; (3) head init uses separate generator
  seed `seed + 1,000,003`, normal(0,0.02)/zero bias/LayerNorm affine; (4)
  head AdamW base lr 6e-4 same warmup/cosine shape, separate grad clip 1.0;
  (5) trainer adds `--device {auto,cuda,cpu}` (default auto identical CUDA
  requirement) for CPU contract tests; (6) baseline `ChunkSampler.load`
  re-permutes on resume, so mid-run resume is unsupported: the runner
  enforces deterministic data-order replay and final-only checkpoints
  (`save_every=1526`), and `classify_existing_run` fails closed on any
  partial checkpoint (as well as ambiguous/tampered artifacts) rather than
  silently restarting/tuning; (7) eval supports all slices by default but Stage 0
  runner passes `--slices dev_fineweb` only (fresh six untouched); (8) runner
  preflight pins runtime files in config plus schema/runner/aggregate in this
  prereg table (schema itself holds config SHA pins; circular self-pin avoided).

## 12. Frozen file pins

| Path | SHA-256 |
|---|---|
| `docs/JEPA_ROUND19_LM_JEPA_DESIGN_PROPOSAL.md` | `125728672a88da7482e1e2969c73258677d28512529f976086c53eea14771759` |
| `research/jepa_newdirection_slices_preview.json` | `92112667606f46f52c0b5bcb91cf0da3e27ec1b9964ac7e954008aca079e7867` |
| `research/jepa_newdirection_slices_manifest.json` | `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963` |
| `research/jepa_round19_stage0_config.json` | `a418e3562fcd92595b3f6cf29fcee9f76f25cefa7345f5e93347a765b608c1a1` |
| `src/atomzero/jepa_lm.py` | `171b45380fdfc67c8ce66d81df6d44f10369a39d55ce1bef2f5f1b3f713ac285` |
| `src/atomzero/jepa.py` | `1fa95e9f64d4a69199499ab18d03f0ee83fba039b7e309b646382a9a44c76cbf` |
| `src/atomzero/transformer.py` | `b4b53eb993d5880dd5a01d9d9ea7c7fc85967e376efba34c3acc95c258b59345` |
| `src/atomzero/muon.py` | `870413e88f01d0b56812dadc4260c61da45b4a8834ec3b048505454c57fad5ca` |
| `src/atomzero/gated_deltanet.py` | `3719c6d01266c2f5f5d0ed7816f1d33f98942ba969b17f95fa8e322fc90abefb` |
| `src/atomzero/ttt_memory.py` | `dafa13a5c123826ec5cffb0ed91a5345e3b27c74443e0bbc045df713c9d1a73a` |
| `research/train_dense_lm.py` | `803959dec3c2ac808c3540241779fa57ea06488d1f9a7688014a9b1e3b393ff2` |
| `research/eval_pretrain.py` | `ca1b33a25c1196a57a6c7fb20e0423e99db2ce83f93abcac003587ea248056d7` |
| `research/eval_lm_jepa.py` | `53f0347c1339193d6c0579f87be8d6ecb3737941cbc60b005708747e681ea077` |
| `research/adapter_runtime.py` | `a7cbf29643b146d09aed9cdb1c321be38185286b96037711f2189ac66862368c` |
| `research/build_jepa_lm_slices.py` | `7037c8cc2152431cf926a9f5c9dc3935d676f2f90c5849b5721eef9fb0ff75fb` |
| `research/jepa_round19_stage0_schema.py` | `e81f6c283a592deffb52a862bd603f9ddc3a1690c8c3bbcf3601ff25bdddc27d` |
| `research/jepa_round19_stage0_runner.py` | `96cf2ea99e83a703e5ef561cf6413b9d4f74afa3f40b190b5cb9b082948ce720` |
| `research/jepa_round19_stage0_aggregate.py` | `747419cf6789390e7517491339536502aa99231930cad0107ed3a47dcab5d997` |
| `tests/test_jepa_lm.py` | `02bf46563b74c6cbec66fa97bd2762f962ac1f82ce95f739ba18aee2086da3a3` |
| `tests/test_jepa_newdirection_contracts.py` | `33e48a90212f2d2ba732f0aeb5c0e9cf22e2eb052baa5637a57169a50f49cb8d` |

Tokenizer file pin (not tracked in this worktree; verified from main data
directory at freeze): `data/chat_en_bpe8k.json` = `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.

## 13. Status

**FROZEN PENDING AUDIT/LAUNCH -- NOT RUN -- NO RESULT CLAIMED.** After audit,
launch via Section 10; any result must be written separately
(`docs/JEPA_ROUND19_STAGE0_RESULT.md`) with exact hashes/counts and failed runs
retained. Stage 1 (63M confirmation) requires a new frozen prereg after a
Stage 0 PASS and is out of scope here.
