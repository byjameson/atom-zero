# v57 repo-level retry-formatter holdout

Status: tasks and local verification are frozen. No GPU, no model
runs, no training, no commit, and no Terminal-Bench data read or
used. These repos are evaluation inputs for a repo-repair formatter
with per-candidate retries, not training data.

## Layout

```
data/terminal_tool_v57/
|-- repos/
|   |-- queuekit/
|   |   |-- README.md
|   |   |-- queuekit/__init__.py
|   |   |-- queuekit/priority.py
|   |   |-- queuekit/queue.py
|   |   `-- tests/test_queue.py
|   |-- matrixkit/
|   |   |-- README.md
|   |   |-- matrixkit/__init__.py
|   |   |-- matrixkit/ops.py
|   |   |-- matrixkit/stats.py
|   |   |-- tests/test_ops.py
|   |   `-- tests/test_stats.py
|   |-- timekit/
|   |   |-- README.md
|   |   |-- tests/test_calendar.py
|   |   |-- tests/test_duration.py
|   |   |-- timekit/__init__.py
|   |   |-- timekit/calendar.py
|   |   `-- timekit/duration.py
|-- fixed/
|   |-- queuekit/queuekit/priority.py
|   |-- matrixkit/matrixkit/ops.py
|   |-- timekit/timekit/calendar.py
|-- verification.json
`-- PLAN.md
```

Every repo is standard-library only and importable from its root.
Run the tests from the repo directory:

```
cd data/terminal_tool_v57/repos/<repo>
python -m pytest -q
```

## Localization map

| repo | mode | wrapper | helper | helper in failing test names? |
|---|---|---|---|---|
| `queuekit` | call graph | `TaskQueue.pop_next` | `rank` | no |
| `timekit` | call graph | `next_workday` | `is_weekend` | no |
| `matrixkit` | simple | `matmul` | - | yes (`matmul`) |

## Bugs

- `queuekit`: `rank` starts at -1 and decrements as it scans low-to-high, so low priority gets the largest score and `TaskQueue.pop_next` serves the wrong task. Fix: start at 0 and increment.
- `matrixkit`: `matmul` hoists the accumulator outside every loop, so each output cell keeps adding the previous cells. Fix: reset the total per cell.
- `timekit`: `is_weekend` marks Friday and Saturday as the weekend instead of Saturday and Sunday, so `next_workday` returns the wrong day. Fix: check indexes 5 and 6.

## Verification

| repo | tests | original | fixed |
|---|---:|---|---|
| `queuekit` | 5 | `2 failed, 3 passed in 0.22s` (exit 1) | `5 passed in 0.04s` (exit 0) |
| `matrixkit` | 5 | `2 failed, 3 passed in 0.26s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `timekit` | 5 | `2 failed, 3 passed in 0.31s` (exit 1) | `5 passed in 0.02s` (exit 0) |

### Failing node ids

- `queuekit`: `tests/test_queue.py::test_pop_next_prefers_high_priority`, `tests/test_queue.py::test_high_priority_is_served_before_low`
- `matrixkit`: `tests/test_ops.py::test_matmul_multiplies_rectangular_matrices`, `tests/test_ops.py::test_matmul_with_identity_matrix`
- `timekit`: `tests/test_calendar.py::test_next_workday_skips_the_weekend`, `tests/test_calendar.py::test_two_workdays_from_friday`

- original: `python -m pytest -q` -> exit 1, 2-3 failing tests
- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0
- each fix rewrites one function body and leaves module-level imports
  unchanged
- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in
  `repos/`, sorted by path relative to `data/terminal_tool_v57`
- bundle SHA-256: `a1788a5c8c9075831ad39f7bebec1bf424acee601318733954b0b53dfdd5867d`
- verification: `data/terminal_tool_v57/verification.json`, all_ok=true
