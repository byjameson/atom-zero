# JEPA Round20 Stage 0 Result -- Local BlockLatent-JEPA Pilot (NO-GO)

**Verdict: `NO-GO`** (`integrity_ok = true`, `gate_pass = false`, 9/9 runs valid).

This result was produced by the frozen Round20 Stage 0 local RTX 3050 pilot
(`jepa_round20_stage0_v1`). The runner completed all 9 runs at
`2026-12-29T20:12:55Z`; the 9-run aggregation completed at
`2026-12-29T20:13:17Z` with exit code `0`. All integrity checks (`S0-G0`)
passed; the pre-registered mechanics/health gate (`S0-G1`) failed on
`prediction_gain_ge_0.10`, and the directional signal gate (`S0-G2`) failed
all four conditions. Per the frozen no-tuning policy, no extra seeds, no
rerun, no tuning, and no Stage 1 launch follow from this result.

> No capability, release, ASI/RSI or Terminal-Bench claim is made. Stage 0 is
> a local screen only.

## 1. Run provenance

- Harness/round: `jepa_round20_stage0` / `jepa_round20_stage0_v1`
- Name: `jepa_round20_stage0_p15_local_20261229`
- Branch/worktree at run: `research/jepa-round20-blocklatent` @
  `a3d9dd280a4c10fc59c8e79b24f45f6793f744d5` (actual git HEAD at run; package
  freeze `58c348873b26d714d279703f54b258157500beaf`; base mainline
  `9d6b2fde6b755a630f082eeaea6748fef6977f05`). Worktree:
  `C:\Users\biris\AppData\Local\Temp\opencode\jepa_blocklatent_wt`.
- Runner/aggregate logs: runner start `2026-12-29T16:48:30Z`; first training
  start `16:52:05Z`; all 9 runs complete `20:12:55Z`; aggregate completed
  `20:13:17Z` (exit code `0`).
- Model: P15 Modern+Muon, 6 layers / dim 384 / 6 heads / ff 1024, vocab 8192,
  seq 512; trunk params `13,791,401`
- Arms: `base` (13,791,401 trainable, 0 head, 0 EMA), `block_dyn` (PRIMARY)
  and `block_perm` (permuted-block-target control): 13,845,289 total
  trainable = 13,791,401 trunk + 53,888 trainable head (24,768 projector +
  29,120 predictor), plus 24,768 frozen EMA projector; 78,656 extra incl.
  frozen (+0.5703% of trunk; head +0.3907%)
- Objective: `CE + 1.0 * L_block + 0.1 * SIGReg(z_pred_valid)` on 15
  next-block pairs/window (32-token blocks, seq 512 => 16 blocks); EMA decay
  0.996; SmoothL1 beta 1.0; `block_perm` uses the same head/mask/loss with
  target block row `(b+1)%B`
- Seeds: `20261301`, `20261302`, `20261303`
- Runs: 9/9 valid, 1526 steps / 50,003,968 tokens each
- Corpus: `byjameson/atom-zero-corpus-v6` shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
  tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
- Fresh eval slice: `dev_fineweb_r20`, 64 windows x 512 tokens (32,768 tokens
  / 65,664 bytes), FineWeb-Edu token range `[1500000000, 1500032832)`,
  SHA-256 `b05dfc9985e1b45e54226db3c0b346ccddbf953c4872f700be940f561c66f2fc`
- Frozen config `research/jepa_round20_stage0_config.json`: SHA-256
  (raw/LF) `af94c9bc5c7e6bffebb565e40836dad18da99a9ac82a948e692ab0148b1ffb34`;
  canonical JSON SHA-256
  `9ad5e01f3ab2826eb679e208d1b60aceefd730ea3450a666b951325a522f5411`
- Frozen prereg `docs/JEPA_ROUND20_STAGE0_PREREG.md`: SHA-256
  `590badbb826b036535ab05756be8e3db02c7a3aa688e1ca6716e7055df5e3759`
