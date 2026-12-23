# freshness.main oversized-int JSON ValueError

In `src/atomzero/freshness.py`, `main()` parses JSON inside `except (OSError, UnicodeError, json.JSONDecodeError)`. A JSON integer literal over Python's 4300-digit limit makes `json.loads` raise plain ValueError, escaping as a traceback instead of `input error: ...` and return code 2.

JSON input whose parse raises plain ValueError (oversized integer literal) must print `input error: ...` and return 2; valid/malformed inputs and report output stay unchanged.
