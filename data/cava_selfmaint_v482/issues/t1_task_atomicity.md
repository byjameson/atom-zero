# instruction_verifier._parse_number_only huge arithmetic operands

In `src/atomzero/instruction_verifier.py`, `_parse_number_only()` calls `_arithmetic(low)` unguarded: digit groups in arithmetic patterns are converted with int(), so a huge operand hits Python's digit limit and raises ValueError out of parse_check/select_answer instead of treating the prompt as unparsed.

Huge arithmetic operands must return None without leaking ValueError/OverflowError from _parse_number_only, parse_check or select_answer; normal arithmetic, 100-digit operands under the limit, select_answer controls and non-cued prompts stay unchanged.
