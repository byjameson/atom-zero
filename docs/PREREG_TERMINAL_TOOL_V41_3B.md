# Pre-registration: v41 3B research student (capacity arm)

Status: **frozen before training**. v40 showed 0/7 end-to-end repair with the
1.5B v39 adapter while format was clean (0 parse errors). The next arm tests
whether capacity is the bottleneck: the same frozen mix, a 3B base.

Research-only. Terminal-Bench 4.1.0 remains held out; no rerun in this branch.

## Candidate

| item | value |
|---|---|
| base | `Qwen/Qwen2.5-Coder-3B-Instruct` |
| initialization | none (fresh LoRA, no KL reference) |
| data | `data/terminal_tool_v39/train_mix.jsonl` |
| data SHA-256 | `50e6424d8a0e9597cb8e12db3516493cec436e001a8ac3f328e5d9cfa70f394a` |
| rows | 294 (32 terminal + 22 setup + 160 replay + 80 small) |
| training | 300 steps, rank 32 / alpha 64, lr 1e-4, warmup 20, seq 512, batch 4 x grad-accum 2, seed 74, 4-bit nf4 |
| hardware | free Colab Tesla T4 16GB |
| output | `/content/adapter_v41_3b`, archived to the private HF repo |

No data from the v40 holdout is used for training.

## Measurement (single run, no tuning)

Same protocol as v40: the seven frozen holdout tasks
(`data/terminal_tool_v40/holdout`, bundle
`03e410faa9803f900cb3952aaf10ab2a2e9d76ef2a2116a84d7b7e67914ca2e8`),
no seed inspection, 8 turns, 30 s commands, greedy, hidden pytest, success =
marker + pytest exit 0.

The 3B adapter is evaluated once with
`research/generate_teacher_loop_v37.py --adapter <v41 adapter>`; its success
count is compared to v39's 0/7.

## Decision rule

- `N >= 4/7`: capacity is a demonstrated bottleneck; continue with the 3B
  student and prepare a fresh pre-registered format/rollout gate.
- `1/7 <= N < 4/7`: partial capacity effect; combine with heredoc/rewrite
  teacher data before another adapter.
- `N = 0/7`: capacity alone is not enough; move to the planner/formatter split
  and multi-step rewrite data in parallel.

No capability, release, general-safety or ASI/RSI claim follows from any
outcome.
