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
- Command: `python research/issue_bench.py`.

## Result

```
recall 9/21 = 42.86% | precision 9/22 = 40.91%
```

Hits: v33 ToolRegistry.list/get, v34 WeeklyReportArchive.record/get,
v35 ChainRecipeRegistry.get, v37 ChatHuman.set_task_priority/set_task_tags/
reschedule_task, v38 SkillRegistry.list.

Misses (12): v31 JobSpec.from_dict, v32 ExpertManifest.from_dict,
v35 ChainRecipeRegistry.list, v39 keep_preview, v40 task_list_view,
v41 overdue_view/due_soon_view/task_search_view, v43 SkillRegistry.match,
v44 SkillRegistry.__init__/ChainRecipeRegistry.__init__/ToolRegistry.__init__.

## Gap analysis

The finder only inspects `return` statements. That explains the split:

| Shape | Detected | Missed |
|---|---|---|
| `return dict(entry)` shallow copy | v34 record/get | - |
| return of a loop entry (`return item`) | v33 get, v35 get, v37 task setters | v43 `return best` (derived name, not the loop variable) |
| return dict-comprehension over `self.*` | v33 list, v38 list | v31/v32 comprehension is an **assignment**, not a return |
| list of dict literals / `[dict(x) ...]` | - | v35 list, v39 keep_preview |
| assignment aliases in views | - | v40 task_list_view, v41 three views |
| constructor assignments | - | v44 three constructors |

So the next finder improvements are concrete:

1. flag **assignment-level** dict/list comprehensions and `dict(...)`/list
   copies, not only returns;
2. flag **constructor aliasing** (`self.x = x or []`) and other
   `self.attr = <param>` ownership assignments;
3. treat derived locals (`best = skill` inside a loop, returned later) as
   direct-entry returns;
4. extend list-comprehension detection to `[dict(x) for x in ...]`.

## Precision caveat

The denominator counts every candidate in the scanned file, including real bugs
that were fixed in **later** gates (for example, the v35 snapshot still had the
v38 `SkillRegistry.list` bug, and v33/v34 snapshots still had both functions
buggy). The measured 40.91% is therefore a conservative lower bound relative to
this manifest, not a claim that two thirds of the flags are false.

## Artifacts

- `data/issue_bench/manifest.json`
- `research/issue_bench.py`
- `tests/test_issue_bench.py` (3 tests: manifest parsing, recall/precision
  math, end-to-end run on a synthetic git repo)
