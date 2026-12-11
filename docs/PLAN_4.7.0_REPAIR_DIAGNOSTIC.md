# Plan 4.7.0 — repair-mix dose control (internal diagnostic)

Status: **internal diagnostic completed 2026-12-10; no adapter from this
branch was published.** The public 4.7.0 release is the later instruction v10
3-seed release (`docs/PASS_INSTRUCTION_V10_3SEED.md`); this repair-mix document
is historical evidence and is not that release. 4.6.0 is the current public
release.

## Why

The 4.6 analysis found that v3 and v2 have the **same OOD-A total** (29/90;
mean 9.67, SD 3.06 vs 3.21). The 4.6 rejection is one seed (13 at 7/30) under
an every-seed >=9/30 rule. The only real data change is the add-on block:

- v2's "1,417 repair rows" = **732 canonical MBPP duplicates + 685 true
  repair rows**.
- v3's 1,885 rows = **1,885 true repair rows**.
- Effective true-repair exposure rose from 3.02% to 8.15% of usable rows
  (2.70x); canonical MBPP exposure fell from 6.71% to 3.29%.

The hypothesis is that the 100%-repair add-on composition, not the base
corpus or step count, drives the OOD-A seed spread. A size-matched v2-style
add-on should improve clean OOD-A.

## Arms (paired, same length and base block)

Both arms have exactly **22,237 usable rows** (the trainer's own 512-token
filter applied before the run) and the same **20,425 base rows in their
original order**. Add-on rows are sorted deterministically by
`sha256(json.dumps(row, sort_keys=True, ensure_ascii=False))`. Because
`train_sft_lora.py` samples `random.choice(encoded)` with a fixed seed, both
arms draw the same list indices; only the add-on-slot content differs.

| arm | add-on | canonical | true repair |
|---|---|---:|---:|
| R100 | 4.6-style | 0 | **1,812** |
| R48 | v2-style | **954** (732 + 222 repeats) | **858** (658 + 200 repeats) |

Repeats are sampled once with `random.Random(137)` from the usable v2
canonical and v2 true-repair rows. The base is identical and first; no
shuffle.

Data: private dataset `byjameson/atom-zero-47-repair-mix`

| file | rows | sha256 |
|---|---:|---|
| `r100.jsonl` | 22,237 | `602c10a8285543907a0dabdeef7d367c4281d386eb02c652a21243ba235db8f3` |
| `r48.jsonl` | 22,237 | `9742f47a8391b2b6d7c39b57b2790bb2eb0c1c8d7562b4881a265785bb2ff673` |
| `manifest.json` | - | build counts and repeats |

Build script: `research/build_repair_mix_v4.py`. Local files:
`data/repair_mix_v4/`.

## Training

- Base `byjameson/atom-zero-1.5b`; rank 32, alpha 64, 1,200 steps, seq 512,
  batch 1, grad-accum 8, lr 1e-4, warmup 20, dropout 0.05; seeds 13/17/23.
- Pinned torch/transformers/peft/datasets versions; adapter-direct eval (no
  merge) to remove the v2 merged-vs-adapter confound.
- 2 arms x 3 seeds = 6 runs, one Vast 4090 each, identical script.

## Evaluation

Same `controller_eval.py --policy pipeline --max-new 512 --mbpp-count 30
--mbpp-offset 0/30` (fresh six and tool gate on OOD-A), same
`eval_authored_code.py --family code --max-new 512` with the base chat
template and no `--split` filter.

Report per seed:

- raw OOD-A (MBPP 11-40, 30 tasks) and **clean OOD-A** excluding `mbpp_30`
  (a known CodeFeedback leak), 29 tasks;
- raw and clean OOD-B (MBPP 41-70 minus 49/67);
- fresh six, tool gate;
- authored 24 with the implement/repair split.

## Primary causal gate (paired)

`Delta_s = clean OOD-A(R48) - clean OOD-A(R100)` for s = 13, 17, 23.

Support the repair-mix cause only if:

1. `sum Delta_s >= 3`;
2. `Delta_s > 0` in at least 2 of 3 seeds;
3. clean OOD-B R48 total >= R100 total - 2;
4. authored R48 total >= R100 total - 1.

If `sum Delta_s <= 2`, the result is consistent with seed variance; no data
change follows. A trade-off (OOD-A up, authored down) is reported as a
trade-off, not a free gain.

## Absolute follow-up gate (not a release)

Every seed: raw OOD-A >= 9/30, clean OOD-B >= 10/28, authored >= 12/24, tool
gate pass. A pass only schedules a fresh pre-registered candidate; no adapter
is published from 4.7. No seed or step tuning; no cherry-picking. If it
fails, 4.7 is rejected and the next attempt needs a new pre-registration.

## Claim policy

4.7.0 is an internal diagnostic number here; the public 4.7.0 release is the
instruction v10 3-seed candidate. This document is not a release, not a general
coding claim and not an ASI/RSI claim. 4.6.0 is the public release that followed
this experiment.

## Run (2026-12-10)

Six Vast 4090s, one per arm/seed, same script and data hashes:

| job | instance |
|---|---|
| r100-13 | `65026347` |
| r100-17 | `65026349` |
| r100-23 | `65026351` |
| r48-13 | `65026359` |
| r48-17 | `65026362` |
| r48-23 | `65026372` |

Results: `byjameson/atom-zero-47-results`; adapters:
`byjameson/atom-zero-1.5b-code-lora-47-{arm}-s{seed}` (private). Analysis:
`scripts/analyze_47.py` -> `research/results/atomzero_47/analysis.json`.

## Result (2026-12-10)

| seed | R100 clean OOD-A | R48 clean OOD-A | Delta | R100 OOD-B | R48 OOD-B | R100 authored | R48 authored |
|---|---:|---:|---:|---:|---:|---:|---:|
| 13 | 12/29 | 10/29 | **-2** | 14/28 | 16/28 | 12/24 | 15/24 |
| 17 | 9/29 | 12/29 | **+3** | 14/28 | 14/28 | 13/24 | 13/24 |
| 23 | 9/29 | 12/29 | **+3** | 14/28 | 13/28 | 14/24 | 14/24 |

Paired result: **sum Delta = +4**, positive in **2/3** seeds, clean OOD-B
**43 vs 42**, authored **42 vs 39**. All four causal checks pass:
`sum >= 3`, `positive >= 2/3`, OOD-B non-inferior, authored non-inferior.
**Verdict: repair-mix supported; schedule a fresh pre-registered candidate.**

Absolute R48 follow-up: every seed passes raw OOD-A >=9/30 (10, 12, 12),
clean OOD-B >=10/28 (16, 14, 13), authored >=12/24 (15, 13, 14) and the tool
gate. The effect is not universal: seed 13 moved the other way (-2), so the
causal claim is the paired 2/3 + total, not an every-seed improvement.

No adapter is published from 4.7. A fresh candidate must be pre-registered
before training and must not reuse the 4.7 diagnostic as its evidence.


