# hungry.run_hungry iterates string topics character by character

In `src/atomzero/hungry.py`, `run_hungry` iterates `for topic in topics or []`
directly; passing `topics="Ankara"` produces questions like `What is A?` and
`What is n?` instead of `What is Ankara?`.

`hungry.run_hungry` must treat a single string `topics` argument as one topic
rather than iterating its characters, while preserving list/tuple topic
handling, deduplication, dry-run/budget behavior and empty-topic handling.
