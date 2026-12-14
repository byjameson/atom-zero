# Pre-registration: v51 repo-level scaffold with 3B v41

Status: **frozen before the run**. First repo-level measurement of the best
research policy. Terminal-Bench 4.1.0 remains held out and is not run here.

## Why

All prior tasks were one-file repairs. Terminal-Bench failures were repo-level:
the agent did not read the repository, discover the test command, or iterate on
the full suite. This run adds a deterministic scaffold around the learned
policy:

1. `ls -la`
2. `find . -maxdepth 3 -type f | sort | head -60`
3. `cat README.md 2>/dev/null | head -80`
4. `/home/byjameson/atom-zero/.venv/bin/python -m pytest -q`

The four outputs are placed in the model's history. Then the 3B policy gets up
to 6 model turns (10 total) with the repo SYSTEM prompt and heredoc guidance.

## Candidate

| item | value |
|---|---|
| model | `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, greedy, 192 tokens |
| adapter | v41 3B, SHA `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319` |
| script | `research/generate_teacher_loop_v37.py --repo-mode` |
| system | `REPO_SYSTEM` in that script (repo root, full pytest runner, heredoc rewrites) |
| turns | 10 total (4 scaffold + up to 6 model) |
| command timeout | 30 s |
| success | final full-suite `python -m pytest -q` exit 0 (marker recorded separately) |

## Frozen repos

| repo | modules | tests | initial | fixed |
|---|---|---:|---|---|
| `storekit` | catalog/cart/checkout | 6 | 2 failed, 4 passed | 6 passed |
| `textstat` | tokens/readability | 5 | 2 failed, 3 passed | 5 passed |
| `gridworld` | grid/search | 6 | 2 failed, 4 passed | 6 passed |

- root: `data/terminal_tool_v51/repos/`
- bundle SHA-256 (paths relative to `data/terminal_tool_v51`, NUL rule):
  `30a52448945d5e1104be32aa6cfd1cf025034d4fde16579a28e7858c8da00553`
- fixed overlays under `data/terminal_tool_v51/fixed/`; independently verified:
  buggy fails for all 3, fixed passes for all 3.
- The repos are not used for any training in this branch.

## Decision bands

- **>= 1/3 repos green:** the scaffold produces a real repo-level repair; keep
  the scaffold and scale to more repos before any Terminal-Bench consideration.
- **0/3:** record the blocker (repo comprehension/test iteration still missing)
  and do not jump to Terminal-Bench.

One run, no reruns or per-task cherry-picking. Transcripts:
`data/terminal_tool_v51/rollout/`.

No release, capability, safety or ASI/RSI claim. TB 4.1.0 remains 0/3.
