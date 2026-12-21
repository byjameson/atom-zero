# verifier_pipeline.generate_candidates coerces invalid samples values

In `src/atomzero/verifier_pipeline.py`, `generate_candidates` only checks
`samples < 0`; booleans are accepted as 1/0, floats like 1.5 start generation
and later raise raw `TypeError`, and strings/None raise raw `TypeError`.

`verifier_pipeline.generate_candidates` must reject boolean, non-integer,
string, None or negative `samples` values with `ValueError` before any
`_generate` call, while preserving valid integer sample behavior (including
zero greedy control).
