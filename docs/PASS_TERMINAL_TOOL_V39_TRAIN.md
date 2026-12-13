# PASS: v39 full-tool-call adapter (inspection-aware mix)

Status: **passed** the pre-registered gate in
`docs/PREREG_TERMINAL_TOOL_V39_TRAIN.md`. Research-only; Terminal-Bench 4.1.0
remains held out and was not run in this branch.

## Result on the frozen 20-row validation

| adapter | fenced | exact |
|---|---:|---:|
| v37 | 18/20 | 5/20 |
| v38 | 19/20 | 7/20 |
| **v39** | **19/20** | **10/20** |
| gate | ≥15 and ≥19 | ≥9 and >7 |

- Gate file: `research/results/terminal_tool_v39_gate.json`,
  `all_passed: true`, `reasons: []`.
- Candidate: `research/results/terminal_tool_v39_candidate.json`.
- Adapter SHA-256:
  `033f8ec4f97a8486225d211f802bdd5d757a567c243551491a8a0622b78f8d78`.
- Training: 300 steps, final loss 0.0059, init/KL v38, seed 72, 4-bit base on
  the local RTX 3050.
- Adapter archived privately for remote runs:
  `https://huggingface.co/byjameson/atom-zero-terminal-adapters/commit/e9f1949a9d9d3d59f801e1d3fa09dc4cbdf26f35`

## What the changed signal bought

The v39 mix added 22 executed inspection steps (`cat buggy.py`,
`cat test_buggy.py`) to the 32 teacher terminal steps. Exact next-command
accuracy rose 7 -> 10 on the same frozen rows.

Newly correct rows (index, expected):

- 2, 9: `cat test_buggy.py` after the `cat buggy.py` observation — the setup
  rows taught the missing second inspection command.
- 13: completion marker for the second code task.
- Existing v38 hits kept: 1, 8 (`cat buggy.py`), 5, 12 (passing pytest),
  16, 17, 19 (markers and one `ls -la`).

Still wrong:

- 0, 7, 14: first `ls -la` on a fresh state (17 hit, so it is partly learned).
- 3, 10: failing pytest before the edit is not selected.
- 4, 11: heredoc fixed source is not produced (`sed` remains preferred).
- 15, 18: task-specific shell probes (`git rev-list --count HEAD`, frozen
  `find` pipeline).
- 6: one response was unfenced prose instead of the command
  (19/20 fence).

## Scope

This is a **next-command format gate**, not a full 8-turn rollout. It does not
measure end-to-end task success, Terminal-Bench performance, general capability
or safety. No canonical registry, package, release or ASI/RSI claim follows.

Full suite after v39: **2742 passed**.
