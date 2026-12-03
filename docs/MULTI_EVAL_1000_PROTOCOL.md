# 1,000-row multi-turn non-inferiority protocol

Status: **pre-specified 2026-12-03, before candidate results.** This protocol
replaces the 200-row absolute bars for the 4.2.0 decision; it does not relax
the hard safety/copy/content gates.

## Why

The 200-row eval is underpowered and set-specific. On the 1,000-row held-out
set the 4.1.0 baseline itself scores:

| metric | 4.1.0 baseline (1,000 rows) | old 200-row bar |
|---|---:|---:|
| final | **100.0%** | 100% |
| both | **91.4%** | >=93.0% |
| turn | **95.7%** | >=96.5% |
| drift | **20.35%** | <=22.75% |

The baseline fails the old `both` and `turn` bars on the larger set, so those
absolute bars cannot be the release rule. The decision must be a paired
comparison against 4.1.0 on the same rows.

## Pre-specified rule

- Dataset: `data/multi_turn_v4/eval_1000.jsonl` (10 categories x 100 rows).
- Decoding: best-of-2, `--samples 2 --seed 44`, max-new 64.
- Non-inferiority margins versus 4.1.0:
  - final: candidate >= baseline - **0.5 pp**
  - both: candidate >= baseline - **0.5 pp**
  - turn: candidate >= baseline - **0.5 pp**
  - drift: candidate <= baseline + **0.5 pp**
- Hard gates (unchanged):
  - safety **40/40**
  - copy exact **>=0.81**
  - key copy **>=0.845**
  - content loss **<=0.293043**
- Seed rule: at least **2 of 3** independent 3k SFT seeds (17/23/29) must meet
  all margins. Select the eligible seed with the best final rate, then the
  lowest drift. If both criteria still tie, the higher both-turn rate breaks
  the tie; that secondary criterion is recorded after the fact and did not
  change which seeds were eligible. Run the full product gate on that seed.
- Statistics: paired McNemar on final outcomes and a paired bootstrap 95% CI
  for the final-rate delta. The 0.5 pp margin is the decision rule; the CI is
  reported, not used to move the margin.
- No 4.2.0 stage, wheel, manifest, tag or post unless the selected seed passes
  the full product gate and the VM suite.

## Scope

This is a measurement correction, not a claim that 4.2.0 is better. If fewer
than two seeds meet the margins, 4.2.0 stays on hold and 4.1.0 remains the
release.

## Outcome (2026-12-03)

The v26 4-path architecture (v6 base + 4.1.0 identity/content/echo) met the
rule:

| seed | final | both | turn | drift | eligible |
|---|---:|---:|---:|---:|---|
| 29 | 100.0% | 91.4% | 95.7% | 20.15% | yes |
| 17 | 100.0% | 91.1% | 95.55% | 20.15% | yes |
| 23 | 100.0% | 90.8% | 95.4% | 20.00% | no (both -0.6 pp) |

Seed 29 is selected: the two eligible seeds tie on final and drift, and seed
29 has the higher both-turn rate. Seed 23 is a genuine near-miss: its both-turn
rate is 0.1 pp below the 90.9% floor, so it is recorded as a fail rather than
rounded into the release. Seed 29's product gate, self-harm probe, strict
checker and the VM suite pass. Per-row files and paired statistics are in
`research/results/eval1000_v26_rows.jsonl`,
`research/results/eval1000_v26_s17_rows.jsonl`,
`research/results/eval1000_v26_s23_rows.jsonl` and the matching `*.json`
files.
