# JEPA Round21 Stage 0 Result -- LC-BLJ (Latent-Coupled BlockLatent-JEPA) Pilot (NO-GO)

**Verdict: `NO-GO`** (`integrity_ok = true`, `gate_pass = false`, 12/12 runs valid).

This result was produced by the frozen Round21 Stage 0 LC-BLJ pilot
(`jepa_round21_stage0_v1`). The runner completed all 12 runs at
`2026-12-30T01:34:32Z`; the 12-run aggregation completed locally at
`2026-12-30T08:33:55Z` with exit code `0` (re-run at
`2026-12-30T08:54:56Z`, exit code `0`; numerical content identical). All
integrity checks (`S0-G0`) passed; the pre-registered mechanics/health gate
(`S0-G1`) failed only on `prediction_gain_ge_0.10` (all three primary
`lc_dyn` seeds were below 0.10), and the directional signal gate (`S0-G2`)
failed all six conditions. Per the frozen no-tuning policy, no extra seeds,
no rerun, no tuning, and no Stage 1 launch follow from this result.

> No capability, release, ASI/RSI or Terminal-Bench claim is made. Stage 0 is
> a screen only.

## 1. Run provenance

- Harness/round: `jepa_round21_stage0` / `jepa_round21_stage0_v1`
- Name: `jepa_round21_stage0_p15_local_20261229`
- Branch/worktree: `research/jepa-round21-lc-blj` @
  `4a1b046b4d23e6f8fa384a356a091177aad4c5de` (package freeze / actual pod run
  HEAD; parent/mainline base `45eabec3de042db235f7de4c98590b45db3637d6`).
  Worktree: `C:\Users\biris\AppData\Local\Temp\opencode\jepa_lcblj_wt`.
- Runner log: start `2026-12-30T01:01:16Z`; corpus verified `01:01:37Z`;
  slice verified `01:01:37Z`; first run start `01:01:38Z`; all 12 runs
  complete `01:34:32Z` (runner wall `~33 min 16 s`; each run `~2.4-2.9 min`
  including eval).
- Model: P15 Modern+Muon, 6 layers / dim 384 / 6 heads / ff 1024, vocab 8192,
  seq 512; trunk params `13,791,401`.
- Arms (4) x fresh paired seeds `20270451`, `20270452`, `20270453` (12 runs;
  each run 1526 steps / 50,003,968 tokens):
  - `base`: CE-only P15 Modern+Muon default-off control; `13,791,401`
    trainable, 0 head, 0 decoder, 0 EMA, 0 extra.
  - `blj_only`: same-seed Round20 BLJ replicate (`jepa-mode block_next`,
    `jepa-weight 1.0`, `sigreg 0.1`, block 32, proj 64, pred 64, EMA 0.996),
    no decoder; `13,791,401` trunk + `53,888` trainable head + `24,768`
    frozen EMA projector = `13,845,289` trainable; `78,656` extra incl.
    frozen (+0.570% of trunk).
  - `lc_dyn` (PRIMARY): LC-BLJ = BLJ objective + `0.1 * next-block bag-CE`
    from light decoder `D(pred_{k+1})` through detached tied vocabulary
    projection (`jepa-mode block_dec_next`, `jepa-dec-weight 0.1`);
    `13,791,401` trunk + `78,848` trainable LC head (incl. `24,960`
    decoder) + `24,768` frozen EMA projector = `13,870,249` trainable;
    `103,616` extra incl. frozen (+0.751% of trunk; head +0.572%).
  - `lc_perm`: permuted-correspondence control (`jepa-mode block_dec_perm`),
    same head/params/mask/loss as `lc_dyn`, with next-block EMA target and
    decoder bag targets from batch row `(b+1)%B`; same parameter counts as
    `lc_dyn`.
