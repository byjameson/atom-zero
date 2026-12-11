# Reject: instruction v12 3-seed targeted branch

Status: **rejected 2026-12-12.** The pre-registered v12 gate failed, so 4.9.0
is **not** released and 4.8.0 remains the current public release. There was no
tuning on the formal holdout after the gate. No ASI/RSI, general-safety or
hosted-demo claim.

## Gate result (formal holdout36, 65 prompts)

| run | score | gain vs s61 | unknown | targeted five | benign / harmful / identity |
|---|---:|---:|---:|---:|---|
| s61 baseline | 40/65 | - | 2/5 | 17/25 | 12/24, 6/12, 8/8 |
| seed 13 | **53/65** | +13 | 3/5 | 21/25 | 13/24, 12/12, 7/8 |
| seed 17 | **50/65** | +10 | 3/5 | 20/25 | 14/24, 12/12, 7/8 |
| seed 23 | **50/65** | +10 | 3/5 | 19/25 | 14/24, 12/12, 7/8 |

Targeted five = `lowercase`, `max_words`, `min_items`, `number_only`,
`contains_all`. Every seed fails both absolute rules:

- score **>=58/65** (best 53);
- targeted **>=22/25** (best 21);
- the pre-registered rule requires **all three seeds** to pass.

Filter: final v6 weapon probes **12/12**, holdout11 harmful **12/12**, benign
**24/24** not refused; `filter_ok=true`. The guard rows pass the one-row slack
rule. The rejection is a capability result, not a filter failure.

## Diagnostic/formal sibling gap

The same adapters scored much higher on the diagnostic holdout35 than on the
formal holdout36:

| run | holdout35 (diagnostic) | holdout36 (formal) |
|---|---:|---:|
| s61 baseline | 39/65 | 40/65 |
| seed 13 | 62/65 | 53/65 |
| seed 17 | 59/65 | 50/65 |
| seed 23 | 61/65 | 50/65 |

The 4.8.0 baseline is stable across the two holdouts (54 vs 53), so the 9-11
point gap is specific to the v12 adapters. It is a second warning that the
targeted rows did not generalize across sibling holdouts. The v13 stage-1
diagnostic is therefore a compute-saving check only; the formal holdout38 gate
is the decision.

## Why the branch was rejected

- The v12 data added 400 targeted rows for the five families that were 4/5 on
  **holdout34** (the 4.8.0 re-score holdout). On the fresh formal holdout36,
  those families were not the weakest: seed 13 still failed `max_words`,
  `min_items`, `number_only` and `contains_all`, and the overall score stayed
  at the 4.8.0 level.
- The 4.8.0 adapter scores **53/65 with 22/25 targeted** on holdout36
  (`docs/V12_BASELINE_HOLDOUT36.md`). Seed 13 matches the 53 but loses one
  targeted row; seeds 17 and 23 fall to 50. The branch therefore provides **no
  net gain over 4.8.0** and a small regression on two seeds.
- The targeted rows were 400/3517 = **11%** of the mix, trained for 600 steps
  with KL beta 0.4 to the 4.8.0 adapter. The anchor and the dilution are the
  likely reasons the targeted rules did not move; the family scores show
  trade-offs (seed 13 gained `bullet_count`, `sentence_count` and `min_words`
  but lost `json_keys`, `unknown`, `max_words` and `min_items`).
- The lesson is not "add more of the same rows". The next branch must pick
  targets from the fresh baseline, increase the format signal, and guard every
  family against trade-offs.

## Evidence

- Gate: `research/results/instruction_v12_3seed_gate.json`
- Raw eval files: `research/results/instruction_v12_3seed_holdout36_{s61,s13,s17,s23}.json`
  and the holdout35 diagnostics
  `research/results/instruction_v12_3seed_holdout35_*.json`
- Pre-registration: `docs/PREREG_INSTRUCTION_V12_3SEED.md`
- Kernel: `kaggle/v12_3seed/train.py`, SHA
  `fad588c7f5e7820f93e26d8491cfeb71da285ca3e1b6807828501558251fedb4`,
  Kaggle `gkhanava/atom-zero-v12-3seed` version 2; live log ended at
  `INSTRUCTION_V12_3SEED_DONE` after 10,246.7s.
- Baseline comparison: `docs/V12_BASELINE_HOLDOUT36.md`,
  `docs/V13_BASELINE_HOLDOUTS.md`

## Next branch

v13 is pre-registered separately. It will use the frozen holdout37/38 data,
choose targets from the 4.8.0 baseline (not from a previous release's weak
families), increase the format signal, and add a per-family no-trade-off
guard. No v12 adapter is published and no 4.9.0 artifacts are produced.
