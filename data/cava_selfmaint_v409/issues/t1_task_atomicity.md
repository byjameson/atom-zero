# copy_tool.main invalid UTF-8 --text-file

In `src/atomzero/copy_tool.py`, `main()` reads `--text-file` inside `except OSError`. A persisted file with invalid UTF-8 bytes raises UnicodeDecodeError as a traceback instead of the existing input-file error message and exit code 2.

Invalid UTF-8 in `--text-file` must print `error: could not read input file: ...` and return 2 like OSError; valid files/text, missing files and copy parsing stay unchanged.
