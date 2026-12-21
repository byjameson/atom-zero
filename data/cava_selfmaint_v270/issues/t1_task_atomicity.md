# self_improve._run_adapter_curriculum leaks UnicodeDecodeError

In `src/atomzero/self_improve.py`, `_run_adapter_curriculum` catches only FileNotFoundError/OSError when reading result JSON; UnicodeDecodeError leaks for UTF-16/invalid UTF-8 bytes instead of structured result_unreadable error.

`_run_adapter_curriculum` must treat a curriculum result JSON file that cannot be decoded as UTF-8 (UTF-16 bytes or invalid UTF-8 bytes) as an unreadable result (`status="error"`, `reasons=["result_unreadable"]`, `error="curriculum result JSON could not be read"`) without leaking `UnicodeDecodeError`, while preserving missing-result, invalid-JSON, non-object JSON, failed-command, threshold-floor and valid-pass behavior.
