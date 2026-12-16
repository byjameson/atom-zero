# atomzero-consensus --file prints a traceback for a non-UTF-8 file

`main` in `src/atomzero/consensus.py` reads `--file` with
`read_text(encoding="utf-8-sig")` inside a `try` that converts only `OSError`
and JSON errors into the `input error` message. A file saved in another
encoding (for example UTF-16 on Windows) raises `UnicodeDecodeError`, so the
CLI exits with an internal traceback instead of a clean input error.

Replace the selected `try/except` statement so a decoding failure is reported
as an input error with exit code 2, while a UTF-8 file keeps the existing
behavior (including the `no hits` path for an empty list).
