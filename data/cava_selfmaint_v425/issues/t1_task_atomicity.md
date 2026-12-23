# answerability._numbers multi-separator numbers

In `src/atomzero/answerability.py`, `_numbers()` uses NUMBER_RE which accepts only one separator group, so `$1,250.50` and `1,234,567` are split into fragments and inflate number features.

Multi-separator numbers must remain one token so `novel_number`/`answer_candidate_count` are correct; simple decimals, single commas, percents, hyphen codes, years, empty inputs and plain integers stay unchanged.
