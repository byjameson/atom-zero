# feedback.FeedbackStore.stats overwrites total with status named total

In `src/atomzero/feedback.py`, `FeedbackStore.stats` returns `{"total": len(items), **counts}`, so a persisted item with status literally `"total"` overwrites the reserved aggregate `total` with that status's count, corrupting total accounting.

`FeedbackStore.stats` must place the reserved `"total": len(items)` after status counts (e.g. `{**counts, "total": len(items)}`), preserving all other status counts, empty stores and reload behavior.
