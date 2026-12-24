# scoreboard._pytest_counts oversized digit token

In `src/atomzero/scoreboard.py`, `_pytest_counts()` converts matched tokens with `int(str(number).replace(',', ''))` without a guard; a >4300-digit token raises Python's raw int-conversion `ValueError` from the limit, escaping `parse_pytest_summary()` instead of returning None / documented ValueError or falling back to an earlier valid summary line.

Oversized digit tokens (with or without commas) must return None from `_pytest_counts()` so malformed lines are skipped / parsed with the documented `no pytest totals found in output` error; valid summaries, thousands separators, last-line selection and non-string errors stay unchanged.
