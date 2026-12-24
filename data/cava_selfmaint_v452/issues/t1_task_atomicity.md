# instruction_verifier._number oversized digit token

In `src/atomzero/instruction_verifier.py`, `_number()` calls `int(token)` whenever `token.isdigit()` is true, without a guard; an arbitrarily long digit string raises Python's raw >4300-digit `ValueError` and non-ASCII digit-like chars such as `²` raise `ValueError: invalid literal for int()`, escaping `parse_check`, `select_answer` and `_first_count` instead of treating the token as unrecognized.

Unconvertible digit tokens (huge digit runs, superscript/mixed digit-like tokens) must return None from `_number()` so count parsing treats them as absent; ordinary digits, number words, Unicode decimal digits, counts/lists/limits and select_answer controls stay unchanged.
