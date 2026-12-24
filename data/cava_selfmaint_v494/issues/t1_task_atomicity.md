# self_improve._load_signals deep JSON recursion

In `src/atomzero/self_improve.py`, `_load_signals()` calls `json.loads(raw)` unguarded; deeply nested JSON files or stdin leak raw RecursionError instead of the documented RunnerError.

Deeply nested JSON from a file (including UTF-8 BOM, depth 3000) or stdin path `-` must raise RunnerError mentioning signals, never RecursionError; valid dict file/stdin load unchanged, non-dict JSON still raises RunnerError and malformed JSON still raises JSONDecodeError.
