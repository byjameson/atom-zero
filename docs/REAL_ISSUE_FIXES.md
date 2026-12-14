# Real-issue product fixes (human-reviewed from v8-v11 gates)

Date: 2026-12-15. These fixes were found by the real-issue maintenance gates
(v8-v11), validated with reference patches, and applied to the product by hand.
They are **not** an agent capability claim: the agent passed 3/6 of these real
tasks, and the reference patches are the source of the fixes.

## Fixes

1. `scoreboard._validate` now tracks validity per entry and returns the valid
   list. `verify_runs(...)["entries"]` counts valid entries, not the input
   length. (`tests/test_real_issue_regressions.py`,
   `tests/test_scoreboard.py`.)
2. `ConversationMemory.records` adds `rowid DESC` so same-second records are
   newest first.
3. `ConversationMemory._active_by_key` adds `rowid DESC` so duplicate active
   records resolve to the newest row and `add_record` updates it.
4. `ConversationMemory.search` adds `rowid DESC` to the hybrid candidate pool
   and the FTS-miss fallback.
5. `ConversationMemory.clusters` adds `rowid DESC` for same-second clusters.
6. `ConversationMemory.context` never exceeds `max_chars`; the `[truncated]`
   marker is length-accounted, and tiny limits return a fitting marker prefix.
7. `DocMemory.search(kind="document")` treats a document with no `doc_meta`
   row as kind `"document"`; a non-default kind still excludes it. This was
   the v12 agent failure, applied from its validated reference fix.

## Evidence

- New regression file: **10 passed**.
- Existing scoreboard + memory + doc-memory tests: **44 passed** in the
  targeted run after the legacy-kind fix.
- Full suite after the v8-v11 batch: **2772 passed in 523.57s** (2026-12-15).
- Base/reference proofs for each fix are in
  `data/cava_selfmaint_v{8,9,10,11}/REFERENCE_VALIDATION.md`.
- Real-issue agent tally: v8 T2, v9 T2 and v10 T1 passed; v8 T1, v9 T1 and
  v11 T1 failed. The failed tasks were long/multi-branch methods; the fixes
  above are human-applied from the validated references.

## Status

No version bump or external publication was performed in this patch. The
product tests and CI decide whether it is releasable later.
