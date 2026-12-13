# Pre-registration: Terminal-Bench 4.1.0 diagnostic B (768-token budget)

Status: **frozen before the second run**. Diagnostic A
(`docs/PREREG_TERMINAL_BENCH_4.1_DIAGNOSTIC_V43.md`) scored 0/3 with the
3B+hint policy. Its trajectories show the failure is a **truncation bug**, not
a verifier/harness problem:

- `max_new_tokens` was 192 on both the agent and the server;
- the model starts a quoted heredoc but generation stops before the closing
  `PY`, producing `bash: unexpected EOF while looking for matching` errors;
- `html-js-filter` later emitted a complete heredoc and marker but the edited
  file still failed the task verifier.

This run changes only the output budget, pre-registered.

## Change

| item | run A | run B |
|---|---|---|
| agent `max_tokens` | 192 | **768** |
| server `MAX_NEW` | 192 (hard cap 256) | **768 (hard cap 1024)** |
| everything else | same | same |

## Candidate and frozen set (unchanged)

- base `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, adapter v41
  `4af5a6a9...`, `ATOMZERO_HEREDOC_HINT=1`
- dataset `terminal-bench/terminal-bench-cpu-only`,
  ref `sha256:ff571d9450cd190a7c4b3b5e0d53cb287943c3de493a3c443efceeaf2c7a7a73`
- tasks `terminal-bench/html-js-filter`, `terminal-bench/music-harmony`,
  `terminal-bench/wal-recovery-ordering`
- Harbor 0.28.0, Docker, CPU-only VM, 1 trial, no retries, 8 turns

## Decision rule

- Executed **once**; report rewards, token usage and the command-level failure
  taxonomy.
- Any pass is a real benchmark signal and justifies a broader pre-registered
  evaluation; 0/3 again means the remaining gap is model capability or
  prompt/harness design, not token budget.
- No leaderboard, release, safety or ASI/RSI claim follows.