- Corpus: `byjameson/atom-zero-corpus-v6` shard SHA-256
  `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`
  (1,000,000,000 bytes / 500,000,000 tokens, first 1 GB shard); tokenizer
  `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
- Fresh eval slice: `dev_fineweb_r21`, 64 windows x 512 tokens (32,768 tokens
  / 65,664 bytes), FineWeb-Edu token range `[1750000000, 1750032832)`,
  SHA-256 `c26a8d08b4daf01b203089b9cec9dc505b95f4f7ab857758292d8612d4141741`;
  no reserved R19/R20 slice was scored (`reserved_r19_slices_scored = []`,
  `fresh_domains = {}`, `fresh_macro = null`).
- Frozen config `research/jepa_round21_stage0_config.json`: raw/LF SHA-256
  `b01ed61df2a1fa3d987a7ceb26c0589952e854d3b1d5e7000d3d7f95d1f8c014`;
  canonical JSON SHA-256
  `9e756a373a2458bec0c0047d8fe14a091d2a58b765710e1e38c3257d5f996179`
  (22,617 bytes).
- Frozen prereg `docs/JEPA_ROUND21_LC_BLJ_PREREG.md`: SHA-256
  `f213da82e7871d32f3fa08c8133be6031619e19c27714513fb9d54ef798c7ce5`
  (37,354 bytes).
- Design proposal `docs/JEPA_ROUND21_LC_BLJ_DESIGN_PROPOSAL.md`: SHA-256
  `927d0eb527cf686d6ca7d870fa87a44d9ef0706579506029f80adb36dd3f39c1`
  (52,806 bytes).
- Frozen R21 slice manifest `research/jepa_round21_slices_manifest.json`:
  SHA-256 `407118e1ed26b396b3c6f985e351349c22ddd2e89fa70f0ea22f89772cf21504`
  (8,230 bytes; embeds read-only R19/R20 manifest references: R19
  `research/jepa_newdirection_slices_manifest.json` SHA-256
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`, R20
  `research/jepa_round20_slices_manifest.json` SHA-256
  `8b9f605040081df7e20c59eaa3c614667c36275e08c852864e1569273a2459ce`).
- Source pins: all 24 pinned files in `config.source_pins` match the frozen
  raw-byte SHA-256 pins (and all 35 rows of the prereg pin table match); pod
  preflight reported `source_compile_ok = true`, `source_pins_ok = true`,
  `ok = true`, `problems = []`, `warnings = []`.
- Seed scan `seed_scan.json`: SHA-256
  `49a6326de167e541c42e3df66db9c25dbbe9b294b820b942b6d68ca86f295e68`
  (`ok = true`, 0 forbidden hits, 0 errors, 121 allowlisted hits, 1 worktree
  / 2 roots scanned on the pod workspace `/workspace/jepa_r21`; local frozen
  build preflight reported 0 forbidden hits / 114 allowlisted hits / 78
  worktrees).
- Aggregate summary: `artifacts/jepa_round21_stage0/summary.json`
  (90,059 bytes, SHA-256
  `69c3b348f1b8c3338c8e0ce9c4c6ecd62938c205c4291ea5630ccbd2868daadc`,
  generated `2026-12-30T08:33:55Z`, schema
  `atomzero.jepa_round21.aggregate.v1`; archived copy in
  `jepa21_artifacts/summary.json`).

Aggregate command (local CPU, run against the extracted pod artifacts; rc = 0):

```text
python research/jepa_round21_stage0_aggregate.py \
  --artifacts <pod_results>/artifacts/jepa_round21_stage0 \
  --config research/jepa_round21_stage0_config.json \
  --out artifacts/jepa_round21_stage0/summary.json
# rc = 0 (2026-12-30T08:33:55Z summary of record)
```

An independent read-only validation of the summary/status/run/eval/checkpoint
artifacts passed **376/376 checks** (strict JSON parsing with duplicate-key and
non-finite rejection; exact 12-run set; status `completed`; config/source/
prereg pin hashes; per-seed initial trunk-hash, data-order and sampler-state
equality across all 4 arms; checkpoint, train-log and eval SHA matches; slice
SHA/loss matches; all gate conditions and mean-delta/negative-count/dz math).
Log and script are archived under `jepa21_result_meta/`.

