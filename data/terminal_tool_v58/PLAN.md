# v58 six-repo multi-module holdout

Status: tasks and local verification are frozen. No GPU, no model
runs, no training, no commit, and no Terminal-Bench data read or
used. These repos are evaluation inputs for the v57-style repo
formatter, not training data.

## Layout

```
data/terminal_tool_v58/
|-- repos/
|   |-- slotplan/
|   |   |-- README.md
|   |   |-- slotplan/__init__.py
|   |   |-- slotplan/intervals.py
|   |   |-- slotplan/planner.py
|   |   |-- slotplan/summary.py
|   |   |-- tests/test_intervals.py
|   |   |-- tests/test_planner.py
|   |   `-- tests/test_summary.py
|   |-- semvercmp/
|   |   |-- README.md
|   |   |-- semvercmp/__init__.py
|   |   |-- semvercmp/compare.py
|   |   |-- semvercmp/parse.py
|   |   |-- semvercmp/ranges.py
|   |   |-- semvercmp/sorting.py
|   |   |-- tests/test_compare.py
|   |   `-- tests/test_versions.py
|   |-- ringlog/
|   |   |-- README.md
|   |   |-- ringlog/__init__.py
|   |   |-- ringlog/buffer.py
|   |   |-- ringlog/index.py
|   |   |-- ringlog/replay.py
|   |   |-- ringlog/stats.py
|   |   |-- tests/test_buffer.py
|   |   `-- tests/test_replay.py
|   |-- jsonptr/
|   |   |-- README.md
|   |   |-- jsonptr/__init__.py
|   |   |-- jsonptr/document.py
|   |   |-- jsonptr/errors.py
|   |   |-- jsonptr/pointer.py
|   |   |-- jsonptr/walk.py
|   |   `-- tests/test_document.py
|   |-- ratelimit/
|   |   |-- README.md
|   |   |-- ratelimit/__init__.py
|   |   |-- ratelimit/bucket.py
|   |   |-- ratelimit/clock.py
|   |   |-- ratelimit/errors.py
|   |   |-- ratelimit/policy.py
|   |   `-- tests/test_bucket.py
|   |-- depsolve/
|   |   |-- README.md
|   |   |-- depsolve/__init__.py
|   |   |-- depsolve/errors.py
|   |   |-- depsolve/format.py
|   |   |-- depsolve/graph.py
|   |   |-- depsolve/resolve.py
|   |   |-- tests/test_format.py
|   |   `-- tests/test_resolve.py
|-- fixed/
|   |-- slotplan/slotplan/planner.py
|   |-- semvercmp/semvercmp/compare.py
|   |-- ringlog/ringlog/index.py
|   |-- jsonptr/jsonptr/pointer.py
|   |-- ratelimit/ratelimit/policy.py
|   |-- depsolve/depsolve/resolve.py
|-- verification.json
`-- PLAN.md
```

Every repo is standard-library only and importable from its root.
Run the tests from the repo directory:

```
cd data/terminal_tool_v58/repos/<repo>
python -m pytest -q
```

## Localization modes

| repo | mode | wrapper / method | buggy helper or function |
|---|---|---|---|
| `slotplan` | simple | - | `max_non_overlapping` |
| `semvercmp` | simple | - | `compare_versions` |
| `ringlog` | call graph | `RingBuffer.push` | `advance` |
| `jsonptr` | call graph | `Document.resolve` | `parse_pointer` |
| `ratelimit` | method helper | `TokenBucket.allow` | `refill_tokens` |
| `depsolve` | traceback | - | `install_order` |

## Bugs

- `slotplan`: `max_non_overlapping` sorts by start and advances a start-based pointer, so it counts overlapping intervals as compatible. Fix: sort by end and keep the last selected end.
- `semvercmp`: `compare_versions` overwrites one result variable for every component, so only the patch component decides. Fix: return at the first differing component.
- `ringlog`: `advance` uses `>` and resets to 1, so the head index reaches capacity and `RingBuffer.push` writes past the end. Fix: use `>=` and reset to 0.
- `jsonptr`: `parse_pointer` unescapes only the last token, so escaped keys earlier in the pointer raise KeyError. Fix: unescape every token.
- `ratelimit`: `refill_tokens` caps added tokens at the rate instead of the capacity, so long waits refill only one second's worth. Fix: cap at capacity.
- `depsolve`: `install_order` increments the indegree of the dependency instead of the dependent and never sorts newly ready nodes, so valid graphs look cyclic. Fix: count incoming edges on `after` and keep `ready` sorted.

## Verification

| repo | modules | tests | failures | original | fixed |
|---|---:|---:|---:|---|---|
| `slotplan` | 4 | 6 | 2 | `2 failed, 4 passed in 0.31s` (exit 1) | `6 passed in 0.04s` (exit 0) |
| `semvercmp` | 5 | 5 | 2 | `2 failed, 3 passed in 0.30s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `ringlog` | 5 | 6 | 2 | `2 failed, 4 passed in 0.36s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `jsonptr` | 5 | 5 | 2 | `2 failed, 3 passed in 0.40s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `ratelimit` | 5 | 5 | 2 | `2 failed, 3 passed in 0.21s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `depsolve` | 5 | 6 | 2 | `2 failed, 4 passed in 0.38s` (exit 1) | `6 passed in 0.02s` (exit 0) |

### Failing node ids

- `slotplan`: `tests/test_planner.py::test_max_non_overlapping_prefers_finish_order`, `tests/test_planner.py::test_max_non_overlapping_rejects_dense_overlap`
- `semvercmp`: `tests/test_compare.py::test_compare_versions_major_wins`, `tests/test_compare.py::test_compare_versions_minor_beats_patch`
- `ringlog`: `tests/test_buffer.py::test_overflow_keeps_newest_items`, `tests/test_buffer.py::test_occupancy_after_overflow`
- `jsonptr`: `tests/test_document.py::test_resolve_reads_escaped_slash_key`, `tests/test_document.py::test_resolve_reads_escaped_tilde_key`
- `ratelimit`: `tests/test_bucket.py::test_allow_refills_over_time`, `tests/test_bucket.py::test_allow_caps_refill_at_capacity`
- `depsolve`: `tests/test_resolve.py::test_dependencies_come_before_dependents`, `tests/test_resolve.py::test_independent_nodes_are_sorted`

- original: `python -m pytest -q` -> exit 1, 2-4 failing tests
- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0
- each fix rewrites one function body and leaves module-level imports
  unchanged
- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in
  `repos/`, sorted by path relative to `data/terminal_tool_v58`
- bundle SHA-256: `c7f625493637fc8abef62c58a47558e3b6e0357c324cc77c5dc39faa9979e60b`
- verification: `data/terminal_tool_v58/verification.json`, all_ok=true
