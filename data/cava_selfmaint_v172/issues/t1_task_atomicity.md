# Duplicate dict keys with negative or None constants are missed

`duplicate_dict_keys` in `src/atomzero/defect_scan.py` only treats
`ast.Constant` nodes as keys and skips any key whose value is `None`. A
negative literal such as `-1` is an `ast.UnaryOp` around a numeric constant,
and `None` collides with the helper's invalid-key sentinel, so
`X = {-1: 'a', -1: 'b'}` and `X = {None: 1, None: 2}` report nothing even
though Python silently keeps only the last value.

Report duplicate negative numeric constant keys and duplicate `None` keys,
while computed/non-constant keys and unique literals stay clean.