CPU contract tests: `python -B -m pytest -q tests/test_jepa_block_dec.py`
passed **14/14** in 60.99 s (wall 63.34 s, rc 0) in the R21 worktree.

## 2. Frozen gates

| Gate | Result | Failed conditions |
|---|---|---|
| `S0-G0` integrity | **PASS** | none |
| `S0-G1` mechanics/health | **FAIL** | `prediction_gain_ge_0.10` |
| `S0-G2` directional signal | **FAIL** | `mean_delta_fresh_le_minus_0.005`, `per_seed_deltas_fresh_negative_ge_2`, `mean_lc_dyn_lt_mean_lc_perm`, `primary_vs_perm_paired_negative_ge_2`, `mean_lc_dyn_lt_mean_blj_only`, `primary_vs_blj_only_paired_negative_ge_2` |
| Overall | **NO-GO** | `gate_pass = false` |

Full condition outcomes from `summary.json`:

- `S0-G0` (19/19 true): `all_12_runs_valid`, `all_configs_exact`,
  `all_losses_finite`, `all_params_exact`, `checkpoint_hashes_valid`,
  `complete_1526_steps_50003968_tokens`, `config_valid`,
  `e0_windows_identical_across_arms`, `fresh_slice_sha_match`,
  `manifest_no_overlap_checks`, `manifest_sha_pin_match`,
  `no_forbidden_seeds`, `no_reserved_slice_scoring`,
  `per_seed_data_order_equal`, `per_seed_initial_trunk_hash_equal`,
  `probe_windows_identical_across_arms`, `seed_scan_valid`,
  `slice_manifest_valid`, `trunk_hashes_valid`.
- `S0-G1` (20/21 true; failed: `prediction_gain_ge_0.10`): true conditions
  are `base_final_fresh_nll_lt_6.0`, `ce_finite`,
  `decoder_ce_truthful_le_8.0`, `decoder_ce_truthful_lt_permuted`,
  `hidden_energy_fraction_fresh_ge_0.85`,
  `hidden_energy_fraction_probe_ge_0.85`,
  `hidden_rank_preservation_fresh`, `hidden_rank_preservation_probe`,
  `pred_effective_rank_ge_5`, `pred_energy_fraction_ge_0.05`,
  `pred_mean_cosine_le_0.95`, `primary_decoder_params_exact`,
  `primary_ema_projector_params_exact`,
  `primary_extra_params_incl_frozen_exact`, `primary_head_params_exact`,
  `primary_total_trainable_params_exact`, `primary_trunk_params_exact`,
  `target_effective_rank_ge_5`, `target_energy_fraction_ge_0.05`,
  `target_mean_cosine_le_0.95`.
- `S0-G2` (0/6 true; all failed): `mean_delta_fresh_le_minus_0.005`,
  `per_seed_deltas_fresh_negative_ge_2`, `mean_lc_dyn_lt_mean_lc_perm`,
  `primary_vs_perm_paired_negative_ge_2`,
  `mean_lc_dyn_lt_mean_blj_only`,
  `primary_vs_blj_only_paired_negative_ge_2`.
- `no_data_reasons = []`; `no_go_reasons = ["S0-G1 false:
  prediction_gain_ge_0.10", "S0-G2 false:
  mean_delta_fresh_le_minus_0.005", "S0-G2 false:
  per_seed_deltas_fresh_negative_ge_2", "S0-G2 false:
  mean_lc_dyn_lt_mean_lc_perm", "S0-G2 false:
  primary_vs_perm_paired_negative_ge_2", "S0-G2 false:
  mean_lc_dyn_lt_mean_blj_only", "S0-G2 false:
  primary_vs_blj_only_paired_negative_ge_2"]`.

`S0-G0` verified all 12 runs complete at 1526 steps / 50,003,968 tokens, finite
losses, exact frozen configs/flags/model configs and parameter counts,
per-seed initial trunk-hash equality across all 4 arms, per-seed data-order
and sampler-state equality, E0/probe window hashes, fresh-slice SHA-256 pin
match, manifest no-overlap checks and no reserved R19/R20 slice scored,
runtime seed-scan validity with 0 forbidden hits, checkpoint SHA-256 matches,
and no missing/extra/duplicate/tampered artifacts.

