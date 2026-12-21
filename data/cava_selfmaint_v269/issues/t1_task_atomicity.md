# aisc_spec.main leaks SystemExit/OverflowError on invalid input

In `src/atomzero/aisc_spec.py`, `main` catches only (OSError, ValueError) and calls `parser.exit`, so invalid profile/date input raises SystemExit and huge integer metrics leak OverflowError instead of printing an error and returning 2.

`aisc_spec.main` must convert missing/unreadable or malformed profile JSON, invalid profile metrics (including huge integers that overflow `float`), and invalid `--generated-on` values into an `error: ...` message on stderr with return code 2 instead of raising `SystemExit` or `OverflowError`, while preserving valid `--check`/write/`--json` exit codes and output.
