# Pre-registration: v44 1.5B self-distillation from the 3B+hint policy

Status: **frozen before training**. The 3B student with the heredoc hint solved
11/12 fresh multi-line tasks; this branch distills those trajectories into the
product 1.5B model.

Research-only. Terminal-Bench 4.1.0 remains held out; no rerun.

## Teacher trajectories (self-distillation)

| item | value |
|---|---|
| policy | v41 3B adapter + heredoc hint |
| adapter SHA | `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319` |
| tasks | `data/terminal_tool_v42/tasks` (12 multi-line repairs) |
| result | **11/12 passed**, 1 tests_failed, all heredoc, 4-6 turns |
| transcripts | `data/terminal_tool_v44/collect_3b_hint_v42/transcripts.jsonl` |
| transcripts SHA-256 | `1959c5c4391e4cc00ea612835fbf3764badb85431f55a2ae4bdb7eb7b6e21729` |

Every executed step of the 11 passed trajectories becomes one row
(`source: self_distill_3b`, 46 rows).

## Frozen training mix

| item | value |
|---|---|
| mix | `data/terminal_tool_v44/train_mix.jsonl` |
| rows | 340 |
| SHA-256 | `083960d220de63eeef1d2191511b0fb508c0809f19c3b64ef74637f7981e7b56` |
| v39 terminal/setup | 54 (unchanged from the v39 mix) |
| self-distill | 46 |
| replay | 160 (20 x 8 exact-skill sources) |
| small functions | 80 |
| manifest | `data/terminal_tool_v44/train_mix_manifest.json` |

No v40-holdout data is used for training.

## Recipe

- base `byjameson/atom-zero-1.5b`, 4-bit nf4
- init and KL reference: v39 adapter (1.5B, SHA `033f8ec4...`)
- 300 steps, rank 32 / alpha 64, lr 2e-5, warmup 20, seq 512,
  batch 4 x grad-accum 2, KL beta 0.2,seed 75
- hardware: free Colab T4 (the 3B run needed ~19 min at 291 tok/s)
- adapter archived privately under `v44_1.5b/`

## Evaluation (single run, frozen)

- v40 holdout: same 7 tasks, bundle `03e410fa...`, no seed inspection,
  8 turns, heredoc hint, greedy, hidden pytest.
- Reference: 1.5B v39 + hint = **4/7 marked, 5/7 pytest**; 3B + hint =
  6/7 marked.
- Gate: **marked >= 5/7 and pytest >= 6/7**. A tie with v39 is a fail.
- One run; no trial cherry-picking.

## Decision

- Pass: distillation transferred 3B behavior to 1.5B; this is the first 1.5B
  policy above 4/7. Then prepare a fresh, larger frozen holdout before any
  benchmark step.
- Fail: keep the 3B research policy and change the transfer method (more
  trajectories, reasoning traces, or planner distillation).

No capability, release, safety or ASI/RSI claim follows.

## Implementation addendum (before any candidate evaluation)

The first Colab attempt with `batch 4 x grad-accum 2` hit a CUDA OOM at step 11
with no candidate metric observed. The rerun uses **batch 1 x grad-accum 8**
(same effective batch of 8) and
`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, the recipe that trained v39
stably. Seed, learning rate, data, init/KL and gate are unchanged.
