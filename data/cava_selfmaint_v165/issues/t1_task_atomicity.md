# A fractional sample count is shown but never compared

`_count` in `src/atomzero/drift.py` keeps a non-integral float (for example
`n: 200.5`), so the report prints it as the baseline sample size while every
decision (the `n` delta and the `sample_size_dropped` alert) only handles
integers: the count looks known but takes part in nothing.

Replace the selected return statement so a fractional count is treated as
unknown (`None`), the same way a missing or non-numeric count already is.
Integer counts must keep working, including the sample-size drop alert.
