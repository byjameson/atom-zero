# answerability.load_profile deep JSON recursion

In `src/atomzero/answerability.py`, `load_profile()` calls `json.loads` without a RecursionError guard; deeply nested JSON raises `RecursionError`, escaping `load_profile()` and bypassing `AnswerabilityGate`'s malformed-profile fallback (`invalid_profile`) and `answerability_gate_from_env()`.

Deeply nested profile JSON must raise `ValueError` so `load_profile()` and `AnswerabilityGate`/`answerability_gate_from_env` disable cleanly with an `invalid_profile` reason instead of crashing; valid profiles, malformed/non-object JSON, missing files and mode='off' stay unchanged.
