# briefing.load_session deep JSON recursion

In `src/atomzero/briefing.py`, `load_session()` only catches `(OSError, json.JSONDecodeError)` around `json.loads`, so a deeply nested session JSON document raises `RecursionError` instead of the documented `ValueError('cannot read session: ...')`.

`load_session()` must wrap deeply nested JSON recursion errors as `ValueError` mentioning `cannot read session`; valid/BOM sessions, moderately nested dicts, missing paths, non-dict JSON and ordinary malformed JSON stay unchanged.
