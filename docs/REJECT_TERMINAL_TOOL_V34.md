# REJECT: v34 terminal tool-use adapter (recovery mix)

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V34.md`. Adapter remains
research-only; Terminal-Bench 4.1.0 stays held out.

## Result on the 25 fresh validation states

| metric | v33 adapter | v34 adapter | threshold |
|---|---|---|---|
| fenced command | 14/25 (0.56) | **19/25 (0.76)** | ≥20/25 |
| exact next command | 1/25 (0.04) | **7/25 (0.28)** | ≥12/25 |

Gate: `research/results/terminal_tool_v34_gate.json`, `all_passed: false`,
reasons `candidate_fence_below_20`, `candidate_exact_below_12`.

Training: 300 steps, final loss 0.0038, adapter SHA
`3bec10b35f5c718deb2695a4a0fa593b7ade1a585e94405b58169f2531dbc5fa`.
Full suite after the v34 gate changes: **2731 passed**.

## What improved

- Fence rate: **14 → 19**.
- Exact commands: **1 → 7**.
- Recovery turn helped: the model still misses `cat test_buggy.py` but now
  reaches `python -m pytest test_buggy.py -q` in several states.

## Remaining failures

| state | expected | model |
|---|---|---|
| code task, inspect tests | `cat test_buggy.py` | `python test_buggy.py` |
| code task, edit | `cat > buggy.py <<'PY' ...` | omitted the edit action |
| shell task, read notes | `cat notes.txt` | `ls -la` |
| shell task, final marker | marker | `ls -la` or copied observation |
| IP task, extract address | `grep -oE ...` | `grep -m 1 '^ip' net.txt` |
| marker | `echo COMPLETE...` | copied `192.168.1.1` |

The model still confuses observations with commands and under-uses `cat` for
inspection. Exact multi-step action sequencing — not just fenced syntax — is the
bottleneck.

## Next attempt

- v35: add explicit `cat`/inspection and heredoc-edit demonstrations, and
  teacher-generated recovery turns; keep the same 25/20/12-style gate but on a
  **new** validation set.
- Do not reuse this validation set for training or selection.
- Terminal-Bench 4.1.0 rerun remains blocked until the format branch passes and
  a fresh pre-registration is frozen.
