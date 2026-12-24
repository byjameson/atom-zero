# aisc_spec.collect_evidence BOM + deep JSON recursion

In `src/atomzero/aisc_spec.py`, `collect_evidence()` reads the profile with encoding='utf-8' (a UTF-8 BOM is retained and json.loads rejects it) and calls json.loads without a RecursionError guard; deeply nested JSON raises RecursionError out of collect_evidence/main instead of ValueError / CLI exit 2.

BOM-prefixed profiles must load; deeply nested JSON must raise ValueError (CLI returns 2 with an `error:` message) and never RecursionError; valid/malformed/non-object JSON, missing files/keys and value/date validation stay unchanged.
