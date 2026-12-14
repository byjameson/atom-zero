# v55 repo-level formatter holdout

Status: tasks and local verification are frozen. No GPU, no model
runs, no training, no commit, and no Terminal-Bench data read or
used. These repos are evaluation inputs for a repo-repair formatter,
not training data.

## Layout

```
data/terminal_tool_v55/
|-- repos/
|   |-- bankkit/
|   |   |-- README.md
|   |   |-- bankkit/__init__.py
|   |   |-- bankkit/accounts.py
|   |   |-- bankkit/ledger.py
|   |   |-- bankkit/transfers.py
|   |   |-- tests/test_accounts.py
|   |   |-- tests/test_ledger.py
|   |   `-- tests/test_transfers.py
|   |-- textpipe/
|   |   |-- README.md
|   |   |-- tests/test_normalize.py
|   |   |-- tests/test_tokens.py
|   |   |-- textpipe/__init__.py
|   |   |-- textpipe/normalize.py
|   |   `-- textpipe/tokens.py
|   |-- mazelib/
|   |   |-- README.md
|   |   |-- mazelib/__init__.py
|   |   |-- mazelib/maze.py
|   |   |-- mazelib/solver.py
|   |   |-- tests/test_maze.py
|   |   `-- tests/test_solver.py
|-- fixed/
|   |-- bankkit/bankkit/transfers.py
|   |-- textpipe/textpipe/normalize.py
|   |-- mazelib/mazelib/solver.py
|-- verification.json
`-- PLAN.md
```

Every repo is standard-library only and importable from its root.
Run the tests from the repo directory:

```
cd data/terminal_tool_v55/repos/<repo>
python -m pytest -q
```

## Bugs

- `bankkit` (`transfer_fee`): `transfer_fee` keeps adding a fee for every tier the amount clears instead of stopping at the first matching tier, so 7500 is charged 225 cents instead of 75 and 12000 is charged 360 instead of 0. Fix: return the first matching tier's fee.
- `textpipe` (`normalize`): `normalize` lowercases only the first word and leaves later words with their original case, so tokenization returns mixed-case tokens. Fix: lowercase every word in the loop.
- `mazelib` (`open_neighbors`): `open_neighbors` counts out-of-bounds positions as open, so border cells appear to have extra neighbours and `dead_end_count` misses dead ends on the edge. Fix: skip out-of-bounds neighbours before counting.

## Test naming rule

- `bankkit` and `textpipe`: at least one failing node id contains
  the buggy function name (`bankkit` has two, `textpipe` has one),
  so the target is visible from the test names.
- `mazelib`: failing node ids deliberately do not contain
  `open_neighbors` or `dead_end_count`; the traceback is needed.

## Verification

| repo | tests | original | fixed |
|---|---:|---|---|
| `bankkit` | 6 | `2 failed, 4 passed in 0.25s` (exit 1) | `6 passed in 0.04s` (exit 0) |
| `textpipe` | 4 | `2 failed, 2 passed in 0.28s` (exit 1) | `4 passed in 0.02s` (exit 0) |
| `mazelib` | 5 | `2 failed, 3 passed in 0.39s` (exit 1) | `5 passed in 0.04s` (exit 0) |

### Failing node ids

- `bankkit`: `tests/test_transfers.py::test_transfer_fee_uses_the_matching_tier`, `tests/test_transfers.py::test_transfer_fee_is_free_above_threshold`
- `textpipe`: `tests/test_normalize.py::test_normalize_lowercases_every_word`, `tests/test_tokens.py::test_tokenize_handles_mixed_case`
- `mazelib`: `tests/test_solver.py::test_single_exit_cells_on_border_rows`, `tests/test_solver.py::test_narrow_corridor_ends`

- original: `python -m pytest -q` -> exit 1, 2-3 failing tests
- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0
- bundle rule: `sha256(path + NUL + bytes + NUL)` over the files in
  `repos/`, sorted by path relative to `data/terminal_tool_v55`
- bundle SHA-256: `aafd159e72ba915ffae6e8f942517b6289e3e497321935b8ce80384537a15538`
- verification: `data/terminal_tool_v55/verification.json`, all_ok=true
