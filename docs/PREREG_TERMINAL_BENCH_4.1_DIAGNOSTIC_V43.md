# Pre-registration: Terminal-Bench 4.1.0 diagnostic rerun (3B + heredoc hint)

Status: **frozen before the run**. This is the new pre-registered Terminal-Bench
run required by `docs/PASS_TERMINAL_TOOL_V43_3B_HINT.md`. It is a **diagnostic
on the frozen three-task subset**, not a leaderboard or capability claim.

## Why a rerun

The 2026-12-13 baseline scored **0/3** with the 1.5B chat pair
(`docs/TERMINAL_BENCH_4.1_ATOMZERO.md`). The v43 mixture (3B student + heredoc
hint) scored **6/7** on the small synthetic holdout. This run checks whether
that behavior transfers to the real Harbor/terminal environment.

## Candidate

| item | value |
|---|---|
| server | `research/terminal_bench/atomzero_openai_server.py` |
| base | `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, greedy |
| adapter | v41 3B, SHA `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319` |
| hint | heredoc rewrite text, enabled with `ATOMZERO_HEREDOC_HINT=1` |
| agent | `atomzero_harbor_agent:AtomZeroAgent` (repo copy) |
| max turns | 8 |
| command timeout | 30 s shell timeout |
| max new tokens | 192 |

## Frozen tasks and harness

- Dataset: `terminal-bench/terminal-bench-cpu-only`,
  ref `sha256:ff571d9450cd190a7c4b3b5e0d53cb287943c3de493a3c443efceeaf2c7a7a73`
- Tasks: `terminal-bench/html-js-filter`, `terminal-bench/music-harmony`,
  `terminal-bench/wal-recovery-ordering`
- Harbor 0.28.0, Docker 29.1.3, Ubuntu VM 4 vCPU / 4 GB, CPU-only
- 1 trial per task, no retries, same verifier as baseline
- Reports: Harbor `result.json` + per-trial trajectories

## Decision rule

- The run is executed **once**; no model trial is rerun to cherry-pick.
- `reward >= 1/3 tasks`: record the exact rewards and trajectories; this is a
  real benchmark signal and justifies a broader pre-registered evaluation.
- `0/3`: record the failure taxonomy and keep Terminal-Bench held out; no
  capability claim.
- Either way, no leaderboard, release, safety or ASI/RSI claim follows. This
  branch does not publish the adapter.
