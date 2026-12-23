# experts._json_safe huge int serialization

In `src/atomzero/experts.py`, _json_safe accepts integers beyond Python's 4300-digit int-to-string limit; validate() stamps manifests and digest()/publish() later raise raw ValueError, leaving partial directories.

Split `bool`/`str` from `int` in `_json_safe`; for `int`, try `json.dumps(value, allow_nan=False)` and return `False` on `TypeError`/`ValueError`.