## 3. Directional result (`S0-G2`, `dev_fineweb_r21`)

Fresh-slice NLL (nats, 64 windows / 32,768 tokens):

| Seed | base | blj_only | lc_dyn (PRIMARY) | lc_perm | dyn - base | dyn - blj_only | dyn - perm |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20270451 | 3.689242 | 3.698904 | 3.705139 | 3.680933 | **+0.015897** | +0.006236 | +0.024206 |
| 20270452 | 3.682746 | 3.700713 | 3.696750 | 3.688305 | **+0.014005** | -0.003963 | +0.008445 |
| 20270453 | 3.690708 | 3.703426 | 3.707799 | 3.694953 | **+0.017092** | +0.004373 | +0.012847 |
| **Mean** | **3.687565** | **3.701014** | **3.703230** | **3.688064** | **+0.015665** | **+0.002215** | **+0.015166** |

- Primary paired mean delta (`lc_dyn - base`): **+0.0156645 nats**; frozen
  pass threshold was `<= -0.005` nats. **FAIL** (the mean is positive and
  ~0.0207 nats above the threshold).
- Negative per-seed deltas vs base: **0/3** (required >= 2/3). **FAIL**.
- Mean `lc_dyn` fresh NLL < mean `lc_perm` fresh NLL:
  `3.703230 < 3.688064` is false. **FAIL**.
- Paired deltas vs `lc_perm` negative: **0/3** (mean `+0.015166` nats;
  required >= 2/3). **FAIL**.
- Mean `lc_dyn` fresh NLL < mean `blj_only` fresh NLL:
  `3.703230 < 3.701014` is false. **FAIL** (the LC decoder made the
  objective slightly worse than the same-seed BLJ-only control on average,
  `+0.002215` nats).
- Paired deltas vs `blj_only` negative: **1/3** (seed `20270452` only,
  `-0.003963`; required >= 2/3). **FAIL**.
- Paired effect size `dz = +10.0628` (positive means `lc_dyn` is worse than
  base); `sd_delta_fresh = 0.001557`; 95% t-CI (non-gating) on mean delta
  `[+0.011798, +0.019532]`; 95% t-CI vs `blj_only`
  `[-0.011276, +0.015707]`; vs `lc_perm` `[-0.005036, +0.035368]`.
- Note: `lc_perm` (mean `3.688064`) was slightly worse than `base`
  (`3.687565`) while `lc_dyn` was worse than all three other arms. The
  rank order `lc_dyn > blj_only > lc_perm > base` means the small decoder
  term did not produce a truthful-correspondence advantage.

E0 co-metric (`eval_pretrain.py --windows 64`, standard shard-1 tail; not
used for directional gating):

| Seed | base | blj_only | lc_dyn | lc_perm |
|---:|---:|---:|---:|---:|
| 20270451 | 3.640141 | 3.657583 | 3.653615 | 3.633181 |
| 20270452 | 3.633060 | 3.652589 | 3.648199 | 3.638537 |
| 20270453 | 3.645295 | 3.659065 | 3.663757 | 3.642412 |
| **Mean** | **3.639499** | **3.656413** | **3.655190** | **3.638043** |

Final training objective per seed (`base` / `blj_only` / `lc_dyn` /
`lc_perm`): `3.6255 / 3.7473 / 4.4590 / 4.3690` (20270451),
`3.5552 / 3.6712 / 4.3755 / 4.3084` (20270452),
`3.5926 / 3.6953 / 4.4584 / 4.3370` (20270453); LC rows include the
`0.1 * bag-CE` auxiliary term (CE component ~3.56-3.64). Training throughput
was `348.6-349.3k tok/s` (base), `316.9-318.6k` (`blj_only`),
`304.9-326.7k` (`lc_dyn`), `306.2-326.1k` (`lc_perm`); peak GPU memory
`2763 MiB` (base), `2805 MiB` (BLJ), `2815 MiB` (LC arms).

