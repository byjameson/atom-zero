# Pre-registration: v34 terminal tool-use adapter (recovery + fresh validation)

v33 was rejected. v34 adds recovery turns, 9 shell tasks and a **new** validation
set; the 18 v33 validation states are not reused. Terminal-Bench 4.1.0 remains
held out.

## Data

| item | value |
|---|---|
| train mix | `data/terminal_tool_v34/train_mix.jsonl`, 301 rows, SHA `3bc68d9c...` |
| validation | `data/terminal_tool_v34/validation.jsonl`, 25 rows, SHA `911ebfa8...` |
| terminal train steps | 61 (5 code tasks + 9 shell tasks, recovery turn included) |
| terminal validation steps | 25 (2 new code tasks + 4 new shell tasks) |
| replay | 20 each for the eight exact-skill domains |
| small functions | 80 |

The new code tasks are `is_palindrome` and `mean_values`; the new shell tasks
include tar, chmod, git status and line count. No Terminal-Bench task text or
command is used.

## Training

Init and KL ref `tmp/terminal_tool_adapter_v33/adapter`; 300 steps, rank 32 /
alpha 64, lr 2e-5, KL beta 0.2, seq 512, seed 67, 4-bit.

## Gate

1. Fence rate on the 25 fresh validation states: **≥20/25**.
2. Exact next-command accuracy: **≥12/25**.
3. Both metrics improve over the v33 adapter baseline on the same fresh set.
4. Training rows contain exactly one fenced bash command and no Terminal-Bench
   prompts.
5. On pass, `docs/PASS_TERMINAL_TOOL_V34.md`; on fail, a rejection record.
   Adapter stays research-only; no canonical registry or release change.

No Terminal-Bench rerun in this branch.
