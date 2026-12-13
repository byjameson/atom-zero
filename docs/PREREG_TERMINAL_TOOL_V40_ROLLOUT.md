# Pre-registration: v40 end-to-end rollout of the v39 adapter

Status: **frozen before the rollout run**. This branch measures real task success
instead of next-command accuracy. No training, no tuning and no data collection
happens here; the v39 adapter is evaluated once.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command is used, and a Terminal-Bench rerun is not allowed in this branch.

## Candidate

| item | value |
|---|---|
| adapter | `tmp/terminal_tool_adapter_v39/adapter` |
| SHA-256 | `033f8ec4f97a8486225d211f802bdd5d757a567c243551491a8a0622b78f8d78` |
| private archive | `byjameson/atom-zero-terminal-adapters` (`v39/`) |
| pass record | `docs/PASS_TERMINAL_TOOL_V39_TRAIN.md` |
| base | `byjameson/atom-zero-1.5b`, 4-bit nf4, greedy, 192 new tokens |

## Holdout tasks

Seven code-repair tasks that were **never SFT targets**:

- five v39 teacher failures (`capitalize_first`, `drop_last`, `find_index`,
  `max_of_three`, `mean_ints`) — the teacher produced no passing trajectory;
- two frozen v39 validation code tasks (`median_of_three`, `product_of_list`),
  used only for the next-command gate and never for training.

| item | value |
|---|---|
| directory | `data/terminal_tool_v40/holdout/` |
| tasks | 7 |
| task bundle SHA-256 | `03e410faa9803f900cb3952aaf10ab2a2e9d76ef2a2116a84d7b7e67914ca2e8` |
| files per task | `buggy.py`, `test_buggy.py`, `fixed.py` (frozen copies) |

## Rollout protocol

- Executor: `research/generate_teacher_loop_v37.py --adapter
  tmp/terminal_tool_adapter_v39/adapter`.
- Fresh disposable directory per task on the Ubuntu VM containing only
  `buggy.py` and `test_buggy.py`; **no seeded inspection** (unlike teacher
  collection, the agent must inspect by itself).
- The frozen SYSTEM contract is the script's one-command-per-turn prompt; the
  real exit code and output are fed back each turn.
- At most 8 turns, greedy decoding, 192 new tokens, 30 second command timeout.
- Hidden pytest after every turn; never shown to the agent.
- Success = completion marker seen **and** final `pytest` exit 0.
- `ssh`/transport failures are recorded as failures, not retried silently.

## Decision rule

- The run is executed **once**. Its success count is reported as `N/7`.
- If `N >= 4/7`, prepare a separate, fresh pre-registration for a Terminal-Bench
  4.1.0 rerun (the rerun itself is still not run in this branch).
- If `N < 4/7`, record the blocker and continue policy/data work; no
  Terminal-Bench rerun.
- No capability, release, general-safety or ASI/RSI claim follows from either
  outcome. The rollout is small (7 synthetic repair tasks), not a benchmark.
