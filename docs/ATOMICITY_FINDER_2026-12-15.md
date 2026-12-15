# Atomicity finder branch (2026-12-15)

Deterministic candidate finder for **error-path atomicity** defects: methods
that mutate in-memory state and call `self._save()` without reloading from disk
when saving raises. The motivating examples are the Cava self-maintenance gates
v46-v57 (see `docs/RESULT_CAVA_AGENT_SELFMAINT_V56.md` and `V57.md`).

## Design

- `research/atomicity_finder.py` parses each file with `ast.parse` and inspects
  every method of every class.
- A call to `self._save()` is reported when it is not guarded by a `try` whose
  every `except` handler body contains a direct `_reload()` call on a name
  (normally `self._reload()`). A `try` with a mix of reloading and
  non-reloading handlers is treated as unguarded.
- A `try` whose handler swallows the error (`pass`) or handles it without
  reloading is still reported. Only calls in the `try` body are guarded; calls
  in handlers, `else` or `finally` are not considered covered by that `try`.
- Methods named `_save` are skipped. One candidate is emitted per unguarded
  `_save()` call site (`line` = call line), with pattern
  `save-without-rollback` and reason
  `mutates state then calls self._save() without reload-on-error`.
- `research/atomicity_bench.py` reuses `research/issue_bench.py`'s
  `load_manifest` / `run_bench` / `summarize` machinery with
  `scan_fn=atomicity_finder.scan_text`.
- `data/atomicity_bench/manifest.json` lists the 10 known fixed atomicity
  defects from v46-v57 (v55 has no package/gate).

## Commands

```powershell
python -m pytest tests/test_atomicity_finder.py tests/test_atomicity_bench.py -q
python research/atomicity_bench.py
python research/atomicity_finder.py src/atomzero --limit 30
python -m py_compile research/atomicity_finder.py research/atomicity_bench.py tests/test_atomicity_finder.py tests/test_atomicity_bench.py
```

## Test and benchmark results

- Tests: **11 passed** (`tests/test_atomicity_finder.py` 8 +
  `tests/test_atomicity_bench.py` 3).
- Held-out benchmark on the 10-case manifest:
  - recall: **10/10 = 100.00%** (all 10 cases HIT)
  - precision: **10/42 = 23.81%**
  - effective precision (known flags / all flags): **20/42 = 47.62%**
  - The flagged count includes other known fixed unguarded `_save()` sites at
    the same pre-fix commits (for example v52/v53/v54/v56 methods) and still
    open defects in those files.
- Current open candidates on `src/atomzero`: **none** (`scan_tree` prints
  `no candidates`) after v65/v66 fixes closed the remaining two
  `ResearchQueue.run_approved` save sites (fetcher-error and done paths).
- Fixed and recorded by gates v58-v66: `KnowledgeGapStore.add` (both save
  sites), `_resolve`, `dismiss`, `ResearchQueue.recover_stale_running`,
  `WeeklyReportArchive.prune`, `repair`, and all three saves in
  `ResearchQueue.run_approved` (selection v64, error v65, done v66).
  Real-issue tally **33/44**; no autonomy/ASI claim.
- The `cava_function_agent.py` selector language now supports
  `find_last:<text>` and `find_nth:<n>:<text>` (commit `74d3a62c`), which made
  the second and last save sites targetable without changing the product
  method.

## Limits

- This is a **candidate generator only**. Every candidate still requires human
  review, a pre-registered gate and hidden tests before any product change.
- The heuristic is syntactic: it may flag intentional best-effort saves and may
  miss indirect rollback or non-`self` save helpers.
- No release, capability, Terminal-Bench, autonomy/ASI or RSI claim follows.