- Design proposal `docs/JEPA_ROUND20_BLOCKLATENT_DESIGN_PROPOSAL.md`:
  SHA-256 `2ba8ccd1d2adc6018160f85475b77cc526e690e679b2d523dadb48fc3a2379d0`
- Frozen R20 slice manifest `research/jepa_round20_slices_manifest.json`:
  SHA-256 `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce`
  (R19 reference manifest
  `research/jepa_newdirection_slices_manifest.json` SHA-256
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`,
  read-only; no R19 slice scored)
- Seed-scan `seed_scan.json`: SHA-256
  `e2cbc2f961ca77e4e13479d18df1b4b4422519cf21dbbb0ce9b28d0eba6eaf99`
  (`ok = true`, 0 forbidden hits, 103 allowlisted hits, 74 roots scanned)
- Aggregate summary: `artifacts/jepa_round20_stage0/summary.json`, 56,309
  bytes, SHA-256
  `311b35615c32eb7c605f76be192067b7c864b5400abb5a7d53f2a000c2526b98`
  (archived copy in `jepa20_artifacts/summary.json`)

Command (run by the background pipeline from the R20 worktree; rc = 0):

```text
python research/jepa_round20_stage0_aggregate.py \
  --artifacts artifacts/jepa_round20_stage0 \
  --config research/jepa_round20_stage0_config.json \
  --out artifacts/jepa_round20_stage0/summary.json
# rc = 0
```

Independent read-only validation of the summary/status/run/eval/checkpoint
artifacts passed 185/185 checks (strict JSON parsing with duplicate-key and
non-finite rejection; exact 9-run set; status `completed`; config/SHA pins;
initial trunk-hash and data-order equality across arms per seed; checkpoint,
train-log and eval SHA matches; slice SHA/loss matches). Log and
script are archived under `jepa20_result_meta/`.

CPU contract tests: `python -B -m pytest -q tests/test_jepa_block.py` passed
13/13. The frozen Round19 regression run (`tests/test_jepa_lm.py` +
`tests/test_jepa_newdirection_contracts.py`) returned 32 passed / 4 failed;
the 4 failures are frozen R19 seed-scan/fixture tests whose scratch scan
context reported 2 forbidden hits after later-round workspace/environment
drift (frozen R19 package untouched; none of the failures involve the R20
aggregate or artifacts). The R20 prereg freeze record reported 49 passed at
freeze time.

## 2. Frozen gates

| Gate | Result | Failed conditions |
|---|---|---|
| `S0-G0` integrity | **PASS** | none |
| `S0-G1` mechanics/health | **FAIL** | `prediction_gain_ge_0.10` |
| `S0-G2` directional signal | **FAIL** | `mean_delta_fresh_le_minus_0.005`, `per_seed_deltas_fresh_negative_ge_2`, `mean_block_dyn_lt_mean_block_perm`, `primary_vs_perm_paired_negative_ge_2` |
| Overall | **NO-GO** | `gate_pass = false` |

Full condition outcomes from `summary.json`:

- `S0-G0` (19/19 true): `all_9_runs_valid`, `all_configs_exact`,
  `all_losses_finite`, `all_params_exact`, `checkpoint_hashes_valid`,
  `complete_1526_steps_50003968_tokens`, `config_valid`,
  `e0_windows_identical_across_arms`, `fresh_slice_sha_match`,
  `manifest_no_overlap_checks`, `manifest_sha_pin_match`,
  `no_forbidden_seeds`, `no_reserved_slice_scoring`,
  `per_seed_data_order_equal`, `per_seed_initial_trunk_hash_equal`,
  `probe_windows_identical_across_arms`, `seed_scan_valid`,
  `slice_manifest_valid`, `trunk_hashes_valid`.
- `S0-G1` (17/18 true; failed: `prediction_gain_ge_0.10`): true conditions
  are `base_final_fresh_nll_lt_6.0`, `ce_finite`,
  `hidden_energy_fraction_fresh_ge_0.85`,
  `hidden_energy_fraction_probe_ge_0.85`, `hidden_rank_preservation_fresh`,
  `hidden_rank_preservation_probe`, `pred_effective_rank_ge_5`,
  `pred_energy_fraction_ge_0.05`, `pred_mean_cosine_le_0.95`,
  `primary_ema_projector_params_exact`,
  `primary_extra_params_incl_frozen_exact`, `primary_head_params_exact`,
  `primary_total_trainable_params_exact`, `primary_trunk_params_exact`,
  `target_effective_rank_ge_5`, `target_energy_fraction_ge_0.05`,
  `target_mean_cosine_le_0.95`.
- `S0-G2` (0/4 true; all failed): `mean_delta_fresh_le_minus_0.005`,
  `per_seed_deltas_fresh_negative_ge_2`,
  `mean_block_dyn_lt_mean_block_perm`,
  `primary_vs_perm_paired_negative_ge_2`.
- `no_data_reasons = []`; `no_go_reasons = ["S0-G1 false:
  prediction_gain_ge_0.10", "S0-G2 false:
  mean_delta_fresh_le_minus_0.005", "S0-G2 false:
  per_seed_deltas_fresh_negative_ge_2", "S0-G2 false:
  mean_block_dyn_lt_mean_block_perm", "S0-G2 false:
  primary_vs_perm_paired_negative_ge_2"]`.

`S0-G0` verified all 9 runs complete at 1526 steps / 50,003,968 tokens, finite
losses, exact frozen configs/flags/model configs and parameter counts,
per-seed initial trunk-hash equality across arms, per-seed data-order
equality (order hash + sampler state), E0/probe window hashes, fresh-slice
SHA-256 pin match, manifest no-overlap checks and no reserved R19 slice
scored, runtime seed-scan validity with 0 forbidden hits, checkpoint SHA-256
matches, and no missing/extra/duplicate/tampered artifacts.

## 3. Directional result (`S0-G2`, `dev_fineweb_r20`)

Fresh-slice NLL (nats, 64 windows / 32,768 tokens):

| Seed | base | block_dyn | block_perm | dyn - base | dyn - perm |
|---:|---:|---:|---:|---:|---:|
| 20261301 | 3.517933 | 3.531021 | 3.509585 | **+0.013088** | +0.021436 |
| 20261302 | 3.512028 | 3.525751 | 3.517047 | **+0.013723** | +0.008704 |
| 20261303 | 3.523612 | 3.523437 | 3.513360 | **-0.000176** | +0.010077 |
| **Mean** | **3.517858** | **3.526736** | **3.513331** | **+0.008878** | **+0.013406** |

- Primary paired mean delta (`block_dyn - base`): **+0.008878 nats**;
  frozen pass threshold was `<= -0.005` nats. **FAIL**.
- Negative per-seed deltas vs base: **1/3** (`20261303` only; required >= 2/3).
  **FAIL**.
- Mean `block_dyn` fresh NLL < mean `block_perm` fresh NLL:
  `3.526736 < 3.513331` is false. **FAIL**.
- Paired deltas vs perm negative: **0/3** (mean `+0.013405665` nats; required
  >= 2/3). **FAIL**.
- Paired effect size `dz = +1.1314` (positive means `block_dyn` is worse
  than base); `sd_delta_fresh = 0.007848`.
- Note: `block_perm` (mean 3.513331) was also lower than `base` (mean
  3.517858) on the fresh slice, while `block_dyn` was worse than both.

E0 co-metric (`eval_pretrain.py --windows 64`, standard shard-1 tail; not
used for directional gating):

| Seed | base | block_dyn | block_perm |
|---:|---:|---:|---:|
| 20261301 | 3.634937 | 3.652177 | 3.634625 |
| 20261302 | 3.639654 | 3.648904 | 3.639428 |
| 20261303 | 3.649094 | 3.657970 | 3.641406 |
| **Mean** | **3.641228** | **3.653017** | **3.638487** |

Final train loss per seed (base / block_dyn / block_perm):
`3.5359 / 3.6507 / 3.5582` (20261301),
`3.5245 / 3.6339 / 3.5537` (20261302),
`3.5802 / 3.7084 / 3.5962` (20261303).

## 4. Mechanics/health and hidden-rank diagnostics (`S0-G1`)

### 4.1 Primary `block_dyn` block-probe health (fixed first-8 E0 windows)

| Seed | block loss | copy loss | prediction gain | pred rank | pred energy | pred cos | target rank | target energy | target cos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261301 | 0.103898 | 0.109073 | 0.047445 | 6.141695 | 0.431529 | 0.568146 | 8.506094 | 0.504060 | 0.491437 |
| 20261302 | 0.073496 | 0.085369 | 0.139082 | 6.024929 | 0.343567 | 0.653270 | 8.271961 | 0.388369 | 0.608404 |
| 20261303 | 0.098786 | 0.112459 | 0.121586 | 6.127175 | 0.429869 | 0.565602 | 8.502758 | 0.496312 | 0.500172 |
| **Mean** | **0.092060** | **0.102300** | **0.102704** | **6.097933** | **0.401655** | **0.595673** | **8.426938** | **0.462914** | **0.533338** |

- Valid pairs per seed: 114 (probe batch first 8 E0 windows).
- Block latent health passed for both predicted and target latents on all 3
  seeds: predicted rank 6.02-6.14 (>= 5.0), energy 0.344-0.432 (>= 0.05),
  cosine 0.566-0.653 (<= 0.95); target rank 8.27-8.51, energy 0.388-0.504,
  cosine 0.491-0.608.
- `prediction_gain_ge_0.10` requires all 3 primary seeds >= 0.10; seed
  `20261301` gained **0.047445**, so the condition **FAILED** even though
  seeds 20261302 (0.139082) and 20261303 (0.121586) passed and the 3-seed
  mean was 0.102704.

Non-gating fresh-slice block probe diagnostics (`dev_fineweb_r20`, 903 valid
pairs per seed):

| Seed | block loss | copy loss | gain | pred rank | pred energy | pred cos | target rank | target energy | target cos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261301 | 0.087281 | 0.093116 | 0.062663 | 10.197908 | 0.521019 | 0.479346 | 13.986652 | 0.582258 | 0.417472 |
| 20261302 | 0.081074 | 0.085775 | 0.054802 | 10.026939 | 0.492535 | 0.507217 | 13.501263 | 0.551080 | 0.448505 |
| 20261303 | 0.109534 | 0.119099 | 0.080305 | 10.491885 | 0.629138 | 0.369675 | 14.336304 | 0.697460 | 0.302152 |
| **Mean** | **0.092630** | **0.099330** | **0.065923** | **10.238911** | **0.547564** | **0.452079** | **13.941406** | **0.610266** | **0.389376** |

Fresh-slice block latents had higher effective rank than the fixed probe and
passed the same rank/energy/cosine thresholds descriptively, but fresh-slice
block prediction gain was below 0.10 on all 3 seeds
(0.062663 / 0.054802 / 0.080305; non-gating diagnostic).

### 4.2 Trunk hidden-rank preservation (all arms)

| Seed | base fresh rank | primary fresh rank | fresh ratio | primary fresh energy | base probe rank | primary probe rank | probe ratio | primary probe energy |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261301 | 179.043152 | 177.299042 | 0.990259 | 0.933464 | 161.374969 | 158.979034 | 0.985153 | 0.917702 |
| 20261302 | 178.426620 | 178.149124 | 0.998445 | 0.931573 | 158.339600 | 158.977295 | 1.004027 | 0.915013 |
| 20261303 | 180.103302 | 179.504257 | 0.996674 | 0.937088 | 160.187118 | 158.039612 | 0.986594 | 0.921403 |
| **Mean** | **179.191025** | **178.317474** | **0.995126** | **0.934041** | **159.967229** | **158.665314** | **0.991925** | **0.918039** |

- Trunk hidden-rank preservation passed on both fixed first-8 E0 probe and
  fresh slice: all per-seed rank ratios >= 0.75
  (0.9852-1.0040 probe; 0.9903-0.9984 fresh) and primary hidden energy
  fraction >= 0.85 (0.9150-0.9214 probe; 0.9316-0.9371 fresh). Base hidden
  fresh energy fractions were 0.933389 / 0.934666 / 0.934761; base probe
  energy fractions 0.920329 / 0.915713 / 0.917822.
- Base final fresh-slice NLL was 3.517933 / 3.512028 / 3.523612 (all
  < 6.0); CE finite. Parameter counts were exact:
  `base` trunk 13,791,401, head 0, EMA 0, total trainable 13,791,401, extra
  0; `block_dyn`/`block_perm` trunk 13,791,401, head 53,888, EMA 24,768,
  total trainable 13,845,289, extra incl. frozen 78,656.

## 5. Interpretation

The Round19 failure mode -- compression of the final hidden readout -- did
not recur: `block_dyn` preserved trunk final-hidden effective rank on both
the fixed E0 probe (158.0-159.0 vs base 158.3-161.4; ratios 0.985-1.004) and
the fresh slice (177.3-179.5 vs base 178.4-180.1; ratios 0.990-0.998), with
energy fractions >= 0.9316. Block latents were also non-collapsed by the
frozen rank/energy/cosine health definition. However, the fixed-probe
next-block prediction gain was below the frozen 0.10 threshold on seed
`20261301` (0.047445; other seeds 0.139082 / 0.121586; mean 0.102704), and
the fresh-slice non-gating gain was 0.055-0.080 on all seeds.

The directional signal also failed: `block_dyn` degraded fresh-slice NLL
versus `base` on 2/3 seeds (mean `+0.008878` nats vs threshold `<= -0.005`;
negative seeds 1/3 vs required >= 2/3), and lost to the permuted-target
control on all 3 seeds (mean `+0.013406` nats; 0/3 paired negative deltas).
`block_perm` (mean 3.513331) was better than base (3.517858) while
`block_dyn` (3.526736) was worse than both, so the observed extra-head
effect is not evidence for truthful next-block correspondence.

Under the frozen rule this is a valid **NO-GO**, not `NO-DATA`: S0-G0 passed
and both S0-G1 and S0-G2 failed. The pilot does not justify a Stage 1
confirmation run. No tuning, rerun, extra seeds, or confirmation launch were
performed; any future direction must be a separately pre-registered design
rather than a post-hoc adjustment of this result.

## 6. Erratum and checkpoint-runtime parity note

- **Actual run HEAD:** the R20 worktree at run was at
  `a3d9dd280a4c10fc59c8e79b24f45f6793f744d5` (verified `git rev-parse HEAD`;
  parent package freeze `58c348873b26d714d279703f54b258157500beaf`; base
  mainline `9d6b2fde6b755a630f082eeaea6748fef6977f05` per config/prereg and
  git merge-base). The earlier builder-reported HEAD `04658cbd` is not a
  valid git object in this repository; the actual run HEAD is `a3d9dd28`.
  The handoff base label `2fd4152d` also does not resolve in this
  repository; the frozen base is `9d6b2fde`.
- **Runtime/parity:** R20 checkpoints were produced with the R20 worktree
  runtime (`src/atomzero/transformer.py` SHA-256
  `b4b53eb993d5880dd5a01d9d9ea7c7fc85967e376efba34c3acc95c258b59345`,
  pinned by the frozen config; saved checkpoint `config` is a plain `dict`).
  The R20 worktree does not define `_ConfigDict`; the later `_ConfigDict`
  runtime is present on the current mainline/R21 side (current `agent/dev`
  `src/atomzero/transformer.py` includes `class _ConfigDict(dict)`). R20
  checkpoints are not claimed byte-identical to R21 runtime artifacts;
  `_ConfigDict` runtime parity holds under R21's own runtime only, and the
  R20 runtime cannot unpickle R21 `_ConfigDict` checkpoints. All R20
  reported metrics come from the frozen R20 runner/eval/aggregate on the R20
  runtime.

## 7. Retained artifacts and archive receipt

## 7. Retained artifacts and archive receipt

All 9 run directories (run/eval/train logs plus final checkpoints),
`summary.json`, `runner.log`, `status.json`, `preflight.json`,
`seed_scan.json`, `corpus_meta.json` and the frozen
`slices/dev_fineweb_r20.bin` remain under the R20 worktree
`artifacts/jepa_round20_stage0/` (61 files, 1,113,022,251 bytes, 19
subdirectories; 9 checkpoints, 1526 steps / 50,003,968 tokens per run). The
frozen R20 slice manifest remains at
`research/jepa_round20_slices_manifest.json`; the R19 reference manifest was
read-only and no R19 slice was scored.

- Archive mechanism: Hetzner Storage Box SFTP via
  `research/archive_to_storage.py` from the R20 worktree, matching the prior
  JEPA Round19 archive convention (`jepa19_artifacts` /
  `jepa19_result_meta` under `/atomzero-archive/2026-12-29`). No Hugging Face
  results archive exists for JEPA rounds and the repository is local-only;
  the handoff's "Hugging Face" wording is recorded as a naming discrepancy
  -- the actual archive target is Storage Box. No credential is written to
  the repo.
- Remote roots: `/atomzero-archive/2026-12-29/jepa20_artifacts` (61 files,
  1,113,022,251 bytes, 19 dirs; `archive_to_storage.py` returned `ok=true`,
  rc=0) and `/atomzero-archive/2026-12-29/jepa20_result_meta` (final doc,
  receipt JSON, summary/status/config/prereg/design/manifests, logs,
  validation and `archive_manifest.json`).
- Remote verification: recursive SFTP SHA-256 verification of
  `jepa20_artifacts` at `2026-12-29T22:08:37Z` returned `ok=true`,
  files `61/61`, bytes `1,113,022,251/1,113,022,251`, dirs `19/19`,
  missing `[]`, extra `[]`, missing dirs `[]`, extra dirs `[]`, size
  mismatches `[]`, SHA-256 mismatches `[]` (log:
  `%TEMP%\opencode\jepa_r20_finalize_tmp\remote_verify_artifacts_2026-12-29.log`).
- The final `jepa20_result_meta` tree (including this doc and the committed
  receipt JSON) is recursively verified after upload; the final verification
  pass and the `archive_manifest.json` SHA-256 are recorded in
  `docs/STORAGE_2026-12-29.md` and the receipt JSON. Local archive copies
  are kept at
  `%TEMP%\opencode\jepa_r20_finalize_tmp\archive_stage_2026-12-29\jepa20_artifacts`
  and `...\jepa20_result_meta`; archive logs are under
  `%TEMP%\opencode\jepa_r20_finalize_tmp\`.
- No Lium pod or cloud GPU was used or opened for this pilot; local RTX
  3050 only (`$0`).


## 8. Limitations

- Stage 0 local screen only: one 13.8M P15 recipe, 3 paired seeds, 1526
  steps / 50,003,968 tokens per run, one fresh 64-window FineWeb-Edu slice,
  no frozen-eval suite and no capability, release, ASI/RSI or Terminal-Bench
  claim.
- Positive hidden-rank preservation shows the 32-token block objective
  avoided Round19-style readout compression at this scale, but the block
  probe health gate (fixed first-8 E0 windows, 114 valid pairs/seed) failed
  on one seed and the fresh-slice block gain (903 valid pairs/seed) was also
  below 0.10 descriptively; seed-level and slice-level block prediction
  quality at this scale/budget is weak.
- Directional NLL did not improve and lost to both paired controls; with
  only 3 seeds and a 64-window fresh slice the result is a screen decision,
  not a precise effect estimate. No tuning, seed dropping/adding, rerun or
  post-hoc threshold change is permitted on this consumed pilot.
- No GPU pod/cloud resource was used: the pilot ran locally on the RTX
  3050 (`$0`), and no Lium pod was opened, modified or stopped for it.