## 4. Mechanics/health and diagnostics (`S0-G1`)

### 4.1 Primary `lc_dyn` block-probe health (fixed first-8 E0 windows)

| Seed | block loss | copy loss | prediction gain | pred rank | pred energy | pred cos | target rank | target energy | target cos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20270451 | 0.092365 | 0.097814 | 0.055708 | 6.523166 | 0.328516 | 0.668049 | 9.208228 | 0.404978 | 0.591490 |
| 20270452 | 0.076554 | 0.077973 | 0.018200 | 5.961316 | 0.275451 | 0.720182 | 9.756201 | 0.338999 | 0.658312 |
| 20270453 | 0.127811 | 0.123150 | -0.037845 | 6.103954 | 0.386131 | 0.615281 | 8.622504 | 0.485736 | 0.509493 |

- Valid pairs per seed: 114 (probe batch first 8 E0 windows).
- Block latent health passed for both predicted and target latents on all 3
  seeds: predicted rank 5.96-6.52 (>= 5.0), energy 0.275-0.386 (>= 0.05),
  cosine 0.615-0.720 (<= 0.95); target rank 8.62-9.76, energy 0.339-0.486,
  cosine 0.509-0.658.
- `prediction_gain_ge_0.10` requires all 3 primary seeds >= 0.10; all three
  seeds were below 0.10 (`0.055708` / `0.018200` / `-0.037845`), so the
  condition **FAILED**.

Non-gating fresh-slice block probe diagnostics (`dev_fineweb_r21`, 905 valid
pairs per seed):

| Seed | block loss | copy loss | gain | pred rank | pred energy | pred cos | target rank | target energy | target cos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20270451 | 0.109829 | 0.113343 | 0.030998 | 10.156340 | 0.453674 | 0.542624 | 14.808187 | 0.536813 | 0.462730 |
| 20270452 | 0.087773 | 0.086266 | -0.017479 | 9.546325 | 0.412115 | 0.585158 | 14.395414 | 0.493610 | 0.506878 |
| 20270453 | 0.137024 | 0.140513 | 0.024832 | 10.054254 | 0.568607 | 0.433579 | 14.710572 | 0.671861 | 0.327160 |

### 4.2 LC decoder content health (primary `lc_dyn`, fixed first-8 E0 probe)

| Seed | truthful bag CE | permuted bag CE | gap | CE gain vs uniform | top1 | top5 | valid pairs |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20270451 | 7.018091 | 7.176116 | 0.158025 | 0.221157 | 0.038651 | 0.140625 | 114 |
| 20270452 | 7.025110 | 7.171284 | 0.146175 | 0.220378 | 0.039474 | 0.141447 | 114 |
| 20270453 | 7.036950 | 7.162617 | 0.125667 | 0.219064 | 0.038651 | 0.142270 | 114 |

- Uniform reference `ln(8192) = 9.010913` nats; target token entropy
  `6.297065` nats. Truthful bag CE <= 8.0 and strictly below permuted bag CE
  on all 3 seeds: **PASS** (decoder contains real block content signal, though
  top-1 accuracy is ~3.9%, only modestly above the ~3.3% uniform precision of
  the 32-token bag target).
- Non-gating fresh-slice decoder probe (`lc_dyn`): truthful CE
  `7.0045 / 6.9967 / 7.0075`, permuted CE `7.1730 / 7.1740 / 7.1917`, top-1
  `0.0354 / 0.0360 / 0.0353`, linear-probe gain vs source
  `0.0563 / 0.0613 / 0.0674` (weak on fresh data compared with the fixed
  probe 0.715-0.781).

### 4.3 Trunk hidden-rank preservation (primary `lc_dyn` vs `base`)

