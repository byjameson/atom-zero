# Dev diagnostic: 14B region edit on the v12 task

Status 2026-12-15. This is **not** a gate result and does not change the v12
score (0/1). The consumed v12 task was reused only to test the 14B teacher
with the tightened region path and full-def fallback.

## Run

- Base worktree: `780114f3` (v12 pre-registration).
- Target: `src/atomzero/doc_memory.py:DocMemory.search:stmt:24`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit, fresh pinggy tunnel, temperature 0.
- Preflight: `/health` and a short `/generate` returned `OK`.

## Result

`passed=False`.

- Baseline: 1 failed, 2 passed (legacy document without `doc_meta` was
  excluded from `search(kind="document")`).
- The 14B region reply was a valid statement block:

```python
if kind:
    clauses.append(
        "source IN (SELECT source FROM doc_meta WHERE kind = ? OR kind IS NULL)")
    params.append(kind)
```

- It still failed the hidden test: a legacy document has **no row** in
  `doc_meta`, so `kind IS NULL` never matches it. The agent needs a condition
  over the `docs` source (for example excluding the SQL filter for
  `kind="document"` or using `NOT IN`/`LEFT JOIN`).
- Trace: `data/cava_selfmaint_v12/dev/14b_region_dev.json`.

## Interpretation

The 14B teacher writes structurally valid region blocks and follows the region
format (unlike the 7B case that returned a full function), but it still missed
the no-row SQL semantics. Future prompts should state that a missing
`doc_meta` row (not a NULL column) is the case to handle. No capability claim
follows.
