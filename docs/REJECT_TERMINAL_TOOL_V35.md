# REJECT: v35 terminal tool-use adapter (explicit demonstration mix)

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V35.md`. Adapter is
research-only; Terminal-Bench 4.1.0 stays held out.

## Result on 28 fresh validation states

| metric | v34 adapter | v35 adapter | threshold |
|---|---|---|---|
| fenced command | 17/28 (0.6071) | **20/28 (0.7143)** | ≥20/28 |
| exact next command | 8/28 (0.2857) | **10/28 (0.3571)** | ≥12/28 |

Gate: `research/results/terminal_tool_v35_gate.json`, `all_passed: false`,
reason `candidate_exact_below_12`. Fence passed; exact missed by 2.

Training: 300 steps, final loss 0.0077, 389,668 tokens, init/KL v34 adapter.
Full suite after v35 gate changes: **2733 passed**.

## What improved

- Fence reached the required floor for the first time (20/28).
- Exact commands rose 8 → 10.
- One heredoc edit now matches exactly (`word_freq`).

## Remaining failures

- `cat test_buggy.py` still becomes `python test_buggy.py`.
- Commands copy observations (`FAIL`, `test_counts_repeats()...`,
  `9f2c46d0... release.tar`).
- Heredoc/edit rows still go blank after one successful example.
- Final marker is skipped or replaced by an inspection command.
- One shell exact used `grep -c "failed"` instead of `grep -c 'status=failed'`.

## Diagnosis

Three consecutive format branches (v33, v34, v35) show diminishing returns:
more demonstrations improved syntax and recovery, but exact multi-step action
selection is still the bottleneck. Oversampling `cat`/heredoc rows alone does
not teach state-conditioned action choice.

## Next approach (v36)

- Replace pure trajectory imitation with **teacher-generated recovery pairs**:
  real failed command + observation → correct next command, generated and
  verified on new non-Terminal-Bench tasks.
- Add a **step-level exact-action objective/checkpoint selection** on a fresh
  validation split, not another full-trajectory oversample.
- Keep Terminal-Bench 4.1.0 held out until the format gate passes on a new set.
