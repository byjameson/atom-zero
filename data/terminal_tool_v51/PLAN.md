# v51 repo-level holdout

Status: tasks and local verification are frozen. No GPU, no
Colab/Kaggle job, no training, no commit, and no Terminal-Bench data
read or used. This is a small repo-level holdout for terminal-agent
evaluation; it is not training data.

## Layout

```
data/terminal_tool_v51/
|-- repos/
|   storekit/
|       |-- README.md
|       |-- storekit/__init__.py
|       |-- storekit/cart.py
|       |-- storekit/catalog.py
|       |-- storekit/checkout.py
|       |-- tests/test_cart.py
|       |-- tests/test_catalog.py
|       `-- tests/test_checkout.py
|       fixed/storekit/storekit/checkout.py
|   textstat/
|       |-- README.md
|       |-- tests/test_readability.py
|       |-- tests/test_tokens.py
|       |-- textstat/__init__.py
|       |-- textstat/readability.py
|       `-- textstat/tokens.py
|       fixed/textstat/textstat/readability.py
|   gridworld/
|       |-- README.md
|       |-- gridworld/__init__.py
|       |-- gridworld/grid.py
|       |-- gridworld/search.py
|       |-- tests/test_grid.py
|       `-- tests/test_search.py
|       fixed/gridworld/gridworld/search.py
|-- fixed/
|-- verification.json
`-- PLAN.md
```

Each repo is standard-library only and importable from its own root
(run `python -m pytest -q` from that directory; `python -m` puts the
repo root on `sys.path`, so no install is needed).

## Bugs

- `storekit`: `checkout` applies the cart discount tier to each line separately instead of once to the whole subtotal, so multi-SKU carts get the wrong discount and shipping threshold. Fix: compute the discount from `subtotal * percent // 100` (cart-level).
- `textstat`: `sentence_lengths` appends a running cumulative total instead of the per-sentence word count, so later sentences look longer and the average is inflated. Fix: append `len(words(sentence))` per sentence.
- `gridworld`: `shortest_path` greedily walks toward the goal and returns None at the first blocked cell, so it misses detours and never guarantees the shortest route. Fix: breadth-first search with a queue and a visited distance map.

## Verification

- original repo: `python -m pytest -q -rf` -> exit 1, 2-3 failures
- fixed: overlay `fixed/<repo>/<module>` on a temp copy -> exit 0
- per-file and bundle hashes are SHA-256; bundle rule is
  `sha256(path + NUL + bytes + NUL)` over `repos/` files sorted by
  path relative to `data/terminal_tool_v51`
- bundle SHA-256: `30a52448945d5e1104be32aa6cfd1cf025034d4fde16579a28e7858c8da00553`
- verification: `data/terminal_tool_v51/verification.json`, all_ok=true

## Run

```
cd data/terminal_tool_v51/repos/<repo>
python -m pytest -q
```
