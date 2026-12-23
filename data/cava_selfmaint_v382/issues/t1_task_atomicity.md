# hf_backend.normalize_messages pair None content literal

In `src/atomzero/hf_backend.py`, str(item[1]).strip() turns ('assistant', None) into the literal string 'None' while the equivalent dict with None content is dropped.

Handle `raw is None` before `str()` in the pair/list branch (`content = ("" if raw is None else str(raw)).strip()`).
