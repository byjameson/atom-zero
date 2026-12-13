# Pre-registration: Terminal-Bench 4.1.0 diagnostic C (inspection scaffold)

Status: **frozen before the third run**. Diagnostics A (192 tokens) and B
(768 tokens) both scored 0/3. B removed truncation; the policy then wrote files
blindly without reading the repo or running tests. This run adds a
mixed-expertise scaffold: two deterministic inspection commands before the
learned policy.

## Change vs diagnostic B

| item | run B | run C |
|---|---|---|
| `max_tokens` | 768 | 768 (unchanged) |
| hint | unconditional rewrite | **inspection-first, conditional rewrite** |
| scaffold | none | **`ls -la` then `find . -maxdepth 2 -type f \| head -40`** executed before the model's first turn |
| everything else | same | same |

- Scaffold commands run with the same 30 s timeout and their real outputs are
  placed in the model's history.
- Hinted SYSTEM SHA-256: `1f9133a79a907c1afbfea74182a230b4f86318342c2f2b5f766f57319832da6e`
  (plain SYSTEM `9efb2350...`).
- Environment flag: `ATOMZERO_SCAFFOLD=1`, `ATOMZERO_HEREDOC_HINT=1`.

## Candidate and frozen set (unchanged)

- base `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, adapter v41
  `4af5a6a9...`
- dataset `terminal-bench/terminal-bench-cpu-only`,
  ref `sha256:ff571d9450cd190a7c4b3b5e0d53cb287943c3de493a3c443efceeaf2c7a7a73`
- tasks `html-js-filter`, `music-harmony`, `wal-recovery-ordering`
- Harbor 0.28.0, Docker, CPU-only VM, 1 trial, no retries, 8 turns total
  (2 scaffold + up to 6 model turns)

## Decision rule

- Executed **once**; rewards and command traces are reported.
- First reward > 0 is a real benchmark signal and justifies a broader
  pre-registered evaluation.
- 0/3 again: the scaffold is insufficient; stop TB diagnostics and return to
  policy/data work (planner/formatter, multi-step trajectories) before another
  benchmark attempt.
- No leaderboard, release, safety or ASI/RSI claim follows.
