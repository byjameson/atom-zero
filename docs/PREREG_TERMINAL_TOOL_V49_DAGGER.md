# Pre-registration: v49 DAgger on-policy distillation (1.5B)

Status: **frozen before v49 training**. Supervised cloning is exhausted
(v44 = v47 = 1/12 on fresh v46). v49 trains the 1.5B on the 3B teacher's actions
at states the **student itself** produced, including failed/looping states.

## DAgger data

| item | value |
|---|---|
| student states | v44 1.5B rollout on the v45 tasks |
| student transcripts | `data/terminal_tool_v44/rollout_v45_holdout/transcripts.jsonl` |
| unique states | 86 |
| teacher | 3B v41 + hint (greedy, 192 tokens) |
| kept rows | 85 (1 parse error) |
| teacher differed from student | **51** |
| teacher agreed | 34 |
| rows | `data/terminal_tool_v49/dagger_rows.jsonl` |
| SHA-256 | `4ce5429141711aacfb81a9c4ff34a78c0009351ae8cf52671a2f7a828384d09f` |

## Frozen mix

| item | value |
|---|---|
| mix | `data/terminal_tool_v49/train_mix.jsonl` |
| rows | 453 (368 v47 mix + 85 DAgger) |
| SHA-256 | `59dbf17dae67ceef0fbb2c5219012a1a9b4569e6af791c993f72ff80b8361419` |
| manifest | `data/terminal_tool_v49/train_mix_manifest.json` |

No v50 data is used for training.

## Recipe

- base `byjameson/atom-zero-1.5b`, 4-bit nf4
- init and KL: v44 adapter, SHA `4d0becff...`
- 300 steps, rank 32 / alpha 64, lr 2e-5, warmup 20, seq 512,
  batch 1 x grad-accum 8, KL beta 0.2, seed 78, free Colab T4
- archive `v49_1p5b/`

## Evaluation: fresh v50 holdout (12 tasks)

- v50 tasks: `morse_decode`, `template_render`, `scrabble_score`, `luhn_check`,
  `clock_angle`, `pascal_row`, `gray_code`, `collatz_steps`,
  `next_permutation`, `dutch_flag`, `stock_profit`, `tic_tac_toe_winner`
- bundle SHA-256: `de42e0671e57a7e8316a30797d1f1dc30c6edce952c67a4049f8b8bc37e61269`
- all 12 buggy-fail/fixed-pass verified independently
- v44 baseline is measured on v50 with the same protocol; v49 is evaluated
  once after training
- no seed inspection, 8 turns, 30 s commands, heredoc hint, greedy, hidden
  pytest; success = marker + green pytest

## Decision bands

The v44 baseline on v50 is measured: **1/12** (`template_render`; 2 parse
errors, 9 turn limits; transcript SHA
`d0a621843afca9ed079f2ea40aa205eaf630ccf7817efb48c8cd85fda5be6fcf`). Bands:

- **>= 5/12:** on-policy data clearly beats cloning; continue DAgger rounds.
- **3-4/12 and above the v44 baseline:** partial gain; scale DAgger states.
- **<= 2/12 or not above baseline:** DAgger at this scale is insufficient; the
  1.5B needs a different architecture (planner/formatter) or the 3B stays the
  research agent.

No Terminal-Bench run, release, safety or ASI/RSI claim. TB 4.1.0 remains 0/3
and held out.
