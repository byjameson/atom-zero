# Long numbers crash contradiction comparison with InvalidOperation

`_plain_number` in `src/atomzero/contradictions.py` formats an integral
`Decimal` with `value.quantize(Decimal(1))` and a fractional one with
`format(value.normalize(), "f")`. Both use the default 28-digit Decimal
context, so a 29+ digit number (for example a long account id, or a large
measured value) raises `decimal.InvalidOperation` inside
`compare_sources` / `extract_claims`.

Format the exact `Decimal` without context rounding and trim trailing
fractional zeros; an equal long number must compare without a conflict and a
different one must report `numeric_mismatch`.
