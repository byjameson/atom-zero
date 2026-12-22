# version_diff.main leaks UnicodeDecodeError for non-UTF-8 input files

In `src/atomzero/version_diff.py`, `version_diff.main` catches only `OSError` around `_read(args.old)`/`_read(args.new)`; files containing invalid UTF-8 bytes or UTF-16 raise `UnicodeDecodeError` out of the CLI with a traceback instead of printing `input error: ...` and returning 2.

`version_diff.main` must widen the input-read handler to `except (OSError, UnicodeDecodeError)`, printing `input error: {exc}` to stderr and returning 2, while preserving missing-file handling and valid UTF-8/BOM text/JSON output.
