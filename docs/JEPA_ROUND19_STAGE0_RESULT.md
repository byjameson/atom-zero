# JEPA Round19 Stage 0 Result -- Local LM-Latent-JEPA Pilot (NO-GO)

**Verdict: `NO-GO`** (`integrity_ok = true`, `gate_pass = false`, 9/9 runs valid).

This result was produced by the frozen Round19 Stage 0 local RTX 3050 pilot
(`jepa_round19_stage0_v1`). The 9-run aggregation completed at
`2026-12-29T14:32:01Z` with exit code `0`. All integrity checks and all
mechanics/health checks passed; the pre-registered directional signal gate
(`S0-G2`) failed. Per the frozen no-tuning policy, no extra seeds, no rerun,
no tuning, and no Stage 1 63M confirmation launch follow from this result.

> No capability, release, ASI/RSI or Terminal-Bench claim is made. Stage 0 is
> a local screen only.

## 1. Run provenance

- Harness/round: `jepa_round19_stage0` / `jepa_round19_stage0_v1`
- Name: `jepa_round19_stage0_p15_local_20261229`
- Branch/worktree at run: `research/jepa-round19-stage0-fix` @
  `9fe4df6f` (package base `93e12a83`)
- Model: P15 Modern+Muon, 6 layers / dim 384 / 6 heads / ff 1024, vocab 8192,
  seq 512; trunk params `13,791,401`
- Arms: `base` (13,791,401 trainable, 0 head), `latent_dyn` and `latent_perm`
  (13,913,321 total, 121,920 head each)
- Seeds: `20261251`, `20261252`, `20261253`
- Runs: 9/9 valid, 1526 steps / 50,003,968 tokens each
- Corpus: `byjameson/atom-zero-corpus-v6` shard SHA `ee24177e...e428e`;
  D0 eval slice SHA `5a39fcd5...75ca18`
- Frozen config SHA-256 (raw/LF): `a418e3562fcd92595b3f6cf29fcee9f76f25cefa7345f5e93347a765b608c1a1`
- Frozen config canonical SHA-256: `9e0ede2c8213df6d45970966e7e6bbc891dc2caea97c6b9026baebb60d5fad8b`
- Slice manifest SHA-256: `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`
- Seed-scan SHA-256: `0d6f5a6de1fe333df8427a70cacd8df67f6d3193e9fb99087c666b7a3a6ec3da`
  (`forbidden_hit_count = 0`)
- Aggregate summary: `artifacts/jepa_round19_stage0/summary.json`,
  30,367 bytes, SHA-256 `0421ef44eb83f9e9eab1db1fb7461187afa8656ebe126ed021e38cbb4060a49e`

Command (run from the worktree with no inherited `PYTHONPATH`):

```text
python research/jepa_round19_stage0_aggregate.py \
  --artifacts artifacts/jepa_round19_stage0 \
  --config research/jepa_round19_stage0_config.json \
  --out artifacts/jepa_round19_stage0/summary.json
# rc = 0
```

## 2. Frozen gates

| Gate | Result | Failed conditions |
|---|---|---|
| `S0-G0` integrity | **PASS** | none |
| `S0-G1` mechanics/health | **PASS** | none |
| `S0-G2` directional signal | **FAIL** | `mean_delta_d0_le_minus_0.005`, `per_seed_deltas_d0_negative_ge_2` |
| Overall | **NO-GO** | `gate_pass = false` |

`S0-G0` verified all 9 runs complete 1526 steps / 50,003,968 tokens, finite
losses, exact configs and parameter counts, per-seed initial trunk-hash
equality across arms, per-seed data-order equality, D0/E0/probe window SHA
matches, manifest pins and no-overlap checks, seed-scan validity and no
forbidden seeds. No `NO-DATA` reasons were raised.

`S0-G1` passed all 3 primary seeds: head/trunk params exact; base final D0
NLL 3.5937 / 3.6010 / 3.5858 (< 6.0); probe predicted effective rank
51.258 / 50.118 / 51.463 (>= 3.0); predicted energy fraction
0.8163 / 0.8142 / 0.8082 (>= 0.05); target rank 53.148 / 51.375 / 52.459;
target energy fraction 0.8530 / 0.8537 / 0.8490; prediction gain over copy
0.5151 / 0.5117 / 0.5152 (>= 0.10); CE finite.

## 3. Directional result (`S0-G2`, D0 slice)

| Seed | base D0 NLL | latent_dyn D0 NLL | latent_perm D0 NLL | dyn - base | dyn - perm |
|---:|---:|---:|---:|---:|---:|
| 20261251 | 3.593706 | 3.660058 | 3.694384 | **+0.066352** | -0.034326 |
| 20261252 | 3.600971 | 3.663711 | 3.698969 | **+0.062740** | -0.035258 |
| 20261253 | 3.585787 | 3.665927 | 3.688365 | **+0.080140** | -0.022438 |
| **Mean** | **3.593488** | **3.663232** | **3.693906** | **+0.069744** | **-0.030674** |

- Primary paired mean delta (`latent_dyn - base`): **+0.069744 nats**;
  frozen pass threshold was `<= -0.005` nats. **FAIL**.
- Negative per-seed deltas vs base: **0/3** (required >= 2/3). **FAIL**.
- Mean `latent_dyn` D0 NLL < mean `latent_perm`: `3.663232 < 3.693906`.
  **PASS**.
- Paired deltas vs perm negative: **3/3** (mean `-0.030674` nats). **PASS**.
- Paired effect size `dz = +7.5954` (positive means `latent_dyn` is worse
  than base).

## 4. Interpretation

The auxiliary next-latent head trained and learned a non-collapsed predictive
objective: probe prediction gain was ~0.51 over the copy baseline, latents had
high effective rank and energy fraction, and `latent_dyn` beat the
permuted-target control on the held-out D0 slice for all 3 seeds
(mean `-0.030674` nats). However, adding that objective degraded the primary
language-modeling NLL relative to the CE-only `base` control on all 3 seeds
(mean `+0.069744` nats), missing both the direction and magnitude gate.

Under the frozen rule this is a valid **NO-GO**, not `NO-DATA`: the pilot does
not justify a Stage 1 63M confirmation run. No tuning, rerun, extra seeds or
confirmation launch were performed. Any future LM-Latent-JEPA direction must
be a separately pre-registered design rather than a post-hoc adjustment of
this result.

## 5. Retained artifacts

All 9 run directories, eval JSONs, checkpoints, runner log, seed scan and
preflight remain under the worktree `artifacts/jepa_round19_stage0/`; the
frozen slice manifest remains at `research/jepa_newdirection_slices_manifest.json`
and the D0 eval slice at `artifacts/jepa_round19_stage0/slices/dev_fineweb.bin`
(61 files, 1,117,775,569 bytes in the artifact directory; local RTX 3050
outputs, no Lium pod used or opened for this pilot).
