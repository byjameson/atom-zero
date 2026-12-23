# scoreboard._validate non-string entry keys

In `src/atomzero/scoreboard.py`, `_validate()` computes unknown keys with `sorted(set(entry) - RECORD_KEYS)` and joins them with `', '.join(unknown)`. Entries carrying non-string keys (int, None, float, tuple) or mixed str+non-str keys raise TypeError from sorted/join, leaking TypeError out of verify_runs, summarize_runs and write_jsonl instead of reporting validation errors.

Non-string entry keys must be reported as unknown-key validation errors (stringified) instead of raising TypeError; verify_runs returns ok False errors and summarize_runs/write_jsonl raise contextual ValueError; valid entries and existing validation stay unchanged.
