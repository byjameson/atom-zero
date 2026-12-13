# Pre-registration: Terminal-Bench 4.1.0 Atom Zero smoke baseline

Frozen before the three-task evaluation run. The one-task smoke
`interleaved-vigenere` was already consumed and is reported separately; it is
not part of this evaluation set. No benchmark solution or verifier content was
inspected before selecting these three task names.

## Benchmark and harness

| item | value |
|---|---|
| benchmark | Terminal-Bench **4.1.0**, CPU-only dataset, 63 tasks |
| harness | Harbor 0.28.0, Docker Engine 29.1.3, Docker Compose 2.40.3 |
| environment | Ubuntu 26.04 VMware VM, 4 vCPU / 4 GB, CPU-only |
| agent | custom `AtomZeroAgent` Harbor adapter, 8 turns, one bash command per turn, 30 s command timeout, stdin `/dev/null` |
| model | Atom Zero 4.13.0 chat pair (`byjameson/atom-zero-1.5b` + chat-correction-v25), 4-bit, greedy, 192 max new tokens |
| endpoint | local OpenAI-compatible server on the host GPU, reached from the VM |
| reports | Harbor job result JSON + per-trial trajectory; reward is the task verifier |

## Evaluation tasks (frozen names)

1. `terminal-bench/html-js-filter`
2. `terminal-bench/music-harmony`
3. `terminal-bench/wal-recovery-ordering`

These names were chosen from the CPU-only dataset without looking at task
solutions. The dataset version is pinned to `4.1.0`; task content hashes are in
each trial's `task_id.ref`.

## Metrics

- **Task pass@1**: verifier reward == 1.0.
- **Mean reward**: average over the three tasks.
- **Failure taxonomy**: no-command format errors, repeated-command loops,
  timeouts, missing-file edits, verifier failures.
- Token counts and wall-clock are recorded but are not capability claims.

## Reporting rules

- Report all three outcomes, including failures; no selective reporting.
- This is a **smoke baseline**, not a leaderboard submission and not a
  general-capability, safety or ASI/RSI claim.
- No training, fine-tuning or prompt tuning on Terminal-Bench tasks.
- The consumed smoke (`interleaved-vigenere`, reward 0.0) is disclosed
  separately and is not counted in the three-task mean.
- If a trial errors for an infrastructure reason, mark it infrastructure and
  rerun only that trial; model failures are never rerun to cherry-pick.