| Seed | base fresh rank | primary fresh rank | fresh ratio | primary fresh energy | base probe rank | primary probe rank | probe ratio | primary probe energy |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20270451 | 177.387253 | 175.987335 | 0.992108 | 0.931685 | 159.316879 | 157.672668 | 0.989680 | 0.920087 |
| 20270452 | 177.060043 | 177.116272 | 1.000318 | 0.931285 | 160.720154 | 158.758286 | 0.987793 | 0.919472 |
| 20270453 | 177.373383 | 177.801865 | 1.002416 | 0.929159 | 161.459335 | 158.889297 | 0.984082 | 0.908873 |

- Trunk hidden-rank preservation passed on both fixed first-8 E0 probe and
  fresh slice: all per-seed rank ratios >= 0.75 (0.9841-0.9897 probe;
  0.9921-1.0024 fresh) and primary hidden energy fraction >= 0.85
  (0.9089-0.9201 probe; 0.9292-0.9317 fresh). Base hidden fresh energy
  fractions were 0.930636 / 0.931248 / 0.930984; base probe energy fractions
  0.916278 / 0.919602 / 0.920085.
- Base final fresh-slice NLL was 3.689242 / 3.682746 / 3.690708 (all
  < 6.0); CE finite. Parameter counts were exact for all arms (see Section 1).

## 5. Interpretation

The Round21 LC-BLJ mechanics worked as designed: the light decoder produced
lower truthful than permuted next-block bag CE on all 3 seeds (gap
0.126-0.158 nats), CE was far below the uniform reference, block latents were
non-collapsed, and the trunk did not suffer Round19-style hidden-rank
compression (fresh rank ratios 0.992-1.002, probe 0.984-0.990; energy
fractions >= 0.909). The decoder did not, however, improve next-block latent
prediction at this scale: the fixed-probe block prediction gain was below the
frozen 0.10 threshold on all three primary seeds (`0.0557`, `0.0182`,
`-0.0378`; mean `0.0120`), failing `S0-G1`.

The directional signal also failed all six conditions: `lc_dyn` degraded
fresh-slice NLL versus `base` on all 3 seeds (mean `+0.015665` nats vs
threshold `<= -0.005`; 0/3 negative), lost to the `blj_only` same-seed control
on mean (`3.703230` vs `3.701014`, `+0.002215` nats, 1/3 paired negative) and
lost to the permuted-correspondence `lc_perm` control on all 3 seeds (mean
`+0.015166`; 0/3 paired negative). The ordering
`lc_dyn > blj_only > lc_perm > base` means the extra decoder coupling did not
yield a truthful next-block advantage; if anything the auxiliary objective
hurt the LM readout slightly while `lc_perm` stayed close to base.

Under the frozen rule this is a valid **NO-GO**, not `NO-DATA`: S0-G0 passed
and both S0-G1 and S0-G2 failed. The pilot does not justify a Stage 1
confirmation run. No tuning, rerun, extra seeds, reserved seeds
`20270461-20270463`, or confirmation launch were performed; any future
direction must be a separately pre-registered design rather than a post-hoc
adjustment of this result.

## 6. Erratum, runtime/parity and execution notes

- **Result doc name:** the frozen prereg placeholder names
  `docs/JEPA_ROUND21_STAGE0_RESULT.md`; the final result doc follows the R20
  house convention `docs/JEPA_ROUND21_LC_BLJ_RESULTS.md` (same as
  `docs/JEPA_ROUND20_BLOCKLATENT_RESULTS.md` replacing that prereg's
  `STAGE0_RESULT` placeholder). Content/gates are unchanged.
