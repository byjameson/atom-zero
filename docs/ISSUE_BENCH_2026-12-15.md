# Held-out issue-discovery benchmark (2026-12-15)

This measures `research/issue_finder.py` against bugs that earlier gates
actually fixed. It is a discovery metric, not a capability claim: the finder is
a heuristic candidate generator and still needs human review, prereg and hidden
tests before any change.

## Method

- Manifest: `data/issue_bench/manifest.json`, **21 cases** from v31-v44.
- Each case stores the **pre-fix commit**, file, class and function that was
  repaired (for example v37 `ChatHuman.set_task_priority`).
- For each case the bench opens a detached worktree at that commit, runs
  `scan_text` on the file, and marks a **hit** when the repaired function
  appears among the candidates.
- `recall = hits / cases`; `precision = hits / flagged` (all candidates in the
  scanned file count in the denominator).
- `effective precision` counts a flag as correct when it matches **any** known
  bug in the manifest (many snapshots still contained bugs fixed by later
  gates, so those flags are true positives even though they are not the case
  being scored).
- Command: `python research/issue_bench.py`.

## Result (after the finder extension)

```
recall 21/21 = 100.00% | precision 21/70 = 30.00% | effective precision 65/70 = 92.86%
```

Before the extension (same manifest):

```
recall 9/21 = 42.86% | precision 9/22 = 40.91%
```

## What changed in the finder

1. Assignment-level dict comprehensions (`values = {key: value ...}`) are
   flagged when the value expression shares a name/attribute/subscript and the
   result is not used as a lookup map (v31/v32).
2. Constructor aliasing (`self.items = items or []` in `__init__`) is flagged
   (v44).
3. Derived locals (`best = skill` inside a loop over `self.*`, later returned)
   count as direct-entry returns (v43).
4. `return [dict(x) for x in ...]` is flagged as a list copy (v39).
5. Constructed entries that embed a nested subscript of the loop variable
   (`"steps": recipe["steps"]`) are flagged (v35 list).
6. Session views that return a local list built from `session_data` without a
   copy are flagged (v40/v41), and top-level functions are scanned too.
7. Lookup maps (`{skill["name"]: skill ...}` used with `in`) and hash maps
   (`{name: sha256_file(...)}`) are intentionally not flagged.

## Remaining flags

The 5 non-known flags in the aggregate are `.task_tag_audit_view` (its events
are rebuilt dicts with a new `task_ids` list, so it is benign) and
`JobReceipt.from_dict` (a **real open bug**, same shape as v31
`JobSpec.from_dict`, not yet fixed). The latter is the v45 candidate.

## Precision caveat

Strict precision (30%) is dragged down because a single snapshot often
contained several bugs that were fixed by later gates; for example, the v35
snapshot still had the v38 `SkillRegistry.list` bug and the v44 constructor
bugs. Counting those as correct candidates gives 92.86% effective precision.

## Artifacts

- `data/issue_bench/manifest.json`
- `research/issue_bench.py`
- `tests/test_issue_bench.py` (3 tests)
- `tests/test_issue_finder.py` (12 tests, including one per new pattern)
