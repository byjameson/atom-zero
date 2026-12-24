# instruction_repair._json_repairs deep JSON recursion

In `src/atomzero/instruction_repair.py`, `_json_repairs()` wraps `decoder.raw_decode()` and `json.dumps()` in `except (ValueError, TypeError)` only; deeply nested JSON objects raise `RecursionError` on decode (~2000) or encode (~995), escaping `repair_candidates()` instead of skipping malformed candidates.

Deep JSON candidates must be skipped without RecursionError or partial/inner repairs, and must not stop later answers; shallow fenced/nested extraction, case-insensitive keys, dedup, invalid JSON/missing keys and empty keys stay unchanged.
