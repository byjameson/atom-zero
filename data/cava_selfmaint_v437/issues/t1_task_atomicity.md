# scoreboard.parse_benchmark_summary deep JSON recursion

In `src/atomzero/scoreboard.py`, `parse_benchmark_summary()` only catches `json.JSONDecodeError` around `json.loads`; deeply nested JSON reports raise `RecursionError`, escaping instead of treating the input as non-JSON and falling back to the summary regex or `ValueError('no benchmark totals found in output')`.

Deeply nested JSON must be handled like malformed JSON: use the text summary regex if present (last match), else raise `ValueError('no benchmark totals found in output')`; valid JSON, bool/range rejection, malformed fallback and non-string errors stay unchanged.
