# teacher_verification._payload non-string unknown keys

In `src/atomzero/teacher_verification.py`, `_payload()` reports unknown keys with `sorted(set(data) - INPUT_KEYS)` and `", ".join(unknown)`; non-string keys (int/None/float/bool/tuple) raise TypeError instead of the documented ValueError ('answer input has unknown key(s): ...').

Non-string unknown keys must raise the documented ValueError with stringified keys (never TypeError); valid payloads, missing answer/hits, non-mapping input and plain string-key error messages stay unchanged.
