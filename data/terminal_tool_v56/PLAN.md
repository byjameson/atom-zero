# v56 repo-level call-graph holdout

Status: tasks and local verification are frozen. No GPU, no model
runs, no training, no commit, and no Terminal-Bench data read or
used. These repos are evaluation inputs for a repo-repair formatter,
not training data.

## Layout

```
data/terminal_tool_v56/
|-- repos/
|   |-- cachekit/
|   |   |-- README.md
|   |   |-- cachekit/__init__.py
|   |   |-- cachekit/evict.py
|   |   |-- cachekit/store.py
|   |   `-- tests/test_store.py
|   |-- csvtool/
|   |   |-- README.md
|   |   |-- csvtool/__init__.py
|   |   |-- csvtool/aggregate.py
|   |   |-- csvtool/parse.py
|   |   `-- tests/test_aggregate.py
|   |-- pathfinder/
|   |   |-- README.md
|   |   |-- pathfinder/__init__.py
|   |   |-- pathfinder/graph.py
|   |   |-- pathfinder/routes.py
|   |   `-- tests/test_routes.py
|-- fixed/
|   |-- cachekit/cachekit/evict.py
|   |-- csvtool/csvtool/parse.py
|   |-- pathfinder/pathfinder/routes.py
|-- verification.json
`-- PLAN.md
```

Every repo is standard-library only and importable from its root.
Run the tests from the repo directory:

```
cd data/terminal_tool_v56/repos/<repo>
python -m pytest -q
```

## Localization map

| repo | mode | wrapper | helper | test name contains helper? |
|---|---|---|---|---|
| `cachekit` | call graph | `Cache.set` | `oldest_key` | no |
| `csvtool` | call graph | `sum_column` | `parse_amount` | no |
| `pathfinder` | simple | `cheapest_direct` | - | yes (`cheapest_direct`) |

## Bugs

- `cachekit`: `oldest_key` never records the best order it has seen and compares with `>`, so it returns the newest key instead of the oldest. `Cache.set` then evicts the wrong entry on overflow. Fix: compare with `<` and update `chosen_order`.
- `csvtool`: `parse_amount` strips parentheses without remembering the sign, so `(250)` becomes +250 and credits inflate totals. Fix: detect a fully parenthesized field, strip both ends, and negate the value.
- `pathfinder`: `cheapest_direct` starts `best` at 0, keeps the largest weight, and returns 0 when no direct edge exists. Fix: start at None and keep the smallest weight.

## Verification

| repo | tests | original | fixed |
|---|---:|---|---|
| `cachekit` | 5 | `2 failed, 3 passed in 0.39s` (exit 1) | `5 passed in 0.03s` (exit 0) |
| `csvtool` | 4 | `2 failed, 2 passed in 0.26s` (exit 1) | `4 passed in 0.02s` (exit 0) |
| `pathfinder` | 4 | `2 failed, 2 passed in 0.26s` (exit 1) | `4 passed in 0.02s` (exit 0) |

### Failing node ids

- `cachekit`: `tests/test_store.py::test_overflow_evicts_the_first_inserted_entry`, `tests/test_store.py::test_overflow_keeps_the_newest_entries`
- `csvtool`: `tests/test_aggregate.py::test_total_handles_parenthesized_credits`, `tests/test_aggregate.py::test_negative_amounts_reduce_the_total`
- `pathfinder`: `tests/test_routes.py::test_cheapest_direct_picks_minimum_weight`, `tests/test_routes.py::test_cheapest_direct_returns_none_without_edge`

- original: `python -m pytest -q` -> exit 1, 2-3 failing tests
- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0
- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in
  `repos/`, sorted by path relative to `data/terminal_tool_v56`
- bundle SHA-256: `7a57045d8689ddd8f1a9da631487bda59ce8192f40efc6d788009ce435210b1d`
- verification: `data/terminal_tool_v56/verification.json`, all_ok=true
