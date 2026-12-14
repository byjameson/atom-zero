# Pre-registration: v47 1.5B distillation with harder teacher trajectories

Status: **frozen before v47 training**. v44 passed the old v40 gate but
generalized at only 1/12 on v45 and ~1/12 on the fresh v46 baseline. The 3B
teacher solved 6/12 of the same v45 tasks. v47 appends those six successful
hard trajectories to the v44 mix and continues training the 1.5B.

## Additional teacher data

| item | value |
|---|---|
| policy | 3B v41 + heredoc hint |
| tasks | the v45 12-task holdout (already consumed by the v44 gate) |
| result | **6/12** (`anagram_groups`, `count_paths`, `evaluate_rpn`, `index_words`, `next_greater`, `word_wrap`) |
| transcripts | `data/terminal_tool_v41/rollout_v45_3b/transcripts.jsonl` |
| SHA-256 | `f8049402fa7b0cead7fc70eb8005bc6355adbbd47a5dd191565d1ccacd064669` |
| appended rows | 28 |

## Frozen mix

| item | value |
|---|---|
| mix | `data/terminal_tool_v47/train_mix.jsonl` |
| rows | 368 (340 v44 + 28 v45 teacher) |
| SHA-256 | `4cf07a28b6b3acd378ae5bf70bcf6abe307074ac83eb081a2d3f68944a9e59a7` |
| manifest | `data/terminal_tool_v47/train_mix_manifest.json` |

No v46 task is used in training.

## Recipe

- base `byjameson/atom-zero-1.5b`, 4-bit nf4
- init and KL: v44 adapter, SHA `4d0becff...`
- 300 steps, rank 32 / alpha 64, lr 2e-5, warmup 20, seq 512,
  batch 1 x grad-accum 8, KL beta 0.2, seed 76, free Colab T4
- adapter archived privately as `v47_1p5b/`

## Evaluation: fresh v46 holdout (12 tasks)

- v44 baseline is measured on v46 with the same protocol (in progress);
  v47 is evaluated once after training.
- No seed inspection, 8 turns, 30 s commands, heredoc hint, greedy, hidden
  pytest; success = marker + green pytest.
- The 12 v46 tasks were never used for training, distillation or teacher data.

## Decision bands (fixed before the v47 run)

- **>= 5/12:** clear transfer gain from the hard trajectories; continue this
  data loop on a v48 training set and keep v49 as the next holdout.
- **3-4/12 and strictly above the v44 baseline:** partial gain; scale the
  teacher data (more tasks per cycle).
- **<= 2/12 or not above baseline:** this distillation loop is exhausted; move
  to sequence-level distillation or ship the 3B research policy instead of the
  1.5B for agent work.

No Terminal-Bench run, release, safety or ASI/RSI claim.
