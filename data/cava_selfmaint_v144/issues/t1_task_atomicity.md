# atomzero-claims --file prints a traceback for a non-UTF-8 file

`main` in `src/atomzero/claims.py` reads `--file` with
`read_text(encoding="utf-8-sig")` and only converts `OSError` into the
"cannot read file" message. A file saved in another encoding (for example
UTF-16 on Windows) raises `UnicodeDecodeError`, so the CLI exits with an
internal traceback instead of a clean input error.

Replace the selected `try/except` statement so a decoding failure is reported
like an unreadable file (`cannot read file`, exit code 2), while a UTF-8 file
keeps auditing normally.
