# _arithmetic misses "N trays, with M parts each"

`_arithmetic` in `src/atomzero/instruction_verifier.py` parses number-only
arithmetic prompts by trying product frames in order. It recognizes
`N trays hold M parts each` and bare `M parts each`, but not the common
phrasing `A shelf has 6 trays, with 12 parts each.` The bare
`(\d+) parts each` frame has only one group, and the loop calls
`match.group(2)`, so that phrase either raises or is skipped; either way the
tray count is never multiplied by the parts count and `parse_check` returns
`None` instead of `("number_only", {"value": 72})`.

Extend the selected product-frame tuple with a pattern for
`<n> trays, with <m> parts each` (comma and with/and/holding optional)
placed before the bare `parts each` frame. Keep all existing frames and the
sum/difference logic unchanged.
