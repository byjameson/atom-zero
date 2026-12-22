# research_queue.ResearchQueue._load leaks UnicodeDecodeError for non-UTF-8 queue files

In `src/atomzero/research_queue.py`, `_load` catches `(OSError, json.JSONDecodeError)` but not `UnicodeDecodeError` from `read_text(encoding="utf-8-sig")`, so a UTF-16 or invalid-UTF-8-bytes queue file crashes construction with raw `UnicodeDecodeError` instead of raising `ResearchQueueError`.

`ResearchQueue._load` must catch `UnicodeDecodeError` together with read/JSON errors and raise `ResearchQueueError("cannot read research queue: ...")` without modifying the file, while preserving valid UTF-8/BOM loading, missing-file empty queue, deep-copy behavior, and existing malformed-JSON/non-list/non-object-entry errors.