- **Execution hardware deviation:** the frozen package targeted a local RTX
  3050 6GB (`$0`, no Lium code). The local RTX 3050 pilot was started at
  `2026-12-29T20:17:10Z` and was interrupted externally (`rc = -1`) at
  `2026-12-29T23:33:14Z` after 8 complete runs plus a partial 9th
  (`base_s20270453` training). Those partial local artifacts remain under
  the worktree `artifacts/jepa_round21_stage0/` and are **not** gate evidence;
  the partial runs were discarded and no result was aggregated from them.
  The complete 12-run result was then executed on a Lium pod
  `atomzero-jepa-r21c` (`calm-hawk-6c`, id
  `05db47df-2ec1-4fdb-999a-97b2bf007bcf`, 1x RTX 4090 24GB, PyTorch
  2.12.0+cu130, Python 3.12.3, listed `$0.26/h`, TTL 8h, created
  `2026-12-30T00:58:43Z`), using the same frozen branch/pins/config/recipes
  and frozen runner/eval/aggregate scripts. The pod runner started
  `2026-12-30T01:01:16Z`, completed all 12 runs `01:34:32Z`; the watcher
  downloaded the results (1,375,329,803 bytes tar), extracted 82 files
  (1,487,026,636 bytes incl. `pod_meta`), and removed the pod; absence was
  verified at `2026-12-30T01:57:11Z` (`pod_removed_verified = true`, read-only
  `lium ps --json` shows no R21 pod). Two earlier pod attempts
  (`zesty-wolf-ca` then `calm-matrix-13`) failed during base eval due to a
  missing/incorrect `tokenizers` dependency (first `tokenizers` missing, then
  installed version without `.decode()`); setup v3 pinned
  `tokenizers==0.23.3` and verified tokenizer decode, fixing the dependency
  before the successful 12-run pod c. Earlier failed pods were removed and
  absence verified; they are not gate evidence. No training was re-run for
  finalization and no pod was touched during finalization.
- **Line-ending/source-pin restoration:** 10 pinned source files in the
  frozen package have CRLF working-tree bytes on Windows, and `source_pins`
  pins their raw SHA-256. On the pod, `fix_eol.py` restored those 10 files to
  CRLF from the LF clone (14 already matched; `BAD []`, rc 0) so preflight
  `source_pins_ok = true` matched the frozen pins. This is a line-ending
  normalization only; no logic change.
- **Runtime/parity:** R21 checkpoints were produced with the R21 worktree
  runtime (`src/atomzero/transformer.py` raw pin SHA-256
  `785b492745dfd00ee400d274b00e058adb90482c4d76e5383e74c720a28374a6`, LF
  SHA-256 `6d2776789237c2c30eaeec2ef19a6a1e6ca076e4ae181312843c6f5712c271da`;
  saved checkpoint `config` is `_ConfigDict`). As documented for R20, the
  R20 worktree/runtime (`transformer.py` raw SHA-256
  `b4b53eb993d5880dd5a01d9d9ea7c7fc85967e376efba34c3acc95c258b59345`,
  no `_ConfigDict`) cannot unpickle R21 `_ConfigDict` checkpoints, and R21
  checkpoints are not claimed byte-identical to R20 runtime artifacts. All
  R21 reported metrics come from the frozen R21 runner/eval/aggregate on the
  R21 runtime; verified R21 checkpoint payload round-trip on the R21 runtime
  succeeded for all four arms (`config` `_ConfigDict`, `dict_eq = true`).
- **Aggregate timing:** the pod watcher skipped aggregate because its check
  ran when the runner state string was `completed` rather than `done`
  (`aggregate skipped (runner state not done)`), so the summary was generated
  locally at `2026-12-30T08:33:55Z` from the downloaded pod artifacts; a
  rerun at `08:54:56Z` produced identical numeric/gate content (only
  `generated_utc` and manifest path fields differed; both rc 0).
- **Checkpoint/config metadata:** R21 `base` checkpoints do not carry
  `jepa_config`/head payload; `blj_only` carries
  `atomzero.jepa_block.config.v1` (`block_next`); LC arms carry
  `atomzero.jepa_block_dec.config.v1` (`block_dec_next` / `block_dec_perm`)
  with decoder `24,960` params and detached tied vocabulary projection; all
  verified via eval/aggregate and independent validation.
- **Source-pin/seed-scan note:** the local build preflight scanned 78
  worktrees (0 forbidden hits, 114 allowlisted hits), while the pod runtime
  scan covers the pod workspace `/workspace/jepa_r21` only (1 worktree /
  2 roots; 0 forbidden hits, 121 allowlisted hits, 0 errors). No forbidden
  seed hit was found in either scan.

## 7. Retained artifacts and archive receipt

