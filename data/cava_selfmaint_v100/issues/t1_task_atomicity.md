# self_improve records Infinity/NaN as measured adapter metrics

`_metric_number` in `src/atomzero/self_improve.py` documents that it returns
"a finite numeric metric, or None for anything else", but it only rejects
booleans and non-numeric values. `float("inf")`, `float("-inf")` and
`float("nan")` pass through unchanged.

The curriculum result reader (`_run_adapter_curriculum`) uses this helper for
`exact_match_rate` and `key_copy_rate`. Python's `json.loads` accepts the
non-standard literals `Infinity`, `-Infinity` and `NaN`, so a malformed or
tampered runner result can put a non-finite value into the returned
`exact_match`/`key_copy` fields. The loop then writes those values into its
JSON report/ledger, where `json.dumps` emits invalid JSON tokens such as
`Infinity`, and a strict downstream consumer cannot parse the evidence. A
non-finite number is not a measurement and must be treated as absent.

In `_metric_number`, replace only the rejection `if` statement so non-finite
floats return `None` while finite ints/floats, booleans and non-numeric values
keep their current behavior.
