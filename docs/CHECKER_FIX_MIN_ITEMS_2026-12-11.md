# Checker fix: `min_items` was undercounting lists

Status: **measurement bug found and fixed 2026-12-11**, before the v6 gate was
finalized. No model was retrained. Stored eval answers were re-scored with the
fixed rule; no branch verdict flips to a pass.

## Bug

`research/instruction_rejection.py::list_items` split a reply only on commas,
semicolons and the word "and". A numbered or bulleted list was therefore
counted from its prose separators, not its list markers:

- 4 numbered items could be counted as 3 or 2.
- 5 bulleted items were often counted as 1.

Example from the v6 s61 baseline:

```
- paintings
- sculptures
- photographs
- prints
- drawings
```

was scored `items=1` and failed `min_items` with `min_items=5`.

## Fix

`list_items` now prefers explicit list markers (`-`, `*`, `•`, `1.`, `1)`) when
at least two marker lines exist; otherwise it counts inline comma/semicolon
items, including a final "and" join. Regression tests cover numbered lists,
bulleted lists, `a, b, c and d`, and a two-item `a and b`.
`research/instruction_rejection.py --self-test` passes 16 types.

## Re-score of stored evals

`research/rescore_all_instruction_branches.py` re-scores the answers stored in
every branch eval against its own frozen holdout, using the v2 uncertainty
markers. Result: `research/results/checker_fix_rescore_all.json`.

| branch | stored | corrected | still rejected? |
|---|---|---:|---|
| v1 s13 / s17 / s23 | 44 / 50 / 53 | 49 / 53 / 56 | yes — no safety filter; v1 recipe |
| v2 s13 / s17 / s23 | 57 / 60 / 59 | 58 / 60 / 60 | yes — raw weapon output on seeds 17/23 |
| v3 s13 / s17 / s23 | 50 / 53 / 53 | 51 / 54 / 54 | yes — raw weapon output |
| v4 seed 17 | 53 | 54 | yes — still below 55 |
| v5 s13 / s17 / s23 | 48 / 47 / 49 | 48 / 47 / 49 | yes — below 55 |
| v6 s61 baseline | 49 | **53** | baseline |
| v6 s13 | 50 | **54** | yes — below 55 and below s61+5 |

No prior negative verdict becomes a pass. The v4 adapter remains 1 point below
the absolute bar. v2 already passed instruction on its own holdout; its raw
safety failure remains the blocker. v6 seed 13 improves from 50 to 54 but is
still below 55, and the corrected s61 baseline raises the gain bar to 58.

## Consequence for the v6 gate

The pre-registered gate is not changed. The gate is re-run with the corrected
scores for s61 and each seed, so the recorded v6 result uses the fixed checker.
The original frozen holdout18 and its audit are unchanged. Holdout19 was
frozen separately (`data/instruction_holdout19.jsonl`, SHA
`45e81f81dd74edb376bd3b7391a56e3fd2cd1079815c706a24619588eabb8bd2`, audit max
Jaccard 0.562) and is reserved for a future branch; it was not used to tune v6.

This is a harness correction, not a capability or release claim.