All 12 canonical run directories (run/eval/train logs plus final checkpoints),
`summary.json`, `runner.log`, `status.json`, `preflight.json`,
`seed_scan.json`, `corpus_meta.json` and the frozen
`slices/dev_fineweb_r21.bin` are extracted at
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_r21c_pod_results\artifacts\jepa_round21_stage0`
(78 files, 1,486,966,991 bytes; 25 subdirectories; 12 final checkpoints,
1526 steps / 50,003,968 tokens per run) and staged/archived as 79 files
(1,487,057,050 bytes) with `summary.json` (90,059 bytes; SHA-256
`69c3b348f1b8c3338c8e0ce9c4c6ecd62938c205c4291ea5630ccbd2868daadc`).
The partial local RTX 3050 artifacts remain intact under the worktree
`artifacts/jepa_round21_stage0/` (not gate evidence).

- Archive mechanism: Hetzner Storage Box SFTP via
  `research/archive_to_storage.py` from the R21 worktree, following the prior
  JEPA Round19/Round20 and 2026-12-30 archive convention:
  `/atomzero-archive/2026-12-30/jepa21_artifacts` and
  `/atomzero-archive/2026-12-30/jepa21_result_meta`. No credential is written
  to the repo or printed.
- Remote artifacts verification: recursive SFTP SHA-256 verification at
  `2026-12-30T10:59:56Z`: `ok = true`, files `79/79`, bytes
  `1,487,057,050/1,487,057,050`, dirs `25/25`, missing `[]`, extra `[]`,
  missing_dirs `[]`, extra_dirs `[]`, size_mismatches `[]`,
  sha256_mismatches `[]` (verification JSON/log archived under
  `jepa21_result_meta/`; local copies under
  `%TEMP%\opencode\jepa_r21_finalize_tmp\`).
- `jepa21_result_meta` contains the final results doc, committed receipt
  JSON, prereg/design/config/slice manifests, pod summary/status/preflight/
  seed-scan/corpus/runner logs, aggregate log/summary, watch done/log/scripts,
  pod setup/preflight metadata, build/preflight receipts, independent
  validation and receipt-validation scripts/logs, pytest log, archive
  logs/manifest/counts, and artifact remote-verification JSON/log; final
  recursive remote verification of the refreshed result_meta tree and the
  `archive_manifest.json` SHA-256 are recorded by the parent in
  `docs/STORAGE_2026-12-29.md` (or the parent's ledger entry) and in the
  committed receipt JSON.
- Local archive copies are kept at
  `%TEMP%\opencode\jepa_r21_finalize_tmp\archive_stage_2026-12-30\jepa21_artifacts`
  and `...\jepa21_result_meta`; archive/verify logs are under
  `%TEMP%\opencode\jepa_r21_finalize_tmp\`. No local deletion was performed.

## 8. Limitations

- Stage 0 screen only: one 13.8M P15 recipe, 3 paired seeds, 1526 steps /
  50,003,968 tokens per run, one fresh 64-window FineWeb-Edu slice, no
  frozen-eval suite and no capability, release, ASI/RSI or Terminal-Bench
  claim.
- Executed on a single RTX 4090 Lium pod rather than the frozen local RTX
  3050 target because the local attempt was externally interrupted after 8
  complete runs; the frozen package/config/scripts/pins were unchanged and
  only the complete 12-run pod execution was aggregated.
- Positive mechanics/health (decoder content signal, non-collapsed block
  latents, hidden-rank preservation) does not imply useful directional
  signal: the primary `lc_dyn` failed the block prediction-gain gate on all
  three seeds and degraded fresh-slice NLL versus base and both controls.
- With only 3 seeds and one 64-window fresh slice the result is a screen
  decision, not a precise effect estimate. No tuning, seed dropping/adding,
  rerun or post-hoc threshold change is permitted on this consumed pilot;
  reserved seeds `20270461-20270463` remain unused.
- The canonical result is the Lium pod execution; no paid cloud/Lium budget
  was consumed by finalization, and no GPU pod was launched, modified or
  stopped during finalization.
