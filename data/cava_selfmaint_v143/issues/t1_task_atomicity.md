# FeedbackStore crashes with UnicodeDecodeError on a non-UTF-8 file

`FeedbackStore._load` in `src/atomzero/feedback.py` reads the queue file with
`read_text(encoding="utf-8-sig")` and converts only `OSError` and JSON errors
into `FeedbackError`. A queue file saved in another encoding (for example
UTF-16 on Windows) raises `UnicodeDecodeError`, so constructing the store (and
the chat feedback endpoint) fails with an internal traceback instead of the
module's own error.

Replace the selected `try/except` statement so a decoding failure is reported
as `FeedbackError` with the same message, while a valid UTF-8 file keeps
loading unchanged.
